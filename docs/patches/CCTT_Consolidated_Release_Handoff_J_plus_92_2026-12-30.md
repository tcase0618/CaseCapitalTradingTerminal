# CCTT J+92 — strategy lane evidence and research scorecards (review only)
Exact J+91 predecessor: [handoff](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/3414878c134448887627cc1d4d6bd992a4c87651/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_91_2026-12-30.md). Apply once on the exact reconstructed predecessor, not directly on main or atop an alternative consolidated patch. The reference main e1912bf355d35ea90cb60c1aa492509fa64229f4 is unchanged. No VPS, live order, settings or strategy promotion.

Patch: [CCTT_Strategy_Lane_Evidence_and_Scorecards_after_DB_Outage_Scan_Scope.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/9ec6eb98e3e60ef2feacf59470657e8e977e87be/docs/patches/CCTT_Strategy_Lane_Evidence_and_Scorecards_after_DB_Outage_Scan_Scope.patch)
- SHA256 789f203e6b86bde0c28599b4a92d9ad08e6dd17d946ae674b9cd40d9fbdfb94e
- blob bce2e8e27e944182b23087c17497c03766df618f, immutable T-Dot 9ec6eb98e3e60ef2feacf59470657e8e977e87be.
- 11 changed paths, cumulative 401 path manifest SHA256 877ee8655206853b2eeb2b032b278662730ecbf000bd7aed912c60f513e54bdb; 868 filtered source paths SHA256 dabe51875c93e570f79a7832f45fa7a03d3879629af71911203288d758f80d57.
- Independent clean application and post-build entire source manifest matched. 4,982 backend passed, 15 skipped, 154 deselected, 126 subtests; 780 frontend tests / 41 suites; optimized production build compiled. No full live scan-to-fill measurements.

## Four concrete defect repairs
| Area | Before → after | Matched offline timing |
|---|---|---|
| Core weekly earnings / Lottery overlay | last ticker-calendar row wins and ambiguous events lend conviction; 84/84 qualified in mixed fixture → 42/84 unambiguous credit, all 84 discoveries retained; 84/84 valid unchanged. Calendar evidence preserved; generic discovery tag unchanged. | valid .696→1.090ms; mixed .710→1.029ms |
| Day2 continuation | historical sequence accepted an old or unsupported source mark as current; 84→42 current Day2 routes, 42 research-only in mixed fixture, 84 Supernova routes and all 84 tickers preserved. All-fresh 84 Day2 unchanged. Reuses fresh Public mark policy already used by Red Green/Serial. No added quote pull. | valid 33.051→41.322ms; mixed 33.444→30.871ms |
| Pharma calendar/event-defined risk | same-day clock incorrectly mapped to 999/30 days, retained countdown wrong; reject missing, future, expired or invalid evidence, preserve measured zero IV. 84 mixed candidates previously all catalyst-call/WATCH; now 36 near-event binary window, 12 valid long horizon, 36 data-block; all 84 rows retained. All-valid unchanged 84. No new provider reads or execution authority. | valid 3.185→2.431ms; mixed 3.011→2.551ms |
| Forward strategy attribution | same-day discovery suppressed subsequent PM capture; merged PM scores copied across lanes and treated as approved independent evidence. Separate origin IDs and population-specific overlap purging; pooled/legacy excluded from calibration, discovery distinguished from single recorded PM lane (not independent qualification). 90 fixture rows previously collapsed to 30, spurious 30-sample approved calibration; now 90 within-population episodes in 3 explicitly overlapping populations, 0 calibration samples. Distinct entry windows separately reported. Frontend hides old calibration and shows G:L/median/score scope. | 2.413→5.452ms |

Measurements are mock processing times, not trading session durations. Additional correctness checks may cost time; do not claim speedup where slower. Forward lab is modeled at next eligible open, not broker fills, and row count is not independent sample count across origins. Historical evidence not reconstructed. No price, score threshold or position-sizing change to chase a desired ratio. No account ledger published.

## Strategy-by-strategy engineering disposition
Full original 19-producer/overlay audit and historical research caveats: [J80 all-strategy audit](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/e02f60099277fff416bf7fa485d34b9b9b8d591c/docs/patches/CCTT_All_Strategy_Upgrade_Audit_and_Options_Lane_Identity_2026-12-30.md). These are code and evidence findings, not measured post-repair P&L. J81–91 exact incremental receipts are chained from the predecessor.
| Lane | Relevant reviewed repair | Still unproven / further work |
|---|---|---|
| Core | independent evidence/receipt and scope repairs; J92 conflicting weekly earnings credit | sourced fundamentals/target quality, true held-out net outcomes |
| Day2 | prior sequence and same-session binding, J92 fresh hold mark | realized 1–2-session expectancy |
| Red Green | reclaim evidence and freshness | actual entry-to-exit intraday outcomes |
| Supernova | float/rotation provenance, fresh route evidence | continuation vs exhaustion, after-cost return |
| Catalyst Runner | event date/novelty, source receipt | distinct fresh catalyst explanatory power |
| Serial Runner | prior runner episode and new evidence | native-horizon net performance |
| Signal Confluence | discovery-only unsupported thesis, no pooling | no standalone edge demonstrated |
| Halt Read | missing != CLEAR | read-only status coverage |
| Dilution Read | source-time/evidence distinction | actual issuance and materiality |
| Options Native | not independent producer; exact lane attribution | no generic strategy edge |
| Tactical Momentum Call | exact lane/direction/receipt | contract-level after-cost fills |
| Breakout Call | exact lane/source/direction | level/retest and actual option returns |
| LEAPS Trend | correct lane, chain/receipt and timing | 30–180-session contract results, roll and IV |
| Event Defined Risk | exact event identity/source, J92 event day count | binary payoff and executable option outcome |
| Squeeze Call | exact option lane and directional evidence | dated short pressure and actual squeeze expectancy |
| Pharma Calendar | adverse evidence and missing data fixed; event scope and J92 clock/price/IV | dated outcomes and runway; no clinical probability claim |
| Pharma Core Overlap | event-linked, research context only | no duplicate thesis |
| Earnings Calendar | source/calendar ambiguity; J92 credit withheld where conflicts | published event/surprise and measured reaction |
| Earnings Core Overlap | same event context, not extra authority | no duplicate thesis |
| SEC Filings | dated source evidence and scope | actual materiality/transaction direction |
Overlays: Dark Horse, X Factor, Max Conviction, Narrative Lock, Squeeze, government/insider/congressional/earnings tags remain evidence/context, not stand-alone buys; independent source and timing changes do not demonstrate a return edge. Early Finding stays research-only. WATCH / STARTER / ACCUMULATE remain decision groups, not strategy labels. Actual historical strategy scorecard remains private; missing independent original inputs prevent honest reconstructed post-fix profitability. Keep discovery broad, test each lane prospectively on original evidence, with costs and held-out dates. 
