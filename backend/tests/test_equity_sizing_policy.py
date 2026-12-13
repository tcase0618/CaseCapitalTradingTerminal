from copy import deepcopy

import pytest

from services import equity_sizing as sizing, portfolio_manager as pm, public_execution


def strong(ticker="CORE"):
    return {"ticker": ticker, "price": 10, "target_blended": 20, "stop_loss": 9,
            "signals": ["GOV_CONTRACT", "INSIDER", "RVOL"], "trade_score": 95,
            "signal_score": 95, "learning_score": 90, "risk": {"score": 20},
            "scanner_family": "CORE", "sector": "Technology"}


def test_fixed_equity_ignores_all_four_percentage_limits_but_not_cash():
    rows = [strong(f"T{i}") for i in range(12)]
    overrides = {"max_position_pct": .0001, "max_single_name_risk_pct": .0001,
                 "max_gross_deployment_pct": .0001, "max_sector_deployment_pct": .0001}
    out = pm.evaluate_rows(rows, equity=64.03, mode="BALANCED", regime={"status": "green"},
                           profile_override=overrides, sizing_policy=sizing.FIXED)
    assert len(out) == 12 and all(r["action"] in {"STARTER", "ACCUMULATE"} and r["allocation_usd"] == 6 for r in out)
    assert sum(r["allocation_usd"] for r in out) == 72
    pm._apply_equity_book_constraints(out, {"broker": "public", "equity": 64.03, "cash_buying_power": 58.37, "positions": []})
    assert sum(r["allocation_usd"] for r in out) == 54
    assert sum(r["action"] in {"STARTER", "ACCUMULATE"} for r in out) == 9
    assert sum(r["action"] == "WATCH" for r in out) == 3


def test_held_position_missing_cash_and_insufficient_cash_still_block():
    for cash, positions in [(5.99, []), (None, []), (100, [{"ticker": "CORE"}])]:
        out = pm.evaluate_rows([strong()], equity=64.03, regime={"status": "green"}, sizing_policy=sizing.FIXED)
        pm._apply_equity_book_constraints(out, {"broker": "public", "equity": 64.03, "cash_buying_power": cash, "positions": positions})
        assert out[0]["action"] == "WATCH" and out[0]["allocation_usd"] == 0


def test_research_default_does_not_change_when_live_policy_enabled(monkeypatch):
    before = pm.evaluate_rows([strong()], equity=64.03, regime={"status": "green"})
    monkeypatch.setenv("EQUITY_SIZING_POLICY", sizing.FIXED)
    assert sizing.live_policy() == sizing.FIXED
    assert pm.evaluate_rows([strong()], equity=64.03, regime={"status": "green"}) == before
    assert sizing.status()["removed_caps"] == ["position", "single_name_stop_risk", "sector", "gross_deployment"]


def test_options_rows_do_not_inherit_live_equity_sizing():
    row = {**strong(), "scanner_family": "OPTIONS", "options": {"preferred_route": "OPTION"}}
    before = pm.evaluate_rows([row], equity=64.03, regime={"status": "green"})[0]
    after = pm.evaluate_rows([row], equity=64.03, regime={"status": "green"}, sizing_policy=sizing.FIXED)[0]
    assert after["allocation_usd"] == before["allocation_usd"]
    assert after["sizing_policy"] == sizing.PROFILE


@pytest.mark.parametrize("price,stop,equity", [(0, 1, 64), (10, 0, 64), (10, 11, 64), (10, 9, 0), (float("nan"), 9, 64)])
def test_invalid_inputs_do_not_receive_fixed_allocation(price, stop, equity):
    assert sizing.fixed_result("STARTER", price, stop, equity)["allocation_usd"] == 0


def test_fixed_sizing_does_not_promote_watch_or_reject():
    for action in ("WATCH", "REJECT"):
        assert sizing.fixed_result(action, 10, 9, 64.03)["allocation_usd"] == 0


def test_stops_and_ratchets_are_unchanged():
    row = strong()
    ordinary = pm.evaluate_rows([deepcopy(row)], equity=1000, regime={"status": "green"})[0]
    fixed = pm.evaluate_rows([deepcopy(row)], equity=1000, regime={"status": "green"}, sizing_policy=sizing.FIXED)[0]
    for key in ("action", "pm_score", "stop", "target", "ratchet_plan", "lifecycle_plan"):
        assert fixed[key] == ordinary[key]


def test_malformed_live_policy_fails_explicitly(monkeypatch):
    monkeypatch.setenv("EQUITY_SIZING_POLICY", "typo")
    with pytest.raises(ValueError): sizing.live_policy()


def test_execution_uses_fixed_budget_and_rejects_invalid_allocations(monkeypatch):
    monkeypatch.setenv("EQUITY_SIZING_POLICY", sizing.FIXED)
    for allocation in (2, 4, 6, 100):
        assert public_execution._allocation({"allocation_usd": allocation}) == 6
    for allocation in (0, -1, None, float("nan"), float("inf")):
        assert public_execution._allocation({"allocation_usd": allocation}) == 0
