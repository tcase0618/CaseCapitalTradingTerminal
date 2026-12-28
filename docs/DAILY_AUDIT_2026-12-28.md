# Trading Terminal daily audit — 2026-12-28 (run 80)

- **Audit time:** 2026-12-28 01:50–02:30 EST (UTC−5), Monday. Pre-market; the regular session opens 09:30 EST (normal trading day, no holiday or early close).
- **Repository:** `main` @ `e1912bf` (unchanged since 12-24; CI run 160 success). `Claude-Gpt-audit` @ `f238354` (unchanged; CI run 161 success). `codex/desktop-checkpoint` (VPS branch) @ `2f1d798` (unchanged; main is 1 ahead). `T-Dot` review branch advanced `54b6dbc` → `5f42d8c` (12-28 01:08 EST): 40 new files, all under `docs/patches/` (review patches and evidence for native-stop acknowledgement and recovery, and stale-entry cancellation). It is not on main or the VPS branch and was not reviewed for promotion.
- **Deployed commit:** SHA UNVERIFIED.
- **Scope:** REPOSITORY + LIMITED LIVE. `GET /api/status` 06:51:42Z → 200, 2.55 s, 602 B; 06:52:31Z → 200, 2.61 s. `GET /api/position_monitor/latest` → 403. HTTPS probe curl exit 35. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.
- **Live:** `db_available=true`, `db_reason=null`, `protection_status=NOT_ASSESSED`, `last_scan_at=2026-12-28T05:03:05Z` (Mon 00:03 EST midnight scan; 29 results, 29 passed pre-filter, 0 Claude calls). Thirteenth consecutive morning with the DB reachable. Status latency is back to 2.6 s (yesterday's 7.23 s single sample did not recur, so it is not raised as a finding).
- **Verdict:** CRITICAL (code); infrastructure up.
  - Infrastructure: DEGRADED (HTTP only; CRIT-003 root cause and alerting unverified).
  - Data: PARTIAL.
  - Entries: NOT VERIFIED (pre-market; MED-022 and HIGH-004 unchanged).
  - Exits: CRITICAL (CRIT-001/002, HIGH-014/015/016/017 and MED-023 open on main and the VPS branch).
  - Learning and reporting: NOT VERIFIED.

## Position coverage / funnel

NOT VERIFIED: no broker, ledger or persisted-cycle access. `protection_status=NOT_ASSESSED`.

## Findings

- **New:** none. **Status changed:** none.
- **Re-checked at e1912bf, unchanged:** HIGH-017 (`public_execution.py:2203` `limitPrice` fallback), MED-023 (`public_execution.py:2412` `limitPrice` fallback), MED-022 (`spread_watch.py:23` default `"true"`).
- **Evidence updated (live):** CRIT-003 (DB up for a thirteenth morning), HIGH-011 (HTTPS exit 35).
- **Totals:** 61 (Critical 3, High 17, Medium 23, Low 18); CONFIRMED 48, SUSPECTED 3, UNVERIFIED 0, RESOLVED 10.

## Tests

Fresh Python 3.13 venv from `backend/requirements.txt`; `env -i`, `ENABLE_TRADE_EXECUTION=false`; pytest.ini deselects live/external/postgres tests. `pytest backend/tests tests -q` on main e1912bf: exit 0, 1,710 passed, 14 skipped, 153 deselected, 25 warnings, 126 subtests passed. These are mocked tests only, with no live broker lifecycle.

## Operator actions before Mon 12-28 09:30 EST

1. Confirm broker-side protection and time-in-force for every position (weekend coverage unknown).
2. Confirm the deployed SHA and whether `PUBLIC_SPREAD_WATCH_LIVE` is set.
3. Review f238354 for promotion together with a phase-fill fix (MED-023). T-Dot 5f42d8c patches touch the same exit-receipt area and should be reviewed alongside it.
