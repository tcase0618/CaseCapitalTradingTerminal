# Case Capital Trading Terminal — Daily Audit 2026-12-17 (run 69)

- Audit window: 2026-12-17 01:50–02:30 EST (UTC−5), Thursday. Previous audit 2026-12-16 (run 68).
- Market session: CLOSED pre-market. Regular NYSE session 09:30–16:00 EST today. Next early close Thu 12-24 (7 days), holiday Fri 12-25.
- `main` @ `d7c643f` (unchanged since 12-11). VPS branch `codex/desktop-checkpoint` moved `218de55` → **`ee89f34`** (4 commits on 12-16, CI runs 154–157 success). main..VPS = 535, VPS..main = 28. Deployed SHA UNVERIFIED.
- Scope: REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` x3 and an HTTPS probe. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint touched.

## Verdict

CRITICAL (code); infrastructure up.
- Infrastructure: DEGRADED (DB reachable; CRIT-003 root cause/alerting unverified; HTTP only).
- Data: PARTIAL (midnight scan 2026-12-17T05:01:30Z persisted: 25 results/25 tickers/25 pre-filter).
- Entries: NOT VERIFIED; new spread-watch live entry path on VPS (CCTT-MED-022).
- Exits: CRITICAL (`protection_status=NOT_ASSESSED`; CRIT-002 and HIGH-015 unchanged on main and VPS ee89f34).
- Learning/reporting: NOT VERIFIED.

## Live

`/api/status` 200 at 06:51:40Z, 06:52:46Z, 06:53:49Z (129 s): `db_available=true`, `protection_status=NOT_ASSESSED`, `last_scan_at=2026-12-17T05:01:30Z`, `telegram_configured=true`. HTTPS curl exit 35.

Position coverage table: NOT VERIFIED (no broker/operator access). Funnel counts: NOT VERIFIED.

## VPS ee89f34 change review (c58984a, 4b02208, 2e748d8, ee89f34)

- New `backend/services/spread_watch.py` + 1-minute scheduler job (`scheduler.py:1018-1041`): wide-spread-rejected PM approvals are re-checked for 15 min and can be submitted live. `PUBLIC_SPREAD_WATCH_LIVE` defaults to `"true"` (`spread_watch.py:23`). Safeguards present: full-cycle advisory lock, latest-cycle/PM-row match, intent claim before broker call, deadline + ceiling, re-run through `execute_pm_equity`. -> NEW CCTT-MED-022 (default-on live entry path).
- Whole-share fallback on Public error code 125 at preflight (`public_execution.py:1444-1476`) with preflight spend cap (`public_api.py` `preflight_spend_cap`). Requires fresh, unchanged limit and `_public_session_now()=="CORE"` (clock-only, see MED-013).
- Working Public BUY orders now block a repeat entry (`public_execution.py:1525-1531, 1588-1590`) -> CCTT-LOW-002 Partially addressed (VPS only; no dedicated test found).
- Learning combo refresh removed from coordinated scan (`scanner.py:533`); observation only.

## Findings

- New: CCTT-MED-022. Status changes: CCTT-LOW-002 Open -> Partially addressed (VPS only).
- Evidence updated: CRIT-002 (`execution_safety.py:68` 24 h TTL on ee89f34), HIGH-005 (`safety.py:118,146` still Alpaca account on VPS), HIGH-011 (HTTPS exit 35), HIGH-012 (535/28), HIGH-015 (`public_execution.py:632-656` last-trade fallback on ee89f34), MED-013 (`public_execution.py:1090-1095` clock-only; 7 days to 12-24; now also gates the whole-share fallback).
- Totals: 59 items (Critical 3, High 16, Medium 22, Low 18); CONFIRMED 46, SUSPECTED 4, UNVERIFIED 0, RESOLVED 9.

## Tests (fresh Python 3.12 venv, `env -i`, `ENABLE_TRADE_EXECUTION=false`, default pytest.ini deselects live_destructive/external/postgres)

- main d7c643f: 975 passed, 13 skipped, 153 deselected, 0 failed, 126 subtests, 25 warnings.
- VPS ee89f34: 1,536 passed, 14 skipped, 153 deselected, 0 failed, 126 subtests, 25 warnings (+25 vs 218de55).
- Not exercised: real broker lifecycle, isolated PostgreSQL integration, Docker.

## Operator actions before 09:30 EST

1. Confirm broker-side protection for every held position (public status cannot assess it).
2. Confirm deployed SHA and whether `PUBLIC_SPREAD_WATCH_LIVE` is set in production.
3. Land a calendar-aware `_public_session_now` before the 12-24 early close (MED-013).
