# J+43 Macro evidence integrity — review only (2026-12-29)

## Exact application
After J+42 on the previously verified J+37 and J+38–42 ordered stack. J+42 documentation commit bff13ed06e9e7bde007d2deb8778cbed1abe8937. Main e1912bf355d35ea90cb60c1aa492509fa64229f4. Apply once, zero fuzz; no production action.

Patch CCTT_Macro_Evidence_Integrity_after_Macro_Transport.patch
SHA256 0aa25174afc1388b2858e661bb17d829689bbd5e08dd568355a8530ebc2bae18
Blob 2e71a22145761b0e47e0502f5933c1a6b75c8617
Immutable commit 7cc945c3130ea648c952be828f231dee74a3c3c6

## Reproduced issues
1. Provider rows with booleans, NaN, infinity, malformed/future observation dates, absent source, or invalid previous periods produced purportedly usable numeric/fresh data. A delta could overflow and break JSON. Reject malformed/ambiguous input, sort verified observations, quarantine conflicting same-period observations, preserve valid zero and negative values, require chronological bound prior. Preserve existing direct legitimate score calculation. FRED and World Bank alternative providers can supply valid observations if initial candidate is invalid.
2. Derived Case proxies inherited the newest date of unrelated inputs; stale or recursively generated rows could become fresh. Only valid fresh/watch non-Case-derived inputs now participate, use oldest of the actually used source periods, preserve exact input source and period in receipts, show input dates. Existing proxy mathematical formulas are unchanged; reduced derived coverage is honest rather than an independent data gap filled by a chain.
3. All provider responses failing yielded ok=true, a neutral score of 46 for all 8 regions and a green AVAILABLE label. Now status unavailable, unknown score (null), all 104 rows missing. Partial coverage explicit. The actual mounted page differentiates AVAILABLE/PARTIAL/UNAVAILABLE/RETAINED, preserves last usable model on outage, identifies retained evidence and prior timestamp, allows independent calendar display. Contradictory or malformed success does not become a cold retained model.

## Verification
Baseline exact J+42 30 failing / 3 passing backend fault checks; 6 UI failures / 18 preexisting passes.
Candidate and independent replay: 54 macro backend tests, 24 mounted ResearchDisplay tests pass.
Full candidate 3,768 backend passed, 14 skipped, 154 deselected, 126 subtests passed; 692 frontend tests / 40 suites, production build compiled and 34 static hashed files verified. 144 scenarios / 24 workspaces / 90 interactions / 2,286 GETs on 115 paths, zero unexpected mutations, missing routes, render crashes or unrendered pages. 253 cumulative path identities verified independently.
All provider calls mocked. Macro service production consumer is the display endpoint, not PM or execution. No orders, trading logic, provider credentials/settings, new writes, or active live requests. Active GET /macro/overview still not a passive production read. Actual live latency, provider coverage, causality, trading edge unverified. Annual periods are not publication timestamps; no point-in-time backtest or change to existing FRED transform methodology. Full outage yields unknown (not a bearish signal). The partial score still uses the original valid-row formula; no new financial recommendation.

## Changed path blobs
```
b95f38ccfc03f8500c7e0e7bd4adc5a965a0c90e 3bd1d7a44edc3a4a88316fd3d1bb9b6759b53b63 backend/services/macro_intel.py
NEW 70146ee08e5136bdc771e3e657592b9a465bf262 backend/tests/test_macro_evidence.py
96a2bf23f0ff4c9c130d832ca5747a38493d453a a156677d015c082303bf56dc2015d6de286fc259 frontend/src/components/MacroPage.jsx
d1c7f14e46f2c6ffdffe8e0e7a004b3e3db4befa 39fa79ddabf266952c1ee3e308cd3f598233c3a4 frontend/src/components/ResearchDisplay.test.jsx
```
