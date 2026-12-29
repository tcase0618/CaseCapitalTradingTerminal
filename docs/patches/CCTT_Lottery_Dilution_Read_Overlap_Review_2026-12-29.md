# CCTT J+71 — Stage 1 Lottery local dilution-read overlap, 2026-12-29

Review-only continuation after exact J70. No change to production or trading authority. The Finviz common-prefix idea is deferred: Core's 300-name scrape and the Lottery/Options 80/35-name pulls consume price, volume, and membership at different points in the cycle. Current scraper returns an unqualified list, not a verified complete page-prefix receipt or per-page freshness contract. Sharing that list could silently substitute older observations or reduce discovery. Instead, optimize a known independent local read in the specialist path.

## Defect and correction

Up to 220 deduplicated Lottery names are enriched sequentially, even though each candidate's existing 90-day local SEC filing query is independent. Each still uses its original ticker, form/title criterion, cutoff, sorted order, projection and cap of five retained matches. No new provider pulls, no request/submission changes, no dropped queries, no relaxed filing or halt evidence. No-match remains UNVERIFIED_LOCAL_QUERY, never a verified filing census. An unknown halt is never relabeled clear.

Process a bounded pair of candidate tasks at a time, not 220 queued requests. The existing PostgreSQL adapter's pool maximum is clamped to two (may be configured one). Do not artificially increase the pool. Preserve original candidate order via ordered gather, then the unchanged Day2 and final stable score sort. Score, tier, penalty, eligibility, signals and annotated evidence unchanged for identical receipts. Each read's actual timestamps remain truthful; no frozen live timestamp. No snapshot is saved when a worker fails or parent cancels. Cancel and drain outstanding peer before propagation; no further batch starts. Both normal persistence writes stay after all checks.

## Matched controlled benchmark

Five paired runs of the actual dedicated Lottery entrypoint in a synthetic fixture, 220 fully deduplicated names, 8ms mock SEC reads (first 16ms), other source/mark/enrichment reads fixed as synthetic and identical; no actual network or broker, no live PostgreSQL. The complete result, ordered set of SEC queries, and both saved payloads have identical digest in all ten fixtures: b30f4e7af7ea6dcaa40715016fc11d9518392ad43e97ff6e39e78fa7cff03d74. 220 reads and 220 candidates retained, 74 with dilution evidence, one halted candidate; two snapshot writes each. Peak local reads 1 → 2. Query and risk logic unchanged.

| Measurement | Before samples (ms) | After samples (ms) | Median |
|---|---|---|---|
| Candidate SEC dilution/enrichment stage | 1881.732,1928.526,1895.231,1921.405,2080.939 | 999.179,983.056,1029.939,1040.648,1005.709 | 1921.405 → 1005.709 (-47.7%) |
| Entire dedicated Lottery mock cycle | 2005.137,2036.625,2005.742,2048.806,2235.437 | 1113.940,1084.304,1152.959,1171.116,1132.073 | 2036.625 → 1132.073 (-44.4%) |

Single-connection mock pool control, three runs: 2009.585 → 2016.255 ms (+0.3%, no gain); all 220 retained/risk reads complete, peak physical read one. Improvement requires independent read capacity. The actual pool, concurrent Core/other stages, contention and real VPS query cost must be measured before asserting full-terminal speedup. No claim of overall terminal cycle, PM-to-submit, broker fill latency, strategy edge or execution performance. Last observed live saved scanner 10:31 ET from configured 10:30 slot, duration/actual full-cycle/fill unverified.

## Verification and exact identity

Six new regression tests; four fail on old serialized version, two existing behavior cases pass. 81 focused pass on independent replay (new tests cover 220 docket, order/coverage, odd sizes, failure and cancellation). Full controlled backend suite: 4270 passed, 15 skipped, 154 deselected, 126 subtests passed. Frontend unchanged (previous 755 tests). No live changes or orders.

Patch SHA256 7659c2d2870a76d53698630b84947a42fb5d5bba3bc28d2e30d251ef814de10a. Exact J70 checked first (290 paths/793 filtered source). Independent dry application, byte-identical resulting candidate/replay tree. Changed only backend/services/lottery.py and backend/tests/test_lottery_dilution_overlap.py. J71 291 paths SHA256 4be31742bcda7b1a5110abad961e9e0458f0674a48d394f88e9bb7ee6ad474b7; 794 filtered sources SHA256 e64ad34f45b183a158a3f314bf9a3668411d2aa53116fc2aa449529c268c93a8. Apply only once after exact J70. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged.
