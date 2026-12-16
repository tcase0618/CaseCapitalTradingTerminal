from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from services import public_api, public_execution as execution, public_quote_refresh as refresh


def row(symbol="ABC", stale=False, **extra):
    stamp = (datetime.now(timezone.utc)-timedelta(days=2 if stale else 0)).isoformat()
    return {"symbol": symbol, "outcome": "SUCCESS", "bid": 2, "ask": 2.01,
            "bidTimestamp": stamp, "askTimestamp": stamp, **extra}


def test_new_receipt_and_last_trade_never_rescue_stale_sides():
    quote = public_api._sdk_quote_payload(row(stale=True, lastTimestamp=datetime.now(timezone.utc).isoformat()))
    received = datetime.now(timezone.utc).isoformat()
    result = refresh.diagnose({**quote, "quoteReceivedAt": received}, received_at=received)
    assert not result["fresh"] and result["age_seconds"] >= 172799
    assert result["provider_data_state"] == "PROVIDER_STALE_BID_ASK"
    assert result["response_received_at"] == received
    assert result["receipt_time_used_for_execution"] is False


def test_side_timestamps_override_an_incorrect_derived_fresh_timestamp():
    quote = row(stale=True, executableQuoteTime=datetime.now(timezone.utc).isoformat())
    assert execution._execution_quote_timestamp(quote) == quote["bidTimestamp"]
    assert refresh.diagnose(quote)["fresh"] is False


@pytest.mark.parametrize("side", ["bidTimestamp", "askTimestamp"])
@pytest.mark.parametrize("invalid", ["future", "no_timezone"])
def test_other_side_cannot_hide_an_unverifiable_timestamp(side, invalid):
    stamp = datetime.now(timezone.utc)
    quote = row(**{side: ((stamp + timedelta(minutes=2)) if invalid == "future" else stamp.replace(tzinfo=None)).isoformat()})
    assert execution._execution_quote_timestamp(quote) is None
    assert not refresh.diagnose(quote)["fresh"]


def test_missing_side_timestamp_cannot_use_generic_fresh_time():
    quote = row(quoteTime=datetime.now(timezone.utc).isoformat())
    quote.pop("askTimestamp")
    assert execution._execution_quote_timestamp(quote) is None
    assert refresh.diagnose(quote)["provider_data_state"] == "PROVIDER_TIMESTAMP_UNVERIFIABLE"


@pytest.mark.parametrize("transport", ["REST", "SDK"])
def test_missing_both_public_side_times_cannot_use_fresh_last_trade(transport):
    quote = row(lastTimestamp=datetime.now(timezone.utc).isoformat())
    quote.pop("bidTimestamp")
    quote.pop("askTimestamp")
    normalized = {**public_api._sdk_quote_payload(quote), "quoteTransport": transport}
    assert normalized["quoteTime"]
    assert execution._execution_quote_timestamp(normalized) is None
    assert not refresh.diagnose(normalized)["fresh"]


def test_explicit_provider_failure_never_authorizes_an_order():
    result = refresh.diagnose(row(outcome="FAILURE"))
    assert not result["fresh"] and result["provider_data_state"] == "PROVIDER_REPORTED_FAILURE"


def test_generic_provider_timestamp_is_preserved_not_replaced_with_receipt_time():
    quote = {"symbol": "ABC", "bid": 2, "ask": 2.01, "quoteTime": "2026-12-11T09:00:00Z"}
    normalized = public_api._sdk_quote_payload(quote)
    assert normalized["quoteTime"] == quote["quoteTime"]


@pytest.mark.asyncio
async def test_retry_only_unresolved_symbols_and_stop_as_soon_as_fresh(monkeypatch):
    monkeypatch.setenv("EXECUTION_FRESHNESS_RETRY_SECONDS", "0")
    client = SimpleNamespace(quotes=AsyncMock(side_effect=[{"quotes": [row("A"), row("B", stale=True)]}, {"quotes": [row("B")]}]))
    result = await refresh.fetch(client, ["B", "A", "A"])
    assert result["fresh"] == 2 and result["stale"] == 0 and result["attempts"] == 2
    assert client.quotes.call_args_list[0].args[0] == ["A", "B"]
    assert client.quotes.call_args_list[1].args[0] == ["B"]


@pytest.mark.asyncio
async def test_repeated_stale_provider_data_stays_stale_with_bounded_calls(monkeypatch):
    monkeypatch.setenv("EXECUTION_FRESHNESS_RETRY_SECONDS", "0")
    stale = row(stale=True)
    client = SimpleNamespace(quotes=AsyncMock(return_value={"quotes": [stale]}))
    result = await refresh.fetch(client, ["ABC"], attempts=2)
    assert result["attempts"] == 2 and client.quotes.await_count == 2
    assert result["fresh"] == 0 and result["stale"] == 1
    assert result["quotes"][0]["bidTimestamp"] == stale["bidTimestamp"]


@pytest.mark.asyncio
async def test_provider_errors_are_controlled_not_an_uncaught_cycle_crash(monkeypatch):
    monkeypatch.setenv("EXECUTION_FRESHNESS_RETRY_SECONDS", "0")
    client = SimpleNamespace(quotes=AsyncMock(side_effect=TimeoutError("not logged")))
    result = await refresh.fetch(client, ["ABC"], attempts=1)
    assert result["fresh"] == 0 and result["errors"] == ["public_quote_refresh:TimeoutError"]
    assert result["rows"][0]["provider_data_state"] == "PROVIDER_REQUEST_FAILED"


@pytest.mark.asyncio
async def test_missing_symbol_is_distinct_from_stale_and_nonfinite_config_is_bounded(monkeypatch):
    monkeypatch.setenv("EXECUTION_FRESHNESS_ATTEMPTS", "nan")
    monkeypatch.setenv("EXECUTION_FRESHNESS_RETRY_SECONDS", "0")
    client = SimpleNamespace(quotes=AsyncMock(return_value={"quotes": [None, row("OTHER")]}))
    result = await refresh.fetch(client, ["ABC", None])
    assert result["attempts"] == 2 and result["quotes"] == [] and result["errors"] == []
    assert len(result["rows"]) == 1
    assert result["rows"][0]["provider_data_state"] == "PROVIDER_QUOTE_MISSING"


def test_nonfinite_sides_do_not_leak_into_diagnostics():
    result = refresh.diagnose({**row(), "ask": "Infinity", "bid": "NaN"})
    assert result["bid"] is None and result["ask"] is None and not result["fresh"]


@pytest.mark.asyncio
async def test_empty_symbols_do_not_call_broker():
    client = SimpleNamespace(quotes=AsyncMock())
    result = await refresh.fetch(client, [])
    assert result["attempts"] == 0 and result["rows"] == []
    client.quotes.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("replacement,recovered", [(row(), True), (row(stale=True), False), (row(ask=2.20), False), ({}, False)])
async def test_delayed_entry_recheck_requires_a_fresh_spread_inside_the_same_cap(monkeypatch, replacement, recovered):
    monkeypatch.setenv("PUBLIC_MAX_EQUITY_SPREAD_BPS", "300")
    sleep = AsyncMock()
    monkeypatch.setattr(refresh.asyncio, "sleep", sleep)
    replies = [{"quotes": [row("GOOD"), row(ask=2.24), row("STALE", stale=True)]},
               {"quotes": [replacement]}]
    client = SimpleNamespace(quotes=AsyncMock(side_effect=replies))
    result = await refresh.fetch(client, ["ABC", "GOOD", "STALE"], attempts=1, recover_spread=True)
    sleep.assert_awaited_once_with(1.5)
    assert [call.args[0] for call in client.quotes.call_args_list] == [["ABC", "GOOD", "STALE"], ["ABC"]]
    assert result["fresh"] == 1 + recovered
    diag = result["rows"][0]
    assert diag["spread_before_recheck_bps"] > diag["spread_cap_bps"] == 300
    assert diag["spread_recovered"] is recovered
    assert diag["fresh"] is recovered
