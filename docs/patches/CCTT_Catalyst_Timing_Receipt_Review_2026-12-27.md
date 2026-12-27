# CCTT catalyst timing receipt integrity — 2026-12-27 15:07 ET

**Review only.** Apply after the exact J consolidated handoff (`c0923c49`) and Claude analysis receipt patch (`4917343d`), not directly on main or the VPS. Main remains `e1912bf355d35ea90cb60c1aa492509fa64229f4`. Actual deployed SHA and live frontend remain unverified; Zenbook offline. No broker calls, orders, settings, restarts, or deployment.

## Reproduced
Mock Core scan with two otherwise qualifying symbols: model catalyst date `9999-12-31` for one, valid future date for the other. Baseline raises OverflowError from business-day arithmetic before scan_results insertion and performance ledger updates. Entire scan lost, including the unaffected candidate. Corrected scan saves both at unchanged signal score 7 and records both. Invalid date uses existing signal-only timing estimate, valid date retains original calculation. Time target now carries explicit basis/status/verification fields; parsing rejects partial dates masquerading as complete datetimes, non-text, and unrepresentable arithmetic. Existing relative dates and representable future dates remain estimates; no arbitrary time cutoff. Separate options expiry helper previously overflowed on near-date.max input, corrected to existing no-catalyst 14–70 day fallback. Valid dates retain 5–45 day offsets.

Runtime trace: scanner.run_scan computes target twice, second after model output and before snapshot persistence; target feeds display, saved performance attribution and options research/expiration selection. No verified direct Public equity exit consumer of this field; trade_floor hold window comes from other fields. No claim this caused real losses or improves return. Model-date metadata is not verified catalyst evidence; historical rows untouched. No entry/exit rule or scoring threshold changed.

## Evidence
- 19 focused tests, baseline 18 failures / 1 pass (includes missing-receipt assertions; the entire mocked scan abort and two options expiry overflows are functional reproductions). Corrected 19/19.
- Full offline: 2,658 passed, 14 skipped, 154 deselected, 126 subtests, 0 exit. Existing controlled-clock plugin only affects previously identified ordinary-session tests. Frontend unchanged, prior J 603/build not rerun.
- Exact J 185 path hashes checked, Claude receipt source/test preserved. Three paths independently applied with zero fuzz and compared byte-identical. The original J handoff remains intact; this is a separate incremental patch.
- Patch: [CCTT_Catalyst_Timing_Receipt_Integrity_after_J_Claude.patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/7a5d3e7a10f6309e99dd5cc168373a958d73b82e/docs/patches/CCTT_Catalyst_Timing_Receipt_Integrity_after_J_Claude.patch)
- SHA256 `54705db108a0001f58fbce08f2096c46a50348a07e7ddddbb02e301f32138527`, Git blob `ed2a4276ebf3dacc3660bc966c202306252232df`, exact remote bytes verified.

| Path | Pre-patch (J + Claude) blob | Post-patch blob |
|---|---|---|
| backend/services/time_target.py | e375d575c7bf421dd5831c390f28bb89b366e173 | 3ff021a279be7818fac72bf281df472996bc769b |
| backend/services/options_engine.py | 590aeb9b810fe401d08200ced74f2c1c3a7b3188 | ec29842ae0cf9276973330c7c3c92ff6eda2e38e |
| backend/tests/test_catalyst_timing_receipt.py | absent | d6fba0879e6f75ec914d468f6a1ef0c235bb619c |

Live signed-in frontend/actual account reconciliation/release preflight remain outstanding. Do not bypass existing preflight. 
