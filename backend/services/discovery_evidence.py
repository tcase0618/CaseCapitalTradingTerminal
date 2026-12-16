"""Public-only, timestamped discovery inputs. No execution or scoring authority."""

from __future__ import annotations

import asyncio
import math
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
VERSION = "public-discovery-evidence-v1"


def number(value):
    try:
        value = float(value)
        return value if math.isfinite(value) and value > 0 else None
    except (TypeError, ValueError):
        return None


def timestamp(value):
    try:
        value = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return value.astimezone(timezone.utc) if value.tzinfo else None
    except (TypeError, ValueError):
        return None


@lru_cache(maxsize=16)
def sessions_for(day):
    import exchange_calendars as xcals

    day = datetime.fromisoformat(day).date()
    cal = xcals.get_calendar(
        "XNYS", start=str(day - timedelta(days=180)), end=str(day + timedelta(days=10))
    )
    return tuple(
        {
            "day": str(d.date()),
            "open": r["open"].to_pydatetime(),
            "close": r["close"].to_pydatetime(),
        }
        for d, r in cal.schedule.iterrows()
    )


def daily_evidence(payload, now, sessions):
    completed = {s["day"] for s in sessions if s["close"] < now}
    book, duplicates = {}, set()
    for raw in payload.get("bars") or []:
        day = str(raw.get("timestamp") or "")[:10]
        values = {k: number(raw.get(k)) for k in ("open", "high", "low", "close")}
        if day not in completed or not all(values.values()):
            continue
        if (
            not values["low"]
            <= min(values["open"], values["close"])
            <= max(values["open"], values["close"])
            <= values["high"]
        ):
            continue
        if day in book:
            duplicates.add(day)
        book[day] = values
    book = {day: values for day, values in book.items() if day not in duplicates}
    needed = sorted(completed)[-21:]
    if len(needed) < 21 or any(day not in book for day in needed):
        return {"status": "INCOMPLETE_COMPLETED_SESSIONS", "version": VERSION}
    ordered = [book[day] for day in needed]
    discontinuity = any(
        b["open"] / a["close"] > 4 or b["open"] / a["close"] < 0.25
        for a, b in zip(ordered, ordered[1:])
    )
    if discontinuity:
        return {"status": "PRICE_BASIS_REQUIRES_REVIEW", "version": VERSION}
    events = [
        {"day": day, "gain_pct": round((bar["close"] / previous["close"] - 1) * 100, 4)}
        for day, previous, bar in zip(needed[1:], ordered, ordered[1:])
        if bar["close"] / previous["close"] >= 1.20
    ]
    return {
        "status": "VERIFIED",
        "version": VERSION,
        "source": "Public_completed_daily_bars",
        "asof_session": needed[-1],
        "observed_at": now.isoformat(),
        "prior_high": max(bar["high"] for bar in ordered[-20:]),
        "prior_runner_events": events,
        "runner_definition": "completed_session_close_gain_at_least_20pct",
        "session_count": 20,
        "prior_close": ordered[-1]["close"],
        "prior5_return_pct": (ordered[-1]["close"] / ordered[-6]["close"] - 1)*100,
        "prior20_return_pct": (ordered[-1]["close"] / ordered[0]["close"] - 1)*100,
    }


def intraday_evidence(payload, now, sessions):
    today = str(now.astimezone(NY).date())
    session = next((s for s in sessions if s["day"] == today), None)
    bars = []
    for raw in (payload.get("regularMarket") or {}).get("bars") or []:
        at = timestamp(raw.get("timestamp"))
        values = {k: number(raw.get(k)) for k in ("open", "high", "low", "close")}
        if (
            not session
            or not at
            or not all(values.values())
            or at.second
            or at.microsecond
        ):
            continue
        if (
            not session["open"] <= at < session["close"]
            or at + timedelta(minutes=1) > now
        ):
            continue
        if (
            not values["low"]
            <= min(values["open"], values["close"])
            <= max(values["open"], values["close"])
            <= values["high"]
        ):
            continue
        bars.append((at, values))
    bars.sort(key=lambda x: x[0])
    if (
        not bars
        or bars[0][0] != session["open"]
        or len({at for at, _ in bars}) != len(bars)
    ):
        return {
            "status": "MISSING_SESSION_OPEN",
            "version": VERSION,
            "qualified": False,
        }
    # Gaps could hide a crossing. Never infer one from an incomplete minute path.
    if any(b[0] - a[0] != timedelta(minutes=1) for a, b in zip(bars, bars[1:])):
        return {
            "status": "INCOMPLETE_MINUTE_PATH",
            "version": VERSION,
            "qualified": False,
        }
    opening = bars[0][1]["open"]
    went_red = False
    reclaimed_at = None
    for at, bar in bars:
        if went_red and bar["close"] > opening:
            reclaimed_at = at + timedelta(minutes=1)
        went_red = went_red or bar["low"] < opening
    return {
        "status": "VERIFIED",
        "version": VERSION,
        "source": "Public_DAY_ONE_MINUTE_REGULAR_HOURS",
        "session": today,
        "day_high": max(b["high"] for _, b in bars),
        "day_low": min(b["low"] for _, b in bars),
        "session_open": opening,
        "last_bar_at": bars[-1][0].isoformat(),
        "qualified": bool(reclaimed_at and bars[-1][1]["close"] > opening),
        "reclaimed_at": reclaimed_at.isoformat() if reclaimed_at else None,
    }


async def enrich(rows, *, include_intraday=False, now=None, budget_seconds=20):
    """Bounded, session-keyed input collection; unavailable fields stay unknown.

    History caches store a compact derived packet, not a year of candles.
    Target evidence is supplied only above the candidate's mark.
    """
    from . import public_api
    from .db import get_db

    if not rows:
        return rows
    now = now or datetime.now(timezone.utc)
    try:
        sessions = sessions_for(str(now.astimezone(NY).date()))
        prior = max(s["day"] for s in sessions if s["close"] < now)
    except Exception as exc:
        for row in rows:
            row["discovery_evidence"] = {
                "status": f"CALENDAR_UNAVAILABLE:{type(exc).__name__}",
                "version": VERSION,
            }
        return rows
    db, sem = get_db(), asyncio.Semaphore(4)
    grouped = {}
    for row in rows:
        symbol = str(row.get("ticker") or "").upper()
        if symbol:
            grouped.setdefault(symbol, []).append(row)

    def attach_daily(group, packet):
        for row in group:
            row["discovery_evidence"] = packet
            if packet.get("status") == "VERIFIED":
                row["prior_runner_events"] = packet["prior_runner_events"]
                price = number(row.get("price"))
                if not row.get("prior_high") and price and packet["prior_high"] > price:
                    row["prior_high"] = packet["prior_high"]
                    row["structure_target_source"] = packet["source"]

    # Attach cached daily evidence before scheduling per-symbol requests:
    # otherwise an intraday request can keep a cache hit waiting behind it.
    keys = {f"discovery_daily:{symbol}": symbol for symbol in grouped}
    cached = {}
    try:
        docs = await asyncio.wait_for(
            db.bot_state.find({"_id": {"$in": list(keys)}, "status": "VERIFIED", "version": VERSION,
                               "asof_session": prior}).to_list(len(keys)), timeout=2,
        ) if keys else []
    except Exception:
        docs = []
    for packet in docs:
        symbol = keys.get(packet.get("_id"))
        if not symbol or not {"prior5_return_pct", "prior_high", "prior_runner_events"} <= packet.keys():
            continue
        cached[symbol] = {k: v for k, v in packet.items() if k != "_id"}
        attach_daily(grouped[symbol], cached[symbol])

    async def one(symbol, group, client):
        async with sem:
            try:
                if symbol not in cached:
                    packet = daily_evidence(
                        await asyncio.wait_for(client.bars(symbol, days=90), timeout=5),
                        now,
                        sessions,
                    )
                    attach_daily(group, packet)
                    if packet.get("status") == "VERIFIED":
                        # One rolling packet per symbol avoids unbounded cache growth.
                        await db.bot_state.update_one(
                            {"_id": f"discovery_daily:{symbol}"},
                            {"$set": packet},
                            upsert=True,
                        )
                if include_intraday:
                    raw = await asyncio.wait_for(
                        client.intraday_bars(symbol, trading_session="REGULAR_HOURS"),
                        timeout=5,
                    )
                    intraday = intraday_evidence(raw, now, sessions)
                    for row in group:
                        row["red_green_setup"] = dict(intraday)
                        mark_at = timestamp(row.get("price_timestamp"))
                        verified_mark = bool(
                            mark_at
                            and str(mark_at.astimezone(NY).date())
                            == intraday.get("session")
                            and timedelta(0) <= now - mark_at <= timedelta(minutes=5)
                        )
                        if intraday.get("status") == "VERIFIED" and verified_mark:
                            row["day_high"], row["day_low"] = (
                                intraday["day_high"],
                                intraday["day_low"],
                            )
                        if (
                            not verified_mark
                            or not number(row.get("price"))
                            or float(row["price"])
                            <= (intraday.get("session_open") or float("inf"))
                        ):
                            row["red_green_setup"].update(
                                qualified=False,
                                reason="current_reclaim_mark_unverified_or_failed",
                            )
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                for row in group:
                    row.setdefault(
                        "discovery_evidence",
                        {
                            "status": f"PUBLIC_UNAVAILABLE:{type(exc).__name__}",
                            "version": VERSION,
                        },
                    )

    work = [(symbol, group) for symbol, group in grouped.items() if include_intraday or symbol not in cached]
    try:
        if not work:
            return rows
        async with public_api.PublicAPIClient() as client:
            tasks = [
                asyncio.create_task(one(symbol, group, client))
                for symbol, group in work
            ]
            if tasks:
                _, pending = await asyncio.wait(tasks, timeout=budget_seconds)
                for task in pending:
                    task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
    except Exception as exc:
        for row in rows:
            row.setdefault(
                "discovery_evidence",
                {
                    "status": f"PUBLIC_CLIENT_UNAVAILABLE:{type(exc).__name__}",
                    "version": VERSION,
                },
            )
    for row in rows:
        row.setdefault(
            "discovery_evidence",
            {"status": "COLLECTION_BUDGET_EXHAUSTED", "version": VERSION},
        )
        if include_intraday:
            row.setdefault(
                "red_green_setup",
                {
                    "status": "INTRADAY_EVIDENCE_UNAVAILABLE",
                    "qualified": False,
                    "version": VERSION,
                },
            )
    return rows


async def refresh_marks(rows, *, now=None):
    """One Public-only quote batch; a research mark is never execution authority."""
    from . import public_api

    requested_now = now
    symbols = list(
        dict.fromkeys(
            str(r.get("ticker") or "").upper() for r in rows if r.get("ticker")
        )
    )
    if not symbols:
        return rows
    try:
        async with public_api.PublicAPIClient(use_sdk=False) as client:
            payload = await asyncio.wait_for(client.quotes(symbols), timeout=8)
        now = requested_now or datetime.now(timezone.utc)
        quotes = {
            str(q.get("symbol") or q.get("ticker") or "").upper(): q
            for q in payload.get("quotes") or []
        }
        for row in rows:
            q = quotes.get(str(row.get("ticker") or "").upper(), {})
            at = timestamp(q.get("lastTimestamp") or q.get("timestamp"))
            px = number(q.get("lastPrice") or q.get("last"))
            basis = "public_quote"
            if not (px and at and timedelta(0) <= now - at <= timedelta(minutes=30)):
                bid, ask = number(q.get("bid") or q.get("bidPrice")), number(q.get("ask") or q.get("askPrice"))
                bid_at, ask_at = timestamp(q.get("bidTimestamp")), timestamp(q.get("askTimestamp"))
                if bid and ask and ask >= bid and bid_at and ask_at and all(timedelta(0) <= now - t <= timedelta(minutes=30) for t in (bid_at, ask_at)):
                    px, at, basis = (bid+ask)/2, min(bid_at, ask_at), "public_quote_mid"
            if px and at and timedelta(0) <= now - at <= timedelta(minutes=30):
                row.update(
                    price=px,
                    price_timestamp=at.isoformat(),
                    price_source=basis,
                    mark_refresh_status="VERIFIED_PUBLIC_MARK",
                    quote_age_seconds=(now - at).total_seconds(),
                )
            else:
                row["mark_refresh_status"] = "PUBLIC_LAST_MARK_STALE_OR_UNAVAILABLE"
    except Exception as exc:
        for row in rows:
            row["mark_refresh_status"] = (
                f"PUBLIC_REFRESH_UNAVAILABLE:{type(exc).__name__}"
            )
    return rows
