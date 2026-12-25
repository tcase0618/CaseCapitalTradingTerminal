# Case Capital Trading Terminal — Daily Audit 2026-12-25

## Ground truth
- **Audit time:** 2026-12-25 01:50–02:35 EST (America/New_York, UTC−5), Friday. Run 77; previous 2026-12-24 (run 76).
- **Market session:** **NYSE holiday (Christmas Day) — closed all day.** Next regular session Mon 2026-12-28 09:30 EST. Public overnight trading status on the holiday: not verified.
- **Repository:** `main` advanced `2f1d798` → **`e1912bf`** (1 commit, 2026-12-24 07:31 EST: "Reconcile daily Public P&L against retained snapshot and posting windows (T-Dot panel v4)"; 11 files, +745/−2). CI run 160 on e1912bf: success.
- **VPS branch:** `codex/desktop-checkpoint` still **`2f1d798`** → `main` is now 1 commit ahead of the VPS branch (`VPS..main`=1, `main..VPS`=0). Other refs: `T-Dot` → 75ac1ad (review branch), `Claude-Gpt-audit` 24173c3.
- **Deployed commit:** SHA UNVERIFIED (not exposed).
- **Scope:** REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` (06:51:44Z, 200, 2.74 s, 602 B), `GET /api/position_monitor/latest` (403 "Operator session required"), HTTPS probe (curl exit 35, connection reset). No SSH, broker, DB or operator session. No order, preflight or mutation endpoint touched.

## Verdict: CRITICAL (code); infrastructure up (tenth consecutive healthy morning)
- Infrastructure: DEGRADED — `db_available=true`, `db_reason=null`; CRIT-003 root cause/alerting unverified; HTTP only (HIGH-011).
- Data: PARTIAL — last scan 2026-12-24T23:31:03Z (18:31 EST; 21 results, 21 passed pre-filter, 0 Claude calls). No 00:01 EST scan on 12-25: consistent with the runtime session-day guard in `_daily_scan_job` (`scheduler.py:552-561`) for the holiday; no persisted skip record is visible (LOW-009).
- Entries: NOT VERIFIED (market closed). `PUBLIC_SPREAD_WATCH_LIVE` still defaults `"true"` (`backend/services/spread_watch.py:23`, MED-022); `public_execution.py` still has 0 `execution_gate` references (HIGH-004).
- Exits: CRITICAL — `protection_status=NOT_ASSESSED`; CRIT-001/002, HIGH-014/015/016/017 unchanged (e1912bf does not touch exit, stop, ratchet or reconciliation code).
- Learning/reporting: NOT VERIFIED; HIGH-017 can still write invented exit prices into the ledger.

## Position coverage
Broker positions, orders, buying power, quotes and monitoring: **NOT VERIFIED** (no operator/broker access). The market is closed today, so no exits can fire on Public's regular session; GTC/overnight coverage is unknown.

## Funnel
Last persisted scan: 21 tickers sighted, 21 passed pre-filter. PM docket, approvals, desk-ready orders, attempts, acceptances, fills: NOT VERIFIED (403 without operator session).

## New commit review (e1912bf)
- Adds read-only `GET /api/public/accounting/daily-pnl` (`backend/server.py:530-533`). Not in `AUTH_EXEMPT_PATHS` (`server.py:51-57`), so the `cloud_operator_write_gate` middleware (`server.py:181-192`) requires an operator session in cloud mode. OK.
- `_read_portfolio_state` now records hashed `account_key`, request-start/receipt times, `equity_source`, and a nullable `broker_market_value`; scheduler snapshot copies them (`scheduler.py:381,450-453`). Producer field names (`symbol`, `qty`, `price_timestamp`, `broker_market_value`) match the `daily_pnl._open_gross` consumer. Fails closed to unknown/provisional on missing provenance. Existing numeric fields and execution behaviour unchanged.
- Not deployed (VPS branch 2f1d798). **No new defect verified.** Does not resolve any prior finding.

## Findings
- **New:** none. **Status changed:** none.
- **Evidence updated:** CRIT-003 (live, DB up tenth morning), HIGH-011 (HTTPS exit 35), HIGH-012 (main 1 commit ahead of VPS branch again; deployed SHA unexposed).
- **Citations re-checked at e1912bf:** MED-022 (`spread_watch.py:23`), HIGH-004 (0 gate refs).
- Totals 60: Critical 3, High 17, Medium 22, Low 18; CONFIRMED 47, SUSPECTED 3, UNVERIFIED 0, RESOLVED 10.

## Tests
Fresh Python 3.13 venv, `pip install -r backend/requirements.txt`, `env -i ... ENABLE_TRADE_EXECUTION=false python -m pytest backend/tests tests -q -rs` on isolated worktree of e1912bf: exit 0, **1,710 passed**, 14 skipped, 153 deselected (pytest.ini excludes live_destructive/external_integration/postgres_integration), 25 warnings, 126 subtests passed. (+49 vs 12-24, from the new daily-P&L/snapshot-outage tests.) Not exercised: real broker lifecycle, Postgres integration, sealed-archive (skipped), live quotes.

## Remediation order (unchanged)
1. CRIT-001/002, HIGH-014: exit-retry lockouts. 2. HIGH-015/016: bid-floored protective pricing. 3. HIGH-017: receipt-truthful reconciliation. 4. HIGH-004/MED-022: kill-switch coverage and opt-in spread-watch. 5. CRIT-003/HIGH-011/HIGH-012: DB alerting, TLS, deployed-SHA exposure.

## Operator actions before Mon 12-28 09:30 EST
Confirm broker-side protection and time-in-force for every position across the holiday weekend; confirm deployed SHA and `PUBLIC_SPREAD_WATCH_LIVE`; query OPEN `tf_trades` with `emergency_exit_status=OUTCOME_UNKNOWN`; check CLOSED rows from `public_direct_protective_order_fill` whose exit price equals the stop limit.
