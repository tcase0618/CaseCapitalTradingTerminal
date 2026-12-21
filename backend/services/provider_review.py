"""Research-only provenance and offline source ablation. No trading authority."""
import asyncio
from copy import deepcopy
from datetime import date
from functools import wraps

_pending = {}


def shared_read(func):
    """Coalesce identical overlapping reads only, with no cross-loop cache."""
    @wraps(func)
    async def run(*args, **kwargs):
        key = asyncio.get_running_loop(), func, args, tuple(sorted(kwargs.items()))
        task = _pending.get(key)
        if task is None:
            task = asyncio.create_task(func(*args, **kwargs))
            _pending[key] = task

            def done(f):
                _pending.pop(key, None)
                if not f.cancelled():
                    f.exception()
            task.add_done_callback(done)
        return deepcopy(await asyncio.shield(task))
    return run


def normalize(rows, verified_announcements=()):
    """Only separately reviewed issuer evidence may confirm a matching period."""
    grouped = {}
    for r in rows:
        if not isinstance(r, dict):
            continue
        ticker = str(r.get("ticker") or "").strip().upper()
        day = r.get("earnings_date")
        if not ticker:
            continue
        try:
            day = date.fromisoformat(day).isoformat()
        except (TypeError, ValueError):
            day = None
        grouped.setdefault((ticker, day), []).append(r)
    result = []
    for (ticker, day), group in grouped.items():
        row = dict(group[0], ticker=ticker, earnings_date=day)
        sources = list(dict.fromkeys(r.get("source") or "unknown" for r in group))
        periods = {r.get("fiscal_date_ending") for r in group if r.get("fiscal_date_ending")}
        period = next(iter(periods)) if len(periods) == 1 else None
        evidence = [a for a in verified_announcements if period and day and
                    a.get("authority") in ("issuer", "SEC") and a.get("verified") is True
                    and a.get("url") and a.get("published_at") and a.get("ticker") == ticker
                    and a.get("fiscal_date_ending") == period and a.get("earnings_date") == day]
        def timing(r):
            value = str(r.get("report_time") or "").lower().strip()
            return {"bmo": "AM", "time-pre-market": "AM", "before market open": "AM",
                    "amc": "PM", "time-after-hours": "PM", "after market close": "PM"}.get(value)
        official = {timing(r) for r in evidence if timing(r)}
        times = official or {timing(r) for r in group if timing(r)}
        slot = next(iter(times)) if len(times) == 1 and day else None
        for r in group:
            for field in ("company_name", "eps_forecast", "currency", "estimates_count", "last_year_eps", "market_cap_calendar"):
                if row.get(field) in (None, "") and r.get(field) not in (None, ""):
                    row[field] = r[field]
        row.update(sources=sources, source=" + ".join(sources), fiscal_date_ending=period,
                   date_status=("unknown" if not day else "confirmed" if evidence else
                                "estimated" if any("Nasdaq" in s or "FMP" in s for s in sources)
                                else "scheduled" if "unknown" not in sources else "unknown"),
                   time_status="unknown" if not slot else "confirmed" if official else "scheduled",
                   am_pm=slot, report_time=next((r["report_time"] for r in evidence + group
                                                 if slot and timing(r) == slot), None),
                   calendar_evidence=[{k: r.get(k) for k in ("source", "source_timestamp", "fiscal_date_ending",
                                                            "report_time", "earnings_date")} for r in group],
                   confirmation_urls=[r["url"] for r in evidence])
        result.append(row)
    return result


def shadow_loss(by_provider, removed):
    """Compare saved semantic evidence keys, without altering the production set."""
    if not by_provider or not set(removed) <= by_provider.keys() or any(v is None for v in by_provider.values()):
        return {"status": "unknown"}
    all_keys = set().union(*by_provider.values())
    retained = set().union(*(v for k, v in by_provider.items() if k not in removed))
    missing = sorted(all_keys - retained)
    return {"status": "loss" if missing else "sample_only" if all_keys else "unknown", "missing": missing}
