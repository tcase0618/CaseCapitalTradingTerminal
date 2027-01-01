# J157 — close-only exit simulation evidence (review only)

**Not a deployment, live fill audit, or verified trading strategy.** This patch extends the exact J156 candidate (1031 files, source digest 01f7a17a5179bd000c9151369d7410d36278dacc1aac064c748e8612d9f4a46f). Apply in review order, not directly to main.

## Reproduced defects and repaired scope
- Actual `portfolio_manager._ratchet_plan(..., no_capped_tp=True)` has a null target and STOP_RATCHET_ONLY. J156 incorrectly invented a ratcheted target from scanner upside at a +100% terminal return. J157 leaves the target absent; the close-only model reports HOLD_TO_BASIS.
- A missing, zero, or negative stop, missing target, missing enabled ratchet parameters, or contradictory uncapped plan must not produce an invented exit. Candidate reports explicit withholding reasons without excluding the original measured stock outcome.
- Actual offline ASGI mixed fixture: 9 decisions, 8 matured, 7 allocated and matured; prior 7 modeled, candidate 2 modeled and 5 withheld. Original mean terminal return unchanged at 17.12%. One normal modeled stop and one normal target retained; one zero-allocation and one pending row correctly excluded. All-withheld model P/L is unknown, not $0; measured stock P/L remains separate.
- Mounted PM UI reconciles summary, receipt, profile buckets and sample row status; inconsistent new receipts withhold claims; prior receipts explicitly unverified. Draft Rule Lab exit count uses the same receipt. No additional requests or mutation routes.
- This is still a terminal-return model. It cannot establish intraperiod high/low, order sequence, stop/target fill, execution costs, or actual realized returns. Legacy valid close-only assumptions retained; no live strategy, PM sizing, thresholds, orders or protection changes.

## Verification
- Exact independent patch apply: 1034 files; source SHA-256 2191c533e4d9c01d60580984622387c38ef22d442d0dc08578d0ab91952546aa.
- 8 new backend tests; 14/14 focused including J156, 5951 full offline backend passed; 16 skipped, 157 deselected, 128 subtests passed. Python 3.13.5 compile passed.
- 1661/1661 frontend assertions, 79 suites, 16 shards; optimized build compiled, 54 assets. Node 24.24.0, Router 7.18.5, lock hash unchanged.
- Patch immutable commit 47811b0d7b35e67e13d9304dbcc021a18d6d1ca1, blob 1d2b68489da3cfdf91051a38eb5928a43e40ba5e, SHA-256 513754f0400d6817a5179c124cfffd402f4625eef5dd3782124661c72303566c.
- ASGI synthetic fixtures 7a5ede0968f799027c8adbfbdceacb1126671b8cf5935fe8b274397e799637b7 and 8fa94a7ecc05a74597efd76331993d08367ba03f8cbf73bbfae2e61aa37a7f5b.
- Evidence archive SHA-256 10d08353c58e26dbe0100a7c4d025723d428482e6d9eed39faa7302edd14c25c. Full backend log 6d9bd147068ce692ff83860b6fe1ad7a449788c1d32bf0b3061596f193249204; frontend receipt archive c4b9463a4831ff3f26bf2561e20116efb2326b43cd0b38a874b2b94a0a343a1f; build log a57d00a76a5017234bcca5c19c22992a9decfb3406461211e82452a4bbe8a5d3.
- No scan latency improvement claimed; correctness repair, unchanged data reads. Real PostgreSQL, physical browser and live runtime gates remain unverified. Do not infer current VPS behavior from this review.
