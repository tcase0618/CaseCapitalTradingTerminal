# J167 Scanner compact display projection — review only

**Not a deployed release.** Apply after the exact J166 tested candidate. Default
`GET /api/scan/tabs` remains byte-identical in six mock ASGI scenarios against
the exact J166 route; new optional `?compact=true` removes only the unused
whole `scan` packet, `tabs.core` and `tabs.strategy_screeners` after the existing
novelty/coverage calculations. Dashboard uses the compact query in the same
15-second subscription and error-state key, still sources Core from
`/scan/latest`; compatible with older full-response servers. All ledger,
specialist tabs, novelty, source scope, errors and cache states retained.
No data/provider calls, DB read count, polling cadence, strategy, risk, order
or execution behavior changed. No frontend design change.

## Evidence (synthetic actual HTTP/ASGI; not production)

| Fixture Core and specialist row count | Mock scan read latency | Before full median | After compact median | Before → after raw HTTP bytes | gzip bytes |
|---:|---:|---:|---:|---:|---:|
| 84 each | 0 ms | 9.87 ms | 6.53 ms | 199714 → 27865 | 3613 → 1086 |
| 84 each | 5 ms | 22.70 ms | 15.69 ms | 199714 → 27865 | 3613 → 1086 |
| 840 each | 0 ms | 58.88 ms | 26.99 ms | 1793588 → 258449 | 22308 → 3223 |
| 840 each | 5 ms | 85.37 ms | 42.67 ms | 1793588 → 258449 | 22308 → 3223 |

41 alternating measured trials/arm, four warm-ups, five separate allocation
probes. 840/5ms p95 132.20→55.07ms, p99 309.65→68.16ms; zero-delay 840 p99
124.57→220.85ms regressed, so no universal tail claim. 840/5ms median traced
peak 5606598→4020074B. Exact projected JSON SHA equality, unchanged single
scan-DB read and bytes. Compression calculated offline; no assertion that
Nginx uses it. Raw bytes shrink 85–86% for these repetitive test receipts, not a
claim for all real ticker payloads or total page/network time.

Baseline 7 intended backend regressions and 2 frontend failures; patched
30 focused backend passes (1 isolated PG deselected), 94 focused FE passes
including actual ASGI producer fixture; full 6055 backend passed, 16 skipped,
158 deselected, 128 subtests; 1684 frontend passed across all 79 suites/16 shards;
optimized frontend 54 assets, 2461705B. Full manifest 1054 paths SHA256
c9f58343d89e3f9768da7dca3942955bce8864b57bffa961688d8195d8e12557.
Immutable patch SHA256 518b6675286c018427c0111699457f3974fa4684de5eebd385c43029bd6949c8,
independent source reconstruction from J166 recovery + immutable patch exact.
Physical cloud browser present but isolated fixture localhost refused both
sandbox and approved host-loopback, no actual page timing. Real PostgreSQL,
live scan-to-fill, VPS and live broker state unverified. Do not treat a
successful review as deployment or production approval.
