"""Intent CAS must recheck the real locked row. No live broker or VPS access."""
import asyncio
import copy
import json
import os
from urllib.parse import urlparse
from uuid import uuid4

import pytest
from services import execution_safety as guard, postgres_store as pg

KEY = "public-isolated-test"
ORDER = "synthetic-original-order"
ROW = {"_id": f"intent:{KEY}", "client_order_id": KEY, "scope": "public_equity_exit",
       "symbol": "TEST", "side": "sell", "status": "claimed", "expires_at": "2027-01-01"}
EXPECTED = {"client_order_id": KEY, "scope": "public_equity_exit", "symbol": "TEST",
            "side": "sell", "status": "claimed"}


class FakePool:
    """Transaction checkpoint imitates stale initial reads; not an actual DB."""
    def __init__(self, row):
        self.row=copy.deepcopy(row)
        self.lock=asyncio.Lock()
    def acquire(self):
        return self
    async def __aenter__(self):
        return self
    async def __aexit__(self,*args):
        pass
    def transaction(self):
        return self.lock
    async def fetchrow(self, sql, *args):
        assert "for update" in sql.lower() and self.lock.locked()
        assert args==("execution_intents", ROW["_id"])
        return {"payload":copy.deepcopy(self.row)} if self.row else None
    async def execute(self, sql, *args):
        assert self.lock.locked()
        if "update cc_collection_snapshots" in sql:
            self.row=json.loads(args[2])
            return "UPDATE 1"
        assert "insert into cc_events" in sql
        return "INSERT 0 1"


@pytest.mark.asyncio
async def test_stale_intent_cas_and_deleted_row_do_not_ack(monkeypatch):
    p=FakePool(ROW)
    monkeypatch.setattr(pg,"_pool",p)
    async def ready(): return True
    monkeypatch.setattr(pg,"init_schema",ready)
    c=pg.PostgresCollection("execution_intents")
    async def stale(_): return copy.deepcopy(ROW)
    monkeypatch.setattr(c,"find_one",stale)
    a,b=await asyncio.gather(c.update_one(EXPECTED,{"$set":{"status":"exit_outcome_unknown"}}),
                             c.update_one(EXPECTED,{"$set":{"status":"exit_outcome_unknown"}}))
    assert sorted([a.matched_count,b.matched_count])==[0,1]
    p.row=None
    assert (await c.update_one(EXPECTED,{"$set":{"status":"claimed"}})).matched_count==0


@pytest.mark.asyncio
@pytest.mark.postgres_integration
async def test_real_isolated_postgres_concurrent_intent_cas(monkeypatch):
    """Run ONLY with an explicitly named disposable localhost *_pytest database."""
    dsn=os.getenv("CCTT_ISOLATED_PG_TEST_DSN")
    if not dsn:
        pytest.skip("CCTT_ISOLATED_PG_TEST_DSN unavailable; no actual Postgres claim")
    u=urlparse(dsn)
    if u.hostname not in {"localhost", "127.0.0.1", "::1"} or not u.path.endswith("_pytest"):
        pytest.fail("Test requires disposable localhost database named *_pytest")
    asyncpg=pytest.importorskip("asyncpg")
    schema="exit_cas_"+uuid4().hex
    admin=await asyncpg.connect(dsn)
    pool=None
    try:
        await admin.execute(f'create schema "{schema}"')
        await admin.execute(f'create table "{schema}".cc_collection_snapshots(collection text,doc_key text,payload jsonb,updated_at timestamptz default now(),primary key(collection,doc_key))')
        await admin.execute(f'create table "{schema}".cc_events(collection text,natural_key text,event_type text,source text,occurred_at timestamptz,payload jsonb)')
        await admin.execute(f'insert into "{schema}".cc_collection_snapshots(collection,doc_key,payload) values($1,$2,$3::jsonb)',"execution_intents",ROW["_id"],json.dumps(ROW))
        pool=await asyncpg.create_pool(dsn,min_size=2,max_size=4,server_settings={"search_path":schema})
        monkeypatch.setattr(pg,"_pool",pool)
        monkeypatch.setattr(pg,"_schema_ready",True)
        c=pg.PostgresCollection("execution_intents")
        monkeypatch.setattr(guard,"get_db",lambda: type("DB",(),{"execution_intents":c})())
        gate=asyncio.Barrier(2)
        real_find=c.find_one
        async def stale_both(query):
            row=await real_find(query)
            await gate.wait()
            return row
        monkeypatch.setattr(c,"find_one",stale_both)
        async def transition():
            try:
                await guard.mark_execution_intent(KEY,"exit_outcome_unknown",{"expected_order_id":ORDER},expected=EXPECTED)
                return True
            except RuntimeError as e:
                assert "not durably acknowledged" in str(e)
                return False
        results=await asyncio.wait_for(asyncio.gather(transition(),transition()),timeout=15)
        assert sorted(results)==[False,True]
        monkeypatch.setattr(c,"find_one",real_find)
        row=await real_find({"_id":ROW["_id"]})
        assert row["status"]=="exit_outcome_unknown" and row["details"]["expected_order_id"]==ORDER
        assert "expires_at" not in row
        await admin.execute(f'delete from "{schema}".cc_collection_snapshots where collection=$1 and doc_key=$2',"execution_intents",ROW["_id"])
        with pytest.raises(RuntimeError,match="not durably acknowledged"):
            await guard.mark_execution_intent(KEY,"exit_outcome_unknown",{"expected_order_id":ORDER},expected=EXPECTED)
        assert await real_find({"_id":ROW["_id"]}) is None
    finally:
        if pool is not None:
            await pool.close()
        await admin.execute(f'drop schema if exists "{schema}" cascade')
        await admin.close()
