# J185 — bounded PostgreSQL dump growth (REVIEW ONLY)

Exact source base J184 `2e3a432e0febbe7e3ddf1525fe2f0b19e9ee02d07faad9a206ce5a1338e6f08e`; J185 1,087 paths `755e6683a78c9365fcef68c0653d19e21e8648a28685bc3219f16a53aaee2734`; immutable patch `d001a8f29c440a5ea65901b09a6352cef017b6275659de04d4e93089213e6be6`, 11,324 bytes; independent overlay matched all 1,087 paths. Four changed paths: existing headroom script, nightly shell entry point, offline tests and runbook. No trading, frontend, broker, provider, scanner, production backup starts, deletion, transfer, deployment or restart.

## Failure and repair

The previous 1.25x newest-three estimate and 2 GiB reserve were checked only before the dump. An unexpectedly growing archive could consume that reserve; a successful dump might also be published after a concurrent drop in free space. Seven adversarial shell cases and one nominal ceiling-instrumentation case failed on the exact J184 baseline and passed on J185. Using bounded 1–8 KiB actual fixture writes and simulated capacity, both a real child write error and an incorrectly successful writer hitting the ceiling are refused. A fresh capacity collapse, a fall during the dump or archive listing, and a tighter inherited limit are each covered. No multi-GB allocations.

- Original newest-three admission check is unchanged. The private staging mount is remeasured immediately before the dump. The child receives a hard and soft POSIX file-size ceiling derived from current available bytes minus the 2 GiB recovery reserve and 1 MiB publication cushion, rounded down to filesystem blocks; existing stricter process limits are respected.
- The limit applies to the isolated dump subprocess and descendants only, not PostgreSQL, the terminal, the shell or other services. A normal EFBIG write error is allowed to surface, core dumps disabled for the child, existing nice/ionice priorities preserved. Failure, invalid staging size, a writer reaching the cap despite exit zero, or inadequate reserve after dump or archive listing prevents publication. Existing J184 no-clobber/atomic receipt behavior remains intact.
- This bounds the output file, not concurrent unrelated writers, filesystem metadata overhead, or a global reserve guarantee. Adequate independent storage, monitoring, and actual recovery proof remain required; the adaptive target is not a new blanket backup admission veto. No automated deletion introduced.

## Real local synthetic PostgreSQL 16.11 evidence

Three alternating baseline and three candidate backups via the actual nightly shell, each 1,511,603 bytes with matching receipt checksum and size. Both independently restored the two-row ledger (`2:11:2.10`) and all 20,000 payload rows. A separate genuine pg_dump under a controlled inherited 65,536-byte ceiling exited 1; no new archive or completion receipt was published, staging removed and prior receipt/archive unchanged. Three fresh loopback clusters stopped; only generated test data removed.

| Controlled measurement | J184 | J185 |
|---|---:|---:|
| Median nightly shell time (3 trials each) | 0.1727 s | 0.2482 s |
| Valid fixture dump size | 1,511,603 B | 1,511,603 B |
| Successful independent restored payload rows | 20,000 | 20,000 |

The small fixture adds ~75.5 ms median startup/probe overhead; this is not a production benchmark or scan speed claim. Scanner-to-fill path unchanged and unmeasured. Real production capacity/backup/restore still require separate verified operation, exact live-source reconciliation, and authorization.

Focused regression gate: 41 passed. Frontend source unchanged from J182 (1,696 tests and optimized build inherited).

Full regression gate: 6,266 backend tests passed, 16 skipped, 198 deselected, 128 subtests passed.
