# CCTT J+114 — Audit Logs, GeoRisk, Settings and local Public request pacing
Review-only exact J113 integration. No actual provider/account calls, live trading, local or VPS deployment settings changes, main merge, broker order actions or trading authority changed. 
# J114 — Audit Logs retained passive read projection

Isolated candidate against exact J111 filtered source manifest SHA256
2cad48201b8eeb22cf934e92ad624039b662df6b9a0cf2905cad0fcbade10faa.
Patch J114-audit-passive-BE.patch SHA256 e10bcb171abbe51aba2628e6f6fcc926a32530a5dca77f93a3bb339df47ea0a6 applies cleanly to that verified tree.
Only backend/services/audit_logs.py and one new focused test module changed.
No deployment, broker orders, provider queries, data writes, or real credentials/logs were accessed.

## Reproduced defects
Actual GET /api/audit_logs ran seven local retained collectors plus LSE health_probe even for irrelevant filtered requests. LSE reads could create a new apparent health event using request time. Missing timestamps similarly borrowed the current clock. Offset timestamps were sorted lexically rather than by instant. Nested synthetic auth credential strings were exposed in raw payload. Explicit zero finance metrics could fall through to other counts. Raw order client identity and retained submitted state were missed. Unknown option lifecycle was labeled an exit; malformed retained payloads could break the passive route. These are source-backed offline reproductions, not proof of production leakage or downtime.

## Correction
Retain original per-source limit, matching window, bounded rows, and existing API envelope. Only applicable collectors run, while failed/malformed neighbor sources preserve readable records and explicit partial coverage. LSE becomes a passive validated retained QC-cache read; no provider probe, no invented current health, actual retained clock or snapshot clock with explicit basis. UTC-aware event timestamp or unknown; original raw time remains in safely projected payload. Incomplete scans and unknown option lifecycle stay visible, yet do not claim completion/exit. Explicit zero, local order identity and submission evidence preserved without asserting actual broker fill.

The additive V1 display receipt records bounded local source-window scope, applicability/status/returned counts and possible window cap per collector, zero probes, execution effect none, and scope-not-population completeness. Top status distinguishes OBSERVED_SCOPE_ONLY, PARTIAL, UNAVAILABLE, NO_APPLICABLE_COLLECTORS. Each event has a V1 timestamp and projection receipt. Failed/malformed/truncated/undated evidence cannot masquerade as a measured zero. Redaction alone does not invalidate observed row count. Source/provider and broker evidence are not conflated.

Server redaction is defensive: explicit nested credential/auth/password/private-key/API-key/secret/token/cookie/DSN fields, keyed secret text, recognized token patterns, Basic/Bearer auth, URL userinfo. Retain legitimate financial IDs including account_id, order_id, client_order_id, credential_id and token_id, amounts and quantities. Bounds depth8, collection100, nodes1024, text2048, total text32768, pre-redaction scan4096; counters explicitly mark redacted, malformed and truncated content, not exact omitted-node cardinality. No promise to detect arbitrary unlabeled secrets.

## Observed actual route request counts (synthetic controlled fixture)
| Scope | J111 local DB | J114 local DB | J111 mocked provider probes | J114 probes | Returned old/new |
|---|---:|---:|---:|---:|---:|
| All | 7 | 8 | 1 | 0 | 8/8 |
| Scanner/type | 7 | 1 | 1 | 0 | 1/1 |
| ABC ticker | 7 | 3 | 1 | 0 | 1/1 |
| LSE | 7 | 1 | 1 | 0 | 1/1 |
| Incompatible source/type | 7 | 0 | 1 | 0 | 0/0 |

All-source adds one retained QC local read but removes provider probe. One incorrectly labeled option exit becomes observation. All legitimate displayed source counts unchanged on fixture. Synthetic secret exposure true→false where present.
No wall-clock speed or live latency claim; no timing slot assigned. Existing actual SQL adapter query compilation, windows, matcher and projection exercised with fake SQL transport, not a live PostgreSQL instance.

## Verification
Baseline 8 initial regressions fail (J114-audit-passive-BE-baseline.log).
Final 24 passed (11 new actual in-process ASGI +13 existing J103 diagnostic/probe lifecycle; J114-audit-passive-BE-final.log). Tests cover synthetic nested credentials, financial refs, exact status/counts, verified bounded empty vs incompatible filters, retained LSE, source failure, malformed row, UTC offset ordering, clock unknown, safe lifecycle, bounded payload.
Parity harness J114-audit-passive-parity.py, exact JSONL result J114-audit-passive-parity.jsonl.
Real producer synthetic response fixtures J114-audit-passive-BE-synthetic-responses-limit300.json SHA256 0bec95d8543bf60eceebb009a9d103ccfd20723b75c6fd1778ea3517c41ae786. Seven cases supplied to frontend consumer engineer (scanner, observed empty, partial outage, retained LSE, malformed timestamp, incompatible, redacted). Actual live source freshness, completeness, provider health, real account records, VPS state, and external latency remain unverified.
# Audit Logs retained event scope, safe payload and selection — FE
Exact J111 page hash 6758bbfbc8cd3ba6af6d1ab6bf51f48f687c6dcc4a2e7d14063611e6b249d500; unchanged in exact J112 manifest d9968091d75417e15116f451a6a72e83f54f77fcea4d958d8d6f0ff1c3990a76. Isolated frontend J113-audit-FE-dir.txt. Paired separate backend passive Audit Logs repair by options specialist.
## Concrete mounted defects
Duplicate composite event identities had duplicate React row keys and selected the wrong first record. Missing ref IDs reused array index, and an expired selected ID fell back silently to another event; changing ticker/source/type could carry wrong-scope evidence. Object/nested malformed fields rendered directly and crashed. Malformed/capped/partial responses and count mismatches appeared as measured zeros or current counts; impossible timestamps could roll to a different date. Unbounded raw JSON stringify rendered arbitrary payload sizes and credential-like values.
## Repair
- Unique exact safe source/type/ref/timestamp/ticker identities can update to matching newer returned record; duplicate and no-ref rows are selectable by exact current response row only. No silent fallback when a selection is absent/ambiguous after refresh. Filter changes reset old selection; mismatched explicit response withheld and partial/malformed neighboring rows normalized without rendering raw objects. Snapshot sequence retained instead of previous full raw payload reference.
- Exact backend AUDIT_LOG_DISPLAY_V1 scoped to RETAINED_SOURCE_WINDOWS_ONLY, display-only/none/no provider probe, explicit source/display limits300, exact filters, clock and returned count; unique expected collector applicability, statuses, row/matching cap totals and valid per-event AUDIT_EVENT_DISPLAY_V1 receipts/aggregate redaction counts. Source/type counts reconcile actual returned records. OBSERVED_SCOPE_ONLY establishes bounded returned counts only, never exhaustive population; partial/unavailable/no-applicable/legacy/forged receipts cannot claim measured zero. Source filters include new scan_record and option_trade_observation; retained LSE/cache timestamp basis and redaction/truncation metadata visible.
- Defensive browser projection masks credential-like auth/header/key/token/URL assignments and common credential string patterns before bounded preview (300 rows, 8 nested levels/100 items/600 projected nodes, 30KB text); preserves ordinary financial quantities, prices, order/contract IDs and explicitly recognized credential_id/token_id references, typed zero, valid neighbors and ordinary context. Truncation explicitly marked. This is a bounded display, not mutation/removal of retained evidence, not comprehensive detection of arbitrary unknown secret strings; backend paired redaction prevents raw known credential fields from reaching browser.
- No new endpoints, calls, actions, providers, account reads, actual logs, or trading changes in this frontend patch. No browser/live speed measurement claimed.

## Verification
Exact J111 baseline initial 10/10 new regressions fail. Final same-set 23 failed / 2 passed of 25 (all 18 defect/boundary cases fail; 5 of 7 producer semantics fail, two already compatible). Candidate 71/71 three suites (new AuditLogsReceipt, SecEarningsAuditOwnedDisplay, PageAuditOct12). All 7 exact synthetic actual ASGI responses at requested limit300 pa​​ss mounted filter scope (scanner, observed empty, partial outage, retained LSE, malformed timestamp, no applicable, redacted). Raw synthetic fixture SHA256 0bec95d8543bf60eceebb009a9d103ccfd20723b75c6fd1778ea3517c41ae786, 27,987 bytes; backend agent verified zero provider probes and no synthetic credential leak. Raw output fixture included as synthetic regression evidence, not real logs. No POST across all new tests.
Patch J114-audit-passive-FE.patch SHA256 cf76358976069b8bcba28a49f036e30a527d609d9dc7eadec7dd8cb85a02938d, exact J111 and J112 git apply --check pass. Four files: AuditLogsPage.jsx, AuditLogDisplayEvidence.js, AuditLogsReceipt.test.jsx, AuditLogsSyntheticProducer.json. Logs J113-audit-FE-producer-baseline.log and J113-audit-FE-final-producer.log. No performance benchmark; only correctness and bounded display repair.
# J114 Geopolitical Risk frontend — saved receipt, map pin and source scope
Base exact independently reconstructed J112 filtered manifest d9968091d75417e15116f451a6a72e83f54f77fcea4d958d8d6f0ff1c3990a76. All affected files SHA-identical in J113 integrated source. Actual mounted offline GeoRisk page using mocked saved endpoint only; JSDOM does not retrieve external image tiles.

- Raw event spread previously allowed unbound nested related event URLs and malformed direct JSX fields. Exact projected headline ID/title/URL/clock/score-severity, typed optional context, URL strings no credentials, only locally validated group emits clickable related links. Duplicate ID even with malformed second donor withheld; distinct valid source rows retained. No new score or strategy.
- Map location is approximate headline context, not verified GPS. Out-of-range coordinates and duplicate route IDs cannot create misleading clamped map pins; valid unique routes remain. Route match counts checked against retained headline text/terms; invalid counts unknown, no claim route status or market clearance.
- Exact saved feed count reconciliation and age; complete receipt expires locally after existing backend 20-minute limit, no extra GET/provider request. Historical/partial source context retained and labeled; wrong/malformed no-observation warm response preserves last observation with stale/unavailable label, valid scoped empty remains zero only within receipt. Invalid public symbol row/duplicate received-list scope partial, valid symbol matches remain contextual; unavailable/partial portfolio filter not verified zero. Invalid LSE cache count unavailable, valid cache status marked at observation (not event timing/account proof).
- Cluster pin now keeps actual representative source headline/title and URL, separate synthetic map tooltip/stack label. Selection tracks exact ID+URL/current auth/filter scope, rebinds same identity to latest retained event/group; missing or reused ID with changed URL closes drawer. Timeline and map source links never borrow raw related events. Source read abort and session boundary preserved.
- Failed Esri image tile hidden with explicit incomplete/ unavailable basemap note; controls/pins/headlines remain inspectable; no new image/provider fallback or external tile request added. Existing map layout and tools remain.
- Actual focused 54/54 tests across new GeoRiskScope and existing ResearchDisplay, 11 new regressions. Initial 7/7 baseline fail; expanded exact J112 baseline 11/11 failed. Valid image-error mocked event, one saved GET, local age expiry without network, warm retention, actual cluster clicks and source links tested. No speed claim, live broker/market/provider/browser/VPS verification, actual order, deployment or execution authority changes.
# Settings passive diagnostics audit — J112 reference / J114 staged candidate

Exact J112 input: path recorded in J112-verified-dir.txt. Patch: J113-settings.patch. 
SHA-256: ff6f7adc075c436d98be087b2c7882712947589edbf1595bd508da7c414e1663.
git apply --check passed against unchanged exact J112.

## Reproduced defects and narrow changes
- Settings previously requested eight independent retained endpoints every 30 seconds, including /status and /desktop/diagnostics. The latter independently calls status() and its separate passive health receipt. The extra standalone /status adds five retained reads (bot state, cache count, scan, watchlist count, active alerts count). Settings now requests seven endpoints, preserving both independent server status and health evidence. Mounted mocked counts 8→7 initial, 16→14 after one poll, max concurrency 4 unchanged; hidden/unmount/timeout/manual controls checked. No live scan-time claim.
- Removed duplicate static green integrations, obsolete scheduler/Telegram lists, fixed backend port/version/universe assumptions and unobserved scan-in-progress false. Kept existing validated integration receipts and documented scheduler/commands. Status and health reads independently labeled; current scan activity not assessed.
- Backend manifest derives checkout version 0.1.3, not the hardcoded obsolete 0.1.1. Expected installer path derived from strict product/version; missing or invalid manifest ⇒ unknown, existing host artifact check does not assert installed app version or deployment. Synthetic artifact present/absent, malicious version, missing manifest tested.
- Desktop status nested receipt explicitly projects known typed booleans, scan clock, result count and retained numeric counts. Arbitrary raw webhook/summary metadata omitted. Settings clipboard independently allowlists typed diagnostic fields; excludes URLs, filesystem paths and synthetic credential-like markers even with legacy/malformed response. No real credentials read. Existing manual control code/authority untouched.
- Remaining follow-on: obsolete admin pipeline criteria hardcoded rubric (flow/sweep/narrative bonuses, old source descriptors) and default vs retained weight provenance require separate scanner-policy audit. Current patch only clarified reported (not verified active) weights.

## Final focused evidence
Backend command:
`cd J113-settings/backend; PYTHONPATH=.:../../native-exit-review-input ENABLE_TRADE_EXECUTION=false /workspace/scratch/ecf640692ad3/atlas-review/.venv/bin/python -m pytest -q tests/test_settings_passive_metadata.py tests/test_diagnostics_display_receipts.py tests/test_x_factor_display_receipt.py tests/test_dark_horse_display_receipt.py`
Result: 34 passed, 6 warnings (existing FastAPI deprecations), 2.04s.
Frontend command:
`cd J113-settings/frontend; CI=true npm test -- --watchAll=false --runInBand --runTestsByPath src/components/SettingsDisplay.test.jsx src/components/SystemDiagnosticReceipt.test.js`
Result: 2 suites, 29 passed, 11.76s. No benchmark: test duration is not latency.
Final logs copied alongside report. Test-only isolated checkout, no live data/provider/settings/orders/deployment.
# J115 Public local REST invocation pacing

Exact J113 source manifest SHA256 62ac54c6ebb34defbf0ef188e16e1e68438c648b01291aca5443121026ef534f, verified in untouched baseline; patch J115-public-pacing-BE.patch SHA256 9d501eeb9ec52c84831bd0f05f3e3a1cf27d08d8dbe216b127cd2e3025c36f3e applies cleanly. Only backend/services/public_api.py and new focused test module. No auth refresh policy, order submission retry policy, execution authority, interval configuration, cooldown or FIFO policy changed. No real account use/provider requests/orders/deployment.

## Reproduction
The incumbent shared FIFO limiter starts its interval at grant time. The request coroutine subsequently performs synchronous validation, client/token/header creation before invoking HTTPX. An OS-like pause after grant allows the grant deadline to elapse while no request yet occurred. Injected virtual-clock stall of 90ms in header preparation through actual PublicAPIClient plus MockTransport yields 30ms between transport calls instead of configured 120ms. A separate actual concurrent 401 replay (two original 401s, one token refresh, two read retries) yields the same 30ms minimum. This reproduces a mechanism consistent with the intermittent integrated test's 31.4ms observation, not proof that the specific previous failure happened at that exact source line. Another synthetic replay checks a guard valid at grant but expired during post-grant prep: incumbent issues one mock placement after expiry.

## Repair and checks
Prepare validated local HTTP client, current bound bearer and headers, then run existing dispatch guard immediately before local invocation. Quote freshness/session/deadline checks are not relaxed and remain preflight failures. Extend shared monotonic deadline to max(existing deadline,current local invocation clock + original interval). No task suspension between grant, prep, guard and synchronous extension: same event-loop queue, no other pacing task can interleave. Existing lock-protected wait loop rechecks extended deadline and original cooldown. No new sleep/request added to current sender; successor waits full configured interval from this local invocation. No shortening existing deadline, no additional order retry, no change to refresh lock/refresh request. Guard failure performs zero mock placement.
 
| Controlled scenario | Exact incumbent | Candidate |
|---|---:|---:|
| Post-grant 90ms stall, two reads, configured gap 120ms | 30ms min | >=120ms min |
| Concurrent expired reads with delayed retry, configured gap 120ms | 30ms min | >=120ms min |
| Same concurrent expired reads, auth refreshes | 1 | 1 |
| Post-grant preparation expiry, mock placement calls | 1 | 0 |
| Ordinary requests with explicit 1s cooldown and following 120ms interval | 1s / 120ms | 1s / 120ms |
| Definite guard refusal | 0 calls | 0 calls |
| Subsequent permitted mock placement | 1 call | 1 call |

All clocks above are deterministic local injected clocks, not performance benchmarks. Only two read requests and four read requests respectively; no added retry in either replay. Original actual entry freshness, FIFO/cancellation/cooldown, same-client 401 and stage timing tests retained and pass. Baseline extended 3 new failures / 2 passes (J115-public-pacing-baseline-extended.log), candidate 34 focused passed (J115-public-pacing-final-extended.log), includes 5 new actual adapter virtual-clock tests plus 29 existing. Existing test tolerance is unchanged. No claim of real scan-to-fill milliseconds saved: pacing deliberately prevents bursts, so can add required waiting to successors, never a shortcut around risk. 

## Boundary
Measures local HTTP client invocation, not physical wire dispatch/server receipt. Async HTTPX internals, socket/connection pool, actual provider latency, and OS scheduling AFTER invocation not modeled by this extension; not guaranteed minimum wire spacing or guaranteed fresh source. Existing separate token refresh POST does not use limiter and is intentionally unchanged in this narrow review; SDK path unchanged. Broader account-wide wire limits require separate documented provider/transport authority evidence and must not be inferred from this mock. Actual production latency, auth service behavior, and stale quote prevention unverified.

## Integration
16 changed files, patch SHA256 ad55d7c00b84d21d74712629938e84b784781abddbae665593cd3c4a2f29aee7, Git blob 2dc2ac7cad7d0f5eac98e42653b81bc2b45913b9. Cumulative519 blob manifest SHA256 45af78a40ce5d5d5f9f28feed806294a067a3d55beab89b3cb0a704900a12f28, 963 filtered source SHA256 e0c412614435f075e000b28f76ccd620beeabeaf7c3ba8e3131bf35d8a466597. Exact reconstruction and clean apply. The pacing patch addresses inherited J113 failure mechanism on local invocation and final guard; wire/pool spacing, unpaced token refresh and SDK transport not certified. Full independent suite/build pending.

Full independent integrated suite: 5,664 backend passed, 15 skipped, 154 deselected, 128 subtests; 1,106 frontend passed across64 suites; optimized web build passed. Source exact 963 filtered paths unchanged. Prior overlap real-time test passed in complete J114 suite after virtual-stall candidate; no guarantee about actual external wire/pool dispatch or live order behavior. No deploy or live calls.

Immutable review patch commit `89bc0f22f051c7135bdf22764cba123ac7fcfead`. [Review patch](./CCTT_Audit_GeoRisk_Settings_and_Pacing_Integrity.patch). No live deployment authorized or attempted.
