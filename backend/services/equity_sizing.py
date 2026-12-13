"""Separate live fixed-dollar equity sizing from historical research profiles."""
import math
import os

PROFILE = "PROFILE_PERCENT"
FIXED = "FIXED_6_CASH_ONLY"
ORDER_USD = 6.0


def live_policy():
    value = os.getenv("EQUITY_SIZING_POLICY", PROFILE).strip().upper()
    if value not in {PROFILE, FIXED}:
        raise ValueError("Unsupported EQUITY_SIZING_POLICY")
    return value


def equity_row(row):
    scanner = row.get("strategy_scanner") or {}
    family = str(row.get("scanner_family") or scanner.get("family") or "").upper()
    route = str(row.get("route") or row.get("preferred_route") or (row.get("options") or {}).get("preferred_route") or "").upper()
    return family != "OPTIONS" and route != "OPTION"


def fixed_result(action, price, stop, equity):
    empty = {"allocation_usd": 0.0, "shares": 0.0, "risk_usd": 0.0, "position_pct": 0.0}
    if action not in {"STARTER", "ACCUMULATE"} or not all(math.isfinite(v) for v in (price, stop, equity)) or price <= 0 or not 0 < stop < price or equity <= 0:
        return empty
    return {"allocation_usd": ORDER_USD, "shares": round(ORDER_USD / price, 8),
            "risk_usd": round(ORDER_USD * (price-stop) / price, 4),
            "position_pct": round(ORDER_USD / equity * 100, 4),
            "sizing_multipliers": {"policy": FIXED, "percentage_caps_enforced": False}}


def status(policy=None):
    policy = policy or live_policy()
    return {"policy": policy, "fixed_order_usd": ORDER_USD if policy == FIXED else None,
            "percentage_caps_enforced": policy != FIXED,
            "removed_caps": ["position", "single_name_stop_risk", "sector", "gross_deployment"] if policy == FIXED else [],
            "cash_buying_power_check": True, "entry_count_cap": None,
            "exit_and_ratchet_rules_changed": False}
