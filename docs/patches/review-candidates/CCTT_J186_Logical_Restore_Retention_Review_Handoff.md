# J186 — independent logical restore retention review (REVIEW ONLY)

Exact source base J185 `755e6683a78c9365fcef68c0653d19e21e8648a28685bc3219f16a53aaee2734`; J186 1,090 paths `03b18b3b630870f702593ae6e1eb86aba9c8623070683f914d0e4c1064849252`; immutable patch `1aa476cfe1c3c738b69d89e52e62c67db1fa65e14e99a736828e660a4df5e2fa`, 42,177 bytes, independently reapplied and all paths equal. Four changed paths: standalone read-only planner, reproducible synthetic PostgreSQL rehearsal, tests and runbook. No modification of trading code, provider call, live backup, upload, deletion, deployment or restart.

## Why this matters

Local checksum, successful archive-list command, a self-declared copy, or even a successful backup-verification exit code do not establish that an independently accessible backup can restore the database. J186 builds a separate logical-dump retention **review** step, not a deletion policy or an authorization. Its operator-controlled trust policy pins the verifier's Ed25519 public key SHA-256 and separately identified source and repository/failure domains. These inputs must come from the operator, not from the receipt; different labels do not prove real independence. A signature authenticates the verifier's claim, not live remote availability.

- Exact signed source archive, bytes and digest; remote immutable object version, independent repository/failure-domain identity, ciphertext digest and authenticated decryption; matching restored plaintext and full restore zero exit, schema, row count, representative invariant checks and ordered/fresh UTC clocks.
- The current local file and sidecar must also match. Metadata/size, symlink/FIFO/hardlink, same-size changed source, tampering, duplicate receipt/object identity, wrong or stale evidence, or missing proof do not qualify. Latest completion anchor is kept even when newer orphaned files exist; at least the newest two are independently retained. Global uncertain inventory causes a no-candidate result.
- No physical full/differential/incremental or WAL retention authority. Those chains are explicitly unsupported until dependency completeness and every required recovery target are independently proved. A legacy unsigned copy receipt cannot qualify.
- Fixed JSON and entry count caps, explicitly limited source hash bytes and cooperative elapsed-time budget, streamed 1 MiB chunks. It is not a continuous minute service and not a guarantee against blocked kernel I/O or subsequent file/remote changes. The user may review logical-byte estimates, not actual reclaimed allocation.
- The script emits only review hints and does not implement destructive actions or network operations. It must not be automatically connected to deletion, lifecycle expiration, or production credentials. A separate fresh independent remote verification, actual restore, operator policy and scoped approval remain prerequisites.

## Real PostgreSQL 16.11 / synthetic copy simulation

The reproducible standalone rehearsal generated three full logical dumps in a private loopback-only lab, encrypted one into a separate **local simulation** of a repository, authenticated/decrypted the stored bytes, and fully restored to a second fresh cluster. Source archive 1,511,603 B; authenticated ciphertext 1,511,631 B. Restored ledger `2:11:2.10`, 20,000 payload rows and both schema tables. Generated an ephemeral signed receipt only after those checks.

Both direct planner and public CLI identified exactly one older review candidate; two newer generations stayed protected. No archive changed from the planner. Corrupt ciphertext refused authentication, changed signed metadata resulted in zero candidates, and a deliberately same-size changed local source separately resulted in zero. Both generated clusters stopped; only lab fixtures removed.

Most recent synthetic run restored in 0.02403 s and planner review took 0.00841 s (1.51 MB). No production timing, scanner speed, remote availability, durable retention or real-space reclaimed claim.

Regression gate: 43 focused tests and 6,309 backend tests passed; 16 skipped, 198 deselected, 128 subtests. Frontend unchanged from J182 (1,696 tests and optimized build inherited). Rehearsal script and CLI run independently after final lab-only formatting. Main and production untouched.
