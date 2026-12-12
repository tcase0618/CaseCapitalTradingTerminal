import { useState } from "react";
import { RefreshCw } from "lucide-react";
import { API } from "../config";
import useDisplayResource from "../hooks/useDisplayResource";
import { Card, tokens } from "./CrtShell";

const value = n => typeof n === "number" && Number.isFinite(n) ? `${n.toFixed(2)}%` : "—";
const dollars = n => typeof n === "number" && Number.isFinite(n) ? `${n < 0 ? "−" : ""}$${Math.abs(n).toFixed(2)}` : "—";

export default function EquityShadowLab() {
  const read = useDisplayResource(`${API}/portfolio_manager/equity-shadow/status`, 300000);
  const holds = useDisplayResource(`${API}/portfolio_manager/forward-holds/status`, 300000);
  const [strategy, setStrategy] = useState("");
  const [horizon, setHorizon] = useState(3);
  const data = read.data || {};
  const coverage = Array.isArray(data.strategy_coverage) ? data.strategy_coverage : [];
  const cards = (Array.isArray(data.strategy_scorecards) ? data.strategy_scorecards : []).filter(r =>
    r && r.horizon_sessions === horizon && (!strategy || r.strategy_id === strategy));
  const bins = Object.entries(data.calibration || {}).filter(([key, row]) => row && (!strategy || key.startsWith(`${strategy}|`)));
  const evidence = (Array.isArray(data.recent_evidence) ? data.recent_evidence : []).filter(r => r && (!strategy || r.strategy_id === strategy));
  const cell = { padding: "8px", borderBottom: tokens.hairline, textAlign: "left", whiteSpace: "nowrap" };
  return <Card title="EQUITY SHADOW LAB">
    <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center", color: tokens.muted, padding: 10 }}>
      <span>SHADOW ONLY · LIVE RULES UNCHANGED</span>
      <select aria-label="Shadow strategy" value={strategy} onChange={e => setStrategy(e.target.value)} style={{ maxWidth: "100%", color: tokens.labelLight, background: tokens.cardBg }}>
        <option value="">All strategies</option>
        {coverage.filter(r => r?.strategy_id).map(r => <option key={r.strategy_id} value={r.strategy_id}>{r.strategy_id} · {r.mature_episodes || 0} mature</option>)}
      </select>
      <div role="group" aria-label="Holding sessions">{[1, 3, 5, 10].map(n => <button key={n} aria-pressed={horizon === n} onClick={() => setHorizon(n)} style={{ color: horizon === n ? tokens.accent : tokens.muted, background: "transparent", border: tokens.hairline, padding: "6px 9px" }}>{n} sessions</button>)}</div>
      <button aria-label="Refresh shadow research" title="Refresh shadow research" onClick={() => { read.refresh(); holds.refresh(); }} style={{ background: "transparent", color: tokens.accent, border: 0 }}><RefreshCw size={15} /></button>
    </div>
    {read.error && <div role="alert">Shadow research unavailable. Last successful view retained.</div>}
    <div style={{ padding: 10, fontSize: 12, color: tokens.labelLight }}>FORWARD HOLD COMPARISON · {holds.data?.stale ? "UPDATE OVERDUE" : holds.data?.registered_at ? "REGISTERED" : "AWAITING REGISTRATION"}</div>
    {holds.error && <div role="alert">Forward holding comparison unavailable.</div>}
    <div style={{ overflowX: "auto", maxWidth: "100%" }}><table style={{ width: "100%", fontSize: 12, borderCollapse: "collapse" }}>
      <thead><tr>{["Policy", "Paired closes / 30", "Entry days / 10", "Tickers / 10", "Current actual", "Challenger modeled", "SPY modeled", "Evidence"].map(s => <th key={s} style={cell}>{s}</th>)}</tr></thead>
      <tbody>{(Array.isArray(holds.data?.strategies) ? holds.data.strategies : []).map(r => <tr key={r.strategy_id}>
        <td style={cell}>{r.strategy_id === "CORE" ? "Core · next open / 10 sessions" : "Day-2 · fill / first session close"}</td>
        <td style={cell}>{r.fully_paired_closed ?? "—"} / 30</td><td style={cell}>{r.distinct_entry_days ?? "—"} / 10</td><td style={cell}>{r.distinct_tickers ?? "—"} / 10</td>
        <td style={cell}>{dollars(r.comparisons?.["100"]?.current_actual_pnl)}</td><td style={cell}>{dollars(r.comparisons?.["100"]?.challenger_modeled_pnl)}</td><td style={cell}>{dollars(r.comparisons?.["100"]?.spy_modeled_pnl)}</td>
        <td style={{ ...cell, whiteSpace: "normal", minWidth: 160 }} title={(r.reasons || []).join("; ")}>{r.judgment === "READY_FOR_MANUAL_EVIDENCE_REVIEW" ? "Ready for evidence review" : "Collecting / inconclusive"}{r.proxy_spy_entries > 0 ? " · SPY minute proxy" : ""}</td>
      </tr>)}</tbody></table></div>
    <div style={{ overflowX: "auto", maxWidth: "100%" }}>
      <table style={{ width: "100%", fontSize: 12, borderCollapse: "collapse" }}><thead><tr>{["Strategy", "PM population", "Episodes", "Baseline net", "Daily ratchet net", "Relative strength / opportunity", "RS + ratchet / opportunity", "SPY net"].map(s => <th key={s} style={cell}>{s}</th>)}</tr></thead>
        <tbody>{cards.map(r => <tr key={`${r.strategy_id}:${horizon}:${r.selection_population}`}><td style={cell}>{r.strategy_id}</td><td style={cell}>{r.selection_population || "Unknown"}</td><td style={cell}>{r.episodes}</td><td style={cell}>{value(r.baseline_mean_net_pct)}</td><td style={cell}>{value(r.daily_ratchet_mean_net_pct)}</td><td style={cell}>{value(r.relative_strength_mean_per_opportunity_pct)}</td><td style={cell}>{value(r.relative_strength_ratchet_mean_per_opportunity_pct)}</td><td style={cell}>{value(r.mean_matched_spy_net_pct)}</td></tr>)}</tbody>
      </table>
    </div>
    {!cards.length && <div style={{ padding: 14, color: tokens.muted }}>{read.data ? "Awaiting nonoverlapping, ten-session-mature observations." : "Loading shadow research…"}</div>}
    <div style={{ color: tokens.muted, padding: 10, fontSize: 11 }}>MODELED DAILY RETURNS · 100 BPS COST · NOT ACTUAL FILLS</div>
    <div style={{ overflowX: "auto", maxWidth: "100%" }}><table style={{ width: "100%", fontSize: 12 }}><thead><tr><th style={cell}>Calibration bin</th><th style={cell}>Samples</th><th style={cell}>Observed win rate</th><th style={cell}>Shadow probability</th></tr></thead>
      <tbody>{bins.map(([key, r]) => <tr key={key}><td style={cell}>{key}</td><td style={cell}>{r.samples}</td><td style={cell}>{value(typeof r.observed_win_rate === "number" ? r.observed_win_rate * 100 : null)}</td><td style={cell}>{r.status === "SHADOW_ESTIMATE" ? value(r.smoothed_win_probability * 100) : "Insufficient data"}</td></tr>)}</tbody></table></div>
    <div style={{ overflowX: "auto", maxWidth: "100%" }}><table style={{ width: "100%", fontSize: 12 }}><thead><tr>{["Latest evidence", "Strategy", "Live PM points", "Shadow overlap points", "Label count", "Evidence families", "Direction conflicts"].map(s => <th key={s} style={cell}>{s}</th>)}</tr></thead>
      <tbody>{evidence.map(r => <tr key={`${r.ticker}:${r.strategy_id}:${r.observed_at}`}><td style={cell}>{r.ticker}</td><td style={cell}>{r.strategy_id}</td><td style={cell}>{r.pm_score ?? "—"}</td><td style={cell}>{r.evidence_audit?.shadow_overlap_adjusted_points ?? "—"}</td><td style={cell}>{r.evidence_audit?.raw_label_count ?? "—"}</td><td style={cell}>{r.evidence_audit?.evidence_family_count ?? "—"}</td><td style={cell}>{(r.evidence_audit?.direction_conflicts || []).join(", ") || "—"}</td></tr>)}</tbody></table></div>
  </Card>;
}
