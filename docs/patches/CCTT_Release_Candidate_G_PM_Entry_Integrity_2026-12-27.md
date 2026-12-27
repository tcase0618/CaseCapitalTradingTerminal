# CCTT release candidate G — PM funding authority, halt receipts, entry-plan review (2026-12-27)

**Offline review only. No deployment, main merge, restart, setting changes, broker calls or orders.** Main `e1912bf355d35ea90cb60c1aa492509fa64229f4` already includes daily P&L V4; reported VPS checkpoint `2f1d7981c367a119184c48b1330cdd2105232189` is not verified runtime SHA. Immutable source `95cda85ad4f0625e1f3326af612a370282a86ecd`; [canonical 73 artifact manifest](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/dc0fb3ad3cc191cb4cd0d921703bfcb5ed38e6f4/docs/patches/CCTT_Exact_e1912bf_Combined_Review_2026-12-24_v2.md). Start with [verified candidate F](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/eefa776c581dbb073211966e8e3451baa3cdbd4b/docs/patches/CCTT_Release_Candidate_F_Integrated_2026-12-27.md), not arbitrary chronological review artifacts.

## Specific fixes and boundaries

| Artifact | What this changes | Authority |
|---|---|---|
| #1 | Preserve original PM plan and reprice evidence against final executable quote; optional independent thesis evaluator | Default historical selection unchanged; independent_equity_theses default false, no production caller enables it. Shadow preview does not upgrade, veto, or submit independently. |
| #4 | Malformed Lottery numeric evidence and honest float proxy/dilution/halt receipt status, with updated frontend labels | Actual input and display correctness; strict research evaluator not active. Unknown halt remains unknown, not a new blanket scanner exclusion. |
| #28 | Compare fresh executable entry quote with original approved band, structural target or frozen PM repricing | Opt-in only. PUBLIC_PM_ENTRY_PLAN_ENFORCEMENT defaults false; leave it false. When enabled in mocks, requires fresh PM instead of chasing an invalidated setup. No price/order/exit change from disabled guard. |
| #32 | Nasdaq halt parsing distinguishes quote reopening from actual scheduled trade resumption; unscoped malformed feed fails closed, scoped unknown/active excludes only affected candidate | Actual entry integrity, not general portfolio shutdown. Unrelated valid names still pass test; valid empty feed remains distinct from missing evidence. |
| #34 | Action label is not authority to spend. Missing, non-finite, boolean, zero and negative approved allocations no longer become fixed $6 purchases/rotations | Actual PM book, funding and dispatch gate, including persisted replacement intent. Positive valid funded approvals and unrelated Options logic retained. |

#31 Lottery upstream qualification, #30 label validation, #33 numerical integrity and #35 fallback analyst risk credit remain outside G, not implicitly fixed. #30 direct apply failed due prior shadow/source context and absent case-confidence helper; #31 and #33 depend on those contexts. Do not silently include research modules. #17/#19 independently check-apply clean but were not included in this tested stage. Remaining 17 canonical artifacts: 2,3,6,7,14,17,18,19,20,21,22,23,24,30,31,33,35.

## Reproduced defects and acceptance

On exact F with only test fixtures copied, 29 failed / 9 passed in funding/entry regressions; seven invalid allocations (zero, negative, null, malformed, NaN, infinity, boolean) each resulted in an extra mock submission along with valid control. Zero profile sizing produced a mock $6 buy. Invalid original amount or stale zero current could rank/rotate; persisted invalid replacement invoked a mocked dispatch. Three opt-in entry failures submitted a mock order beyond original band/target/updated PM threshold; one other failure missing preview, not a buy anomaly. Halt baseline 19 failed /2 passed: schedule-only or quote-resumption-only receipts cleared prematurely, unknown scoped admitted, malformed documents could look verified; several failures were absent receipt fields. These counts are tests, not trades or claims of live incidence.

G final: **229 focused backend passed; 2,486 full backend passed /14 skipped/154 deselected/126 subtests; 603 frontend tests (35 suites); optimized web build.** All 144 fixtures across 24 workspaces, 90 tab actions, 2,286 GETs across 115 paths with zero unexpected request mutations, exceptions, missing routes or render failures. 15/15 anonymized actual final sell receipts, 2/2 hypothetical partial sequences, four protective receipts correctly remain not transaction-ready without bound account and post-receipt proof. No real market or broker interaction, no signed-in DOM test or native desktop build; live preflight still blocked.

A narrower interim #1/#28/#34 reconstructed on F (169 focused tests) required external test-only `mock_dispatch` fixture from #32. G includes #4/#32 so that dependency resolves natively; final full suite needs no extra halt fixture. Independent replay in order #1,#4,#28,#32,#34 matches all 23 touched paths exactly; 11 existed at base, 12 absent, remote base and all five patch SHA/blob identities verified. Reverified all 149 prior F result blobs. **56/73 in one integrated offline candidate, 168 unique changed paths**, 163 of 168 match full canonical tree exactly; remaining five intentional omitted changes in lottery, lottery_risk_evidence, pm_entry_reprice, portfolio_manager, public_execution. No experimental gates enabled.

### Ordered exact additions to F

All files in docs/patches at immutable patch source. Local isolated replay only. Confirm SHA256 and Git blob then `git apply --check` and `git apply`; do not force/fuzz. Use this order. The final G tree equals the interim #1,#28,#34 then #4,#32 order; canonical additions preferred. 
| # | Filename | SHA256 | Git blob |
|---:|---|---|---|
| 1 | `CCTT_PM_Entry_Repair_exact_2f1d798_review.patch` | `616152c0313e78ab77b93540ae7a9f578d170544e19ae665a64c4fb20ccbf496` | `29dbb9a769d755515d3161d5b52c2ec8da7206a2` |
| 4 | `CCTT_Lottery_Risk_Evidence_exact_2f1d798_review.patch` | `6cae0ea8f42d19b3b79140f98f2c2eba2348ac1ded11a2aee52bd6cae2f20bd9` | `96fb28b6fcaf8758b96f1e37e88a49b2bfbb6e28` |
| 28 | `CCTT_Public_PM_Entry_Plan_Enforcement_after_exact_e1912bf.patch` | `4b06da4323ea625f0fc33e4c6bbc5970e2a990a172e834f7b8e07b54b41dd9be` | `9fc1edb27b97528fc485c37f5f626cf7f4b9b01f` |
| 32 | `CCTT_Public_Halt_Receipt_Integrity_after_exact_e1912bf.patch` | `0ff45b8606b3926323e6f81d38e3dfbdfaa13d528d62eff461c4f03f56bbede2` | `560e1719eb5f38a46252980412d387c983e29dc2` |
| 34 | `CCTT_PM_Funding_Authority_after_exact_e1912bf.patch` | `623a587d8b8dcdbaf2264eca9828d913c619ff2dddd0ec5747fa97098cea28d9` | `eb69a8b3d89ffcd716021186ddf89553363a0a16` |

### Changed-path identity ledger

`-` indicates absent. All other F paths retain F result.
| Path | Main blob | F blob | G blob |
|---|---|---|---|
| `backend/services/equity_sizing.py` | `4197595b5138adc0ac9c7a97f04e5ec78f0c9f2f` | `4197595b5138adc0ac9c7a97f04e5ec78f0c9f2f` | `024ae7caaffd0a8be1c2e3aaf5e58285b00f87d1` |
| `backend/services/lottery.py` | `a1b8384a92fff6c4237fd89e5c1a076729512a16` | `a1b8384a92fff6c4237fd89e5c1a076729512a16` | `896cceea5268799910dfe9680c135c89e33fab48` |
| `backend/services/lottery_risk_evidence.py` | `-` | `-` | `b6cad6d9b5033103f2f40d20285156f9a17cd346` |
| `backend/services/pm_entry_plan_enforcement.py` | `-` | `-` | `8da181e752720c2c22ef0990bf6d02af71ec9ed4` |
| `backend/services/pm_entry_reprice.py` | `-` | `-` | `139352599d08820bd82fd014de2f729e3f8fab6b` |
| `backend/services/pm_independent_theses.py` | `-` | `-` | `9dd551d79a5fce05cf60c934bc74abc7bc0da75e` |
| `backend/services/pm_portfolio.py` | `61d834e85e892c6ac85c37e1a73da2694566ffa7` | `61d834e85e892c6ac85c37e1a73da2694566ffa7` | `92f1b39dc435c69cef7c53608ecea8ecbf102b9e` |
| `backend/services/pm_rebalance.py` | `f90624b9b9c26c63d38569bf8eb7ae2d62f02e10` | `f90624b9b9c26c63d38569bf8eb7ae2d62f02e10` | `b483c0942aa3a692de1f3f4ec5c3511e69b876e6` |
| `backend/services/portfolio_manager.py` | `5f88d19a7cfc569a0c847432f716957dcfdcbb1a` | `5f88d19a7cfc569a0c847432f716957dcfdcbb1a` | `d618c2b737eb926e9286b177cf11c4555ff957c0` |
| `backend/services/public_execution.py` | `f5c478ed6e8d50eecf57b97b83e723ab844da6bb` | `75c21968f60a2c9bcd6ab44e3be7f70a685f22d4` | `568717a6dd5d011cea3e41b66d0f7e5656307a09` |
| `backend/services/trading_halts.py` | `65d694f904938050c30e5125ecbee907803a9ce5` | `65d694f904938050c30e5125ecbee907803a9ce5` | `1f5b8fb9fa02d3b5dcac276c20b5d44bb2fa0578` |
| `backend/tests/test_lottery_risk_evidence.py` | `-` | `-` | `e16e3102863826fb56ed3c1091f13f88b7465c87` |
| `backend/tests/test_pm_entry_plan_enforcement.py` | `-` | `-` | `cedf305523c8c4f180fe8e27d1a02db1140eab3d` |
| `backend/tests/test_pm_entry_reprice.py` | `-` | `-` | `85351a3f01aafed17911c96b641ad58d6ad29e47` |
| `backend/tests/test_pm_funding_authority.py` | `-` | `-` | `429751d79c61eedf5a126b1b0e108252a9a7cb4e` |
| `backend/tests/test_pm_independent_theses.py` | `-` | `-` | `7060e0f10272c0ad19f73c86adc5875b8bae3248` |
| `backend/tests/test_pm_portfolio.py` | `56383644b6aecaf0db8915a0b87a28973ddc0443` | `56383644b6aecaf0db8915a0b87a28973ddc0443` | `557f8c0cc2c3d395ca8431a468439d9dc931dfc5` |
| `backend/tests/test_public_execution_helpers.py` | `3d502951ec1098cab0690dd4c1c15e431bc5f92b` | `622d1132df6dea1eb02647c69df3e33d6d8ac950` | `be16ac756215b3f6c3577da8414ecf2e9988b4fa` |
| `backend/tests/test_public_halt_receipt.py` | `-` | `-` | `17bd55ba542af3a979d01ee15d17fa90ab7bd8e4` |
| `docs/LOTTERY_RISK_EVIDENCE_REVIEW.md` | `-` | `-` | `1af2842429c3406a8aea0f5d4920f0017602d375` |
| `docs/PM_ENTRY_REPAIR_REVIEW.md` | `-` | `-` | `1deb1d0ec83528de57ed402e2b906db2e8a29137` |
| `frontend/src/components/LotteryPage.jsx` | `744f29ae08b5ce3175ca41e11a0cdb809825c81e` | `3cfcc9dc8909d0f7867de29212eb11fd3418053e` | `dd42a323f14d9b37ad4118b20fe7fc1b617637c1` |
| `frontend/src/components/TradingLegacyLotteryDisplay.test.jsx` | `e05855de6f2647c6acd14e36e8081473a0cda3be` | `5e51c83fde9f67391dfae4b414193bdd83dc360b` | `6add52bbd05dd50756eebaab32432abfb3fc6875` |

### Preflight and decision

Continue to separate reporting from trade behavior, confirm exact running source, current broker account/working order ownership/quantity, fractional vs native protection, unresolved exits/DB transaction behavior. Verify config keeps opt-in guard false and no optional thesis authority. If later requested, validate candidate trade behavior and entry rule on fresh point-in-time data with ordinary controls, after costs; don't claim that preventing incorrect approvals yields profit. Earlier 137 actual closed episodes 65W:72L, -$18.35 incl fees; late fills >1% above PM mark were 1W:10L, -$5.68. Missing original approved entry bands and full decision records prevent estimating savings or proving that these defects explain those losses. No new threshold, new strategy, or blanket risk switch. Preserve rollback compatibility with durable exit intent, fill/portfolio and receipt state. Never test with live account credentials or real orders. Signed-in read-only verification requires strict known read-only allowlist, not unclassified page loads.

Next: isolate #17 and #19 source fixes, then address #30/#31/#33/#35 shared context with previously excluded shadow code explicitly separated. Retain all 17 outside G until verified. No live changes.
