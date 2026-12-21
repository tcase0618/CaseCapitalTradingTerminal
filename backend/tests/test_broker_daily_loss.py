from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from services import safety,public_execution,trade_floor
class State:
    def __init__(self):self.d={"daily_loss_breaker":{"date":safety._today_key(),"broker":"alpaca","day_start_equity":1000}}
    async def find_one(self,*a,**k):return self.d.copy()
    async def update_one(self,q,u,**k):
        for field,value in u["$set"].items():
            if "." in field:
                a,b=field.split(".",1);self.d.setdefault(a,{})[b]=value
            else:self.d[field]=value
@pytest.mark.asyncio
async def test_public_never_uses_paper_baseline(monkeypatch):
    s=State();monkeypatch.setattr(safety,"get_db",lambda:SimpleNamespace(bot_state=s))
    monkeypatch.setattr(public_execution,"enabled",lambda:True)
    monkeypatch.setattr(public_execution,"portfolio_state",AsyncMock(return_value={"ok":True,"equity":100,"equity_verified":True}))
    paper=AsyncMock(return_value={"equity":1000});monkeypatch.setattr(trade_floor,"get_account",paper)
    r=await safety.snapshot_day_start_equity();assert r["ok"] and r["broker"]=="public" and r["day_start_equity"]==100
    assert s.d["daily_loss_breaker"]["day_start_equity"]==1000
    assert (await safety.check_daily_loss({"equity":1000}))["reason"]=="equity_broker_mismatch"
    x=await safety.check_daily_loss({"equity":99,"broker":"public"},broker="public");assert x["drawdown_pct"]==1 and not x["tripped"]
    paper.assert_not_awaited()
@pytest.mark.asyncio
async def test_public_unverified_equity_fails_closed(monkeypatch):
    monkeypatch.setattr(public_execution,"enabled",lambda:True)
    monkeypatch.setattr(public_execution,"portfolio_state",AsyncMock(return_value={"ok":True,"equity":100,"equity_verified":False}))
    paper=AsyncMock(return_value={"equity":1000});monkeypatch.setattr(trade_floor,"get_account",paper)
    assert not (await safety.snapshot_day_start_equity())["ok"]
    assert not (await safety.check_daily_loss())["ok"]
    paper.assert_not_awaited()

@pytest.mark.asyncio
async def test_public_baseline_survives_overnight_and_premarket_scheduler(monkeypatch):
    from datetime import datetime,timezone
    s=State();monkeypatch.setattr(safety,"get_db",lambda:SimpleNamespace(bot_state=s))
    monkeypatch.setattr(public_execution,"enabled",lambda:True)
    monkeypatch.setattr(safety,"_now",lambda:datetime(2026,12,21,2,tzinfo=timezone.utc)) # Sunday 21 ET
    a=await safety.snapshot_day_start_equity(100,broker="public");assert a["date"]=="2026-12-21"
    monkeypatch.setattr(safety,"_now",lambda:datetime(2026,12,21,14,28,tzinfo=timezone.utc))
    b=await safety.snapshot_day_start_equity(95,source="scheduler_0928",broker="public")
    assert b["preserved"] and b["day_start_equity"]==100
