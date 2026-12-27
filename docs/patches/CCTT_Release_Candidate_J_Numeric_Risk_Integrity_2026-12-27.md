# Candidate J — numeric qualification and fallback risk credit (2026-12-27)

Review-only reconstruction. Start with [candidate I](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/1b70b75d7610a355c48d3762139312643feb6ff4/docs/patches/CCTT_Release_Candidate_I_Label_Halt_Integrity_2026-12-27.md), apply only [CCTT_Candidate_J_Numeric_Risk_Integration.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/e2912552955909aebe9e5cb352df5aedd83d45fc/docs/patches/CCTT_Candidate_J_Numeric_Risk_Integration.patch), SHA256 26b2497c3f44da9d96b1bd6ce30f79892c2d3e6f0b8a3c8109fa19d27d1278b0, blob 720c6842abe9194b15ca686534faf8672f9c43c9. This adapts #33/#35 onto I instead of forcing original context. Do not also apply originals. 62/73 staged review artifacts included; 11 remaining are optional, shadow or offline context: 2,3,6,7,14,18,20–24. Main V4 already included.

| # | Original | SHA256 | Git blob |
|---|---|---|---|
| 33 | `CCTT_PM_Numeric_Qualification_Integrity_after_exact_e1912bf.patch` | `2467061289edc4b14a2e9cce3416bb2388d347b1c18a43383f42bd4d768b144c` | `c4d6cedd804c13a04c107b5613180115c7ae1d7e` |
| 35 | `CCTT_PM_Fallback_Risk_Credit_after_exact_e1912bf.patch` | `4455bd9324e2b0d748ebd233ad9e34c77145bcaf480a6c61edc82dc184885b01` | `36d2b9db4168acb0c9484eb95b8e431385570184` |

## Explicit adaptation
Both immutable source patches verified. Six old-context mismatches: PM scoring and result receipt omit optional regime-anchor observation; fallback native-risk basis warnings added at existing PM action path; screener preserves source numeric inputs and distinguishes defaults without strict-source mode; Lottery adapter uses original invalid native score or current score rather than strict scoring copy; scanner preserves fallback provenance without optional learning_score_basis field. All other present hunks applied by unique exact old-text match. No extra optional modules or scoring thresholds introduced. Adapted patch independently replays from I with zero fuzz; all ten paths byte-identical.

## Repairs
- NaN, infinity, booleans and malformed numeric input can no longer become positive PM points or invalid entry geometry/risk into actionable allocation. Missing optional inputs retain legacy unverified handling, not wholesale shutdown; explicit malformed risk/plan blocks that entry. Derived nonfinite allocations are suppressed. Original entry-plan gate remains default disabled.
- Deterministic fallback analyst previously rewarded a higher adverse risk score with positive analyst credit. A synthetic high-risk candidate crossed the buy threshold while low risk was WATCH; baseline mock broker submitted HIGH and VALID. Corrected mock submits VALID only, preserving valid signal and squeeze contribution, cached model analysis, and existing PM risk weighting. Native Core additive 0–8 risk is not comparable to specialist 0–100 risk; source coverage recorded, no unvalidated normalization. No real broker call or proof of historic loss cause.

## Evidence
I baseline: 67 failures, 5 passes against original two regression files. J: **72 focused passes; 2,613 backend passed, 14 skipped, 154 deselected, 126 subtests passed** under offline mocks/pure tests (execution disabled; controlled ordinary-session clock). All 180 I prior result blobs verified. 185 cumulative paths, 178 equal full canonical. Six main existing blobs verified remotely, four absent paths verified. Frontend unchanged; G's 603 tests and optimized build are previous evidence, not rerun. No live requests, settings, orders, or deployment.

| Main | I | J | Full canonical | Path |
|---|---|---|---|---|
| `05891148244adfb349b066e7a467680ef5d69b41` | `05891148244adfb349b066e7a467680ef5d69b41` | `e6080b67098723729da5997a3ff645672fecba5a` | `e6080b67098723729da5997a3ff645672fecba5a` | `backend/services/claude_service.py` |
| `-` | `139352599d08820bd82fd014de2f729e3f8fab6b` | `71b617c884d65da0c50aaa7c6753536c191b76b3` | `71b617c884d65da0c50aaa7c6753536c191b76b3` | `backend/services/pm_entry_reprice.py` |
| `-` | `-` | `6b6bea61549c8e48b1e1552523ca425237dff6c0` | `6b6bea61549c8e48b1e1552523ca425237dff6c0` | `backend/services/pm_numeric_evidence.py` |
| `5f88d19a7cfc569a0c847432f716957dcfdcbb1a` | `c9cec2e14cdc7fb30c4e03ae49935bc6a29fd2de` | `dd4868fc6f889e27636470a24302a49a80d06e46` | `5456a1435802081ada61039b55111eff7e296e17` | `backend/services/portfolio_manager.py` |
| `a28673bda4c9d8ac86528276e705c2fcf9d16333` | `a28673bda4c9d8ac86528276e705c2fcf9d16333` | `0164a539818eef8cf7493a9bd70230af02b2341f` | `0164a539818eef8cf7493a9bd70230af02b2341f` | `backend/services/rebound_entry_policy.py` |
| `dc09649833e63607cc1ee99afffbcadb7295f822` | `57392c3cf12d795a7f9cfa58c807280002f9e635` | `5bb018115c2afb1368ad55bdf4e55eac57b53d5f` | `6ceb1004a49d5026603f018ad33769b578069b9a` | `backend/services/risk_target.py` |
| `e210cb02734f8d79ed83469a2cb38177f461123b` | `a2ee2b98d616f36c4e9aa749324a3951089e3d5f` | `81da69792cdbd5004fb33b5971032c8b2c4ccc5a` | `4c49ac91a477fd2aa8d80206716d2db0832b6823` | `backend/services/scanner.py` |
| `0535b04e7fee494c1ec4dd729efc992f70f816f0` | `96d748ce9a00dcbb8f4122f1518bccf86393e846` | `25af618865658b44d96b463743d9a34b896bc025` | `deec56a4d525b775bbaf0cbc7528da5096c3a916` | `backend/services/strategy_screeners.py` |
| `-` | `-` | `ea1cbcbe41978bc70423890158c1d994da1e990d` | `ea1cbcbe41978bc70423890158c1d994da1e990d` | `backend/tests/test_pm_numeric_integrity.py` |
| `-` | `-` | `a36c1c2ca1dc86f6e8c3fc507a3c373149e56253` | `a36c1c2ca1dc86f6e8c3fc507a3c373149e56253` | `backend/tests/test_pm_risk_credit.py` |

## Release decision
J completes the currently catalogued active scoring and operational repairs while leaving the remaining optional/shadow/offline context out. Review the exact 62-stage reconstruction against canonical 73 before release, explicitly inventory disabled feature flags and real producer cadence, and prefer a narrow verified release sequence if live gate evidence is incomplete. The historical scorecard still does not prove profit. Verify deployed SHA, broker/exit state, database and configuration compatibility, provider receipts, rollback and secure operator context. Do not deploy or enable optional flags based on offline tests alone. No main or VPS changes.
