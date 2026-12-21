from datetime import datetime

import pytest

from services import public_api, public_execution, public_sessions


@pytest.mark.parametrize("stamp,expected", [
    ("09-13 19:59", "CLOSED"), ("09-13 20:00", "TWENTY_FOUR_HOURS"),
    ("09-14 03:59", "TWENTY_FOUR_HOURS"), ("09-14 04:00", "EXTENDED"),
    ("09-14 09:29", "EXTENDED"), ("09-14 09:30", "CORE"),
    ("09-14 15:59", "CORE"), ("09-14 16:00", "EXTENDED"),
    ("09-14 19:59", "EXTENDED"), ("09-14 20:00", "TWENTY_FOUR_HOURS"),
    ("09-18 20:00", "CLOSED"), ("09-19 12:00", "CLOSED"),
    ("09-06 20:00", "CLOSED"), ("09-07 12:00", "CLOSED"),
    ("09-07 20:00", "UNKNOWN"), ("11-27 13:00", "EXTENDED"),
    ("12-24 12:59", "CORE"), ("12-24 13:00", "EXTENDED"),
    ("12-24 16:59", "EXTENDED"), ("12-24 17:00", "CLOSED"),
    ("12-24 20:00", "CLOSED"), ("12-25 10:00", "CLOSED"),
])
def test_public_et_calendar(stamp, expected):
    now = datetime.fromisoformat("2026-" + stamp).replace(tzinfo=public_sessions.ET)
    assert public_sessions.session_now(now) == expected
    entry, reason = public_execution._entry_order_shape(6, 2, now=now)
    exit_shape, _ = public_execution._exit_order_shape(3, now=now)
    if expected in {"UNKNOWN", "CLOSED"}:
        assert entry is exit_shape is None
    elif stamp in {"11-27 13:00", "12-24 13:00", "12-24 16:59"}:
        assert entry is None and reason == "public_early_close_entry_hold"
        assert exit_shape == {"quantity": 3, "session": "EXTENDED"}
    elif expected != "CORE":
        assert entry == exit_shape == {"quantity": 3, "session": expected}
        assert "whole_share" in public_execution._entry_order_shape(6, 10, now=now)[1]
        assert "residual" in public_execution._exit_order_shape(2.6, now=now)[1]
        assert public_execution._exit_order_shape(0.6, now=now)[0] is None


@pytest.mark.parametrize("session", ["EXTENDED", "TWENTY_FOUR_HOURS"])
@pytest.mark.parametrize("invalid", [
    {"quantity": 0.6}, {"quantity": 10001}, {"quantity": None, "amount": 6},
    {"side": "INVALID"}, {"limit_price": None}, {"limit_price": float("nan")},
    {"stop_price": 2}, {"order_class": "OTO", "stop_loss": 1}, {"time_in_force": "GTD"},
])
def test_public_invalid_limit_orders(session, invalid):
    args = dict(symbol="TEST", session=session, side="BUY", quantity=3, limit_price=2)
    with pytest.raises(public_api.PublicAPIError):
        public_api.PublicAPIClient._equity_order_payload(**{**args, **invalid})


def test_native_stop_requires_current_working_core_coverage(monkeypatch):
    from datetime import timezone
    row = dict(protective_order_id="synthetic", protective_order_qty=3, qty_remaining=3,
               protective_order_status="NEW", protective_order_checked_at=datetime.now(timezone.utc).isoformat())
    monkeypatch.setattr(public_execution, "_public_session_now", lambda: "CORE")
    assert public_execution._verified_native_stop(row)
    for changes in [dict(protective_order_status="SUBMITTED"), dict(protective_order_qty=2),
                    dict(protective_order_checked_at=None)]:
        assert not public_execution._verified_native_stop({**row, **changes})
    monkeypatch.setattr(public_execution, "_public_session_now", lambda: "EXTENDED")
    assert not public_execution._verified_native_stop(row)


@pytest.mark.asyncio
async def test_unknown_placement_blocks_new_public_id_and_refresh_does_not(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    from services import execution_safety as guard

    intents = AsyncMock()
    monkeypatch.setattr(guard, "get_db", lambda: SimpleNamespace(execution_intents=intents))
    await guard.mark_execution_intent("old", "placement_unknown")
    assert "expires_at" in intents.update_one.await_args.args[1]["$unset"]
    intents.find_one.return_value = {"client_order_id": "old"}
    result = await guard.claim_execution_intent(scope="public_equity_exit", client_order_id="new",
                                                symbol="TEST", side="sell")
    assert result["reason"] == "public_placement_requires_reconciliation"
    intents.insert_one.assert_not_awaited()
    intents.delete_one.assert_not_awaited()
    await guard.mark_execution_intent("never-sent", "refresh_required")
    assert intents.delete_one.await_args.args[0]["status"] == "claimed"


def test_allocation_never_rounds_up():
    assert public_execution._allocation({"allocation_usd": 5.99}) == 4
    assert public_execution._allocation({"allocation_usd": 1.99}) == 0


def test_entry_hold_is_rechecked_at_dispatch(monkeypatch):
    from datetime import timezone
    monkeypatch.setattr(public_sessions, "session_now", lambda *_: "EXTENDED")
    monkeypatch.setattr(public_sessions, "early_close_entry_hold", lambda *_: True)
    payload = {"equityMarketSession": "EXTENDED", "orderType": "LIMIT", "orderSide": "BUY"}
    with pytest.raises(public_api.PublicTradingBlocked, match="early-close"):
        public_api._check_dispatch(payload, datetime.now(timezone.utc))
    public_api._check_dispatch({**payload, "orderSide": "SELL"}, datetime.now(timezone.utc))
