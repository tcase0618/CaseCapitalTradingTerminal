# J184 — no-clobber PostgreSQL backup publication (REVIEW ONLY)

Exact source base J183 `322baaffbb34dcc72a74bfec01ab93021cc0b7e10456601b7f52041194ba25a2`; J184 1,086 paths `2e3a432e0febbe7e3ddf1525fe2f0b19e9ee02d07faad9a206ce5a1338e6f08e`, immutable patch `bcb65242fd49ff2587455f2f7b46396abcae23fd7790660125fe694f17a0cf1b`, 28,203 bytes, independent overlay exact. Four changed paths: backup writer, metadata receipt implementation, offline tests, runbook. No trading, strategy, scanner, frontend route or broker changes; no VPS deployment/restart/backup starts, upload, retention or deletion of real data.

## Confirmed baseline faults (all six targeted failures reproduced)

- Invalid DSN parse was swallowed by an empty `eval`; a fake dump could still run with inherited libpq target variables. Reject invalid/unsupported DSN before client invocation; explicitly clear inherited host-address and service overrides.
- A repeated backup in the same second could replace the final archive and checksum. Now one per-directory nonblocking lock, unique staging name, existing output checks and atomic no-clobber links; no overwrite and no duplicate dump for a concurrent job using the same directory.
- Password still present in local archive-listing subprocess after `pg_dump`. Now clear immediately after dump and do not expose in publication. It remains in the pg_dump process environment as necessary; not a claim that all environment data is secret-free.
- Same-size archive alteration could still report `RECENT` under local metadata-only status. New receipt version binds local device/inode/mtime/ctime/size and strict checksum sidecar. Old receipts are explicit legacy metadata, not restore evidence. Unverified data do not present as successful; no repeating multi-GB content read in the minute monitor.

Publication streams one digest and syncs dump and checksum before advancing atomic local receipt. A crash can leave a new unreceipted archive, which is preserved, never assumed safe to prune. Four injected faults (archive link, checksum link, receipt replacement, fsync) preserved previous receipt and old backup; existing archives and markers, symlink/hardlink/FIFO staging refused. Scope only local Linux filesystem and per-directory writer; check exact deployed configuration and utility support before release. No new deletion policy. No claim of remote or physical durability solely from file metadata.

## Actual synthetic PostgreSQL 16.11 through nightly shell entry point

Three alternating baseline/candidate backups against fresh loopback cluster with a 20,000-row payload and synthetic ledger. All six custom dumps were 1,511,603 bytes; each completion checksum and size matched actual bytes. Baseline and candidate archives both restored successfully to fresh clusters: ledger `2:11:2.10`, 20,000 payload rows. All three clusters stopped; only their generated fixtures removed. Median shell time 0.2879→0.2411 s; median per-call local metadata status 0.0803→0.1741 ms (100 reads/trial), receipt 202→342 bytes. Tiny noisy fixture, no production speed claim; safety improvement not optimization. Scanner-to-fill unchanged/unmeasured. Controlled benchmark ran before final broken-symlink distinction (no ordinary path timing difference asserted).

Require approved protected backup window, pinned deployed source, measured reserve, independent backup/restore, exact live configuration and protection review before any VPS release. Preserve all real existing backups and the scheduled natural backup.

Regression gate: 6,258 backend tests passed, 16 skipped, 198 deselected, 128 subtests. Test-only final child-environment tightening rerun 26/26 exact focused tests. Frontend source unchanged from J182 (1,696 tests and optimized build inherited).
