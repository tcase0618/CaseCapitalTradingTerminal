# J79 – exact concurrent Public research-history observation

Review-only; base e1912bf355d35ea90cb60c1aa492509fa64229f4, ordered J57+J58–78. J78 review: 7b8b8a8846cf97bc0d5347a99c21ace5968c9dc1. Apply J79 after J78. No main merge, VPS deployment, broker request or order. 

## Stage 1/2
Scanner risk_target.fetch_fundamentals and earnings_engine._primary_fundamentals each ask for 25 daily closes through pricer.get_history. Concurrent cold cache misses previously independently constructed Public SDK clients for identical scope. Share only an in-progress Public read when normalized symbol, requested cap, UTC date, last completed session, event loop and pre-existing immutable client configuration match. The key contains no credentials; compare existing config directly, not logged or persisted. Force requests bypass registry, different account/config/endpoint/SDK/date/cap/symbol do not join. Registry bounded 128, overflow independent; no completed result retained. Each caller receives a copy. On incomplete or failed shared observation the follower still performs its own Public attempt. Cancellation of one waiter does not cancel others; last waiter cancels/drains. Cache reads/writes and Massive fallback unchanged; no new data or pricing authority; historical closes not live executable quotes, no claim complete session coverage.

## Matched timing
Five paired cold-cache rounds with actual scanner/earnings entry points, same 25 observed daily closes, mocked provider serial 40ms service; no network. Before median 82.949ms (82.095,91.137,83.887,82.949,81.691), after 41.528ms (41.528,40.907,41.298,42.089,42.800), 49.9% lower elapsed. Public reads 2→1 per pair; DB reads 2→2, writes 2→2. Both callers price124, momentum19.23%; same other facts. This is deliberately rate-serialized mock workload, not a claim the live SDK serializes or of entire scan/PM-to-fill timing. No scan start/save/finish or actual fill verified here.

## Verification
17 new regression cases; 35 focused passed; exact reconstructed full 4369 passed, 15 skipped,154 deselected,126 subtests, 98.34s. FE unchanged, prior J77 756/build. Independent git apply check and exact filtered source match. 
Patch CCTT_Public_History_InFlight_after_Strategy_History_Scope.patch SHA256 3047bccea8642283fc5e11d86729b98d28a84684015afa27bc88bed90088ae14 blob 36b334c60fa348f9a5808307cba7b495e7bc8729 immutable e04f2cd863e2bf63f3c16a2f2b978011679fe517.
303 changed-path manifest SHA256 8fe081186678f4235286e3e5f619019236739b4bb2635fbb9ffcfeee2fd093c6; 803 filtered source manifest SHA256 17adadb479da5ccdc82bb87b0ce3e6e91bfc364364a5ce8afaa2a64e25a6ce5e.
