# CCTT Early Finding saved scanner timing — J+49, 2026-12-29

Review only after J+48. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No deployment, broker order, control change or production request. This exposes saved observations and is not a performance benchmark.

## Reproduction and repair
J+48 records a scoped pre-insert latency receipt. Early Finding previously projected only saved scan IDs and results, so the operator could not see it. In synthetic tests the latest valid timing and all invalid/legacy cases lacked the timing field: baseline 24 backend failures/15 passes; 12 UI failures/10 passes.

- The existing single bounded read adds only the saved core_stage_timing_receipt field to its projection, with no additional endpoint, fetch, write or upstream call.
- Validate latest scan timestamp binding, zoned observation chronology, PRE_SNAPSHOT_INSERT scope, finite nonnegative numeric durations (not bool or numeric text), recognized stage labels, elapsed >= each component and explicit overlapping discovery aggregate. Missing, invalid, conflicting or prior-only receipts cannot become the latest timing. Equal valid duplicates are allowed; a different or missing duplicate results in unknown. No older timing is substituted for the current scan. Historic results remain readable.
- Early Finding's existing Scan Evidence card now has a compact details section showing measured elapsed seconds, separate stage durations, as-of time, and stale/retained status. Explicitly pre-insert only, aggregate not additive, not full-cycle completion, broker latency or provider success. Genuine zero is preserved; unattempted stages absent. Missing or tampered optional timing is unknown without invalidating the useful ticker list. No new buttons or requests required to see timings.
- No strategy, score, order, risk or persistence changes; only passive projection, presentation and tests.

## Ordered patch
Apply after J+48. Patch CCTT_Early_Finding_Timing_Display_after_Scanner_Timing.patch
SHA256 8cf33d7cc1b37f72c25fbc511b06d1f4c609d19d2af83eceecab62bc062c05e8
Blob 077fa32c6229c538b5b9d7f62b8b8b7d68fb99ed
Immutable T-Dot commit c82213147e665a1b8d06c686f8062979302a30b3

Before/after exact git blob ledger:
```
f0b435f8661e85ce592661c40a52372837b187de 59f6f809d4a0fed7b8b381272b2c84952c95c875 backend/services/early_finding.py
c090546bf388b30dc3b7f9684020a123203e1215 a926d58bbc105afdb6d6e3994ce6f3253d971276 backend/tests/test_early_finding.py
22ccf644feff47a5717f1080cbb00940c3481446 fdd62b932588dc8e4e794afc3b918377fc386ecd frontend/src/components/EarlyFindingPage.jsx
677244384b95b208182577da5d266575bf162fc5 536ed3727524c68cd8af6223cb3a737c2487aee0 frontend/src/components/EarlyFindingPage.test.js
```

## Verification
Focused candidate and independently rebuilt zero-fuzz replay 61 backend / 27 frontend. All 258 cumulative changed-path blobs matched in candidate and replay. Full controlled backend 3,958 passed, 14 skipped, 154 deselected, 126 subtests. Full frontend 716 passed across 40 suites, optimized build compiled, static delivery checks passed (34 hashed files). All 144 fixture scenarios across 24 workspaces, 90 tab interactions, 2,286 GETs / 115 paths, zero render exceptions, missing routes or unplanned mutations. Same request totals as J+45. No live speed or installed release claim.

Local early-finding-timing-review-dir.txt, replay-dir.txt, patch, result-blobs.txt, baseline/focused/replay/full BE and UI logs and exits, build/static logs/exits and connectivity.json. Native test rerun, verified runtime, disk headroom and broker protection reconciliation remain pending.
