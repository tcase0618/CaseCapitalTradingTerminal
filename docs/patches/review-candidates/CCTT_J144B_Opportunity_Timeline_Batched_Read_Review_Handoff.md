# J144B — Opportunity Timeline bounded read batching (review only)

Parent J143 handoff d20fdc3beeaced661e7ed59b7bcb819241e27f90. Apply after J143. Exact source 7cc0bf9c6874af92e0e330bf941fe6cb499d143e921a26b0d324f5358eb1819f (1019 files). Only backend/services/opportunity_timeline.py, postgres_store.py and backend/tests/test_opportunity_timeline_j116.py changed. All 366 frontend files byte-identical to J143 (1,627 tests and optimized build already passed).

Patch c0b26d6f30f10b8c8b2f0b3fe4cbf9680c7dfdca; SHA-256 efc51ecf258c8797298949909db3e42036535be23142f44ebd359ba2813b77ac; blob ed5e5841fd48f6c08a00e19d932a9c103f06856a. Exact immutable fetch and git apply --check passed.

## Engineering decision
Initial parallel two-connection prototype rejected: actual storage pool max clamps to 1–2. In a dummy 100 ms/read semaphore model at pool size 2, parallelism cut UI wait 201.3→100.8 ms but increased an unrelated request's median wait ~0→90.4 ms; at pool size 1 UI did not improve and other wait rose 90.4→190.9 ms. No rejected change published to runtime or review branch.

J144B instead batches two exact-cycle independent logical collections into one bounded SQL UNION ALL statement using one pool acquisition, each branch retaining original limit 2. No additional collection or unbound order lookup. Event-manifest and exact order identity gate unchanged. If batch fails, original bounded sequential reads preserve independent source status; no init or broker requests.

## Before/after — synthetic service wire, exact full response differential; five shuffled paired trials
- At 100 ms injected per physical read, median 405.066→304.122 ms, max 407.097→305.711 ms, four→three physical reads, peak one acquisition.
- At 25 ms injected per physical read, median 104.342→79.022 ms, max 106.015→83.288 ms, four→three reads, peak one.
- Injected cycle-read failure: median 51.750→76.816 ms, two→three reads including the failed batch; response exact and partial state preserved. Bounded failure cost explicitly retained.
- Fixture timing is NOT real PostgreSQL, page population, scan-to-fill or order latency improvement. Test with local real PostgreSQL / query plan and production-safe release validation before applying to live code. No executable available in this environment.

## Offline tests
Parent with augmented tests: 4 intended failures/16 passes; candidate 20/20. Full Python 3.13.5 pinned backend suite 5,876 passed, 16 skipped, 154 deselected, 128 subtests, zero failures; py_compile passed. Frontend source unchanged. No credentials, live/external or execution flags.
Rejection model archive SHA 0e8325ee8dc087255ecdf7d30a1492755a194bb3f5adbe509dd034bf3eebdabd. Focused/benchmark SHA 004f84ba07b00688ffa1974198bc6ede932a3064191d49f1afaff89e9aefad2a. Full backend SHA 99d1a43ee60ac9ff058c682cf37fc124521f841a545ccaac855ff848e11208e1.

Review artifact only, main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged prior to publication. No VPS deploy, runtime policy, order or provider change.
