# J183 — encrypted incremental backup rehearsal and fail-closed verify gate (REVIEW ONLY)

**Scope:** actual synthetic local PostgreSQL 16.11 with independently authenticated Debian pgBackRest 2.55.1 package; distinct from any production database, broker, storage provider, account or VPS. No installs, deployment, production restart, backup transfer, lifecycle rules, or deletion of real material. Source J182 manifest `204e7e8d54f8f53b97213d8366627f95762e5c9302ca45cb3fe146a49a869cdf`; result J183 1,085 paths manifest `322baaffbb34dcc72a74bfec01ab93021cc0b7e10456601b7f52041194ba25a2`; immutable patch SHA-256 `20adb579aab7199025877c304978e711da77a8daaf199305c61476a87e99589f`, 21,859 bytes. Independent overlay matched every source byte. Four changed paths: two offline scripts, focused backend tests, recovery runbook; no application/frontend runtime change.

## Actual rehearsal measurements (tiny synthetic 20,000-row payload)

| Backup | Additional total repository bytes incl. WAL | Seconds | Backup-file bytes added | Restore seconds |
|---|---:|---:|---:|---:|
| Full | 6,788,608 | 2.528 | 4,352,592 | 1.109 |
| Differential | 1,928,992 | 1.486 | 1,436,976 | 1.258 |
| Incremental | 1,791,520 | 1.935 | 1,307,056 | 1.117 |

71.58% / 73.61% less additional repository space respectively, **not a production space projection**. Full/diff/incr restored exact 1:8:2.10, 2:11:2.10, 3:16:2.10 synthetic ledger results. WAL PITR restored 4:23:2.10 in 0.982s, excluded later row. Archive encryption correct key proved, wrong key rejected (103), corrupt WAL read refused (42); only the synthetic separate copy was damaged. All five loopback clusters stopped and generated repository/key removed. Automatic expiration disabled. No change to scanner, qualification or execution stages; no actual scan-time or production latency claim.

## Critical defect reproduced

Actual `verify --output=text --verbose` returned exit **0** despite stanza status `error`, one invalid backup checksum and 7/8 valid WAL objects. The same command on good copy also returned 0. Strict new parser requires exact inventory, positive equal checked/valid totals, all-zero error details, exact stanza and full verbose report. Good CLI report accepted; corrupt report rejected even with exit 0. 32 focused tests cover structural malformed/partial/contradictory/incorrect inventory cases. This is a validation gate only, not automatic retention authority; require actual restore, independently trusted/fresh inventory and appropriate approval before any pruning. A different binary version must be qualified against its report format before use.

Debian signed release verified against pre-existing archive keyring, signed Packages.xz SHA matched, exact package SHA 4143a01dba71c12aab93e67b012b5cb93ec9f80e408080ddbde6261115da381d. References: https://packages.debian.org/trixie/pgbackrest and https://pgbackrest.org/prior/2.55.1/user-guide.html. Next: verify approved independent private storage with synthetic upload/download, then actual verified backup/restore and measured WAL rate/capacity gates. No real remote storage tested yet.

Full backend gate: 6,232 passed, 16 skipped, 198 deselected, 128 subtests. Frontend source unchanged from J182 (1,696 tests and optimized build inherited).
