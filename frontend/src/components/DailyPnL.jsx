import React from "react";
import { API } from "../config";
import useDisplayResource from "../hooks/useDisplayResource";
import { Card, tokens } from "./CrtShell";

const fmt = v => Number.isFinite(v) ? v.toLocaleString("en-US", { style: "currency", currency: "USD" }) : "Unknown";
const et = v => v && Number.isFinite(Date.parse(v)) ? new Date(v).toLocaleString("en-US", { timeZone: "America/New_York", month: "short", day: "numeric", hour: "numeric", minute: "2-digit", second: "2-digit", timeZoneName: "short" }) : "Unknown";
const parts = {
  external_flows: "Net external flows", realized_trade_gross: "Realized trade P&L before fees",
  trade_fees: "Execution fees", other_account_fees: "Other account fees", other_posted_activity: "Other posted activity",
  open_pnl_change_gross: "Change in open P&L before fees", unexplained_residual: "Unexplained residual",
};

export function DailyPnLEvidence({ data, error, dateControl }) {
  const p = data?.closing_protection;
  const e = data?.execution_summary;
  return <Card title="PUBLIC DAILY P&L" action={dateControl}>
    {error || !data ? <div role="status">{error ? "Saved reconciliation unavailable" : "Loading saved reconciliation"}</div> : <>
      <div style={{color: tokens.muted, overflowWrap: "anywhere"}}>
        {data.date} · {data.window === "REGULAR_SESSION_TO_DATE" ? "Session to date" : "Regular session"} · {data.status}
      </div>
      <div style={{color: tokens.muted}}>Regular-session equity change, not Public’s 1D return. Prior-close to opening movement is excluded.</div>
      <dl style={{display:"grid", gridTemplateColumns:"minmax(0, 1fr) auto", gap:"6px 12px", fontSize:12}}>
        {[[`Opening equity · ${et(data.opening?.ledger_cutoff || data.opening?.timestamp)}`, fmt(data.opening?.equity)],
          [`Closing equity · ${et(data.closing?.ledger_cutoff || data.closing?.timestamp)}`, fmt(data.closing?.equity)],
          ["Account equity change", `${fmt(data.equity_change)}${Number.isFinite(data.equity_change_pct) ? ` (${data.equity_change_pct.toFixed(2)}%)` : ""}`],
          ...Object.entries(parts).map(([k,label]) => [label, fmt(data.components?.[k])])].map(([label,value]) =>
          <React.Fragment key={label}><dt style={{overflowWrap:"anywhere"}}>{label}</dt><dd style={{margin:0, textAlign:"right", fontVariantNumeric:"tabular-nums"}}>{value}</dd></React.Fragment>)}
      </dl>
      <div style={{color: tokens.muted}}>Equity cutoffs use broker receipt times when known, not guaranteed server valuation times. Saved rows: {et(data.opening?.timestamp)} · {et(data.closing?.timestamp)}.</div>
      <div style={{color: tokens.muted}}>Accounting {et(data.accounting_at)} · {data.posted_rows ?? "Unknown"} posted records</div>
      {p && <div style={{color:tokens.muted}}>Closing snapshot: {p.whole_share_with_working_broker_stop} whole-share holdings with working broker stops · {p.whole_share_without_verified_stop} whole-share without a verified stop · {p.fractional_or_mixed} fractional or mixed. Monitoring and fills not inferred.</div>}
      {e && <div style={{color:tokens.muted}}>Mean fill vs. arrival midpoint: {Number.isFinite(e.mean_fill_vs_arrival_mid_pct) ? `${e.mean_fill_vs_arrival_mid_pct.toFixed(2)}%` : "Unknown"} ({e.drift_count}/{e.buy_postings} buys). Exit postings: {e.broker_stop_exit_postings} broker stop · {e.monitored_limit_exit_postings} monitored limit · {e.unclassified_exit_postings} unclassified.</div>}
      {(data.notes || []).map(note => <div key={note} style={{color:"#fbbf24", overflowWrap:"anywhere"}}>{note}</div>)}
    </>}
  </Card>;
}

export default function DailyPnL() {
  const [day, setDay] = React.useState("");
  const query = day ? `?day=${encodeURIComponent(day)}` : "";
  const result = useDisplayResource(`${API}/public/accounting/daily-pnl${query}`, 60000);
  return <DailyPnLEvidence data={result?.data} error={result?.error}
    dateControl={<input type="date" aria-label="P&L session date" value={day} onChange={event => setDay(event.target.value)} />} />;
}
