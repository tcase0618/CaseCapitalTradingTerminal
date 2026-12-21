"""Read-only projection of saved scanner hits. Never refresh upstream data."""
from datetime import datetime, timezone
import math
import re
from zoneinfo import ZoneInfo

from .market_dates import is_trading_day

ET = ZoneInfo("America/New_York")
WINDOW = 24


def instant(raw):
    try:
        value = datetime.fromisoformat(str(raw))
        return value.astimezone(timezone.utc) if value.tzinfo else None
    except (ValueError, OverflowError):
        return None


def number(value):
    try:
        if not isinstance(value, bool) and math.isfinite(float(value)):
            return float(value)
    except (TypeError, ValueError, OverflowError):
        pass
    return None


def label(value):
    return value.strip()[:80] if isinstance(value, str) else ""


def evidence(row, at):
    raw = row.get("signals")
    tags = sorted({label(s) for s in raw if label(s)}) if isinstance(raw, list) else []
    valid = isinstance(raw, list) and all(label(s) for s in raw)
    short = row.get("short_summary")
    short = short if isinstance(short, dict) else {}
    price = number(row.get("price"))
    volume = number(short.get("average_volume"))
    quote = instant(row.get("price_timestamp"))
    return {
        "at": at.isoformat(), "signals": tags,
        "screen": ("Pass" if len(tags) >= 2 else "Fail") if valid else "Unknown",
        "score": number(row.get("signal_score")),
        "price": price if price and price > 0 else None,
        "source": label(row.get("price_source")),
        "quoted": quote.isoformat() if quote and quote <= at else None,
        "warning": label(row.get("price_warning")) or (
            "Provider flagged stale" if row.get("price_fresh") is False else ""),
        "average_volume": volume if volume is not None and volume >= 0 else None,
        "volume_source": label(short.get("source")),
        "short_float_pct": number(short.get("short_float_pct")),
    }


def project(scans, now):
    today = now.astimezone(ET).date()
    try:
        session = is_trading_day(today)
    except (ImportError, ValueError, KeyError):
        session = None
    history = {}
    invalid = duplicates = 0
    snapshots = {}
    for doc in scans:
        at = instant(doc.get("finished_at")) if isinstance(doc, dict) else None
        if not at or at > now or not isinstance(doc.get("results"), list):
            invalid += 1
            continue
        hits = snapshots.setdefault(at, {})
        for row in doc["results"]:
            ticker = label(row.get("ticker") or row.get("symbol")).upper() if isinstance(row, dict) else ""
            if not re.fullmatch(r"[A-Z][A-Z0-9.-]{0,11}", ticker):
                invalid += 1
                continue
            event = evidence(row, at)
            if ticker in hits:
                duplicates += 1
                if event != hits[ticker]:
                    hits[ticker]["conflict"] = True
                    hits[ticker]["screen"] = "Unknown"
                continue
            hits[ticker] = event
    latest = max(snapshots, default=None)
    for index, at in enumerate(sorted(snapshots, reverse=True)):
        for ticker, event in snapshots[at].items():
            day = at.astimezone(ET).date()
            event.update(index=index, period="Earlier" if day < today else (
                "Current session" if session else "Off session" if session is False else "Unknown"))
            history.setdefault(ticker, []).append(event)
    return {
        "as_of": now.isoformat(), "day": today.isoformat(), "session": session,
        "latest": latest.isoformat() if latest else None,
        "snapshots": len(snapshots), "invalid": invalid, "duplicates": duplicates,
        "latest_count": len(snapshots[latest]) if latest else None,
        "rows": [{"ticker": ticker, "events": events} for ticker, events in history.items()],
    }


async def read(db):
    scans = await db.scan_results.find(
        {}, {"_id": 0, "finished_at": 1, "results": 1}
    ).sort("finished_at", -1).limit(WINDOW).to_list(WINDOW)
    return project(scans, datetime.now(timezone.utc))
