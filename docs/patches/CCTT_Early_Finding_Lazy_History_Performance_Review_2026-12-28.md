# CCTT J+35 Early Finding history lazy rendering

Dec 28, 2026; review only after J+34. Main e1912bf355d35ea90cb60c1aa492509fa64229f4; predecessor J+34 packet 9a4bfb8b467683c4bfa804c80df433b7a34f1ffa. Patch docs/patches/CCTT_Early_Finding_Lazy_History_after_Test_Clock_Fixtures.patch, commit 67a1e654cbeb47d8462d088bc03fcc58f7ba65e6, SHA-256 9a459dbe808b309c4d004d41c9f34991b905139daa42f20d00bf3c2a29af3ebe, blob 9aafcc0a5f5c3baa003d335287368a0191412823.

## Defect and observed improvement
Previously all collapsed ticker histories rendered into the DOM, formatting dates and mapping unused rows, including during receipt-clock updates. Render only expanded detail contents; the native details/summary element remains responsible for toggle and keyboard interaction, ticker key preserves identity through sort/refresh, filter removes discarded rows, watchlist unchanged. No extra GET, no data dropped, no trading behavior.

45 ticker x 24 observation synthetic React DOM fixture: 1,964 -> 569 initial DOM elements (71.03% fewer); isolated observed render 664.0 -> 199.4 ms (roughly 70% shorter in this one synthetic comparison; replay 162.6ms, full-suite 70.8ms). These are test-environment measurements, not live browser latency claims. Opening shows all 24 events, source/catalyst questions and quote evidence; re-opening doesn't duplicate. Sorting, retained refresh, watchlist, filter and no extra refresh verified. Baseline three new tests fail, candidate three pass; combined focused 13/13, independent replay 13/13. Full frontend 620 tests / 36 suites; optimized build and both static contracts checked against 34 hashed files. 144 scenarios, 24 workspaces, 90 tab interactions, 2286 GETs/115 paths, zero missing, render errors or mutations. Backend unchanged from J+34 (3661 pass, 14 skip, 154 deselect, 126 subtests). Independent zero-fuzz replay 238 paths match.

## Exact changed blobs (old/new)
```
7185c3be3cd19045d3418e80dc07f57794a03b59 80df19d839938b389a5b3f61f19d52cdc612cdea frontend/src/components/EarlyFindingPage.jsx
- c273def0a48eb5951b4d98af05cab45208bda517 frontend/src/components/EarlyFindingHistory.test.js
```
Actual signed-in browser speed/keyboard verification remains outstanding; no VPS changes or order actions.