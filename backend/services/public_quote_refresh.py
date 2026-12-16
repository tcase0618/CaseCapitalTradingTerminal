"""Bounded Public-only quote recovery; receipt time never makes a price fresh."""
import asyncio
import math
import os
from datetime import datetime, timezone


_WIDE_SPREAD = "public_execution_quote_spread_too_wide"


def diagnose(row, *, received_at=None):
    from . import public_execution as execution, safety
    from .scheduler import public_monitor_window_open

    quote, reason = execution._execution_quote(row, side="BUY")
    provider_time = execution._execution_quote_timestamp(row)
    fresh, age = safety.quote_is_fresh({"ts": provider_time})
    bid, ask = execution._quote_sides(row)
    mid = (bid+ask)/2 if math.isfinite(bid) and math.isfinite(ask) and bid > 0 and ask >= bid else None
    outcome = str(row.get("outcome") or "").upper()
    state = "EXECUTABLE" if fresh and quote else "PROVIDER_STALE_BID_ASK" if age is not None and not fresh else "PROVIDER_TIMESTAMP_UNVERIFIABLE" if age is None else "INVALID_OR_WIDE_MARKET"
    if outcome and outcome != "SUCCESS": state = "PROVIDER_REPORTED_FAILURE"
    return {"fresh": bool(fresh and quote), "source": "public", "price": (quote or {}).get("limit_price"),
            "bid": bid if math.isfinite(bid) and bid > 0 else None,
            "ask": ask if math.isfinite(ask) and ask > 0 else None,
            "spread_bps": (ask-bid)/mid*10000 if mid else None,
            "spread_cap_bps": execution._max_equity_spread_bps(),
            "quote_time": provider_time, "age_seconds": age, "quote_reason": reason,
            "provider_data_state": state, "monitor_window_open": public_monitor_window_open(),
            "response_received_at": received_at, "receipt_time_used_for_execution": False}


async def fetch(client, symbols, *, attempts=None, recover_spread=False):
    from . import public_execution as execution

    tickers = sorted({str(s).upper().strip() for s in symbols if s and str(s).strip()})
    limit = attempts if attempts is not None else execution._num(os.getenv("EXECUTION_FRESHNESS_ATTEMPTS"), 2)
    limit = max(1, min(3, int(limit))) if math.isfinite(limit) else 2
    delay = max(0.0, min(5.0, execution._num(os.getenv("EXECUTION_FRESHNESS_RETRY_SECONDS"), .25)))
    timeout = max(1.0, min(20.0, execution._num(os.getenv("PUBLIC_EXECUTION_QUOTE_TIMEOUT_SECONDS"), 10)))
    raw, diagnostics, errors, pending = {}, {}, [], set(tickers)
    used = 0

    async def sample(targets, attempt, request_timeout):
        request_error = None
        try:
            payload = await asyncio.wait_for(client.quotes(targets), timeout=request_timeout)
            by_symbol = {execution._symbol(row): row for row in execution._quotes(payload) if isinstance(row, dict)}
        except Exception as exc:
            request_error = "public_quote_refresh:"+type(exc).__name__
            errors.append(request_error)
            by_symbol = {}
        received = datetime.now(timezone.utc).isoformat()
        for ticker in targets:
            row = by_symbol.get(ticker) or {}
            raw[ticker] = row
            diagnostics[ticker] = {"ticker": ticker, "attempt": attempt, **diagnose(row, received_at=received)}
            if not row:
                diagnostics[ticker].update(
                    provider_data_state="PROVIDER_REQUEST_FAILED" if request_error else "PROVIDER_QUOTE_MISSING",
                    quote_reason=request_error or "public_quote_missing_for_symbol",
                )
            if diagnostics[ticker]["fresh"]: pending.discard(ticker)

    for attempt in range(1, limit+1):
        if not pending: break
        used = attempt
        await sample(sorted(pending), attempt, timeout)
        if pending and attempt < limit and delay: await asyncio.sleep(delay)

    wide = {
        ticker: diagnostics[ticker]["spread_bps"]
        for ticker in sorted(pending)
        if recover_spread and diagnostics[ticker]["provider_data_state"] == "INVALID_OR_WIDE_MARKET"
        and diagnostics[ticker]["quote_reason"] == _WIDE_SPREAD
    }
    if wide:
        # Don't immediately read the same book again or prolong the cycle
        # on another illiquid or unavailable quote.
        await asyncio.sleep(1.5)
        used += 1
        await sample(list(wide), used, min(timeout, 3.0))
        for ticker, previous in wide.items():
            diagnostics[ticker].update(
                spread_recheck=True,
                spread_before_recheck_bps=previous,
                spread_recovered=diagnostics[ticker]["fresh"],
            )
    return {"quotes": [raw[t] for t in tickers if raw.get(t)], "rows": [diagnostics[t] for t in tickers],
            "attempts": used, "max_attempts": limit+int(recover_spread), "fresh": len(tickers)-len(pending),
            "stale": len(pending), "errors": errors, "checked_at": datetime.now(timezone.utc).isoformat()}
