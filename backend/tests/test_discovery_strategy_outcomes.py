from datetime import datetime, timedelta, timezone

from research.discovery_strategy_outcomes import analyze


def dataset():
    start = datetime(2026, 10, 1, 13, 30, tzinfo=timezone.utc)
    sessions = [
        {
            "day": (start + timedelta(days=i)).date().isoformat(),
            "open": start + timedelta(days=i),
            "close": start + timedelta(days=i, hours=6),
        }
        for i in range(15)
    ]
    books = {
        "ABC": {
            s["day"]: {"open": 10, "high": 12, "low": 9, "close": 11} for s in sessions
        }
    }
    rows = [
        {
            "strategy_id": "lottery_signal_confluence",
            "ticker": "ABC",
            "observed_at": (start - timedelta(hours=1)).isoformat(),
            "price": 10,
        }
    ]
    return rows, books, sessions, start + timedelta(days=14, hours=7)


def test_first_discovery_is_not_replaced_by_a_later_better_entry():
    rows, books, sessions, asof = dataset()
    rows.append({**rows[0], "price": 1, "observed_at": sessions[1]["open"].isoformat()})
    result = analyze(rows, books, sessions, asof)
    assert len(result["rows"]) == 1
    assert result["rows"][0]["entry_mark"] == 10


def test_returns_include_one_percent_cost_and_no_peak_fill():
    rows, books, sessions, asof = dataset()
    result = analyze(rows, books, sessions, asof)["rows"][0]
    assert round(result["outcomes"]["5"]["scan_mark_net_pct"], 6) == 9


def test_missing_original_mark_stays_missing_but_open_baseline_is_separate():
    rows, books, sessions, asof = dataset()
    rows[0]["price"] = None
    result = analyze(rows, books, sessions, asof)["rows"][0]["outcomes"]["5"]
    assert result["scan_mark_net_pct"] is None
    assert round(result["next_open_net_pct"], 6) == 9


def test_unmatured_window_is_not_zero_return():
    rows, books, sessions, asof = dataset()
    result = analyze(rows, books, sessions, sessions[1]["close"])["rows"][0][
        "outcomes"
    ]["5"]
    assert result["status"] == "MISSING_OR_UNMATURED"
    assert result["scan_mark_net_pct"] is None


def test_missing_window_bar_is_not_compressed_out():
    rows, books, sessions, asof = dataset()
    del books["ABC"][sessions[2]["day"]]
    result = analyze(rows, books, sessions, asof)["rows"][0]["outcomes"]["5"]
    assert result["status"] == "MISSING_OR_UNMATURED"


def test_large_price_basis_discrepancy_is_flagged():
    rows, books, sessions, asof = dataset()
    rows[0]["price"] = 0.1
    result = analyze(rows, books, sessions, asof)
    assert result["rows"][0]["basis_flags"]
    assert (
        result["summary"]["lottery_signal_confluence"]["horizons"]["5"][
            "scan_mark_net_pct"
        ]["unflagged_n"]
        == 0
    )


def test_later_discontinuity_does_not_exclude_an_earlier_horizon():
    rows, books, sessions, asof = dataset()
    for s in sessions[6:]:
        books['ABC'][s['day']] = {'open': 100, 'high': 120, 'low': 90, 'close': 110}
    result = analyze(rows, books, sessions, asof)
    assert not result['rows'][0]['outcomes']['5']['basis_flags']
    assert result['rows'][0]['outcomes']['10']['basis_flags']
    assert result['summary']['lottery_signal_confluence']['horizons']['5']['scan_mark_net_pct']['unflagged_n'] == 1
