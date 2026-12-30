# CCTT J+86 consolidated review handoff — 2026-12-30

**Review-only, not a deployable authorization.** 75 updates J12–86, 159 review packages total. Apply exact previous stack, then J86 only. Do not apply old cumulative patches twice.

- Main baseline: e1912bf355d35ea90cb60c1aa492509fa64229f4.
- [J+85 exact predecessor and recursive manifest](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/0e6ce2a553f192d35ec49b6c57929275575762d8/docs/patches/CCTT_Consolidated_Release_Handoff_J_plus_85_2026-12-30.md).
- J86 patch: [immutable exact patch](https://github.com/tcase0618/CaseCapitalTradingTerminal/blob/343ca00377e2c1cbe5dc48575dfa38a135db67fc/docs/patches/CCTT_Strategy_Research_Lineage_after_Strategy_Stage_Efficiency.patch), SHA256 5cbb35e2efddc6936e4602c8b08ea70b1f02a7e3cc55d4e83b7adb797b1b5150, Git blob 1142e779bd9e61d480855aa018956395d72edbf1. Changed 21 paths.
- Full reconstructed cumulative manifest 369 changed blob paths, SHA256 6068926212f5bbdecf8c75f537715dc9469d4e42ea62c558dbf9dfc47362346a; 844 filtered source files, SHA256 bc6d768bc10a49a614a5e943e2d1d95c08afd43d92d41462093d07e261aa9968. Exact independent clean J85 reapplication and source verification after production build.
- Entire test run: 4,838 backend passed (15 skipped, 154 deselected, 126 subtests); 774 frontend tests / 41 suites passed; production build compiled using installed dependencies directly (npm wrapper blocked optional registry access, no new install).

## J86 strategy qualification and attribution repair

All comparison runs are offline controlled same-workload tests. The durations measure local stages with mocked providers/storage, not a VPS scan, executable quote, broker acceptance, or fill. Stage durations are not additive. No provider calls, orders, changes to main, deployment, restarts or settings.

| Stage | Before | After | Median controlled time |
|---|---|---|---|
| Strategy fan-out, retained-calendar fallback, 84 calendar + 25 Options rows | identical 90-day query twice, mutable calendar could change between consumers | one successful exact calendar snapshot; 109 identical candidate payloads and summaries, 0 executable candidates both; first failed/malformed read still permits second attempt | 35.608 → 22.059 ms (38.1% lower), mock 10 ms storage delay, eight warmed repetitions each |
| Pharma scanner 84 synthetic high-score events | 84 unsupported auto-entry records + 84 mirrors | same 84 events/scores, same 252 PDUFA writes/mirrors, one calendar and one batch price request, same all 84 trial/insider/short/IV/option/PM observations, 0 fictitious active records | 885.710 → 703.093 ms (20.6% lower), five mock runs each, 1 ms per storage operation |
| Tail Hunter 42 tickers, 84 contract rows | wrong puts selected 42, unverified catalyst credit 42, manual-ready 42 | same 42 research candidates/pulls, wrong puts and unsupported catalyst claims 0, manual-ready 0 | 38.233 → 19.871 ms (48.0% lower), alternating ten pairs, mock/noisy |
| Learning 84 observations including 42 mixed legacy unsigned-flow packets | CALL_SWEEP and UNUSUAL_FLOW each attributed 42, combo updates 10 | all 84 outcomes retained, 42 mixed packets quarantined from attribution; each unsigned label attributed 0, combo updates 1, active writes 0 both | 7.474 → 2.977 ms (60.2% lower), ten warmed mock runs |

### Qualification stage instrumentation and snapshot
Explicit per-local qualification stage monotonic elapsed_ms and row counts are retained on the packet for future measurement; scope excludes persistence, PM and fill. No stage overlap/new provider concurrency. Exact successful retained source snapshots only; consumers receive independent deep copies so mutation cannot leak. Empty successful rows are frozen too; malformed payload or failed read leaves the later consumer's retry opportunity. When a completed Pharma result is attached to the full cycle, it is a different selection/ranking contract, not substituted for the Options retained source. Thus the read reduction only applies to fallback qualification (not claimed across full-cycle source inputs).

### Pharma active/track records
A research score >=80 no longer generates automatic fictitious position records. Existing records retained as legacy unverified; active/closed show unknown broker P&L, with passive display reads (no price-provider pull). Explicit manual user-input research prices may yield a hypothetical research return, never a realized broker outcome. Distinct drug/date observations, ambiguous close rejected, retry idempotence and separate research identity. Existing decision and option review remains. Remaining issue for next patch: old PG document keys in other Pharma calendar/PM/option tables can collide on same ticker/date across drugs; do not claim repaired by this patch.

### Tail Hunter
Exact OCC root/C/expiry/strike, positive signed delta, explicit count observations, unique chain row, uncrossed positive quote and truthful provider/quote receipt. No model-estimated date, unsigned OI wall or call volume counts as independent direction evidence. The current source does not prove a forward directional setup; retain research candidates and gate reasons, including legacy queued manual readiness as unverified; preserve monitoring/exit paths and no new entry authority.

### Learning
Flow labels removed from per-signal/combination/entry/phase proposal attribution, not from historical cash/realized outcome books. Quarantine mixed observation entire rather than retroactively crediting remaining signal labels; exact PM join still retains matched outcomes and independent specialist unaffected. Only versioned clean combo cache projection; legacy weights cannot supply unsupported flow credit, no active config/history mutation. 42 synthetic winners out of 84 unchanged (50%); 100% apparent WR in clean subset is deliberate fixture construction, not evidence of an edge. Remaining source lineage for unrelated historical labels is not proven; next patch must address stale current-policy aggregate cache rows that could persist after a later successful run no longer qualifies them.

Live read-only verification: laptop initially offline, online at 05:06:22 ET. Already-rendered Early Finding showed PRE-MARKET, sync 04:03 ET, HALTED/BLOCK/UNKNOWN/HALT, discovery DOWN, scan unavailable/Refresh disabled, age reference Dec29 18:09. Last verified saved scan Dec29 15:02 ET 27 hits/42 unique/24 snapshots. No new runtime/full-cycle/PM/fill verification; no reload, navigation, or state-changing action. Existing deployment blockers remain; main unchanged and no VPS release.
