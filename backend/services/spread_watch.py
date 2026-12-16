"""Short-lived, Public-only follow-up for approvals blocked by wide spreads."""
import asyncio
import math
import os
from datetime import datetime, timedelta, timezone

from . import advisory_locks, execution_safety, public_api, public_execution, public_quote_refresh
from .db import get_db

STATE_KEY = "public_entry_spread_watch"
RESULT_KEY = "public_entry_spread_watch_result"
WINDOW = timedelta(minutes=15)
MAX_SYMBOLS = 25
WIDE_REASON = "public_execution_quote_spread_too_wide"
MODE = "SHADOW_ONLY"
LIVE = "LIVE"
_FINAL = {"EXPIRED", "ATTEMPTING", "SUBMITTED", "REJECTED", "OUTCOME_UNKNOWN"}


def _live_enabled():
    yes = {"true", "1", "yes", "on"}
    return (os.environ.get("ENABLE_TRADE_EXECUTION", "false").strip().lower() in yes
            and os.environ.get("PUBLIC_SPREAD_WATCH_LIVE", "true").strip().lower() in yes
            and public_execution.enabled())


def _price(value):
    try:
        price = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return price if math.isfinite(price) and price > 0 else None


async def capture(*, cycle_id, pm_rows, equity_execution, now=None):
    """Replace the previous packet in one write, including on a no-setup cycle."""
    now = now or datetime.now(timezone.utc)
    submitted = {r.get("ticker") for r in equity_execution.get("executed") or []}
    eligible = {}
    for row in pm_rows:
        ticker = row.get("ticker")
        if not ticker or ticker in submitted or row.get("action") not in {"STARTER", "ACCUMULATE"}:
            continue
        if any(str(row.get(key) or "").upper() == "OPTION" for key in ("route", "preferred_route")):
            continue
        ceiling = _price(row.get("entry_high")) or _price(row.get("price"))
        stop, target = _price(row.get("stop")), _price(row.get("target"))
        if not _price(row.get("allocation_usd")) or not (ceiling and stop and target and stop < ceiling < target):
            continue
        eligible[ticker] = {"ticker": ticker, "strategy_id": _strategy(row),
                            "entry_ceiling": ceiling, "stop": stop, "target": target}

    rows = {}
    for rejection in equity_execution.get("rejected") or []:
        ticker = rejection.get("ticker")
        if ticker not in eligible or rejection.get("reason") != WIDE_REASON:
            continue
        diagnostic = rejection.get("quote_diagnostic") or {}
        rows[ticker] = {**eligible[ticker], "initial_spread_bps": diagnostic.get("spread_bps"), "status": "WAITING"}
    watch = list(rows.values())[:MAX_SYMBOLS]
    mode = LIVE if _live_enabled() else MODE
    await get_db().bot_state.update_one(
        {"_id": STATE_KEY},
        {"$set": {"cycle_id": cycle_id, "mode": mode, "rows": watch, "queued_at": now.isoformat(),
                  "expires_at": (now + WINDOW).isoformat(), "last_check_at": None}},
        upsert=True,
    )
    return {"mode": mode, "queued": len(watch), "overflow": max(0, len(rows) - MAX_SYMBOLS)}


async def _observe(now):
    """Check one quote batch without holding the full scan lock."""
    db = get_db()
    packet = await db.bot_state.find_one({"_id": STATE_KEY}, {"_id": 0}) or {}
    rows = packet.get("rows") or []
    if not rows or packet.get("mode") not in {MODE, LIVE}:
        return
    prior = await db.bot_state.find_one({"_id": RESULT_KEY}, {"_id": 0}) or {}
    if prior.get("cycle_id") == packet.get("cycle_id") and prior.get("queued_at") == packet.get("queued_at"):
        rows = prior.get("rows") or rows
    active = [r for r in rows if r["status"] not in _FINAL]
    if not active:
        return
    expires = datetime.fromisoformat(packet["expires_at"])
    if now >= expires:
        for row in active:
            row["status"] = "EXPIRED"
    else:
        async with public_api.PublicAPIClient(use_sdk=False) as client:
            result = await public_quote_refresh.fetch(client, [r["ticker"] for r in active], attempts=1)
        checked_at = datetime.fromisoformat(result["checked_at"])
        diagnostics = {d["ticker"]: d for d in result["rows"]}
        for row in active:
            quote = diagnostics.get(row["ticker"]) or {}
            row["last_quote"] = quote
            if checked_at >= expires:
                row["status"] = "EXPIRED"
            elif not quote.get("fresh"):
                row["status"] = "SPREAD_WIDE" if quote.get("quote_reason") == WIDE_REASON else "QUOTE_UNAVAILABLE"
            elif not row["stop"] < quote["price"] <= row["entry_ceiling"]:
                row["status"] = "OUTSIDE_ENTRY_RANGE"
            else:
                row["status"] = "INSIDE_SPREAD_AND_LIMIT"
                row.setdefault("first_eligible_quote_at", checked_at.isoformat())
                if quote["ask"] <= row["entry_ceiling"]:
                    row.setdefault("first_ask_inside_ceiling_at", checked_at.isoformat())
    await _save(db, packet, rows, now)
    return packet, rows, expires


async def _save(db, packet, rows, now):
    await db.bot_state.update_one(
        {"_id": RESULT_KEY},
        {"$set": {"cycle_id": packet["cycle_id"], "queued_at": packet["queued_at"], "mode": packet["mode"],
                  "rows": rows, "last_check_at": now.isoformat()}},
        upsert=True,
    )


def _strategy(row):
    entry = row.get("entry_strategy") or {}
    chosen = entry.get("strategy_id") if entry.get("approved") is True else None
    return chosen or row.get("source_scan") or "CORE"


async def _submit_one(packet, rows, expires):
    ready = next((row for row in rows if row["status"] == "INSIDE_SPREAD_AND_LIMIT"), None)
    if ready is None or not _live_enabled() or datetime.now(timezone.utc) >= expires:
        return
    lease = await advisory_locks.try_acquire("case-capital:terminal:full-cycle")
    if lease is None:
        return
    try:
        db = get_db()
        latest = await db.scan_results.find_one({}, {"_id": 0, "cycle_id": 1, "full_cycle_finished_at": 1,
                                                    "lock_lost": 1, "pm_payload": 1}, sort=[("finished_at", -1)]) or {}
        # A newer scan or a partial cycle is not authority to replay this approval.
        if latest.get("cycle_id") != packet["cycle_id"] or not latest.get("full_cycle_finished_at") or latest.get("lock_lost"):
            return
        prior = await db.bot_state.find_one({"_id": RESULT_KEY}, {"_id": 0}) or {}
        if prior.get("cycle_id") != packet["cycle_id"] or prior.get("queued_at") != packet["queued_at"]:
            return
        prior_row = next((r for r in prior.get("rows", []) if r["ticker"] == ready["ticker"]), {})
        if prior_row.get("status") in _FINAL:
            return
        pm = next((row for row in (latest.get("pm_payload") or {}).get("recommendations", [])
                   if row.get("ticker") == ready["ticker"] and row.get("action") in {"STARTER", "ACCUMULATE"}
                   and _strategy(row) == ready["strategy_id"]), None)
        if pm is None or not await lease.healthy() or datetime.now(timezone.utc) >= expires:
            return

        # Persist before calling the broker. A crash or a lost response isn't
        # permission to replay a possibly-submitted entry on the next tick.
        attempt_id = execution_safety.stable_client_order_id(
            "public_spread_watch", packet["cycle_id"], ready["ticker"], prefix="spread",
        )
        attempt = await execution_safety.claim_execution_intent(
            scope="public_spread_watch", client_order_id=attempt_id, symbol=ready["ticker"], side="buy",
            metadata={"cycle_id": packet["cycle_id"], "entry_ceiling": ready["entry_ceiling"]},
        )
        if not attempt.get("ok"):
            return
        ready["status"] = "ATTEMPTING"
        await _save(db, packet, rows, datetime.now(timezone.utc))
        try:
            outcome = await public_execution.execute_pm_equity(
                [pm], cycle_id=packet["cycle_id"],
                watch_entry={"deadline": expires, "ceiling": ready["entry_ceiling"]},
            )
        except Exception:
            ready["status"] = "OUTCOME_UNKNOWN"
            await _save(db, packet, rows, datetime.now(timezone.utc))
            raise
        sent = (outcome.get("executed") or [{}])[0]
        rejected = (outcome.get("rejected") or [{}])[0]
        reason = rejected.get("reason") or outcome.get("reason")
        ready["status"] = "SUBMITTED" if sent.get("order_id") else "REJECTED"
        if reason in {"public_preflight_or_submission_failed", "public_submission_missing_order_id"}:
            ready["status"] = "OUTCOME_UNKNOWN"
        ready.update(order_id=sent.get("order_id"), execution_reason=reason)
        await _save(db, packet, rows, datetime.now(timezone.utc))
    finally:
        await lease.release()


async def check(*, now=None, allow_submission=True):
    observed = await asyncio.wait_for(_observe(now or datetime.now(timezone.utc)), timeout=8)
    if observed and observed[0]["mode"] == LIVE and allow_submission:
        # Do not cancel the broker call as part of the read-only poll timeout.
        await _submit_one(*observed)
