# CCTT J176: retained Options Desk / Options Journal queue isolation

**Review only, not a production release.** Apply only to the exact J175 review source (1,067 paths, SHA-256 4017df761130502ea438b8aeab7313ac6d6f2c101ebb1ee2a86e9636148b4f21), after reconciliation of the immutable review chain based on main e1912bf355d35ea90cb60c1aa492509fa64229f4. T-Dot review documents are not runnable deployed code.

## Defect and repair
A single string/list/object mixed into numeric retained PM scores broke PostgreSQL's generic Python sort, hiding the **entire** queue in both GET /options_desk/candidates and GET /portfolio_manager/options/latest. Separately, a failed latest scan read erased otherwise valid saved rows. J176 replaces the read-only display path with two independent bounded passive PostgreSQL reads: ordered raw rows capped at 101 (no silent scalar dropping), and a separate latest scan reference. Neither initializes schema. The 100-row and nonduplicate identity guards remain; a malformed document, duplicate identity, or overflow invalidates the snapshot. Finite strict numeric scores sort stably descending; unknown/malformed values are null and placed last, with explicit incomplete-rank counts. A malformed route remains visible with route-derived counts unknown. A failed, invalid, missing, future, or inconsistent scan reference cannot assert current scan coverage. Historical identity/score/readiness are not reconstructed from a new scan. All current execution-ready/blocked/execution-grade counts remain unknown and each row is display-only. The internal candidate builder, POST refresh, execution paths, score thresholds, trading policy and broker access are unchanged.

## Verified behavior and bounded timing
8 isolated PostgreSQL→actual ASGI cases through both routes: mixed score, real SQL error on latest scan, valid control, scalar, 101-row overflow, duplicate, future clock, malformed route. 90 mounted Options Desk/Journal tests including four new tests mounting two actual PG/ASGI output packets through React; baseline lacks the explicit evidence warnings (four new mounted tests fail). Existing three Journal GETs remain three; Options Desk cadence unchanged, no additional provider/API/POST. Physical browser and live VPS population unverified.

9 alternating actual local PostgreSQL service samples per case (small fixture, milliseconds, not scan-to-fill):
| Rows | Reads (baseline → candidate) | Median ms | Max ms | Result |
|---|---:|---:|---:|---|
| 84 valid, tied scores | 4 → 2 | 1.896 → 1.200 | 13.469 → 3.069 | Exact payload excluding new receipt fields |
| 100 valid, tied scores | 5 → 2 | 3.133 → 1.866 | 5.651 → 4.586 | Exact payload excluding new receipt fields |
| 840 overflow | 28 → 2 | 18.034 → 1.452 | 23.173 → 3.142 | Same zero returned rows, unverified; not zero candidates |
| 8 mixed scores | 1 → 2 | 0.365 → 0.501 | 1.425 → 1.460 | 0 → 8 saved rows, 5 unknown scores |
| 3 rows / scan SQL error | 2 → 2 | 0.586 → 0.509 | 1.515 → 0.970 | 0 → 3 saved rows, reference unverified |

The performance benefit is the bounded SQL window (no full collection sort or paging). Synthetic fixtures are not estimates of actual browser load or provider scan timing. Actual baseline/candidate PG and frontend outputs retained; no live traffic used.

Full offline regression: 6,139 backend passed, 16 skipped, 192 deselected, 128 subtests passed; 79 frontend suites, 1,694 tests passed; optimized 54-file production build passed. Eight actual local PG integration cases passed separately.

## Exact review artifacts
Source manifest: 1,070 paths, SHA-256 56b1282dfcf25d2856a60de8e2eea6106669f961b729f3a2d182aa7d62a65d49.
Patch: 24,704 bytes SHA-256 2fa4c032d9fb98a90f652c6e27ce4a720861e305e1c968379e5751ef29ab42de; ten changed source paths including tests/fixtures; independent replay verified every source hash.

## Remaining release gates
Current live VPS database recovery and secure server-enforced audit session are separate from J176. Reconcile exact prior chain, verify production revision, trusted transport, actual saved data receipt and physical webpage timing. Do not change live execution, deploy, or transmit credentials through insecure HTTP.
