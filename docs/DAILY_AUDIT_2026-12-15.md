# Case Capital Trading Terminal — Daily Audit 2026-12-15 (run 67)

- Audit time: 2026-12-15 01:50–02:30 EST (America/New_York, UTC−5), Tuesday.
- Market session: CLOSED pre-market (regular NYSE session today 09:30–16:00 EST; Public overnight window open). Next early close Thu 12-24 (9 days), holiday Fri 12-25.
- Repository: `main` @ `d7c643f`, unchanged since 12-11. VPS branch `codex/desktop-checkpoint` @ `218de55`, unchanged since 12-12 23:58 EST (CI run 153 success; no newer runs). `main..VPS` = 531, `VPS..main` = 28. `Claude-Gpt-audit` @ `24173c3` unchanged.
- Deployed commit: SHA UNVERIFIED (no SSH; API does not expose it).
- Scope: REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` ×3; `/api/health`, `/api/positions`, `/api/integrations/status`, `/api/scheduler/overview`, `/api/position_monitor/latest` all 403; HTTPS exit 35; GitHub Actions API. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.

## Verdict

**CRITICAL.** The database outage has recurred (CRIT-003 regressed) and exit-retry defects remain.

| Area | Readiness |
|---|---|
| Infrastructure | **CRITICAL.** `db_available=false` (`database_connection_failed`, failed read `bot_state`) in all three samples; HTTP only. |
| Data | NOT VERIFIED (no scan record visible: `last_scan_at=null` because the DB read fails). |
| Entries | NOT VERIFIED. With the DB unreachable, any entry or exit path that needs the ledger is expected to fail. |
| Exits | **CRITICAL.** `protection_status=UNVERIFIED`; CRIT-002 and HIGH-015 unchanged on main and VPS. |
| Learning / reporting | NOT VERIFIED. |

## Live observations

| Sample (UTC) | HTTP / latency | db_available | db_reason | protection_status | last_scan_at |
|---|---|---|---|---|---|
| 06:55:01Z | 200 / 0.05 s | **false** | database_connection_failed (`bot_state`) | UNVERIFIED | null |
| 06:55:41Z | 200 / 0.04 s | **false** | same | UNVERIFIED | null |
| 06:56:21Z | 200 / 0.04 s | **false** | same | UNVERIFIED | null |

80 s span. Prior run (12-14 06:51–06:53Z) had `db_available=true` and `last_scan_at=2026-12-11T21:58:46Z`. The outage began at an unknown time after 12-14 06:53:42Z. This is the third observed outage (11-03 → 11-07; 12-10 → before 12-12 06:52Z; now 12-15). Mapping: `backend/services/db.py:19` returns `database_connection_failed` (VPS 218de55). Root cause (disk exhaustion SUSPECTED via HIGH-013/MED-020) UNVERIFIED. An operator alert was pushed at ~06:57Z by this routine.

## Code re-verification

- CRIT-002 (VPS 218de55): `backend/services/execution_safety.py:68` `ttl_seconds: int = 24 * 60 * 60` unchanged.
- MED-013 (VPS 218de55): `backend/services/public_execution.py:1089-1094` `_public_session_now` is clock-only (no holiday/early-close calendar); 12-24 early close is 9 days away.

## Position coverage table / funnel

NOT VERIFIED (operator session required; 403). No scan record readable while the DB is down.

## Tests (offline, mocked, fresh Python 3.12 venv, `env -i`)

- main d7c643f: `pytest backend/tests tests -q -p no:cacheprovider` → **975 passed, 13 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings).
- VPS 218de55 (detached worktree): same → **1,511 passed, 14 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings).
- No test submits orders or uses live credentials. Not run: frontend build, Docker, live broker read, PostgreSQL integration.

## Findings

- New: none. **Status change: CCTT-CRIT-003 Partially addressed → Open (REGRESSED again, live).**
- Evidence refreshed: CRIT-002, MED-013 (9 days to 12-24), HIGH-012 (531/28).
- Totals: 58 items (Critical 3, High 16, Medium 21, Low 18); CONFIRMED 45, SUSPECTED 4, UNVERIFIED 0, RESOLVED 9.

## Remediation order

1. CRIT-003 (operations, now): restore DB connectivity on the VPS, record the root cause (disk, service, credentials), and confirm every held position has broker-side protection before 09:30 EST.
2. CRIT-002 / HIGH-014: re-claimable `broker_rejected` exit intents after a short backoff, with alerting on refused claims.
3. HIGH-015 / HIGH-016: never price a protective sell above the freshest bid.
4. MED-013: calendar-aware `_public_session_now` before 12-24.

## Not verified

Deployed SHA, outage start time and cause, broker positions/orders/protection, quote ages, scheduler history, DB size/backups/restore, Telegram delivery of the outage alert, TLS.
