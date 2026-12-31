# CCTT J+122 — Posted ownership and IV data integrity
Exact J121 combined review. Two independently tested repairs: bounded equity ownership sample proof and malformed Boolean IV/spot/strike source normalization (local candidate J123-iv-bool, intentionally bundled into J122 for independent full integration). No live provider, strategy threshold, order, accounting producer or deployment changes.
# J122: retained posted-equity owner cap must not certify claims

Exact J121 filtered source SHA256 2acb996cceff71c0a5e814ac925bc1f5d79ed59ba25a1bdbe8f7391b97725a65 independently checked. Four-file isolated candidate, clean apply check. No live data/account/order/provider/VPS or push.

## Defect
Both /api/performance/summary and /api/performance/audit read bounded tf_trades windows (5,000 and 2,000, plus sentinel). Existing _posted_candidates validates buy/sell claim uniqueness against returned rows; _summarize_posted accepted the capped result as measured posted returns/cash despite possible duplicate ownership beyond cap. J117 independent Loss-Leak already refuses capped ownership; J122 corrects these older passive reporting surfaces, not active accounting.

Exact baseline/candidate actual ASGI (synthetic retained DB transport) use 5,001 rows preordered newest to oldest; an older duplicate claimant has same buy and sell posting IDs as first retained closed row yet falls outside both caps. Second scenario adds another visible shared claim. Rows remain unchanged. Baseline and candidate source endpoints are actual separately loaded code, not hand-written summaries.

| Scenario | Summary observed closed (old→new) | Summary/audit measured rows (old→new) | Sample net cash old→new | Extra receipt reads across both |
|---|---:|---:|---:|---:|
| Hidden owner beyond cap | 1→1 | 1→unknown | 1→unknown | 0→0 |
| Hidden owner + observed shared claim | 2→2 | 0→unknown | unknown→unknown | 4→0 |
| Uncapped unique valid | 1→1 | 1→1 | 1→1 | 0→0 |
| Uncapped shared FIFO supported | 2→2 | 2→2 | 3→3 | 4→4 |
| Uncapped observed empty | 0→0 | 0→0 | unknown→unknown | 0→0 |
| Uncapped actual conflicting buy owners | 2→2 | 0→0 | unknown→unknown | 0→0 |

Uncapped four fixtures: both endpoint realized summary payloads exactly equal after removing one additive owner_coverage_status field (8 exact comparisons). No actual cash currency or portfolio return inferred. Capped summary raw 5,000 records, audit raw 2,000, observed closed/shared counts remain; omitted row(s) cause claim coverage unknown. Numeric W/L/flat/distribution, measured count, shared verified/excluded, account basis and sample sums withheld, not set to zero. owner_coverage_status/CAPPED_UNVERIFIED, shared_sell_receipt_status/OWNER_WINDOW_CAPPED explicit; uncapped RETAINED_WINDOW_NOT_CAPPED describes local window only. Audit adds equivalent equity_owner_coverage_status. No additional provider/DB reads; skips redundant lot+posting read per capped endpoint when ownership cannot be resolved. Other broker/options/data, strategy, scoring, execution and accounting reconciliation unaffected. Options gross-pair cap is separate follow-up, not repaired here.

51 focused tests passed in 4.64s (7 new +44 existing, including J117 Loss-Leak, unchanged positive/shared tests and old cap-specific assertion deliberately strengthened). 6 framework warnings. Actual raw synthetic fixture JSON baseline and candidate provided FE collaborator. No timing benchmark requested; exact read counts only.
# J122 frontend — retained posted-trade ownership coverage

Exact source: J121-verified.4940mcpv. Only frontend Performance posted-closed-trade card, mounted tests, and producer fixture added. No live/provider calls, backend authority or order controls changed. Audit endpoint has no mounted frontend consumer (routes manifest only); independent Loss-Leak card already gates capped ownership and remains unchanged.

## Reproduced
Existing card admitted raw `proof.trades` from the summary receipt without checking `truncated` or ownership provenance. Actual mounted baseline: 4/5 added regressions failed; 37 passes / 41 total. A capped legacy record displayed its positive closed return and win; new capped null response had no explicit owner-scope warning; contradictory CAPPED_UNVERIFIED/false and malformed count string/missing cap still displayed measured outcomes. Uncapped valid presentation worked.

## Correction
Require exact saved Public posted-closed-row basis, typed bounded total/closed count, explicit uncapped false and matching additive owner status (legacy explicit false retained), single-account basis, coherent measured count and W/L/flat distribution. Any true cap, explicit CAPPED_UNVERIFIED, OWNER_WINDOW_CAPPED, or contradictory/malformed ownership fails closed for measured counts and results; raw total/closed/shared-claim count remains separately labeled only if typed and internally consistent. Unknown is em dash, not zero. Capped warning explains ownership/duplicate claims outside the retained window and that cash/return/W:L are withheld. No new calls, controls, policy, scoring, or mutation. Prior read failure explicitly labels retained card as potentially outdated.

## Verification
49/49 actual mounted PerformanceDisplay tests pass (36 incumbent + 13 new). Eight tests use exact unmodified full summary response extracted from actual synthetic producer fixtures, including old capped, old capped shared, new capped, new capped shared, valid unique, valid shared, retained empty, conflicting claims. Raw 5000 owner records remains visible; previous 1 measured with +10.0% and 1/0/0 becomes — / 1, —, — even for the old unsafe server payload. New capped shared retains 2 closed without measured evidence. Exact valid unique/shared still show +10.0%, 1/0/0 or 2/0/0 respectively. Valid empty retains 0/0 and unavailable mean/W:L as before; duplicate conflict retains 0/2. Nine default GETs exact, zero POSTs. Parent backend independently verified 51 tests. Baseline and candidate logs J122-performance-ui-baseline.log/J122-performance-ui-candidate.log. Scope correctness only, no speed claim; no live scanner timings measured.

Fixture sources: J122-posted-ownership-BE-baseline-synthetic-responses.json SHA256 91e7fff3fe9b2edcb4de93d207b4c7195be3dd0ffbb6739a64bf150cfbf37442, candidate SHA256 36687d389db5b374e01e82a421c72d83cefc12039698c513c929ffe6957b969d. Exact source patch application check passed. Patch SHA256 c3e491d9f3ed1f58dda3db35461ad1918ae09e4b97ddd9dabbfee74e44adbdb6.
# J123 isolated IV/underlying/strike binary truth repair (exact J121)
Source exact J121 J121-verified-dir.txt; source manifest SHA256 48f9b800001628d68c3f16f6235fdf4c910b1fa2bf63b0761ada807a091b0518. Original iv_history.py SHA256 500cfe1a34da1ea92c67ce7b3b268df43dae8e35ae4fe96939f3819585c8c8e8; options_engine.py 36c5fe887aa5f9cf73b921c4bfb3efc7879b30f67f4c9f5a28eed385bc8559f6. Patch J123-iv-bool.patch SHA256 49d136210ab6a2aa97ba2af75a750de34a5645582c7ecbbd1af7982632fed321; git apply --check exact J121 passes. 3 files.

## Concrete defects
- `float(True)==1.0` and NumPy/pandas bool_ were accepted as positive current or retained historical IV and absolute IV label; malformed earlier same-day source could displace actual comparable measurement. `False` already invalid.
- Direct observe_atm_iv accepted boolean IV/spot/strike and reached independent historical price read and retained-store insert/read. Boolean market close could be included in realized volatility price window. Boolean current IV fabricated IV-minus-RV spread rather than preserving independent valid RV only.
- Actual options engine normalization erased raw bool before historical rank. Synthetic Alpaca/Public chain raw IV True became 1.0 and could be selected as ATM (even when a second valid numeric-string candidate was present). Public raw numeric strike True became share/strike $1; Alpaca strike is parsed from OCC identity, not raw numeric field. Boolean spot hint became $1, suppressing normal underlying lookup; raw Alpaca trade p=True and Public quote lastPrice=True likewise fabricated $1.

## Narrow correction
Exclude Python bool and NumPy bool_ only in _positive. Add dedicated _iv_measurement_float wrapper for underlying price/spot, IV and strike ingress, and historical ATM candidate selection before closest-strike sorting. Preserve existing non-boolean numeric conversion, aliases, threshold math, strategy/selectors, OI/volume/count/flow, option contract identities, quote/order policy, and no new data reads. Raw bad-IV contract remains in chain with existing nonpositive unknown sentinel (0.0), while actual valid alternative remains eligible and rank observation stored with numeric .4. Invalid strike follows existing skip path; invalid spot falls back to normal actual source path, and unknown if source is also invalid. Direct invalid observed IV/strike/spot makes zero price/store calls. Existing raw invalid history rows not mutated. No live/provider/broker/account calls in verification; actual adapters run with fully synthetic mocks. No deployment, scoring, thresholds, buy/sell changes or broker authority.

## Verification
Controlled pytest plugin with ENABLE_TRADE_EXECUTION=false and exact isolated J121 backend. Baseline 16 of 19 newly parameterized cases failed, 2 already pass, 1 skipped (Alpaca does not accept raw numeric strike, OCC identity supplies it). Candidate entire relevant test_iv_history.py 142 passed, 1 deliberate skip; all 18 applicable new cases passed and 124 original tests passed. Valid numeric strings, unaffected original IV percentile/rank and RV tests, both source adapters, and unchanged pandas frame tested. Baseline/candidate logs J123-iv-bool-baseline.log and J123-iv-bool-candidate.log. No scan latency benchmark: correctness patch, no speed claim, no measured live edge.

## Independent integration
10 changed files; patch SHA256 e1384b94e79a1e42bbb7ac46963e4dfa5d27f258339dfdd2eae7914c20f59985, Git blob a99def3beb80864fffd8ddc01cfa999a703fe27e; cumulative558 paths SHA256 6f73f010fb5078cf8add0e16da8161708ac8e99ad7fc9322b6dfc2ade6d8312d; filtered1000 SHA256 9c5ea9e36d3886f8c6a50ed13b95c525c8ad4c8b3b5d4a67d912114131350c7b. Full regression/build pending. No real account or actual purchase timing inference.

Full independent integration: 5,755 backend,16 skipped (one new Alpaca inapplicable bool strike),154 deselected,128 subtests; 1,200 frontend across71 suites; optimized CI build passed. Exact1000 filtered unchanged. No real account or live speed claim.
