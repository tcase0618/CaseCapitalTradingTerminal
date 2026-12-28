# CCTT J+30 — News Intel issuer attribution
## Live evidence (read only)
December 28, 2026, 14:46–14:47 ET, connected signed-in terminal. Existing Early Finding page displayed "Scan unavailable · status unknown" with age basis December 25. The active news tape visibly mapped football stories about Jordan Love to LOVE, a Dolphins recap to ASAN, Broadcom to CSIQ, and generic AI articles to AI. The source checkpoint reported December 24 is not independently confirmed as the running VPS SHA; the display used main.19794c53.js. No page reload, order, setting, or deployment was performed. Browser did not expose safe request interception or actual resource timing; complete live navigation remains pending.

## Reproduced cause and repair
`news_intel._ticker_terms` previously treated 'stock' as a stand-alone OR branch; `_map_tickers` blindly accepted the feed hint and upper-cased generic words; discovery extracted arbitrary parenthesized uppercase strings. This gives irrelevant articles the 18-point mapped-news bonus. The patch constrains the query; maps active-universe articles only with explicit cashtag/exchange ticker or bounded distinctive issuer-name evidence; discovery requires explicit symbols, excludes existing stoplist/active names and retains unmapped market stories under the existing news rules. A search hit alone is never evidence. Exact match proves mention, **not** a catalyst, verified listing, or direction. Cached pre-repair receipts are not served as verified hits, and historical records are preserved; the existing producer refreshes the legacy cache once. Separate investigation needed into passive display GET (cold cache currently triggers provider fan-out) and other consumers (Pharma aliases, Case Court legacy data). No strategy thresholds, order handling, or execution authority changes.

## Tests and integration
24 initial direct regression cases; two cache provenance cases added. Unmodified predecessor: 23 failed / 3 passed; exact repair and independent zero-fuzz replay: 26 passed. The 10 observed-pattern negative fixtures all reject attribution; all 8 positive exact issuer or explicit ticker cases retain intended mapping. Synthetic fixtures, not a measured live precision/recall rate. Full backend: 3,634 passed, 14 skipped, 154 deselected, 126 subtests passed. Entire prior 226-path ledger verified; 228 resulting paths match independent replay.
Apply after exact J+29 PM parallel-evidence patch, not to main or live VPS without release review.

Patch: CCTT_News_Intel_Issuer_Attribution_after_PM_Parallel.patch
SHA-256: b783e9e60bd6a3db0b8139a67c8eac3493dac9ad2cf03edb3ff598a4f2043f7e
Patch Git blob: f4a8896b01592c32636c2599b5b16215467f1298

| Path | Before | After |
|---|---|---|
| backend/services/news_intel.py | dbfe2fa5dd739263f8be8602ae281045e9b85572 | cab8347bda5ddc5be1f55e3e37903039958c21a8 |
| backend/tests/test_news_attribution.py | new | cf13dbff543d7b48b0efc6e095702a6eed688c38 |

Live deployments and securities orders are outside this review. Frontend code unchanged; J+28 frontend tests and build remain the prior result, not a new live test.
