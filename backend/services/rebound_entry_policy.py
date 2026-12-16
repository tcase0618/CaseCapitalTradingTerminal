"""Explicit operator-authorized rebound approvals, separate from PM score rules."""

import hashlib
from collections import Counter
from datetime import datetime, timezone

from . import rebound_live_pilot as pilot
from .db import get_db
from .strategy_cohort_review import number

VERSION = "rebound-entry-v2"


async def candidates(rows, *, cycle_id, now=None):
    now = now or datetime.now(timezone.utc)
    db = get_db()
    cfg = await db.bot_state.find_one({"_id": "rebound_live_pilot"}, {"_id": 0}) or {}
    if not pilot.active(cfg, now) or cfg.get("buying_policy_enabled") is not True or cfg.get("buying_policy_version") != VERSION:
        return {}, {"enabled": False, "reason": "rebound_entry_policy_inactive"}
    seed = await db.bot_state.find_one({"_id": "strategy_cohort_first_seen_seed"}, {"_id": 0}) or {}
    if seed.get("complete") is not True:
        return {}, {"enabled": True, "reason": "first_seen_history_unavailable"}
    from .discovery_evidence import sessions_for, timestamp

    completed = [s["day"] for s in sessions_for(now.date().isoformat()) if s["close"] < now]
    prior = completed[-1] if completed else None
    sources = []
    by_strategy = {sid: Counter() for sid in sorted(pilot.STRATEGIES)}
    for row in rows[:2000]:
        scanner = row.get("strategy_scanner") or {}
        sid = scanner.get("screener_id") or row.get("screener_id") or row.get("source_scan")
        ticker = str(row.get("ticker") or "").upper().strip()
        if sid not in by_strategy or not ticker:
            continue
        by_strategy[sid]["discovered"] += 1
        if row.get("read_only") or scanner.get("read_only") or not row.get("pm_routable", scanner.get("pm_routable", False)):
            by_strategy[sid]["not_routable"] += 1
            continue
        evidence = row.get("discovery_evidence") or {}
        captured = timestamp(evidence.get("observed_at"))
        # Completed history remains current until a newer exchange session
        # closes. Quote freshness and approval age are separate controls.
        if evidence.get("status") != "VERIFIED" or evidence.get("source") != "Public_completed_daily_bars" or evidence.get("asof_session") != prior or captured is None or captured > now:
            by_strategy[sid]["unverified_completed_history"] += 1
            continue
        key = hashlib.sha256(f"{sid}|{ticker}".encode()).hexdigest()[:32]
        sources.append((key, ticker, row, sid))
    keys = list({key for key, _, _, _ in sources})
    seen = await db.strategy_first_seen.find({"_id": {"$in": keys}}, {"_id": 1, "first_cycle_id": 1}).to_list(2001) if keys else []
    seen = {item["_id"]: item.get("first_cycle_id") for item in seen}
    grouped = {}
    for key, ticker, row, sid in sources:
        evidence = pilot.classify(row, seen.get(key), cycle_id)
        if not evidence or evidence["protocol"]["first_rebound"]["matched"] is not True:
            if not evidence:
                reason = "not_bullish_or_ineligible"
            elif not seen.get(key):
                reason = "first_sighting_unknown"
            elif seen[key] != cycle_id:
                reason = "not_first_sighting"
            else:
                reason = "rebound_conditions_not_met"
            by_strategy[sid][reason] += 1
            continue
        by_strategy[sid]["qualified"] += 1
        packet = {"pilot_id": pilot.PILOT_ID, "enabled": True, "starts_at": cfg["starts_at"], "ends_at": cfg["ends_at"],
                  "qualifying_strategies": [sid], "qualifying_evidence": [evidence], "cycle_id": cycle_id,
                  "entry_policy": VERSION, "classified_at": now.isoformat(), "entry_count_cap": None}
        packet["day2_rebounds_enabled"] = cfg.get("day2_rebounds_enabled") is True
        grouped.setdefault(ticker, []).append({"source": row, "packet": packet})
    return grouped, {"enabled": True, "version": VERSION, "qualifying_tickers": len(grouped), "truncated": len(rows) > 2000,
                     "entry_count_cap": None, "amount_usd": 6.0,
                     "by_strategy": {sid: dict(counts) for sid, counts in by_strategy.items()}}


def decision(candidate, *, equity, mode, profile_override, regime, sizing_policy="PROFILE_PERCENT"):
    """Replace score-only WATCH/REJECT, never a safety or portfolio decision."""
    from . import portfolio_manager as pm
    from . import public_execution, strategy_lifecycle
    from . import equity_sizing

    source, packet = candidate["source"], candidate["packet"]
    scanner = source.get("strategy_scanner") or {}
    source_id = scanner.get("screener_id") or source.get("source_scan")
    if source_id not in pilot.STRATEGIES or source.get("read_only") or scanner.get("read_only") or not source.get("pm_routable", scanner.get("pm_routable", False)):
        return None, "rebound_source_not_authorized"
    if str(source.get("direction") or "BULLISH").upper() != "BULLISH" or not any(
        item.get("strategy_id") == source_id and (item.get("protocol") or {}).get("first_rebound", {}).get("matched") is True
        for item in packet.get("qualifying_evidence") or []):
        return None, "rebound_conditions_not_verified"
    price = number(source.get("price"))
    stop = number(source.get("stop_loss") or (source.get("risk") or {}).get("stop_loss"))
    target = number(pm._target(source))
    risk = number((source.get("risk") or {}).get("score"))
    if price is None or stop is None or not 0 < stop < price or target is None or target <= price:
        return None, "rebound_invalid_source_target_or_stop"
    if risk is None or not 0 <= risk < 75:
        return None, "rebound_source_risk_not_acceptable"
    if not number(equity) or equity <= 0:
        return None, "rebound_equity_unavailable"
    if (regime or {}).get("halt_new_entries"):
        return None, "rebound_regime_halts_new_entries"
    if str((regime or {}).get("status") or "unknown").lower() not in {"green", "red", "downtrend"}:
        return None, "rebound_regime_unavailable"
    source_decision = pm.evaluate_rows([source], equity=equity, mode=mode,
                                      profile_override=profile_override, regime=regime,
                                      _resolve_entry_strategy=False, sizing_policy=sizing_policy)[0]
    if str(source_decision.get("preferred_route") or "").upper() == "OPTION":
        return None, "rebound_equity_route_not_authorized"
    profile, _ = pm._profile_for_row(mode, source, profile_override)
    downside = (price - stop) / price
    if sizing_policy != equity_sizing.FIXED and (6.0 > equity * profile["max_position_pct"] + 1e-8 or 6.0 * downside > equity * profile["max_single_name_risk_pct"] + 1e-8):
        return None, "rebound_single_name_risk_or_position_cap"
    action, reason = pm._regime_adjusted_action("STARTER", source_decision["pm_score"], source_decision["risk_reward"],
                                              source_decision["signals"], source, regime, profile)
    if action != "STARTER":
        return None, reason or "rebound_regime_not_allowed"
    sid = source_id
    scanner = source.get("strategy_scanner") or {}
    lane = scanner.get("lane") or ("DAY2_CONTINUATION" if sid == "lottery_day2_continuation" else sid.removeprefix("lottery_").upper())
    identity = {"strategy_id": sid, "screener_id": sid, "family": "LOTTERY", "lane": lane,
                "action": "STARTER", "approved": True, "equity_route": True,
                "pm_score": source_decision["pm_score"], "approval_policy": VERSION}
    baseline = {key: source_decision.get(key) for key in ("action", "pm_score", "risk_reward", "cautions", "reasons")}
    result = {**source_decision, "action": "STARTER", "allocation_usd": 6.0,
              "shares": round(6.0 / price, 8), "risk_usd": round(6.0 * downside, 4), "position_pct": 600.0 / equity,
              "entry_strategy": identity, "strategy_approvals": [identity], "entry_strategy_selection": VERSION,
              "rebound_pilot": {**packet, "original_pm_action": baseline["action"]},
              "rebound_entry_policy": {"version": VERSION, "source_strategy_id": sid, "baseline_source_pm": baseline, "amount_usd": 6.0,
                                       "day2_rebound_authorized": sid == "lottery_day2_continuation" and packet.get("day2_rebounds_enabled") is True},
              "ratchet_plan": pm._ratchet_plan("STARTER", price, target, stop, source_decision["upside_pct"],
                                                source_decision["risk_reward"], source_decision["signals"], no_capped_tp=True),
              "lifecycle_plan": strategy_lifecycle.plan_for(source, action="STARTER", regime=regime),
              "reasons": [f"Explicit {VERSION} approval; old PM score/signal-count requirements replaced by frozen rebound conditions"],
              "cautions": ["Experimental live entry policy; historical rebound profit is not a validated forecast"]}
    allowed, why = public_execution._day2_entry_gate(result)
    if not allowed:
        return None, why
    return result, None


def authorized_day2_rebound(row, entry):
    """Only the scoped rebound approval may replace ordinary Day-2 criteria.

    Configuration/window/quote authority is re-read by validate_submission
    before any order intent. A label alone never enables this exception.
    """
    authorization = row.get("rebound_entry_policy") or {}
    packet = row.get("rebound_pilot") or {}
    sid = "lottery_day2_continuation"
    if not entry or entry.get("strategy_id") != sid or entry.get("approval_policy") != VERSION:
        return False
    if authorization.get("version") != VERSION or authorization.get("source_strategy_id") != sid or authorization.get("day2_rebound_authorized") is not True:
        return False
    if packet.get("pilot_id") != pilot.PILOT_ID or packet.get("day2_rebounds_enabled") is not True or row.get("action") != "STARTER" or number(row.get("allocation_usd")) != 6:
        return False
    for item in packet.get("qualifying_evidence") or []:
        rebound = (item.get("protocol") or {}).get("first_rebound") or {}
        conditions = rebound.get("conditions") or {}
        prior5 = number(conditions.get("prior5_return_pct"))
        previous, price = number(item.get("prior_close")), number(row.get("price"))
        if item.get("strategy_id") == sid and rebound.get("matched") is True and conditions.get("first_retained_strategy_sighting") is True and prior5 is not None and prior5 <= -10 and previous is not None and previous > 0 and price is not None and price >= previous * 1.05:
            return True
    return False


async def validate_submission(row, price, *, cycle_id, now=None):
    """Revalidate just before the buy intent; a disabled pilot cannot keep buying."""
    now = now or datetime.now(timezone.utc)
    authorization = row.get("rebound_entry_policy") or {}
    packet = row.get("rebound_pilot") or {}
    cfg = await get_db().bot_state.find_one({"_id": "rebound_live_pilot"}, {"_id": 0}) or {}
    if number(row.get("allocation_usd")) != 6.0 or row.get("action") != "STARTER":
        return False, "rebound_requires_exact_6_usd_starter"
    if authorization.get("version") != VERSION or not pilot.active(cfg, now) or cfg.get("buying_policy_enabled") is not True or cfg.get("buying_policy_version") != VERSION:
        return False, "rebound_buying_policy_inactive"
    if authorization.get("source_strategy_id") == "lottery_day2_continuation":
        from .public_execution import _independent_entry_strategy
        if cfg.get("day2_rebounds_enabled") is not True or not authorized_day2_rebound(row, _independent_entry_strategy(row)):
            return False, "day2_rebound_pilot_not_authorized"
    if not cycle_id or packet.get("cycle_id") != cycle_id:
        return False, "rebound_source_cycle_mismatch"
    from .discovery_evidence import timestamp
    classified = timestamp(packet.get("classified_at"))
    if classified is None or not 0 <= (now - classified).total_seconds() <= 1200:
        return False, "rebound_approval_expired"
    final = pilot.at_submission(packet, price, now=now)
    if authorization.get("source_strategy_id") not in final.get("qualifying_strategies", []):
        return False, "rebound_conditions_no_longer_met"
    return True, None
