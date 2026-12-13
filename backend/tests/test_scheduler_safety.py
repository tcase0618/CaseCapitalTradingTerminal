import pytest
from datetime import datetime
from zoneinfo import ZoneInfo

from services import scheduler


@pytest.mark.asyncio
async def test_scheduler_holds_on_weekend_without_calendar_credentials(monkeypatch):
    monkeypatch.delenv("APCA_API_KEY_ID", raising=False)
    monkeypatch.delenv("APCA_API_SECRET_KEY", raising=False)
    class Weekend:
        @staticmethod
        def now(tz):
            return datetime(2026, 12, 12, 10, tzinfo=ZoneInfo("America/New_York")).astimezone(tz)
    monkeypatch.setattr(scheduler, "datetime", Weekend)
    allowed, reason = await scheduler._stock_scan_market_day_now()
    assert allowed is False
    assert "weekend" in reason or "scheduled scan held" in reason


@pytest.mark.asyncio
async def test_scheduler_runs_monday_without_calendar_credentials(monkeypatch):
    monkeypatch.delenv("APCA_API_KEY_ID", raising=False)
    monkeypatch.delenv("APCA_API_SECRET_KEY", raising=False)
    class Monday:
        @staticmethod
        def now(tz):
            return datetime(2026, 12, 14, 8, tzinfo=ZoneInfo("America/New_York")).astimezone(tz)
    monkeypatch.setattr(scheduler, "datetime", Monday)
    allowed, reason = await scheduler._stock_scan_market_day_now()
    assert allowed and "market session day" in reason
