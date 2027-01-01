# J154 — Equity sandbox benchmark request scope (REVIEW ONLY)

Parent exact J153 source `d74f548462bafee32aa710d5280aa015f99c6ce862efa2b866f567307be56b64`. Patch commit cd2e1c1fdb034a0eb539a5ddbe5c42f2c367df40, blob bd895a319791f8644a5ced34fe310cd99114092c, SHA256 428d6619d989bbc3f16c5d34e45b363bfcb4802673e5bfbc61e8e95c0ec5332b. Exact independent application and post-build 1,028-file digest `1d659024820d8132b9e22c936b73efad31c8d12ddbc171dfc1478f61710e866f`.

## Reproduced defect and scope
The mounted equity backtest never renders the SPY/alpha research benchmark, but both automatic and manual replay loaded it, potentially invoking historical providers twice for each distinct matured date. The actual display now sends `include_benchmark=false`; the endpoint's default and explicit true retain the existing historical research behavior. No new request, POST, strategy change, order behavior, cache fabrication, or altered historical stock results. Backend reports requested, status, eligible/measured decisions, exact seven-trading-session basis. UI verifies omitted-scope receipt, matching observation/matured/missing counts and unknown benchmark/alpha; contradictory/legacy receipt unverified. Explicit research COMPLETE, PARTIAL, UNAVAILABLE and no eligible outcomes tested.

Actual synthetic ASGI 84 decisions over 12 dates: J153 ignores the false flag and performs 24 exact-close calls; J154 performs zero. Stock summary, origin, action/sector/ratchet/sample/join data preserved. Seven warmed trials with simulated 5ms per close and in-memory retained data: median 165.009 to 11.122 ms, max 267.015 to 13.579 ms. This is a controlled route comparison, not real provider, DB, browser, page population or scan/fill latency. Generic DB initialization remains a separate risk; this is not a passively safe deployed endpoint. Explicit research may still call providers.

## Exact offline acceptance
Baseline 4 intended BE failures; mounted 3 intended failures/59 pass. Exact final 5,935 BE passed, 16 skipped, 157 deselected, 128 subtests; 1,654/1,654 FE assertions, 79 suites/16 shards; optimized CI build compiled 54 assets. Actual ASGI synthetic fixture `PMBenchmarkScopeExactSynthetic.json` SHA 77eafb3f6fec766ca085edce701490025de9d15b7cc1e9c441122d0e3081ca16 mounted through the actual equity page.

Evidence: focused `libfile_5278a8336f248191b0907c2c3ffe2c29` SHA a59284a101741cccb1e3e662e67485087ff85dffe029de1bdc36b8e3d5745f26; BE `libfile_25ae6cae71048191b10d9cfdd03509de` SHA 93d3edb959571584fe13a11ac2a1dba93ae1e0fce9816aef0d29a61fd62c7342; FE `libfile_7f3c0132190481918e257e71af7b71de` SHA 326b47af3316ffd4758d0067c341a26b56f872fb3fe0a670efaa9b1771aeec1e; build `libfile_1a78f900f61c81919eb45589d485cbb9` SHA b41fcb9701ec161f4540a62ea80429191bb559d4275a8a3d4d2a3cbccc47c3d8.

Review only, apply through exact ordered chain. No production deployment, main change, broker request or live provider verification. Physical browser and actual PostgreSQL gates remain separate.
