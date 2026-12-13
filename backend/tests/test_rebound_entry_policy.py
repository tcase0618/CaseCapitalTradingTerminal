import hashlib
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from services import portfolio_manager as pm, public_execution, rebound_entry_policy as policy
from services import rebound_live_pilot as pilot, strategy_screeners

NOW = datetime(2026, 12, 14, 6, tzinfo=timezone.utc)
CONFIG = {"pilot_id": pilot.PILOT_ID, "enabled": True, "buying_policy_enabled": True,
          "buying_policy_version": policy.VERSION, "starts_at": "2026-12-14T01:00:00+00:00",
          "ends_at": "2026-12-15T05:00:00+00:00"}


def source(ticker="ABC", sid="lottery_serial_runner", price=10.6):
    row = strategy_screeners._base_row(row={"ticker": ticker, "price": price,
        "stop_loss": price * .9, "signals": ["RVOL"], "risk": {"score": 35},
        "discovery_evidence": {"prior_close": price / 1.06, "prior5_return_pct": -15,
            "status": "VERIFIED", "source": "Public_completed_daily_bars", "asof_session": "2026-12-11",
            "observed_at": NOW.isoformat()}}, screener_id=sid, family="LOTTERY",
        lane="DAY2_CONTINUATION" if sid.endswith("day2_continuation") else "SERIAL_RUNNER", score=10)
    return row


def candidate(row, *, now=NOW, cycle="cycle"):
    sid = row["source_scan"]
    return {"source": row, "packet": {**CONFIG, "cycle_id": cycle,
        "classified_at": now.isoformat(),
        "qualifying_strategies": [sid], "qualifying_evidence": [pilot.classify(row, cycle, cycle)]}}


def evaluate(row, choices=None, **kwargs):
    return pm.evaluate_rows(pm._merge_strategy_rows([], [row]), equity=1000, mode="BALANCED",
        regime={"status": "green"}, rebound_candidates=choices, **kwargs)[0]


def test_actual_source_merge_pm_pipeline_promotes_old_watch_not_just_tag():
    row = source()
    before = evaluate(row)
    assert before["action"] in {"WATCH", "REJECT"} and before["allocation_usd"] == 0
    after = evaluate(row, {"ABC": [candidate(row)]})
    assert after["action"] == "STARTER" and after["allocation_usd"] == 6
    assert after["pm_score"] == before["pm_score"]
    assert after["stop"] == before["stop"]
    assert after["ratchet_plan"]["enabled"] and after["ratchet_plan"]["no_capped_tp"]
    assert after["entry_strategy"]["strategy_id"] == "lottery_serial_runner"
    assert after["rebound_entry_policy"]["baseline_merged_pm"]["action"] == before["action"]


@pytest.mark.parametrize("status", ["unknown", "doomsday", "red", "downtrend"])
def test_regime_restrictions_not_bypassed(status):
    row = source()
    result, reason = policy.decision(candidate(row), equity=1000, mode="BALANCED", profile_override={}, regime={"status": status})
    assert result is None and reason


@pytest.mark.parametrize("field,value", [("stop_loss", 0), ("stop_loss", 20), ("price", float("nan"))])
def test_invalid_stop_or_price_not_promoted(field, value):
    row = source()
    row[field] = value
    if field == "stop_loss":
        row["risk"]["stop_loss"] = value
    result, reason = policy.decision(candidate(row), equity=1000, mode="BALANCED", profile_override={}, regime={"status": "green"})
    assert result is None and reason


def test_high_risk_and_options_route_not_promoted():
    row = source()
    row["risk"]["score"] = 80
    result, reason = policy.decision(candidate(row), equity=1000, mode="BALANCED", profile_override={}, regime={"status": "green"})
    assert result is None and reason == "rebound_source_risk_not_acceptable"
    row = source()
    row["options"] = {"preferred_route": "OPTION"}
    result, reason = policy.decision(candidate(row), equity=1000, mode="BALANCED", profile_override={}, regime={"status": "green"})
    assert result is None and reason == "rebound_equity_route_not_authorized"


def test_day2_off_still_blocks_but_valid_serial_overlap_can_buy(monkeypatch):
    monkeypatch.setenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", "false")
    day2, serial = source(sid="lottery_day2_continuation"), source()
    rows = pm._merge_strategy_rows([], [day2, serial])
    out = pm.evaluate_rows(rows, equity=1000, mode="BALANCED", regime={"status": "green"},
        rebound_candidates={"ABC": [candidate(day2), candidate(serial)]})[0]
    assert out["action"] == "STARTER"
    assert public_execution._strategy_attribution(out)["strategy_id"] == "lottery_serial_runner"
    assert public_execution._day2_entry_gate(out) == (True, None)
    result, reason = policy.decision(candidate(day2), equity=1000, mode="BALANCED", profile_override={}, regime={"status": "green"})
    assert result is None and reason == "lottery_day2_shadow_until_edge_proven"


def test_no_daily_count_cap_but_shared_portfolio_and_cash_caps_remain():
    rows = [source(ticker=f"T{i}") for i in range(8)]
    choices = {r["ticker"]: [candidate(r)] for r in rows}
    out = pm.evaluate_rows(rows, equity=1000, regime={"status": "green"}, rebound_candidates=choices)
    assert sum(r["action"] == "STARTER" for r in out) == 8
    book = {"broker": "public", "cash_buying_power": 12, "positions": [], "equity": 1000}
    pm._apply_equity_book_constraints(out, book)
    assert sum(r["action"] == "STARTER" for r in out) == 2
    constrained = pm.evaluate_rows(rows, equity=1000, regime={"status": "green"}, rebound_candidates=choices,
        profile_override={"max_gross_deployment_pct": .01})
    assert sum(r["allocation_usd"] for r in constrained) == 6


@pytest.mark.asyncio
async def test_candidates_require_enabled_policy_current_verified_evidence_and_first_cycle(monkeypatch):
    row = source()
    cfg = deepcopy(CONFIG)
    key = hashlib.sha256(b"lottery_serial_runner|ABC").hexdigest()[:32]
    registry = [{"_id": key, "first_cycle_id": "cycle"}]
    async def state(query, projection):
        return cfg if query["_id"] == "rebound_live_pilot" else {"complete": True}
    db = SimpleNamespace(bot_state=SimpleNamespace(find_one=state),
        strategy_first_seen=SimpleNamespace(find=lambda *args: SimpleNamespace(to_list=AsyncMock(return_value=registry))))
    monkeypatch.setattr(policy, "get_db", lambda: db)
    entries, status = await policy.candidates([row], cycle_id="cycle", now=NOW)
    assert entries["ABC"] and status["enabled"]
    for bad in [{**row, "read_only": True}, {**row, "pm_routable": False},
                {**row, "discovery_evidence": {**row["discovery_evidence"], "status": "PRICE_BASIS_REQUIRES_REVIEW"}},
                {**row, "discovery_evidence": {**row["discovery_evidence"], "asof_session": "2026-12-10"}},
                {**row, "discovery_evidence": {**row["discovery_evidence"], "observed_at": (NOW+timedelta(hours=1)).isoformat()}}]:
        assert (await policy.candidates([bad], cycle_id="cycle", now=NOW))[0] == {}
    cached = {**row, "discovery_evidence": {**row["discovery_evidence"], "observed_at": (NOW-timedelta(hours=48)).isoformat()}}
    assert (await policy.candidates([cached], cycle_id="cycle", now=NOW))[0]["ABC"]
    assert (await policy.candidates([row], cycle_id="other-cycle", now=NOW))[0] == {}
    cfg["buying_policy_enabled"] = False
    assert (await policy.candidates([row], cycle_id="cycle", now=NOW))[0] == {}


@pytest.mark.asyncio
async def test_final_rebound_condition_cycle_and_live_disable_rechecked(monkeypatch):
    cfg = deepcopy(CONFIG)
    monkeypatch.setattr(policy, "get_db", lambda: SimpleNamespace(bot_state=SimpleNamespace(find_one=AsyncMock(side_effect=lambda *args: cfg))))
    row = evaluate(source(), {"ABC": [candidate(source())]})
    assert (await policy.validate_submission(row, 10.6, cycle_id="cycle", now=NOW))[0]
    assert not (await policy.validate_submission(row, 10.4, cycle_id="cycle", now=NOW))[0]
    assert not (await policy.validate_submission(row, 10.6, cycle_id="wrong", now=NOW))[0]
    assert not (await policy.validate_submission(row, 10.6, cycle_id="cycle", now=NOW+timedelta(minutes=21)))[0]
    cfg["buying_policy_enabled"] = False
    assert not (await policy.validate_submission(row, 10.6, cycle_id="cycle", now=NOW))[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("session,enabled,risk_allowed,quote_price,expected,sid,day2_scope", [
    ("CORE", True, True, 3.18, 1, "lottery_serial_runner", False),
    ("TWENTY_FOUR_HOURS", True, True, 3.18, 1, "lottery_serial_runner", False),
    ("CORE", False, True, 3.18, 0, "lottery_serial_runner", False),
    ("CORE", True, False, 3.18, 0, "lottery_serial_runner", False),
    ("CORE", True, True, 3.1, 0, "lottery_serial_runner", False),
    ("CORE", True, True, 3.18, 1, "lottery_day2_continuation", True),
    ("TWENTY_FOUR_HOURS", True, True, 3.18, 1, "lottery_day2_continuation", True),
    ("CORE", True, True, 3.18, 0, "lottery_day2_continuation", False),
    ("CORE", True, False, 3.18, 0, "lottery_day2_continuation", True),
    ("CORE", True, True, 3.1, 0, "lottery_day2_continuation", True),
])
async def test_real_pm_plan_to_executor_new_policy_buys_old_watch_and_keeps_safety(
    monkeypatch, session, enabled, risk_allowed, quote_price, expected, sid, day2_scope
):
    from services import discovery_evidence, pm_rules, trade_floor, trading_halts
    now = datetime.now(timezone.utc)
    row = source(price=3.18, sid=sid)
    monkeypatch.setenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", "false")
    row["discovery_evidence"].update(observed_at=now.isoformat(), asof_session=[
        s["day"] for s in discovery_evidence.sessions_for(now.date().isoformat()) if s["close"] < now][-1])
    cfg = {**CONFIG, "starts_at": (now-timedelta(hours=1)).isoformat(),
           "ends_at": (now+timedelta(hours=1)).isoformat(), "buying_policy_enabled": enabled,
           "day2_rebounds_enabled": day2_scope}
    key = hashlib.sha256(f"{sid}|ABC".encode()).hexdigest()[:32]
    async def state(query, projection):
        return cfg if query["_id"] == "rebound_live_pilot" else {"complete": True}
    insert = AsyncMock()
    db = SimpleNamespace(bot_state=SimpleNamespace(find_one=state),
        strategy_first_seen=SimpleNamespace(find=lambda *args: SimpleNamespace(to_list=AsyncMock(return_value=[{"_id": key, "first_cycle_id": "cycle"}]))),
        rebound_live_opportunities=SimpleNamespace(update_one=AsyncMock()),
        tf_trades=SimpleNamespace(insert_one=insert))
    monkeypatch.setattr(policy, "get_db", lambda: db)
    monkeypatch.setattr(pilot, "get_db", lambda: db)
    monkeypatch.setattr(pm, "get_db", lambda: db)
    monkeypatch.setattr(public_execution, "get_db", lambda: db)
    monkeypatch.setattr(pm, "_equity_book_context", AsyncMock(return_value={"broker": "public", "equity": 1000,
        "cash_buying_power": 24, "positions": [], "read_ok": True}))
    monkeypatch.setattr(trade_floor, "regime_status", AsyncMock(return_value={"status": "green", "halt_new_entries": False}))
    monkeypatch.setattr(pm_rules, "get_ruleset", AsyncMock(return_value={"ruleset_id": "test"}))
    monkeypatch.setattr(pm_rules, "profile_override_for", AsyncMock(return_value={}))
    baseline = pm.evaluate_rows(pm._merge_strategy_rows([], [row]), equity=1000, regime={"status": "green"})[0]
    assert baseline["action"] in {"WATCH", "REJECT"}
    plan = await pm.latest_portfolio_plan(scan={"results": [], "cycle_id": "cycle", "finished_at": now.isoformat()},
        strategy_payload={"rows": [row]})
    recommendation = plan["recommendations"][0]
    policy_allowed = enabled and (sid != "lottery_day2_continuation" or day2_scope)
    assert recommendation["action"] == ("STARTER" if policy_allowed else baseline["action"])
    await pilot.prepare([row], plan["recommendations"], cycle_id="cycle", now=now)
    submitted = AsyncMock(return_value={"order": {"orderId": "order-1"}, "preflight": {"orderValue": 6}})
    class Client:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_):
            return None
        portfolio = AsyncMock(return_value={"positions": [], "buyingPower": {"cashOnlyBuyingPower": 24}})
        accounts = AsyncMock(return_value={"accounts": [{"accountId": "acct", "tradePermissions": "FULL"}]})
        async def quotes(self, symbols):
            return {"quotes": [{"symbol": "ABC", "bid": quote_price-.01, "ask": quote_price,
                                "quoteTime": datetime.now(timezone.utc).isoformat()}]}
        submit_equity_order = submitted
    monkeypatch.setattr(public_execution.public_api, "PublicAPIClient", lambda **kwargs: Client())
    monkeypatch.setattr(public_execution.public_api, "config", lambda: SimpleNamespace(account_id="acct"))
    monkeypatch.setattr(public_execution, "enabled", lambda: True)
    monkeypatch.setattr(public_execution, "reconciliation_health", AsyncMock(return_value={"ok": True, "entry_ok": True}))
    monkeypatch.setattr(public_execution.execution_safety, "add_risk_allowed", AsyncMock(return_value=(risk_allowed, {"reason": "operator_halt"})))
    monkeypatch.setattr(public_execution.execution_safety, "claim_execution_intent", AsyncMock(return_value={"ok": True}))
    monkeypatch.setattr(public_execution.execution_safety, "mark_execution_intent", AsyncMock())
    monkeypatch.setattr(public_execution, "log_activity", AsyncMock())
    monkeypatch.setattr(public_execution, "_public_session_now", lambda: session)
    monkeypatch.setattr(trading_halts, "fetch_halts", AsyncMock(return_value={"ok": True, "halts": []}))
    result = await public_execution.execute_pm_equity(plan["recommendations"], cycle_id="cycle")
    assert len(result["executed"]) == expected
    assert submitted.await_count == expected and insert.await_count == expected
    if expected:
        trade = insert.call_args.args[0]
        assert trade["rebound_entry_policy"]["version"] == policy.VERSION
        assert trade["rebound_entry_policy"]["baseline_merged_pm"]["action"] in {"WATCH", "REJECT"}
        assert trade["rebound_pilot"]["qualifying_strategies"] == [sid]
        assert trade["rebound_entry_policy"]["day2_rebound_authorized"] is (sid == "lottery_day2_continuation")
        assert trade["pm_ratchet_plan"]["enabled"] and trade["pm_ratchet_plan"]["no_capped_tp"]
        assert submitted.call_args.kwargs["session"] == session
        if session == "TWENTY_FOUR_HOURS":
            assert submitted.call_args.kwargs["quantity"] == 1 and submitted.call_args.kwargs["amount"] is None
        else:
            assert submitted.call_args.kwargs["amount"] == 6
    if enabled and risk_allowed and quote_price < 3.15:
        assert result["rejected"][0]["reason"] == "rebound_conditions_no_longer_met"


def day2_decision():
    row = source(sid="lottery_day2_continuation")
    choice = candidate(row)
    choice["packet"]["day2_rebounds_enabled"] = True
    return evaluate(row, {"ABC": [choice]})


def test_day2_exception_is_scoped_and_does_not_enable_ordinary_day2(monkeypatch):
    monkeypatch.setenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", "false")
    row = day2_decision()
    assert row["action"] == "STARTER" and row["allocation_usd"] == 6
    assert row["pm_score"] < 60  # The explicit rebound policy replaces this old statistical bar.
    assert public_execution._day2_entry_gate(row) == (True, None)
    for field in ("rebound_entry_policy", "rebound_pilot", "entry_strategy", "strategy_approvals"):
        incomplete = deepcopy(row)
        incomplete.pop(field)
        assert public_execution._day2_entry_gate(incomplete)[0] is False
    ordinary = deepcopy(row)
    ordinary.pop("rebound_entry_policy")
    assert public_execution._day2_entry_gate(ordinary) == (False, "lottery_day2_shadow_until_edge_proven")


@pytest.mark.asyncio
async def test_day2_authority_revoked_between_pm_and_submit_fails_closed(monkeypatch):
    monkeypatch.setenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", "false")
    row = day2_decision()
    cfg = {**CONFIG, "day2_rebounds_enabled": True}
    monkeypatch.setattr(policy, "get_db", lambda: SimpleNamespace(bot_state=SimpleNamespace(find_one=AsyncMock(side_effect=lambda *args: cfg))))
    assert (await policy.validate_submission(row, 10.6, cycle_id="cycle", now=NOW))[0]
    cfg["day2_rebounds_enabled"] = False
    assert await policy.validate_submission(row, 10.6, cycle_id="cycle", now=NOW) == (False, "day2_rebound_pilot_not_authorized")
    cfg["day2_rebounds_enabled"] = "true"
    assert not (await policy.validate_submission(row, 10.6, cycle_id="cycle", now=NOW))[0]


def test_experimental_fills_do_not_train_baseline_weights_but_pnl_is_reportable():
    trade = {"ticker": "ABC", "status": "CLOSED", "broker_exit_verified": True,
             "accounting_verified": True, "realized_pl_pct": 10, "realized_pnl": .6,
             "strategy_id": "lottery_serial_runner", "rebound_entry_policy": {"version": policy.VERSION}}
    normalized = public_execution._public_learning_record(trade)
    assert not normalized["learning_eligible"] and not normalized["exit_learning_eligible"]
    assert normalized["learning_exclusion_reason"] == "experimental_rebound_separate_cohort"
    assert pilot.verified_outcome(trade)["realized_pnl"] == .6
