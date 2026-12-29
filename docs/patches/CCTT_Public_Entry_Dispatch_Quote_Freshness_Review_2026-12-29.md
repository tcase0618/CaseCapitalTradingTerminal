# CCTT J+63 — Public entry dispatch quote freshness
**Offline review only. No live broker request, live order, deployment, restart or settings change.**

## Reproduced buy safety gap
The PM path validates a final two-sided quote but does not send its source timestamp to `submit_equity_order`. The API awaits preflight, then the shared REST request slot. The incumbent queue clock check applied to the protective exit route, not to PM buys. A quote fresh on entry can expire during either wait; session can also roll over. This is a reproducible source defect, not proof of today's actual losses or an actual stale fill.

Bind the exact final provider-clock evidence to the PM BUY adapter. Validate timezone-qualified time and session before preflight, then again immediately before the REST placement request after waiting in the shared request slot. Keep configured freshness tolerance unchanged, reject missing/naive/future/expired clocks. No last-trade or receipt-clock substitution. Existing amount/fee fallback refreshes the original limit in the same session and binds the new verified quote evidence; persist original final and dispatch quotes separately. A definite local expiry has `order_phase=preflight`, no placed order or ambiguous receipt, distinct reason `public_entry_quote_expired_before_placement`, and only the existing fresh 10:30 PM rescan eligibility where applicable (not automatic replay). Unrelated fresh names continue. No change to PM score, risk/allocation, limit price, duplicate protection, broker preflight, exit behavior, provider retry budget or trading authority. Does not guarantee venue publication or execution.

## Before → after (five paired mock HTTP transport runs, 15 ms per mock response)
| Condition | Incumbent mock placement requests | Review mock placement requests | Median adapter before → after |
| --- | ---: | ---: | ---: |
| Quote expires during preflight | 5/5 | 0/5 | 33.091 → 19.155 ms |
| Quote expires waiting for request slot | 5/5 | 0/5 | 32.801 → 16.413 ms |
| Already expired clock | 5/5 | 0/5 | 32.296 → 0.351 ms |
| Missing, naive or future clock (each) | 5/5 | 0/5 | invalid quotes blocked before preflight |
| Session rollover while queued | 5/5 | 0/5 | 32.370 → 16.406 ms |
| Healthy control | 5/5 | 5/5 | 32.001 → 32.420 ms |

35/35 unsafe mocked placements are now 0/35, 5/5 healthy controls remain. Stale preflight/queue cases still preflight once, then block before placement; no automatic replay or false fill. Initial invalid clocks no longer consume preflight requests. Mixed two-name full-cycle fixture proves untouched healthy candidate still submits while expired candidate gets definite-local rejection. Adapter latency is not scan duration; the guard is a safety repair, not a claimed faster healthy buy. Whole actual scan and live buy-fill durations remain unverified; no live comparison. J62 last equivalent full-cycle mock 171.19→129.59 ms, first submission 125.27→84.60 ms; not remeasured as full-cycle wall clock in this stage.

## Parallel stale quote prevention design
Public's official documented quotes are batched REST with independent bid/ask/last provider timestamps; the WebSocket exposes order/fill account events, not a documented equity market quote stream. API quota 10 requests/s per account shared across endpoints, 429 backoff. Overnight single ATS/illiquidity/outage can produce no new quotes; no architecture can promise fresh provider quotes for every symbol.
- [Public quotes](https://public.com/api/docs/resources/market-data/get-quotes)
- [Public API FAQ](https://public.com/api/docs/faq)
- [Public streaming order updates](https://public.com/api/docs/streaming/order-updates)
- [Public extended-hours disclosure](https://public.com/disclosures/public-extended-hours-trading-disclosure)
- [Public 24/5 basics](https://help.public.com/en/articles/16311408-24-5-the-basics)

Next independent workstream: remove terminal-origin stale waits. Scope a shared account request coordinator across REST plus SDK (incumbent SDK paths call separate client, possible shared-budget bypass if configured; actual settings unverified), prioritized protection/final quote then near-approval then discovery/UI, compatibility-aware dedup/in-flight sharing for equivalent requests, batch symbols and back off 429. No persistent display data or another feed may authorize price; no risk/position/permission stale clearance. Act on fresh independent candidates without waiting on stale siblings only if cash/PM ordering and idempotency preserved. Bounded quote recovery with current PM re-authorization/price cap and same session, no old order replay and no blanket freezes. Track eligible fresh coverage, older-side quote age at PM/dispatch, queue/response time, recovery rate, no-update vs 429/timeouts, stale submissions (target zero); test 5/10/30/90s thresholds without changing live policy or throttling discovery. Existing IBKR only if verified API data entitlement; free Alpaca Basic IEX stream 30 symbols as discovery-only trigger candidate, not Public execution source or consolidated quote. Sources: https://docs.alpaca.markets/us/v1.1/docs/about-market-data-api and https://ibkrcampus.com/docs/general/market-data-subscriptions/tws-data-vs-api-data . No paid data added or live probing.

## Verification
10 baseline failures; 10/10 new tests in five paired runs; 174 focused tests; independent exact J62 clean replay, 4,212 backend tests passed,15 skipped,154 deselected,126 subtests. Python compile succeeded. Frontend byte-identical to J60/62 (755 tests previously passed). J61 conditional real PostgreSQL gate remains; J63 depends on J62 source.

Patch CCTT_Public_Entry_Dispatch_Quote_Freshness_after_Equity_Handoff.patch
SHA256 c68fcd3b60ab6885437773a7f9df072a50ae95c5a57735d83e583dbc2fa900c1
Blob 059e87532e4f5e6d8e639db621787d8e5abf6469
Immutable T-Dot 2edec9580e0a9750720a3a17ba9b1da515e0be09
Cumulative ledger 278 paths SHA256 f11226bee14df10adfa0263af744eb1bfa9c66c1f36bc8454e407d0eba133a37
Filtered source 786 files SHA256 9339ddbc1454f7449b5fd72b3347b9ab96fc85e1c137dc5e1b608d0687112e3d

| File | Old blob | New blob |
| --- | --- | --- |
| backend/services/public_api.py | ee2db05d9b89fe3a88a02bfa7b63fb87142eb705 | 8c8e35379eddb9755c6aa58b5dd949734e0cf5cc |
| backend/services/public_execution.py | ac0100d8b39358d0e046b83a93087803c8f71eb5 | e9aa0c2bc126af8178723a618fb792f687759f83 |
| backend/services/terminal_cycle.py | 8a08af78f0e8d20bc96b5b4659dcf2dba27587d5 | bbee572dfad8f0794abf2cea08319853d1dad51c |
| backend/tests/test_public_amount_fallback.py | 195032961bc620121a3a78a1ae0650789c9e461b | 35b903df7a000f1871212751fc6619d111a65f2a |
| backend/tests/test_public_entry_dispatch_freshness.py | new | ae826a8a6478a3d05345678207432fa9cc0969a3 |

Live release requires operator review, runtime identity, disk/protection/Windows checks and real observations. No deployment authorized.
