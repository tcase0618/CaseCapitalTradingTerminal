"""Isolated actual PostgreSQL differential for object-only dotted keys."""
import asyncio, json, os, time
from pathlib import Path
import asyncpg
from services import postgres_store as pg

async def main():
 dsn=os.environ['FIXTURE_DSN']; assert dsn.startswith('postgresql://fixture@127.0.0.1:') and dsn.endswith('/postgres')
 cn=await asyncpg.connect(dsn)
 assert Path(await cn.fetchval('show data_directory')).resolve()==Path(os.environ['FIXTURE_DATA']).resolve()
 pg._pool=await asyncpg.create_pool(dsn,min_size=1,max_size=2); pg._schema_ready=False
 async def init(): return True
 pg.init_pool=init
 patterns=[{}, {'history':None},{'history':[]},{'history':['x']},{'history':[None,'x']},{'history':['a','z']},{'history':[{'symbol':'x'}]}, {'history':{'0':'x'}},{'history':{'0':None}},{'history':{'0':['x',None]}},{'history':{'0':{'symbol':'x'}}},{'history':{'0':'a','-1':'z','symbol':'x'}},{'history':{'1':'x','+1':'x','01':'x'}},{'history':{'-1':None,' 0 ':'x'}},{'history':{'symbol':None}},{'history':{'symbol':['a','x']}},{'history':{'symbol':'z'}},{'history':'x'},{'history':False},{'history':{'nested':{'0':'a'}}},{'history':{'nested':['x']}},{'history':{'0':[]}}]
 docs=[{'_id':f'row{n:03d}','created_at':f'2026-01-{n//24+1:02d}T{n%24:02d}:00:00Z',**p} for n,p in enumerate(patterns*4)]
 paths=['history.0','history.1','history.-1','history.+1','history.01','history. 0 ','history.0.symbol','history.nested.0','history.symbol','history.missing']
 predicates=[{'$exists':False},{'$exists':True},None,'x',{'$ne':'x'},{'$ne':None},{'$nin':['x']},{'$nin':[None,'x']},{'$in':['x',None]},{'$in':[]},{'$nin':[]},{'$gt':'a'},{'$gte':'a'},{'$lt':'z'},{'$lte':'z'}, {'$ne':123},{'$in':[1,'x']}]
 qs=[{k:v} for k in paths for v in predicates]
 qs += [{'$and':[{'history.0':{'$exists':False}},{'history.symbol':{'$nin':['z']}}]}, {'$or':[{'history.0':'a'},{'history.-1':{'$exists':False}}]}]
 out={'rows':len(docs),'queries':len(qs),'version':await cn.fetchval('show server_version'),'exact':0,'sql_exact_mismatches':0,'sql_false_negatives':0,'actual_id_mismatch':0,'count_mismatch':0,'window_mismatch':0,'errors':0,'examples':[]}
 try:
  assert await pg.init_schema()
  coll=pg.PostgresCollection('sql_path_fixture'); await coll.insert_many(docs)
  assert await coll.count_documents({})==len(docs)
  start=time.monotonic()
  for q in qs:
   expected=[d['_id'] for d in docs if pg._matches(d,q)]
   params=['sql_path_fixture']; sql, exact=pg._sql_filter(q,params)
   try:
    raw=[r['id'] for r in await cn.fetch(f"select payload->>'_id' as id from cc_collection_snapshots where collection=$1 and ({sql})",*params)]
    got=[d['_id'] for d in await coll.find(q).to_list(None)]
    count=await coll.count_documents(q)
    win,_=await coll._read(q,sort=[('created_at',1)],limit=5,skip=2)
    win=[d['_id'] for d in win]
    missing=sorted(set(expected)-set(raw)); extra=sorted(set(raw)-set(expected))
    em=exact and (missing or extra); am=sorted(expected)!=sorted(got); cm=count!=len(expected); wm=win!=expected[2:7]
    out['exact']+=int(exact); out['sql_exact_mismatches']+=int(bool(em));out['sql_false_negatives']+=len(missing);out['actual_id_mismatch']+=int(am);out['count_mismatch']+=int(cm);out['window_mismatch']+=int(wm)
    if (em or am or cm or wm) and len(out['examples'])<10:out['examples'].append({'q':q,'exact':exact,'expected_count':len(expected),'raw_count':len(raw),'count':count,'missing':missing[:4],'extra':extra[:4],'window_expected':expected[2:7],'window_actual':win})
   except Exception as e:
    out['errors']+=1
    if len(out['examples'])<10:out['examples'].append({'q':q,'error':type(e).__name__+': '+str(e)[:180]})
  out['seconds']=round(time.monotonic()-start,3);print(json.dumps(out))
 finally: await pg._pool.close();await cn.close()
asyncio.run(main())
