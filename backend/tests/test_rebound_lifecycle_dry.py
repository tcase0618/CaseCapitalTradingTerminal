"""Offline HTTP-transport lifecycle rehearsal. No real broker or DB permitted."""
import hashlib
import json
import os
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from services import advisory_locks, db as db_module, discovery_evidence, execution_safety
from services import lottery, pm_ratchet, pm_rules, portfolio_manager as pm, postgres_store, safety
from services import public_api, public_execution as execution, rebound_entry_policy as policy
from services import rebound_live_pilot as pilot, strategy_screeners, trade_floor, trading_halts

STRATEGIES = {"lottery_day2_continuation": ("SIMD2", "DAY2_CONTINUATION"),
              "lottery_serial_runner": ("SIMSR", "SERIAL_RUNNER"),
              "lottery_supernova": ("SIMSN", "SUPERNOVA"),
              "lottery_signal_confluence": ("SIMCF", "SIGNAL_CONFLUENCE")}
RESULTS = []


class Cursor:
    def __init__(self, rows): self.rows = deepcopy(rows)
    def sort(self, field, direction=-1):
        self.rows.sort(key=lambda r: str(r.get(field) or ""), reverse=direction < 0)
        return self
    async def to_list(self, limit): return deepcopy(self.rows[:limit] if limit else self.rows)


class Collection:
    def __init__(self): self.rows = []
    def find(self, query=None, projection=None):
        return Cursor([postgres_store._project(deepcopy(r), projection) for r in self.rows if postgres_store._matches(r, query)])
    async def find_one(self, query=None, projection=None, sort=None):
        cursor = self.find(query, projection)
        for field, direction in reversed(sort or []): cursor.sort(field, direction)
        return (await cursor.to_list(1) or [None])[0]
    async def insert_one(self, doc):
        if doc.get("_id") is not None and any(r.get("_id") == doc["_id"] for r in self.rows):
            return SimpleNamespace(duplicate=True)
        self.rows.append(deepcopy(doc))
        return SimpleNamespace(duplicate=False, inserted_id=doc.get("_id"))
    async def update_one(self, query, update, upsert=False):
        row = next((r for r in self.rows if postgres_store._matches(r, query)), None)
        inserted = row is None
        if inserted:
            if not upsert: return SimpleNamespace(upserted_id=None, modified_count=0)
            row = {k: v for k, v in query.items() if not k.startswith("$") and not isinstance(v, dict)}
            self.rows.append(row)
        for key, value in update.get("$set", {}).items(): postgres_store._path_set(row, key, deepcopy(value))
        if inserted:
            for key, value in update.get("$setOnInsert", {}).items(): postgres_store._path_set(row, key, deepcopy(value))
        for key, value in update.get("$max", {}).items():
            old = postgres_store._path_get(row, key)
            postgres_store._path_set(row, key, max(old, value) if old is not None else value)
        for key, value in update.get("$inc", {}).items():
            postgres_store._path_set(row, key, (postgres_store._path_get(row, key) or 0) + value)
        return SimpleNamespace(upserted_id=row.get("_id", "new") if inserted else None, modified_count=1)
    async def update_many(self, query, update):
        ids = [deepcopy(r) for r in self.rows if postgres_store._matches(r, query)]
        for row in ids: await self.update_one(row, update)
        return SimpleNamespace(modified_count=len(ids))
    async def count_documents(self, query): return len((await self.find(query).to_list(None)))


class Database:
    def __init__(self): self.collections = {}
    def __getattr__(self, name): return self.collections.setdefault(name, Collection())


class Broker:
    def __init__(self, symbol, price=2.0, equity=1000, account_book=None):
        self.symbol, self.bid, self.ask, self.cash = symbol, price, price, equity
        self.orders, self.positions, self.wire = {}, {}, []
        self.history = [{"id": "deposit", "type": "MONEY_MOVEMENT", "subType": "DEPOSIT",
                         "netAmount": str(equity), "timestamp": (datetime.now(timezone.utc)-timedelta(days=1)).isoformat()}]
        self.stale_quotes_remaining = 0
        self.quote_calls = 0
        self.stale_on_quote_calls = set()
        if account_book:
            self.cash = account_book["cash_buying_power"]
            self.history[0]["netAmount"] = str(self.cash + sum(p["cost_basis"] for p in account_book["positions"]))
            for p in account_book["positions"]:
                ticker, qty, cost = p["ticker"], p["quantity"], p["cost_basis"]
                self.positions[ticker] = {"qty": qty, "entry": cost/qty, "cost": cost, "mark": p["market_value"]/qty}
                self.history.append({"id": "fixture-legacy-"+ticker, "type": "TRADE", "securityType": "EQUITY",
                    "symbol": ticker, "side": "BUY", "quantity": str(qty), "netAmount": str(-cost),
                    "principalAmount": str(-cost), "fees": "0", "timestamp": (datetime.now(timezone.utc)-timedelta(hours=1)).isoformat()})
    def portfolio(self):
        positions = [{"instrument": {"symbol": s}, "quantity": p["qty"], "costBasis": {"unitCost": p["entry"], "totalCost": p["cost"]},
                      "currentValue": round(p["qty"]*(p.get("mark") if s != self.symbol else self.bid), 2),
                      "price": p.get("mark") if s != self.symbol else self.bid} for s, p in self.positions.items() if p["qty"] > 1e-8]
        return {"positions": positions, "orders": list(self.orders.values()),
                "totalAccountValue": self.cash + sum(p["currentValue"] for p in positions),
                "buyingPower": {"cashOnlyBuyingPower": self.cash}}
    def handle(self, request):
        assert request.url.host == "public.invalid", "Only in-memory broker transport is allowed"
        path = request.url.path
        body = json.loads(request.content) if request.content else {}
        self.wire.append({"method": request.method, "path": path, "body": body})
        if path.endswith("/quotes"):
            self.quote_calls += 1
            age = timedelta(days=2) if self.stale_quotes_remaining or self.quote_calls in self.stale_on_quote_calls else timedelta(0)
            self.stale_quotes_remaining = max(0, self.stale_quotes_remaining-1)
            return httpx.Response(200, json={"quotes": [{"symbol": self.symbol, "bid": self.bid, "ask": self.ask,
                "bidTimestamp": (datetime.now(timezone.utc)-age).isoformat(), "askTimestamp": (datetime.now(timezone.utc)-age).isoformat()}]})
        if path.endswith("/portfolio/v2"): return httpx.Response(200, json=self.portfolio())
        if path.endswith("/account"): return httpx.Response(200, json={"accounts": [{"accountId": "offline-account", "tradePermissions": "FULL"}]})
        if path.endswith("/history"): return httpx.Response(200, json={"transactions": self.history})
        if path.endswith("/order/search"): return httpx.Response(200, json={"orders": list(self.orders.values())})
        if path.endswith("/preflight/single-leg"):
            if body.get("stopPrice") and not getattr(self, "allow_stops", False):
                return httpx.Response(400, json={"message": "not allowed on lit exchanges", "code": 145})
            amount = float(body.get("amount") or float(body.get("quantity", 0))*float(body.get("limitPrice", 0)))
            return httpx.Response(200, json={"orderValue": amount, "estimatedCost": amount+.01,
                                             "buyingPowerRequirement": amount+.01, "estimatedFees": .01})
        if path.endswith("/order") and request.method == "POST":
            assert body["useMargin"] is False
            if body["orderType"] == "STOP_LIMIT":
                assert getattr(self, "allow_stops", False)
                assert body["equityMarketSession"] == "CORE"
                assert body["expiration"]["timeInForce"] == "GTD"
            else:
                assert body["orderType"] == "LIMIT" and body["expiration"]["timeInForce"] == "DAY"
            self.orders[body["orderId"]] = {**body, "status": "NEW", "side": body["orderSide"],
                                            "createdAt": datetime.now(timezone.utc).isoformat()}
            return httpx.Response(200, json={"orderId": body["orderId"]})
        if "/order/v2/" in path: return httpx.Response(200, json=self.orders[path.rsplit("/", 1)[-1]])
        raise AssertionError(f"Unimplemented offline broker route: {request.method} {path}")
    def fill(self, order_id):
        order = self.orders[order_id]
        price = float(order["limitPrice"])
        quantity = float(order.get("quantity") or float(order["amount"])/price)
        at = datetime.now(timezone.utc).isoformat()
        order.update(status="FILLED", filledQuantity=quantity, averagePrice=price, updatedAt=at,
                     trades=[{"quantity": str(quantity), "price": str(price), "timestamp": at}])
        buy = order["orderSide"] == "BUY"
        net = -(quantity*price+.01) if buy else quantity*price-.01
        self.cash += net
        if buy: self.positions[self.symbol] = {"qty": quantity, "entry": price, "cost": -net}
        else: self.positions[self.symbol]["qty"] -= quantity
        self.history.append({"id": "fill-"+order_id, "type": "TRADE", "securityType": "EQUITY", "symbol": self.symbol,
                             "side": order["orderSide"], "quantity": str(quantity), "netAmount": str(net),
                             "principalAmount": str((-1 if buy else 1)*quantity*price), "fees": ".01", "timestamp": at})


@pytest.fixture(scope="module", autouse=True)
def save_report():
    yield
    if os.environ.get("REBOUND_DRY_REPORT"):
        Path(os.environ["REBOUND_DRY_REPORT"]).write_text(json.dumps(RESULTS, indent=2), encoding="utf-8")


async def setup(monkeypatch, sid, session, equity=None, price=2.0, account_book=None, regime=None):
    if account_book is None and os.environ.get("REBOUND_DRY_ACTUAL_BOOK"):
        account_book = json.loads(Path(os.environ["REBOUND_DRY_ACTUAL_BOOK"]).read_text())["portfolio"]
    equity = account_book["equity"] if account_book else (1000 if equity is None else equity)
    if account_book and not os.environ.get("EQUITY_SIZING_POLICY"):
        monkeypatch.setenv("EQUITY_SIZING_POLICY", "FIXED_6_CASH_ONLY")
    symbol, lane = STRATEGIES[sid]
    broker, db = Broker(symbol, price, equity, account_book), Database()
    now = datetime.now(timezone.utc)
    config = {"pilot_id": pilot.PILOT_ID, "enabled": True, "buying_policy_enabled": True,
              "buying_policy_version": policy.VERSION, "day2_rebounds_enabled": True,
              "starts_at": (now-timedelta(hours=1)).isoformat(), "ends_at": (now+timedelta(hours=1)).isoformat()}
    await db.bot_state.insert_one({"_id": "rebound_live_pilot", **config})
    await db.bot_state.insert_one({"_id": "strategy_cohort_first_seen_seed", "complete": True})
    await db.bot_state.insert_one({"_id": "state", "trading_enabled": True})
    await db.bot_state.insert_one({"_id": "public_reconciliation", "last_success_at": now.isoformat()})
    key = hashlib.sha256(f"{sid}|{symbol}".encode()).hexdigest()[:32]
    await db.strategy_first_seen.insert_one({"_id": key, "first_cycle_id": "dry-cycle"})
    for module in (db_module, pm, execution, policy, pilot, pm_ratchet, execution_safety, lottery, safety, pm_rules):
        monkeypatch.setattr(module, "get_db", lambda: db)
    monkeypatch.setattr(trade_floor, "regime_status", AsyncMock(return_value=regime or {"status": "green", "halt_new_entries": False}))
    monkeypatch.setattr(trading_halts, "fetch_halts", AsyncMock(return_value={"ok": True, "halts": []}))
    monkeypatch.setattr(execution, "_public_session_now", lambda *args, **kwargs: session)
    monkeypatch.setattr(advisory_locks, "try_acquire", AsyncMock(return_value=SimpleNamespace(release=AsyncMock())))
    monkeypatch.setenv("LOTTERY_DAY2_LIVE_AUTOMATION_ENABLED", "false")
    monkeypatch.setenv("PUBLIC_ALLOW_MONITORED_EXIT_ONLY", "true")
    cfg = public_api.PublicAPIConfig(True, "https://public.invalid", "", "OFFLINE-ONLY", "offline-account", False, True, 1000, 6, 10, False)
    monkeypatch.setattr(public_api, "config", lambda: cfg)
    monkeypatch.setattr(public_api, "_wait_for_request_slot", AsyncMock())
    http = httpx.AsyncClient(transport=httpx.MockTransport(broker.handle))
    async def enter(client):
        client._http, client._owned, client._sdk = http, False, None
        return client
    async def leave(client, *args): return None
    monkeypatch.setattr(public_api.PublicAPIClient, "__aenter__", enter)
    monkeypatch.setattr(public_api.PublicAPIClient, "__aexit__", leave)
    sessions = discovery_evidence.sessions_for(now.date().isoformat())
    completed = [s for s in sessions if s["close"] < now][-21:]
    close = price/1.06
    bars = [{"timestamp": s["day"], "open": close*1.2 if i < 20 else close,
             "high": close*1.3, "low": close*.95, "close": close*1.2 if i < 20 else close}
            for i, s in enumerate(completed)]
    evidence = discovery_evidence.daily_evidence({"bars": bars}, now, sessions)
    assert evidence["status"] == "VERIFIED" and evidence["prior5_return_pct"] <= -10
    source = strategy_screeners._base_row(row={"ticker": symbol, "price": price, "stop_loss": price*.9,
        "target_blended": price*1.5, "signals": ["RVOL"], "risk": {"score": 35}, "discovery_evidence": evidence},
        screener_id=sid, family="LOTTERY", lane=lane, score=10)
    baseline = pm.evaluate_rows(pm._merge_strategy_rows([], [source]), equity=equity, regime={"status": "green"})[0]
    assert baseline["action"] in {"WATCH", "REJECT"}
    plan = await pm.latest_portfolio_plan(scan={"results": [], "cycle_id": "dry-cycle", "finished_at": now.isoformat()}, strategy_payload={"rows": [source]})
    await pilot.prepare([source], plan["recommendations"], cycle_id="dry-cycle", now=now)
    return broker, db, http, plan


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
@pytest.mark.parametrize("session", ["CORE", "TWENTY_FOUR_HOURS"])
@pytest.mark.parametrize("peak_gain,floor_gain", [(6, 5), (11, 10), (21, 20), (41, 35), (101, 95), (201, 195), (0, -10)])
async def test_complete_rebound_lifecycle(monkeypatch, sid, session, peak_gain, floor_gain):
    book = None
    if os.environ.get("REBOUND_DRY_ACTUAL_BOOK"):
        book = json.loads(Path(os.environ["REBOUND_DRY_ACTUAL_BOOK"]).read_text())["portfolio"]
        monkeypatch.setenv("EQUITY_SIZING_POLICY", "FIXED_6_CASH_ONLY")
    broker, db, http, plan = await setup(monkeypatch, sid, session, account_book=book)
    try:
        row = plan["recommendations"][0]
        assert row["action"] == "STARTER" and row["allocation_usd"] == 6
        result = await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
        assert len(result["executed"]) == 1, result
        trade = db.tf_trades.rows[0]
        buy = deepcopy(broker.orders[trade["public_order_id"]])
        assert trade["fill_status"] == "PENDING" and trade["qty_remaining"] == 0
        broker.fill(trade["public_order_id"])
        filled = await execution.reconcile()
        assert filled["ok"], filled
        assert trade["fill_status"] == "FILLED" and trade["qty_remaining"] == 2
        assert trade["filled_avg_price"] == 2
        # Production account routing refuses conditional stops; exercise that
        # explicit monitored-exit fallback rather than inventing a resting stop.
        assert "not allowed on lit exchanges" in trade["protective_order_error"]
        broker.bid, broker.ask = round(2*(1+peak_gain/100), 4), round(2*(1+peak_gain/100)+.01, 4)
        ratchet = await pm_ratchet.process_open_ratchets(broker_base="public")
        floor = round(2*(1+floor_gain/100), 6)
        assert trade["current_stop"] == pytest.approx(floor)
        assert trade["pm_active_target"] is None
        # Rising through a milestone must not trim or take profit.
        if peak_gain:
            assert not (await execution.process_protective_exits())["submitted"]
        broker.bid, broker.ask = floor, floor+.01
        sold = await execution.process_protective_exits()
        assert len(sold["submitted"]) == 1, sold
        assert trade["status"] == "OPEN"  # submission is not a confirmed exit
        assert not (await execution.process_protective_exits())["submitted"]
        exit_id = trade["emergency_exit_order_id"]
        sell = deepcopy(broker.orders[exit_id])
        assert sell["orderSide"] == "SELL" and float(sell["quantity"]) == 2
        broker.fill(exit_id)
        closed = await execution.reconcile()
        assert closed["ok"], closed
        assert trade["status"] == "CLOSED" and trade["qty_remaining"] == 0
        assert trade["accounting_verified"] is True
        actual = pilot.verified_outcome(trade)
        expected = round(2*floor-.01-4.01, 4)
        assert actual["realized_pnl"] == pytest.approx(expected)
        assert not actual["learning_eligible"]
        RESULTS.append({"strategy": sid, "session": session, "symbol": broker.symbol, "synthetic": True,
            "account_inputs": {"equity": book["equity"], "cash": book["cash_buying_power"], "positions": book["position_count"]} if book else {"equity": 1000, "cash": 1000},
            "buy_payload": buy, "sell_payload": sell, "peak_gain_pct": peak_gain, "floor_gain_pct": floor_gain,
            "active_stop": floor, "reconcile_ok": True, "net_pnl_assumed_fills": actual["realized_pnl"],
            "fees_total": .02, "ratchet": ratchet["actions"], "wire_requests": len(broker.wire)})
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("session", ["CORE", "TWENTY_FOUR_HOURS"])
async def test_new_whole_share_fill_gets_one_core_broker_stop(monkeypatch, session):
    broker, db, http, plan = await setup(monkeypatch, "lottery_serial_runner", session)
    broker.allow_stops = True
    try:
        result = await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
        assert len(result["executed"]) == 1
        trade = db.tf_trades.rows[0]
        assert len(broker.orders) == 1  # No protective sell before entry fills.
        broker.fill(trade["public_order_id"])
        assert (await execution.reconcile())["ok"]
        stop = broker.orders[trade["protective_order_id"]]
        assert stop["orderType"] == "STOP_LIMIT"
        assert trade["protective_order_session"] == "CORE"
        assert trade["overnight_exit_policy"] == "TERMINAL_RATCHET_TRIGGER_24H_LIMIT"
        assert float(stop["quantity"]) == 2
        assert float(stop["stopPrice"]) == pytest.approx(trade["current_stop"])
        assert (await execution.reconcile())["ok"]
        assert len(broker.orders) == 2
        assert trade["protective_order_verified_at"]
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
@pytest.mark.parametrize("session", ["CORE", "TWENTY_FOUR_HOURS"])
async def test_rebound_order_stage_recovers_initial_stale_quote_without_using_it(monkeypatch, sid, session):
    monkeypatch.setenv("EQUITY_SIZING_POLICY", "FIXED_6_CASH_ONLY")
    monkeypatch.setenv("EXECUTION_FRESHNESS_RETRY_SECONDS", "0")
    book = json.loads(Path(os.environ["REBOUND_DRY_ACTUAL_BOOK"]).read_text())["portfolio"] if os.environ.get("REBOUND_DRY_ACTUAL_BOOK") else None
    broker, db, http, plan = await setup(monkeypatch, sid, session, account_book=book)
    try:
        broker.stale_quotes_remaining = 1
        result = await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
        assert result["quote_refresh"]["attempts"] == 2 and result["quote_refresh"]["fresh"] == 1
        assert len(result["executed"]) == 1 and len(broker.orders) == 1
        assert result["quote_refresh"]["rows"][0]["receipt_time_used_for_execution"] is False
        RESULTS.append({"strategy": sid, "session": session, "synthetic": True, "scenario": "stale_then_fresh_recovery",
                        "attempts": 2, "buy_orders": 1, "stale_price_used": False})
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
@pytest.mark.parametrize("session", ["CORE", "TWENTY_FOUR_HOURS"])
async def test_actual_balance_does_not_make_persistently_stale_provider_quotes_tradable(monkeypatch, sid, session):
    monkeypatch.setenv("EQUITY_SIZING_POLICY", "FIXED_6_CASH_ONLY")
    monkeypatch.setenv("EXECUTION_FRESHNESS_RETRY_SECONDS", "0")
    book = json.loads(Path(os.environ["REBOUND_DRY_ACTUAL_BOOK"]).read_text())["portfolio"] if os.environ.get("REBOUND_DRY_ACTUAL_BOOK") else None
    broker, db, http, plan = await setup(monkeypatch, sid, session, account_book=book)
    try:
        broker.stale_quotes_remaining = 100
        result = await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
        assert not result["executed"] and not broker.orders
        assert result["quote_refresh"]["attempts"] == 2
        diagnostic = result["rejected"][0]["quote_diagnostic"]
        assert diagnostic["provider_data_state"] == "PROVIDER_STALE_BID_ASK"
        assert diagnostic["receipt_time_used_for_execution"] is False
        RESULTS.append({"strategy": sid, "session": session, "synthetic": True, "scenario": "provider_stays_stale",
                        "buy_orders": 0, "attempts": 2, "diagnostic": diagnostic})
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
@pytest.mark.parametrize("session", ["CORE", "TWENTY_FOUR_HOURS"])
@pytest.mark.parametrize("recovers", [True, False])
async def test_final_quote_recovers_only_with_actual_fresh_public_sides(monkeypatch, sid, session, recovers):
    monkeypatch.setenv("EQUITY_SIZING_POLICY", "FIXED_6_CASH_ONLY")
    monkeypatch.setenv("EXECUTION_FRESHNESS_RETRY_SECONDS", "0")
    broker, db, http, plan = await setup(monkeypatch, sid, session)
    try:
        broker.stale_on_quote_calls = {2} if recovers else {2, 3}
        result = await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
        assert len(result["executed"]) == int(recovers), result
        assert len(broker.orders) == int(recovers)
        assert broker.quote_calls == 3 + int(recovers)
        if not recovers:
            assert result["rejected"][0]["reason"] == "public_final_quote_stale_or_unverifiable"
        RESULTS.append({"strategy": sid, "session": session, "synthetic": True,
                        "scenario": "final_quote_retry_recovers" if recovers else "final_quote_retry_stays_stale",
                        "buy_orders": int(recovers), "quote_requests": broker.quote_calls})
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
@pytest.mark.parametrize("session", ["CORE", "TWENTY_FOUR_HOURS"])
async def test_actual_balance_does_not_bypass_last_recorded_downtrend_regime(monkeypatch, sid, session):
    monkeypatch.setenv("EQUITY_SIZING_POLICY", "FIXED_6_CASH_ONLY")
    book = json.loads(Path(os.environ["REBOUND_DRY_ACTUAL_BOOK"]).read_text())["portfolio"] if os.environ.get("REBOUND_DRY_ACTUAL_BOOK") else None
    broker, db, http, plan = await setup(monkeypatch, sid, session, account_book=book,
        regime={"status": "downtrend", "halt_new_entries": False})
    try:
        assert plan["recommendations"][0]["action"] in {"WATCH", "REJECT"}
        assert not (await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle"))["executed"]
        assert not broker.orders
        RESULTS.append({"strategy": sid, "session": session, "synthetic": True, "scenario": "last_observed_downtrend_low_score",
                        "buy_orders": 0, "reason": plan["recommendations"][0].get("rebound_entry_review")})
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
@pytest.mark.parametrize("session", ["CORE", "TWENTY_FOUR_HOURS"])
@pytest.mark.parametrize("fixed_enabled", [False, True])
async def test_real_account_size_percentage_vs_fixed_sizing(monkeypatch, sid, session, fixed_enabled):
    monkeypatch.setenv("EQUITY_SIZING_POLICY", "FIXED_6_CASH_ONLY" if fixed_enabled else "PROFILE_PERCENT")
    broker, db, http, plan = await setup(monkeypatch, sid, session, equity=64.03)
    try:
        row = plan["recommendations"][0]
        if fixed_enabled:
            assert row["action"] == "STARTER" and row["allocation_usd"] == 6
            result = await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
            assert len(result["executed"]) == 1
            assert plan["rules"]["max_position_pct"] is None
            assert plan["summary"]["equity_sizing"]["percentage_caps_enforced"] is False
            RESULTS.append({"strategy": sid, "session": session, "equity": 64.03, "synthetic": True,
                            "buy_orders": 1, "sizing_policy": "FIXED_6_CASH_ONLY"})
            return
        assert row["action"] in {"WATCH", "REJECT"}
        reasons = [r["reason"] for r in row["rebound_entry_review"]]
        assert "rebound_single_name_risk_or_position_cap" in reasons
        assert not (await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle"))["executed"]
        assert not broker.orders
        RESULTS.append({"strategy": sid, "session": session, "equity": 64.03, "synthetic": True,
                        "buy_orders": 0, "blocker": reasons})
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
async def test_overnight_cannot_buy_share_above_six_dollar_budget(monkeypatch, sid):
    broker, db, http, plan = await setup(monkeypatch, sid, "TWENTY_FOUR_HOURS", price=10)
    try:
        result = await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
        assert not result["executed"] and not broker.orders
        assert result["rejected"][0]["reason"] == "public_24h_requires_whole_share_within_allocation"
        RESULTS.append({"strategy": sid, "synthetic": True, "session": "TWENTY_FOUR_HOURS", "stock_price": 10,
                        "buy_orders": 0, "blocker": result["rejected"][0]["reason"]})
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
async def test_fractional_core_position_breach_waits_for_core_exit(monkeypatch, sid):
    broker, db, http, plan = await setup(monkeypatch, sid, "CORE", price=10)
    try:
        await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
        trade = db.tf_trades.rows[0]
        broker.fill(trade["public_order_id"])
        await execution.reconcile()
        broker.bid, broker.ask = 10.6, 10.61
        await pm_ratchet.process_open_ratchets(broker_base="public")
        assert trade["current_stop"] == 10.5
        monkeypatch.setattr(execution, "_public_session_now", lambda *args, **kwargs: "TWENTY_FOUR_HOURS")
        broker.bid, broker.ask = 10.49, 10.50
        result = await execution.process_protective_exits()
        assert not result["submitted"] and result["deferred"][0]["reason"] == "public_24h_exit_requires_whole_share"
        assert trade["emergency_exit_triggered_at"] and trade["status"] == "OPEN"
        # The trigger must remain latched even if the mark recovers before CORE.
        broker.bid, broker.ask = 10.6, 10.61
        monkeypatch.setattr(execution, "_public_session_now", lambda *args, **kwargs: "CORE")
        result = await execution.process_protective_exits()
        assert len(result["submitted"]) == 1
        sell = broker.orders[trade["emergency_exit_order_id"]]
        assert float(sell["quantity"]) == pytest.approx(.6)
        RESULTS.append({"strategy": sid, "synthetic": True, "scenario": "CORE_fractional_held_overnight",
                        "quantity": .6, "stop": 10.5, "overnight_exit": "DEFERRED_WHOLE_SHARE_REQUIRED",
                        "core_exit_submitted": True, "trigger_latched": True})
    finally:
        await http.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("sid", STRATEGIES)
async def test_unfilled_emergency_limit_is_not_mistaken_for_protected_profit(monkeypatch, sid):
    broker, db, http, plan = await setup(monkeypatch, sid, "TWENTY_FOUR_HOURS")
    try:
        await execution.execute_pm_equity(plan["recommendations"], cycle_id="dry-cycle")
        trade = db.tf_trades.rows[0]
        broker.fill(trade["public_order_id"])
        await execution.reconcile()
        broker.bid, broker.ask = 2.12, 2.13
        await pm_ratchet.process_open_ratchets(broker_base="public")
        assert trade["current_stop"] == 2.10
        broker.bid, broker.ask = 1.95, 1.96  # gaps through the armed +5% floor
        result = await execution.process_protective_exits()
        assert len(result["submitted"]) == 1
        exit_id = trade["emergency_exit_order_id"]
        broker.bid, broker.ask = 1.85, 1.86
        await execution.reconcile()
        assert trade["status"] == "OPEN" and broker.orders[exit_id]["status"] == "NEW"
        assert not (await execution.process_protective_exits())["submitted"]
        assert pilot.verified_outcome(trade)["realized_pnl"] is None
        RESULTS.append({"strategy": sid, "synthetic": True, "scenario": "gap_then_unfilled_exit",
                        "armed_floor": 2.10, "submitted_sell_limit": 1.95, "later_bid": 1.85,
                        "position_still_open": True, "realized_profit": None})
    finally:
        await http.aclose()
