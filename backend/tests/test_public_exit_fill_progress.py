from services import public_execution
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest


def test_cumulative_emergency_partial_replay_does_not_sell_twice():
    trade = {"emergency_exit_filled_qty": 0.4, "emergency_exit_fill_price": 110}
    replay = public_execution._exit_fill_progress(trade, 0.4, 110, prefix="emergency_exit")
    assert replay["quantity"] == 0
    final = public_execution._exit_fill_progress(trade, 1, 104, prefix="emergency_exit")
    assert final["quantity"] == 0.6
    assert final["total_qty"] == 1
    assert final["total_proceeds"] == 104
    assert final["price"] == 100


def test_exit_accounting_preserves_prior_order_proceeds_on_retry():
    trade = {"emergency_exit_filled_qty": 0, "emergency_exit_fill_price": 0,
             "realized_exit_qty": 0.4, "realized_exit_proceeds": 44}
    final = public_execution._exit_fill_progress(trade, 0.6, 100, prefix="emergency_exit")
    assert final["total_qty"] == 1
    assert final["total_proceeds"] == 104
    assert final["average_price"] == 104


def test_protective_partial_accounting_uses_cumulative_average_not_last_delta():
    trade = {"protective_filled_qty": 0.4, "protective_fill_price": 110}
    final = public_execution._exit_fill_progress(trade, 1, 104, prefix="protective")
    assert final["total_proceeds"] == 104
    assert final["average_price"] == 104


@pytest.mark.asyncio
@pytest.mark.parametrize("terminal,final_qty", [("FILLED", 1), ("FILLED", 0.7), ("CANCELED", 0.7), ("EXPIRED", 0.7)])
async def test_reconcile_partial_replay_and_terminal_exit(monkeypatch, terminal, final_qty):
    trade = {"client_order_id": "entry", "public_order_id": "entry-order", "ticker": "TEST",
             "broker_base": "public", "status": "OPEN", "fill_status": "FILLED",
             "qty_remaining": 1.0, "filled_avg_price": 100, "filled_at": "2026-12-01T15:00:00Z",
             "protective_order_error": "not allowed on lit exchanges", "emergency_exit_order_id": "exit"}
    report = {"status": "PARTIALLY_FILLED", "filledQuantity": 0.4, "averagePrice": 110}

    class Cursor:
        def __init__(self, rows): self.rows = rows
        async def to_list(self, _limit): return [dict(row) for row in self.rows]
    class Trades:
        def find(self, query, *_args):
            if "emergency_exit_order_id" in query:
                return Cursor([trade] if trade.get("emergency_exit_order_id") and trade["status"] == "OPEN" else [])
            return Cursor([])
        async def update_one(self, _query, update): trade.update(update.get("$set", {}))
    class Client:
        async def __aenter__(self): return self
        async def __aexit__(self, *_args): pass
        async def portfolio(self): return {"positions": []}
    db = SimpleNamespace(tf_trades=Trades(), bot_state=SimpleNamespace(update_one=AsyncMock()))
    monkeypatch.setattr(public_execution, "get_db", lambda: db)
    monkeypatch.setattr(public_execution, "enabled", lambda: True)
    monkeypatch.setattr(public_execution.public_api, "PublicAPIClient", lambda **_kwargs: Client())
    monkeypatch.setattr(public_execution, "_broker_orders_with_search", AsyncMock(return_value=({}, {})))
    monkeypatch.setattr(public_execution, "_get_order_with_portfolio_fallback", AsyncMock(side_effect=lambda *_args: dict(report)))
    for name, value in [("_import_unmanaged_broker_positions", 0), ("_reconcile_closed_broker_history", {}),
                        ("_import_unattributed_closed_broker_history", {}), ("label_legacy_unattributed_positions", 0),
                        ("sync_public_learning_ledger", {}), ("_reconcile_public_phase_exits", {"updates": 0, "poll_errors": 0})]:
        monkeypatch.setattr(public_execution, name, AsyncMock(return_value=value))
    from services import lottery
    close = AsyncMock()
    monkeypatch.setattr(lottery, "close_filled_lottery_entry", close)
    await public_execution.reconcile()
    assert trade["qty_remaining"] == 0.6
    await public_execution.reconcile()
    assert trade["qty_remaining"] == 0.6
    assert close.await_count == 1
    report.update(status=terminal, filledQuantity=final_qty, averagePrice=104)
    await public_execution.reconcile()
    if final_qty == 1:
        assert trade["qty_remaining"] == 0
        assert trade["realized_pnl"] == 4
        assert trade["status"] == "CLOSED"
    else:
        assert trade["qty_remaining"] == pytest.approx(0.3)
        assert trade["status"] == "OPEN"
        assert trade["emergency_exit_order_id"] is None
        assert trade["emergency_exit_previous_order_id"] == "exit"


@pytest.mark.asyncio
async def test_manual_and_ratchet_exit_share_one_intent_even_before_ledger_write(monkeypatch):
    from datetime import datetime, timezone
    trade = {"client_order_id": "entry", "ticker": "TEST", "qty_remaining": 1, "current_stop": 105}
    class Cursor:
        async def to_list(self, _limit): return [dict(trade)]
    class Trades:
        async def find_one(self, *_args): return dict(trade)
        def find(self, *_args): return Cursor()
        # Deliberately model a concurrent reader with the pre-submit row.
        async def update_one(self, *_args): pass
    submissions = []
    claims = set()
    async def claim(**kwargs):
        key = kwargs["client_order_id"]
        if key in claims: return {"ok": False, "reason": "duplicate_execution_intent"}
        claims.add(key)
        return {"ok": True}
    class Client:
        async def __aenter__(self): return self
        async def __aexit__(self, *_args): pass
        async def portfolio(self): return {"positions": [{"symbol": "TEST", "quantity": 1}]}
        async def quotes(self, _symbols):
            return {"quotes": [{"symbol": "TEST", "bid": 104, "ask": 104.1,
                                "quoteTime": datetime.now(timezone.utc).isoformat()}]}
        async def submit_equity_order(self, **kwargs):
            submissions.append(kwargs)
            return {"order": {"orderId": "one-exit"}}
    monkeypatch.setattr(public_execution, "get_db", lambda: SimpleNamespace(tf_trades=Trades()))
    monkeypatch.setattr(public_execution, "enabled", lambda: True)
    monkeypatch.setattr(public_execution.public_api, "PublicAPIClient", lambda **_kwargs: Client())
    monkeypatch.setattr(public_execution, "_public_session_now", lambda *_args: "CORE")
    monkeypatch.setattr(public_execution.execution_safety, "claim_execution_intent", claim)
    monkeypatch.setattr(public_execution.execution_safety, "mark_execution_intent", AsyncMock())
    manual=await public_execution.submit_exit_to_cash("TEST")
    assert not manual["submitted"]
    assert manual["reason"]=="public_explicit_exit_helper_disabled_pending_shared_receipt"
    assert not submissions
    assert (await public_execution.process_protective_exits())["submitted"]
    assert len(submissions) == 1
