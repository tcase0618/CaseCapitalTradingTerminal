# J+89 — Upstream source coverage, stage measurement, and ordered specialist snapshots

Review-only, no deployment. Apply after the exact independently reconstructed [J+88 stack](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/aabdf59b0b268ddfbc27a4f3250f63bc9858f608/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_88_2026-12-30.md). Main remains e1912bf355d35ea90cb60c1aa492509fa64229f4.

- [Ordered J+89 patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/93fbee36759188531d124df1e233b55507bcbecc/docs/patches/CCTT_Strategy_Upstream_Coverage_and_Ordering_after_Strategy_Source_Order.patch), SHA256 2660d053be5cb8bee9d0b7bac5ba490afb1fe6313d7b4a84823dc363dfa31ba3, git blob fa914f22574aa025132c9b0a5fa5dd300452beb9.
- 14 changed paths; cumulative 384 path/blob manifest SHA256 01390f502aebacb080679169554b0914be80eff3b047bf2afe92f4f1796a5d55; 856 filtered source manifest SHA256 2aff79ebe1a2f26bb8804b1ab4a4ee67b8c6a8e23328e2611079302a272cd186.
- Independent apply and post-build source hashes verified. 4,913 backend tests passed, 15 skipped, 154 deselected, 126 subtests; 775 frontend tests / 41 suites; optimized build compiled.

## Findings and repairs
1. Finviz bounded helper coverage differentiates matched terminal-empty, requested cap, HTTP errors, repeated-page partial responses, and unverified empty/mismatched query. Preserve candidate outputs and request counts, no added provider actions or trading authority.
2. SEC local insertion timestamps did not prove recent filings or acceptance. New receipt distinguishes local insertion, Atom update (not primary SEC acceptance), qualified acceptance, cap, malformed, stale and unknown. In 500 fixture rows, 343 within local and feed windows, 85 stale, 72 unknown; cap explicitly reached. Preserve valid research rows and original top-120 scope even with malformed mixed input. No new provider calls.
3. Specialist generation persistence: DB sequence reserved before reading inputs, transaction serializes latest and per-scan history; older completed runs cannot replace newer source scans. Equal scope uses sequence; canonical history reuses common legacy aliases (arbitrary preexisting alternative offset aliases not guaranteed). Unknown source clock stays out of per-scan denominator. Compact immutable attempts include scope/count/hash, not duplicate full candidates. Real PostgreSQL concurrency still needs integration validation. Return/current qualification candidates unchanged.
4. Stage evidence: distinguish chain requests, skipped stale marks and ambiguous events, unsuccessful selections, actual stop computation attempts, failures, ineligible/skipped work, and final quote freshness. Counts are diagnostic only, not PM decisions or broker fills.

## Controlled before/after results
| Workload | Before | After | Coverage/persistence |
|---|---:|---:|---|
| Finviz complete bounded 105 candidates | 45.149 ms | 50.707 ms | 6 pulls unchanged |
| Finviz partial 40 candidates | 16.054 ms | 19.057 ms | 5 pulls unchanged |
| SEC 500 retained rows, 120 qualified research rows | 9.921 ms | 10.890 ms | 1 read per run, score/authority digest identical |
| 2 overlapping specialist snapshots of 84 candidates | 18.448 ms | 20.634 ms | mock SQL 12→13; full snapshots 2→2, events 4→2 compact; latest OLD→NEW |
| Stage counters, 42 fresh candidates | 34.924 ms | 35.445 ms | chain 42 / stop 42 unchanged, exact candidate/summary digest |
| Stage counters, 42 expired candidates | 20.989 ms | 13.234 ms | chain 6 / stop 0 unchanged, 36 stale skips now explicit, 42 final marks stale; exact digest |

Small or noisy timing differences are not live speed evidence. Added validation overhead is stated, not called a speed win. No actual scan-to-fill timings or profitable edge established. Existing laptop display at 08:00:41 ET still HALTED / BLOCK / UNKNOWN / DOWN, scan unavailable, age Dec29 18:09; exact runtime unverified. No production actions.

Next: audit the Core/Lottery handoff and qualification-to-PM retained provenance for current exact cycle, duplicate reads and earlier versus stale source labels. Distinguish complete source/candidate counts from uncertainty. Preserve separate strategy scores and read-only comparisons; continue offline tests, leave live authority unchanged.
