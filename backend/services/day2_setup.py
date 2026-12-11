"""Session-dated Day-2 classification; no order or scoring authority."""
from __future__ import annotations

import asyncio
import math
from datetime import datetime, time, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

VERSION = "day2-sequence-v1"
NY = ZoneInfo("America/New_York")


def number(value):
    try:
        value = float(value)
        return value if math.isfinite(value) and value > 0 else None
    except (TypeError, ValueError):
        return None


def timestamp(value):
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return result.astimezone(timezone.utc) if result.tzinfo else None
    except (TypeError, ValueError):
        return None


@lru_cache(maxsize=32)
def sessions_for(day: str):
    import exchange_calendars as xcals
    local = datetime.fromisoformat(day).date()
    cal = xcals.get_calendar("XNYS", start=str(local - timedelta(days=20)), end=str(local + timedelta(days=10)))
    return tuple({"day": str(index.date()), "close": row["close"].to_pydatetime()}
                 for index, row in cal.schedule.iterrows())


def context(now: datetime, sessions=None):
    local = now.astimezone(NY)
    day = local.date() + (timedelta(days=1) if local.hour >= 20 else timedelta())
    sessions = sessions if sessions is not None else sessions_for(str(local.date()))
    target = next((i for i, s in enumerate(sessions) if s["day"] >= str(day)), None)
    if target is None or target < 2:
        return None
    return sessions[target], sessions[target - 1], sessions[target - 2]


def completed_bars(payload, now, sessions):
    book, duplicates = {}, set()
    by_day = {s["day"]: s for s in sessions}
    for bar in payload.get("bars") or []:
        day = str(bar.get("timestamp") or bar.get("date") or "")[:10]
        values = {k: number(bar.get(k)) for k in ("open", "high", "low", "close")}
        if day not in by_day or by_day[day]["close"] > now or not all(values.values()):
            continue
        if not values["low"] <= min(values["open"], values["close"]) <= max(values["open"], values["close"]) <= values["high"]:
            continue
        if day in book:
            duplicates.add(day)
        book[day] = values
    return {day: bar for day, bar in book.items() if day not in duplicates}


def classify(row, book, now, sessions=None):
    result = {"version": VERSION, "status": "UNVERIFIED", "qualified": False,
              "observed_at": now.isoformat(), "source": "Public_completed_daily_bars",
              "minimum_prior_gain_pct": 10.0, "minimum_close_position": 0.70}
    ctx = context(now, sessions)
    if not ctx:
        return {**result, "reason": "session_calendar_unavailable"}
    target, prior, baseline = ctx
    result.update(continuation_session=target["day"], prior_session=prior["day"], baseline_session=baseline["day"])
    if row.get("reverse_split_30d") or row.get("split_today") or row.get("corporate_action_unadjusted"):
        return {**result, "reason": "corporate_action_requires_adjustment"}
    if prior["close"] > now or any(s["day"] not in book for s in (prior, baseline)):
        return {**result, "reason": "missing_completed_prior_sessions"}
    previous, base = book[prior["day"]], book[baseline["day"]]
    if not all(number(previous.get(k)) for k in ("open", "high", "low", "close")) or not number(base.get("close")):
        return {**result, "reason": "invalid_prior_bars"}
    if not previous["low"] <= min(previous["open"], previous["close"]) <= max(previous["open"], previous["close"]) <= previous["high"]:
        return {**result, "reason": "invalid_prior_bars"}
    gain = (previous["close"] / base["close"] - 1) * 100
    position = ((previous["close"] - previous["low"]) / (previous["high"] - previous["low"])) if previous["high"] > previous["low"] else 0.0
    result.update(prior_gain_pct=round(gain, 4), prior_close_position=round(position, 4), prior_close=previous["close"])
    if gain + 1e-8 < 10 or position < 0.70:
        return {**result, "status": "NOT_DAY2", "reason": "prior_session_not_a_retained_runner"}
    quote_at = timestamp(row.get("price_timestamp") or row.get("quote_time"))
    window_start = datetime.combine(datetime.fromisoformat(target["day"]).date() - timedelta(days=1), time(20), NY)
    if not quote_at or quote_at < window_start or quote_at > now:
        return {**result, "reason": "continuation_session_mark_unverified"}
    price = number(row.get("price"))
    if not price or price < previous["close"]:
        return {**result, "status": "NOT_DAY2", "reason": "not_holding_prior_close"}
    return {**result, "status": "VERIFIED", "qualified": True, "reason": "prior_run_and_next_session_hold"}


async def enrich(rows, *, now=None):
    """Fetch only potential Day-2 names, reusing completed-session bars.

    The cache contains at most two bars per ticker, keyed to the exact prior
    session. It never supplies an execution quote or changes any native score.
    """
    from .db import get_db
    from . import public_api
    now = now or datetime.now(timezone.utc)
    potential = [r for r in rows if "MOMENTUM" in (r.get("signal_groups") or [])
                 and {"VOLUME", "ROTATION"}.intersection(r.get("signal_groups") or [])]
    if not potential:
        return rows
    try:
        sessions = sessions_for(str(now.astimezone(NY).date()))
        ctx = context(now, sessions)
        if not ctx:
            raise ValueError("missing_session_context")
    except Exception as exc:
        for row in potential:
            row["day2_setup"] = {"version": VERSION, "qualified": False, "status": "UNVERIFIED", "reason": f"calendar_unavailable:{type(exc).__name__}"}
        return rows
    needed = {ctx[1]["day"], ctx[2]["day"]}
    db, semaphore = get_db(), asyncio.Semaphore(3)
    async def one(row, client):
        async with semaphore:
            key = f"day2_bars:{row['ticker']}"
            try:
                cached = await db.bot_state.find_one({"_id": key}, {"_id": 0}) or {}
                book = cached.get("bars") or {}
                if cached.get("prior_session") != ctx[1]["day"] or not needed.issubset(book):
                    payload = await asyncio.wait_for(client.bars(row["ticker"], days=12), timeout=5)
                    book = {day: bar for day, bar in completed_bars(payload, now, sessions).items() if day in needed}
                    if needed.issubset(book):
                        await db.bot_state.update_one({"_id": key}, {"$set": {"prior_session": ctx[1]["day"], "bars": book, "source": "public", "fetched_at": now.isoformat()}}, upsert=True)
                row["day2_setup"] = classify(row, book, now, sessions)
            except Exception as exc:
                row["day2_setup"] = {"version": VERSION, "qualified": False, "status": "UNVERIFIED", "reason": f"public_history_unavailable:{type(exc).__name__}"}
    try:
        async with public_api.PublicAPIClient() as client:
            await asyncio.gather(*(one(row, client) for row in potential))
    except Exception as exc:
        for row in potential:
            row["day2_setup"] = {"version": VERSION, "qualified": False, "status": "UNVERIFIED", "reason": f"public_client_unavailable:{type(exc).__name__}"}
    return rows
