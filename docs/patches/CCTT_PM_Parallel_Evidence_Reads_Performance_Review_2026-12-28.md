# Backend PM evidence preparation latency — J+29 (Dec 28 2026)

Review-only after [J+28 display scheduling](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/55fe802a7e0769772826d5f39a4f96dbb30cef26/docs/patches/CCTT_Frontend_Display_Priority_Performance_Review_2026-12-28.md). The optimized service computes recommendations; it does not submit orders. No changes to buying authority, execution, risk rules, evidence thresholds, or trade scoring.

## Measured bottleneck and repair
Account-book context and market-regime context were collected sequentially even though independent. Collect them concurrently, await **both** before evaluation, preserve all existing source-specific timeouts/fallbacks, sizing and evaluator inputs, and drain pending observation tasks on interrupted or failed plans. No stale cache substitution or skipped check.

Controlled async fixture, 150 ms account observation and 220 ms regime observation, three repetitions:
- Prior 371.4, 371.2, 371.3 ms (median 371.3).
- Repaired 221.1, 221.3, 221.6 ms (median 221.3).
- 150.0 ms saved; 40.4% reduction for this synthetic evidence-preparation workload, not actual broker latency or trade timing.

Exact nonempty sequential-vs-concurrent frozen-plan comparison across normal, held, unavailable cash, and restricted regime preserved recommendations and funding constraints; cancellation and unexpected reader failure drain both tasks and do not persist a partially evaluated plan. No new provider requests beyond existing independent reads. Live provider timing not verified.

## Verification
12 new tests: predecessor 3 failed/9 passed; repaired 12/12 pass. Full offline backend 3,608 passed, 14 skipped, 154 deselected, 126 subtests passed. Frontend unchanged (611 previous pass and build). Independent zero-fuzz patch replay 226 paths verified. No main/VPS/live orders/settings or live broker calls.

[Exact patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/581aa5b3030ff3d38762a79d7b0c981a9a809d75/docs/patches/CCTT_PM_Parallel_Evidence_Reads_after_Display_Priority.patch)
- SHA256 4fa5bbabd4efae187b141042ad98c6bbcdc8666a357ec2df3bd3ac00d8e5602a
- Git blob 08f22f444e35f5c2b0e7958656c16494cd1fe0bb
- backend/services/portfolio_manager.py 3f6a82d08283541e4058114032feb71e260d7fae
- backend/tests/test_pm_read_parallel.py c40ac1e50235376fcc0141053cceee84328d608a (see exact patch; authoritative path ledger)

Next: scanner currently fetches same Trade Floor weights once for every final row. Benchmark one immutable per-cycle read and identical deterministic scoring, no global cache or strategy changes. Preserve evidence and failure semantics; do not bypass or modify order handling.
