# CCTT J+120 — Coverage and Early Finding warm-render optimization
Exact J119 review-only speed optimization; no new policy, provider requests, order behavior or storage changes.
# J120 Source Coverage pure projector overhead optimization
Exact J119 manifest SHA256 6263345f6f5f78b74c01c4611b4fd08b07d51abe860cf204593b3ff72da6a7ba verified, isolated 2-file patch applies cleanly. Only pure worklist + new focused test, no route/provid­er/DB/strategy/authority change. Existing parser unchanged; bounded request-local LRU max2048 exact plain timestamp strings and no state across projections. All malformed types still use original strict parser. Count statuses as each row processed and allocate only first25 affected examples instead of unused complete intermediate projected dict arrays. Same row cap1000, order, fields, unknown/empty/status/clock evidence, no reduced discovery/data volume or output changes.

## Exact differential and benchmark
Script J120-coverage-overhead-benchmark.py SHA256 d4d21bc6ed1300bd4ef85292fa99e991c44a1554d8cf543dcb4980fbd8c73298. Raw J120-coverage-overhead-results.jsonl SHA256 9fd582672dcd53ebcbf1ce078da05d13b5793624538d0507d2a865b0a7e482f7. Same-process randomized paired per variant; warm5 then 60 pure pairs per size/scenario, 20 actual ASGI pairs per N repeated clocks. 522 pure differential cases (500 deterministic mixed malformed/duplicate/stale/future/invalid types plus sizes0/1/25/26/84/840/1000/1001 and unique clocks) byte/gzip exact and 4 cross-request now checks, no exceptions. Source document unchanged. Actual scan.latest response uses same app and same retained mock, flips old/new projector only, fixed injected now; full response bytes equal each pair; no provider/init calls, no DB/read latency included. Gzip mtime0, compressed identical both before/after. 

| Rows | Clock scenario | Pure prior p50/p95 ms | Optimized p50/p95 ms | Median paired saved ms | Faster pairs |
|---:|---|---:|---:|---:|---:|
|84|Repeated|0.971/1.989|0.615/1.013|0.380|51/60|
|840|Repeated|9.628/14.677|3.802/6.302|5.565|59/60|
|1000|Repeated|15.797/22.884|6.147/12.305|8.495|59/60|
|84|Distinct|1.100/2.948|0.997/2.632|0.116|40/60|
|840|Distinct|11.520/19.276|8.960/14.283|3.169|47/60|
|1000|Distinct|9.781/13.931|7.001/11.118|2.564|56/60|

Repeated timestamp stress shows clear pure projection improvement ~61% at larger sizes. Distinct timestamp sensitivity still improves (larger input ~22–28% median); 84-row impact small. No absolute scan speed or VPS change.

| Rows | Actual same app route prior p50/p95 ms | Optimized p50/p95 ms | Paired median saved | Faster pairs | Full raw/gzip bytes (both equal) |
|---:|---:|---:|---:|---:|---:|
|84|15.296/25.383|14.621/23.477|0.108ms|10/20|122251/7039|
|840|112.870/192.961|102.118/128.671|16.691ms|16/20|1028159/31177|
|1000|100.020/129.169|91.384/178.447|5.592ms|13/20|1219899/35394|

Route p95 at1000 worsened; host/serialization tails still variable. 84 no convincing route improvement (10/20 faster); 840 stronger but modest sample. Primary justification is isolated pure path reduction with exact outputs, not a guaranteed end-to-end latency claim. Receipt raw/gzip repeated: 84 17725/2067;840 17740/2065;1000 17748/2062. Distinct: 18110/2257,18125/2257,18133/2255. Before/after same byte count and content.

No live provider, broker, scan duration, production latency or order behavior asserted. Adopt narrow optimization on review branch only if focused regression passes.

## Final focused regression
14 passed, 6 existing framework deprecation warnings, 2.03s; test_source_coverage_worklist_j119.py and test_source_coverage_overhead_j120.py. No further code or patch changes. Full integrated suite pending root.
# J120 Early Finding immutable-receipt and minute-bucket render boundary

Exact J119 reference. One page plus two deterministic regression tests; no network, cadence, strategy, scoring, order, deployment or backend changes. Confirmed read path replaces HTTP receipt on successful fetch, retained error/metadata/age/focus ticks retain object identity. Existing validity test was traversing every row and all 24 historical events every parent render, rebuilding lanes, pass counts, filter/sort and watch membership; raw now and fresh closure also rerendered each visible row on every 15s age tick even when its displayed quote-age string had not changed.

Memoize immutable row validation and lane/ticker/pass projection, exact filter/sort dependencies, watch membership and missing index. Memoize Finding row by actual raw row, displayed quoteAge (age/freshness string computed each parent tick; stale threshold transitions preserved), stable watcher callback, comparison availability, receipt clock, blocked cycle map and session prop (auth rebind forced). Local expanded state, filter/sort order, counts, malformed/retained errors and Decision Diff remain unchanged. Successful new receipt replaces row reference and recomputes; no caching across mutable raw data outside actual immutable HTTP workflow.

## Paired mounted warm clock benchmark
Same synthetic raw receipts, 45 and 84 ticker rows × 24 historical events, all collapsed, same watch list including missing ticker, same sorted projection, 3 warmup + 20 simulated 15-second age ticks each. Actual mounted React + jsdom in shared host; real captured millisecond wall clock, not fake timer delta. Getter instrumentation only observes properties; no network. Exact matching DOM text hash over every sampled tick, same node/visible counts and 0 refresh invocations. The first fake performance.now result was invalid and discarded; derived-only intermediate timing was mixed. These are final paired row-memo results, not live browser latency, scan latency or end-to-end speed.

| Workload | Baseline → candidate p50 ms | p95 ms | p99 ms | Older event signals reads | Latest event signals reads | Ticker reads |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 45×24 | 42 → 9 | 88 → 64 | 185 →154 | 20700→0 | 2700→225 | 12220→2025 |
| 84×24 | 74 → 12 | 160→102 | 194→126 | 38640→0 | 5040→420 | 31460→3780 |

Selected property accesses total 35,620→2,250 (93.7%) and 75,140→4,200 (94.4%); deterministic work count, not whole-app CPU reduction. Rows rerender on 5 displayed quote-minute changes rather than all 20 raw ticks. Timing deserves caution: two sequential processes, 20 samples, shared host contention, ms resolution; no general live speed multiplier or new scan timing claim. DOM hashes 45 fb5a6feca548d8f94170e6123e32c05b3f97bc25cfca5f1667b147c14fd610b0, 84 8993faf107bebdc28ad0fb6b363a820ab3c95ccc5c35e50bc4211940f7f87ee1; nodes 577 and 1045 unchanged. Harness J120-earlyfinding-benchmark.test.jsx SHA848b0250c75b2d79595553c4de72447d2af9d64f5baf6a911a5a683d624dc883; final raw logs J120-final-baseline-benchmark.log and J120-final-candidate-benchmark.log.

## Tests / release
Exact baseline reproduced repeated history reads: baseline regression 1 failed/1 passed, old historical reads 990→1980 on first unchanged clock tick; candidate unchanged. Final focused 61/61 across six Early Finding/Decision Diff suites (59 incumbent +2 new), including filter/sort/watch missing/invalid replacement, stale and age progression, unchanged latest row render skip, original Decision Diff auth transitions. Exact J119 git apply --check passed. No full build in isolated assignment yet; integrated build remains separate. No live calls/settings/orders or GitHub push.
Patch SHA 8e05785c20c34d2260e627b4e5b7bcb323d2eca191b4d22ed5abfc276cd7f9c4.

## Independent integration
4 changed files; patch SHA256 d1bade2ccbf953a5c425f5ce5af010ddfc54a144f1d22594aece8a2fa0e0cff5, Git blob d1c046f6ca5d2d63ce79513d4fc9a8e11a2c3937; cumulative549 paths SHA256 873b35a07a8e3862b73a62e90e65cb37e147af1dd169af72b3ce10352bbeb199; filtered993 SHA256 d4b26707bd7c5dc27451c0c5a23ba5122de65ed75cdf92d3d83bfb037bf97b6d. Full suites and build pending. No scan-to-fill/live timing claim.

Independent integration passed: 5,721 backend, 15 skipped, 154 deselected, 128 subtests; 1,171 frontend across69 suites; optimized CI build passed. Exact993 filtered unchanged. Synthetic timing only, no production change.
