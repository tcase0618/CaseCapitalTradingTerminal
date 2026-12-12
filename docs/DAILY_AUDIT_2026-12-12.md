# Case Capital Trading Terminal — Daily Audit 2026-12-12 (run 64)

- Audit time: 2026-12-12 01:50–02:40 EST (America/New_York, UTC−5), Saturday.
- Market session: CLOSED (weekend). The next regular NYSE session is Mon 12-14, 09:30–16:00 EST. The next early close is Thu 12-24 and the next holiday is Fri 12-25 (MED-013 exposure in 12 days).
- Repository: `main` @ **`d7c643f`**. **Changed since the last audit** (c17babc → d7c643f, 4 commits on 12-11 15:43–16:39 EST): 6d161a1, be2b296, adb3fe0, d7c643f. CI on main: run 135 (d7c643f) succeeded (backend and frontend).
- VPS branch `codex/desktop-checkpoint`: d28c80c → **`6ef5fc9`** (14 commits, 12-11 15:43 → 12-12 01:16 EST). It holds cherry-picked equivalents of the 4 main commits (83863e8, e97dd32, 67dc7a9, 2bdbb7c) plus 10 VPS-only commits (accounting, attribution, Day-2, indexed scan lookups, grading). None of main's SHAs is an ancestor. `git log main..VPS` = 521 commits; `VPS..main` = 24 commits. CI runs 140–145 on the VPS branch all succeeded. `Claude-Gpt-audit` @ 24173c3 is unchanged.
- Deployed commit: SHA UNVERIFIED (no SSH, and the API does not expose its commit).
- Scope: REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` ×3 against the AGENTS.md host, `/api/health` and `/api/positions` (both 403), an HTTPS probe, and the GitHub Actions API. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.

## Verdict

**CRITICAL (code), with partial live recovery.**

| Area | Readiness |
|---|---|
| Infrastructure | DEGRADED. The DB is reachable again; root cause, alert delivery and deployed SHA are unverified (CRIT-003). |
| Data | NOT VERIFIED (no authenticated quote/monitor access). |
| Entries | NOT VERIFIED. |
| Exits | CRITICAL. The transient-submit 24 h lockout (CRIT-002) still reproduces on main d7c643f. The last-trade limit pricing (HIGH-015) is unchanged. |
| Learning / reporting | NOT VERIFIED. |

## Live observations

| Sample (UTC) | db_available | protection_status | last_scan_at | results |
|---|---|---|---|---|
| 06:52:20Z | true (`db_reason=null`, `db_failed_read=null`) | NOT_ASSESSED | 2026-12-11T21:58:46Z | 26 tickers |
| 06:53:17Z | true | NOT_ASSESSED | same | same |
| 06:54:28Z | true | NOT_ASSESSED | same | same |

- 128 s span. `/api/status` returned 200 (1.6 s on the first sample).
- This is the first healthy sample since 12-09 06:54:05Z. The 12-10 and 12-11 morning samples showed `database_connection_failed`.
- A persisted scan exists at 12-11 21:58:46Z (16:58 EST Friday). The recovery time, the root cause and whether the outage alert was delivered remain unknown.
- `/api/health` and `/api/positions` returned 403 ("Operator session required"). HTTPS timed out (curl exit 28).

## Code review of today's main changes (exit path)

- **CRIT-001 is now partially addressed on main/VPS.** `reconcile()` (`backend/services/public_execution.py:1973-2031`) retires an emergency order on CANCELLED/CANCELED/REJECTED/EXPIRED/FAILED, or on FILLED with a remainder. It moves the id to `emergency_exit_previous_order_id` and clears `emergency_exit_order_id`. Cumulative fills are made replay-safe by `_exit_fill_progress` (`:628-644`). Tests: `backend/tests/test_public_exit_fill_progress.py` (FILLED/CANCELED/EXPIRED parametrised).
  - Residuals:
    - A working DAY limit that rests above a falling market is not cancelled or replaced until it expires. The monitor still skips the row while the id is set (`:2360`).
    - If `_exit_fill_progress` raises, `reconcile` `continue`s before retiring the id, so the row stays locked (it only counts a `poll_error`).
    - Deployment is unverified.
- **CRIT-002 still reproduces on main d7c643f.** The exit client id is now `stable_client_order_id("public_exit", entry, ticker, emergency_exit_previous_order_id)` (`:2405`, `:2506-2508`). A new id is therefore issued only after a broker order is retired. When `submit_equity_order` raises, the intent is marked `broker_rejected` (`:2435`). The next pass derives the same id, and `claim_execution_intent` reclaims only after `expires_at` (`execution_safety.py:68`, 24 h; `:88-93`). The refusal is a silent `continue` (`:2407-2408`), with no alert.
  - Offline reproduction (mocked client and DB, no network): first submit raises `TimeoutError`; three `process_protective_exits()` passes → **1 broker submission**, intent `broker_rejected`, passes 2–3 `submitted=[]`. Test file kept in the audit scratchpad (not committed to `backend/tests`); outline below.
- **HIGH-016 is partially addressed.** A cached observation no longer replaces a live `PUBLIC_FRESH_BID` quote (`:2366-2372`). `_cached_protective_exit_quote` (`:647-660`) still rounds the limit up (`math.ceil`) with `bid=None` when the live quote is last-trade-only or missing.
- **HIGH-015 is unchanged.** `_protective_exit_quote` (`:592-618`) still falls back to `PUBLIC_FRESH_LAST_TRADE_LIMIT` with a ceil-rounded last trade when the spread exceeds `PUBLIC_MAX_EQUITY_SPREAD_BPS` (`_execution_quote` `:574-575`).
- New research-only scheduler job: `equity_shadow_lab` (hourly at :40 ET, 90 s timeout, `max_instances=1`; `scheduler.py:1273-1285`) and post-cycle capture with a 3 s timeout (`terminal_cycle.py:475-483`). Its documented execution effect is none. No defect was found.

### CRIT-002 reproduction outline

```
first submit_equity_order -> raise TimeoutError
process_protective_exits() x3 with a fresh bid 100 below stop 105 and broker qty 1
expect >= 2 submissions; observed 1; intent status 'broker_rejected'
```

## Position coverage table

NOT VERIFIED. Broker positions, orders and the ledger need an operator session (403). The market is closed until Mon 12-14 09:30 EST.

## Scan/order funnel

The only live data is `last_scan_summary`: 26 results, 26 pre-filter passed (persisted 12-11 21:58Z). The PM docket, approvals, orders, fills and outstanding orders are NOT VERIFIED.

## Tests

- Fresh Python 3.12 venv, `pip install -r backend/requirements.txt pytest pytest-asyncio`, then `env -i … pytest backend/tests tests -q -p no:cacheprovider` at d7c643f: **975 passed, 13 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings, 12.4 s). The prior run was 948 passed at c17babc. Tests are mocked; no live credentials were used.
- The ad-hoc CRIT-002 reproduction fails as described above.

## Findings

- New: none.
- Status changes:
  - CRIT-001: Open → **Partially addressed** (source on main d7c643f and VPS 6ef5fc9; residuals listed above).
  - CRIT-002: Open → **Partially addressed**. A retired order now yields a new id. The core transient-failure lockout is CONFIRMED by reproduction on d7c643f.
  - CRIT-003: Open → **Partially addressed** (live recovery observed; RESOLVED criteria not met).
  - HIGH-016: Open → **Partially addressed**.
- Evidence refreshed: HIGH-012 (VPS 6ef5fc9; 521/24 divergence), HIGH-015 (re-read, unchanged), MED-013 (12 days to the early close).
- Totals: 58 items (Critical 3, High 16, Medium 21, Low 18); CONFIRMED 45, SUSPECTED 4, UNVERIFIED 0, RESOLVED 9.

## Remediation order

1. CRIT-002 / HIGH-014: let a `broker_rejected` exit intent be re-claimed after a short backoff (for example 60 s) with a new attempt id, and alert when a claim is refused. This must land before Monday's open.
2. HIGH-015 / HIGH-016: never price a protective sell above the freshest bid; use last-trade and cached observations for breach detection only.
3. CRIT-001 residual: cancel and replace a working emergency limit that is stale against the bid. Retire the id even when fill parsing fails, with an alert.
4. CRIT-003 operations: record the root cause and the outage window, prove alert delivery, verify broker-side protection, and confirm the deployed SHA.

## Not verified

Deployed SHA, broker positions/orders/protection, quote ages, scheduler history, DB size/backups/restore, Telegram delivery and TLS.
