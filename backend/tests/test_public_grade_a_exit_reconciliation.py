from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
import copy
import httpx
import pytest

from services import public_execution as e, public_api as a

KEY = "public-verified-test-only"
ACCOUNT = "mock-account"
UUID = e._public_order_uuid(KEY)


def http_error(code, text="order unavailable"):
    return a.PublicHTTPError(httpx.Response(code, text=text))


class Trades:
    def __init__(self, trade):
        self.trade = trade
    async def update_one(self, query, update):
        for key, val in query.items():
            if key == "emergency_exit_reconcile_pending.order_id":
                actual = (self.trade.get("emergency_exit_reconcile_pending") or {}).get("order_id")
            else:
                actual = self.trade.get(key)
            if actual != val:
                return SimpleNamespace(matched_count=0)
        self.trade.update(copy.deepcopy(update["$set"]))
        return SimpleNamespace(matched_count=1)


class Intents:
    def __init__(self):
        self.row = {"_id": f"intent:{KEY}", "client_order_id": KEY,
                    "scope": "public_equity_exit", "symbol": "TEST", "side": "sell",
                    "status": "exit_outcome_unknown", "details": {"expected_order_id": UUID}}
    async def update_one(self, query, update):
        from services.postgres_store import _matches, PostgresCollection
        if self.row is None or not _matches(self.row, query):
            return SimpleNamespace(matched_count=0)
        PostgresCollection._apply_update(self.row, update, inserted=False)
        return SimpleNamespace(matched_count=1)


class Broker:
    _equity_order_payload = staticmethod(a.PublicAPIClient._equity_order_payload)
    def __init__(self):
        self.get_order = AsyncMock(side_effect=http_error(404))
        self.portfolio = AsyncMock(return_value={
            "accountId": ACCOUNT,
            "positions": [{"instrument":{"type":"EQUITY","symbol":"TEST"},"quantity":"3"}],
            "orders": [],
        })
        self.search_orders = AsyncMock(return_value={"orders":[]})
        self.preflight_single_leg = AsyncMock(return_value={"orderValue": 21})
        self.place_order = AsyncMock(return_value={"orderId":UUID})
        async def validated(payload,account,quote_time,placement_deadline=None):
            await self.preflight_single_leg(payload,account_id=account)
            if self.preflight_single_leg.return_value.get("outcome")=="REJECTED":
                raise a.PublicPreflightRejected("test rejection")
            return {"order":await self.place_order(payload,account_id=account)}
        self._validated_placement=AsyncMock(side_effect=validated)
    def _account(self):
        return ACCOUNT


def fixture(monkeypatch):
    broker = Broker()
    trade = {
        "ticker":"TEST","client_order_id":"entry","broker_base":"public","status":"OPEN",
        "qty_remaining":3.0,"emergency_exit_order_id":UUID,
        "emergency_exit_recovery_key":KEY,"emergency_exit_status":"OUTCOME_UNKNOWN","emergency_exit_recovery":True,
        "emergency_exit_replay_account":e._exit_account_fingerprint(ACCOUNT),
        "emergency_exit_replay_payload":broker._equity_order_payload(symbol="TEST",side="SELL",quantity=3,limit_price=7,session="CORE",order_id=KEY),
        "emergency_exit_dispatch_at":(datetime.now(timezone.utc)-timedelta(seconds=15)).isoformat(),
        "emergency_exit_replay_attempted_at":None,
    }
    db = SimpleNamespace(tf_trades=Trades(trade), execution_intents=Intents())
    monkeypatch.setattr(e.execution_safety, "get_db", lambda: db)
    quote = {"price_basis":"PUBLIC_FRESH_BID","bid":7.25,"quote_time":datetime.now(timezone.utc).isoformat()}
    monkeypatch.setattr(e,"_public_session_now",lambda: "CORE")
    return broker,trade,db,quote


@pytest.mark.asyncio
async def test_exact_same_body_uuid_once_even_concurrent(monkeypatch):
    b,t,db,q = fixture(monkeypatch)
    original=copy.deepcopy(t["emergency_exit_replay_payload"])
    assert original is not None
    stale=copy.deepcopy(t)
    assert await e._recover_unknown_exit(b,db,stale,q) == "public_exit_identical_replay_acknowledged"
    b.place_order.assert_awaited_once_with(original,account_id=ACCOUNT)
    assert t["emergency_exit_status"] == "REPLAY_ACK_PENDING_RECONCILIATION"
    assert await e._recover_unknown_exit(b,db,stale,q) == "public_exit_recovery_already_claimed"
    assert b.place_order.await_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("scenario",[
    "accepted","timeout","wrapped400","different_account","missing_orders","changed_qty",
    "competing_order","seen_history","history_unavailable","history_cap","stale_quote",
    "different_session","too_old","tampered_body","no_body","bid_below_limit","invalid_preflight",
    "replay_timeout",
])
async def test_unknown_does_not_create_new_order_or_clear_lock(monkeypatch,scenario):
    b,t,db,q=fixture(monkeypatch)
    if scenario=="accepted":b.get_order.side_effect=None;b.get_order.return_value={"orderId":UUID,"status":"NEW"}
    elif scenario=="timeout":b.get_order.side_effect=TimeoutError()
    elif scenario=="wrapped400":b.get_order.side_effect=http_error(400,"upstream response 504")
    elif scenario=="different_account":b.portfolio.return_value["accountId"]="other"
    elif scenario=="missing_orders":del b.portfolio.return_value["orders"]
    elif scenario=="changed_qty":b.portfolio.return_value["positions"][0]["quantity"]="2"
    elif scenario=="competing_order":b.portfolio.return_value["orders"]=[{"instrument":{"symbol":"TEST"}}]
    elif scenario=="seen_history":b.search_orders.return_value={"orders":[{"orderId":UUID,"instrument":{"symbol":"TEST"},"status":"FILLED"}]}
    elif scenario=="history_unavailable":b.search_orders.side_effect=TimeoutError()
    elif scenario=="history_cap":b.search_orders.return_value={"orders":[{}]*500}
    elif scenario=="stale_quote":q["quote_time"]=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat()
    elif scenario=="different_session":monkeypatch.setattr(e,"_public_session_now",lambda:"EXTENDED")
    elif scenario=="too_old":t["emergency_exit_dispatch_at"]=(datetime.now(timezone.utc)-timedelta(minutes=10)).isoformat()
    elif scenario=="tampered_body":t["emergency_exit_replay_payload"]["orderSide"]="BUY"
    elif scenario=="no_body":del t["emergency_exit_replay_payload"]
    elif scenario=="bid_below_limit":q["bid"]=6
    elif scenario=="invalid_preflight":b.preflight_single_leg.return_value={"outcome":"REJECTED"}
    elif scenario=="replay_timeout":b.place_order.side_effect=TimeoutError()
    result=await e._recover_unknown_exit(b,db,copy.deepcopy(t),q)
    assert result != "public_exit_identical_replay_acknowledged"
    assert t["emergency_exit_order_id"]==UUID and t["emergency_exit_recovery_key"]==KEY
    if scenario=="replay_timeout":
        assert b.place_order.await_count==1
        assert await e._recover_unknown_exit(b,db,copy.deepcopy(t),q)=="public_exit_reconciliation_required"
    else:b.place_order.assert_not_awaited()


@pytest.mark.asyncio
async def test_dispatch_requires_durable_receipt_before_broker(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t["emergency_exit_order_id"]=None
    mark=AsyncMock();monkeypatch.setattr(e.execution_safety,"mark_execution_intent",mark)
    body=t["emergency_exit_replay_payload"]
    await e._persist_exit_dispatch(db,copy.deepcopy(t),KEY,body,ACCOUNT)
    assert t["emergency_exit_order_id"]==UUID
    assert t["emergency_exit_status"]=="OUTCOME_UNKNOWN"
    mark.assert_awaited_once()
    with pytest.raises(RuntimeError,match="not durable"):
        await e._persist_exit_dispatch(db,copy.deepcopy(t),KEY,body,ACCOUNT)


@pytest.mark.asyncio
async def test_terminal_receipt_survives_interrupted_intent_release(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t["emergency_exit_reconcile_pending"]={"key":KEY,"order_id":UUID,"status":"CANCELLED"}
    mark=AsyncMock(side_effect=RuntimeError("db temporarily unavailable"))
    monkeypatch.setattr(e.execution_safety,"mark_execution_intent",mark)
    with pytest.raises(RuntimeError):
        await e._finish_emergency_reconciliation(db,copy.deepcopy(t))
    assert t["emergency_exit_reconcile_pending"] is not None
    mark.side_effect=None
    await e._finish_emergency_reconciliation(db,copy.deepcopy(t))
    assert t["emergency_exit_reconcile_pending"] is None
    assert t["emergency_exit_recovery_key"] is None


def test_wrapped_400_is_not_definite_rejection():
    assert not http_error(400,"invalid quantity").transport_ambiguous
    assert http_error(400,"upstream response 504").transport_ambiguous
    assert http_error(400,"upstream response 429").transport_ambiguous
    assert http_error(400,"upstream response 500").transport_ambiguous
    assert http_error(500).transport_ambiguous


@pytest.mark.asyncio
async def test_broker_rejected_backoff_then_one_new_claim(monkeypatch):
    expired=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()
    future=(datetime.now(timezone.utc)+timedelta(seconds=30)).isoformat()
    claim=AsyncMock(return_value={"ok":False,"existing":{"status":"exit_broker_rejected","details":{"retry_at":future}}})
    monkeypatch.setattr(e.execution_safety,"claim_execution_intent",claim)
    assert (await e._claim_monitored_exit({"client_order_id":"entry"},"TEST",{"stop":7}))[2]=="exit_preflight_backoff"
    assert claim.await_count==1
    claim.reset_mock()
    claim.side_effect=[{"ok":False,"existing":{"status":"exit_broker_rejected","details":{"retry_at":expired}}},{"ok":True}]
    key,attempt,blocked=await e._claim_monitored_exit({"client_order_id":"entry"},"TEST",{"stop":7})
    assert key and attempt==1


@pytest.mark.asyncio
async def test_adapter_persists_exact_body_before_mock_transport_dispatch(monkeypatch):
    import json
    order_seen=[]
    recorded=[]
    monkeypatch.setattr(a.public_sessions,"session_now",lambda *args:"CORE")
    cfg=a.PublicAPIConfig(enabled=True,api_base="https://mock.invalid",secret="fake",
        access_token="fake",account_id=ACCOUNT,research_only=False,live_equity_enabled=True,
        max_account_usd=100,max_order_usd=10,timeout_seconds=2)
    async def transport(request):
        if request.url.path.endswith("/account"):
            return httpx.Response(200,json={"accounts":[{"accountId":ACCOUNT,"tradePermissions":"BUY_AND_SELL"}]})
        if "/instrument/" in request.url.path or "/instruments/" in request.url.path:
            return httpx.Response(200,json={"instrument":{"symbol":"TEST","type":"EQUITY"},"trading":"BUY_AND_SELL"})
        body=json.loads(request.content)
        if "preflight" in request.url.path:return httpx.Response(200,json={"orderValue":21,"instrument":{"symbol":"TEST","type":"EQUITY"}})
        assert recorded and recorded[-1]==body
        order_seen.append(body)
        raise httpx.ReadTimeout("synthetic timeout")
    async def record(body,account):
        assert account==ACCOUNT
        recorded.append(copy.deepcopy(body))
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as http:
        async with a.PublicAPIClient(cfg,http,use_sdk=False) as c:
            with pytest.raises(a.PublicAPIError, match="ReadTimeout"):
                await c.submit_equity_order(symbol="TEST",side="SELL",quantity=3,
                    limit_price=7,client_order_id=KEY,quote_time=datetime.now(timezone.utc).isoformat(),before_place=record)
    assert len(recorded)==len(order_seen)==1
    assert recorded[0]["orderId"]==UUID


@pytest.mark.asyncio
async def test_adapter_durable_failure_never_dispatches(monkeypatch):
    cfg=a.PublicAPIConfig(enabled=True,api_base="https://mock.invalid",secret="fake",
        access_token="fake",account_id=ACCOUNT,research_only=False,live_equity_enabled=True,
        max_account_usd=100,max_order_usd=10,timeout_seconds=2)
    paths=[]
    monkeypatch.setattr(a.public_sessions,"session_now",lambda *args:"CORE")
    async def transport(request):
        paths.append(request.url.path)
        if request.url.path.endswith("/account"):
            return httpx.Response(200,json={"accounts":[{"accountId":ACCOUNT,"tradePermissions":"BUY_AND_SELL"}]})
        if "/instrument/" in request.url.path or "/instruments/" in request.url.path:
            return httpx.Response(200,json={"instrument":{"symbol":"TEST","type":"EQUITY"},"trading":"BUY_AND_SELL"})
        return httpx.Response(200,json={"orderValue":21,"instrument":{"symbol":"TEST","type":"EQUITY"}})
    async def record(*args):
        raise RuntimeError("synthetic db failure")
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as http:
        async with a.PublicAPIClient(cfg,http,use_sdk=False) as c:
            with pytest.raises(a.PublicTradingBlocked) as caught:
                await c.submit_equity_order(symbol="TEST",side="SELL",quantity=3,
                    limit_price=7,client_order_id=KEY,quote_time=datetime.now(timezone.utc).isoformat(),before_place=record)
    assert "receipt" in str(caught.value)
    assert len(paths)==3 and "preflight" in paths[-1]


@pytest.mark.asyncio
async def test_actual_reconcile_partial_terminal_and_mismatched_position(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t.update(fill_status="FILLED",filled_avg_price=10,emergency_exit_order_qty=3,public_order_id="entry-order")
    b.portfolio.return_value["positions"][0]["quantity"]="2"
    report={"orderId":UUID,"instrument":{"symbol":"TEST","type":"EQUITY"},"side":"SELL",
            "status":"PARTIALLY_FILLED","filledQuantity":"1","averagePrice":"7"}
    class Cursor:
        def __init__(self,rows):self.rows=rows
        async def to_list(self,_limit):return [copy.deepcopy(r) for r in self.rows]
    class ReconcileTrades(Trades):
        def find(self,q,*args):
            if "emergency_exit_reconcile_pending" in q:
                return Cursor([t] if t.get("emergency_exit_reconcile_pending") else [])
            if "emergency_exit_order_id" in q:
                return Cursor([t] if t.get("emergency_exit_order_id") and t["status"]=="OPEN" else [])
            if q.get("status")=="OPEN" and len(q)==2:
                return Cursor([t] if t["status"]=="OPEN" else [])
            return Cursor([])
    db.tf_trades=ReconcileTrades(t);db.bot_state=SimpleNamespace(update_one=AsyncMock())
    class Client(Broker):
        async def __aenter__(self):return b
        async def __aexit__(self,*args):pass
    monkeypatch.setattr(e,"get_db",lambda:db)
    monkeypatch.setattr(e,"enabled",lambda:True)
    monkeypatch.setattr(e.public_api,"PublicAPIClient",lambda **kwargs:Client())
    monkeypatch.setattr(e,"_broker_orders_with_search",AsyncMock(return_value=({},{})))
    monkeypatch.setattr(e,"_get_order_with_portfolio_fallback",AsyncMock(side_effect=lambda *_:copy.deepcopy(report)))
    for name,value in [("_import_unmanaged_broker_positions",0),("_reconcile_closed_broker_history",{}),
        ("label_legacy_unattributed_positions",0),("sync_public_learning_ledger",{}),
        ("_reconcile_public_phase_exits",{"updates":0,"poll_errors":0})]:
        monkeypatch.setattr(e,name,AsyncMock(return_value=value))
    mark=AsyncMock();monkeypatch.setattr(e.execution_safety,"mark_execution_intent",mark)
    from services import lottery
    close=AsyncMock();monkeypatch.setattr(lottery,"close_filled_lottery_entry",close)
    await e.reconcile()
    assert t["qty_remaining"]==2 and t["emergency_exit_order_id"]==UUID
    await e.reconcile()
    assert t["qty_remaining"]==2 and close.await_count==1
    mark.assert_not_awaited()
    report.update(status="CANCELLED")
    b.portfolio.return_value["positions"][0]["quantity"]="1" # inconsistent with matched fill
    result=await e.reconcile()
    assert not result["ok"] and t["emergency_exit_order_id"]==UUID
    mark.assert_not_awaited()
    b.portfolio.return_value["positions"][0]["quantity"]="2"
    result=await e.reconcile()
    assert result["ok"] and t["qty_remaining"]==2
    assert t["emergency_exit_order_id"] is None and t["emergency_exit_recovery_key"] is None
    assert close.await_count==1
    mark.assert_awaited_once()
    assert mark.await_args.args == (KEY,"exit_reconciled",{"order_id":UUID,"status":"CANCELLED"})
    assert mark.await_args.kwargs["expected"]["scope"] == "public_equity_exit"


@pytest.mark.asyncio
async def test_monitor_timeout_recovers_only_original_uuid(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t.update(emergency_exit_order_id=None,emergency_exit_recovery_key=None,
             emergency_exit_replay_payload=None,emergency_exit_status=None,emergency_exit_recovery=False,
             current_stop=8,pm_active_stop=8,fill_status="FILLED")
    class Cursor:
        async def to_list(self,_limit):return [copy.deepcopy(t)]
    class MonitorTrades(Trades):
        def find(self,*args):return Cursor()
    db.tf_trades=MonitorTrades(t)
    class Client:
        _order_id = staticmethod(e._public_order_uuid)
        def __init__(self, **kwargs):pass
        async def __aenter__(self):return b
        async def __aexit__(self,*args):pass
    async def submit(**kwargs):
        payload=b._equity_order_payload(symbol=kwargs["symbol"],side=kwargs["side"],
            quantity=kwargs["quantity"],limit_price=kwargs["limit_price"],
            session=kwargs["session"],order_id=kwargs["client_order_id"])
        await kwargs["before_place"](payload,ACCOUNT)
        raise a.PublicAPIError("synthetic read timeout")
    b.submit_equity_order=AsyncMock(side_effect=submit)
    monkeypatch.setattr(e,"get_db",lambda:db)
    monkeypatch.setattr(e,"enabled",lambda:True)
    monkeypatch.setattr(e.public_api,"PublicAPIClient",Client)
    monkeypatch.setattr(e,"_refresh_exit_quotes",AsyncMock(return_value={"resolved":{"TEST":{"execution_quote":q}}}))
    q.update(reference_price=7.25,limit_price=7)
    claim=AsyncMock(return_value=(KEY,0,None))
    monkeypatch.setattr(e,"_claim_monitored_exit",claim)
    monkeypatch.setattr(e.execution_safety,"mark_execution_intent",AsyncMock())
    result=await e.process_protective_exits()
    assert not result["ok"] and t["emergency_exit_order_id"]==UUID
    assert t["emergency_exit_status"]=="OUTCOME_UNKNOWN"
    original=copy.deepcopy(t["emergency_exit_replay_payload"])
    assert original is not None, (result, b.submit_equity_order.await_args)
    t["emergency_exit_dispatch_at"]=(datetime.now(timezone.utc)-timedelta(seconds=15)).isoformat()
    again=await e.process_protective_exits()
    assert not again["ok"]
    b.place_order.assert_awaited_once_with(original,account_id=ACCOUNT)
    assert b.submit_equity_order.await_count==1 and claim.await_count==1
    await e.process_protective_exits()
    assert b.place_order.await_count==1 and claim.await_count==1


@pytest.mark.asyncio
@pytest.mark.parametrize("missing_or_wrong", ["missing", "wrong_scope", "wrong_symbol", "wrong_side", "not_claimed"])
async def test_pre_dispatch_intent_cas_blocks_missing_wrong_or_stale_intent(monkeypatch, missing_or_wrong):
    b,t,db,q=fixture(monkeypatch)
    t["emergency_exit_order_id"]=None
    db.execution_intents.row["status"]="claimed"
    if missing_or_wrong=="missing": db.execution_intents.row=None
    elif missing_or_wrong=="wrong_scope": db.execution_intents.row["scope"]="public_equity"
    elif missing_or_wrong=="wrong_symbol": db.execution_intents.row["symbol"]="OTHER"
    elif missing_or_wrong=="wrong_side": db.execution_intents.row["side"]="buy"
    else: db.execution_intents.row["status"]="exit_reconciled"
    with pytest.raises(RuntimeError, match="not durably acknowledged"):
        await e._persist_exit_dispatch(db, copy.deepcopy(t), KEY, t["emergency_exit_replay_payload"], ACCOUNT)
    # Receipt remains present and unknown for operator reconciliation.
    assert t["emergency_exit_order_id"]==UUID
    b.place_order.assert_not_awaited()


@pytest.mark.asyncio
async def test_dispatch_checks_intent_and_locks_expiry(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t["emergency_exit_order_id"]=None
    db.execution_intents.row.update(status="claimed",expires_at="2026-12-22T00:00:00+00:00")
    await e._persist_exit_dispatch(db, copy.deepcopy(t), KEY, t["emergency_exit_replay_payload"], ACCOUNT)
    assert db.execution_intents.row["status"]=="exit_outcome_unknown"
    assert "expires_at" not in db.execution_intents.row
    assert db.execution_intents.row["details"]["expected_order_id"]==UUID


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["missing", "wrong_order", "terminal"])
async def test_replay_requires_matching_unresolved_intent(monkeypatch,case):
    b,t,db,q=fixture(monkeypatch)
    if case=="missing": db.execution_intents.row=None
    elif case=="wrong_order": db.execution_intents.row["details"]["expected_order_id"]="other"
    else: db.execution_intents.row["status"]="exit_reconciled"
    assert await e._recover_unknown_exit(b,db,copy.deepcopy(t),q)=="public_exit_recovery_still_unknown"
    b.place_order.assert_not_awaited()
    assert t["emergency_exit_order_id"]==UUID and t["emergency_exit_recovery_key"]==KEY


@pytest.mark.asyncio
async def test_receipt_not_released_when_intent_missing_then_idempotent_recovery(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t["emergency_exit_reconcile_pending"]={"key":KEY,"order_id":UUID,"status":"CANCELLED"}
    original=copy.deepcopy(db.execution_intents.row)
    db.execution_intents.row=None
    with pytest.raises(RuntimeError, match="not durably acknowledged"):
        await e._finish_emergency_reconciliation(db,copy.deepcopy(t))
    assert t["emergency_exit_reconcile_pending"] is not None
    db.execution_intents.row=original
    # Simulate process interruption after exact intent transition but before
    # clearing the trade receipt.
    update=db.tf_trades.update_one
    db.tf_trades.update_one=AsyncMock(side_effect=RuntimeError("simulated crash"))
    with pytest.raises(RuntimeError, match="simulated crash"):
        await e._finish_emergency_reconciliation(db,copy.deepcopy(t))
    assert db.execution_intents.row["status"]=="exit_reconciled"
    db.tf_trades.update_one=update
    await e._finish_emergency_reconciliation(db,copy.deepcopy(t))
    assert t["emergency_exit_recovery_key"] is None

@pytest.mark.asyncio
async def test_monitor_cannot_dispatch_or_clear_receipt_on_missing_intent(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t.update(emergency_exit_order_id=None,emergency_exit_recovery_key=None,
             emergency_exit_replay_payload=None,emergency_exit_status=None,emergency_exit_recovery=False,
             current_stop=8,pm_active_stop=8,fill_status="FILLED")
    db.execution_intents.row=None
    class Cursor:
        async def to_list(self,_limit):return [copy.deepcopy(t)]
    class MonitorTrades(Trades):
        def find(self,*args):return Cursor()
    db.tf_trades=MonitorTrades(t)
    class Client:
        _order_id=staticmethod(e._public_order_uuid)
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return b
        async def __aexit__(self,*args):pass
    async def submit(**kwargs):
        payload=b._equity_order_payload(symbol=kwargs["symbol"],side=kwargs["side"],
            quantity=kwargs["quantity"],limit_price=kwargs["limit_price"],
            session=kwargs["session"],order_id=kwargs["client_order_id"])
        try:
            await kwargs["before_place"](payload,ACCOUNT)
        except Exception as exc:
            exc.order_phase="preflight"
            raise
        return {"order":await b.place_order(payload,account_id=ACCOUNT)}
    b.submit_equity_order=AsyncMock(side_effect=submit)
    monkeypatch.setattr(e,"get_db",lambda:db)
    monkeypatch.setattr(e,"enabled",lambda:True)
    monkeypatch.setattr(e.public_api,"PublicAPIClient",Client)
    monkeypatch.setattr(e,"_refresh_exit_quotes",AsyncMock(return_value={"resolved":{"TEST":{"execution_quote":q}}}))
    q.update(reference_price=7.25,limit_price=7)
    claim=AsyncMock(return_value=(KEY,0,None))
    monkeypatch.setattr(e,"_claim_monitored_exit",claim)
    result=await e.process_protective_exits()
    assert not result["ok"] and not result["submitted"]
    assert result["errors"][0]["reason"]=="public_exit_dispatch_durability_unverified"
    assert t["emergency_exit_order_id"]==UUID and t["emergency_exit_status"]=="OUTCOME_UNKNOWN"
    assert t["emergency_exit_replay_payload"] is not None
    t["emergency_exit_dispatch_at"]=(datetime.now(timezone.utc)-timedelta(seconds=15)).isoformat()
    again=await e.process_protective_exits()
    assert not again["ok"] and not again["submitted"]
    b.place_order.assert_not_awaited()
    assert claim.await_count==1

@pytest.mark.asyncio
async def test_terminal_cancellation_budget_cannot_reset_when_previous_order_id_changes(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t.update(emergency_exit_order_id=None,emergency_exit_recovery_key=None,
             emergency_exit_replay_payload=None,emergency_exit_status=None)
    root=e._exit_retry_root(t,"TEST")
    seen={}
    async def claim(*,client_order_id,**kwargs):
        if client_order_id in seen: return {"ok":False,"existing":seen[client_order_id]}
        seen[client_order_id]={"status":"claimed"}
        return {"ok":True}
    monkeypatch.setattr(e.execution_safety,"claim_execution_intent",claim)
    async def next_attempt():
        key,attempt,blocked=await e._claim_monitored_exit(t,"TEST",{"stop":7})
        return (None if blocked else key,attempt)
    ids=[]
    for i in range(4):
        key,attempt=await next_attempt()
        assert key and attempt==i and key not in ids
        ids.append(key)
        t.update(emergency_exit_retry_root=root,emergency_exit_retry_attempt=i,
                 emergency_exit_previous_order_id=e._public_order_uuid(key))
        receipt=e._exit_terminal_receipt(t,{"qty_remaining":3},key,e._public_order_uuid(key),"CANCELLED")
        t.update(emergency_exit_recovery_key=key, emergency_exit_order_id=None,
                 emergency_exit_reconcile_pending=receipt)
        db.execution_intents.row={"_id":f"intent:{key}", "client_order_id":key,
            "scope":"public_equity_exit","symbol":"TEST","side":"sell","status":"exit_outcome_unknown",
            "details":{"expected_order_id":receipt["order_id"]}}
        await e._finish_emergency_reconciliation(db,copy.deepcopy(t))
        assert t["emergency_exit_retry_root"]==root and t["emergency_exit_recovery_key"] is None
        seen[key]=copy.deepcopy(db.execution_intents.row)
        assert seen[key]["status"]=="exit_reconciled"
        if i < 3:
            assert receipt["retry_root"]==root and receipt["retry_attempt"]==i
            assert seen[key]["details"]["retry_at"]==receipt["retry_at"]
            assert (await next_attempt())[0] is None
            seen[key]["details"]["retry_at"]=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat()
        else:
            assert "retry_at" not in receipt and "retry_at" not in seen[key]["details"]
    assert (await next_attempt())[0] is None
    assert len(seen)==4  # No fifth UUID, even though previous order ID changed four times.


@pytest.mark.asyncio
@pytest.mark.parametrize("status,body", [(429,"rate limit"),(401,"expired token"),(400,"upstream response 429"),(400,"upstream response 500"),(500,"server error")])
async def test_one_actual_placement_post_even_for_rate_limit_auth_or_wrapped_errors(monkeypatch,status,body):
    cfg=a.PublicAPIConfig(enabled=True,api_base="https://mock.invalid",secret="fake",
        access_token="fake",account_id=ACCOUNT,research_only=False,live_equity_enabled=True,
        max_account_usd=100,max_order_usd=10,timeout_seconds=2)
    seen=[]
    async def transport(request):
        seen.append(request)
        return httpx.Response(status,text=body)
    monkeypatch.setattr(a,"_wait_for_request_slot",AsyncMock())
    monkeypatch.setattr(a,"_apply_rate_limit_backoff",AsyncMock())
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as http:
        async with a.PublicAPIClient(cfg,http,use_sdk=False) as c:
            with pytest.raises(a.PublicAPIError):
                await c._request("POST",f"/userapigateway/trading/{ACCOUNT}/order",payload={"orderId":UUID},mutation=True,dispatch_check=lambda:None)
    assert len(seen)==1 and seen[0].method=="POST"


@pytest.mark.asyncio
@pytest.mark.parametrize("scenario",["stale","rollover","deadline"])
async def test_actual_transport_checks_session_quote_and_replay_deadline_after_slot_wait(monkeypatch,scenario):
    from services import public_sessions, safety
    cfg=a.PublicAPIConfig(enabled=True,api_base="https://mock.invalid",secret="fake",
        access_token="fake",account_id=ACCOUNT,research_only=False,live_equity_enabled=True,
        max_account_usd=100,max_order_usd=10,timeout_seconds=2)
    seen=[]
    current={"session":"CORE","fresh":True}
    monkeypatch.setattr(public_sessions,"session_now",lambda *args:current["session"])
    monkeypatch.setattr(safety,"quote_is_fresh",lambda *args:(current["fresh"],0))
    async def slot():
        if scenario=="stale": current["fresh"]=False
        elif scenario=="rollover": current["session"]="EXTENDED"
    monkeypatch.setattr(a,"_wait_for_request_slot",slot)
    payload=a.PublicAPIClient._equity_order_payload(symbol="TEST",side="SELL",quantity=3,limit_price=7,session="CORE",order_id=KEY)
    q=datetime.now(timezone.utc).isoformat()
    future=datetime.now(timezone.utc)+timedelta(seconds=30)
    deadline=datetime.now(timezone.utc)-timedelta(seconds=1) if scenario=="deadline" else future
    async def transport(request):
        seen.append(request)
        return httpx.Response(200,json={"orderId":UUID})
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as http:
        async with a.PublicAPIClient(cfg,http,use_sdk=False) as c:
            with pytest.raises(a.PublicTradingBlocked):
                # The actual _validated_placement final dispatch gate runs in _request.
                def check():
                    a._check_dispatch(payload,q)
                    if datetime.now(timezone.utc)>=deadline:
                        raise a.PublicRefreshRequired("deadline")
                await c._request("POST",f"/userapigateway/trading/{ACCOUNT}/order",payload=payload,mutation=True,dispatch_check=check)
    assert not seen

@pytest.mark.asyncio
@pytest.mark.parametrize("scenario", ["stale", "rollover"])
async def test_validated_placement_stops_after_preflight_when_queue_changes(monkeypatch,scenario):
    from services import public_sessions,safety
    import json
    cfg=a.PublicAPIConfig(enabled=True,api_base="https://mock.invalid",secret="fake",
        access_token="fake",account_id=ACCOUNT,research_only=False,live_equity_enabled=True,
        max_account_usd=100,max_order_usd=10,timeout_seconds=2)
    seen=[]
    current={"session":"CORE","fresh":True}
    monkeypatch.setattr(public_sessions,"session_now",lambda *args:current["session"])
    monkeypatch.setattr(safety,"quote_is_fresh",lambda *args:(current["fresh"],0))
    async def slot():
        if seen and "preflight" in seen[-1]:
            if scenario=="stale":current["fresh"]=False
            else:current["session"]="EXTENDED"
    monkeypatch.setattr(a,"_wait_for_request_slot",slot)
    async def transport(request):
        seen.append(request.url.path)
        if request.url.path.endswith("/account"):
            return httpx.Response(200,json={"accounts":[{"accountId":ACCOUNT,"tradePermissions":"BUY_AND_SELL"}]})
        if "/instrument/" in request.url.path or "/instruments/" in request.url.path:
            return httpx.Response(200,json={"instrument":{"symbol":"TEST","type":"EQUITY"},"trading":"BUY_AND_SELL"})
        if "preflight" in request.url.path:
            return httpx.Response(200,json={"instrument":{"symbol":"TEST","type":"EQUITY"},"orderValue":21})
        raise AssertionError("Placement POST escaped queue gate")
    payload=a.PublicAPIClient._equity_order_payload(symbol="TEST",side="SELL",quantity=3,limit_price=7,session="CORE",order_id=KEY)
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as http:
        async with a.PublicAPIClient(cfg,http,use_sdk=False) as c:
            with pytest.raises(a.PublicRefreshRequired):
                await c._validated_placement(payload,ACCOUNT,datetime.now(timezone.utc).isoformat())
    assert len(seen)==3 and "preflight" in seen[-1]

@pytest.mark.asyncio
async def test_concurrent_monitor_retry_and_dormant_helper_have_one_real_receipt(monkeypatch):
    import asyncio
    b,t,db,q=fixture(monkeypatch)
    next_key=e.execution_safety.stable_client_order_id(KEY,"retry",1,prefix="public")
    next_order=e._public_order_uuid(next_key)
    t.update(emergency_exit_order_id=None,emergency_exit_recovery_key=None,
        emergency_exit_replay_payload=None,emergency_exit_status="CANCELLED",
        emergency_exit_retry_root=KEY,emergency_exit_retry_attempt=0,
        emergency_exit_previous_order_id=UUID, emergency_exit_reconcile_pending=None,
        emergency_exit_recovery=False,current_stop=8,pm_active_stop=8,fill_status="FILLED")
    db.execution_intents.row={"_id":f"intent:{next_key}","client_order_id":next_key,
        "scope":"public_equity_exit","symbol":"TEST","side":"sell","status":"claimed"}
    class Cursor:
        async def to_list(self,_limit):return [copy.deepcopy(t)]
    class MonitorTrades(Trades):
        def find(self,*args):return Cursor()
        async def find_one(self,*args):return copy.deepcopy(t)
    db.tf_trades=MonitorTrades(t)
    class Client:
        _order_id=staticmethod(e._public_order_uuid)
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return b
        async def __aexit__(self,*args):pass
    placed=[]
    async def submit(**kwargs):
        payload=b._equity_order_payload(symbol=kwargs["symbol"],side=kwargs["side"],
            quantity=kwargs["quantity"],limit_price=kwargs["limit_price"],
            session=kwargs["session"],order_id=kwargs["client_order_id"])
        await asyncio.sleep(0)
        await kwargs["before_place"](payload,ACCOUNT)
        assert t["emergency_exit_order_id"]==next_order
        assert db.execution_intents.row["status"]=="exit_outcome_unknown"
        placed.append(copy.deepcopy(payload))
        return {"order":{"orderId":next_order}}
    b.submit_equity_order=AsyncMock(side_effect=submit)
    monkeypatch.setattr(e,"get_db",lambda:db)
    monkeypatch.setattr(e,"enabled",lambda:True)
    monkeypatch.setattr(e.public_api,"PublicAPIClient",Client)
    q.update(reference_price=7.25,limit_price=7)
    monkeypatch.setattr(e,"_refresh_exit_quotes",AsyncMock(return_value={"resolved":{"TEST":{"execution_quote":q}}}))
    claim=AsyncMock(return_value=(next_key,1,None))
    monkeypatch.setattr(e,"_claim_monitored_exit",claim)
    automatic,manual=await asyncio.gather(e.process_protective_exits(),e.submit_exit_to_cash("TEST"))
    assert len(automatic["submitted"])==1,automatic
    assert not manual["submitted"] and "helper_disabled" in manual["reason"]
    assert len(placed)==1 and placed[0]["orderId"]==next_order
    assert claim.await_count==1 and b.submit_equity_order.await_count==1
    assert t["emergency_exit_order_id"]==next_order and t["emergency_exit_recovery_key"]==next_key
    assert t["emergency_exit_retry_root"]==KEY and t["emergency_exit_retry_attempt"]==1
    assert t["emergency_exit_replay_payload"]==placed[0]
    assert db.execution_intents.row["details"]["expected_order_id"]==next_order

@pytest.mark.asyncio
async def test_duplicate_local_owners_of_one_public_holding_block_monitor_dispatch(monkeypatch):
    b,t,db,q=fixture(monkeypatch)
    t.update(emergency_exit_order_id=None,emergency_exit_recovery_key=None,
             emergency_exit_recovery=False, current_stop=8,pm_active_stop=8,fill_status="FILLED")
    class Cursor:
        async def to_list(self,_limit):
            return [copy.deepcopy(t), {**copy.deepcopy(t),"client_order_id":"second-entry"}]
    class MonitorTrades(Trades):
        def find(self,*args):return Cursor()
    db.tf_trades=MonitorTrades(t)
    class Client:
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return b
        async def __aexit__(self,*args):pass
    b.submit_equity_order=AsyncMock()
    monkeypatch.setattr(e,"get_db",lambda:db)
    monkeypatch.setattr(e,"enabled",lambda:True)
    monkeypatch.setattr(e.public_api,"PublicAPIClient",Client)
    q.update(reference_price=7.25,limit_price=7)
    monkeypatch.setattr(e,"_refresh_exit_quotes",AsyncMock(return_value={"resolved":{"TEST":{"execution_quote":q}}}))
    result=await e.process_protective_exits()
    assert not result["ok"] and result["checked"]==2 and not result["submitted"]
    assert all(x["reason"]=="public_exit_position_ownership_ambiguous" for x in result["errors"])
    b.submit_equity_order.assert_not_awaited()
    b.place_order.assert_not_awaited()
