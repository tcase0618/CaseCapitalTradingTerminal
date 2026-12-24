# Case Capital Trading Terminal — Daily Audit 2026-12-24 (run 76)

- Audit window: 2026-12-24 01:50–02:30 EST (America/New_York, UTC−5), Thursday (Christmas Eve). Previous audit: 2026-12-23 (run 75).
- Market session at audit time: Public 24-hour (overnight) window. **Today is an NYSE early close: regular session 09:30–13:00 EST. Fri 12-25 NYSE holiday.**
- Repository: `main` @ `2f1d798` (unchanged since 2026-12-20). VPS branch `codex/desktop-checkpoint` @ `2f1d798` (identical, `git ls-remote`). `Claude-Gpt-audit` @ `24173c3`. `T-Dot` advanced `3c6ac77` → `6ea126c` (16 commits, latest 2026-12-24 01:05 EST; review artifacts and patches only; not main, not the VPS branch). Audit branch `claude/stoic-knuth-vrbrvo`.
- CI: run 159 (main) and 158 (VPS branch) success on 2f1d798; no newer runs.
- Deployed commit: SHA UNVERIFIED (not exposed; no SSH).
- Scope: REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` ×2 (06:52:05Z, 06:53:15Z; 70 s apart), `GET /api/position_monitor/latest` (403), HTTPS probe. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.

## Verdict

**CRITICAL (code); infrastructure up (ninth consecutive healthy morning).**

| Area | Readiness |
|---|---|
| Infrastructure | DEGRADED (DB reachable; CRIT-003 root cause/alerting unverified; HTTP only) |
| Data | PARTIAL (midnight scan persisted 2026-12-24T05:01:04Z, 26 results, 26 passed pre-filter, 0 Claude calls) |
| Entries | NOT VERIFIED (`spread_watch.py:23` still defaults `PUBLIC_SPREAD_WATCH_LIVE` to true, MED-022; `public_execution.py` has 0 references to `execution_gate`, HIGH-004) |
| Exits | CRITICAL (`protection_status=NOT_ASSESSED`; CRIT-001/002, HIGH-014/015/016 unchanged; new HIGH-017) |
| Learning / reporting | NOT VERIFIED (HIGH-017 can write invented exit prices and P&L into the ledger) |

## Live observations

`/api/status` 200 at 06:52:05Z (4.52 s) and 06:53:15Z (4.67 s): `db_available=true`, `db_reason=null`, `db_failed_read=null`, `protection_status=NOT_ASSESSED`, `last_scan_at=2026-12-24T05:01:04Z`, `results_count=26`. Both samples identical apart from `now` (no scan expected between them). `/api/position_monitor/latest` 403 ("Operator session required"). HTTPS curl exit 35. Positions, broker orders, quotes, scheduler history: NOT VERIFIED.

## New finding — CCTT-HIGH-017 (CONFIRMED, offline synthetic reproduction)

Direct protective-stop fill reconciliation in `reconcile()` (`backend/services/public_execution.py:2185-2240`, `:2276-2300`):

1. `:2187` falls back to `limitPrice` when a FILLED receipt has no `averagePrice`; a $90 stop limit on a $100 entry becomes `broker_exit_price=90.0` with `realized_pnl` computed and the Lottery ledger closed.
2. `:2203` computes `remaining = max(0, qty − exit_qty)` with no overfill check; a 2-share "fill" against a 1-share lot closes the trade and credits proceeds for 2 shares.
3. `:2290` writes `qty_remaining` from the pass-start portfolio snapshot after the partial-fill update; a confirmed 0.4-share partial is overwritten from 0.6 back to 1.0 for that pass.

Reproduction: `backend/tests/test_public_direct_receipt_reproduction.py` taken from the `T-Dot` patch `docs/patches/CCTT_Public_Direct_Exit_Receipt_exact_2f1d798_offline_review.patch` (commit 5176fcc), applied alone to an isolated 2f1d798 worktree with the `xfail` markers removed. Fully mocked (fake DB, fake Public client; no network). Result: **3 failed** — `assert (90.0 is None)`, `assert 1.0 == 0.6`, `assert 'CLOSED' == 'OPEN'`. Not observed in the real account; occurrence in production is UNVERIFIED. Credit: the defect was first documented on `T-Dot`; this audit reproduced it independently against main.

## Citations re-checked at 2f1d798 (unchanged)

`spread_watch.py:23`; `public_execution.py` (2,863 lines; 0 `execution_gate` references).

## Status changes

None. New findings: CCTT-HIGH-017.

## Tests (fresh Python 3.13 venv, `env -i`, `ENABLE_TRADE_EXECUTION=false`, mocked; pytest.ini deselects live/external/postgres)

- `python -m pytest backend/tests tests -q -p no:cacheprovider` — **1,661 passed**, 14 skipped, 153 deselected, 0 failed, 25 warnings, 126 subtests passed. Exit 0.
- HIGH-017 reproduction (separate, isolated worktree): 3 failed (expected; demonstrates the defect).
- Not exercised: real broker lifecycle, PostgreSQL integration, live quotes.

## Totals

60 items (Critical 3, High 17, Medium 22, Low 18). CONFIRMED 47, SUSPECTED 3, UNVERIFIED 0, RESOLVED 10.

## Operator actions before 09:30 EST and before the 13:00 EST early close today

1. Confirm broker-side protection for every held position, and that protective orders' time-in-force covers today's 13:00 close and Friday's holiday.
2. Query OPEN `tf_trades` with non-null `emergency_exit_order_id` or `emergency_exit_status=OUTCOME_UNKNOWN` (CRIT-001, HIGH-014).
3. Check CLOSED rows with `broker_exit_source=public_direct_protective_order_fill` whose `broker_exit_price` equals the stop limit, or whose `realized_exit_qty` exceeds `qty_total` (HIGH-017), before trusting December P&L.
4. Confirm the deployed SHA is 2f1d798 and whether `PUBLIC_SPREAD_WATCH_LIVE` is set (HIGH-012, MED-022).
