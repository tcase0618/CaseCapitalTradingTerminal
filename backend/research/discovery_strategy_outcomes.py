"""Offline first-discovery equity outcomes. No runtime/broker authority."""

from collections import defaultdict
from datetime import datetime, timezone
from statistics import mean


def stamp(value):
    value = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if not value.tzinfo:
        raise ValueError("aware_timestamp_required")
    return value.astimezone(timezone.utc)


def analyze(discoveries, books, sessions, asof):
    first = {}
    for row in sorted(
        discoveries,
        key=lambda r: (stamp(r["observed_at"]), r["strategy_id"], r["ticker"]),
    ):
        first.setdefault((row["strategy_id"], row["ticker"]), row)
    output = []
    for row in first.values():
        at, book = stamp(row["observed_at"]), books.get(row["ticker"], {})
        if at > asof:
            continue
        entry = row.get("price")
        try:
            entry = float(entry) if entry is not None else None
            import math

            if entry is not None and (not math.isfinite(entry) or entry <= 0):
                entry = None
        except (TypeError, ValueError):
            entry = None
        future = [s for s in sessions if s["open"] > at]
        outcomes = {}
        flags = []
        if entry and future and future[0]["day"] in book:
            ratio = book[future[0]["day"]]["open"] / entry
            if ratio > 4 or ratio < 0.25:
                flags.append("SCAN_MARK_VS_NEXT_OPEN_PRICE_BASIS_REQUIRES_REVIEW")
        def window_flags(window):
            result, previous = list(flags), None
            for s in window:
                b = book.get(s["day"])
                if not b:
                    result.append("MISSING_PRICE_PATH")
                    continue
                if previous and (b["open"] / previous > 4 or b["open"] / previous < .25):
                    result.append("IN_WINDOW_PRICE_BASIS_REQUIRES_REVIEW")
                previous = b["close"]
            return sorted(set(result))
        for horizon in (1, 3, 5, 10):
            window = future[:horizon]
            if (
                len(window) != horizon
                or window[-1]["close"] > asof
                or any(s["day"] not in book for s in window)
            ):
                outcomes[str(horizon)] = {
                    "status": "MISSING_OR_UNMATURED",
                    "scan_mark_net_pct": None,
                    "next_open_net_pct": None,
                }
                continue
            close = book[window[-1]["day"]]["close"]
            opening = book[window[0]["day"]]["open"]
            outcomes[str(horizon)] = {
                "status": "MEASURED",
                "exit_at": window[-1]["close"].isoformat(),
                "exit_price": close,
                "next_open_entry": opening,
                "scan_mark_net_pct": (close / entry - 1) * 100 - 1 if entry else None,
                "next_open_net_pct": (close / opening - 1) * 100 - 1,
                "basis_flags": window_flags(window),
            }
        mature = [
            s
            for s in sessions
            if s["close"] <= asof and s["close"] > at and s["day"] in book
        ]
        latest = mature[-1] if mature else None
        latest_close = book[latest["day"]]["close"] if latest else None
        output.append(
            {
                **row,
                "entry_mark": entry,
                "basis_flags": window_flags(future[:10]),
                "latest_basis_flags": window_flags(mature),
                "outcomes": outcomes,
                "latest_close": latest_close,
                "latest_close_at": latest["close"].isoformat() if latest else None,
                "scan_mark_to_latest_net_pct": (
                    (latest_close / entry - 1) * 100 - 1
                    if latest_close and entry
                    else None
                ),
                "entry_is_verified_fill": False,
            }
        )
    grouped = defaultdict(list)
    for row in output:
        grouped[row["strategy_id"]].append(row)
    summary = {}
    for strategy, rows in grouped.items():
        horizons = {}
        for horizon in ("1", "3", "5", "10"):
            groups = {}
            for basis in ("scan_mark_net_pct", "next_open_net_pct"):
                selected = [
                    r["outcomes"][horizon][basis]
                    for r in rows
                    if r["outcomes"][horizon].get(basis) is not None
                ]
                unflagged = [
                    r["outcomes"][horizon][basis]
                    for r in rows
                    if not r["outcomes"][horizon].get("basis_flags")
                    and r["outcomes"][horizon].get(basis) is not None
                ]
                groups[basis] = {
                    "n": len(selected),
                    "mean_pct": mean(selected) if selected else None,
                    "win_rate_pct": (
                        100 * sum(v > 0 for v in selected) / len(selected)
                        if selected
                        else None
                    ),
                    "net_dollars_at_6_each": (
                        sum(v * 0.06 for v in selected) if selected else None
                    ),
                    "unflagged_n": len(unflagged),
                    "unflagged_mean_pct": mean(unflagged) if unflagged else None,
                }
            horizons[horizon] = groups
        latest = [
            r["scan_mark_to_latest_net_pct"]
            for r in rows
            if r["scan_mark_to_latest_net_pct"] is not None
        ]
        summary[strategy] = {
            "unique_first_discoveries": len(rows),
            "recorded_mark_known": sum(r["entry_mark"] is not None for r in rows),
            "basis_flagged": sum(bool(r["basis_flags"]) for r in rows),
            "horizons": horizons,
            "mark_to_latest": {
                "n": len(latest),
                "mean_pct": mean(latest) if latest else None,
            },
        }
    return {
        "summary": summary,
        "rows": output,
        "asof": asof.isoformat(),
        "entry_definition": "first retained ticker/strategy discovery, not unique portfolio positions",
        "cost_pct": 1.0,
        "notional_example": 6,
        "ratchet_replayed": False,
        "execution_changed": False,
    }
