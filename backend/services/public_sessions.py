"""Public equities, ET. See help.public.com articles 6387214 and 8267398."""
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from .kronos_contract import exchange

ET = ZoneInfo("America/New_York")


def session_now(now: datetime | None = None) -> str:
    instant = now or datetime.now(timezone.utc)
    if instant.tzinfo is None:
        return "UNKNOWN"
    local = instant.astimezone(ET)
    day = local.date()
    try:
        cal = exchange(day.year)
        if local.hour >= 20 or local.hour < 4:
            # Overnight belongs to the next trading day. Public warns of
            # holiday changes, so don't infer a holiday-evening reopening.
            target = day + timedelta(days=int(local.hour >= 20))
            if not cal.is_session(target.isoformat()):
                return "CLOSED"
            prior = target - timedelta(days=1)
            if prior.weekday() != 6 and not cal.is_session(prior.isoformat()):
                return "UNKNOWN"
            return "TWENTY_FOUR_HOURS"
        key = day.isoformat()
        if not cal.is_session(key):
            return "CLOSED"
        opened = cal.session_open(key).astimezone(ET)
        closed = cal.session_close(key).astimezone(ET)
        if opened.hour != 9 or opened.minute != 30 or closed.hour not in (13, 16) or closed.minute:
            return "UNKNOWN"
        if opened <= local < closed:
            return "CORE"
        return "EXTENDED" if local < closed + timedelta(hours=4) else "CLOSED"
    except Exception:
        return "UNKNOWN"


def early_close_entry_hold(now: datetime | None = None) -> bool:
    """Keep post-close holiday trading available only to risk-reducing orders."""
    local = (now or datetime.now(timezone.utc)).astimezone(ET)
    if not 13 <= local.hour < 20:
        return False
    try:
        cal = exchange(local.year)
        key = local.date().isoformat()
        return cal.is_session(key) and cal.session_close(key).astimezone(ET).hour == 13
    except Exception:
        return True
