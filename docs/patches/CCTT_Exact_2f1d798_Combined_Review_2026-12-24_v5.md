# Exact-base integration review v5 — 2026-12-24 ET (twelve review artifacts)

Base commit: `2f1d7981c367a119184c48b1330cdd2105232189` (main and the remote desktop-checkpoint reference were last verified at this commit; running VPS SHA remains unverified).

This is a **review manifest**, not a deployment instruction. The T-Dot branch is not the production checkout. Do not merge the branch wholesale or enable any experimental rule.

## Tested patch sequence

| Apply order | Artifact in docs/patches | SHA-256 |
|---|---|---|
| 1 | CCTT_Daily_PnL_exact_2f1d798_v4.patch | fd0a43b0661d498db67468f83852937174fcccc4d9790f6e353ac0a42aab3ced |
| 2 | CCTT_PM_Entry_Repair_exact_2f1d798_review.patch | 616152c0313e78ab77b93540ae7a9f578d170544e19ae665a64c4fb20ccbf496 |
| 3 | CCTT_Strategy_Source_Integrity_exact_2f1d798_review.patch | 1e47cd9108d11a30de60a8088ec5ab7b7e56f13f013b340d640363a5f6fe2e51 |
| 4 | CCTT_PM_Direction_Integrity_exact_2f1d798_review.patch | 34090e2cd5d85e779c4bc8142d12b6f398c9626eff7f7bbb1bc50b77ff1d8fb0 |
| 5 | CCTT_Lottery_Risk_Evidence_exact_2f1d798_review.patch | 6cae0ea8f42d19b3b79140f98f2c2eba2348ac1ded11a2aee52bd6cae2f20bd9 |
| 6 | CCTT_Grade_A_exit_reconciliation_main_2f1d798_v4.patch | d8aecaceb55935b3bcebad03046482f63bd3e1a632f02bf807a80c3606563012 |
| 7 | CCTT_Options_Lane_Source_exact_2f1d798_review.patch | 86697ca1e695030b0720223a249e620e0a673488e331fcb84f22c2c255462638 |
| 8 | CCTT_Day2_Sequence_Evidence_exact_2f1d798_review.patch | eea1a38505d1a6bed55de73dfead5b388795888c41eabacc76e4f3aeb94be570 |
| 9 | CCTT_Ratchet_Closed_Lot_Evidence_exact_2f1d798_review.patch | 74582f86a66a239983641a7a1568b41438dcb14af1993b5c9a09c28a40609d5e |
| 10 | CCTT_Public_Outcome_Evidence_exact_2f1d798_review.patch | 33ed7c41857c64b11638ec2e2436ee7a434791a1cde380a8350e1ac8d3c65037 |
| 11 | CCTT_Public_Posted_Exit_Price_exact_2f1d798_review.patch | df2a64107c72ddb3a53ae4673c1b9c083e430a617ee4d82e27070f6642530a75 |
| 12 | CCTT_Public_Direct_Exit_Receipt_exact_2f1d798_offline_review.patch | 3bdc280c162da93c4cd3cc504587a4e07c967332fd53453af71e86c5702eaae0 |

Every patch was tested sequentially with git apply --check and git apply on an isolated clean archive of the exact release, not the diverged review branch. All twelve applied without conflict. Combined full offline backend: **1,952 passed, 14 skipped, 154 deselected, 3 expected failures, 126 subtests passed**. No frontend source changes in patches 7–12; previous identical frontend source verification: **30 suites, 243 tests, production build compiled successfully**. Frontend lockfile unchanged. The separately tested exit patch had its own earlier PostgreSQL concurrency check; the combined full run excludes PostgreSQL integration, so it does not establish combined production concurrency or broker behavior.

## Separate review decisions

- P&L: read-only bridge, unknown inputs and uncertain boundaries remain unknown. A prior regular-session receipt is still needed; the reported drawdown is not verified.
- Entry timing, independent thesis, source and direction: shadow/offline alternatives; existing production buy path and strategy authority are unchanged. Do not enable the alternatives solely because synthetic tests pass. Historic sensitivity remained unprofitable.
- Lottery risk evidence: display and source metadata corrections; malformed market fields sanitized; no new blanket halt or order rule.
- Options: explicitly offline independent lane review; preserve discovery, remove negative-move momentum credit and require valid provider receipt. Prototype views read-only. No live caller and no evidence of options-contract profitability.
- Day-2: record separate shadow sequence review from newly fetched provider packets; flag stale/missing/mismatched quotes, malformed/duplicate completed bars and extreme basis jumps. Cached summarized history without raw provider receipt remains unverified. Legacy Day-2 classification and ordinary gate/rebound exception unchanged; do not enable Day-2 automation on this evidence. Historical nine closes: 3 wins, 6 losses, −$3.03; none retained provider timestamp or exact rule version, only three retained quote age. No causal attribution.
- Grade A exit recovery: separate safety-sensitive change with previously blocked preflight. Compare current broker-side working orders/quantities against atomic retained intent and stop records, separately for whole-share supported native stops and fractional/terminal-monitored positions. Ineligibility for a native fractional stop is not an automatic all-account entry freeze. Do not substitute a different live order or cancel a working one during review.

- Closed-lot ratchet: recheck the held-position predicates at write time, and report a milestone only after acknowledgment. Depends on the Grade A locked-row adapter for the actual race guarantee. Latest historical monitor time was after the broker close in 114/137 lots; this is an evidence risk, not proof that all those instances were caused by the race. Only 8 lots passed strict timestamp/price/quantity checks, median recorded peak giveback 6.53 percentage points, not achievable MFE.
- Outcome ledger: require a closed cash-accounting-verified result with finite coherent P&L and percent; no imputed zeros. Separate actual hold timestamps from poll/submission time, financial results from entry/exit learning, flats from losses, protective profits from stop losses, and unconfirmed exit cause from a verified result. No updates to current strategy weights, orders or broker balance. 41 historical position-absent closes still count in actual realized results (net −$13.88), but that label does not establish why the losses occurred. No new economic outcome or profitability claim.

- Posted exit-price evidence: the protective receipt path can substitute a resting order limit for a missing average. The posted-history reconciler formerly updated net cash without correcting that inherited exit price. This patch replaces the old price with quantity-weighted allocated gross sell principal only when all posted principal/fee/net values reconcile; otherwise the gross price is explicitly unknown. It preserves the original estimate for audit and leaves actual net cash and position state unchanged. 11 additional regression tests cover missing/conflicting principal, multiple/partial fills and repeat reconciliation. **The direct protective and retired phase receipt paths still need separate review before deployment; this patch does not change order submission, exit quantity, direct proceeds calculation, or unposted Lottery ledger behavior.** No actual loss attribution.

- **Direct exit receipt review: not fixed in the running integration.** Three new synthetic tests reproduce the exact existing reconciliation path: a filled stop with missing average invents a $90 limit-price exit for a $100 entry; a confirmed 0.4-share partial reduces the expected one-share lot to 0.6 but the earlier portfolio snapshot overwrites it back to 1.0; an impossible 2-share fill for a 1-share stop closes the lot and credits excess proceeds. None is asserted to have occurred in the real account. The three tests are strict expected failures until integration is repaired, not passed tests. The new pure offline receipt replay has 23 passing tests: binding exact order identity and requested quantity; preserving accepted cumulative quantity while separating unknown gross/actual posted net; recognizing terminal conflicts, replacement/partial/replay, conflicting averages, mismatched snapshots; never permits an order or releases an exit intent. It has **no runtime caller**. Do not integrate or deploy this prototype as an exit engine. A production repair requires real receipt schema and isolated lot ownership verification, atomic compare-and-set/retry, a fresh per-position quantity check on conflicting snapshots, and separate Lottery ledger reconciliation; no blanket entry freeze.

## Outstanding prerequisites

1. Obtain authorized read-only actual broker/terminal evidence and verify running release SHA and service/database/monitor status. No assumption that a branch equals deployment.
2. Reconcile a retained same-account opening/closing session (cash flows, marks and broker receipt times) and actual Dec23 fills. Confirm all scope and timestamps; no assumption that a successful different session explains the user's loss.
3. Resolve the three strict expected-failure direct-receipt integration regressions, including quantity overwrite and impossible overfill, plus direct protective receipt price provenance and provisional proceeds/lottery handling before trusting intraday exit-price diagnostics; validate quantity reconciliation independently from price. Confirm current exit ownership, unresolved/ambiguous receipts, partials, per-position protection capabilities, and session-aware exit retry under actual Public eligibility. No real test trades.
4. Assess the normal/shortened calendar (Dec24 regular equity close 13:00 ET, extended 17:00 ET, Dec25 closed) and exact stop/monitor coverage from authorized evidence, not repository code alone.
5. Review source/PM evidence candidates on untouched chronological cases, with discovery and fill retention and net outcomes. Research mode is not a release authorization.
6. Obtain the user's explicit decision on any actual release. No VPS deployment or live settings/order changes were made by these review checks.
