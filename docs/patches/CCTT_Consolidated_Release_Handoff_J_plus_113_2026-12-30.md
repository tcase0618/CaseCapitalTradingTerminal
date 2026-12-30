# CCTT J+113 — Macro source-period integrity and visible-page read admission
Review-only exact J112 integration. No live provider or broker request, no settings, commands, order/score/authority changes, deployment or main merge.
# J113 Macro display — exact calendar comparison, response-scope truth and stale duplicate fanout

Exact offline J111 source manifest SHA256 `2cad48201b8eeb22cf934e92ad624039b662df6b9a0cf2905cad0fcbade10faa`; patch `J113-macro-evidence-BE.patch`, SHA256 `b6990c05601267b5c9d08cc0af4d29ac82717602dc04e45fa799d394cb3280ef`; full prior manifest and git apply --check verified. Actual `/api/macro/overview` exercised via local ASGI and synthetic HTTPX MockTransport; no real provider/network, DB, VPS, brokerage or order action. Macro module is the display-only route; active macro/order policy elsewhere untouched.

## Reproduced defect
- FRED YoY fallback used `rows[12]` when no same-calendar-month previous-year observation existed, confusing the twelfth surviving row with the actual elapsed year. PAYEMS monthly job creation subtracted previous available row irrespective of missing month. Synthetic gaps made the old route display misleading derived rates. Explicit wrong-country/indicator World Bank rows and wrong-series FRED responses were accepted as requested coverage. Provider configuration booleans are not proof of usable values; LSE is not actually requested by this overview.
- Same exact World Bank direct and proxy endpoint could be requested a second time when the first valid numeric/date response was too old to score (seven non-Taiwan debt series and World current account). When first response failed or returned unusable/partial rows, existing fallback retry can recover; must not remove that independent evidence.

## Narrow changes
- Exact calendar month/year reference on FRED transforms (year-over-year same month; monthly job creation immediately previous calendar month including year boundary). No ordinal fallback or invented recent value, ambiguous multiple dates in same month invalid. Reuse the comparison already calculated, skip reparsing unrelated months, keep existing calculation formulas and fallback chain. Existing valid complete datasets retain exact values, regions, indicators and scoring. Explicit provider ID mismatch excluded, correctly scoped neighboring rows retained; legacy rows without returned IDs are still request scoped, never falsely labelled matched-response identity. No guessed ISO2->ISO3 alias. Response receipt `MACRO_OBSERVATION_SCOPE_V1` records exact source ID, country, observation date, comparison period, identity status RETURNED_SCOPE_MATCHED/REQUEST_SCOPE_ONLY, returned and usable row counts, partial scope status, bounded population false, research-only/effect none. Missing comparison or mismatched source falls through existing provider/proxy routes, not a newly invented score.
- Reuse only a clean, already observed identical stale WB response when fallback query country and series match exactly; empty, failed, malformed, conflicting or partial stale responses still retry as before. One shared client, 14-second timeout and existing asynchronous fanout preserved; no global/provider caching or new dependencies. Existing provider booleans retained for config compatibility; additive `MACRO_PROVIDER_SCOPE_V1` with selected display row counts and NOT_REQUESTED LSE (even if configured). Display row counts do not claim live provider uptime or complete coverage. No new data source, region or metric removed. Mapping/entitlements of every upstream series remain unverified offline; source scope fixes do not certify all economic-label definitions.

## Verification
Initial 5/6 new actual-route assertions failed on incumbent; one existing failed-primary→proxy recovery already passed and remains preserved. Final 68 focused tests passed including 14 new source/period/path cases and existing Macro evidence, isolated transport cancellation/client lifecycle, retained ForexFactory display tests. `J112-macro-evidence-BE-baseline.log`, `J112-macro-evidence-BE-final.log`.

Untimed exact J111/J113 ASGI parity fixture `J113-macro-parity.py`, raw `J113-macro-parity.jsonl`; legacy projection digest removes only new receipt fields and actual request generation clock. All responses preserve eight regions and 104 displayed indicator slots, one scoped transport per overview.

| Same synthetic input | Old/new provider GET calls | Legacy projection |
|---|---:|---|
|Complete valid periods/identity|94→94|Exact SHA256 match|
|Every response valid-but-stale or failed FRED|121→113|Exact SHA256 match; eight identical WB retries avoided|
|Failed primary debt then successful fallback|95→95|Exact SHA256 match; recovery retained|
|Partial stale primary debt then successful fallback|95→95|Exact SHA256 match; recovery retained|
|FRED missing YoY/MoM reference period|94→96|Intentional correction; existing WB/proxy fallback preserves usable display coverage|
|Explicit wrong WB/FRED request scope|94→95|Intentional correction; wrong observation withheld and existing fallback attempted|
|Mixed wrong explicit row + valid neighbors|94→94|Intentional correction; selected valid neighbors, PARTIAL receipt|

No timed run while the shared build slot is held. Request count reduction and exact valid output proof, not a live or universal latency claim. The extra fallback calls on invalid data preserve source truth and existing coverage, not a performance regression deduced from hypothetical live requests. No scanner-to-fill latency or strategy profitability claim. Frontend receipt and LSE scope label coordinated separately.
# J113 Macro frontend — selected observation scope and comparison evidence
Base exact J111 independently reconstructed filtered manifest 8ce39f9416d91e118c630f4734bb115ca68ec6d67ccf593f0172b588958c4971; MacroPage SHA identical in J112 staged checkout. Complementary to backend MACRO_OBSERVATION_SCOPE_V1 and MACRO_PROVIDER_SCOPE_V1. No actual provider or live trading network actions; mounted page mocked existing two GET routes and explicit calendar refresh.

- Existing DATA MODEL subheading incorrectly implied LSE data as well as FRED/WB. Exact selected-row provider receipt reconciles FRED/WB visible numeric row counts; explicit LSE configured/not configured versus NOT_REQUESTED, no provider uptime/full census claim. Missing/mismatched receipt unknown, configurable source booleans are not coverage. Existing source/status/signals/score remain unchanged.
- Each selected FRED or World Bank row consumes typed source identity, exact requested series, country scope, observed date, returned/usable counts, matched-response versus request-only identity, partial scope. YOY reference exactly same calendar month prior year and MoM immediately prior calendar month; previous observed period distinct. Reference period shown separately from prior displayed transformed print. Missing/contradictory comparison disables directional arrow; no invented trend. Existing valid values and model score remain raw retained display.
- Typed region/category/indicator projections prevent malformed JSX children, preserve valid neighbors. Duplicate identity withheld rather than picking arbitrary same-key donor. Partial count unknown, no absent feed zero. Reuse already-projected successful model on rendering, no extra provider request or measured speed claim.
- Calendar malformed event object no longer crashes or fabricates countdown. Valid current partial neighbors explicitly context only; genuine prior good data retained separately. Numeric zero forecast/actual remains zero, not pending. Existing saved Forex Factory route and explicit refresh action retained. Session scope abort/filter avoids late old account request.
- Verification 67/67 actual Macro/ResearchDisplay/CalendarEvidence tests across three focused suites; eight new actual mounted regressions. Initial six baseline failed six; expanded exact J111 baseline 8/8 failed. No change to backend calculations, risk/entry policy, source entitlement or execution authority. Real provider coverage, market pricing and VPS performance not established.
# J113 shared display queue priority admission

Exact J112 source, isolated candidate. No live traffic, provider/account credentials, mutation, orders, deployment, dependency change or installation. This is read-only frontend request scheduling, not scanner/order execution latency.

## Reproduced defect
`useDisplayResource.scheduleRead` drained synchronously as each subscriber enqueued, even though the actual transport was deferred one Promise microtask. During one React commit, early decorative shell reads marked themselves started and reserved the limited slots before later visible subscriptions were registered. Queue priority sort could not reorder those prematurely reserved tasks. Exact mounted PerformancePage + **real CrtShell** test with synthetic network/local fake clock confirms: first four dispatched macro, active news tape, discovery news tape, trading-status; two slower decorative reads occupied two of four slots before visible status/Performance data. Direct same-turn earlier-background/later-foreground test also failed on exact J112. This is a dispatch-order inefficiency, not missing data or an API speed defect.

## Candidate
Collect requests enqueued in the same synchronous commit for **one existing dispatch microtask**, then use incumbent priority/FIFO/age eligibility to assign slots. Replace synchronous drain calls with a coalesced `requestDrain` Promise microtask. Transport invocation occurs inside that dispatch tick with synchronous-throw protection, avoiding an extra admission delay. All existing queue timeout, transport timeout, abort/disposal, pending coalescing, error/backoff, freshness timestamps, idle cache, session identity, refresh-after-mutation and global refresh semantics retained; no timer, debounce, request suppression, stale cache change or concurrency increase. 4 total and 2 background slots retained; aged background still eligible under old logic. No changes to command controls or safety post-command refresh (separate observed opportunity intentionally not addressed).

## Reproducible synthetic results
Real mounted Performance + shell, mock Axios, fake clock. 200ms ordinary read, 3,000ms decorative read. Router link/nav metadata mocked only; real page, shell, useDisplayResource and queue. All nine page endpoint completions asserted, all19 distinct total GETs completed without POST. These are deterministic fixture elapsed times, not browser/user/VPS timing or broker throughput.

| Measure | Exact J112 | Candidate |
|---|---:|---:|
| First four decorative reads | 2 | 0 |
| First usable tracker receipt visible | 800ms | 400ms (-50%) |
| All nine Performance endpoint reads complete | 1,400ms | 800ms (-42.9%) |
| Last decorative completion / all 19 complete | 9,000ms | 9,600ms (+6.7%) |
| Total / unique / completed GETs | 19 / 19 / 19 | 19 / 19 / 19 |
| Peak total / background active | 4 / 2 | 4 / 2 |

The intentional tradeoff is up to 600ms later last decorative completion in this fixture; every background eventually completed, existing starvation-aging regression passed, and total/unique reads identical. No data lost, freshness extended or actual network latency claim. First four after change: macro, trading status, execution gate, regime. The full fixture repeat gave identical visible and total completion times after adding exact count and upper-bound assertions.

## Tests
Exact original baseline new tests 2/2 fail on same-turn priority ordering; candidate six focused suites **82/82** pass, including actual mounted page and direct new queue tests, existing display resource and batch tests, Performance and CommandCenter page layout tests. Those existing queue tests cover cancellation before dispatch, ignored abort late response, session disjointness, explicit refresh, queue timeout, transport timeout, bounded/retry policy, aging, global refresh and post-mutation helper behavior. Final mounted retest passed with exact19 and bounded synthetic latency checks; no change to production candidate source after 82-test run, only strengthened new test assertions and last completion logging.

Exact J112 apply check clean. Patch `J113-display-admission.patch` SHA256 `983531f20cd9543ad0b5539cc2f49caae3b2dff3387a7f5779164b81a511cb5b`. Baseline and after logs preserved, final mounted repeated evidence files. No production build by specialist; root integration/full build separately required.

## Integration
8 paths changed; patch SHA256 f1168a7f71b23f164bc01eeeb44b42907fedf74504da1ad270aed410f19ad5d7, Git blob f5f60572127cc2b374b0fc66f84662066e270970. Cumulative 510-file blob manifest SHA256 e501ffd1fa3138d80561a7d5aea0602321c111cc7c6ddccc327b23ef96d100d0; 956-filtered manifest SHA256 62ac54c6ebb34defbf0ef188e16e1e68438c648b01291aca5443121026ef534f. Clean independent reconstruction. Full integrated regression/build pending. No real browser, VPS, network or order latency measured, only controlled workload evidence.

## Exact integrated verification and inherited pacing caveat
Initial full backend run: 5,645 passed, one existing `test_two_401s_on_same_client_refresh_only_once` failed under load (min actual mock dispatch interval 31.4 ms below 95 ms assertion). Exact public_api.py and failing test byte-identical in J112 vs J113 (SHA256 a8b6db1335719d10b5e2f1c1769b53fbadd8ccdd05066fa1a427c8277e31911f and efe6cab74abf2c81e3c6ddf51ee3ec6b2ccc54806ee7c498e2c2bf43aa44a185). Exact isolated prior and candidate both passed. A complete quiet second backend run passed 5,646, 15 skipped,154 deselected,128 subtests; 1,068 frontend tests across62 suites passed and optimized build passed. 956-file filtered source unchanged.
Do not dismiss original failure as random or claim current release live-ready: separate deterministic virtual-stall reproduction on unchanged adapter showed grant-time vs local invocation spacing can compress to 30ms after 90ms preparation delay and an expiry guard before header preparation could permit a stale simulated placement. Actual cause of original timing sample unverified. Separate J114 candidate reanchors local invocation deadline and moves final guard after pure header preparation; its 34 focused tests pass, no live broker calls. It is being integrated and requires verification before any release consideration. J113 is review-only and contains the inherited gap; no main or VPS action. Full link and initial failure retained rather than silently changing test expectations.

Immutable review patch commit `14d1d60944c2cba6f8fbe3a868a630159612a802`. [Review patch](./CCTT_Macro_and_Display_Admission_Integrity.patch). Review-only; inherited pacing issue being corrected separately. No live deployment authorized or attempted.
