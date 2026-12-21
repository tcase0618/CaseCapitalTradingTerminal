from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from services import entry_evidence, execution_funnel, public_execution, pm_brain


BASE = datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc)


def decision(cycle, action, at, **extras):
    return {
        "decision_id": f"pm-decision:{cycle}:ABC",
        "evidence_ref": f"pm-observation:{cycle}:ABC",
        "cycle_id": cycle, "ticker": "ABC", "decision_at": at.isoformat(),
        "action": action, "price": 1.9, "thesis_id": "thesis",
        **extras,
    }


class Cursor:
    def __init__(self, rows):
        self.rows = rows

    def sort(self, _keys):
        return self

    async def to_list(self, limit):
        return self.rows[:limit]


class Ledger:
    def __init__(self, exact, first):
        self.exact = exact
        self.first = first

    async def find_one(self, query, projection):
        assert query == {"decision_id": "pm-decision:current:ABC", "cycle_id": "current", "ticker": "ABC"}
        return self.exact

    def find(self, query, projection):
        assert query == {"ticker": "ABC", "decision_at": {"$lte": self.exact["decision_at"]}}
        return Cursor(self.first)


@pytest.mark.asyncio
async def test_retained_first_watch_is_distinct_from_exact_starter_and_exec_label(monkeypatch):
    monkeypatch.setattr(entry_evidence, "_now", lambda: BASE)
    exact = decision("current", "STARTER", BASE - timedelta(minutes=1))
    first = decision("previous", "WATCH", BASE - timedelta(minutes=30))
    db = SimpleNamespace(pm_decision_ledger=Ledger(exact, [first, exact]))
    result = await entry_evidence.read_reference(db, "current", "ABC")
    assert result["status"] == "EXACT_RETAINED_DECISION"
    assert result["exact"]["action"] == "STARTER"
    assert result["first_retained"]["action"] == "WATCH"
    assert result["first_retained"]["decision_id"] == "pm-decision:previous:ABC"
    assert result["exact"]["scoring_version"] is None
    assert result["exact"]["strategy_ruleset_version"] is None
    row = {"price": 1.9, "action": "ACCUMULATE", "thesis_id": "thesis"}
    q = entry_evidence.quote_snapshot({"bid": 2, "ask": 2, "limit_price": 2,
                                      "quote_time": BASE.isoformat()}, fresh=True, age_seconds=0)
    packet = entry_evidence.build_packet(row, cycle_id="current", ticker="ABC",
                                        reference=result, initial=q, final=q, captured_at=BASE)
    assert packet["received_pm_row"]["action_at_execution"] == "ACCUMULATE"
    assert packet["shadow_repricing"]["hypothetical_adverse_over_1pct"] is True
    assert packet["shadow_repricing"]["final_vs_pm_mark_pct"] == pytest.approx(5.263158)
    assert packet["shadow_repricing"]["refreshed_vs_initial_quote_pct"] == 0
    assert packet["shadow_repricing"]["pm_provider_time_status"] == "UNKNOWN"
    assert packet["execution_effect"] == "NONE"


@pytest.mark.asyncio
async def test_invalid_exact_future_and_ambiguous_earliest_stay_unknown(monkeypatch):
    monkeypatch.setattr(entry_evidence, "_now", lambda: BASE)
    future = decision("current", "STARTER", BASE + timedelta(seconds=1))
    assert (await entry_evidence.read_reference(SimpleNamespace(pm_decision_ledger=Ledger(future, [])), "current", "ABC"))["status"] == "UNKNOWN"
    exact = decision("current", "STARTER", BASE)
    earlier = BASE - timedelta(minutes=1)
    first = decision("first", "WATCH", earlier)
    other = decision("other", "REJECT", earlier)
    result = await entry_evidence.read_reference(SimpleNamespace(pm_decision_ledger=Ledger(exact, [first, other])), "current", "ABC")
    assert result["exact"]["action"] == "STARTER"
    assert result["first_retained"] is None
    assert result["first_retained_status"] == "UNKNOWN_AMBIGUOUS_OR_INVALID_EARLIEST"


@pytest.mark.asyncio
async def test_capture_budget_and_failure_does_not_invent_attribution(monkeypatch):
    import asyncio
    async def slow(*args):
        await asyncio.sleep(1)
    monkeypatch.setattr(entry_evidence, "_lookup", slow)
    monkeypatch.setattr(entry_evidence, "LOOKUP_BUDGET_SECONDS", 0.01)
    result = await entry_evidence.read_reference(object(), "current", "ABC")
    assert result["status"] == "UNKNOWN"
    assert "TimeoutError" in result["reason"]
    assert result["exact"] is None


def reference_with_setup():
    exact = entry_evidence._decision(decision("current", "STARTER", BASE - timedelta(minutes=1)))
    return {
        "exact": exact, "status": "EXACT_RETAINED_DECISION",
        "red_green_setup": {"status": "VERIFIED", "qualified": True, "version": entry_evidence.RECLAIM_VERSION,
                            "source": entry_evidence.RECLAIM_SOURCE, "session": "2026-12-21",
                            "session_open": 2.0,
                            "reclaimed_at": (BASE - timedelta(minutes=3)).isoformat(),
                            "last_bar_at": (BASE - timedelta(minutes=2)).isoformat()},
    }


@pytest.mark.parametrize("bid,ask,expected", [(2.01,2.02,"PRICE_ABOVE_OPEN"), (1.98,2,"PRICE_AT_OR_BELOW_OPEN"), (1.99,2.01,"QUOTE_STRADDLES_OPEN")])
def test_shadow_reclaim_requires_verified_same_session_opening_setup(monkeypatch, bid, ask, expected):
    monkeypatch.setattr(entry_evidence, "_now", lambda: BASE)
    q = entry_evidence.quote_snapshot({"bid": bid, "ask": ask, "limit_price": (bid+ask)/2,
                                      "quote_time": BASE.isoformat()}, fresh=True, age_seconds=0)
    row = {"price": 1.9, "source_scan": "lottery_red_green", "thesis_id": "thesis"}
    pkt = entry_evidence.build_packet(row, cycle_id="current", ticker="ABC", reference=reference_with_setup(),
                                      initial=q, final=q, captured_at=BASE)
    assert pkt["red_green_reclaim"]["status"] == expected
    assert pkt["red_green_reclaim"]["reason"] == "price_only_shadow_not_full_setup_requalification"


@pytest.mark.parametrize("mutator,reason", [
    (lambda x: x.pop("red_green_setup"), "no_persisted_timestamped_reclaim_setup"),
    (lambda x: x["red_green_setup"].update(qualified=False), "setup_not_verified_and_qualified"),
    (lambda x: x["red_green_setup"].update(session="2026-12-18"), "setup_quote_timestamp_or_session_unverified"),
    (lambda x: x["red_green_setup"].update(last_bar_at=BASE.isoformat()), "setup_quote_timestamp_or_session_unverified"),
])
def test_shadow_redgreen_label_does_not_substitute_for_missing_or_stale_setup(monkeypatch, mutator, reason):
    monkeypatch.setattr(entry_evidence, "_now", lambda: BASE)
    ref = reference_with_setup()
    mutator(ref)
    q = entry_evidence.quote_snapshot({"bid": 2, "ask": 2, "limit_price": 2,
                                      "quote_time": BASE.isoformat()}, fresh=True, age_seconds=0)
    pkt = entry_evidence.build_packet({"price": 1.9, "source_scan": "lottery_red_green"},
                                      cycle_id="current", ticker="ABC", reference=ref,
                                      initial=q, final=q, captured_at=BASE)
    assert pkt["red_green_reclaim"]["status"] == "UNKNOWN"
    assert pkt["red_green_reclaim"]["reason"] == reason


def test_stale_future_quote_and_mark_disagreement_are_not_shadow_pass(monkeypatch):
    monkeypatch.setattr(entry_evidence, "_now", lambda: BASE)
    q = entry_evidence.quote_snapshot({"bid": 2, "ask": 2, "limit_price": 2,
                                      "quote_time": (BASE + timedelta(seconds=1)).isoformat()}, fresh=True, age_seconds=0)
    ref = reference_with_setup()
    pkt = entry_evidence.build_packet({"price": 1.8, "source_scan": "lottery_red_green"},
                                      cycle_id="current", ticker="ABC", reference=ref,
                                      initial=q, final=q, captured_at=BASE)
    assert q["freshness_check"] == "UNKNOWN_OR_UNUSABLE"
    assert pkt["shadow_repricing"]["status"] == "UNKNOWN"
    assert pkt["shadow_repricing"]["hypothetical_adverse_over_1pct"] is None
    assert pkt["red_green_reclaim"]["status"] == "UNKNOWN"


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["measured", "reference_failure", "capture_failure", "existing_rejection"])
async def test_execution_entry_point_uses_same_broker_call_even_when_shadow_warns_or_fails(monkeypatch, mode):
    now = datetime.now(timezone.utc)
    final_price = 2.04 if mode == "existing_rejection" else 2.0
    quote_calls, order_calls, intents, trades = [], [], [], []

    class Client:
        async def __aenter__(self): return self
        async def __aexit__(self, *_): pass
        async def portfolio(self): return {"positions": [], "totalAccountValue": 100, "buyingPower": {"cashOnlyBuyingPower": 12}}
        async def accounts(self): return {"accounts": [{"accountId": "test", "tradePermissions": "BUY_AND_SELL"}]}
        async def quotes(self, symbols):
            quote_calls.append(symbols)
            p = 2 if len(quote_calls) == 1 else final_price
            return {"quotes": [{"symbol": "ABC", "bid": p, "ask": p, "quoteTime": now.isoformat()}]}
        async def submit_equity_order(self, **kwargs):
            order_calls.append(kwargs)
            return {"order": {"orderId": "order"}, "preflight": {}}

    exact = decision("current", "STARTER", now - timedelta(minutes=1))
    first = decision("previous", "WATCH", now - timedelta(minutes=30))
    db = SimpleNamespace(pm_decision_ledger=Ledger(exact, [first, exact]),
                         tf_trades=SimpleNamespace(insert_one=AsyncMock(side_effect=lambda row: trades.append(row))))
    monkeypatch.setattr(public_execution, "get_db", lambda: db)
    monkeypatch.setattr(public_execution.public_api, "PublicAPIClient", lambda **kwargs: Client())
    monkeypatch.setattr(public_execution.public_api, "config", lambda: SimpleNamespace(account_id="test"))
    monkeypatch.setattr(public_execution, "enabled", lambda: True)
    monkeypatch.setattr(public_execution, "reconciliation_health", AsyncMock(return_value={"ok": True}))
    monkeypatch.setattr(public_execution.execution_safety, "add_risk_allowed", AsyncMock(return_value=(True, {})))
    monkeypatch.setattr(public_execution.safety, "check_daily_loss", AsyncMock(return_value={"ok": True, "tripped": False}))
    async def claim(**kwargs):
        intents.append(kwargs)
        return {"ok": True}
    monkeypatch.setattr(public_execution.execution_safety, "claim_execution_intent", claim)
    monkeypatch.setattr(public_execution.execution_safety, "mark_execution_intent", AsyncMock())
    monkeypatch.setattr(public_execution, "log_activity", AsyncMock())
    monkeypatch.setattr(public_execution, "_public_session_now", lambda: "CORE")
    monkeypatch.setattr("services.trading_halts.fetch_halts", AsyncMock(return_value={"ok": True, "halts": []}))
    if mode == "reference_failure":
        monkeypatch.setattr(entry_evidence, "read_reference", AsyncMock(side_effect=RuntimeError("failure")))
    if mode == "capture_failure":
        def fail(*args, **kwargs): raise RuntimeError("failure")
        monkeypatch.setattr(entry_evidence, "build_packet", fail)
    row = {"ticker": "ABC", "action": "STARTER", "allocation_usd": 6, "price": 1.9, "stop": 1.5,
           "target": 3, "source_scan": "lottery_red_green", "thesis_id": "thesis"}
    result = await public_execution.execute_pm_equity([row], cycle_id="current")
    assert quote_calls == [["ABC"], ["ABC"]]
    shadow = result["entry_shadow_checks"]["ABC"]
    assert shadow["execution_effect"] == "NONE"
    if mode == "existing_rejection":
        assert not intents and not order_calls and not trades
        assert result["rejected"][0]["reason"] == "public_quote_changed_before_submit"
    else:
        assert len(intents) == len(order_calls) == len(trades) == 1
        assert order_calls[0] == {"symbol": "ABC", "side": "BUY", "amount": 6,
                                 "quantity": None, "limit_price": 2.0, "session": "CORE",
                                 "quote_time": now.isoformat(), "client_order_id": intents[0]["client_order_id"]}
        assert intents[0]["metadata"]["entry_evidence"] == shadow
        assert trades[0]["entry_evidence"] == shadow
        receipt = trades[0]["entry_submission_evidence"]
        assert receipt["broker_order_id"] == "order" and receipt["client_order_id"] == order_calls[0]["client_order_id"]
        assert trades[0]["fill_status"] == "PENDING"
    if mode in {"measured", "existing_rejection"}:
        assert shadow["shadow_repricing"]["hypothetical_adverse_over_1pct"] is True
        assert shadow["shadow_timing"]["decision_to_final_quote_seconds"] == 60
        assert shadow["shadow_timing"]["decision_to_capture_seconds"] >= 60
        assert shadow["shadow_timing"]["basis"].endswith("not_fill_latency")
    elif mode == "reference_failure":
        assert shadow["reference"]["status"] == "UNKNOWN"
        assert shadow["shadow_timing"]["hypothetical_decision_age_over_60_seconds"] is None
    else:
        assert shadow["capture_status"] == "UNKNOWN"
    funnel = execution_funnel.build_cycle(cycle_id="current", pm_recommendations=[row],
             equity_execution=result, options_payload={}, options_execution={})
    assert funnel["events"][0]["entry_shadow_check"] == shadow
    assert funnel["events"][0]["entry_shadow_status"] in {"CAPTURED", "UNKNOWN"}


def test_fill_receipt_partial_replay_restart_and_imports_are_not_attributed(monkeypatch):
    monkeypatch.setattr(entry_evidence, "_now", lambda: BASE)
    trade = {"entry_evidence": {"schema_version": entry_evidence.VERSION},
             "client_order_id": "client", "public_order_id": "order",
             "entry_submission_evidence": {"client_order_id": "client", "broker_order_id": "order"}}
    partial = {"orderId": "order", "status": "PARTIALLY_FILLED", "filledQuantity": "1.5", "averagePrice": "2",
               "updatedAt": BASE.isoformat()}
    saved = entry_evidence.fill_evidence(trade, partial, observed_at=BASE)
    assert saved["cumulative_quantity"] == 1.5
    assert saved["basis"] == "broker_order_cumulative_not_individual_fill_allocations"
    trade["entry_fill_evidence"] = saved
    assert entry_evidence.fill_evidence(trade, partial, observed_at=BASE + timedelta(minutes=1)) == saved
    assert entry_evidence.fill_evidence(trade, {**partial, "filledQuantity": 1}) == saved
    final = entry_evidence.fill_evidence(trade, {**partial, "status": "FILLED", "filledQuantity": 3, "averagePrice": 2.01})
    assert final["cumulative_quantity"] == 3
    assert final["cumulative_average_price"] == 2.01
    assert final["individual_fill_allocations_status"].startswith("UNKNOWN")
    assert entry_evidence.fill_evidence({**trade, "broker_imported": True}, partial) is None
    assert entry_evidence.fill_evidence(trade, {**partial, "orderId": "other"}) is None
    assert entry_evidence.fill_evidence({"client_order_id": "client", "public_order_id": "order"}, partial) is None


def test_pm_observation_keeps_explicit_setup_but_never_synthesizes_it():
    row = {"ticker": "ABC", "action": "WATCH", "source_scan": "lottery_red_green",
           "scoring_version": "test", "thesis_id": "a"}
    unknown = pm_brain.build_observation(row, cycle_id="c", observed_at=BASE.isoformat())
    assert unknown["red_green_setup"] is None
    known = pm_brain.build_observation({**row, "red_green_setup": reference_with_setup()["red_green_setup"]},
                                      cycle_id="c", observed_at=BASE.isoformat())
    assert known["red_green_setup"]["session_open"] == 2
    assert known["thesis_id"] == "a"


@pytest.mark.asyncio
async def test_pm_cycle_persists_new_evidence_only_on_insert_without_backfill(monkeypatch):
    decisions, observations = [], []
    async def capture_decision(query, update, **kwargs):
        decisions.append((query, update, kwargs))
    async def capture_observation(query, update, **kwargs):
        observations.append((query, update, kwargs))
    db = SimpleNamespace(
        pm_company_profiles=SimpleNamespace(find_one=AsyncMock(return_value={}), update_one=AsyncMock()),
        pm_company_observations=SimpleNamespace(update_one=capture_observation),
        pm_decision_ledger=SimpleNamespace(update_one=capture_decision),
    )
    monkeypatch.setattr(pm_brain, "get_db", lambda: db)
    row = {"ticker": "ABC", "action": "WATCH", "price": 2,
           "source_scan": "lottery_red_green", "thesis_id": "v1",
           "strategy_screener_version": "screener-v1", "scoring_version": "scoring-v1",
           "red_green_setup": reference_with_setup()["red_green_setup"]}
    await pm_brain.record_pm_cycle({"recommendations": [row]}, cycle_id="original", observed_at=BASE.isoformat())
    assert decisions[0][0] == {"decision_id": "pm-decision:original:ABC"}
    assert list(decisions[0][1]) == ["$setOnInsert"]
    insert = decisions[0][1]["$setOnInsert"]
    assert insert["action"] == "WATCH"
    assert insert["evidence_ref"] == "pm-observation:original:ABC"
    assert insert["red_green_setup"]["qualified"] is True
    assert insert["thesis_id"] == "v1"
    assert insert["strategy_screener_version"] == "screener-v1"
    assert insert["strategy_ruleset_version"] is None
    assert list(observations[0][1]) == ["$setOnInsert"]
    # The same identity may be encountered again, but the original frozen
    # decision is not rewritten from the new label or missing evidence.
    await pm_brain.record_pm_cycle({"recommendations": [{**row, "action": "STARTER", "red_green_setup": None}]},
                                  cycle_id="original", observed_at=BASE.isoformat())
    assert decisions[1][0] == decisions[0][0]
    assert list(decisions[1][1]) == ["$setOnInsert"]


def test_reported_metrics_preserve_known_values_and_unknown_float_without_relabeling():
    metrics = entry_evidence.reported_metrics({
        "source_scan": "lottery_red_green", "raw_source": {
            "volume": 1000, "relative_volume": "3.5", "float_proxy": 40000,
            "float_confidence": "shares-outstanding proxy", "change_pct": -3.5,
            "float_shares": False, "shares_outstanding": 40000,
            "short_float": float("nan"), "price_timestamp": BASE.isoformat(),
        }
    })
    assert metrics["values"]["volume"] == 1000
    assert metrics["values"]["relative_volume"] == 3.5
    assert metrics["values"]["float_proxy"] == 40000
    assert metrics["values"]["float_shares"] is None
    assert metrics["values"]["float"] is None
    assert metrics["values"]["short_float"] is None
    assert metrics["values"]["change_pct"] == -3.5
    assert metrics["field_provenance"]["float_proxy"] == "raw_source.float_proxy"
    assert metrics["individual_metric_asof_status"].startswith("UNKNOWN")
    assert entry_evidence.reported_metrics({})["known_count"] == 0


@pytest.mark.parametrize("capture_elapsed,expected", [(60, False), (60.000001, True), (120, True)])
def test_decision_timing_shadow_uses_exact_chronology_and_strict_boundary(monkeypatch, capture_elapsed, expected):
    capture = BASE + timedelta(seconds=capture_elapsed)
    monkeypatch.setattr(entry_evidence, "_now", lambda: capture)
    exact = entry_evidence._decision(decision("current", "STARTER", BASE))
    quote_at = BASE + timedelta(seconds=45)
    quote = entry_evidence.quote_snapshot({"bid": 2, "ask": 2, "limit_price": 2,
                                            "quote_time": quote_at.isoformat()},
                                           fresh=True, age_seconds=capture_elapsed-45)
    packet = entry_evidence.build_packet({"price": 1.9, "thesis_id": "thesis"},
                                          cycle_id="current", ticker="ABC",
                                          reference={"status": "EXACT_RETAINED_DECISION", "exact": exact},
                                          initial=quote, final=quote, captured_at=capture)
    timing = packet["shadow_timing"]
    assert timing["status"] == "MEASURED"
    assert timing["decision_to_final_quote_seconds"] == 45
    assert timing["decision_to_capture_seconds"] == capture_elapsed
    assert timing["hypothetical_decision_age_over_60_seconds"] is expected
    assert timing["basis"].endswith("not_fill_latency")


@pytest.mark.parametrize("decision_offset,quote_offset,quote_time_override,ref_status,thesis,expected_reason", [
    (0, -1, None, "EXACT_RETAINED_DECISION", "thesis", "future_or_negative_timestamp_chronology"),
    (121, 90, None, "EXACT_RETAINED_DECISION", "thesis", "future_or_negative_timestamp_chronology"),
    (0, 121, None, "EXACT_RETAINED_DECISION", "thesis", "valid_decision_quote_capture_timestamps_unavailable"),
    (0, 90, "2026-12-21T15:01:30", "EXACT_RETAINED_DECISION", "thesis", "valid_decision_quote_capture_timestamps_unavailable"),
    (0, 90, None, "UNKNOWN", "thesis", "exact_decision_unavailable_or_thesis_mismatch"),
    (0, 90, None, "EXACT_RETAINED_DECISION", "different", "exact_decision_unavailable_or_thesis_mismatch"),
])
def test_timing_shadow_unknown_not_false_for_invalid_chronology(monkeypatch, decision_offset, quote_offset,
                                                            quote_time_override, ref_status, thesis, expected_reason):
    capture = BASE + timedelta(seconds=120)
    monkeypatch.setattr(entry_evidence, "_now", lambda: capture)
    exact = entry_evidence._decision(decision("current", "STARTER", BASE + timedelta(seconds=decision_offset)))
    quote_at = BASE + timedelta(seconds=quote_offset)
    quote = entry_evidence.quote_snapshot({"bid": 2, "ask": 2, "limit_price": 2,
                                            "quote_time": quote_time_override or quote_at.isoformat()},
                                           fresh=True, age_seconds=30)
    packet = entry_evidence.build_packet({"price": 1.9, "thesis_id": thesis},
                                          cycle_id="current", ticker="ABC",
                                          reference={"status": ref_status, "exact": exact},
                                          initial=quote, final=quote, captured_at=capture)
    timing = packet["shadow_timing"]
    assert timing["status"] == "UNKNOWN"
    assert timing["reason"] == expected_reason
    assert timing["decision_to_final_quote_seconds"] is None
    assert timing["decision_to_capture_seconds"] is None
    assert timing["hypothetical_decision_age_over_60_seconds"] is None


@pytest.mark.asyncio
async def test_persisted_reference_rewhitelists_nonfinite_and_extra_metadata_before_intent(monkeypatch):
    import json
    monkeypatch.setattr(entry_evidence, "_now", lambda: BASE)
    metrics = entry_evidence.reported_metrics({"volume": 100, "relative_volume": 3})
    metrics["values"].update(relative_volume=float("nan"), account_id="secret-account")
    metrics["field_provenance"].update(account_id="secret-account")
    metrics["account_balance"] = "secret-balance"
    metrics["scanner_source"] = "\ud800"
    exact = decision("current", "STARTER", BASE, reported_metrics=metrics, raw_account="secret-raw")
    db = SimpleNamespace(pm_decision_ledger=Ledger(exact, [exact]))
    ref = await entry_evidence.read_reference(db, "current", "ABC")
    q = entry_evidence.quote_snapshot({"bid": 2, "ask": 2, "limit_price": 2,
                                        "quote_time": BASE.isoformat()}, fresh=True, age_seconds=0)
    packet = entry_evidence.build_packet({"price": 1.9}, cycle_id="current", ticker="ABC",
                                          reference=ref, initial=q, final=q, captured_at=BASE)
    serialized = json.dumps(packet, allow_nan=False, ensure_ascii=False).encode("utf-8")
    assert b"secret-" not in serialized
    assert ref["reported_metrics"]["values"]["volume"] == 100
    assert ref["reported_metrics"]["values"]["relative_volume"] is None
    assert ref["reported_metrics"]["scanner_source"] is None
    assert ref["reported_metrics"]["known_count"] == 1
