from copy import deepcopy
import hashlib
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from services import rebound_live_pilot as pilot

NOW = datetime(2026, 12, 14, 6, tzinfo=timezone.utc)
CONFIG = {"pilot_id": pilot.PILOT_ID, "enabled": True,
          "starts_at": "2026-12-14T05:00:00+00:00", "ends_at": "2026-12-15T05:00:00+00:00"}


def source(ticker="ABC", sid="lottery_serial_runner"):
    return {"ticker": ticker, "source_scan": sid, "price": 10.6,
            "scanner_family": "LOTTERY", "pm_routable": True,
            "discovery_evidence": {"prior_close": 10, "prior5_return_pct": -15}}


def packet():
    item = pilot.classify(source(), "cycle", "cycle")
    return {**CONFIG, "qualifying_evidence": [item]}


def test_window_explicit_opt_in_and_expires():
    assert not pilot.active({}, NOW)
    assert pilot.active(CONFIG, NOW)
    assert not pilot.active(CONFIG, datetime(2026, 12, 15, 5, tzinfo=timezone.utc))
    assert not pilot.active({**CONFIG, "enabled": "true"}, NOW)
    assert not pilot.active({**CONFIG, "ends_at": "bad"}, NOW)


def test_first_seen_must_match_cycle():
    assert pilot.classify(source(), None, "cycle")["protocol"]["first_rebound"]["matched"] is False
    assert pilot.classify(source(), "old", "cycle")["protocol"]["first_rebound"]["matched"] is False
    assert pilot.classify(source(), "cycle", "cycle")["protocol"]["first_rebound"]["matched"] is True


@pytest.mark.parametrize("sid", ["options_breakout_call", "sec_filings", "CORE"])
def test_no_unapproved_strategy_in_pilot(sid):
    assert pilot.classify(source(sid=sid), "cycle", "cycle") is None


def test_missing_inputs_read_only_and_short_do_not_qualify():
    assert pilot.classify({**source(), "read_only": True}, "cycle", "cycle") is None
    assert pilot.classify({**source(), "direction": "BEARISH"}, "cycle", "cycle") is None
    row = source()
    row["discovery_evidence"] = {}
    assert pilot.classify(row, "cycle", "cycle")["protocol"]["first_rebound"]["matched"] is None


def test_quote_recheck_does_not_label_expired_or_faded_rebound():
    assert pilot.at_submission(packet(), 10.6, now=NOW)["qualifying_strategies"] == ["lottery_serial_runner"]
    assert pilot.at_submission(packet(), 10.4, now=NOW) == {}
    assert pilot.at_submission(packet(), 10.6, now=datetime(2026, 12, 16, tzinfo=timezone.utc)) == {}
    assert pilot.at_submission(packet(), float("nan"), now=NOW) == {}


@pytest.mark.asyncio
async def test_prepare_no_count_cap_deduplicates_and_never_promotes_watch(monkeypatch):
    async def state(query, projection):
        return CONFIG if query["_id"] == "rebound_live_pilot" else {"complete": True}
    write = AsyncMock()
    registry = [{"_id": hashlib.sha256(f"{sid}|{i}".encode()).hexdigest()[:32], "first_cycle_id": "cycle"}
                for sid in ("lottery_serial_runner", "lottery_supernova") for i in range(8)]
    db = SimpleNamespace(bot_state=SimpleNamespace(find_one=state),
                         strategy_first_seen=SimpleNamespace(find=lambda *args: SimpleNamespace(to_list=AsyncMock(return_value=registry))),
                         rebound_live_opportunities=SimpleNamespace(update_one=write))
    monkeypatch.setattr(pilot, "get_db", lambda: db)
    rows = [source(ticker=str(i)) for i in range(8)]
    rows.append(source(ticker="0", sid="lottery_supernova"))
    pm = [{"ticker": str(i), "action": "WATCH" if i == 0 else "STARTER",
           "allocation_usd": 0 if i == 0 else 6, "ratchet_plan": {"enabled": i != 0}} for i in range(8)]
    before = deepcopy(pm)
    result = await pilot.prepare(rows, pm, cycle_id="cycle", now=NOW)
    assert result["qualified_unique_tickers"] == 8 and result["entry_count_cap"] is None
    assert write.await_count == 8
    assert pm[0]["rebound_pilot"]["qualifying_strategies"] == ["lottery_serial_runner", "lottery_supernova"]
    for old, row in zip(before, pm):
        assert {k: v for k, v in row.items() if k != "rebound_pilot"} == old


@pytest.mark.asyncio
async def test_missing_seed_keeps_orders_unchanged(monkeypatch):
    state = AsyncMock(side_effect=[CONFIG, {}])
    monkeypatch.setattr(pilot, "get_db", lambda: SimpleNamespace(bot_state=SimpleNamespace(find_one=state)))
    rows = [{"ticker": "ABC", "action": "STARTER", "allocation_usd": 6}]
    before = deepcopy(rows)
    result = await pilot.prepare([source()], rows, cycle_id="cycle", now=NOW)
    assert result["status"] == "FIRST_SEEN_HISTORY_UNAVAILABLE" and rows == before


@pytest.mark.asyncio
async def test_submission_tracking_is_not_fill_or_pnl(monkeypatch):
    write = AsyncMock()
    monkeypatch.setattr(pilot, "get_db", lambda: SimpleNamespace(rebound_live_opportunities=SimpleNamespace(update_one=write)))
    await pilot.record_execution([{"ticker": "ABC", "action": "STARTER", "rebound_pilot": packet()}],
        {"executed": [{"ticker": "ABC", "order_id": "real-id", "rebound_pilot": packet()}]}, cycle_id="cycle")
    saved = write.call_args.args[1]["$set"]
    assert saved["status"] == "SUBMITTED_NOT_FILL_VERIFIED" and saved["pilot_at_submission"]
    assert "realized_pnl" not in saved


def test_open_or_unverified_close_is_never_realized_profit():
    for status in ("OPEN", "CLOSED"):
        result = pilot.verified_outcome({"ticker": "ABC", "status": status, "realized_pnl": 100,
                                         "realized_pl_pct": 100, "broker_exit_verified": False})
        assert result["realized_pnl"] is None and result["outcome_verified"] is False


def test_realized_requires_explicit_verified_cost_basis_and_amount():
    trade = {"ticker": "ABC", "status": "CLOSED", "broker_exit_verified": True,
             "realized_pl_pct": 10, "realized_pnl": 0.6}
    assert pilot.verified_outcome(trade)["outcome_verified"] is False
    trade["accounting_verified"] = True
    assert pilot.verified_outcome(trade)["realized_pnl"] == 0.6
    del trade["realized_pnl"]
    assert pilot.verified_outcome(trade)["outcome_verified"] is False
