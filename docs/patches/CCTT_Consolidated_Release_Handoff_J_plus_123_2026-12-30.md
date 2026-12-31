# CCTT J+123 — Options ownership and capacity diagnostic
Exact J122 review-only combined independent fixes: passive gross options reporting under owner caps, and local read-only operational capacity diagnostics; no broker/provider requests, active strategy/execution/cleanup, service restart, or VPS deployment.
# J123: bounded options gross paired-fill owner evidence

Exact J122 filtered manifest 9c5ea9e36d3886f8c6a50ed13b95c525c8ad4c8b3b5d4a67d912114131350c7b verified, isolated source candidate 3-file patch, clean exact apply-check. No actual account/provider/broker/DB/VPS or active strategy/ledger/order changes.

Defect first reproduced through actual shipped passive /api/performance/audit via ASGI and synthetic retained DB transport. The options_desk_trades source reads limit+1 (2,001), then slices to 2,000 while _option_gross_evidence checks order ID uniqueness only inside slice. An omitted earlier direct entry, exit or partial exit claimant can make a saved pair look uniquely owned. Complete same 2,001-row local audit correctly excludes the pair. All cases separately reproduced before patch.

| Synthetic scenario | Returned rows | Raw closed / reported fields | Baseline capped paired count / gross | Candidate capped paired count / gross | Full uncapped same rows |
|---|---:|---:|---:|---:|---:|
| Hidden entry owner | 2,000 | 1 / 1 | 1 / 20 | unknown / unknown | 0 / unknown |
| Hidden exit owner | 2,000 | 1 / 1 | 1 / 20 | unknown / unknown | 0 / unknown |
| Hidden partial exit owner | 2,000 | 1 / 1 | 1 / 20 | unknown / unknown | 0 / unknown |
| Capped raw empty closed | 2,000 | 0 / 0 | 0 / unknown | unknown / unknown | 0 / unknown |

Uncapped valid 1/20, empty 0/unknown, observed conflicting ownership 0/unknown unchanged. Ten actual uncapped realized-evidence payloads exactly equal after removal of additive options_owner_coverage_status. Equity evidence from J122 unchanged. Summary options section retains field counts only; no mounted UI consumes audit options gross fields, no frontend change necessary.

Narrow repair passes source cap into _option_gross_evidence. Capped branch retains raw closed/finite reported field counts, sets paired count/gross null, declares CAPPED_UNVERIFIED; bypasses per-pair parsing because omitted claims cannot be adjudicated. Uncapped declares RETAINED_WINDOW_NOT_CAPPED and uses exact existing math and ID/quantity/direction/clock gates. No additional DB/provider reads, same SQL query counts, no measured wall-time benchmark. Gross remains retained single-entry/single-exit before fees, not actual account result or net P&L. Prior cap-specific test strengthened to expect unknown both equity/option; 8 new tests include three real capped collisions, true empty vs capped zero, positive/duplicate and no unnecessary parsing.

46 focused tests passed in 5.49s (6 existing framework deprecation warnings), actual raw baseline/candidate JSON retained. No live verification or deployment.
# J123 passive operational capacity preflight

Exact J122 source `J122-verified.4jmri89a`. Changes: existing `deploy/vps/resource-snapshot.py`, `deploy/vps/README.md`, one offline regression suite. No live server, deployment, restart, order, database/provider query, cleanup, retention change, timer enablement or backup movement.

## Source-proven findings
- Resource timer/service existed and docs describe one-minute memory telemetry, but resource-snapshot.py only emitted meminfo and systemctl fields; no disk or inode pressure and failure of either source aborted the entire telemetry output. The bootstrap and operational-controls installer install only terminal and backup units, not the resource unit/timer. Timer presence on a given VPS is unverified.
- Backup script declares 14-day `RETENTION_DAYS` but does not use it; intentional comment forbids auto-pruning absent off-host checksum plus restore verification. README's claim that dumps are kept for 14 days was inaccurate. Backup creation runs listing check and records SHA-256; local health metadata is completion/file-marker-only, not a real independent restore or off-host proof.
- backup-headroom.py checks only destination `shutil.disk_usage` against 1.25× largest of three most recent dumps plus 2GiB. On a separate backup volume that check cannot establish root or actual PostgreSQL data volume recovery capacity. The one-shot documented deploy had no disk/inode observation preflight. Historical Dec29 ENOSPC and reported245MB remaining are context, not today's measurements or proof these omissions caused that incident.
- Existing journal/nginx retention configs exist; installer does not establish they are installed/active. No recommendation to remove logs or database files from capacity evidence alone.

## Repair
Add versioned `OS_PATH_CAPACITY_V1` advisory receipt to resource snapshot, plus explicit `--capacity-only` CLI. Root, app, default PostgreSQL parent, default backup path observed separately; `--postgres-path`, `--backup-path`, `--app-path` operator overrides labeled, not discovered/verifiable actual configured mounts. Read local stat/statvfs only, no directory walks. Group same device into single identity without summing duplicated filesystem sizes; retain per-path measurements since path/quota may differ. Available bytes exclude reserved blocks; used percentage uses used/(used + available). Advisory 80/90% block/inode pressure and preexisting 2GiB recovery reserve; unknown/partial distinguished from verified zero and pressure. Inaccessible/malformed paths remain unknown. Normal snapshot preserves existing memory/service keys when available, source read statuses separate, capacity survives failures. Capacity-only invokes no systemctl or provider, database, network. No automatic hold or safety authority. README clarifies no auto retention and operator-confirmed path inputs and preflight limitations, no timer install change.

## Evidence
10/10 added tests failed baseline (missing capability and 2 direct actual original behaviors), passed candidate. Actual subprocess CLI test uses synthetic directory/sentinel, fake systemctl on PATH proves neither test can contact service manager; legacy calls the stub even when `--capacity-only` requested, corrected not called. Existing memory fields verified; mocked memory/service outage still returns root capacity. Synthetic separate root245MiB available triggers critical while separate backup remains observed (not actual VPS free space); exact 79/80/89/90% thresholds; inode exhaustion; unknown unsupported inode data, malformed negative blocks missing path; same-device dedupe; no sentinel changes. Baseline log J123-ops-capacity-baseline.log; candidate J123-ops-capacity-candidate.log. 10 focused passed in 0.43s; no performance or scan speed claim. Exact J122 apply --check passed. Patch SHA256 39b8e5a54fd026a640e6ec2bed7e11ad59b111bf45b61cb1c8033580d679a31e.

## Operator verification still needed (not executed)
Use authorized read-only access to establish actual current mount paths, capacity/inodes, running release, service/log timer status; the optional command can be run from the reviewed checkout for that purpose when authorized. Separately verify actual local backups and an off-host checksum+restore, ensure sufficient backup volume, review headroom for a staged build and database growth. This receipt cannot prove that a subsequent build fits, or that current PostgreSQL, backups, logs or broker paths are healthy. No destructive action is proposed by the diagnostic.

## Independent integration
6 changed files; patch SHA256 c9fa41d05841f25cf2db21e4d8e5f2bfdb8a1b89d891594dc815608022f62d92, Git blob b20e5d8361f54b7b3bd8a8f5a729b1b6da9eff5b; cumulative561 paths SHA256 efdd3434a20505a2bcbb34d85a4964359fd085778f9990711e3a15b313f259e2; filtered1002 SHA256 535a9e750e5d1f60d3bed0640460d1b2f496c2f4d46f0d89e843f4ffcd92b41a. Backend full regression pending. All352 frontend source files verified byte-identical to J122, which passed1200 frontend/71 suites/optimized build; no duplicate frontend run for identical source. No live scan timing or actual disk capacity claim.

Full independent backend integration passed: 5,773 backend,16 skipped,154 deselected,128 subtests. Exact1002 filtered unchanged. All352 frontend source files byte-identical to J122 verified 1,200 frontend tests + optimized build; no duplicate run. No real VPS disk or live trading result verified.
