# CCTT frontend audit — exact J102 offline baseline

**Status: verified fixture connectivity, incomplete real-provider and operator verification.** No live requests, orders, commands, deployment or configuration changes. The source baseline is J102 filtered manifest SHA-256 `e0a639e9b4d17ce73407e943a5d406a9a5aeafdf6d5ab958d9f12d92b62f1c2a`.

## Evidence summary

- 24 registered routes, 23 left-sidebar entries, one conditional ticker route, two redirects and wildcard fallback. 161 parsed JS/JSX modules (114 non-test, 47 test), 65 statically reachable. 287 frontend files enumerated and hashed, including legacy/native/build assets.
- 356 syntactic component declarations, 346 controls (181 button tags), 211 network/hook/config call sites, 160 registered route-specific static matches. These are syntactic inventory counts, not proof of runtime coverage.
- Integrated baseline: 5,518 backend tests, 849 frontend tests across 47 suites, production web build passed.
- Dedicated observed connectivity audit: 145/145 tests, 144 route scenarios (24 × 2 viewport widths × 3 response modes), 2,286 mocked GETs, 115 distinct registered endpoint paths and 127 distinct URLs. 90 passive fixture subtab clicks. Zero route render exceptions, missing expected named controls, unexpected mutations or unregistered GETs. One separate mocked Command Center soft-failed launch test.
- JSDOM width fixtures are not physical responsive/browser layout proof. Arbitrary malformed/nested data, individual interactive commands, current provider/account permissions, native desktop bridge, actual latency and VPS deployment require separate targeted checks. No claim of 10× acceleration.

## Route-by-route working matrix

| Route | Tab | Owned source LOC | Static controls | Observed GET paths | Fixture tabs clicked | Direct focused suites |
|---|---|---:|---:|---:|---|---|
| / | Command Center | 1550 | 22 | 22 | — | components/CommandCenterLayout.test.jsx; components/Workbench.test.jsx |
| /scanner | Scanner | 2062 | 19 | 20 | — | components/ScannerDisplay.test.jsx |
| /early-finding | Early Finding | 206 | 6 | 10 | — | components/EarlyFindingHistory.test.js; components/EarlyFindingPage.test.js; components/EarlyFindingRecovery.test.js |
| /lottery | Lottery | 702 | 9 | 10 | OPEN PAPER TICKETS, TRUTH BOARD, LEARNING ENGINE, VARIANT BOOK, METHODOLOGY | components/LotteryGradeCoverage.test.jsx; components/PageAuditOct12.test.jsx; components/TradingLegacyLotteryDisplay.test.jsx |
| /pharma | Pharma | 886 | 16 | 14 | Command, Track Record, FDA Calendar | components/PageAuditOct12.test.jsx; components/PharmaTabDisplayAudit.test.jsx |
| /portfolio-manager | Portfolio Manager | 3001 | 55 | 28 | TOTAL, EQUITIES, OPTIONS, P/L CALENDAR, LEARNING, EQUITIES, OPTIONS, BACKTEST, EQUITIES, OPTIONS, TRADE JOURNAL, GRAVEYARD, ALT UNIVERSE, EVIDENCE, DNA, CAPSULES, OPTIONS, EQUITIES | components/PageAuditOct12.test.jsx; components/PortfolioManagerOwnedAudit.test.jsx |
| /trade-floor | Trade Floor | 392 | 1 | 13 | SIGNAL FILTER, ACCOUNT PERFORMANCE, RISK DASHBOARD, JOURNAL, LIVE POSITIONS | components/TradingLegacyLotteryDisplay.test.jsx |
| /options-desk | Options Desk | 1567 | 23 | 18 | TAIL HUNTER, LEAPS SLEEVE, OPTIONS DESK | components/ChartIdentity.test.jsx; components/OptionsDeskOwnedAudit.test.jsx; components/PageAuditOct12.test.jsx |
| /performance | Performance | 1084 | 7 | 18 | — | components/PerformanceDisplay.test.jsx |
| /learning | Learning | 546 | 7 | 15 | — | components/LearningDisplay.test.jsx; components/LearningHistoryChart.test.jsx; components/StrategyEvidencePanel.test.jsx |
| /tf-engine | Trade Engine | 179 | 1 | 11 | — | components/TradingLegacyLotteryDisplay.test.jsx |
| /intel | Intelligence | 1424 | 23 | 19 | — | components/IntelTabDisplayAudit.test.jsx |
| /contracts | Contracts | 716 | 22 | 10 | — | components/ResearchDisplay.test.jsx |
| /sec | SEC Filings | 564 | 9 | 10 | — | components/SecEarningsAuditOwnedDisplay.test.jsx |
| /earnings | Earnings | 723 | 13 | 11 | — | components/SecEarningsAuditOwnedDisplay.test.jsx |
| /georisk | Geopolitical Risk | 1164 | 18 | 10 | — | components/ResearchDisplay.test.jsx |
| /macro | Macro | 541 | 5 | 10 | EVENTS | components/ResearchDisplay.test.jsx |
| /kronos | Kronos | 2415 | 19 | 29 | SANDBOX, CALENDAR, PM DISAGREEMENTS, FORECAST MEMORY, FORECAST | components/ChartIdentity.test.jsx; components/KronosPage.test.jsx; components/ResearchTabsDisplayAudit.test.jsx |
| /case-court | Case Court | 870 | 4 | 12 | COURT DOCS, ADVISORY ALIGNMENT, DOCKET | components/CaseCourtOwnedAudit.test.jsx |
| /audit-logs | Audit Logs | 170 | 6 | 10 | — | components/SecEarningsAuditOwnedDisplay.test.jsx |
| /quality | Data Quality | 854 | 5 | 12 | SCHEDULER, QC | components/FrontendEvidenceReceipts.test.jsx; components/ResearchTabsDisplayAudit.test.jsx |
| /truth-review | Truth Review | 455 | 2 | 12 | — | components/FrontendEvidenceReceipts.test.jsx; components/ResearchTabsDisplayAudit.test.jsx |
| /settings | Settings | 634 | 11 | 17 | — | components/SettingsDisplay.test.jsx |
| /ticker/:ticker | Company Profile | 1448 | 3 | 16 | — | components/TickerDisplay.test.jsx |

Route detail below names actual surface and next concrete check. P0 means highest-impact suspected integrity or command gap, **not confirmed defect** until a separate reproduction. Static dependency list is route-owned/transitive traversal, not a full live import trace. Observed GETs include common shell requests.

### Command Center — `/`
- **Views and controls:** Overview / Operations; guarded launch modal; ScanFunnel day summary; Position Heat search/sort/paging/CSV; top scanner; quality/integration/gate status; activity and Telegram tape.
- **Contract, status and cadence:** 13 independent retained display reads, 20s default; Public protection 60s; combined-book position receipt and risk evidence; retained day funnel not live order conversion; explicit UNKNOWN versus observed zero; launch/refresh confirmation gates.
- **Entry and dependency modules:** components/CommandCenterPage.jsx; components/SystemDiagnosticReceipt.js; components/PublicProtection.jsx; components/IntegrationReceipt.jsx; hooks/useDisplayBatch.js; components/Institutional.jsx; components/DisplayReadStatus.jsx; components/OptionsRiskEvidence.js
- **Static endpoint matches:** GET /api/status; GET /api/scan/latest; GET /api/position_monitor/latest; GET /api/portfolio_manager/latest; GET /api/scan/funnel/today; GET /api/admin/integration_status; GET /api/system/health; GET /api/execution_gate/overview; GET /api/trade_floor/positions; GET /api/admin/price_source; GET /api/data_quality/overview; GET /api/position_monitor/public_protection; POST /api/admin/backend_refresh; POST /api/scan/full_terminal; POST /api/scan/run; POST /api/scan/gov; POST /api/pharma/scan; POST /api/pharma/shocks/scan; POST /api/lottery/scan; POST /api/scan/dispatch; POST /api/learning/run; POST /api/pnl/refresh; POST /api/backtest/seed; GET /api/activity; GET /api/telegram/events; GET /api/ticker/{ticker}
- **Observed mocked GETs:** /api/activity, /api/admin/integration_status, /api/admin/price_source, /api/admin/trading_status, /api/data_quality/overview, /api/execution_gate/overview, /api/news_intel/latest, /api/portfolio_manager/latest, /api/position_monitor/latest, /api/position_monitor/public_protection, /api/scan/funnel/today, /api/scan/latest, /api/status, /api/system/health, /api/telegram/events, /api/trade_floor/positions, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 138 GET requests, 22 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/CommandCenterLayout.test.jsx; components/Workbench.test.jsx
- **Next check:** P0: reproduce HTTP200 scan.results object/[null] crashing topSignals spread/sort; malformed live_alpaca map path; keep last-good and explicit unknown. P1: memo pure buildCommandPositions per immutable source/error (time freshness must remain current); prove local filter/CSV and keyboard launch. Current selected Overview/Operations not in global passive tab click list.

### Scanner — `/scanner`
- **Views and controls:** Core, Unified Docket, Lottery, Options, Pharma, Earnings, Case Court, Scan Calendar; contracts/squeeze/congress/preview expandable tapes; ticker selection + Kronos battle card; pagination, countdown.
- **Contract, status and cadence:** 11 batched retained reads 15s–5m; current scheduler job time only; family snapshot scope, strategy provenance, source risk/entry/target/fundamental receipts; separate paper watch/advisory, no source score equals PM clearance; selected ticker abort/timeouts.
- **Entry and dependency modules:** components/Dashboard.jsx; components/SpreadResearchEvidence.js; components/SqueezeEvidence.js; components/KronosBattleReceipt.js; components/ScannerEntryEvidence.js; components/UtcReceiptClock.js; hooks/useDisplayBatch.js
- **Static endpoint matches:** GET /api/status; GET /api/scan/latest; GET /api/fy/status; GET /api/scan/preview; GET /api/scan/tabs; GET /api/scan/replay_calendar; GET /api/scheduler/overview; GET /api/kronos/battle_card/{ticker}; POST /api/scan/run; POST /api/scan/dispatch; GET /api/activity; GET /api/contracts; GET /api/congress/recent; GET /api/squeeze/leaderboard/top; GET /api/; GET /api/ticker/{ticker}
- **Observed mocked GETs:** /api/activity, /api/admin/trading_status, /api/congress/recent, /api/contracts, /api/execution_gate/overview, /api/fy/status, /api/news_intel/latest, /api/scan/latest, /api/scan/preview, /api/scan/replay_calendar, /api/scan/tabs, /api/scheduler/overview, /api/squeeze/leaderboard/top, /api/status, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 126 GET requests, 20 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/ScannerDisplay.test.jsx
- **Next check:** P1: add global route click coverage for all eight visible scanner tabs and expandable tape keyboard behavior. Focused tests already cover stale/cold source, pagination and canceled chart requests; validate malformed top-level/inner arrays under warm refresh and profile stable family model references at 84/200 rows. Keep current PM authority checks.

### Early Finding — `/early-finding`
- **Views and controls:** Read-only saved scan history; ticker search, period/outcome/lane/sort filters; watchlist toggle/remove, expand per-name history; scanner timing receipt.
- **Contract, status and cadence:** Single retained /scan/early_finding 60s shared read, special monotonic receipt validator, last-good stale age clock; browser-local watcher; configured cadence distinct from actual scan timing; no buy controls.
- **Entry and dependency modules:** components/EarlyFindingPage.jsx
- **Static endpoint matches:** GET /api/scan/early_finding
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/news_intel/latest, /api/scan/early_finding, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 66 GET requests, 10 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/EarlyFindingHistory.test.js; components/EarlyFindingPage.test.js; components/EarlyFindingRecovery.test.js
- **Next check:** P1: large history/metadata fault injection, session-switch and localStorage quota/private mode; verify receipt date ordering, last-good age progression, and keyboard expansion. Lazy history and deadline tests already exist; measure actual large-list rendering rather than alter cap.

### Lottery — `/lottery`
- **Views and controls:** Candidate Board, Open Paper Tickets, Truth Board, Learning Engine, Variant Book, Methodology; candidate pagination, ticket open/settle, explicit scan and learning.
- **Contract, status and cadence:** Manual-cadence retained board; score/provenance, halt/float/dilution unknown and shadow learning; paper ticket authority separate; explicit writes; J102 grade coverage/learning receipt changes.
- **Entry and dependency modules:** components/LotteryPage.jsx; components/DisplayFreshness.jsx
- **Static endpoint matches:** GET /api/lottery/board; POST /api/lottery/scan; POST /api/lottery/ticket; POST /api/lottery/ticket/settle; POST /api/lottery/learning/run
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/lottery/board, /api/news_intel/latest, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 66 GET requests, 10 distinct registered paths; named populated-fixture click labels: OPEN PAPER TICKETS, TRUTH BOARD, LEARNING ENGINE, VARIANT BOOK, METHODOLOGY.
- **Focused source tests:** components/LotteryGradeCoverage.test.jsx; components/PageAuditOct12.test.jsx; components/TradingLegacyLotteryDisplay.test.jsx
- **Next check:** P0 check: every candidate/ticket/settlement/learning control with mocked success/rejection/duplicate receipt retains exact paper identity, never treats missing grade or stale snapshot as valid. P1: audit disabled/open state and keyboard across all six tabs; large grade lists and pagination. Global fixture clicks five after initial.

### Pharma — `/pharma`
- **Views and controls:** FDA Calendar (month/year/day/event docket), Command (PDUFA and shocks, expanded score/data-depth/free ticker research), Track Record (active/closed research plays).
- **Contract, status and cadence:** Independent calendar load and retained supporting reads; explicit scan and shock producer; dated event identity, score evidence/provenance, missing trial/option data remains unknown; selected event/ticker read cancellation.
- **Entry and dependency modules:** components/PharmaPage.jsx
- **Static endpoint matches:** GET /api/pharma/fda_calendar; GET /api/data/free/ticker/{ticker}; POST /api/pharma/scan; POST /api/pharma/shocks/scan; GET /api/pharma/pdufa; GET /api/pharma/shocks; GET /api/pharma/active; GET /api/pharma/track_record; GET /api/ticker/{ticker}
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/news_intel/latest, /api/pharma/active, /api/pharma/fda_calendar, /api/pharma/pdufa, /api/pharma/shocks, /api/pharma/track_record, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 90 GET requests, 14 distinct registered paths; named populated-fixture click labels: Command, Track Record, FDA Calendar.
- **Focused source tests:** components/PageAuditOct12.test.jsx; components/PharmaTabDisplayAudit.test.jsx
- **Next check:** P1: add malformed nested event arrays, multiple same ticker/date/drug event identity captions and day selection keyboard tests; verify no duplicate or unsupported daily event can become trade authority. Current FDA calendar explicit refresh is a read/producer distinction; inspect actual endpoint and test without live call.

### Portfolio Manager — `/portfolio-manager`
- **Views and controls:** Fund (Total / Equities / Options), P/L Calendar, Learning (Equities / Options), Backtest (Equities / Options), Trade Journal (Equities / Options × Capsules / Graveyard / Alt Universe / Evidence / DNA); EquityShadowLab, governance health/rules summaries; legacy PMRulesView/SystemHealthView definitions not directly mounted by current tab list.
- **Contract, status and cadence:** Saved PM plan plus options plan/account/orders/positions, source scan identity and actual receipt scope. DailyPnL and calendar separate actual broker vs retained hypothetical; ruleset draft/sandbox control, explicit sync and activation paths (not automatically clicked); journal/research read only.
- **Entry and dependency modules:** components/PortfolioManagerPage.jsx; components/SystemDiagnosticReceipt.js; components/retainedCurve.js; components/ScannerEntryEvidence.js; components/PublicProtection.jsx; components/DailyPnL.jsx; components/TradeJournalPage.jsx; components/Institutional.jsx; components/EquityShadowLab.jsx
- **Static endpoint matches:** GET /api/scan/latest; POST /api/portfolio_manager/rulesets; GET /api/portfolio_manager/backtest; POST /api/portfolio_manager/rulesets/{ruleset_id}/activate; POST /api/trade_floor/sync; GET /api/position_monitor/public_protection; GET /api/portfolio_manager/equity-shadow/status; GET /api/portfolio_manager/forward-holds/status; GET /api/; GET /api/portfolio_manager/latest; GET /api/portfolio_manager/options/backtest; GET /api/portfolio_manager/options/latest; GET /api/portfolio_manager/rulesets; GET /api/system/health; GET /api/signals/benchmark_curve; GET /api/options_desk/account; GET /api/options_desk/positions; GET /api/options_desk/orders; GET /api/portfolio_manager/learning/status; GET /api/portfolio_manager/options/learning/status; GET /api/trade_journal/overview; GET /api/options_desk/candidates
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/news_intel/latest, /api/options_desk/account, /api/options_desk/candidates, /api/options_desk/orders, /api/options_desk/positions, /api/portfolio_manager/backtest, /api/portfolio_manager/equity-shadow/status, /api/portfolio_manager/forward-holds/status, /api/portfolio_manager/latest, /api/portfolio_manager/learning/status, /api/portfolio_manager/options/backtest, /api/portfolio_manager/options/latest, /api/portfolio_manager/options/learning/status, /api/portfolio_manager/rulesets, /api/position_monitor/public_protection, /api/public/accounting/daily-pnl, /api/scan/latest, /api/signals/benchmark_curve, /api/system/health, /api/trade_floor/regime, /api/trade_journal/overview, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 140 GET requests, 28 distinct registered paths; named populated-fixture click labels: TOTAL, EQUITIES, OPTIONS, P/L CALENDAR, LEARNING, EQUITIES, OPTIONS, BACKTEST, EQUITIES, OPTIONS, TRADE JOURNAL, GRAVEYARD, ALT UNIVERSE, EVIDENCE, DNA, CAPSULES, OPTIONS, EQUITIES.
- **Focused source tests:** components/PageAuditOct12.test.jsx; components/PortfolioManagerOwnedAudit.test.jsx
- **Next check:** P0: test stale/failed/soft-failed option/equity account and rule-set action receipts under rapid tab/mode change; distinguish displayed plan vs execution. P1: largest owned tree (3001 LOC including child modules), profile fund and 5×2 journal views for repeated sorted/projected rows; complete global click coverage of remaining nested views, no plan/risk policy changes.

### Trade Floor — `/trade-floor`
- **Views and controls:** Public Protection always mounted; legacy Alpaca equity read-only Live Positions, Signal Filter, Account Performance, Risk Dashboard, Journal; retired close controls shown as READ ONLY.
- **Contract, status and cadence:** Four independent manual GETs with abort and global refresh, source rows retained historically; explicit legacy vs Public scope; Public protection separate whole/fractional and deferred replacement display; no retired equity write.
- **Entry and dependency modules:** components/TradeFloorPage.jsx; components/PublicProtection.jsx
- **Static endpoint matches:** GET /api/trade_floor/account; GET /api/trade_floor/positions; GET /api/trade_floor/regime; GET /api/trade_floor/history; GET /api/position_monitor/public_protection
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/news_intel/latest, /api/position_monitor/public_protection, /api/trade_floor/account, /api/trade_floor/history, /api/trade_floor/positions, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 90 GET requests, 13 distinct registered paths; named populated-fixture click labels: SIGNAL FILTER, ACCOUNT PERFORMANCE, RISK DASHBOARD, JOURNAL, LIVE POSITIONS.
- **Focused source tests:** components/TradingLegacyLotteryDisplay.test.jsx
- **Next check:** P0: malformed or soft-failed fulfilled position/history lists still set ready using Array.isArray after filtering, risking false observed zero and overwriting last-good. Reproduce warm good→malformed/soft-fail route; keep label/coverage honest. Also malformed nested row values rendered as JSX children may crash. P1 keyboard active state for tabs.

### Options Desk — `/options-desk`
- **Views and controls:** Desk (PM routing, candidate table/manual paper ticket, exact LSE context, positions/profile/orders/fill sync/risk monitor), Tail Hunter and LEAPS sleeve.
- **Contract, status and cadence:** Broker account/orders/positions 30s; risk/trades 60s nonsync; candidate/tail/leaps/expectancy manual cadence; risk route/quantity/clock identity; retained versus manual build evidence; no automatic fire. J102 exact lookup, malformed display and chart donor consensus fix.
- **Entry and dependency modules:** components/OptionsDeskPage.jsx; hooks/useDisplayBatch.js; components/DisplayFreshness.jsx; components/TradingViewMiniChart.jsx; components/Institutional.jsx; components/OptionsDeskRiskProjection.js
- **Static endpoint matches:** GET /api/options_desk/risk; GET /api/options_desk/trades; GET /api/options_desk/account; GET /api/options_desk/candidates; GET /api/options_desk/positions; GET /api/options_desk/orders; GET /api/options_desk/leaps; GET /api/options_desk/tail; GET /api/options_desk/expectancy; GET /api/data/lse/options/{underlying}; GET /api/data/lse/options_flow; POST /api/options_desk/candidates/refresh; POST /api/options_desk/execute; POST /api/options_desk/risk/check; POST /api/options_desk/sync; POST /api/options_desk/tail/refresh; POST /api/options_desk/tail/execute; POST /api/options_desk/leaps/refresh; GET /api/
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/news_intel/latest, /api/options_desk/account, /api/options_desk/candidates, /api/options_desk/expectancy, /api/options_desk/leaps, /api/options_desk/orders, /api/options_desk/positions, /api/options_desk/risk, /api/options_desk/tail, /api/options_desk/trades, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 114 GET requests, 18 distinct registered paths; named populated-fixture click labels: TAIL HUNTER, LEAPS SLEEVE, OPTIONS DESK.
- **Focused source tests:** components/ChartIdentity.test.jsx; components/OptionsDeskOwnedAudit.test.jsx; components/PageAuditOct12.test.jsx
- **Next check:** P0: verify explicit manual action result identity under position/ticket changes, no replay on stale receipt; no new orders. P1: after J102 linear join, profile remaining tail candidate projection without changing manual authority; audit keyboard table selection and exact chart source. Existing 52 owned tests and 3 subtab fixture clicks.

### Performance — `/performance`
- **Views and controls:** Edge and forward proof, options alpha gap, benchmark, stock and option curves with 30/60/90/180-day ranges, tracker rows, proxy options chart, legacy performance/backtest sections.
- **Contract, status and cadence:** Nine 30s independent display feeds; retained graded signal observations not fills; actual verified counters vs missing estimates; options proxy explicitly static-sensitivity not return; explicit seed/price refresh writes only.
- **Entry and dependency modules:** components/PerformancePage.jsx; components/retainedCurve.js; components/Institutional.jsx
- **Static endpoint matches:** GET /api/performance/summary; GET /api/backtest/summary; GET /api/signals/tracker; GET /api/signals/curve; GET /api/signals/options_curve; GET /api/signals/benchmark_curve; GET /api/admin/price_source; GET /api/edge/overview; GET /api/signals/options_gap; POST /api/backtest/seed; POST /api/admin/refresh_prices; GET /api/ticker/{ticker}
- **Observed mocked GETs:** /api/admin/price_source, /api/admin/trading_status, /api/backtest/summary, /api/edge/overview, /api/execution_gate/overview, /api/news_intel/latest, /api/performance/summary, /api/signals/benchmark_curve, /api/signals/curve, /api/signals/options_curve, /api/signals/options_gap, /api/signals/tracker, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 114 GET requests, 18 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/PerformanceDisplay.test.jsx
- **Next check:** P1: profile 200 tracker rows + 500 gaps and heavy chart series across unchanged-data refresh/range changes; memo immutable receipt projections, not as-of labels, if meaningful. Add keyboard test for collapsible headings (clickable div). Check soft-failed verified receipt shape before empty chart/zero totals; actual source tests already cover many.

### Learning — `/learning`
- **Views and controls:** Learning status, combinations, preview, signal statistics, weights history/filter, Strategy Evidence Panel; explicit run/reset.
- **Contract, status and cadence:** Five retained 60s display resources, weight history max 2000, outcome/lesson counts vs actual orders separate, strategy evidence receipt attached; run/reset are commands.
- **Entry and dependency modules:** components/LearningPage.jsx; components/StrategyEvidencePanel.jsx; components/LearningDisplayEvidence.js; components/UtcReceiptClock.js
- **Static endpoint matches:** GET /api/learning/status; GET /api/learning/combos; GET /api/learning/preview; GET /api/learning/signal_stats; GET /api/learning/weight_history; POST /api/learning/run; POST /api/learning/reset; GET /api/research/strategy-evidence
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/learning/combos, /api/learning/preview, /api/learning/signal_stats, /api/learning/status, /api/learning/weight_history, /api/news_intel/latest, /api/research/strategy-evidence, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 96 GET requests, 15 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/LearningDisplay.test.jsx; components/LearningHistoryChart.test.jsx; components/StrategyEvidencePanel.test.jsx
- **Next check:** P1: profile 2000-history chart with repeated selected signal change; component tests already verify malformed chart/legacy evidence. Add exact scope/receipt tests for explicit run/reset response and keyboard selection; ensure no retained historical grade becomes current control authorization.

### Trade Engine — `/tf-engine`
- **Views and controls:** Legacy Trade Engine status, combo cards, reported weights/safety summaries, force recalibration control.
- **Contract, status and cadence:** Two 60s retained resources; legacy strategy measures not live strategy authority; unavailable combinations distinct from empty observed list.
- **Entry and dependency modules:** components/TFEnginePage.jsx
- **Static endpoint matches:** GET /api/trade_floor/engine/status; GET /api/trade_floor/engine/combos; POST /api/trade_floor/engine/recalibrate
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/news_intel/latest, /api/trade_floor/engine/combos, /api/trade_floor/engine/status, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 72 GET requests, 11 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/TradingLegacyLotteryDisplay.test.jsx
- **Next check:** P1: test conflicting HTTP200 engine status/recalibration receipt, stale retained weights and malformed nested numeric payload. Verify recalibration is explicit and legacy scope remains read-only outside the button; avoid strategy tuning.

### Intelligence — `/intel`
- **Views and controls:** Six lanes All Intel / Act Now / PM Aligned / Catalysts / Hidden Tape / Watch (expand + Show More), selected stack/details, news wire, macro, attention, Dark Horse/X-Factor, contracts, geopolitics, watch action.
- **Contract, status and cadence:** Mixed shared cached DB/catalog reads and owned provider GETs; no polling of plan/provider reads; selected source identity/verified/truncated scope; news normal read saved, explicit refresh producer; watch POST exact ticker receipt.
- **Entry and dependency modules:** components/IntelPage.jsx; components/geoDisplay.js
- **Static endpoint matches:** POST /api/news_intel/refresh; GET /api/news_intel/latest; POST /api/watchlist; GET /api/v32/conviction; GET /api/v32/dark_horse; GET /api/v32/x_factor; GET /api/v32/x_factor/discoveries; GET /api/v32/macro/saved; GET /api/scan/latest; GET /api/sec/filings; GET /api/contracts; GET /api/portfolio_manager/latest; GET /api/trade_floor/positions; GET /api/georisk/live; GET /api/data/free/catalog; GET /api/data/lse/macro; GET /api/data/free/fred/latest/{series_id}; GET /api/watchlist; GET /api/ticker/{ticker}
- **Observed mocked GETs:** /api/admin/trading_status, /api/contracts, /api/data/free/catalog, /api/data/free/fred/latest/{series_id}, /api/data/lse/macro, /api/execution_gate/overview, /api/georisk/live, /api/news_intel/latest, /api/portfolio_manager/latest, /api/scan/latest, /api/sec/filings, /api/trade_floor/positions, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor, /api/v32/x_factor/discoveries.
- **Observed scenarios:** 6/6; 156 GET requests, 19 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/IntelTabDisplayAudit.test.jsx
- **Next check:** P0: target malformed raw objects in finite()/cleanTicker and nested arrays (e.g. toString:null) which may coerce/throw on otherwise HTTP200; preserve prior/unknown per feed. P1: exercise all six via actual entry test + high-card count lane pagination and keyboard expansion, profile repeated aggregation at 200+ names. Existing focused all-six test covers common malformed shapes but not arbitrary coercion.

### Contracts — `/contracts`
- **Views and controls:** Award filters days/minimum/agency/ticker/text/subaward, heat lists/ticker focus, expanded contract flow, summary modal, money-flow battle card and Sankey, links to company.
- **Contract, status and cadence:** One request with abort; provider unavailable retains data/receipt, duplicate mapped rows preserved and aggregate scoped separately; research only, no trading control.
- **Entry and dependency modules:** components/ContractsPage.jsx
- **Static endpoint matches:** GET /api/contracts; GET /api/ticker/{ticker}
- **Observed mocked GETs:** /api/admin/trading_status, /api/contracts, /api/execution_gate/overview, /api/news_intel/latest, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 66 GET requests, 10 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/ResearchDisplay.test.jsx
- **Next check:** P0: target malformed amount/agency/ticker/subaward object fields (Number coercion/raw child/object map keys) and duplicate/prototype identifiers; ensure malformed scope cannot imply aggregate. P1: actual modal keyboard/focus/escape, expansion/subaward link accessibility, 1000-row filters/summary profile; existing test covers provider empty and duplicate awards.

### SEC Filings — `/sec`
- **Views and controls:** Filing filters form/window, top heat list, expandable filing row, per-ticker SEC battle card, external source links, explicit EDGAR poll.
- **Contract, status and cadence:** Retained filing GET 60s; expanded battle card is separately fetched/aborted, evidence source date and coverage not current order decision; explicit producer poll.
- **Entry and dependency modules:** components/SECPage.jsx
- **Static endpoint matches:** GET /api/sec/filings; POST /api/sec/poll; GET /api/sec/battle_card/{ticker}; GET /api/ticker/{ticker}
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/news_intel/latest, /api/sec/filings, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 66 GET requests, 10 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/SecEarningsAuditOwnedDisplay.test.jsx
- **Next check:** P1: rapid filter and expanded ticker switching with late old battle-card response, malformed issuer/title/significance and link scheme tests. Add keyboard access for clickable table row and explicit poll receipt on HTTP200 soft fail. Existing focused SEC tests and default route fixture pass.

### Earnings — `/earnings`
- **Views and controls:** Prior/current/next week; ranked earnings setups, calendar/event selection, divergence/avoid/reaction lists, battle-card modal, explicit route-to-PM and Telegram actions.
- **Contract, status and cadence:** Two owned GETs (week scope and LSE health) with cancellation; saved versus provider coverage, reaction timestamps and research scope, PM route explicit, no broker fill assertion.
- **Entry and dependency modules:** components/EarningsPage.jsx
- **Static endpoint matches:** GET /api/v32/earnings_week; GET /api/data/lse/health; POST /api/v32/earnings_divergences/dispatch; POST /api/v32/earnings_pm/route; GET /api/
- **Observed mocked GETs:** /api/admin/trading_status, /api/data/lse/health, /api/execution_gate/overview, /api/news_intel/latest, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/earnings_week, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 72 GET requests, 11 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/SecEarningsAuditOwnedDisplay.test.jsx
- **Next check:** P0: stale selected earnings event and rapid week navigation before PM route/late response; verify matching research-only route receipt, not approval. P1: modal focus/escape and malformed nested call text/arrays; no hidden action without user.

### Geopolitical Risk — `/georisk`
- **Views and controls:** Live/portfolio/chokepoints/impact/battle map modes; source, watchlist filters; routes/holdings toggles, zoom/reset, event pin/cards, detail drawer/source links.
- **Contract, status and cadence:** Retained geoDisplay verifies exact source receipt; dedupe IDs and validate finite coordinates/URLs; partial/stale scope separate from market clearance; map selected event; no trade writes.
- **Entry and dependency modules:** components/GeoRiskPage.jsx; components/geoDisplay.js
- **Static endpoint matches:** GET /api/georisk/live
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/georisk/live, /api/news_intel/latest, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 66 GET requests, 10 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/ResearchDisplay.test.jsx
- **Next check:** P1: actual map mode/filter/zoom/pin/drawer keyboard and focus behavior; test tile provider unavailable with markers preserved, invalid/duplicate URL/ID and large event clustering. External map tiles not covered by offline route smoke; prior fixture verified malformed pin/empty scope.

### Macro — `/macro`
- **Views and controls:** WORLD and source-defined region buttons; growth/rates/etc indicator categories, EVENTS, event countdown and provider/retained status; explicit model/event refresh.
- **Contract, status and cadence:** Passive /macro/overview and /v32/macro/saved; explicit producer /v32/macro only on authorized UI refresh; independent result readiness and failure, calendar clock/valid future event receipt; stale retained region not current.
- **Entry and dependency modules:** components/MacroPage.jsx
- **Static endpoint matches:** GET /api/macro/overview
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/macro/overview, /api/news_intel/latest, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 72 GET requests, 10 distinct registered paths; named populated-fixture click labels: EVENTS.
- **Focused source tests:** components/ResearchDisplay.test.jsx
- **Next check:** P1: source-defined dynamic region malformed labels/coverage and keyboard controls, large indicator tables and countdown re-render. Global fixture clicks EVENTS; focused tests cover independent waits and soft-failure. Verify no explicit producer on normal refresh or visibility return.

### Kronos — `/kronos`
- **Views and controls:** Forecast, Sandbox, Calendar, PM Disagreements, Forecast Memory; ticker/contract/forecast selection matrix, scenario fan, chart, probabilities, tripwires, options flow, audit grid, month/week/day navigation.
- **Contract, status and cadence:** Saved forecast/accuracy/learning/disagreement/position context, owned per-symbol LSE and candle reads only when relevant, validated input/target/issuer receipt, heuristic not calibrated probability, historical vs live. Explicit force forecast command distinct from passive refresh.
- **Entry and dependency modules:** components/KronosPage.jsx; hooks/useDisplayBatch.js; components/Institutional.jsx; components/TradingViewMiniChart.jsx
- **Static endpoint matches:** GET /api/scan/latest; GET /api/portfolio_manager/latest; GET /api/kronos/positions; GET /api/options_desk/positions; GET /api/options_desk/risk; GET /api/options_desk/trades; GET /api/signals/tracker; GET /api/data/lse/health; GET /api/data/lse/macro; POST /api/kronos/refresh; GET /api/kronos/disagreements; GET /api/kronos/accuracy; GET /api/kronos/learning; GET /api/data/lse/ticker/{symbol}; GET /api/data/lse/candles/{symbol}; GET /api/data/lse/options_flow; GET /api/kronos/candle_forecast/{symbol}; GET /api/kronos/calendar; GET /api/kronos/forecast; GET /api/kronos/status; GET /api/price/history/{ticker}
- **Observed mocked GETs:** /api/admin/trading_status, /api/data/lse/candles/{symbol}, /api/data/lse/health, /api/data/lse/macro, /api/data/lse/options_flow, /api/data/lse/ticker/{symbol}, /api/execution_gate/overview, /api/kronos/accuracy, /api/kronos/calendar, /api/kronos/candle_forecast/{symbol}, /api/kronos/disagreements, /api/kronos/forecast, /api/kronos/learning, /api/kronos/positions, /api/kronos/status, /api/news_intel/latest, /api/options_desk/positions, /api/options_desk/risk, /api/options_desk/trades, /api/portfolio_manager/latest, /api/price/history/{ticker}, /api/scan/latest, /api/signals/tracker, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 170 GET requests, 29 distinct registered paths; named populated-fixture click labels: SANDBOX, CALENDAR, PM DISAGREEMENTS, FORECAST MEMORY, FORECAST.
- **Focused source tests:** components/ChartIdentity.test.jsx; components/KronosPage.test.jsx; components/ResearchTabsDisplayAudit.test.jsx
- **Next check:** P1: profile large persisted disagreement/forecast arrays and chart input projection under local selection; keep exact microsecond/date/identity fixes and canceled obsolete reads. Verify nested calendar day/selected chart and keyboard flow beyond blanket five tabs; single battle receipt micro-opt intentionally rejected J101.

### Case Court — `/case-court`
- **Views and controls:** Docket, Court Docs, Advisory Alignment; session selector, ticker docket, ruling/witness/lawyer cards, readiness/record tables; explicit Run Court.
- **Contract, status and cadence:** Saved case sessions and latest packet/record, scope and proposal/advisory distinct from PM approval; refresh command explicit; absent witness/evidence not fabricated.
- **Entry and dependency modules:** components/CaseCourtPage.jsx; components/Institutional.jsx
- **Static endpoint matches:** GET /api/case_court/sessions; GET /api/case_court/latest; GET /api/case_court/record; POST /api/case_court/refresh
- **Observed mocked GETs:** /api/admin/trading_status, /api/case_court/latest, /api/case_court/record, /api/case_court/sessions, /api/execution_gate/overview, /api/news_intel/latest, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 74 GET requests, 12 distinct registered paths; named populated-fixture click labels: COURT DOCS, ADVISORY ALIGNMENT, DOCKET.
- **Focused source tests:** components/CaseCourtOwnedAudit.test.jsx
- **Next check:** P1: rapid session/ticker selection with malformed duplicate identity, late prior data and advisory scope warning. Verify explicit court producer result matches requested session and keyboard selection. Current owned test plus global clicks three views.

### Audit Logs — `/audit-logs`
- **Views and controls:** Source/type/ticker filters, event table selection, raw payload/detail drawer, refresh.
- **Contract, status and cadence:** One retained GET at 60s with query key; exact event source/time/identity, detail inspect only, no action/order control.
- **Entry and dependency modules:** components/AuditLogsPage.jsx
- **Static endpoint matches:** GET /api/audit_logs
- **Observed mocked GETs:** /api/admin/trading_status, /api/audit_logs, /api/execution_gate/overview, /api/news_intel/latest, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 66 GET requests, 10 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/SecEarningsAuditOwnedDisplay.test.jsx
- **Next check:** P1: large filtered audit rows and payload depth/size limits (no secret exposure in UI), duplicate ID and stale selected detail when filter changes; clickable table row keyboard access. Existing test covers empty/errors, not all filters/load.

### Data Quality — `/quality`
- **Views and controls:** QC, Scheduler; quality matrix/scoped blockers, integration and positions diagnostics, scheduler rows/events, explicit repull/remediate/watchdog/repair.
- **Contract, status and cadence:** Scheduler/events 30s plus owned overview; saved diagnostics scope and errors separated from current clearance; explicit commands and matching job identity; OptionsRiskEvidence labels unverified position coverage.
- **Entry and dependency modules:** components/QualityPage.jsx; components/OptionsRiskEvidence.js; components/Institutional.jsx
- **Static endpoint matches:** GET /api/scheduler/overview; GET /api/data_quality/events; GET /api/data_quality/overview; POST /api/data_quality/refresh; POST /api/data_quality/remediate; POST /api/scheduler/watchdog; POST /api/scheduler/repair/{job_key}
- **Observed mocked GETs:** /api/admin/trading_status, /api/data_quality/events, /api/data_quality/overview, /api/execution_gate/overview, /api/news_intel/latest, /api/scheduler/overview, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 78 GET requests, 12 distinct registered paths; named populated-fixture click labels: SCHEDULER, QC.
- **Focused source tests:** components/FrontendEvidenceReceipts.test.jsx; components/ResearchTabsDisplayAudit.test.jsx
- **Next check:** P0: targeted wrong-job and stale/missing scoped repair receipts; ensure button enable/clearance uses authenticated current evidence and explicit action, duplicate job IDs cannot target wrong row. P1 keyboard tab/repair feedback flow. Existing focused scope/receipt tests, global two tabs.

### Truth Review — `/truth-review`
- **Views and controls:** Truth overview systems, ledger, weekly packet list and report fields; explicit refresh truth and generate packet.
- **Contract, status and cadence:** Overview persist:false and retained ledger/packets 60s; saved quality and diagnostic receipts not current readiness; failures label last-loaded; explicit packet creation.
- **Entry and dependency modules:** components/TruthReviewPage.jsx
- **Static endpoint matches:** GET /api/truth_review/ledger; GET /api/truth_review/packets; GET /api/truth_review/overview; POST /api/truth_review/refresh; POST /api/truth_review/weekly_packet
- **Observed mocked GETs:** /api/admin/trading_status, /api/execution_gate/overview, /api/news_intel/latest, /api/trade_floor/regime, /api/truth_review/ledger, /api/truth_review/overview, /api/truth_review/packets, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 78 GET requests, 12 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/FrontendEvidenceReceipts.test.jsx; components/ResearchTabsDisplayAudit.test.jsx
- **Next check:** P1: test malformed/duplicate packet and ledger identities, selected artifact text/size, stale receipt status after manual generation; ensure overview remains read-only and packet command explicit. No production diagnostic action in audit.

### Settings — `/settings`
- **Views and controls:** Pipeline criteria, integration/health status, desktop diagnostics/update strategy, research dashboards, Telegram ops, data-truth and operator utilities; copy diagnostics and explicit reset/learning/P&L/backtest commands.
- **Contract, status and cadence:** Retained scoped resources 30s; local desktop-only force boot, backend refresh timestamp receipt; safe display source scope. Writes explicit production controls; no automatic actions from page mount.
- **Entry and dependency modules:** components/SettingsPage.jsx; components/SystemDiagnosticReceipt.js; components/IntegrationReceipt.jsx
- **Static endpoint matches:** POST /api/admin/backend_refresh; POST /api/learning/run; POST /api/learning/reset; POST /api/pnl/refresh; POST /api/backtest/seed; GET /api/status; GET /api/admin/pipeline_criteria; GET /api/admin/integration_status; GET /api/desktop/diagnostics; GET /api/desktop/update_strategy; GET /api/research/dashboard; GET /api/telegram/events; GET /api/data_truth/overview; POST /api/telegram/events/flush_scan; POST /api/telegram/events/qc; POST /api/telegram/events/daily_report; POST /api/telegram/events/weekly_report; GET /api/
- **Observed mocked GETs:** /api/admin/integration_status, /api/admin/pipeline_criteria, /api/admin/trading_status, /api/data_truth/overview, /api/desktop/diagnostics, /api/desktop/update_strategy, /api/execution_gate/overview, /api/news_intel/latest, /api/research/dashboard, /api/status, /api/telegram/events, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 108 GET requests, 17 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/SettingsDisplay.test.jsx
- **Next check:** P0: verify each operator command success/soft-fail/duplicate response with mocked endpoint/receipt and native bridge unavailable; no credentials in copied diagnostics. P1 keyboard feedback and desktop/web feature distinction. Do not click live commands.

### Company Profile — `/ticker/:ticker`
- **Views and controls:** Conditional Company Profile via search/link (no sidebar); profile, ratios/valuation/free data, PM dossier, Accountant research, options/flow, Kronos forecast, TradingView chart.
- **Contract, status and cadence:** Seven owned GETs per symbol with cancellation; primary profile and independent source statuses; identity/receipt binds data to ticker, saved fundamentals unknown, exact option/candle basis, no position order control.
- **Entry and dependency modules:** components/TickerPage.jsx; components/SpreadResearchEvidence.js; components/SqueezeEvidence.js; components/KronosBattleReceipt.js; components/ScannerEntryEvidence.js; components/UtcReceiptClock.js; components/TradingViewMiniChart.jsx
- **Static endpoint matches:** GET /api/ticker/{ticker}; GET /api/options/{ticker}; GET /api/flow/{ticker}; GET /api/data/free/ticker/{ticker}; GET /api/kronos/battle_card/{ticker}; GET /api/pm/company/{ticker}; GET /api/research/accountant/{ticker}; GET /api/
- **Observed mocked GETs:** /api/admin/trading_status, /api/data/free/ticker/{ticker}, /api/execution_gate/overview, /api/flow/{ticker}, /api/kronos/battle_card/{ticker}, /api/news_intel/latest, /api/options/{ticker}, /api/pm/company/{ticker}, /api/research/accountant/{ticker}, /api/ticker/{ticker}, /api/trade_floor/regime, /api/v32/conviction, /api/v32/dark_horse, /api/v32/lottery/current, /api/v32/macro/saved, /api/v32/x_factor.
- **Observed scenarios:** 6/6; 102 GET requests, 16 distinct registered paths; named populated-fixture click labels: none beyond default view.
- **Focused source tests:** components/TickerDisplay.test.jsx
- **Next check:** P1: cross-route fast ticker switches and late nested payload under valid/invalid symbol, chart identity and failed provider placeholders. Profile loading cost of seven independent reads and large option chain; verify direct URL and back link keyboard. No new API or live quote claims.

## Shared runtime and priorities

# Shared frontend architecture and cross-route checks

## Runtime shell, routing, and shared controls

- **App.js / lib/pageRegistry.js / CrtShell.jsx / WorkspaceSearch.jsx**: one lazy import promise per page; pointer/focus prefetch shares route chunk; exact 24 registered workspaces, 23 sidebar tabs, conditional /ticker/:ticker from links/search, /command-center and /research redirects, wildcard fallback. StartupGate and TerminalErrorBoundary wrap BrowserRouter/Suspense. Sidebar mobile/desktop, collapse/visibility and local persisted preferences; workspace search and direct ticker route. Global refresh emits display-only refresh event; global Halt/Resume uses guardedPost and explicit state receipt. Shell polls actual Public calendar model (not broker eligibility), retained execution gate and legacy regime; lower-priority news/attention/conviction/lottery/macro surfaces. Existing ShellAudit/Workbench/FrontendTransportAudit/ConnectivityAudit tests. Next: exact keyboard focus/escape through mobile collapse, command search and loading/wildcard/redirect paths in real App; test malformed shared auxiliary display while route remains usable. No live halt/resume performed.
- **StartupGate.jsx / config.js / desktopAxiosBridge.js**: web same-origin or desktop configured backend; login/preview transport session, Authorization set before children, preview mutation interceptor, desktop status/diagnostic boot paths. Transport uses native backend_request bridge in Tauri only. Existing transport/session tests prove mocked auth and guarded response behavior; current signed-in operator, credential flow, Rust/Windows native bridge and VPS build not independently verified by this inventory. Next: run exact native build/bridge smoke and local signed-in read-only authorization separately, avoiding credentials in logs.
- **TerminalErrorBoundary.jsx / App.css / index.css / index.js**: error fallback with recovery path, Suspense loader, global layout and toast rendering, application mount. JS DOM route mounts do not measure CSS layout or actual browser paint; responsive visual/browser fixture audit remains separate. Next: exercise actual App navigation after lazy chunk error, recovery and mobile focus, not just directly mounted page components.
- **useDisplayResource.js**: useSyncExternalStore; cache key URL + transport session identity; 4 total reads, max 2 background reads, background age 12s; 15s queue timeout + 12s dispatched timeout; dedup/cancel/promote; soft ok:false retained for diagnostics only, stale last-good otherwise, bounded backoff; visibility pause; idle max 100/TTL 5 min; Early Finding receipt validator. useDisplayBatch.js: each endpoint publishes separately, session rebind, per-source status/errors, priority refresh. useDisplayRefresh.js: global event listener, legacy read-only re-read. displaySessionIdentity.js, earlyFindingReceipt.js: scope and monotonic packet. Existing resource/batch/recovery/transport suites. Next P1 performance candidate: batch apply calls source setter on every status publication, including unchanged data; transforming setters may allocate/refilter again. Verify same-identity data no-op with first-null/session switch and last-good/degraded status preserved; don't cache freshness or suppress new evidence.
- **guardedPost.js**: explicit command response/receipt validation (not an authorization grant). All passive route fixtures block mutations. Explicit user actions have separate mocked tests where found. Next: complete command-by-command matrix of validation, confirmation, cancellation, duplicate response, and disabled stale state, particularly PM, Quality, Settings, Options Desk; live controls untouched.

## Shared evidence and presentation modules

components.csv and inventory.json contain the full source/import/use/test map, symbols and line numbers. Shared evidence helpers are important because one fault can affect several tabs:

- **ScanEvidence.jsx / ScannerEntryEvidence.js / SqueezeEvidence.js / SpreadResearchEvidence.js / KronosBattleReceipt.js / UtcReceiptClock.js / CalendarEvidence.jsx / geoDisplay.js / DarkHorseDisplay.js / XFactorDisplay.js**: typed or receipt-based retained evidence, date/identity/scope checks, safe display labels; no independent approval. Kronos strict clock and direction correction already present; J101 micro-optimization rejected. New malformed fixtures should exercise actual callers, not simply helper-only tests.
- **ExecutionGateReceipt.js / SystemDiagnosticReceipt.js / IntegrationReceipt.jsx / OptionsRiskEvidence.js / LearningDisplayEvidence.js / OptionsDeskRiskProjection.js / retainedCurve.js**: current versus retained state, missing/unknown vs zero, exact route/symbol/qty and signed data, learning scope, curve contract. J102 indexed Options Desk projection repairs and tests included; do not recertify protection or trading authority from display.
- **DisplayFreshness.jsx / DisplayReadStatus.jsx / Institutional.jsx / CrtShell.jsx primitives**: loading/stale/error labels and layout, source ribbons/badges; ensure every page actually attaches error status to the relevant value, not a single green badge from another feed.
- **DailyPnL.jsx / PublicProtection.jsx / StrategyEvidencePanel.jsx / TradeJournalPage.jsx [TradeJournalView] / EquityShadowLab.jsx**: embedded in PM/Trade Floor/research; no standalone TradeJournal/Shadow route in registry. Public protections distinguish whole/fractional, working stop vs monitored/unknown; DailyPnL uses explicit broker/retained accounting receipts; strategy and journal views research/historical provenance. Existing focused test files present. Next P0: real-account read-only visibility/receipt reconciliation separately, never infer live coverage from simulated mocks. Keep exact empty and account/route-scope distinctions.
- **TradingViewMiniChart.jsx**: externally sourced chart embed, ticker/underlying identity, retry/reload. Mocked chart identity tests exist; actual iframe/network, CSP, provider availability and CSS performance not verified in this offline matrix.
- **46 components/ui shadcn-style primitives + hooks/use-toast.js, lib/utils.js, one test fixture**: inventoried statically but not reached by current App import graph. Do not delete merely because unused by this graph; possible scaffold/future use. No claim every unused primitive works in a browser. frontend/legacy/pre-fable-frontend-20260802 retained legacy assets are not the current App route graph.
- **Native/build files:** src-tauri/src/main.rs/lib.rs, Cargo lock/manifests, tauri.conf.json, capabilities/default.json, icons and build.rs; frontend package/craco/nginx/tailwind/postcss config, public assets, health-check plugin, build/preview/fixture scripts. Listed separately in file inventory; web production build verified, native Windows/Rust endpoint/permissions, actual packaging and live deployment not verified.

## Cross-cutting prioritization

1. P0 default Command Center malformed successful payload shape; Trade Floor false zero / prior receipt loss; then Intel/Contracts coercion and scope integrity. Add regression paths at mocked actual entry point, not only helper tests.
2. P0 completeness of explicit operator command receipt tests for manual PM/Options/Quality/Settings/Lottery/Earnings actions. Existing guard and mock tests are not authorization to operate VPS/broker.
3. P1 accessibility: 18 static lower-case clickable non-button/non-link JSX tags without a key handler at the same element. Some are backdrop handlers or have nested accessible buttons, so not 18 proven violations. Focus keyboard/selection modality on scanner rows, Contracts expansion/modal/Sankey, Earnings battle-card modal, Pharma rows, Audit Logs selection, Options position row, Performance collapsibles. Test keyboard/focus before modifying.
4. P1 rendered workload: largest owned route trees PM 3,001 lines, Kronos 2,415, Scanner 2,062, Options Desk 1,567, Command Center 1,550. These are static transitive source line counts, not bundle bytes or speed. Profile actual route changes, retained data projections and chart/windowing; preserve source freshness and all selected rows. Shared batch setter no-op on unchanged identity worth a measured prototype. Existing source J102 full web build succeeded, not a measured real user load/10x speedup.
5. P2 enrich normal fixtures so every data feed has plausible positive, verified-empty, partial, stale and malformed inputs; existing blanket fixtures cover ordinary data/HTTP503/HTTP200 ok:false but not all ok:true wrong-shaped objects, nested controls, meaningful backend payload contracts or accessibility. Retain explicit names for missing tested scope (not a blanket everything-is-perfect claim).


## Durable evidence and reproduction

- `frontend-file-inventory.csv`: every frontend file, bytes, SHA256.
- `inventory.json` and `inventory.cjs`: AST-level static dependency, function/component, hook/endpoint/config, conditional, status, control and test inventory with source locations; no dynamic behavior claim.
- `routes.csv`, `components.csv`, `api-calls.csv`, `controls.csv`, `test-cases.csv`: machine-readable drill-downs.
- `manual-notes.json`, `shared-notes.md`, `summary.json`: reviewed contracts, priorities, counts.
- `observed-route-audit.json`, `observed-route-summary.json`, `observed-route-matrix.csv`, `observed-route-audit.log`: actual offline observed calls and fixture status checks.
- Reproduce inside exact isolated J102 frontend with existing dependencies: `FRONTEND_AUDIT_REPORT=/tmp/route-audit.json CI=true npm test -- --watchAll=false --runInBand --runTestsByPath src/components/FrontendConnectivityAudit.test.jsx` (use repository test entry command if npm script differs; raw log is authoritative).
