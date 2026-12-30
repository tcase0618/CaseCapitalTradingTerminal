# J+78 — Stage 1/2 strategy daily-history cache scope

Offline review only, no production, broker or provider requests.

## Defect and repair
The scanner's ticker-only history cache could satisfy a 120-day request using a prior 25-bar request, or return 120 bars to a 25-bar caller. It also accepted future fetch timestamps. This can silently change the research history supplied to qualification, regime, IV and other callers. It is separate from live Public execution quotes.

Keep the same one-row-per-ticker cache natural key and no larger speculative prefetch. Bind hits to requested days, actual source, request basis (Public daily-bar cap vs Massive calendar lookback plus ten days), UTC request date and latest completed NYSE session cutoff. Reject legacy unscoped, future/naive fetch, expired, wrong source/period, malformed close or out-of-scope records. Retain same-window reuse; a narrower Public request may use an adequately long cached series only if the actual SDK period is identical and recorded by the adapter; slice to correct bar cap. A 25→120 request must refresh; unknown provider period is exact-window only. Massive uses exact request size and range, never Public-style slicing. Provider response dates are validated through the last completed-session date cutoff; this does NOT establish every returned day is a trading session, exact adjustment basis, or complete session coverage. Conflicting duplicate daily bars are excluded, non-positive/non-finite/boolean/future values are excluded, foreign or failed Public payload falls back through the existing configured path. Calendar failure leaves history unavailable. A valid fresh read is not discarded because cache persistence fails. No extra provider strategy, execution-price substitution, new database collection, or additional rows per ticker.

## Five matched mock runs for each sequence
Actual scanner-facing fundamentals and history adapter, 30ms synthetic provider delay and 5ms DB delay per access, cached calendar; same price/momentum on this complete benign fixture.

| Sequence | Before | After |
|---|---:|---:|
| 120 first, then scanner 25 + 25 repeat, elapsed | 52.192ms | 54.481ms |
| Warm scanner fundamentals in above fixture | 5.417ms | 5.712ms |
| Requested 25 output | 120 (wrong) | 25 |
| Provider calls / cache rows | 1 / 1 | 1 / 1 |
| 25 first, then 120 then scanner 25 + repeat, elapsed | 58.470ms | 97.121ms |
| Warm scanner fundamentals in above fixture | 5.399ms | 6.652ms |
| Requested 120 output | 25 (wrong) | 120 |
| Provider calls / cache rows | 1 / 1 | 2 / 1 |

This is a correctness fix with a measured refresh cost, not speed gain. Long-first reuse saves a second legitimate request relative to always refetching a narrower window. No whole live scan or fill latency estimate. 18 added backend cases including actual SDK-adapter period mock, short/long both directions, invalid/legacy clocks, session cutoff, partial provider, Massive fallback, force and scanner parity. Previous 29 focused checks before final adapter test; exact independently replayed stack 4352 backend passed, 15 skipped, 154 deselected, 126 subtests. Frontend unchanged (J77 756 tests/build). Existing SDK not installed in the review harness; exact API contract exercised with mock SDK and no live provider. Actual DB/pool, broker and runtime still unverified.

## Exact assembly
Base [J+77](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/71fae199ec4676aceb213c2e6d697a0cc2ceb5b3/docs/patches/CCTT_PM_Learning_Exact_Return_Join_Review_2026-12-29.md) 301 changed paths /801 filtered source; add [J+78 patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/39c320ffa8166bc5ad1202eeff6b0d6783df7b08/docs/patches/CCTT_Strategy_History_Scope_after_PM_Learning_Join.patch) only. SHA256 27a6cfd6195ecae0b91d5aa5adc1a2435d354926c491ae966e65f9ec6bd44399, blob 1ba7b8fbb6d32272d8c0a0ee4448b2b21f143e66. Exact clean replay equals 302 changed-path ledger SHA256 2b814e41bbbd705b1197c2c55337fa1a5c156247770de447d1ae484574b240d6; 802 filtered source SHA256 aa83955a4a7af8eb42974224898edcfed280dbde4867fa8dce7df2094f17cc27. Main unchanged. Prior PostgreSQL/disk/Windows/runtime/exit coverage/approval gates remain. Next investigate exact-scope in-flight historical read coalescing across scanner/earnings without cross-scope results, force sharing, orphan tasks or unsafe provider concurrency. 
