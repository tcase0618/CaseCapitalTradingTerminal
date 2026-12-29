# CCTT J+70 — Stage 3 Accountant diagnostic-read batching (2026-12-29)

Review-only patch after the exact J+69 stack. This is not a live runtime or VPS release. It changes no order decisions, scoring, market-data providers, broker calls, execution rules or settings.

## Defect, correction, safeguards

The scan enrichment path selects up to 36 unique PM-routable candidates by existing priority (configurable to 100). Each ticker previously performed its own local research-snapshot lookup before checking the current remote integration and packet. The stored snapshot could only appear as rejected-evidence diagnostics, never count as live validated evidence.

Use a scan-local, bounded diagnostic read for up to 24 selected symbols at a time, requesting at most chunk size + 1 to detect duplicates/overflow. Validate the entire returned chunk: exact string ticker, in-scope, no duplicate or unexpected ID, valid list/row shape, no oversize. A complete response establishes cache presence or absence at that read time; an empty mapping is not success or research clearance. Any suspect response or adapter/read exception falls back to original single-symbol retrieval. Standalone research keeps its existing lookup; no global cache. Diagnostic timing is now the batch read rather than the later per-symbol read, deliberately not a substitute for current upstream evidence. No persistent cache success reuse.

Every accepted ticker still requires both current producer HTTP calls in sequence (readiness first, packet second), existing version/ticker/time/quality/authority validation and successful compact snapshot persistence. Failures strip any prior candidate evidence. No shared HTTP client, auth headers, cookies or proxy changes. Four concurrent ticker workers and shared 15s total scan deadline retained; batch read is included in that deadline. Cancellation propagates and does not attach partial/cached evidence. The provider's authorization, readiness and freshness remain per ticker. All existing PM action/score fields, selection order and route rules preserved.

## Before/after — same offline workload

Five paired timed runs of actual enrich_scan_candidates, using controlled mock database (20ms read, 5ms write), mock Accountant transport (5ms request), 36 unique ticker inputs, two readiness rejections, four worker limit. The results, per-ticker compact output (excluding clock-only fields), HTTP count, write count and concurrency matched. No broker or live network/database. Values in milliseconds:

| Fixture | Before samples | After samples | Median before → after | Database reads | HTTP calls | Snapshot writes |
|---|---|---|---|---|---|---|
| Existing diagnostic rows | 347.768,341.987,336.188,341.377,343.805 | 199.030,193.954,192.137,188.698,196.126 | 341.987 → 193.954 (-43.3%) | 36 → 2 | 70 → 70 | 34 → 34 |
| Empty diagnostic store | 342.648,343.843,334.681,334.725,338.614 | 195.620,254.199,191.913,194.506,202.645 | 338.614 → 195.620 (-42.2%) | 36 → 2 | 70 → 70 | 34 → 34 |

34 validated research packets and 2 rejected in both. No changed strategy output, no purchase or submission simulated in this stage-only fixture. An initial prototype that reread all confirmed cache misses was rejected: cold median 348.324 → 385.969 ms, 36 → 38 reads. Final version treats verified cache absence as diagnostic absence, not missing risk clearance, and tests both warm and cold stores. Corrupt/foreign/duplicate/over-limit/failed reads fall back, with cost of at most the bounded attempted batch reads; no claimed performance gain in those fault cases.

Whole scan cycle, PM-to-submit and broker fill elapsed time are UNMEASURED by this stage-only benchmark. Last verified historical live saved receipt was 10:31 ET (configured 10:30 slot; 28 hits/42 unique/24 saved snapshots), not a complete scan-to-fill timing receipt. No post-deployment timing; actual PostgreSQL latency and external Accountant transport/availability remain unverified. PostgreSQL generic adapter already supports bounded exact string $in matching; production query cost and representative real PostgreSQL contract remain a release check. Do not extrapolate this stage's measured speed to the whole system.

## Regression and replay
11 new tests failed against J69 baseline as expected; 112 focused tests pass on independent replay (11 new). Tests include warm, cold, verified absence, duplicate, foreign, malformed, excess, failed batch, standalone veto and deadline cancellation. No approval from cached data. Full controlled backend suite: 4264 passed, 15 skipped, 154 deselected, 126 subtests passed. Frontend source byte-identical to prior validated 755 FE tests; no new FE claim.

Patch SHA256 08db11824a163f0e554f41024549c7bcb1d1a4064b8c11c0e452961529ddb08d. Independent dry apply and replay from verified J69 (287 paths; 792 filtered source). Candidate/replay source matches exactly, changed only backend/services/accountant_research.py, backend/tests/test_accountant_research.py and backend/tests/test_accountant_diagnostic_batch.py. J70 290 ordered path ledger SHA256 1ae200e1722bad187240875c75cecd633d1fcf525ce42d09632800f7e7f9ee18; 793 filtered-file ledger SHA256 21b3ffdaa2c583ff2e1b08f8f8d33c16420fd9e5dfcd52ee99ce649b4a24a61e. Main remains e1912bf355d35ea90cb60c1aa492509fa64229f4. Apply in order after J69, never double-apply. No live changes authorized or performed.
