"""Lottery League v2.

The League is a fenced moonshot research book. It does not borrow the old
options-lottery probability model and it never calls third-party fallback feeds. Candidates are
scored from observable low-float runner evidence, stored in ll_* collections,
and graded with a synthetic haircut so paper fills cannot look cleaner than
the data deserves.
"""
from __future__ import annotations

import logging
import math
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from .db import get_db, log_activity, stamped
from .finviz_discovery import ScreenRows, fresh, transition, fetch_page, grid_rows, merge_observations

logger = logging.getLogger(__name__)

LL_RUBRIC_VERSION = "lottery-league-v2.0-moonshot-desk"

# These are evidence families, not source names.  Multiple Finviz screens can
# report the same observation, so source/provenance labels must never count as
# independent confirmation.
LOTTERY_SIGNAL_GROUPS = {
    "MOMENTUM": {"gap_surge", "GAP/SURGE"},
    "VOLUME": {"rvol", "RVOL"},
    "ROTATION": {"rotation", "ROTATION"},
    "CATALYST": {"catalyst", "PHARMA/FDA", "CONTRACT", "EARNINGS"},
    "SHORT": {"short_interest", "HIGH_SHORT"},
    "ATTENTION": {"attention", "ATTENTION"},
    "STRUCTURE": {"structure"},
}


def lottery_signal_groups(row: dict[str, Any]) -> list[str]:
    """Return independent Lottery evidence groups present on a candidate."""
    components = row.get("components") or {}
    triggers = {str(value).upper() for value in (row.get("triggers") or [])}
    signals = {str(value).upper() for value in (row.get("signals") or [])}
    groups: list[str] = []
    for group, evidence in LOTTERY_SIGNAL_GROUPS.items():
        if group == 'CATALYST' and row.get('catalyst_is_attention_proxy'):
            continue
        component_keys = {value for value in evidence if value.islower()}
        trigger_keys = {value for value in evidence if not value.islower()}
        if any(_num(components.get(key), 0) > 0 for key in component_keys) or triggers.intersection(trigger_keys) or signals.intersection(trigger_keys):
            groups.append(group)
    return groups


def lottery_strategy_fits(row: dict[str, Any], groups: list[str] | None = None) -> list[str]:
    """Map confluence into explicit, non-exclusive Lottery strategy lanes."""
    groups = groups or lottery_signal_groups(row)
    components = row.get("components") or {}
    triggers = {str(value).upper() for value in (row.get("triggers") or [])}
    fits: list[str] = []
    has_momentum = "MOMENTUM" in groups
    has_volume = "VOLUME" in groups
    has_rotation = "ROTATION" in groups
    has_catalyst = "CATALYST" in groups
    has_short = "SHORT" in groups
    has_attention = "ATTENTION" in groups
    if has_catalyst:
        fits.append("CATALYST_RUNNER")
    if has_momentum and (has_volume or has_rotation):
        fits.append("DAY2_CONTINUATION")
    if (has_volume and _num(components.get("rvol"), 0) >= 9) or _num(components.get("rotation"), 0) >= 6:
        if has_momentum or has_short or has_attention:
            fits.append("SUPERNOVA")
    if _num(components.get("structure"), 0) >= 4 and (has_momentum or has_rotation):
        fits.append("RED_GREEN")
    if _num(row.get("relative_volume"), 0) >= 8:
        fits.append("SERIAL_RUNNER")
    if not fits and len(groups) >= 2:
        fits.append("SIGNAL_CONFLUENCE")
    return list(dict.fromkeys(fits))


def annotate_lottery_candidate(row: dict[str, Any]) -> dict[str, Any]:
    """Attach confluence metadata to both new and previously persisted rows."""
    annotated = dict(row)
    groups = lottery_signal_groups(annotated)
    annotated["signal_groups"] = groups
    annotated["independent_signal_count"] = len(groups)
    annotated["signal_band"] = f"{len(groups)} SIGNALS" if len(groups) < 5 else "5+ SIGNALS"
    annotated["signal_gate"] = "PASS_2_PLUS" if len(groups) >= 2 else "WATCH_1_SIGNAL"
    annotated["strategy_fits"] = lottery_strategy_fits(annotated, groups)
    return annotated
FINVIZ_URL = (
    "https://finviz.com/screener.ashx?v=111"
    "&f=sh_price_1to20,sh_relvol_o2,sh_short_o15"
    "&o=-volume"
)
FINVIZ_BROAD_UNIVERSE_SCREENS = {
    "finviz_lottery_under20_volume": "https://finviz.com/screener.ashx?v=111&f=sh_price_u20,sh_avgvol_o100&o=-volume",
    "finviz_lottery_relvol": "https://finviz.com/screener.ashx?v=141&f=sh_price_u20,sh_relvol_o1.5&o=-relativevolume",
    "finviz_lottery_high_short": "https://finviz.com/screener.ashx?v=111&f=sh_price_u20,sh_short_o10&o=-shortinterestshare",
    "finviz_lottery_smallcap": "https://finviz.com/screener.ashx?v=131&f=cap_smallunder,sh_price_u20,sh_avgvol_o100&o=-change",
    "finviz_lottery_top_gainers": "https://finviz.com/screener.ashx?v=111&f=sh_price_u20,ta_change_u5&o=-change",
}
ENTRY_HAIRCUT_PCT = 1.0
EXIT_HAIRCUT_PCT = 1.5
ROUND_TRIP_HAIRCUT_PCT = ENTRY_HAIRCUT_PCT + EXIT_HAIRCUT_PCT
TICKET_NOTIONAL = 10.0
MAX_DAILY_TICKETS = 2
MAX_OPEN_TICKETS = 6
LEAGUE_CAP_PCT = 0.05


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _today() -> str:
    return _now().date().isoformat()


def _clean_ticker(value: Any) -> str:
    raw = str(value or "").upper()
    # Finviz can render a one-letter logo immediately before the symbol
    # (for example, "A AAPD"). Keep the final ticker token instead of
    # concatenating the logo into a different security symbol.
    tokens = re.findall(r"[A-Z]{1,5}(?:[.-][A-Z]{1,2})?", raw)
    if not tokens:
        return ""
    return tokens[-1].replace(".", "-")[:8]


def _num(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        if isinstance(value, str):
            value = value.replace("$", "").replace(",", "").replace("%", "").strip()
            if value in {"", "-", "N/A"}:
                return default
            # Finviz may return threshold values such as ">10" when the
            # exact short-interest percentage is hidden. Treat the threshold
            # as a conservative lower bound instead of silently converting it
            # to zero and erasing the signal.
            value = value.lstrip("><=~")
        return float(value)
    except Exception:
        return default


def _pct(value: Any) -> float | None:
    try:
        if value is None:
            return None
        if isinstance(value, str):
            value = value.replace("%", "").replace("+", "").replace(",", "").strip()
        return float(value)
    except Exception:
        return None


def _parse_volume(value: Any) -> float:
    text = str(value or "").replace(",", "").strip().upper()
    if not text or text in {"-", "N/A"}:
        return 0.0
    multiplier = 1.0
    if text.endswith("K"):
        multiplier = 1_000.0
        text = text[:-1]
    elif text.endswith("M"):
        multiplier = 1_000_000.0
        text = text[:-1]
    elif text.endswith("B"):
        multiplier = 1_000_000_000.0
        text = text[:-1]
    return _num(text, 0) * multiplier


def _money(value: float | None) -> str:
    if value is None:
        return "-"
    return f"${value:,.2f}"


def tier_for(score: float) -> str:
    if score >= 80:
        return "JACKPOT"
    if score >= 65:
        return "HOT"
    if score >= 50:
        return "WATCH"
    return "REJECT"


def _component_score(value: float, tiers: list[tuple[float, float]]) -> float:
    for threshold, score in tiers:
        if value >= threshold:
            return score
    return 0.0


async def _latest_regime() -> dict[str, Any]:
    try:
        from . import trade_floor

        return await trade_floor.regime_status()
    except Exception as exc:
        return {
            "ok": False,
            "status": "unknown",
            "weather": "unknown",
            "halt_new_entries": True,
            "reason": str(exc),
        }


async def _account_equity() -> float:
    try:
        from . import trade_floor

        account = await trade_floor.get_account()
        return _num(account.get("equity") or account.get("portfolio_value"), 0)
    except Exception:
        return 0.0


async def _halted_symbols() -> set[str] | None:
    try:
        from . import trading_halts

        payload = await trading_halts.fetch_halts()
        if payload.get("ok") is not True or not isinstance(payload.get("halts"), list):
            return None
        if any(not h.get("symbol") or type(h.get("active")) is not bool for h in payload["halts"]):
            return None
        return {str(h.get("symbol") or "").upper() for h in payload.get("halts", []) if h.get("active")}
    except Exception:
        return None


async def _dilution_flag(ticker: str) -> dict[str, Any]:
    db = get_db()
    cutoff = (_now() - timedelta(days=90)).isoformat()
    forms = ["S-1", "S-3", "424B1", "424B2", "424B3", "424B4", "424B5", "424B7", "424B8", "FWP"]
    rows = await db.sec_filings.find(
        {
            "ticker": ticker,
            "$or": [{"form": {"$in": forms}}, {"title": {"$regex": "ATM|offering|prospectus", "$options": "i"}}],
            "created_at": {"$gte": cutoff},
        },
        {"_id": 0, "form": 1, "filing_date": 1, "created_at": 1, "title": 1, "url": 1},
    ).sort("created_at", -1).to_list(5)
    return {
        "active": bool(rows),
        "penalty": 25 if rows else 0,
        "forms": rows,
        "label": "DILUTION WATCH" if rows else "CLEAR",
    }


def _catalyst_score(row: dict[str, Any]) -> tuple[float, list[str]]:
    signals = {str(s).upper() for s in (row.get("signals") or [])}
    chips: list[str] = []
    score = 0.0
    if row.get("pharma") or "PHARMA_PDUFA" in signals or "PDUFA" in signals:
        score = max(score, 25.0)
        chips.append("PHARMA/FDA")
    if row.get("contract") or row.get("contracts") or "CONTRACT_SURGE" in signals:
        score = max(score, 20.0)
        chips.append("CONTRACT")
    if row.get("pead") or row.get("earnings_this_week") or "UPCOMING_EARNINGS" in signals:
        score = max(score, 15.0)
        chips.append("EARNINGS")
    if row.get("x_factor") or "X_FACTOR" in signals or "DARK_HORSE" in signals:
        score = max(score, 10.0)
        chips.append("ATTENTION")
    return score, chips


def risk_gaps(row):
    gaps = []
    if row.get("halt_status") != "CLEAR":
        gaps.append("halt")
    value = row.get("spread_pct", row.get("spread"))
    spread = _num(value, -1)
    if not math.isfinite(spread) or spread < 0 or isinstance(value, bool) or str(value).strip().startswith(("<", ">", "~")):
        gaps.append("spread")
    for key in ("reverse_split_30d", "failed_breakout_today"):
        if type(row.get(key)) is not bool:
            gaps.append(key)
    if not isinstance(row.get("dilution"), dict) or type(row["dilution"].get("active")) is not bool:
        gaps.append("dilution")
    return gaps


def _score_candidate(row: dict[str, Any], halted: set[str] | None) -> dict[str, Any]:
    ticker = _clean_ticker(row.get("ticker"))
    price = _num(row.get("price") or row.get("last") or row.get("current_price"), 0)
    raw_change = next((row[key] for key in ('change_pct', 'day_change_pct', 'change') if row.get(key) is not None), None)
    change_pct = _pct(raw_change)
    change_value = change_pct if change_pct is not None else 0.0
    rel_vol = _num(row.get("relative_volume") or row.get("rel_volume") or row.get("rvol"), 0)
    volume = _parse_volume(row.get("volume"))
    float_proxy = _num(row.get("float") or row.get("float_shares") or row.get("shares_outstanding") or row.get("float_proxy"), 0)
    high = _num(row.get("day_high") or row.get("high"), 0)
    low = _num(row.get("day_low") or row.get("low"), 0)
    close_position = ((price - low) / (high - low)) if price and high > low else None

    gap_surge = _component_score(change_value, [(40, 20), (25, 17), (15, 13), (10, 9), (5, 4)])
    rvol_score = _component_score(rel_vol, [(15, 15), (10, 12), (5, 9), (2, 4)])
    if rel_vol <= 0 and volume >= 2_000_000:
        rvol_score = 5

    float_score = 0.0
    float_label = "UNKNOWN"
    if float_proxy:
        if float_proxy < 10_000_000:
            float_score, float_label = 15, "<=10M SO-basis"
        elif float_proxy < 30_000_000:
            float_score, float_label = 10, "<=30M SO-basis"
        elif float_proxy < 60_000_000:
            float_score, float_label = 5, "<=60M SO-basis"
        else:
            float_label = ">60M SO-basis"
    elif price and price <= 20:
        float_score, float_label = 3, "UNKNOWN FLOAT"

    rotation = (volume / float_proxy) if volume and float_proxy else 0.0
    rotation_score = _component_score(rotation, [(1.5, 15), (0.8, 11), (0.4, 6), (0.2, 3)])
    catalyst_score, catalyst_chips = _catalyst_score(row)
    source_signals = {str(s).upper() for s in (row.get("signals") or [])}
    source_set = {str(s).upper() for s in (row.get("sources") or [])}
    source_set.add(str(row.get("source") or "").upper())
    short_pct = _num(row.get("short_float_pct"), 0)
    short_score = _component_score(short_pct, [(35, 10), (25, 8), (15, 6), (10, 4)])
    attention_score = 8.0 if source_signals & {"ATTENTION", "YAHOO_TRENDING", "UNUSUAL_OPTIONS"} else 0.0
    if source_set & {"ATTENTION_LOTTERY_SCREEN", "YAHOO_TRENDING", "BARCHART_UNUSUAL"}:
        attention_score = max(attention_score, 8.0)
    universe_score = 0.0
    if any(str(src).startswith("FINVIZ_LOTTERY_") for src in source_set):
        universe_score = 3.0
    if source_set & {"FINVIZ_HIGH_SHORT_LOTTERY_SCREEN", "FINVIZ_LOTTERY_HIGH_SHORT"}:
        universe_score = max(universe_score, 5.0)
    if source_set & {"FINVIZ_LOTTERY_TOP_GAINERS", "FINVIZ_LOTTERY_RELVOL"}:
        universe_score = max(universe_score, 5.0)
    structure_score = 0.0
    if close_position is not None:
        structure_score = _component_score(close_position, [(0.85, 10), (0.70, 7), (0.55, 4)])

    status = "UNKNOWN" if halted is None else "HALTED" if ticker in halted else "CLEAR"
    gaps = risk_gaps({**row, "halt_status": status})
    penalties = []
    # Reserve the full existing deduction while a check is unavailable.
    for key, field, adverse, points, label in (
        ("spread", "spread", _num(row.get("spread_pct", row.get("spread")), 0) > 1, 10, "Spread >1%"),
        ("halt", "halt", status == "HALTED", 15, "Active halt"),
        ("failed_breakout", "failed_breakout_today", row.get("failed_breakout_today"), 5, "Failed breakout"),
        ("reverse_split", "reverse_split_30d", row.get("reverse_split_30d"), 10, "Reverse split <30d"),
        ("dilution", "dilution", "dilution" not in gaps and row["dilution"]["active"], 25, "Offering/ATM shelf"),
    ):
        if adverse or field in gaps:
            penalties.append({"key": key if adverse else "unknown_" + key, "label": label if adverse else f"Unknown {field}", "points": points})

    components = {
        "gap_surge": round(gap_surge, 1),
        "rvol": round(rvol_score, 1),
        "float_tier": round(float_score, 1),
        "rotation": round(rotation_score, 1),
        "catalyst": round(catalyst_score, 1),
        "short_interest": round(short_score, 1),
        "attention": round(attention_score, 1),
        "universe": round(universe_score, 1),
        "structure": round(structure_score, 1),
    }
    raw = sum(components.values())
    penalty_total = sum(p["points"] for p in penalties)
    score = max(0.0, min(100.0, raw - penalty_total))
    triggers = []
    if change_value >= 10:
        triggers.append("GAP/SURGE")
    if rel_vol >= 5:
        triggers.append("RVOL")
    if rotation >= 0.8:
        triggers.append("ROTATION")
    if short_score:
        triggers.append("HIGH_SHORT")
    if attention_score:
        triggers.append("ATTENTION")
    if universe_score:
        triggers.append("FINVIZ_UNIVERSE")
    triggers.extend(catalyst_chips)

    return {
        **row,
        "ticker": ticker,
        "company": row.get("company") or row.get("name") or ticker,
        "sector": row.get("sector") or "-",
        "price": round(price, 4) if price else None,
        "change_pct": round(change_pct, 2) if change_pct is not None else None,
        "volume": int(volume) if volume else None,
        "relative_volume": round(rel_vol, 2) if rel_vol else None,
        "float_proxy": int(float_proxy) if float_proxy else None,
        "float_confidence": float_label,
        "rotation": round(rotation, 2) if rotation else None,
        "spread_pct": None if "spread" in gaps else _num(row.get("spread_pct", row.get("spread"))),
        "quote_age_seconds": row.get("quote_age_seconds"),
        "score": round(score, 1),
        "tier": tier_for(score),
        "components": components,
        "catalyst_is_attention_proxy": bool(catalyst_chips and set(catalyst_chips) == {'ATTENTION'}),
        "penalties": penalties,
        "triggers": list(dict.fromkeys(triggers)),
        "source": row.get("source") or "scanner_or_lottery_universe",
        "sources": row.get("sources") or [row.get("source") or "scanner_or_lottery_universe"],
        "rubric_version": LL_RUBRIC_VERSION,
        "halt_status": status, "entry_blockers": gaps,
        "eligible": score >= 60 and not gaps,
    }


def _header_key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def _finviz_row_from_cells(
    cells: list[str], source: str, headers: list[str] | None = None,
) -> dict[str, Any] | None:
    if len(cells) < 9:
        return None
    if not headers and len(cells) == 11 and _clean_ticker(cells[1]):
        headers = ['No', 'Ticker', 'Company', 'Sector', 'Industry', 'Country', 'Market Cap', 'P/E', 'Price', 'Change', 'Volume']
    if headers and len(headers) == len(cells):
        indexed = {_header_key(header): index for index, header in enumerate(headers)}
        ticker_idx = indexed.get("ticker")
        if ticker_idx is not None:
            def named(*names: str) -> str:
                for name in names:
                    index = indexed.get(_header_key(name))
                    if index is not None and index < len(cells):
                        return cells[index]
                return ""

            ticker = _clean_ticker(named("Ticker"))
            if not ticker:
                return None
            return {
                "ticker": ticker,
                "company": named("Company") or ticker,
                "sector": named("Sector") or "-",
                "price": _num(named("Price"), 0) or None,
                "change_pct": _pct(named("Change")),
                "volume": _parse_volume(named("Volume")) or None,
                "relative_volume": _num(named("Rel Volume", "Relative Volume"), 0) or None,
                "source": source,
                "signals": ["FINVIZ_UNIVERSE"],
                "finviz_parse_mode": "header",
            }
    ticker_idx = None
    for i, cell in enumerate(cells[:4]):
        text = str(cell or "").upper().strip()
        if re.fullmatch(r"[A-Z]{1,5}(?:[.-][A-Z]{1,2})?", text):
            ticker_idx = i
            break
        # The current Finviz renderer prefixes the ticker with a logo
        # character, e.g. "C CHRN". Recover only the validated ticker token.
        match = re.search(r"\b([A-Z]{1,5}(?:[.-][A-Z]{1,2})?)$", text)
        if match:
            cells[i] = match.group(1)
            ticker_idx = i
            break
    if ticker_idx is None:
        return None
    ticker = cells[ticker_idx].upper()
    company = cells[ticker_idx + 1] if len(cells) > ticker_idx + 1 else ticker
    sector = cells[ticker_idx + 2] if len(cells) > ticker_idx + 2 else "-"
    price = None
    change_pct = None
    volume = None
    rel_vol = None
    for cell in cells[ticker_idx + 1:]:
        pct = _pct(cell) if "%" in str(cell) else None
        if pct is not None and change_pct is None and -95 <= pct <= 500:
            change_pct = pct
            continue
        vol = _parse_volume(cell)
        if vol >= 10_000 and volume is None:
            volume = vol
            continue
        num = _num(cell, 0)
        if 0.05 <= num <= 500 and price is None:
            price = num
        elif 1.0 <= num <= 100 and rel_vol is None:
            rel_vol = num
    return {
        "ticker": ticker,
        "company": company,
        "sector": sector,
        "price": price,
        "change_pct": change_pct,
        "volume": volume,
        "relative_volume": rel_vol,
        "source": source,
        "signals": ["FINVIZ_UNIVERSE"],
        "finviz_parse_mode": "legacy_fallback",
    }


async def _fetch_finviz_url(url: str, source: str, *, limit: int = 180) -> list[dict[str, Any]]:
    # Finviz is an upstream HTML response, not our frontend shell.  Force a
    # fresh response for every scan so a scheduler run cannot silently reuse a
    # proxy/browser cache from an earlier cycle.
    cache_buster = int(_now().timestamp() * 1000)
    headers = {
        "User-Agent": "Mozilla/5.0 CaseCapitalTerminal/1.0",
        "Accept": "text/html,application/xhtml+xml",
        "Cache-Control": "no-cache, no-store, max-age=0",
        "Pragma": "no-cache",
    }
    try:
        from bs4 import BeautifulSoup
    except Exception:
        return []

    try:
        async with httpx.AsyncClient(timeout=18.0, headers=headers, follow_redirects=True) as client:
            rows = ScreenRows(url)
            seen = set()
            page_keys: set[tuple[str, ...]] = set()
            for page_start in range(1, limit + 1, 20):
                page_url = f"{url}&r={page_start}&cc_refresh={cache_buster}"
                rows.receipt["attempted"] += 1
                response = await fetch_page(client, page_url)
                if response.status_code != 200:
                    break
                keys = tuple(row['ticker'] for row in grid_rows(BeautifulSoup(response.text, 'html.parser'), source))
                if keys and keys in page_keys:
                    logger.warning('Finviz discovery repeated a page: source=%s offset=%s', source, page_start)
                    break
                if keys:
                    page_keys.add(keys)
                soup = BeautifulSoup(response.text, "html.parser")
                meta = rows.observe(response, soup, page_start)
                if rows.receipt["exhausted"]:
                    break
                before = len(rows)
                for parsed in grid_rows(soup, source):
                    ticker = parsed['ticker']
                    if ticker in seen:
                        continue
                    seen.add(ticker)
                    rows.append({**parsed, **meta})
                    if len(rows) >= limit:
                        return rows
                for table_row in soup.select("table.screener_table tr, table#screener-table tr, tr.styled-row"):
                    cells = [cell.get_text(" ", strip=True) for cell in table_row.find_all("td")]
                    table = table_row.find_parent("table")
                    header_row = table.find("tr") if table else None
                    headers = [cell.get_text(" ", strip=True) for cell in header_row.find_all("th")] if header_row else None
                    parsed = _finviz_row_from_cells(cells, source, headers=headers)
                    if not parsed or parsed["ticker"] in seen:
                        continue
                    seen.add(parsed["ticker"])
                    rows.append({**parsed, **meta})
                    if len(rows) >= limit:
                        return rows
                for anchor in soup.find_all("a", href=True):
                    href = anchor.get("href") or ""
                    parsed = httpx.URL(href)
                    if parsed.path not in {"/quote", "/stock", "/quote.ashx", "/stock.ashx", "quote", "stock", "quote.ashx", "stock.ashx"}:
                        continue
                    match = re.search(r"(?:[?&]t=)([A-Za-z][A-Za-z.\-]{0,7})", href)
                    if not match:
                        continue
                    ticker = _clean_ticker(match.group(1))
                    label = anchor.get_text(" ", strip=True).upper()
                    if not ticker or ticker in seen or ticker not in label or not re.fullmatch(r"[A-Z]{1,5}(?:-[A-Z]{1,2})?", ticker):
                        continue
                    if not anchor.find_parent('tr') and not anchor.find_parent(class_='fv-table_row'):
                        continue
                    seen.add(ticker)
                    rows.append({
                        **meta,
                        "ticker": ticker,
                        "company": ticker,
                        "sector": "-",
                        "source": source,
                        "signals": ["FINVIZ_UNIVERSE"],
                        "finviz_parse_mode": "ticker_only_fallback",
                    })
                    if len(rows) >= limit:
                        return rows
                if len(rows) == before:
                    break
        return rows
    except Exception as exc:
        logger.warning("Lottery League %s failed: %s", source, exc)
        return []


async def _finviz_candidates() -> list[dict[str, Any]]:
    rows = ScreenRows("lottery")
    rows.receipts = []
    for source, url in FINVIZ_BROAD_UNIVERSE_SCREENS.items():
        batch = await _fetch_finviz_url(url, source, limit=160)
        rows.receipts.append(getattr(batch, "receipt", {}))
        rows.extend(batch)
    return rows


async def _short_interest_candidates() -> list[dict[str, Any]]:
    try:
        from . import scrapers

        rows = await scrapers.fetch_finviz_high_short_interest(min_pct=10.0, limit=80)
    except Exception as exc:
        logger.warning("Lottery League high-short universe failed: %s", exc)
        return []
    out = ScreenRows("high_short")
    out.receipt = getattr(rows, "receipt", {})
    for row in rows:
        ticker = _clean_ticker(row.get("ticker"))
        if not ticker:
            continue
        out.append({
            **row,
            "ticker": ticker,
            "price": row.get("price"),
            "relative_volume": row.get("relative_volume"),
            "source": "finviz_high_short_lottery_screen",
            "signals": list(dict.fromkeys([*(row.get("signals") or []), "HIGH_SHORT_INTEREST"])),
        })
    return out


async def _attention_candidates() -> list[dict[str, Any]]:
    try:
        from . import x_factor

        trending = await x_factor.yahoo_trending_set()
        unusual = await x_factor.barchart_unusual_set()
    except Exception as exc:
        logger.warning("Lottery League attention universe failed: %s", exc)
        return []
    out: list[dict[str, Any]] = []
    for ticker in sorted((trending | unusual))[:80]:
        sources = []
        signals = ["ATTENTION"]
        if ticker in trending:
            sources.append("YAHOO_TRENDING")
            signals.append("YAHOO_TRENDING")
        if ticker in unusual:
            sources.append("BARCHART_UNUSUAL")
            signals.append("UNUSUAL_OPTIONS")
        out.append({
            "ticker": ticker,
            "source": "attention_lottery_screen",
            "sources": sources,
            "signals": signals,
            "relative_volume": None,
        })
    return out


async def _pharma_catalyst_candidates() -> list[dict[str, Any]]:
    try:
        from . import pharma

        payload = await pharma.get_pdufa_within_days(days=90)
        rows = payload if isinstance(payload, list) else payload.get("results") or []
    except Exception as exc:
        logger.warning("Lottery League pharma catalyst universe failed: %s", exc)
        return []
    out: list[dict[str, Any]] = []
    for row in rows[:60]:
        ticker = _clean_ticker(row.get("ticker"))
        if not ticker:
            continue
        out.append({
            **row,
            "ticker": ticker,
            "source": "pharma_catalyst_lottery_screen",
            "signals": list(dict.fromkeys([*(row.get("signals") or []), "PHARMA_PDUFA"])),
            "relative_volume": row.get("relative_volume"),
            "change_pct": row.get("change_pct"),
        })
    return out


async def _attach_live_price_meta(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    tickers = [str(row.get("ticker") or "").upper() for row in rows if row.get("ticker")]
    if not tickers:
        return rows
    try:
        from . import pricer

        prices = await pricer.batch_live_price_meta(tickers, concurrency=8)
    except Exception as exc:
        logger.warning("Lottery League live price enrichment failed: %s", exc)
        return rows
    enriched = []
    for row in rows:
        ticker = str(row.get("ticker") or "").upper()
        meta = prices.get(ticker) or {}
        if meta.get("price") is not None:
            row = {
                **row,
                # Provider price is the current scan mark; Finviz is discovery
                # input only and must not override it when both are present.
                "price": meta.get("price") if meta.get("price") is not None else row.get("price"),
                "quote_age_seconds": meta.get("age_seconds"),
                "price_source": meta.get("source"),
                "price_timestamp": meta.get("provider_ts"),
            }
        enriched.append(row)
    return enriched


async def _latest_scan_rows() -> list[dict[str, Any]]:
    db = get_db()
    scan = await db.scan_results.find_one({}, {"_id": 0, "results": 1}, sort=[("finished_at", -1)])
    rows = []
    for row in (scan or {}).get("results") or []:
        rows.append({**row, "source": row.get("source") or "latest_terminal_scan"})
    return rows


async def _enrich_candidate(candidate: dict[str, Any], halted: set[str] | None) -> dict[str, Any]:
    try:
        dilution = await _dilution_flag(candidate["ticker"])
    except Exception:
        dilution = {"active": None, "label": "UNKNOWN"}
    scored = _score_candidate({**candidate, "dilution": dilution}, halted)
    return annotate_lottery_candidate(scored)


async def run_dedicated_lottery_scan(triggered_by: str = "operator") -> dict[str, Any]:
    """Run the League universe scan and persist an ll_scans snapshot."""
    db = get_db()
    halted = await _halted_symbols()
    finviz = await _finviz_candidates()
    high_short = await _short_interest_candidates()
    attention = await _attention_candidates()
    catalysts = await _pharma_catalyst_candidates()
    by_ticker: dict[str, dict[str, Any]] = {}
    receipts = [*getattr(finviz, "receipts", []), getattr(high_short, "receipt", {})]
    now = _now()
    complete = len(receipts) == len(FINVIZ_BROAD_UNIVERSE_SCREENS) + 1 and all(
        r.get("complete") and all(fresh(page, now) for page in r["pages"]) for r in receipts)
    previous = await db.ll_scans.find_one({"_id": "current"}, {"discovery_state": 1}) or {}
    observations = sorted((row for row in finviz + high_short if fresh(row, now)),
                          key=lambda row: datetime.fromisoformat(row["discovery_provider_at"]))
    state, events = transition(previous.get("discovery_state", {}), observations, complete, now)
    confirmed = [
        dict(row, discovery_event=events[row["ticker"]]) for row in observations
        if row["ticker"] in events and datetime.fromisoformat(row["discovery_provider_at"]) ==
        datetime.fromisoformat(state[row["ticker"]]["at"])
    ]
    for row in confirmed + attention + catalysts:
        ticker = _clean_ticker(row.get("ticker"))
        if not ticker:
            continue
        existing = by_ticker.get(ticker) or {}
        merged_signals = list(dict.fromkeys([*(existing.get("signals") or []), *(row.get("signals") or [])]))
        merged_sources = list(dict.fromkeys([*(existing.get("sources") or []), row.get("source"), *(row.get("sources") or [])]))
        by_ticker[ticker] = {**merge_observations(existing, row), "ticker": ticker, "signals": merged_signals, "sources": [s for s in merged_sources if s]}

    # Enrich the complete deduplicated universe before selecting the final
    # docket. Truncating by insertion order made source order decide which
    # candidates were scored and silently discarded later high-confluence names.
    universe_rows = await _attach_live_price_meta(list(by_ticker.values()))
    universe_rows = sorted(
        universe_rows,
        key=lambda row: (_score_candidate(row, halted)["score"], row.get("relative_volume") or 0),
        reverse=True,
    )[:220]
    candidates = []
    for row in universe_rows:
        candidates.append(await _enrich_candidate(row, halted))
    candidates.sort(key=lambda r: (r.get("score") or 0), reverse=True)

    regime = await _latest_regime()
    doc = stamped({
        "scan_id": f"ll-{_now().strftime('%Y%m%d%H%M%S')}",
        "date": _today(),
        "scanned_at": _now().isoformat(),
        "triggered_by": triggered_by,
        "rubric_version": LL_RUBRIC_VERSION,
        "source_counts": {
            "finviz_low_float_screen": len(finviz),
            "finviz_high_short_lottery_screen": len(high_short),
            "attention_lottery_screen": len(attention),
            "pharma_catalyst_lottery_screen": len(catalysts),
            "latest_scan": 0,
            "deduped": len(candidates),
        },
        "discovery_state": state,
        "discovery_health": {
            "finviz_complete": complete, "receipts": receipts,
            "events": dict(Counter(events.values())),
            "unverified": len(finviz) + len(high_short) - len(observations),
            "metric_complete": sum(row.get("volume") is not None and row.get("change_pct") is not None for row in universe_rows),
            "metric_incomplete": sum(row.get("volume") is None or row.get("change_pct") is None for row in universe_rows),
            "parse_modes": dict(Counter(row.get("finviz_parse_mode", "non_finviz") for row in universe_rows)),
        },
        "regime": regime,
        "candidates": candidates,
    })
    await db.ll_scans.insert_one(doc)
    await db.ll_scans.update_one({"_id": "current"}, {"$set": {k: v for k, v in doc.items() if k != "_id"}}, upsert=True)
    await log_activity(f"Lottery League scan: {len(candidates)} candidates", "info")
    return {"ok": True, "finviz_complete": complete, "count": len(candidates), "candidates": candidates, "scan": {k: v for k, v in doc.items() if k != "_id"}}


async def latest_dedicated_lottery() -> list[dict[str, Any]]:
    db = get_db()
    doc = await db.ll_scans.find_one({"_id": "current"}, {"_id": 0})
    if doc:
        return [annotate_lottery_candidate(row) for row in (doc.get("candidates") or [])]
    legacy = await db.lottery_dedicated_scan.find_one({"_id": "current"}, {"_id": 0})
    return [annotate_lottery_candidate(row) for row in (legacy.get("candidates", []) if legacy else [])]


async def evaluate_for_scan(scan_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Scanner compatibility hook. It tags rows with League-style score only."""
    halted = await _halted_symbols()
    picks = [_score_candidate({**row, "source": "scan_bridge"}, halted) for row in (scan_results or [])]
    picks = [p for p in picks if p["score"] >= 50]
    picks.sort(key=lambda x: -x["score"])
    return picks


async def log_picks(picks: list[dict[str, Any]]) -> int:
    """Persist scanner bridge observations without creating tickets."""
    if not picks:
        return 0
    db = get_db()
    doc = stamped({
        "date": _today(),
        "rubric_version": LL_RUBRIC_VERSION,
        "source": "scanner_bridge",
        "picks": picks,
    })
    await db.ll_scanner_bridge.update_one({"date": _today()}, {"$set": doc}, upsert=True)
    return len(picks)


async def _tickets(active_only: bool = False) -> list[dict[str, Any]]:
    db = get_db()
    query = {"status": {"$in": ["OPEN", "HALTED"]}} if active_only else {}
    return await db.ll_tickets.find(query, {"_id": 0}).sort("opened_at", -1).to_list(500)


def _lottery_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Flatten the strategy identity needed to attribute a broker fill."""
    metadata = metadata or {}
    candidate = metadata.get("candidate") if isinstance(metadata.get("candidate"), dict) else {}
    scanner = metadata.get("strategy_scanner") if isinstance(metadata.get("strategy_scanner"), dict) else {}
    candidate_scanner = candidate.get("strategy_scanner") if isinstance(candidate.get("strategy_scanner"), dict) else {}
    family = str(
        metadata.get("scanner_family") or candidate.get("scanner_family")
        or scanner.get("family") or candidate_scanner.get("family") or ""
    ).upper()
    return {
        "is_lottery": family == "LOTTERY" or bool(metadata.get("lottery")) or bool(candidate.get("lottery")) or bool(metadata.get("strategy_is_lottery")),
        "scanner_family": family,
        "strategy_id": metadata.get("strategy_id") or candidate.get("strategy_id") or metadata.get("source_scan") or candidate.get("source_scan"),
        "screener_id": metadata.get("screener_id") or candidate.get("screener_id") or metadata.get("source_scan") or candidate.get("source_scan"),
        "strategy_lane": metadata.get("strategy_lane") or candidate.get("strategy_lane") or metadata.get("lane") or candidate.get("lane"),
        "strategy_lanes": metadata.get("strategy_lanes") or candidate.get("strategy_lanes") or [],
        "cycle_id": metadata.get("cycle_id") or candidate.get("cycle_id"),
        "execution_origin": "broker_fill",
    }


async def record_filled_lottery_entry(
    *,
    broker: str,
    broker_order_id: str,
    ticker: str,
    asset_type: str,
    fill_price: float,
    quantity: float,
    filled_at: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create one attributable Lottery ledger row after a real broker fill.

    Candidate discovery and PM approval are deliberately excluded. This hook
    is called only by broker reconciliation after a buy fill is confirmed.
    """
    identity = _lottery_metadata(metadata)
    if not identity["is_lottery"] or not broker_order_id or fill_price <= 0 or quantity <= 0:
        return {"ok": False, "created": False, "reason": "not_a_lottery_fill"}
    db = get_db()
    existing = await db.ll_tickets.find_one({"broker": broker, "broker_order_id": str(broker_order_id)}, {"_id": 0})
    if existing:
        # Broker fill quantities are cumulative.  A partial fill can be seen
        # more than once, so refresh the ledger rather than freezing the first
        # partial quantity/average price forever.
        existing_qty = _num(existing.get("quantity"), 0)
        if quantity > existing_qty or abs(_num(existing.get("entry_fill_price"), 0) - fill_price) > 1e-8:
            await db.ll_tickets.update_one(
                {"ticket_id": existing.get("ticket_id")},
                {"$set": {
                    "quantity": max(existing_qty, float(quantity)),
                    "entry_price": round(float(fill_price), 6),
                    "entry_fill_price": round(float(fill_price), 6),
                    "current_price": round(float(fill_price), 6),
                    "peak_price": max(_num(existing.get("peak_price"), fill_price), float(fill_price)),
                    "trough_price": min(x for x in [_num(existing.get("trough_price"), fill_price), float(fill_price)] if x > 0),
                    "entry_filled_at": filled_at or existing.get("entry_filled_at") or _now().isoformat(),
                    "last_fill_update_at": _now().isoformat(),
                }},
            )
            return {"ok": True, "created": False, "updated": True, "ticket_id": existing.get("ticket_id"), "reason": "cumulative_fill_updated"}
        return {"ok": True, "created": False, "updated": False, "ticket_id": existing.get("ticket_id"), "reason": "already_recorded"}
    now = _now().isoformat()
    ticket_id = f"llt-{str(broker).lower()}-{str(broker_order_id)}"
    # Use the deterministic ticket id as the document key so concurrent
    # reconciliation workers cannot create duplicate rows.
    doc = stamped({
        "ticket_id": ticket_id,
        "book": "lottery",
        "ticker": _clean_ticker(ticker),
        "date": (filled_at or now)[:10],
        "variant": identity.get("strategy_lane") or identity.get("strategy_id") or "BROKER_FILLED_LOTTERY",
        "status": "OPEN",
        "asset_type": str(asset_type or "EQUITY").upper(),
        "broker": broker,
        "broker_order_id": str(broker_order_id),
        "entry_price": round(float(fill_price), 6),
        "entry_fill_price": round(float(fill_price), 6),
        "current_price": round(float(fill_price), 6),
        "peak_price": round(float(fill_price), 6),
        "trough_price": round(float(fill_price), 6),
        "quantity": float(quantity),
        "entry_filled_at": filled_at or now,
        "opened_at": filled_at or now,
        "opened_by": "broker_fill_reconciliation",
        **identity,
        "_id": ticket_id,
    })
    inserted = await db.ll_tickets.update_one(
        {"_id": ticket_id},
        {"$setOnInsert": doc},
        upsert=True,
    )
    if getattr(inserted, "upserted_id", None) is None:
        return {"ok": True, "created": False, "updated": False, "ticket_id": ticket_id, "reason": "already_recorded"}
    await log_activity(
        f"Lottery ticket opened from {broker} fill: {_clean_ticker(ticker)} @ ${fill_price}",
        "info",
        {"ticket_id": ticket_id, "asset_type": doc["asset_type"], "strategy_id": identity.get("strategy_id")},
    )
    doc.pop("_id", None)
    return {"ok": True, "created": True, "ticket": doc}


async def close_filled_lottery_entry(
    *, broker: str, entry_order_id: str, exit_price: float, exit_quantity: float, reason: str,
) -> dict[str, Any]:
    """Close the Lottery ledger row when its broker sell fill is confirmed."""
    if not entry_order_id or exit_price <= 0 or exit_quantity <= 0:
        return {"ok": False, "closed": False, "reason": "invalid_exit_fill"}
    db = get_db()
    ticket = await db.ll_tickets.find_one({"broker": broker, "broker_order_id": str(entry_order_id), "status": {"$in": ["OPEN", "HALTED"]}}, {"_id": 0})
    if not ticket:
        return {"ok": True, "closed": False, "reason": "ticket_not_found"}
    entry = _num(ticket.get("entry_fill_price") or ticket.get("entry_price"), 0)
    raw_pct = ((exit_price - entry) / entry * 100) if entry else 0
    existing_qty = _num(ticket.get("quantity_remaining"), _num(ticket.get("quantity"), 0))
    remaining_qty = max(0.0, existing_qty - float(exit_quantity))
    update = {
        "status": "CLOSED" if remaining_qty <= 0 else "OPEN",
        "exit_price": round(float(exit_price), 6),
        "exit_fill_price": round(float(exit_price), 6),
        "exit_quantity": float(exit_quantity),
        "exit_reason": reason,
        "raw_return_pct": round(raw_pct, 2),
        "haircut_return_pct": round(raw_pct - ROUND_TRIP_HAIRCUT_PCT, 2),
        "quantity_remaining": remaining_qty,
        "last_exit_at": _now().isoformat(),
    }
    if remaining_qty <= 0:
        update["closed_at"] = _now().isoformat()
    else:
        update["partial_exit"] = True
    await db.ll_tickets.update_one({"ticket_id": ticket["ticket_id"]}, {"$set": update})
    return {"ok": True, "closed": True, "ticket_id": ticket["ticket_id"], **update}


async def mark_broker_exit_unconfirmed(*, broker: str, entry_order_id: str, reason: str) -> dict[str, Any]:
    """Flag a broker position that disappeared without a matched sell fill.

    Do not invent an exit price or grade the trade. The flag keeps the ledger
    visible for reconciliation while making the missing broker evidence
    explicit to reporting and learning.
    """
    if not broker or not entry_order_id:
        return {"ok": False, "marked": False, "reason": "invalid_broker_exit_identity"}
    db = get_db()
    ticket = await db.ll_tickets.find_one({
        "broker": broker,
        "broker_order_id": str(entry_order_id),
        "status": {"$in": ["OPEN", "HALTED"]},
    }, {"_id": 0})
    if not ticket:
        return {"ok": True, "marked": False, "reason": "ticket_not_found"}
    update = {
        "risk_state": "EXIT_UNCONFIRMED",
        "broker_exit_unconfirmed_at": _now().isoformat(),
        "broker_exit_unconfirmed_reason": reason,
    }
    await db.ll_tickets.update_one({"ticket_id": ticket["ticket_id"]}, {"$set": update})
    return {"ok": True, "marked": True, "ticket_id": ticket["ticket_id"], **update}


def _ticket_multiple(ticket: dict[str, Any]) -> float | None:
    entry = _num(ticket.get("entry_price"), 0)
    current = _num(ticket.get("current_price") or ticket.get("exit_price"), 0)
    if not entry or not current:
        return None
    return round(current / entry, 3)


async def issue_ticket(ticker: str, entry_price: float, variant: str = "V1_DAY2_CONTINUATION",
                       score: float | None = None, reason: str = "operator") -> dict[str, Any]:
    """Create a fenced paper ticket. This does not send an equity/options order."""
    db = get_db()
    t = _clean_ticker(ticker)
    if not t or entry_price <= 0:
        return {"ok": False, "reason": "invalid_ticket"}
    regime = await _latest_regime()
    status = str(regime.get("status") or regime.get("weather") or "").lower()
    if status in {"red", "doomsday"} or regime.get("halt_new_entries"):
        return {"ok": False, "reason": f"league_disabled_by_regime:{status or 'unknown'}", "regime": regime}
    open_count = await db.ll_tickets.count_documents({"status": {"$in": ["OPEN", "HALTED"]}})
    today_count = await db.ll_tickets.count_documents({"date": _today()})
    if open_count >= MAX_OPEN_TICKETS:
        return {"ok": False, "reason": "max_open_tickets", "open": open_count}
    daily_limit = 1 if status == "downtrend" else MAX_DAILY_TICKETS
    if today_count >= daily_limit:
        return {"ok": False, "reason": "daily_ticket_budget_used", "today": today_count, "limit": daily_limit}
    duplicate = await db.ll_tickets.find_one({"ticker": t, "date": _today()}, {"_id": 1})
    if duplicate:
        return {"ok": False, "reason": "no_reentry_same_ticker_same_day"}
    latest_scan = await db.ll_scans.find_one({"_id": "current"}, {"_id": 0, "candidates": 1})
    candidate = next(
        (c for c in (latest_scan or {}).get("candidates", []) if _clean_ticker(c.get("ticker")) == t),
        {},
    )

    stop_price = round(max(entry_price * 0.60, entry_price - (entry_price * 0.40)), 4)
    doc = stamped({
        "ticket_id": f"llt-manual-{t}-{_today()}",
        "book": "lottery",
        "ticker": t,
        "date": _today(),
        "variant": variant,
        "status": "OPEN",
        "entry_price": round(float(entry_price), 4),
        "entry_fill_price": round(float(entry_price), 4),
        "current_price": round(float(entry_price), 4),
        "peak_price": round(float(entry_price), 4),
        "trough_price": round(float(entry_price), 4),
        "ticket_notional": TICKET_NOTIONAL,
        "score": score if score is not None else candidate.get("score"),
        "entry_snapshot": {
            "score": score if score is not None else candidate.get("score"),
            "tier": candidate.get("tier"),
            "components": candidate.get("components") or {},
            "penalties": candidate.get("penalties") or [],
            "triggers": candidate.get("triggers") or [],
            "float_proxy": candidate.get("float_proxy"),
            "float_confidence": candidate.get("float_confidence"),
            "relative_volume": candidate.get("relative_volume"),
            "rotation": candidate.get("rotation"),
            "change_pct": candidate.get("change_pct"),
            "quote_age_seconds": candidate.get("quote_age_seconds"),
            "dilution": candidate.get("dilution") or {},
            "halt_status": candidate.get("halt_status"),
            "source": candidate.get("source"),
            "captured_at": _now().isoformat(),
        },
        "triggers": candidate.get("triggers") or [],
        "float_proxy": candidate.get("float_proxy"),
        "float_confidence": candidate.get("float_confidence"),
        "quote_age_seconds": candidate.get("quote_age_seconds"),
        "regime": regime,
        "ladder": [
            {"level": 0.30, "fraction": 1 / 3, "status": "WAITING"},
            {"level": 1.00, "fraction": 1 / 3, "status": "WAITING"},
            {"level": "trail_20pct", "fraction": 1 / 3, "status": "WAITING"},
        ],
        "stop_price": stop_price,
        "time_stop_date": (_now().date() + timedelta(days=7)).isoformat(),
        "opened_at": _now().isoformat(),
        "opened_by": reason,
        "execution_origin": "manual",
        "haircut": {"entry_pct": ENTRY_HAIRCUT_PCT, "exit_pct": EXIT_HAIRCUT_PCT},
    })
    inserted = await db.ll_tickets.update_one(
        {"_id": doc["ticket_id"]},
        {"$setOnInsert": {**doc, "_id": doc["ticket_id"]}},
        upsert=True,
    )
    if getattr(inserted, "upserted_id", None) is None:
        return {"ok": False, "reason": "no_reentry_same_ticker_same_day"}
    await log_activity(f"Lottery League ticket opened: {t} @ ${entry_price}", "info")
    doc.pop("_id", None)
    return {"ok": True, "ticket": doc}


async def refresh_settlements() -> dict[str, Any]:
    """Refresh open ticket marks and detect stale stop/time states."""
    from . import pricer

    db = get_db()
    tickets = await _tickets(active_only=True)
    updated = 0
    stop_hits = 0
    for ticket in tickets:
        ticker = ticket.get("ticker")
        price = await pricer.get_latest_close(ticker)
        if price is None:
            continue
        entry = _num(ticket.get("entry_price"), 0)
        peak = max(_num(ticket.get("peak_price"), entry), price)
        trough = min(x for x in [_num(ticket.get("trough_price"), entry), price, entry] if x > 0)
        update: dict[str, Any] = {
            "current_price": round(price, 4),
            "peak_price": round(peak, 4),
            "trough_price": round(trough, 4),
            "mark_updated_at": _now().isoformat(),
        }
        if entry and price <= _num(ticket.get("stop_price"), 0):
            update["risk_state"] = "STOP_TRIGGERED_REVIEW"
            stop_hits += 1
        if str(ticket.get("time_stop_date") or "") <= _today():
            update["risk_state"] = "TIME_STOP_REVIEW"
        await db.ll_tickets.update_one({"ticket_id": ticket["ticket_id"]}, {"$set": update})
        updated += 1
    return {"ok": True, "updated": updated, "open": len(tickets), "stop_reviews": stop_hits}


async def settle_ticket(ticket_id: str, exit_price: float, reason: str = "operator_settle") -> dict[str, Any]:
    db = get_db()
    ticket = await db.ll_tickets.find_one({"ticket_id": ticket_id}, {"_id": 0})
    if not ticket:
        return {"ok": False, "reason": "ticket_not_found"}
    entry = _num(ticket.get("entry_price"), 0)
    raw_pct = ((exit_price - entry) / entry * 100) if entry else 0
    haircut_pct = raw_pct - ROUND_TRIP_HAIRCUT_PCT
    update = {
        "status": "CLOSED",
        "exit_price": round(float(exit_price), 4),
        "exit_fill_price": round(float(exit_price), 4),
        "closed_at": _now().isoformat(),
        "exit_reason": reason,
        "raw_return_pct": round(raw_pct, 2),
        "haircut_return_pct": round(haircut_pct, 2),
        "realized_multiple": round(exit_price / entry, 3) if entry else None,
    }
    await db.ll_tickets.update_one({"ticket_id": ticket_id}, {"$set": update})
    try:
        from . import lottery_grader
        await lottery_grader.grade_closed_tickets()
    except Exception as exc:
        logger.warning("lottery grade on settle failed: %s", exc)
    return {"ok": True, "ticket_id": ticket_id, **update}


def _aggregate_grades(rows: list[dict[str, Any]]) -> dict[str, Any]:
    closed = [r for r in rows if r.get("status") == "CLOSED" or r.get("closed_at")]
    open_rows = [r for r in rows if r.get("status") in {"OPEN", "HALTED"}]
    returns = [_num(r.get("haircut_return_pct"), 0) for r in closed]
    raw_returns = [_num(r.get("raw_return_pct"), 0) for r in closed]
    wins_30 = [r for r in returns if r >= 30]
    wins_100 = [r for r in returns if r >= 100]
    wins_300 = [r for r in returns if r >= 300]
    total = sum(returns)
    sorted_abs = sorted([abs(r) for r in returns], reverse=True)
    top1 = (sorted_abs[0] / sum(sorted_abs) * 100) if sorted_abs and sum(sorted_abs) else None
    top5 = (sum(sorted_abs[:5]) / sum(sorted_abs) * 100) if sorted_abs and sum(sorted_abs) else None
    ev = (total / len(closed)) if closed else None
    kill = "GATHERING"
    if len(closed) >= 60 and (ev or 0) <= 0:
        kill = "RETIRE_VARIANT"
    elif len(closed) >= 60:
        kill = "VALIDATED_POSITIVE"
    return {
        "total_tickets": len(rows),
        "open": len(open_rows),
        "closed": len(closed),
        "ev_per_ticket_pct_haircut": round(ev, 2) if ev is not None else None,
        "ev_per_ticket_pct_raw": round(sum(raw_returns) / len(raw_returns), 2) if raw_returns else None,
        "hit_rate_30": round(len(wins_30) / len(closed), 3) if closed else None,
        "hit_rate_100": round(len(wins_100) / len(closed), 3) if closed else None,
        "hit_rate_300": round(len(wins_300) / len(closed), 3) if closed else None,
        "median_ticket_pct": round(sorted(returns)[len(returns) // 2], 2) if returns else None,
        "top1_concentration_pct": round(top1, 1) if top1 is not None else None,
        "top5_concentration_pct": round(top5, 1) if top5 is not None else None,
        "kill_status": kill,
        "n_to_variant_decision": max(0, 60 - len(closed)),
        "haircut": {"entry_pct": ENTRY_HAIRCUT_PCT, "exit_pct": EXIT_HAIRCUT_PCT, "round_trip_pct": ROUND_TRIP_HAIRCUT_PCT},
    }


async def track_record() -> dict[str, Any]:
    rows = await _tickets(active_only=False)
    return _aggregate_grades(rows)


async def recent_picks(days: int = 14, tier: str | None = None) -> list[dict[str, Any]]:
    cutoff = (_now() - timedelta(days=days)).date().isoformat()
    rows = await _tickets(active_only=False)
    out = [r for r in rows if str(r.get("date") or "") >= cutoff]
    if tier:
        out = [r for r in out if r.get("tier") == tier]
    return out[:200]


async def board() -> dict[str, Any]:
    db = get_db()
    scan = await db.ll_scans.find_one({"_id": "current"}, {"_id": 0}) or {}
    tickets = await _tickets(active_only=False)
    active = [t for t in tickets if t.get("status") in {"OPEN", "HALTED"}]
    account_equity = await _account_equity()
    cap = account_equity * LEAGUE_CAP_PCT if account_equity else None
    deployed = sum(_num(t.get("ticket_notional"), TICKET_NOTIONAL) for t in active)
    regime = scan.get("regime") or await _latest_regime()
    status = str(regime.get("status") or regime.get("weather") or "unknown").lower()
    daily_limit = 1 if status == "downtrend" else MAX_DAILY_TICKETS
    if status in {"red", "doomsday"} or regime.get("halt_new_entries"):
        gate = {"status": "DISABLED", "reason": f"Regime {status} manages exits only", "color": "red"}
    else:
        gate = {"status": "ISSUANCE_OPEN", "reason": f"{daily_limit} ticket/day budget", "color": "green"}
    try:
        from . import lottery_grader
        truth = await lottery_grader.truth_board(limit=300)
    except Exception as exc:
        truth = {"ok": False, "reason": exc.__class__.__name__}
    return {
        "ok": True,
        "rubric_version": LL_RUBRIC_VERSION,
        "generated_at": _now().isoformat(),
        "scan": scan,
        "candidates": [annotate_lottery_candidate(row) for row in (scan.get("candidates") or [])],
        "tickets": active,
        "all_tickets": tickets[:300],
        "jackpot_board": _aggregate_grades(tickets),
        "book": {
            "ticket_notional": TICKET_NOTIONAL,
            "max_daily_tickets": daily_limit,
            "max_open_tickets": MAX_OPEN_TICKETS,
            "league_cap_pct": LEAGUE_CAP_PCT,
            "account_equity": account_equity or None,
            "cap_dollars": round(cap, 2) if cap is not None else None,
            "deployed_dollars": round(deployed, 2),
            "cap_usage_pct": round(deployed / cap * 100, 1) if cap else None,
        },
        "gate": gate,
        "truth_board": truth,
        "honesty": {
            "negative_skew_truth": "Lottery-profile stocks underperform on average; this book tests whether catalyst, float rotation, and structure lift the right tail enough to overcome the base rate.",
            "kill_criteria": "EV <= 0 after 60 graded tickets retires a variant; EV <= 0 after 150 League tickets retires the League.",
            "paper_fill_haircut": f"Headline grades subtract {ROUND_TRIP_HAIRCUT_PCT}% round trip: +{ENTRY_HAIRCUT_PCT}% entry and -{EXIT_HAIRCUT_PCT}% exit.",
            "data_limits": "Free float is a proxy unless verified from SEC/companyfacts; IEX/free intraday data is not Level 2 tape.",
        },
    }


async def league_candidates() -> dict[str, Any]:
    db = get_db()
    scan = await db.ll_scans.find_one({"_id": "current"}, {"_id": 0}) or {}
    return {"ok": True, "scan": scan, "candidates": [annotate_lottery_candidate(row) for row in (scan.get("candidates") or [])]}


async def league_tickets(active_only: bool = False) -> dict[str, Any]:
    return {"ok": True, "tickets": await _tickets(active_only=active_only)}


async def add_manual_play(ticker: str, entry_price: float, lottery_score: int | None = None,
                          risk_amount: float | None = None) -> dict[str, Any]:
    """Legacy endpoint now creates a League ticket."""
    return await issue_ticket(ticker, entry_price, score=lottery_score, reason="manual_legacy_endpoint")


async def settle_manual_play(ticker: str, exit_price: float, play_date: str) -> dict[str, Any]:
    tickets = await _tickets(active_only=True)
    match = next((t for t in tickets if t.get("ticker") == _clean_ticker(ticker) and t.get("date") == play_date), None)
    if not match:
        return {"ok": False, "reason": "ticket_not_found"}
    return await settle_ticket(match["ticket_id"], exit_price, reason="manual_legacy_settle")


async def update_manual_peak_marks(refresh: bool = True) -> int:
    result = await refresh_settlements() if refresh else {"updated": 0}
    return int(result.get("updated") or 0)


async def list_manual_plays(active_only: bool = False) -> list[dict[str, Any]]:
    return await _tickets(active_only=active_only)


async def lottery_manual_track_record() -> dict[str, Any]:
    record = await track_record()
    rows = await _tickets(active_only=False)
    record["history"] = [r for r in rows if r.get("status") == "CLOSED" or r.get("closed_at")]
    return record


async def manual_settle_track_pick(ticker: str, exit_ask: float, play_date: str) -> dict[str, Any]:
    return await settle_manual_play(ticker, exit_ask, play_date)


async def delete_track_pick(ticker: str, play_date: str) -> dict[str, Any]:
    db = get_db()
    res = await db.ll_tickets.delete_one({"ticker": _clean_ticker(ticker), "date": play_date})
    return {"ok": bool(res.deleted_count), "deleted": res.deleted_count}
