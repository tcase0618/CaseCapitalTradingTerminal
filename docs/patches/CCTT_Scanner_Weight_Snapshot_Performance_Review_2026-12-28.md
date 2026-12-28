# CCTT J+33 — Scanner preparation weight snapshot

## Reproduced bottleneck
The scanner attached the independent Trade Floor trade_score by awaiting get_trade_score once for every final candidate. Each call performed the identical current tf_weights database lookup. Exact offline run_scan fixtures with 2 and 84 final rows demonstrated 2 and 84 lookups respectively; all candidates remained measurable and were persisted.

## Repair and invariants
Read a deep-copied Trade Floor weights snapshot exactly once per nonempty final scanner batch, then compute the same arithmetic in order with no per-row await. Single-score API still independently reads current weights. Preserve key ordering, duplicate-list contribution, dict-key behavior, rounding, row order and candidate counts; absent weights preserve existing zero semantics, lookup failure leaves scores unknown, and malformed weight/row preserves old ordered-prefix failure behavior. No process/global cache; next scan reads again. The scanner now records the elapsed trade_score_attachment stage in its existing core_stage_times for subsequent measured audit. No strategy, gate, threshold, sizing, order or broker changes.

## Performance evidence
Five deterministic mock trials, 84 rows, 10 ms artificial DB read latency. Old serial 84 reads versus new one; exact complete rows equal in each trial. Median **876.43 ms → 10.41 ms**, about **98.81% less stage latency (84.19×)**. That is a simulated isolated stage, not measured VPS end-to-end or fill timing. Whole-scan test runs use two and 84 synthetic candidates.

Focused full scanner plus score tests: baseline 7 failed / 19 passed → 26/26, independent zero-fuzz replay 26/26. Retained test assertions for malformed catalyst timing, equal score, persisted full batch, no sidecars. Previous J+32 exact 234 hash paths; 236 resulting paths matched independent replay. Full backend 3,660 passed, 14 skipped, 154 deselected, 126 subtests; frontend no source changes and J+32 previous frontend result remains 617 and compiled build, not a new frontend run.

Patch SHA-256 cc88b599645d7f4aa2808cc678b7d8ade15d922f97074b3a592632745180aeb4
Git blob 21e4e378455e18dd95ef62ac57218ba15168f96d
Apply after independently verified J+32, not directly to production. No live change.
81da69792cdbd5004fb33b5971032c8b2c4ccc5a 3d3f292db29dfb6df83ebb1a6faab47e0c3e6556 backend/services/scanner.py
b8dd7d416fae9ee3cb633527b129e8c9378745ce a45839b5ca6cfd98910df782cbd0a60e6b753fc9 backend/services/trade_floor_learning.py
d6fba0879e6f75ec914d468f6a1ef0c235bb619c f3c59ceec2a4dcd704da7b6bf120cb8519f05efe backend/tests/test_catalyst_timing_receipt.py
- 13eb56da78cc7452cb0c6e5bab1652f9bd6e2f19 backend/tests/test_scanner_weight_snapshot.py
