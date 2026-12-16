from services import execution_funnel


def _pm(ticker: str, action: str = "STARTER", **extra):
    row = {"ticker": ticker, "action": action, "source_scan": "lottery_day2_continuation", "scanner_family": "LOTTERY", "pm_score": 80, "allocation_usd": 4}
    row.update(extra)
    return row


def test_equity_rejection_is_visible_as_one_terminal_state():
    payload = execution_funnel.build_cycle(
        cycle_id="cycle-1", pm_recommendations=[_pm("AAA")],
        equity_execution={"skipped": False, "rejected": [{"ticker": "AAA", "reason": "public_final_quote_stale_or_unverifiable"}]},
        options_payload={}, options_execution={}, observed_at="2026-09-17T14:00:00Z",
    )
    event = payload["events"][0]
    assert event["terminal_state"] == "EQUITY_BLOCKED"
    assert event["terminal_reason"] == "public_final_quote_stale_or_unverifiable"
    assert payload["summary"]["pm_approved"] == 1


def test_options_contract_blockers_are_not_lost_after_pm_approval():
    payload = execution_funnel.build_cycle(
        cycle_id="cycle-2", pm_recommendations=[_pm("OPT", preferred_route="OPTION")], equity_execution={},
        options_payload={"candidates": [{"ticker": "OPT", "route": "OPTION", "blocked_reasons": ["spread too wide", "open interest too low"]}]},
        options_execution={"skipped": True, "reason": "options_execution_disabled"}, observed_at="2026-09-17T14:00:00Z",
    )
    event = payload["events"][0]
    assert event["terminal_state"] == "OPTIONS_NOT_READY"
    assert "spread too wide" in event["terminal_reason"]


def test_order_submission_is_distinct_from_pm_approval_and_nonapproval():
    payload = execution_funnel.build_cycle(
        cycle_id="cycle-3", pm_recommendations=[_pm("BUY"), _pm("WATCH", action="WATCH")],
        equity_execution={"executed": [{"ticker": "BUY", "order_id": "broker-order"}]}, options_payload={}, options_execution={}, observed_at="2026-09-17T14:00:00Z",
    )
    states = {row["ticker"]: row["terminal_state"] for row in payload["events"]}
    assert states == {"BUY": "ORDER_SUBMITTED", "WATCH": "PM_NOT_APPROVED"}


def test_strategy_counts_keep_discovery_separate_from_selected_order():
    sid = "lottery_signal_confluence"
    result = execution_funnel.build_cycle(
        cycle_id="cycle-4", pm_recommendations=[_pm("ABC", source_scan=sid)],
        discovery_rows=[
            {"ticker": "ABC"}, {"ticker": "ABC"},
            {"ticker": "ABC", "source_scan": sid, "pm_routable": True},
            {"ticker": "XYZ", "source_scan": sid, "pm_routable": False},
        ],
        equity_execution={"rejected": [{"ticker": "ABC", "reason": "public_symbol_disallows_amount_orders"}]},
        options_payload={}, options_execution={},
    )
    counts = result["summary"]["by_strategy"]
    assert counts["core"]["discovered"] == 1
    assert counts["core"]["pm_approved"] == 0
    assert counts[sid] == {"discovered": 2, "routable": 1, "pm_decisions": 1, "pm_approved": 1,
                           "submitted": 0, "blockers": {"public_symbol_disallows_amount_orders": 1}}
