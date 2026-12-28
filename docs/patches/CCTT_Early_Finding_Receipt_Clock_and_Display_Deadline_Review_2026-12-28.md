# CCTT J+32 — Evidence freshness and bounded display recovery

## Actual read-only verification
The existing terminal tab had first shown December 25's unavailable receipt at 14:46 ET. At 15:00 it recovered 25 hits / 44 unique tickers with the 12:01 ET scan, using a 14:48 ET receipt. At 15:16 the receipt had advanced to 15:00, while the noon scan was still displayed. The source-configured schedule includes 12:00 and 15:00 ET, so the noon scan before the afternoon slot was not evidence of a missed run. At the next check (display clock 15:57 ET), the saved **15:01 ET scan appeared with 25 latest hits / 45 unique across 24 snapshots**. This confirms afternoon Core publication through the existing page, not entire full-cycle completion. The page still used a 15:16 receipt, calling the scan 14 minutes old even though roughly 56 minutes had elapsed, and Refresh was disabled. The operator-only history GET was denied earlier; no bypass, reload, rescan, order, change or direct broker request. Running VPS SHA still unknown.

## Repairs
- The Early Finding frontend now distinguishes scan time, saved receipt timestamp, elapsed local time since receipt and estimated current evidence age. A local 15-second display clock and focus/visibility update advances ages even when a receipt remains pending. No extra GET. Backend clock at receipt is the anchor; unknown timing is labelled and shown only as age at receipt. Failed reads retain research history with explicit failure, suppress the current count, and do not promote historical evidence. A pending read has a visible label.
- A pure source cadence module shares the same existing seven configured times with scheduler and read-only scan projection; schedule is clearly reference at receipt, not proof of actual execution, missed run, or a change to scan cadence. No next-today time invented on holidays/weekends/after final slot.
- The shared display scheduler enforces the existing 12-second transport timeout even when a mock transport ignores its own timeout. Deadline starts on actual dispatch, not queue time; abort releases the existing logical slot, preserves last good data and timestamp, reports timeout, respects ordinary failure backoff, and allows manual recovery. Late response cannot replace newer evidence. Maximum logical concurrency stays four. Three integration fixtures were updated to model signal cancellation and explicitly assert no overlapping URL, no active shared read peak >4, deadline release, and cancellation on unmount. No new execution behavior; no guarantee about latency while browser timers are suspended or underlying adapter ignores physical abort.

## Testing
Focused backend baseline 4 failures/11 pass -> 15/15; new UI/hook regressions baseline 5 failures/36 pass -> 41/41. Three prior integration tests originally expected indefinitely unresolved mocked GETs; adjusted to verify timeout-and-abort behavior while preserving the actual concurrency and no-overlapping-read invariants. All three focused integration files pass. On an initial parallel full run, one unrelated synthetic native-replacement case failed at its initial mock buy; same exact fixture passed independently on predecessor and candidate. First independent consolidated backend rerun passed all 3,653; no order code/test changed in this patch. Final reviewed tree: 3,653 backend passed, 14 skipped, 154 deselected, 126 subtests; 617 frontend passed in 35 suites. Optimized build compiled, static delivery contract passed; 24 pages, 144 scenarios, 90 tab interactions, 2,286 simulated reads across 115 paths, no missing routes, render failures or unexpected mutations. Independent rebuild from J+25 verified all 234 ledger paths and 705 filtered source/config/doc files; final independent full suite is recorded in the separate consolidation handoff. This is not production speed telemetry.

## Patch identity
Apply after J+31 and exact preceding chain. SHA-256 0ede5ea2293c0156a617567acfd082e3f6e419af4bf1610587b6065f331a421e.
Git blob 41ec6ba9f285a6e43ed9fc989cbdd25cd5c23ac3.
0ceaa1302ccdb7ac4b7a672f33788739a358ef36 f91a1fdae8107efd568f6e16b2b9e09a37b37512 backend/services/scheduler.py
- 538306a92d51838c8006042388080f8cac81f022 backend/services/scan_cadence.py
c0e0e4b8112564e15550ce7e4f319979437e1200 f0b435f8661e85ce592661c40a52372837b187de backend/services/early_finding.py
9d664d346be5178a25c757d2fea9716b509bd91d c090546bf388b30dc3b7f9684020a123203e1215 backend/tests/test_early_finding.py
3e928e6f8af4bc1a6ffe1c415954182ea6489e89 acb8f2560b514866149b8a37f6dc1ad4f07600fc frontend/src/hooks/useDisplayResource.js
f6444b06739e853e1d28461b689b7b5b23d5fb09 2ccefe85ee30bad2a59632005e103ed120fc94ac frontend/src/hooks/useDisplayResource.test.js
19cb26d97159037643120b9e20a26ba56ead79f4 7185c3be3cd19045d3418e80dc07f57794a03b59 frontend/src/components/EarlyFindingPage.jsx
6bb1b857f9752c75c6111d8db9ae31260b81bf24 677244384b95b208182577da5d266575bf162fc5 frontend/src/components/EarlyFindingPage.test.js
37e315be1cd1d2428ca899a40d99adb87bb0c1a5 cc4b6face7b5d68e3d2088c7f7f888941e172278 frontend/src/components/SettingsDisplay.test.jsx
f8323ae1c16891b57aca16a1c2ceacd5273129c7 e9f53a12a78832c94c096e501a2fab9700527704 frontend/src/components/ScannerDisplay.test.jsx
76c9ebf088e73d364ceb2a233ee2033b705ac3e6 38d2a0c836aa80f599afd197fa06bac13b3b85ac frontend/src/components/ResearchTabsDisplayAudit.test.jsx
