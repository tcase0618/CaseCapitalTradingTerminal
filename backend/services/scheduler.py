"""APScheduler: market-hours scans + every-5min alert check + 15-min
options-flow refresh + nightly P&L returns refresh."""
from __future__ import annotations
import asyncio
import logging
import os
import threading
from datetime import datetime, timezone
from typing import Any

import httpx
import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.combining import OrTrigger

from . import learning_engine, lottery, options_engine, pnl_tracker, scanner, telegram_service
from .db import get_db, log_activity, stamped


def _now_iso():
    from datetime import timezone
    return datetime.now(timezone.utc).isoformat()

logger = logging.getLogger(__name__)
_scheduler: AsyncIOScheduler | None = None
_scheduler_start_lock = threading.Lock()
ET = pytz.timezone("America/New_York")
SCHEDULER_JOB_DEFAULTS = {
    "max_instances": 1,
    "coalesce": True,
    "misfire_grace_time": 300,
}


def _monitor_incident_key(failures: list[dict[str, str]]) -> str:
    categories: set[str] = set()
    for item in failures:
        stage = str(item.get("stage") or "unknown")
        reason = str(item.get("reason") or "unknown")
        if stage == "public_protection_coverage" or (
            stage == "public_pm_ratchet" and reason in {"no_fresh_position_marks", "public_ratchet_quotes_unavailable"}
        ):
            categories.add("PUBLIC_EXIT_COVERAGE_DEGRADED")
        elif any(token in reason.lower() for token in ("timeout", "connect", "gateway", "upstream", "publicapierror")):
            categories.add("PUBLIC_UPSTREAM_UNAVAILABLE")
        elif "reconciliation" in stage:
            categories.add("PUBLIC_RECONCILIATION_DEGRADED")
        else:
            categories.add(f"{stage}:{reason}")
    return "|".join(sorted(categories)) or "UNKNOWN"


def _canonical_monitor_incident(value: str) -> str:
    # Preserve active incidents across deployment instead of sending the same
    # coverage alert again under a new spelling or a different position count.
    return "|".join(sorted({
        "PUBLIC_EXIT_COVERAGE_DEGRADED" if part == "PUBLIC_QUOTE_COVERAGE_DEGRADED"
        or part.startswith("public_protection_coverage:") else part
        for part in str(value or "").split("|") if part
    }))
STOCK_SCAN_CADENCE_ET = [
    ("midnight_scan", 0, 0),
    ("morning_scan", 8, 0),
    # Full coordinated pass after the first market-hour options window. This
    # is a terminal scan, not a standalone options refresh, so every family
    # reaches its PM and the single consolidated Telegram report together.
    ("ten_am_scan", 10, 0),
    # Re-evaluate overnight/premarket candidates whose Public execution quote
    # was stale or non-executable. This is another full terminal cycle: old
    # PM decisions are never blindly replayed into a new market.
    ("stale_retry_scan_1030", 10, 30),
    ("midday_scan", 12, 0),
    ("afternoon_scan", 15, 0),
    ("evening_scan", 18, 30),
]


def _noncritical_start_delay_seconds() -> float:
    """Reserve the start of shared scheduler minutes for protective work."""
    try:
        return max(0.0, min(30.0, float(os.environ.get("NONCRITICAL_JOB_START_DELAY_SECONDS", "12"))))
    except ValueError:
        return 12.0


async def _yield_to_protection_lane() -> None:
    delay = _noncritical_start_delay_seconds()
    if delay:
        await asyncio.sleep(delay)


def public_monitor_window_open(now: datetime | None = None) -> bool:
    """Return whether the configured Sunday-to-Friday Public monitor should run.

    The watchdog must use the same cadence window as the actual monitor.
    Friday after 20:00 ET through Sunday before 20:00 ET is an expected quiet
    period, not an operational failure.
    """
    now_et = (now or datetime.now(ET)).astimezone(ET)
    weekday = now_et.weekday()  # Monday=0 ... Sunday=6
    if weekday == 6:
        return (now_et.hour, now_et.minute) >= (20, 0)
    if weekday <= 3:
        return True
    if weekday == 4:
        return (now_et.hour, now_et.minute) < (20, 0)
    return False


def _stock_scan_market_day(now: datetime) -> tuple[bool, str]:
    """Use the exchange calendar, not a retired broker's credential/API health."""
    now_et = now.astimezone(ET)
    if now_et.weekday() >= 5:
        return False, f"weekend ({now_et.strftime('%A')})"

    date_str = now_et.date().isoformat()
    try:
        from .discovery_evidence import sessions_for
        if any(session["day"] == date_str for session in sessions_for(date_str)):
            return True, f"market session day ({date_str})"
        return False, f"market closed ({date_str})"
    except Exception as exc:
        logger.warning("Local exchange calendar check failed; scheduled scan held: %s", exc)
        return False, f"market calendar check failed; scheduled scan held ({date_str})"


async def _stock_scan_market_day_now() -> tuple[bool, str]:
    return _stock_scan_market_day(datetime.now(ET))


async def stock_scan_market_day_now() -> tuple[bool, str]:
    """Public wrapper for QC/Scheduler control without exposing private names."""
    return await _stock_scan_market_day_now()


async def _daily_scan_job(triggered_by: str = "scheduler"):
    try:
        market_day, reason = await _stock_scan_market_day_now()
        if not market_day:
            await log_activity(f"Scheduled stock scan skipped: {reason}", "info")
            try:
                from . import telegram_events
                await telegram_events.emit_event(
                    "scan_skipped_market_closed",
                    severity="info",
                    scope="scanner",
                    title="Scheduled scan skipped",
                    summary=reason,
                    details={"reason": reason, "trading_impact": "no stock scan"},
                    priority="summary",
                )
            except Exception:
                pass
            return
        from . import terminal_cycle
        result = await terminal_cycle.run_full_terminal_scan(triggered_by=triggered_by)
        if result.get("skipped") or result.get("ok") is False:
            reason = result.get("reason") or "full_terminal_cycle_incomplete"
            status = "SKIPPED" if result.get("skipped") else "DEGRADED"
            try:
                await get_db().scheduler_runs.insert_one({
                    "job_id": triggered_by, "status": status, "reason": reason,
                    "finished_at": datetime.now(timezone.utc).isoformat(),
                    "cycle_id": result.get("cycle_id"), "lock_lost": bool(result.get("lock_lost")),
                    "summary": result.get("summary"),
                })
            except Exception:
                logger.exception("Unable to persist incomplete scheduled cycle")
            await log_activity(f"Scheduled full terminal cycle {status.lower()}: {reason}", "warning", result)
            if reason != "full_terminal_scan_already_running":
                try:
                    from . import telegram_events
                    await telegram_events.emit_event(
                        "scheduled_cycle_incomplete", severity="watch", scope="scanner",
                        title="Scheduled cycle incomplete", summary=reason,
                        details={"reason": reason, "job_id": triggered_by, "status": status},
                        priority="summary", send_now=True,
                    )
                except Exception:
                    logger.exception("Unable to emit incomplete scheduled cycle alert")
            return result
        await log_activity(
            "Scheduled full terminal cycle complete",
            "info",
            {
                "duration_sec": result.get("duration_sec"),
                "stage_times": result.get("stage_times"),
                "summary": result.get("summary"),
            },
        )
    except Exception as e:
        logger.exception("daily scan job failed: %s", e)


async def _alerts_job():
    try:
        await telegram_service.check_alerts()
    except Exception as e:
        logger.exception("alerts job failed: %s", e)


async def _flow_refresh_job():
    """Every 15min during US market hours - refresh unusual flow on tickers
    from today's scan. Stores into flow_snapshots collection for the dashboard."""
    try:
        await _yield_to_protection_lane()
        now_et = datetime.now(ET)
        # Skip weekends
        if now_et.weekday() >= 5:
            return
        # Market hours 9:30-16:00 ET (CronTrigger handles day/hour but we
        # double-guard the minute-level boundary)
        h, m = now_et.hour, now_et.minute
        if h < 9 or h > 16 or (h == 9 and m < 30) or (h == 16 and m > 0):
            return
        latest = await scanner.latest_scan()
        if not latest:
            return
        tickers = [r["ticker"] for r in latest.get("results", [])][:30]
        if not tickers:
            return
        db = get_db()
        from . import public_api
        public_client_cm = public_api.PublicAPIClient() if public_api.configured() else None
        if public_client_cm is None:
            for tk in tickers:
                try:
                    flow = await options_engine.detect_unusual_flow(tk)
                    await db.flow_snapshots.insert_one(stamped({
                        "ticker": tk, "ts": now_et.isoformat(), **flow,
                    }))
                except Exception:
                    continue
        else:
            async with public_client_cm as public_client:
                for tk in tickers:
                    try:
                        flow = await options_engine.detect_unusual_flow(tk, public_client=public_client)
                        await db.flow_snapshots.insert_one(stamped({
                            "ticker": tk, "ts": now_et.isoformat(), **flow,
                        }))
                    except Exception:
                        continue
        await log_activity(f"Flow refresh complete for {len(tickers)} tickers", "info")
    except Exception as e:
        logger.exception("flow refresh job failed: %s", e)


async def _pharma_catalyst_shock_job():
    """Refresh same-day pharma catalyst news during regular market hours."""
    try:
        await _yield_to_protection_lane()
        now_et = datetime.now(ET)
        if now_et.weekday() >= 5:
            return
        h, m = now_et.hour, now_et.minute
        if h < 9 or h > 16 or (h == 9 and m < 30):
            return
        from . import pharma
        result = await pharma.run_catalyst_shock_scan(
            triggered_by="scheduler_pharma_shock",
            force_refresh=True,
            # Full terminal scan is the only scheduled Telegram publisher.
            # This job refreshes the data for the Pharma tab and consolidated
            # report; it must not fan out a second standalone alert.
            notify=False,
        )
        await log_activity(
            f"Pharma catalyst shock refresh: {result.get('candidate_count', 0)} candidates, "
            f"{result.get('hot_count', 0)} hot",
            "warn" if result.get("hot_count") else "info",
            {
                "candidate_count": result.get("candidate_count", 0),
                "hot_count": result.get("hot_count", 0),
                "source": result.get("source"),
            },
        )
    except Exception as e:
        logger.exception("pharma catalyst shock job failed: %s", e)


async def _sec_research_refresh_job():
    """Refresh the read-only filings store; never submit orders or alerts."""
    try:
        await _yield_to_protection_lane()
        from . import sec_filings
        await asyncio.wait_for(sec_filings.poll_edgar_filings(notify=False), timeout=45)
    except Exception as exc:
        logger.warning("SEC research refresh unavailable: %s", type(exc).__name__)


async def _pnl_refresh_job():
    """Nightly: fill signal and episode returns, refresh options proxy + actual,
    refresh lottery track-record settlements (live ask + expired settle)."""
    try:
        sig = await pnl_tracker.refresh_due_returns()
        observations = await pnl_tracker.refresh_due_strategy_observations()
        opt = await pnl_tracker.refresh_due_options_returns()
        lot = await lottery.refresh_settlements()
        await log_activity(
            f"P&L refresh: signals={sig} observations={observations} options_rows={opt} lottery={lot}", "info",
        )
    except Exception as e:
        logger.exception("P&L refresh job failed: %s", e)


async def _dedicated_lottery_scan_job(triggered_by: str = "scheduler") -> None:
    """Run the fenced Lottery League scanner on market-session days only."""
    try:
        market_day, reason = await _stock_scan_market_day_now()
        if not market_day:
            await log_activity(f"Scheduled Lottery League scan skipped: {reason}", "info")
            return
        result = await lottery.run_dedicated_lottery_scan(triggered_by=triggered_by)
        await log_activity(
            f"Lottery League scan complete: {result.get('count', 0)} candidates",
            "info",
            {"triggered_by": triggered_by, "count": result.get("count", 0)},
        )
    except Exception as e:
        logger.exception("dedicated lottery scan job failed: %s", e)


async def _lottery_active_monitor_job() -> None:
    """Refresh open Lottery League equity tickets every 5 minutes only when active."""
    try:
        tickets = await lottery.list_manual_plays(active_only=True)
        if not tickets:
            return
        result = await lottery.refresh_settlements()
        await log_activity(
            f"Lottery League active monitor: {result.get('updated', 0)} marks refreshed, "
            f"{result.get('stop_reviews', 0)} stop reviews",
            "warn" if result.get("stop_reviews") else "info",
            result,
        )
    except Exception as e:
        logger.warning("lottery active monitor: %s", e)


def _num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _compact_position(row: dict) -> dict:
    return {
        "symbol": row.get("symbol"),
        "asset_class": row.get("asset_class"),
        "side": row.get("side"),
        "qty": row.get("qty"),
        "avg_entry_price": row.get("avg_entry_price"),
        "current_price": row.get("current_price"),
        "market_value": row.get("market_value"),
        "cost_basis": row.get("cost_basis"),
        "unrealized_pl": row.get("unrealized_pl"),
        "unrealized_plpc": row.get("unrealized_plpc"),
        "change_today": row.get("change_today"),
    }


def _compact_public_position(row: dict) -> dict:
    """Normalize the Public live-equity shape to the shared snapshot contract."""
    return {
        "symbol": row.get("ticker"),
        "asset_class": "public_equity",
        "side": "long",
        "qty": row.get("quantity"),
        "avg_entry_price": None,
        "current_price": row.get("current_price"),
        "market_value": row.get("market_value"),
        "cost_basis": row.get("cost_basis"),
        "unrealized_pl": row.get("unrealized_pl"),
        "unrealized_plpc": row.get("unrealized_pct"),
        "change_today": None,
        "price_timestamp": row.get("price_timestamp"),
        "broker_market_value": row.get("broker_market_value"),
    }


async def persist_live_position_snapshot(triggered_by: str = "scheduler_15m", management: dict | None = None) -> dict:
    """Persist the PM's live view across both funds.

    This is intentionally separate from scan results. It records what Alpaca
    says is currently held, what is working, and what the monitor did.
    """
    from . import options_desk, public_execution, trade_floor

    db = get_db()
    equity_positions = await trade_floor.list_positions()
    equity_orders = await trade_floor.list_orders(status="open", limit=100)
    equity_account = await trade_floor.get_account()
    options_positions_payload = await options_desk.positions()
    options_orders_payload = await options_desk.orders(status="open", limit=100)
    options_account_payload = await options_desk.account()

    option_positions = options_positions_payload.get("positions") or []
    option_orders = options_orders_payload.get("orders") or []
    options_account = options_account_payload.get("account") if options_account_payload.get("ok") else {}

    public_requested = public_execution.enabled()
    public_equity = await public_execution.portfolio_state() if public_requested else {"ok": False}
    public_unverified = public_requested and not public_equity.get("ok")
    public_equity_positions = public_equity.get("positions") or [] if public_equity.get("ok") else []
    public_equity_orders = public_equity.get("open_orders") or [] if public_equity.get("ok") else []
    # Public is authoritative when enabled. A failed Public read cannot
    # silently substitute Alpaca paper holdings.
    use_public_equities = public_requested
    options_verified = bool(options_positions_payload.get("ok") and options_orders_payload.get("ok") and options_account_payload.get("ok") and isinstance(options_positions_payload.get("positions"), list) and isinstance(options_orders_payload.get("orders"), list))
    snapshot_verified = not public_unverified and options_verified and (public_requested or bool(equity_account))
    active_equity_positions = public_equity_positions if use_public_equities else equity_positions
    active_equity_orders = public_equity_orders if use_public_equities else equity_orders
    active_equity_unrealized = (
        sum(_num(p.get("unrealized_pl")) for p in public_equity_positions)
        if use_public_equities
        else sum(_num(p.get("unrealized_pl")) for p in equity_positions)
    )
    active_equity_market_value = (
        sum(_num(p.get("market_value")) for p in public_equity_positions)
        if use_public_equities
        else sum(_num(p.get("market_value")) for p in equity_positions)
    )
    options_unrealized = sum(_num(p.get("unrealized_pl")) for p in option_positions)
    options_market_value = sum(_num(p.get("market_value")) for p in option_positions)

    snapshot = stamped({
        "snapshot_at": _now_iso(),
        "ok": snapshot_verified,
        "status": "OBSERVED" if snapshot_verified else "UNVERIFIED",
        "protection_unverified": bool(public_unverified),
        "triggered_by": triggered_by,
        "cadence_minutes": 5 if "5m" in triggered_by else 15,
        "management": management or {},
        "totals": {
            "positions": len(active_equity_positions) + len(option_positions),
            "open_orders": len(active_equity_orders) + len(option_orders),
            "market_value": round(active_equity_market_value + options_market_value, 2),
            "unrealized_pl": round(active_equity_unrealized + options_unrealized, 2),
        } if snapshot_verified else None,
        "equities": {
            "status": "UNVERIFIED" if public_unverified else "OBSERVED",
            "broker": "public" if use_public_equities else "alpaca",
            "account": {
                "status": "UNVERIFIED" if public_unverified else ("ACTIVE" if use_public_equities else (equity_account or {}).get("status")),
                "equity": public_equity.get("equity") if use_public_equities else (equity_account or {}).get("equity"),
                "account_key": public_equity.get("account_key") if use_public_equities and not public_unverified else None,
                "account_received_at": public_equity.get("account_received_at") if use_public_equities and not public_unverified else None,
                "account_request_started_at": public_equity.get("account_request_started_at") if use_public_equities and not public_unverified else None,
                "equity_source": public_equity.get("equity_source") if use_public_equities and not public_unverified else None,
                "cash": public_equity.get("cash_buying_power") if use_public_equities else (equity_account or {}).get("cash"),
                "buying_power": public_equity.get("cash_buying_power") if use_public_equities else (equity_account or {}).get("buying_power"),
                "trading_blocked": None if public_unverified else (False if use_public_equities else (equity_account or {}).get("trading_blocked")),
            },
            "position_count": None if public_unverified else len(active_equity_positions),
            "open_order_count": None if public_unverified else len(active_equity_orders),
            "market_value": None if public_unverified else round(active_equity_market_value, 2),
            "unrealized_pl": None if public_unverified else round(active_equity_unrealized, 2),
            "positions": [_compact_public_position(p) for p in public_equity_positions] if use_public_equities else [_compact_position(p) for p in equity_positions],
            "open_orders": public_equity_orders if use_public_equities else [
                {
                    "id": o.get("id"),
                    "symbol": o.get("symbol"),
                    "side": o.get("side"),
                    "type": o.get("type"),
                    "qty": o.get("qty"),
                    "notional": o.get("notional"),
                    "limit_price": o.get("limit_price"),
                    "status": o.get("status"),
                    "submitted_at": o.get("submitted_at"),
                }
                for o in equity_orders
            ],
        },
        "alpaca_paper_equities": {
            "account": {
                "status": (equity_account or {}).get("status"),
                "equity": (equity_account or {}).get("equity"),
                "cash": (equity_account or {}).get("cash"),
                "buying_power": (equity_account or {}).get("buying_power"),
                "trading_blocked": (equity_account or {}).get("trading_blocked"),
            },
            "position_count": len(equity_positions),
            "open_order_count": len(equity_orders),
            "market_value": round(sum(_num(p.get("market_value")) for p in equity_positions), 2),
            "unrealized_pl": round(sum(_num(p.get("unrealized_pl")) for p in equity_positions), 2),
            "positions": [_compact_position(p) for p in equity_positions],
        },
        "options": {
            "account": options_account,
            "position_count": len(option_positions),
            "open_order_count": len(option_orders),
            "market_value": round(options_market_value, 2),
            "unrealized_pl": round(options_unrealized, 2),
            "positions": [_compact_position(p) for p in option_positions],
            "open_orders": [
                {
                    "id": o.get("id"),
                    "symbol": o.get("symbol"),
                    "side": o.get("side"),
                    "type": o.get("type"),
                    "qty": o.get("qty"),
                    "limit_price": o.get("limit_price"),
                    "status": o.get("status"),
                    "submitted_at": o.get("submitted_at"),
                }
                for o in option_orders
            ],
        },
    })
    await db.live_position_snapshots.insert_one(snapshot)
    latest_snapshot = {k: v for k, v in snapshot.items() if k != "_id"}
    await db.bot_state.update_one(
        {"_id": "live_position_snapshot_latest"},
        {"$set": latest_snapshot},
        upsert=True,
    )
    return {
        "ok": snapshot_verified,
        "status": snapshot["status"],
        "snapshot_at": snapshot["snapshot_at"],
        "cadence_minutes": snapshot["cadence_minutes"],
        "totals": snapshot["totals"],
        "equities": {
            "position_count": snapshot["equities"]["position_count"],
            "open_order_count": snapshot["equities"]["open_order_count"],
            "unrealized_pl": snapshot["equities"]["unrealized_pl"],
        },
        "options": {
            "position_count": snapshot["options"]["position_count"],
            "open_order_count": snapshot["options"]["open_order_count"],
            "unrealized_pl": snapshot["options"]["unrealized_pl"],
        },
    }


def start_scheduler():
    global _scheduler
    with _scheduler_start_lock:
        if _scheduler:
            return
        _scheduler = AsyncIOScheduler(timezone=ET, job_defaults=SCHEDULER_JOB_DEFAULTS)
    # Independent of broker execution and DB-backed Telegram delivery guards.
    from . import database_watchdog
    _scheduler.add_job(
        database_watchdog.check, IntervalTrigger(minutes=1),
        id="database_health_watchdog_1m", replace_existing=True,
    )
    # Coordinated stock-scan cadence, restricted to market-session days by the
    # runtime guard in _daily_scan_job. The job runs the core scanner and
    # specialist scan families together before PM/Telegram publication.
    for tag, hr, minute in STOCK_SCAN_CADENCE_ET:
        _scheduler.add_job(
            _daily_scan_job,
            CronTrigger(day_of_week="mon-fri", hour=hr, minute=minute, timezone=ET),
            id=tag, replace_existing=True,
            kwargs={"triggered_by": tag},
        )
    # v5.1 - auto-digest goes out 5 min after each scheduled scan
    # Grouped Telegram scan reports are dispatched by _daily_scan_job. There
    # is intentionally no separate 5-minute digest job so scans do not double-text.
    _scheduler.add_job(
        _alerts_job,
        IntervalTrigger(minutes=5),
        id="alerts_check",
        replace_existing=True,
    )
    async def _kronos_morning_forecast_job():
        try:
            from . import kronos
            await kronos.dispatch_morning_forecast()
        except Exception as e:
            logger.warning("kronos morning forecast: %s", e)
    _scheduler.add_job(
        _kronos_morning_forecast_job,
        CronTrigger(day_of_week="mon-fri", hour=9, minute=30, timezone=ET),
        id="kronos_morning_forecast_930",
        replace_existing=True,
    )
    async def _kronos_forecast_snapshot_job():
        try:
            await _yield_to_protection_lane()
            from . import kronos
            payload = await kronos.refresh_snapshot()
            status = payload.get("status") or {}
            forecast = payload.get("forecast") or {}
            summary = forecast.get("summary") or {}
            reconciliation = payload.get("reconciliation") or {}
            accuracy = payload.get("accuracy") or {}
            await log_activity(
                f"Kronos 5m forecast refresh: {summary.get('positions', 0)} positions, "
                f"health={status.get('health')}, pm_map={summary.get('mapped_pm', 0)}/{summary.get('positions', 0)}, "
                f"resolved={reconciliation.get('resolved', 0)}, proof={((accuracy.get('overall') or {}).get('sample') or 0)}",
                "warn" if status.get("health") in {"STALE", "MISSING", "STALE_INPUT", "DEGRADED"} else "info",
                {
                    "health": status.get("health"),
                    "latest_snapshot_at": status.get("latest_snapshot_at"),
                    "positions": summary.get("positions", 0),
                    "mapped_pm": summary.get("mapped_pm", 0),
                    "unmapped_pm": summary.get("unmapped_pm", 0),
                    "risk_flags": summary.get("risk_flags", 0),
                    "resolved_disagreements": reconciliation.get("resolved", 0),
                    "pending_disagreements": reconciliation.get("pending", 0),
                    "accuracy_sample": (accuracy.get("overall") or {}).get("sample"),
                    "learning_health": status.get("learning_health"),
                },
            )
        except Exception as e:
            logger.warning("kronos 5m forecast refresh: %s", e)
    _scheduler.add_job(
        _kronos_forecast_snapshot_job,
        IntervalTrigger(minutes=5),
        id="kronos_forecast_refresh_5m",
        replace_existing=True,
    )
    _scheduler.add_job(
        _sec_research_refresh_job,
        CronTrigger(day_of_week="mon-fri", hour="6-19", minute=15, timezone=ET),
        id="sec_research_refresh_hourly",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    # 15-min options flow refresh - Mon-Fri 9:30 to 16:00 ET
    _scheduler.add_job(
        _flow_refresh_job,
        CronTrigger(day_of_week="mon-fri", hour="9-16", minute="*/15", timezone=ET),
        id="flow_refresh",
        replace_existing=True,
    )
    _scheduler.add_job(
        _pharma_catalyst_shock_job,
        CronTrigger(day_of_week="mon-fri", hour="9-16", minute="*/10", timezone=ET),
        id="pharma_catalyst_shock_10m",
        replace_existing=True,
    )
    # Options open sweep: close/refresh risk first, then submit PM-approved buys.
    async def _options_auto_execute_scan_job(label: str = "9:35"):
        try:
            from . import options_desk, tail_hunter, telegram_events

            result = await options_desk.refresh_and_auto_execute_latest()
            tail = await tail_hunter.build_tail_candidates(persist=True)
            result["tail_hunter"] = {
                "candidates": (tail.get("summary") or {}).get("candidates", 0),
                "ready": (tail.get("summary") or {}).get("ready", 0),
                "rejected": (tail.get("summary") or {}).get("rejected", 0),
            }
            await log_activity(
                f"Options auto-execute scan {label}: {len(result.get('submitted', []))} submitted, "
                f"{len(result.get('skipped', []))} skipped, tail ready={result['tail_hunter']['ready']}",
                "success" if result.get("submitted") else "info",
                result,
            )
            if not result.get("submitted"):
                await telegram_events.emit_event(
                    f"options_auto_scan_no_orders_{label.replace(':', '')}",
                    severity="info",
                    scope="options",
                    title=f"Options scan {label} complete",
                    summary=f"No option buys submitted; {len(result.get('skipped', []))} skipped by gate/preflight.",
                    details={
                        "label": label,
                        "ready": result.get("ready"),
                        "skipped": (result.get("skipped") or [])[:8],
                        "pre_execution_risk_check": result.get("pre_execution_risk_check"),
                    },
                    priority="summary",
                )
        except Exception as e:
            logger.warning("options auto-execute scan %s: %s", label, e)

    async def _options_open_auto_execute_job():
        await _options_auto_execute_scan_job("9:35")

    _scheduler.add_job(
        _options_open_auto_execute_job,
        CronTrigger(day_of_week="mon-fri", hour=9, minute=35, timezone=ET),
        id="options_open_auto_execute_935",
        replace_existing=True,
    )
    # Nightly P&L refresh - 23:00 ET (also runs at 02:00 ET below)
    _scheduler.add_job(
        _pnl_refresh_job,
        CronTrigger(hour=23, minute=0, timezone=ET),
        id="pnl_refresh_nightly",
        replace_existing=True,
    )
    # 02:00 ET P&L refresh - second pass after market settle
    _scheduler.add_job(
        _pnl_refresh_job,
        CronTrigger(hour=2, minute=0, timezone=ET),
        id="pnl_refresh",
        replace_existing=True,
    )
    async def _terminal_daily_report_job():
        try:
            from . import telegram_events
            await telegram_events.dispatch_daily_report()
        except Exception as e:
            logger.warning("terminal daily report: %s", e)
    _scheduler.add_job(
        _terminal_daily_report_job,
        CronTrigger(day_of_week="mon-thu", hour=17, minute=2, timezone=ET),
        id="terminal_daily_report_502pm",
        replace_existing=True,
    )
    async def _terminal_weekly_report_job():
        try:
            from . import telegram_events
            await telegram_events.dispatch_weekly_report()
        except Exception as e:
            logger.warning("terminal weekly report: %s", e)
    _scheduler.add_job(
        _terminal_weekly_report_job,
        CronTrigger(day_of_week="fri", hour=21, minute=2, timezone=ET),
        id="terminal_weekly_report_friday_902pm",
        replace_existing=True,
    )
    # v5.0 - regime gate every 30 min during market hours
    async def _regime_job():
        try:
            from . import trade_floor
            r = await trade_floor.regime_status()
            from . import market_regime
            await market_regime.notify_transition(r)
        except Exception as e:
            logger.warning("regime job: %s", e)
    _scheduler.add_job(
        _regime_job,
        CronTrigger(day_of_week="mon-fri", hour="9-16", minute="*/30", timezone=ET),
        id="regime_gate", replace_existing=True,
    )

    # Position and broker monitor every minute during the requested 24/5
    # window: Sunday 20:00 ET through Friday 19:55 ET.
    async def _day_start_equity_snapshot_job():
        try:
            from . import safety
            result = await safety.snapshot_day_start_equity(source="scheduler_0928")
            await log_activity("Daily loss baseline refreshed", "info", result)
        except Exception as e:
            logger.warning("daily loss baseline: %s", e)
    _scheduler.add_job(
        _day_start_equity_snapshot_job,
        CronTrigger(day_of_week="mon-fri", hour=9, minute=28, timezone=ET),
        id="daily_loss_baseline_0928",
        replace_existing=True,
    )

    async def _position_monitor():
        """One-minute Public protection lane.

        Keep this intentionally narrow. A slow scorecard, rebalance, or
        options analysis must never consume the next ratchet/exit interval.
        """
        failures: list[dict[str, str]] = []
        coverage_degraded: dict[str, Any] = {}
        public_ratchet_status: dict[str, Any] = {"skipped": True, "reason": "public_execution_unavailable"}
        protection_coverage: dict[str, Any] = {"skipped": True, "reason": "public_execution_unavailable"}
        public_protection: dict[str, Any] = {"skipped": True, "reason": "not_run"}
        try:
            try:
                from . import public_execution
                if public_execution.enabled():
                    try:
                        public_reconciliation = await public_execution.reconcile()
                        if not public_reconciliation.get("skipped") and not public_reconciliation.get("ok", True):
                            failures.append({"stage": "public_reconciliation", "reason": "reconciliation_degraded"})
                    except Exception as exc:
                        failures.append({"stage": "public_reconciliation", "reason": exc.__class__.__name__})
                        logger.exception("Public reconciliation failed; independent exits will still run")
                    # Exit protection is the only Public responsibility that
                    # must run every minute. It goes before ratchets, phase
                    # trims, scoring, and replacement work so a breached stop
                    # cannot wait behind lower-priority account requests.
                    try:
                        public_protection = await public_execution.process_protective_exits()
                        if not public_protection.get("skipped") and not public_protection.get("ok", True):
                            failures.append({"stage": "public_protective_exits", "reason": public_protection.get("reason") or "protective_exit_degraded"})
                    except Exception as exc:
                        failures.append({"stage": "public_protective_exits", "reason": exc.__class__.__name__})
                        logger.exception("Public protective exit monitor failed")
                    try:
                        from . import pm_ratchet
                        public_ratchet_status = await pm_ratchet.process_open_ratchets(broker_base="public")
                        if not public_ratchet_status.get("ok", True):
                            failures.append({"stage": "public_pm_ratchet", "reason": public_ratchet_status.get("reason") or "ratchet_degraded"})
                        elif public_ratchet_status.get("degraded"):
                            coverage_degraded["public_ratchet"] = {
                                "reason": public_ratchet_status.get("reason") or "quote_coverage_degraded",
                                "status": public_ratchet_status.get("quote_coverage_status") or "partial",
                                "unpriced": public_ratchet_status.get("unpriced") or [],
                            }
                            if public_ratchet_status.get("quote_coverage_status") == "unavailable":
                                failures.append({"stage": "public_pm_ratchet", "reason": "no_fresh_position_marks"})
                    except Exception as exc:
                        public_ratchet_status = {"ok": False, "reason": exc.__class__.__name__}
                        failures.append({"stage": "public_pm_ratchet", "reason": exc.__class__.__name__})
                        logger.exception("Public PM ratchet failed")
                    # Coverage is a read-only truth check. Keep it out of the
                    # entry gate: a broker routing limitation must be visible
                    # without stopping monitoring or new-entry evaluation.
                    protection_coverage = await public_execution.protection_coverage()
                    unresolved = int(protection_coverage.get("managed_unresolved_unprotected_open") or 0)
                    if unresolved:
                        failures.append({
                            "stage": "public_protection_coverage",
                            "reason": f"{unresolved}_positions_without_managed_exit_coverage",
                        })
                    elif protection_coverage.get("monitored_exit_only_open", 0):
                        failures.append({
                            "stage": "public_protection_coverage",
                            "reason": f"{protection_coverage['monitored_exit_only_open']}_positions_without_current_exit_coverage",
                        })
                        coverage_degraded["public_protection"] = {
                            "reason": "terminal_exit_coverage_unavailable_quote_or_session",
                            "monitored_exit_only_open": protection_coverage["monitored_exit_only_open"],
                        }
            except Exception as exc:
                failures.append({"stage": "public_reconciliation", "reason": exc.__class__.__name__})
                logger.exception("Public execution reconciliation failed")
        except Exception as e:
            failures.append({"stage": "position_monitor", "reason": e.__class__.__name__})
            logger.warning("position monitor: %s", e)
        return {
            "ok": not failures,
            "failures": failures,
            "pm_ratchet": public_ratchet_status,
            "protection_coverage": protection_coverage,
            "protective_exits": public_protection,
            "coverage_degraded": coverage_degraded,
        }

    async def _position_management_monitor() -> dict[str, Any]:
        """Five-minute management lane, isolated from protective monitoring."""
        failures: list[dict[str, str]] = []
        rebalance_status: dict[str, Any] = {"skipped": True, "reason": "public_execution_unavailable"}
        portfolio_score_status: dict[str, Any] = {"skipped": True, "reason": "public_execution_unavailable"}
        public_phase_status: dict[str, Any] = {"skipped": True, "reason": "public_execution_unavailable"}
        try:
            await _yield_to_protection_lane()
            from . import options_desk, tail_hunter, safety
            try:
                from . import public_execution
                if public_execution.enabled():
                    try:
                        public_phase_status = await public_execution.process_public_phase_exits()
                        if not public_phase_status.get("skipped") and not public_phase_status.get("ok", True):
                            failures.append({"stage": "public_phase_exits", "reason": public_phase_status.get("reason") or "phase_exit_degraded"})
                    except Exception as exc:
                        public_phase_status = {"ok": False, "reason": exc.__class__.__name__}
                        failures.append({"stage": "public_phase_exits", "reason": exc.__class__.__name__})
                        logger.exception("Public phase exit monitor failed")
                    from . import pm_portfolio, pm_rebalance
                    try:
                        portfolio_score_status = await pm_portfolio.run_portfolio_monitor()
                        if not portfolio_score_status.get("ok") and not portfolio_score_status.get("skipped"):
                            failures.append({"stage": "pm_portfolio_scores", "reason": portfolio_score_status.get("reason") or "score_persist_failed"})
                    except Exception as exc:
                        portfolio_score_status = {"ok": False, "reason": exc.__class__.__name__}
                        failures.append({"stage": "pm_portfolio_scores", "reason": exc.__class__.__name__})
                        logger.exception("PM portfolio scoring failed")
                    try:
                        rebalance_status = await pm_rebalance.run_rebalance_cycle()
                        rebalance_errors = rebalance_status.get("errors") or (rebalance_status.get("reconciled") or {}).get("errors")
                        if not rebalance_status.get("skipped") and rebalance_errors:
                            failures.append({"stage": "pm_rebalance", "reason": "rebalance_errors"})
                    except Exception as exc:
                        rebalance_status = {"ok": False, "reason": exc.__class__.__name__}
                        failures.append({"stage": "pm_rebalance", "reason": exc.__class__.__name__})
                        logger.exception("PM rebalance failed")
            except Exception as exc:
                failures.append({"stage": "public_management", "reason": exc.__class__.__name__})
                logger.exception("Public management monitor failed")
            try:
                await safety.check_daily_loss(source="position_management_monitor")
            except Exception as exc:
                failures.append({"stage": "daily_loss_check", "reason": exc.__class__.__name__})
                logger.warning("daily loss breaker: %s", exc)
            for stage, operation in (
                ("options_monitor", lambda: options_desk.monitor_open_positions(enforce_hard_stop=True)),
                ("tail_monitor", tail_hunter.monitor_tail_positions),
            ):
                try:
                    await operation()
                except Exception as exc:
                    failures.append({"stage": stage, "reason": exc.__class__.__name__})
                    logger.exception("%s failed", stage)
        except Exception as exc:
            failures.append({"stage": "position_management", "reason": exc.__class__.__name__})
            logger.exception("Position management monitor failed")
        return {
            "ok": not failures,
            "failures": failures,
            "public_phase_exits": public_phase_status,
            "pm_rebalance": rebalance_status,
            "pm_portfolio_scores": portfolio_score_status,
        }

    async def _send_position_monitor_failure(failures: list[dict[str, str]], stage: str = "monitor"):
        if not failures or not os.environ.get("TELEGRAM_CHAT_ID"):
            return
        details = ", ".join(f"{item.get('stage', 'unknown')}={item.get('reason', 'unknown')}" for item in failures[:5])
        incident = _monitor_incident_key(failures)
        state_key = f"position_monitor_alert:{stage}"
        db = get_db()
        prior = await db.bot_state.find_one({"_id": state_key}, {"_id": 0}) or {}
        if prior.get("active") and prior.get("healthy_since"):
            await db.bot_state.update_one({"_id": state_key}, {"$set": {"healthy_since": None}})
        if prior.get("active") and _canonical_monitor_incident(prior.get("incident")) == incident:
            await db.bot_state.update_one({"_id": state_key}, {"$set": {
                "incident": incident, "details": details, "last_seen_at": _now_iso(), "healthy_since": None,
            }})
            return
        coverage_only = incident == "PUBLIC_EXIT_COVERAGE_DEGRADED"
        title = "CASE CAPITAL | PORTFOLIO PROTECTION DEGRADED" if coverage_only else "CASE CAPITAL | PORTFOLIO MONITOR FAILURE"
        action = (
            "Action: usable current Public prices or supported exit sessions are unavailable. Monitoring continues; no sale or protection is implied."
            if coverage_only
            else "Action: monitor status requires review; no new risk is authorized by this alert."
        )
        sent = await telegram_service.send_message(
            f"<b>{title}</b>\n"
            f"<code>{datetime.now(ET).strftime('%b %d %H:%M:%S ET')}</code>\n\n"
            f"Stage: <b>{stage}</b>\n"
            f"Incident: <code>{incident}</code>\n"
            f"Failures: <code>{details}</code>\n"
            f"{action}",
            chat_id=os.environ.get("TELEGRAM_CHAT_ID"),
        )
        if sent:
            await db.bot_state.update_one(
                {"_id": state_key},
                {"$set": {"active": True, "incident": incident, "details": details, "updated_at": _now_iso(), "healthy_since": None}},
                upsert=True,
            )

    async def _clear_position_monitor_failure(stage: str) -> None:
        state_key = f"position_monitor_alert:{stage}"
        db = get_db()
        prior = await db.bot_state.find_one({"_id": state_key}, {"_id": 0}) or {}
        if prior.get("active"):
            now = datetime.now(timezone.utc)
            try:
                healthy_since = datetime.fromisoformat(str(prior.get("healthy_since")).replace("Z", "+00:00"))
                healthy_seconds = (now - healthy_since).total_seconds()
                stable = healthy_seconds >= 120
                if healthy_seconds < 0:
                    healthy_since = None
            except (TypeError, ValueError):
                stable = False
                healthy_since = None
            if not stable:
                if healthy_since is None:
                    await db.bot_state.update_one({"_id": state_key}, {"$set": {"healthy_since": now.isoformat()}})
                return
        if prior.get("active") and os.environ.get("TELEGRAM_CHAT_ID"):
            sent = await telegram_service.send_message(
                f"<b>CASE CAPITAL | PORTFOLIO MONITOR RECOVERED</b>\n"
                f"<code>{datetime.now(ET).strftime('%b %d %H:%M:%S ET')}</code>\n\n"
                f"Stage: <b>{stage}</b>\n"
                f"Recovered incident: <code>{prior.get('incident') or 'UNKNOWN'}</code>",
                chat_id=os.environ.get("TELEGRAM_CHAT_ID"),
            )
            if not sent:
                return
        await db.bot_state.update_one(
            {"_id": state_key},
            {"$set": {"active": False, "recovered_at": _now_iso()}},
            upsert=True,
        )
    async def _position_monitor_with_snapshot():
        management: dict[str, dict] = {}
        try:
            result = await _position_monitor()
            management["legacy_position_monitor"] = result
            management["pm_ratchet"] = result.get("pm_ratchet") or {"skipped": True, "reason": "not_run"}
            if not result.get("ok"):
                await _send_position_monitor_failure(result.get("failures") or [], "critical")
            else:
                await _clear_position_monitor_failure("critical")
        except Exception as e:
            logger.warning("position monitor wrapper: %s", e)
            management["legacy_position_monitor"] = {"ok": False, "reason": e.__class__.__name__}
            await _send_position_monitor_failure([{"stage": "monitor_wrapper", "reason": e.__class__.__name__}], "critical")
        try:
            snapshot = await persist_live_position_snapshot(
                triggered_by="scheduler_position_monitor_1m_24_5",
                management=management,
            )
            # The watchdog must observe the Public monitor itself, not a
            # generic snapshot that another job can overwrite moments later.
            await get_db().bot_state.update_one(
                {"_id": "public_position_monitor_latest"},
                {"$set": {
                    "snapshot_at": snapshot["snapshot_at"],
                    "monitor_ok": bool((management.get("legacy_position_monitor") or {}).get("ok")),
                    "management": management,
                    "triggered_by": "scheduler_position_monitor_1m_24_5",
                }},
                upsert=True,
            )
            totals = snapshot.get("totals") or {}
            await log_activity(
                f"Live position snapshot: {totals.get('positions', 'UNKNOWN')} positions, "
                f"{totals.get('open_orders', 'UNKNOWN')} open orders, "
                f"unrealized={totals.get('unrealized_pl', 'UNKNOWN')}",
                "info" if snapshot.get("ok") else "warning",
                snapshot,
            )
        except Exception as e:
            logger.warning("position monitor snapshot: %s", e)
            await _send_position_monitor_failure([{"stage": "snapshot_persist", "reason": e.__class__.__name__}], "snapshot")

    async def _position_management_with_status():
        try:
            result = await _position_management_monitor()
            await get_db().bot_state.update_one(
                {"_id": "public_position_management_latest"},
                {"$set": {"updated_at": _now_iso(), "management": result}},
                upsert=True,
            )
            if not result.get("ok"):
                await _send_position_monitor_failure(result.get("failures") or [], "management")
            else:
                await _clear_position_monitor_failure("management")
        except Exception as exc:
            logger.exception("Position management wrapper failed")
            await _send_position_monitor_failure([{"stage": "management_wrapper", "reason": exc.__class__.__name__}], "management")

    async def _public_spread_watch():
        if not public_monitor_window_open():
            return
        from . import spread_watch
        try:
            now = datetime.now(timezone.utc)
            # A watch retry must not take the scan lock just before a scheduled
            # scan. Quote observations continue even in the reserved window.
            scan_ids = {tag for tag, _, _ in STOCK_SCAN_CADENCE_ET}
            scan_soon = any(
                job.id in scan_ids and job.next_run_time
                and 0 <= (job.next_run_time - now).total_seconds() < 120
                for job in _scheduler.get_jobs()
            )
            await spread_watch.check(now=now, allow_submission=not scan_soon)
        except Exception as exc:
            logger.warning("Public spread watch skipped this minute: %s", type(exc).__name__)

    _scheduler.add_job(
        _public_spread_watch,
        IntervalTrigger(minutes=1, timezone=ET),
        id="public_spread_watch", replace_existing=True, max_instances=1,
        coalesce=True, misfire_grace_time=10,
    )
    _scheduler.add_job(
        _position_monitor_with_snapshot,
        OrTrigger([
            CronTrigger(day_of_week="sun", hour="20-23", minute="*", timezone=ET),
            CronTrigger(day_of_week="mon-thu", hour="0-23", minute="*", timezone=ET),
            CronTrigger(day_of_week="fri", hour="0-19", minute="*", timezone=ET),
        ]),
        id="position_monitor", replace_existing=True,
    )
    _scheduler.add_job(
        _position_management_with_status,
        OrTrigger([
            CronTrigger(day_of_week="sun", hour="20-23", minute="*/5", timezone=ET),
            CronTrigger(day_of_week="mon-thu", hour="0-23", minute="*/5", timezone=ET),
            CronTrigger(day_of_week="fri", hour="0-19", minute="*/5", timezone=ET),
        ]),
        id="position_management_5m", replace_existing=True,
    )

    async def _position_monitor_watchdog():
        """Alert when the one-minute monitor has not produced a fresh snapshot."""
        try:
            from . import public_execution
            if not public_execution.enabled() or not public_monitor_window_open():
                return
            latest = await get_db().bot_state.find_one(
                {"_id": "public_position_monitor_latest"},
                {"_id": 0, "snapshot_at": 1, "triggered_by": 1},
            ) or {}
            raw = latest.get("snapshot_at")
            if isinstance(raw, str):
                fetched = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            elif isinstance(raw, datetime):
                fetched = raw
            else:
                fetched = None
            from datetime import timezone
            if fetched and fetched.tzinfo is None:
                fetched = fetched.replace(tzinfo=timezone.utc)
            age_seconds = (datetime.now(timezone.utc) - fetched).total_seconds() if fetched else None
            if age_seconds is None or age_seconds > 3 * 60:
                await _send_position_monitor_failure(
                    [{"stage": "monitor_watchdog", "reason": "missing_or_stale_snapshot"}],
                    "watchdog",
                )
            else:
                await _clear_position_monitor_failure("watchdog")
        except Exception as exc:
            logger.exception("position monitor watchdog failed")
            await _send_position_monitor_failure([{"stage": "watchdog", "reason": exc.__class__.__name__}], "watchdog")

    _scheduler.add_job(
        _position_monitor_watchdog,
        IntervalTrigger(minutes=1),
        id="position_monitor_watchdog_1m",
        replace_existing=True,
    )
    _scheduler.add_job(
        _lottery_active_monitor_job,
        OrTrigger([
            CronTrigger(day_of_week="sun", hour="20-23", minute="*/5", timezone=ET),
            CronTrigger(day_of_week="mon-thu", hour="0-23", minute="*/5", timezone=ET),
            CronTrigger(day_of_week="fri", hour="0-19", minute="*/5", timezone=ET),
        ]),
        id="lottery_active_monitor_5m",
        replace_existing=True,
    )

    async def _execution_authority_refresh_job():
        try:
            await _yield_to_protection_lane()
            from . import options_desk

            snapshot = await persist_live_position_snapshot(triggered_by="scheduler_execution_authority_5m")
            risk = await options_desk.monitor_open_positions(enforce_hard_stop=False)
            await log_activity(
                f"Execution authority refresh: {(snapshot.get('totals') or {}).get('positions', 'UNKNOWN')} positions, "
                f"{risk.get('positions_checked', 0)} option risk marks",
                "warn" if risk.get("errors") else "info",
                {
                    "snapshot_at": snapshot.get("snapshot_at"),
                    "positions": (snapshot.get("totals") or {}).get("positions"),
                    "options_checked": risk.get("positions_checked", 0),
                    "errors": risk.get("errors", []),
                },
            )
        except Exception as e:
            logger.warning("execution authority refresh: %s", e)
    _scheduler.add_job(
        _execution_authority_refresh_job,
        IntervalTrigger(minutes=5),
        id="execution_authority_refresh_5m",
        replace_existing=True,
    )

    async def _research_lab_job():
        try:
            from . import research_lab
            res = await research_lab.refresh_snapshot(triggered_by="scheduler")
            stats = res.get("stats", {})
            await log_activity(
                f"R&D refresh: decisions={stats.get('reconstructed_decisions', 0)} "
                f"matured={stats.get('matured_outcomes', 0)} experiments={stats.get('active_experiments', 0)}",
                "info",
            )
        except Exception as e:
            logger.warning("research lab refresh: %s", e)
    _scheduler.add_job(
        _research_lab_job,
        IntervalTrigger(hours=1),
        id="research_lab_hourly_refresh",
        replace_existing=True,
    )

    async def _schedule_watchdog_job():
        try:
            from . import schedule_control
            result = await schedule_control.watchdog(auto_fix=True, max_repairs=4, critical_only=False)
            summary = (result.get("event") or {}).get("summary") or {}
            if summary.get("critical_stale_after", 0):
                try:
                    from . import telegram_events
                    await telegram_events.emit_event(
                        "scheduler_watchdog_stale_sources",
                        severity="warning",
                        scope="quality",
                        title="Scheduler watchdog found stale sources",
                        summary=(
                            f"{summary.get('critical_stale_after', 0)} critical source(s) still stale "
                            f"after {summary.get('repairs_attempted', 0)} repair attempt(s)."
                        ),
                        details=summary,
                        priority="summary",
                    )
                except Exception:
                    pass
        except asyncio.CancelledError:
            # Service shutdown cancels in-flight repair work. Treat that as a
            # normal lifecycle transition rather than a monitor failure.
            return
        except Exception as e:
            logger.warning("schedule watchdog: %s", e)
    _scheduler.add_job(
        _schedule_watchdog_job,
        IntervalTrigger(minutes=10),
        id="schedule_watchdog_10m",
        replace_existing=True,
    )

    # v5.0 - daily database backup at 2am ET
    async def _db_backup():
        try:
            from .db import get_db
            db = get_db()
            stats = await db.command("dbStats")
            await db.bot_state.update_one(
                {"_id": "last_backup"},
                {"$set": {"timestamp": _now_iso(),
                            "collections": stats.get("collections"),
                            "data_size": stats.get("dataSize")}},
                upsert=True,
            )
            await log_activity("Daily DB stats checkpoint stored", "info")
        except Exception as e:
            logger.warning("db backup: %s", e)
    _scheduler.add_job(
        _db_backup,
        CronTrigger(hour=2, minute=0, timezone=ET),
        id="db_backup", replace_existing=True,
    )

    # v5.0 - Trade Floor weekly recalibration - Sunday 03:00 ET
    async def _options_research_review():
        try:
            from . import options_research
            result = await options_research.weekly_review()
            await log_activity("Options Sunday research review completed", "info", result)
        except Exception as exc:
            logger.exception("Options Sunday research review failed: %s", exc.__class__.__name__)
            await log_activity("Options Sunday research review failed", "error",
                               {"error_type": exc.__class__.__name__})
    _scheduler.add_job(
        _options_research_review,
        CronTrigger(day_of_week="sun", hour=2, minute=50, timezone=ET),
        id="options_research_sunday_review", replace_existing=True,
    )

    # Review is research-only and does not feed automatic coefficient updates.
    async def _tf_recal():
        try:
            from . import trade_floor_learning
            await trade_floor_learning.recalibrate()
        except Exception as e:
            logger.warning("tf recal: %s", e)
    _scheduler.add_job(
        _tf_recal,
        CronTrigger(day_of_week="sun", hour=3, minute=0, timezone=ET),
        id="tf_engine_recal", replace_existing=True,
    )
    # Learning cycle - Sunday 02:00 ET weekly
    async def _learning_job():
        try:
            res = await learning_engine.run_learning_cycle()
            if res.get("insights") and os.environ.get("TELEGRAM_CHAT_ID"):
                msg = (
                    "<b>CASE CAPITAL | LEARNING CYCLE</b>\n"
                    f"<code>{datetime.now(ET).strftime('%b %d %H:%M ET')}</code>\n\n"
                    f"Trades analyzed: <b>{res.get('trades', 0)}</b>\n"
                    f"Overall win rate: <b>{res.get('win_rate', 0):.1%}</b>\n"
                    f"Shadow proposals: <b>{res.get('proposed_change_count', 0)}</b> | Applied: <b>0</b>\n\n"
                    "<b>Insights:</b>\n" + "\n".join(f"- {i}" for i in res["insights"][:5])
                )
                await telegram_service.send_message(msg)
        except Exception as e:
            logger.exception("learning cycle failed: %s", e)

    _scheduler.add_job(
        _learning_job,
        CronTrigger(day_of_week="sun", hour=2, minute=0, timezone=ET),
        id="learning_cycle",
        replace_existing=True,
    )
    async def _lottery_learning_job():
        try:
            from . import lottery_grader
            res = await lottery_grader.run_learning_cycle(triggered_by="scheduler")
            await log_activity(
                f"Lottery Learning cycle: {res.get('sample_count', 0)} closed tickets, "
                f"{len(res.get('changes') or [])} changes",
                "info",
                {"status": (res.get("learned_config") or {}).get("status")},
            )
        except Exception as e:
            logger.exception("lottery learning cycle failed: %s", e)

    _scheduler.add_job(
        _lottery_learning_job,
        CronTrigger(day_of_week="sun", hour=2, minute=20, timezone=ET),
        id="lottery_learning_cycle",
        replace_existing=True,
    )
    # PM policy grading is deliberately shadow-only. It writes a scorecard
    # from dated PM decisions but never changes thresholds or execution.
    async def _pm_policy_learning_job():
        try:
            from . import pm_policy
            res = await pm_policy.run_shadow_learning(horizon_days=1)
            await log_activity(
                f"PM shadow learning: {res.get('resolved_outcomes', 0)} resolved decisions",
                "info",
                {"mode": res.get("mode"), "unavailable_prices": res.get("unavailable_prices", 0)},
            )
        except Exception as e:
            logger.exception("PM shadow learning failed: %s", e)

    _scheduler.add_job(
        _pm_policy_learning_job,
        CronTrigger(day_of_week="sun", hour=2, minute=40, timezone=ET),
        id="pm_policy_shadow_learning",
        replace_existing=True,
    )
    async def _equity_shadow_lab_job():
        try:
            await _yield_to_protection_lane()
            from . import equity_shadow_lab
            await asyncio.wait_for(equity_shadow_lab.run(), timeout=90)
        except Exception as exc:
            logger.warning("Equity shadow research unavailable: %s", type(exc).__name__)

    _scheduler.add_job(
        _equity_shadow_lab_job,
        CronTrigger(minute=40, timezone=ET),
        id="equity_shadow_lab", replace_existing=True, max_instances=1, coalesce=True,
    )
    async def _forward_hold_study_job():
        try:
            await _yield_to_protection_lane()
            from . import forward_hold_study
            await asyncio.wait_for(forward_hold_study.run(), timeout=75)
        except Exception as exc:
            logger.warning("Forward holding study unavailable: %s", type(exc).__name__)

    _scheduler.add_job(
        _forward_hold_study_job,
        CronTrigger(minute=50, timezone=ET),
        id="forward_hold_study", replace_existing=True, max_instances=1, coalesce=True,
    )
    # External prediction-market evidence is opt-in and research-only.  This
    # job refreshes only explicitly verified bindings and cannot place trades.
    async def _prediction_market_refresh():
        try:
            from . import prediction_markets
            result = await prediction_markets.refresh_bound_markets()
            if not result.get("skipped"):
                await log_activity("Prediction-market evidence refreshed", "info", result)
        except Exception as e:
            logger.warning("prediction-market refresh failed: %s", e)

    _scheduler.add_job(
        _prediction_market_refresh,
        CronTrigger(minute=15, timezone=ET),
        id="prediction_market_research_refresh",
        replace_existing=True,
    )
    async def _truth_review_weekly_job():
        try:
            from . import truth_review
            packet = await truth_review.weekly_packet(force_refresh=True)
            await log_activity(
                f"Truth Review weekly packet: {packet.get('overall', {}).get('rating')} "
                f"{packet.get('overall', {}).get('score')}/100",
                "info",
                {"week_of": packet.get("week_of")},
            )
        except Exception as e:
            logger.exception("truth review weekly packet failed: %s", e)

    _scheduler.add_job(
        _truth_review_weekly_job,
        CronTrigger(day_of_week="sun", hour=19, minute=50, timezone=ET),
        id="truth_review_weekly_packet",
        replace_existing=True,
    )
    async def _strategy_evidence_job():
        try:
            from . import strategy_evidence
            result = await strategy_evidence.refresh()
            await log_activity("Strategy evidence refreshed (research only)", "info" if result.get("ok") else "warn",
                               {"observations": result.get("observations"), "scorecards": len(result.get("scorecards") or []),
                                "truncated": result.get("truncated"), "provider_errors": result.get("provider_errors")})
        except Exception as exc:
            logger.exception("strategy evidence refresh failed: %s", exc)
    _scheduler.add_job(
        _strategy_evidence_job,
        CronTrigger(day_of_week="mon-fri", hour=21, minute=15, timezone=ET),
        id="strategy_evidence_nightly", replace_existing=True, max_instances=1,
    )
    _scheduler.start()
    logger.info(
        "Scheduler: stock scans 00:00/08:00/10:00/12:00/15:00/18:30 + Lottery League 8:45/9:36/10:00/12:00/15:35 "
        "+ Options pre-open 09:35 + 1m Public position monitor + 5m active lottery monitor + alerts/flow/P&L/learning"
    )


def shutdown_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        _scheduler = None


def jobs_status() -> list[dict]:
    """Runtime APScheduler jobs for the QC Scheduler tab."""
    if not _scheduler:
        return []
    rows = []
    for job in _scheduler.get_jobs():
        rows.append({
            "id": job.id,
            "name": getattr(job.func, "__name__", str(job.func)),
            "trigger": str(job.trigger),
            "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
            "pending": bool(getattr(job, "pending", False)),
        })
    rows.sort(key=lambda r: (r.get("next_run_time") or "9999", r.get("id") or ""))
    return rows
