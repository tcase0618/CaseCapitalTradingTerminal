from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from services import day2_setup as day2, lottery, portfolio_manager as pm, public_execution as execution, strategy_screeners


NOW = datetime(2026, 12, 11, 15, tzinfo=timezone.utc)
SESSIONS = [
    {"day": "2026-12-09", "close": datetime(2026, 12, 9, 21, tzinfo=timezone.utc)},
    {"day": "2026-12-10", "close": datetime(2026, 12, 10, 21, tzinfo=timezone.utc)},
    {"day": "2026-12-11", "close": datetime(2026, 12, 11, 21, tzinfo=timezone.utc)},
]
BOOK = {
    "2026-12-09": {"open": 9, "low": 8, "high": 11, "close": 10},
    "2026-12-10": {"open": 10, "low": 10, "high": 12, "close": 12},
}


def mark(**extra):
    return {"ticker": "ABC", "price": 13, "price_timestamp": NOW.isoformat(),
            "signal_groups": ["MOMENTUM", "VOLUME"], "components": {"gap_surge": 13, "rvol": 9}, **extra}


def test_day2_requires_prior_run_not_generic_momentum_and_volume():
    row = mark()
    assert "DAY2_CONTINUATION" not in lottery.lottery_strategy_fits(row)
    row["day2_setup"] = day2.classify(row, BOOK, NOW, SESSIONS)
    assert row["day2_setup"]["qualified"]
    assert "DAY2_CONTINUATION" in lottery.lottery_strategy_fits(row)
    assert "SUPERNOVA" in lottery.lottery_strategy_fits(row)


@pytest.mark.parametrize("mutation,reason", [
    ({"price": 11}, "not_holding_prior_close"),
    ({"price_timestamp": None}, "continuation_session_mark_unverified"),
    ({"price_timestamp": "2026-12-10T20:00:00Z"}, "continuation_session_mark_unverified"),
    ({"price_timestamp": "2026-12-11T16:00:00Z"}, "continuation_session_mark_unverified"),
    ({"reverse_split_30d": True}, "corporate_action_requires_adjustment"),
])
def test_day2_does_not_confirm_unknown_or_wrong_session_marks(mutation, reason):
    result = day2.classify(mark(**mutation), BOOK, NOW, SESSIONS)
    assert result["qualified"] is False and result["reason"] == reason


def test_prior_session_must_be_exact_and_completed():
    assert not day2.classify(mark(), {"2026-12-09": BOOK["2026-12-09"]}, NOW, SESSIONS)["qualified"]
    book = deepcopy(BOOK)
    book["2026-12-10"]["close"] = 10.5
    assert day2.classify(mark(), book, NOW, SESSIONS)["reason"] == "prior_session_not_a_retained_runner"
    book["2026-12-10"] = {"open": 10, "high": 20, "low": 10, "close": 12}
    assert not day2.classify(mark(), book, NOW, SESSIONS)["qualified"]


def test_calendar_uses_previous_session_across_weekend_and_holiday():
    sessions = [
        {"day": "2026-11-25", "close": datetime(2026, 11, 25, 21, tzinfo=timezone.utc)},
        {"day": "2026-11-27", "close": datetime(2026, 11, 27, 18, tzinfo=timezone.utc)},
        {"day": "2026-11-30", "close": datetime(2026, 11, 30, 21, tzinfo=timezone.utc)},
    ]
    ctx = day2.context(datetime(2026, 11, 30, 1, tzinfo=timezone.utc), sessions)
    assert [s["day"] for s in ctx] == ["2026-11-30", "2026-11-27", "2026-11-25"]
    real = day2.sessions_for("2026-11-30")
    assert [s["day"] for s in day2.context(datetime(2026, 11, 30, 15, tzinfo=timezone.utc), real)] == ["2026-11-30", "2026-11-27", "2026-11-25"]


def test_incomplete_and_duplicate_daily_bars_never_confirm_day2():
    bar = {"timestamp": "2026-12-10T00:00:00Z", **BOOK["2026-12-10"]}
    assert day2.completed_bars({"bars": [bar, bar]}, NOW, SESSIONS) == {}
    assert day2.completed_bars({"bars": [{**bar, "timestamp": "2026-12-11T00:00:00Z"}]}, NOW, SESSIONS) == {}


def source(lane, *, score=90, target=16, read_only=False):
    raw = {"ticker": "ABC", "price": 10, "stop_loss": 9, "prior_high": target,
           "signals": ["MOMENTUM", "VOLUME", "ATTENTION"], "signal_groups": ["MOMENTUM", "VOLUME", "ATTENTION"],
           "components": {"gap_surge": 13, "rvol": 9}, "risk": {"score": 30}}
    return strategy_screeners._base_row(row=raw, screener_id=f"lottery_{lane.lower()}",
                                       family="LOTTERY", lane=lane, score=score, read_only=read_only)


def pipeline(sources, core=None, **kwargs):
    merged = pm._merge_strategy_rows(core or [], sources)
    return pm.evaluate_rows(merged, equity=100, mode="BALANCED", regime={"status": "green"}, **kwargs)[0]


def test_independent_alternative_replaces_day2_contract_and_keeps_labels(monkeypatch):
    monkeypatch.delenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", raising=False)
    a, b = source("DAY2_CONTINUATION", target=20), source("SUPERNOVA", target=15)
    original = deepcopy([a, b])
    row = pipeline([a, b])
    assert row["action"] in {"STARTER", "ACCUMULATE"}
    assert row["entry_strategy"]["strategy_id"] == "lottery_supernova"
    assert row["target"] == 15
    assert row["stop"] == 9
    assert {v["lane"] for v in row["strategy_views"]} == {"DAY2_CONTINUATION", "SUPERNOVA"}
    assert execution._day2_entry_gate(row) == (True, None)
    attribution = execution._strategy_attribution(row)
    assert attribution["strategy_id"] == "lottery_supernova"
    assert "DAY2_CONTINUATION" in attribution["strategy_lanes"]
    assert [a, b] == original


@pytest.mark.parametrize("kind", ["weak", "read_only", "bad_rr"])
def test_incidental_or_unapproved_alternative_cannot_bypass_gate(monkeypatch, kind):
    monkeypatch.delenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", raising=False)
    alternative = source("SUPERNOVA", score=5 if kind == "weak" else 90,
                         read_only=kind == "read_only", target=10.1 if kind == "bad_rr" else 15)
    row = pipeline([source("DAY2_CONTINUATION"), alternative])
    assert not row.get("entry_strategy")
    assert execution._day2_entry_gate(row) == (False, "lottery_day2_shadow_until_edge_proven")


def test_day2_only_still_shadow_and_forged_metadata_cannot_bypass(monkeypatch):
    monkeypatch.delenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", raising=False)
    row = pipeline([source("DAY2_CONTINUATION")])
    assert execution._day2_entry_gate(row)[0] is False
    row["entry_strategy"] = {"strategy_id": "CORE", "approved": True, "equity_route": True}
    assert execution._day2_entry_gate(row)[0] is False


def test_failed_regime_and_zero_equity_never_authorize_an_alternative():
    merged = pm._merge_strategy_rows([], [source("DAY2_CONTINUATION"), source("SUPERNOVA")])
    for equity, regime in [(100, {"status": "unknown"}), (0, {"status": "green"})]:
        row = pm.evaluate_rows(merged, equity=equity, regime=regime)[0]
        assert not row.get("entry_strategy")


def test_valid_core_thesis_is_not_reclassified_by_a_day2_overlay(monkeypatch):
    monkeypatch.delenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", raising=False)
    core = {"ticker": "ABC", "price": 10, "stop_loss": 9, "target_blended": 17,
            "signal_score": 14, "trade_score": 80, "signals": ["CONTRACT_SURGE", "INSIDER", "RVOL"],
            "risk": {"score": 20}, "source_scan": "CORE", "scanner_family": "CORE"}
    row = pipeline([source("DAY2_CONTINUATION")], core=[core])
    assert row["entry_strategy"]["family"] == "CORE"
    assert execution._strategy_attribution(row)["scanner_family"] == "CORE"
    assert pm._is_lottery_row(row) is False
    assert execution._day2_entry_gate(row) == (True, None)


def test_options_or_research_only_labels_cannot_authorize_public_equity(monkeypatch):
    monkeypatch.delenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", raising=False)
    options = source("SUPERNOVA")
    options["scanner_family"] = options["strategy_scanner"]["family"] = "OPTIONS"
    options["source_scan"] = options["strategy_scanner"]["screener_id"] = "options_breakout_call"
    row = pipeline([source("DAY2_CONTINUATION"), options])
    assert not row.get("entry_strategy")
    assert execution._day2_entry_gate(row)[0] is False


def test_source_order_does_not_choose_the_execution_thesis():
    a, b = source("DAY2_CONTINUATION", target=20), source("SUPERNOVA", target=15)
    forward, reverse = pipeline([a, b]), pipeline([b, a])
    for key in ("target", "stop", "pm_score", "action", "entry_strategy", "lifecycle_plan"):
        assert forward[key] == reverse[key], key


@pytest.mark.asyncio
@pytest.mark.parametrize("blocker", [None, "stale", "halt", "cash", "reconciliation", "kill_switch"])
async def test_real_pm_overlap_through_stubbed_execution_preserves_other_controls(monkeypatch, blocker):
    from datetime import timedelta
    from unittest.mock import AsyncMock
    class Client:
        def __init__(self): self.submitted = []
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def accounts(self):
            return {"accounts": [{"accountId": "test-account", "tradePermissions": "FULL"}]}
        async def portfolio(self):
            return {"positions": [], "buyingPower": {"cashOnlyBuyingPower": "0" if blocker == "cash" else "100"}}
        async def quotes(self, symbols):
            now = datetime.now(timezone.utc)
            stamp = now - timedelta(hours=2) if blocker == "stale" else now
            return {"quotes": [{"symbol": "ABC", "bid": 9.99, "ask": 10.01, "quoteTime": stamp.isoformat()}]}
        async def submit_equity_order(self, **kwargs):
            self.submitted.append(kwargs)
            return {"preflight": {"orderValue": "6"}, "order": {"orderId": "test-order"}}
    client, stored = Client(), []
    async def insert(doc): stored.append(doc)
    monkeypatch.setattr(execution.public_api, "PublicAPIClient", lambda **kw: client)
    monkeypatch.setattr(execution.public_api, "config", lambda: SimpleNamespace(account_id="test-account"))
    monkeypatch.setattr(execution, "enabled", lambda: True)
    monkeypatch.setattr(execution, "get_db", lambda: SimpleNamespace(tf_trades=SimpleNamespace(insert_one=insert)))
    monkeypatch.setattr(execution, "reconciliation_health", AsyncMock(return_value={"ok": blocker != "reconciliation"}))
    monkeypatch.setattr(execution.execution_safety, "add_risk_allowed", AsyncMock(return_value=(blocker != "kill_switch", {"reason": "operator_halt"})))
    monkeypatch.setattr(execution.execution_safety, "claim_execution_intent", AsyncMock(return_value={"ok": True}))
    monkeypatch.setattr(execution.execution_safety, "mark_execution_intent", AsyncMock())
    monkeypatch.setattr(execution, "log_activity", AsyncMock())
    monkeypatch.setattr(execution, "_public_session_now", lambda: "CORE")
    monkeypatch.setattr("services.trading_halts.fetch_halts", AsyncMock(return_value={"ok": True, "halts": [{"symbol": "ABC", "active": True}] if blocker == "halt" else []}))
    monkeypatch.delenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", raising=False)
    row = pipeline([source("DAY2_CONTINUATION"), source("SUPERNOVA", target=15)])
    result = await execution.execute_pm_equity([row], cycle_id="offline-overlap-test")
    if blocker:
        assert not client.submitted
        assert not result.get("executed")
    else:
        assert len(client.submitted) == 1 and len(result["executed"]) == 1
        assert stored[0]["strategy_id"] == "lottery_supernova"
        assert stored[0]["structural_target"] == 15
        assert stored[0]["entry_decision"]["strategy"]["entry_strategy"]["approved"]


def test_stored_old_day2_fit_is_recomputed_not_reused():
    raw = mark(score=90, eligible=True, strategy_fits=["DAY2_CONTINUATION"])
    rows = strategy_screeners._lottery_family_rows([raw])
    assert all(row["source_scan"] != "lottery_day2_continuation" for row in rows)
    assert any(row["source_scan"] == "lottery_supernova" for row in rows)


@pytest.mark.asyncio
async def test_history_enrichment_reuses_exact_session_cache(monkeypatch):
    from services import db, public_api
    cache, calls = {}, []
    class Collection:
        async def find_one(self, query, projection):
            return cache.get(query["_id"])
        async def update_one(self, query, update, upsert):
            cache[query["_id"]] = update["$set"]
    class Client:
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def bars(self, ticker, days):
            calls.append(ticker)
            return {"bars": [{"timestamp": date, **bar} for date, bar in BOOK.items()]}
    monkeypatch.setattr(day2, "sessions_for", lambda day: SESSIONS)
    monkeypatch.setattr(db, "get_db", lambda: SimpleNamespace(bot_state=Collection()))
    monkeypatch.setattr(public_api, "PublicAPIClient", Client)
    for _ in range(2):
        row = mark()
        await day2.enrich([row], now=NOW)
        assert row["day2_setup"]["qualified"] is True
    assert calls == ["ABC"]
    assert len(cache["day2_bars:ABC"]["bars"]) == 2


@pytest.mark.asyncio
async def test_calendar_failure_does_not_remove_other_lottery_strategies(monkeypatch):
    def fail(_day): raise RuntimeError("calendar unavailable")
    monkeypatch.setattr(day2, "sessions_for", fail)
    row = mark()
    await day2.enrich([row], now=NOW)
    assert row["day2_setup"]["status"] == "UNVERIFIED"
    assert "DAY2_CONTINUATION" not in lottery.lottery_strategy_fits(row)
    assert "SUPERNOVA" in lottery.lottery_strategy_fits(row)


@pytest.mark.asyncio
async def test_public_history_failure_does_not_reuse_stale_session_cache(monkeypatch):
    from services import db, public_api
    class Collection:
        async def find_one(self, query, projection):
            return {"prior_session": "2026-12-09", "bars": BOOK}
        async def update_one(self, *args, **kwargs):
            raise AssertionError("do not cache failures")
    class Client:
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
        async def bars(self, *args, **kwargs): raise TimeoutError("provider unavailable")
    monkeypatch.setattr(day2, "sessions_for", lambda day: SESSIONS)
    monkeypatch.setattr(db, "get_db", lambda: SimpleNamespace(bot_state=Collection()))
    monkeypatch.setattr(public_api, "PublicAPIClient", Client)
    row = mark()
    await day2.enrich([row], now=NOW)
    assert row["day2_setup"]["qualified"] is False
    assert "SUPERNOVA" in lottery.lottery_strategy_fits(row)
