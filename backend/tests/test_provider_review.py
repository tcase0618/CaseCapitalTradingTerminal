import asyncio
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock
import pytest
from services import earnings_engine as engine, macro_pulse, congress, scrapers
from services.provider_review import normalize, shadow_loss

DAY = date(2026, 12, 18)
ROW = dict(ticker="TEST", earnings_date=str(DAY), source="Nasdaq earnings calendar",
           fiscal_date_ending="2026-09-30", source_timestamp="2026-12-01")


def test_confirmation_needs_matching_period_and_time():
    proof = dict(ROW, authority="issuer", verified=True, url="https://example.invalid/releases",
                 published_at="2026-12-01")
    assert normalize([ROW], [dict(proof, fiscal_date_ending="other")])[0]["date_status"] == "estimated"
    confirmed = normalize([ROW], [proof])[0]
    assert confirmed["date_status"] == "confirmed" and confirmed["time_status"] == "unknown"
    assert normalize([ROW], [dict(proof, report_time="amc")])[0]["time_status"] == "confirmed"
    assert normalize([dict(ROW, earnings_date="nextweek")])[0]["date_status"] == "unknown"


async def test_week_merge_and_fallback(monkeypatch):
    a = AsyncMock(return_value=[dict(ROW, report_time="time-pre-market")])
    b = AsyncMock(return_value=[dict(ROW, source="FMP earnings calendar", report_time="amc")])
    c = AsyncMock(return_value=[dict(ROW, source="Alpha Vantage earnings calendar")])
    for name, mock in zip(("_nasdaq_earnings_for_week", "_fmp_calendar", "_alpha_vantage_earnings_for_week"), (a,b,c)):
        monkeypatch.setattr(engine, name, mock)
    one, two = await asyncio.gather(*(engine._earnings_calendar_for_week(DAY, DAY) for _ in range(2)))
    assert one == two and len(one) == 1 and a.await_count == b.await_count == c.await_count == 1
    row = engine._calendar_only_row(one[0])
    assert row["am_pm"] is None and row["date_status"] == "estimated"
    assert len(row["calendar_evidence"]) == 3 and row["source_timestamp"] == "2026-12-01"
    a.side_effect = TimeoutError
    b.return_value = []
    assert (await engine._earnings_calendar_for_week(DAY, DAY))[0]["date_status"] == "scheduled"


@pytest.mark.parametrize("month,hour", [("12","13"), ("07","12")])
def test_forex_factory_preserved(month, hour):
    xml = f"""<events><event><country>USD</country><date>{month}-18-2026</date>
    <time>{hour}:30</time><title>CPI</title><actual>3</actual><forecast>2</forecast></event></events>"""
    event, = macro_pulse._parse_forex_factory_us_events(xml, now_utc=datetime(2026,int(month),18,tzinfo=timezone.utc), days_ahead=1)
    assert (event["time_et"], event["actual"], event["forecast"]) == ("08:30", "3", "2")


async def test_no_fixture(monkeypatch):
    monkeypatch.delenv("CONGRESS_FIXTURE_REPLAY", raising=False)
    assert await congress.fetch_recent_buys(10000) == []


def test_shadow_requires_unique_evidence():
    assert shadow_loss({"A":["x"], "B":None}, ["B"])["status"] == "unknown"
    assert shadow_loss({"A":["x"], "B":["y"]}, ["B"])["missing"] == ["y"]
    assert shadow_loss({"A":["x"], "B":["x"]}, ["B"])["status"] == "sample_only"


async def test_unknown_time_has_no_inferred_morning_reaction():
    result = await engine._primary_post_earnings_reaction("TEST", "2025-01-10", None)
    assert result["status"] == "unknown"


async def test_fmp_opt_in_and_denial(monkeypatch):
    from services import finance_toolkit_source as fmp
    from types import SimpleNamespace as NS
    monkeypatch.delenv("FMP_CALENDAR_ENABLED", raising=False)
    assert await engine._fmp_calendar(DAY, DAY) == []
    monkeypatch.setenv("FMP_CALENDAR_ENABLED", "true")
    monkeypatch.setattr(fmp, "_api_key", lambda: "fixture")
    monkeypatch.setattr(fmp, "base_url", lambda: "https://example.invalid")
    client = AsyncMock()
    client.__aenter__.return_value = client
    monkeypatch.setattr(engine.httpx, "AsyncClient", lambda **kw: client)
    client.get.return_value = NS(status_code=403)
    assert await engine._fmp_calendar(DAY, DAY) == []
    client.get.return_value = NS(status_code=200, json=lambda: [
        dict(symbol="TEST", date=str(DAY), lastUpdated="2026-12-01", epsEstimated=0)])
    row, = normalize(await engine._fmp_calendar(DAY, DAY))
    assert row["date_status"] == "estimated" and row["source_timestamp"] == "2026-12-01"
    assert row["eps_forecast"] == 0 and row["am_pm"] is None


async def test_duplicate_windows_and_independent_consumers():
    from services.provider_review import shared_read
    read = AsyncMock(return_value=[{"ticker": "TEST"}])
    wrapped = shared_read(read)
    a,b,c = await asyncio.gather(wrapped("week"), wrapped("week"), wrapped("month"))
    assert read.await_count == 2
    a.clear()
    assert b == c and b
    await wrapped("week")
    assert read.await_count == 3
    assert hasattr(scrapers.fetch_yahoo_upcoming_earnings, "__wrapped__")
    assert hasattr(scrapers.fetch_finviz_upcoming_earnings, "__wrapped__")
