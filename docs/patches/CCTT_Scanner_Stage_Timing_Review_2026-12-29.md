# CCTT scanner stage timing review — J+48, 2026-12-29

Review-only, after J+47. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. No deployment, order, control change or live request. This is instrumentation, not a measured live speed improvement.

## Reproduction and repair
The old scan snapshot stores the candidate-ready timestamp and duration, but only the returned document had coarse core stage timings. Discovery, quote fetching, short/target/risk calculations, options, and analyst execution could not be separated from the aggregate. The existing coordinated cycle stores its returned core stage map later. Four offline cases (0, 2, 84 candidates and a 2-candidate quote-overlay outage) failed on the absent persisted timing receipt while 18 existing date cases passed.

- Time signal collection, aggregation, fundamentals, candidate filtering, quote overlay, risk/target/squeeze, options, analyst batch, weights, analysis merge/hygiene, regime, signature/freshness and candidate ledger using monotonic elapsed seconds.
- Preserve candidate-ready finished_at, duration_sec, scan signature, original provider/write calls, ordering, risk, scores and dispatch. Do not time an unattempted conditional stage as zero. Attempted failed overlay duration remains an observation, not a success claim.
- Save a copy of completed stages in core_stage_timing_receipt, scope PRE_SNAPSHOT_INSERT, with candidate_ready_at, as_of, elapsed_sec and explicit aggregate overlap/interpretation. No insert, mirror or later ledger duration is guessed before insertion.
- Return the existing full core_stage_times and core_total_duration_sec; now also record mirror and bot state stages. Existing full-cycle persistence unchanged, independent of this pre-insert receipt. Timing values are wall elapsed durations; discovery aggregate overlaps substages, not additive. Not full cycle, broker latency or proof of provider success.
- No new I/O, write, provider, strategy or order request. Only two source files changed.

## Exact ordered patch
Apply after J+47 on the verified cumulative J+45 + J+46 + J+47 tree, not on the running VPS.
`CCTT_Scanner_Stage_Timing_after_Cache_Write_Bounds.patch`
SHA256 cab9dc528d0ecdbeb36898901890b2d2185732f916696e10fc4b7de929eabc8f
Git blob aeaff2fc95ef94b79a20a2e60eb2b58f00ff9949
Immutable T-Dot commit 0ce876dffd325ae5b36e304778e84ec2aaa47488

Before/after exact git blob ledger:
```
becc2691b2fbf07c553101e82d1ee6e7cacf8573 8479b6ea92caa06457888ddd8f339b54224966d5 backend/services/scanner.py
f3c59ceec2a4dcd704da7b6bf120cb8519f05efe 22a9179b9f318c9b2d4e39a40cbdec62efe6a170 backend/tests/test_catalyst_timing_receipt.py
```

## Verification
Baseline 4 failed/18 passed; focused candidate 22 passed; independent zero-fuzz replay 22 passed. All 258 cumulative changed path hashes matched in candidate and replay. Mock monotonic timing and preserved candidate score/trade-score, exact one snapshot/read/bot-state/mirror, original provider call counts; absence of unattempted stages, no premature insert/ledger timing. Full controlled backend suite 3,934 passed, 14 skipped, 154 deselected, 126 subtests. Frontend 274 files byte-identical to J+45 (704 tests and production build previously verified, not rerun here). No live timing claims.

Local evidence scanner-stage-timing-review-dir.txt, scanner-stage-timing-replay-dir.txt, scanner-stage-timing.patch, scanner-stage-timing-result-blobs.txt, baseline/focused/replay/full logs and full.exit. Next: pass the validated latest saved timing receipt into a passive display; no additional requests/writes, mark legacy missing and scope explicitly. Native Windows rerun, disk headroom, broker protection reconciliation and running SHA still block live release.
