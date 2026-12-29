# J+52 — attention-list freshness and source availability (review only)
Base: exact J+51 candidate; canonical main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged. This is an ordered follow-on review artifact, not a deployment or permission to change trade behavior.

## Reproduced defect
The Yahoo trending and Barchart unusual-options readers reused expired cached tickers indefinitely when the provider returned a non-200 response or raised. They also accepted future cache timestamps and malformed HTTP-200 replies; Barchart's page-wide attribute regex could include navigation symbols or mistake a challenge/client-only shell for an observed empty list. The same symbols were admitted into discovery, lottery, and trigger evaluation; the Barchart QC probe reported success even on unavailable data.

## Proposed correction
- Fresh cache only at nonnegative age strictly below the existing TTL. Keep last-good cache internally, but never return expired/future data as current upon failure.
- Yahoo verifies response shape, explicit quotes list, provider error state and symbol fields; genuine empty stays distinct from missing or malformed data.
- Barchart requires a recognizable unusual-options heading and one actual table with symbol and volume/open-interest headers; symbol attribute must match the displayed symbol in the symbol cell. An explicit no-results row may be empty; generic no-data messages remain unavailable; missing table, client-only shell, mismatched row, challenge or malformed data is unavailable. These are **synthetic fixture contracts**, not a claim about current live Barchart markup. If the vendor serves another grid shape, coverage is unknown pending a verified fixture. No challenge bypass or live call was made.
- Return None for unavailable; preserve a set for measured results. Batch warmup passes None explicitly without refetching for every ticker. Unknown and observed empty are distinguished in saved observation receipts. No stale list enters active triggers, discovery or lottery, and an unavailable lane does not suppress a valid independent lane. QC reports unavailable rather than falsely refreshed.
- Existing thresholds, eligible symbol format, order behavior, provider endpoints/timeouts, and archive records remain unchanged. No additional upstream requests, no refreshed timestamps for failed reads, no deletions of last good records.

## Reproducibility
Patch file `CCTT_Attention_List_Freshness_after_Source_Observation.patch`, SHA256 `f252c2c79412196370ed599ee86aafdaec783abf8c61ba3074d2f2fa82ded71a`. Five changed paths. Baseline 24 failures/6 passes on 30 focused cases. Candidate 30/30, independent zero-fuzz reconstruction 134/134 combined discovery, strategy and X Factor cases. Independent reconstruction and candidate match all 264 cumulative source blob hashes. All 274 frontend source paths byte-identical; prior J+49 full 716 frontend passes retained, not remeasured. No new provider calls in tests.

Before release: validate actual Barchart retained page shape via approved evidence, consolidate ordered source changes, verify exact runtime, existing disk headroom/protection prerequisites, and repeat licensed/authorized normal UI verification. No live performance, coverage, or trading benefit claimed.

## Changed source blobs (before, after, path)
```
51830efb7cacac32f2c49c96b662cf8e1f09fc92 e2a5baa9f9baafad5cc8f2b9b928866a76e6c7cb backend/services/x_factor.py
e74f237b8e80176dd700362555f5ed8e74b16a74 c39b9235e7ff454cfeb55690bd186a5ce1259bb9 backend/services/lottery.py
25af618865658b44d96b463743d9a34b896bc025 fcb39bfdf4172d2cae5eb98906d8be8989705e95 backend/services/strategy_screeners.py
ea0a71791633bfa5c537a5eee134eed029b36676 9c473d89e4206b7ece7acf09bc2f3f10e5054906 backend/services/data_quality.py
- 43608548c3230c62a72c3906ed32734f40f032ee backend/tests/test_attention_list_freshness.py
```

Final independent full offline regression: **4,044 backend passed** (14 skipped, 154 deselected, 126 subtests); 85.90 s. No live or production changes. Immutable patch commit a49f8e39853d4fd72ea5535378528bb78eb85b17, verified blob 8151a4d8f88b1a9bb13b38e6e49333dbfa39cb08.
