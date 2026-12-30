# CCTT J+99 — strategy calendar efficiency, earnings reaction proof, account receipts and Learning display

Review-only J99 patch derived from exact J98 reconstructed from immutable prior review patches (890-file SHA256 matched). No provider/broker calls, production changes, deployment, main merge, order behavior or strategy thresholds changed. No fabricated trading edge or live latency claim.

## Serial Runner
Actual synchronous specialist/PM paths revalidated calendar sessions and Finviz-wave clock for each candidate. New caller-owned request-local successful-calendar lookup context is shared across one scanner batch or PM merge; historical and current receipt qualification are independently executed for each row. Cache key exact UTC instant; missing/exception results retried, explicit supplied calendar unaffected. Existing raw receipt checks, signals, candidate discovery, scores, allocation and admission unchanged. Actual J98 versus J99 full scanner/merge serialized outputs match exactly for 16/84/256 shared, grouped and distinct clocks including malformed sources, mutated row admission and identical raw input. 48 focused tests (4 new).
 
| Controlled actual scanner qualification + PM merge path | J98 p50 ms | J99 p50 ms | Reduction |
|---|---:|---:|---:|
| 16 shared | 37.295 | 16.160 | 56.7% |
| 84 shared | 238.932 | 47.375 | 80.2% |
| 84 grouped | 204.530 | 54.850 | 73.2% |
| 84 distinct | 205.249 | 119.049 | 42.0% |
| 256 grouped | 667.586 | 159.296 | 76.1% |

Real loaded exchange calendar, synthetic candidates, 61 repeats (41 for 256). 84 grouped scanner median82.607→24.543ms, PM119.017→28.924ms. Calendar lookups scanner79→1, PM98→2; session lookups187→16 and294→16; 84 +98 assessment calls and full candidate/admission outputs identical. Shared cloud tail variation. This is a genuine targeted stage efficiency result, not whole live scan-to-fill.

## Earnings reaction
Former release-window logic retained the subset agreeing with scheduled AM/PM even when equally bound primary issuer/SEC receipts conflict (includes intraday); downstream PEAD, divergence, and saved same-version display did not all enforce the existing PM reaction identity, completed-session and arithmetic checks. Now conflicting qualifying actual publication slots reject reaction claim rather than cherry-pick; canonical fiscal period and exact identity/session required. All consumers use one research-only validator; display recomputes retained labels, clears unsupported divergence/PEAD authority, never rewrites saved history. Mixed actual weekly mock retained all 3 discovery names and identical setup scores/ratings, while reaction-price pulls 2→1; no unsupported trade authority. 15 new baseline failures, one valid control, 81 focused passed. No real provider requests or performance/time improvement claim.

## Portfolio-wide daily P&L
Existing boundary selection chose latest Public snapshot across accounts before checking binding and could ignore valid exact-current-account snapshots, incorrectly prefer legacy unbound, miss UTC Z exact boundaries or arbitrarily choose equal-time conflicts. Retained transaction owners were matched by ID without exact ticker/account fields. Repair scopes to configured account first, only provisional fallback to unbound when no matching in-window receipt, strict parsed UTC within unchanged 5-minute window; tied contradictory/latest conflict, capped/malformed account, foreign/future accounting state unknown. Revalidate own broker/account/instrument/exact transaction IDs for drift and stop classification, preserve raw accounting counts, not classify ambiguous exits. Six original endpoint failure cases, 13 new regressions and 82 focused tests passed. Synthetic newer unbound example false $789→correct $13; contradictory equal-time $13→unknown. Not actual user P&L.
 
| Mock HTTP within retained data, 84 snapshots | J98 p50 | J99 p50 | J98 → J99 result |
|---|---:|---:|---|
| All current account | 2.305 ms | 2.635 ms | $13 / $0 residual unchanged |
| Mixed current/foreign/legacy | 2.035 ms | 0.946 ms | unknown → $13 / $0 residual |

31 repeats; p95 5.318→11.964 and5.079→2.880ms respectively; both two snapshot reads, legacy-only may add two. Exact DB matcher fixture, not real DB/network latency. Valid-path guard cost acknowledged.

## Learning workspace
Null rows crashed entire page; missing current weight, sample and confidence masqueraded as zero or false negative delta; missing observations claimed empty results. Calendar-day chart collapsed intraday adjustments; a key named ts could overwrite timestamp and malformed date plotted as Invalid Date. New strict identity/duplicate conflict checks, finite metrics and unknown/missing vs valid zero display, coherent proposal counts, exact UTC zoned microsecond chronology, collision-free series slots and bounded-history disclaimer. No active weight changes, no new API calls. 3 actual page/chart regressions fail J98, fixed; 5 helper tests, 21 related tests total. Synthetic 84 history entries (7 signals same day): 7→84 retained plotted amounts, 1→84 timestamps; mixed invalid21 filtered,63 retained. 2000 raw rows across 3 days: 21→2000 retained values, 3→2000 points; malformed500 withheld. Actual extracted J98 callback vs new helper 61 alternating repeats, valid84 .193→.682ms; mixed .143→.326ms; valid2000 4.544→10.933ms, mixed3.834→8.062ms. Dense history static dots disabled above 200, all observations and hover retained. Offline model timing only, no live page speed claim.

## Exact review stack
Patch CCTT_Strategy_Calendar_Performance_and_Learning_Integrity.patch
SHA256 d51cb23ed3594084c328ce490cd6b71a6d4a8637b7f1ad15ec9b7fc1e4c46afc
Git blob 041ecf475deaf5b4e4932a2fe03aed61ca943c30
17 changed paths; 439 cumulative manifest SHA256 f0d791833cc8920bf0e741e8999f4438749f6921cd9c8239cdedfc0452433d49; 896 filtered source manifest SHA256 a73727b046a1d4b3a7a6a90eb4dd0659280f95a2e26077195a7a95f535ae5fdc. Independently reconstructed from exact J98, git apply verified. Do not apply to bare main or deploy without explicit approval and integrated review.

## Final integrated verification
5,262 backend passed,15 skipped,154 deselected,128 subtests passed;816 frontend tests across44 suites, production build compiled successfully. Exact 896-file manifest rechecked after tests/build. Immutable T-Dot patch commit 00ecb138ef0d5a1e4004b6a8b2df15e85a8216d6 content/blob verified. No main change or VPS deployment/runtime claim.
