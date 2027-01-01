# CCTT J163 — Calendar fault isolation (REVIEW ONLY)

## Why
The full-cycle coordinator passes attached Pharma results into strategy_screeners.run_all. A malformed calendar array, dictionary or scalar could escape the initial exception handler and abort the entire qualification pass during row conversion. The independent Options calendar consumer could also add partial candidates before encountering malformed data; explicitly failed envelopes could be interpreted as usable rows or malformed empty. The projected event set cannot establish uniqueness if its envelope is malformed.

## Change
Validate calendar envelopes before candidate construction, snapshot caching or enrichment. Explicit ok:false is FAILED; malformed containers, rows or status are MALFORMED with unknown count. Quarantine this source only; retain the independent Options calendar lane, Core Pharma overlap and other lanes. Valid source snapshots keep exact existing behavior, and a failed shared read leaves the second consumer's original retry opportunity. No additional provider reads, order submissions, scheduler or PM policy changes. No latency improvement claimed; this is resilience, not a live performance measurement.

## Evidence
- Exact parent J162: 1047 files, canonical SHA256 9f770e3897dcd404d7278f806aac407b690a30a4a1c5549f5062e72a7a9460a2.
- Candidate J163: 1048 files, canonical SHA256 8d7b9b1fd5a89c51a1f5bfdbf7a930e53d82db706552f1bac4e7c4c01cc99e94. Two changed paths; independent patch replay matches exact source.
- Augmented baseline 9 failed / 1 passed; patched 70 focused pass. Full offline backend 5982 passed, 16 skipped, 157 deselected, 128 subtests, 145.17s. All 383 frontend source paths byte-identical to J162, inheriting its 1681 tests and optimized build; not rerun.
- Patch SHA256 e9e4d04cb475ff0534d526159f745cef0917b01393b40931ca54e0e0b3be9d6a; immutable commit 4f04508fc8f6d0f0c7357906d401abb7c9df7123; blob 8526b7232572b54762107b565804b18a59e536ff; readback exact.
- Regression evidence archive CCTT_J163_Regression_Evidence_2027-01-01.zip, SHA256 31b746f376436d47e0efac17954a5d34dce8aa70dcfee47d6a3680b7d8f81cfa. 
- No real PostgreSQL, physical browser, production verification or deployment. Main remains e1912bf355d35ea90cb60c1aa492509fa64229f4. Apply only after reconciling the verified J162 sequence. This branch contains review artifacts, not a live release.
