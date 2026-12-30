# CCTT J+109 — Learning conditional chart loading and SEC filing integrity
Review-only exact J108 consolidation. No new dependencies, live provider/broker calls, settings, order or trading authority changes, production deployment or main merge.
# J109 Learning history conditional chart split (review candidate)

Exact J107 Learning page had a static Recharts import even if history pending, empty, unavailable or malformed. Four route-heavy charts share a ~106 KiB gzip vendor chunk. The J105 dependency audit recommended testing the narrow Learning case first because useful summary/evidence is independent of the chart.

## Implementation / preserved behavior
- Existing Learning parent keeps all five `useDisplayResource` endpoints, periods, `weightHistory` normalization, retained evidence warning, proposal/status/selection logic and action controls intact. No data retrieval or trade authority changes.
- Recharts chart-only component extracted and rendered by a small Suspense slot only when validated `historyChart.data.length>0`. Local dynamic import remains load-once via React.lazy. Original chart subtree exactly matches extracted JSX modulo local prop aliases/indentation; color stroke list identical. Original 320px fixed chart wrapper, width and margin unchanged. Fallback reserves that area and gives explicit accessible pending label. Import/render failure caught by a local ErrorBoundary, preserving cards, counts, warnings, selection and controls; reload-to-retry message rather than false zero/missing history or endless automatic retries. No prefetch of heavy chart chunk for an empty page. Valid-history chart load now follows receipt availability, an intentional extra dependency boundary; actual time to chart complete is unmeasured.
- None of API calls/auth/order/strategy/PM runtime changed; no new package, Vite migration, install, live provider, user browser, deployment or push.

## Verification
- Exact J107 apply check clean. Focused mounted tests exercise actual `LearningPage` with local `useDisplayResource` mock, not a production credential/session. Empty, unavailable and malformed history never invoke module loader; valid-history delayed loader invoked once; useful data cards and run/reset controls remain while pending; 320px reservation; resolved chart receives all validated fixture time series, axis formatting and original selection behavior. Rejected chunk import preserved the original retained receipt count, controls and cards; explicit unavailable status, zero POSTs.
- Seven suites 39/39 passed (new mounted Learning/failed import, incumbent Learning/clock/filter/strategy evidence). Exact baseline J107 full frontend 949/949 passed before change. Baseline issue established by actual original static import and emitted route loader; no artificial correctness defect claimed.

## Exact compiled-output comparison (gzip level 5, not browser latency)
Both exact baseline J107 and candidate built successfully with current installed dependencies; package.json and lock byte-identical. Comparator reads webpack's emitted route-loader expressions, JS bytes and source maps. It asserts Recharts startup dependency is present before, absent after, and mapped actual chart-component plus vendor chunks load through the emitted lazy import. All 24 route dependencies compared.

| Measure | J107 | J109 candidate | Difference |
|---|---:|---:|---:|
| Learning initial raw route dependency bytes | 435,577 | 25,784 | -409,793 |
| Learning initial compressed route dependency bytes | 120,651 | 7,830 | -112,821 (93.5%) |
| Learning cold shell + route compressed bytes (JS/CSS only) | 289,146 | 176,335 | -112,811 (39.0%) |
| Learning complete nonempty-chart dependency bytes | 120,651 | 121,357 | +706 (0.59%) |
| Entrypoint compressed bytes | 168,495 | 168,505 | +10 |
| Other 23 routes' compressed incremental dependency bytes | unchanged | unchanged | 0 each |

Before Learning executes loader chunks `989/214/85` (including shared Recharts); after it executes only `942`. On nonempty history, actual nested chart loader fetches `989/214/407`. If chart vendor was already cached by a prior route, transfer reduction differs; saved bytes refer to cold route dependency set, not guaranteed wire/network savings. Nonempty charts move heavy dependencies behind data availability and incur one additional dependency boundary; chart completion now totals four chunks vs three, which might affect full chart time. Browser fixture timing with physical Chromium unavailable in earlier audit. No human time-saving or scanner/order speed claim. Existing APIs/requests unchanged and no live/desktop render verification.

Artifacts: `J109-learning-chart.patch` (SHA256 `6821bda616522a01399e26ebaa7f8d8c90f2d6a027cdd305f517068332a95951`), `J109-learning-chart-compare.py`, `J109-learning-chart-compare.json` (SHA256 `13722245bf1bc68fb9eb0575345a405415a81ec6f3a7e4a303366bbcd326e87c`), focused/build/compare logs. Recommend integration as narrow static byte improvement with explicit fallback; keep live browser acceptance separate and assess chart-complete UX on valid history before expanding to other routes.
# J109 SEC Filings route — offline frontend review
Base: exact independently reconstructed J108 pointer, filtered manifest e22148cec2a4ad02c1d62443b44a058c0a47c4974658220ea623600298238218. Candidate is an isolated copy, no source or provider requests outside mocked component tests.

## Reproduced defects and changes
- Battle-card HTTP response was cached by requested ticker even when response named a different issuer. Row selection changed without canceling the pending request, so a late response could attach to a later A–B–A visit, and cached content had no session or row-visit boundary. Now selected-index/visit, filter/data identity and auth session scope, cancellation and exact top/nested ticker guard; valid neighboring rows in a partial history retained; errors retryable. No automatic card fetches; the existing explicit card button still sends one GET. Returning to a row requires an explicit current-visit click, not a silent stale cache attachment.
- React crashed on raw issuer/title/score and history, risk, entity or nested fields. Typed projection guards direct rendering and numeric/text conversions, marks partial, retains valid neighbors; non-string URL is not clickable. Invalid issuer identity excluded. No new score or trading qualification.
- Nested wrong issuer or string boolean cluster could render as checked evidence; typed nested ticker and boolean only, validated historical reaction rows and aggregate complete/win/loss/mean reconciliation. Exact valid +5% and 1:0 preserved. Invalid/missing acceptance clock remains unknown; retained company snapshots are CACHED/SNAPSHOT, not LIVE. Scope is retained observations only; no issuer-body, completeness or execution authority inferred.
- HTTP 200 EDGAR poll ok:false was treated as success and triggered refresh. Explicit false now fails; confirmed success refresh uses existing mutation-aware resource method when available. No new action, request route, order path, provider call, or authority change. Tests only mock explicit click.
- Partial/outage aggregate values no longer appear as verified zeros. Retained rows and valid unique observations remain visible, explicit unknown/partial.

## Verification
Actual mounted SECPage and shared existing Earnings/Audit suite: 38/38 passed; nine added SEC tests. Initial exact-source six regression baseline failed six of six; final expanded baseline 9/9 failed, log separately retained. Test command: CI=true npm test -- --watchAll=false --runInBand --runTestsByPath src/components/SecEarningsAuditOwnedDisplay.test.jsx (J109-sec-focused-final.log).
Valid historical fixture retains +5.00%, W/L1/0, exactly one explicit card GET, and cached issuer label. Valid source rows not suppressed to improve statistics. No synthetic timing claim: correctness-only, host running integrated suites. Actual browser/provider/VPS availability and full SEC population unverified. No live reads/writes, orders, settings, or deployment.

## Integration
8 source/test files changed; patch SHA256 2f8ec9f0349044441a28e732ec71620c7804a1ac762be1be644d8cbbc91e14c1, Git blob 3281e0fa7c4f9bb7ff6fdf831a961f6900ac822e. Cumulative 479-file blob manifest SHA256 c7383b50987d9859c8385ab9c8a96fbfdcffcc3330bac247e3f4b41543dcf722; 928 filtered SHA256 9d7bbd33005e00a721900765daf6032b3fdf1fbb720f6fd1b1bd2be782b140b3. Clean independent exact reconstruction. Integrated emitted-byte comparison and full suite pending.

## Full integrated results and byte reproduction
5,591 backend passed, 15 skipped, 154 deselected, 128 subtests; 977 frontend tests passed across 51 suites; optimized build passed. Source manifest exact 928 unchanged.
Re-ran emitted webpack dependency comparator from exact J108 build to exact integrated J109 build. Learning route compressed120,651→7,830 bytes; raw435,577→25,784. Initial shell and route combined compressed289,153→176,342 bytes (-112,811, ~39.0%); complete nonempty-history incremental dependency120,651→121,357 (+706). Entry shell168,502→168,512 (+10). All other 22 route increments exactly unchanged; SEC increases1,728 bytes from independent integrity correction. Comparator output SHA256 aaabf9281b306c23268da10528b0fc4221eff2d9cba1741f22b3d4ffdb7a0e9a. Learning no longer imports Recharts on cold initial route; deferred import validated. No actual browser/network/paint time claim; completed-chart extra dependency may affect valid-history latency. No live VPS deployment.

Immutable review patch commit `718aa5cf63f872608f59d27bbe0f276586d579d6`. [Review patch](./CCTT_Learning_Chart_and_SEC_Integrity.patch). No live deployment authorized or attempted.
