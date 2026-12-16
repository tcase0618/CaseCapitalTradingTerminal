from copy import deepcopy
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from services import (
    discovery_evidence as evidence,
    execution_funnel,
    pnl_tracker,
    public_api,
)
from services.postgres_store import _matches

NOW = datetime(2026, 12, 11, 16, tzinfo=timezone.utc)


def history():
    sessions = evidence.sessions_for("2026-12-11")
    completed = [s for s in sessions if s["close"] < NOW][-21:]
    return sessions, {
        "bars": [
            {"timestamp": s["day"], "open": 10, "high": 12, "low": 9, "close": 10}
            for s in completed
        ]
    }


def test_daily_target_uses_only_completed_sessions():
    sessions, payload = history()
    payload["bars"].append(
        {"timestamp": "2026-12-11", "open": 10, "high": 1000, "low": 9, "close": 100}
    )
    result = evidence.daily_evidence(payload, NOW, sessions)
    assert result["status"] == "VERIFIED"
    assert result["prior_high"] == 12
    assert result["asof_session"] == "2026-12-10"


def test_daily_duplicate_or_missing_session_is_not_a_target():
    sessions, payload = history()
    payload["bars"].append(payload["bars"][0])
    assert evidence.daily_evidence(payload, NOW, sessions)["status"] != "VERIFIED"


def test_daily_split_like_gap_is_explicitly_unverified():
    sessions, payload = history()
    payload["bars"][-1].update(open=100, high=110, low=90, close=100)
    assert (
        evidence.daily_evidence(payload, NOW, sessions)["status"]
        == "PRICE_BASIS_REQUIRES_REVIEW"
    )


def minute_payload():
    return {
        "regularMarket": {
            "bars": [
                {
                    "timestamp": "2026-12-11T14:30:00Z",
                    "open": 10,
                    "high": 10,
                    "low": 9.8,
                    "close": 9.9,
                },
                {
                    "timestamp": "2026-12-11T14:31:00Z",
                    "open": 9.9,
                    "high": 10.2,
                    "low": 9.9,
                    "close": 10.1,
                },
            ]
        }
    }


def test_reclaim_requires_red_before_a_later_close_above_open():
    result = evidence.intraday_evidence(
        minute_payload(), NOW, evidence.sessions_for("2026-12-11")
    )
    assert result["qualified"]
    assert result["session_open"] == 10


def test_missing_minute_does_not_invent_a_reclaim():
    payload = minute_payload()
    payload["regularMarket"]["bars"][1]["timestamp"] = "2026-12-11T14:32:00Z"
    assert not evidence.intraday_evidence(
        payload, NOW, evidence.sessions_for("2026-12-11")
    )["qualified"]


def test_unfinished_minute_does_not_supply_high():
    now = datetime(2026, 12, 11, 14, 31, 30, tzinfo=timezone.utc)
    result = evidence.intraday_evidence(
        minute_payload(), now, evidence.sessions_for("2026-12-11")
    )
    assert result["day_high"] == 10
    assert not result["qualified"]


class Collection:
    def __init__(self, rows=()):
        self.rows, self.writes = deepcopy(list(rows)), []

    def find(self, query, projection=None):
        async def to_list(length):
            result = [deepcopy(row) for row in self.rows if _matches(row, query)]
            return result if length is None else result[:length]

        return SimpleNamespace(to_list=to_list)

    async def find_one(self, query, projection=None):
        return next((deepcopy(r) for r in self.rows if _matches(r, query)), None)

    async def update_one(self, query, update, upsert=False):
        self.writes.append((query, update))
        for row in self.rows:
            if _matches(row, query):
                row.update(update.get("$set") or {})
                return SimpleNamespace(matched_count=1)
        if upsert:
            self.rows.append({**query, **(update.get("$set") or {})})
        return SimpleNamespace(matched_count=0)


@pytest.mark.asyncio
async def test_daily_cache_is_attached_even_when_intraday_has_no_time(monkeypatch):
    from services import db

    sessions, payload = history()
    cached = {"_id": "discovery_daily:GOOD", **evidence.daily_evidence(payload, NOW, sessions)}
    monkeypatch.setattr(db, "get_db", lambda: SimpleNamespace(bot_state=Collection([cached])))
    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        bars = AsyncMock(side_effect=AssertionError("daily cache should avoid a network request"))
        intraday_bars = AsyncMock(side_effect=TimeoutError)

    monkeypatch.setattr(public_api, "PublicAPIClient", Client)
    rows = [{"ticker": "GOOD", "price": 10}, {"ticker": "MISSING", "price": 10}]
    await evidence.enrich(rows, now=NOW, include_intraday=True, budget_seconds=0)
    assert rows[0]["discovery_evidence"]["status"] == "VERIFIED"
    assert rows[0]["prior_high"] == 12
    assert rows[1]["discovery_evidence"]["status"] != "VERIFIED"


def row(ticker="GOOD", **extra):
    return {
        "ticker": ticker,
        "date": "2026-11-02",
        "screener_id": "lottery_signal_confluence",
        "entry_price": 10,
        "return_7d": None,
        "return_30d": None,
        "return_90d": None,
        **extra,
    }


def configure_grader(monkeypatch, rows, fail=()):
    collection = Collection(rows)
    monkeypatch.setattr(
        pnl_tracker, "get_db", lambda: SimpleNamespace(signal_performance=collection)
    )
    monkeypatch.setattr(pnl_tracker, "_today_et", lambda: date(2026, 12, 12))
    calls = []
    monkeypatch.setattr(pnl_tracker, "log_activity", AsyncMock())

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def bars(self, ticker, days):
            calls.append(ticker)
            if ticker in fail:
                raise RuntimeError("provider unavailable")
            return {
                "bars": [
                    {"timestamp": "2026-11-02", "low": 9, "high": 11, "close": 10},
                    {"timestamp": "2026-11-11", "close": 12},
                    {"timestamp": "2026-12-15", "close": 20},
                ]
            }

    monkeypatch.setattr(public_api, "PublicAPIClient", Client)
    return collection, calls


@pytest.mark.asyncio
async def test_immature_long_horizons_do_not_starve_due_seven(monkeypatch):
    old = [row(f"OLD{i}", return_7d=1, return_30d=1) for i in range(2100)]
    coll, calls = configure_grader(monkeypatch, old + [row()])
    result = await pnl_tracker.refresh_due_returns()
    assert result["r7"] == 1
    assert calls == ["GOOD"]
    assert coll.rows[-1]["return_7d"] == 20


@pytest.mark.asyncio
async def test_original_missing_entry_is_never_replaced_with_daily_close(monkeypatch):
    coll, _ = configure_grader(monkeypatch, [row(entry_price=None)])
    await pnl_tracker.refresh_due_returns()
    assert coll.rows[0]["entry_price"] is None
    assert coll.rows[0]["return_status"] == "ORIGINAL_ENTRY_MARK_MISSING"


@pytest.mark.asyncio
async def test_failure_rotates_to_the_next_due_row(monkeypatch):
    coll, calls = configure_grader(monkeypatch, [row("BAD"), row("GOOD")], fail=["BAD"])
    await pnl_tracker.refresh_due_returns(batch_size=1)
    await pnl_tracker.refresh_due_returns(batch_size=1)
    assert calls == ["BAD", "GOOD"]
    assert coll.rows[1]["return_7d"] == 20


@pytest.mark.asyncio
async def test_grade_is_strategy_scoped_and_does_not_overwrite_existing_return(
    monkeypatch,
):
    coll, _ = configure_grader(
        monkeypatch, [row(), row(screener_id="CORE", return_7d=7)]
    )
    await pnl_tracker.refresh_due_returns()
    assert coll.rows[0]["return_7d"] == 20
    assert coll.rows[1]["return_7d"] == 7


@pytest.mark.asyncio
async def test_cached_discovery_packet_is_reused_for_exact_session(monkeypatch):
    from services import db

    sessions, payload = history()
    packet = evidence.daily_evidence(payload, NOW, sessions)
    coll = Collection([{"_id": "discovery_daily:ABC", **packet}])
    monkeypatch.setattr(db, "get_db", lambda: SimpleNamespace(bot_state=coll))

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def bars(self, *args, **kwargs):
            raise AssertionError("cache miss")

    monkeypatch.setattr(public_api, "PublicAPIClient", Client)
    rows = [{"ticker": "ABC", "price": 10}]
    await evidence.enrich(rows, now=NOW)
    assert rows[0]["prior_high"] == 12
    assert not coll.writes


def test_funnel_prefers_an_approved_independent_identity():
    assert (
        execution_funnel._strategy_id(
            {
                "source_scan": "lottery_day2_continuation",
                "entry_strategy": {
                    "strategy_id": "lottery_serial_runner",
                    "approved": True,
                },
            }
        )
        == "lottery_serial_runner"
    )


def test_funnel_does_not_promote_unapproved_secondary_identity():
    assert (
        execution_funnel._strategy_id(
            {
                "source_scan": "CORE",
                "entry_strategy": {
                    "strategy_id": "lottery_serial_runner",
                    "approved": False,
                },
            }
        )
        == "core"
    )


@pytest.mark.asyncio
async def test_unavailable_provider_never_erases_existing_discovery_price(monkeypatch):
    class Client:
        async def __aenter__(self):
            raise RuntimeError("offline")

        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr(public_api, "PublicAPIClient", Client)
    rows = [{"ticker": "ABC", "price": 10}]
    await evidence.refresh_marks(rows, now=NOW)
    assert rows[0]["price"] == 10
    assert "UNAVAILABLE" in rows[0]["mark_refresh_status"]


@pytest.mark.asyncio
async def test_conflicting_price_basis_is_not_graded_as_a_large_gain(monkeypatch):
    coll, _ = configure_grader(monkeypatch, [row(entry_price=1)])
    result = await pnl_tracker.refresh_due_returns()
    assert result["r7"] == 0
    assert coll.rows[0]["return_7d"] is None
    assert coll.rows[0]["return_status"] == "ENTRY_MARK_PRICE_BASIS_REQUIRES_REVIEW"


def test_duplicate_close_dates_are_not_arbitrarily_selected():
    assert (
        pnl_tracker._public_close_book(
            {
                "bars": [
                    {"timestamp": "2026-11-11", "close": 12},
                    {"timestamp": "2026-11-11", "close": 99},
                ]
            }
        )
        == {}
    )


def test_live_red_green_label_requires_a_verified_reclaim_not_just_close_location():
    from services import lottery

    row = {
        "components": {"structure": 10, "gap_surge": 9},
        "red_green_setup": {"version": evidence.VERSION, "qualified": False},
    }
    assert "RED_GREEN" not in lottery.lottery_strategy_fits(
        row, ["STRUCTURE", "MOMENTUM"]
    )
    row["red_green_setup"]["qualified"] = True
    assert "RED_GREEN" in lottery.lottery_strategy_fits(row, ["STRUCTURE", "MOMENTUM"])


@pytest.mark.asyncio
async def test_streamed_rotation_considers_late_rows_without_loading_full_payloads():
    class Cursor:
        def __aiter__(self):
            async def stream():
                for i in range(5000):
                    yield {'ticker': f'X{i}', 'last_return_attempt_at': '2026-12-11'}
                yield {'ticker': 'NEVER_ATTEMPTED'}
            return stream()
        async def to_list(self, _limit):
            raise AssertionError('Must stream instead of materializing history')
    rows = await pnl_tracker._fair_pending(Cursor(), 10)
    assert len(rows) == 10
    assert rows[0]['ticker'] == 'NEVER_ATTEMPTED'


@pytest.mark.asyncio
async def test_fresh_two_sided_quote_can_replace_a_stale_last_trade_mark(monkeypatch):
    class Client:
        def __init__(self, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def quotes(self, symbols):
            return {'quotes': [{'symbol': 'ABC', 'lastPrice': 1, 'lastTimestamp': (NOW-timedelta(hours=2)).isoformat(),
                    'bid': 10, 'ask': 10.2, 'bidTimestamp': NOW.isoformat(), 'askTimestamp': NOW.isoformat()}]}
    monkeypatch.setattr(public_api, 'PublicAPIClient', Client)
    rows = [{'ticker': 'ABC', 'price': 1}]
    await evidence.refresh_marks(rows, now=NOW)
    assert rows[0]['price'] == 10.1
    assert rows[0]['price_source'] == 'public_quote_mid'
    assert rows[0]['mark_refresh_status'] == 'VERIFIED_PUBLIC_MARK'


@pytest.mark.asyncio
async def test_grading_health_has_a_direct_status_record():
    from services import schedule_control
    collection = Collection()
    await pnl_tracker._record_return_refresh(SimpleNamespace(bot_state=collection), {'r7':2, 'r30':1, 'r90':0}, 4)
    record = collection.rows[0]
    assert record['_id'] == 'pnl_return_refresh'
    assert record['horizons_written'] == 3
    source = next(s for s in schedule_control.SOURCES if s.key == 'pnl_refresh')
    assert source.collection == 'bot_state' and source.query == {'_id':'pnl_return_refresh'}
    assert schedule_control._timestamp_from_doc(record,source.timestamp_fields) == record['completed_at']
