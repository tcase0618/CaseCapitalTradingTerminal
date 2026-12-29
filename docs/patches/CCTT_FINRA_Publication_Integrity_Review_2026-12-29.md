# J+56 — FINRA publication and cache integrity (review only)

**Base:** exact J+55 independently replayed stack; cumulative 271 path hashes verified. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. Apply only after J+55. **No VPS deployment, provider calls, trade orders, settings changes or strategy activation.**

## Defect reproduced
A provider response with the wrong reporting date could become a current FINRA cache. Missing short/exempt fields formerly became zero, conflicting ticker rows silently overwrote one another, and future/naive timestamps could qualify the cache indefinitely. Length alone was used as a validity check. Small documented zero-record publications were indistinguishable from failure.

## Repair
Validate the file header, record-count trailer and requested report date before accepting symbols. Validate whole-number, nonnegative volumes; exempt is part of short, and short is bounded by total. Accept consolidated reporting facility lists; reject corrupt or conflicting ticker records without losing independently valid symbols. A fully corrupt file is unavailable, not empty. A valid zero-record publication remains empty and does not resurrect a prior date. Cache carries parser format version 1, requires zoned receipt clock in [0,12h] and eligible report date in existing 1–6 calendar-day weekday lookback. Legacy unverified cache refreshes once through the existing bounded fetch path; failures do not overwrite last-good storage. Valid alert formulas, thresholds, candidate universe and scanner skip for missing dated ADV unchanged. This is a historical volume/ADV proxy, not institutional buying, individual block prints or contemporaneous off-exchange share. Source format: [FINRA daily short-sale volume file layout](https://www.finra.org/sites/default/files/2021-07/DailyShortSaleVolumeFileLayout.pdf) and [FINRA data user guide](https://www.finra.org/sites/default/files/2020-12/short-sale-volume-user-guide.pdf). Actual current CNMS response shape/availability still requires permitted provider verification; fixtures represent published framing and consolidated facility lists.

## Verification
34 failing / 12 passing new regression cases on the unchanged J+55 base. 87 focused tests pass (including valid standalone/batch alert equality, original bounded I/O, display). Independent zero-fuzz replay: **4,144 backend passed, 14 skipped, 154 deselected, 126 subtests passed**. All 272 cumulative changed path blobs independently match after full tests. Frontend bytes unchanged from J+55 (751 prior passing tests and compiled build, not rerun). Synthetic fixtures only; no claim of live latency or trading improvement.

Patch: [CCTT_FINRA_Publication_Integrity_after_Dark_Horse_Display.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/64bbf96ee3857773f9735bcc910089c0bfac5ed4/docs/patches/CCTT_FINRA_Publication_Integrity_after_Dark_Horse_Display.patch)
SHA256 cf98c6c485b4c182a7a136eba0de0fdd9948dad8a604715b254a85f8eaa5acf8
Git blob 6caed69c9fa98d0a4d5046f6af3a43012f2eba55
Cumulative 272-path ledger SHA256 928634d7451d8d72f65f321fe9a433c7f6a67edf6bceab0094f1c0f3f99e4086.

| Path | Old blob | New blob |
|---|---|---|
| backend/services/dark_horse.py | 26482a16018d0cd02ba928e4bcc97eb5a8b97d78 | 00482dc74d86d22cb6f8b085ac73f0c03935e845 |
| backend/tests/test_dark_horse_batch_latency.py | 2b6933d6ab01ead417ecaaaad59687dfc3ab4956 | d68ebc3fa72f053962a5c69ef669499edb2e174e |
| backend/tests/test_finra_publication_integrity.py | new | dd3bb6478f9fc82d2cde7d9d8ced16fc82acc2eb |

Release remains blocked on actual VPS disk/runtime and protection reconciliation; do not treat this review package as a production release.
