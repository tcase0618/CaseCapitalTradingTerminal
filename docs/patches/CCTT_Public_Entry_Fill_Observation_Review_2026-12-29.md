# J+75 — Stage 13 entry-fill observation provenance, December 29 ET

Review only. No production changes, new Public stream, broker requests or live orders.

## Defect

Entry reconciliation validates exact ID, ticker, BUY, cumulative quantity, price and status, but its operational `filled_at` is populated by prior local value, broker order `updatedAt` or local clock. A status-update or receipt-validation time is not necessarily the actual execution time; legacy values cannot be retroactively verified. J74 timing only covered preflight/placement response, not fills. A faster observation is not a faster execution.

## Repair

Record first and latest **positive, validated cumulative entry observations**, separately from the unchanged operational filled_at. Preserve prior-fill-known marker, direct order vs direct post-cancel vs exact-ID search/portfolio fallback basis, local validation timestamp, internally consistent order-update clock, and independently verified broker-reported cumulative fill timestamp via existing execution timestamp validator. Missing, contradictory, future, foreign, incomplete, duplicated or malformed timestamp evidence remains unverified; it cannot erase otherwise valid quantity. Cumulative execution list represents the last execution of that quantity, not necessarily the first or final full fill. Retain first recorded observation across partial-to-full progression; prior known fills mean it is not the first historical observation. On old fills with no new positive poll, no invented observation. No new requests, decisions, state transitions, stop logic, learning weights, DB write operations, or polling frequency. Do not use validation time as wire arrival or broker fill time. Search/portfolio fallback validation is not proof of freshness at validation time.

| Same 5 complete mock reconciliation trials | J74 | J75 |
|---|---:|---:|
| Median reconciliation wall time | 7.536 ms | 8.830 ms |
| HTTP requests | 9 | 9 |
| Entry ledger calls | 1 | 1 |
| Valid positive fill observation retained | 0/5 | 5/5 |

Exact request routes and order terms, quantity/status, ledger call and observed protection outcome unchanged (fixture protection status OUTCOME_UNKNOWN, not verified stop coverage). This adds ~1.3ms local measurement overhead in the fixture; NOT a speed improvement. No live scan, placement, fill or observation time measured. 17 new regression tests, 76 focused before final partial-to-full addition, final independent stack 4313 backend passed, 15 skipped, 154 deselected, 126 subtests passed. Frontend unchanged.

## Event-driven follow-on, deliberately not wired yet

The existing price-stream task is not a broker order event consumer. The actual minute reconcile path does portfolio and history lookup, exact-ID reads, then can change protection/cancel orders. Invoking it for each event could collide with ordinary scheduled reconciliation and burst account-wide REST pacing. No equivalent independent event source with verified account/order scope is available in this review. Do not install a new stream or enable a wake by default. A safe future offline prototype must (1) only accept authenticated account-scoped exact existing order-ID hints, separate frame arrival and broker execution time, (2) coalesce duplicate/out-of-order updates using bounded queues; never infer fill from event headers or order-modified time, (3) use the existing serialized authoritative REST path, preserving rate limit, freshness, idempotency and cancellation reconciliation, (4) keep the existing one-minute safety fallback on lost/disconnected stream, and (5) test unknown identifiers, partial, correction, reconnect/no replay, timeout, order and account mismatch. No claim of reduced broker fill latency. Stage2 independent saved-data read optimization is next; do not combine live providers or cached success with evidence not yet available.

## Exact review assembly

Base: [J+74 consolidated review](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/cf7491fe1f1a45d7d8a893db28ed08bfd4f022ad/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_74_2026-12-29.md), reconstruct exact ordered stack with 296 changed paths /798 filtered source, then apply only [J+75 patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/525c98293c91e9c0abba6ff432842139f3953edf/docs/patches/CCTT_Public_Entry_Fill_Observation_after_Stage_Timing.patch), SHA256 64ea4c1dfca4b80ba34bb016423c7ef8f8cdae8eb7bc0b42297235d5772fa123, blob 34ea567373f9288449e6e51524624854afc4d674. Independent clean apply, source equal. 297 union changed paths manifest SHA256 c016e49b62dca92763f13a893373eba57d2b70fd545293822153dccbce1a3ee2; 799 filtered source manifest SHA256 fcd43ba0dde8bc61ebb3fcd7f170453a75cd3ef25d95d0f487a5d30b02718e01. Same ledger algorithm as J74. Exact main unchanged. Prior actual PostgreSQL, pool capacity, disk, Windows, served build, live protection and authorization gates remain.
