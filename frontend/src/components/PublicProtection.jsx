import React from "react";
import { API } from "../config";
import useDisplayResource from "../hooks/useDisplayResource";
import { Card, tokens } from "./CrtShell";

const fmt=v => typeof v==="number" && Number.isFinite(v) ? v.toFixed(2) : "UNKNOWN";
const validStamp=(v, now=Date.now()) => typeof v==="string" && /(?:Z|[+-]\d\d:\d\d)$/.test(v) && !Number.isNaN(Date.parse(v)) && now-Date.parse(v)>=0 && now-Date.parse(v)<=180000;
export function ProtectionEvidence({data,error,now=Date.now()}) {
  const verified=!error && data?.ok===true && data?.status==="SAVED_EVIDENCE" && validStamp(data?.observed_at, now) && Array.isArray(data?.rows) && data.count===data.rows.length;
  const rows=verified ? data.rows : [];
  const valid=verified && rows.every(r=>r && typeof r.ticker==="string" && typeof r.status==="string");
  return <Card title="PUBLIC PROTECTION · SAVED EVIDENCE">
    {!valid ? <div role="status" style={{color:"#fbbf24"}}>UNVERIFIED — Public protection evidence missing, stale, or unavailable. This is not zero exposure.</div>
      : <div role="status" style={{color:tokens.muted}}>{rows.length===0?"Verified empty saved broker snapshot":`${rows.length} saved Public position observations`} · {data.observed_at} · Not a guaranteed fill.</div>}
    {valid && rows.length>0 && <div style={{display:"grid",gap:8,marginTop:8}}>
      {rows.map((r,i)=><div key={`${r.ticker}-${i}`} style={{display:"flex",flexWrap:"wrap",gap:"6px 12px",borderTop:tokens.hairline,paddingTop:8,fontSize:11}}>
         <strong style={{color:tokens.labelLight}}>{r.ticker}</strong><span style={{color:"#fbbf24"}}>{r.status.replaceAll("_"," ")}</span>
         <span>Ledger stop {fmt(r.ledger_stop)}</span><span>Observed native stop {fmt(r.native_stop_price)}</span><span>Peak {fmt(r.peak)}</span><span>Ratchet {fmt(r.ratchet_level)}</span>
         <span style={{color:tokens.muted}}>Monitor {r.monitor_at||"UNKNOWN"} · Order check {r.order_checked_at||"UNKNOWN"}</span>
      </div>)}
    </div>}
  </Card>;
}
export default function PublicProtection() {
  const read=useDisplayResource(`${API}/position_monitor/public_protection`,60000);
  return <ProtectionEvidence data={read?.data} error={read?.error} />;
}
