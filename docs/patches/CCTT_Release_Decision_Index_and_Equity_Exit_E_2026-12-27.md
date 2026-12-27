# Case Capital Trading Terminal — release decision index and equity exit candidate E (2026-12-27)

**Offline review only; no order, deployment, production restart or configuration authorization.** Main is `e1912bf355d35ea90cb60c1aa492509fa64229f4` (P&L V4 already present). Reported checkpoint `2f1d7981c367a119184c48b1330cdd2105232189` is not a verified current VPS process SHA. The [canonical 73-artifact ledger](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/dc0fb3ad3cc191cb4cd0d921703bfcb5ed38e6f4/docs/patches/CCTT_Exact_e1912bf_Combined_Review_2026-12-24_v2.md) remains immutable. Patch source `95cda85ad4f0625e1f3326af612a370282a86ecd`.

## Decision index

Use exact main → A → B1 → C → B2 → D → B3 for the staged frontend/reporting/options track. Every row is cumulative and independently rebuilt; each production frontend build compiled. B3 covers 42 unique artifacts, 127 changed paths, 144 fixture mounts over 24 workspaces, 90 tabs, 2,286 GETs to 115 paths, zero unexpected mutations/crashes/missing renders. This is not a signed-in live browser test. Native desktop compilation is outstanding.

| Stage | Canonical artifacts | Tests backend / frontend | Review ledger | Scope |
|---|---|---:|---|---|
| A | 13,26,27,29 | 1785 / 267 | [Exact A](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/54b6dbca4ee9da4529961a8456cd67ff370af786/docs/patches/CCTT_Release_Candidate_A_Portfolio_Reporting_2026-12-27.md) | Portfolio/account/protection reporting |
| B1 | 36–47 | 1878 / 511 | [Exact B1](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/60c0d9fb0759907f717c4ffc771381b464e0bfc2/docs/patches/CCTT_Release_Candidate_B1_Frontend_Connectivity_2026-12-27.md) | Frontend connectivity and source receipts |
| C | 48,50–52 | 1950 / 518 | [Exact C](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/19c641b11c9a026dfff5f393af0f7dc82db35eba/docs/patches/CCTT_Release_Candidate_C_Options_Reconciliation_2026-12-27.md) | Options reconciliation and idempotency |
| B2 | 49,53–61 | 2063 / 576 | [Exact B2](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/bf8a7603ccd472b670bcbfc525ef39d599ec8413/docs/patches/CCTT_Release_Candidate_B2_Passive_Frontend_QC_2026-12-27.md) | Passive displays, QC and scheduler receipts |
| D | 62 | 2070 / 577 | [Exact D](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/28061c037aaeebd8b8d1fad1acd1ac89d2f5edb9/docs/patches/CCTT_Release_Candidate_D_Configuration_Lifecycle_2026-12-27.md) | Configuration lifecycle |
| B3 | 63–73 | 2149 / 601 | [Exact B3](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/d6d5f3540399721ffe373c471639003f000939ef/docs/patches/CCTT_Release_Candidate_B3_Retained_Frontend_2026-12-27.md) | Retained frontend and diagnostic receipts |
| E (parallel from A) | 5,8,9,10,11,12,15,16,25 | 1951 / A unchanged | This ledger | Equity exit evidence/recovery; two pure offline helpers |

**Coverage:** 42/73 in the B3 chain; E independently validates another nine, 51/73 distinct artifacts across two branches of the review plan. This is NOT a 51-artifact integrated candidate. Directly applying E after B3 failed context check in `postgres_store.py:665` (shared transaction-lock changes). Do not force that patch or overwrite the options lock. Next integration review should preserve both equity and options conditional writes and verify replay in both directions.

Remaining 22 outside these candidates:
- #28 opt-in approved-entry-band enforcement (default false), #30–35 active PM label/halt/numeric/funding/risk repairs. Prioritize independently, retain high discovery volume; never enable flags as part of review.
- #4/#17/#19 actual source evidence correctness; assess discovery impact separately.
- #1/#2/#6/#7/#14/#18/#20–24 shadow/optional or non-authoritative evidence; #3 offline direction evaluator. Do not promote as live buy rules. #1 is also the source context for #28.
- #11/#12 included in E only as pure review/test helpers, not active order or ledger writers.

## E: verified portfolio-wide equity exit candidate

Starting from verified A (not B3), original patches #5,8,9,10 applied without #1–4/#6–7; #15 requires test file created by #11. #12 imports #11 and is included as offline replay reference. #15/#16/#25 applied cleanly; all nine SHA-256/Git blobs match immutable remote source; 24 touched paths exact independent zero-fuzz replay. All 13 existing main path identities match GitHub and 11 new paths were absent. All 17 previously staged A result blobs were reverified. Confirm A's `public_execution.py` blob from A ledger before application. 

Baseline A reproduced all three targeted faults with mocked receipts: absent actual fill average creates a $90 limit-based exit price; partial fill of 0.4 leaves stale remaining quantity 1 rather than 0.6; overfill of 2 against holding 1 closes ledger. E: **421 focused passed, 1 deselected; 1,951 backend passed /14 skipped/154 deselected/126 subtests; all three original regressions pass.** No frontend source changes relative to A; A's 267 frontend tests/build are previously verified, not rerun for E. 15/15 anonymized Dec23 final sell receipts replayed without double counting, 2/2 hypothetical partial permutations, 4/4 native protective receipts not transaction-ready without independent account binding and post-receipt snapshot. Receipt replay is not proof of the actual live sequence. No actual broker orders or live reads.

E preserves exact order/side/symbol/quantity receipt ownership, compare-and-swap remaining quantity/order/progress, bounded definite-rejection recovery, stop floor monotonicity, and actual gross principal versus fees and actual broker execution time versus observation. No fabricated price, no history assumed from a missing receipt, no rearm from stale portfolio poll. #25 replaces past submitted-stop percentage masquerading as coverage with recent ledger-only or unknown; not proof of actual account protection. Fractional positions are separate from native-stop eligible whole shares; monitor evidence must not be mislabeled as broker native protection; no new blanket global entry lock. #5/#8/#15 alter safety-sensitive runtime behavior; #9/#10/#16 accounting and learning; #25 reporting; #11/#12 pure offline. No new strategy, stop thresholds, or live authority. Compared E against full 73 tree: 21/24 touched paths identical, remaining three differences correspond to excluded chart/Options store changes and entry/halt/funding/label changes in public execution + associated tests; no unexplained difference found.

### Ordered E patch ledger

Apply exact A first. Local-only, isolated. Verify file SHA256 and git blob before each apply; no force/fuzz. Apply in the following order (canonical ledger order); #12 affects offline planner only.
| # | File | SHA-256 | Git blob |
|---:|---|---|---|
| 5 | `CCTT_Grade_A_exit_reconciliation_main_2f1d798_v4.patch` | `d8aecaceb55935b3bcebad03046482f63bd3e1a632f02bf807a80c3606563012` | `f83dedeec4496537606bd5b977547dad8c02ccd6` |
| 8 | `CCTT_Ratchet_Closed_Lot_Evidence_exact_2f1d798_review.patch` | `74582f86a66a239983641a7a1568b41438dcb14af1993b5c9a09c28a40609d5e` | `de78495167415ccd23e09cf772756edde98c0281` |
| 9 | `CCTT_Public_Outcome_Evidence_exact_2f1d798_review.patch` | `33ed7c41857c64b11638ec2e2436ee7a434791a1cde380a8350e1ac8d3c65037` | `916a677ec6e0353191e3d01b07dcb8da30aefd3b` |
| 10 | `CCTT_Public_Posted_Exit_Price_exact_2f1d798_review.patch` | `df2a64107c72ddb3a53ae4673c1b9c083e430a617ee4d82e27070f6642530a75` | `d0d2d1bf95fd66adafeca119cc1e6da0e7797aef` |
| 11 | `CCTT_Public_Direct_Exit_Receipt_exact_2f1d798_offline_review.patch` | `3bdc280c162da93c4cd3cc504587a4e07c967332fd53453af71e86c5702eaae0` | `9209c09588f931781a5adbd0f9db3b1f3941f88a` |
| 12 | `CCTT_Public_Protective_Reconciliation_Plan_exact_2f1d798_offline_review.patch` | `75d44927f9705b207d5b261b768845c3b0f6cbf8199f9ba8160596ae64a25e8a` | `253c1fda268f7cc93f751613311cc5a2ab150934` |
| 15 | `CCTT_Integrated_Exit_Receipt_Review_after_exact_e1912bf.patch` | `2e5f1b3ae824150af9335aa11cb60f4127384a5059fa79d35d1025682c7c1ee4` | `08ab0bbe61a07eac3cc778d4f05c1416372e9712` |
| 16 | `CCTT_Exit_Timestamp_Provenance_after_exact_e1912bf.patch` | `49762becf9506e77762d6d920a0543750c6af64f970dafbdd0725491e51e2b73` | `8afff53697afa0b62b45478fb1905c86a3ce8c52` |
| 25 | `CCTT_Public_Protection_Analytics_after_exact_e1912bf.patch` | `c32c0b0a17cb9b604d5a33912359e1ec71aab5c5d1fef36750e6df77ecc49e47` | `eacf6ffce70bbb5bd6cbc5539d9a2ffffc8aea4e` |

### Changed paths (Git blob identity)

`-` means absent. Exact main and A complete first; E result. 
| Path | Main | A | E |
|---|---|---|---|
| `backend/services/execution_safety.py` | `67d34f6567d3e043ee3c296f1e79a6dac01dbde0` | `67d34f6567d3e043ee3c296f1e79a6dac01dbde0` | `59dc17fd622fe7f94a139b8a3c0fe4965e8533ac` |
| `backend/services/pm_ratchet.py` | `64315df50cfbac1a49022f40e402a0f24c89c1e6` | `64315df50cfbac1a49022f40e402a0f24c89c1e6` | `b0450ff85dbd51efa44b65712c5a2e57a1723be4` |
| `backend/services/postgres_store.py` | `d03c4cb5e96ff81bb2c66fa750b4e68c687bec74` | `d03c4cb5e96ff81bb2c66fa750b4e68c687bec74` | `8e9fca61468489461e1b6ca5ff2a654cc1c76947` |
| `backend/services/public_accounting.py` | `8b18b1247bf9822f4c1835310218b267df42b0c1` | `8b18b1247bf9822f4c1835310218b267df42b0c1` | `3562c3ae5aae685d474a1e39bdeefe16a79caeec` |
| `backend/services/public_api.py` | `34ae0315825fbf47872ebc4ba23193e3377157bc` | `34ae0315825fbf47872ebc4ba23193e3377157bc` | `53d3d3d0f08a8fb091a67c81aefde1389400deb2` |
| `backend/services/public_execution.py` | `f5c478ed6e8d50eecf57b97b83e723ab844da6bb` | `01df99812f4dbd3f7abd0f2f748739db570d3e91` | `75c21968f60a2c9bcd6ab44e3be7f70a685f22d4` |
| `backend/services/public_exit_receipt_review.py` | `-` | `-` | `32cdf1564261013a9c912b929b41293bb6efa2f1` |
| `backend/services/public_protective_reconciliation_review.py` | `-` | `-` | `c4c72240b6e51b076a7c14271920bed785d57b00` |
| `backend/tests/test_pm_ratchet_public.py` | `43e296332dccdd3f97e1e31c73fc7c836e92f85f` | `43e296332dccdd3f97e1e31c73fc7c836e92f85f` | `b9fef4066b18b30e1e4078ba9d7ca9bada3e1441` |
| `backend/tests/test_postgres_exit_intent_cas.py` | `-` | `-` | `3426c5f0634d0fdbbfda392f0a9d5866b8e49122` |
| `backend/tests/test_protection_analytics_semantics.py` | `-` | `-` | `0f5fd8d391609b68621872c3cf2dc2435ae24d45` |
| `backend/tests/test_public_accounting.py` | `f5014483902decf9395340e5c6be2c99f94aeac2` | `f5014483902decf9395340e5c6be2c99f94aeac2` | `02fe55e57c2cee90b36922fbb87727d7f01191b8` |
| `backend/tests/test_public_direct_receipt_reproduction.py` | `-` | `-` | `83ed275075c2e085336b0bd7627d5c43ed8fb156` |
| `backend/tests/test_public_execution_helpers.py` | `3d502951ec1098cab0690dd4c1c15e431bc5f92b` | `3d502951ec1098cab0690dd4c1c15e431bc5f92b` | `622d1132df6dea1eb02647c69df3e33d6d8ac950` |
| `backend/tests/test_public_exit_fill_progress.py` | `aa653516485a20d58fae744184f645c4999eb06b` | `aa653516485a20d58fae744184f645c4999eb06b` | `13910e4d63b8ee50151fdf7884d3b3c3ee842f70` |
| `backend/tests/test_public_exit_receipt_review.py` | `-` | `-` | `0ca837c19e14584cd71bc461d1b967cd0e72215f` |
| `backend/tests/test_public_grade_a_exit_reconciliation.py` | `-` | `-` | `3d6f179e3192f56beb183df26c1addc798c50f63` |
| `backend/tests/test_public_outcome_evidence.py` | `-` | `-` | `f6cb5db8a2575bc96cf5c388c4f486e0d4a0a466` |
| `backend/tests/test_public_phase_exits.py` | `ae7803c2d425629d72d792844f7d94951d3dc392` | `ae7803c2d425629d72d792844f7d94951d3dc392` | `97b903883df74167a974f94d56fe7e06140cf767` |
| `backend/tests/test_public_posted_exit_price.py` | `-` | `-` | `0dae54c5964e7a90afd8e30260e02473ea8e9406` |
| `backend/tests/test_public_protective_reconciliation_review.py` | `-` | `-` | `631b1761caff6e0166b83c61344a1a8e04589ec1` |
| `backend/tests/test_public_ratchet_closed_lot.py` | `-` | `-` | `0b33913706bb29493d5b8144e82db4bea700a4b9` |
| `backend/tests/test_public_ratchet_recovery.py` | `dad2dfa9b4d2e6466423fa89e7208afdbae79866` | `dad2dfa9b4d2e6466423fa89e7208afdbae79866` | `095aade042187b75e0d0368aba6b144910e22021` |
| `backend/tests/test_rebound_lifecycle_dry.py` | `21b3b17f04d9ee4d9768b81b79453d169a76874b` | `21b3b17f04d9ee4d9768b81b79453d169a76874b` | `aaba2b1b951fabf64f0e685c5570c90d40f03e45` |

### Local replay and test

With an authorized checkout containing the immutable commits, reconstruct A using linked instructions; apply the nine patches in above order in a disposable directory with `git apply --check` then `git apply`. Confirm all E blobs, run backend suite with execution disabled and the documented controlled-session fixture. Test the three targeted regressions and full changed test paths. Use only mocked broker adapters, no populated live environment or live credentials. The retained historical receipt replay does not certify account identity, current working order quantity, or temporal snapshots.

### Release gate / rollback

Review in this order: reporting A, independent E safety-sensitive package, then staged B1→C→B2→D→B3 or joint integration after explicit conflict resolution. Re-establish actual running SHA, reviewed database schema/transaction behavior (real contention not tested), broker/account continuity, exact original/replacement open order identity, full remaining quantity, native-vs-monitored coverage and all unresolved exits. Check actual Public-supported sessions and share eligibility; no assumption stop-limits work for fractional shares. Verify signed-in page loads only using strictly read-only allowlist; unknown/mutating GETs blocked. A successful test or green UI is not production protection. Keep before-release source/config/schema snapshots and rollback plan; do not rollback independently of persisted state/receipt reconciliation. No main merge or VPS action performed.

Historical evidence: 137 closed FIFO episodes, 65W/72L, −$18.35 including fees; >1% over PM mark 1W/10L, −$5.68. Dec23 15 closed lots, 8W/7L, −$0.62; average loss ~46% larger. These are descriptive signals, not proof the fixed faults caused the losses or that this repair improves returns. No live account evidence or new trade is asserted.
