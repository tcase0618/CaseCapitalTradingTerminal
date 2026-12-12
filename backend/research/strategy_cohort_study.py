"""Independent per-strategy equity case studies; no live promotion authority."""

from collections import defaultdict
from statistics import mean, median

from .discovery_strategy_outcomes import analyze, stamp

VERSION = "equity-strategy-case-studies-v1"


def metrics(rows, cost_pct=1):
    if not rows:
        return {
            "n": 0,
            "wins": 0,
            "losses": 0,
            "mean_net_pct": None,
            "net_dollars_at_6": None,
            "win_rate_pct": None,
            "mean_alpha_pct": None,
            "without_best_mean_pct": None,
        }
    values = [r["gross_pct"] - cost_pct for r in rows]
    return {
        "n": len(rows),
        "wins": sum(v > 0 for v in values),
        "losses": sum(v < 0 for v in values),
        "flat": sum(v == 0 for v in values),
        "mean_net_pct": mean(values),
        "median_net_pct": median(values),
        "net_dollars_at_6": sum(values) * 0.06,
        "win_rate_pct": sum(v > 0 for v in values) / len(values) * 100,
        "mean_spy_net_pct": mean(r["spy_gross_pct"] - cost_pct for r in rows),
        "mean_alpha_pct": mean(r["gross_pct"] - r["spy_gross_pct"] for r in rows),
        "without_best_mean_pct": mean(sorted(values)[:-1]) if len(values) > 1 else None,
        "entry_days": len({r["entry_day"] for r in rows}),
        "tickers": len({r["ticker"] for r in rows}),
    }


def study(discoveries, books, sessions, asof, catalog):
    base = analyze(discoveries, books, sessions, asof)
    grouped = defaultdict(list)
    seed = []
    for row in base["rows"]:
        seed.append({k: row[k] for k in ["strategy_id", "ticker", "observed_at"]})
        grouped[row["strategy_id"]].append(row)
    reports = {}
    train_end = stamp("2026-11-01T00:00:00Z")
    test_start = stamp("2026-11-21T00:00:00Z")
    for sid in sorted(set(catalog) | set(grouped)):
        rows = grouped[sid]
        by_hold = {}
        first_rebound = []
        unknown = 0
        peaks = []
        for hold in (1, 3, 5, 10):
            included = []
            for r in rows:
                o = r["outcomes"][str(hold)]
                if o.get("next_open_net_pct") is None or o.get("basis_flags"):
                    continue
                at = stamp(r["observed_at"])
                future = [s for s in sessions if s["open"] > at][:hold]
                if len(future) != hold or any(
                    s["day"] not in books.get("SPY", {}) for s in future
                ):
                    continue
                entry = future[0]
                end = future[-1]
                spy = books["SPY"]
                split = (
                    "train"
                    if end["close"] < train_end
                    else (
                        "validation"
                        if entry["open"] >= train_end and end["close"] < test_start
                        else "test" if entry["open"] >= test_start else "purged"
                    )
                )
                item = {
                    "ticker": r["ticker"],
                    "entry_day": entry["day"],
                    "observed_at": r["observed_at"],
                    "split": split,
                    "gross_pct": o["next_open_net_pct"] + 1,
                    "spy_gross_pct": (
                        spy[end["day"]]["close"] / spy[entry["day"]]["open"] - 1
                    )
                    * 100,
                }
                included.append(item)
                if hold != 5:
                    continue
                prior = [s["day"] for s in sessions if s["close"] < at][-6:]
                book = books.get(r["ticker"], {})
                mark = r.get("entry_mark")
                if len(prior) != 6 or any(d not in book for d in prior) or not mark:
                    unknown += 1
                else:
                    prior5 = (
                        book[prior[-1]]["close"] / book[prior[0]]["close"] - 1
                    ) * 100
                    extension = (mark / book[prior[-1]]["close"] - 1) * 100
                    if prior5 <= -10 and extension >= 5:
                        first_rebound.append(item)
                peak = max(book[s["day"]]["high"] for s in future)
                peaks.append((0.95 * peak / o["next_open_entry"] - 1) * 100 - 1)
            by_hold[str(hold)] = {
                split: metrics([r for r in included if r["split"] == split])
                for split in ("train", "validation", "test", "purged")
            }
            by_hold[str(hold)]["all"] = metrics(included)
            by_hold[str(hold)]["stress_250bps"] = metrics(included, 2.5)
            by_hold[str(hold)]["low_cost_25bps"] = metrics(included, 0.25)
        supported = [
            h
            for h in by_hold
            if (by_hold[h]["train"].get("n") or 0) >= 30
            and (by_hold[h]["train"].get("entry_days") or 0) >= 10
            and (by_hold[h]["train"].get("tickers") or 0) >= 15
            and (by_hold[h]["train"].get("mean_net_pct") or 0) > 1.5
        ]
        selected = (
            max(supported, key=lambda h: by_hold[h]["train"]["mean_net_pct"])
            if supported
            else None
        )
        reports[sid] = {
            "source_unique_tickers": len(rows),
            "hold_comparisons": by_hold,
            "first_rebound": {
                "all": metrics(first_rebound),
                "stress_250bps": metrics(first_rebound, 2.5),
                "unknown_feature_rows": unknown,
                **{
                    s: metrics([r for r in first_rebound if r["split"] == s])
                    for s in ("train", "validation", "test")
                },
            },
            "near_peak_hindsight_ceiling": {
                "n": len(peaks),
                "net_dollars_at_6": sum(peaks) * 0.06 if peaks else None,
                "executable": False,
                "warning": "Final daily peak is hindsight, not ratchet or trailing-stop performance.",
            },
            "training_selected_shadow_hold": int(selected) if selected else None,
            "live_promotion": "NOT_ELIGIBLE",
            "execution_effect": "none",
            "automatic_promotion": False,
            "reasons": [
                "reused_exploratory_history_not_untouched_holdout",
                "minute_exit_replay_unavailable",
                "corporate_action_basis_not_certified",
                "forward_confirmation_required",
            ]
            + (
                []
                if selected
                else ["no_training_supported_positive_cost_stressed_hold"]
            ),
        }
    return {
        "version": VERSION,
        "strategies": reports,
        "first_seen_seed": seed,
        "asof": asof.isoformat(),
        "entry": "first_retained_ticker_strategy_discovery_then_next_regular_open",
        "cohort_definition": "strategy-first discovery, not the original pooled 105 first-PM-alert cohort",
        "cost_bps": [25, 100, 250],
        "research_only": True,
        "execution_effect": "none",
        "automatic_promotion": False,
        "ratchet_replay_status": "UNAVAILABLE_MINUTE_HISTORY",
        "trailing_stop_replay_status": "UNAVAILABLE_MINUTE_HISTORY",
    }
