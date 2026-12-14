# Case Capital Trading Terminal — Daily Audit 2026-12-14 (run 66)

- Audit time: 2026-12-14 01:50–02:20 EST (America/New_York, UTC−5), Monday.
- Market session: CLOSED pre-market (regular NYSE session today 09:30–16:00 EST; Public's overnight window is open per `public_monitor_window_open`). Next early close Thu 12-24 (10 days), holiday Fri 12-25.
- Repository: `main` @ `d7c643f`, unchanged since 12-11. VPS branch `codex/desktop-checkpoint` @ `218de55`, unchanged since 12-12 23:58 EST (CI run 153 success). `main..VPS` = 531, `VPS..main` = 28 (`git rev-list --count` on fetched refs; run 65 reported 529).
- Deployed commit: SHA UNVERIFIED (no SSH; API does not expose it).
- Scope: REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` ×3; `/api/health`, `/api/positions`, `/api/integrations/status`, `/api/scheduler/overview`, `/api/position_monitor/latest` all 403 (06:53:37Z); HTTPS exit 35; GitHub Actions API. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.

## Verdict

**CRITICAL (code); infrastructure partially recovered.**

| Area | Readiness |
|---|---|
| Infrastructure | DEGRADED. DB reachable for the third consecutive morning; CRIT-003 root cause/alerting unverified; HTTP only. |
| Data | NOT VERIFIED. |
| Entries | NOT VERIFIED. Whether `rebound_live_pilot` / `FIXED_6_CASH_ONLY` ran in the Sun 12-13 20:00 EST overnight window is UNVERIFIED. |
| Exits | CRITICAL. CRIT-002 unchanged on main d7c643f and VPS 218de55 (re-read). HIGH-015 unchanged. |
| Learning / reporting | NOT VERIFIED. |

## Live observations

| Sample (UTC) | HTTP / latency | db_available | protection_status | last_scan_at | results |
|---|---|---|---|---|---|
| 06:51:56Z | 200 / 3.93 s | true (`db_reason=null`) | NOT_ASSESSED | 2026-12-11T21:58:46Z | 26 |
| 06:52:00Z | 200 / 2.95 s | true | NOT_ASSESSED | same | 26 |
| 06:53:42Z | 200 | true | NOT_ASSESSED | same | 26 |

106 s span. No scan since Friday 16:58 EST — expected over the weekend; Monday's first scheduled scan is not yet due. `/api/status` latency 3–4 s (prior runs not recorded; observation only).

## Code re-verification (CRIT-002)

- main d7c643f: `execution_safety.py:68` `ttl_seconds: int = 24 * 60 * 60`; `public_execution.py:2405` stable `public_exit` id; `:2407` `if not claim.get("ok")`; `:2435` `broker_rejected` on submit exception.
- VPS 218de55: same TTL at `execution_safety.py:68` (run 65 cited `:66`; corrected); `public_execution.py:2286`, `:2288`, `:2316`.

## Position coverage table / funnel

NOT VERIFIED (operator session required; 403). Only funnel data: `last_scan_summary` 26 results, 26 pre-filter passed, 25 tickers (12-11 21:58Z).

## Tests (offline, mocked, fresh Python 3.12 venv, `env -i`)

- main d7c643f: `pytest backend/tests tests -q -p no:cacheprovider` → **975 passed, 13 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings, 15.0 s).
- VPS 218de55 (detached worktree): same → **1,511 passed, 14 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings, 18.0 s).
- No test submits orders or uses live credentials. Not run: frontend build, Docker, live broker read.

## Findings

- New: none. Status changes: none.
- Evidence refreshed: CRIT-002 (re-read on both heads; overnight exposure window has now been open since Sun 20:00 EST), CRIT-003 (DB available, 3rd morning), HIGH-012 (531/28), MED-013 (12-24 now 10 days away; `_public_session_now` still clock-only).
- Totals: 58 items (Critical 3, High 16, Medium 21, Low 18); CONFIRMED 45, SUSPECTED 4, UNVERIFIED 0, RESOLVED 9.

## Remediation order

1. CRIT-002 / HIGH-014: re-claimable `broker_rejected` exit intents after a short backoff with an attempt counter; alert on every refused claim — before today's 09:30 open if possible.
2. HIGH-015 / HIGH-016: never price a protective sell above the freshest bid.
3. HIGH-005: point the daily-loss breaker at Public equity; fail closed when equity is unavailable in session.
4. MED-013: calendar-aware `_public_session_now` before 12-24.

## Not verified

Deployed SHA, pilot activation, broker positions/orders/protection, quote ages, scheduler history, DB size/backups/restore, Telegram delivery, TLS.
