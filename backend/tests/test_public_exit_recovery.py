"""Exercise the real monitor, intent store logic and adapter with offline I/O."""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

from dataclasses import replace
import pytest

from services import execution_safety as intents, lottery, postgres_store, public_api, public_execution as exits


@pytest.fixture
def rig(monkeypatch):
    trade = dict(client_order_id="entry", public_order_id="entry-order", ticker="TEST",
                 broker_base="public", status="OPEN", fill_status="FILLED", filled_avg_price=100,
                 filled_at="2026-12-01T15:00:00Z", qty_remaining=1, current_stop=105,
                 protective_order_error="not allowed on lit exchanges")
    r = SimpleNamespace(now=datetime(2026, 12, 16, 15, tzinfo=timezone.utc),
                        trade=trade, docs={}, bid=104, qty=1, report=None)

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return r.now.astimezone(tz)

    class Collection:
        def __init__(self, docs):
            self.docs = docs

        async def insert_one(self, doc):
            await asyncio.sleep(0)
            duplicate = doc["_id"] in self.docs
            self.docs.setdefault(doc["_id"], dict(doc))
            return SimpleNamespace(duplicate=duplicate)

        def find(self, query, *_):
            rows = [dict(d) for d in self.docs.values() if postgres_store._matches(d, query)]
            return SimpleNamespace(to_list=AsyncMock(return_value=rows))

        async def find_one(self, query, *_):
            return next(iter(await self.find(query).to_list(1)), None)

        async def update_one(self, query, update):
            for d in self.docs.values():
                if postgres_store._matches(d, query):
                    d.update(update["$set"])
                    return SimpleNamespace(matched_count=1)
            return SimpleNamespace(matched_count=0)

    db = SimpleNamespace(tf_trades=Collection({"entry": trade}), execution_intents=Collection(r.docs),
                         bot_state=SimpleNamespace(update_one=AsyncMock()))
    for mod in (intents, exits):
        monkeypatch.setattr(mod, "get_db", lambda: db)
    monkeypatch.setattr(exits, "datetime", Clock)
    monkeypatch.setattr(intents, "_now", lambda: r.now)
    monkeypatch.setattr(exits.safety, "_now", lambda: r.now)
    monkeypatch.setattr(exits, "enabled", lambda: True)

    cfg = replace(public_api.config(), account_id="acct", live_equity_enabled=True, research_only=False)
    monkeypatch.setattr(public_api, "config", lambda: cfg)
    monkeypatch.setattr(public_api.public_sessions, "session_now", lambda: "CORE")
    monkeypatch.setattr(exits, "_public_session_now", lambda *_: "CORE")
    instrument = {"symbol": "TEST", "type": "EQUITY"}

    async def preflight(payload, **kwargs):
        return {"instrument": {"symbol": "TEST", "type": "EQUITY"}, "orderValue": "104"}

    async def place(payload, **kwargs):
        return {"orderId": payload["orderId"]}

    async def lookup(key):
        if isinstance(r.report, Exception):
            raise r.report
        return r.report

    client = public_api.PublicAPIClient
    monkeypatch.setattr(client, "__aenter__", return_self)
    monkeypatch.setattr(client, "__aexit__", AsyncMock(return_value=False))
    r.preflight = AsyncMock(side_effect=preflight)
    r.place = AsyncMock(side_effect=place)
    r.lookup = AsyncMock(side_effect=lookup)
    async def request(self, method, path, *, payload, mutation, dispatch_check):
        dispatch_check()
        return await r.place(payload)
    monkeypatch.setattr(client, "_request", request)
    monkeypatch.setattr(client, "accounts", AsyncMock(return_value={"accounts": [{"accountId": "acct", "tradePermissions": "BUY_AND_SELL"}]}))
    monkeypatch.setattr(client, "instruments", AsyncMock(return_value={"instrument": instrument, "trading": "BUY_AND_SELL", "fractionalTrading": "BUY_AND_SELL"}))
    r.quotes = AsyncMock(side_effect=lambda _: {"quotes": [
        dict(symbol="TEST", bid=r.bid, ask=r.bid + .1, quoteTime=r.now.isoformat())]})
    r.portfolio = AsyncMock(side_effect=lambda **kwargs: {"accountId": "acct", "positions": [{"instrument": {"symbol": "TEST", "type": "EQUITY"}, "quantity": r.qty}] if r.qty else [], "orders": []})
    for name, mock in [("quotes", r.quotes), ("portfolio", r.portfolio), ("get_order", r.lookup),
                       ("preflight_single_leg", r.preflight)]:
        monkeypatch.setattr(client, name, mock)
    for name, result in [("_broker_orders_with_search", ({}, {})), ("_import_unmanaged_broker_positions", 0),
                         ("_reconcile_closed_broker_history", {}), ("label_legacy_unattributed_positions", 0),
                         ("sync_public_learning_ledger", {}), ("_reconcile_public_phase_exits", {"updates": 0, "poll_errors": 0})]:
        monkeypatch.setattr(exits, name, AsyncMock(return_value=result))
    monkeypatch.setattr(lottery, "close_filled_lottery_entry", AsyncMock())
    return r


async def return_self(self):
    return self


@pytest.mark.asyncio
async def test_preflight_retry_has_one_winner_and_fresh_inputs(rig):
    r = rig
    r.preflight.side_effect = [public_api.PublicAPIError("Public API HTTP 400: rejected"),
                               {"instrument": {"symbol": "TEST", "type": "EQUITY"}, "orderValue": "104"}]
    assert not (await exits.process_protective_exits())["ok"]
    r.now += timedelta(seconds=59)
    assert (await exits.process_protective_exits())["errors"][0]["reason"] == "exit_preflight_backoff"
    assert r.preflight.await_count == 1
    r.now += timedelta(seconds=1)
    r.bid, r.qty = 106, .6  # Rebound cannot erase the latched breach.
    await asyncio.gather(exits.process_protective_exits(), exits.submit_exit_to_cash("TEST"))
    assert r.place.await_count == 1 and len(r.docs) == 2
    payload = r.place.await_args.args[0]
    assert float(payload["limitPrice"]) == 106 and float(payload["quantity"]) == .6
    assert payload["orderId"] != r.preflight.await_args_list[0].args[0]["orderId"]


@pytest.mark.asyncio
async def test_preflight_retries_stop_at_budget(rig):
    rig.preflight.side_effect = None
    rig.preflight.return_value = {"outcome": "REJECTED"}
    for delay in [0, 60, 120, 240, 86401]:
        rig.now += timedelta(seconds=delay)
        result = await exits.process_protective_exits()
        assert not result["ok"]
    assert result["errors"][0]["reason"] == "exit_retry_limit_operator_required"
    assert rig.preflight.await_count == 4
    rig.place.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("report", [None, {}, TimeoutError(), {"orderId": "wrong"}, "no_fills", "wrong_side"])
async def test_unknown_never_expires_or_closes_on_missing_position(rig, report):
    r = rig
    r.place.side_effect = TimeoutError()
    assert not (await exits.process_protective_exits())["ok"]
    key = r.place.await_args.args[0]["orderId"]
    doc, = r.docs.values()
    assert doc["status"] == "exit_outcome_unknown" and "expires_at" not in doc
    if report == "no_fills":
        report = dict(orderId=key, symbol="TEST", side="SELL", status="CANCELED")
    if report == "wrong_side":
        report = dict(orderId=key, symbol="TEST", side="BUY", status="REJECTED", filledQuantity=0)
    r.report = report
    r.now += timedelta(days=2)
    r.qty = 0
    assert not (await exits.reconcile())["ok"]
    r.lookup.assert_awaited_once_with(key)
    assert r.trade["status"] == "OPEN" and r.trade["emergency_exit_order_id"] == key
    r.qty = 1
    assert not (await exits.process_protective_exits())["ok"]
    assert not (await exits.submit_exit_to_cash("TEST"))["submitted"]
    assert r.place.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("terminal", ["CANCELED", "FILLED", "EXPIRED"])
async def test_timeout_adopts_exact_order_and_accounts_only_incremental_fills(rig, terminal):
    r = rig
    r.place.side_effect = TimeoutError()
    await exits.process_protective_exits()
    key = r.place.await_args.args[0]["orderId"]
    r.report = dict(orderId=key, instrument={"symbol": "TEST"}, orderSide="SELL",
                    status="ACCEPTED", filledQuantity=0)
    await exits.reconcile()
    await exits.process_protective_exits()
    r.report.update(status="PARTIALLY_FILLED", filledQuantity=.4, averagePrice=110)
    r.qty = .6
    await exits.reconcile()
    await exits.reconcile()
    assert r.trade["qty_remaining"] == .6 and r.trade["realized_exit_proceeds"] == 44
    assert r.place.await_count == 1
    r.report.update(status=terminal, filledQuantity=1 if terminal == "FILLED" else .7, averagePrice=104)
    r.qty = 0 if terminal == "FILLED" else .3
    await exits.reconcile()
    assert next(iter(r.docs.values()))["status"] == "exit_reconciled"
    if terminal == "FILLED":
        assert r.trade["status"] == "CLOSED" and r.trade["realized_pnl"] == 4
    else:
        assert r.trade["emergency_exit_previous_order_id"] == key
        assert r.trade["qty_remaining"] == pytest.approx(.3)
        r.place.side_effect = lambda payload: {"orderId": payload["orderId"]}
        await exits.process_protective_exits()
        assert r.place.await_count == 1  # Verified terminal cancellation retains original retry backoff.
        r.now += timedelta(seconds=60)
        await exits.process_protective_exits()
        payload = r.place.await_args.args[0]
        assert payload["orderId"] != key and float(payload["quantity"]) == .3


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["claimed", "broker_rejected", "broker_response_invalid", "submitted"])
async def test_legacy_ambiguous_intent_is_never_reclaimed(rig, status):
    key = intents.stable_client_order_id("public_exit", "entry", "TEST", None, prefix="public")
    rig.docs["intent:" + key] = {"_id": "intent:" + key, "status": status,
                                 "expires_at": (rig.now - timedelta(days=1)).isoformat()}
    result = await exits.process_protective_exits()
    assert not result["ok"] and result["errors"][0]["reason"] == "exit_intent_unresolved_check_broker"
    rig.preflight.assert_not_awaited()


@pytest.mark.asyncio
async def test_scheduled_monitor_persists_unresolved_breach(rig, monkeypatch):
    from services import pm_ratchet, scheduler

    class Jobs:
        def __init__(self, **kwargs):
            self.jobs = {}
            self.running = False

        def add_job(self, func, trigger, **kwargs):
            self.jobs[kwargs["id"]] = func

        def start(self):
            self.running = True

        def shutdown(self, **kwargs):
            self.running = False

    state = SimpleNamespace(find_one=AsyncMock(return_value={}), update_one=AsyncMock())
    monkeypatch.setattr(scheduler, "_scheduler", None)
    monkeypatch.setattr(scheduler, "AsyncIOScheduler", Jobs)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.setattr(scheduler, "get_db", lambda: SimpleNamespace(bot_state=state))
    monkeypatch.setattr(scheduler, "log_activity", AsyncMock())
    monkeypatch.setattr(scheduler, "persist_live_position_snapshot", AsyncMock(return_value={
        "snapshot_at": rig.now.isoformat(), "totals": {"positions": 1, "open_orders": 0, "unrealized_pl": 0},
    }))
    monkeypatch.setattr(exits, "protection_coverage", AsyncMock(return_value={}))
    monkeypatch.setattr(pm_ratchet, "process_open_ratchets", AsyncMock(return_value={"ok": True}))
    rig.place.side_effect = TimeoutError()
    scheduler.start_scheduler()
    try:
        job = scheduler._scheduler.jobs["position_monitor"]
        for delay in (0, 86401):
            rig.now += timedelta(seconds=delay)
            await job()
            latest = [call.args[1]["$set"] for call in state.update_one.await_args_list
                      if call.args[0]["_id"] == "public_position_monitor_latest"][-1]
            assert latest["monitor_ok"] is False
            monitor = latest["management"]["legacy_position_monitor"]
            assert any(row["stage"] == "public_protective_exits" for row in monitor["failures"])
        assert rig.place.await_count == 1
    finally:
        scheduler.shutdown_scheduler()


@pytest.mark.asyncio
async def test_missing_placement_id_and_terminal_zero_fill(rig):
    r = rig
    r.place.side_effect = None
    r.place.return_value = {}
    assert not (await exits.process_protective_exits())["ok"]
    key = r.place.await_args.args[0]["orderId"]
    r.report = dict(orderId=key, status="REJECTED", symbol="TEST", side="SELL", filledQuantity=0)
    await exits.reconcile()
    # Even an exact zero-fill rejection needs review before another sell.
    assert r.trade["emergency_exit_order_id"] == key
    assert r.trade["qty_remaining"] == 1
    assert r.trade["emergency_exit_status"] == "REJECTED"
    assert not (await exits.process_protective_exits())["ok"]
    assert r.place.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("quantity", [0, False, -1, 1.1, float("nan")])
async def test_regressing_or_invalid_terminal_report_cannot_release_claim(rig, quantity):
    r = rig
    r.place.side_effect = TimeoutError()
    await exits.process_protective_exits()
    key = r.place.await_args.args[0]["orderId"]
    r.report = dict(orderId=key, symbol="TEST", side="SELL", status="PARTIALLY_FILLED",
                    filledQuantity=.4, averagePrice=100)
    await exits.reconcile()
    r.report.update(status="CANCELED", filledQuantity=quantity)
    assert not (await exits.reconcile())["ok"]
    assert r.trade["qty_remaining"] == .6
    assert not (await exits.process_protective_exits())["ok"]
    assert r.place.await_count == 1
