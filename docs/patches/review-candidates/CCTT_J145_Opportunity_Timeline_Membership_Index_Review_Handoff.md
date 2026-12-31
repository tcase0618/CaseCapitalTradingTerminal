# J145 — Opportunity Timeline request-scoped membership indexing (review only)

Parent J144B handoff 698025733019695c2db5c6512c3455d2987c1420, chain extension 236a3ac1446aa7f8b9f6714db5cf7127059b20f9. Apply after J144B. Exact source 9f77b897fd9e0ebccc6fca157961f249cd730d0cc0d914704312a81ae47a54df (1019 files). Only backend/services/opportunity_timeline.py and backend/tests/test_opportunity_timeline_j116.py changed.

Patch fba0a834541f997e425c4484df8d561ace5784f3; SHA-256 19a5b66df7510b0893d23c0ce12a8012c12f7747a2045cc4d7db405e0335683f; blob 961a67ef9384d8e78fade73c072165a808a16613. Immutable fetch exact and apply check passed.

## Improvement
For a multi-event retained opportunity window, lazily validate each source batch once and retain membership lists for only displayed tickers. Entire source still invalidated by any malformed row (even unrelated); duplicates and encounter order preserved. PM exact binding, manifest, quote scope and order evidence rules unchanged. Zero/single event uses original low-overhead path. No DB query, polling, authority or broker alterations. Chose resident Python rather than another forced Blood port.

## Before/after
Exact service projection over in-memory, no-I/O retained fixture packets. 16 workload/fault combinations, paired shuffled trials, whole output and source read count exact. Median milliseconds:
- 84 rows/one selected event: 7.303 → 7.133 (unchanged algorithm; no speed claim).
- 84 rows/50: 18.352 → 9.497.
- 840 rows/100: 380.234 → 72.304; ticker validation calls 421,680 → 5,040.
- 1,000 rows/100: 462.087 → 131.072.
- 10,000 source rows/100 (stress, not routine workload): 3515.562 → 144.253.
- All malformed/duplicate/missing/skipped/overcap cases had identical response. Same two physical reads for synthetic WATCH-only packets. No claim of actual browser load or live scan-to-fill improvement. J144B real PostgreSQL gate remains open.

## Offline gates
Parent augmented 10 expected missing-index regressions failed, 22 previously passed (including malformed/duplicate controls). Candidate 32/32 focused, Python compile pass. Full pinned Python 3.13.5 5,888 passed, 16 skipped, 154 deselected, 128 subtests, no failures. Frontend 366 files unchanged from J143; 1,627 tests/build inherited. No execution, external/live tests or credentials.
Focused and paired benchmark archive SHA 10d7fa96dd54b4da751d963d7f9fd5a1f542f3bd91c142ed336f952d9801fcd5. Full backend SHA 4f305248d85a141207de1072a4f4b51f3929dc0ba0abebeae30673cf6b4cfa16.

Review-only T-Dot artifact; main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged before publication, no VPS deployment or orders.
