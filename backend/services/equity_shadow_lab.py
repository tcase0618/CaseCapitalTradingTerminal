"""Forward equity experiments. No execution, scoring-weight or promotion authority."""
from __future__ import annotations

import asyncio
import hashlib
import math
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any

from .db import get_db

VERSION = "equity-shadow-v1"
HORIZONS = (1, 3, 5, 10)
COST_BPS = (25, 100, 250)
MIN_BIN_SAMPLES = 30
MIN_BIN_ENTRY_DAYS = 10
MIN_BIN_TICKERS = 5
# Conservative overlap families, not a claim of statistical independence.
GROUPS = {
    "ATTENTION": "attention", "YAHOO_TRENDING": "attention",
    "OPTION_MOMENTUM": "momentum", "MOMENTUM_STACK": "momentum",
    "RVOL_CONFIRM": "volume", "RVOL": "volume", "VOLUME": "volume",
    "CONTRACT_SURGE": "government_contract", "NEW_WINNER": "government_contract",
    "UNUSUAL_FLOW": "options_flow", "CALL_SWEEP": "options_flow",
    "HIGH_SHORT_INTEREST": "short_interest", "INSIDER_CLUSTER_BUY": "insider",
    "GAP/SURGE": "price_move", "PEAD_BEARISH_CONFIRMED": "earnings_direction",
}
CONTEXT_LABELS = {"UPCOMING_EARNINGS", "SHORT", "ROTATION"}


def number(value: Any) -> float | None:
    try:
        result = float(value)
        return result if math.isfinite(result) and not isinstance(value, bool) else None
    except (ValueError, TypeError):
        return None


def timestamp(value: Any) -> datetime:
    result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("aware_timestamp_required")
    return result.astimezone(timezone.utc)


def evidence_audit(row: dict) -> dict:
    labels = sorted({str(s).strip().upper() for s in row.get("signals") or [] if str(s).strip()})
    grouped: dict[str, list[str]] = defaultdict(list)
    unknown = []
    context = []
    for label in labels:
        if label in GROUPS:
            grouped[GROUPS[label]].append(label)
        elif label in CONTEXT_LABELS or label.startswith(("LOTTERY_", "STRATEGY_")):
            context.append(label)
        else:
            unknown.append(label)
    score = number(row.get("pm_score"))
    original_component = number((row.get("score_breakdown") or {}).get("signal_component"))
    shadow_component = min(30.0, len(grouped) * 7.5)
    adjusted = round(max(0.0, min(100.0, score - original_component + shadow_component)), 2) if score is not None and original_component is not None else None
    return {"raw_label_count": len(labels), "labels": labels, "overlap_families": dict(grouped),
            "shadow_signal_component": shadow_component, "shadow_overlap_adjusted_points": adjusted,
            "shadow_points_are_probability": False,
            "overlapping_labels": {k: v for k, v in grouped.items() if len(v) > 1},
            "evidence_family_count": len(grouped), "context_labels": context, "unclassified_labels": unknown,
            "independence_verified": False,
            "direction_conflicts": [label for label in labels if "BEARISH" in label],
            "learning_points": number((row.get("score_breakdown") or {}).get("learning_component")),
            "live_score_changed": False}


def strategy_ids(row: dict) -> list[str]:
    values = {str(view.get("screener_id") or view.get("strategy_id") or "").strip()
              for view in row.get("strategy_views") or [] if isinstance(view, dict)}
    values.add(str(row.get("strategy_id") or row.get("screener_id") or row.get("source_scan") or "CORE").strip())
    return sorted({"CORE" if value.upper() == "CORE" else value.lower() for value in values if value})


def score_bin(score: Any) -> int | None:
    value = number(score)
    return min(9, int(value // 10)) if value is not None and 0 <= value <= 100 else None


def calibration_key(strategy: str, action: str, bucket: int, variant: str = "raw") -> str:
    stratum = "APPROVED" if action in {"STARTER", "ACCUMULATE"} else "NOT_APPROVED"
    return f"{strategy}|{stratum}|{variant}|{bucket}"


def calibration_for(row: dict, strategy: str, report: dict, now: datetime, *, variant: str = "raw") -> dict:
    result = {"status": "INSUFFICIENT_DATA", "probability": None, "execution_effect": "none",
              "target": "next_CORE_open_to_3_session_close_net_100bps_positive", "score_is_probability": False}
    bucket = score_bin(row.get("pm_score") if variant == "raw" else evidence_audit(row)["shadow_overlap_adjusted_points"])
    try:
        if timestamp(report["generated_at"]) >= now:
            return result
    except (ValueError, TypeError, KeyError):
        return result
    model = (report.get("calibration") or {}).get(calibration_key(strategy, str(row.get("action") or ""), bucket, variant))
    if bucket is None or not model or model.get("status") != "SHADOW_ESTIMATE":
        return result
    return {**result, "status": "SHADOW_ESTIMATE", "probability": model["smoothed_win_probability"],
            "wilson95": model["wilson95"], "samples": model["samples"], "trained_at": report["generated_at"],
            "warning": "Not a live recommendation or validated probability; forward evaluation required."}


async def capture(rows: list[dict], *, cycle_id: str, origin: str = "PM") -> dict:
    """One frozen first sighting per ticker/strategy/UTC day, after live execution."""
    now = datetime.now(timezone.utc)
    db = get_db()
    report = await db.bot_state.find_one({"_id": "equity_shadow_lab"}, {"_id": 0}) or {}
    from . import watch_policy_review
    try:
        watch_review = await asyncio.wait_for(watch_policy_review.latest(), timeout=0.5)
    except Exception:
        watch_review = {}
    count = 0
    try:
        cohort_seed = await db.bot_state.find_one({"_id":"strategy_cohort_first_seen_seed"},{"_id":0}) or {}
    except Exception:
        cohort_seed = {}
    for row in rows[:2000]:
        ticker = str(row.get("ticker") or "").strip().upper()
        if not ticker or str(row.get("direction") or "BULLISH").upper() in {"BEARISH", "SHORT", "PUT"}:
            continue
        for strategy in strategy_ids(row):
            if origin == "DISCOVERY" and strategy.startswith("options_"):
                continue
            identity = hashlib.sha256(f"{VERSION}|{now.date()}|{strategy}|{ticker}".encode()).hexdigest()[:28]
            doc = {"_id": identity, "observation_id": identity, "version": VERSION, "ticker": ticker,
                   "strategy_id": strategy, "cycle_id": cycle_id, "observed_at": now.isoformat(),
                   "action": str(row.get("action") or "WATCH").upper(), "pm_score": number(row.get("pm_score")),
                   "score_scope": "merged_PM_row_not_strategy_specific_probability",
                   "case_score": number(row.get("case_score")), "evidence_audit": evidence_audit(row),
                   "calibration_at_observation": calibration_for(row, strategy, report, now),
                   "overlap_calibration_at_observation": calibration_for(row, strategy, report, now, variant="overlap_adjusted"),
                   "lifecycle_plan": row.get("lifecycle_plan") or {}, "status": "PENDING_ENROLLMENT",
                   "research_only": True, "execution_effect": "none", "automatic_promotion": False}
            from . import strategy_cohort_review
            doc['origin'] = origin
            first_sighting = None
            if cohort_seed.get('complete') is True:
                try:
                    first_key = hashlib.sha256(f"{strategy}|{ticker}".encode()).hexdigest()[:32]
                    first = await db.strategy_first_seen.find_one({'_id':first_key},{'_id':0}) or {}
                    if first:
                        first_sighting = first.get('first_cycle_id') == cycle_id
                except Exception:
                    pass
            doc['scan_mark'] = number(row.get('price'))
            doc['strategy_cohort_protocol'] = strategy_cohort_review.snapshot(row, strategy, first_strategy_sighting=first_sighting)
            if origin == 'DISCOVERY':
                doc['action'] = 'DISCOVERED_RESEARCH'
                doc['score_scope'] = 'discovery_not_a_PM_approval'
            doc['watch_policy_snapshot'] = watch_policy_review.snapshot(row,strategy,watch_review,now)
            await db.equity_shadow_observations.update_one({"_id": identity}, {"$setOnInsert": doc}, upsert=True)
            count += 1
    return {"mode": "SHADOW_ONLY", "observations_considered": count, "execution_effect": "none", "origin": origin, "truncated_rows": max(0,len(rows)-2000)}


def calendar_sessions(now: datetime) -> list[dict]:
    import exchange_calendars as xcals
    calendar = xcals.get_calendar("XNYS", start=(now - timedelta(days=100)).date().isoformat(),
                                 end=(now + timedelta(days=70)).date().isoformat())
    return [{"day": str(day.date()), "open": row["open"].to_pydatetime(), "close": row["close"].to_pydatetime()}
            for day, row in calendar.schedule.iterrows()]


def daily_book(payload: dict, sessions: list[dict], now: datetime) -> dict:
    by_day = {s["day"]: s for s in sessions}
    book = {}
    duplicates = set()
    for row in (payload.get("regularMarket") or {}).get("bars") or []:
        day = str(row.get("timestamp") or "")[:10]
        session = by_day.get(day)
        values = {key: number(row.get(key)) for key in ("open", "high", "low", "close")}
        if not session or session["close"] > now or any(v is None or v <= 0 for v in values.values()):
            continue
        if not values["low"] <= min(values["open"], values["close"]) <= max(values["open"], values["close"]) <= values["high"]:
            continue
        if day in book:
            duplicates.add(day)
        book[day] = values
    for day in duplicates:
        book.pop(day, None)
    return book


def relative_strength(stock: dict, spy: dict, sessions: list[dict], observed_at: datetime) -> dict:
    days = [s["day"] for s in sessions if s["close"] < observed_at][-6:]
    if len(days) != 6 or any(day not in stock or day not in spy for day in days):
        return {"status": "UNAVAILABLE", "excess5_pct": None, "shadow_include": None}
    excess = (stock[days[-1]]["close"] / stock[days[0]]["close"] - spy[days[-1]]["close"] / spy[days[0]]["close"]) * 100
    return {"status": "AVAILABLE", "excess5_pct": round(excess, 6), "shadow_include": excess > 0,
            "window": days, "source": "Public_completed_daily_bars", "rule": "relative5_gt_0"}


def resolve(observation: dict, stock: dict, spy: dict, sessions: list[dict], now: datetime) -> list[dict]:
    """Same entry and horizon for baseline, RS challenger and ratchet challenger."""
    from research.equity_policy_comparison import reconstructed_stop
    start = timestamp(observation["entry_at"])
    selected = [s for s in sessions if s["open"] >= start][:max(HORIZONS)]
    results = []
    for horizon in HORIZONS:
        window = selected[:horizon]
        if len(window) != horizon or window[-1]["close"] > now:
            continue
        if any(s["day"] not in stock or s["day"] not in spy for s in window):
            continue
        entry = stock[window[0]["day"]]["open"]
        spy_entry = spy[window[0]["day"]]["open"]
        baseline = stock[window[-1]["day"]]["close"] / entry - 1
        benchmark = spy[window[-1]["day"]]["close"] / spy_entry - 1
        peak = entry
        stop = entry * .9
        exit_price = None
        exit_day = window[-1]["day"]
        for session in window:
            bar = stock[session["day"]]
            if bar["open"] <= stop:
                exit_price, exit_day = bar["open"], session["day"]
                break
            if bar["low"] <= stop:
                exit_price, exit_day = stop, session["day"]
                break
            peak = max(peak, bar["high"])
            stop = reconstructed_stop(entry, peak, stop)["active_stop"]
        if exit_price is None:
            exit_price = stock[window[-1]["day"]]["close"]
        rs = observation["relative_strength"].get("shadow_include")
        gross = {"time_exit": baseline, "daily_ratchet": exit_price / entry - 1}
        results.append({"horizon_sessions": horizon, "entry_price": entry, "entry_day": window[0]["day"],
                        "window_end_at": window[-1]["close"].isoformat(), "exit_day": exit_day,
                        "resolved_at": now.isoformat(), "benchmark_gross_pct": benchmark * 100,
                        "returns": {name: {str(cost): round((value - cost / 10000) * 100, 6) for cost in COST_BPS}
                                    for name, value in gross.items()},
                        "rs_challenger_included": rs, "rs_unknown_retained": rs is None,
                        "benchmark_net_pct": {str(cost): round((benchmark - cost / 10000) * 100, 6) for cost in COST_BPS},
                        "source": "Public_daily_OHLC", "modeled_not_filled": True,
                        "intraday_ratchet_reproduced": False, "adjustment_consistency_independently_verified": False})
    return results


def report(observations: list[dict], now: datetime) -> dict:
    """Use nonoverlapping ten-session episodes per ticker/strategy for metrics."""
    groups = defaultdict(list)
    for row in observations:
        outcomes = [o for o in row.get("outcomes") or [] if timestamp(o["window_end_at"]) <= now and timestamp(o["resolved_at"]) <= now]
        if any(o.get("horizon_sessions") == 10 for o in outcomes):
            groups[(row["strategy_id"], row["ticker"])].append({**row, "outcomes": outcomes})
    independent = []
    for rows in groups.values():
        previous_end = None
        for row in sorted(rows, key=lambda r: r["entry_at"]):
            if previous_end and timestamp(row["entry_at"]) <= previous_end:
                continue
            independent.append(row)
            previous_end = timestamp(next(o for o in row["outcomes"] if o["horizon_sessions"] == 10)["window_end_at"])
    bins = defaultdict(list)
    scorecards = defaultdict(list)
    for row in independent:
        for outcome in row["outcomes"]:
            horizon = outcome["horizon_sessions"]
            stratum = "APPROVED" if row["action"] in {"STARTER", "ACCUMULATE"} else "NOT_APPROVED"
            scorecards[(row["strategy_id"], horizon, stratum)].append((row, outcome))
            if horizon == 3:
                for variant, score in [("raw", row.get("pm_score")), ("overlap_adjusted", (row.get("evidence_audit") or {}).get("shadow_overlap_adjusted_points"))]:
                    bucket = score_bin(score)
                    if bucket is not None:
                        bins[calibration_key(row["strategy_id"], row["action"], bucket, variant)].append((row, outcome))
    calibration = {}
    for key, samples in bins.items():
        n = len(samples)
        wins = sum(o["returns"]["time_exit"]["100"] > 0 for _, o in samples)
        p = wins / n
        entry_days = len({o["entry_day"] for _, o in samples})
        tickers = len({r["ticker"] for r, _ in samples})
        z = 1.96
        center = (p + z*z/(2*n)) / (1 + z*z/n)
        radius = z * math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
        calibration[key] = {"samples": n, "wins": wins, "observed_win_rate": p,
                            "smoothed_win_probability": (wins + 1)/(n + 2), "wilson95": [center-radius, center+radius],
                            "distinct_entry_days": entry_days, "distinct_tickers": tickers,
                            "interval_basis": "descriptive_binomial_not_cluster_adjusted",
                            "status": "SHADOW_ESTIMATE" if n >= MIN_BIN_SAMPLES and entry_days >= MIN_BIN_ENTRY_DAYS and tickers >= MIN_BIN_TICKERS else "INSUFFICIENT_DATA"}
    forward = defaultdict(list)
    for row in independent:
        three = next((o for o in row["outcomes"] if o["horizon_sessions"] == 3), None)
        if not three:
            continue
        for field in ("calibration_at_observation", "overlap_calibration_at_observation"):
            saved = row.get(field) or {}
            probability = number(saved.get("probability"))
            if saved.get("status") == "SHADOW_ESTIMATE" and probability is not None:
                forward[(row["strategy_id"], field)].append((probability, float(three["returns"]["time_exit"]["100"] > 0)))
    calibration_evaluation = [{"strategy_id": strategy, "prediction": field, "samples": len(values),
                               "brier_score": sum((p-y)**2 for p, y in values)/len(values),
                               "mean_predicted_probability": sum(p for p, _ in values)/len(values),
                               "observed_win_rate": sum(y for _, y in values)/len(values)}
                              for (strategy, field), values in sorted(forward.items())]
    cards = []
    for (strategy, horizon, stratum), samples in sorted(scorecards.items()):
        baseline = [o["returns"]["time_exit"]["100"] for _, o in samples]
        ratchet = [o["returns"]["daily_ratchet"]["100"] for _, o in samples]
        rs_values = [value if o.get("rs_challenger_included") is not False else 0.0
                     for value, (_, o) in zip(baseline, samples)]
        rs_ratchet = [value if o.get("rs_challenger_included") is not False else 0.0
                      for value, (_, o) in zip(ratchet, samples)]
        sensitivity = {str(cost): {name: sum(o["returns"][name][str(cost)] for _, o in samples)/len(samples)
                                  for name in ("time_exit", "daily_ratchet")} for cost in COST_BPS
                       if all(str(cost) in o["returns"]["time_exit"] and str(cost) in o["returns"]["daily_ratchet"] for _, o in samples)}
        cards.append({"strategy_id": strategy, "horizon_sessions": horizon, "selection_population": stratum, "episodes": len(samples),
                      "baseline_mean_net_pct": sum(baseline)/len(samples),
                      "daily_ratchet_mean_net_pct": sum(ratchet)/len(samples),
                      "relative_strength_mean_per_opportunity_pct": sum(rs_values)/len(samples),
                      "relative_strength_ratchet_mean_per_opportunity_pct": sum(rs_ratchet)/len(samples),
                      "modeled_cost_sensitivity": sensitivity,
                      "rs_rejected": sum(o.get("rs_challenger_included") is False for _, o in samples),
                      "rs_unknown_retained": sum(o.get("rs_challenger_included") is None for _, o in samples),
                      "mean_matched_spy_net_pct": sum(o["benchmark_net_pct"]["100"] for _, o in samples)/len(samples),
                      "distinct_tickers": len({r["ticker"] for r, _ in samples}),
                      "distinct_entry_days": len({o["entry_day"] for _, o in samples})})
    from .strategy_lifecycle import CONTRACTS
    from .strategy_ideology import STRATEGIES
    strategies = sorted(set(CONTRACTS) | set(STRATEGIES) | {r["strategy_id"] for r in observations})
    from .watch_policy_review import forward_cards
    from .strategy_cohort_review import forward_cards as cohort_cards
    return {"version": VERSION, "mode": "SHADOW_ONLY", "generated_at": now.isoformat(),
            "watch_policy_forward_scorecards": forward_cards(independent),
            "strategy_case_scorecards": cohort_cards(independent),
            "execution_effect": "none", "automatic_promotion": False, "raw_observations": len(observations),
            "nonoverlapping_mature_episodes": len(independent), "minimum_calibration_bin_samples": MIN_BIN_SAMPLES,
            "calibration": calibration, "forward_calibration_evaluation": calibration_evaluation, "strategy_scorecards": cards,
            "strategy_coverage": [{"strategy_id": strategy,
                                   "observations": sum(r["strategy_id"] == strategy for r in observations),
                                   "mature_episodes": sum(r["strategy_id"] == strategy for r in independent)} for strategy in strategies],
            "recent_evidence": [{key: r.get(key) for key in ("ticker", "strategy_id", "observed_at", "pm_score", "evidence_audit", "calibration_at_observation", "status")}
                                for r in sorted(observations, key=lambda r: r["observed_at"], reverse=True)[:20]],
            "limitations": ["Ten-session common maturity and overlap purging reduce sample size.",
                            "Repeated ticker/date clusters across strategies are still correlated.",
                            "Daily prior-session ratchets are not an executable intraday replay.",
                            "Raw PM points are not probabilities. No automatic weight or gate changes."]}


async def run(*, limit: int = 60) -> dict:
    """Bounded off-execution research worker; Public is the sole price source."""
    from . import public_api
    now = datetime.now(timezone.utc)
    sessions = calendar_sessions(now)
    db = get_db()
    pending = await db.equity_shadow_observations.find({"$or": [
        {"status": "PENDING_ENROLLMENT", "$or": [{"next_review_at": {"$exists": False}}, {"next_review_at": {"$lte": now.isoformat()}}]},
        {"status": "ENROLLED", "next_review_at": {"$lte": now.isoformat()}},
    ]}, {"_id": 0}).sort("observed_at", 1).to_list(min(200, max(1, limit)))
    # Cap provider work per pass; the minute protection lane is higher priority.
    symbols = list(dict.fromkeys(r["ticker"] for r in pending))[:12]
    pending = [r for r in pending if r["ticker"] in symbols]
    cache = {}
    errors = []
    async with public_api.PublicAPIClient(use_sdk=False) as client:
        for ticker in sorted(set(symbols) | ({"SPY"} if pending else set())):
            try:
                payload = await asyncio.wait_for(client._get(
                    f"/userapigateway/historicdata/EQUITY/{ticker}/YEAR/ONE_DAY", tradingSessionToggle="REGULAR_HOURS"), timeout=5)
                cache[ticker] = daily_book(payload, sessions, now)
            except Exception as exc:
                errors.append({"ticker": ticker, "error_type": type(exc).__name__})
    for row in pending:
        stock, spy = cache.get(row["ticker"]), cache.get("SPY")
        if not stock or not spy:
            await db.equity_shadow_observations.update_one({"_id": row["observation_id"]}, {"$set": {
                "next_review_at": (now + timedelta(hours=6)).isoformat(), "coverage_status": "PUBLIC_BARS_UNAVAILABLE"}})
            continue
        if row["status"] == "PENDING_ENROLLMENT":
            # Freeze the actual availability time before the hypothetical
            # entry, not an older scan timestamp chosen with hindsight.
            frozen_at = datetime.now(timezone.utc)
            entry = next((s for s in sessions if s["open"] > frozen_at), None)
            if not entry:
                continue
            update = {"entry_at": entry["open"].isoformat(), "enrolled_at": frozen_at.isoformat(),
                      "next_review_at": entry["close"].isoformat(),
                      "relative_strength": relative_strength(stock, spy, sessions, timestamp(row["observed_at"])),
                      "status": "ENROLLED", "experiment": {"horizons": list(HORIZONS), "cost_bps": list(COST_BPS),
                                                              "entry": "next_CORE_open_after_feature_enrollment", "no_live_promotion": True}}
            from . import strategy_cohort_review
            prior_days = [s['day']for s in sessions if s['close'] < timestamp(row['observed_at'])][-6:]
            features = {}
            if len(prior_days)==6 and all(day in stock for day in prior_days):
                features = {'prior_close':stock[prior_days[-1]]['close'],
                            'prior5_return_pct':(stock[prior_days[-1]]['close']/stock[prior_days[0]]['close']-1)*100}
            first_flag = (((row.get('strategy_cohort_protocol')or{}).get('first_rebound')or{}).get('conditions')or{}).get('first_retained_strategy_sighting')
            update['strategy_cohort_enrollment_protocol'] = strategy_cohort_review.snapshot(
                {'price':row.get('scan_mark'),'discovery_evidence':features},row['strategy_id'],first_strategy_sighting=first_flag)
            update['strategy_cohort_enrollment_protocol']['feature_available_at'] = frozen_at.isoformat()
            if row.get('watch_policy_snapshot'):
                from .watch_policy_review import decide
                update['watch_policy_decision'] = decide(row['watch_policy_snapshot'],update['relative_strength'])
            await db.equity_shadow_observations.update_one({"_id": row["observation_id"], "status": "PENDING_ENROLLMENT"}, {"$set": update})
            continue
        outcomes = resolve(row, stock, spy, sessions, now)
        existing = {o["horizon_sessions"]: o for o in row.get("outcomes") or []}
        for outcome in outcomes:
            existing.setdefault(outcome["horizon_sessions"], outcome)
        if len(existing) > len(row.get("outcomes") or []):
            future = [s for s in sessions if s["open"] >= timestamp(row["entry_at"])]
            unresolved = [h for h in HORIZONS if h not in existing]
            next_review = future[min(unresolved)-1]["close"] if unresolved and len(future) >= min(unresolved) else now + timedelta(days=1)
            await db.equity_shadow_observations.update_one({"_id": row["observation_id"]}, {"$set": {
                "outcomes": list(existing.values()), "next_review_at": next_review.isoformat(),
                "status": "RESOLVED" if len(existing) == len(HORIZONS) else "ENROLLED"}})
        else:
            await db.equity_shadow_observations.update_one({"_id": row["observation_id"]}, {"$set": {
                "next_review_at": (now + timedelta(hours=6)).isoformat(), "coverage_status": "WAITING_FOR_COMPLETE_WINDOW"}})
    observations = await db.equity_shadow_observations.find({}, {"_id": 0}).sort("observed_at", -1).to_list(5001)
    result = report(observations[:5000], now)
    result["report_window_truncated"] = len(observations) > 5000
    result["report_window"] = "latest_5000_observations_not_entire_history"
    result["provider_errors"] = errors
    await db.bot_state.update_one({"_id": "equity_shadow_lab"}, {"$set": result}, upsert=True)
    return result


async def latest() -> dict:
    result = await get_db().bot_state.find_one({"_id": "equity_shadow_lab"}, {"_id": 0})
    return result or {"version": VERSION, "mode": "SHADOW_ONLY", "execution_effect": "none",
                      "automatic_promotion": False, "status": "AWAITING_FORWARD_DATA", "strategy_scorecards": [], "calibration": {}}
