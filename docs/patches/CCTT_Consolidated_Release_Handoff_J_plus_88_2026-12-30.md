# J+88 — Source ordering, specialist health and event isolation (2026-12-30)

Review only; **not deployed**. Apply on the independently reconstructed J+87 stack, not directly to main and not to an unverified VPS checkout. Main remains e1912bf355d35ea90cb60c1aa492509fa64229f4. Previous exact cumulative handoff: [J+87](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/bcde2edb5cd57f9b69378295a787ba15b6b9a6d8/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_87_2026-12-30.md).

## Ordered increment
- Patch [CCTT_Strategy_Source_Order_and_Event_Disambiguation_after_Strategy_Freshness_Generations.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/4cc1df1f5b09929eed6f129e649b2d7b17d82ba0/docs/patches/CCTT_Strategy_Source_Order_and_Event_Disambiguation_after_Strategy_Freshness_Generations.patch)
- SHA256 3d3664754e3515834541ef42bcd710e18eaaa52e163f94e9632b6096da6e48a9; git blob a0dcb5d4aa3a5262e993926af321f24edeaec7fd.
- 14 changed paths; cumulative 380 path/blob manifest SHA256 735c88c91dd02bf7c369afd2ef79ef56f29fe76bb5d0cbafd4832414eaa21999; 853 filtered source manifest SHA256 ce2490145b4d5001c48146c668b538d6b6180c75542aa85f652723382852a70d.
- Independent clean apply, matching entire filtered source before and after build. Backend: **4,887 passed, 15 skipped, 154 deselected, 126 subtests**. Frontend: **775 passed / 41 suites**, production build compiled.

## Repaired
- Learning generation ordering: atomic pending receipt before source read, compare-and-set finish by exact generation ID. Superseded success/failure cannot replace a newer generation. Bounded coverage and clock validation, passive one read; historic rows remain untouched. If begin itself fails, previously retained receipt still describes only its own source window, not a new attempt. No live PostgreSQL integration test, no change to active weights.
- Specialist source receipts: local observations across native options, Pharma, earnings, SEC; distinguish missing, malformed, failed, partial and verified empty retained scope. Finviz list helpers collapse provider outages into empty, so those empties stay unverified. No additional provider probing. Concurrent runs use independent receipt contexts. Quality scheduler displays incomplete source coverage as UNVERIFIED, without changing watchdog cadence, gate or repair queue. No claim of upstream completeness.
- Pharma: preserve exact drug/date evidence across multiple events; don't merge attributes from separate events into a fabricated qualification. Ambiguous event lanes stay research-only, without reducing unique discovery names or changing unrelated strategies.

## Controlled same-workload before/after observations
| Test | Before | After | Interpretation |
|---|---:|---:|---|
| Specialist qualification, 109 candidates | 14.652 ms | 13.669 ms | Same candidate/summary digest, 11 mocked provider/enrichment calls unchanged; small/noisy difference |
| Mixed-event options, 13 discovered names | 11.299 ms | 3.810 ms | Contract calls 13→1; 12 ambiguous names still discovered, not routed |
| Mixed Pharma build/dedupe | 2.637 ms | 1.604 ms | 25 unique names unchanged; distinct event records 25→37; transport 25→13 |
| Single-event options, 25 names | 16.735 ms | 15.206 ms | 25 contracts, scores and routes unchanged |
| Single-event Pharma build | 1.218 ms | 1.305 ms | Same 25 scores/transport |
| Learning, 84 observations / 12 combos | 5.251 ms | 6.708 ms | +1.457 ms across two paired runs (mean of medians); one extra mocked storage write for ordering correctness; combo statistics identical |
| Scheduler display, 16 sources | 0.271 ms | 0.381 ms | +0.110 ms; 16 reads unchanged and fresh incomplete status visible |

These are synthetic scoped benchmarks, not actual scan-to-fill timing, profit proof, new strategy authorization or executed purchases. Full integration tests passed after resolving one overlapping calendar hunk. No main update, VPS change, account access or broker orders occurred. 07:00:39 ET existing terminal view still HALTED / BLOCK / UNKNOWN / DOWN, scan unavailable and stale age reference Dec29 18:09; current runtime SHA and actual fill latency remain unverified.

## Next
Audit retained source-health completeness at upstream helper boundaries (Finviz failures/partial pagination and stale SEC evidence), and generation-safe strategy snapshot storage. Preserve discovery, no extra provider requests/rate increases or active trading authority.
