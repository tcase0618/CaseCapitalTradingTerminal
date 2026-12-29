# CCTT J+40 — Early Finding saved receipt recovery
**Review only — no VPS, main, live order, settings, or runtime changes.** December 28 2026 23:30 ET.

## Observed symptom versus reproduced defect
Read-only observation of the already-open production Early Finding page: at 23:29 ET, global header displayed STATUS LOADED/GATE WATCH and SYNC 11:05 PM ET while Early Finding showed “Scan unavailable · status unknown”, counts unknown, Refresh disabled and retained as-of 22:57 ET. It had recovered briefly at 23:04 ET. No control, navigation, request, or order was initiated. Exact runtime and response/error cause are not established. This patch addresses a separately reproduced offline failure, not a confirmed diagnosis of the live outage.

The shared resource accepted HTTP 200 payloads without an error marker as fresh even if the saved projection was inconsistent, null/empty/unverified, malformed, or dangerous to render. A generic failed-check diagnostic could also replace the last good scanner receipt. This discarded useful research and advanced the receipt clock. On the exact J+39 source, 23 of 25 new tests failed including a mounted-page recovery test. The other two verified valid zero/partial cases.

## Repair
Only the exact existing `API + "/scan/early_finding"` display read is validated before publication or generic diagnostic handling. The verifier requires zoned source/latest clocks, plausible future bound (15 minutes), 1–24 snapshots, nonnegative latest/optional invalid/duplicate counts, unique valid ticker identities, nonempty ordered event histories with bounded indexes and consistent scan timestamps, recognized period/screen values, textual signal tags, finite optional numbers/text, and quote time no later than its scan. The latest-count aggregate must equal index-zero rows. No usable snapshot is unknown rather than a verified empty scan. A real saved zero latest hit count (including prior rows) is accepted. Partial counts stay explicitly partial. Invalid responses take the existing error/backoff path, retain same-session last-good evidence and its original receipt age, release refresh state, and can recover via the existing manual or automatic refresh. No new API requests, provider call, scheduler, or routing. Existing transport deadline (J+32) and unrelated display diagnostic behavior unchanged. Does not guarantee success where the provider/DB is unavailable; does not establish live outage cause. Repeated or regressing source-clock handling is a separate next test, not addressed here.

## Verification
- Baseline parent: 23 failed, 2 passed (25 new tests).
- Candidate/replay: 69/69 focused tests independently applied, including all 25 new tests and original hook/page/history regressions.
- Full frontend: 673 tests / 39 suites, optimized build compiled, static delivery check 34 hashed files.
- Full fixture connectivity: 144/144 scenarios, all 24 workspaces, 90 tab interactions, 2,286 GETs across 115 paths, zero render errors/missing routes/unexpected mutations. Offline fixture-only, not live endpoint proof.
- All 371 non-cache backend files identical to J+39; J+39 backend suite 3,732 prior pass unchanged, not rerun here.
- All 249 cumulative path hashes verified against independent zero-fuzz replay. No trading/risk/strategy/protection behavior modified. Main e1912bf remains unchanged. Production release remains held for disk headroom, actual loaded VPS build, Windows rerun and protection reconciliation.

## Exact application
Base: verified J+39 (`docs/patches/CCTT_Passive_Macro_Calendar_Review_2026-12-28.md`, immutable 33db1fc2dc6c33429d3658e097541ecd3341e2ed). Follow all prior dependency order including J+27 binary Git apply. Apply only after exact J+39.

Patch `CCTT_Early_Finding_Receipt_Recovery_after_Passive_Macro.patch`
- SHA256 86e1bd056a72c9526b0bb7d0e819ba286e0412050fc6f96f24a55bf89c0189fe
- Git blob 727b4cbe28a263d2db213af053c4807996d0e23b
- Immutable T-Dot 99eaf159f17f2ca024016f5b601d465ffe920668

| Path | Prior blob | Candidate blob |
|---|---|---|
| frontend/src/hooks/useDisplayResource.js | acb8f2560b514866149b8a37f6dc1ad4f07600fc | 09533c2fecb6f9aa957fb42f10c323ea10598caf |
| frontend/src/hooks/earlyFindingReceipt.js | new | aeb151a03f9d79df644d7a166dfa81e440cf8c30 |
| frontend/src/hooks/earlyFindingReceipt.test.js | new | d5760f6f87c0e9e2e2c3422336bd79ed163ec433 |
| frontend/src/components/EarlyFindingRecovery.test.js | new | 5f6ae5ce52ba25cb8a4eaef08b781ed2ef5fb282 |

Rollback candidate: revert only these four changes, preserving J+39. Deployment not requested or performed.
