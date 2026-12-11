"""Cash-true Public accounting. Never places orders or changes position state.

Net history amounts include execution fees. FIFO here is an economic allocation,
not a claim about broker tax-lot matching. Ambiguous terminal attribution stays
unmatched; account-level cash accounting does not require invented strategy IDs.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
from collections import Counter, defaultdict, deque
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

VERSION = "public-cash-accounting-v2"
ZERO = Decimal(0)
EPS = Decimal("0.00001")
_LOCK = asyncio.Lock()


def dec(value):
    try:
        result = Decimal(str(value))
        return result if result.is_finite() else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def stamp(value):
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return result.astimezone(timezone.utc) if result.tzinfo else None
    except (TypeError, ValueError):
        return None


def plain(value):
    if isinstance(value, Decimal): return float(value)
    if isinstance(value, dict): return {k: plain(v) for k, v in value.items() if not k.startswith("_")}
    if isinstance(value, list): return [plain(v) for v in value]
    return value


def stats(rows):
    values = [r["realized_pnl"] for r in rows]
    wins, losses = sum(v > 0 for v in values), sum(v < 0 for v in values)
    return plain({"closed": len(rows), "wins": wins, "losses": losses,
                  "flat": sum(v == 0 for v in values),
                  "win_rate_pct": Decimal(wins) / len(rows) * 100 if rows else None,
                  "realized_pnl": sum(values, ZERO)})


async def fetch_history(client, *, end, max_pages=100):
    events, seen_tokens, identities, pages = [], set(), {}, 0
    token = None
    for _ in range(max_pages):
        payload = await asyncio.wait_for(client.history(end=end, page_size=500, next_token=token), timeout=35)
        rows = payload.get("transactions")
        if not isinstance(rows, list): raise ValueError("unknown_history_response")
        pages += 1
        for row in rows:
            identity = row.get("id")
            if not identity: raise ValueError("history_transaction_id_missing")
            encoded = json.dumps(row, sort_keys=True, default=str)
            if identity in identities:
                if identities[identity] != encoded: raise ValueError("history_transaction_conflict")
                continue
            identities[identity] = encoded
            events.append(row)
        token = payload.get("nextToken")
        if not token: return events, pages
        if token in seen_tokens: raise ValueError("history_token_cycle")
        seen_tokens.add(token)
    raise ValueError("history_page_limit_incomplete")


def build_book(events, portfolio):
    """One buy lot per posted BUY, with proportionate partial-sale allocation."""
    errors, lots, episodes, queues, active, seen = [], [], [], defaultdict(deque), {}, {}
    cash, fees, trade_cash = ZERO, ZERO, ZERO
    for event in sorted(events, key=lambda e: (stamp(e.get("timestamp")) or datetime.min.replace(tzinfo=timezone.utc), str(e.get("id")))):
        key = event.get("id")
        if not key or not stamp(event.get("timestamp")):
            errors.append({"id": key, "reason": "missing_id_or_timestamp"}); continue
        if key in seen:
            if event != seen[key]: errors.append({"id": key, "reason": "conflicting_transaction"})
            continue
        seen[key] = event
        net = dec(event.get("netAmount"))
        if net is None:
            errors.append({"id": key, "reason": "missing_net_cash"}); continue
        cash += net
        if event.get("type") == "POSITION_ADJUSTMENT":
            errors.append({"id": key, "reason": "position_adjustment_requires_explicit_lot_transform"}); continue
        if event.get("type") != "TRADE": continue
        if event.get("securityType", "EQUITY") != "EQUITY":
            errors.append({"id": key, "reason": "non_equity_trade_not_supported"}); continue
        symbol, side, qty = event.get("symbol"), event.get("side"), dec(event.get("quantity"))
        if not symbol or qty is None or qty == 0 or side not in {"BUY", "SELL"}:
            errors.append({"id": key, "reason": "invalid_trade"}); continue
        qty = abs(qty)
        if (side == "BUY" and net >= 0) or (side == "SELL" and net < 0):
            errors.append({"id": key, "reason": "cash_side_mismatch"}); continue
        trade_cash += net
        fee = dec(event.get("fees"))
        if fee is not None: fees += fee
        if side == "BUY":
            lot = {"buy_id": key, "ticker": symbol, "entry_at": event["timestamp"],
                   "quantity": qty, "cash_cost": -net, "remaining_quantity": qty,
                   "remaining_cost": -net, "net_proceeds": ZERO, "realized_cost": ZERO,
                   "buy_fees": fee, "sell_fees": ZERO, "exit_allocations": [], "_event": event}
            lots.append(lot); queues[symbol].append(lot)
            if symbol not in active:
                active[symbol] = {"episode_id": key, "ticker": symbol, "entry_at": event["timestamp"],
                                  "buy_ids": [], "sell_ids": [], "cash_cost": ZERO, "net_proceeds": ZERO}
            active[symbol]["buy_ids"].append(key); active[symbol]["cash_cost"] -= net
            continue
        available = sum((l["remaining_quantity"] for l in queues[symbol]), ZERO)
        if qty > available + EPS or not queues[symbol]:
            errors.append({"id": key, "reason": "unmatched_sell_quantity", "ticker": symbol}); continue
        # Rounding tolerance can consume only the tiny residual, never a new lot.
        remaining = min(qty, available)
        proceeds_left, fees_left = net, fee or ZERO
        while remaining > 0 and queues[symbol]:
            lot = queues[symbol][0]
            used = min(remaining, lot["remaining_quantity"])
            final = used == remaining
            proceeds = proceeds_left if final else net * used / qty
            sell_fee = fees_left if final else (fee or ZERO) * used / qty
            cost = lot["remaining_cost"] * used / lot["remaining_quantity"]
            lot["remaining_quantity"] -= used; lot["remaining_cost"] -= cost
            lot["realized_cost"] += cost; lot["net_proceeds"] += proceeds; lot["sell_fees"] += sell_fee
            lot["exit_allocations"].append({"sell_id": key, "quantity": used, "net_proceeds": proceeds, "cash_cost": cost, "at": event["timestamp"]})
            remaining -= used; proceeds_left -= proceeds; fees_left -= sell_fee
            if lot["remaining_quantity"] <= Decimal("0.000000001"):
                lot["remaining_quantity"] = ZERO; queues[symbol].popleft(); lot["exit_at"] = event["timestamp"]
        ep = active[symbol]; ep["sell_ids"].append(key); ep["net_proceeds"] += net
        if not queues[symbol]:
            ep["exit_at"] = event["timestamp"]; ep["realized_pnl"] = ep["net_proceeds"] - ep["cash_cost"]
            episodes.append(ep); del active[symbol]
    for lot in lots:
        lot["status"] = "CLOSED" if lot["remaining_quantity"] == 0 else "OPEN"
        lot["realized_pnl"] = lot["net_proceeds"] - lot["realized_cost"]
        lot["return_pct"] = lot["realized_pnl"] / lot["cash_cost"] * 100 if lot["cash_cost"] else None
    positions = portfolio.get("positions") or []
    position_value = sum((dec(p.get("currentValue")) or ZERO for p in positions), ZERO)
    broker_qty = {str((p.get("instrument") or {}).get("symbol") or p.get("ticker")): abs(dec(p.get("quantity")) or ZERO) for p in positions}
    for ticker in set(queues) | set(broker_qty):
        quantity = sum((l["remaining_quantity"] for l in queues[ticker]), ZERO)
        if abs(quantity - broker_qty.get(ticker, ZERO)) > EPS:
            errors.append({"ticker": ticker, "reason": "portfolio_quantity_mismatch"})
    total = dec(portfolio.get("totalAccountValue"))
    cash_difference = cash + position_value - total if total is not None else None
    if cash_difference is None or abs(cash_difference) > Decimal("0.02"):
        errors.append({"reason": "account_cash_value_mismatch"})
    closed_lots = [l for l in lots if l["status"] == "CLOSED"]
    open_cost = sum((l["remaining_cost"] for l in lots), ZERO)
    summary = {"verified": not errors, "errors": errors, "history_rows": len(seen),
               "buy_fills": len(lots), "sell_fills": sum(e.get("type") == "TRADE" and e.get("side") == "SELL" for e in seen.values()),
               "closed_buy_lots": stats(closed_lots), "closed_position_episodes": stats(episodes),
               "account_value": total, "reconstructed_cash": cash, "cash_value_difference": cash_difference,
               "open_cash_cost": open_cost, "open_value": position_value, "unrealized_pnl": position_value - open_cost,
               "trading_pnl_including_open": trade_cash + position_value,
               "execution_fees_already_in_net": fees,
               "nontrade_cashflows": sum((dec(e.get("netAmount")) or ZERO for e in seen.values() if e.get("type") != "TRADE"), ZERO),
               "external_net_deposits": sum((dec(e.get("netAmount")) or ZERO for e in seen.values() if e.get("type") == "MONEY_MOVEMENT" and e.get("subType") in {"DEPOSIT", "WITHDRAWAL"}), ZERO),
               "nontrade_fees": -sum((dec(e.get("netAmount")) or ZERO for e in seen.values() if e.get("type") == "MONEY_MOVEMENT" and e.get("subType") == "FEE"), ZERO),
               "dividends": sum((dec(e.get("netAmount")) or ZERO for e in seen.values() if e.get("type") == "MONEY_MOVEMENT" and e.get("subType") == "DIVIDEND"), ZERO)}
    return {"lots": lots, "episodes": episodes, "summary": plain(summary)}


def match_terminal(lots, terminal, orders=None):
    """Mutually unique joins only; quantity/price without a time window is unsafe."""
    by_id = {l["buy_id"]: l for l in lots}
    candidates, grouped = {}, set()
    orders = {o.get("orderId"): o for o in orders or []}
    for trade in terminal:
        key, symbol = trade.get("client_order_id"), trade.get("ticker")
        recorded_qty = dec(trade.get("qty_total"))
        explicit = trade.get("broker_entry_transaction_id")
        if explicit and explicit in by_id and by_id[explicit]["ticker"] == symbol and (not recorded_qty or abs(by_id[explicit]["quantity"] - recorded_qty) <= EPS):
            candidates[key] = [explicit]; continue
        explicit_many = trade.get("broker_entry_transaction_ids") or []
        if explicit_many and len(set(explicit_many)) == len(explicit_many) and all(i in by_id and by_id[i]["ticker"] == symbol for i in explicit_many) and (not recorded_qty or abs(sum((by_id[i]["quantity"] for i in explicit_many), ZERO) - recorded_qty) <= EPS):
            candidates[key] = list(explicit_many); grouped.add(key); continue
        order = orders.get(trade.get("public_order_id")) or {}
        fills = (order.get("trades") or []) if order.get("side") == "BUY" and (order.get("instrument") or {}).get("symbol") == symbol else []
        group = []
        for fill in fills:
            q, price, at = dec(fill.get("quantity")), dec(fill.get("price")), stamp(fill.get("timestamp"))
            options = []
            for lot in lots:
                principal = dec(lot["_event"].get("principalAmount"))
                if lot["ticker"] != symbol or q is None or price is None or at is None: continue
                if abs(lot["quantity"] - abs(q)) > EPS or principal is None: continue
                if abs(abs(principal) / lot["quantity"] - price) > Decimal("0.005"): continue
                if abs((stamp(lot["entry_at"]) - at).total_seconds()) > 5: continue
                options.append(lot["buy_id"])
            if len(options) != 1 or options[0] in group:
                group = []; break
            group.extend(options)
        if group and len(group) == len(fills):
            candidates[key] = group; grouped.add(key); continue
        quantity = dec(trade.get("qty_total"))
        price = dec(trade.get("filled_avg_price")) or dec(trade.get("limit_price"))
        start = stamp(trade.get("submitted_at") or trade.get("filled_at"))
        close = stamp(trade.get("closed_at"))
        if not key or not quantity or not price or not start:
            candidates[key] = []; continue
        possible = []
        for lot in lots:
            at = stamp(lot["entry_at"])
            principal = dec(lot["_event"].get("principalAmount"))
            unit_price = abs(principal) / lot["quantity"] if principal is not None else lot["cash_cost"] / lot["quantity"]
            if lot["ticker"] != symbol or abs(lot["quantity"] - quantity) > EPS: continue
            tolerance = max(Decimal("0.005"), abs(price) * Decimal("0.0001"))
            cash_unit_price = lot["cash_cost"] / lot["quantity"]
            if min(abs(unit_price - price), abs(cash_unit_price - price)) > tolerance: continue
            if at < start - timedelta(seconds=5) or at > start + timedelta(days=3): continue
            if close and at > close + timedelta(seconds=60): continue
            possible.append(lot["buy_id"])
        if not possible and trade.get("broker_exit_transaction_id"):
            # A previously saved exact sell transaction can link a legacy buy
            # whose entry mark/timestamp is corrupt. Global uniqueness below
            # prevents the same exit from being reused for duplicate rows.
            exit_id = trade["broker_exit_transaction_id"]
            possible = [l["buy_id"] for l in lots if l["ticker"] == symbol
                        and abs(l["quantity"] - quantity) <= EPS
                        and any(a["sell_id"] == exit_id for a in l["exit_allocations"])]
        candidates[key] = possible
    duplicates = {}
    by_key = {t.get("client_order_id"): t for t in terminal}
    for key, ids in candidates.items():
        if not by_key[key].get("broker_imported") or not ids: continue
        originals = [other for other, group in candidates.items() if other != key and group == ids
                     and by_key[other].get("public_order_id") and not by_key[other].get("broker_imported")]
        if len(originals) == 1: duplicates[key] = originals[0]
    users = Counter(identity for key, ids in candidates.items() if key not in duplicates for identity in ids)
    return {key: {"status": "DUPLICATE_IMPORT" if key in duplicates else
                  "MATCHED" if (len(ids) == 1 or key in grouped) and all(users[i] == 1 for i in ids) else
                  "AMBIGUOUS" if ids else "BROKER_POSITION_SNAPSHOT_NOT_BUY" if by_key[key].get("broker_imported") else "NO_POSTED_BUY_MATCH",
                  "buy_ids": ids, **({"duplicate_of": duplicates[key]} if key in duplicates else {})}
            for key, ids in candidates.items()}


async def reconcile(client=None, *, force=False):
    """Refresh the accounting read model and correct matched CLOSED P/L only."""
    from .db import get_db
    from . import public_api, advisory_locks
    if _LOCK.locked(): return {"ok": False, "reason": "accounting_already_running"}
    async with _LOCK:
        db = get_db(); account = public_api.config().account_id
        if not account: return {"ok": False, "reason": "account_not_configured"}
        account_key = hashlib.sha256(account.encode()).hexdigest()[:20]
        state_id = f"public_accounting:{account_key}"
        cached = await db.bot_state.find_one({"_id": state_id}, {"_id": 0}) or {}
        now = datetime.now(timezone.utc)
        prior = stamp(cached.get("generated_at"))
        if not force and cached.get("ok") and prior and (now - prior).total_seconds() < 900:
            return {**cached, "cached": True}
        lease = await advisory_locks.try_acquire(f"case-capital:public-accounting:{account_key}")
        if lease is None: return {"ok": False, "reason": "accounting_already_running"}
        try:
            if client is None:
                async with public_api.PublicAPIClient(use_sdk=False) as owned:
                    return await _refresh(owned, db, account_key, state_id, now)
            return await _refresh(client, db, account_key, state_id, now)
        finally: await lease.release()


async def _refresh(client, db, account_key, state_id, now):
    events, pages = await fetch_history(client, end=now.isoformat())
    portfolio = await asyncio.wait_for(client.portfolio(), timeout=35)
    book = build_book(events, portfolio)
    terminal = await db.tf_trades.find({"broker_base": "public"}, {"_id": 0}).to_list(10001)
    if len(terminal) > 10000: raise ValueError("terminal_ledger_limit_incomplete")
    terminal = [r for r in terminal if r.get("accounting_account_key") in (None, account_key)]
    try:
        order_payload = await asyncio.wait_for(client.search_orders(), timeout=35)
        orders = order_payload.get("orders") or []
    except Exception:
        orders = []
    joins = match_terminal(book["lots"], terminal, orders)
    lots = {l["buy_id"]: l for l in book["lots"]}
    corrected, strategies = 0, defaultdict(list)
    for row in terminal:
        key = row.get("client_order_id"); join = joins.get(key) or {"status": "NO_POSTED_BUY_MATCH", "buy_ids": []}
        match = {"_id": f"{account_key}:{key}", "version": VERSION, "account_key": account_key,
                 "client_order_id": key, "ticker": row.get("ticker"), **join}
        await db.public_accounting_matches.update_one({"_id": match["_id"]}, {"$set": match}, upsert=True)
        if join["status"] != "MATCHED":
            if row.get("status") == "CLOSED" and row.get("accounting_match_status") != join["status"]:
                await db.public_accounting_repairs.update_one({"_id": f"{account_key}:{key}:{VERSION}:exclusion"},
                    {"$setOnInsert": {"account_key": account_key, "client_order_id": key, "version": VERSION,
                                      "before": {k: row.get(k) for k in ("accounting_verified", "accounting_match_status", "realized_pnl", "realized_pl_pct")},
                                      "after_match_status": join["status"], "recorded_at": now.isoformat()}}, upsert=True)
                await db.tf_trades.update_one({"client_order_id": key, "broker_base": "public", "status": "CLOSED"}, {"$set": {"accounting_match_status": join["status"], "accounting_verified": False}})
            continue
        matched_lots = [lots[i] for i in join["buy_ids"]]
        strategy = row.get("strategy_id") or (row.get("strategy_attribution") or {}).get("strategy_id") or "UNATTRIBUTED"
        for lot in matched_lots:
            lot["strategy_id"] = strategy; lot["terminal_order_id"] = key
        closed = all(l["status"] == "CLOSED" for l in matched_lots)
        cost = sum((l["cash_cost"] for l in matched_lots), ZERO)
        proceeds = sum((l["net_proceeds"] for l in matched_lots), ZERO)
        if closed: strategies[strategy].append({"realized_pnl": proceeds - cost})
        if not book["summary"]["verified"]: continue
        entry_fields = {"filled_entry_cash_cost": cost, "broker_entry_transaction_ids": join["buy_ids"],
                        "broker_entry_filled_at": min(l["entry_at"] for l in matched_lots), "accounting_entry_verified": True,
                        "accounting_account_key": account_key}
        principals = [dec(l["_event"].get("principalAmount")) for l in matched_lots]
        if all(p is not None for p in principals):
            entry_fields["filled_avg_price"] = sum((abs(p) for p in principals), ZERO) / sum((l["quantity"] for l in matched_lots), ZERO)
        if row.get("status") == "OPEN":
            update = plain(entry_fields)
        elif row.get("status") == "CLOSED" and closed:
            update = plain({**entry_fields, "realized_pnl": proceeds - cost, "realized_pl_pct": (proceeds - cost) / cost * 100,
                        "broker_exit_filled_at": max(l["exit_at"] for l in matched_lots),
                        "broker_exit_transaction_ids": sorted({a["sell_id"] for l in matched_lots for a in l["exit_allocations"]}),
                        "broker_exit_proceeds": proceeds, "broker_exit_verified": True,
                        "broker_exit_unconfirmed": False, "realized_pnl_source": VERSION,
                        "accounting_verified": True, "accounting_version": VERSION, "accounting_match_status": "MATCHED",
                        "accounting_basis": "posted_buy_net_cash_and_FIFO_sell_net_cash_fees_already_included"})
        else:
            continue
        if all(row.get(k) == v for k, v in update.items()): continue
        await db.public_accounting_repairs.update_one({"_id": f"{account_key}:{key}:{VERSION}"},
            {"$setOnInsert": {"account_key": account_key, "client_order_id": key, "version": VERSION,
                              "before": {k: row.get(k) for k in update}, "after": update, "recorded_at": now.isoformat()}}, upsert=True)
        await db.tf_trades.update_one({"client_order_id": key, "broker_base": "public", "status": row["status"]}, {"$set": update})
        corrected += 1
    for lot in book["lots"]:
        lot.setdefault("strategy_id", "UNATTRIBUTED")
        doc = plain({**lot, "version": VERSION, "account_key": account_key})
        await db.public_accounting_lots.update_one({"_id": f"{account_key}:{lot['buy_id']}"}, {"$set": doc}, upsert=True)
    for ep in book["episodes"]:
        await db.public_accounting_episodes.update_one({"_id": f"{account_key}:{ep['episode_id']}"}, {"$set": plain({**ep, "version": VERSION, "account_key": account_key})}, upsert=True)
    for event in events:
        source = {k: v for k, v in event.items() if k != "accountNumber"}
        await db.public_accounting_transactions.update_one({"_id": f"{account_key}:{event['id']}"}, {"$set": {**source, "account_key": account_key}}, upsert=True)
    report = {"_id": state_id, "version": VERSION, "account_key": account_key, "generated_at": now.isoformat(),
              "ok": book["summary"]["verified"], "summary": book["summary"], "history_pages": pages,
              "terminal_records_reviewed": len(terminal), "terminal_match_counts": dict(Counter(j["status"] for j in joins.values())),
              "corrected": corrected, "per_strategy_closed_entries": {s: stats(rows) for s, rows in strategies.items()},
              "limitations": ["FIFO economic accounting, not broker tax-lot certification.",
                              "Strategy attribution requires a mutually unique terminal join; unmatched broker lots remain unattributed.",
                              "No requested notional used as filled cost. Net transaction fees are not subtracted twice."]}
    await db.bot_state.update_one({"_id": state_id}, {"$set": report}, upsert=True)
    return report


async def status():
    from .db import get_db
    from . import public_api
    account = public_api.config().account_id
    if not account: return {"ok": False, "reason": "account_not_configured"}
    key = hashlib.sha256(account.encode()).hexdigest()[:20]
    report = await get_db().bot_state.find_one({"_id": f"public_accounting:{key}"}, {"_id": 0}) or {"ok": False, "reason": "accounting_not_run"}
    generated = stamp(report.get("generated_at"))
    age = (datetime.now(timezone.utc) - generated).total_seconds() if generated else None
    return {**report, "age_seconds": age, "stale": age is None or age > 1200}


async def strategy_review_status():
    from .db import get_db
    from . import public_api
    account = public_api.config().account_id
    if not account: return {"ok": False, "reason": "account_not_configured"}
    key = hashlib.sha256(account.encode()).hexdigest()[:20]
    return await get_db().bot_state.find_one({"_id": f"public_strategy_review:{key}"}, {"_id": 0}) or {"ok": False, "reason": "strategy_review_not_run"}
