from datetime import datetime, timezone
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock

from services import candidate_ledger, scanner, strategy_screeners, lottery, scheduler


async def test_read_views_and_scan_only(monkeypatch):
    import server
    missing = Obj(find_one=AsyncMock(return_value=None))
    db = Obj(candidate_ledgers=missing, strategy_screeners=missing)
    for mod in (candidate_ledger, server):
        monkeypatch.setattr(mod, "get_db", lambda: db)
    build = AsyncMock()
    monkeypatch.setattr(candidate_ledger, "build_from_scan", build)
    monkeypatch.setattr(strategy_screeners, "run_all", AsyncMock())
    monkeypatch.setattr(lottery, "run_dedicated_lottery_scan", AsyncMock())
    monkeypatch.setattr(scanner, "run_scan", AsyncMock(return_value={"results": []}))
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert (await server.scan_candidate_ledger())["status"] == "MISSING"
    assert (await server.scan_strategy_screeners())["status"] == "MISSING"
    build.assert_not_awaited()
    strategy_screeners.run_all.assert_not_awaited()
    await server.run_scan_now()
    scanner.run_scan.assert_awaited_once_with(triggered_by="admin_dashboard", auto_execute=False)


async def test_et_calendar_across_5000_rows(monkeypatch):
    import server

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 18, 18, tzinfo=timezone.utc).astimezone(tz)

    async def snapshots(*_):
        yield dict(finished_at="2026-12-18T13:01:00Z", triggered_by="morning_scan", cycle_id="x",
                   lock_lost=True, results=[{"ticker": "B"}, {"symbol": "$b"}, {"ticker": "A"}])
        yield dict(finished_at="2026-12-18T01:01:00Z", results=[{"ticker": "B"}])
        for _ in range(5001):
            yield dict(finished_at="2026-11-02T13:00:00Z", results=[{"ticker": "A"}])

    async def runs(*_):
        yield dict(job_id="morning_scan", finished_at="2026-12-18T13:02:00Z", status="DEGRADED")

    monkeypatch.setattr(server, "datetime", Clock)
    monkeypatch.setattr(server, "get_db", lambda: Obj(scan_results=Obj(find=snapshots), scheduler_runs=Obj(find=runs)))
    result = await server.scan_replay_calendar(10)
    prev, today = result["calendar"]
    assert prev["absent_previous"] is None and today["absent_previous"] == 1
    assert today["result_rows"] == 3 and today["passed_tickers"] == 2 and today["new_tickers"] == 0
    assert today["morning"][0]["lock_lost"] and not today["morning"][0]["full_cycle_finished_at"]
    assert "2026-12-16" in result["missing_sessions"] and result["morning_runs"][0]["status"] == "DEGRADED"


async def test_scheduler_error_receipt(monkeypatch):
    insert = AsyncMock()
    monkeypatch.setattr(scheduler, "_stock_scan_market_day_now", AsyncMock(side_effect=TimeoutError("hidden")))
    monkeypatch.setattr(scheduler, "get_db", lambda: Obj(scheduler_runs=Obj(insert_one=insert)))
    await scheduler._daily_scan_job("morning_scan")
    run = insert.call_args.args[0]
    assert run["status"] == "ERROR" and run["reason"] == "TimeoutError" and run["invoked_at"]


async def test_funnel_projection_from_saved_families_only(monkeypatch):
    import server

    class Fixture:
        def __init__(self, rows):
            self.rows = rows

        def find(self, *_):
            return self

        def sort(self, *_):
            return self

        async def to_list(self, limit):
            assert limit is None
            return self.rows

    db = Obj(scan_results=Fixture([dict(results=[dict(ticker="A"), dict(ticker="$a")])]),
             strategy_screeners_history=Fixture([dict(candidates=[dict(ticker="B")])]),
             portfolio_manager_history=Fixture([dict(recommendations=[dict(ticker="B", action="STARTER")])]))
    monkeypatch.setattr(server, "get_db", lambda: db)
    data = await server.scan_funnel_today()
    assert data["members"]["routed"] == ["A", "B"] and data["members"]["pm_approved"] == ["B"]
    assert data["counts"]["gated"] is None and data["members"]["executed"] is None
