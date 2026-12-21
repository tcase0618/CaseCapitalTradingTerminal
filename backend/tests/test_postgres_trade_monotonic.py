"""Fake transactional SQL concurrency harness; no live DB access."""
import asyncio
import copy
import json
import pytest
from services import postgres_store as pg

class FakeDatabase:
    def __init__(self):
        self.lock=asyncio.Lock()
        self.row={"client_order_id":"vbio-test","broker_base":"public","ticker":"VBIO","status":"OPEN",
                  "current_stop":1.35,"pm_active_stop":1.35,"peak_price_since_entry":1.50,"pm_ratchet_level":0}
        self.events=[]
    def acquire(self):return Conn(self)
class Conn:
    def __init__(self,db):self.db=db
    async def __aenter__(self):return self
    async def __aexit__(self,*_):pass
    def transaction(self):return Tx(self.db)
    async def fetchrow(self,sql,*args):
        assert "for update" in sql.lower() and self.db.lock.locked()
        assert args==("tf_trades","vbio-test")
        return {"payload":copy.deepcopy(self.db.row)}
    async def execute(self,sql,*args):
        assert self.db.lock.locked()
        if "update cc_collection_snapshots" in sql.lower():
            self.db.row=json.loads(args[2]);return "UPDATE 1"
        if "insert into cc_events" in sql.lower():
            self.db.events.append(json.loads(args[-1]));return "INSERT 0 1"
        raise AssertionError(sql)
class Tx:
    def __init__(self,db):self.db=db
    async def __aenter__(self):await self.db.lock.acquire();return self
    async def __aexit__(self,*_):self.db.lock.release()
@pytest.fixture
def fixture(monkeypatch):
    d=FakeDatabase()
    monkeypatch.setattr(pg,"_pool",d)
    async def yes():return True
    monkeypatch.setattr(pg,"init_schema",yes)
    c=pg.PostgresCollection("tf_trades")
    async def stale(_query):return {"client_order_id":"vbio-test","broker_base":"public","ticker":"VBIO","status":"OPEN","current_stop":1.35,"pm_active_stop":1.35,"peak_price_since_entry":1.50,"pm_ratchet_level":0}
    monkeypatch.setattr(c,"find_one",stale)
    return d,c
@pytest.mark.asyncio
async def test_stale_reconciliation_does_not_erase_ratchet(fixture):
    d,c=fixture
    await asyncio.gather(
        c.update_one({"client_order_id":"vbio-test","status":"OPEN"},{"$max":{"current_stop":1.80,"pm_active_stop":1.80,"peak_price_since_entry":1.83,"pm_ratchet_level":3}}),
        c.update_one({"client_order_id":"vbio-test","status":"OPEN"},{"$set":{"current_stop":1.35,"pm_active_stop":1.35,"peak_price_since_entry":1.50,"pm_ratchet_level":0,"qty_remaining":2}})
    )
    assert [d.row[k] for k in ("current_stop","pm_active_stop","peak_price_since_entry","pm_ratchet_level","qty_remaining")]==[1.80,1.80,1.83,3,2]
    assert len(d.events)==2
@pytest.mark.asyncio
async def test_stale_query_rechecked_after_trade_closes(fixture):
    d,c=fixture;d.row["status"]="CLOSED"
    r=await c.update_one({"client_order_id":"vbio-test","status":"OPEN"},{"$set":{"current_stop":2}})
    assert r.matched_count==0 and d.row["current_stop"]==1.35 and not d.events
@pytest.mark.asyncio
async def test_public_protection_cannot_be_unset(fixture):
    d,c=fixture;d.row["current_stop"]=1.80
    await c.update_one({"client_order_id":"vbio-test"},{"$unset":{"current_stop":1},"$set":{"qty_remaining":1}})
    assert d.row["current_stop"]==1.80 and d.row["qty_remaining"]==1
@pytest.mark.asyncio
async def test_noop_does_not_log_event(fixture):
    d,c=fixture;d.row["current_stop"]=1.80
    r=await c.update_one({"client_order_id":"vbio-test"},{"$set":{"current_stop":1.35}})
    assert r.modified_count==0 and not d.events
@pytest.mark.asyncio
async def test_paper_trade_not_subject_to_public_stop_policy(fixture,monkeypatch):
    d,c=fixture;d.row["broker_base"]="alpaca";d.row["current_stop"]=1.80
    await c.update_one({"client_order_id":"vbio-test"},{"$set":{"current_stop":1.35}})
    assert d.row["current_stop"]==1.35
