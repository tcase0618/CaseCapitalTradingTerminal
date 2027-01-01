# J161 — Earnings cache-clock integrity (review only)

Base: exact J160 source, 1043 files SHA-256 b36fe0ec05c15cd2d2cf9212693cb5deab47a98a31fbcf71ac30626d74b7a685. [Immutable J159–J160 chain](J159-J160-REVIEW-ONLY-CHAIN.json). This is a documentation-only review artifact, not a deployable branch or live release.

## Reproduced defect
The actual GET /api/v32/earnings_week read handler treated future-created snapshots as cache HIT because negative age satisfied the upper-bound comparison; naive, malformed, and missing saved clocks fell through to synchronous refresh or stale fallback. Such evidence must not be represented as current. In eight synthetic actual-ASGI cases, the unchanged code failed five (including one-microsecond future), while preserving genuine zero age, ten-minute HIT, and 60-minute stale. No provider or live requests were made.

## Repair
A same-week retained snapshot with missing, naive, malformed or future clock retains its research rows, unknown age, CLOCK_UNVERIFIED_REFRESHING and explicit refresh-pending error. Reuses existing bounded background-refresh key path, including already-pending refresh; no newly added network route, order action, trading rule or provider timestamp renewal. Stale source receipts become PARTIAL, not OBSERVED. Normal old and fresh rows remain unchanged. Fallback error path cannot emit negative measured age. The mounted Earnings page labels the actual producer receipt and independently rejects a contradictory HIT age, preserving the valid row. No latency savings claimed; avoided synchronous refresh is only observed in the synthetic already-pending case. No actual scan-to-fill, physical Chrome, real PostgreSQL or VPS verification.

## Gates
- Actual read-route regressions: baseline 5 failed, 3 passed; patched 8/8. Related 40/40.
- Mounted baseline: 5 new failures, 8 pass; patched focused 52/52.
- Full backend: 5969 passed, 16 skipped, 157 deselected, 128 subtests. Full frontend: 1678/1678 across 79 suites; optimized build compiled, 54 files. Exact independently replayed source 1045 files SHA-256 eb73daa5ff59d8359078dd270127915ac3714b82315eb7d66fa1746f10eefc2c.
- Patch exact immutable commit a0448a0fcdec5178db30070fed18bc71ae31e8f2, blob 2ddf3afbb39ff67e9eea8b01d8c8f18e22bfba93, SHA-256 c6679edeae71da3ae3455268b13c77a6b35e276bbaf2da98afa6e26d8d5dffa6.
- Evidence archive SHA-256 af41664f096fc68367547745e965abaa53dcc3371158dbc97dba923eb4806bd4 (133874 bytes); backend log 28a5901b5e6ed1b86fd331443ee632697574bbffa04f71548e3e9ef89c3c4bce, frontend archive 138491384f110fd2227f5b6200a432e9601ba2b1d8f936b78cb46e02e5a0ea57, build a101302710462f1c294ef2c9fe3550d4e29b60150822d02d08eff292c229a6e6; actual synthetic response 4cc2411a318e77dd7481a38cb9ae95a6e323081c084dee386f757551c747f6ca.
- main remains e1912bf355d35ea90cb60c1aa492509fa64229f4. No deployment, no live trading or settings changes. Exact integrated review candidates must be reviewed and deployment separately authorized.
