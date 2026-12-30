# CCTT J+106 — Contracts subaward cache and displayed coverage integrity
Review-only consolidation on exact J105. No live provider requests, actual broker actions, settings, new strategies, main merge or VPS deployment. 
# J106 Contracts tab — bounded subaward fanout and truthful cache evidence

Exact offline J104 source manifest `a596b71d04dada6b1406ac3e808e2c5b6639d44950792330809290637513b679`. Patch `J106-contracts.patch`, SHA256 `6ee4fb852446320adb6170f861c776b17cada11e5d97dc5dd9343e94c6557bd4`; `git apply --check` plus full prior source manifest passed. No network, broker, provider, live SQL or VPS action. Both actual HTTP routes were exercised using local ASGI and controlled HTTPX/SQL transport; real PostgreSQL adapter read compiler/matcher/window path, mocked cache writes.

## Reproduced defects and repair
- Existing `/subawards/` failure (`_post` returns None) became a successful empty list and a 24-hour cache entry, both in Contracts list and direct sub-award route. Previously filtered list cache could also contaminate direct raw display. Duplicate prime request IDs launched multiple identical local reads, provider requests and cache writes. Existing future cache timestamp could pass `age<24`.
- New exact typed endpoint argument grouping with same prime agency/recipient/origin scope; same identifier with conflicting scope gets NOT_REQUESTED, not copied subaward evidence. All mapped prime rows and order preserved. Query cap100 and provider concurrency6, original timeout and request payload preserved. Batch cache lookup uses <=32 IDs at a time and exact string keys, including legacy string fallback keys; failure falls back per-key local read, unresolved DB failure cannot trigger provider fanout.
- Versioned separate typed V2 cache contains full returned rows, immutable request key binding, matching aware observation/write clock, valid finite amounts and unique subaward IDs. Only OBSERVED syntactically valid returned lists cached, including genuine empty; invalid/nonfinite/missing/duplicate rows are PARTIAL, never cached. Valid mapped members retained; malformed amounts unknown rather than fabricated zero. Cache lookup does not rebind future/wrong-scope/malformed receipts. Old legacy positive subset or valid stale positive V2 retained only explicitly UNAVAILABLE/UNVERIFIED on provider failure; old empty is rechecked, never taken as successful. Legacy rows remain untouched. First validation of old cache entries incurs a provider read deliberately; new warm cache comparisons below use each version's own valid cache. Direct endpoint returns full rows (including private names); prime list filters public mapped only. Research-only and execution effect none. No changes to gov signal scoring or issuer identity map.
- Main prime receipt reports PARTIAL for malformed source rows instead of treating missing mapped population as observed empty. Added per-prime `sub_awards_receipt` GOV_SUBAWARD_DISPLAY_V2, status OBSERVED/PARTIAL/UNAVAILABLE/NOT_REQUESTED, actual requested typed ID, observation clock, source/mapped counts, invalid/duplicate counts, cache status, population_complete false, research_only true, execution_effect none. UI consumer separately coordinated; backend alone is not full display correction.

## Regressions
Baseline 6/6 new actual HTTP fixture assertions failed; final 31 focused tests passed (new route cases plus existing gov display/award consumers/scope). Additional cases include conflicting prime scope, wrong ID/count, future cache, malformed prime response, exact 84 distinct cold provider payloads and warm grouped lookup. No live provider availability, real DB query plan, account identity, completeness, or deployment claim.

## Controlled before/after time, same 84 prime rows per request
Five repetitions per version/workload, same fake HTTP provider and actual adapter compiler/read path; sequential version groups, no production statistics. Delayed transport: 1 ms fake DB fetch delay /5 ms fake subaward POST delay. Benchmark `J106-contracts-bench.py`, output `J106-contracts-bench.jsonl`; independently verifies same prime row order, exact subaward output and provider cap<=6 on every run. Simulated concurrent DB reads are not equivalent to finite real PostgreSQL connection pool; no real query-plan or complete-browser time established.

| Distinct IDs | Cache | delay | J104 p50 / p95 ms | J106 p50 / p95 ms | SQL reads | mocked writes | total provider POSTs incl prime |
|---:|---|---|---:|---:|---:|---:|---:|
|42|cold|0|110.302 / 239.770|54.107 / 78.874|84→2|84→42|85→43|
|42|warm|0|27.076 / 250.551|30.965 / 37.640|84→2|0→0|1→1|
|84|cold|0|44.543 / 59.430|76.882 / 100.390|84→3|84→84|85→85|
|84|warm|0|26.989 / 100.263|28.992 / 168.377|84→3|0→0|1→1|
|42|cold|1/5ms|142.988 / 156.439|98.723 / 108.310|84→2|84→42|85→43|
|42|warm|1/5ms|40.651 / 48.255|25.937 / 36.142|84→2|0→0|1→1|
|84|cold|1/5ms|132.058 / 331.258|149.728 / 421.308|84→3|84→84|85→85|
|84|warm|1/5ms|31.225 / 48.540|40.798 / 45.226|84→3|0→0|1→1|

Duplicate scope demonstrably saves requests and time, but fully distinct cold/warm cases were slower or noisy despite reduced reads (large exact predicate construction and additional receipt validation); no universal speed claim. The correctness fix is valuable independently. Actual cold distinct cost remains provider-bound up to84 subaward POSTs and six concurrent. Next useful test is a real read-only production query-plan/timing after permission and safe access, not a Blood port or reduced coverage. No scanner-to-order timing directly changed.
# J106 Contracts subaward receipt frontend alignment
Exact J104 Contracts source filtered manifest a596b71d04dada6b1406ac3e808e2c5b6639d44950792330809290637513b679. Backend companion GOV_SUBAWARD_DISPLAY_V2 confirmed by J106 specialist; J105 did not edit Contracts frontend. Final isolated patch J106-contracts-receipt-frontend.patch SHA256 eb3ecda944a17b1e369efdf0e4fea74e4146f642e5357df9ec759dea2f9dc0aa.

**Confirmed on actual page:** 8/8 baseline regression tests fail; old missing/unavailable/NOT_REQUESTED empty list showed 0; partial/duplicate raw subaward rows were summed; duplicate prime rows multiplied count; typed wrong requested-award ID accepted; warm source outage retained positive current measured count; observed-zero display did not distinguish returned mapped subset from complete census.

**Repair:**
- Exact typed requested award ID bound to generated_internal_id else award_id, source/version, aware calendar-valid clock, explicit population_complete false and research-only/no execution flags, observed cache state/coverage kind, exact source/mapped counts, unique visible subaward IDs and required backend row field types. Only exact observed mapped public list yields count/amount including zero. Nonobserved/partial/legacy/stale/malformed receipts retain readable source rows but no count, aggregate or Sankey claim; raw values are research context. Source timestamp and cached/retained state visible. Mapped returned rows are not private/unmapped population or incremental obligation.
- Duplicate prime endpoint ID withholds grouped count (never multiply). Main source partial/failed withholds broad totals; valid per-prime subaward receipt independent. Updated summary/modal rebinds new unique prime receipt or closes ambiguous old selection; old rows are explicitly stale on failed refresh. Valid observed scope zero displays observed mapped zero, not no subawards.
- No new provider request, configuration, order action, control/authority or mutation. UI structure preserved; scope-specific wording and receipt states corrected.

**Verified:** 43/43 actual ResearchDisplay focused tests pass; 14 added (8 original repro + cached/stale, contradiction by string/integer duplicate ID, partial prime source, modal rebind, malformed observed date/description). Logs J106-contracts-ui-baseline.log and J106-contracts-ui-focused-final.log. Root integrated tests/build and live verification separately pending. No frontend speed claim; companion backend measured unchanged valid projected scope and request work. No live endpoint/provider/market impact inferred.

## Integration
6 changed files; patch SHA256 adf6977583e4c857c9c91e1d1ceabff9d1c6c9b75578eb402f3fa2161e106d74, Git blob 9d46eb7cee203323453b1396d7b66f69a51a3f29. Cumulative 464-file blob manifest SHA256 bcb8367a6d2a5137d5f2214ef5cc0c7b533f056accba92b33d02a534fef4255b; 919 filtered files SHA256 f44276c2285de82caf709979965ac7fa09c8eccba56585abb7823108d44427f5. Exact independent reconstruction and clean apply.

Full independent integrated regression suite: 5,568 backend passed, 15 skipped, 154 deselected, 128 subtests; 928 frontend tests passed across 50 suites; optimized web build passed. Filtered 919-file source manifest unchanged after tests/build.

Immutable review patch commit `b7964cef252237e7637d4e8742c7d2bfcf28621d`. [Review patch](./CCTT_Contracts_Subaward_Cache_and_Coverage.patch). No live deployment authorized or attempted.
