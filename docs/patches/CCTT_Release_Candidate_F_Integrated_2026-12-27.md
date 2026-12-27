# CCTT release candidate F — integrated frontend, reporting and equity/Options reconciliation (2026-12-27)

**Offline review only. Do not deploy, merge main, restart, change settings or submit orders from this document.**

## Resolved conflict

The [release decision index and equity candidate E](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/c9e36b7cb2b9a79c48d6551c0f4522f54284aa0f/docs/patches/CCTT_Release_Decision_Index_and_Equity_Exit_E_2026-12-27.md) recorded the failed E-after-B3 patch check in `backend/services/postgres_store.py:665`. The fix is **application order, not a new code patch**: build exact main → A → E → B1 → C → B2 → D → B3. All 51 original patch checks succeed in this order without modification. Independent exact-main replay using zero fuzz produced all 149 changed paths byte-identical. No cherry-pick or manual conflict resolution, no forced context. All 51 SHA-256/Git blob identities match the immutable source. Previously staged B3 127 paths and E 24 changed paths checked against their original ledgers; no mismatch. Of 149 changed paths, 83 have exact-main files and 66 are new. The joint PostgreSQL store file matches the full canonical 73-artifact tree exactly: `0368d472295c57dfd00d38d6364b85077a302e67`.

The shared locked-row method preserves both equity/intent compare-and-swap predicates under the transaction and Options lot locking via the same method. It verifies natural key, order/lot identity and non-decreasing Public ratchet fields; missing/stale quantities cannot be overwritten, duplicated receipts cannot close twice. The mock concurrency tests confirm that one of two competing stale updates wins and one is rejected for each path. No actual PostgreSQL contention was tested, no live account/order read, no native desktop build.

## Verified tests

- Backend 2,315 passed / 14 skipped / 154 deselected / 126 subtests passed. Focused 113 passed / 1 deselected (isolated real PostgreSQL integration not run).
- Frontend 601 passed, 35 suites; optimized web build compiled.
- DOM fixture audit: 144 mounts, 24 workspaces, 90 tab interactions, 2,286 GETs across 115 paths; zero unexpected mutations, exceptions, missing routes or failed renders. Not signed-in live verification.
- 15/15 anonymized historical final sell receipts replayed without duplicate quantity/principal; 2/2 hypothetical partial permutations; 4/4 protective receipt cases remain not transaction-ready without independently bound account and post-receipt proof. Receipt replays were not actual live transactions.
- The 5 trailing whitespace warnings in canonical #66/#67 are unchanged, not new logic or patch failures.

145 of 149 changed paths exactly match the full canonical 73-artifact tree. Four differ intentionally: `public_execution.py` and `test_public_execution_helpers.py` omit #1/#28/#30/#32/#34 entry/funding/halt/label changes; `LotteryPage.jsx` and `TradingLegacyLotteryDisplay.test.jsx` omit #4 Lottery evidence labels. Full tree is not the release candidate. F covers **51/73** in a single independently reconstructed offline review. All other (22) artifacts remain separate: 1, 2, 3, 4, 6, 7, 14, 17, 18, 19, 20, 21, 22, 23, 24, 28, 30, 31, 32, 33, 34, 35. Do not infer that the strategy is profitable or that verified software receipts guarantee actual fills. The six originally staged releases and E remain separately intact.

## Exact sources

- Main: `e1912bf355d35ea90cb60c1aa492509fa64229f4` (Daily P&L V4 already present).
- Reported old deployment checkpoint: `2f1d7981c367a119184c48b1330cdd2105232189`; not an independently verified VPS process.
- Review patch source: `95cda85ad4f0625e1f3326af612a370282a86ecd`.
- [Canonical 73-artifact ledger](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/dc0fb3ad3cc191cb4cd0d921703bfcb5ed38e6f4/docs/patches/CCTT_Exact_e1912bf_Combined_Review_2026-12-24_v2.md), unchanged.

### Reconstruct F in an isolated checkout

Use only exact main archive, verify each original patch SHA-256 and git file blob, then `git apply --check` and `git apply` for each in the order below. Do not use the prior stage order for E. Abort on mismatch. The two pure review helpers #11/#12 are not runtime order/ledger writers. Do not include other canonical artifacts. Hash and compare every path against the ledger below. Run tests with execution disabled and mocked providers, use documented controlled-session plugin, no live connections. Use an isolated disposable localhost PostgreSQL test DB only if explicitly available under existing test guard; real VPS DB is not a test fixture. The tested web build uses existing dependencies and no production endpoints.

| Stage | # | File | SHA256 | Git blob |
|---|---:|---|---|---|
| A | 13 | `CCTT_Daily_PnL_Account_Identity_exact_e1912bf_review.patch` | `d4246e47386b9810f9b7efb72506ff2a29915f075b527d3d1e78592b4d73ec68` | `0761345c54ca78a557357fb4dbdd34ac418f5912` |
| A | 26 | `CCTT_Saved_Protection_Account_Evidence_after_exact_e1912bf.patch` | `b81fdc1515e6df9c43f90a76c5f55973d085901c469db51f0b9c011d5c423c3f` | `cbe49fd1eb3d54cec2bf4aae58f78ef814192d72` |
| A | 27 | `CCTT_Public_Portfolio_Membership_after_exact_e1912bf.patch` | `0deadbe398fd25db3bf6e9253dca643343e68ce6a6157ed4a586077adc490873` | `49c8f88933f9d5af5a894c6141b482c417c8fc7b` |
| A | 29 | `CCTT_CommandCenter_Public_Risk_Identity_after_exact_e1912bf.patch` | `1db61e33a1615e866629e4bf53f1f690ee9f67e303c1eb9a726de0b8bbc8f852` | `f13603540c3f7d6aafe796f199835323f0e7bf72` |
| E | 5 | `CCTT_Grade_A_exit_reconciliation_main_2f1d798_v4.patch` | `d8aecaceb55935b3bcebad03046482f63bd3e1a632f02bf807a80c3606563012` | `f83dedeec4496537606bd5b977547dad8c02ccd6` |
| E | 8 | `CCTT_Ratchet_Closed_Lot_Evidence_exact_2f1d798_review.patch` | `74582f86a66a239983641a7a1568b41438dcb14af1993b5c9a09c28a40609d5e` | `de78495167415ccd23e09cf772756edde98c0281` |
| E | 9 | `CCTT_Public_Outcome_Evidence_exact_2f1d798_review.patch` | `33ed7c41857c64b11638ec2e2436ee7a434791a1cde380a8350e1ac8d3c65037` | `916a677ec6e0353191e3d01b07dcb8da30aefd3b` |
| E | 10 | `CCTT_Public_Posted_Exit_Price_exact_2f1d798_review.patch` | `df2a64107c72ddb3a53ae4673c1b9c083e430a617ee4d82e27070f6642530a75` | `d0d2d1bf95fd66adafeca119cc1e6da0e7797aef` |
| E | 11 | `CCTT_Public_Direct_Exit_Receipt_exact_2f1d798_offline_review.patch` | `3bdc280c162da93c4cd3cc504587a4e07c967332fd53453af71e86c5702eaae0` | `9209c09588f931781a5adbd0f9db3b1f3941f88a` |
| E | 12 | `CCTT_Public_Protective_Reconciliation_Plan_exact_2f1d798_offline_review.patch` | `75d44927f9705b207d5b261b768845c3b0f6cbf8199f9ba8160596ae64a25e8a` | `253c1fda268f7cc93f751613311cc5a2ab150934` |
| E | 15 | `CCTT_Integrated_Exit_Receipt_Review_after_exact_e1912bf.patch` | `2e5f1b3ae824150af9335aa11cb60f4127384a5059fa79d35d1025682c7c1ee4` | `08ab0bbe61a07eac3cc778d4f05c1416372e9712` |
| E | 16 | `CCTT_Exit_Timestamp_Provenance_after_exact_e1912bf.patch` | `49762becf9506e77762d6d920a0543750c6af64f970dafbdd0725491e51e2b73` | `8afff53697afa0b62b45478fb1905c86a3ce8c52` |
| E | 25 | `CCTT_Public_Protection_Analytics_after_exact_e1912bf.patch` | `c32c0b0a17cb9b604d5a33912359e1ec71aab5c5d1fef36750e6df77ecc49e47` | `eacf6ffce70bbb5bd6cbc5539d9a2ffffc8aea4e` |
| B1 | 36 | `CCTT_Frontend_Connectivity_Review_after_exact_e1912bf.patch` | `bab50e33839ee094838b51c4bb0fe4f493b6bfe34adcb6e9db1e7e7213d09873` | `9ba052f8d0f1a0c7e4e5bc7f2953e1a9d3beecd1` |
| B1 | 37 | `CCTT_Frontend_Evidence_Receipt_Continuity.patch` | `c60bed6fd37b9af0c572311bc41e112962228e51a83a72296db6a461b460de97` | `f755e695006af3168a16a6a6116f162217b1fe05` |
| B1 | 38 | `CCTT_Frontend_Public_Session_Window_Receipt.patch` | `ccb54bb22d32802dd569a14987955d4c238d0d4b8bee11520b4d220c22b6e1af` | `8ccb255958f3c1ca7ed197163c23045ccc5fd0ab` |
| B1 | 39 | `CCTT_Frontend_Chart_Company_Identity.patch` | `98a6d92c1c5c31863225b3fb584bf761052b4896df0c2011287862314062acd1` | `124124a8631b8df322911671f40b7fc6b5da9397` |
| B1 | 40 | `CCTT_Kronos_Historical_Chart_Time_Basis.patch` | `3d279c94dabb42b376d5bc60c9ade948d17fa59c225ade565df097160f9507c6` | `42a2b670bc9ba77f0f873d6f965a9b287e152daf` |
| B1 | 41 | `CCTT_Frontend_Chart_History_Receipt.patch` | `f310af14f0ba23b896e8c1b73f7b8f6100e574962ee5a2c610c53dcaf55afe8c` | `92633c2d2a3a253d76966ac89a5354eda2418606` |
| B1 | 42 | `CCTT_Frontend_Company_Source_Receipt.patch` | `ddc69cc91879c799a15aadb9dba22ae556e037f2604837d5673d77117c891bae` | `e2cb8c36eb4dc7550e3faf87e1eec06c6a9aed13` |
| B1 | 43 | `CCTT_Frontend_Kronos_Context_Receipt.patch` | `9b1c64869bfca98c84d9bee6c30f726d378d0200f6ded83471994784aedf513f` | `1ed5236c0b1b1912765c9e883b3aea4c0b079b06` |
| B1 | 44 | `CCTT_Frontend_SEC_Ticker_Map_Recovery.patch` | `8e357a1a7c26a1c8ef9d0e2e6f06131613ff329bc0c616362c3594d49e8538ab` | `b234f1f6aa0c7c7e72368fdfca071bbc9101a179` |
| B1 | 45 | `CCTT_Frontend_Kronos_Status_Receipt.patch` | `acd6f004a037f6268b5f10a7d9fe2362c5f3c3701401b1c8be0ff4b7a9b8e4ac` | `625e789e9dcb656594b40177e633c20984ba1802` |
| B1 | 46 | `CCTT_Frontend_Options_Desk_Receipt.patch` | `097871d3e7c86d489ebf58037b623029b935ff71adefc8eaec7d01de31fb4fcf` | `b401da37ee815e7585b41d34fe8b879366742d70` |
| B1 | 47 | `CCTT_Frontend_Options_Contract_Identity.patch` | `a8886a896060cc78ecd5cf1e099848d2db3819071ad915d1ef00c76c965a6d30` | `715a02fd26d1da3a551a4753dc60af5655e56c2b` |
| C | 48 | `CCTT_Options_Fill_Risk_Receipt_Integrity.patch` | `80b372ed6c1bcea57df4485882b77f189d2229e625c2d0f9831311eb8d924297` | `5714a57ec062ae8ae2b7e29815f008385e79a0db` |
| C | 50 | `CCTT_Options_Ratchet_Continuity_Shadow.patch` | `22d3d8e2e0937610084a10e6b48cac9747f929aefeb602ab06cc0fb55a6e512c` | `269a449e08bc2d94cef0073aace8623a711d8d31` |
| C | 51 | `CCTT_Options_Actual_Fill_Receipt_Integrity.patch` | `d2d0617c1e96d28365c675713396660e741053a043550755af8e91d86ea713c7` | `61b70f9c9af2b01b8d8a19456ab6de9503c1b194` |
| C | 52 | `CCTT_Options_Fill_Replay_Integrity.patch` | `25aba945266fd66b13b89c301af69bccfb1daf1bdd9e0031bb9a82e34d26c230` | `28469902bce170d5af53ce9ba2cc8f0d89c6f4fe` |
| B2 | 49 | `CCTT_Frontend_Options_QC_Receipt_Integrity.patch` | `3e8e29bf3e3700821496e989adddf6ba4d31fb85fd26d88ec88a9bf47b4a2df1` | `1ac492e240b5073571f96ef272731b47afe1d72a` |
| B2 | 53 | `CCTT_Frontend_Scanner_Entry_Band_Receipt.patch` | `6fb4224f79a94b9b650e3b88a6271af30e10b40db446649ee01f758b2c2933e1` | `47211d07c23ab7abcad40d8ddfa687a0eb92586a` |
| B2 | 54 | `CCTT_Frontend_Scanner_Kronos_Forecast_Receipt.patch` | `06e365aadc31da8ff3c1a3b2a2f8bcb8bb03cfa115337f702d2c8345bb1bdfd0` | `cad1d1b6e55b1f2a69c681c15d923029a74c38c1` |
| B2 | 55 | `CCTT_Trade_Journal_Source_Outcome_Receipt.patch` | `5186e067f3f5d4af8e34fca26353822521122f0ad4b1d0af601fb6200cef8be6` | `53d00341018ef973197753fd0a15e3afd5e7af81` |
| B2 | 56 | `CCTT_Options_Display_Snapshot_Receipt.patch` | `a8fad7fa7522bc1ee95e8562b87d9bfada068871c7195ea453e3df746b963d14` | `d9b136f98ac69eb8c721d9234cb534d54f601acf` |
| B2 | 57 | `CCTT_Options_Expectancy_Display_Receipt.patch` | `07614ac75b9d5096a3637fe81ad5c5d3d17d24c7f66b0e8275b9e1c094b3da78` | `ebc0ac17419a3ca0a4da44ab7741c930c303f18e` |
| B2 | 58 | `CCTT_Execution_Gate_Display_Receipt.patch` | `bc7e6954e72d6df37873549d29817e112155d6fa43dbc261e5e4ce9b76e3ba41` | `7c8e399efa9b2b7d3e6b499e660d614fc000eb76` |
| B2 | 59 | `CCTT_Quality_Passive_Display_Receipt.patch` | `eb98a8e0d95a2bfdca7cc350156b25378bf0b5da7e1416379a442c85f2fefe15` | `ad2006b2e2b8cb0daa720b1388d809474eac811a` |
| B2 | 60 | `CCTT_Settings_Truth_Display_Receipt.patch` | `1b956af820fb1c33fe9884fefde8f10a0e7d0db323d7b431d05fb10e4b466db6` | `42050c218e9dd2495ba90910775488e7c21cdb1f` |
| B2 | 61 | `CCTT_Integration_Passive_Display_Receipt.patch` | `938ed3e7593dc354e1e8a1805af728d0826d7c6abb0dc073ba0290f8fbb2ee6f` | `10776794665a8c373d9b410974af888e11fb7467` |
| D | 62 | `CCTT_Probe_Configuration_Lifecycle_Review.patch` | `7bf2f5379660e1af9bbaab947311188adde2f752e8cce61806afa2577af45c67` | `91c744291e74c9c40a6fdb988ce59af72eb4e94b` |
| B3 | 63 | `CCTT_Truth_Review_Passive_Display.patch` | `7bf60527deadee4b6934062c893df8fe055bfc87b76180cbd1710b14d7bfb703` | `fe67dd08fdbe8ae8161e2570a3b8155d919e28ba` |
| B3 | 64 | `CCTT_Edge_Proof_Passive_Display.patch` | `8c45e75b8aa704e23f1e3132ff9fb531f15c3d2b033533c45689f98a887f24c3` | `6d16fd4aba78fb4c384d9378f2c063a74eb1c226` |
| B3 | 65 | `CCTT_Performance_Tracker_Passive_Mark_Receipt.patch` | `fa491cff0d5e707c3bd31806dfb1ff335e4214f35d0f94dac59d158ebea64324` | `7f6ccd196f814116312c045f5c0d2563606dd4c7` |
| B3 | 66 | `CCTT_Performance_Curves_Passive_Receipt.patch` | `a0514190aaba8e59d8905c09ef0e604fd2565477d7e5ec3e009215e7bfdba532` | `f2b889ffaba112ed21752f50e7139c199a785e06` |
| B3 | 67 | `CCTT_Performance_Summary_Passive_Receipt.patch` | `61cedcc091cd517e0dee03785f77e857f90465647e6c548d8d80f2560e6e2f39` | `1f39dc11413cab62433929c84e4475f21be44d84` |
| B3 | 68 | `CCTT_GeoRisk_Passive_Feed_Receipt.patch` | `48b60cf9d1f7c29b4c240f1617cb29b21f2946d1d84587028d8c136fac4c2549` | `57f1fbbd1f7708e7dcc65822e35fa9ea5aca88b6` |
| B3 | 69 | `CCTT_Research_Dashboard_Passive_Receipt.patch` | `32dc4955445d46cbf99cc4bba8e0ebe21b1f902138a0d9999ed68780e044b84a` | `644f0472adfdc97682093570129f2d976890c945` |
| B3 | 70 | `CCTT_System_Desktop_Passive_Diagnostics.patch` | `3c23047e4c30316bb94a0db364a6ef2ea0e687e53c0050b79485434d9bad6152` | `74defa2ba7a42070c2cff980709697bf90aff250` |
| B3 | 71 | `CCTT_LEAPS_Passive_Research_Receipt.patch` | `bba3a358f78485f23f35a66bce0102a0486a688b477b68b90f223dd4cd6ebebf` | `72e8c92792106f99dc0e3ca01487677a5bca1783` |
| B3 | 72 | `CCTT_Options_Book_Snapshot_Display_Receipt.patch` | `898516fe659becd6c517d7d7abda854d9d0c93a28ed921672035d99c4b1cf47a` | `de9e8007f876138ccb4a3d7c1a60848c67224902` |
| B3 | 73 | `CCTT_Tail_Passive_Build_Receipt.patch` | `f2ecc5e7bb38f1fe3310fd59652da2bbf63280a2f876ac6ddcd381801da64b1a` | `6ce7abc40d019edee5453e18bd7f688cbfca4102` |

### Exact-main and F result blob ledger

`-` = absent at base. All paths relative to repository; exact Git blob, not file SHA256.

| Path | Main blob | F blob |
|---|---|---|
| `backend/data_ingest_cli.py` | `037bf93c47b0b6f8473e53fb250aee5260aa29d8` | `fb3bce89d7f90ad4c117dcdc95e3a6ca48ef6f2b` |
| `backend/server.py` | `c3e272f9a4eee81aa8d33a992c7b4626ee4fc4af` | `d9ec017249f4086e20385433320ac26d97cf6457` |
| `backend/services/daily_pnl.py` | `0825de65173a09d5ca03d62106c9bf7ad76dc94e` | `badfa32ec783d3561d44a4de86491914a4eb24c6` |
| `backend/services/data_quality.py` | `ef3eeff6ccc0c64303a9570e270c3cc1fd4940f9` | `ea0a71791633bfa5c537a5eee134eed029b36676` |
| `backend/services/data_truth.py` | `519a731343cb9ba6dd1e8b2516318afa2e1edfb2` | `153275be25fa4aa5c0dbbb20d344c2626cbf0702` |
| `backend/services/edge_dashboard.py` | `ddbc279757866b5ed22f4e950bca86c42d4a183b` | `ca5e77fd7402ac5506eeb135fb66c9af3ddb9842` |
| `backend/services/execution_gate.py` | `680c0e6b62cc463b94a61a1d6b258d44b0112b9b` | `72414e53accfc150d1c514b2e0e5984c9530cac2` |
| `backend/services/execution_safety.py` | `67d34f6567d3e043ee3c296f1e79a6dac01dbde0` | `59dc17fd622fe7f94a139b8a3c0fe4965e8533ac` |
| `backend/services/expectancy_ledger.py` | `9a3c015c5f7dc1c4d6ed002fe1ccf42c5ad220fe` | `bbcba93b1f40f78597892766c4eab76cf857ef7d` |
| `backend/services/free_data.py` | `cf0c0d2f4beb4408c49f84569f9b12dba845ac8d` | `3cafaf0041d8c9f924b5c0a2519e2a3515fdd3a3` |
| `backend/services/georisk.py` | `ef41a91a5c6b30e521eb013f9da1d64a331ebe23` | `c131bb8bf187f68bda913b4611e02e64c28f2a08` |
| `backend/services/integration_status.py` | `9093b302089f654e9ac38208b24492940edc5cef` | `5bdeaacabbb5ba141c2d1f5bb6b77756f0f100ea` |
| `backend/services/kronos.py` | `64f4e5b986ba10e20f86c23be5f80f30e7ff287a` | `5c84ef2e719e45bdaa34b053bf5f6484a44aefef` |
| `backend/services/options_desk.py` | `e83572dd7b86fc8f7958a83e6100cc6636d4dac2` | `640a0d81fdf6d0e2f57028f8052fce87ab289f19` |
| `backend/services/options_engine.py` | `3e2f36706aee90fd35d512fe20e4f25bf6b74d37` | `590aeb9b810fe401d08200ced74f2c1c3a7b3188` |
| `backend/services/options_risk_evidence.py` | `-` | `0839ac60fc700f52740e7c34294eacbdaff63eba` |
| `backend/services/pm_ratchet.py` | `64315df50cfbac1a49022f40e402a0f24c89c1e6` | `b0450ff85dbd51efa44b65712c5a2e57a1723be4` |
| `backend/services/pnl_tracker.py` | `c411e75e2e5931318f5c13a541edb91e65db4d43` | `20ace932aff5c1e2485d7b73c5562e5f9df1270b` |
| `backend/services/postgres_store.py` | `d03c4cb5e96ff81bb2c66fa750b4e68c687bec74` | `0368d472295c57dfd00d38d6364b85077a302e67` |
| `backend/services/pricer.py` | `a0b689bde8d120bf71a31422681131cd979deea0` | `81dc15152446c70ed1f687b203143edc26d2228b` |
| `backend/services/public_accounting.py` | `8b18b1247bf9822f4c1835310218b267df42b0c1` | `3562c3ae5aae685d474a1e39bdeefe16a79caeec` |
| `backend/services/public_api.py` | `34ae0315825fbf47872ebc4ba23193e3377157bc` | `53d3d3d0f08a8fb091a67c81aefde1389400deb2` |
| `backend/services/public_execution.py` | `f5c478ed6e8d50eecf57b97b83e723ab844da6bb` | `75c21968f60a2c9bcd6ab44e3be7f70a685f22d4` |
| `backend/services/public_exit_receipt_review.py` | `-` | `32cdf1564261013a9c912b929b41293bb6efa2f1` |
| `backend/services/public_membership.py` | `-` | `c7c74b4654e309d978784502e62af15bea8bfb55` |
| `backend/services/public_protective_reconciliation_review.py` | `-` | `c4c72240b6e51b076a7c14271920bed785d57b00` |
| `backend/services/research_lab.py` | `73e9e36de293a951c27eb82c334cc17673488746` | `f83bc768d06b11800f014b332c0b48a6e5028500` |
| `backend/services/retained_curves.py` | `-` | `5704677f6e3b0c70966b964beb563964fbf3d9f1` |
| `backend/services/retained_performance.py` | `-` | `a43373ae8451312f16c8e7ee9009853eef1d961a` |
| `backend/services/saved_book_display.py` | `-` | `11bdef4803dd51156e6d16aee5510d3e05ff31a3` |
| `backend/services/saved_protection.py` | `f3d472ad54af9217a6ca44d4cdd473ebbbf12a53` | `2731c2d26b562af12e7bb19ce90351331e3278fa` |
| `backend/services/schedule_control.py` | `f3953fdb1a12aa785ab34cc2da8db0c48918a3f2` | `6493776f88db4ab38dafb0b7c58c428faeb0aae0` |
| `backend/services/scheduler.py` | `b29ed2e253785b4aa5d90ba2634e4a9ab8ae34fc` | `0ceaa1302ccdb7ac4b7a672f33788739a358ef36` |
| `backend/services/system_health.py` | `025835c67c939c17cbd320f594c45ca4c5b47bee` | `4f6ea7b488828cbc311311d21c9f31286b0461e4` |
| `backend/services/tail_hunter.py` | `7bdd36afa260194b464f87a2963e7b2a82224a1a` | `00036d47ae26f87bb054f332c9d3abb8a2874dd5` |
| `backend/services/trade_journal.py` | `88f6094b9be37731133815658431083809d8522f` | `d5b2243cb5a1bf29dbc6162606f7dafbb6ec3cb1` |
| `backend/services/truth_review.py` | `98c5027db84488d506bb2fc56fe41e4b103a7a1b` | `3f6649279a9ca42b38abbb5d03f67564531f9b17` |
| `backend/tests/test_daily_pnl.py` | `b3c33a21dbe6d9ceef9b80665726122b0ada672c` | `c0493e392a40bfd93c41b90faa9433eec2d40044` |
| `backend/tests/test_data_truth_passive_display.py` | `-` | `502093f5f729fe0b995b27c6cc524b395003cad2` |
| `backend/tests/test_diagnostics_display_receipts.py` | `-` | `7c915c0b0ceae6e0675a44555f6afd26eb4be301` |
| `backend/tests/test_edge_passive_display.py` | `-` | `9a8e1d4455b336d95c4be53c8c401eb9b9896896` |
| `backend/tests/test_execution_gate_display_receipt.py` | `-` | `6ace09b67e3099a223f42f8571cc30152dd16ade` |
| `backend/tests/test_frontend_history_receipt.py` | `-` | `a5459ccb6183a1f45672801c60391f3c0410e2f4` |
| `backend/tests/test_frontend_kronos_status_receipt.py` | `-` | `4bb115d2d505ded545d3f6e9bc739be6714db706` |
| `backend/tests/test_frontend_options_desk_receipt.py` | `-` | `ae46bb80059a85c3b0b0f52a7287b538d7943759` |
| `backend/tests/test_frontend_provider_identity.py` | `-` | `ab7a857fc8107a3853701abdd732f27f9ad6de6c` |
| `backend/tests/test_frontend_sec_map_receipt.py` | `-` | `25d4362752bf9977a661cf267caddd79359bb6d4` |
| `backend/tests/test_frontend_session_receipt.py` | `-` | `d9d21a799a50e36c7d9b1098c2b9e35bb291551e` |
| `backend/tests/test_georisk_receipts.py` | `-` | `02fc85647deb439b0010985ac637c7c8a18f5cd1` |
| `backend/tests/test_integration_passive_display.py` | `-` | `c536602d03b418a9ab6b13613c7bda022ce42e86` |
| `backend/tests/test_leaps_display_receipts.py` | `-` | `f0e30873c1be3984322a6e381d6f09d9f9820574` |
| `backend/tests/test_option_flow_display_evidence.py` | `-` | `7484afd7d092e48fc05b70c4978e00f44f2c6858` |
| `backend/tests/test_options_actual_fill_receipts.py` | `-` | `a7823a8ca29b6dd0bafe0dcdef5fa7747c818504` |
| `backend/tests/test_options_book_display_receipt.py` | `-` | `7381c35ae41eeaa4c11ffe7a435595ad09c12a49` |
| `backend/tests/test_options_display_snapshot.py` | `-` | `50464df3b2acc82a18786f03a652051969132f81` |
| `backend/tests/test_options_expectancy_display.py` | `-` | `65eee75acf494ed72c1b649b74dc7871db9d7363` |
| `backend/tests/test_options_fill_replay_integrity.py` | `-` | `d02c52654a00a70d7c1c5d30a49449292f4c4f4c` |
| `backend/tests/test_options_qc_evidence.py` | `-` | `f8ee0ed17595cb126e144a2e90b1913d9d7769ea` |
| `backend/tests/test_options_ratchet_continuity.py` | `-` | `ed30d6a5e0c96712044d9c8c921fb7c8ee70fea5` |
| `backend/tests/test_options_sync_coverage.py` | `-` | `093b5eb7784b2434fe267fa99f93a5817f1cda33` |
| `backend/tests/test_pm_ratchet_public.py` | `43e296332dccdd3f97e1e31c73fc7c836e92f85f` | `b9fef4066b18b30e1e4078ba9d7ca9bada3e1441` |
| `backend/tests/test_postgres_exit_intent_cas.py` | `-` | `3426c5f0634d0fdbbfda392f0a9d5866b8e49122` |
| `backend/tests/test_probe_configuration_lifecycle.py` | `-` | `055e4f15c7accb0246f30cbda01645af7c9686a7` |
| `backend/tests/test_protection_analytics_semantics.py` | `-` | `0f5fd8d391609b68621872c3cf2dc2435ae24d45` |
| `backend/tests/test_public_account_receipt_scope.py` | `-` | `43f5f758a087a593aea22beb70d85723bb1c0169` |
| `backend/tests/test_public_accounting.py` | `f5014483902decf9395340e5c6be2c99f94aeac2` | `02fe55e57c2cee90b36922fbb87727d7f01191b8` |
| `backend/tests/test_public_direct_receipt_reproduction.py` | `-` | `83ed275075c2e085336b0bd7627d5c43ed8fb156` |
| `backend/tests/test_public_execution_helpers.py` | `3d502951ec1098cab0690dd4c1c15e431bc5f92b` | `622d1132df6dea1eb02647c69df3e33d6d8ac950` |
| `backend/tests/test_public_exit_fill_progress.py` | `aa653516485a20d58fae744184f645c4999eb06b` | `13910e4d63b8ee50151fdf7884d3b3c3ee842f70` |
| `backend/tests/test_public_exit_receipt_review.py` | `-` | `0ca837c19e14584cd71bc461d1b967cd0e72215f` |
| `backend/tests/test_public_grade_a_exit_reconciliation.py` | `-` | `3d6f179e3192f56beb183df26c1addc798c50f63` |
| `backend/tests/test_public_membership_evidence.py` | `-` | `1891718cb1c752eb825a097add75658f44829e54` |
| `backend/tests/test_public_outcome_evidence.py` | `-` | `f6cb5db8a2575bc96cf5c388c4f486e0d4a0a466` |
| `backend/tests/test_public_phase_exits.py` | `ae7803c2d425629d72d792844f7d94951d3dc392` | `97b903883df74167a974f94d56fe7e06140cf767` |
| `backend/tests/test_public_posted_exit_price.py` | `-` | `0dae54c5964e7a90afd8e30260e02473ea8e9406` |
| `backend/tests/test_public_protective_reconciliation_review.py` | `-` | `631b1761caff6e0166b83c61344a1a8e04589ec1` |
| `backend/tests/test_public_ratchet_closed_lot.py` | `-` | `0b33913706bb29493d5b8144e82db4bea700a4b9` |
| `backend/tests/test_public_ratchet_recovery.py` | `dad2dfa9b4d2e6466423fa89e7208afdbae79866` | `095aade042187b75e0d0368aba6b144910e22021` |
| `backend/tests/test_quality_passive_display.py` | `-` | `1f4ee9bfa48328b1fc7b38fe84023885a47f4759` |
| `backend/tests/test_rebound_lifecycle_dry.py` | `21b3b17f04d9ee4d9768b81b79453d169a76874b` | `aaba2b1b951fabf64f0e685c5570c90d40f03e45` |
| `backend/tests/test_research_display_receipts.py` | `-` | `178169f126fc9fc2e2da587391bd27e18926c384` |
| `backend/tests/test_retained_curves.py` | `-` | `4acd0ddc35a40e7d0552983dfb3fc088cc50a9a0` |
| `backend/tests/test_retained_performance.py` | `-` | `25b4e8ec28254886fd3938696a2a201e327316be` |
| `backend/tests/test_saved_protection.py` | `f28f9e993d60dc1b25accbcfc6b71a22be0dc48d` | `4ecbc7d2a7e77a5cf540708aa0d64a5a02865476` |
| `backend/tests/test_saved_protection_account_evidence.py` | `-` | `6f9769a2a0efa9588fd8f597c806f12d70e4e2f9` |
| `backend/tests/test_tail_display_receipts.py` | `-` | `d62a61ed476a91d0de3f2999a1a071c9598c16e1` |
| `backend/tests/test_tracker_passive_display.py` | `-` | `8fe9b96b79b923b333edd3a0051209100c840ae0` |
| `backend/tests/test_trade_journal_receipts.py` | `-` | `ff57e5c399d15fcb26f463b4830b562f6ad9c400` |
| `backend/tests/test_truth_review_passive_display.py` | `-` | `8a7cd48aaa3f68c9307caa1337035ebdbd557034` |
| `frontend/scripts/fixture-ui-audit.cjs` | `6e6c5e159f76dd39d6fe326c5574d0962b9d28d5` | `5bff1fb4cb82afd4a4ea4029c53d2b091aa4b0b0` |
| `frontend/src/components/ChartIdentity.test.jsx` | `-` | `70ccab9062a094a2c41a737e9bde9a7b69348957` |
| `frontend/src/components/CommandCenterLayout.test.jsx` | `f3225166b2d766997e1bbcf42282b022a3060ba9` | `a7c726d9ae2fdfe277f9e8cb3d91c92c96780215` |
| `frontend/src/components/CommandCenterPage.jsx` | `9fdf8d213f5a10070a21dd46bd40a264836ec459` | `55a9484f0e09cd0fafedf2f36a7f2fcaddb69386` |
| `frontend/src/components/CrtShell.jsx` | `1efbdd94d55c71b5d1f6189a8ceea34bf958da52` | `ffdb0f4102e41d7b0e1c7f550aef17a7ffe090cc` |
| `frontend/src/components/Dashboard.jsx` | `10dc9306613b7b086b3a27e8867daac7e869ada2` | `0f2fc8b9be4a068f23bb118cfc9f706135437461` |
| `frontend/src/components/DisplayReadStatus.jsx` | `cb5320928c5efadde101ba7be2af757d2339885b` | `3771cf214de5f03551f7afa362b948eba6963153` |
| `frontend/src/components/ExecutionGateReceipt.js` | `-` | `7202287b31d288f70a91a1d5e011a9f3f3f38dea` |
| `frontend/src/components/FrontendAuditOct12.test.jsx` | `9858b11e58e3c4a77dc4499c9b931d69b07dd5f6` | `a1adde3f365ee9647dc3b0102de754f01d3d0b5b` |
| `frontend/src/components/FrontendConnectivityAudit.test.jsx` | `-` | `3e85c18205ae956d8dcd6522d3332ea522c39417` |
| `frontend/src/components/FrontendEvidenceReceipts.test.jsx` | `-` | `2b319155305e81ccf7c37d9132f8691e468bd8ef` |
| `frontend/src/components/FrontendTransportAudit.test.jsx` | `-` | `74d0df7c7ae7934ced31787663a88b477cbee4b8` |
| `frontend/src/components/GeoRiskPage.jsx` | `63082271dd7f6753492bd6dba92cc982c5ef0264` | `1bf969fbc47a160992a7308bb4b5d69f72ef89f5` |
| `frontend/src/components/IntegrationReceipt.jsx` | `-` | `efcca0a5d5f71952e4885d2ab40ba389b87a1173` |
| `frontend/src/components/IntelPage.jsx` | `088518f592f4e16a78285d2966c384770cfaa17f` | `46db06b3a16e3d08e2dfed9a29a4e57961b3e409` |
| `frontend/src/components/IntelTabDisplayAudit.test.jsx` | `d23f98f217b4ddfedad2a5a48fea3d088769176d` | `0eab6f2ad9f03934ae29af839ebbdb899e422ebc` |
| `frontend/src/components/KronosBattleReceipt.js` | `-` | `60464ff6e114996f3957bf55b70e67008cd759ad` |
| `frontend/src/components/KronosBattleReceiptFixture.js` | `-` | `f4c6f08fd12560b87614ad82f388cec69e406dfa` |
| `frontend/src/components/KronosPage.jsx` | `e60cc23444fc55b2c47bf234010a5ac1120b5f32` | `b804f5e7dd3f09b516ac1dc578fa4323276dc96b` |
| `frontend/src/components/LearningPage.jsx` | `dea840d95646f68644928c9dafc0afa1833b3080` | `b2001e2c3105453c260637184cb4ef559f035a2a` |
| `frontend/src/components/LotteryPage.jsx` | `744f29ae08b5ce3175ca41e11a0cdb809825c81e` | `3cfcc9dc8909d0f7867de29212eb11fd3418053e` |
| `frontend/src/components/OptionsDeskOwnedAudit.test.jsx` | `0482d7a417a7df4fcd8d92d394da89bc15dd3959` | `8a78f89071ea0eca9c924341f5e0d45fe210e8c4` |
| `frontend/src/components/OptionsDeskPage.jsx` | `5fa27b2eeb06c50386e420f36a87f4dc20c77c25` | `04cc16af89fe7f36316c58bf39567aba57ca7b2d` |
| `frontend/src/components/OptionsRiskEvidence.js` | `-` | `2051dc9105a23e83976e3b0f0d57876946ecdecf` |
| `frontend/src/components/PageAuditOct12.test.jsx` | `e577802e879ccc5ea04781ff01ee2991630c8a14` | `23219a6127d7eeb7c338c23f5952dffd069c3754` |
| `frontend/src/components/PerformanceDisplay.test.jsx` | `549d2ee007326890f0da4faed981ad22fdc954b3` | `bbc8e9b4cb613080f1c71574176e9e72c4555155` |
| `frontend/src/components/PerformancePage.jsx` | `0f11160878871fe25978e0a16c5577d1ac1a6818` | `714fa66e5cb58927c0b80f9fa8ec5acc076dcdd6` |
| `frontend/src/components/PharmaPage.jsx` | `b2422581455fb50dbd1d459699cc36cd16103d1c` | `1ca2f994419bccecf3050003fc9d60efcd8e86de` |
| `frontend/src/components/PortfolioManagerOwnedAudit.test.jsx` | `1618d369bc8f46165d418abf74576641a4d536d4` | `0f04dd891f0e055f6f31bea2b9cdcb17bbc442f0` |
| `frontend/src/components/PortfolioManagerPage.jsx` | `de5bc95bfbdd57ee9f2287bc722778857b25a5e8` | `8f733d7936d7604fefe9992bd3187c42a6466ab3` |
| `frontend/src/components/PublicProtection.jsx` | `bffe1386a7d6460286de06a7cb3678b65f88e367` | `83afefb0ddc9bb6204b38554943a49dbe2587763` |
| `frontend/src/components/PublicProtection.test.jsx` | `c5c02f2ae75e93afddd9f2000370330adc136666` | `1c0a7a3591d8e09a626f126ecfda9f970c451403` |
| `frontend/src/components/QualityPage.jsx` | `a1c1b5eca721545609e8493d42fb8d6bdd1a2bee` | `05164fcc695e3576bbae31af6350412162a8cc73` |
| `frontend/src/components/ResearchDisplay.test.jsx` | `a0ad682436548085b431e605f98f2df32e98ab74` | `f1a9249862ec49ae0460e25f7d83d54a0fa67d6a` |
| `frontend/src/components/ResearchTabsDisplayAudit.test.jsx` | `edf0347d261eb003b7c1dc1f3dac07dc4b0afdd7` | `76c9ebf088e73d364ceb2a233ee2033b705ac3e6` |
| `frontend/src/components/ScannerDisplay.test.jsx` | `0d726adb1c0ccf3efbff68b295a2a34a53ff268e` | `f8323ae1c16891b57aca16a1c2ceacd5273129c7` |
| `frontend/src/components/ScannerEntryEvidence.js` | `-` | `88ebfdb5a637ad8663a534d6d8e4623d1636040d` |
| `frontend/src/components/SettingsDisplay.test.jsx` | `66135442043a3e1ec2fb8119c1ee1eeabc9cc08e` | `37e315be1cd1d2428ca899a40d99adb87bb0c1a5` |
| `frontend/src/components/SettingsPage.jsx` | `75f0e20f77ea60bf2e021afd7ee97a2ffb59603d` | `077529186613ecd0a7d665c6f199735c96cea982` |
| `frontend/src/components/ShellAuditOct12.test.jsx` | `4cb1bddaacf02d38536db70a5eba582ac9f1904c` | `b5ce8d9285b3e448d2bf87f29eccf9de03d24d52` |
| `frontend/src/components/StartupGate.jsx` | `03b444200c45c54c36ff57ebaef4ada5f514fd22` | `b852b3a16dca1847c751bff051d9b938c2330f4b` |
| `frontend/src/components/SystemDiagnosticReceipt.js` | `-` | `3a7fb9ba665806dc830364e41d6a09aa11edae56` |
| `frontend/src/components/SystemDiagnosticReceipt.test.js` | `-` | `a97a1d0f42f7aefeafa5a6c4bca64b182afa736c` |
| `frontend/src/components/TickerDisplay.test.jsx` | `8e46d6ed8bb15562a19962e635b056e55c4ee3bd` | `9569dd851ab87d1d178e3c618706c2057194ed5f` |
| `frontend/src/components/TickerPage.jsx` | `53ccb08df704ac1f1750a6184015a76103065c05` | `0c74d4fc3804dc8886d94197fbe6952e8e0bf8ec` |
| `frontend/src/components/TradeFloorPage.jsx` | `c1319dfa5b4825d9403faeba5cbe46fa72e4e70a` | `0dbe1bbcb152b96e6b2c77ce7d2b4a071aeed70f` |
| `frontend/src/components/TradeJournalDisplay.test.jsx` | `c751328c47c49ea8c99c8418fae3310016c9249e` | `53e0189ee7e00ae4242ec9fb33db06e7837c306b` |
| `frontend/src/components/TradeJournalPage.jsx` | `24946ebe4cdac34792c11c4532638ad43837ad9d` | `58cc3858c3f9f67c911f0679c70ab662b949f4db` |
| `frontend/src/components/TradingLegacyLotteryDisplay.test.jsx` | `e05855de6f2647c6acd14e36e8081473a0cda3be` | `5e51c83fde9f67391dfae4b414193bdd83dc360b` |
| `frontend/src/components/TradingViewMiniChart.jsx` | `65364a1da92786bbcfd39ed5262addd057e153e7` | `35a138468089888608e659a639df43407fe77ea8` |
| `frontend/src/components/TruthReviewPage.jsx` | `a044fcc8a481709e9b23b5db35c5e841c8715889` | `322984fc31ba9ab3429122c644c183a784115e7d` |
| `frontend/src/components/Workbench.test.jsx` | `d8c562d62c08714361b2950b99eb42306b2d66bd` | `3aeaaac8d489fa0ff4e1bf3b51436fa728a8fa23` |
| `frontend/src/components/geoDisplay.js` | `-` | `211e8df681a3370751003339aec1161d17a9c51a` |
| `frontend/src/components/guardedPost.js` | `d72172e36b9d847351ecc539a61fb73f23ed342b` | `aea77a5b078b2ee566b96913ecd9643068bba884` |
| `frontend/src/components/retainedCurve.js` | `-` | `2d284cb2a2b412f89a4913651ce4b1b2475b558e` |
| `frontend/src/config.js` | `67ccd174977b829ef2052083cab256c72f7ec888` | `256974bca37b5f8fcfc1a5140aeb8ccb4ce8c697` |
| `frontend/src/hooks/useDisplayResource.js` | `379a3b3f816c403b77f9e5e48b8ba03e72c94e68` | `5e326a7734f56787240980d31225eebd1f4bf69a` |
| `frontend/src/hooks/useDisplayResource.test.js` | `17c21ec37a6fe4eb9f32ccb07c5c43835753053f` | `288c2816eaadc7bdaee125b2a851564451ca1634` |
| `frontend/src/testFixtures/terminalApiRoutes.json` | `-` | `0aca70992737e8c1fdc6bec66e8176c3f4d2d5ea` |
| `frontend/src/testFixtures/terminalAuditFixtures.json` | `-` | `27ea2d7252ffaaf733c97e05efeca1c6cad877ec` |

## Release decision and next work

F is an integrated **review candidate**, not an instruction to deploy. A remains the least behavior-changing stage. F changes actual reconciliation state/learning, passive producers and configuration lifecycle, not just displays. The live preflight must identify exact running SHA, DB schema/transaction compatibility, actual broker account, complete working orders/position identities, fractional vs native protection, unresolved replacement/exit ownership and current config. Preserve current behavior and flags; no blanket shutdown from fractional shares. Confirm fresh read-only evidence through allowlisted normal signed-in loads only, not effectful GETs or unknown paths. Verify actual native build separately and ensure rollback preserves durable intent and receipt state. No live or deployment actions performed.

Next isolate actual PM qualification, halt, funding, numerical and risk fixes (#30–35), and #28 approved entry plan (default false, #1 contextual scope); #4 source evidence, #17/#19 source quality. Keep shadow research and pure offline models out of trading decisions. Historical losses do not establish a particular fault as cause; require repeatable net performance and real-account verification rather than calling software fixture success an edge.
