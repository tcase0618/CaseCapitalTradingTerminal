# J+51: X-Factor source observation integrity

Review-only T-Dot, exact J+50 predecessor (8b7a9facfcc4c39b3bcb85f3f30f0180d44e7826).

## Defect reproduced
StockTwits previously counted a message even if its time was missing, unzoned, malformed or in the future, or if the same message was duplicated. Yahoo RSS velocity counted every pubDate in a response, including unrelated article dates, duplicate entries and future dates. Both could inflate existing attention triggers; transport failure also became measured zero. These were reproduced with local fixtures; no specific live trade or drawdown was attributed to the defects.

## Fix scope
- StockTwits verifies stream identity where supplied, message symbol membership when present, stable positive message ID, zoned timestamp within the preceding 24 hours, and counts unique IDs. Conflicting duplicates quarantine that ID. A partial page retains a lower-bound observed count but does not contribute measured counts or sentiment to the existing spike/flip baseline. True empty bound pages and valid complete returned pages are distinguishable from failures; this is **a returned page sample, not a complete platform census**. Old valid-looking retained numeric rows remain compatible; their original raw message purity cannot be reconstructed.
- Yahoo RSS parses the actual channel's item records; matches explicit ticker or existing scan-company issuer using the already-tested news attribution helper; validates a zoned publication time in the preceding six hours; deduplicates by stable link (strips utm tracking/fragment), GUID and normalized headline. Verified positive count is a lower bound; unusable relevant evidence without a confirmed count is unknown, not zero. A genuine six-article match still fires the existing trigger. The scanner uses only existing unambiguous company names with no added lookup/request.
- Provider-limited samples do not establish comprehensive source coverage or a buy edge. No new providers, requests, network activity in tests, scoring threshold changes, order behavior changes, data deletion or production changes.

## Verification
- New tests on prior version: 30 failed, 1 passed. Combined J+50/J+51 focused and independent zero-fuzz replay: 56 passed each. Tests cover clocks, stale/out-of-window, duplicate/conflicting identities, malformed/empty/failure responses, issuer matching and unrelated terms, unique verified articles, genuine threshold, independent trigger survival, partial baseline exclusion, and mock scanner handoff.
- 263 cumulative changed-path hashes match both candidate and replay. 274 frontend files unchanged from J+49, previously 716 frontend tests.
- Full backend: 4014 passed, 14 skipped, 154 deselected, 126 subtests passed.

## Limits
Reddit partial/failure coverage and stale trending-cache fallback remain separate review targets. Legacy display counts remain separate from active evidence. Preserve actual discovery volume and risk gates; do not infer profitability. No live deployment. Release still held for verified VPS runtime head, disk, protection reconciliation and Windows rerun.

Patch SHA256: b6ddb77d02bf1099fe334c8012124bfba9076fa502540c7bdb2e623bff174b5c
Patch blob: e4add1953d734d3888a50dc41e07073e8a3ef6c5
Patch commit: bcaf259bbe332f9b84decbf5a77a3b27aedcd038

Exact path hashes (before after path):
f1cc2c3460632ca1e049a7a79f20dc2e977ad820 51830efb7cacac32f2c49c96b662cf8e1f09fc92 backend/services/x_factor.py
208de9270d6c2ad85bf13f83649cb8fceea7b552 00dd6f8e5ae784db0cacb119e5ca3a66d85a2a49 backend/services/scanner.py
0000000000000000000000000000000000000000 3e7da64bf4259e4e5353738d9226fc72414def0c backend/tests/test_x_factor_source_observation.py
