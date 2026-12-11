import ast
import copy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from services import equity_shadow_lab as lab, portfolio_manager


def fixture():
    start = datetime(2026, 12, 1, 14, 30, tzinfo=timezone.utc)
    sessions = [{"day": (start+timedelta(days=i)).date().isoformat(), "open": start+timedelta(days=i),
                 "close": start+timedelta(days=i, hours=6.5)} for i in range(-8, 15)]
    book = {s["day"]: {"open": 100, "high": 101, "low": 99, "close": 100} for s in sessions}
    return start, sessions, book


def test_label_overlap_does_not_mutate_input_or_count_context_as_evidence():
    row = {"signals": ["CONTRACT_SURGE", "NEW_WINNER", "ATTENTION", "YAHOO_TRENDING", "upcoming_earnings", "mystery"]}
    before = copy.deepcopy(row)
    result = lab.evidence_audit(row)
    assert row == before
    assert result["raw_label_count"] == 6
    assert result["evidence_family_count"] == 2
    assert result["unclassified_labels"] == ["MYSTERY"]
    assert result["independence_verified"] is False


def test_bearish_evidence_is_visible_not_a_new_gate():
    result = lab.evidence_audit({"signals": ["PEAD_BEARISH_CONFIRMED"]})
    assert result["direction_conflicts"] == ["PEAD_BEARISH_CONFIRMED"]
    assert result["live_score_changed"] is False


@pytest.mark.parametrize("value", [None, True, float("nan"), -1, 101])
def test_invalid_scores_do_not_become_probability_bins(value):
    assert lab.score_bin(value) is None


def test_prior_relative_strength_excludes_unfinished_observation_day():
    start, sessions, stock = fixture()
    spy = copy.deepcopy(stock)
    stock["2026-11-30"]["close"] = 110
    stock["2026-12-01"]["close"] = 1
    result = lab.relative_strength(stock, spy, sessions, start)
    assert result["excess5_pct"] == 10
    assert result["shadow_include"] is True
    del stock["2026-11-30"]
    assert lab.relative_strength(stock, spy, sessions, start)["shadow_include"] is None


def test_outcomes_do_not_look_ahead_or_compress_calendar_holes():
    start, sessions, book = fixture()
    observation = {"entry_at": start.isoformat(), "relative_strength": {"shadow_include": None}}
    outcomes = lab.resolve(observation, book, book, sessions, start+timedelta(days=1))
    assert [o["horizon_sessions"] for o in outcomes] == [1]
    assert outcomes[0]["returns"]["time_exit"]["100"] == -1
    assert outcomes[0]["rs_unknown_retained"] is True
    broken = copy.deepcopy(book)
    del broken["2026-12-02"]
    assert [o["horizon_sessions"] for o in lab.resolve(observation, broken, book, sessions, start+timedelta(days=12))] == [1]


def test_ratchet_uses_previous_completed_high_and_gap_price():
    start, sessions, stock = fixture()
    spy = copy.deepcopy(stock)
    stock["2026-12-01"].update(high=121, close=121)
    stock["2026-12-02"].update(open=110, high=111, low=109, close=110)
    result = lab.resolve({"entry_at": start.isoformat(), "relative_strength": {}}, stock, spy, sessions, start+timedelta(days=12))
    three = next(o for o in result if o["horizon_sessions"] == 3)
    assert three["returns"]["daily_ratchet"]["100"] == 9
    assert three["exit_day"] == "2026-12-02"


def episode(index, *, offset=0, wins=True):
    start, _, _ = fixture()
    entry = start+timedelta(days=offset)
    return {"observation_id": str(index), "strategy_id": "CORE", "ticker": f"T{index}", "action": "STARTER",
            "observed_at": (entry-timedelta(hours=1)).isoformat(), "entry_at": entry.isoformat(), "pm_score": 75,
            "outcomes": [{"horizon_sessions": h, "window_end_at": (entry+timedelta(days=h)).isoformat(),
                          "entry_day": entry.date().isoformat(), "returns": {"time_exit": {"100": 2 if wins else -2}, "daily_ratchet": {"100": 1}},
                          "resolved_at": (entry+timedelta(days=h, hours=1)).isoformat(),
                          "rs_challenger_included": True, "benchmark_net_pct": {"100": 0}} for h in lab.HORIZONS]}


def test_calibration_requires_samples_and_does_not_pool_strategies():
    now = datetime(2027, 2, 1, tzinfo=timezone.utc)
    rows = [episode(i, offset=i % 15, wins=i < 20) for i in range(30)]
    report = lab.report(rows, now-timedelta(days=1))
    calibrated = lab.calibration_for({"pm_score": 75, "action": "STARTER"}, "CORE", report, now)
    assert calibrated["probability"] == 21/32
    assert calibrated["status"] == "SHADOW_ESTIMATE"
    assert lab.calibration_for({"pm_score": 75, "action": "STARTER"}, "lottery_supernova", report, now)["probability"] is None
    assert lab.calibration_for({"pm_score": 75, "action": "STARTER"}, "CORE", report, now-timedelta(days=2))["probability"] is None
    insufficient = lab.report(rows[:29], now-timedelta(days=1))
    assert lab.calibration_for({"pm_score": 75, "action": "STARTER"}, "CORE", insufficient, now)["probability"] is None


def test_repeat_sightings_do_not_inflate_ten_session_calibration():
    rows = [episode(i, offset=i) for i in range(3)]
    for row in rows:
        row["ticker"] = "SAME"
    result = lab.report(rows, datetime(2027, 2, 1, tzinfo=timezone.utc))
    assert result["raw_observations"] == 3
    assert result["nonoverlapping_mature_episodes"] == 1


def test_many_same_day_names_do_not_claim_calibrated_confidence():
    now = datetime(2027, 2, 1, tzinfo=timezone.utc)
    result = lab.report([episode(i) for i in range(40)], now-timedelta(days=1))
    assert lab.calibration_for({"pm_score": 75, "action": "STARTER"}, "CORE", result, now)["probability"] is None


def test_future_resolved_rows_cannot_train_model():
    now = datetime(2026, 12, 2, tzinfo=timezone.utc)
    assert lab.report([episode(0)], now)["nonoverlapping_mature_episodes"] == 0


def test_daily_normalization_excludes_future_and_duplicate_candles():
    start, sessions, _ = fixture()
    bar = {"timestamp": "2026-11-30T00:00:00-05:00", "open": 100, "low": 99, "high": 101, "close": 100}
    future = {**bar, "timestamp": "2026-12-01T00:00:00-05:00"}
    assert lab.daily_book({"regularMarket": {"bars": [bar, future]}}, sessions, start) == {"2026-11-30": {k: bar[k] for k in ("open", "high", "low", "close")}}
    assert not lab.daily_book({"regularMarket": {"bars": [bar, bar]}}, sessions, start)


@pytest.mark.asyncio
async def test_real_pm_pipeline_capture_is_additive_and_replay_safe(monkeypatch):
    rows = portfolio_manager.evaluate_rows([{"ticker": "TEST", "price": 10, "target_blended": 12,
            "stop_loss": 9, "signals": ["CONTRACT_SURGE", "NEW_WINNER"], "source_scan": "CORE"}], equity=100)
    before = copy.deepcopy(rows)
    documents = {}
    class Observations:
        async def update_one(self, query, update, **_kwargs):
            documents.setdefault(query["_id"], copy.deepcopy(update["$setOnInsert"]))
    db = SimpleNamespace(bot_state=SimpleNamespace(find_one=AsyncMock(return_value=None)), equity_shadow_observations=Observations())
    monkeypatch.setattr(lab, "get_db", lambda: db)
    await lab.capture(rows, cycle_id="one")
    await lab.capture(rows, cycle_id="two")
    assert rows == before and len(documents) == 1
    assert next(iter(documents.values()))["cycle_id"] == "one"
    assert next(iter(documents.values()))["evidence_audit"]["evidence_family_count"] == 1


def test_module_has_no_order_weight_or_promotion_calls():
    tree = ast.parse(Path(lab.__file__).read_text())
    forbidden = {"submit_equity_order", "place_order", "cancel_order", "replace_order", "activate", "set_weights", "run_learning_cycle"}
    assert not any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in forbidden for node in ast.walk(tree))
    source = Path(lab.__file__).read_text()
    assert 'equity_shadow_observations' in source
    assert 'alpaca' not in source.lower()


@pytest.mark.asyncio
async def test_forward_worker_enrolls_before_entry_and_freezes_outcomes(monkeypatch):
    from services.postgres_store import _matches
    start, sessions, book = fixture()
    clock = [start-timedelta(hours=2)]
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None): return clock[0]
    monkeypatch.setattr(lab, "datetime", Clock)
    monkeypatch.setattr(lab, "calendar_sessions", lambda _now: sessions)
    observation = {"_id": "obs", "observation_id": "obs", "status": "PENDING_ENROLLMENT", "ticker": "TEST", "strategy_id": "CORE",
                   "observed_at": (start-timedelta(hours=3)).isoformat(), "action": "STARTER", "pm_score": 75}
    docs = {"obs": observation}
    states = {}
    class Cursor:
        def __init__(self, rows): self.rows = rows
        def sort(self, *_args): return self
        async def to_list(self, limit): return [copy.deepcopy(row) for row in self.rows[:limit]]
    class Observations:
        def find(self, query, *_args): return Cursor([row for row in docs.values() if _matches(row, query)])
        async def update_one(self, query, update, **_kwargs):
            for row in docs.values():
                if _matches(row, query): row.update(copy.deepcopy(update.get("$set", {})))
    class State:
        async def update_one(self, query, update, **_kwargs): states[query["_id"]] = copy.deepcopy(update["$set"])
    requests = []
    class Client:
        async def __aenter__(self): return self
        async def __aexit__(self, *_args): pass
        async def _get(self, path, **_kwargs):
            requests.append(path)
            return {"regularMarket": {"bars": [{"timestamp": day+"T00:00:00-05:00", **values} for day, values in book.items()]}}
    from services import public_api
    monkeypatch.setattr(public_api, "PublicAPIClient", lambda **_kwargs: Client())
    monkeypatch.setattr(lab, "get_db", lambda: SimpleNamespace(equity_shadow_observations=Observations(), bot_state=State()))
    await lab.run()
    assert observation["status"] == "ENROLLED"
    assert timestamp_or_fail(observation["enrolled_at"]) < timestamp_or_fail(observation["entry_at"])
    assert "outcomes" not in observation
    clock[0] = start+timedelta(days=12)
    await lab.run()
    assert observation["status"] == "RESOLVED"
    saved = copy.deepcopy(observation["outcomes"])
    book["2026-12-01"]["close"] = 999
    await lab.run()
    assert observation["outcomes"] == saved
    assert all('/historicdata/EQUITY/' in path for path in requests)
    assert states["equity_shadow_lab"]["execution_effect"] == "none"


def timestamp_or_fail(value):
    return datetime.fromisoformat(value)
