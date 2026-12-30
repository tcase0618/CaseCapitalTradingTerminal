# CCTT J+107 — Kronos retained outcome and Quality scoped receipt integrity
Review-only exact J106 consolidation. No active model/strategy/scoring changes, live provider, broker, command, settings, VPS deployment or main merge.
# J107 Kronos retained calendar: exact issued-prediction/target binding and bounded reads

Exact offline J105 filtered source SHA256 `fe519a55ab10d5c9475a4741fca0b23afd8e90bf135d6a9bb1e699d73dcc5ccd`; patch `J107-kronos-calendar.patch` SHA256 `b0a7fd4e23d4b3f63df3227010c81c5174dc2bca4e937b1968ed678fd51bb59c`, full prior manifest and git apply --check verified. Actual GET `/api/kronos/calendar` exercised only via local ASGI and controlled SQL transport with actual PostgreSQL compiler, projection, windowing and final matcher. No provider, prediction creation, calibration, active strategy/scoring, order, live database or VPS action.

## Reproduced problems
- Old calendar scanned/reparsed every prediction for every day, and asked for all outcomes in one unbounded `$in` predicate. It attached stored outcomes by prediction ID alone, overwrote duplicates by iteration order, counted duplicate prediction rows multiple times and even used invalid clocks as first-day observations. Foreign symbol/model/timeframe/issue/target and wrong completed bar or malformed numeric outcomes could still be counted as resolved. Month summary counted outcome rows, not matched unique valid predictions. An outcome read failure could fail the entire route.
- 14/15 initial new actual HTTP fixture assertions failed on incumbent; one offset case already passed legitimately. Final new suite adds future visible unverified, initial DB outage, 601-query bound, daily early/calendar-close binding and malformed identity/noise checks. Final 53 focused tests passed including previous existing contract/status tests.

## Narrow change
- One ET issue-date partition. Existing storage adapter compares ISO strings lexically; query a one-date margin and postfilter exact timezone-aware ET month once. Never backfill a bad clock into day1. Future/missing-target or incomplete rows still appear as unverified issued rows where exact issue day identifiable. Duplicated prediction IDs cannot earn outcome credit; raw per-day/month row count and unverified rows remain separate. Exact existing valid predictions and outcome math unchanged.
- Bound outcome lookup to <=256 distinct IDs per query, no cap on matching outcome rows. Only unique exact model/symbol/timeframe/issue UTC instant/target UTC instant/forecast/cone/noise and actual completed exchange bar with finite numbers can be graded. A date-labelled daily bar retains old exchange-close semantics. Memoize repeated target-bar exchange checks within this request. Existing scorer formulas not changed; invalid or overflow metrics withheld. Duplicate outcome IDs, malformed and failed reads become unknown, not loss or pending. Known absence of outcome is explicitly PENDING. Partial day `UNVERIFIED` status; valid observed subset supports its proof but no implied completeness. Status overview does not publish a full-calendar scored-day count if coverage partial. Initial DB failure returns ok:false/days[]/summary:null/unavailable receipt.
- Additive `calendar_receipt` `KRONOS_CALENDAR_RETAINED_V1`: OBSERVED_SCOPE_ONLY/PARTIAL/UNAVAILABLE; model_version, observed clock, basis retained issued predictions and bound completed bars, research_only true, execution_effect none, population_complete false; candidate/outside/invalid/duplicate/outcome counts and unverified predictions. UI consumer separate and coordinated with specialist. Active candle_accuracy/learning unchanged; their validity is not certified by a display fix.

## Controlled same-workload time and exact prior valid projection
Three repetitions each, same warm exchange library, fake SQL transport; legacy response SHA-256 calculated after removing only additive coverage fields. Exact digest equal in both versions on both workloads. Comparison is local simulated route latency, not actual PostgreSQL/browser/VPS or scanner-to-order latency.

| valid rows | J105 p50/p95 ms | J107 p50/p95 ms | clock parses | SQL fetches | max outcome IDs/query | memoized exchange bar checks |
|---:|---:|---:|---:|---:|---:|---:|
|84|27.141 / 28.521|34.621 / 56.792|2604→535|7→7|84→84|0→1|
|601|974.524 / 1113.054|796.463 / 801.179|18631→3637|39→41|601→256|0→1|

Large scope improved ~18.3% median while bounded queries protect parameter growth; small workload slower due new validation. Do not claim uniform faster latency. Fake SQL matcher scales differently from live PostgreSQL; cold exchange-calendar library and actual provider/network not measured. Timing script `J107-kronos-calendar-bench.py`, exact raw result `J107-kronos-calendar-bench.jsonl`; focused results `J107-kronos-calendar-focused-final.log`.
# J107 Kronos calendar additive retained receipt UI

Exact J106 independently reconstructed filtered manifest f44276c2285de82caf709979965ac7fa09c8eccba56585abb7823108d44427f5. Companion backend J107 KRONOS_CALENDAR_RETAINED_V1 contract confirmed. Review-only frontend patch J107-kronos-calendar-frontend.patch SHA256 d6435d03beb5379b24229abf8a641ca307911cbc6ecf4951e9154d162437d784. No model math, score policy, provider, order, mutation, settings, live browser, or deployment changes.

Actual baseline 6/6 regressions failed: unavailable calendar gave Good Days 0; legacy/missing receipt accepted displayed GOOD counts; partial month grouped unverified with pending; exact observed empty lacked returned scope label; mismatched month could donate proof; forecast memory null scored days became 0.

## Repair
- Bind exact requested year/month, version/model identity, explicit calendar-valid zoned observation clock, research-only/no execution/population completeness flags, returned count fields, distinct calendar day identities and day counts; reconcile full month with summary and receipt counts. Partial/unavailable/legacy/contradictory scope never shows global zero Good/Bad/count or weekly score. Genuine observed retained empty query shows zero only within returned scope.
- Actual backend partial receipt preserves validated resolved subset and valid neighboring days. UNVERIFIED day does not count as GOOD/BAD and its direction outcome is identified as subset when present. Pending predictions remain successfully observed missing outcomes, separate from unverified prediction IDs and raw issue rows. Numeric values remain visible only where backend proof scope supports them; malformed/untrusted legacy day actual/win fields withheld, duplicate day identities never choose arbitrary donor.
- Global hit-rate/weekly score remain unknown on partial; direction/cone validated subset rates are explicitly labeled and absent if zero resolved. Calendar memory null/unknown stays unknown, numeric observed zero preserved. Current auth context change aborts old calendar request; late old response ignored. No extra provider calls or command actions.

## Verification
51/51 focused tests across ResearchTabsDisplayAudit, KronosPage, ChartIdentity. 10 added actual page cases: original six failures plus mixed valid/unverified day proof, duplicate-day isolation, observed memory zero, auth-scope cancellation. Baseline J107-kronos-ui-baseline.log, final J107-kronos-ui-focused-final.log. Root integrated build/test and browser fixture verification separate. No frontend speed claim, no trading edge or market performance inference.
# J107 Quality scheduler action receipt and identity isolation

Exact J105 reconstruction filtered manifest fe519a55ab10d5c9475a4741fca0b23afd8e90bf135d6a9bb1e699d73dcc5ccd. Review-only patch J107-quality-receipt.patch SHA256 7d81d34d1594b51b578af8031756612839841ae410288ceeed6c8b84e2ead842. No live action, provider, broker, order, settings, deploy, or shared guardedPost behavior change.

## Actual page evidence
Six baseline regression tests failed: wrong key, generic ACK and malformed receipt clock were not rejected; duplicate source IDs gave ambiguous enabled repair buttons; bare watchdog ok:true looked accepted without a persisted event; actual standby outcome was not explicitly separated from current source health.

## Targeted correction
- Repair receipt exact requested key, known successful outcome, explicit valid ordered clock, finish not before local action submission. Clock inconsistency or old receipt stays unconfirmed, not proof command failed, and does not retry.
- Watchdog validates exact returned request flags, scoped unique source keys and repair receipts, persisted event clock, attempted/returned-ok summary reconciliation, maximum requested 8, before/after stale counts and receipt interval. A watchdog may legitimately return ok with failed repairs: show X/Y returned ok, explicitly not current source health.
- Duplicate/malformed source identities remain visible, disable only ambiguous corresponding repair controls. Valid unrelated stale source retains its original explicit control and confirmation. Registry counts unknown if malformed identity scope; invalid duplicate row cannot imply verified Live or Clear. No global suppression of unrelated controls or underlying operations. No additional requests; exact valid command behavior retained.
- Old transport-scope command acknowledgement cannot populate new scope UI. Existing refreshed auxiliary data remains independently observed, never implied by action ACK.

## Validation
Exact baseline J107-quality-baseline.log: six red. Final J107-quality-focused-final.log: 63/63 focused actual page suites (FrontendEvidenceReceipts + ResearchTabsDisplayAudit), 11 added tests including duplicate/out-of-scope watchdog, valid partial success, malformed source neighbor, old same-key receipt, valid standby. All actions mocked with explicit confirm; no live calls. No speed claim; correctness-only on a small registry. Root integrated testing and real-browser diagnostics separately in progress.

## Integration
8 changed files; patch SHA256 ced9259eed3d64963da99c7ff826c9961e4bf78888e20f5c0eff425dea1dbca4, Git blob 142185e4fa1749e790a3a1eb277acad2a657b715. Cumulative 467-file blob manifest SHA256 243fbff2c74393d3a106c7cf7f6f77beef0b16fb128b7f3043528a8995e73746; 922-filtered source SHA256 38028d00a7bc50dba30dad0a2efc46e98fdb2ce2e6dee80dccf826be5ab48a19. Independent exact reconstruction and clean apply. No live scan-to-fill timing, actual browser responsiveness or provider state measured.

Full independent integrated regression suite: 5,588 backend passed, 15 skipped, 154 deselected, 128 subtests; 949 frontend passed across 50 suites; optimized web build passed. 922-file filtered source manifest unchanged after test/build.

Immutable review patch commit `3c51e7708b25c12fb5d40546c89128cdad0f8699`. [Review patch](./CCTT_Kronos_Calendar_and_Quality_Receipts.patch). No live deployment authorized or attempted.
