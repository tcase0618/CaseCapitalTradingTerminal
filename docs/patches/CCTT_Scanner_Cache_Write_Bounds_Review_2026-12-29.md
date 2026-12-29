# J+47 scanner price cache write bounds — offline performance review (December 29, 2026)

Apply once, zero fuzz after exact J+46 review c80d4ca7f07330aa5c1b4c1b0674afb680371d26, and [J+45 consolidated](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/bc1a80cb267b30c08dc0d8f2acc96336790eb136/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_45_2026-12-29.md). Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged.

Patch CCTT_Scanner_Cache_Write_Bounds_after_Price_Evidence.patch
SHA256 6033a5db66b1fb190c585e27afcd5fe82953539456118cafa3e5c77332d46adb
Blob 549f4db2ad3d5221ab555f859e751b245b07c392
Immutable commit 1f588d01ad00f397bf180939657051b90000a70a

## Bottleneck and measurement

Scanner price retrieval already groups provider requests and deduplicates symbols. Its final best-effort cache writes were still sequential across independent ticker keys. Await the same update_one writes in a per-scan semaphore of at most two (existing PostgreSQL pool ceiling); callers requesting one worker remain sequential. All writes settle before the batch returns. Preserve write fields, upsert semantics, same local fetched_at, provider order/call count, exact result order, quote validation/freshness and error isolation. No detached work or additional requests. This does not modify order submission, selection, any strategy or risk threshold. Performance depends on actual pool capacity/concurrent load; not a measured live trade latency.

Five runs per version, 84 synthetic valid symbols and simulated 10ms cache write delay: median 891.32ms to 452.82ms (1.97× faster / 49.2% shorter mock cache stage), peak concurrency 1 to 2, 84/84 identical quotes/writes and requests, exact output digest 29e95e18cf458e6e93a3dd960ed0f0743dfae6354356f682ca47927e8e1c9d7d. Baseline 3 failed, 9 passed in grouped-price tests; candidate and independent replay 140 affected tests pass each. Full backend 3,932 passed, 14 skipped, 154 deselected, 126 subtests. Frontend 274 files identical to J+45; 704 previous verified tests/build not rerun. 258 cumulative paths independently verified. Review only, no production/VPS/settings/order changes.

## Before/after source blobs
```
74a6b29d383e006cd0aa7d0113d754cd82604217 ad68b1a367e4ba7dc7064f915c73e4c81aadd79b backend/services/pricer.py
74f59f869a158216668868cbbc221f69ff203fdc 6b22276a6d78d78578232ef5ac2a4a26b0b94f71 backend/tests/test_scanner_grouped_quotes.py
```

## Reproducible benchmark (synthetic only, run with backend on PYTHONPATH, trade execution disabled)
```python
import asyncio,hashlib,json,time,statistics
from datetime import datetime,timezone
from types import SimpleNamespace
from services import pricer
now=datetime(2026,12,29,7,0,tzinfo=timezone.utc)
symbols=[f"T{i:03}" for i in range(84)]
pricer._now=lambda:now
pricer._public_configured=lambda:False
async def experiment():
 writes=[]; provider=[]; peak=active=0
 async def quote(t,**kwargs):
  provider.append(t)
  return {"ticker":t,"price":10+int(t[-3:]),"source":"public_quote",
   "provider_ts":now.isoformat(),"age_seconds":0,"fresh":True,
   "premarket_confirmed":True,"warning":None,"execution_eligible":True}
 async def update(query,data,*,upsert):
  nonlocal peak,active
  active+=1;peak=max(active,peak)
  try:
   await asyncio.sleep(.010)
   writes.append((query,data,upsert))
  finally:active-=1
 pricer.live_price_meta=quote
 pricer.get_db=lambda:SimpleNamespace(price_cache=SimpleNamespace(update_one=update))
 t=time.perf_counter(); result=await pricer.batch_live_price_meta(symbols); elapsed=time.perf_counter()-t
 assert len(provider)==len(writes)==len(result)==84 and active==0
 payload={"results":result,"writes":sorted(writes,key=lambda w:w[0]["ticker"]),"provider":sorted(provider)}
 return round(elapsed*1000,2),peak,hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
async def main():
 runs=[await experiment() for _ in range(5)]
 assert len(set(x[2] for x in runs))==1
 print(json.dumps({"runs":runs,"median_ms":statistics.median(x[0] for x in runs),"digest":runs[0][2],"peak":runs[0][1],"records":84}))
asyncio.run(main())
```
