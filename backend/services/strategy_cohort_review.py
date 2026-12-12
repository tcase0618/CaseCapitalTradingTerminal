"""Per-strategy research protocols; never imported by execution or PM rules."""

from __future__ import annotations

import math

VERSION = "equity-strategy-cohorts-v1"
HORIZONS = (1, 3, 5, 10)


def number(value):
    if isinstance(value, bool):
        return None
    try:
        value = float(value)
        return value if math.isfinite(value) else None
    except (ValueError, TypeError):
        return None


def snapshot(row, strategy_id, *, first_strategy_sighting=None):
    evidence = row.get("discovery_evidence") or {}
    previous_close = number(evidence.get("prior_close"))
    mark = number(row.get("price"))
    extension = (
        (mark / previous_close - 1) * 100
        if mark and previous_close and previous_close > 0
        else None
    )
    prior5 = number(evidence.get("prior5_return_pct"))
    conditions = [
        first_strategy_sighting,
        prior5 <= -10 if prior5 is not None else None,
        extension >= 5 if extension is not None else None,
    ]
    match = False if False in conditions else None if None in conditions else True
    return {
        "version": VERSION,
        "strategy_id": strategy_id,
        "holding_sessions": list(HORIZONS),
        "cost_bps": [25, 100, 250],
        "first_rebound": {
            "matched": match,
            "conditions": {
                "first_retained_strategy_sighting": first_strategy_sighting,
                "prior5_return_pct": prior5,
                "extension_pct": extension,
            },
        },
        "variants": [
            "next_open_5_session_reference",
            "hold_1_session",
            "hold_3_sessions",
            "hold_5_sessions",
            "hold_10_sessions",
            "first_rebound_diagnostic",
        ],
        "live_exit_replayed": False,
        "benchmark": "matched_SPY",
        "research_only": True,
        "execution_effect": "none",
        "automatic_promotion": False,
        "warning": "First retained strategy sighting is not market-first discovery; unknown inputs do not qualify.",
    }


async def latest():
    from .db import get_db

    report = await get_db().bot_state.find_one(
        {"_id": "strategy_cohort_review"}, {"_id": 0}
    )
    from . import equity_shadow_lab

    forward = await equity_shadow_lab.latest()
    return {
        **(
            report
            or {
                "version": VERSION,
                "status": "NO_REPORT",
                "research_only": True,
                "execution_effect": "none",
                "automatic_promotion": False,
            }
        ),
        "forward_case_scorecards": forward.get("strategy_case_scorecards") or [],
        "forward_common_maturity_sessions": 10,
    }


def forward_cards(independent):
    from collections import defaultdict

    groups = defaultdict(list)
    for row in independent:
        packet = (
            row.get("strategy_cohort_enrollment_protocol")
            or row.get("strategy_cohort_protocol")
            or {}
        )
        matched = (packet.get("first_rebound") or {}).get("matched")
        labels = ["ALL_DISCOVERIES"] + (
            ["FIRST_REBOUND"]
            if matched is True
            else ["UNKNOWN_INPUT"] if matched is None else []
        )
        for outcome in row.get("outcomes") or []:
            for label in labels:
                groups[(row["strategy_id"], outcome["horizon_sessions"], label)].append(
                    (row, outcome)
                )
    cards = []
    for (strategy, horizon, label), rows in sorted(groups.items()):
        values = [o["returns"]["time_exit"]["100"] for _, o in rows]
        spy = [o["benchmark_net_pct"]["100"] for _, o in rows]
        cards.append(
            {
                "strategy_id": strategy,
                "horizon_sessions": horizon,
                "population": label,
                "n": len(rows),
                "wins": sum(v > 0 for v in values),
                "losses": sum(v < 0 for v in values),
                "mean_net_pct": sum(values) / len(values),
                "mean_spy_net_pct": sum(spy) / len(spy),
                "net_dollars_at_6": sum(values) * 0.06,
                "mean_alpha_pct": sum(a - b for a, b in zip(values, spy)) / len(values),
                "execution_effect": "none",
                "automatic_promotion": False,
                "status": "FORWARD_DIAGNOSTIC_NOT_LIVE_APPROVAL",
            }
        )
    return cards
