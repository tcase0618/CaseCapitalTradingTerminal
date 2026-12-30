# CCTT J+87 consolidated review handoff — 2026-12-30

**Review-only.** 76 updates J12–87, 160 review packages. Apply exact previous stack, then J87 only; no reapplication of older cumulative patch.

- Main baseline e1912bf355d35ea90cb60c1aa492509fa64229f4.
- [J86 exact predecessor and recursive manifest](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/1bc1ec26a7e25b389dce257223f08e6da35757fb/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_86_2026-12-30.md).
- [J87 immutable patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/3a56c204828e8d8716f3d0ab3158a989ca3b5097/docs/patches/CCTT_Strategy_Freshness_Generations_after_Strategy_Research_Lineage.patch), SHA256 3f2a5a235ab5cb26dd10a79356852913e689cf066ea1e463ae5a52776a8a95e0, Git blob 64995370a0a36841860ede9b3fd3a6628b6bb21e; 19 paths.
- Exact independently reapplied cumulative 376 blob paths, SHA256 b40a2776e0d70804ff7f155ebf989f94c6254e957cc6f856e02522becdde8061; 849 filtered source files, SHA256 553f3fc6c9b8a238b1c25862ef66617e9daf8695d6e76f80d8b0498087a00e88. All source hashes reverified after build.
- All backend 4,869 passed, 15 skipped, 154 deselected, 126 subtests; frontend 774 tests/41 suites and optimized production build compiled.

## J87 strategy evidence freshness, Pharma event identity, and learning generations

All timings are controlled offline mocked local measurements, not VPS or broker scan-to-fill measurements. Do not add separate stage durations together. No live provider/broker calls, orders, resets, deployment, settings or main changes.

| Stage / workload | Before → after (same scope) | Median local mock time |
|---|---|---|
| Native Options, 42 fresh candidate marks | 42 rows and 42 chain analyses both; same scores and transport eligibility | 23.038 → 25.873 ms (small overhead/noisy, not speed saving) |
| Native Options, same42, first six chain pulls cross 90s age deadline in simulated clock | 42→42 discovery, 42→6 chain requests, transport-routable stale signals 42→0; scores retained | 22.632 → 8.104 ms (64.2% lower, simulated 2ms transport; no live timing claim) |
| Public-only Pharma marks,84 rows/12 symbols valid | Same84 valid mark values, one batch both, parse once per unique symbol | 1.701 → 1.339 ms (21.3% lower, mock 1ms request) |
| Public-only Pharma marks same rows mixed identity/outcome/invalid number fixtures | 77 nominally verified→56 correctly verified; 4 invalid symbol receipts rejected, nested valid symbol recovered; all 84 rows and one request retained | 1.708→1.309ms (23.4% lower) |
| Pharma event scan, 84 events/42 tickers | same84 event score/tier rows; identical252 primary writes, 252 redundant PostgreSQL mirrors→0; same providers/84 trial/option/PM calls, one calendar/price, 42 ticker-level reads | 632.327→352.596ms (44.2% lower), six alternating paired runs, 1ms simulated storage |
| Learning signal aggregation,84 observations/12 combos | identical count/win/average tuples, 12→1 writes; subsequent successful empty refresh removes 12 stale displayed combos, historical rows untouched | 18.899→4.366ms (76.9% lower), ten warmed, 1ms mocked storage |

### Native Options freshness and quote integrity
Require exact ticker, valid finite positive mark and named supported provider, explicit fresh/non-delayed evidence and aware timestamp. Use maximum of reported age and independently computed provider age with existing 2-second skew, existing 90s default cutoff; do not rely on old discovery price/age. Recheck entering chain queue, after all analyses, before entering stop computation, after remaining specialist stages and stop enrichment before PM handoff. Skipped unnecessary chain requests not a new provider rate or cache. Transport-routable means source-qualified output, not PM approval, broker intent or actual fills. Retain research rows and blocked reasons, historical evidence and strategy scores. No fresh quote fabrication. Valid mark scores and discovery exactly match benchmark; stale contracts retained as such for research.

### Public Pharma research marks
Bind to exact instrument identity using existing batch response parsing and duplicate/conflict index. Respect non-success outcomes, exact numeric observations and provider timestamps; no boolean/zero alias, wrong instrument or timestamp borrowed from another field. Use existing two-sided uncrossed midpoint only if both dated, within unchanged age budget. Multiple event rows on same ticker receive exact same observation from single read; original research price on failed collection remains explicitly unverified with age unknown. No execution quote.

### Pharma event storage
Three PostgreSQL calendar/option/PM stores now bind immutable natural ticker/date/drug identity, with separate legacy key namespace and bounded current+legacy scope projection. Current exact event supersedes only equivalent tuple; historical physical rows retained, legacy cannot supply nested PM/option evidence, unknown event identity not persisted as verified. Fix old destructive fallback cleanup and redundant primary-plus-mirror writes. On a full refresh explicitly unset old derived scores and nested receipts not supplied by the new observation; no deletion of historical rows. Exact path regression including same ticker/day different drugs. Extra bounded catch-up reads for calendar projection; no display latency claim. Legacy source quality remains research only; no clinical outcome proof.

### Learning display generations
Each engine publishes single bounded exact-scope snapshot, count and digest receipt with observed coverage/completion time; same selected combination math and proposals, no active writes. Previous historical rows preserved but no longer consulted as current display. Successfully empty is 0, unavailable/malformed or missing relevant marks is unavailable, not empty. Failure recording itself can fail during storage outage, so an older retained generation cannot attest latest attempt succeeded. Concurrent workers could still complete out of source order; generation receipt is coherent but not proof its input snapshot is newer. Next direction should explicitly bind source-start/generation ordering and read freshness, not claim latest data from completion time alone.

Live existing screen 06:03:13 ET PRE-MARKET, sync05:07, HALTED/BLOCK/UNKNOWN/HALT and discovery DOWN. Scan unavailable, Refresh now enabled; not clicked. Age reference Dec29 18:09. Last verified saved scan Dec29 15:02 ET 27 hits/42 unique/24 snapshots. No new live cycle, broker fill, or runtime verification; no navigation or state change.
