# Case Capital Trading Terminal — Daily Audit 2026-12-21 (run 73)

- Audit window: 2026-12-21 01:50–02:30 EST (America/New_York, UTC−5), Monday. Previous audit: 2026-12-20 (run 72).
- Market session at audit time: Public 24-hour (overnight) window; regular session opens 09:30 EST today. Thu 12-24 early close (13:00 EST); Fri 12-25 holiday.
- Repository: `main` @ `2f1d798` (**changed**: 50 commits since `d7c643f`, landed 2026-12-20 19:50–19:59 EST). Audit branch `claude/stoic-knuth-ip6s75`.
- VPS branch `codex/desktop-checkpoint` @ `2f1d798` — **identical to main** (`main..VPS` = 0, `VPS..main` = 0; was 535/28).
- CI: run 159 (main, 2f1d798) success; run 158 (VPS branch, 2f1d798) success.
- Deployed commit: SHA UNVERIFIED (not exposed by the API; no SSH).
- Scope: REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` x2 and an HTTPS probe. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.

## Verdict

CRITICAL (code); infrastructure up (sixth consecutive healthy morning).

| Area | Readiness |
|---|---|
| Infrastructure | DEGRADED (DB reachable; CRIT-003 root cause/alerting unverified; HTTP only) |
| Data | PARTIAL (midnight scan persisted 2026-12-21T05:01:25Z, 26 results) |
| Entries | NOT VERIFIED (spread-watch live path now defaults ON on main too, `spread_watch.py:23`, MED-022) |
| Exits | CRITICAL (`protection_status=NOT_ASSESSED`; CRIT-002 only partially fixed; HIGH-014 lockout now on main; HIGH-015/016 unchanged) |
| Learning / reporting | NOT VERIFIED |

## Live observations

`/api/status` 200 at 06:53:25Z (2.76 s) and again during the run: `bot.db_available=true`, `db_reason=null`, `db_failed_read=null`, `protection_status=NOT_ASSESSED`, top-level `last_scan_at=2026-12-21T05:01:25Z`, `last_scan_summary.results_count=26`, `pre_filter_passed=26`, `claude_calls_made=0`. HTTPS curl exit 35.

Positions, broker orders, quotes, scheduler history: NOT VERIFIED (no authenticated access).

## Status changes

- **MED-013 → RESOLVED (repository level; deployment UNVERIFIED).** `backend/services/public_sessions.py` (`session_now`, `early_close_entry_hold`) uses the exchange calendar; `public_execution.py:1097-1099` delegates to it. Exercised offline: 12-24 17:30Z → CORE; 12-24 19:00Z → EXTENDED with entry hold; 12-24 23:30Z → CLOSED; 12-25 → CLOSED. Tests `backend/tests/test_public_sessions.py` pass.
- **HIGH-012 → Partially addressed.** main == VPS branch at 2f1d798. Deployed SHA still not exposed; no parity check.
- **CRIT-002 → still Partially addressed (improved).** New `_claim_ratchet_exit` (`public_execution.py:2478-2499`) retries preflight-phase rejections after 60/120/240 s (4 attempts total), then blocks. A definite HTTP 400 at submit is marked `broker_rejected` and blocked until the 24 h TTL (`execution_safety.py:68`). Offline repro (mocked DB): 5 follow-up claims after `broker_rejected` → all refused; preflight path → 4 claims then refused.
- **HIGH-014 → now on main (CONFIRMED by repro).** A non-definite submit failure (timeout/5xx) marks the intent `exit_outcome_unknown` with no expiry (`execution_safety.py:145-146`), stores the expected UUID as `emergency_exit_order_id` (`public_execution.py:2647-2652`). `claim_execution_intent` then refuses every exit claim for the symbol (`execution_safety.py:74-80`); the monitor skips the row (`:2524`); the poll `continue`s on a lookup exception (`:2072-2076`) and nothing resolves a never-created order (no 404 handling). Repro: claim after `exit_outcome_unknown` → `public_placement_requires_reconciliation`. No test in the repo references `exit_outcome_unknown`, `exit_preflight_rejected` or `_claim_ratchet_exit`.
- **MED-003 → Partially addressed.** 19105f2 adds `_advance_forward_stop` (`public_execution.py:1180`, policy constant `:30`) which tightens a working broker STOP_LIMIT in CORE only, and only for trades with `entry_protection_policy == CORE_BROKER_STOP_LIMIT_V1`. Positions opened earlier are not covered. It uses `_cached_protective_exit_quote` as its reference (HIGH-016).

## Evidence updated (unchanged findings)

- CRIT-001: residuals persist — row skip while `emergency_exit_order_id` is set (`public_execution.py:2524`); poll `continue` on lookup error (`:2072-2076`); no cancel/replace of a resting emergency DAY limit.
- CRIT-003: DB up (sixth consecutive morning); root cause/alerting UNVERIFIED.
- HIGH-011: HTTPS curl exit 35.
- HIGH-013: `deploy/vps/backup-postgres.sh:10` defines `RETENTION_DAYS` but no prune step exists — now on main as well.
- HIGH-015: `_protective_exit_quote` (`public_execution.py:639-666`) still emits `PUBLIC_FRESH_LAST_TRADE_LIMIT`.
- HIGH-016: `_cached_protective_exit_quote` (`:694-706`) still `ceil()`s the observation with `bid=None`.
- MED-022: `spread_watch.py:23` default `"true"` — now on main.

Other items were carried forward without line-level re-verification against the 50-commit promotion; their line citations may have shifted.

## Tests (fresh Python 3.13 venv, `env -i`, `ENABLE_TRADE_EXECUTION=false`, mocked; pytest.ini deselects live_destructive/external/postgres)

- main 2f1d798: `python -m pytest backend/tests tests -q` — **1,661 passed**, 14 skipped, 153 deselected, 0 failed, 25 warnings, 126 subtests passed. Exit 0.
- Ad-hoc repro (not committed): 3 tests on `_claim_ratchet_exit` / `claim_execution_intent` with an in-memory fake collection — all 3 confirm the behaviour described above.
- Not exercised: real broker lifecycle, PostgreSQL integration, live quotes.

## Totals

59 items (Critical 3, High 16, Medium 22, Low 18). CONFIRMED 46, SUSPECTED 3, UNVERIFIED 0, RESOLVED 10.

## Operator actions before 09:30 EST today

1. Confirm broker-side protection for every held position, and query OPEN `tf_trades` with non-null `emergency_exit_order_id` or `emergency_exit_status=OUTCOME_UNKNOWN` (CRIT-001, HIGH-014).
2. Confirm the deployed SHA is 2f1d798 and whether `PUBLIC_SPREAD_WATCH_LIVE` is set (HIGH-012, MED-022).
3. Add a resolution path for `exit_outcome_unknown` (broker 404 / not-in-portfolio-orders after N minutes → retire the id and allow a new attempt) and backoff retry for `broker_rejected` exits (HIGH-014, CRIT-002).
