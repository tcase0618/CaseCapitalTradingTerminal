import { useState } from "react";
import { API } from "../config";
import useDisplayResource from "../hooks/useDisplayResource";
import { Card, CrtShell, Stat, tokens } from "./CrtShell";

const { accent, accent2, labelLight, cardBg, hairline } = tokens;
const control = { background: cardBg, color: labelLight, border: hairline, padding: "7px 10px", maxWidth: "100%" };
const grid = { display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(min(100%,145px),1fr))", gap: 8 };
const key = "case-capital.early-finding.watch.v1";
const clock = value => value ? new Date(value).toLocaleString("en-US", {
  timeZone: "America/New_York", month: "short", day: "numeric", year: "numeric",
  hour: "2-digit", minute: "2-digit", hour12: false,
}) + " ET" : "Unknown";
const price = event => event.price == null ? "Unknown" : "$" + event.price;
const tags = event => event.signals.map(s => s.replaceAll("_", " ")).join(" · ") || "No tags recorded";

export function age(value, now, limit) {
  const minutes = (Date.parse(now) - Date.parse(value)) / 60000;
  if (!(minutes >= 0)) return "Unknown";
  return (minutes > limit ? "Stale" : "Recent") + " · " + Math.floor(minutes) + "m";
}

const questions = {
  insider_cluster_buy: "Insider activity · Were purchases discretionary, and how large were they relative to holdings?",
  high_short_interest: "Short interest · Check the reporting date, float and days to cover. High short interest alone cannot establish a squeeze.",
  upcoming_earnings: "Earnings · Confirm timing with investor relations before relying on an event window.",
  CONCENTRATION_WIN: "Contract concentration · Compare the award with annual sales and check how much is funded.",
};

function readWatch() {
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (Array.isArray(saved)) return saved.filter(t => typeof t === "string");
  } catch {}
  return [];
}

function Filter({ label, options, value, change }) {
  return <select style={control} aria-label={label} value={value} onChange={e => change(e.target.value)}>
    {options.map(option => <option key={option}>{option}</option>)}
  </select>;
}

function Finding({ row, now, watched, toggle, partial }) {
  const [hit, prior] = row.events;
  const returned = prior && prior.index > hit.index + 1 && !partial;
  const quoteAge = hit.warning || hit.price == null ? "Unverified" : age(hit.quoted, now, 15);
  return <div style={{ borderTop: hairline, padding: "14px 0" }}>
    <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
      <details style={{ flex: 1, minWidth: 0 }}>
        <summary style={{ cursor: "pointer", color: labelLight }}>
          <strong style={{ color: accent, fontSize: 15 }}>{row.ticker}</strong>
          {" · "}{hit.index ? "Prior hit" : "Latest scan"} · {hit.period} · {clock(hit.at)}
          <div style={{ ...grid, marginTop: 6 }}>
            <span style={{ color: accent2 }}>{hit.screen} · {tags(hit)}</span>
            <span>Score {hit.score ?? "—"} · {price(hit)}<br/>Quote {quoteAge}</span>
            <span>{row.events.length} scan(s) · {returned ? "Returned after gap" : prior ? "Repeat" : "First in window"}<br/>Avg vol {hit.average_volume?.toLocaleString() ?? "Unknown"}</span>
          </div>
        </summary>
        <div style={{ marginTop: 12, padding: 12, background: cardBg }}>
          <b>{hit.screen}</b> · {hit.conflict ? "Conflicting copies. Showing first record." : hit.screen === "Unknown" ? "Missing or malformed signal list." : hit.signals.length + " distinct scanner tags against a minimum of 2."}
          {hit.signals.map(tag => <div key={tag} style={{ margin: "6px 0", color: accent2 }}>
            {questions[tag] && typeof questions[tag] === "string" ? questions[tag] : tag + " · Verify the source, date and scale of this signal."}
          </div>)}
          <div>Price source {hit.source || "Unknown"} · {clock(hit.quoted)} · {hit.warning || quoteAge}</div>
          <div>Short float {hit.short_float_pct == null ? "Unknown" : hit.short_float_pct + "%"} · Avg volume source {hit.volume_source || "Unknown"} · Volume as of unknown</div>
          <div>Catalyst date unverified · No linked confirmation in this view</div>
          {returned && <div>Absent for {prior.index - hit.index - 1} saved scan(s) since {clock(prior.at)}.</div>}
          {row.events.map(e => <div key={e.at} style={{ borderTop: hairline, marginTop: 8, paddingTop: 8 }}>
            {clock(e.at)} · {e.period} · {e.screen} · {tags(e)} · Score {e.score ?? "—"} · {price(e)} · Quote {clock(e.quoted)}
          </div>)}
        </div>
      </details>
      <button style={{ ...control, color: watched ? accent : labelLight }} aria-pressed={watched} onClick={toggle}>{watched ? "Saved" : "+ Watch"}</button>
    </div>
  </div>;
}

export default function EarlyFindingPage() {
  const { data, loading, error, refresh, refreshing } = useDisplayResource(API + "/scan/early_finding", 60000);
  const [watch, setWatch] = useState(readWatch);
  const [volatile, setVolatile] = useState(false);
  const [query, setQuery] = useState("");
  const [period, setPeriod] = useState("All periods");
  const [screen, setScreen] = useState("All outcomes");
  const [lane, setLane] = useState("All lanes");
  const [sort, setSort] = useState("Last observed");
  const [saved, setSaved] = useState(false);
  function toggle(ticker) {
    const next = watch.includes(ticker) ? watch.filter(t => t !== ticker) : [...watch, ticker];
    setWatch(next);
    try { localStorage.setItem(key, JSON.stringify(next)); } catch { setVolatile(true); }
  }
  const valid = !error && Array.isArray(data?.rows) && data.rows.every(r =>
    typeof r?.ticker === "string" && Array.isArray(r.events) && r.events.length && r.events.every(e => Array.isArray(e?.signals)));
  const rows = valid ? data.rows : [];
  const available = valid && data.latest;
  const lanes = [...new Set(rows.flatMap(row => row.events[0].signals))].sort();
  const visible = rows.filter(({ ticker, events: [hit] }) =>
    (!saved || watch.includes(ticker)) && ticker.includes(query.trim().toUpperCase()) &&
    (lane === "All lanes" || hit.signals.includes(lane)) &&
    (period === "All periods" || hit.period === period) && (screen === "All outcomes" || hit.screen === screen));
  if (sort === "Ticker A–Z") visible.sort((a,b) => a.ticker.localeCompare(b.ticker));
  if (sort === "Most scans") visible.sort((a,b) => b.events.length - a.events.length);
  const missing = watch.filter(t => !rows.some(r => r.ticker === t));
  return <CrtShell title="EARLY FINDING">
    <div style={{ display: "grid", gap: 16, fontSize: 12, lineHeight: 1.65, color: labelLight, overflowWrap: "anywhere", minWidth: 0 }}>
      <div style={grid}>
        <Stat label="LATEST HITS" value={available ? data.latest_count : "—"} color={accent} accentBar />
        <Stat label="UNIQUE" value={available ? rows.length : "—"} sub="SCAN WINDOW"/>
        <Stat label="PASS" value={available ? rows.filter(r => r.events[0].screen === "Pass").length : "—"} color={accent2} sub="LAST OBSERVATION"/>
        <Stat label="WATCHLIST" value={watch.length} sub={volatile ? "IN MEMORY" : "THIS BROWSER"}/>
      </div>
      <Card title="SCAN EVIDENCE" action={<button style={control} disabled={refreshing} onClick={() => refresh()}>Refresh</button>}>
        <div role="status" style={{ color: accent }}>
          {loading ? "Loading saved scans…" : !valid ? "Scan unavailable · status unknown" : !available ? "No usable snapshot · coverage unknown" :
            <>Saved scanner · {clock(data.latest)} · {age(data.latest, data.as_of, 60)} · {data.snapshots} snapshots
              {data.latest_count === 0 && !data.invalid && " · No hits in latest saved scan"}</>}
          {!!data?.invalid && <> · Partial coverage · {data.invalid} invalid records skipped</>}
          {!!data?.duplicates && <> · {data.duplicates} duplicate rows collapsed</>}
        </div>
        <div>Research only · Up to 24 saved scans. Pass requires two distinct signal tags. The scanner already filters for this, so failures may be rare. Scores can include model adjustments or defaults. They do not measure probability or PM approval.</div>
        <div>Each tag is a research lane. Expand a ticker for questions and evidence. Filters use its last observation. Current session includes extended hours on today's NYSE trading date. Repeats can reflect unchanged signals. Signal dates and live volume may be unavailable.</div>
        <div>Age at {clock(data?.as_of)} · Stale after 60m for scans and 15m for quotes. Atlas experiments are research only and excluded from this screen. No order routing.</div>
      </Card>
      <Card title={saved ? "WATCHLIST" : "DISCOVERY"} action={<button style={control} onClick={() => setSaved(!saved)}>{saved ? "Show all" : "Watchlist"}</button>}>
        <div style={{ ...grid, marginBottom: 12 }}>
          <input style={control} aria-label="Ticker" placeholder="Find ticker" value={query} onChange={e => setQuery(e.target.value)}/>
          <Filter label="Period" options={["All periods","Current session","Earlier","Off session","Unknown"]} value={period} change={setPeriod}/>
          <Filter label="Signal lane" options={["All lanes", ...new Set([...lanes, ...(lane === "All lanes" ? [] : [lane])])]} value={lane} change={setLane}/>
          <Filter label="Outcome" options={["All outcomes","Pass","Fail","Unknown"]} value={screen} change={setScreen}/>
          <Filter label="Sort" options={["Last observed","Ticker A–Z","Most scans"]} value={sort} change={setSort}/>
        </div>
        {available && !visible.length && (rows.length ? "No matches for these filters." : data.invalid ? "No usable rows." : "No hits in the saved window.")}
        {saved && missing.map(t => <div key={t}>{t} · No observation available <button style={control} onClick={() => toggle(t)}>Remove</button></div>)}
        {visible.map(row => <Finding key={row.ticker} row={row} now={data.as_of} partial={data.invalid} watched={watch.includes(row.ticker)} toggle={() => toggle(row.ticker)}/>)}
      </Card>
    </div>
  </CrtShell>;
}
