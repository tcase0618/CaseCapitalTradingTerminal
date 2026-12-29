# CCTT J+64 — Shared Public REST dispatch pacing and cooldown
**Offline review only. No broker calls, production changes or trading authorization.**

## Concrete rate/latency leak
The incumbent `public_api._wait_for_request_slot` booked future dispatch times, released the lock, then slept once. A later 429/read-backoff could not stop already sleeping queued callers; event-loop stalls bunched old reservations at wake, and cancellation left phantom future slots. Config minimum 0.05s allowed 20 starts/s vs Public's documented 10 requests/s/account across endpoints. Exhausted nonplacement 429 did not broadcast its cooldown. This can amplify throttling and stale quote waits; actual VPS cause not proven.

J64 uses FIFO waiter events, one waiting head, and grants only from actual monotonic time under the existing lock; rechecks after every sleep, cancellation removes waiting ticket and wakes next. The existing shared 429/read cooling mechanism now governs already queued requests; final 429 broadcasts without additional retry or unnecessary sleep. Existing numeric Retry-After bounded behavior retained (need separate HTTP-date/long hint/deadline design); default 0.12s unchanged, minimum 0.10s. Every order dispatch guard and no-retry ambiguity path unchanged. No SDK/shared-process global priority change yet.

## Exact before/after local fixture
Actual limiter and MockTransport only. Same 0.12s pacing and synthetic load; NOT live VPS quote/scan/fill timing. Independently reproduced by parallel reviewer; root ran exact integrated regression.
| Test | Before | After |
| --- | ---: | ---: |
| Already queued during new 1s cooldown violating cooldown | 5 | 0 |
| First queued grant after cooldown started | 90.36ms | 1,002.13ms (honors required 1s) |
| Six cancelled waiters to next grant, measured from initial grant | 841.56ms | 122.48ms (85.4% less) |
| Minimum inter-grant gap after event-loop stall | 0.002ms | 120.46ms |
| Configurable lower spacing | .05s | .10s |
| Remaining shared cooldown following exhausted last 429, 2s hint | 119.34ms | 1,999.85ms |
| Placement attempts on mock 429 | 1 | 1 |
| Transport after dispatch guard rejects | 0 | 0 |

Do not present a required cooldown as speed regression or claim quote throughput based on sleeping requests. Actual scan/PM-to-fill not remeasured here. FIFO fairness maintained; one process only. SDK REST uses separate methods bypassing this limiter if enabled; priority, SDK admission, account-wide cross-process budget and 429 hint parsing need later tests. [Public API FAQ](https://public.com/api/docs/faq).

## Verification
Baseline7fail4pass; independent review11 new passes;103 focused and independent full4223 backend tests,15 skipped,154 deselected,126 subtests. Python compile, 787 source files exact and 279 cumulative blobs. Frontend byte-identical to 755-test J60/63. Stale J63 entry and protective exit dispatch checks pass unchanged. J61 isolated PostgreSQL gate remains conditional.
Patch CCTT_Public_REST_Dispatch_Pacing_after_Entry_Freshness.patch
SHA256 51bf5e2ad3188bce51b1eb35d2541581f48288c13046fe37a1331958d3325eec
Blob 42e957b7436a409ac4f97e51440f0a8fca43db81
Immutable T-Dot f9c268566f532a92c1e40fdc62bdcc59acf6228f
Ledger279 SHA256 1d58f3d9a89e942fab687ed73e41522afbd6395b210b6ab65f1198645728add1
Source787 SHA256 d79d47906e9a51e2e5a6f27a1158f4b4f1e9585fde3ba0961a8b476ca6352591
Changed backend/services/public_api.py 8c8e35379eddb9755c6aa58b5dd949734e0cf5cc → 0d05472be008d6f0d423788e5eb77fb9367acac3
New backend/tests/test_public_rest_dispatch_pacing.py 49404dfb0f1a9c89c82df0c56cb74c9dc093c721

No current runtime/quote/fill improvement verified, no deployment authorized.
