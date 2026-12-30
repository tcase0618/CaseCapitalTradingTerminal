# CCTT J+104 — Tab evidence and Company Profile integrity
Review-only consolidation from exact J103. No live provider/broker requests, order actions, authority/strategy changes, deployment or main merge.
## Confirmed actual page faults

1. Intel mounted page threw TypeError when scanner response contained raw object ticker with non-callable toString/valueOf, suppressing valid neighboring tickers. New typed scan-row projection preserves valid ticker rows, makes malformed score/labels/signals unknown, prevents missing labels manufacturing fusion credit, marks partial source coverage unknown instead of observed zero, retains valid prior response when latest shape invalid; valid empty replaces prior. Existing scoring on valid values and explicit watch/producer behavior unchanged. Fused values normalize only primitive numbers/text; auth-scope change clears prior payload and pending old news response cannot write into new scope.
2. Contracts mounted page threw TypeError coercing malformed amount object, preventing valid neighboring rows. Typed value/identity projection retains mapped rows and known fields, explicit aggregate unavailable for malformed/missing/duplicate evidence, does not invent count or amount from malformed row; prototype-shaped agency/ticker labels no longer mutate aggregation map inheritance. Nested malformed subaward amount no longer produces false zero Sankey; show mapped flow unavailable. Request scope and auth change reset retained modal and data; same-scope provider/soft failure retains previous data with unavailable label. No capital, score, routing or broker behavior.

## Tests and exact workload
- Exact J103 baseline: 2/2 newly reproduced regression tests red (both actual page exceptions). Corrected final: 58/58 focused tests across IntelTabDisplayAudit and ResearchDisplay, including 6 added cases (2 original repro plus nested malformed, warm stale→valid empty, valid neighbor/no fake score, prototype-safe map).
- Mounted actual pages with 84 valid raw fixture rows; alternating AB/BA order, two warmup plus ten measured pairs; **exact complete rendered text and sorted mocked GET URL list** each run. No provider calls, no live browser paint, no new writes. 84 contract rows rendered, 84 scanner rows count observed (Intel displays default lane subset). Timing includes React mount/flush against JSDOM on shared host. P95 nearest rank for 10 observations = maximum.

| Route | Before p50 ms | After p50 ms | Before p95 ms | After p95 ms | GETs unchanged |
|---|---:|---:|---:|---:|---:|
| Intel | 50.397 | 53.627 | 161.670 | 111.338 | 17 |
| Contracts | 167.067 | 178.509 | 228.903 | 292.236 | 1 |

No claimed speed win: typed guard/projection correctness costs a small median overhead in this mock; tail variance high. Root integrated test/build is separate. Keep native/UI language unchanged; Blood frontend experiments were slower overall.

## Reproduction
- Exact baseline and final test logs J104-frontend-baseline.log and J104-frontend-focused-final.log. Raw timings J104-intel-timing.json, J104-contracts-timing.json, J104-frontend-timing.log.
- Timing-only append tests J104-intel-timing-test.jsx / J104-contracts-timing-test.jsx (excluded from patch), copy original exact IntelPage.jsx to IntelBefore.jsx and ContractsPage.jsx to ContractsBefore.jsx within isolated scratch source. Run npm test -- --watchAll=false --runInBand --runTestsByPath src/components/IntelTabDisplayAudit.test.jsx src/components/ResearchDisplay.test.jsx --testNamePattern='J104 synthetic paired timing' with INTEL_TIMING_REPORT and CONTRACTS_TIMING_REPORT output paths set.
- Comprehensive source and observed route inventory J102-frontend-inventory/FRONTEND-AUDIT.md and TAB-READINESS-AND-BLOOD.md. Current uptime, every operator command, physical browser responsiveness and final live endpoint/provider data not asserted.

## Company Profile actual route
The first discovery label was incorrectly populated from the newest retained performance record rather than the original first-sighting ledger. Invalid first price comparison could throw before guard; nonfinite/overflow marks could cause HTTP serialization failure. The exact ticker-bound first-sighting ledger supplies canonical ET calendar date (optional aware timestamp must agree and not be future), known finite positive numeric first price, safe signal text and score. Missing or contradictory evidence explicitly unknown; current quote must match requested ticker, finite positive prices only, no invented previous close. Existing latest performance record, discovery count, valid first-alert values and valid percentage change preserved, no new provider or DB I/O. 15/15 original ASGI fixture failures including 5 HTTP500; all 15 corrected and 35 focused passed including tracker/auth. Same DB and provider calls; no real scan timing claim.

## Integration
6 files changed; patch SHA256 a70e94784f56b3a00a4e276e86707cabfe8bf617bef7cf0352b5d17639a2c6a1, Git blob d3e1643b581080ab715ac65463944a51a3742f04. Cumulative 458-file blob manifest SHA256 7cbdd34ffa495846f4da76b8248bb884236652cdd236a8d826d17b73d5b2db85, 913-file filtered SHA256 a596b71d04dada6b1406ac3e808e2c5b6639d44950792330809290637513b679. Independent exact reconstruction and clean apply pass.
No measured live scan-to-fill time, broker or provider availability; current results are synthetic actual-route regression and timing only.

Full independent tests: 5,539 backend passed, 15 skipped, 154 deselected, 128 subtests; 871 frontend passed across 48 suites; optimized web production build completed. 913-file filtered source manifest unchanged.

Immutable review patch commit `dbd1ac557d86677d044a3d772dc4fb22e5f81ddc`. [Review patch](./CCTT_Tab_Evidence_and_Ticker_Profile_Integrity.patch). No live deployment authorized or attempted.
