# Candidate I — PM label and Lottery source-halt integrity (2026-12-27)

Review only. Rebuild exact [candidate H](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/483dfa912fb9419525219ba636e017eed38b4b1f/docs/patches/CCTT_Release_Candidate_H_Catalyst_Source_Integrity_2026-12-27.md), then apply **only** [CCTT_Candidate_I_Label_Halt_Integration.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/5c8b9a232cf991023ab5cf5e0ef55678afb90795/docs/patches/CCTT_Candidate_I_Label_Halt_Integration.patch). SHA256 fc0a34607cee1949a894c945db8dd000b9fe792231d9ea59e8ba6f20b0752e20, blob f315b217faccd98fe94afadf568a421684c155e3. This is an explicit semantic adaptation of #30/#31, not the original byte-identical patches. Do not also apply originals. 60/73 implemented in staged review, 13 remaining (2,3,6,7,14,18,20–24,33,35). Main V4 already included; no deployment.

## Sources and adaptation
| # | Original | SHA256 | Git blob |
|---|---|---|---|
| 30 | `CCTT_PM_Label_Qualification_Integrity_after_exact_e1912bf.patch` | `ca618e4e115854440e70b30cd0a8f6b7cd05b26c67ea96a5b4d520d16ac95448` | `6deea2ce0d54c7ced7ca029f0d753e2d8ae0d9a4` |
| 31 | `CCTT_Lottery_Halt_Qualification_after_exact_e1912bf.patch` | `6d9024b6859e8ea537d98aaa6f5ef47c9c9c77dacc5d8b4d8cdfbd013e5e27ef` | `68367822a63c2e3afd12558fe85174bafdf104e6` |

Original immutable blobs verified against canonical manifest. Seven context mismatches are resolved explicitly in strategy_screeners: no learning_score_basis field; no strict_source_contracts signature or scoring branch; normalized raw source and group provenance passed directly to existing _base_row; options merge uses existing ticker key, not offline lane key; halt assessment inserted in existing base row and returned result. All remaining present hunks use unique exact old-context matching. Omit #30 edit to absent case_confidence_basis.py (optional #24 not imported); no source integrity, learning, or other shadow module introduced. No forced/fuzzy patch applied. The new combined delta independently applies to H with zero fuzz and all nine paths match byte for byte.

## Corrected behavior
- A scalar label string, false/truthy non-boolean map flag, malformed item, or duplicate group must not become multiple confirmations. Explicit empty evidence does not resurrect old labels. Valid inputs and positive qualifying fixtures are preserved.
- A Lottery candidate already reported halted must not bypass that source veto through low-tier confluence or old cached strategy rows. Keep the finding visible for research; exclude contradicted thesis, not unrelated names. Unknown is not a verified clear; actual execution-time halt gate is separate. No global freeze or new scoring thresholds.
- Day2 optional live gate remains disabled by default. No new providers, orders, or live requests. No proof these defects caused historical losses.

## Verification
H baseline against unchanged two original regression files: 29 fail, 2 pass. I: **31 focused pass; 2,541 backend passed, 14 skipped, 154 deselected, 126 subtests passed** under offline mocked/pure tests (execution disabled, ordinary-session controlled test clock). All 175 H prior blobs verified; 180 cumulative paths, 172 equal full canonical. Five existing exact-main remote blobs and four absent paths confirmed. Frontend unchanged; prior G 603 frontend tests, optimized build and all-workspace fixture results not rerun here. No live provider or broker verification.

| Main | H | I | Full canonical | Path |
|---|---|---|---|---|
| `a1b8384a92fff6c4237fd89e5c1a076729512a16` | `896cceea5268799910dfe9680c135c89e33fab48` | `47e8153846f3f2f0d0123f4267ca9760aac48328` | `7d601e1d9037c31ab9ef2b985c0d66f6bdaa885c` | `backend/services/lottery.py` |
| `-` | `b6cad6d9b5033103f2f40d20285156f9a17cd346` | `d5aedf7fd32e80acf0da2dd3eebe77cf185de657` | `d5aedf7fd32e80acf0da2dd3eebe77cf185de657` | `backend/services/lottery_risk_evidence.py` |
| `5f88d19a7cfc569a0c847432f716957dcfdcbb1a` | `d618c2b737eb926e9286b177cf11c4555ff957c0` | `c9cec2e14cdc7fb30c4e03ae49935bc6a29fd2de` | `5456a1435802081ada61039b55111eff7e296e17` | `backend/services/portfolio_manager.py` |
| `f5c478ed6e8d50eecf57b97b83e723ab844da6bb` | `568717a6dd5d011cea3e41b66d0f7e5656307a09` | `d5c6a267a413c6f5344acfc8dfdb3287789219bc` | `d5c6a267a413c6f5344acfc8dfdb3287789219bc` | `backend/services/public_execution.py` |
| `-` | `-` | `1a71f19fe90d0f4253f690f568ac7886862a2492` | `1a71f19fe90d0f4253f690f568ac7886862a2492` | `backend/services/signal_labels.py` |
| `af803a74ad885ad681dc36f53e7c7894bc3272e1` | `af803a74ad885ad681dc36f53e7c7894bc3272e1` | `8d4523f5474705870928b145ff881224150fe8d5` | `289b137fe4286364f8e273bfaffbe7a2ccf35632` | `backend/services/strategy_ideology.py` |
| `0535b04e7fee494c1ec4dd729efc992f70f816f0` | `0535b04e7fee494c1ec4dd729efc992f70f816f0` | `96d748ce9a00dcbb8f4122f1518bccf86393e846` | `deec56a4d525b775bbaf0cbc7528da5096c3a916` | `backend/services/strategy_screeners.py` |
| `-` | `-` | `ea02ee945213a13f572c06bc86af26b453be6085` | `ea02ee945213a13f572c06bc86af26b453be6085` | `backend/tests/test_lottery_halt_qualification.py` |
| `-` | `-` | `062ce4cce6cc8063832c44c205ef389d8b4a1112` | `062ce4cce6cc8063832c44c205ef389d8b4a1112` | `backend/tests/test_pm_label_integrity.py` |

## Integration and release conditions
Do not force #33/#35; adapt against I, separately verify numeric inputs and fallback risk-credit behavior with their original test contracts. Optional shadow/context modules remain excluded and disabled. Verify actual deployed SHA, broker book and protective-order state, provider receipts, database/config compatibility and rollback before any release. No main or VPS change. Candidate I is review evidence, not a trading edge or live authorization.
