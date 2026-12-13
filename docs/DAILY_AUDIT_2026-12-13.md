# Case Capital Trading Terminal — Daily Audit 2026-12-13 (run 65)

- Audit time: 2026-12-13 01:50–02:40 EST (America/New_York, UTC−5), Sunday.
- Market session: CLOSED (weekend). Public's 24-hour session window reopens Sun 12-13 20:00 EST per `public_monitor_window_open`; the next regular NYSE session is Mon 12-14, 09:30–16:00 EST. Next early close Thu 12-24 (11 days), holiday Fri 12-25.
- Repository: `main` @ `d7c643f`, unchanged since the 12-12 audit. CI run 135 (success).
- VPS branch `codex/desktop-checkpoint`: 6ef5fc9 → **`218de55`** (8 commits, 12-12 21:30 → 23:58 EST; CI runs 146–153 all success). `main..VPS` = 529 commits; `VPS..main` = 28.
- Deployed commit: SHA UNVERIFIED (no SSH; API does not expose it).
- Scope: REPOSITORY + LIMITED LIVE. Unauthenticated `GET /api/status` ×3 against the AGENTS.md host; `/api/health`, `/api/positions`, `/api/integrations/status`, `/api/scheduler/overview`, `/api/position_monitor/latest` (all 403); HTTPS probe; GitHub Actions API. No SSH, broker, DB or operator session. No order, preflight or mutation endpoint was touched.

## Verdict

**CRITICAL (code); infrastructure partially recovered.**

| Area | Readiness |
|---|---|
| Infrastructure | DEGRADED. DB reachable for the second consecutive morning; CRIT-003 root cause / alert delivery unverified; HTTP only. |
| Data | NOT VERIFIED. |
| Entries | NOT VERIFIED. VPS now carries operator-authorized live-entry policy changes (below). |
| Exits | CRITICAL. CRIT-002 transient-submit 24 h lockout is still present on both main d7c643f and VPS 218de55. HIGH-015 unchanged. |
| Learning / reporting | NOT VERIFIED. |

## Live observations

| Sample (UTC) | db_available | protection_status | last_scan_at | results |
|---|---|---|---|---|
| 06:52:06Z | true (`db_reason=null`) | NOT_ASSESSED | 2026-12-11T21:58:46Z | 26 |
| 06:52:43Z | true | NOT_ASSESSED | same | 26 |
| 06:53:19Z | true | NOT_ASSESSED | same | 26 |

73 s span. No new scan since Friday 16:58 EST (expected: weekend). HTTPS failed (curl exit 35, TLS handshake).

## Review of the 8 new VPS commits (12-12 evening)

- **Operator-authorized policy changes (not defects; reported as control-design context, per the audit's no-new-gates rule):**
  - `43225da`: `EQUITY_SIZING_POLICY=FIXED_6_CASH_ONLY` (`backend/services/equity_sizing.py`) sets every live equity order to $6 and turns off the position, single-name stop-risk, sector and gross-deployment percentage caps. No entry-count cap. Cash buying-power checks remain.
  - `73c12e1`, `4e46f52`, `cd00050`, `c7b8688`: `rebound-entry-v2` (`backend/services/rebound_entry_policy.py`) can turn a score-only WATCH/REJECT into a $6 STARTER for four lottery strategies when a `bot_state.rebound_live_pilot` record enables it. Per `docs/rebound-live-pilot.md`, the first window includes Sunday-evening overnight trading.
  - Consequence for this audit: with percentage caps off, the remaining loss controls are the stops/ratchets, cash, and the daily-loss breaker. The breaker still reads the retired Alpaca account (`backend/services/safety.py:118`, `:146`; HIGH-005, unchanged on VPS). Exits still carry CRIT-002 and HIGH-015. Whether the pilot record is active in production is UNVERIFIED (no DB access).
- **Quote hardening (`4bcdb30`, `6c30d71`, `218de55`):** a provider `outcome != SUCCESS` now rejects the quote, and a REST/SDK quote with naive or missing bid/ask timezones is rejected before `executableQuoteTime` is accepted. Refresh moved to `public_quote_refresh.py`. No defect found.
- **Scan calendar (`6c30d71`):** the scheduled-scan market-day gate now uses the local exchange calendar (`discovery_evidence.sessions_for`) instead of an Alpaca `/v2/calendar` call. Tests in `backend/tests/test_public_scan_calendar.py` cover 12-25 closed and 11-27 open. This partially addresses MED-013 on VPS only. `_public_session_now` (`public_execution.py:1089-1094` on VPS) is still clock-only, so 12-24 13:00–16:00 ET would be classed CORE.
- **CRIT-002 is unchanged on VPS 218de55:** `stable_client_order_id("public_exit", …, emergency_exit_previous_order_id)` (`public_execution.py:2286`), a silent `continue` on a refused claim (`:2288-2289`), `broker_rejected` on a submit exception (`:2316`), 24 h `ttl_seconds` (`execution_safety.py:66`). This was checked by inspection; the 12-12 reproduction was run on main.
- **HIGH-015 is unchanged on VPS:** `_protective_exit_quote` (`:631-655`) still falls back to `PUBLIC_FRESH_LAST_TRADE_LIMIT`.

## Position coverage table / funnel

NOT VERIFIED (operator session required; 403). The only funnel data is `last_scan_summary`: 26 results, 26 pre-filter passed (12-11 21:58Z).

## Tests (offline, mocked, fresh Python 3.12 venv, `env -i`)

- main d7c643f: `pytest backend/tests tests -q -p no:cacheprovider` → **975 passed, 13 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings, 11.7 s).
- VPS 218de55 (detached worktree): same command → **1,511 passed, 14 skipped, 153 deselected, 0 failed** (126 subtests, 25 warnings, 13.1 s).
- No test submits orders or uses live credentials. Not run: frontend build, Docker, a live broker read.

## Findings

- New: none.
- Status changes: MED-013 Open → **Partially addressed** (scan gate only, VPS only; the order-session part is still SUSPECTED).
- Evidence refreshed: CRIT-002 (unchanged on VPS 218de55; exposure from Sunday 20:00 EST), CRIT-003 (DB available on the second consecutive morning), HIGH-005 (unchanged on VPS; it is now the main loss control besides stops), HIGH-012 (VPS 218de55; 529/28 divergence), HIGH-015 (unchanged on VPS).
- Totals: 58 items (Critical 3, High 16, Medium 21, Low 18); CONFIRMED 45, SUSPECTED 4, UNVERIFIED 0, RESOLVED 9.

## Remediation order

1. CRIT-002 / HIGH-014: re-claimable `broker_rejected` exit intents after a short backoff, with an attempt counter and an alert on every refused claim. Do this before Sunday 20:00 EST if the rebound pilot is active, otherwise before Monday's open.
2. HIGH-015 / HIGH-016: never price a protective sell above the freshest bid.
3. HIGH-005: point the daily-loss breaker at Public equity and fail closed when equity is unavailable in session. This repairs an existing control; it is not a new policy.
4. MED-013: make `_public_session_now` calendar-aware before 12-24.

## Not verified

Deployed SHA, whether `rebound_live_pilot` / `FIXED_6_CASH_ONLY` are active in production, broker positions/orders/protection, quote ages, scheduler history, DB size/backups/restore, Telegram delivery, TLS.
