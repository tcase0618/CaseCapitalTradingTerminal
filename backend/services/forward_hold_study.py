"""Preregistered, broker-paired forward holds. Read-only toward execution."""
from __future__ import annotations

import asyncio
import hashlib
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from statistics import mean

from .db import get_db
from .equity_shadow_lab import calendar_sessions, daily_book, number, timestamp
from research.public_strategy_review import cluster_ci

VERSION = "forward-hold-v1"
POLICIES = {"CORE": {"entry": "next_regular_open_after_actual_fill", "sessions": 10},
            "lottery_day2_continuation": {"entry": "actual_broker_fill", "sessions": 1}}
MIN_EPISODES, MIN_DAYS, MIN_TICKERS = 30, 10, 10
COSTS = (100, 250)


def account_key():
    from . import public_api
    account = public_api.config().account_id
    return hashlib.sha256(account.encode()).hexdigest()[:20] if account else None


async def register():
    """One immutable start and fixed policies per account; never backdate."""
    key = account_key()
    if not key:
        return {"ok": False, "reason": "public_account_not_configured"}
    identity = f"{VERSION}:{key}"
    doc = {"_id": identity, "version": VERSION, "account_key": key,
           "registered_at": datetime.now(timezone.utc).isoformat(), "policies": POLICIES,
           "minimum_episodes": MIN_EPISODES, "minimum_entry_days": MIN_DAYS,
           "minimum_tickers": MIN_TICKERS, "cost_bps": list(COSTS),
           "population": "future_broker_filled_equities_with_verified_strategy_not_all_scan_alerts",
           "baseline": "actual_broker_cash_outcome_under_unchanged_live_rules",
           "mode": "SHADOW_ONLY", "execution_effect": "none", "automatic_promotion": False}
    await get_db().forward_hold_registrations.update_one({"_id": identity}, {"$setOnInsert": doc}, upsert=True)
    return await get_db().forward_hold_registrations.find_one({"_id": identity}, {"_id": 0})


def window(lot, sessions, policy):
    entry = timestamp(lot["entry_at"])
    eligible = [s for s in sessions if (s["open"] > entry if policy["entry"].startswith("next_") else s["close"] > entry)]
    if len(eligible) < policy["sessions"]:
        return None
    selected = eligible[:policy["sessions"]]
    return {"start": selected[0]["open"] if policy["entry"].startswith("next_") else entry,
            "end": selected[-1]["close"], "days": [s["day"] for s in selected]}


def minute_reference(payload, when):
    """Minute open is explicitly a proxy, never a same-tick fill."""
    points = {}
    duplicates = set()
    for segment in ("regularMarket", "preMarket", "afterMarket", "overnightMarket"):
        for bar in (payload.get(segment) or {}).get("bars") or []:
            try:
                at = timestamp(bar.get("timestamp"))
            except (ValueError, TypeError):
                continue
            value = number(bar.get("open"))
            if value is not None and value > 0 and at <= when < at + timedelta(minutes=1):
                if at in points:
                    duplicates.add(at)
                points[at] = value
    points = {at: p for at, p in points.items() if at not in duplicates}
    if len(points) != 1:
        return None
    at, price = next(iter(points.items()))
    return {"price": price, "bar_at": at.isoformat(), "offset_seconds": (when-at).total_seconds(),
            "basis": "one_minute_open_proxy_not_exact_fill_time", "exact": False}


def outcome(lot, stock, spy, sessions, now, policy, minute_spy=None):
    wanted = window(lot, sessions, policy)
    if not wanted or wanted["end"] > now:
        return None
    if any(d not in stock or d not in spy for d in wanted["days"]):
        return {"coverage": "MISSING_COMPLETE_PUBLIC_DAILY_BARS"}
    cost = number(lot.get("cash_cost"))
    qty = number(lot.get("quantity"))
    if cost is None or cost <= 0 or qty is None or qty <= 0:
        return {"coverage": "INVALID_BROKER_ENTRY_CASH"}
    first, last = wanted["days"][0], wanted["days"][-1]
    if policy["entry"].startswith("next_"):
        stock_gross = cost * (stock[last]["close"] / stock[first]["open"] - 1)
        benchmark = {"price": spy[first]["open"], "basis": "same_regular_session_open", "exact": True}
    else:
        # Retain the real filled quantity and entry cash, including buy fees.
        stock_gross = qty * stock[last]["close"] - cost
        benchmark = minute_reference(minute_spy or {}, timestamp(lot["entry_at"]))
    spy_gross = cost * (spy[last]["close"] / benchmark["price"] - 1) if benchmark else None
    return {"coverage": "MODELED_COMPLETE" if benchmark else "SPY_ENTRY_UNAVAILABLE",
            "start_at": wanted["start"].isoformat(), "end_at": wanted["end"].isoformat(),
            "resolved_at": now.isoformat(), "entry_day": first,
            "candidate_pnl": {str(c): stock_gross-cost*c/10000 for c in COSTS},
            "spy_pnl": {str(c): spy_gross-cost*c/10000 for c in COSTS} if spy_gross is not None else None,
            "spy_entry": benchmark, "modeled_not_filled": True,
            "cost_model": "100_or_250bps_total_cost_haircut_on_entry_cash; Day2_buy_fees_already_in_entry_cash",
            "corporate_action_basis_independently_verified": False}


def progress(registration, rows, now):
    cards = []
    for strategy, policy in POLICIES.items():
        source = [r for r in rows if r.get("strategy_id") == strategy]
        independent, ends = [], {}
        for row in sorted(source, key=lambda r: (r["entry_at"], r["buy_id"])):
            result = row.get("outcome") or {}
            end_value = result.get("end_at") or row.get("planned_end_at")
            if not end_value:
                continue
            start = timestamp(row["entry_at"])
            if start <= ends.get(row["ticker"], datetime.min.replace(tzinfo=timezone.utc)):
                continue
            # Purge the entire longer of actual hold and challenger hold. An
            # open actual trade reserves its ticker through this report time.
            actual_end = timestamp(row["exit_at"]) if row.get("status") == "CLOSED" and row.get("exit_at") else now
            ends[row["ticker"]] = max(timestamp(end_value), actual_end)
            independent.append(row)
        matured = [r for r in independent if (r.get("outcome") or {}).get("candidate_pnl")
                   and timestamp(r["outcome"]["end_at"]) <= now and timestamp(r["outcome"]["resolved_at"]) <= now]
        paired = [r for r in matured if r.get("status") == "CLOSED" and r.get("exit_at") and timestamp(r["exit_at"])<=now
                  and number(r.get("realized_pnl")) is not None
                  and r["outcome"].get("spy_pnl")]
        days = len({r["outcome"]["entry_day"] for r in paired})
        tickers = len({r["ticker"] for r in paired})
        comparisons = {}
        for cost in COSTS:
            if not paired:
                continue
            candidate = [r["outcome"]["candidate_pnl"][str(cost)] for r in paired]
            spy = [r["outcome"]["spy_pnl"][str(cost)] for r in paired]
            actual = [float(r["realized_pnl"]) for r in paired]
            enriched = [{**r, "entry_day": r["outcome"]["entry_day"]} for r in paired]
            deltas = [c-a for c,a in zip(candidate, actual)]
            alpha = [c-s for c,s in zip(candidate, spy)]
            comparisons[str(cost)] = {"current_actual_pnl": sum(actual), "challenger_modeled_pnl": sum(candidate),
                "spy_modeled_pnl": sum(spy), "challenger_win_rate_pct": 100*sum(c > 0 for c in candidate)/len(candidate),
                "mean_advantage_vs_current": mean(deltas), "mean_excess_vs_spy": mean(alpha),
                "advantage_day_ci": cluster_ci(enriched, deltas, "entry_day"),
                "advantage_ticker_ci": cluster_ci(enriched, deltas, "ticker"),
                "excess_spy_day_ci": cluster_ci(enriched, alpha, "entry_day"),
                "excess_spy_ticker_ci": cluster_ci(enriched, alpha, "ticker")}
        reasons = []
        if len(paired) < MIN_EPISODES: reasons.append("fewer_than_30_paired_nonoverlapping_episodes")
        if days < MIN_DAYS: reasons.append("fewer_than_10_distinct_entry_days")
        if tickers < MIN_TICKERS: reasons.append("fewer_than_10_distinct_tickers")
        for cost in COSTS:
            c = comparisons.get(str(cost))
            if not c or c["challenger_modeled_pnl"] <= 0:
                reasons.append(f"positive_return_not_established_at_{cost}bps")
            if not c or any(c[name]["sum_delta_95"][0] <= 0 for name in
                           ("advantage_day_ci", "advantage_ticker_ci", "excess_spy_day_ci", "excess_spy_ticker_ci")):
                reasons.append(f"positive_clustered_advantage_not_established_at_{cost}bps")
        proxy = sum(not r["outcome"]["spy_entry"].get("exact") for r in paired)
        cards.append({"strategy_id": strategy, "policy": policy, "enrolled_buy_lots": len(source),
            "nonoverlapping_enrolled": len(independent), "candidate_matured": len(matured),
            "fully_paired_closed": len(paired), "waiting_actual_close_or_benchmark": len(matured)-len(paired),
            "overlapping_excluded": len(source)-len(independent), "distinct_entry_days": days, "distinct_tickers": tickers,
            "remaining_minimum_episodes": max(0,MIN_EPISODES-len(paired)),
            "remaining_minimum_entry_days": max(0,MIN_DAYS-days), "remaining_minimum_tickers": max(0,MIN_TICKERS-tickers),
            "earliest_pending_candidate_close": min((r["planned_end_at"] for r in independent if r.get("planned_end_at") and timestamp(r["planned_end_at"])>now),default=None),
            "comparisons": comparisons, "proxy_spy_entries": proxy,
            "coverage_counts": dict(Counter((r.get("outcome") or {}).get("coverage","PENDING") for r in source)),
            "judgment": "READY_FOR_MANUAL_EVIDENCE_REVIEW" if not reasons else "COLLECTING_OR_INCONCLUSIVE",
            "reasons": reasons, "live_promotion": "NEVER_AUTOMATIC",
            "remaining_manual_checks": ["split_and_corporate_action_basis", "actual_rule_changes_during_study",
                "portfolio_cash_and_opportunity_cost", "Day2_minute_proxy_entry_sensitivity" if proxy else "execution_fill_sensitivity"]})
    return {"version": VERSION, "registered_at": registration["registered_at"], "generated_at": now.isoformat(),
            "mode": "SHADOW_ONLY", "execution_effect": "none", "automatic_promotion": False, "strategies": cards,
            "population": registration["population"], "limitations": [
                "Actual baseline exits can occur on different dates from the candidate/SPY window.",
                "Filled-trade selection is not a test of every rejected or unfilled scanner signal.",
                "Sample minimums are review floors, not guarantees; correlated samples reduce information.",
                "Daily close/open models do not reproduce intraday ratchets or guarantee executable fills.",
                "No calendar date guarantees enough trades; actual baseline closures may take longer."]}


async def run():
    from . import public_api, public_accounting
    registration = await register()
    if registration.get("ok") is False:
        return registration
    db, now = get_db(), datetime.now(timezone.utc)
    key = registration["account_key"]
    accounting = await public_accounting.status()
    if not accounting.get("ok") or accounting.get("stale"):
        return {"status": "WAITING_FOR_VERIFIED_ACCOUNTING", "execution_effect": "none", "automatic_promotion": False}
    sessions = calendar_sessions(now)
    lots = await db.public_accounting_lots.find({"account_key": key}, {"_id": 0}).to_list(10001)
    if len(lots) > 10000:
        raise ValueError("forward_lot_source_truncated")
    selected = [r for r in lots if r.get("strategy_id") in POLICIES and r.get("terminal_order_id")
                and timestamp(r["entry_at"]) >= timestamp(registration["registered_at"])]
    for lot in selected:
        identity = f"{VERSION}:{key}:{lot['buy_id']}"
        wanted = window(lot, sessions, POLICIES[lot["strategy_id"]])
        if not wanted:
            continue
        trade = await db.tf_trades.find_one({"broker_base":"public", "client_order_id":lot["terminal_order_id"]},{"_id":0}) or {}
        frozen = {"_id": identity, "buy_id": lot["buy_id"], "account_key": key,
            "strategy_id": lot["strategy_id"], "ticker": lot["ticker"], "entry_at": lot["entry_at"],
            "cash_cost": lot["cash_cost"], "quantity": lot["quantity"], "planned_end_at": wanted["end"].isoformat(),
            "terminal_order_id": lot["terminal_order_id"], "captured_at": now.isoformat(),
            "baseline_entry_snapshot": {"strategy_id": lot["strategy_id"], "source": "verified_broker_lot_and_terminal_join",
                "entry_decision":trade.get("entry_decision"), "ratchet_plan":trade.get("ratchet_plan"),
                "lifecycle_plan":trade.get("lifecycle_plan"), "original_stop":trade.get("original_stop"),
                "rules_are_observed_not_frozen_execution":True}}
        await db.forward_hold_observations.update_one({"_id": identity}, {"$setOnInsert": frozen}, upsert=True)
        await db.forward_hold_observations.update_one({"_id": identity}, {"$set": {
            "status": lot["status"], "realized_pnl": lot.get("realized_pnl"), "exit_at": lot.get("exit_at")}})
    observations = await db.forward_hold_observations.find({"account_key": key}, {"_id": 0}).sort("entry_at",1).to_list(10001)
    if len(observations)>10000:
        raise ValueError("forward_observation_report_truncated")
    due = [r for r in observations if not (r.get("outcome") or {}).get("spy_pnl") and timestamp(r["planned_end_at"])<=now
           and (not r.get("next_review_at") or timestamp(r["next_review_at"])<=now)][:10]
    errors, books = [], {}
    async with public_api.PublicAPIClient(use_sdk=False) as client:
        for ticker in sorted({r["ticker"] for r in due} | ({"SPY"} if due else set())):
            try:
                payload = await asyncio.wait_for(client.intraday_bars(ticker,period="YEAR",aggregation="ONE_DAY",trading_session="REGULAR_HOURS"),timeout=5)
                books[ticker] = daily_book(payload,sessions,now)
            except Exception as exc:
                errors.append({"ticker":ticker,"error_type":type(exc).__name__})
        minute_spy = {}
        if any(r["strategy_id"]=="lottery_day2_continuation" for r in due):
            try:
                minute_spy = await asyncio.wait_for(client.intraday_bars("SPY",period="MONTH",aggregation="ONE_MINUTE"),timeout=8)
            except Exception as exc:
                errors.append({"ticker":"SPY","interval":"minute","error_type":type(exc).__name__})
        for row in due:
            result = outcome(row,books.get(row["ticker"],{}),books.get("SPY",{}),sessions,now,POLICIES[row["strategy_id"]],minute_spy)
            if result:
                # Once a complete comparison is resolved it is immutable.
                await db.forward_hold_observations.update_one({"_id":f"{VERSION}:{key}:{row['buy_id']}"},{"$set":{
                    "outcome":result,"next_review_at":(now+timedelta(hours=6)).isoformat()}})
                row["outcome"] = result
    result = progress(registration,observations,now)
    result["provider_errors"] = errors
    await db.bot_state.update_one({"_id":f"{VERSION}:{key}"},{"$set":result},upsert=True)
    return result


async def latest():
    key=account_key()
    result=await get_db().bot_state.find_one({"_id":f"{VERSION}:{key}"},{"_id":0}) if key else None
    if not result:
        return {"status":"NOT_REGISTERED", "execution_effect":"none", "automatic_promotion":False}
    age=(datetime.now(timezone.utc)-timestamp(result["generated_at"])).total_seconds()
    return {**result,"age_seconds":age,"stale":age>7200}
