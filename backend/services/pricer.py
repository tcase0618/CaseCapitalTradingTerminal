"""Unified price fetcher — Alpaca extended/24h feeds primary,
with provider fallbacks. All functions are async and never raise.

Fallback endpoints used when Alpaca is unavailable:
- /v2/aggs/ticker/{ticker}/prev        → previous trading day OHLC (latest close)
- /v2/aggs/ticker/{ticker}/range/1/day/{from}/{to}  → daily aggregates

Caching:
- price_cache (PostgreSQL) — 10-minute TTL for latest closes
- price_history_cache (PostgreSQL) — 24h TTL for daily series

Public API:
- get_latest_close(ticker)
- batch_latest_closes(tickers)
- get_close_on_date(ticker, date_iso)
- get_history(ticker, days)
- get_history_range(ticker, from_iso, to_iso)
- batch_history(tickers, days)   → {ticker: {date_iso: close}}
- refresh_price(ticker)          → force-refresh single ticker
- clear_cache()
"""
from __future__ import annotations
import asyncio
import math
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from .db import get_db

logger = logging.getLogger(__name__)

MASSIVE_KEY = os.environ.get("MASSIVE_API_KEY", "").strip()
MASSIVE_BASE = "https://api.polygon.io"

FINNHUB_KEY = os.environ.get("FINNHUB_API_KEY", "").strip()
FINNHUB_BASE = "https://finnhub.io/api/v1"
FINNHUB_RATE_PER_MIN = 60  # free tier hard limit

ALPACA_KEY = os.environ.get("APCA_API_KEY_ID", "").strip()
ALPACA_SECRET = os.environ.get("APCA_API_SECRET_KEY", "").strip()
ALPACA_DATA_BASE = "https://data.alpaca.markets/v2"

LATEST_TTL_MIN = 10
HISTORY_TTL_HR = 24
_SOURCE = (
    "alpaca+finnhub+massive" if (ALPACA_KEY and FINNHUB_KEY and MASSIVE_KEY)
    else "alpaca+finnhub" if (ALPACA_KEY and FINNHUB_KEY)
    else "alpaca" if ALPACA_KEY
    else "finnhub+massive" if FINNHUB_KEY and MASSIVE_KEY
    else "finnhub" if FINNHUB_KEY
    else "massive" if MASSIVE_KEY
    else "unavailable"
)


def _alpaca_credentials() -> tuple[str, str]:
    """Read credentials at call time so runtime config and tests are truthful."""
    return (
        os.environ.get("APCA_API_KEY_ID", "").strip(),
        os.environ.get("APCA_API_SECRET_KEY", "").strip(),
    )


def _provider_configured(name: str) -> bool:
    values = {
        "alpaca": _alpaca_credentials()[0],
        "finnhub": os.environ.get("FINNHUB_API_KEY", "").strip(),
        "massive": os.environ.get("MASSIVE_API_KEY", "").strip(),
    }
    return bool(values.get(name, ""))


def _public_configured() -> bool:
    try:
        from . import public_api
        return public_api.configured()
    except Exception:
        return False


def _parse_provider_ts(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        ts = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        return ts.astimezone(timezone.utc)
    except Exception:
        return None


def _age_seconds(provider_ts: Any) -> float | None:
    ts = _parse_provider_ts(provider_ts)
    if not ts:
        return None
    return max(0.0, (_now() - ts).total_seconds())


def _live_price_max_age_seconds() -> int:
    try:
        return int(os.environ.get("SCANNER_LIVE_PRICE_MAX_AGE_SECONDS", "1800"))
    except Exception:
        return 1800


def _scanner_alpaca_feeds() -> list[str | None]:
    """Feed order for scanner live pricing.

    Alpaca 24/5 overnight data uses `overnight` on Basic or `boats` on Algo
    Trader Plus. SIP/IEX cover regular and premarket/after-hours depending on
    account permissions. An empty item means "try Alpaca default feed".
    """
    raw = os.environ.get("ALPACA_SCANNER_FEEDS", "overnight,boats,delayed_sip,sip,iex,").split(",")
    feeds: list[str | None] = []
    for item in raw:
        feed = item.strip().lower()
        value = feed or None
        if value not in feeds:
            feeds.append(value)
    return feeds


async def _alpaca_trade_meta(ticker: str, *, feed: str | None = None) -> dict[str, Any] | None:
    """Alpaca latest trade with provider timestamp.

    The scanner uses this to distinguish a real overnight/premarket mark from
    a stale last-regular-session print. That distinction matters more than the
    price itself for the 00:00 and 08:00 scans.
    """
    alpaca_key, alpaca_secret = _alpaca_credentials()
    if not (alpaca_key and alpaca_secret):
        return None
    try:
        async with httpx.AsyncClient(timeout=6.0) as c:
            params: dict[str, str] = {}
            if feed:
                params["feed"] = feed
            r = await c.get(
                f"{ALPACA_DATA_BASE}/stocks/{ticker}/trades/latest",
                params=params,
                headers={
                    "APCA-API-KEY-ID": alpaca_key,
                    "APCA-API-SECRET-KEY": alpaca_secret,
                },
            )
            if r.status_code != 200:
                return None
            data = r.json()
            trade = data.get("trade") or {}
            price = trade.get("p")
            if not price:
                return None
            age_s = _age_seconds(trade.get("t"))
            is_delayed = (feed or "").lower() == "delayed_sip"
            max_age = int(os.environ.get("SCANNER_DELAYED_PRICE_MAX_AGE_SECONDS", "1200")) if is_delayed else _live_price_max_age_seconds()
            source = "alpaca_latest_trade"
            if feed:
                source = f"{source}_{feed}"
            return {
                "price": float(price),
                "source": source,
                "provider_ts": trade.get("t"),
                "age_seconds": round(age_s, 2) if age_s is not None else None,
                "fresh": bool(age_s is not None and age_s <= max_age),
                "max_age_seconds": max_age,
                "delayed": is_delayed,
                "execution_eligible": bool(not is_delayed and age_s is not None and age_s <= max_age),
                "raw": trade,
            }
    except Exception:
        return None


async def _alpaca_quote(ticker: str) -> float | None:
    """Alpaca latest trade price — primary source per v5.0 spec."""
    meta = await _alpaca_trade_meta(ticker, feed=os.environ.get("ALPACA_STOCK_FEED") or None)
    if not meta:
        meta = await _alpaca_trade_meta(ticker, feed="iex")
    return float(meta["price"]) if meta and meta.get("price") else None


def _equity_quote_index(rows, targets):
    """Reject conflicting identities, duplicate observations and non-equities."""
    result = {}
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        instrument = row.get("instrument") or {}
        if not isinstance(instrument, dict) or instrument.get("type", "EQUITY") != "EQUITY":
            continue
        names = {str(v).strip().upper() for v in (instrument.get("symbol"), row.get("symbol"), row.get("ticker"), row.get("_response_key")) if v}
        if len(names) != 1:
            continue
        symbol = names.pop()
        if symbol in seen:
            result.pop(symbol, None)
        elif symbol in targets:
            result[symbol] = row
        seen.add(symbol)
    return result


def _quotes(payload: dict[str, Any]) -> list[dict[str, Any]]:
    if not isinstance(payload, dict) or payload.get("error"):
        return []
    rows = payload.get("quotes") or payload.get("results") or payload.get("data") or []
    if isinstance(rows, dict):
        return [{**row, "_response_key": key, "symbol": row.get("symbol") or key}
                for key, row in rows.items() if isinstance(row, dict)]
    return rows if isinstance(rows, list) else []


async def live_price_meta(ticker: str, *, max_age_seconds: float | None = None, _batch=None) -> dict[str, Any]:
    """Prefer Public within the caller's freshness budget; retain stale diagnostics."""
    max_age = _live_price_max_age_seconds() if max_age_seconds is None else max(0.0, float(max_age_seconds))
    ticker = (ticker or "").upper().strip()
    empty = {
        "ticker": ticker,
        "price": None,
        "source": "unavailable",
        "provider_ts": None,
        "age_seconds": None,
        "fresh": False,
        "premarket_confirmed": False,
        "execution_eligible": False,
        "warning": "no_live_price",
    }
    if not ticker:
        return empty

    # Public is the preferred actionable quote source.  Alpaca and the other
    # providers remain fallbacks so a Public outage does not erase research.
    stale_public: dict[str, Any] | None = None
    if _public_configured():
        try:
            if _batch is None:
                from . import public_api
                async with public_api.PublicAPIClient(use_sdk=False) as client:
                    payload = await client.quotes([ticker])
                _batch = _equity_quote_index(_quotes(payload), {ticker})
            quote = _batch.get(ticker, {})
            if str(quote.get("outcome", "SUCCESS")).upper() != "SUCCESS":
                quote = {}
            price = quote.get("lastPrice") or quote.get("last") or quote.get("price") or quote.get("close")
            if price is not None and math.isfinite(float(price)) and float(price) > 0:
                # The displayed last price must use its own trade timestamp,
                # not a newer bid/ask update or the local request time.
                provider_ts = quote.get("lastTimestamp") or quote.get("updatedAt") or quote.get("timestamp")
                if not provider_ts and not (quote.get("bidTimestamp") or quote.get("askTimestamp")):
                    provider_ts = quote.get("quoteTime")
                age_s = _age_seconds(provider_ts)
                parsed_ts = _parse_provider_ts(provider_ts)
                fresh = bool(parsed_ts and parsed_ts <= _now() + timedelta(seconds=2) and age_s is not None and age_s <= max_age)
                public_meta = {
                    "ticker": ticker,
                    "price": float(price),
                    "source": "public_quote",
                    "provider_ts": provider_ts,
                    "age_seconds": round(age_s, 2) if age_s is not None else None,
                    "fresh": fresh,
                    "premarket_confirmed": fresh,
                    "delayed": False,
                    "execution_eligible": fresh,
                    "warning": None if fresh else ("public_quote_timestamp_stale" if parsed_ts else "public_quote_timestamp_unverifiable"),
                    "raw": quote,
                }
                if fresh:
                    return public_meta
                stale_public = public_meta
        except Exception as exc:
            logger.debug("public quote %s failed; falling back: %s", ticker, exc)

    preferred_feed = (os.environ.get("ALPACA_STOCK_FEED") or "").strip().lower() or None
    feeds = []
    if preferred_feed:
        feeds.append(preferred_feed)
    feeds.extend(_scanner_alpaca_feeds())
    tried_feeds: list[str | None] = []
    stale_alpaca: dict[str, Any] | None = None
    for feed in feeds:
        if feed in tried_feeds:
            continue
        tried_feeds.append(feed)
        try:
            meta = await _alpaca_trade_meta(ticker, feed=feed)
        except Exception as exc:
            logger.debug("alpaca quote %s feed %s failed: %s", ticker, feed, exc)
            continue
        if not meta:
            continue
        meta = dict(meta)
        provider_ts = _parse_provider_ts(meta.get("provider_ts"))
        age_s = _age_seconds(meta.get("provider_ts"))
        delayed = bool(meta.get("delayed") or feed == "delayed_sip")
        effective_max_age = (
            int(os.environ.get('SCANNER_DELAYED_PRICE_MAX_AGE_SECONDS', '1200'))
            if delayed and max_age_seconds is None else max_age
        )
        fresh = bool(
            (not delayed or max_age_seconds is None) and meta.get("fresh") and provider_ts
            and provider_ts <= _now() + timedelta(seconds=2)
            and age_s is not None and age_s <= effective_max_age
        )
        meta.update({
            "ticker": ticker,
            "fresh": fresh,
            "delayed": delayed,
            "execution_eligible": bool(fresh and not delayed and meta.get("execution_eligible")),
            "premarket_confirmed": bool(fresh and not delayed),
            "warning": "alpaca_delayed_sip_15m" if delayed else (None if fresh else "alpaca_trade_timestamp_stale"),
        })
        if meta.get("fresh") and not delayed:
            return meta
        if stale_alpaca is None:
            stale_alpaca = meta

    # A failed fallback must not erase the original Public evidence or timestamp.
    if stale_public is not None:
        return stale_public
    if stale_alpaca is not None:
        return stale_alpaca

    if max_age_seconds is not None:
        # The price-only Finnhub helper cannot prove a caller's timestamp budget.
        return empty
    fh_price = await _finnhub_quote(ticker)
    if fh_price is not None:
        return {
            "ticker": ticker,
            "price": float(fh_price),
            "source": "finnhub_quote",
            "provider_ts": _now().isoformat(),
            "age_seconds": 0,
            "fresh": True,
            "premarket_confirmed": False,
            "delayed": True,
            "execution_eligible": False,
            "warning": "not_confirmed_24h_market",
        }

    return empty


async def batch_live_price_meta(
    tickers: list[str],
    *,
    concurrency: int = 8,
    max_age_seconds: float | None = None,
) -> dict[str, dict[str, Any]]:
    """Fetch live scanner price metadata for a list of tickers.

    This intentionally bypasses the 10-minute close cache so scheduled scans
    can detect whether the market-data evidence actually advanced.
    """
    clean = list(dict.fromkeys(t.upper().strip() for t in tickers if isinstance(t, str) and t.strip()))
    if not clean:
        return {}
    sem = asyncio.Semaphore(max(1, min(16, concurrency)))
    batches = {}
    errors = {}
    grouped = len(clean) > 1 and _public_configured()
    if grouped:
        from . import public_api
        try:
            async with public_api.PublicAPIClient(use_sdk=False) as client:
                for start in range(0, len(clean), 50):
                    chunk = clean[start:start + 50]
                    try:
                        payload = await client.quotes(chunk)
                        rows = _equity_quote_index(_quotes(payload), set(chunk))
                        batches.update(rows)
                        for t in chunk:
                            if t not in rows:
                                errors[t] = "missing_or_invalid_quote"
                            elif str(rows[t].get("outcome", "SUCCESS")).upper() != "SUCCESS":
                                errors[t] = "unsuccessful_quote"
                    except Exception as exc:
                        errors.update(dict.fromkeys(chunk, type(exc).__name__))
                        if getattr(exc, "status_code", None) in (401, 403, 429):
                            errors.update(dict.fromkeys(clean[start + 50:], "batch_stopped"))
                            break
                    await asyncio.sleep(0)
        except Exception as exc:
            errors.update({t: type(exc).__name__ for t in clean if t not in batches})

    async def _one(t: str) -> tuple[str, dict[str, Any]]:
        async with sem:
            kwargs = {"max_age_seconds": max_age_seconds} if max_age_seconds is not None else {}
            if grouped:
                kwargs["_batch"] = batches
            try:
                meta = await live_price_meta(t, **kwargs)
            except Exception as exc:
                meta = {"ticker": t, "price": None, "source": "unavailable", "fresh": False,
                        "execution_eligible": False, "warning": type(exc).__name__}
            if t in errors:
                meta = {**meta, "public_read_error": errors[t]}
            return t, meta

    pairs = await asyncio.gather(*[_one(t) for t in clean])
    db = get_db()
    now_iso = _now().isoformat()
    for t, meta in pairs:
        if meta.get("price") is None:
            continue
        try:
            await db.price_cache.update_one(
                {"ticker": t},
                {"$set": {
                    "ticker": t,
                    "price": float(meta["price"]),
                    "fetched_at": now_iso,
                    "source": meta.get("source"),
                    "provider_ts": meta.get("provider_ts"),
                    "age_seconds": meta.get("age_seconds"),
                    "fresh": meta.get("fresh"),
                    "premarket_confirmed": meta.get("premarket_confirmed"),
                    "warning": meta.get("warning"),
                }},
                upsert=True,
            )
        except Exception:
            pass
    return {t: meta for t, meta in pairs}

# Shared HTTP client (created lazily)
_client: httpx.AsyncClient | None = None


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _today_iso() -> str:
    return _now().date().isoformat()


async def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=15.0, limits=httpx.Limits(max_keepalive_connections=20))
    return _client


def has_massive() -> bool:
    return bool(MASSIVE_KEY)


def has_finnhub() -> bool:
    return bool(FINNHUB_KEY)


def source_label() -> str:
    """Describe the research/scan price waterfall for reporting."""
    if _public_configured():
        fallback = "alpaca" if ALPACA_KEY else "finnhub" if FINNHUB_KEY else "massive" if MASSIVE_KEY else "unavailable"
        return f"public+{fallback}"
    return _SOURCE


def execution_source_label() -> str:
    """Return the source authorized for broker execution validation.

    Public is intentionally excluded here. Its quote path is useful for
    research and scan enrichment, but Alpaca must independently provide the
    execution-grade price authority for Alpaca orders.
    """
    base = os.environ.get("APCA_API_BASE_URL", "https://paper-api.alpaca.markets").strip().rstrip("/")
    if ALPACA_KEY and ALPACA_SECRET and "alpaca.markets" in base:
        return "alpaca"
    return "unavailable"


# ─────────────────────────── Finnhub primitives ───────────────────────────
# Free tier: 60 requests/min. We use a rolling-window throttle to stay under.
_finnhub_calls: list[datetime] = []
_finnhub_lock = asyncio.Lock()


async def _finnhub_throttle() -> None:
    """Block if we'd exceed 60 calls in the last 60 seconds."""
    if not FINNHUB_KEY:
        return
    async with _finnhub_lock:
        now = _now()
        cutoff = now - timedelta(seconds=60)
        # Drop old call timestamps
        _finnhub_calls[:] = [t for t in _finnhub_calls if t > cutoff]
        if len(_finnhub_calls) >= FINNHUB_RATE_PER_MIN:
            wait_for = 60 - (now - _finnhub_calls[0]).total_seconds() + 0.5
            if wait_for > 0:
                await asyncio.sleep(wait_for)
                # Re-prune after wait
                now2 = _now()
                _finnhub_calls[:] = [t for t in _finnhub_calls if t > now2 - timedelta(seconds=60)]
        _finnhub_calls.append(_now())


async def _finnhub_quote(ticker: str) -> float | None:
    """Real-time quote → returns current price `c`.
    `c=0` means Finnhub doesn't recognize the ticker."""
    if not FINNHUB_KEY:
        return None
    await _finnhub_throttle()
    try:
        c = await _get_client()
        r = await c.get(
            f"{FINNHUB_BASE}/quote",
            params={"symbol": ticker, "token": FINNHUB_KEY},
        )
        if r.status_code != 200:
            return None
        data = r.json()
        price = data.get("c")
        if price is None or price == 0:
            return None
        return float(price)
    except Exception as e:
        logger.debug("finnhub quote %s failed: %s", ticker, e)
        return None


async def _finnhub_batch(tickers: list[str], concurrency: int = 8) -> dict[str, float]:
    """Concurrent Finnhub quote fetch. Throttled to 60/min globally."""
    if not FINNHUB_KEY or not tickers:
        return {}
    sem = asyncio.Semaphore(concurrency)

    async def _one(t: str) -> tuple[str, float | None]:
        async with sem:
            return t, await _finnhub_quote(t)
    res = await asyncio.gather(*[_one(t) for t in tickers])
    return {t: p for t, p in res if p is not None and p > 0}


# ─────────────────────────── Massive primitives ───────────────────────────
async def _massive_prev_close(ticker: str) -> float | None:
    """Latest available close (previous trading day on free tier)."""
    if not MASSIVE_KEY:
        return None
    try:
        c = await _get_client()
        r = await c.get(
            f"{MASSIVE_BASE}/v2/aggs/ticker/{ticker}/prev",
            params={"adjusted": "true", "apiKey": MASSIVE_KEY},
        )
        if r.status_code != 200:
            return None
        data = r.json()
        results = data.get("results") or []
        if not results:
            return None
        return float(results[0].get("c") or 0) or None
    except Exception as e:
        logger.debug("massive prev_close %s failed: %s", ticker, e)
        return None


async def _massive_range(ticker: str, from_iso: str, to_iso: str) -> dict[str, float]:
    """Daily aggregates → {date_iso: close}."""
    if not MASSIVE_KEY:
        return {}
    try:
        c = await _get_client()
        r = await c.get(
            f"{MASSIVE_BASE}/v2/aggs/ticker/{ticker}/range/1/day/{from_iso}/{to_iso}",
            params={"adjusted": "true", "sort": "asc", "limit": 5000, "apiKey": MASSIVE_KEY},
        )
        if r.status_code != 200:
            return {}
        data = r.json()
        results = data.get("results") or []
        out: dict[str, float] = {}
        for row in results:
            t_ms = row.get("t")
            close = row.get("c")
            if not t_ms or close is None:
                continue
            d = datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).date().isoformat()
            out[d] = float(close)
        return out
    except Exception as e:
        logger.debug("massive range %s failed: %s", ticker, e)
        return {}


# Module-level grouped cache: date_iso → {ticker: close}
_grouped_cache: dict[str, dict[str, float]] = {}
_grouped_cache_at: dict[str, datetime] = {}
_grouped_lock = asyncio.Lock()


def _store_grouped(date_iso: str, values: dict[str, float]) -> None:
    now = _now()
    for key, timestamp in list(_grouped_cache_at.items()):
        if now - timestamp > timedelta(hours=1):
            _grouped_cache_at.pop(key, None)
            _grouped_cache.pop(key, None)
    _grouped_cache[date_iso] = values
    _grouped_cache_at[date_iso] = now
    # Whole-market daily maps are research caches, not execution quotes.
    while len(_grouped_cache) > 8:
        oldest = min(_grouped_cache_at, key=_grouped_cache_at.get)
        _grouped_cache_at.pop(oldest, None)
        _grouped_cache.pop(oldest, None)


async def _massive_grouped(date_iso: str) -> dict[str, float]:
    """ONE call returns close for every US stock on `date_iso`.
    Free-tier-friendly: 1 request handles 12,000+ tickers.
    Skips weekends/holidays by walking back up to 5 calendar days."""
    if not MASSIVE_KEY:
        return {}
    # Memory cache (1h TTL) — grouped data for a finished day never changes
    ts = _grouped_cache_at.get(date_iso)
    if ts and (_now() - ts) <= timedelta(hours=1):
        return _grouped_cache.get(date_iso, {})

    async with _grouped_lock:
        # Re-check under lock
        ts = _grouped_cache_at.get(date_iso)
        if ts and (_now() - ts) <= timedelta(hours=1):
            return _grouped_cache.get(date_iso, {})
        try:
            c = await _get_client()
            r = await c.get(
                f"{MASSIVE_BASE}/v2/aggs/grouped/locale/us/market/stocks/{date_iso}",
                params={"adjusted": "true", "apiKey": MASSIVE_KEY},
                timeout=30.0,
            )
            if r.status_code != 200:
                _store_grouped(date_iso, {})
                return {}
            data = r.json()
            results = data.get("results") or []
            out = {row["T"]: float(row["c"]) for row in results if row.get("T") and row.get("c") is not None}
            _store_grouped(date_iso, out)
            return out
        except Exception as e:
            logger.debug("massive grouped %s failed: %s", date_iso, e)
            return {}


async def grouped_latest() -> tuple[str, dict[str, float]]:
    """Return (effective_date, {ticker: close}) for the most recent trading day
    that has grouped data. Walks back up to 5 calendar days for weekends/holidays."""
    today = _now().date()
    # Start at yesterday — markets settle T+0 daily close after 16:00 ET, but
    # safest is to walk from yesterday.
    for offset in range(1, 7):
        d = (today - timedelta(days=offset)).isoformat()
        data = await _massive_grouped(d)
        if data:
            return d, data
    return today.isoformat(), {}


# ───────────────────────────── Cache helpers ─────────────────────────────
async def _cached_latest(ticker: str) -> float | None:
    db = get_db()
    doc = await db.price_cache.find_one({"ticker": ticker}, {"_id": 0})
    if not doc:
        return None
    try:
        ts = datetime.fromisoformat(doc["fetched_at"])
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if (_now() - ts) <= timedelta(minutes=LATEST_TTL_MIN) and doc.get("price"):
            return float(doc["price"])
    except Exception:
        pass
    return None


async def _store_latest(ticker: str, price: float, src: str) -> None:
    db = get_db()
    await db.price_cache.update_one(
        {"ticker": ticker},
        {"$set": {
            "ticker": ticker, "price": float(price),
            "fetched_at": _now().isoformat(), "source": src,
        }},
        upsert=True,
    )


async def _cached_history(ticker: str) -> dict[str, float] | None:
    db = get_db()
    doc = await db.price_history_cache.find_one({"ticker": ticker}, {"_id": 0})
    if not doc:
        return None
    try:
        ts = datetime.fromisoformat(doc["fetched_at"])
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if (_now() - ts) <= timedelta(hours=HISTORY_TTL_HR):
            closes = doc.get("closes") or {}
            if closes:
                return {k: float(v) for k, v in closes.items()}
    except Exception:
        pass
    return None


async def _store_history(ticker: str, closes: dict[str, float], src: str) -> None:
    if not closes:
        return
    db = get_db()
    await db.price_history_cache.update_one(
        {"ticker": ticker},
        {"$set": {
            "ticker": ticker, "closes": closes,
            "fetched_at": _now().isoformat(), "source": src,
        }},
        upsert=True,
    )


# ───────────────────────────── Public API ─────────────────────────────────
async def get_latest_close(ticker: str, force: bool = False) -> float | None:
    """Single-ticker latest price using the Public-first terminal waterfall."""
    ticker = (ticker or "").upper().strip()
    if not ticker:
        return None
    if not force:
        c = await _cached_latest(ticker)
        if c is not None:
            return c
    # 1) Public live quote when configured.
    if _public_configured():
        meta = await live_price_meta(ticker)
        if meta.get("source") == "public_quote" and meta.get("price"):
            await _store_latest(ticker, float(meta["price"]), "public")
            return float(meta["price"])
    # 2) Alpaca real-time execution-provider fallback.
    price = await _alpaca_quote(ticker)
    if price is not None:
        await _store_latest(ticker, price, "alpaca")
        return price
    # 3) Finnhub
    price = await _finnhub_quote(ticker)
    if price is not None:
        await _store_latest(ticker, price, "finnhub")
        return price
    # 4) Massive grouped EOD as the final non-execution fallback.
    if MASSIVE_KEY:
        _, grouped = await grouped_latest()
        if grouped and ticker in grouped:
            p = grouped[ticker]
            await _store_latest(ticker, p, "massive")
            return p
    return None


async def batch_latest_closes(tickers: list[str], force: bool = False,
                                concurrency: int = 8) -> dict[str, float | None]:
    """Latest price for many tickers.

    Strategy (Public first, Massive/Finnhub fallback):
      1. **Massive grouped daily** — 1 HTTP call returns yesterday's close for
         all 12,000+ US stocks. Free, instant, no rate-limit pain.
      2. **Finnhub /quote** — overrides Massive's EOD close with TODAY's
         intraday quote (real-time, 60 req/min). Throttled internally.
      3. Missing symbols remain unavailable rather than receiving an
         unverified third-party mark.

    All results cached in `price_cache` for `LATEST_TTL_MIN` minutes."""
    tickers = [t.upper().strip() for t in tickers if t]
    if not tickers:
        return {}

    # Honor existing cache unless force
    result: dict[str, float | None] = {}
    if not force:
        db = get_db()
        cached = await db.price_cache.find(
            {"ticker": {"$in": tickers}}, {"_id": 0},
        ).to_list(len(tickers))
        fresh_after = _now() - timedelta(minutes=LATEST_TTL_MIN)
        for c in cached:
            try:
                ts = datetime.fromisoformat(c["fetched_at"])
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if ts >= fresh_after and c.get("price"):
                    result[c["ticker"]] = float(c["price"])
            except Exception:
                pass

    missing = [t for t in tickers if t not in result]
    if not missing:
        return result

    now_iso = _now().isoformat()
    db = get_db()

    # 1) Public live quotes first. Alpaca remains the broker-boundary fallback.
    if _public_configured():
        public_meta = await batch_live_price_meta(missing, concurrency=concurrency)
        for t, meta in public_meta.items():
            if meta.get("source") == "public_quote" and meta.get("price"):
                result[t] = float(meta["price"])
                await db.price_cache.update_one(
                    {"ticker": t},
                    {"$set": {"ticker": t, "price": float(meta["price"]),
                              "fetched_at": now_iso, "source": "public"}},
                    upsert=True,
                )
        missing = [t for t in missing if t not in result]

    # 2) Massive grouped — single call gets yesterday's close for everything
    if MASSIVE_KEY:
        _, grouped = await grouped_latest()
        if grouped:
            for t in missing:
                p = grouped.get(t)
                if p is not None:
                    result[t] = float(p)
                    await db.price_cache.update_one(
                        {"ticker": t},
                        {"$set": {"ticker": t, "price": float(p),
                                  "fetched_at": now_iso, "source": "massive"}},
                        upsert=True,
                    )

    # 3) Finnhub — override with real-time quote for every ticker we want fresh
    #    (overwrites Massive's EOD close with today's intraday price)
    if FINNHUB_KEY:
        fh_data = await _finnhub_batch(missing, concurrency=concurrency)
        for t, p in fh_data.items():
            result[t] = float(p)
            await db.price_cache.update_one(
                {"ticker": t},
                {"$set": {"ticker": t, "price": float(p),
                          "fetched_at": now_iso, "source": "finnhub"}},
                upsert=True,
            )

    # Any leftovers stay None
    for t in tickers:
        result.setdefault(t, None)
    return result


async def get_history(ticker: str, days: int = 120,
                       force: bool = False) -> dict[str, float]:
    """Daily closes for the last N days. {date_iso: close}."""
    ticker = (ticker or "").upper().strip()
    if not ticker:
        return {}
    if not force:
        cached = await _cached_history(ticker)
        if cached:
            return cached
    if _public_configured():
        try:
            from . import public_api
            async with public_api.PublicAPIClient() as client:
                payload = await client.bars(ticker, days=days)
            closes = {}
            for bar in payload.get("bars") or []:
                timestamp = bar.get("timestamp") or bar.get("time")
                close = bar.get("close") or bar.get("c")
                if timestamp and close is not None:
                    closes[str(timestamp)[:10]] = float(close)
            if closes:
                closes = dict(sorted(closes.items())[-max(1, days):])
                await _store_history(ticker, closes, "public")
                return closes
        except Exception as exc:
            logger.debug("public history %s failed; falling back: %s", ticker, exc)
    to_d = _now().date()
    from_d = to_d - timedelta(days=days + 10)
    closes = await _massive_range(ticker, from_d.isoformat(), to_d.isoformat())
    if closes:
        await _store_history(ticker, closes, "massive")
    return closes


async def get_history_range(ticker: str, from_iso: str, to_iso: str,
                              force: bool = False) -> dict[str, float]:
    """Completed regular-session closes in an exact historical date range.

    Public's period is relative to *today*, not to the requested end date.
    Incomplete source windows must not masquerade as full historical data.
    Return an empty result if neither source covers all completed sessions.
    """
    ticker = (ticker or "").upper().strip()
    if not ticker:
        return {}
    try:
        from zoneinfo import ZoneInfo
        import exchange_calendars
        start = datetime.fromisoformat(from_iso).date()
        end = datetime.fromisoformat(to_iso).date()
        now = _now()
        today = now.astimezone(ZoneInfo("America/New_York")).date()
        end = min(end, today)
        if start > end:
            return {}
        calendar = exchange_calendars.get_calendar(
            "XNYS", start=(start - timedelta(days=7)).isoformat(),
            end=(end + timedelta(days=7)).isoformat(),
        )
        expected = {
            day.date().isoformat() for day in calendar.sessions_in_range(start.isoformat(), end.isoformat())
            if calendar.session_close(day).to_pydatetime() <= now
        }
    except Exception as exc:
        logger.warning("historical range calendar unavailable for %s: %s", ticker, exc.__class__.__name__)
        return {}
    if not expected:
        return {}
    def covered(rows):
        closes = {}
        for day, value in rows.items():
            try:
                value = float(value)
            except (ValueError, TypeError):
                continue
            if day in expected and math.isfinite(value) and value > 0:
                closes[day] = value
        return dict(sorted(closes.items())) if set(closes) == expected else {}
    if _public_configured():
        try:
            from . import public_api
            async with public_api.PublicAPIClient() as client:
                payload = await client.bars(ticker, days=max(1, (today - start).days + 10))
            closes = {}
            conflicts = set()
            for bar in payload.get("bars") or []:
                timestamp = bar.get("timestamp") or bar.get("time")
                close = bar.get("close") if bar.get("close") is not None else bar.get("c")
                day = str(timestamp)[:10] if timestamp else ""
                if day in expected and close is not None:
                    if day in closes and closes[day] != close:
                        conflicts.add(day)
                    closes[day] = close
            for day in conflicts:
                closes.pop(day, None)
            complete = covered(closes)
            if complete:
                return complete
            logger.debug("Public historical range incomplete %s: expected %d, received %d", ticker, len(expected), len(closes))
        except Exception as exc:
            logger.debug("public history range %s failed; falling back: %s", ticker, exc)
    # Existing configured fallback only. Never fill missing days from a current
    # quote or blend sources to fabricate a complete historical series.
    return covered(await _massive_range(ticker, start.isoformat(), end.isoformat()))


async def get_close_on_date(ticker: str, date_iso: str, *, exact: bool = False) -> float | None:
    """Close on a specific date, or the nearest prior trading day.
    Uses Massive's grouped daily endpoint — one cached request covers
    every ticker on that date."""
    ticker = (ticker or "").upper().strip()
    if not ticker or not date_iso:
        return None
    try:
        target = datetime.fromisoformat(date_iso).date()
    except Exception:
        return None
    # Walk back up to 7 calendar days to handle weekends/holidays
    if MASSIVE_KEY:
        for offset in range(1 if exact else 8):
            d = target - timedelta(days=offset)
            if d.weekday() >= 5:
                continue
            grouped = await _massive_grouped(d.isoformat())
            if grouped and ticker in grouped:
                return grouped[ticker]
        # If we got here, Massive has no data for this ticker in the window.
    # Public/Massive range fallback, preserving a missing close as missing.
    from_d = (target - timedelta(days=10)).isoformat()
    to_d = (target + timedelta(days=2)).isoformat()
    closes = await get_history_range(ticker, from_d, to_d, force=True)
    if not closes:
        return None
    if date_iso in closes:
        return closes[date_iso]
    if exact:
        return None
    sorted_d = sorted(closes.keys())
    leq = [d for d in sorted_d if d <= date_iso]
    if leq:
        return closes[leq[-1]]
    return closes[sorted_d[0]]


async def batch_history(tickers: list[str], days: int = 120,
                          force: bool = False,
                          concurrency: int = 6) -> dict[str, dict[str, float]]:
    """Returns {ticker: {date_iso: close}} for all tickers across `days`.
    Uses Massive's GROUPED endpoint per-day — 1 request per trading day
    regardless of ticker count. Massively cheaper than per-ticker range calls
    on the free tier and immune to rate limits beyond ~5 days back."""
    tickers = [t.upper().strip() for t in tickers if t]
    if not tickers:
        return {}

    # Massive grouped path — N trading days = N requests, cached for 1h each
    if MASSIVE_KEY:
        today = _now().date()
        out: dict[str, dict[str, float]] = {t: {} for t in tickers}
        ticker_set = set(tickers)
        # Walk back day-by-day. Skip weekends (Sat=5, Sun=6).
        offset = 0
        trading_days_collected = 0
        max_calendar_days = days + 20  # buffer for holidays
        while offset < max_calendar_days and trading_days_collected < days:
            d = today - timedelta(days=offset)
            offset += 1
            if d.weekday() >= 5:
                continue
            data = await _massive_grouped(d.isoformat())
            if not data:
                # Could be holiday — keep walking
                continue
            trading_days_collected += 1
            for t in ticker_set:
                px = data.get(t)
                if px is not None:
                    out[t][d.isoformat()] = float(px)
        # Fill gaps only through the configured primary historical providers.
        missing = [t for t in tickers if not out[t]]
        if missing:
            sem = asyncio.Semaphore(concurrency)

            async def _one(t: str) -> tuple[str, dict[str, float]]:
                async with sem:
                    return t, await get_history(t, days=days, force=force)
            provider_results = await asyncio.gather(*[_one(t) for t in missing])
            for t, series in provider_results:
                if series:
                    out[t] = series
        return out

    # No Massive: per-ticker range with bounded concurrency
    sem = asyncio.Semaphore(concurrency)

    async def _one(t: str) -> tuple[str, dict[str, float]]:
        async with sem:
            return t, await get_history(t, days=days, force=force)
    res = await asyncio.gather(*[_one(t) for t in tickers])
    return dict(res)


async def clear_cache() -> dict[str, int]:
    db = get_db()
    a = await db.price_cache.delete_many({})
    b = await db.price_history_cache.delete_many({})
    return {"latest_cleared": a.deleted_count, "history_cleared": b.deleted_count}


async def refresh_price(ticker: str) -> float | None:
    return await get_latest_close(ticker, force=True)
