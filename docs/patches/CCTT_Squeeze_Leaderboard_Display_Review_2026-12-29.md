# J+45 squeeze leaderboard and scanner display — offline review (2026-12-29)

## Dependency and application
Apply once, zero fuzz after exact J+44 (review 6555e7017ceb5094f7abaa8ab25d4e601acbe45d). Main e1912bf355d35ea90cb60c1aa492509fa64229f4. No production, broker, settings or order changes.

Patch CCTT_Squeeze_Leaderboard_Display_after_Squeeze_Evidence.patch
SHA256 4281df065a2407dd2624fa96ef9e6fabff94b805411ccdfe6890c4ed996cd8e7
Blob 54224ff3b8cd3c2fd6fb4788e859f6ceeccb628e
Immutable commit 7bc5eb87cb76028da351b49c623fd6799a910ba5

## Reproduction and repair
- Saved leaderboard accepted malformed/out-of-range/nonfinite score values, invalid receipt shapes, and metadata that could break JSON serialization. A mixed response could fail the entire panel. An explicit unknown score of zero also appeared as measured zero in Core, specialist and company views, and an all-unknown result could be selected as Squeeze Watch.
- One bounded saved read, no fresh provider calls or persistence. Require a finite JSON numeric score within 0–100 and a known status or explicitly marked legacy/unverified. Exclude malformed and unavailable scores, keep real zero and valid rank order, sanitize malformed metadata without fabricating a number. Invalid rows do not affect the remaining ranking. A missing/non-list receipt provides no rankable saved rows; it is not proof of an empty market.
- Shared display guard on both Core score locations, both specialist score locations, Squeeze Watch, leaderboard rows and company profile. Render unknown as UNKNOWN, partial score as PARTIAL, historical scores without evidence receipt as UNVERIFIED. Keep candidate rows; no selection/threshold/scoring formula or trading behavior changes. Empty panel says no rankable saved scores; refresh failure labels retained values potentially outdated. No new API requests.
- Baseline exact J+44 with added tests: 17 failed, 77 passed backend; 11 failed, 64 passed UI. Candidate and independently replayed test suites: 94 backend and 75 UI passed on each; seven changed paths and 256 cumulative paths independently hash verified. Full backend: 3,862 passed, 14 skipped, 154 deselected, 126 subtests. Frontend: 704 passed across 40 suites; production build compiled; static verification 34 hashed files. 144 page scenarios / 24 pages / 90 interactions / 2,286 mock GETs / 115 paths; zero missing routes, exceptions or mutations. All tests offline; no evidence of live rate or performance changes. Existing display outage, native Windows rerun, actual VPS source/disk and exit coverage remain separate release prerequisites.

## Exact before/after source blobs
```
8d1249decf1426a4c414ef42bcbb6ddd8f906b21 9ae99454fae6167bbbd7cb1579aeeead4b889ed9 backend/services/squeeze.py
013458322f6cba0a92cdfb38258b1e12cbcc15d5 f8d3ffe2eb4ea5f45115e63f60cdd43031805a5f backend/tests/test_squeeze_evidence.py
585615d03c95c75a62b8ae3f2813d93c622f7de8 5b1615bf425de6684c21d16cd3a6dbc7b4f80404 frontend/src/components/Dashboard.jsx
0c74d4fc3804dc8886d94197fbe6952e8e0bf8ec a1d62d0fcc38e08880127cff381e911062dc008d frontend/src/components/TickerPage.jsx
0000000000000000000000000000000000000000 3f7181aa0e9692c01efdc6a026d2a174a48149cf frontend/src/components/SqueezeEvidence.js
e9f53a12a78832c94c096e501a2fab9700527704 69434fed490303ad1a5d0283e2339ff5338e719d frontend/src/components/ScannerDisplay.test.jsx
9569dd851ab87d1d178e3c618706c2057194ed5f f3b93c3bb44372807ee3503dad77a812f3d7e2bc frontend/src/components/TickerDisplay.test.jsx
```
