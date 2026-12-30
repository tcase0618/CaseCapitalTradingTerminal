# J+91 — Database outage status resilience and comparable scan scope

Review only. Apply after [exact J+90](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/89d92da121b3b33e028c050f8ae97696dd01c5db/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_90_2026-12-30.md), not directly to main or a running VPS. J89 and J90 restored from immutable artifacts and their exact cumulative manifests prior to this build.

- [Ordered J+91 patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/80b28082f03812eff697c1b05886c386c66ec9f4/docs/patches/CCTT_DB_Outage_and_Scan_Scope_after_Core_PM_Source.patch), SHA256 a5da73e1ed0684db77941477283972db0ba81e26dfc93dc7acaa14de806c28b6; git blob a2ee5128f06907b623a26ef199826ffc1650bba6.
- 15 changed paths; cumulative 395 paths SHA256 243b362b70d927148f23572157edcf1292431c363c8c5f1acf50efb4bd2bae23; 866 filtered source SHA256 cdc504db5d4f93245075247f28f16be8320afa9cb53913ab014ed5989aa8aa0b.
- Clean independent apply verified, post-build source hashes match. **4,954 backend passed**, 15 skipped, 154 deselected, 126 subtests; **779 frontend / 41 suites**; optimized build compiled.

## Repairs
1. Passive status only: concurrent display readers coalesced; failed status receipts use one-second monotonic retry suppression, retain original failed-observation time and explicit retry-deferred state. Healthy results not cached across requests. Direct DB/readiness/protective execution paths unchanged. PostgreSQL health uses safe categorical errors, clears stale error after actual recovery, no raw error credential exposure.
2. Scheduler: one projected Core timestamp instead of duplicate read. On a failed evidence read, runtime jobs remain visible but counts/rows are unknown, not falsely healthy or zero. Watchdog does not start new stale-source repairs from failed retained reads; does not retry unverified repair persistence. Separate DB watchdog and position monitor unchanged.
3. Retained specialty novelty: exact current and prior source clocks/version/coverage required; old/unbound specialty rows remain visible with scope, and no false novelty. Core prior selection ignores equal/newer clocks and normalizes timezone. Independent source counts and observed zero only within identical verified scope, no new provider/database reads.
4. Scanner top metrics now display database responding/unavailable/unverified separately from Telegram configured, whose delivery remains unverified. Unknown numeric fields stay missing, not zero; Finviz saved count no longer implies verified empty upstream.

## Controlled before/after measurements
| Workload | Before | After | Calls/coverage |
|---|---:|---:|---|
| 84 passive status requests, healthy | 137.202 ms | 129.919 ms | 84→43 actual reads; 84 successful responses both |
| 84 passive status requests, failed DB | 128.080 ms | 5.983 ms | 84→1 actual reads; 0 successes both; 42 serial retries deferred with explicit failure |
| Scheduler, healthy | 22.886 ms | 21.387 ms | 18→17 reads; same 16 rows |
| Scheduler, failed retained DB | 1.238 ms (exception) | 1.815 ms (structured unavailable) | 2→1 reads; runtime job metadata, no manufactured counts |
| Matched specialist 84 rows vs prior 64 | 0.450 ms | 0.357 ms | 6 reads unchanged; 10 genuinely new retained names per options/Pharma family computed rather than unknown |
| Stale specialist 84 rows | 0.408 ms | 0.333 ms | 6 reads unchanged; earlier rows kept, novelty remains unknown |

No live trading/deployment validation, not a profitable-edge claim. Existing laptop screen 10:06:59 ET still HALTED/BLOCK/UNKNOWN/DOWN, scan unavailable; 10:00 slot completion and elapsed live duration unknown. Overnight database outage documented, actual root cause/recovery unverified. Main unchanged; only T-Dot review artifacts.

Next: provide strategy-by-strategy repair coverage and residual risk matrix, verify against actual historical fills rather than yet another generic source change. Focus on the 19 identified strategy producers and attribution gaps, compare exact old and modified logic with historical data only where original point-in-time evidence exists. Keep all valid discovery volume, no fabricated backtest or live authority.
