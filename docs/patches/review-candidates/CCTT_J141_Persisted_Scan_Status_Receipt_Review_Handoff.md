# J141 — persisted Core scan status receipt (REVIEW ONLY)

Actual offline backend suite passed. Frontend source byte-identical to J140, whose all 1,623 tests and optimized build were verified. No new frontend or browser timing claim. No main merge, VPS deployment, broker action, database recovery, or new execution authority. J140 review chain remains provisional; apply this only after exact J140.

## Defect
Status combined bot-state mirror clock and independently selected latest scan counters. Legacy missing/empty counts could display zero and a stale mirror could be attributed to a later saved row. Preserve legacy fields for compatibility, add explicit `scan_status_receipt` from the same one-row compact Postgres read. Record validated aware start/candidate-ready clocks, duration only when consistent with those clocks, typed returned counts, mirror MATCH/MISMATCH/UNKNOWN, no retained scan vs unverified clock vs unavailable. Candidate-ready is NOT actual snapshot commit, full pipeline, or order fill time. No provider calls, no additional DB read, no strategy/risk/exit change.

Synthetic same one-row projection: **74 → 289 bytes**, same one SQL read, result bodies never transferred. Correctness improvement; no measured live scan latency reduction. Actual outage recovery remains unverified.

## Portable exact-oracle test
Full fresh 3.12 suite exposed one pre-existing Float32 expected-value failure on exact J140, independently reproduced on 3.13. Reconstructed exact J95 selector and ran same fixture: original J95 and current J140 both produced 0.13000000000000017, estimated delta true. Old test incorrectly used pandas major alone to choose 0.130000023841858. Corrected only test reference using independent original J95 dataframe arithmetic at fixed fixture (ATM delta .5, target .55, strike target 10.3, other penalties zero), exact chosen strike/estimated flag and unchanged 12-decimal tolerance. Production options engine byte-identical J140/J141; no change to scoring or authority.

## Exact evidence
- Patch `CCTT_J141_Persisted_Scan_Status_Receipt_REVIEW_ONLY.patch` immutable `9eb591d402e6ec2e06f3a38a9f5239c92c78655d`, blob `fa5e3b73d64cb4a060c534dcb5770d3cf40973f8`, SHA-256 `2d5d692656f68102dbcb77c1d243d324503a4c98dec379e2b13e6e02807da277`.
- Parent J140 `efc18338468eb098418e356bf3e7e72c0e1e811bab1e8f4ec019320355eccb92`; final exact1019 source `47b160c7d2022fcde375149827557cd511c632a20e99d0eee58cfbb3588048d0`. Four paths only: backend/server.py, services/postgres_store.py, tests/test_scan_status_projection.py, tests/test_options_selection_resident_j96.py. All366 frontend paths unchanged.
- Augmented baseline11 expected failures/12 existing pass; final 63 focused tests +2 subtests passed. Full Python3.13.5 pinned requirements offline **5,866 passed, 16 skipped, 154 deselected, 128 subtests, 0 failures** (all backend/tests and root tests). Full receipt SHA `f1bd0bdc841742d2218913e4c267619da4d1cc01e8d21e12ab2a93b7a900ea1c`; final focused+oracle SHA `727db4a0bac5c3383492ff3dfb3d4d97673686b1182f4e942a3d02d4dae7ef8b`.

Next: J142 Settings display via existing diagnostics GET, assert no added fetch and safe copied receipt; physical browser gate still pending. J129 remains last physically accepted. This work does not restore PostgreSQL or verify current scans, actual completion/fill, or deployed SHA.