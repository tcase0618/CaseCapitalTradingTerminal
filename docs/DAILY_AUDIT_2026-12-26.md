# Case Capital Trading Terminal — Daily Independent Audit 2026-12-26 (run 78)

- **Audit time:** 2026-12-26 01:50–02:30 EST (America/New_York, UTC−5), Saturday. Previous audit: 2026-12-25 (run 77).
- **Market session:** weekend, closed. Next regular NYSE session Mon 12-28 09:30 EST. Stock-scan cron is `mon-fri` (`backend/services/scheduler.py:556-561`), so no scan was due Sat; Fri 12-25 was an NYSE holiday (session-day guard).
- **Repository:** `main` @ `e1912bf` (unchanged since 12-24). VPS branch `codex/desktop-checkpoint` @ `2f1d798` (main 1 ahead, 0 behind). `Claude-Gpt-audit` advanced 24173c3 → **`f238354`** (Codex HIGH-017 fix, 12-25 13:18 EST; CI run 161 success). Not on main or the VPS branch.
- **Deployed commit:** UNVERIFIED (not exposed by the API; no SSH).
- **Scope:** REPOSITORY + LIMITED LIVE. `GET /api/status` 06:51:50Z → 200, 2.61 s, 602 B. `GET /api/position_monitor/latest` → 403. HTTPS probe curl exit 35. No SSH, broker, DB or operator session; no order, preflight or mutation endpoint touched.
- **Live:** `db_available=true`, `db_reason=null`, `protection_status=NOT_ASSESSED`, `last_scan_at=2026-12-24T23:31:03Z` (21 results; no scan due since — holiday then weekend). Eleventh consecutive morning with DB reachable.

## Verdict
**CRITICAL (code); infrastructure up.** Infrastructure DEGRADED (HTTP only, CRIT-003 root cause unverified). Data PARTIAL. Entries NOT VERIFIED (closed). Exits CRITICAL (CRIT-001/002, HIGH-014..017 open on main/VPS). Learning/reporting NOT VERIFIED.

## New finding
### CCTT-MED-023 — Phase-target exit fills take the fill price from `limitPrice` and do not bound fills to the lot (main)
- Status: CONFIRMED from source at e1912bf; not reproduced at runtime; whether Public returns FILLED without `averagePrice` is UNVERIFIED.
- Evidence: `backend/services/public_execution.py:2412` `fill_price = _num(averagePrice or average_price or limitPrice or limit_price)`; `:2409-2411` `delta_qty = max(0, cumulative − prior)` with no cap at the lot's held quantity; `:2413-2426` inserts `public_phase_exits` with that price; `:2450-2455` writes `phases_hit[*].exit_price`, which `:2446` reuses as the phase-2 stop floor. The same fallback exists on `Claude-Gpt-audit` f238354 at `:2253`; the Codex HIGH-017 fix covered only the direct protective path.
- Consequence: per-slice realized % and learning labels use the limit, not the executed price; an over-reported cumulative fill is booked without a lot check.
- Repair: same rule as HIGH-017 — price unknown until average/posted history; quarantine fills above the lot; alert.
- Acceptance/test: mocked receipt FILLED without average → `fill_price` null, no `public_phase_exits` priced row; cumulative > lot → row OPEN + alert.

## Prior-finding changes
- **CCTT-HIGH-017:** Partially addressed. f238354 on `Claude-Gpt-audit` removes the `limitPrice` fallback in the direct protective path, quarantines overfilled/unpriced receipts (alerted via `_record_exit_attempt_blocked`, cooldown-deduped in `telegram_events.emit_event`), skips stale snapshot sync for those rows and caps `qty_remaining` at the receipt remainder. Re-run here: `-k direct_receipt` 3 passed; full suite on f238354 1,208 passed, 14 skipped, 153 deselected. Still open on main (`:2203`) and on the VPS branch. Residual to validate: a quarantined FILLED-without-average row keeps `protective_filled_qty` unchanged; confirm `process_protective_exits` cannot submit a second sell for shares already sold.
- All other findings unchanged (no code change on main or VPS branch). Citations re-checked: MED-022 `spread_watch.py:23` default `"true"`; HIGH-004 0 `execution_gate` references in `public_execution.py`; HIGH-012 main 1 ahead of VPS.

## Tests
- main e1912bf (fresh Python 3.13 venv, `env -i`, `ENABLE_TRADE_EXECUTION=false`, `pytest -q`; pytest.ini deselects live/external/postgres): **1,710 passed, 14 skipped, 153 deselected, 0 failed**, 25 warnings, 126 subtests.
- Claude-Gpt-audit f238354 same env: 1,208 passed, 14 skipped, 153 deselected; `test_public_exit_lifecycle_review.py -k direct_receipt` 3 passed.
- CI: run 161 (Claude-Gpt-audit f238354) success; run 160 (main e1912bf) success.

## Totals
61 items (Critical 3, High 17, Medium 23, Low 18). CONFIRMED 48, SUSPECTED 3, UNVERIFIED 0, RESOLVED 10.

## Not verified
Broker positions/orders, protective-order existence and TIF across the weekend, deployed SHA, DB/backup state, logs, scheduler run history, Telegram/frontend cycle parity.
