"""Shared Finviz response parsing and bounded request pacing."""
from __future__ import annotations

import asyncio
from contextvars import ContextVar
from functools import wraps
from urllib.parse import parse_qs, urlsplit
import logging
import math
import re
import time
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
_request_lock = asyncio.Lock()
_last_request = 0.0


def number(value):
    text = str('' if value is None else value).replace(',', '').replace('%', '').strip()
    multiplier = 1
    if text[-1:].upper() in {'K', 'M', 'B'}:
        multiplier = {'K': 1e3, 'M': 1e6, 'B': 1e9}[text[-1].upper()]
        text = text[:-1]
    try:
        result = float(text) * multiplier
        return result if math.isfinite(result) else None
    except ValueError:
        return None


def grid_rows(soup, source):
    rows = []
    for row in soup.select('.fv-table_row[data-row-key]'):
        ticker = str(row.get('data-row-key') or '').strip().upper()
        if not re.fullmatch(r'[A-Z]{1,5}(?:[.\-][A-Z]{1,2})?', ticker):
            continue
        fields = {cell.get('data-column-id'): cell.get_text(' ', strip=True)
                  for cell in row.select('[data-column-id]')}
        rows.append({
            'ticker': ticker, 'company': fields.get('company') or ticker,
            'sector': fields.get('sector') or '-', 'price': number(fields.get('price')),
            'change_pct': number(fields.get('change')), 'volume': number(fields.get('volume')),
            'relative_volume': number(fields.get('relativeVolume') or fields.get('relVolume')),
            'float_shares': number(fields.get('sharesFloat')),
            'shares_outstanding': number(fields.get('sharesOutstanding2')),
            'short_float_pct': number(fields.get('shortInterestShare')),
            'short_ratio': number(fields.get('shortInterestRatio')),
            'average_volume': number(fields.get('averageVolume')),
            'source': source, 'signals': ['FINVIZ_UNIVERSE'],
            'finviz_parse_mode': 'column_id_grid',
            'discovery_fetched_at': datetime.now(timezone.utc).isoformat(),
        })
    return rows


def merge_observations(existing, incoming):
    """Do not replace measured fields with missing values from another view."""
    return {**existing, **{k: v for k, v in incoming.items() if v is not None and v != '' and v != '-'
                          and not (k == 'company' and v == incoming.get('ticker') and existing.get('company'))}}


_cycle_pages = ContextVar("finviz_pages", default=None)


def share_pages_in_cycle(function):
    """Coalesce identical screen pages only within one terminal cycle."""
    @wraps(function)
    async def wrapped(*args, **kwargs):
        token = _cycle_pages.set({})
        try:
            return await function(*args, **kwargs)
        finally:
            _cycle_pages.reset(token)
    return wrapped


async def fetch_page(client, url):
    pages = _cycle_pages.get()
    if pages is None:
        return await _request_page(client, url)
    key = re.sub(r"&cc_refresh=\d+$", "", url)
    if key not in pages:
        pages[key] = asyncio.create_task(_request_page(client, url))
    task = pages[key]
    try:
        response = await asyncio.shield(task)
    except Exception:
        if pages.get(key) is task:
            pages.pop(key)
        raise
    if response.status_code != 200 and pages.get(key) is task:
        pages.pop(key)
    return response


async def _request_page(client, url):
    global _last_request
    for attempt in range(2):
        async with _request_lock:
            await asyncio.sleep(max(0.0, 0.75 - (time.monotonic() - _last_request)))
            response = await client.get(url)
            response.discovery_received_at = datetime.now(timezone.utc)
            _last_request = time.monotonic()
            if response.status_code == 429 and attempt == 0:
                delay = number(response.headers.get('Retry-After'))
                await asyncio.sleep(min(10.0, max(2.0, delay or 3.0)))
                continue
        if response.status_code != 200:
            logger.warning('Finviz discovery response status=%s url=%s', response.status_code, response.url)
        return response
    return response



def session_at(stamp):
    from zoneinfo import ZoneInfo
    from .market_dates import is_core_session, is_trading_day

    local = stamp.astimezone(ZoneInfo("America/New_York"))
    if not is_trading_day(local.date()) or not 4 <= local.hour < 20:
        return None
    phase = "PRE" if (local.hour, local.minute) < (9, 30) else (
        "REGULAR" if is_core_session(stamp) else "POST")
    return f"{local.date()}:{phase}"


def fresh(row, now=None):
    """A fetch, HTTP Date, or separate live quote cannot date a screen."""
    now = now or datetime.now(timezone.utc)
    try:
        provider = datetime.fromisoformat(row["discovery_provider_at"])
        fetched = datetime.fromisoformat(row["discovery_fetched_at"])
        if not (provider.tzinfo and fetched.tzinfo and provider <= fetched <= now):
            return False
        if (now - provider).total_seconds() > 300:
            return False
        session = session_at(now)
        return bool(session and session == session_at(provider) == row["discovery_session"])
    except (KeyError, ValueError, TypeError, OverflowError):
        return False


class ScreenRows(list):
    """Keep partial parser output available for diagnosis, separate from coverage."""

    def __init__(self, query):
        super().__init__()
        self.receipt = {"query": query, "attempted": 0, "pages": [],
                        "exhausted": False, "complete": False}

    def observe(self, response, soup, offset):
        now = datetime.now(timezone.utc)
        received = getattr(response, "discovery_received_at", now)
        actual = urlsplit(str(getattr(response, "url", "")))
        expected = urlsplit(self.receipt["query"])
        params = parse_qs(actual.query)
        params.pop("cc_refresh", None)
        match = (actual[:3] == expected[:3] and params.pop("r", []) == [str(offset)]
                 and params == parse_qs(expected.query))
        # Accept only explicit provider data metadata. Undated HTML stays unverified.
        tag = soup.select_one("[data-market-as-of]")
        observed = tag.get("data-market-as-of") if tag else None
        meta = {"discovery_provider_at": observed, "discovery_fetched_at": received.isoformat(),
                "discovery_session": session_at(now) if match and observed else None,
                "discovery_query": self.receipt["query"]}
        terminal = soup.select_one('[data-pagination-exhausted="true"]')
        empty = bool(terminal and terminal.get("data-row-count") == "0"
                     and not soup.select_one(".fv-table_row, tr.styled-row, .screener-link-primary, a[href*='?t=']"))
        pages = self.receipt["pages"]
        pages.append({**meta, "offset": offset, "query_match": match, "terminal_empty": empty})
        if empty:
            self.receipt["exhausted"] = True
            self.receipt["complete"] = (
                len(pages) == self.receipt["attempted"]
                and all(p["offset"] == 1 + 20*i and fresh(p, now) for i, p in enumerate(pages))
                and len(self) == offset - 1)
        return meta


def transition(previous, rows, complete, now):
    """Only new provider observations can advance the persistent watch state."""
    state = dict(previous)
    events = {}
    for row in sorted((r for r in rows if fresh(r, now)),
                      key=lambda r: datetime.fromisoformat(r["discovery_provider_at"]), reverse=True):
        symbol = row["ticker"]
        prior = state.get(symbol)
        if symbol in events:
            continue
        stamp = datetime.fromisoformat(row["discovery_provider_at"])
        if prior and stamp <= datetime.fromisoformat(prior["at"]):
            continue
        kind = "DISCOVER" if not prior else "MONITOR" if prior["active"] else "REACTIVATE"
        events[symbol] = kind
        state[symbol] = {"at": stamp.isoformat(), "active": True}
    if complete:
        present = {r["ticker"] for r in rows}
        for symbol in state.keys() - present:
            state[symbol] = {**state[symbol], "active": False}
    return state, events
