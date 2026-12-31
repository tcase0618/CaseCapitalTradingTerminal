# CCTT J+124 — Report edge and Command Center position projection optimization
Exact J123 review-only consolidated performance repair. No change to active execution timing, scope, thresholds, notification recipients/dedupe, or production settings.
# J124: aligned full-terminal scan report-only edge projection

Exact J123 filtered source manifest 535a9e750e5d1f60d3bed0640460d1b2f496c2f4d46f0d89e843f4ffcd92b41a verified; isolated 4-file patch, clean exact apply check. No live provider/Telegram/DB/account/order/VPS/push. No recipient, dedupe, throttle, cycle lock, execution or active policy changes.

## Root cause evidence
The actual run_full_terminal_scan wrapper holds both local and advisory lease until _run_full_terminal_scan returns. Inside the full scan, equity and options execution and the durable execution funnel occur before telegram_dispatch; full scan snapshot persistence and full_cycle_finished_at assignment occur AFTER awaited Telegram. Actual fixture pauses mocked dispatch: equity and funnel already called, mutex/advisory lease held, full-cycle persistence absent, next full scan skipped, lease released only after report finished. Thus slow reporting holds scan-completion/next-cycle lock, not the preceding buy submission or broker fill. User's historical 128.6s gap may include this work but cannot attribute that particular run to these exact sources without live timing receipt.

Actual build_scan_report calls data_quality.overview and execution_gate.overview first; both can refresh/check intentionally and stay unchanged. It then called edge_dashboard.overview, whose return contains truth, buckets, attribution, options and court, but the renderer and event details only consume edge["edge"]. Internally edge_dashboard.overview re-calls data_truth.overview(persist=False), which in turn reads QC/PM/options/court; and separately reads Options Desk and Court again. data_truth's explicit persistence is disabled by persist=False, yet its incidental nested active/cache/qualification refreshes are possible. The full scan has already qualified/persisted options candidates and has current attached PM/strategy/options packets. No evidence that the duplicate calls are required to produce the consumed gain statistics or operational side effects for this report. Explicit prior QC/gate calls and all active paths remain intact. The legacy tracker calculates gains independent of its per-row serial first_seen history reads (rolling hold end/option premium proxy), which the report does not use.

Narrow optimized branch only for full_terminal variant with attached dictionaries, PM/strategy/OPTIONS exact same-scan clocks, no explicit failed packet, and no lock_lost. Manual/incomplete/misaligned/failed/degraded paths keep incumbent full overview; daily/weekly unchanged. Shared pure edge arithmetic maintains full dashboard behavior; new report-only edge reads same ordered limit500 snapshot, same exactly ordered batch_latest_closes vector incl duplicates/no new calls, same current-mark gains and report text/event/delivery. No claim these legacy mark samples are matured, independent or realized trades; no metric definition change. No background queue or lock release change. More fundamental durable outbox + receipt design would be separate.

## Actual synthetic tests and report elapsed
Exact prior J123 build_scan_report and edge_dashboard.overview loaded independently for benchmark, existing dispatch unchanged. Candidate actual dispatch with same synthetic dependencies. Five randomized paired observations per size/delay after warmup; complete report JSON/text/summary and same ordered price call match. QC+gate and send/delivery unchanged. Direct unused truth/options/court calls 1+1+1→0; nested cost not simulated, potential upstream latency not included. Actual first_seen primary read count 1→1; 84 or 500 hold-history reads→0. Injected first_seen read delay is mock asyncio 1ms per read, not physical DB latency; all network and Telegram transports mocked. Final gate was tightened afterward, same aligned branch and exact full-payload regression rerun; no repeated timing for guard-only change.

| Rows | First_seen read delay | Old report p50 ms | New report p50 ms | Paired median saved ms |
|---:|---:|---:|---:|---:|
|84|0|4.313|1.072|3.241|
|84|1ms|118.237|2.792|107.072|
|500|0|39.457|6.481|32.109|
|500|1ms|1030.058|12.203|1017.855|

High shared-host variability and artificial read delays; no production scan time, order latency, provider or fill speed claim. No real notification sent. 52 final focused tests passed (5.37s, 6 existing framework warnings), including exact dispatch 0,1,84,500,501, missing marks/entry, price/tracker storage faults (same failure, no fabricated empty send), dedupe, manual/options mismatch/missing/failed, lock lost, degraded strategy fallback, and actual cycle lock/persistence. Existing report format and dashboard passive tests unchanged. Baseline code and evidence JSONL retained.
# J124 Command Center saved protection projection efficiency

Exact J123 source `J123-verified.qg8kshjd`. Actual default dashboard calls `buildCommandPositions` at render. Previously, each Public holding independently called `savedPublicRow`, which repeated full `portfolioDisplayLoaded` membership validation (positions and orders), protection ticker validation and Set construction, and linear search through same saved list. Shared work was quadratic in positions and orders. This is not a strategy or broker defect and does not establish cause of live scan delay.

## Repair
One saved Public protection index per actual projection only (no memo across renders/clocks). Validate the same monitor source/account, hash/time, received list/count/uniqueness, freshness and failed-read receipt gates once; then validate each exact matching holding quantity, native checked time/quantity/price, monitor timestamp and status using the unchanged rules. Duplicate case-normalized ticker or malformed envelope invalidates exactly as before for JSON wire records. Preserve valid neighboring rows for row-only mismatches, all row order/data, legacy Alpaca isolation, unknown labels, no extra read/poll/control/authority. No source calls or production actions. Sparse non-wire JS arrays are not supported source data; explicit null/malformed wire rows remain globally unknown.

## Deterministic before/after
Actual entrypoint getters counted on identical raw fixtures (one Public order and saved protection record per row; reversed protection list tests indexing):

| Holdings | Ticker reads before→after | Position symbol reads | Order ID reads |
|---:|---:|---:|---:|
| 10 | 510→20 | 130→40 | 100→10 |
| 84 | 35,364→168 | 7,308→336 | 7,056→84 |
| 840 | 3,528,840→1,680 | 708,120→3,360 | 705,600→840 |

Baseline new regression 3 failed/2 passed: all three complexity thresholds failed, actual mounted page and invalid receipt behavior already correct. Corrected 61/61 five suites including Workbench, CommandCenterLayout, DailyFunnel, projection and paired harness. The production patch includes 5 regression tests, not the separate measurement harness. Mounted page 14 initial passive GETs unchanged; unrelated rerender adds none; failed and aged protection evidence remained unknown, valid recovery preserved, no POST. Existing protection behavior and scope controls unchanged.

## Paired synthetic resident JS projection timing
Exact original and corrected functions loaded in same Jest process, same raw monitor/protection/clock arguments, alternated order, warmed; measures projection only, no browser paint, networking, scanner/order or real holdings. 200/120/40 paired samples; 840 deliberately stress, not typical portfolio. Shared host, first ~5s other focused correctness was running during initial suite before timing; no simultaneous measured run. p99 of stress is max of 40 samples, descriptive only.

| n | p50 before→after ms | p95 before→after ms | p99 before→after ms |
|---:|---:|---:|---:|
|10|0.130297→0.037827|0.273682→0.087412|0.460034→0.146220|
|84|6.840275→0.361696|13.297431→0.965335|15.769500→2.106136|
|840|655.413610→2.689245|1103.896299→9.261435|1431.028016→16.472538|

Normal 10-row benefit is real work reduction but <0.1ms median absolute; 84 saves ~6.48ms median and stress confirms linear scaling. No scan-time improvement or live latency claim.

Exact full-output equality on valid workloads: 934 rows total, hashes `b494d6bf92024cb968dd8d2313f4b3c5f174fec91884901440c5890b92a228ef` (10), `ccab81304d15de92b41fe5f2259a9834fee9baa80d23f3ad371def380f9c8cbc` (84), `b169e6e0d691aaadbd530ab4fa99bf95e2fe07c98e319856af5d4d9fb0e503a6` (840). 8 mixed scenarios ×84 =672 rows exactly equal, hash `4185b69daad71ec176f4aab7e3dcaf60b03dcd46f32d9e8577e3d02f31ce6960`: valid, error, stale, wrong binding, duplicate, null row, bad quantity, duplicate order. Existing tests cover six saved statuses, imported same-symbol legacy fields, malformed native check, incomplete membership.

Baseline log `J124-command-pos-baseline.log`, candidate log `J124-command-pos-candidate.log`. Benchmark harness `J124-command-pos-benchmark.test.jsx` SHA `0374492ae0590c399ceaec4fad60d8d28ed21b24aee0db632376fac2cac91a28`; reproduce by copying into isolated candidate frontend/src/components and copying unmodified exact J123 CommandCenterPage.jsx as CommandCenterPage.baseline.jsx beside it, running only benchmark with local existing dependencies. Do not add harness to deployment code. Patch `J124-command-pos.patch` SHA `c0130f5e62565ee7e8208dda5c8e50debbaa1c3fb96d29f1d6f1d4c4eac18f69`; exact J123 apply check passed.

## Independent integration
6 changed files; patch SHA256 09d2d6582f3c3e28a800fe8693fa37cd90b74dec38b143305f40b4197fcf7faa, Git blob d4ab978a17401ba340fe6fc9205e9d77a5c7f808; cumulative563 paths SHA256 3f13a1634d7e9773807436031cefacb3fd61f402076ec302277dc55bf1d8367b; filtered1004 SHA256 d7754b776b0b10c6ae63093ddf2566476f53b2aecbf6855ce16da580af5aad93. Full regression and build pending; measured local report and projection only, not live scan/price/fill timing.

Independent integration passed: 5,792 backend,16 skipped,154 deselected,128 subtests; 1,205 frontend across72 suites; optimized CI build passed. Exact1004 filtered unchanged. No live scan-to-fill or actual VPS verification.
