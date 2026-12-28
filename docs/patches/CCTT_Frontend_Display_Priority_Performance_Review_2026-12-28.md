# Frontend critical display scheduling performance — J+28 (Dec 28 2026)

Review-only after [J+27 static delivery](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/42065ee1d3f1bddecee876b5200bf3d4493033dc/docs/patches/CCTT_Frontend_Static_Delivery_Performance_Review_2026-12-28.md). J+27 contains a Git binary patch and must be applied with git apply --binary, not POSIX patch. J+28 is ordinary text. No backend, order authority, scoring or polling interval change.

## Reproduced and measured
Existing four-slot display scheduler prioritized only *queued* work. Four already-started decorative endpoints could occupy every slot before a visible panel arrived. Test fixture: four slow decorative requests (3 seconds each) and one critical read (100 ms service time). Same virtual-clock workload on both exact trees:
- Before: four decorative requests started, visible read started after 3,000 ms, first visible receipt at **3,100 ms**.
- After: two decorative reads started, visible read started immediately, first visible receipt at **100 ms**.
- 31× faster first receipt in this controlled contention case, a 96.77% reduction. This is a mock fixture measurement, not live latency, overall page speed or trade execution speed.

## Repair
Maximum total logical display-read concurrency stays 4; decorative priority (<0) uses at most 2. Foreground work may use all 4. Queue uses priority/FIFO and aged negative-priority reads can take an open slot after 12 seconds to avoid starvation. Coalesced foreground consumers promote queued background requests rather than issuing duplicate GETs. Global refresh retains decorative priority instead of promoting every endpoint. Preserve same endpoint set, cadence, backoff, session identity, abort handling and last-good data status. No real route or broker contact during tests.

## Verification
5 added regression cases: 5 failed on exact predecessor, all pass after repair (slow decoration, queued promotion, all background drain, aging, global refresh). 611/611 frontend tests 35 suites, production build compiled, static delivery contract still passes. All 24 workspace fixture sweep: 144/144 scenarios, 90 tab interactions, 2,286 synthetic GETs/115 registered paths, zero missing/ambiguous tab controls, unexpected mutations or render crashes. Independent zero-fuzz replay verifies 225 paths. Backend unchanged after J+25 (3,596 backend passed previously); no live browser/VPS/actual provider timing verified. Zenbook offline, no production changes.

[Exact patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/e8131fa4a1c9fa19f1b3e4dd6cc1b1f69da4ec7b/docs/patches/CCTT_Frontend_Display_Priority_after_Static_Delivery.patch)
- SHA256 6160d49c41d2aa3e9ed0af218b8ce63e68e1a8d4e0e7570d38e30b5123691115
- Git blob 0dcd47d4b2c4022fbdcfbc02d37137e7760b6aaa
- frontend/src/hooks/useDisplayResource.js 3e928e6f8af4bc1a6ffe1c415954182ea6489e89
- frontend/src/hooks/useDisplayResource.test.js f6444b06739e853e1d28461b689b7b5b23d5fb09

## Next
Benchmark backend read-only data and decision preparation. PM account context and market-regime evidence currently awaited serially; evaluate whether safe independent fetches can overlap with identical evidence/fallbacks and bounded parallelism. Do not alter order submissions, safety checks, risk sizing or authority. Separately recheck actual live frontend timings when the user's already authorized workstation session reconnects.
