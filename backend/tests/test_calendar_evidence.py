"""Offline read-handler tests. All issuer receipts and calendars are synthetic."""
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock

import pytest
import server
from services import earnings_engine as engine, macro_pulse as macro

NOW = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)
DAY = "2026-12-23"
XML = "<weeklyevents>" + "".join(
    f"<event><country>USD</country><date>12-23-2026</date><time>{clock}</time><title>{title}</title></event>"
    for title, clock in [("GDP", "13:30"), ("Personal Income and Outlays", "13:30"), ("CPI", "TBA")]
) + "</weeklyevents>"


@pytest.fixture
def feed(monkeypatch):
    state = Obj(now=NOW, doc={}, client=AsyncMock())

    async def save(query, update, **kw):
        state.doc.update(update["$set"])

    cache = Obj(find_one=AsyncMock(side_effect=lambda *_: dict(state.doc)), update_one=save)
    monkeypatch.setattr(macro, "get_db", lambda: Obj(macro_cache=cache))
    monkeypatch.setattr(macro, "_now", lambda: state.now)
    state.client.__aenter__.return_value = state.client
    monkeypatch.setattr(macro.httpx, "AsyncClient", lambda **kw: state.client)
    return state


def response(xml):
    return Obj(status_code=200, text=xml)


@pytest.mark.parametrize("bad", [TimeoutError(), response("<html/>"), response("<weeklyevents>")])
async def test_last_good(feed, bad):
    feed.client.get.side_effect = [response(XML), bad, TimeoutError()]
    first = await server.v32_macro()
    assert [(r["name"], r["time_et"]) for r in first["events"]] == [
        ("GDP", "08:30"), ("Personal Income and Outlays", "08:30"), ("CPI", None)]
    assert first["source"]["warning_coverage"] == "partial"
    assert not first["source"]["window_covered"]
    assert first["events"][-1]["hours_until"] is None
    feed.now += timedelta(minutes=16)
    assert (await macro.source_status())["status"] == "stale"
    failed = await server.v32_macro()
    assert failed["source"]["status"] == "failed" and not failed["source"]["fresh"]
    assert failed["next_event"] is None and not failed["imminent_warnings"]
    assert not failed["events"] and len(failed["last_good_events"]) == 3
    assert (await macro.source_status())["fetched_at"] == NOW.isoformat()
    assert feed.doc["events"] == first["events"]
    feed.now += timedelta(days=4)
    rollover = await server.v32_macro()
    assert not rollover["events"] and not rollover["source"]["same_week"]


async def test_empty(feed):
    assert (await macro.source_status())["status"] == "missing"
    feed.client.get.side_effect = [TimeoutError(), response("<weeklyevents/>")]
    assert (await server.v32_macro())["source"]["fetched_at"] is None
    feed.now += timedelta(minutes=1)
    source = (await server.v32_macro(1))["source"]
    assert source["status"] == "empty" and source["fresh"] and source["window_covered"]


ROW = dict(ticker="TEST", earnings_date=DAY, fiscal_date_ending="2026-11-30",
           company_name="Example", source="Nasdaq earnings calendar")
PROOF = dict(ROW, verified=True, kind="earnings_release", authority="issuer", reviewed_by="fixture",
             published_at="2026-12-01T12:00:00Z", reviewed_issuer_host="example.invalid",
             url="https://example.invalid/results", call_time="amc")


@pytest.fixture
def weekly(monkeypatch):
    state = Obj(proofs=[], nasdaq=AsyncMock(return_value=[ROW]),
                fmp=AsyncMock(return_value=[dict(ROW, source="FMP earnings calendar")]))
    db = Obj(scan_results=Obj(find_one=AsyncMock(return_value=None)),
             earnings_snapshots=Obj(find_one=AsyncMock(return_value=None)),
             earnings_release_receipts=Obj(find=lambda *_: Obj(to_list=AsyncMock(return_value=state.proofs))))
    for mod in (engine, server):
        monkeypatch.setattr(mod, "get_db", lambda: db)
    monkeypatch.setattr(engine, "_now", lambda: NOW)
    monkeypatch.setattr(engine, "_target_week_window", lambda: (date(2026,12,21), date(2026,12,25)))
    monkeypatch.setattr(engine, "_nasdaq_earnings_for_week", state.nasdaq)
    monkeypatch.setattr(engine, "_fmp_calendar", state.fmp)
    monkeypatch.setattr(engine, "_alpha_vantage_earnings_for_week", AsyncMock(side_effect=TimeoutError))
    monkeypatch.setattr(engine, "_BACKGROUND_REFRESH_KEYS", {"2026-12-21:0"})
    monkeypatch.setattr(engine, "current_week_with_probability", AsyncMock(side_effect=TimeoutError))
    monkeypatch.setattr(engine, "store_week_snapshot", AsyncMock())
    return state


@pytest.mark.parametrize("change", [dict(kind="call"), dict(company_name="Other"), dict(ticker="OTHER"),
                                    dict(fiscal_date_ending="2026-08-31"), dict(earnings_date="2026-12-24"),
                                    dict(authority="SEC"), dict(verified=False), dict(reviewed_by=None)])
async def test_not_confirmed(weekly, change):
    weekly.proofs.append(dict(PROOF, **change))
    result = await server.v32_earnings_week()
    row = result["by_day"]["WEDNESDAY"][0]
    assert row["date_status"] == "estimated" and row["corroborated"]
    coverage = result["calendar_coverage"]["providers"]
    assert coverage["Nasdaq"][DAY] == "observed" and coverage["FMP"]["2026-12-21"] == "missing"
    assert coverage["Alpha Vantage"][DAY] == "failed"


async def test_date_not_call(weekly):
    weekly.proofs.append(PROOF)
    weekly.fmp.return_value = [dict(ROW, earnings_date="2026-12-24", source="FMP")]
    result = await server.v32_earnings_week()
    row = result["by_day"]["WEDNESDAY"][0]
    assert row["date_status"] == "confirmed" and row["time_status"] == "unknown"
    assert row["am_pm"] is None and row["conflicting_dates"] == ["2026-12-24"]
    assert result["by_day"]["THURSDAY"][0]["date_status"] == "estimated"


async def test_sec(weekly):
    weekly.proofs.append(dict(PROOF, authority="SEC", url="https://www.sec.gov/Archives/edgar/data/0/mock.htm",
                              release_time="bmo"))
    row = (await server.v32_earnings_week())["by_day"]["WEDNESDAY"][0]
    assert row["time_status"] == "confirmed" and row["am_pm"] == "AM"


async def test_week_roll(weekly):
    weekly.nasdaq.side_effect = [[], [dict(ROW, earnings_date="2026-12-30")]]
    weekly.fmp.return_value = []
    result = await server.v32_earnings_week()
    assert result["requested_week_coverage"]["providers"]["Nasdaq"][DAY] == "missing"
    assert result["calendar_coverage"]["providers"]["Nasdaq"]["2026-12-30"] == "observed"


async def test_replayed_feed_after_rollover(feed):
    feed.client.get.side_effect = [response(XML), response(XML)]
    await server.v32_macro()
    feed.now += timedelta(days=4)
    result = await server.v32_macro()
    assert result["source"]["status"] == "failed"
    assert result["source"]["fetched_at"] == NOW.isoformat()
    assert not result["events"] and not result["last_good_events"]


async def test_conflicting_companies(weekly):
    weekly.proofs.append(PROOF)
    weekly.fmp.return_value = [dict(ROW, source="FMP", company_name="Other")]
    row = (await server.v32_earnings_week())["by_day"]["WEDNESDAY"][0]
    assert row["identity_conflict"] and not row["corroborated"]
    assert row["date_status"] == "estimated"
