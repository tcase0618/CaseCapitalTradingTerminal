# CCTT J180: isolated encrypted backup and PostgreSQL recovery rehearsal
**Review only; no production changes, off-host account, upload, or restore authorization.** Exact J179 base 1,076 paths SHA-256 a4af4c53bf06ae63edf27b8ca35094560dce18b7ee2b609048eeb4d6ae128808. No runtime application source changes or actual VPS/database content.

## Rehearsal
Adds an explicitly synthetic, nonprivileged PostgreSQL recovery rehearsal tool. Accepts only a complete local PG toolchain; does not accept a live DSN, data directory, credential, or remote destination. Creates fresh private temporary directory and four generated loopback-only clusters on distinct ports, strips inherited environment, proves data-directory identity before readiness/read/use, stops only its generated clusters even after partial startup. Uses a synthetic ledger, not real account or market data.

Final actual PG16.11 isolated run:
- Logical dump 1,931 bytes, encrypted object 1,959 bytes; decrypt/hash round trip matches; a changed authentication tag/ciphertext refused.
- Actual logical restore to a fresh separate PG cluster yields expected 1 row / 8 units / 2.10 floor.
- Native physical base backup and its copied recovery image pass pg_verifybackup.
- Actual archived WAL replay to named recovery point restores 2 rows / 11 units / 2.10 floor and excludes the post-target row.
- Independent recovery copy with target WAL absent fails to reach intended target; explicit missing-WAL recovery refusal observed.
- All four synthetic clusters stopped; inspected and retained only synthetic logs in private evidence, removed the three generated stopped lab directories to avoid consuming working disk.
- Synthetic fixture timings (seconds): logical dump 0.081; logical restore 0.011; base backup 0.109; PITR startup/replay to named target 0.342. These tiny fixture timings are **not production recovery-time estimates**.
- Three focused tests pass (two offline safety guards, one real isolated encrypted logical/PITR rehearsal), actual JSON result retained. Runtime backend/frontend byte-identical to J179/J176; full backend 6,191 passed, 16 skipped, 198 deselected, 128 subtests; frontend 1,694 tests and optimized 54-file build inherited. No provider request, real backup transfer, production key creation, data deletion, restore or archive settings change.

## Staged off-host plan
The accompanying plan distinguishes the immediate verified logical-copy path from the longer-term incremental encrypted backup repository and WAL archive path. It includes official PostgreSQL/pgBackRest/B2 references. Do not enable production WAL archiving until independent remote destination and backlog alarms are verified; failing archive delivery can fill the local filesystem. Preserve local backups until fresh off-host copy and actual isolated restore are proven, and source-retention scope explicitly approved. The native rehearsal demonstrates PostgreSQL recovery semantics; pgBackRest itself and any real S3-compatible repository are **not** yet tested. No paid subscription or credentials provisioned.

## Exact source proof
1,079 source paths SHA-256 328269b4414dd5eb4b96e12a975cb3f1a9dd69399251471f2837738f55308b49. Three new files, patch 20,846 bytes SHA-256 fe15e00f904409d60a9bab158b8cb72804cf1208ae136a85c6ffac5f9123bb03. Independent exact replay verified. No deployment.
