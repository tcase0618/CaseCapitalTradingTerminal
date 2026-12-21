"""Scanner quote requests with synthetic in-memory evidence."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock

import pytest

from services import pricer, public_api

@pytest.mark.parametrize("size,expected", [(3, [3]), (50, [50]), (101, [50, 50, 1])])
async def test_scanner_call_count_and_partial_results(monkeypatch, size, expected):
    now = datetime.now(timezone.utc)
    symbols = [f"T{i:03}" for i in range(size)]
    calls = []

    async def quotes(self, chunk):
        calls.append(chunk)
        return {"quotes": [{"symbol": t, "last": 10, "lastTimestamp":
                            (now - timedelta(seconds=1000 if t == "T001" else 1)).isoformat()}
                           for t in chunk if t != "T002"]}

    async def enter(self):
        return self

    monkeypatch.setattr(public_api.PublicAPIClient, "__aenter__", enter)
    monkeypatch.setattr(public_api.PublicAPIClient, "__aexit__", AsyncMock(return_value=False))
    monkeypatch.setattr(public_api.PublicAPIClient, "quotes", quotes)
    monkeypatch.setattr(pricer, "_public_configured", lambda: True)
    monkeypatch.setattr(pricer, "_scanner_alpaca_feeds", lambda: ["iex"])
    fallback = AsyncMock(return_value=None)
    monkeypatch.setattr(pricer, "_alpaca_trade_meta", fallback)
    monkeypatch.setattr(pricer, "get_db", lambda: Obj(price_cache=Obj(update_one=AsyncMock())))
    for symbol in symbols:
        await pricer.live_price_meta(symbol, max_age_seconds=90)
    assert len(calls) == size
    calls.clear()
    fallback.reset_mock()
    result = await pricer.batch_live_price_meta(symbols + [" t000 ", " "], max_age_seconds=90)
    assert list(map(len, calls)) == expected
    assert result["T000"]["fresh"] and result["T000"]["provider_ts"] == (now - timedelta(seconds=1)).isoformat()
    assert not result["T001"]["fresh"] and result["T001"]["source"] == "public_quote"
    assert result["T002"]["public_read_error"] and result["T002"]["price"] is None
    assert {c.args[0] for c in fallback.await_args_list} == {"T001", "T002"}


@pytest.mark.parametrize("payload", [
    {"quotes": {"ABC": {"symbol": "XYZ"}}},
    {"quotes": [{"symbol": "ABC"}, {"symbol": "ABC"}]},
    {"quotes": [{"symbol": "ABC", "instrument": {"type": "OPTION"}}]},
    {"quotes": [{"ticker": "ABC", "symbol": "XYZ"}]},
    {"quotes": [{"symbol": "ABC"}], "error": "failed"},
])
def test_ambiguous_research_quotes_cannot_supply_a_price(payload):
    assert not pricer._equity_quote_index(pricer._quotes(payload), {"ABC"})
