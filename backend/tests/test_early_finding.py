"""Synthetic snapshots only."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from services.early_finding import project, read, WINDOW

NOW = datetime(2026, 6, 8, 16, tzinfo=timezone.utc)
HIT = dict(ticker="demo", signals=["high_short_interest", "upcoming_earnings"],
           price=10, price_timestamp=(NOW - timedelta(days=1)).isoformat())


def scan(*rows, hours=0):
    return dict(finished_at=(NOW - timedelta(hours=hours)).isoformat(), results=list(rows))


def test_missing_and_empty():
    assert project([], NOW)["latest_count"] is None
    assert project([scan()], NOW)["latest_count"] == 0


def test_invalid():
    result = project([None, {}, scan(None, {}, dict(ticker="@")), scan(hours=-1)], NOW)
    assert result["invalid"] == 6
    assert not result["rows"]


def test_repeat_and_old_quote():
    result = project([scan(HIT, hours=72), scan(hours=1), scan(HIT, HIT)], NOW)
    assert result["duplicates"] == 1
    row, = result["rows"]
    first, old = row["events"]
    assert first["period"] == "Current session" and old["period"] == "Earlier"
    assert first["screen"] == "Pass" and old["index"] == 2
    assert first["quoted"] == HIT["price_timestamp"]


@pytest.mark.parametrize("signals,status", [(["one","one"], "Fail"), (None, "Unknown"), ([{}], "Unknown")])
def test_screen(signals, status):
    row = dict(HIT, signals=signals, price="nan", price_timestamp="bad", catalyst_date="unverified")
    event = project([scan(row)], NOW)["rows"][0]["events"][0]
    assert event["screen"] == status
    assert event["price"] is event["quoted"] is None
    assert "catalyst_date" not in event


def test_conflict():
    result = project([scan(HIT, dict(HIT, ticker="DEMO", price=11))], NOW)
    assert result["rows"][0]["events"][0]["screen"] == "Unknown"


@pytest.mark.asyncio
async def test_snapshot_read_only():
    cursor = MagicMock(spec=["sort", "limit", "to_list"])
    cursor.sort.return_value = cursor.limit.return_value = cursor
    cursor.to_list = AsyncMock(return_value=[])
    collection = MagicMock(spec=["find"])
    collection.find.return_value = cursor
    await read(SimpleNamespace(scan_results=collection))
    cursor.limit.assert_called_once_with(WINDOW)
    cursor.to_list.assert_awaited_once_with(WINDOW)


@pytest.mark.asyncio
async def test_cold_endpoint_does_not_initialize_schema(monkeypatch):
    import server
    from services import postgres_store
    monkeypatch.setattr(postgres_store, "_schema_ready", False)
    init = AsyncMock()
    monkeypatch.setattr(postgres_store, "init_schema", init)
    with pytest.raises(server.HTTPException) as exc:
        await server.scan_early_finding()
    assert exc.value.status_code == 503
    init.assert_not_awaited()


@pytest.mark.asyncio
async def test_ready_route_with_synthetic_snapshot(monkeypatch):
    import server
    from services import postgres_store
    monkeypatch.setattr(postgres_store, "schema_ready", lambda: True)
    cursor = MagicMock(spec=["sort", "limit", "to_list"])
    cursor.sort.return_value = cursor.limit.return_value = cursor
    cursor.to_list = AsyncMock(return_value=[scan(HIT, HIT)])
    db = SimpleNamespace(scan_results=SimpleNamespace(find=lambda *args: cursor))
    monkeypatch.setattr(server, "get_db", lambda: db)
    route = next(r for r in server.app.routes if r.path == "/api/scan/early_finding")
    assert route.methods == {"GET"}
    result = await route.endpoint()
    assert result["latest_count"] == result["duplicates"] == 1
    assert result["rows"][0]["ticker"] == "DEMO"
