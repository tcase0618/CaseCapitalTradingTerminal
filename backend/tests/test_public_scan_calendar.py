from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from services import discovery_evidence, scheduler


@pytest.mark.parametrize("day,allowed", [
    ("2026-12-14T00:00:00", True),
    ("2026-12-14T08:00:00", True),
    ("2026-12-12T10:00:00", False),
    ("2026-12-13T20:00:00", False),
    ("2026-12-25T10:00:00", False),
    ("2026-11-27T12:00:00", True),
])
def test_scan_calendar_requires_no_retired_broker_credentials(monkeypatch, day, allowed):
    monkeypatch.delenv("APCA_API_KEY_ID", raising=False)
    monkeypatch.delenv("APCA_API_SECRET_KEY", raising=False)
    now = datetime.fromisoformat(day).replace(tzinfo=ZoneInfo("America/New_York"))
    assert scheduler._stock_scan_market_day(now)[0] is allowed


def test_calendar_error_does_not_invent_open_session(monkeypatch):
    def unavailable(*args):
        raise RuntimeError("offline fixture calendar unavailable")
    monkeypatch.setattr(discovery_evidence, "sessions_for", unavailable)
    now = datetime(2026, 12, 14, 8, tzinfo=ZoneInfo("America/New_York"))
    allowed, reason = scheduler._stock_scan_market_day(now)
    assert not allowed and "scheduled scan held" in reason
