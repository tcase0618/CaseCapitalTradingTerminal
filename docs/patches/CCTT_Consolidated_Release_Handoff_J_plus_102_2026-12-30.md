# CCTT J+102 — retained filing efficiency and evidence scope

Review-only candidate from exact J101. No live broker/provider/network requests, strategy threshold changes, order actions, deployment, settings, main merge, or live latency claim.
 
## Lottery local filing windows
The incumbent _enrich_docket used paired independent per-ticker retained financing-document lookups (capped five documents per ticker). New existing-Postgres-adapter specialized local read batches up to32 independently scoped requests, union precise per-request 90-day conditions using the existing compiler/iterator/matcher/projection, maintain stable created_at/doc_key tie and each top5. Host samples actual separate lookup clock for each candidate immediately before its batch; no shared/fabricated date, no snapshot completeness claim. Legacy unsupported regex/options title matching semantics deliberately unchanged; raw disclosures no proof of issuance, old precaution policy unchanged. Other adapter/fakes use original scalar-pair path, errors/cancel abort before scan publication. Bounded memory per request + one page and transient append; no global cap. No provider queries.
 
| Controlled actual adapter fake SQL transport | Before | After |
|---|---:|---:|
| 84 candidates / SQL fetches | 84 | 9 |
| 84 rows p50, 0ms mock I/O | 82.70 ms | 34.90 ms |
| 84 rows p50, 2ms mock I/O | 240.01 ms | 65.25 ms |
| 220 candidates / SQL fetches | 220 | 25 |
| 220 rows p50, 0ms mock I/O | 207.96 ms | 82.74 ms |
| 220 rows p50, 2ms mock I/O | 684.16 ms | 169.24 ms |

Same full outputs and wire rows (259/676) every tested repetition under identical frozen observed clocks; exact microsecond cutoff differences, malformed ticker direct list membership, duplicate scope, tied rows/caps, failure and cancellation checked. Existing code actual Postgres mapper but simulated transport not production Postgres/query plans. Five new focused, 119 broad focused passed. No live scan-to-fill claim.

## SEC qualification scope
Incomplete selected Core in actual strategy screeners silently fetched unrelated mutable latest scan and inherited unrelated narrative signals. Explicit qualifier-only context never latest-fallback; retain SEC discovery when selected Core missing/incomplete, narrative reference unavailable and no unrelated Core signal bonus. Standalone latest-scan behavior and valid pinned snapshot unchanged. Source-health receipt reports which actual returned rows bind to Core, otherwise unavailable/unknown. No provider clock/order/authority changes.
 
| Actual mocked qualifier, one candidate | Before | After |
|---|---:|---:|
| Valid scope local reads | 1 | 1 |
| Valid scope native score | 62 | 62 |
| Valid scope p50 | 6.876 ms | 6.860 ms |
| Invalid scope local reads | 2 | 1 |
| Invalid scope narrative score | 77 (borrowed) | 32 (base) |
| Invalid scope p50 | 13.168 ms | 7.041 ms |

30 repeats simulated 5ms local read delay, p95 valid noisy12.708→39.421, invalid21.675→9.973ms. Invalid scope still retains one research candidate. 103 related tests; five direct baseline failures and positive outage control, additional malformed context test. No valid-path speed claim.

## Options Desk retained display
Existing risk/position pairing filtered both full arrays for every position on each render. Plain object mapping also let a __proto__ symbol inherit another position hard-stop result; invalid raw trade symbol/status or theta object crashed the page. Index exact case-sensitive symbol keys with Map/null-prototype state, preserve unique route, quantity, exact pair and existing time/freshness checks (120-second boundary re-evaluates each render), duplicate/absent risk pairing unknown. Malformed display values explicitly unavailable; no new risk authorization. Position entry/mark/P&L stay broker-position fields; conflicting retained trade donors cannot choose a chart root by row order, consistent donor/unique evidence only. No provider requests or order control changes.
 
| Actual component synthetic repeated position selection | Before p50 | After p50 |
|---|---:|---:|
| 84 positions | 45.07 ms | 29.97 ms |
| 250 positions | 88.72 ms | 68.73 ms |
| 500 positions | 193.45 ms | 158.46 ms |

Same final rendered text SHA each cohort, 15 repetitions, zero GET/POST triggered by selection. p95 204.64→46.01,132.40→114.40,281.09→248.44ms respectively. Separate raw risk-history+join 84 .539→.088ms;5003.626→.503;200054.669→3.096. Actual mounted mock React component, not live browser render or broker speed. 365 exact raw legitimate/negative evidence comparisons plus intentional malformed defects/freshness tests; three original page regressions, two contradictory chart donor order cases. 

## Shared sell accounting proof
Both passive performance endpoints could previously count the full same posted sale against multiple entry lots, even if individual arithmetic looked coherent. Unique verified legacy claims unchanged; shared IDs require bounded saved matched-lot and actual posting evidence with exact account, ticker, owner, quantity/cash/time and allocation reconciliation. Genuine FIFO splits preserved, contradictory aggregate overclaims unknown, no guessed cash, no active writes or broker calls. 93 focused tests.

|84 rows, both actual endpoints (mock saved DB)|Before|After|
|---|---:|---:|
|Unique supported P&L|$84|$84|
|Valid FIFO shared-sell P&L|$126|$126|
|Unsupported repeated whole sale|False $1,512|Unknown (0 accepted)|
|Unique p50|8.083 ms|8.293 ms|
|Valid shared p50|7.274 ms|17.661 ms|
|Inflated shared p50|8.544 ms|18.838 ms|

31 reps, shared checks add two bounded saved reads per endpoint; unique path no extra reads. Correctness cost, not speedup. No real account outcome asserted.

## Atomic funnel persistence
Previous generic find-then-upsert allowed conflicting first writes and changed cycle summaries without coherent event/audit publication. Separate specialized existing-schema transaction, same-cycle advisory lock, deterministic key order, bounded snapshot/audit proof, exact payload manifest, atomic batches up to100 with insert-only keys and returned-key check. Exact replay no writes; conflicting/partial/orphan/malformed packet fails without overwrite or false successful receipt. No changes to general store upserts or execution route. Complete legacy snapshots keep narrower evidence; audit-only unknown keys are not full-scanned. 54 focused tests through actual adapter and fake transactional pool, failure/partial ack/cancellation rollback/concurrent replay. No real PostgreSQL parser/server/query-plan verification.

|PM events|SQL calls before → after|Mock p50 before → after|
|---:|---:|---:|
|16|51 → 4|5.811 → 2.012 ms|
|84|255 → 4|37.665 → 7.533 ms|
|256|771 → 6|95.979 → 38.489 ms|

Same valid logical snapshot/audit payload and key hashes except intended manifest/storage clock, 21 reps no simulated I/O delay. 256 p95 131.311→133.178 ms (no tail improvement claimed). Pool acquires per packet 51/255/771→1; exact replay 3 operations, zero writes. Conflicting previous replay changed data; now rejected. Mock transport, not verified actual PostgreSQL or full scan latency.

## Exact integration
18 changed files consolidated from independent J101 base reconstruction. Patch SHA256 9321059dcc9cec94ddec01851261f966c05975b57e0a2ef988e547eb6734c84d, Git blob 3ca6ca054020214e65d00a38b728555e8405a933; cumulative 455-file blob manifest SHA256 8c97d8ad364c7ec22c712c19774a94c8781d99a2ff850badfe12760493c32b0f; 910-file filtered source SHA256 e0a639e9b4d17ce73407e943a5d406a9a5aeafdf6d5ab958d9f12d92b62f1c2a. Exact independent apply-check, reconstruction and all changed blobs verified.

No new live scan-to-fill measurements. Main/VPS unchanged; all timing references controlled local stages only. Review candidate, separate release verification required.

Independent consolidated suite: 5,518 backend passed, 15 skipped, 154 deselected, 128 subtests passed; 849 frontend passed across 47 suites; optimized frontend production build succeeded offline. Filtered 910-file source SHA checked unchanged post-suite/build.

Immutable review patch commit `3eae780990ad9578e19a63fa98bb1df28d225466`. [Review patch](./CCTT_Retained_Source_Persistence_and_Performance_Integrity.patch). No live deployment authorized or attempted.
