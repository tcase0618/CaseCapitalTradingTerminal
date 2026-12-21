"""Observational Public equity entry lineage, not an execution veto.

Use already-retained PM records and the quotes used by the existing execution
path. No provider requests; lookup is bounded and an unavailable lookup is
explicitly unknown. Never use shadow results to change orders or learning.
"""
from __future__ import annotations

import asyncio
import math
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

VERSION = "public-entry-evidence-v1"
LOOKUP_BUDGET_SECONDS = 0.25
ET = ZoneInfo("America/New_York")
RECLAIM_VERSION = "public-discovery-evidence-v1"
RECLAIM_SOURCE = "Public_DAY_ONE_MINUTE_REGULAR_HOURS"


def _now():
    return datetime.now(timezone.utc)


def _timestamp(value):
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else None
    except (ValueError, TypeError):
        return None


def _text(value):
    return value if isinstance(value, str) and value.strip() and len(value) <= 512 and value.isprintable() else None


def _positive(value):
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
        return n if math.isfinite(n) and n > 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def _pct(mark, reference):
    if not mark or not reference:
        return None
    value = (mark / reference - 1) * 100
    return round(value, 6) if math.isfinite(value) else None


def setup_packet(value):
    """Whitelisted snapshot, not a proof of correctness or freshness."""
    if not isinstance(value, dict):
        return None
    return {
        **{field: _text(value.get(field)) for field in (
            "status", "version", "source", "session", "last_bar_at", "reclaimed_at", "reason"
        )},
        "qualified": value.get("qualified") if isinstance(value.get("qualified"), bool) else None,
        "session_open": _positive(value.get("session_open")),
    }



# These are exact field names already reported by current scanner packets.
# Distinguish public float, shares outstanding and a scanner-estimated proxy;
# likewise the scanner's price/retrieval timestamp is not a metric timestamp.
_METRIC_FIELDS = (
    "volume", "avg_volume", "average_volume", "relative_volume", "rel_volume", "rvol",
    "float", "float_shares", "float_proxy", "shares_outstanding", "float_turnover",
    "short_float", "short_interest", "change_pct", "market_cap",
)


def _finite(value):
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError, OverflowError):
        return None


def reported_metrics(row):
    """Capture existing scanner-reported numbers only, not fresh market data."""
    source = row.get("raw_source")
    raw = source if isinstance(source, dict) else row
    values = {}
    fields = {}
    for name in _METRIC_FIELDS:
        value = _finite(raw.get(name))
        if value is not None and (value >= 0 or name == "change_pct"):
            values[name] = value
            fields[name] = f"raw_source.{name}" if raw is not row else name
        else:
            values[name] = None
    return {
        "basis": "scanner_reported_values_not_independently_verified",
        "values": values, "field_provenance": fields,
        "known_count": len(fields), "unknown_count": len(_METRIC_FIELDS) - len(fields),
        "float_confidence": _text(raw.get("float_confidence")),
        "scanner_source": _text(row.get("source_scan")) or _text(raw.get("source")),
        "discovery_fetched_at": _text(raw.get("discovery_fetched_at")),
        "discovery_provider_at": _text(raw.get("discovery_provider_at")),
        "individual_metric_asof_status": "UNKNOWN_NO_FIELD_LEVEL_PROVIDER_TIMESTAMPS",
    }


def retained_reported_metrics(packet):
    """Re-whitelist stored observations before using them in intent metadata."""
    if not isinstance(packet, dict) or packet.get("basis") != "scanner_reported_values_not_independently_verified":
        return None
    raw_values = packet.get("values")
    raw_fields = packet.get("field_provenance")
    raw_values = raw_values if isinstance(raw_values, dict) else {}
    raw_fields = raw_fields if isinstance(raw_fields, dict) else {}
    values, fields = {}, {}
    for name in _METRIC_FIELDS:
        val = _finite(raw_values.get(name))
        field = raw_fields.get(name)
        if val is not None and (val >= 0 or name == "change_pct") and field in (name, f"raw_source.{name}"):
            values[name] = val
            fields[name] = field
        else:
            values[name] = None
    return {
        "basis": "scanner_reported_values_not_independently_verified",
        "values": values, "field_provenance": fields,
        "known_count": len(fields), "unknown_count": len(_METRIC_FIELDS) - len(fields),
        "float_confidence": _text(packet.get("float_confidence")),
        "scanner_source": _text(packet.get("scanner_source")),
        "discovery_fetched_at": _text(packet.get("discovery_fetched_at")),
        "discovery_provider_at": _text(packet.get("discovery_provider_at")),
        "individual_metric_asof_status": "UNKNOWN_NO_FIELD_LEVEL_PROVIDER_TIMESTAMPS",
    }

def _decision(doc):
    return {
        "decision_id": _text(doc.get("decision_id")),
        "observation_id": _text(doc.get("evidence_ref")),
        "cycle_id": _text(doc.get("cycle_id")),
        "decision_at": _text(doc.get("decision_at")),
        "action": _text(doc.get("action")),
        "pm_mark": _positive(doc.get("price")),
        "thesis_id": _text(doc.get("thesis_id")),
        "scoring_version": _text(doc.get("scoring_version")),
        "strategy_screener_version": _text(doc.get("strategy_screener_version")),
        "strategy_ruleset_version": _text(doc.get("strategy_ruleset_version")),
        "source_scan": _text(doc.get("source_scan")),
        "pre_execution_action": _text(doc.get("pre_execution_action")),
    }


async def _lookup(db, cycle_id, ticker, now):
    expected = f"pm-decision:{cycle_id}:{ticker}"
    exact = await db.pm_decision_ledger.find_one(
        {"decision_id": expected, "cycle_id": cycle_id, "ticker": ticker}, {"_id": 0}
    )
    if not exact:
        return {"status": "UNKNOWN", "reason": "exact_pm_decision_missing", "exact": None, "first_retained": None}
    # Do not join future or malformed timestamps or an observation for another
    # cycle/name. Legacy missing lane/ruleset fields stay explicitly null.
    dt = _timestamp(exact.get("decision_at"))
    if (
        exact.get("decision_id") != expected
        or exact.get("cycle_id") != cycle_id
        or exact.get("ticker") != ticker
        or exact.get("evidence_ref") != f"pm-observation:{cycle_id}:{ticker}"
        or dt is None or dt > now
    ):
        return {"status": "UNKNOWN", "reason": "invalid_exact_pm_decision", "exact": None, "first_retained": None}
    result = {
        "status": "EXACT_RETAINED_DECISION",
        "reason": None,
        "exact": _decision(exact),
        "first_retained": None,
        "first_retained_status": "UNKNOWN",
        "mark_evidence": {
            "source": _text((exact.get("price_evidence") or {}).get("source")) if isinstance(exact.get("price_evidence"), dict) else None,
            "provider_timestamp": _text((exact.get("price_evidence") or {}).get("provider_timestamp")) if isinstance(exact.get("price_evidence"), dict) else None,
        },
        "red_green_setup": setup_packet(exact.get("red_green_setup")),
        "reported_metrics": retained_reported_metrics(exact.get("reported_metrics")),
    }
    # The first decision *retained* before this exact cycle, not a claim about
    # the first market discovery. A simultaneous contradictory record is not
    # silently resolved using a lexicographic ID or the execution action.
    rows = await db.pm_decision_ledger.find(
        {"ticker": ticker, "decision_at": {"$lte": exact["decision_at"]}}, {"_id": 0}
    ).sort([("decision_at", 1), ("decision_id", 1)]).to_list(2)
    if rows:
        first = rows[0]
        first_at = _timestamp(first.get("decision_at"))
        second_at = _timestamp(rows[1].get("decision_at")) if len(rows) > 1 else None
        first_cycle = _text(first.get("cycle_id"))
        if (
            first_at is not None and first_at <= dt and first_at != second_at
            and first.get("ticker") == ticker and first_cycle
            and first.get("decision_id") == f"pm-decision:{first_cycle}:{ticker}"
            and first.get("evidence_ref") == f"pm-observation:{first_cycle}:{ticker}"
            and _text(first.get("action"))
        ):
            result["first_retained"] = _decision(first)
            result["first_retained_status"] = "FIRST_RETAINED_AS_OF_EXACT_DECISION"
        else:
            result["first_retained_status"] = "UNKNOWN_AMBIGUOUS_OR_INVALID_EARLIEST"
    return result


async def read_reference(db, cycle_id, ticker):
    """Bounded, prior-to-final-quote DB reads; never an order guard."""
    if not _text(cycle_id) or not _text(ticker):
        return {"status": "UNKNOWN", "reason": "missing_cycle_or_ticker", "exact": None, "first_retained": None}
    try:
        return await asyncio.wait_for(_lookup(db, cycle_id, ticker, _now()), timeout=LOOKUP_BUDGET_SECONDS)
    except Exception as exc:
        return {"status": "UNKNOWN", "reason": f"pm_reference_unavailable:{type(exc).__name__}", "exact": None, "first_retained": None}


def quote_snapshot(quote, *, fresh, age_seconds):
    source = quote if isinstance(quote, dict) else {}
    bid, ask = _positive(source.get("bid")), _positive(source.get("ask"))
    limit = _positive(source.get("limit_price"))
    ts = _timestamp(source.get("quote_time"))
    valid = bool(fresh and ts and ts <= _now() and bid and ask and ask >= bid and limit)
    return {
        "source": "Public_existing_execution_quote",
        "quote_time": _text(source.get("quote_time")),
        "freshness_check": "FRESH" if valid else "UNKNOWN_OR_UNUSABLE",
        "age_seconds": age_seconds if isinstance(age_seconds, (float, int)) and not isinstance(age_seconds, bool) and math.isfinite(age_seconds) else None,
        "bid": bid, "ask": ask, "limit_price": limit,
        "spread_bps": round((ask - bid) / ((ask + bid) / 2) * 10000, 6) if bid and ask and ask >= bid else None,
    }


def _reclaim(row, ref, final, now):
    # Source/lane is not setup evidence. The verified opening-reclaim packet
    # exists on newer main, but the current T-Dot classifier can label RED_GREEN
    # without that packet. Do not infer it from price or strategy name.
    lanes = {
        str(view.get("lane") or "").upper()
        for view in row.get("strategy_views") or [] if isinstance(view, dict)
    }
    is_rg = "RED_GREEN" in lanes or str(row.get("source_scan") or "").lower() == "lottery_red_green"
    result = {"status": "NOT_APPLICABLE", "reason": None, "setup": None, "distance_from_open_pct": None}
    if not is_rg:
        return result
    result["status"] = "UNKNOWN"
    packet = ref.get("red_green_setup")
    result["setup"] = packet
    if not packet:
        result["reason"] = "no_persisted_timestamped_reclaim_setup"
        return result
    if packet.get("status") != "VERIFIED" or packet.get("qualified") is not True or packet.get("version") != RECLAIM_VERSION or packet.get("source") != RECLAIM_SOURCE:
        result["reason"] = "setup_not_verified_and_qualified"
        return result
    quote_at = _timestamp(final.get("quote_time"))
    decision_at = _timestamp((ref.get("exact") or {}).get("decision_at"))
    last_bar = _timestamp(packet.get("last_bar_at"))
    reclaimed = _timestamp(packet.get("reclaimed_at"))
    opening = _positive(packet.get("session_open"))
    if (
        final.get("freshness_check") != "FRESH"
        or not all((quote_at, decision_at, last_bar, reclaimed, opening))
        or not (reclaimed <= last_bar + timedelta(minutes=1) <= decision_at <= quote_at <= now)
        or packet.get("session") != quote_at.astimezone(ET).date().isoformat()
        or packet.get("session") != reclaimed.astimezone(ET).date().isoformat()
    ):
        result["reason"] = "setup_quote_timestamp_or_session_unverified"
        return result
    from .public_sessions import session_now
    if session_now(quote_at) != "CORE":
        result["reason"] = "regular_session_quote_required"
        return result
    bid, ask = final["bid"], final["ask"]
    result["distance_from_open_pct"] = _pct(final["limit_price"], opening)
    # A quote straddling the opening level is ambiguous. A two-sided quote
    # strictly above supports price-only hold; this doesn't prove new volume
    # confirmation or a continuous intraday reclaim path since discovery.
    if bid > opening:
        result["status"] = "PRICE_ABOVE_OPEN"
    elif ask <= opening:
        result["status"] = "PRICE_AT_OR_BELOW_OPEN"
    else:
        result["status"] = "QUOTE_STRADDLES_OPEN"
    result["reason"] = "price_only_shadow_not_full_setup_requalification"
    return result



def _shadow_timing(reference, final, captured_at, *, thesis_conflict):
    """Exact pre-submit chronology only, not time-to-broker-fill."""
    decision_at = _timestamp((reference.get("exact") or {}).get("decision_at"))
    quote_at = _timestamp(final.get("quote_time"))
    capture_at = _timestamp(captured_at)
    result = {
        "basis": "decision_to_final_quote_and_pre_submit_capture_not_fill_latency",
        "threshold_basis": "decision_to_capture_seconds",
        "status": "UNKNOWN",
        "reason": None,
        "decision_to_final_quote_seconds": None,
        "decision_to_capture_seconds": None,
        "hypothetical_decision_age_over_60_seconds": None,
    }
    if reference.get("status") != "EXACT_RETAINED_DECISION" or thesis_conflict:
        result["reason"] = "exact_decision_unavailable_or_thesis_mismatch"
        return result
    if not decision_at or not quote_at or not capture_at or final.get("freshness_check") != "FRESH":
        result["reason"] = "valid_decision_quote_capture_timestamps_unavailable"
        return result
    if not decision_at <= quote_at <= capture_at:
        result["reason"] = "future_or_negative_timestamp_chronology"
        return result
    quote_seconds = (quote_at - decision_at).total_seconds()
    capture_seconds = (capture_at - decision_at).total_seconds()
    result.update(
        status="MEASURED",
        decision_to_final_quote_seconds=round(quote_seconds, 6),
        decision_to_capture_seconds=round(capture_seconds, 6),
        hypothetical_decision_age_over_60_seconds=capture_seconds > 60,
    )
    return result

def build_packet(row, *, cycle_id, ticker, reference, initial, final, captured_at=None):
    now = captured_at or _now()
    exact = reference.get("exact") or {}
    pm_mark = _positive(exact.get("pm_mark"))
    candidate_mark = _positive(row.get("price"))
    # Do not use the order limit as a replacement for a missing PM mark.
    final_mark = final.get("limit_price") if final.get("freshness_check") == "FRESH" else None
    initial_mark = initial.get("limit_price") if initial.get("freshness_check") == "FRESH" else None
    exact_thesis, candidate_thesis = exact.get("thesis_id"), _text(row.get("thesis_id"))
    thesis_conflict = bool(exact_thesis and candidate_thesis and exact_thesis != candidate_thesis)
    bankable_pm_mark = pm_mark if pm_mark == candidate_mark and not thesis_conflict else None
    drift = _pct(final_mark, bankable_pm_mark)
    return {
        "schema_version": VERSION, "research_only": True, "execution_effect": "NONE",
        "captured_at": now.isoformat(), "capture_status": "CAPTURED", "cycle_id": cycle_id, "ticker": ticker,
        "reference": reference,
        "received_pm_row": {
            "action_at_execution": _text(row.get("action")),
            "pre_execution_action": _text(row.get("pre_execution_action")),
            "thesis_id": _text(row.get("thesis_id")), "scoring_version": _text(row.get("scoring_version")),
            "strategy_profile": _text(row.get("strategy_profile")), "source_scan": _text(row.get("source_scan")),
            "mark": candidate_mark,
            "source": _text((row.get("price_evidence") or {}).get("source")) if isinstance(row.get("price_evidence"), dict) else None,
            "provider_timestamp": _text((row.get("price_evidence") or {}).get("provider_timestamp")) if isinstance(row.get("price_evidence"), dict) else None,
            "setup_entry_price": _positive(row.get("entry") or row.get("entry_price")),
            "setup_entry_timestamp": None,  # no independent setup-entry clock on this PM contract
        },
        "initial_quote": initial, "refreshed_quote": final,
        "shadow_repricing": {
            "basis": "final_limit_vs_exact_retained_pm_mark_not_fill_or_executable_setup_price",
            "status": "MEASURED" if drift is not None else "UNKNOWN",
            "pm_mark_consistency": "MATCH" if bankable_pm_mark else "MISSING_OR_DIFFERENT",
            "thesis_consistency": ("MISMATCH" if thesis_conflict else "MATCH" if exact_thesis and candidate_thesis else "UNKNOWN"),
            "pm_provider_time_status": "PRESENT" if _timestamp((reference.get("mark_evidence") or {}).get("provider_timestamp")) else "UNKNOWN",
            "final_vs_pm_mark_pct": drift,
            "hypothetical_adverse_over_1pct": drift > 1 if drift is not None else None,
            "refreshed_vs_initial_quote_pct": _pct(final_mark, initial_mark),
        },
        "shadow_timing": _shadow_timing(reference, final, now, thesis_conflict=thesis_conflict),
        "red_green_reclaim": (_reclaim(row, reference, final, now) if not thesis_conflict else {"status": "UNKNOWN", "reason": "decision_thesis_mismatch", "setup": None, "distance_from_open_pct": None}),
    }


def fill_evidence(trade, order, *, observed_at=None):
    """Persist cumulative broker facts, not inferred or allocated individual fills."""
    if trade.get("broker_imported") or (trade.get("entry_evidence") or {}).get("schema_version") != VERSION:
        return None
    broker_id = _text(str(trade.get("public_order_id") or ""))
    client_id = _text(trade.get("client_order_id"))
    payload_id = order.get("orderId") or order.get("id")
    if not broker_id or not client_id or (payload_id and str(payload_id) != broker_id):
        return None
    # Require the same submitted receipt; imported records and unknown order
    # receipts must not be retroactively attributed to a PM decision.
    receipt = trade.get("entry_submission_evidence") or {}
    if receipt.get("client_order_id") != client_id or str(receipt.get("broker_order_id")) != broker_id:
        return None
    qty_value = order.get("filledQuantity", order.get("filled_quantity"))
    qty = _positive(qty_value)
    if not isinstance(qty_value, bool) and qty_value in (0, "0", "0.0"):
        qty = 0.0
    avg = _positive(order.get("averagePrice") or order.get("average_price"))
    packet = trade["entry_evidence"]
    shadow = packet.get("shadow_repricing") or {}
    pm_mark = _positive((packet.get("reference", {}).get("exact") or {}).get("pm_mark")) if shadow.get("pm_mark_consistency") == "MATCH" else None
    quote_limit = _positive((packet.get("refreshed_quote") or {}).get("limit_price"))
    facts = {
        "schema_version": VERSION, "basis": "broker_order_cumulative_not_individual_fill_allocations",
        "client_order_id": client_id, "broker_order_id": broker_id,
        "status": _text(order.get("status")),
        "cumulative_quantity": qty, "cumulative_average_price": avg,
        "broker_updated_at": _text(order.get("updatedAt") or order.get("updated_at")),
        "individual_fill_allocations_status": "UNKNOWN_NOT_PROVIDED_BY_CUMULATIVE_ORDER_RECEIPT",
        "value_status": "KNOWN" if qty and avg else "ZERO_QUANTITY_REPORTED" if qty == 0 else "UNKNOWN_OR_INCOMPLETE",
        "cumulative_fill_vs_pm_mark_pct": _pct(avg, pm_mark) if qty else None,
        "cumulative_fill_vs_submitted_limit_pct": _pct(avg, quote_limit) if qty else None,
    }
    existing = trade.get("entry_fill_evidence") or {}
    if all(existing.get(key) == val for key, val in facts.items()):
        return existing  # preserve observation time on replay after restart
    prior_qty = _positive(existing.get("cumulative_quantity"))
    if prior_qty and (qty is None or qty < prior_qty):
        # Preserve the best prior broker receipt rather than overwriting a
        # cumulative sequence with a stale/regressed observation.
        return existing
    return {**facts, "observed_at": (observed_at or _now()).isoformat()}
