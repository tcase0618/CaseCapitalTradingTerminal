# J+46 scanner quote receipt evidence — offline review (December 29, 2026)

## Exact dependency

Start from [independently reconstructed J+45](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/bc1a80cb267b30c08dc0d8f2acc96336790eb136/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_45_2026-12-29.md), blob a7aded908302f659e19f6f79a807bc3b1ad5fffe, main e1912bf355d35ea90cb60c1aa492509fa64229f4. Apply once, zero fuzz.

Patch CCTT_Scanner_Price_Evidence_after_Squeeze_Display.patch
SHA256 3fbbda479b515c5de5d07fed2f3af3fdc67b4453502ba0917b9f5561f2f98ced
Blob a87d75834d8a96459821fddfd5d71b8a47f37acb
Immutable commit 2cf6f93b043369ef0ec340b361294c0b18752062

## Reproduction and repair

- A boolean Public quote could be treated as a $1 current price. Nonfinite/negative Alpaca values could preempt valid fallback prices; direct provider parsers accepted several malformed prices. A price-only Finnhub fallback invented a provider timestamp from local request time, marked age zero and fresh. A timestamp without timezone or one beyond the existing two-second future skew could also appear current or zero-age. The batch boundary could cache invalid or cross-ticker results. These are controlled offline reproductions, not a diagnosis of a real order or loss.
- Accept finite positive numeric marks and decimal strings; reject bool/invalid values; preserve existing valid-source order, freshness budgets and valid stale diagnostic marks; recompute age from zoned timestamps and never invent provider time. Price-only Finnhub remains usable research price but has unknown age, no confirmed freshness or execution eligibility; explicit freshness-budget callers remain unchanged. Invalid identity/price and positive freshness without a price do not enter the cache. No provider call is added. The existing Public execution gateway and order/position risk safeguards are untouched. This is not a demonstrated profit improvement.
- Exact J+45 baseline with added tests: 45 failed, 47 passed. Candidate/replay 136 affected tests each passed, including original quote precedence, stale fallback, grouped requests and discovery evidence. Full backend 3,928 passed, 14 skipped, 154 deselected, 126 subtests. All 274 non-generated frontend files identical to J+45 (704 frontend tests and build previously independently verified; frontend not rerun for backend-only repair). Cumulative 257 exact changed path hashes match independently reconstructed candidate/replay. No actual provider requests or order submissions in fault tests; no VPS/main/settings/restart changes.

## Exact before/after source blobs
```
e8d6a3d6d64e1c12d74c5f938cbdc907f3ace51c 74a6b29d383e006cd0aa7d0113d754cd82604217 backend/services/pricer.py
e020e35997b77018e922465310f8ed65de696c81 3b1a8650ebc0fb36129c04067f1a1da877f90e4e backend/tests/test_pricer_discovery_fallback.py
```
