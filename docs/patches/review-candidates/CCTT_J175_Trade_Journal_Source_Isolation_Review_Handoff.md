# CCTT J175: Trade Journal independent source-failure isolation

**Review only, not a production release.** Base: exact J174 source manifest (1062 paths, SHA-256 b70e335173f6d7e6cae0f4a99d481127f29d5ca87f536e367d3c9fc3b71ef546), applied after the immutable review chain on main e1912bf355d35ea90cb60c1aa492509fa64229f4. Do not apply the patch directly to main or deployed files. T-Dot stores review artifacts, not a runnable release.

## Defect and change
When an independent saved collection read failed, the Trade Journal endpoint could return HTTP 500 and withhold valid saved trades or decisions from unrelated collections. Actual isolated PostgreSQL statement errors on PM history, saved trades, and ratchet history reproduced all three failures through the real ASGI endpoint. J175 prioritizes trades and PM history, reads each source once, sequentially with a two-second per-read and six-second shared primary-read budget, and records source-specific OBSERVED, FAILED, TIMED_OUT, MALFORMED, NOT_ATTEMPTED or NOT_APPLICABLE. Existing eight-second observation and two-second optional count budgets remain separate. Read windows remain bounded, no additional API calls, no new database reads, no provider or order calls. A failed PM history never becomes a fabricated empty/zero history or current-rule replay; a failed trade source cannot become zero trade records or verified fills. Full account continuity remains unverified. True observed zero stays zero. Previously loaded failed-source evidence is not silently merged into a new receipt.

Actual Trade Journal mounted view labels partial data and unknown sources, keeps confirmed neighboring evidence visible, and gives unavailable empty-state text. Existing initial default saved trade evidence behavior and instrument separation remain. The code does not establish a live session or fix every potential cause of a blank production tab.

## Verification
- Baseline J174: 11 new focused regressions fail; 3/3 actual isolated PG→ASGI source faults return HTTP 500. Candidate 3/3 return HTTP 200 with explicit failed-source receipt, the correct unknown counts, and valid neighboring records retained.
- 13 new source-isolation test cases incl timeout, shared budget, malformed result, complete outage, and observed zero. Existing J174 actual PostgreSQL tests still pass; 5 actual PG tests total.
- 17 mounted Journal tests pass (baseline 14 pass, 3 new actual-PG-fixture tests fail), unchanged 3 browser GETs and 20s frontend request timeout. This is actual local PG→ASGI response mounted in React test environment, not a physical browser or live website.
- Full backend: 6,139 passed; 16 skipped; 184 deselected; 128 subtests.
- Full frontend: 79 suites, 1,690 tests passed; optimized 54-file build passed. Physical cloud-browser fixture attempted but loopback connection refused and browser policy blocked observation; not verified.
- Actual healthy local PG service replay, 5 alternating trials: 84 observation keys 9→9 acquisitions, median 15.052→13.910ms; 840 keys 10→10, median 216.908→162.396ms, valid response exact except new source metadata. Shared-resource timing noisy, so do not claim material speedup. Defect improvement is availability (500→200 partial), not scan-to-order latency.
- Real scan-to-fill timing, account and production deployment remain unverified. Local PG stopped after tests. No production or execution-policy change.

## Exact review artifacts
Source manifest: 1,067 paths, SHA-256 4017df761130502ea438b8aeab7313ac6d6f2c101ebb1ee2a86e9636148b4f21.
Patch SHA-256 dc6e4bb57cd902669c99367b9f83a834155b27b5d232e42b3a46e1950c6aa1d5, 41,230 bytes, eight paths. Review candidate only.

## Release gates still pending
Reconcile prior immutable review series against the intended production revision, server-enforced read-only audit access on trusted transport, exact served build, actual read-only production records and actual webpage population and timing. No credential transmission through insecure HTTP or deployment implied.
