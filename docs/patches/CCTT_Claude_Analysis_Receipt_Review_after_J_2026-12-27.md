# CCTT analyst receipt integrity — isolated review after candidate J (2026-12-27)

**Review only; no production execution or deployment.** Apply after exact [candidate J consolidated handoff](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/c0923c49115e7e465d2c5f9a267a449ecc2bfc86/docs/patches/CCTT_Consolidated_Release_Handoff_J_2026-12-27.md), not the canonical 73-context tree. [Patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/4917343d10aabe1d057c9e6de40fad2647797ff9/docs/patches/CCTT_Claude_Analysis_Receipt_Integrity_after_J.patch); SHA256 `044ce265d5598f7ec77f456e10494c3aac221cf2afdc13ea83d3e8d3e6e36fe1`, Git blob `623268d4d53b7b0ba754c84bd6496a0c568faf7d`. J remains intact.

## Reproduction (simulated receipts)

When CACHED already had a valid score 4, a fresh model call requesting FRESH could return a row for CACHED score 10 plus FOREIGN score 10. The unrequested CACHED row replaced the valid cached analysis and both unrequested rows were written to cache.

| Synthetic candidate | Before PM score/action | Corrected PM score/action |
| --- | --- | --- |
| CACHED | 66.1 STARTER ($44 hypothetical allocation) | 57.7 WATCH ($0) |
| FRESH | 61.9 STARTER ($44) | 61.9 STARTER ($44) |
| FOREIGN | incorrectly cached, not a requested candidate | not cached |

Before mocked cache writes CACHED, FOREIGN, FRESH; corrected FRESH only. No orders, actual market or broker calls, and no evidence this happened to a historical live trade.

## Fix
- Validate response ticker against the actual uncached request set; duplicates ambiguous, no unrequested overwrite or cache pollution. Malformed individual rows do not discard valid subsequent rows. Existing deterministic fallback used only for missing/unusable batch responses; not cached.
- Validate model score as finite integer 1–10 (integral numeric string accepted, boolean/fraction/NaN/infinity/out-of-range rejected). Optional price fields positive finite, coherent pair only; malformed text absent, only actual boolean true is a true option flag. No scorer weight/threshold changes.
- Cache admission verifies inner ticker and any provided outer identity; newly scoped SINGLE analyses cannot stand in for batch scoring. Valid pre-existing cache remains usable with LEGACY_UNKNOWN scope reported, not falsely verified. Model catalyst date explicitly unverified, existing heuristic time-target unchanged. Valid batch/single score retained, no extra calls for valid cache, no new provider or price authority.
- Unexpected cache write failure no longer erases valid current analysis or subsequent peers. Invalid single response returns None, no wrong-ticker relabel/cache. Cache lifetime and cache table shape unchanged; actual producer/model output quality and timing unverified.

## Evidence
26 new regression cases; 24 baseline failures/2 passes. Corrected complete backend 2,639 passed / 14 skipped / 154 deselected / 126 subtests; focused 47 passed earlier with initial 21 new and existing risk-credit tests. All 185 J prior blobs verified. Two paths (one existing, one new) independently zero-fuzz replayed byte identical; 186 cumulative. Exact-main existing blob and absent test path verified remotely. Frontend untouched; prior J 603 tests/build not rerun. Offline only. No production settings changed.

| Main blob | J blob | Corrected blob | Path |
|---|---|---|---|
| 05891148244adfb349b066e7a467680ef5d69b41 | e6080b67098723729da5997a3ff645672fecba5a | 1555caf85d9c277c1d37eeba6916fe4bfdecee6d | backend/services/claude_service.py |
| - | - | 542807e46beb94dd3621022732bf6d80f1434cc1 | backend/tests/test_claude_analysis_receipt.py |

Reconstruction: exact J, then this isolated patch; do not blend into production without review. No actual live deployment, no trading strategy profitability claim. Source receipt validation is not confirmation of catalyst facts or economic edge.