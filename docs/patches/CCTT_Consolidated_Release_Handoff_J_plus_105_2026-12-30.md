# CCTT J+105 — Legacy evidence, Scanner and exact clock integrity
Review-only consolidation from exact J104. No live requests, settings, order actions, broker calls, production deployment or strategy policy change.
# J105 legacy Alpaca positions received-list receipt

Exact isolated baseline J104, filtered source manifest SHA256 `a596b71d04dada6b1406ac3e808e2c5b6639d44950792330809290637513b679`; patch `J105-legacy-alpaca.patch`, SHA256 `e147fa0f5fcbf68d4f4403431324ae41ae9ef8252b27978621d2dd8238d967f2`. Exact manifest and patch apply-check passed. No live provider, account, broker, VPS or credential read/action; HTTPX controlled MockTransport and local ASGI server only.

## Reproduced defect
The old actual GET `/api/trade_floor/positions` calls `trade_floor.list_positions`, which returns `[]` for no credentials, 401/429/500, timeout, connection failure and genuine HTTP200 empty array. Old UI consumed the array as authoritative empty; malformed shapes and nonfinite JSON could also trigger an endpoint 500. The old route gave no received-list status. 14/14 focused original new receipt assertions failed on exact J104. This is an offline defect; no claim current live positions are missing. Public current-equity execution and protection are distinct from the retired legacy Alpaca view.

## Narrow repair
A new display-only method executes the same GET `/v2/positions`, same configured credentials check, same 15-second timeout, same response ordering/annotation, no additional calls. It returns an additive `live_alpaca_receipt`: version LEGACY_ALPACA_POSITIONS_V1; source alpaca_legacy_equity; basis RECEIVED_LIST_ONLY; observed_at local observation clock; statuses OBSERVED, NOT_CONFIGURED, UNAVAILABLE, MALFORMED; received_count integer only when valid observed list incl zero, else null; allowlisted reason and nullable HTTP status; research_only true / execution_effect none. Empty/malformed/failure remain visible separately; no provider account identity or source completeness implied. Unidentifiable/duplicate/unserializable rows cannot form trusted received lists. Historical annotation status is separate: LOCAL_HISTORY_ONLY, UNAVAILABLE, NOT_OBSERVED. A valid raw provider list survives unusable local annotation without claiming any historical stop; no active stop/exit calculations or other `list_positions` consumers changed. Old DB historical list/log fields preserved; DB transport error behavior remains unchanged. Separate frontend patch consumes the receipt strictly; it is not part of this backend patch.

## Evidence and timing
- Baseline `J105-legacy-alpaca-baseline.log`: 14 failures (same actual HTTP route, mocked transport and DB).
- Final `J105-legacy-alpaca-final.log`: 16 new cases +14 auth/nearby regressions =30 passed. Valid empty returns OBSERVED count0; unconfigured returns zero provider requests; configured success/error/timeout 1 request; historical 2 DB reads in both versions. Mock 84 valid positions preserve exact old annotations and ordering in one GET, with received_count84. Malformed annotation preserves observed member and no local stop evidence.
- No duration claim; calls not reduced (same one provider GET +2 local DB reads, zero provider GET unconfigured). Correctness update only, no scanner/order timing claim.
- J104 Company Profile comparison similarly preserves four retained DB calls and two helper invocations per profile (fundamentals + quote facade; underlying provider fallback calls not counted). No production or controlled timing claimed without exclusive measurement slot.
# J105 frontend Scanner and legacy Alpaca receipt consumers
Exact J104 independently reconstructed filtered manifest SHA256 a596b71d04dada6b1406ac3e808e2c5b6639d44950792330809290637513b679. Isolated source review candidates only: no live requests, settings, order actions, broker calls, deployments or strategy policy changes.

## Scanner
Patch J105-scanner-integrity.patch SHA256 ad7720eee6b9d6db8b7a0046b6cff51f8c251f4a982941e8b45fd3fe9cf7c560.
- Four actual entry failures reproduced: warm Core results object not iterable; mixed null row score sort crash; malformed Lottery and Options lists crashing even before clicking specialist tab; selected Core ticker removed from warm scan leaving obsolete forecast GET not canceled.
- Typed memoized per-family list projection guards malformed list/row identities, retains valid neighboring rows, count unknown on partial, unavailable is not successful empty. Core malformed signal list sanitized only for display; exact valid score/ranking retained, no new trading logic. Earnings bucket lists individually validated. Calendar valid days retained with partial/unavailable labels. Actual eight Scanner subtabs mounted and opened, keyboard Enter/Space expands/collapses ticker detail, tab aria-pressed; physical keyboard/screen-reader browser audit remains separate.
- Selection cancels obsolete forecast request on ticker removal or scope change; current auth scope guard prevents late forecast response from crossing transport.
- Shared useDisplayBatch accepts opt-in pureProjection only on Scanner squeeze rank transform. Other setters deliberately unchanged, because manual scan and Options actions also update local state and require cache reconciliation. First null/new scope always applied; metadata/failure state always publishes; same raw data ref alone skips redundant pure rank transform; changed data applies. Actual page regression baseline repeated one rank pass on same-ref metadata publication and retained old rows; patched suppresses duplicate pass while failure label and changed response still display.
- Baseline 4/4 source regressions failed, then duplicate transformation test independently failed. Focused final 103/103 across Scanner, batch and resource suites, including 8 added cases. All 84 valid raw rows retained in timing.

### Controlled offline mounted Scanner speed
Alternating exact J104 baseline and candidate React/JSDOM component with 84 raw valid Core and specialist rows plus 84 squeeze rows; 2 warmups + 10 pairs; actual elapsed via real Node perf_hooks while fake scheduler clock advances60s. Complete rendered text equality at initial mount and after unchanged-data metadata update, same 11 retained sources, zero extra axios GET/POST. p95 nearest rank = max.

| Stage | Before p50 ms | After p50 ms | Before p95 ms | After p95 ms |
|---|---:|---:|---:|---:|
| Initial mounted layout |400.813|438.558|676.905|618.046|
| Unchanged source metadata update |104.373|78.675|179.628|109.476|

Duplicate squeeze projection calls 10→0. Retained update median24.6% faster, p95 39.1% lower on this particular mock. Cold mount median slightly slower, no cold speed claim. This is **not live market scan or order fill timing**, no actual provider latency or paint measurement. Raw J105-scanner-timing.json/.log; benchmark append J105-scanner-timing-test.jsx (copy exact original Dashboard.jsx as DashboardBefore.jsx, append timing-only test to isolated ScannerDisplay.test.jsx; exclude timing code from patch). Repro logs J105-scanner-baseline.log, J105-scanner-projection-baseline.log, J105-scanner-projection-focused.log.

## Legacy Alpaca receipt UI alignment
Patch J105-legacy-receipt-frontend.patch SHA256 7ab01b7bf13a0ebd2d4e42997830ccb02858e8a1e973d5abfabb77a0da0ad961.
- Exact backend companion contract LEGACY_ALPACA_POSITIONS_V1 (source alpaca_legacy_equity, basis RECEIVED_LIST_ONLY, research_only true, execution_effect none). Only OBSERVED complete unique ticker list with exact count and valid explicit UTC/zone clock permits a count including observed zero. Failure, missing and contradictory evidence remain unknown.
- Actual Trade Floor previously treated empty [] during UNAVAILABLE/MALFORMED/NOT_CONFIGURED or absent legacy receipt as verified zero. Separate DB historical pending availability entirely from legacy actual-list observation. Warm prior valid live rows remain labeled last retained and current count/value unknown; current valid DB rows update independently. User sees local check time, not quote clock. Command Center non-Public fallback also requires exact observed receipt; historical stop donation only from LOCAL_HISTORY_ONLY annotation, never broker protection. Existing Public evidence path untouched.
- Baseline 5/5 actual/fallback failures; final 68/68 CommandCenterLayout, Workbench, TradingLegacyLotteryDisplay, 12 added cases. Explicit valid zero, malformed clock/count/source/basis, unavailable retained, DB pending, and annotation status. No performance claim; no provider calls or additional request.
- Root's companion backend J105 receipt tests and full integration run are separate. Frontend isolated source logs J105-receipt-baseline.log and J105-receipt-focused-final.log.

## Limits / next
24 route fixture census in J102-frontend-inventory/FRONTEND-AUDIT.md, per-tab recent state and Blood suitability in TAB-READINESS-AND-BLOOD.md. Real broker/provider/VPS and actual physical browser sessions remain unverified. Next consumer alignment: GOV_SUBAWARD_DISPLAY_V2 per-prime Contracts receipt (backend agent verified contract); do not infer zero subawards or aggregate from partial/legacy scopes. Preserve existing read-only research and no execution authority.
# Early Finding strict saved receipt chronology — separate actual J104 repair

Exact J104 filtered source manifest `a596b71d04dada6b1406ac3e808e2c5b6639d44950792330809290637513b679`. Original hook `frontend/src/hooks/earlyFindingReceipt.js` SHA256 `c97c76943956cdc1831c97f46c9d3b716651b93385b69dc001ee878ecacb7ced` identical to frozen J94. Patch `J105-early-finding-clock.patch` SHA256 `d1e3fb996902ca4ae570d9bbfdec5355837511cfaefbd42d38ed237bbd12614d`; exact J104 git apply --check PASS. Two paths: hook and new component regression test. No broad shared date rewrite, underlying market-data/provider changes, order authority or deployment.

## Actual issue and reproduction

Early Finding `useDisplayResource` accepts `verifyEarlyFindingReceipt` before committing data and resetting its freshness clock. The incumbent reserved sub-millisecond precision for comparing newer `as_of` receipts but used truncated `Date.parse` milliseconds everywhere else. Synthetic latest timestamp after the source receipt within the same ms, quote after the event within the same ms, conflicting same-index microsecond timestamps, and Gregorian rollover Feb 30 were accepted. A valid earlier event in the same ms was incorrectly rejected. On a mounted real `EarlyFindingPage` with actual hook and mocked HTTP only, the baseline accepted malformed `BAD` ticker receipt, replaced `KEEP`, and renewed age instead of retaining valid research. Final baseline: 15 regressions failed, five existing-valid cases passed (20 new cases).

## Narrow repair and checks

Strict Gregorian calendar components (including leap centuries and hour/minute/second), existing zoned syntax and finite Date.parse; retain exact fractional precision for all ordering comparisons, including latest vs as_of, quote vs event, per-row and cross-row index order/identity, offset-equivalent instants, prior source replay and the existing +15 minute boundary. Do not reject genuinely earlier distinct same-ms scans, or claim two different microseconds represent the same saved scan. Missing/invalid clocks remain unknown; prior replay error code preserved. Valid later receipt recovers through original backoff/resource path; no additional requests or new authority. Request-local parsed-clock cache and fixed 24-index table avoid repeated source clock parsing and map sorting without retaining observations across refreshes. Existing page rendering/age policy untouched (minute-level age remains display only).

Final 77/77 targeted Jest tests across four suites: new 20 actual resource+mounted page tests plus original receipt, replay-sequence and page tests. Verified malformed receipt retains prior data and unchanged update time, renders Latest read failed and last valid ticker, next valid receipt recovers, exactly three mocked GETs. Valid distinct earlier indices across rows, offset spellings, leap day, and exact future-bound preserved. Invalid quote/event/receipt chronology, duplicate same-index microsecond conflict, impossible month/day/hour/minute/second/offset rejected. Logs `J105-early-finding-clock-baseline.log` and `J105-early-finding-clock-focused.log`. No actual browser/market/provider access or production deployment. This is a passive evidence integrity repair, not trading strategy improvement.

## Resident validation timing

Prepared `J105-early-finding-clock-bench.mjs` against exact J104 and isolated candidate, same valid raw receipts 84/840/8400 ticker rows, interleaved direct verifier calls preserving accepted outcomes; timing pending shared host coordination. No claimed browser paint or live latency. Separate Blood Phase7 results in `blood-cctt-lab/ports/frontend_early_finding_receipt/README.md` (Blood loses complete raw IPC medians, keep JS; frozen reference not modified).
# J105 review candidate: Learning history receipt-local clock memo

## Scope / reproduced inefficiency
Exact J104 `LearningDisplayEvidence.js` SHA256 `500bc15c4b9b8f919d8920fdeaae64e17c939555f0fb9463e631e04793932e78` matches the J103 helper tested in the 24-route Blood suitability audit. Learning's actual retained history request is capped at 2,000 and sorted by `ts` ascending in the backend. A generation can have several different weights at the same exact source clock. The incumbent revalidates the same raw timestamp for each row. Canonicalization is a pure deterministic string parser, not a freshness lookup. This is an opportunity to reduce redundant CPU processing, not a correctness or eligibility defect.

The original broader Map candidate was exact but regressed the all-unique cohorts (2,000 p50 9.398→10.993 ms; 8,400 p50 47.428→52.416 ms); rejected and preserved in `J105-learning-memo-map-review.patch`. The final review candidate retains just one adjacent string-clock slot local to the current `weightHistory` call. Valid and invalid strings are reused only when exactly equal; nonstrings retain incumbent validation. No canonical clock parser, data shape, ordering, conflict/duplicate rule, freshness policy, API request, eligibility, execution authority, or trading behavior changes. No shared cache between requests.

## Differential output parity
`node J105-learning-memo-parity.mjs --timing` maps exact J104 and candidate imports to the unchanged real `UtcReceiptClock.js`, then deep-strict-equals every complete result and checks JSON output identity. 1,057 development cases/34,584 raw rows and 1,062 held-out cases/51,399 raw rows matched (2,119 cases/85,983 raw rows total); malformed/null clocks or rows, signed zero, extreme floats, microseconds, offsets, invalid calendar days, duplicates, conflicting values, reserved keys and Unicode are included. 57,597 verified output counts total (not source rows). No live data or browser claims.

## Interleaved resident Node timing (milliseconds, 35 pairs, 5 warmups)
Synthetic cohort | Original p50/p95/p99 | One-slot p50/p95/p99
---|---:|---:
84 repeated | 0.312 / 0.369 / 1.403 | 0.283 / 0.396 / 0.430
2,000 unsorted repeated | 8.681 / 13.260 / 18.218 | 8.588 / 38.861 / 64.012
2,000 sorted repeated (actual request order/cap) | 8.424 / 15.608 / 16.327 | 4.025 / 8.142 / 8.172
2,000 unique | 11.933 / 24.843 / 27.303 | 10.460 / 25.299 / 128.316
8,400 unique (stress, exceeds endpoint cap) | 44.869 / 83.552 / 172.071 | 47.121 / 80.537 / 92.698

Sorted repeated median 52.2% lower (4.399 ms synthetic helper saving); actual cap unique and unsorted medians do not regress. Beyond-cap unique stress p50 +5.0%. Shared host tails are noisy; no p95/p99 or live UI/render, network, scan/order latency claim. Actual account distribution unknown. Native Blood raw IPC benchmarking was slower than incumbent JS and does not justify migration; no Blood dependency in this patch. See separate J103 frontend suitability report.

## Reproduction
- Exact baseline directory in `J104-verified-dir.txt`; isolated frontend-only candidate in `J105-learning-memo-dir.txt`; baseline contains no source modifications except appended regression test for demonstration.
- `git apply --check` from exact J104 succeeds. Patch SHA `fc647f18725a269cde0b8be2d7ceb23f73eb37f1855eefc498b49cbbdc827e6f`.
- Output and benchmark JSON: `J105-learning-memo-parity.json`, `J105-learning-memo-benchmark.json`. Script, logs beside report. No network/provider/production actions or push.

## Final focused tests
Baseline on exact source with new parser-call-count expectations: all three fail (unnecessary validations). Candidate: six actual component/clock/evidence test suites, 38/38 passed including new memo regression tests and original render/clock evidence tests. See `J105-learning-memo-baseline-final.log` and `J105-learning-memo-focused-final.log`.

## Integration
17 changed files; patch SHA256 48b9fa6cd5de7116244c4470c2e5fd6e86ea30781e0e27e63c4bf231dd4a58b4, Git blob cef030b330c6761cf15b762a2e109bb50376c6fe. Cumulative 462-file blob manifest SHA256 c15dd16a2b9f1956b6a46facbaba671c8c88973f4ac238db9a9789a6b85d7ea2, 917-file filtered SHA256 fe519a55ab10d5c9475a4741fca0b23afd8e90bf135d6a9bb1e699d73dcc5ccd. Independently reconstructed clean apply and exact final manifest.
Final Early Finding integrated-candidate timing (direct resident verifier only; previously marked pending): 2,500/2,500 exact regular-precision complete raw receipt outcomes across 46,763 rows and 269,414 events (834 accepted/1,500 reject/166 replay). Known chronology corrections separately verified in 20 actual resource/page cases. Interleaved valid direct verifier p50/p95/p99:
| Ticker rows/events | Before ms | After ms |
|---|---:|---:|
|84/514|.369/.645/1.283|.272/.652/1.760|
|840/4,908|4.384/24.580/25.782|2.251/18.318/20.307|
|8,400/48,219|41.644/242.733/242.733|20.326/41.112/41.112|
All valid 2/10/100 receipts accepted each repeat. 26.3/48.6/51.2% median reduction; small tails slightly worse. No actual page paint, provider, scan or filled order latency claim.

Full independent integration: 5,555 backend passed, 15 skipped, 154 deselected, 128 subtests; 914 frontend passed across 50 suites; optimized web build passed. Exact 917-file filtered source manifest unchanged after tests and build. Main unchanged; no VPS deployment or live quote/order data access.

Immutable review patch commit `71bd72157d033d22195d5782bf0084a068b1f34c`. [Review patch](./CCTT_Legacy_Scanner_and_Clock_Integrity.patch). No live deployment authorized or attempted.
