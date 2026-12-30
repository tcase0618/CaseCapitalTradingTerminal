# CCTT J+98 — retained spread evidence and scanner novelty efficiency

Review-only patch derived from exact independently verified J97. No live provider/broker calls, order placement, VPS deployment, restart, settings or main merge. Apply only to exact prior review stack, not bare main. No strategy threshold, candidate selection, execution authority or original saved-record rewrite.

## Retained options spread display
J97 fixed construction, but old or malformed spread estimates could still enter Claude context, Telegram and the Scanner/Ticker pages as valid payoffs. Reproduced J97 long February 3 2027 / short March 30 2027 incorrectly presented February expiration and a priced vertical. J98 validates the explicit MIDPOINT_RESEARCH_ONLY discriminator, exact OCC root/right/expiry/strike, matching wrapper ticker/direction, two positive non-crossed bid/ask pairs, coherent positive debit below width, and all recorded midpoint arithmetic. Historical receipt does not establish fresh executable quote. When unsupported, omit payoff and label unavailable evidence, preserve independent single-leg details and raw retained rows. No routing edits.
 
| Controlled retained receipts | Before | After |
|---|---:|---:|
| 84 valid research spreads priced | 84 | 84 |
| 84 mixed spreads priced | 84 | 42 |
| Invalid prices shown in mixed | 42 | 0 |
| Claude context 84 valid median | 0.258 ms | 1.330 ms |
| Telegram render 84 valid median | 0.306 ms | 1.219 ms |

Necessary evidence-validation overhead, not speedup. 61 controlled repetitions; p95/p99 valid Claude .715/3.435→4.157/7.658 ms, Telegram 1.030/2.300→2.753/6.818 ms. Frontend new dedicated helper with JavaScript implementation of equivalent Python rounding; 2,000 generated call/put and tampered cases exact status parity vs backend, including fractional strikes, near cutoffs. Five page regressions failed on J97, now corrected, including independent leg retention. 55 backend new regressions failed on J97, repaired pass; 267 targeted related tests. No current distribution or actual losses inferred.

## Scanner novelty
Actual retained /scan/tabs endpoint reuses request-local parsed timestamp and source-scope work; previous scan chosen in one pass. Preserves equal UTC clock ordering, malformed and unknown paths, current/previous scope, object identity, discovery and independent options. Full differential: 1,209 cases (30,627 history rows) plus 144 malformed lottery cases, 17 actual complete mocked endpoint comparisons exactly equal; 58 targeted tests. Current endpoint fetches only two history rows (large helper workloads not whole scan).
 
| Workload | J97 p50 | J98 p50 |
|---|---:|---:|
| Actual mocked retained route, 84 current candidates / 42 prior / 2 history rows | 0.163 ms | 0.151 ms |
| Timestamp parses in matched route | 32 | 4 |
| Standalone helper, 84 history rows | 0.056 ms | 0.032 ms |
| Standalone helper, 5,411 history rows | 7.508 ms | 3.866 ms |
| Standalone helper, 50,000 history rows | 30.011 ms | 19.130 ms |

Actual endpoint p95 1.075→0.989 ms; three 201-invocation runs per version. Timing noisy; parser count deterministic. No verified live scan duration or scan-to-fill speed. Changes passive retained display only; no new order authority.

## Exact review stack
Patch CCTT_Retained_Spread_Display_and_Scanner_Novelty.patch
SHA256 7f761d6ab2c2cded495415f37ae0a2073377d4c4e5ef80f3d8e8f3f9032ea9a3
Git blob 352b469647f1d0980601aa0a4e2cde0f699b47e1
13 changed paths; 432 cumulative-path manifest SHA256 2c95299fc815acd417d9cd46b880bedd7956f960d368701febbcae4fdea9bb0d; 890 filtered source manifest SHA256 7f622bfe7b12032e9f13cdcd3199d82e2788fbae9aceede9a7ce95d242b1ea11. Independently reconstructed exactly from J97 with git apply.

## Final integrated verification
5,229 backend passed, 15 skipped, 154 deselected, 128 subtests passed; 808 frontend tests across 42 suites; optimized production build completed. Rechecked exact 890-file source manifest after tests/build. Immutable T-Dot patch commit 62b24d54c854cf392ccb06f5985f4c53fc0fae40 content and blob verified. Main unchanged; no VPS/runtime verification or production action.
