# J+90 — Core/PM source integrity, passive scanner, database initialization

Review-only; no production changes. Apply after [exact J+89](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/6033e88f099bf9264f5745dac5731ebe4e3d060f/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_89_2026-12-30.md), not directly to main or an unverified VPS checkout. Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged.

- [Ordered J+90 patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/dddc0ea625bc26270626e46bef0af40c83e63566/docs/patches/CCTT_Core_PM_Source_and_DB_Recovery_after_Strategy_Upstream_Coverage.patch), SHA256 242bb70b7d7088f6f84c3daaf990c858f87f083484db57a256511c063daf04c7; blob 794addd1ab9abc7a31a54a3aed2628e72d7a42d2.
- 15 changed paths; cumulative 389 paths manifest SHA256 ed7d14f8f7c1386d66ff5d742c4cd5ceaafe3ebfbca7cf00387c3b5b7a0bfb91; 860 filtered source manifest SHA256 607987678e493c9f2d1b2ed9eb9aa4b7db5b4727515c85445d32ca34ddf20945. J89 was independently restored from its immutable artifact and exact manifest before J90.
- Independent clean apply and post-build source hashes verified. 4,938 backend passed, 15 skipped, 154 deselected, 126 subtests; 776 frontend / 41 suites; optimized build compiled.

## Confirmed fixes
1. PostgreSQL startup/reconnect previously created duplicate pools and repeated schema initialization during concurrent reads. Single in-flight initialization per event loop, shared failure outcome, waiter cancellation isolated, safe error categories; next normal call can recover. No raw DSN or error credential exposure. Cross-loop validity checked. This reproduces an offline contention defect, not the cause of the current VPS outage; no real DB integration run.
2. Core/Lottery handoff: explicit same-cycle packet retained, separate source time/scan ID and count; failed/empty/retained not conflated or labeled as cycle-bound. No new provider calls; coordinator reuses already-computed PM rows.
3. PM source-clock and cycle binding: known mismatched specialist packet cannot donate score or options candidate to different Core scan; preserve Core and matching candidates. Unknown legacy clock explicitly unverified, prior behavior unchanged. Options Desk cannot re-borrow excluded stale specialist packet. No new authority.
4. Manual scan reuses the one generated strategy payload and the attached Lottery result, rather than building the same specialist scanner twice. Ordinary Scanner tabs and default candidate ledger/strategy read no longer run providers or persist on missing snapshots; explicit legacy rebuild calls unchanged. Missing snapshots and noncomparable novelty render unavailable, not false zero. Keep previous valid observations, compare like-for-like original Core/ledger/earnings scope only; specialist novelty requires its own comparable retained evidence.

## Controlled timing (not live)
| Workload | Before | After | Calls / coverage |
|---|---:|---:|---|
| Cold DB, 42 concurrent readers | 9.246 ms | 7.006 ms | 42→1 pools, 42→1 DDL; 42 readers successful both |
| Failed DB initialization, 42 readers | 6.441 ms | 4.777 ms | 42→1 connect attempts; 0 successes both |
| Manual scan, 84 Core rows | 24.292 ms | 15.008 ms | specialist qualification 2→1; same 84 Core rows |
| Cold Scanner tab, 84 saved Core rows | 26.141 ms | 0.284 ms | specialist builds 2→0, ledger writes 2→0, options builds 1→0; same 84 Core rows; missing specialist scope explicitly unknown |
| Attached Lottery, 84 candidates | 13.075 ms | 12.285 ms | 0 retained reads, identical candidate digest |
| Retained Lottery, 84 candidates | 22.953 ms | 19.512 ms | 1 read both, identical digest |
| PM matched packets, 84 candidates | 27.531 ms | 24.864 ms | scores/actions/allocations identical, no new source reads |
| PM mismatched packets | 34.315 ms | 16.496 ms | stale 42 excluded, all 42 Core retained; discovery source unchanged |

Synthetic benchmark I/O costs only, small differences may be noise. No live order, speed, return, or profitability claims. Overnight saved audit documented DB unreachable at 01:52–01:53 ET; existing terminal 09:04:18 ET still HALTED/BLOCK/UNKNOWN/DOWN and scan unavailable. Latest actual scan duration and running SHA unknown; disk headroom/root cause/exit coverage require authorized read-only operator verification. No restart, deployment, broker action or main update.

Next: database availability and safe recovery path audit offline, stop repeated source/health work on outage without weakening entry/exit protections; reconcile passive scanner retained novelty scope and current-cycle receipts. Keep DB failure independent of any trading authority.
