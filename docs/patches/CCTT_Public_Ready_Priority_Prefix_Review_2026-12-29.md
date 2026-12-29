# CCTT J+73 — Stage 8 original-priority quote recovery, 2026-12-29

Review-only after exact J72. No production changes, live orders, or claim of faster actual fills.

## Defect and repair
Previously, the initial Public quote batch waited for every symbol's bounded retries and extra wide-spread recheck before the first PM-approved row could reach its final quote. An unrelated lower-priority wide market could delay an otherwise executable first row by the entire recovery interval.

Expose an initial partial receipt only when at least one symbol is resolved and another unresolved. Keep the same raw bid/ask/provider timestamps, attempt limits (1–3 ordinary attempts, optional extra spread recheck), per-request deadlines, failure handling and exact-symbol validation. No background network work across the yield. Process only the already-resolved prefix in the original PM row order, including every existing authority, stop, target, held/working order, cash, final Public quote, drift, entry plan, intent, preflight and dispatch gate. Before the first unresolved row, complete the original pending-only recovery; never pass a lower-priority row first. A higher-priority unresolved name can still use its allocation before any lower-priority name. Do not change candidates, priority, sizing, or risk thresholds. Time spent processing the ready prefix can satisfy the existing minimum retry delay; no sooner retry than the original wait. Actual Public REST request pacing remains unchanged. Single-name or all-ready refreshes keep complete behavior, ordinary callers still await the complete receipt. The returned batch diagnostic is final, with explicit deferred recovery and count of ready prefix rows; partial data is never advertised as complete.

Cancellation/exception closes the generator; no pending sibling request survives or retries in the background. Final quote and actual dispatch freshness still independently enforced; stale, identity-invalid, wide, and materially drifted quotes do not gain authority. Market prices can change with the new timing; fixture equivalence is not a live fill guarantee.

## Controlled matched measurements
| Scenario | First mock submission median ms | Whole equity stage median ms | Quote calls / submissions |
|---|---:|---:|---|
| Ready first / later persistent wide | 1845.212 → 171.042 | 1917.421 → 1814.063 | 4 → 4 / 1 → 1 |
| Unresolved first / one allocation | 162.738 → 163.289 | 234.592 → 234.742 | 3 → 3 / 1 → 1 |
| Ready first / later recovers | 163.104 → 42.047 | 327.966 → 234.841 | 4 → 4 / 2 → 2 |

- wide before: first 1857.699, 1822.174, 1828.152, 1845.212, 1868.380; total 1930.267, 1894.433, 1900.142, 1917.421, 1949.810 ms.
- wide after: first 171.042, 163.105, 257.836, 190.619, 165.270; total 1803.703, 1791.746, 1878.744, 1814.063, 1817.626 ms.
- priority before: first 166.739, 162.738, 165.002, 162.578, 162.674; total 238.162, 234.467, 236.594, 233.962, 234.592 ms.
- priority after: first 162.998, 163.396, 164.137, 162.927, 163.289; total 234.528, 235.166, 243.408, 234.742, 234.703 ms.
- both before: first 162.699, 171.263, 163.176, 162.409, 163.104; total 327.966, 334.382, 329.172, 325.742, 326.350 ms.
- both after: first 42.047, 41.946, 42.063, 42.165, 41.890; total 236.802, 234.126, 234.708, 234.903, 234.841 ms.

Five paired runs per scenario through actual execute_pm_equity with a mocked Public client, 20 ms quote requests, 70 ms mock submission response, 100 ms normal recovery delay and unchanged 1.5 s wide-market check. No real network, broker request or order; first-submission timestamp is mock adapter entry, not broker acceptance/fill. Same request counts, accepted ordering, rejection reasons, claims and writes. Final timing fixture from independent replay. Full terminal cycle and actual scan/PM/fill timing remain unverified; this reports the equity stage only.

## Regression and exact review
Six new tests, five fail on initial serial baseline and one existing drift/stale behavior passes. 91 focused on independent replay. Full BE suite 4289 passed, 15 skipped, 154 deselected, 126 subtests passed. FE unchanged from previously verified 755. Test coverage: wide later row, wide higher-priority recovered with only one allocation available, two recovered candidates, stale/drift rejection, cancellation during prefix and immutable partial receipt/ordinary complete fetch. No extra partial execution authority.

Patch SHA256 5ddf517e66e3f2efa73d71cca1c461f8427b2a0682e152303fe3b3d5da50cc99. Base J72 294 paths/796 filtered source. Exact independently applied candidate/replay matches; changed only backend/services/public_quote_refresh.py, backend/services/public_execution.py and backend/tests/test_public_quote_priority_prefix.py. J73 295 path ledger SHA256 46ae25a5c7b42b5d518e88d52b70925deab9ff3c52bba972aa1d229f29108b01; 797 filtered source SHA256 52c78d0d2dfeb599997277c3ec01dc76826bb476193daa83c1bc38f10344d739. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. Apply only after exact J72. T-Dot review only.
