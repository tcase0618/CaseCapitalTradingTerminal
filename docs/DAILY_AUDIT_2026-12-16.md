# Case Capital Trading Terminal — Daily Audit 2026-12-16 (run 68)

- Audit time: 2026-12-16 01:50–02:40 EST (America/New_York, UTC−5), Wednesday.
- Market session: CLOSED pre-market (regular NYSE session today 09:30–16:00 EST; Public overnight window open). Next early close Thu 12-24 (8 days), holiday Fri 12-25.
- Repository: `main` @ `d7c643f`, unchanged since 12-11. VPS branch `codex/desktop-checkpoint` @ `218de55`, unchanged since 12-12 23:58 EST (CI run 153 success; no newer runs). `main..VPS` = 531, `VPS..main` = 28.
- Deployed commit: SHA UNVERIFIED (no SSH; API does not expose it).
- Scope: REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` ×3; `/api/health`, `/api/positions`, `/api/integrations/status`, `/api/scheduler/overview`, `/api/position_monitor/latest` all 403; HTTPS exit 35; GitHub Actions API. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.

## Verdict

**CRITICAL (code); infrastructure recovered again (CRIT-003 → Partially addressed).**

| Area | Readiness |
|---|---|
| Infrastructure | DEGRADED. `db_available=true` in all three samples; outage window (after 12-14 06:53Z, through at least 12-15 06:56Z, ended by 12-16 05:01Z) and root cause UNVERIFIED; HTTP only. |
| Data | PARTIAL. Midnight scan persisted at 2026-12-16T05:01:06Z (00:01 EST; schedule `midnight_scan` 00:00 ET, `scheduler.py:63-75` VPS): 25 results, 25 tickers, 25 passed pre-filter. Content not inspected (403). |
| Entries | NOT VERIFIED (operator session required). |
| Exits | **CRITICAL.** `protection_status=NOT_ASSESSED` (public surface never assesses it, `server.py:334`); CRIT-002 and HIGH-015 unchanged on main and VPS. |
| Learning / reporting | NOT VERIFIED. |

## Live observations

| Sample (UTC) | HTTP | db_available | protection_status | last_scan_at |
|---|---|---|---|---|
| 06:51:45Z | 200 | true | NOT_ASSESSED | 2026-12-16T05:01:06Z |
| 06:52:30Z | 200 | true | NOT_ASSESSED | same |
| 06:53:18Z | 200 | true | NOT_ASSESSED | same |

Only `now` differs between samples. Observation (UNVERIFIED, not a new finding): on 12-14 the newest persisted scan was still 12-11 21:58Z after the Monday 00:00 ET `midnight_scan` was due; whether that run was skipped, failed, or not reflected in `last_scan_at` cannot be determined without `/api/scheduler/overview` (see LOW-009).

## Code re-verification (VPS 218de55)

- CRIT-002: `backend/services/execution_safety.py:68` `ttl_seconds: int = 24 * 60 * 60` unchanged.
- MED-013: `backend/services/public_execution.py:1089-1094` `_public_session_now` is clock-only; 12-24 early close is 8 days away.
- CRIT-003 mapping: `backend/services/db.py:19` (`database_connection_failed`).

## Position coverage table / funnel

NOT VERIFIED (operator session required; 403).

## Tests (offline, mocked, fresh Python 3.12 venv, `env -i`)

- main d7c643f: `pytest backend/tests tests -q -p no:cacheprovider` → **975 passed, 13 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings).
- VPS 218de55 (detached worktree): same → **1,511 passed, 14 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings).
- No test submits orders or uses live credentials. Not run: frontend build, Docker, live broker read, PostgreSQL integration.

## Findings

- New: none. **Status change: CCTT-CRIT-003 Open → Partially addressed (DB reachable again, live).**
- Evidence refreshed: CRIT-002, CRIT-003, HIGH-011 (HTTPS exit 35), HIGH-012 (531/28), MED-013 (8 days to 12-24), LOW-009 (observation above).
- Totals: 58 items (Critical 3, High 16, Medium 21, Low 18); CONFIRMED 45, SUSPECTED 4, UNVERIFIED 0, RESOLVED 9.

## Remediation order

1. CRIT-003: record the 12-15 outage cause and window; prove alert delivery; add an external DB-down alert independent of the DB.
2. CRIT-002 / HIGH-014: re-claimable `broker_rejected` exit intents after a short backoff, with alerting on refused claims.
3. HIGH-015 / HIGH-016: never price a protective sell above the freshest bid.
4. MED-013: calendar-aware `_public_session_now` before 12-24.

## Not verified

Deployed SHA, outage cause, broker positions/orders/protection, quote ages, scheduler history, DB size/backups/restore, TLS.
