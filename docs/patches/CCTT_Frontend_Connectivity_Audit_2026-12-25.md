# Case Capital Trading Terminal — full frontend connectivity audit
25 December 2026 · offline source/contract and DOM integration review

## Executive decision
**Recommend review of the narrow frontend + Public reporting release, not a blanket deployment of the full strategy stack.** The entire navigation registry was exercised against synthetic responses; all resolved binding checks matched the actual FastAPI route registry. Multiple confirmed false-success, retired-endpoint and source-contract defects were corrected. Live VPS, market-data, broker order and native desktop execution remain unverified. No live data pull, order, settings change, restart, main merge or deployment was made.

## Verified scope
- Exact GitHub main: e1912bf355d35ea90cb60c1aa492509fa64229f4; prior reported deployment checkpoint 2f1d7981c367a119184c48b1330cdd2105232189 (not current VPS proof). Main and deployment refs were separately compared and unchanged before the review writes.
- FastAPI OpenAPI registry imported without startup/lifespan under disabled scheduler/execution settings: **285 method/path contracts, 280 distinct paths**, identical in exact-main and combined review source.
- **24/24 workspaces**, desktop-width 1440 and mobile-width 390 DOM scenarios; 3 scenarios each (mixed populated/minimal valid fixtures, HTTP 503 outage, HTTP 200 with ok:false). **144 mounts, 90 tab interactions, 2,310 mocked GET invocations, 117 distinct runtime GET routes, 0 unexpected mutating calls or render exceptions.** Main-only, combined and reporting-only reconstructions produced the same 144/90/117/2,310 counts.
- Static AST review found 165 binding observations (including wrappers and duplicate references), 137 resolved expressions; no precise literal route missing. Expanded six named dynamic commands (halt/resume and Telegram dispatch). Runtime + static union **170 existing method/path contracts**, including **50 distinct mutation route contracts**. Path/method evidence, not proof every account-specific mutation payload succeeds; matrix identifies source lines and runtime observations.
- Tests use checked-in fixtures and synthetic symbols only. Actual route registry captured in terminalApiRoutes.json, to regenerate whenever backend routes change. No provider calls or orders; populated fixture coverage is heterogeneous, not an exhaustive real market payload corpus.
- Browser visual pixel/layout pass not completed: Chromium executable unavailable in cloud shell; independent cloud browser could not reach isolated loopback fixture server. DOM-width checks and existing responsive/navigation tests are verified; real CSS, charts, browser mixed-content behavior, native window integration, keyboard/scroll/viewport performance and production network are not certified.

## Workspace-by-workspace result
Counts include nine shared shell API reads. Each route passed all six fixture/width scenarios, with no live mutation. Internal tabs tested are those in the existing audit register, not every dynamically generated filter, detail, calendar date, hover state or order control.

| Workspace | Route | Distinct GET contracts (desktop fixture) | Internal tab interactions per width | Audit result |
|---|---|---:|---:|---|
| Command Center | / | 22 | 0 | Fixture mount passed; live unverified |
| Scanner | /scanner | 22 | 0 | Fixture mount passed; live unverified |
| Early Finding | /early-finding | 10 | 0 | Fixture mount passed; live unverified |
| Lottery | /lottery | 10 | 5 | Fixture mount passed; live unverified |
| Pharma | /pharma | 14 | 3 | Fixture mount passed; live unverified |
| Portfolio Manager | /portfolio-manager | 28 | 18 | Fixture mount passed; live unverified |
| Trade Floor | /trade-floor | 13 | 5 | Fixture mount passed; live unverified |
| Options Desk | /options-desk | 18 | 3 | Fixture mount passed; live unverified |
| Performance | /performance | 18 | 0 | Fixture mount passed; live unverified |
| Learning | /learning | 15 | 0 | Fixture mount passed; live unverified |
| Trade Engine | /tf-engine | 11 | 0 | Fixture mount passed; live unverified |
| Intelligence | /intel | 19 | 0 | Fixture mount passed; live unverified |
| Contracts | /contracts | 10 | 0 | Fixture mount passed; live unverified |
| SEC Filings | /sec | 10 | 0 | Fixture mount passed; live unverified |
| Earnings | /earnings | 11 | 0 | Fixture mount passed; live unverified |
| Geopolitical Risk | /georisk | 12 | 0 | Fixture mount passed; live unverified |
| Macro | /macro | 10 | 1 | Fixture mount passed; live unverified |
| Kronos | /kronos | 29 | 5 | Fixture mount passed; live unverified |
| Case Court | /case-court | 12 | 3 | Fixture mount passed; live unverified |
| Audit Logs | /audit-logs | 10 | 0 | Fixture mount passed; live unverified |
| Data Quality | /quality | 12 | 2 | Fixture mount passed; live unverified |
| Truth Review | /truth-review | 12 | 0 | Fixture mount passed; live unverified |
| Settings | /settings | 17 | 0 | Fixture mount passed; live unverified |
| Company Profile | /ticker/:ticker | 16 | 0 | Fixture mount passed; live unverified |

Detailed per-workspace and mutation-path evidence: [API connectivity matrix](./CCTT_Frontend_API_Connectivity_Matrix.csv). Shared shell routes: admin/trading_status, execution_gate/overview, news_intel/latest, trade_floor/regime, v32/conviction, v32/dark_horse, v32/lottery/current, v32/macro, v32/x_factor.

## Confirmed defects and tested repairs
| Priority | Workspace / path | Before | Repair and evidence |
|---|---|---|---|
| P0 | Web transport / config + StartupGate | Empty web REACT_APP_BACKEND_URL fell through to a hardcoded remote HTTP address, bypassing nginx /api; HTML 200 could count as backend status. Restored operator session rendered child effects before bearer setup. | Web defaults same-origin /api, explicit configured desktop/dev addresses unchanged; actual bot.online boolean required for backend receipt; child workspaces wait for session transport configuration. Regression reproduced missing bearer in child before fix. |
| P0 | Native local Tauri transport | Axios bridge discarded Authorization when invoking Rust local API request; backend gate requires bearer. Request coalescing keyed on method/path only. | Separate review-only native patch forwards bearer to loopback port 8001 only, validates request/header, scopes in-flight GETs by identity. Four JS tests pass; two Rust tests supplied, native compilation/machine replay still required; not included in verified web stack. |
| P0 | Command Center / shared display | HTTP 200 ok:false payloads recorded as successful data. Synthetic failure labeled 13/13 sources loaded. Launch actions could report COMPLETE on rejected scan. | Failed receipts retain last successful data and time; structured diagnostic checks remain inspectable but degraded. Same Command Center replay shows 0/13 loaded, 13 failed. Launch and scanner buttons validate receipts/confirmation; no backend authority modified. |
| P0 | Global HALT/RESUME | No matching nested trading-state validation; ignored HTTP-200 contradictory result; uncaught failure. | Require matching returned trading_enabled and no explicit nested failure; display unconfirmed outcome, refresh, suppress duplicate clicks during request. Tested both directions with mocks; no actual halt/resume. |
| P0 | Options Desk / Tail | Manual fire accepted ok:true without order ID; network rejection unhandled. Last-good account could keep firing enabled after refresh failed, and disappeared selection could fall onto another ticker. | Explicit action confirmation, order ID receipt, submitted not filled, unknown or failed outcome, account/candidate source failure prevents new manual order from that view; valid candidates/discovery remain. Explicit selection does not silently switch. Risk/sync receipt validation; tests cover existing payloads, cancel, missing receipt and account outage. |
| P0 | Trade Floor legacy CLOSE | Endpoint intentionally returns 410 for every request; active button implied executable. Unmounted PM diagnostic had equally retired dry/paper probe handlers. | Legacy holding still visible as read-only; no replacement Public order route invented. Removed dead probe controls from dormant diagnostic. Actual offline handler calls confirmed close/probe/manual_send/execute_pm_ticker all 410. |
| P1 | Quality / QC | Backend blocker rows are objects, UI accepted only strings (zero blockers, malformed warning); SCOPED_BLOCK painted green. | Accept typed rows or string labels, count exactly, unknown on malformed, only ALLOW + known zero blockers gets green; scoped block stays red. Reject malformed QC refresh, preserve last good. Guard repair/watchdog actions and show failure instead of uncaught errors. |
| P1 | Performance | Refresh endpoint updates current price cache and returns tickers_refreshed/tickers_missing or refreshed:0; UI read first_seen_updated/failures and falsely said entry prices updated. | Use real returned fields, distinguish empty universe, explicitly preserve original entry prices. Backend endpoint unchanged. |
| P1 | Settings / Learning | Cloud desktop could offer local Force Boot; backend refresh accepted missing receipts; shadow learning/reset could claim completion without required acknowledgment. | Local boot enabled only explicit loopback desktop and confirmation; cloud/browser cannot invoke local boot. Require timestamped status receipt; label shadow-only report and require reset receipt. |
| P1 | Lottery / Pharma / Truth Review | Scan or packet/refresh could display success on incomplete responses; truth ledger failure converted unknown to empty. | Checked Lottery scan receipt, require both Pharma scan and shock counts, validate Truth Review packet/overview and report failures; no silent empty ledger failure substitute. |

## Release candidates and tests
- **Artifact #36 (web frontend / UI integrity)**: [patch](./CCTT_Frontend_Connectivity_Review_after_exact_e1912bf.patch), SHA256 bab50e33839ee094838b51c4bb0fe4f493b6bfe34adcb6e9db1e7e7213d09873, Git blob 9ba052f8d0f1a0c7e4e5bc7f2953e1a9d3beecd1. Immutable source aecf7194b1b3be3bd24d397ca36d8d3facade933. 27 changed files, clean independently replayed with fuzz=0 and byte-identical to candidate. No backend Python or order execution code changed.
- Exact-main + #36 independently applied and **403 frontend tests / 32 suites + production build compiled**. Full #1–36 combined: **431 frontend tests / 32 suites + production build compiled**, previously verified 2,396 backend tests unchanged. Net new 162 frontend tests vs previous combined 269. Narrow reporting candidate exact-main + #13 + #26 + #27 + #29 + #36 independently applied: **429 frontend tests / 32 suites + production build compiled**, earlier 1,785 backend tests unchanged. Preferred review candidate: prior Public account, membership, protection and cross-broker display fixes present without wider strategy changes.
- **Native desktop local auth bridge (separate candidate, not #36)**: [patch](./CCTT_Desktop_Local_Authorization_Bridge_REVIEW_ONLY.patch), SHA256 b6d30f092049146e6566a0389a79d964edd0b5963198832247ba15bd5697f0c5, blob afce57b80b246d879c20688f2b396ec97c2f3691, immutable source 3afcccfe1215964ed4ca4af5848153edfc1eee4f. Exact main clean replay verified; 4 browser-adapter JS tests; Rust/toolchain unavailable in cloud. Compile/test Rust locally before packaging. Do not treat as verified installer.

## Remaining release gates / what cannot be certified offline
1. **Real endpoint and account visibility.** Exact VPS process SHA, served frontend bundle, API/TLS origin, authorized operator session, account continuity, live provider freshness, price/quote subscriptions, active protections, and order/fill reconciliation remain unverified. No authenticated live API or broker polling in this audit; several apparent GETs can repull or persist data, so no production-wide navigation sweep without safe operator scope. Do not use preview to bypass auth. A 285-route OpenAPI match is not proof all feeds are healthy.
2. **Native packaging and TLS.** Existing desktop build explicitly targets remote HTTP address; #36 intentionally preserves explicit configuration. Repair HTTPS certificate/secure base and verify before real credential entry. Tauri local bridge patch requires Rust build + local auth handoff simulation; no fabricated successful native validation. Browser fixture server isolation blocked visual run; execute existing smoke script on a browser-capable machine with network intercept and updated Early Finding/Lottery tab register.
3. **Action verification.** Scope includes method/path matching and representative mock mutation/receipt tests, not actual execution. Every provider-dependent command, scheduler repair, Telegram dispatch, historical/real-time chart and detailed row action still needs authorized sandbox/operator validation with exact backend payloads. Retired paths stay retired. No new order routes, changes to PM authority or blanket trading halt. No prediction of profitability.
4. **Release recommendation:** use independent narrow reporting + #36 candidate, verify signed-in read-only production source and UI, compare exact build and backend SHA, then request explicit deployment approval. Keep native candidate separate pending compile; retain old release until verified. Every order remains the user’s decision; existing server enforcement unchanged.
