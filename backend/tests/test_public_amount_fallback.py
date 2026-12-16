from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from services import public_api, public_execution, public_quote_refresh, strategy_screeners


def refusal(phase):
    exc = public_api.PublicHTTPError(httpx.Response(400, json={"code": 125}))
    exc.order_phase = phase
    return exc


@pytest.mark.asyncio
@pytest.mark.parametrize("phase,price,quote_price,retry", [
    ("preflight", 1.12, 1.12, True),
    ("preflight", 1.12, 1.14, False),
    ("preflight", 6.25, 6.25, False),
    (None, 1.12, 1.12, False),
])
async def test_whole_share_fallback_never_retries_a_placement_error(monkeypatch, phase, price, quote_price, retry):
    stamp = datetime.now(timezone.utc).isoformat()
    quote = {"symbol": "LIDR", "bid": quote_price - .01, "ask": quote_price + .01, "quoteTime": stamp}
    refresh = AsyncMock(return_value={"quotes": [quote]})
    monkeypatch.setattr(public_quote_refresh, "fetch", refresh)
    monkeypatch.setattr(public_execution, "_public_session_now", lambda: "CORE")
    submit = AsyncMock(side_effect=[refusal(phase), {"order": {"orderId": "mock"}}])
    call = public_execution._submit_pm_entry(
        SimpleNamespace(submit_equity_order=submit), ticker="LIDR", price=price, amount=6,
        buying_power=20, order_shape={"amount": 6, "session": "CORE"}, client_id="one-intent",
    )
    if retry:
        _, shape = await call
        assert shape == {"quantity": 5, "session": "CORE", "fallback": "amount_not_supported"}
        assert submit.await_args.kwargs["amount"] is None
        assert submit.await_args.kwargs["client_order_id"] == "one-intent"
        assert submit.await_args.kwargs["preflight_spend_cap"] == 6
    else:
        with pytest.raises(public_api.PublicAPIError):
            await call
        assert submit.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("economics,placed", [
    ({"estimatedCost": "5.60", "buyingPowerRequirement": "5.60"}, True),
    ({"estimatedCost": "5.60", "buyingPowerRequirement": "6.01"}, False),
    ({"orderValue": "5.60"}, False),
])
async def test_whole_share_preflight_checks_broker_cash_before_placement(monkeypatch, economics, placed):
    client = public_api.PublicAPIClient(use_sdk=False)
    order = AsyncMock(return_value={"orderId": "mock"})
    monkeypatch.setattr(client, "preflight_single_leg", AsyncMock(return_value=economics))
    monkeypatch.setattr(client, "place_order", order)
    call = client.submit_equity_order(symbol="LIDR", side="BUY", quantity=5, limit_price=1.12, preflight_spend_cap=6)
    if placed:
        await call
        order.assert_awaited_once()
    else:
        with pytest.raises(public_api.PublicAPIError):
            await call
        order.assert_not_awaited()


def test_lottery_dislocated_prior_high_cannot_inflate_target():
    source = {"prior_high": 17.59, "discovery_evidence": {"prior_close": 0.3156}}
    assert strategy_screeners._thesis_target(source, "LOTTERY", "RED_GREEN", .3998) == (0, "prior_high_basis_requires_review")
    assert strategy_screeners._thesis_target({**source, "resistance": .55}, "LOTTERY", "RED_GREEN", .3998) == (.55, "source_resistance")
    assert strategy_screeners._thesis_target({**source, "prior_high": .82}, "LOTTERY", "RED_GREEN", .3998) == (.82, "source_prior_high")


@pytest.mark.asyncio
async def test_expired_watch_cannot_place_after_successful_preflight(monkeypatch):
    client = public_api.PublicAPIClient(use_sdk=False)
    order = AsyncMock()
    monkeypatch.setattr(client, "preflight_single_leg", AsyncMock(return_value={"orderValue": "6"}))
    monkeypatch.setattr(client, "place_order", order)
    with pytest.raises(public_api.PublicAPIError, match="expired before placement"):
        await client.submit_equity_order(symbol="TEST", side="BUY", amount=6, limit_price=1.12,
                                         placement_deadline=datetime.now(timezone.utc) - timedelta(seconds=1))
    order.assert_not_awaited()
