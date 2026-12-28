# Public native protective stop: exact cumulative partial receipt recovery
Review-only • 2026-12-28 • T-Dot • no VPS release

## Reproduced issue and bounded repair
A lost native-stop placement acknowledgement could strand an already partially executed stop in the unresolved state with its pre-sale share count. The preceding working/zero-fill recovery correctly refused to infer a positive fill, but could not record exact partial evidence.

The new review candidate binds the original account, position owner, request UUID/key, source, equity SELL STOP_LIMIT terms and intent. A direct exact order lookup must prove PARTIALLY_FILLED, cumulative quantity strictly between zero and original order quantity, and positive average at or above the requested limit. Any provided trade list must be internally complete, uniquely identified, same instrument/SELL and agree exactly with the cumulative quantity and gross proceeds. The independently retrieved later same-account positions/open-orders snapshot must agree on the exact partial order, cumulative quantity, average, terms, actual remaining inventory, and absence of competing orders. When prior observed exits are present, local quantity and gross totals must reconcile; missing/contradictory values stay unresolved.

The single conditional row write records cumulative quantity, gross proceeds (not net/posted P&L), and remaining shares together. Original held quantity, prior proceeds, order terms and cumulative receipt are retained. Repeated observations and a lost DB response after commit do not subtract shares twice; a larger cumulative fill must reconcile from the original lot, with an incremental price at or above the limit. Quantity/average regressions or altered prior receipts are rejected. Existing intent and submission marker deliberately remain locked, with the position explicitly not certified as broker-protected, until positive terminal recovery is reviewed. No replacement, cancellation, new exit, or automatic rearm is authorized by this patch; independent holdings keep their own protection. This is partial receipt/inventory recovery, not completion of a stop's full lifecycle. No claim is made about a historical loss or improved live trading.

Context: [Public Get order](https://public.com/api/docs/resources/order-placement/get-order) describes cumulative fields and trade details; [portfolio V2](https://public.com/api/docs/resources/account-details/get-account-portfolio-v2) describes positions and open orders. No live account requests were made in this review.

## Exact application
Base main remains e1912bf355d35ea90cb60c1aa492509fa64229f4. Use consolidated J plus thirteen earlier increments ending with [exact zero-fill terminal recovery](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/5f42d8c2751b611df6eb2ff9b7a857eb0fa194af/docs/patches/CCTT_Public_Zero_Fill_Native_Stop_Terminal_Recovery_Review_2026-12-28.md).
Apply ONLY after that stack:
- [CCTT_Public_Partial_Native_Stop_Evidence_after_Zero_Fill.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/fefb67ca82c316a6b88911574f8db74ff88ff523/docs/patches/CCTT_Public_Partial_Native_Stop_Evidence_after_Zero_Fill.patch)
- SHA256 c0b16f2eb5b54e1f47da184243223b8bd26278d30d6b8ac66c7be691f99da9da
- Git blob 5e0095d372d5fd7310fc846a429cb7f369ccfcef
- Immutable commit fefb67ca82c316a6b88911574f8db74ff88ff523

| Path | Previous Git blob | Result Git blob |
|---|---|---|
| backend/services/public_execution.py | 6320edc1f0987262e887083d6c38e16dcc7b4ea7 | 2149fc8efb98d3359a562f7b34e208be2e564e04 |
| backend/tests/test_public_partial_native_stop_recovery.py | new | a257b87295cba47c53eed6c23c0b05a743a78628 |

204 predecessor and 205 resulting tracked path identities verified after independent zero-fuzz replay. Remote patch content verified exactly.

## Regression evidence
- 50 new fake HTTP scenarios: previous code 17 failures, 33 passes; candidate 50 passes. Combined with the previous working/zero-fill cases, 138 focused tests passed.
- Includes 2-share holding -> 1 share remaining, gross 2; replay unchanged; later cumulative 1.5 shares at 2.1 average -> 0.5 remaining, gross 3.15. Fractional remainder, prior known gross, duplicate/conflicting order and position evidence, partial trade details, concurrent row CAS and lost response after commit all tested.
- Full controlled backend: 3,034 passed, 14 skipped, 154 deselected, 126 subtests passed (exit 0). Frontend unchanged; not re-run.
- No mutation calls in the recovery pass in fake transport tests. No live broker calls, orders, settings, main push or deployment.

## Remaining blockers
Positive terminal and fully filled native-stop receipts are not released here. They need original bound quantity, exact positive cumulative proof and post-poll remaining/absent position evidence, durable conditional final accounting and original intent closure (including crash-after-close handling) without replay. Ordinary working-stop polling and replacement/legacy cancellation identity remain independent release blockers. Real broker compatibility, PostgreSQL concurrency, live frontend and current VPS SHA remain unverified. Existing partial receipt path reports reconciliation incomplete, not a healthy or protected account.
