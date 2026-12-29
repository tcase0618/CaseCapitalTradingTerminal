# CCTT Dark Horse batch latency and missing context — J+54 (2026-12-29)

Review-only follow-on to the exact J+53 consolidated candidate at
`65e0bb0b11d07cc72f41431055243d5d90fbadfb`. Main
`e1912bf355d35ea90cb60c1aa492509fa64229f4` unchanged. Do not apply to
live independently of the ordered release. No VPS changes, broker requests,
orders, runtime setting or deployment.

## Reproduced
The scanner queried 35 days of close-only history for all final candidates,
then set every context's 30-day average volume to None. The signal requires
that input, so there was no possible alert. In the service, the warmed FINRA
snapshot was loaded again per ticker. On an outage, the entire retry window
could run per candidate. The scanner also represented this as an empty list,
rather than unavailable context. This is a code-level latency mechanism, not
proof of specific live delay or missing buys.

## Repair
- Scanner no longer downloads close-only history or requests FINRA for this
  impossible context. The saved v32 receipt explicitly says UNAVAILABLE,
  MISSING_DATED_AVG_VOLUME_30D, requested count, evaluated zero. Existing alert
  array stays empty as before. Other candidate, score and risk paths unchanged.
- Standalone and batch evaluator reject nonfinite, nonpositive, boolean or
  otherwise nonqualifying necessary inputs before any FINRA I/O. Valid callers
  keep the existing optional VWAP and threshold semantics. Batch takes one
  shared FINRA snapshot after qualification; no retry per candidate. Same
  alert shape/order/upsert keys and persisted qualifying alerts on valid inputs.
- Invalid volume cannot generate an alert. FINRA total / ADV is only a proxy,
  not measured off-exchange share, identified institutional purchases or
  individual blocks. Dated OHLC, matching FINRA trading date and genuine
  30-day ADV are required before considering any scanner lane activation.
  A separate review should validate publication dates/cache and alert display;
  this does not resolve those issues.

## Controlled benchmark (84 synthetic candidates, three runs, median)
Injected 5ms DB and 2ms provider latency, same prior-day snapshot and input
fixtures for old/new. No live provider/broker. All valid returned alert
payloads equal, including 56 alerts and 56 upserts.
| Case | Cache reads old→new | FINRA fetches | Alert writes | Median ms old→new |
|---|---:|---:|---:|---:|
| Missing ADV | 85→0 | 0→0 | 0→0 | 486.78→0.14 |
| Outage (qualified context) | 85→1 | 340→4 | 0→0 | 1298.42→14.72 |
| Valid cached context | 85→1 | 0→0 | 56→56 | 477.64→6.32 |

The scan also avoids a history batch entirely, not timed in the mock.
These are controlled operation counts and timing, not measured VPS speed,
not a claim of improved returns or a reason to loosen trading checks.

## Tests
Initial 26 focused baseline tests: 22 expected failures, 4 passes.
One additional explicit valid-boundary/optional-VWAP test added.
Independent zero-fuzz replay: 83 passed including relevant X Factor/scan
regressions. Two scanner universe tests (2 and 84 candidates) preserve the
entire result list and scores; no downstream module suppression.
Full backend suite: 4084 passed, 14 skipped, 154 deselected, 26 warnings, 126 subtests passed in 97.02s (0:01:37)
Python compilation passed; frontend source byte-identical to J+53
(previous verified 726 tests/clean build; not rerun as unchanged).
b5fbd051b2cd4a5ac75bb7ff6f9556426be0c4d7 5922a6c7314fa7db026f4db4768bd8abf26726b6 backend/services/dark_horse.py
00dd6f8e5ae784db0cacb119e5ca3a66d85a2a49 6912abaf1aac7d675df8408ffec62cb44407e82b backend/services/scanner.py
- 2b6933d6ab01ead417ecaaaad59687dfc3ab4956 backend/tests/test_dark_horse_batch_latency.py

Patch SHA256 `583b84502aad77dff5ea51c5bed1025dcdd3dcb4f75668d0f92bc8be5a79d105`.
Patch blob `862a82cca8162d036dfbd951e30ad0a350f0c49b`.
Independent cumulative 268-path git-blob ledger SHA256
`c7ba23cf965538303abda280ee9b661f5f6ab86803cc389cad6d6fb1a4521689`.
All 268 paths independently matched.

Verified immutable patch commit: `722a6dd6b66fc648b7a055bc45dab3cc95b5f3cf`.
