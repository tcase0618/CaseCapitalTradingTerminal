"""Offline, train-selected strategy proposals. No live-policy write authority."""
from collections import defaultdict
from datetime import datetime
import math
import random
from statistics import mean


def numeric(value):
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError): return None


def moment(value): return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def summary(values):
    return {"n": len(values), "wins": sum(v > 0 for v in values),
            "win_rate_pct": 100 * sum(v > 0 for v in values) / len(values) if values else None,
            "pnl": sum(values), "mean_pnl": mean(values) if values else None}


def cluster_ci(rows, deltas, key):
    clusters = defaultdict(float)
    for row, delta in zip(rows, deltas): clusters[row[key]] += delta
    values = list(clusters.values())
    if not values: return None
    rng = random.Random(20261211)
    samples = sorted(sum(rng.choices(values, k=len(values))) for _ in range(2000))
    return {"clusters": len(values), "sum_delta_95": [samples[50], samples[1949]]}


def review(features, policy_rows, catalog=()):
    """Use the same mature, nonoverlapping episodes for every candidate policy.

    Policy P/L uses the study's modeled fill/fees plus explicit 100/250bp stress.
    Never infer intraday ratchets from daily bars or treat a proxy SPY mark as
    an exact matched benchmark. Missing relative strength preserves the trade.
    """
    features = [dict(r) for r in features]
    by_episode = {r["episode_id"]: r for r in features}
    policies = defaultdict(dict)
    for row in policy_rows:
        if row["episode_id"] not in by_episode: continue
        if numeric(row.get("pnl_100bps")) is None: continue
        policies[row["episode_id"]][row["policy"]] = dict(row)
    names = sorted({p for group in policies.values() for p in group})
    strategies = sorted(set(catalog) | {str(r.get("strategy_id") or "UNATTRIBUTED") for r in features})
    reports = []
    for strategy in strategies:
        source = [r for r in features if r.get("strategy_id") == strategy]
        actual = [r for r in source if r.get("status") == "CLOSED" and numeric(r.get("realized_pnl")) is not None]
        source = sorted(source, key=lambda r: (r["entry_at_utc"], r["episode_id"]))
        common, excluded, ends = [], defaultdict(int), {}
        for row in source:
            group = policies.get(row["episode_id"], {})
            if not names or set(group) != set(names): excluded["missing_common_mature_policy_window"] += 1; continue
            splits = {p.get("train_test") for p in group.values()}
            if len(splits) != 1 or not splits.issubset({"train", "test"}):
                excluded["cross_split_policy_window"] += 1; continue
            end = max(moment(p["end_at"]) for p in group.values())
            start = moment(row["entry_at_utc"])
            if row["ticker"] in ends and start <= ends[row["ticker"]]:
                excluded["overlapping_same_ticker_window"] += 1; continue
            ends[row["ticker"]] = end
            common.append({**row, "split": next(iter(splits)), "entry_day": row["entry_at_utc"][:10]})
        train = [r for r in common if r["split"] == "train"]
        test = [r for r in common if r["split"] == "test"]
        candidates = []
        for policy in names:
            def values(rows, field="pnl_100bps"):
                return [numeric(policies[r["episode_id"]][policy][field]) for r in rows]
            tr, te = values(train), values(test)
            stress = [numeric(policies[r["episode_id"]][policy]["pnl"]) - numeric(policies[r["episode_id"]][policy]["buy_gross"]) * .025 for r in test]
            delta = [p - numeric(r["realized_pnl"]) for r, p in zip(test, te) if numeric(r.get("realized_pnl")) is not None]
            delta_rows = [r for r in test if numeric(r.get("realized_pnl")) is not None]
            exact_spy = policy.startswith("next_open_")
            alpha = [numeric(policies[r["episode_id"]][policy]["paired_dollar_excess"]) for r in test] if exact_spy else []
            candidates.append({"policy": policy, "train_net_100bps": summary(tr), "test_net_100bps": summary(te),
                               "test_net_250bps": summary(stress), "test_spy_paired_dollar_excess": summary(alpha) if exact_spy else None,
                               "test_day_cluster_advantage_vs_actual": cluster_ci(delta_rows, delta, "entry_day"),
                               "test_ticker_cluster_advantage_vs_actual": cluster_ci(delta_rows, delta, "ticker")})
        selected = max(candidates, key=lambda r: (r["train_net_100bps"]["pnl"], r["policy"])) if train else None
        reasons = ["daily_candles_cannot_validate_live_intraday_ratchet_fills", "holdout_already_inspected_requires_forward_confirmation"]
        if len(train) < 30: reasons.append("fewer_than_30_nonoverlapping_training_episodes")
        if len(test) < 20: reasons.append("fewer_than_20_nonoverlapping_test_episodes")
        if selected and selected["train_net_100bps"]["pnl"] <= 0: reasons.append("training_return_not_positive_after_cost_stress")
        if selected and selected["test_net_100bps"]["pnl"] <= 0: reasons.append("test_return_not_positive_after_cost_stress")
        if selected:
            for key in ("test_day_cluster_advantage_vs_actual", "test_ticker_cluster_advantage_vs_actual"):
                ci = selected[key]
                if not ci or ci["sum_delta_95"][0] <= 0: reasons.append(key + "_not_established")
        entry_review = {}
        for split in ("train", "test"):
            rows = [r for r in actual if r.get("train_test") == split]
            kept = [r for r in rows if numeric(r.get("relative5_pct")) is None or numeric(r.get("relative5_pct")) > 0]
            entry_review[split] = {"baseline": summary([numeric(r["realized_pnl"]) for r in rows]),
                                   "relative_strength_positive_or_unknown": summary([numeric(r["realized_pnl"]) for r in kept]),
                                   "unknown_features_preserved": sum(numeric(r.get("relative5_pct")) is None for r in rows)}
        reports.append({"strategy_id": strategy, "actual_record": summary([numeric(r["realized_pnl"]) for r in actual]),
                        "common_train_episodes": len(train), "common_test_episodes": len(test), "exclusions": dict(excluded),
                        "candidate_trials": len(candidates), "train_selected_shadow_policy": selected,
                        "relative_strength_review": entry_review, "live_promotion": "NOT_ELIGIBLE", "reasons": reasons,
                        "mode": "SHADOW_ONLY", "execution_effect": "none"})
    return {"version": "broker-reconciled-strategy-review-v1", "strategy_reviews": reports,
            "automatic_promotion": False, "execution_effect": "none", "policy_space": names,
            "limitations": ["Retrospective selected/filled-trade sample, not the entire discovery universe.",
                            "Portfolio cash contention and replacement opportunities are not simulated.",
                            "No optimal strategy or guaranteed future gains can be established from this sample."]}
