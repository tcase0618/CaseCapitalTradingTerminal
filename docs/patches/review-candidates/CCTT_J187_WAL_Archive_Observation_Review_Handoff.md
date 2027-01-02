# J187 — independent PostgreSQL WAL backlog observation (REVIEW ONLY)

Exact J186 base manifest `03b18b3b630870f702593ae6e1eb86aba9c8623070683f914d0e4c1064849252`, J187 1,092 paths `df20058f3b3c0e1309d854a0631ab1300e91acf9f03f45d1e23bb415b49fbda1`, patch `52a6ded52757a72a50de318c8e598f308cd43d2bb6af188d95dd0d7ea59473b0` 22,844 bytes, exact independent overlay. Four paths: existing read-only resource-snapshot, focused tests, reproducible synthetic PostgreSQL lab, and offhost runbook.

The previous capacity sampler could observe a mounting filesystem but not the pending WAL archive queue. A failed archiver can retain WAL and consume the reserve even if the terminal itself is stopped. The new optional explicit data-directory observation runs independently of the terminal, bounded at 4,096 directory entries and a cooperative 0.5-second budget, validates a small PG version marker and the archive-status directory, observes a separate symlinked WAL mount, measures ready/done marker metadata and matched local logical bytes, and keeps race, invalid/future/unknown marker, missing archive and cutoff cases PARTIAL. No exact zero is substituted for unknown. A complete empty queue still does not establish archive mode, destination availability, or a valid remote restore chain.

No new database/provider/network calls, archive content reads, pruning, timer/control changes, terminal restart, or order behavior. Explicit operator path is required; otherwise NOT_REQUESTED. Existing memory/status/capacity fields preserved, and capacity-only invocations remain passive. Five-minute ready age advisory is descriptive only. Read budget is cooperative; not an absolute I/O deadline or guarantee of free space.

## Actual isolated PostgreSQL 16.11

1 MiB WAL segment fixture, simulated unavailable archive command:
- Before: pg_stat_archiver archived 0, failed 1; probe observed one ready marker, 1,048,576 matching logical bytes.
- Restore availability: archived 2, historical failure count still 1; probe observed zero ready markers. Archive destination verification still UNVERIFIED.
- Total local WAL files 5,242,880 logical bytes; no excessive allocation. Actual recovery ~1.03s, 100 probe calls averaged 0.13286ms (tiny synthetic lab). One cluster stopped and only lab data removed. No production or remote performance claim.

32 focused (including existing capacity and CLI cases), 6,331 backend tests/16 skipped/198 deselected/128 subtests, frontend inherited 1,696/build. No scanner-to-fill path change or measured live timing.

The exact current deployed baseline's older resource script is independently verified by Git blob f8a689e9001ce5ccd76d0fab0816210faf984cf4. A separate one-file forward/reverse package preserves its original fields and adds this bounded observer; deployment must verify current source, timer/service state, explicit data directory and no restart of terminal or PostgreSQL. An independent resource monitor is not equivalent to enabling WAL archival.
