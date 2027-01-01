# J158 — matured allocation performance reconciliation (review only)

Extends exact J157 source (1034 files, SHA-256 2191c533e4d9c01d60580984622387c38ef22d442d0dc08578d0ab91952546aa); apply in review order only. No live deployment, orders, strategy-policy modification or actual portfolio return claim.

## Reproduction and correction
Actual offline ASGI replay: $10 allocated with +10% measured stock outcome, $90 allocated with pending outcome, one unallocated WATCH with −20% outcome. Old model: $1 P/L divided by $100 total allocations = 1%. Correct model: $1 divided by $10 matured allocated dollars = 10%; $90 explicitly pending. Same three decisions, two measured outcomes, all-decision arithmetic mean −5%, one bounded return read, zero provider requests.
- Separate positive matured/pending allocations and capital dollars, keep total allocation as legacy deployed_usd (hypothetical not actual fill). Weighted return explicitly named return_on_matured_allocation_pct; old return_on_deployed_pct alias now uses corrected matching denominator.
- Where no matured positive allocation exists (including a measured WATCH with no investment), dollar model P/L and weighted ratio are null. A genuinely measured flat allocated outcome remains exactly zero. Group rank does not crash or treat absent P/L as measured.
- Mounted sandbox verifies origin/input integrity, return join, portfolio and group partition counts, independently rounded amounts and sample evidence. It separates $10 measured and $90 pending, preserves unweighted return, and labels legacy/contradictory capital basis unverified. Draft Rule Lab shows hypothetical allocation, measured allocation and weighted return, no fabricated missing dollars.
- Scope unchanged: close-only terminal-return approximation, not execution/fill/cost/intraperiod performance. No additional GET/POST.

## Verification
- Four actual ASGI regression tests reproduced failures on J157; 69/69 focused pass. Full offline backend 5955 passed;16 skipped,157 deselected,128 subtests. Python 3.13.5 compile passed.
- 1666/1666 mounted frontend checks across 79 suites, 16 serial shards; optimized build compiled 54 assets; Node 24.24.0 / Router 7.18.5.
- Source 1038 paths, SHA-256 3608853884efa28d401dc1b7d9ac09adbb285f63a33661c9b96de061d880d3eb. Independent patch application to changed-path overlay against exact separate J157; complete original+overlay manifest equals candidate. Avoided duplicate full checkout due to disk budget.
- Immutable patch fe512980c37b9412b2605924edc04edc56f3a537 / blob a74d4ebba6d50899f059e3a8dbee60abba24aeb2 / SHA-256 548d54ffb4540141ae995a40c286fe11235dce08b588891135a6197655bfbea2.
- Exact ASGI fixtures: mixed e16abed27ba7cf334228d6d3a49a79d0e90855faa36d279e22c4bd5df67a1f2f, pending 5fbcd2ed66a3015fe184c15fc3ff37dc506b9e48965bd312b3755cdedae33bad, flat 1be8c16cb4441cd64b04eb76779c4f97c1308a3747cc04fd29bccc3a42429ef7.
- Evidence archive SHA-256 88ce1b6db45ed8aa1797f26073b8a8851c45ffc067fedbd9f2f2e96f54d64012; BE log c8e0d248fd6e26a6f6193b757572677858fb19ab0f17f04e59277f8e5d6689e3; FE archive 043e22f9e3c8b77082669b5056c1655dff48364571a5c080301c97dc4384d3fc; build 7533eae0d827c5de161521de00277712145605eab640b84929a78cedce615c8a.
- Correctness change only; no page or scan latency claim. Physical browser, real PostgreSQL, VPS and live trading outcomes remain unverified.
