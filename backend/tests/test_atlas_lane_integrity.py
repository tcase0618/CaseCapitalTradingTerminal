"""Offline regressions through the same ASGI routes used by the terminal."""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from bs4 import BeautifulSoup

from services import finviz_discovery as fv
from services import lottery, pm_rules, portfolio_manager as pm, public_execution, trade_floor, trading_halts

NOW = datetime(2026, 11, 18, 15, tzinfo=timezone.utc)
QUERY = "https://finviz.com/screener.ashx?v=111"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv('TERMINAL_ACCESS_CODE', 'offline-fixture')
    monkeypatch.setenv('TERMINAL_SESSION_SECRET', 'offline-fixture-only')
    import server
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://offline.test",
                             headers={"X-Terminal-Session": server._issue_operator_token()})


def lanes():
    core = dict(ticker="TEST", price=10, stop_loss=9, target_blended=14, risk={"score": 0},
                signals=["A"], trade_score=18.5 / .55)
    specialist = dict(core, signals=["B"], trade_score=6 / .55, signal_score=9.2 / 1.4,
                      pm_routable=True, source_scan="specialist", target_source="source_prior_high",
                      strategy_scanner={"screener_id": "specialist"})
    return core, specialist


async def test_pm_route_separates_40_and_36_7(monkeypatch, client):
    core, specialist = lanes()
    scan = {"results": [core], "strategy_payload": {"candidates": [specialist]}}
    db = SimpleNamespace(scan_results=SimpleNamespace(find_one=AsyncMock(return_value=scan)))
    monkeypatch.setattr(pm, "get_db", lambda: db)
    monkeypatch.setattr(pm, "_equity_book_context", AsyncMock(return_value={"broker": "public"}))
    monkeypatch.setattr(trade_floor, "regime_status", AsyncMock(return_value={"status": "green"}))
    monkeypatch.setattr(pm_rules, "get_ruleset", AsyncMock(return_value={}))
    monkeypatch.setattr(pm_rules, "profile_override_for", AsyncMock(return_value={}))
    async with client:
        result = await client.get("/api/portfolio_manager/latest?mode=AGGRESSIVE&equity=1000")
    assert result.status_code == 200
    winner, = result.json()["recommendations"]
    assert [(r["pm_score"], r["action"]) for r in winner["lane_decisions"]] == [
        (40, "WATCH"), (36.7, "REJECT")]
    assert winner["allocation_usd"] == 0 and winner["signals"] == ["A"]


def test_qualified_thesis_retains_own_basis_and_only_one_allocation():
    a, b = lanes()
    b.update(signals=["B", "C", "D"], trade_score=40, signal_score=10, target_blended=15)
    a.update(signals=["A", "E", "F"], trade_score=35, signal_score=8)
    for order in ([a, b], [b, a]):
        winner, = pm.evaluate_rows(order, mode="AGGRESSIVE", regime={"status": "green"})
        assert winner["thesis_id"] == pm.thesis_id(b)
        assert winner["allocation_usd"] > 0 and winner["target"] == 15
        assert winner["signals"] == b["signals"] and len(winner["lane_decisions"]) == 2
    for change in [{"risk": {}}, {"risk": {"score": float("nan")}}, {"target_is_proxy": True},
                   {"target_source": None}, {"read_only": True}]:
        blocked, = pm.evaluate_rows([{**b, **change}], mode="AGGRESSIVE")
        assert blocked["entry_blockers"] and not blocked["allocation_usd"]


@pytest.mark.parametrize("field,bad", [
    ("spread_pct", 3), ("failed_breakout_today", True),
    ("reverse_split_30d", True), ("dilution", {"active": True}), ("halt", True)])
def test_erasing_adverse_evidence_never_improves_score(field, bad):
    row = dict(ticker="TEST", price=4, volume=8000000, float_shares=2000000,
               change_pct=50, relative_volume=20, short_float_pct=40, signals=["ATTENTION"],
               failed_breakout_today=False, reverse_split_30d=False, spread_pct=0,
               dilution={"active": False})
    assert lottery._score_candidate(row, set())["eligible"]
    if field == "halt":
        adverse = lottery._score_candidate(row, {"TEST"})
        missing = lottery._score_candidate(row, None)
    else:
        adverse = lottery._score_candidate({**row, field: bad}, set())
        del row[field]
        missing = lottery._score_candidate(row, set())
    assert missing["score"] <= adverse["score"]
    assert not missing["eligible"] and missing["entry_blockers"]


@pytest.mark.parametrize("payload", [{"ok": False, "halts": []}, {"ok": True},
                                     {"ok": True, "halts": [{"symbol": "TEST"}]}])
async def test_failed_halts_never_clear(monkeypatch, payload):
    monkeypatch.setattr(trading_halts, "fetch_halts", AsyncMock(return_value=payload))
    assert await lottery._halted_symbols() is None


@pytest.fixture
def frozen(monkeypatch):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW
    monkeypatch.setattr(fv, "datetime", Clock)
    monkeypatch.setattr(lottery, "_now", lambda: NOW)


@pytest.mark.parametrize("age,query,terminal,expected", [
    (1, QUERY, False, False), (1, QUERY, True, True), (301, QUERY, True, False),
    (-1, QUERY, True, False), (1, QUERY + "&f=other", True, False)])
def test_explicit_empty_receipt(frozen, age, query, terminal, expected):
    stamp = NOW - timedelta(seconds=age)
    html = f'<main data-market-as-of="{stamp.isoformat()}">'
    if terminal:
        html += '<div data-pagination-exhausted="true" data-row-count="0"></div>'
    batch = fv.ScreenRows(QUERY)
    batch.receipt["attempted"] = 1
    batch.observe(SimpleNamespace(url=query + "&r=1"), BeautifulSoup(html, "html.parser"), 1)
    assert batch.receipt["complete"] is expected


def test_session_boundary_and_prior_history_do_not_create_events():
    opening = NOW.replace(hour=14, minute=30)
    row = {"ticker": "TEST", "discovery_provider_at": (opening - timedelta(seconds=1)).isoformat(),
           "discovery_fetched_at": opening.isoformat(), "discovery_session": "2026-11-18:REGULAR"}
    assert not fv.fresh(row, opening)
    assert "SERIAL_RUNNER" not in lottery.lottery_strategy_fits({"prior_runner_events": 4}, [])
    row.update(discovery_provider_at=opening.isoformat())
    state, events = fv.transition({}, [row], False, opening)
    assert events == {"TEST": "DISCOVER"}
    assert fv.transition(state, [row], False, opening)[1] == {}
    assert fv.transition(state, [], False, opening)[0]["TEST"]["active"]
    later = opening + timedelta(seconds=60)
    row.update(discovery_provider_at=later.isoformat(), discovery_fetched_at=later.isoformat())
    assert fv.transition(state, [row], False, later)[1]["TEST"] == "MONITOR"
    inactive, _ = fv.transition(state, [], True, opening)
    assert fv.transition(inactive, [row], False, later)[1]["TEST"] == "REACTIVATE"


async def test_lottery_route_dedup_and_missing_halts(monkeypatch, frozen, client):
    collection = SimpleNamespace(find_one=AsyncMock(return_value=None), insert_one=AsyncMock(), update_one=AsyncMock())
    monkeypatch.setattr(lottery, "get_db", lambda: SimpleNamespace(ll_scans=collection))
    monkeypatch.setattr(lottery, "log_activity", AsyncMock())
    monkeypatch.setattr(trading_halts, "fetch_halts", AsyncMock(side_effect=TimeoutError()))
    for name in ("_short_interest_candidates", "_attention_candidates", "_pharma_catalyst_candidates"):
        monkeypatch.setattr(lottery, name, AsyncMock(return_value=[]))
    monkeypatch.setattr(lottery, "_latest_regime", AsyncMock(return_value={"status": "green"}))
    monkeypatch.setattr(lottery, "_dilution_flag", AsyncMock(return_value={"active": False}))
    async def page(client, url):
        html = f'<main data-market-as-of="{NOW.isoformat()}"><div class="fv-table_row" data-row-key="TEST"></div>'
        return SimpleNamespace(url=url, text=html, status_code=200)
    monkeypatch.setattr(lottery, "fetch_page", page)
    async def quotes(rows):
        assert len(rows) <= 1
        return rows
    monkeypatch.setattr(lottery, "_attach_live_price_meta", quotes)
    async with client:
        first = (await client.post("/api/lottery/scan")).json()
        row, = first["candidates"]
        assert row["halt_status"] == "UNKNOWN" and not row["eligible"]
        assert row["discovery_event"] == "DISCOVER"
        assert not first["scan"]["discovery_health"]["finviz_complete"]
        collection.find_one.return_value = first["scan"]
        second = (await client.post("/api/lottery/scan")).json()
        assert second["count"] == 0


async def test_identical_pages_shared_only_within_cycle(monkeypatch):
    request = AsyncMock(return_value=SimpleNamespace(status_code=200))
    monkeypatch.setattr(fv, "_request_page", request)
    @fv.share_pages_in_cycle
    async def cycle():
        await asyncio.gather(*(fv.fetch_page(None, QUERY + f"&r={r}&cc_refresh={i}")
                               for i, r in enumerate((1, 1, 21))))
    await cycle()
    await cycle()
    assert request.await_count == 4


async def test_ambiguous_public_approvals_stop_before_broker(monkeypatch):
    monkeypatch.setattr(public_execution, "enabled", lambda: True)
    row = {"ticker": "TEST", "action": "STARTER", "allocation_usd": 10}
    result = await public_execution.execute_pm_equity([row, dict(row, ticker="test")])
    assert not result["executed"] and len(result["rejected"]) == 2
