# J+42 Macro transport and independent load (review only)

## Exact dependency
Apply after exact J+41, the immutable review `c59ba7dedf3938ae4c81c34bafe5f6530a0bf124`, on the ordered J+37 plus 38–41 stack. Main is e1912bf355d35ea90cb60c1aa492509fa64229f4. Apply this incremental patch once, with zero fuzz. No VPS deployment, native order or settings action.

Patch: CCTT_Macro_Transport_Independent_Load_after_Receipt_Sequence.patch
SHA256: 360b538d2ebdf06cf174dac78f63e712607d15f16cec63edc00f67edd78ea257
Blob: b8408101b024f82c3531888840814c4b6ffa3629
Immutable commit: 870660a7f1f411c3c65be4a3d216e7d671b573d6

## Reproduced defects
Each FRED and World Bank request allocated a separate AsyncClient. On a deterministic mock with 8 regions / 104 indicators, 94 actual provider-call fixtures created 94 clients. Candidate uses one isolated per-overview pool, with per-request timeout retained, drains cancelled child tasks before closing and preserves standalone transport lifecycle. Same 94 request URLs/parameters and identical returned payload except generated_at, verified independently. This is a reduction in client allocation, NOT a measured reduction in provider requests or actual wall-clock latency. Provider contention still possible. No external fetch was made.

Macro page previously awaited both results before publishing either. Controlled mounted-page tests established fast calendar could not render until pending model and vice versa. Each now publishes/fails independently while preserving the existing sync button, timeout, explicit refresh producer, and request abort guard. The prior result is retained on rejected request. Superseded requests cannot overwrite new results. Normal overview GET remains ACTIVE (no reliable existing independent saved producer; no unrequested storage/refresh behavior introduced). Do NOT treat it as passive live read.

## Evidence
* Exact incumbent: three backend transport tests failed, two newly added UI tests failed, one supersession test passed (16/18 UI).
* Candidate and independent clean replay: 21 backend macro tests passing, 18 mounted ResearchDisplay tests passing.
* Full candidate: 3735 backend passed, 14 skipped, 154 deselected, 126 subtests passed. 686 frontend / 40 suites passed. Production build compiled; both static contracts across 34 hashed files.
* Offline end-to-end frontend: 144 scenarios, 24 workspaces, 90 interactions, 2286 GETs / 115 paths; zero missing routes, exceptions, mutations, or unrendered pages.
* Independently reapplied patch with zero fuzz. 252 cumulative changed-path hashes matched both source trees.
* No signal, decision, PM, order, connector configuration, market-hours, or protection logic changed. No measured live speed improvement or deployment claim. Existing active overview and incomplete evidence semantics remain candidates for a separate audit. Release hold unchanged.

## Exact changed blobs (before -> after)
```
59c8b5cfa647cd4bda2d712d369f2c00303d6f6b b95f38ccfc03f8500c7e0e7bd4adc5a965a0c90e backend/services/macro_intel.py
NEW 47a7216e43d5d906b0d928ca82668084c5233d5a backend/tests/test_macro_transport.py
df3860a0b43f663b2fdd81a43878b227a8753011 96a2bf23f0ff4c9c130d832ca5747a38493d453a frontend/src/components/MacroPage.jsx
80bc84e21926fbbfccd0715ccac5fac6ee6b349b d1c7f14e46f2c6ffdffe8e0e7a004b3e3db4befa frontend/src/components/ResearchDisplay.test.jsx
```
