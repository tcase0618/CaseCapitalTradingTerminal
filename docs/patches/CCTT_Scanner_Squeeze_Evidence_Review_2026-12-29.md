# J+44 scanner squeeze evidence — offline review (2026-12-29)

## Dependency and application
Apply once, zero fuzz, after exact J+43 (review doc e9a2e0b9bf4e14f17ffafd08cfddfcd4e1394602), J+37 plus ordered J+38–43. Main e1912bf355d35ea90cb60c1aa492509fa64229f4. No deployment or live order/restart/setting.

Patch CCTT_Scanner_Squeeze_Evidence_after_Macro_Evidence.patch
SHA256 31ecd5beab160a54cc7bd2a502c64ceb118c6b3959a0aa676deccd1d2fddad74
Blob bff4a8d1c0ee15ecae27a0daeafd7c0a1fa47c23
Immutable commit 8e6cca9d67f22b7f76c6a5bf574748edc4806488

## Reproduction and repair
- Exact incumbent with synthetic NaN short interest and days-to-cover, history mocked unavailable, returns squeeze **65/100** and non-finite components. 65 reaches the existing scanner squeeze bonus threshold. Candidate returns numeric 0 (no positive credit), evidence UNAVAILABLE, unknown band, all invalid values null. This is a demonstrated defect, not evidence an actual historical order or loss was caused by it.
- Scanner rejects bool, non-finite, negative, malformed source cells. Preserves legitimate zero and short interest above 100% of float, retains the original membership tag and discovery count. Invalid source fields are explicitly listed, not sent to Claude as numeric inputs, not silently substituted with a favorable unrelated direct fundamental field. Missing cells preserve legacy fallback.
- Only finite nonnegative inputs can produce numeric squeeze components. Preserve explicit observed zero ratio, derive using the actual positive float and volume, label basis. Invalid receipt/denominator or overflow is unknown. Malformed structure handled without a crash. Retain prior missing-history heuristic (not a report-date claim).
- Historical lookup bounded to 30–60-day local observation window, exact symbol and timezone-aware receipt, valid positive past percent, finite representable ROC; malformed or out-of-window result cannot generate points. No read or history write for missing/invalid current SI. Valid writes preserve zero, timestamp is explicitly local observation, report_date_status UNVERIFIED. No fabricated report date. This is not point-in-time historical short-interest validation.
- Existing score formula and bonus thresholds unchanged; 258 deterministic valid combinations independently compared against incumbent with identical numeric scores and input components. Score 0 is retained for compatibility/no credit, but explicitly unknown band/status when no evidence, excluded from saved squeeze leaderboard. Partial/complete observed fields distinguish evidence without claiming calibrated probability. The older frontend still needs to honor the unavailable status wherever it displays numeric zero; no frontend changes in this patch.

## Verification
Exact incumbent final fault suite 59 failed / 11 passed; candidate and independent replay 93 tests (70 new plus 23 existing). Full backend 3,838 passed, 14 skipped, 154 deselected, 126 subtests passed. 255 cumulative changed-path blob identities checked on independent clean replay. All 273 frontend non-build/non-dependency source files byte-identical to J+43 (prior 692 frontend tests/40 suites, build/static34/144 scenarios verified; not rerun here). No actual external provider or live database/broker request. Candidate only, review before release. Existing PM/execution rules not modified. Short source membership can remain a discovery clue even with numeric evidence unavailable. Existing historic records not migrated/rewritten; general handling of legacy leaderboard malformed rows and UI status is separate follow-up.

## Changed path identities
```
77e2f1cdf93943b4dd4966381a54c2e46fe17376 8d1249decf1426a4c414ef42bcbb6ddd8f906b21 backend/services/squeeze.py
3d3f292db29dfb6df83ebb1a6faab47e0c3e6556 becc2691b2fbf07c553101e82d1ee6e7cacf8573 backend/services/scanner.py
NEW 013458322f6cba0a92cdfb38258b1e12cbcc15d5 backend/tests/test_squeeze_evidence.py
```
