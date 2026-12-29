# Case Capital Trading Terminal — Daily Audit 2026-12-29 (run 81)

- **Audit time:** 2026-12-29 01:50–02:40 EST (America/New_York, UTC−5), Tuesday. **Session:** pre-market. Normal NYSE trading day (no holiday, no early close). Previous audit 12-28 (run 80).
- **Repository:** `main` @ `e1912bf` (unchanged since 12-24; CI run 160 success). `Claude-Gpt-audit` advanced `f238354` → **`adb6712`** (12-28, "quarantine unverified phase fill receipts"; CI run 162 success). The `T-Dot` review branch advanced `5f42d8c` → `6555e70`. Its 65 changed files are all under `docs/`, so there is no code change. `codex/desktop-checkpoint` (VPS branch) is unchanged @ `2f1d798`. Audit branch `claude/stoic-knuth-gw1f9d`.
- **Deployed commit:** SHA UNVERIFIED.
- **Scope:** REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status`: 06:51:53Z → 200, 5.37 s, 602 B; 06:53:03Z → 200, 4.50 s, 602 B. `GET /api/position_monitor/latest` → 403. The HTTPS probe failed with curl exit 35. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.
- **Live observations:** `db_available=true`, `db_reason=null`, `protection_status=NOT_ASSESSED`, `last_scan_at=2026-12-29T05:04:05Z` (Tue 00:04 EST midnight scan; 28 results, 28 passed the pre-filter, 0 Claude calls). The DB has been reachable for 14 consecutive mornings. Status latency was 4.5–5.4 s, against 2.6 s on 12-28. This is two samples only and is not raised as a finding.

## Verdict: CRITICAL (code); infrastructure up

- Infrastructure: DEGRADED (HTTP only; the root cause and alerting for CRIT-003 are unverified).
- Data: PARTIAL. Entries: NOT VERIFIED.
- Exits: CRITICAL (`NOT_ASSESSED`; CRIT-001/002 and HIGH-014/015/016/017 open on the deployed lineage).
- Learning and reporting: NOT VERIFIED.

## Position coverage / funnel

NOT VERIFIED. There is no broker or operator access, and `/api/position_monitor/latest` returns 403.

## Findings

- **New:** none. **Status changed:** none.
- **CCTT-MED-023 evidence updated:** `adb6712` removes the `limitPrice` fallback in `_reconcile_public_phase_exits` (`public_execution.py:2253`). It also requires a reported average price and a positive cumulative quantity no larger than the lot, and it quarantines a receipt that fails with a persisted reason plus `_record_exit_attempt_blocked` (defined at `:2460`). Reviewed in code. The full suite passes at `adb6712` (below). The fix is not on `main` (`public_execution.py:2412` still falls back to `limitPrice`) or on the VPS branch. The status stays **Open**, as for HIGH-017. Runtime occurrence is UNVERIFIED.
- **Live evidence updated:** CRIT-003 (DB up for a fourteenth morning), HIGH-011 (HTTPS exit 35).
- **Totals:** 61 items (Critical 3, High 17, Medium 23, Low 18). CONFIRMED 48, SUSPECTED 3, UNVERIFIED 0, RESOLVED 10.

## Tests (fresh Python 3.13 venv, `env -i`, `ENABLE_TRADE_EXECUTION=false`, mocked; pytest.ini deselects live/external/postgres)

- main `e1912bf`: `python -m pytest -q -p no:cacheprovider` → exit 0, **1,710 passed**, 14 skipped, 153 deselected, 0 failed, 25 warnings, 126 subtests.
- `Claude-Gpt-audit` `adb6712` (worktree): same command → exit 0, **1,210 passed**, 14 skipped, 153 deselected, 0 failed. This is a different lineage, so the counts are not comparable with main.
- Not exercised: a live broker lifecycle, PostgreSQL concurrency, and the deployed configuration.

## Top actions (before 09:30 EST)

1. Operator: confirm broker-side protection and its time-in-force for every held position, and confirm the deployed SHA and the `PUBLIC_SPREAD_WATCH_LIVE` setting.
2. Review `f238354` + `adb6712` (HIGH-017 and MED-023 receipt quarantine) for promotion to main and then the VPS, together with the exit-retry fixes (CRIT-002 and HIGH-014).
3. Bid-floored protective pricing (HIGH-015/016), then TLS (HIGH-011).
