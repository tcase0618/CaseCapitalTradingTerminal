# J+77 — PM learning read-side outcome join and backend load

Offline review only. No deployment, provider request, rule update or order action.

## Audit

Core short-history insert/prune/read and signal-first-seen ledger writes remain serial: the existing JSONB adapter reads then writes outside a row lock for those collections, and merging first/last-seen writes changes immutable event history and partial-failure boundaries. Do not parallelize them or claim transactional improvement without a real isolated database test.

The passive PM learning endpoint instead made one ticker/date lookup for every reconstructed decision. That omits the daily ledger's screener key, so a same-ticker specialist return can be assigned to the Core reconstruction or an arbitrary duplicate can look like a valid outcome. This also consumes shared DB capacity during display loads.

## Repair

Batch up to 24 distinct tickers per scan and strategy/date, using existing collection read semantics, with precise scalar ticker/date/screener verification and a cap of two rows per requested identity plus one. If a cap or malformed scope is detected, use bounded exact individual lookup (two rows maximum). Duplicate/ambiguous/legacy unscoped/missing outcomes remain unjoined; invalid/nonfinite numeric returns never become samples. The existing priority of 30d/7d/90d remains; repeated scan-day observations are not independent trades and current-rule reconstruction is not actual realized P&L. No strategies, buy rules, data writes or provider calls changed. The frontend identifies this as research-only, labels missing and ambiguous returns, and treats legacy response scope as unverified.

## Five matched mock display requests

84 reconstructed decisions, all 84 distinct exact returns, 8ms injected per DB lookup including the saved scan. Actual status function; deterministic PM decision fixture, no network. Normalized digest of old/new complete results equal for this unambiguous case. Separate fault cases reject wrong strategy/duplicate identities instead of reporting a spurious outcome.

| Scope | Previous | Review |
|---|---:|---:|
| Return lookup time median | 697.407ms | 33.365ms |
| Whole PM learning request median | 716.941ms | 44.934ms |
| Return reads | 84 | 4 |
| Total reads | 85 | 5 |
| Exact outcomes retained | 84 | 84 |

93.7% lower whole fixture time, not a production latency claim or a scan-to-fill estimate. DB planner/pool cost on real PostgreSQL remains unverified. Nine new backend cases (18 focused with existing replay tests), one additional frontend test; exact independently replayed stack 4334 backend passed, 15 skipped, 154 deselected, 126 subtests; 756 frontend tests in 41 suites, optimized build compiled. Post-build filtered source verified exact.

## Exact assembly

Base [J+76](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/f274e4d870f5aa9d5bbd9be8dda69abd9af8a0e4/docs/patches/CCTT_SEC_Qualification_Cycle_Context_Review_2026-12-29.md) 299 union /800 filtered source paths; add [J+77 patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/927222574ae02a7181721e017af56d509eb9be98/docs/patches/CCTT_PM_Learning_Exact_Return_Join_after_SEC_Context.patch) only. SHA256 e7f2af06158dea0feb9f50d0c911ff656892f51302e33949e056b256f1a49975, Git blob dd7fd580fc6e14b3d1f07f9e3270815120629178. 301 union changed paths SHA256 d79ad439dad311e6620a1510acf5e8307f55e5cdbab4b22fcaf83c807473a52d; 801 filtered source SHA256 a3a0f39e5571c99a7d34e314a93cafbf6378329f5e553d06a9ccfb7b5e2b7074. Same ledger format as J74. Prior actual PostgreSQL/pool, Windows/native, disk, protection and exact served runtime gates remain. Main unchanged. Next scanner task: audit ticker-only history cache scope and time/coverage semantics, without misusing stored historical marks for live execution.
