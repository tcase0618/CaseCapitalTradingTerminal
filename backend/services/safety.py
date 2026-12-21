"""Execution safety controls shared by equity and options desks.

This module is deliberately small and dependency-light. It owns operator halt
state and the daily-loss breaker so every execution path can fail safe before
touching Alpaca.
"""
from __future__ import annotations

import os
import math
from datetime import datetime, timedelta, timezone
from typing import Any

from .db import get_db, log_activity, stamped


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _today_key(broker: str = "alpaca") -> str:
    if broker == "public":
        from zoneinfo import ZoneInfo
        local = _now().astimezone(ZoneInfo("America/New_York"))
        # Public overnight trading belongs to the following session date.
        # Preserve a baseline across midnight and the 09:28 scheduler job.
        return (local.date() + timedelta(days=1 if local.hour >= 20 else 0)).isoformat()
    return _now().date().isoformat()


def _equity_broker() -> str:
    from . import public_execution
    return "public" if public_execution.enabled() else "alpaca"


def _baseline_field(broker: str) -> str:
    return "public_daily_loss_breaker" if broker == "public" else "daily_loss_breaker"


async def _authoritative_equity(broker: str) -> float:
    try:
        if broker == "public":
            from . import public_execution
            book = await public_execution.portfolio_state()
            return _safe_float(book.get("equity")) if book.get("ok") and book.get("equity_verified") is True else 0.0
        from . import trade_floor
        return _safe_float((await trade_floor.get_account() or {}).get("equity"))
    except Exception:
        return 0.0


async def trading_status() -> dict[str, Any]:
    """Return the durable execution state.

    DB errors are treated as disabled by callers. A missing state doc defaults
    to enabled so existing paper systems keep running after deployment, but the
    response marks that state as not explicitly initialized.
    """
    try:
        db = get_db()
        state = await db.bot_state.find_one({"_id": "state"}, {"_id": 0}) or {}
    except Exception as exc:
        return {
            "ok": False,
            "trading_enabled": False,
            "reason": "safety_state_unavailable",
            "detail": str(exc)[:180],
            "fail_closed": True,
        }

    trading_enabled = state.get("trading_enabled")
    initialized = trading_enabled is not None
    if trading_enabled is None:
        trading_enabled = _env_bool("TRADING_ENABLED_DEFAULT", True)

    broker = _equity_broker()
    daily = state.get(_baseline_field(broker)) or {}
    return {
        "ok": True,
        "trading_enabled": bool(trading_enabled),
        "initialized": initialized,
        "halt_reason": state.get("trading_halt_reason"),
        "halted_at": state.get("trading_halted_at"),
        "resumed_at": state.get("trading_resumed_at"),
        "daily_loss_breaker": daily,
        "daily_loss_breaker_broker": broker,
        "alpaca_daily_loss_breaker": state.get("daily_loss_breaker") or {},
        "public_daily_loss_breaker": state.get("public_daily_loss_breaker") or {},
        "generated_at": _now().isoformat(),
    }


async def trading_enabled(scope: str = "system") -> tuple[bool, dict[str, Any]]:
    status = await trading_status()
    if not status.get("ok"):
        return False, status
    if not status.get("trading_enabled"):
        return False, {**status, "reason": status.get("halt_reason") or "operator_halt"}
    return True, status


async def set_trading(enabled: bool, reason: str = "operator") -> dict[str, Any]:
    db = get_db()
    now = _now().isoformat()
    update: dict[str, Any] = {
        "trading_enabled": bool(enabled),
        "trading_state_updated_at": now,
        "trading_state_reason": reason,
    }
    if enabled:
        update["trading_resumed_at"] = now
        update["trading_halt_reason"] = None
    else:
        update["trading_halted_at"] = now
        update["trading_halt_reason"] = reason
    await db.bot_state.update_one({"_id": "state"}, {"$set": update}, upsert=True)
    await db.safety_events.insert_one(stamped({
        "type": "trading_resumed" if enabled else "trading_halted",
        "enabled": bool(enabled),
        "reason": reason,
        "created_at": now,
    }))
    await log_activity(
        f"Trading {'resumed' if enabled else 'halted'}: {reason}",
        "success" if enabled else "warn",
        {"reason": reason},
    )
    return await trading_status()


async def snapshot_day_start_equity(equity: float | None = None, source: str = "manual", *, broker: str | None = None) -> dict[str, Any]:
    """Persist a source-specific equity baseline; never mix Public and paper."""
    broker = broker or _equity_broker()
    if broker not in ("alpaca", "public") or broker != _equity_broker():
        return {"ok": False, "reason": "equity_broker_mismatch"}
    if equity is None:
        equity = await _authoritative_equity(broker)

    if not equity or not math.isfinite(equity) or equity <= 0:
        return {"ok": False, "reason": "equity_unavailable"}
    if broker == "public" and source == "scheduler_0928":
        prior = (await trading_status()).get("daily_loss_breaker") or {}
        if prior.get("broker") == broker and prior.get("date") == _today_key(broker) and _safe_float(prior.get("day_start_equity")) > 0:
            return {"ok": True, **prior, "preserved": True}
    payload = {
        "date": _today_key(broker),
        "broker": broker,
        "day_start_equity": round(float(equity), 2),
        "snapshot_at": _now().isoformat(),
        "source": source,
    }
    await get_db().bot_state.update_one(
        {"_id": "state"},
        {"$set": {_baseline_field(broker): payload}},
        upsert=True,
    )
    return {"ok": True, **payload}


async def check_daily_loss(account: dict[str, Any] | None = None, *, source: str = "execution", broker: str | None = None) -> dict[str, Any]:
    """Trip the global halt when current equity breaches the daily loss limit."""
    threshold_pct = _safe_float(os.environ.get("DAILY_LOSS_HALT_PCT"), 3.0)
    if threshold_pct <= 0:
        return {"ok": True, "enabled": False, "reason": "daily_loss_breaker_disabled"}
    active = _equity_broker()
    # Legacy account callers identify as Alpaca unless they explicitly
    # provide a broker; only the active equity broker controls the breaker.
    broker = broker or (account.get("broker") or "alpaca" if account is not None else active)
    if broker != active:
        return {"ok": False, "reason": "equity_broker_mismatch"}
    current_equity = await _authoritative_equity(broker) if account is None else _safe_float(account.get("equity"))

    if not math.isfinite(current_equity) or current_equity <= 0:
        return {"ok": False, "reason": "current_equity_unavailable"}

    status = await trading_status()
    if not status.get("ok"):
        return {"ok": False, "reason": "daily_loss_state_unavailable"}
    daily = status.get("daily_loss_breaker") or {}
    if daily.get("date") != _today_key(broker) or daily.get("broker") != broker or _safe_float(daily.get("day_start_equity")) <= 0:
        daily = await snapshot_day_start_equity(current_equity, source=f"{source}_auto_snapshot", broker=broker)
        if not daily.get("ok"):
            return daily

    start = _safe_float(daily.get("day_start_equity"))
    drawdown_pct = ((start - current_equity) / start * 100.0) if start > 0 else 0.0
    payload = {
        "ok": True,
        "enabled": True,
        "threshold_pct": threshold_pct,
        "day_start_equity": round(start, 2),
        "current_equity": round(current_equity, 2),
        "drawdown_pct": round(drawdown_pct, 2),
        "tripped": drawdown_pct >= threshold_pct,
        "source": source,
        "checked_at": _now().isoformat(),
        "broker": broker,
    }
    await get_db().bot_state.update_one(
        {"_id": "state"},
        {"$set": {f"{_baseline_field(broker)}.last_check": payload}},
        upsert=True,
    )
    if payload["tripped"]:
        await set_trading(False, f"daily_loss_breaker_{payload['drawdown_pct']}pct")
        try:
            from . import telegram_events
            await telegram_events.emit_event(
                "daily_loss_breaker_tripped",
                severity="critical",
                scope="risk",
                title="Daily loss breaker tripped",
                summary=f"Drawdown {payload['drawdown_pct']}% exceeded {threshold_pct}%. Trading halted.",
                details=payload,
                priority="critical",
            )
        except Exception:
            pass
    return payload


def quote_age_seconds(ts: Any) -> int | None:
    if not ts:
        return None
    try:
        parsed = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except Exception:
        return None
    delta = (_now() - parsed.astimezone(timezone.utc)).total_seconds()
    # A materially future provider timestamp usually means a clock or parsing
    # error. Treating it as age zero silently authorizes an unverifiable mark.
    if delta < -max(0, int(os.environ.get("QUOTE_MAX_FUTURE_S", "5") or 5)):
        return None
    return max(0, int(delta))


def quote_is_fresh(meta: dict[str, Any], max_age_s: int | None = None) -> tuple[bool, int | None]:
    max_age = int(max_age_s or os.environ.get("QUOTE_MAX_AGE_S", "90") or 90)
    age = meta.get("age_s")
    if age is None:
        age = quote_age_seconds(meta.get("ts") or meta.get("fetched_at"))
    if age is None:
        return False, None
    return age <= max_age, int(age)
