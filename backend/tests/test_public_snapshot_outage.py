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


@pytest.mark.asyncio
@pytest.mark.parametrize("reported", [120, None])
async def test_portfolio_snapshot_records_explicit_equity_source(monkeypatch, reported):
    from types import SimpleNamespace
    import hashlib
    monkeypatch.setattr(public_execution,"enabled",lambda:True)
    class Client:
        cfg=SimpleNamespace(account_id="fixture-account")
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def portfolio(self):
            return {"positions":[], "orders":[], "totalAccountValue":reported, "buyingPower":{"cashOnlyBuyingPower":120}}
    monkeypatch.setattr(public_execution.public_api,"PublicAPIClient",lambda **kwargs:Client())
    state=await public_execution._read_portfolio_state()
    assert state["account_key"]==hashlib.sha256(b"fixture-account").hexdigest()[:20]
    assert state["account_request_started_at"] <= state["account_received_at"]
    assert state["account_received_at"]
    assert state["equity_source"]==("BROKER_TOTAL" if reported else "ESTIMATED_OR_MISSING")


@pytest.mark.asyncio
async def test_persisted_snapshot_carries_account_receipt_and_source(monkeypatch):
    monkeypatch.setattr(public_execution,"enabled",lambda:True)
    payload={"ok":True,"broker":"public","equity":120,"cash_buying_power":120,
             "positions":[],"open_orders":[],"account_key":"synthetic","account_received_at":"2026-12-21T14:30:00+00:00","account_request_started_at":"2026-12-21T14:29:59+00:00","equity_source":"BROKER_TOTAL"}
    monkeypatch.setattr(public_execution,"portfolio_state",AsyncMock(return_value=payload))
    monkeypatch.setattr(trade_floor,"list_positions",AsyncMock(return_value=[]))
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
    await scheduler.persist_live_position_snapshot()
    account=d.live_position_snapshots.row["equities"]["account"]
    assert {k:account[k] for k in ("account_key","account_received_at","account_request_started_at","equity_source")} == {k:payload[k] for k in ("account_key","account_received_at","account_request_started_at","equity_source")}
    assert public_execution.portfolio_state.await_count==1


@pytest.mark.asyncio
@pytest.mark.parametrize("value_fields,expected", [
    ({}, None), ({"currentValue":None}, None), ({"currentValue":"bad"}, None),
    ({"currentValue":"NaN"}, None), ({"currentValue":"Infinity"}, None),
    ({"currentValue":True}, None), ({"currentValue":"-1"}, None),
    ({"currentValue":"0"}, 0), ({"currentValue":0}, 0),
    ({"currentValue":"110"}, 110), ({"current_value":"110"}, 110),
    ({"currentValue":None,"current_value":"110"}, None),
])
async def test_public_mark_provenance_survives_snapshot_compaction(monkeypatch,value_fields,expected):
    from types import SimpleNamespace
    monkeypatch.setattr(public_execution,"enabled",lambda:True)
    class Client:
        cfg=SimpleNamespace(account_id="fixture-account")
        async def __aenter__(self): return self
        async def __aexit__(self,*args): pass
        async def portfolio(self):
            return {"positions":[{"instrument":{"symbol":"TEST"},"quantity":"10",
                        "lastPrice":{"lastPrice":"11","timestamp":"2026-12-21T14:30:00+00:00"},
                        "costBasis":{"totalCost":"100"},**value_fields}],
                    "orders":[], "totalAccountValue":"210","buyingPower":{"cashOnlyBuyingPower":"100"}}
    monkeypatch.setattr(public_execution.public_api,"PublicAPIClient",lambda **kwargs:Client())
    state=await public_execution._read_portfolio_state()
    assert state["equity"] == 210
    row=state["positions"][0]
    compact=scheduler._compact_public_position(row)
    assert row["broker_market_value"] == expected
    assert compact["broker_market_value"] == expected
    assert compact["price_timestamp"] == "2026-12-21T14:30:00+00:00"
    # Reporting evidence is additive; existing normalized market value is untouched.
    legacy=public_execution._num(value_fields.get("currentValue") or value_fields.get("current_value"))
    if legacy == legacy:
        assert row["market_value"] == legacy
