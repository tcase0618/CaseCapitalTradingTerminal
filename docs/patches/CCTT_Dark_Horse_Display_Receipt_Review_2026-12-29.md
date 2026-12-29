# CCTT Dark Horse passive evidence display — J+55 (2026-12-29)

Review-only follow-on to J+54 exact independent replay.
Main e1912bf355d35ea90cb60c1aa492509fa64229f4 unchanged.
No production deployment, orders, broker or provider requests, settings
changes, strategy activation, threshold changes, or trade authority.

## Reproduced
Intel called daily FINRA-total/ADV proxy receipts "qualified prints",
"institutional block watch", "off-exchange %", and added historical prices
and proxy records to its current catalyst fusion. It also summed synthetic
notional/volume across dates. An empty legacy array (including unavailable
scanner context) appeared as a zero current alert count. J+54 established
that the current scanner never furnished required dated ADV.

## Corrected
- Existing /v32/dark_horse GET supports opt-in receipt=true; legacy array
  unchanged. Read up to 201 saved records, inspect at most 200, validate
  ticker/reporting date/clock/finite numeric fields and matching FINRA/ADV
  proxy values. Group by ticker/reporting day; exact repeats deduplicated,
  conflicting versions quarantined. Bounds and exclusions explicit.
- One additional bounded latest-scan storage read, sorted by finished_at;
  validate only latest recorded coverage. Unknown on missing or malformed
  evidence, unavailable when dated ADV missing, stale beyond one hour.
  Do not use an older record as current coverage. On storage coverage read
  failure, history remains visible separately; no extra provider pulls or
  data writes. No count is a census of all trades or live market activity.
- Intel history is clearly dated and not fused as a current signal,
  institutional buying, actual market share, or block trade. No pooled
  synthetic notional/total or incompatible average. History count vs
  current status explicit. Sidebar and desktop share 2-day count semantics,
  Intel labels its 14-day history; empty history never becomes a zero
  current opportunity count. Legacy or malformed receipt stays unknown.
  Stale historical rows visible; no current count inferred. Lower-bound
  sample includes explicit cap/exclusion flags.
- Desktop diagnostics uses parallel bounded reads, no additional provider
  / broker calls. Settings shows saved scope and current coverage.

## Offline verification
Initial baseline: 10 focused backend failures and 2 new frontend failures
(23 existing frontend tests passed). Existing legacy-array display test
updated for correct unknown behavior rather than fabricated aggregates.
Independent zero-fuzz application matched all 271 cumulative paths.
46 focused backend cases passed. 97 focused frontend cases passed before
final replay (4 suites). No trade/strategy authority changed.
Full backend: 4098 passed, 14 skipped, 154 deselected, 126 subtests passed
Full frontend: 751 passed, 41 suites
Build: Production build compiled successfully; static delivery verified 34 hashed assets.
Connectivity: {'scenarios': 144, 'workspaces': 24, 'rendered': 144, 'exceptions': 0, 'missing': 0, 'clicks': 90, 'requests': 2286, 'paths': 115, 'mutations': 0}
Note: not verified on the running VPS. No claim this creates a profitable
edge or cures live latency.

Patch SHA256 8aaee16fd6fcea9e8283ba84a39aca8de1c6655f84637242ac8dabaed9baedfa
blob 264c9631a53a35c48c7b3862054c433d809a739c.
Cumulative ledger SHA256 af04c92bd60c75cbe4ed091fd3c66c0afdb31b39c73146d02ebd2f5f988ad510.
5922a6c7314fa7db026f4db4768bd8abf26726b6 26482a16018d0cd02ba928e4bcc97eb5a8b97d78 backend/services/dark_horse.py
1c7c43741ec1ff45b2090ac1a277d3adac76f681 bde2f3fe8b7b652c6f163feaf73d0eb07778a6b6 backend/server.py
- 183874c487ecfb99711fe1a64574758339a6a4e2 backend/tests/test_dark_horse_display_receipt.py
- 074c3b07e62df0147426cca77f1d3bf934a52dfc frontend/src/components/DarkHorseDisplay.js
- 2b4ab6a826e72a983a1c0eee2ee80a5e3734c257 frontend/src/components/DarkHorseDisplay.test.js
c50e8d09c3cf9a33de2433c21f0dadab12b75003 17060fc7a1d5f6ffcdef8d9bc18402514e81a096 frontend/src/components/IntelPage.jsx
c75df4017c6a68ac585d52cadcf0d21065415a2d 0964c263c3a2209adb8a1592216a4d26f6ab47d8 frontend/src/components/CrtShell.jsx
69067446f33f14f712825a5e131fcd9956e49297 01cda2fe4573f8c8cf6d14cd21c49ea1151df3d5 frontend/src/components/SettingsPage.jsx
35a4597536ca89da9537658315e6e4b7f5c774d5 ab15e3db0582f4f2c613ea5d3bd19524c4446a17 frontend/src/components/FrontendAuditOct12.test.jsx
d5de072c2fdcc308689ab610f2d0e774a5ad08f1 4c1cfe32c585500feed7333f89bc07d1463c43da frontend/src/components/IntelTabDisplayAudit.test.jsx

Verified immutable patch commit: `c81e8aa053a92eecc4d8acee8ccefcfd0a1775f5`.
