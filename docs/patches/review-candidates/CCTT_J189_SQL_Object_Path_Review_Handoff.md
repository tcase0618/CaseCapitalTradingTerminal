# J189 — numeric dotted JSON paths (review only)

The SQL/backend Codex lane reproduced a PostgreSQL predicate mismatch. Python `_path_get` walks dictionaries only, but PostgreSQL `#>` interprets numeric path segments as array indexes. That could discard valid matches or count extra rows, shifting exact offset/limit windows. The patch uses explicit text-key traversal if a nested segment can be numeric, preserving ordinary indexed path predicates and existing Python matcher. No changes to trade/risk rules, provider calls, schema, or production.

Base J188 manifest 5aba77f4444a06e139d1f27adc14512ff277256c955a47b52bb7cff66f18489c; result J189 1,093 paths manifest 84fceefb8c1319bef657d4b29401724a0adacb3759e1380fdcac7892602f1bc2. Canonical patch 2,241 bytes SHA-256 6eedb95a56bb3efcf88cba4e3482ee66bb5af4d3ff31019dc9b7e58c09483d79. Exact independent overlay verified. Original native patch 2,630 bytes SHA-256 3414fbc5bbf048f2c0a596406eed613872bbe810791ea032f0858c536e5c5c9b, exact original service blob d03c4cb5e96ff81bb2c66fa750b4e68c687bec74 → 5295d71ffb1894cc5f8a57626c0c8b834b03dc72; exact J188-native combined service blob 40e7f823d711ea6804be236902c5a5dcb092b856 → 230b19a531f2970a843827e67ee6ee2b8302716c.

## Actual synthetic PostgreSQL 16.11 differential

88 generated rows, 172 queries (152 exact SQL and 20 fallback), covering numeric and negative array indexes, numeric object keys, signs, whitespace, nested objects, arrays, missing and null, ordinary keys, scalar string range, equality, in/nin/ne/exists, combined AND/OR. Compared raw SQL, actual collection result IDs, count and sorted offset/limit with the Python oracle. Both the deployed-style and canonical baseline produced the same failures; native patch, J188-native combination and canonical patch produced zero errors and mismatches.

| Metric | Baseline | Patched |
|---|---:|---:|
| Exact SQL mismatching queries | 72 | 0 |
| False-negative matching row occurrences across queries | 216 | 0 |
| Actual returned-ID mismatching queries | 23 | 0 |
| Count mismatching queries | 72 | 0 |
| Sorted offset/limit mismatching queries | 63 | 0 |

Five disposable PG clusters stopped. All fixtures synthetic; no production DB query. Baseline entire matrix ~0.69s, patched ~0.75–0.83s, so no speed improvement claimed; this is accuracy. Original native 4 failures → 26/26; related native 50/50, J188 integration 22/22; canonical relevant tests 46/46. Full unchanged suite has not been redundantly rerun after J189, and is not claimed as J189 coverage; J188 had 6,351 backend passed. Actual production impact not measured.

J188 independently integrated into held native tree 0ca28b4f5a6d706a1bca7789253f9c9b90ff3324, rollback b2b8ebd9ff775d892ffd53b34fbdc4b8629f1e1c, J187 resource unchanged. SQL patch may now be coordinated into that held tree after exact rollback proof. No deployment/restart or unattended authorization. Full release remains gated on fresh backup, independent verified restore, reserve, priced protection and exact preflight.
