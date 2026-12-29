# CCTT J+36 — Closed ledger pending replacement visibility
Dec 28, 2026 ET; review only, after exact J+35 packet 116a13a1d33b16294527e1aa4e1f20ed8de12327 on main base e1912bf355d35ea90cb60c1aa492509fa64229f4. Patch docs/patches/CCTT_Closed_Pending_Replacement_Display_after_Lazy_History.patch; immutable cb88f5f142635201baa1e2a878df7adae982c476; SHA256 1d2e434754583262575dbd9c8ebb34bce99c981a7c9db9bbc915a67945ebb084; blob cc07165e15ca152b05fbf6b009945c4e879ec784.

Native Codex reported one closed ledger position with pending replacement on Dec 28. Source audit: reconciliation polls ordinary OPEN holdings, saved protection previously only queried OPEN rows. No independent broker receipts sufficient to resolve the historical replacement or determine actual order status. Do not clear, release locks, re-arm or modify orders based on a closed flag or position absence.

Added separate bounded passive historical diagnostic (max 500, +1 detects truncation) to existing saved protection read, no extra HTTP or provider calls. Requires matched, fresh, internally consistent saved Public response, exact accounting account/entry evidence, unique lot identity. Different accounts excluded; unbound record count separately labeled, without tickers. For bound CLOSED pending rows, identify exact original/replacement IDs only against saved open-order membership, with request/close timestamp ordering, zero quantity and exact matching sell stop symbol; missing, malformed, ambiguous or later evidence unknown. Absent ID is not terminal proof. No order status or exposure guarantee. History lookup failures are independent of valid open-position coverage. Rechecks saved snapshot after both reads. Historical rows are not current positions, not a buy or exit gate, never authorize actions; no writes, setting changes, execution or reconciliation-state edits. One extra bounded DB query on matched evidence; exact SQL filter/limit supported by existing Postgres adapter source, actual DB latency not verified.

Backend baseline 16 failures, candidate 16 pass; 51 focused and 51 independent replay. Full 3677 backend/14skip/154deselect/126subtests. UI baseline 8 failures +6 pass, candidate14/14; full628 frontend36/build, both static contracts 34 hashes. 144 scenarios/24 workspaces/90 tabs/2286 GETs/115 paths, no missing/exception/mutation. Independent zero-fuzz replay 239 ledger paths. Actual VPS order outcome remains unverified; no live action.

Exact blobs:
```
a4e73d9147164cac4c6c19d97c05cb70e418e8fc 9ce4d75c3edd8f53e29fc13eca92606578bfb195 backend/services/saved_protection.py
- 77b0030bb3833fc52fe16b3d241c6c5cd328b314 backend/tests/test_closed_replacement_display.py
83afefb0ddc9bb6204b38554943a49dbe2587763 677684374411d26b5d494fd57a9e58848a40b556 frontend/src/components/PublicProtection.jsx
1c0a7a3591d8e09a626f126ecfda9f970c451403 d73d6c3a395c44ac313c0fcf8c4a32d70a1d0be3 frontend/src/components/PublicProtection.test.jsx
```