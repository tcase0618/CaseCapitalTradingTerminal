from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from services import spread_watch as watch

NOW = datetime(2026, 12, 16, 15, tzinfo=timezone.utc)


@pytest.fixture
def state(monkeypatch):
    docs = {}

    async def find(query, *_):
        return deepcopy(docs.get(query["_id"]))

    async def update(query, change, **_):
        docs.setdefault(query["_id"], {}).update(deepcopy(change["$set"]))

    store = SimpleNamespace(find_one=AsyncMock(side_effect=find), update_one=AsyncMock(side_effect=update))
    monkeypatch.setattr(watch, "get_db", lambda: SimpleNamespace(bot_state=store))
    return docs


def pm(ticker, **extra):
    return {"ticker": ticker, "action": "STARTER", "allocation_usd": 6, "entry_high": 10,
            "stop": 8, "target": 13, "source_scan": "lottery_supernova", **extra}


def blocked(ticker):
    return {"ticker": ticker, "reason": watch.WIDE_REASON, "quote_diagnostic": {"spread_bps": 500}}


@pytest.mark.asyncio
async def test_capture_filters_scope_and_next_cycle_replaces_approvals(state):
    rows = [pm("YES"), pm("OPT", route="OPTION"), pm("FILLED"), pm("NO", action="WATCH")]
    result = await watch.capture(cycle_id="a", pm_rows=rows, now=NOW, equity_execution={
        "executed": [{"ticker": "FILLED"}], "rejected": [blocked(row["ticker"]) for row in rows],
    })
    assert result["queued"] == 1
    assert state[watch.STATE_KEY]["rows"][0]["strategy_id"] == "lottery_supernova"
    await watch.capture(cycle_id="b", pm_rows=[], equity_execution={}, now=NOW)
    assert state[watch.STATE_KEY]["rows"] == []


@pytest.mark.asyncio
async def test_worker_bounded_recheck_and_expiry_never_submits(state, monkeypatch):
    await watch.capture(cycle_id="a", pm_rows=[pm("YES"), pm("RAN")], now=NOW,
                        equity_execution={"rejected": [blocked("YES"), blocked("RAN")]})
    checked = NOW + timedelta(minutes=1)
    client = AsyncMock()
    client.__aenter__.return_value = client
    monkeypatch.setattr(watch.public_api, "PublicAPIClient", lambda **_: client)
    fetch = AsyncMock(return_value={"checked_at": checked.isoformat(), "rows": [
        {"ticker": "YES", "fresh": True, "price": 9.90, "ask": 10.01},
        {"ticker": "RAN", "fresh": True, "price": 10.50, "ask": 10.51},
    ]})
    monkeypatch.setattr(watch.public_quote_refresh, "fetch", fetch)
    await watch.check(now=checked)
    fetch.assert_awaited_once_with(client, ["YES", "RAN"], attempts=1)
    yes, ran = state[watch.RESULT_KEY]["rows"]
    assert yes["status"] == "INSIDE_SPREAD_AND_LIMIT"
    assert "first_ask_inside_ceiling_at" not in yes
    assert ran["status"] == "OUTSIDE_ENTRY_RANGE"
    await watch.check(now=NOW + timedelta(minutes=15))
    assert all(r["status"] == "EXPIRED" for r in state[watch.RESULT_KEY]["rows"])
    await watch.check(now=NOW + timedelta(minutes=16))
    assert fetch.await_count == 1
    client.submit_equity_order.assert_not_awaited()
