# CCTT J164 — Lottery source fault isolation (REVIEW ONLY)

## Defect and repair
Attached or retained Lottery envelopes with malformed containers/rows could abort qualification, fall through to a different retained scope, or consume candidates even after an explicit failed result. The full-cycle raw-count stage could raise on a scalar, and the Telegram digest could count failed rows or label unavailable coverage as zero. Validate envelope shape before local qualification/retained annotation; FAILED, MALFORMED and missing/UNVERIFIED are separate. A bad source provides no candidate rows, no replacement-generation read and no fabricated counts. Preserve the raw packet for forensic reporting; the cycle and digest exclude its rows and explicitly identify partial totals. Valid list/legacy clocks, attached generation, other specialist lanes, source read counts and all existing strategy and PM rules remain unchanged. No live requests, changes to order controls or latency claim.

## Validation
- Exact J163 parent 1048 files SHA256 8d7b9b1fd5a89c51a1f5bfdbf7a930e53d82db706552f1bac4e7c4c01cc99e94.
- Exact J164 candidate 1049 files SHA256 5d750a5069e49ee45cc0e92e89edea86c5f3701b37041d5cb0c915edcbe394d8. Five changed paths. Independent replay matches complete candidate manifest.
- Actual mocked run_all, full cycle and consolidated digest fault regressions: baseline 18 failed/1 passed; candidate 80 focused tests; full offline backend 6001 passed, 16 skipped, 157 deselected, 128 subtests, 137.87s. All 383 frontend paths identical to J162 verified 1681-test build; not rerun.
- Immutable patch commit 82712be1a096205ab766b5c92ae53a05f78635bf blob 3190ef1f26825f6e5be3814fd44cc9328ee4c7c1 SHA256 0259fb266bcef9a2e05486465174c434e4401f53038f99e61f0c7ddd6b7efde2, exact readback.
- Regression evidence archive CCTT_J164_Regression_Evidence_2027-01-01.zip SHA256 53934c12ce26e5524289e58b6aa077e1db94853b49f6a10db599bba425cf1d09.
- No live deployment, production telemetry, real PostgreSQL or physical browser verification. Main unchanged e1912bf355d35ea90cb60c1aa492509fa64229f4; apply only after verified J163 predecessor, not directly on main. Existing standalone Lottery list API is unchanged by the qualification-only retained fault guard.
