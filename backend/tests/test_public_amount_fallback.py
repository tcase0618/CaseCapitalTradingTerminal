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


@pytest.mark.parametrize("budget,price,expected", [(6, .30, 20), (6, 1.12, 5), (4, 2, 2), (2, 1, 2)])
def test_core_prefers_max_whole_shares_within_budget(budget, price, expected):
    core = datetime(2026, 12, 18, 15, tzinfo=timezone.utc)
    shape, reason = public_execution._entry_order_shape(budget, price, now=core)
    assert reason is None
    assert shape == {"quantity": expected, "session": "CORE"}


@pytest.mark.parametrize("held,expected", [(28.0, 28), (3.52941, 3), (1.1811, 1), (.6, 0)])
def test_broker_stop_covers_only_whole_share_portion(held, expected):
    assert public_execution._broker_stop_quantity(held) == expected


@pytest.mark.asyncio
async def test_forward_stop_replaces_only_upward_and_waits_for_broker(monkeypatch):
    now = datetime(2026, 12, 18, 15, tzinfo=timezone.utc)
    db = SimpleNamespace(tf_trades=SimpleNamespace(update_one=AsyncMock()))
    monkeypatch.setattr(public_execution, "get_db", lambda: db)
    monkeypatch.setattr(public_execution, "_cached_protective_exit_quote", lambda _: {"reference_price": 12})
    replace = AsyncMock(side_effect=lambda payload: {"orderId": payload["requestId"]})
    get_order = AsyncMock()
    client = SimpleNamespace(replace_order=replace, get_order=get_order)
    trade = {"client_order_id": "entry", "protective_order_id": "old", "qty_remaining": 2,
             "current_stop": 11, "entry_protection_policy": public_execution.FORWARD_STOP_POLICY}
    old = {"status": "NEW", "type": "STOP_LIMIT", "stopPrice": "10.00", "quantity": "2",
           "expiration": {"timeInForce": "GTD", "expirationTime": "2027-01-18T20:00:00Z"}}
    assert await public_execution._advance_forward_stop(client, {**trade, "current_stop": 9}, old, now=now) == {}
    pending = await public_execution._advance_forward_stop(client, trade, old, now=now)
    assert pending["protective_replace_status"] == "AWAITING_BROKER"
    assert "protective_order_id" not in pending
    request_id = pending["protective_replace_pending"]["request_id"]
    get_order.return_value = {"status": "PENDING_REPLACE", "stopPrice": "11.00"}
    assert await public_execution._advance_forward_stop(client, {**trade, **pending}, old, now=now) == {}
    get_order.return_value = {"status": "NEW", "stopPrice": "11.00", "quantity": "2"}
    result = await public_execution._advance_forward_stop(client, {**trade, **pending}, old, now=now)
    assert result["protective_order_id"] == request_id
    assert result["protective_replace_pending"] is None
    replace.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("confirmed", [True, False])
async def test_overnight_breach_does_not_stack_exit_on_existing_core_stop(monkeypatch, confirmed):
    stamp = datetime.now(timezone.utc).isoformat()
    trade = {"ticker": "TEST", "client_order_id": "entry", "protective_order_id": "core-stop",
             "qty_remaining": 2, "current_stop": 5, "entry_protection_policy": public_execution.FORWARD_STOP_POLICY}
    update = AsyncMock()
    db = SimpleNamespace(tf_trades=SimpleNamespace(
        find=lambda *_: SimpleNamespace(to_list=AsyncMock(return_value=[trade])), update_one=update))
    client = AsyncMock()
    client.__aenter__.return_value = client
    client.portfolio.return_value = {"positions": [{"symbol": "TEST", "quantity": 2}]}
    client._equity_order_payload = lambda **kw: kw
    client.preflight_single_leg.return_value = {"orderValue": "9.60"}
    client.get_order.side_effect = [{"status": "NEW", "stopPrice": "4.75"},
                                    {"status": "CANCELLED" if confirmed else "PENDING_CANCEL"}]
    monkeypatch.setattr(public_execution, "enabled", lambda: True)
    monkeypatch.setattr(public_execution, "_public_session_now", lambda: "TWENTY_FOUR_HOURS")
    monkeypatch.setattr(public_execution, "get_db", lambda: db)
    monkeypatch.setattr(public_api, "PublicAPIClient", lambda **_: client)
    monkeypatch.setattr(public_execution, "_refresh_exit_quotes", AsyncMock(return_value={"resolved": {
        "TEST": {"execution_quote": {"bid": 4.8, "reference_price": 4.8, "limit_price": 4.8,
                                     "quote_time": stamp, "price_basis": "PUBLIC_FRESH_BID"}},
    }}))
    result = await public_execution.process_protective_exits()
    assert not result["submitted"]
    client.cancel_order.assert_awaited_once_with("core-stop")
    client.submit_equity_order.assert_not_awaited()
    assert any("protective_order_id" in c.args[1]["$set"] for c in update.call_args_list) == confirmed
