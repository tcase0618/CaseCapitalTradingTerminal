from unittest.mock import AsyncMock
import pytest
from services import scheduler, trade_floor, options_desk, public_execution

@pytest.mark.asyncio
async def test_public_outage_never_relabels_paper_book(monkeypatch):
    monkeypatch.setattr(public_execution,"enabled",lambda:True)
    monkeypatch.setattr(public_execution,"portfolio_state",AsyncMock(return_value={"ok":False,"broker":"public"}))
    monkeypatch.setattr(trade_floor,"list_positions",AsyncMock(return_value=[{"symbol":"PAPER","qty":1,"market_value":10}]))
    monkeypatch.setattr(trade_floor,"list_orders",AsyncMock(return_value=[]))
    monkeypatch.setattr(trade_floor,"get_account",AsyncMock(return_value={"equity":1000}))
    monkeypatch.setattr(options_desk,"positions",AsyncMock(return_value={"ok":True,"positions":[]}))
    monkeypatch.setattr(options_desk,"orders",AsyncMock(return_value={"ok":True,"orders":[]}))
    monkeypatch.setattr(options_desk,"account",AsyncMock(return_value={"ok":True,"account":{}}))
    class C:
        async def insert_one(self,row):self.row=row
        async def update_one(self,q,u,**kw):self.row=u["$set"]
    class DB:
        live_position_snapshots=C();bot_state=C()
    d=DB();monkeypatch.setattr(scheduler,"get_db",lambda:d)
    result=await scheduler.persist_live_position_snapshot()
    assert not result["ok"] and result["totals"] is None
    s=d.bot_state.row
    assert s["equities"]["broker"]=="public" and s["equities"]["position_count"] is None
    assert s["equities"]["positions"]==[] and s["protection_unverified"] is True
    assert s["alpaca_paper_equities"]["positions"][0]["symbol"]=="PAPER"

@pytest.mark.asyncio
async def test_inflight_public_snapshot_coalesces_without_stale_reuse(monkeypatch):
    import asyncio
    from types import SimpleNamespace
    monkeypatch.setattr(public_execution,"enabled",lambda:True)
    monkeypatch.setattr(public_execution.public_api,"config",lambda:SimpleNamespace(account_id="fixture"))
    calls=[]
    async def read():
        calls.append(1);await asyncio.sleep(0)
        return {"ok":True,"positions":[{"ticker":"ABC"}],"checked_at":"fixture"}
    monkeypatch.setattr(public_execution,"_read_portfolio_state",read)
    a,b=await asyncio.gather(public_execution.portfolio_state(),public_execution.portfolio_state())
    assert len(calls)==1 and a==b
    a["positions"][0]["ticker"]="CHANGED"
    assert b["positions"][0]["ticker"]=="ABC"
    await public_execution.portfolio_state();assert len(calls)==2
