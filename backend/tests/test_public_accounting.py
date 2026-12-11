from copy import deepcopy
from decimal import Decimal as D
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from services import public_accounting as a


def event(key, side, qty, net, hour, symbol="ABC", **extra):
    return {"id": key, "type": "TRADE", "securityType": "EQUITY", "symbol": symbol,
            "side": side, "quantity": str(qty), "netAmount": str(net), "fees": "0.01",
            "principalAmount": str(net), "timestamp": f"2026-12-01T{hour:02}:00:00Z", **extra}


def deposit(amount=10):
    return {"id": "deposit", "type": "MONEY_MOVEMENT", "netAmount": str(amount), "timestamp": "2026-12-01T00:00:00Z"}


def portfolio(value, positions=None): return {"totalAccountValue": str(value), "positions": positions or []}


def trade(**extra):
    return {"client_order_id": "terminal", "public_order_id": "native-order", "ticker": "ABC", "broker_base": "public",
            "qty_total": 1, "filled_avg_price": 4.5, "submitted_at": "2026-12-01T09:59:00Z",
            "closed_at": "2026-12-01T11:00:00Z", "status": "CLOSED", "notional": 6,
            "realized_pnl": -1.03, "realized_pl_pct": -17.1667, **extra}


def round_trip(): return [deposit(), event("b", "BUY", 1, -4.5, 10), event("s", "SELL", 1, 4.97, 11)]


def test_actual_cash_cost_not_requested_notional_and_no_double_fee():
    book = a.build_book(round_trip(), portfolio(10.47))
    assert book["summary"]["verified"] is True
    assert book["lots"][0]["realized_pnl"] == D("0.47")
    assert book["summary"]["closed_position_episodes"]["wins"] == 1
    assert book["summary"]["closed_position_episodes"]["realized_pnl"] == 0.47


def test_partial_fills_and_multiple_exits_allocate_cash_once():
    events = [deposit(20), event("b1", "BUY", 1, -5.01, 10), event("b2", "BUY", 1, -6.01, 11),
              event("s1", "SELL", "1.5", 8.98, 12), event("s2", "SELL", ".5", 2.99, 13)]
    book = a.build_book(events, portfolio(20.95))
    assert book["summary"]["verified"]
    assert len(book["lots"]) == 2 and len(book["episodes"]) == 1
    assert sum(l["realized_pnl"] for l in book["lots"]) == D("0.95")
    assert sum(l["net_proceeds"] for l in book["lots"]) == D("11.97")
    assert sum(l["realized_cost"] for l in book["lots"]) == D("11.02")


def test_open_position_cost_and_cash_bridge():
    book = a.build_book([deposit(), event("b", "BUY", 1, -4.5, 10)],
                        portfolio(11, [{"instrument": {"symbol": "ABC"}, "quantity": "1", "currentValue": "5.5"}]))
    assert book["summary"]["verified"] and book["summary"]["unrealized_pnl"] == 1
    assert book["summary"]["closed_buy_lots"]["closed"] == 0


@pytest.mark.parametrize("problem", ["cash", "missing_buy", "quantity", "adjustment", "missing_net", "wrong_side"])
def test_unresolved_broker_evidence_never_claims_verified(problem):
    events, p = round_trip(), portfolio(10.47)
    if problem == "cash": p = portfolio(99)
    if problem == "missing_buy": events.pop(1)
    if problem == "quantity": events[2]["quantity"] = "2"
    if problem == "adjustment": events.append({"id": "adj", "type": "POSITION_ADJUSTMENT", "netAmount": "0", "timestamp": "2026-12-01T12:00:00Z"})
    if problem == "missing_net": events[1].pop("netAmount")
    if problem == "wrong_side": events[1]["netAmount"] = "4.5"
    assert a.build_book(events, p)["summary"]["verified"] is False


def test_history_duplicate_is_deduplicated_but_conflict_degrades():
    events = round_trip()
    assert a.build_book(events + [deepcopy(events[1])], portfolio(10.47))["summary"]["verified"]
    assert not a.build_book(events + [{**events[1], "netAmount": "-9"}], portfolio(10.47))["summary"]["verified"]


@pytest.mark.asyncio
async def test_history_pagination_deduplicates_boundaries():
    rows = round_trip()
    client = SimpleNamespace(history=AsyncMock(side_effect=[{"transactions": rows[:2], "nextToken": "next"}, {"transactions": rows[1:], "nextToken": None}]))
    result, pages = await a.fetch_history(client, end="2026-12-02T00:00:00Z")
    assert len(result) == 3 and pages == 2
    assert client.history.await_args_list[1].kwargs["next_token"] == "next"


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["cycle", "schema", "conflict", "limit"])
async def test_incomplete_history_raises_before_any_repairs(kind):
    row = round_trip()[1]
    response = {"transactions": [row], "nextToken": "repeat"}
    if kind == "schema": response = {"unfamiliar": []}
    responses = [response, response]
    if kind == "conflict": responses[1] = {"transactions": [{**row, "netAmount": "-8"}]}
    client = SimpleNamespace(history=AsyncMock(side_effect=responses))
    with pytest.raises(ValueError): await a.fetch_history(client, end="now", max_pages=1 if kind == "limit" else 10)


def test_one_posted_buy_cannot_verify_two_native_trade_records():
    lots = a.build_book(round_trip(), portfolio(10.47))["lots"]
    result = a.match_terminal(lots, [trade(), trade(client_order_id="duplicate")])
    assert all(r["status"] == "AMBIGUOUS" for r in result.values())


def test_duplicate_import_is_not_a_second_economic_trade():
    lots = a.build_book(round_trip(), portfolio(10.47))["lots"]
    result = a.match_terminal(lots, [trade(), trade(client_order_id="import", public_order_id=None, broker_imported=True)])
    assert result["terminal"]["status"] == "MATCHED"
    assert result["import"]["status"] == "DUPLICATE_IMPORT"


def test_multi_fill_order_maps_group_without_guessing_cash():
    events = [deposit(20), event("b1", "BUY", 1, -4, 10, principalAmount="-4"), event("b2", "BUY", 1, -5, 11, principalAmount="-5")]
    lots = a.build_book(events, portfolio(20, [{"instrument": {"symbol": "ABC"}, "quantity": "2", "currentValue": "9"}]))["lots"]
    order = {"orderId": "native-order", "side": "BUY", "instrument": {"symbol": "ABC"}, "trades": [
        {"quantity": "1", "price": "4", "timestamp": "2026-12-01T10:00:00Z"},
        {"quantity": "1", "price": "5", "timestamp": "2026-12-01T11:00:00Z"}]}
    result = a.match_terminal(lots, [trade(qty_total=2, filled_avg_price=4.5)], [order])
    assert result["terminal"]["status"] == "MATCHED" and result["terminal"]["buy_ids"] == ["b1", "b2"]


class Collection:
    def __init__(self, rows=()): self.rows, self.writes = deepcopy(list(rows)), []
    def find(self, query, projection):
        rows = [deepcopy(r) for r in self.rows if all(r.get(k) == v for k,v in query.items())]
        return SimpleNamespace(to_list=AsyncMock(return_value=rows))
    async def update_one(self, query, update, upsert=False):
        self.writes.append((deepcopy(query), deepcopy(update)))
        row = next((r for r in self.rows if all(r.get(k) == v for k,v in query.items())), None)
        if row is None:
            if not upsert: return
            row = deepcopy(query); row.update(deepcopy(update.get("$setOnInsert") or {})); self.rows.append(row)
        row.update(deepcopy(update.get("$set") or {}))


@pytest.mark.asyncio
async def test_full_repair_is_idempotent_preserves_original_and_never_changes_positions():
    from datetime import datetime,timezone
    db = SimpleNamespace(tf_trades=Collection([trade()]), **{k:Collection() for k in ["public_accounting_matches","public_accounting_repairs","public_accounting_lots","public_accounting_episodes","public_accounting_transactions","bot_state"]})
    client = SimpleNamespace(history=AsyncMock(return_value={"transactions": round_trip()}), portfolio=AsyncMock(return_value=portfolio(10.47)), search_orders=AsyncMock(return_value={"orders":[]}))
    first = await a._refresh(client, db, "account", "state", datetime.now(timezone.utc))
    assert first["ok"] and first["corrected"] == 1
    fixed = db.tf_trades.rows[0]
    assert fixed["realized_pnl"] == 0.47 and fixed["filled_entry_cash_cost"] == 4.5
    assert fixed["notional"] == 6 and fixed["status"] == "CLOSED" and fixed["qty_total"] == 1
    assert db.public_accounting_repairs.rows[0]["before"]["realized_pnl"] == -1.03
    second = await a._refresh(client, db, "account", "state", datetime.now(timezone.utc))
    assert second["corrected"] == 0
    assert len(db.public_accounting_repairs.rows) == 1
    assert all(set(update["$set"]).isdisjoint({"status","qty_total","qty_remaining","current_stop","pm_active_stop"}) for _,update in db.tf_trades.writes)


def test_learning_uses_verified_broker_times_not_old_position_absent_poll_times():
    from services.public_execution import _public_learning_record
    row = trade(strategy_id="CORE", broker_exit_verified=True, accounting_verified=True,
                close_reason="public_position_absent", broker_exit_unconfirmed=False,
                filled_at="2026-12-01T10:00:00Z", closed_at="2026-12-01T10:00:01Z",
                broker_entry_filled_at="2026-12-01T10:00:00Z", broker_exit_filled_at="2026-12-01T11:00:00Z")
    record = _public_learning_record(row)
    assert record["hold_seconds"] == 3600
    assert record["outcome_verified"] and record["entry_learning_eligible"]


@pytest.mark.asyncio
async def test_open_entry_cost_is_corrected_without_recording_an_exit():
    from datetime import datetime,timezone
    db = SimpleNamespace(tf_trades=Collection([trade(status="OPEN")]), **{k:Collection() for k in ["public_accounting_matches","public_accounting_repairs","public_accounting_lots","public_accounting_episodes","public_accounting_transactions","bot_state"]})
    p=portfolio(10,[{"instrument":{"symbol":"ABC"},"quantity":"1","currentValue":"4.5"}])
    client=SimpleNamespace(history=AsyncMock(return_value={"transactions":round_trip()[:2]}),portfolio=AsyncMock(return_value=p),search_orders=AsyncMock(return_value={"orders":[]}))
    result=await a._refresh(client,db,"account","state",datetime.now(timezone.utc))
    assert result["ok"]
    row=db.tf_trades.rows[0]
    assert row["filled_entry_cash_cost"]==4.5 and row["status"]=="OPEN"
    assert "broker_exit_verified" not in row


@pytest.mark.asyncio
async def test_global_cash_mismatch_does_not_write_verified_profit():
    from datetime import datetime,timezone
    db=SimpleNamespace(tf_trades=Collection([trade()]), **{k:Collection() for k in ["public_accounting_matches","public_accounting_repairs","public_accounting_lots","public_accounting_episodes","public_accounting_transactions","bot_state"]})
    client=SimpleNamespace(history=AsyncMock(return_value={"transactions":round_trip()}),portfolio=AsyncMock(return_value=portfolio(99)),search_orders=AsyncMock(return_value={"orders":[]}))
    result=await a._refresh(client,db,"account","state",datetime.now(timezone.utc))
    assert not result["ok"] and not db.tf_trades.writes


def test_direct_fill_is_not_a_verified_net_cash_outcome_before_posting():
    from services.public_execution import _public_learning_record
    row=trade(strategy_id="CORE",broker_exit_verified=True,accounting_verified=False,
              accounting_match_status="AWAITING_POSTED_HISTORY",filled_at="2026-12-01T10:00:00Z")
    result=_public_learning_record(row)
    assert not result["outcome_verified"] and result["realized_pnl"] is None
