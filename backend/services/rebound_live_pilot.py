"""Tracking for ordinary PM and explicitly authorized rebound-policy orders."""

import hashlib
from datetime import datetime, timezone

from .db import get_db
from .strategy_cohort_review import number, snapshot

PILOT_ID = "rebound-live-2026-12-14-v1"
STRATEGIES = frozenset({"lottery_day2_continuation", "lottery_serial_runner",
                        "lottery_supernova", "lottery_signal_confluence"})


def active(config, now):
    if config.get("enabled") is not True or config.get("pilot_id") != PILOT_ID:
        return False
    try:
        start = datetime.fromisoformat(config["starts_at"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(config["ends_at"].replace("Z", "+00:00"))
        return start <= now < end
    except (KeyError, TypeError, ValueError):
        return False


def classify(source, first_cycle, cycle_id):
    scanner = source.get("strategy_scanner") or {}
    sid = scanner.get("screener_id") or source.get("screener_id") or source.get("source_scan") or scanner.get("id")
    if sid not in STRATEGIES or source.get("read_only") or source.get("pm_routable") is False:
        return None
    if str(source.get("direction") or "BULLISH").upper() != "BULLISH":
        return None
    protocol = snapshot(source, sid, first_strategy_sighting=bool(cycle_id and first_cycle == cycle_id))
    return {"strategy_id": sid, "protocol": protocol,
            "prior_close": (source.get("discovery_evidence") or {}).get("prior_close")}


async def prepare(rows, recommendations, *, cycle_id, now=None):
    """Freeze source-specific eligibility; never alter action, allocation or exits."""
    db = get_db()
    now = now or datetime.now(timezone.utc)
    config = await db.bot_state.find_one({"_id": "rebound_live_pilot"}, {"_id": 0}) or {}
    if not active(config, now):
        return {"pilot_id": PILOT_ID, "status": "INACTIVE"}
    seed = await db.bot_state.find_one({"_id": "strategy_cohort_first_seen_seed"}, {"_id": 0}) or {}
    if seed.get("complete") is not True:
        return {"pilot_id": PILOT_ID, "status": "FIRST_SEEN_HISTORY_UNAVAILABLE"}
    grouped = {}
    considered = 0
    sources_by_key = []
    for source in rows:
        if considered >= 2000:
            break
        scanner = source.get("strategy_scanner") or {}
        sid = scanner.get("screener_id") or source.get("screener_id") or source.get("source_scan") or scanner.get("id")
        if sid not in STRATEGIES:
            continue
        considered += 1
        ticker = str(source.get("ticker") or "").upper().strip()
        if not ticker:
            continue
        key = hashlib.sha256(f"{sid}|{ticker}".encode()).hexdigest()[:32]
        sources_by_key.append((key, source, ticker, sid))
    keys = list({key for key, _, _, _ in sources_by_key})
    first_rows = await db.strategy_first_seen.find({"_id": {"$in": keys}}, {"_id": 1, "first_cycle_id": 1}).to_list(2001) if keys else []
    first_by_key = {row["_id"]: row for row in first_rows}
    for key, source, ticker, sid in sources_by_key:
        first = first_by_key.get(key) or {}
        item = classify(source, first.get("first_cycle_id"), cycle_id)
        if not item or item["protocol"]["first_rebound"]["matched"] is not True:
            continue
        grouped.setdefault(ticker, {})[sid] = item
    by_ticker = {str(r.get("ticker") or "").upper(): r for r in recommendations}
    tagged = 0
    for ticker, sources in grouped.items():
        row = by_ticker.get(ticker)
        packet = {"pilot_id": PILOT_ID, "qualifying_strategies": sorted(sources),
                  "enabled": True, "starts_at": config["starts_at"], "ends_at": config["ends_at"],
                  "qualifying_evidence": list(sources.values()), "classified_at": now.isoformat(),
                  "cycle_id": cycle_id, "original_pm_action": (row or {}).get("action"),
                  "entry_policy": "EXISTING_PM_APPROVAL_REQUIRED", "allocation_policy": "EXISTING_PUBLIC_6_USD",
                  "entry_count_cap": None, "exit_policy": "EXISTING_RATCHET_UNCHANGED",
                  "session_policy": "EXISTING_BROKER_VALID_LIMIT_ORDERS_ALL_ELIGIBLE_SESSIONS"}
        if row and row.get("rebound_entry_policy"):
            packet["entry_policy"] = row["rebound_entry_policy"]["version"]
            packet["original_pm_action"] = (row["rebound_entry_policy"].get("baseline_merged_pm") or {}).get("action")
            packet["day2_rebounds_enabled"] = config.get("day2_rebounds_enabled") is True
        key = hashlib.sha256(f"{PILOT_ID}|{cycle_id}|{ticker}".encode()).hexdigest()[:32]
        await db.rebound_live_opportunities.update_one({"_id": key}, {"$setOnInsert": {
            **packet, "ticker": ticker, "status": "SIGNAL_RECORDED",
            "pm_allocation_usd": (row or {}).get("allocation_usd"),
            "pm_route": (row or {}).get("route") or (row or {}).get("preferred_route"),
        }}, upsert=True)
        if row is not None:
            row["rebound_pilot"] = packet
            tagged += 1
    return {"pilot_id": PILOT_ID, "status": "ACTIVE", "qualified_unique_tickers": len(grouped),
            "tagged_pm_rows": tagged, "source_rows_considered": considered,
            "truncated": considered >= 2000, "entry_override": False, "entry_count_cap": None}


def at_submission(packet, price, *, now=None):
    """Recheck cohort membership at the final live quote; never gate an order."""
    now = now or datetime.now(timezone.utc)
    if not packet or not active(packet, now) or number(price) is None or price <= 0:
        return {}
    eligible = []
    for item in packet.get("qualifying_evidence") or []:
        protocol = item.get("protocol") or {}
        conditions = (protocol.get("first_rebound") or {}).get("conditions") or {}
        sid = item.get("strategy_id")
        previous = number(item.get("prior_close"))
        if sid in STRATEGIES and protocol.get("first_rebound", {}).get("matched") is True and conditions.get("first_retained_strategy_sighting") is True and previous and price >= previous * 1.05:
            eligible.append(sid)
    if not eligible:
        return {}
    return {**packet, "qualifying_strategies": sorted(set(eligible)),
            "submission_quote_price": price, "submission_classified_at": now.isoformat()}


async def record_execution(rows, execution, *, cycle_id):
    """Submission is not a fill; retain every rejection without inventing P&L."""
    submitted = {r.get("ticker"): r for r in execution.get("executed") or []}
    rejected = {r.get("ticker"): r for r in execution.get("rejected") or []}
    for row in rows:
        packet = row.get("rebound_pilot") or {}
        if packet.get("pilot_id") != PILOT_ID:
            continue
        ticker = row["ticker"]
        key = hashlib.sha256(f"{PILOT_ID}|{cycle_id}|{ticker}".encode()).hexdigest()[:32]
        state = "SUBMITTED_NOT_FILL_VERIFIED" if ticker in submitted else "NOT_SUBMITTED"
        await get_db().rebound_live_opportunities.update_one({"_id": key}, {"$set": {
            "status": state, "submission": submitted.get(ticker), "rejection": rejected.get(ticker),
            "pilot_at_submission": bool((submitted.get(ticker) or {}).get("rebound_pilot")),
            "execution_reason": execution.get("reason"), "pm_action": row.get("action"),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }})


def verified_outcome(trade):
    from .public_execution import _public_learning_record

    record = _public_learning_record(trade)
    if not record["outcome_verified"] or record["status"] != "CLOSED" or trade.get("accounting_verified") is not True or number(trade.get("realized_pnl")) is None or number(trade.get("realized_pl_pct")) is None:
        record.update(realized_pnl=None, realized_pct=None, outcome_verified=False)
    return {**record, "pilot": trade.get("rebound_pilot"), "rebound_entry_policy": trade.get("rebound_entry_policy"),
            "entry_session": trade.get("entry_session"), "entry_order_shape": trade.get("entry_order_shape")}


async def latest():
    db = get_db()
    config = await db.bot_state.find_one({"_id": "rebound_live_pilot"}, {"_id": 0}) or {}
    opportunities = await db.rebound_live_opportunities.find({"pilot_id": PILOT_ID}, {"_id": 0}).to_list(2001)
    trades = await db.tf_trades.find({"broker_base": "public", "rebound_pilot.pilot_id": PILOT_ID}, {"_id": 0}).to_list(2001)
    outcomes = [verified_outcome(t) for t in trades[:2000]]
    verified = [t for t in outcomes if t["outcome_verified"]]
    by_session = {}
    for session in sorted({str(t.get("entry_session") or "UNKNOWN") for t in outcomes}):
        subset = [t for t in outcomes if str(t.get("entry_session") or "UNKNOWN") == session]
        closed = [t for t in subset if t["outcome_verified"]]
        by_session[session] = {"trade_records": len(subset), "verified_closes": len(closed),
                               "wins": sum(t["realized_pnl"] > 0 for t in closed),
                               "losses": sum(t["realized_pnl"] < 0 for t in closed),
                               "realized_pnl": sum(t["realized_pnl"] for t in closed) if closed else None}
    return {"config": config, "active_now": active(config, datetime.now(timezone.utc)),
            "opportunities": opportunities[:2000], "trade_outcomes": outcomes,
            "new_entry_policy_trade_records": sum(bool(t.get("rebound_entry_policy")) for t in outcomes),
            "ordinary_pm_trade_records": sum(not t.get("rebound_entry_policy") for t in outcomes),
            "by_order_session": by_session,
            "verified_closed_count": len(verified),
            "verified_realized_pnl": sum(t["realized_pnl"] for t in verified) if verified else None,
            "truncated": len(opportunities) > 2000 or len(trades) > 2000,
            "warning": "Only broker-verified closes contribute realized results; submissions are not fills. No automatic strategy promotion."}
