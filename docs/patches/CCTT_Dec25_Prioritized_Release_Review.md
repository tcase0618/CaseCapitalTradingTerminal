# CCTT — release decision packet (2026-12-25)

**Recommendation: review the narrow account-identity reporting repair first. Do not merge or deploy the whole stack as a single trading change.** This is an offline engineering result, not authorization to trade, restart, deploy, or alter broker settings.

## What is actually verified

- Exact GitHub main: `e1912bf355d35ea90cb60c1aa492509fa64229f4` (daily P&L V4 already present).
- Reported deployment checkpoint: `2f1d7981c367a119184c48b1330cdd2105232189`. No independent VPS runtime verification on this run.
- Immutable patch source: `a240ca9e14dc9b903034504158d524146cd7c754`; canonical ordered manifest: [24-artifact review](./CCTT_Exact_e1912bf_Combined_Review_2026-12-24_v2.md).
- T-Dot manifest before this decision packet: `75ac1adb30754d247a4d67cd02035545b5b91756`.
- Re-read all **24 remote artifact blob identities**, checked each local SHA-256 and Git blob, and independently checked **35 existing base files** against exact-main remote blob identities. Applied all patches in canonical order to the preserved exact-main archive; **77 changed files byte-identical** to the previously tested stack.
- Reconstructed backend: **2,144 passed / 14 skipped / 154 deselected / 126 subtests passed**, using the canonical offline controlled-session fixture. No broker calls or live execution enabled.
- Separate exact-main + artifact 13 only: **1,729 passed / 14 skipped / 153 deselected / 126 subtests passed**. This is a genuine tested subset, not a claim that any arbitrary subset is safe.
- Fresh combined frontend run: **243 passed across 30 suites**, optimized production build completed using existing installed dependencies. Artifact 13 alone changes no frontend source.

## Release sequence

| Priority | Scope | Decision |
|---|---|---|
| 1 | V4 accounting panel already on main + **artifact 13 alone** | Independent reporting-only review candidate. Existing request-account fingerprint is not proof of returned account identity. Missing identity remains provisional, conflict cannot show reconciled P&L. No new broker reads, quantity, stop, price, or routing change. Never mistake this for a trading performance repair. |
| 2 | Exit/reconciliation stack **5, 8, 9, 10, 15, 16**, with shared-context/evidence dependencies verified in order | Real offline repair of execution and accounting state, but live account/position/receipt proof required before release. Do not cherry-pick the last integration diff or silently enable the pure planners. |
| 3 | Data/source integrity **4, 17, 19** | Actual parser/scoring-input correctness fixes; review effects on discovery volume, source coverage and unknown-state handling. Do not equate data repairs with profitable strategy. |
| 4 | Entry/strategy experiments **1, 2, 3, 6, 7, 14, 18, 20–24** | Keep shadow/offline. Candidate thresholds and input sensitivities are not validated trading rules. Preserve broad discovery and independent lanes. |
| 5 | Receipt/reconciliation pure helpers **11, 12** | Fixture/model reference only. Helper 12 imports helper 11. Neither is a live order or ledger writer in this stack. |

### Classification of all 24 artifacts

“Behavior repair” means it changes incumbent runtime behavior in the reconstructed source, not that the change is approved for production. “Evidence” means accounting/reporting/learning eligibility; it may affect what is displayed or learned but is not a new buy rule.

| # | Artifact short name | Class | Scope / dependencies |
|---:|---|---|---|
| 1 | PM entry repair | Shadow + optional offline | Records repricing against final quote and frozen original plan; separate thesis evaluation opt-in only. Shared PM/public files later touched by 5,9,13,15,16,20–24. No new execution veto. |
| 2 | Strategy source integrity | Offline option | Strict source contracts for entry bands, target provenance, risk and runner/catalyst evidence; default legacy routing preserved. Helper used by later review modules. |
| 3 | PM direction integrity | Pure offline evaluator | Projects direction/unknown evidence; not wired as an active approval rule. |
| 4 | Lottery risk evidence | Behavior + display | Malformed numeric evidence, unavailable halt feed, float/local dilution labels; changes input/scanner handling. Related files in 7. Additional strict risk evaluator remains offline. |
| 5 | Grade A exit reconciliation | Behavior (safety-sensitive) | Durable exact-order recovery, bounded retry, monotonic stop and CAS/intent state. Shared public execution file with 1,9,13,15,16. |
| 6 | Options lane source | Offline option | Contract/source separation; no new active route. Shared specialist screener context with 2,22,23. |
| 7 | Day2 sequence evidence | Shadow capture | Existing bars and quote receipt only; unknown retained cache remains unknown; no changed legacy qualification or provider calls. Shared Lottery file with 4. |
| 8 | Ratchet closed-lot evidence | Behavior (safety-sensitive) | Revalidates OPEN lot at write; prevents stale updates to already closed lots. |
| 9 | Public outcome evidence | Accounting/learning | Posted cash and uniquely supported outcomes separated from position-absence or unverified exits; restricts learning attribution. Shared public execution context after 1,5. |
| 10 | Posted exit price | Accounting | Uses posted gross principal and fees as separate quantities, no inferred execution averages. Shared accounting context with 16. |
| 11 | Direct exit receipt review | Pure offline model | Cumulative receipt/quantity/price replay. No direct runtime integration. |
| 12 | Protective reconciliation planner | Pure offline model | Imports 11; exact account and lot binding + fresh after-receipt snapshot required before a hypothetical write plan. Unintegrated. |
| 13 | Daily P&L account identity | Reporting | Independently applies to exact-main V4, full independent test passed. No extra broker reads/order behavior. |
| 14 | Shadow signal integrity | Shadow reporting | Reject malformed/direction-conflicted/unknown label evidence from shadow calibration; no active selection change. |
| 15 | Integrated exit receipt | Behavior (safety-sensitive) | Reconciles direct protective/emergency and partial-phase fills without invented averages or stale quantity overwrite. Integrated against prior exit/accounting/context changes, including 5,9,13 and test coverage from 11. Three original strict xfails now pass. |
| 16 | Exit timestamp provenance | Accounting/learning | Separates actual broker execution time from poll time; unknown timestamps do not invalidate known cash/quantity; requires posted cash for learning hold interval. Shared files with 9,10,15. |
| 17 | Government novelty | Behavior (data source) | Prior awards include sub-threshold rows; exact recipient/award identity, complete-page status, date checks. No extra requests. |
| 18 | Contract surge | Shadow source comparison | Comparable returned award floors/windows/deduplication; explicit incompleteness. Uses 17 provider context; no changed legacy signals/targets. |
| 19 | Insider purchase source | Behavior (data source) | Explicit P-code positive reported purchases, valid dates/ticker and economic-row dedup; no extra calls. No verified venue, ownership or publication timing claim. |
| 20 | PM regime anchor | Shadow | Reports original regime action and neutral-anchor sensitivity; no portfolio action change. PM context after 1. |
| 21 | PM target basis | Shadow | Distinguishes heuristic/assumed revenue target and reported consensus; zero-R:R-credit sensitivity, no replacement target. Context after 19,20. |
| 22 | Learning score basis | Shadow | Incumbent read provenance, repeated labels/bonus keys, default and ambiguous weights. Context after 2,6,19–21. |
| 23 | Trade score basis | Shadow | Heterogeneous native score origin, matched/ambiguous donors and shared source credits. Context after 2,6,19–22. |
| 24 | Case confidence basis | Shadow | Missing/alternate/stale quote-age and dilution coverage, native heuristic confidence, duplicate/undersampled learning segment and cap report. Context after 20–23. |

Count: **6 behavior repairs; 4 accounting/reporting repairs; 11 shadow/optional experiments; 3 pure offline models**. Some contain additional evidence fields. Shared-file context is not proof of a functional dependency; the only independently verified subset here is #13. Rebuild the full stack in the exact order for integration review.

## Portfolio-wide safety review

- The exact-main source already has a calendar-aware CORE/EXTENDED/24-hour/CLOSED/UNKNOWN classifier with early-close handling. Do not reintroduce the obsolete all-non-core-is-overnight classifier.
- Current code uses whole-share broker-native stops and distinguishes verified monitored exits. Fractions cannot be represented as a fully protected native stop. In non-core sessions the current exit-shape logic reduces only the eligible whole-share quantity and reports the residual; a pure fractional exit requires supported session/shape. An unverified monitored mark is not protection. The existing reconciliation health distinguishes known stale monitored exits from unresolved protection and states that fresh new entries have their own checks. Do not add a blanket block merely because a fractional remainder exists. Do not remove genuine safety checks when an order or holding is unresolved.
- Actual broker support, session permissions, trade eligibility and fee policy still need a current authorized preflight. Static source is not proof of account entitlement. Do not replace a broker stop with an untested synthetic guarantee.
- The release-critical unknowns remain: current deployed SHA, same-account/lot bound position snapshot, exact original/replacement-order ownership and working quantity, terminal states for ambiguous orders, fresh after-receipt reconciliation, and rollback plan. Cross-collection phase/state atomicity is not proven. No generated live order or broker request is needed to conduct the offline code review.

## Proposed Codex review steps (not an instruction to deploy)

1. Check actual deployed commit and repository status using already-authorized operator access, when explicitly authorized. Do not assume the older checkpoint is still live.
2. On a clean exact-main checkout, verify #13 hash in the manifest; apply only #13, run the narrowed review tests and compare the reporting surface. Ensure old snapshots remain provisional and conflict does not falsely reconcile. Treat V4 already on main as base; do not apply V4 twice.
3. Separate the full exit stack and test against authorized retained actual receipts and synthetic partial/duplicate/late/cancelled cases. Validate per-holding supported whole/fractional behavior, exact broker order identity, full working quantity, stop floor, actual fill average and after-fill position. Confirm exit and reconciliation safety independently of buy authority.
4. Leave scoring experiments as observation only. Audit by existing strategies and original decisions, with discovery counts, winners retained, loser rate, net after costs and drawdown on unseen data. Do not tune selection from only closed trades or promise a 5:1 ratio.
5. Return an exact reviewed release candidate, blocking checks and explicit deployment decision separately. No main merge or VPS deployment is included in this packet.

## 03:00 ET follow-up: protection analytics (#25)

- A historical filled/closed row carrying a saved order ID and SUBMITTED status could produce **100% protection_coverage_pct**, even without a currently working stop. The same analytics implementation exists on exact main. No checked-in frontend client of those fields was found; API consumers still need compatibility review.
- Artifact 25 explicitly names the historical stored-submission rate, withholds the ambiguous old fields, and reports recent saved native/monitored/open-lot classifications separately. A missing, stale, raced, capped or inconsistent ledger returns unknown. It never presents this as current account-bound coverage. No new broker reads or changes to order decisions.
- Immutable revised 25-artifact source `73df150c4ec9b38c1045428f2d1ffc12d05f65f5`, updated canonical manifest commit `9b185580256570e80ea1f06ec3c216c3a7435911`. Full backend **2,156 passed / 14 skipped / 154 deselected / 126 subtests passed**. No frontend source changed. Twelve new tests; isolated application to prior combined stack matches the tested files.
- **Important subset test:** exact-main + #13 + #25 passed 1,740 and failed one new below-stop-floor test because original main's native-stop classifier lacks the earlier exit-stack floor/pending checks. Do not present #25 as independently release-ready. #13 remains the narrow independent candidate, and #25 belongs with the verified exit stack (#5 supplies the stricter classifier). Revised counts: six behavior, five accounting/reporting, eleven shadow/optional, three offline. No deployment or live verification.

## 04:00 ET follow-up: actual saved protection cards (#26)

- Confirmed in the UI path shared by Command Center, Portfolio Manager and Trade Floor: a saved stop could be reported as observed using original rather than remaining quantity, an older/lower stop, or an unbound local account row. A different position's aggregate monitor count could mask an ineligible fraction. Nineteen baseline regression cases failed.
- The reporting-only repair displays account/lot-bound saved evidence, actual remaining native quantity, stricter stop floor, replacement/receipt/session ambiguity, and per-lot eligible fresh monitor evidence. Fractions are not blanket rejected: a fractional holding with a valid CORE monitored exit stays separately labeled; outside an eligible session the card shows unresolved coverage, not a native stop. No change to buys, exits, account settings or broker requests. Old endpoint response to new UI is unverified.
- **Improved narrow candidate: exact main + #13 + #26 (exclude #25).** Independently applied; 1,753 backend passed/14 skipped/153 deselected/126 subtests, 244 frontend tests across 30 suites and optimized production build passed. This is an actual separate tested read-only reporting package, not a live release. #25 still depends on the prior exit-stack stricter classifier.
- Full 26-artifact stack: 2,180 backend and 246 frontend tests passed, optimized build compiled. 24 new backend tests, three new frontend tests; exact changed files reproduced. Immutable artifact source `cf189b1e7c5d3e445e1085c362abec6b635a5902`, updated manifest commit `c031e8880219c4a83ffdb5074436dc8c1eeba70e`. Revised counts: six behavior, six accounting/reporting, eleven shadow/optional, three offline. Recommend reviewing the narrow pair as one package; no main merge, deployment or account verification has occurred.

## 05:00 ET follow-up: raw portfolio membership (#27)

- Confirmed that the incumbent Public normalizer could discard a missing-symbol position or malformed order, retain conflicting/invalid quantity evidence, and present its normalized count as the received book count. Twenty-six new cases failed against the prior stack. The reporting path now preserves counts/issue codes (no raw account identifiers or order IDs in the metadata), quarantines conflicting aliases, duplicate IDs/symbols, missing or conflicting quantities, explicit continuation/truncation, and mismatches between the receipt and saved lists. This establishes internal consistency of the received arrays, not independently verified completeness of the broker account.
- P&L preserves separately observed account equity, but missing position membership withholds open-P&L and residual; unknown orders withhold protection. Prior snapshots without raw provenance remain provisional. Protection card, Command Center and Quality indicate missing membership and withhold full book totals, rather than suggesting zero. Incomplete book export is disabled. Legacy execution input fields, adapter success criteria, quality gate state and order behavior are unchanged. No extra broker reads.
- **Updated narrow reporting candidate: exact main + #13 + #26 + #27 (exclude #25).** Independently applied and verified: 1,783 backend tests passed, 14 skipped, 153 deselected, 126 subtests; 246 frontend tests across 30 suites and optimized build compiled. Full stack 2,210 backend and 248 frontend tests passed; optimized build compiled. Thirty new backend and two new frontend tests; existing scope/receipt tests retained with explicit provenance or provisional expectations.
- Immutable source `23ac75359e19ca43f9638e6ac93861016a4d9f76`, manifest commit `f2f4a4d7e7308ed78f0f253451db44f674024935`. Revised count: six behavior, seven accounting/reporting, eleven shadow/optional, three offline. Prioritize this tested narrow reporting package; actual trading improvements and live release remain separate.

## 06:00 ET follow-up: actual entry-plan enforcement candidate (#28)

- A stable pair of Public quotes could send a BUY limit above the ceiling of an explicit PM-approved band, at/above the original structural target, or despite the original frozen PM rules no longer supporting the action. Existing #1 only recorded that contradiction. Three baseline mock-order regressions failed, then passed. Candidate independently enforces only known contradictions with PUBLIC_PM_ENTRY_PLAN_ENFORCEMENT=true (default false). Defers for fresh PM before the order claim, never upgrades or resizes a decision; no automatic reprice, no new calls or changes to sell/exit or discovery. Missing legacy evidence remains unknown, not a blanket veto; no invented price ceiling or proxy target guarantee. Existing fallback requires exactly the same revalidated limit.
- **Separate narrow trading-path candidate: exact main + #1 + #28** independently applied cleanly: 1,789 backend tests passed, 14 skipped, 153 deselected, 126 subtests. Full ordered 28-artifact stack 2,228 backend passed; unchanged frontend from verified #27 (248 tests / 30 suites, build compiled). This is opt-in, not a current production setting. No main merge or VPS action.
- Historical reality check: of 137 closed lots, 90 had exact action and usable nonproxy geometry, zero filled at/above target. Geometry worsened for 44 (25W:19L, -$0.41). Prior hypothetical profile replay deferred zero of 77 measurable balanced/aggressive lots, 2 of 61 conservative (1W:1L) and 3 of 26 risk-off (1W:2L). Entry bands, final quotes, original rules missing, so no claim of saved loss or increased profitability. Prioritize as contract correctness, not proven edge; preserve opportunity volume and retain rejection evidence for a future forward validation.
- Immutable source `ed0ffee4de385c7db6d8308cfc5b7c2157411731`, manifest commit `1bf389b608d63699bfec72efaba800ca19d1fc80`. Revised totals: six previously active behavior candidates, seven reporting, twelve shadow/optional (including this opt-in implementation), three offline. Read-only reporting package #13+#26+#27 remains independently verified; do not combine all changes for one unreviewed VPS release.

## 07:00 ET follow-up: Command Center risk identity (#29)

- Reproduced the same-symbol cross-broker defect: a Public position inherited the legacy Alpaca stop/distance and even missing value/quantity fields. A missing Public list could show Alpaca holdings. Fixed the actual heat builder and export; Public rows never borrow Alpaca fields. Native, monitored, last trade, breach, partial and CORE-only saved observations are distinctly labeled. No invented distance or healthy risk level for unknown protection. Existing card shares the display read. Opaque snapshot-local binding in the two saved endpoints ties matched account and exact receipt arrays/timestamp; UI requires matching token, observed time, consistent membership, unique symbol, quantity and freshness; wrong/missing/old endpoints or partial evidence remain unverified. No new broker read, account ID disclosure or order behavior changes.
- 17 frontend and two backend baseline regressions fail before; 21 additional frontend and two additional backend tests pass. **Narrow exact-main + #13 + #26 + #27 + #29: 1,785 backend passed, 14 skipped, 153 deselected, 126 subtests; 267 frontend across 30 suites, optimized build succeeds.** Full 29-artifact stack: 2,230 backend, 269 frontend, optimized build succeeds. Both saved endpoints and frontend must move together to show bound data; mixed versions remain unknown. Exact patch replay byte matched. No live account or VPS claim.
- Immutable source `7c9bfc1bc6ffdce92f297ddfe60112209c23ed99`, manifest commit `15f048c4e3671b75d03e2b8d019a93d3e4abb22a`. Revised count six behavior, eight reporting, twelve optional/shadow, three offline. Keep reporting release separate from entry-rule candidate (#1+#28), and from exit changes. This addresses visibility, not profitability.
