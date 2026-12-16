"""Short-lived, Public-only follow-up for approvals blocked by wide spreads."""
import asyncio
import math
from datetime import datetime, timedelta, timezone

from . import public_api, public_quote_refresh
from .db import get_db

STATE_KEY = "public_entry_spread_watch"
RESULT_KEY = "public_entry_spread_watch_result"
WINDOW = timedelta(minutes=15)
MAX_SYMBOLS = 25
WIDE_REASON = "public_execution_quote_spread_too_wide"
MODE = "SHADOW_ONLY"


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
        entry = row.get("entry_strategy") or {}
        strategy = entry.get("strategy_id") if entry.get("approved") is True else None
        eligible[ticker] = {"ticker": ticker, "strategy_id": strategy or row.get("source_scan") or "CORE",
                            "entry_ceiling": ceiling, "stop": stop, "target": target}

    rows = {}
    for rejection in equity_execution.get("rejected") or []:
        ticker = rejection.get("ticker")
        if ticker not in eligible or rejection.get("reason") != WIDE_REASON:
            continue
        diagnostic = rejection.get("quote_diagnostic") or {}
        rows[ticker] = {**eligible[ticker], "initial_spread_bps": diagnostic.get("spread_bps"), "status": "WAITING"}
    watch = list(rows.values())[:MAX_SYMBOLS]
    await get_db().bot_state.update_one(
        {"_id": STATE_KEY},
        {"$set": {"cycle_id": cycle_id, "mode": MODE, "rows": watch, "queued_at": now.isoformat(),
                  "expires_at": (now + WINDOW).isoformat(), "last_check_at": None}},
        upsert=True,
    )
    return {"mode": MODE, "queued": len(watch), "overflow": max(0, len(rows) - MAX_SYMBOLS)}


async def check(*, now=None):
    """One batch only. A watched limit is a quote observation, never a fill."""
    db = get_db()
    now = now or datetime.now(timezone.utc)
    packet = await db.bot_state.find_one({"_id": STATE_KEY}, {"_id": 0}) or {}
    rows = packet.get("rows") or []
    if not rows or packet.get("mode") != MODE:
        return
    prior = await db.bot_state.find_one({"_id": RESULT_KEY}, {"_id": 0}) or {}
    if prior.get("cycle_id") == packet.get("cycle_id") and prior.get("queued_at") == packet.get("queued_at"):
        rows = prior.get("rows") or rows
    active = [r for r in rows if r["status"] != "EXPIRED"]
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
    # Keep results separate: an in-flight poll cannot overwrite newer input.
    # Readers match the cycle and queue timestamp before showing the result.
    await db.bot_state.update_one(
        {"_id": RESULT_KEY},
        {"$set": {"cycle_id": packet["cycle_id"], "queued_at": packet["queued_at"], "mode": MODE,
                  "rows": rows, "last_check_at": now.isoformat()}},
        upsert=True,
    )
