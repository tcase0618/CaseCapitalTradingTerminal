from copy import deepcopy
from datetime import datetime, timedelta, timezone

from services.strategy_cohort_review import snapshot
from research.strategy_cohort_study import metrics, study
import pytest
from types import SimpleNamespace
from unittest.mock import AsyncMock


def test_unknown_first_sighting_does_not_qualify_for_rebound():
    row = {
        "price": 11,
        "discovery_evidence": {"prior_close": 10, "prior5_return_pct": -20},
    }
    assert snapshot(row, "CORE")["first_rebound"]["matched"] is None


def test_first_rebound_requires_all_three_conditions():
    row = {
        "price": 11,
        "discovery_evidence": {"prior_close": 10, "prior5_return_pct": -20},
    }
    assert (
        snapshot(row, "CORE", first_strategy_sighting=True)["first_rebound"]["matched"]
        is True
    )
    assert (
        snapshot(row, "CORE", first_strategy_sighting=False)["first_rebound"]["matched"]
        is False
    )


def test_snapshot_is_immutable_research_and_has_no_live_authority():
    row = {"price": 10, "discovery_evidence": {}}
    before = deepcopy(row)
    packet = snapshot(row, "pharma_calendar")
    assert row == before
    assert packet["holding_sessions"] == [1, 3, 5, 10]
    assert (
        packet["automatic_promotion"] is False and packet["execution_effect"] == "none"
    )
    assert packet["live_exit_replayed"] is False


def test_metric_includes_losers_costs_and_removes_best_not_worst():
    rows = [
        {"gross_pct": 20, "spy_gross_pct": 1, "entry_day": "x", "ticker": "A"},
        {"gross_pct": -10, "spy_gross_pct": 1, "entry_day": "y", "ticker": "B"},
    ]
    result = metrics(rows)
    assert result["wins"] == result["losses"] == 1
    assert result["net_dollars_at_6"] == 0.48
    assert result["without_best_mean_pct"] == -11


def test_empty_sample_is_unavailable_not_zero_return():
    assert metrics([])["mean_net_pct"] is None
    assert metrics([])["net_dollars_at_6"] is None


def test_strategy_results_do_not_pool_tickers_or_promote_a_winner():
    start = datetime(2026, 10, 1, 13, 30, tzinfo=timezone.utc)
    sessions = [
        {
            "day": str((start + timedelta(days=i)).date()),
            "open": start + timedelta(days=i),
            "close": start + timedelta(days=i, hours=6),
        }
        for i in range(15)
    ]
    books = {
        "ABC": {
            s["day"]: {"open": 10, "close": 11, "high": 12, "low": 9} for s in sessions
        },
        "SPY": {
            s["day"]: {"open": 100, "close": 100, "high": 101, "low": 99}
            for s in sessions
        },
    }
    rows = [
        {
            "ticker": "ABC",
            "strategy_id": sid,
            "observed_at": (start - timedelta(hours=1)).isoformat(),
            "price": 10,
        }
        for sid in ["CORE", "lottery_supernova"]
    ]
    result = study(
        rows,
        books,
        sessions,
        start + timedelta(days=14, hours=7),
        ["CORE", "lottery_supernova", "lottery_red_green"],
    )
    assert result["strategies"]["CORE"]["hold_comparisons"]["5"]["all"]["n"] == 1
    assert (
        result["strategies"]["lottery_supernova"]["hold_comparisons"]["5"]["all"]["n"]
        == 1
    )
    assert (
        result["strategies"]["lottery_red_green"]["hold_comparisons"]["5"]["all"]["n"]
        == 0
    )
    assert all(
        r["live_promotion"] == "NOT_ELIGIBLE" for r in result["strategies"].values()
    )
    assert result["ratchet_replay_status"] == "UNAVAILABLE_MINUTE_HISTORY"


def test_first_rebound_snapshot_matches_no_unknown_numeric_inputs():
    row = {
        "price": True,
        "discovery_evidence": {"prior_close": 0.1, "prior5_return_pct": -20},
    }
    assert (
        snapshot(row, "CORE", first_strategy_sighting=True)["first_rebound"]["matched"]
        is None
    )


def test_forward_full_cohort_and_rebound_subset_are_separate():
    from services.strategy_cohort_review import forward_cards

    rows = [
        {
            "strategy_id": "CORE",
            "strategy_cohort_enrollment_protocol": {"first_rebound": {"matched": True}},
            "outcomes": [
                {
                    "horizon_sessions": 5,
                    "returns": {"time_exit": {"100": 10}},
                    "benchmark_net_pct": {"100": 1},
                }
            ],
        },
        {
            "strategy_id": "CORE",
            "strategy_cohort_enrollment_protocol": {
                "first_rebound": {"matched": False}
            },
            "outcomes": [
                {
                    "horizon_sessions": 5,
                    "returns": {"time_exit": {"100": -5}},
                    "benchmark_net_pct": {"100": 1},
                }
            ],
        },
    ]
    cards = {c["population"]: c for c in forward_cards(rows)}
    assert cards["ALL_DISCOVERIES"]["n"] == 2 and cards["FIRST_REBOUND"]["n"] == 1
    assert cards["ALL_DISCOVERIES"]["mean_net_pct"] == 2.5
    assert all(c["automatic_promotion"] is False for c in cards.values())


@pytest.mark.asyncio
async def test_discovery_capture_is_research_not_approval_and_excludes_options(
    monkeypatch,
):
    from services import equity_shadow_lab, watch_policy_review

    stored = []

    async def write(query, update, upsert):
        stored.append(update["$setOnInsert"])

    db = SimpleNamespace(
        bot_state=SimpleNamespace(find_one=AsyncMock(return_value={})),
        equity_shadow_observations=SimpleNamespace(update_one=write),
    )
    monkeypatch.setattr(equity_shadow_lab, "get_db", lambda: db)
    monkeypatch.setattr(watch_policy_review, "latest", AsyncMock(return_value={}))
    rows = [
        {"ticker": "ABC", "source_scan": "lottery_signal_confluence", "price": 10},
        {"ticker": "XYZ", "source_scan": "options_native", "price": 10},
    ]
    result = await equity_shadow_lab.capture(
        rows, cycle_id="offline", origin="DISCOVERY"
    )
    assert result["observations_considered"] == 1
    assert stored[0]["action"] == "DISCOVERED_RESEARCH"
    assert (
        stored[0]["execution_effect"] == "none"
        and stored[0]["automatic_promotion"] is False
    )
