# CCTT J+34 — Deterministic receipt clock fixtures (2026-12-28)

Review-only test patch, after exact J+33. Base main e1912bf355d35ea90cb60c1aa492509fa64229f4; predecessor J+33 packet 80608b75876b7f6c90df2010051aa5e3687e7994. Apply only after verifying predecessor ledger. Patch docs/patches/CCTT_Test_Receipt_Clock_Fixtures_after_Scanner_Weight.patch, commit df8cd7ec3ac510041d90f24a04d5cfea327fc4e7, SHA-256 b6f79e9b7d465312ea2658e95c29d1e6a24ee164d7a7ef8bb9fb98d453e78fa7; blob 29ab2cf00e0c42157274e4ea9d9762caf194b980.

## Reproduction and repair
Native Codex full Windows review (Dec 28) reported two intermittent failures; both passed isolated. On exact J+33 in an offline Linux fixture run, a 130-second delay between pytest collection and execution reproduced precisely those two failures: quote replacement constructed at collection is stale by the request, and saved receipt generated at collection reports SAVED_STALE instead of SAVED_MATCH. Original 24 pass / 2 fail; candidate with same 130-second delay 27 pass / 0 fail. Generate provider receipt inside mock request; use per-test receipt timestamp and expiration; retain stale/wide/missing rejection checks, add explicit old saved-build stale/no authority assertion. No production code, clocks, thresholds, order/strategy/approval behavior, credentials, settings or provider changes. Delayed reproduction uses real elapsed time, not a modified production clock. Full offline suite 3661 passed, 14 skipped, 154 deselected, 126 subtests. Prior frontend 617 passed/35 suites and build unchanged. Independent zero-fuzz replay matches 237 ledger paths. Windows full suite requires rerun by Codex; this is not live clearance. VPS disk and actual exit coverage/replacement reconciliation remain separate blockers.

## Exact paths
```
ab3f5f7b90c1637f6e427ff2731c8ab0dffb5a80 99ebbc3bab47863821751abe1f6f2e1ab38ec38d backend/tests/test_public_quote_refresh.py
d62a61ed476a91d0de3f2999a1a071c9598c16e1 4a2ae4dc3698d4112b4eecaba52478474016f24e backend/tests/test_tail_display_receipts.py
```
No production release or deployment.