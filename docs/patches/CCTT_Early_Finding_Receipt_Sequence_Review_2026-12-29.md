# CCTT J+41 — Early Finding receipt sequence integrity
**Review only. No main/VPS merge, deployment, order, restart, or live settings changed.** December 29 2026 00:00 ET.

## Observed versus reproduced
Existing already-open Terminal at 23:57 ET showed a recovered Early Finding display: 27 latest / 47 unique / 47 last-observation passes / 24 snapshots; newest saved scanner 18:31 ET, as-of 23:29 ET (297 displayed minutes, about 326 elapsed by header time), Refresh disabled. Header STATUS LOADED/GATE WATCH and sync 23:29 ET. Prior 23:29 view was unavailable. These are display receipts only, no proof of complete scan/runtime state, actual cause or protection. No controls or requests initiated.

Separately reproduced the defect in exact J+40 offline. Valid-shape HTTP 200 duplicate/equal-clock/older scanner responses could replace newer history and reset the local receipt-age anchor. Existing transport backoff did not apply because these responses looked successful. Seven failures and four passes (ten new tests plus one existing mounted recovery test).

## Repair
The exact Early Finding display resource now checks a new well-formed source `as_of` against its retained receipt before publication. A repeat, same instant with different timezone spelling, equal timestamp/conflicting rows, or earlier source receipt cannot replace evidence or advance updatedAt. Sub-millisecond fractional comparison preserves genuine microsecond differences in server ISO timestamps. Rejects use the existing bounded backoff and refresh-state release, distinctly labelled “No newer saved receipt · retained research.” Current counts remain unknown; retained history and advancing age remain visible. A newer valid source read can report the same latest saved scan (not falsely described as a new scan), or new scan; normal recovery clears error. Two J40 recovery fixture timestamps were updated to represent genuinely newer responses, not altered expected outcomes. No changes to other resource refresh semantics or transport limits, no additional requests, no trading/strategy/risk/protection code. Forward source timestamps with an older saved scan are not validated for historical continuity by this patch. A server clock rollback may delay accepting new receipts until the source clock advances past the retained clock; this is preferable to false freshness. No claim this fixes the live outage.

## Verification
- Baseline 7 failing / 4 passing; post-fix candidate and independent zero-fuzz replay 79/79 focused (10 additional tests).
- Full frontend 683 tests / 40 suites, optimized build, static delivery 34 hashed files.
- Fixture coverage 144/144 scenarios across 24 workspaces, 90 interactions / 2,286 GET / 115 paths, no render exceptions, missing routes or unexpected mutations.
- All 371 backend non-cache files byte-identical; prior 3,732 backend pass unchanged, not rerun.
- 250 cumulative exact hashes verified in candidate and independent replay. Tests entirely offline; no actual latency or live readiness claim.

## Exact patch and dependency
Apply after J+40 receipt recovery, immutable doc 241c3e15a45a60999e56a23ddb5d13e3336d9630; preserve previous exact dependency sequence (including J+27 binary Git apply).
Patch `CCTT_Early_Finding_Receipt_Sequence_after_Receipt_Recovery.patch`
- SHA256 cd7efc7d7c40e75e8ce14c415888d01613fe1e96a6e2306a14033d9e0713702f
- Git blob 67a389b45ca53551057a8cdcf4b1c4e535da1eaf
- Immutable T-Dot 66ee59b1792da0f083a4ff32db07490427a98c1d

| Path | Prior blob | Candidate blob |
|---|---|---|
| frontend/src/hooks/useDisplayResource.js | 09533c2fecb6f9aa957fb42f10c323ea10598caf | f0627c671c357554bf3acc22cea88eb246dbf6f6 |
| frontend/src/hooks/earlyFindingReceipt.js | aeb151a03f9d79df644d7a166dfa81e440cf8c30 | 7884363ff3be3a868d18505ea5a03c005f7e34f1 |
| frontend/src/hooks/earlyFindingReceipt.test.js | d5760f6f87c0e9e2e2c3422336bd79ed163ec433 | b1f5d040499c45a2eba929ec949198e59de4fcff |
| frontend/src/components/EarlyFindingPage.jsx | 80df19d839938b389a5b3f61f19d52cdc612cdea | 22ccf644feff47a5717f1080cbb00940c3481446 |
| frontend/src/components/EarlyFindingRecovery.test.js | 5f6ae5ce52ba25cb8a4eaef08b781ed2ef5fb282 | c3f25a64152adcdf85312ce25928d2975976f3a2 |
| frontend/src/hooks/earlyFindingSequence.test.js | new | 8aba6943216935376c797130f76b64c11d9dd670 |

Rollback only J+41, preserving J+40. Deployment still blocked by disk headroom, exact loaded VPS runtime, protection reconciliation and Windows rerun. Main e1912bf unchanged.
