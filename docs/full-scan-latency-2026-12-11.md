# Full terminal scan latency repair

## Measured production evidence

The December 11 scan started at 16:57:40 ET and recorded completion at
17:18:00 ET (1,219.75 seconds). Its original HTTP caller timed out at 600
seconds, but the backend continued the same scan and retained its cycle lock.

Saved stage times included:

| Stage | Seconds |
| --- | ---: |
| Core scan | 691.84 |
| Lottery discovery (parallel with Core) | 229.85 |
| Specialist screeners | 29.20 |
| PM decision | 0.72 |
| PM memory | 17.00 |
| Execution funnel persistence | 36.63 |
| Telegram dispatch, including report construction | 114.07 |

Parallel stage times must not be added to total latency. The specialist
performance ledger was previously awaited without its own timer. Provider
logs also showed Pharma HTTP 403s and earnings-calendar timeouts; the saved
timers do not isolate their individual contribution to Core's duration.

## Root cause confirmed by query plans

The PostgreSQL compatibility layer used extracted JSON-path comparisons for
string equality. The database already has a root `payload jsonb_path_ops` GIN
index, but those predicates could not use it. Missing observation lookups
scanned roughly 930,000 table rows. Recording a new candidate requires such
lookups before upsert; Learning display refresh, PM memory and execution-funnel
records use the same lookup machinery.

A read-only before/after benchmark on the same VPS database measured medians
over three executions, with identical missing-record results:

| Collection | Previous query ms | Indexed query ms |
| --- | ---: | ---: |
| strategy_observations | 745.037 | 3.060 |
| signal_performance | 31.911 | 1.075 |
| combo_stats | 246.942 | 1.219 |

These are query-level timings, not a post-deployment full-scan benchmark.
Cache state and concurrent production activity affect the measurements.

## Changes

- Add parameterized root containment predicates for string equality, enabling
  the existing GIN index. Keep the original exact scalar/array comparison and
  Python matcher. Numeric, null, range and unsupported predicates are unchanged.
- Cover nested paths, scalar/array strings, missing/null values, negation,
  mixed predicates and bound suspicious input. Compare unusual array shapes
  directly with the prior SQL contract as well.
- Time the specialist performance ledger separately.
- Add Core discovery/analysis, intelligence enrichment, snapshot insert,
  performance-ledger and Learning-display timings, plus complete Core duration.
- Persist these timings in full-cycle snapshots; use monotonic elapsed clocks.

## Verification and authority boundary

The offline backend suite passed 1,176 tests, with 17 skipped, 153 deselected
and 126 subtests. A real PostgreSQL contract test passed using connection-local
temporary tables only. No production schema/data rewrite was required for
the benchmark. Compilation and diff checks passed.

No stage was removed, no provider timeout shortened, no price freshness rule
relaxed and no older snapshot substituted. PM scoring, sizing, weights,
execution gates, stops, ratchets and broker routing are unchanged. Deployment
verification must not submit broker test orders. Next-cycle measurements are
required before claiming a new full-scan duration or declaring all provider
latency resolved.
