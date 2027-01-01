# J166 — Scanner current/prior single-window read (review only)

Apply to exact J165 integrated source (1051 paths, SHA-256 3d03cf70fc222208e00985152055975d9dab33d4f5398201e165cdad69a378c4). Patch CCTT_J166_Scanner_Single_Window_REVIEW_ONLY.patch immutable commit 0a1f27c8c66bcd89c51c9ac49d81f11ed1302f94, blob 9e396dc95b4514df4bcd454ef28a46301ff4957c, SHA-256 8959a3f8fde97cb13b8397965aac561502dd9e0027655f1c3694ddea4a7439c3. Independent replay equals tested 1052-path source digest 1a8a75d2e7d8340b4201d4c1fae692d890179cb1553ed0de82706495e2f562c9.

## Issue and repair
GET /api/scan/tabs previously fetched current scan, then the latest two again. If a newer cycle arrived between reads, prior comparison became unintentionally unknown. A single bounded temporal SQL window reuses the current document and chooses a strictly earlier retained comparison without replacing an invalid first document with an older one. Exact raw timestamp ordering, projection excluding _id, and existing specialist clock checks preserved. Normal response/schema, ancillary requests, frontend, PM and orders unchanged. No provider calls.

## Actual ASGI route, synthetic retained SQL receipts
Paired alternating 41 trials per arm, 4 warmups, 5 separate traced-memory samples. Exact complete JSON hash/response bytes equal in all 4 cohorts. Mock database read delay is not measured live PostgreSQL or scanner-to-fill time.

| Rows | Simulated delay/read | Baseline median ms | J166 median ms | p95 baseline → J166 | p99 baseline → J166 |
|---:|---:|---:|---:|---:|---:|
|84|0|6.236|5.824|11.926 → 15.051|17.711 → 19.761|
|84|5 ms|23.583|16.425|63.594 → 27.747|152.749 → 34.306|
|840|0|31.871|28.279|53.726 → 38.013|87.508 → 42.543|
|840|5 ms|61.942|41.863|104.723 → 72.035|118.239 → 85.345|

Scan-specific SQL roundtrips 2→1, mock serialized scan bytes 171878→114438 (84), 1181092→787247 (840), ~33% less. HTTP response bytes unchanged (96654 / 769465). Traced median peak at 5ms delay 469330→425609 and 2731033→2591252 bytes. Unpaired preliminary trials noisy, particularly no-delay/tails; retained in evidence. No categorical claim of faster real browser population or live buying; only eliminated redundant I/O and paired controlled timing.

## Verification
8 intended new mounted baseline failures → 8 passes. Related focused 23 pass. Full backend 6048 passed, 16 skipped, 158 deselected, 128 subtests passed, 168.82s. New opt-in disposable loopback PostgreSQL integration test not executed. Frontend 383 source files unchanged, inherited 1681-test J162 optimized build. No physical browser timing, VPS verification, real PostgreSQL or orders. Evidence CCTT_J166_Regression_Evidence_2027-01-01.zip SHA-256 b5f37a3a6ca60a25a3b49831537abaf4b31522633a867c9609c4eefae366f191; full backend log ff08f643a660eac0c4e6ebe61c0ecde413c7b0437b6644abd2d377adff915bd4.
