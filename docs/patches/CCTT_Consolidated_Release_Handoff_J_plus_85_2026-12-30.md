# CCTT J+85 consolidated successor handoff

Exact starting point: [J84 consolidated handoff](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/9f9d2fd4e8b79bfe471d940f40d43d2af45d2796/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_84_2026-12-30.md). Apply J57 and J58–84 exactly once in the stated order, then apply this single successor patch. Never reapply old component patches; main e1912bf355d35ea90cb60c1aa492509fa64229f4 contains V4.

| Stage | Patch | SHA256 | Git blob | Immutable commit |
|---|---|---|---|---|
| J85 | [CCTT_Strategy_Stage_Efficiency_after_Strategy_Source_Receipts.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/9723d4a392cce38a88aca89b308c70c5002a1d76/docs/patches/CCTT_Strategy_Stage_Efficiency_after_Strategy_Source_Receipts.patch) | `3e10f19e7b22dc58d2f43225506f389d7c7a1eb52c14d484962c4d1d8bccbfc7` | `b1c50a3a30a231b938e4b9fdeefcb757bf3df55d` | `9723d4a392cce38a88aca89b308c70c5002a1d76` |

Exact predecessor: 354 cumulative path/blob SHA256 305fc757bc4a4d7d671822f6682bdb6174c9efe1264126b2c95123a61542cee6; 835 filtered source SHA256 d56fe8184955a2844d8be0f4ccd233b18665fd3ec528b4f8188afffc184c3b3d. Changed 33 paths; 362 cumulative entries SHA256 de1df2593f4f9b1630be91489bb7b2877657391b9fc30ad058b69f9967e3465c; 841 nongenerated files SHA256 ab2e66461e49c7394056caf24b5504f752134b2d806438c389690d6fd011db71. Exact J85 patch independently applied to verified J84; source manifests identical after frontend build. Full regression: 4,796 backend passed (15 skipped,154 deselected,126 subtests passed), 773 frontend passed across 41 suites, optimized production build compiled; 45 additional backend +4 frontend tests passed. No deployment.

## J85 stage-speed and strategy evidence corrections

All timing comparisons use identical offline mocked input scope before and after. No live broker/provider calls, orders, deployment, restart, settings, main changes, or actual scan-to-fill timing measurement. Timings from separate stages are not additive. Actual SQL EXPLAIN and VPS timing remain unverified.

| Stage and scope | Before | After | Median mock time |
|---|---|---|---|
| Core squeeze enrichment (84 candidates, 72 observed and 12 unknown current short inputs) | 72 inserts, 72 events, 72 prunes, 72 prior-history reads | same 72 inserts/events, 2 prune calls and 2 prior-history reads, same all 84 full squeeze outputs | 342.553 → 172.160 ms, 49.7% lower, 1ms simulated transport |
| Pharma shock scan (84 qualified-title articles, 12 distinct tickers) | 84 forced mark lookups | 12 forced mark lookups, same 84 research rows/writes/hot classifications and scores | 218.890 → 60.627 ms, 72.3% lower, 2ms simulated mark read |
| Core flow (84 candidates) | 56 recipients of unverified directional flow credit; mean score 8.667, mean learning 7.333 | same 84 rows; 0 unsupported credit; score 7, learning 0 | 19.956 → 15.731 ms, noisy, three paired sets of eight |
| Earnings advisory (84 candidates) | 6 STARTER, 78 WATCH from magnitude heuristic | 84 WATCH research-only; no PM authority and same source reads | 33.688 → 2.451 ms, last 20 paired repeats |
| Government display (100 raw, 50 recipient-mapped records) | awards and missing coverage shown as verified or zero | same 100 raw and 50 mapped, explicit partial/unknown, no unsupported aggregate | 3.533 → 3.700 ms first pair; 4.247 → 3.535 ms second, noise |

### Squeeze history batching
Use one frozen receipt clock for the scan and safe bounded batches (max 64 exact unique symbols, up to two rows per symbol to detect ambiguous timestamp tie). Reuse independent per-symbol query/order/window/post-match; tie fallback uses original scalar latest. Insert-many retains ordinary row/event semantics (no reduction in writes), scoped prune semantics; duplicate symbols use ordinary scalar path; no retry after possible mutation. Unknown current short data and unknown history remain distinct from measured zero. All 84 candidates and full squeeze output fields agree under controlled fixtures.

### Pharma catalyst
Price request shared only within the exact cycle/symbol scope, not persisted or used as an executable quote. Recompute age using timezone-aware publication compared with frozen observation clock. Future, old >24h, missing clock/link and feed-only or mixed title attribution retained as research-only WATCH with capped score; exact title binding enables research alert only, not confirmation of clinical outcome. Missing-URL rows have distinct retained observation identity. No price call for unverified evidence from that branch; valid rows preserved.

### Options aggregate activity
The available chain contains aggregate counts, not buyer/seller direction, sweep or event clocks. Require exact OCC issuer/root, expiration, type, strike, unique symbol, explicit measured volume/OI. Missing/ambiguous fields mean unknown. Call-volume dominance is research, not bullish flow. No positive Core +2/+3 or learning/conviction credit based on unsigned counts; retained legacy pooled points require fresh source rather than automatic admission. Preserve independently qualifying labels, original ratchet/protection context and all discovery rows. Options Desk, Tail Hunter, Case Court, ticker/dashboard and Telegram are consistent with the unverified flow distinction. No actual trade side proof available.

### Earnings PM advisory
Existing producer has no verified forward directional edge or executable entry receipt. Revalidate exact retained issuer/ticker/date/phase, adjacent reaction arithmetic and snapshot age; display observed historical reaction only, not a forward PEAD signal. Remove one heuristic copied three ways into PM, magnitude-only target/position geometry and default bullish direction. Route research decisions under existing no-earnings-execution authority with zero allocation; below threshold rows remain in not_routed discovery list with reason; cached legacy decisions display WATCH only without history mutation. No profitable strategy validation.

### Government research display
Existing award-search amount is accumulated not incremental obligation; recipient mapping does not bind issuer identity. Distinguish provider failure, returned bounded scope, missing amount, duplicate rows and no comprehensive census. Preserve visible research records without positive score/authority or implied contract-spurred revenue. Existing live display GET still contains pre-existing provider/subaward cache interactions; no live use or new provider request was performed. Do not treat it as passive production navigation. Existing /agency Telegram display no longer makes unnecessary target/fundamental calls.

Actual historical source remains incomplete for genuine per-lane outcome evaluation. No proof of trading edge. At 04:03 ET the already-rendered terminal showed PRE-MARKET, sync 03:04, HALTED/BLOCK/UNKNOWN/HALT, discovery DOWN, scan unavailable, age reference Dec29 18:09. No state-changing interaction; live release or cycle timing not verified.
