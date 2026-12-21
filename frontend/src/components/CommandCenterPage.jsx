import PublicProtection from "./PublicProtection";
import { guardedPost } from "./guardedPost";
import ScanEvidence, { cycleResult } from "./ScanEvidence";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Download, Search, RefreshCw } from "lucide-react";
import { displayResource } from "../hooks/useDisplayResource";
import { Link } from "react-router-dom";

import { API } from "../config";
import { toast } from "sonner";
import { CrtShell, tokens } from "./CrtShell";
import { DataConfidenceStrip, DataTableShell, SourceBadge } from "./Institutional";

const { accent, accent2, dim, muted, labelLight, hairline, pageBg } = tokens;

function finiteValue(value) {
  if (value == null || typeof value === "boolean" || String(value).trim() === "") return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function knownTotal(rows, field) {
  if (!rows) return null;
  const values = rows.map(row => finiteValue(row[field]));
  return values.some(value => value == null) ? null : values.reduce((sum, value) => sum + value, 0);
}

function knownSum(...values) {
  return values.some(value => value == null) ? null : values.reduce((sum, value) => sum + value, 0);
}

const scanCommands = [
  {
    id: "full_terminal",
    label: "Full Terminal Scan",
    endpoint: "/scan/full_terminal",
    method: "post",
    complete: d => cycleResult(d).detail,
  },
  { id: "main", label: "Full Signal Scan", endpoint: "/scan/run", method: "post", complete: d => `${d.results?.length || 0} targets` },
  { id: "gov", label: "Gov Contracts Scan", endpoint: "/scan/gov", method: "post", complete: d => `${d.results?.length || 0} contract plays` },
  { id: "pharma", label: "Pharma PDUFA Scan", endpoint: "/pharma/scan", method: "post", complete: d => `${d.results?.length || 0} PDUFA rows` },
  { id: "pharma_shock", label: "Pharma Catalyst Shock Sweep", endpoint: "/pharma/shocks/scan", method: "post", complete: d => `${d.candidate_count || 0} shocks / ${d.hot_count || 0} hot` },
  { id: "lottery", label: "Lottery Scan", endpoint: "/lottery/scan", method: "post", complete: d => `${d.count || d.results?.length || 0} candidates` },
  {
    id: "dispatch",
    label: "Dispatch Latest To Telegram",
    endpoint: "/scan/dispatch",
    method: "post",
    complete: d => `${d.messages_sent || 0}/${d.messages_built || 0} messages / ${d.result_count || 0} targets / ${fmtTime(d.scan_finished_at)}`,
    validate: d => Number(d.messages_built || 0) > 0 && Number(d.messages_sent || 0) === Number(d.messages_built || 0),
    failure: d => `Telegram sent ${d.messages_sent || 0}/${d.messages_built || 0} messages`,
  },
  { id: "learning", label: "Run Learning Cycle", endpoint: "/learning/run", method: "post", complete: d => d.skipped ? `skipped: ${d.reason}` : `${d.trades || 0} trades` },
  { id: "pnl", label: "Refresh P&L", endpoint: "/pnl/refresh", method: "post", complete: d => `${d.signals_refreshed || 0} signals` },
  { id: "backtest", label: "Seed Backtest", endpoint: "/backtest/seed", method: "post", complete: d => `${d.written || 0} rows` },
];

function fmtMoney(v) {
  const n = finiteValue(v);
  if (n == null) return "--";
  return `$${Math.round(n).toLocaleString()}`;
}

function fmtMoney2(v) {
  const n = finiteValue(v);
  if (n == null) return "--";
  const sign = n > 0 ? "+" : n < 0 ? "-" : "";
  return `${sign}$${Math.abs(n).toLocaleString(undefined, { maximumFractionDigits: 2, minimumFractionDigits: 2 })}`;
}

function fmtPct(v) {
  if (v == null || v === "") return "--";
  const n = Number(v);
  if (!Number.isFinite(n)) return "--";
  const pct = Math.abs(n) <= 1 ? n * 100 : n;
  return `${pct >= 0 ? "+" : ""}${pct.toFixed(2)}%`;
}

function fmtTime(v) {
  if (!v) return "--";
  const d = new Date(v);
  if (Number.isNaN(d.getTime())) return String(v).slice(0, 19);
  return d.toLocaleString("en-US", {
    timeZone: "America/New_York",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function qualityForIntegration(i) {
  if (!i) return { label: "UNKNOWN", color: muted };
  const quality = String(i.quality || "").toLowerCase();
  if (quality === "live") return { label: "LIVE", color: "#4ade80" };
  if (quality === "fallback") return { label: "FALLBACK", color: "#fbbf24" };
  if (quality === "unchecked") return { label: "UNCHECKED", color: "#a78bfa" };
  if (quality === "optional") return { label: "OPTIONAL", color: muted };
  if (quality === "down") return { label: "DOWN", color: "#f87171" };
  if (i.ok) return { label: "LIVE", color: "#4ade80" };
  return { label: "DOWN", color: "#f87171" };
}

function missionState(loading, ok, readyLabel, blockedLabel) {
  if (loading) return { value: "SYNCING", color: muted };
  if (ok == null) return { value: "UNKNOWN", color: muted };
  return ok ? { value: readyLabel, color: "#4ade80" } : { value: blockedLabel, color: "#f87171" };
}

function riskLevel(pos) {
  if (pos?.unverified) return { label: "UNKNOWN", color: muted };
  if (pos?.below_stop) return { label: "STOP", color: "#f87171" };
  if (pos?.instrument === "OPTION") {
    const plpc = positionReturnPct(pos);
    if (plpc != null) {
      if (plpc <= -15) return { label: "HIGH", color: "#f87171" };
      if (plpc <= -5) return { label: "MED", color: "#fbbf24" };
      return { label: "LOW", color: "#8cc665" };
    }
  }
  const dist = pos?.dist_to_stop_pct == null || pos?.dist_to_stop_pct === "" ? NaN : Number(pos.dist_to_stop_pct);
  if (Number.isFinite(dist)) {
    if (dist <= 1) return { label: "HIGH", color: "#f87171" };
    if (dist <= 3) return { label: "MED", color: "#fbbf24" };
    return { label: "LOW", color: "#8cc665" };
  }
  if (pos?.unrealized_plpc == null && pos?.unrealized_intraday_plpc == null) return { label: "UNKNOWN", color: muted };
  const plpc = positionReturnPct(pos);
  if (plpc == null) return { label: "UNKNOWN", color: muted };
  if (plpc <= -10) return { label: "HIGH", color: "#f87171" };
  if (plpc <= -4) return { label: "MED", color: "#fbbf24" };
  return { label: "LOW", color: "#8cc665" };
}

function stopDistanceLabel(pos) {
  if (pos?.unverified) return "UNVERIFIED";
  if (pos?.instrument === "OPTION") {
    const plpc = positionReturnPct(pos);
    return plpc == null ? "OPT MARK" : `${plpc >= 0 ? "+" : ""}${plpc.toFixed(2)}% P/L`;
  }
  if (pos?.below_stop) return "BREACHED";
  const dist = pos?.dist_to_stop_pct == null || pos?.dist_to_stop_pct === "" ? NaN : Number(pos.dist_to_stop_pct);
  if (Number.isFinite(dist)) return `${dist >= 0 ? "+" : ""}${dist.toFixed(2)}%`;
  return pos?.current_stop > 0 ? "DIST --" : "NO STOP";
}

function stopDistanceColor(pos) {
  if (pos?.below_stop) return "#f87171";
  if (pos?.instrument === "OPTION") {
    const plpc = positionReturnPct(pos);
    if (plpc == null) return muted;
    if (plpc <= -15) return "#f87171";
    if (plpc <= -5) return "#fbbf24";
    return "#4ade80";
  }
  const dist = pos?.dist_to_stop_pct == null || pos?.dist_to_stop_pct === "" ? NaN : Number(pos.dist_to_stop_pct);
  if (!Number.isFinite(dist)) return muted;
  if (dist <= 1) return "#f87171";
  if (dist <= 3) return "#fbbf24";
  return "#4ade80";
}

export function positionReturnPct(pos) {
  const value = pos?.unrealized_pct ?? pos?.unrealized_plpc ?? pos?.unrealized_intraday_plpc;
  if (value == null || value === "" || !Number.isFinite(Number(value))) return null;
  // Public snapshot currently retains percentage points under the legacy plpc key.
  const percentUnits = pos?.unrealized_pct != null || pos?.return_units === "percent" || pos?.asset_class === "public_equity";
  return Number(value) * (percentUnits ? 1 : 100);
}

function optionRoot(symbol) {
  const m = String(symbol || "").toUpperCase().match(/^([A-Z]{1,6})\d{6}[CP]\d+/);
  return m ? m[1] : String(symbol || "").toUpperCase();
}

export function completeBook(monitor, now = Date.now()) {
  const stamp = monitor?.snapshot_at;
  const age = now - Date.parse(stamp);
  return monitor?.ok === true && typeof stamp === "string" && /(?:Z|[+-]\d\d:\d\d)$/.test(stamp)
    && age >= 0 && age <= 180000 && !monitor.protection_unverified
    && [monitor.equities, monitor.options].every(section =>
      Array.isArray(section?.positions) && section.position_count === section.positions.length
      && section.positions.every(row => typeof row?.symbol === "string" && row.symbol.trim()));
}

export function buildCommandPositions(tradeFloor, monitor) {
  if (monitor?.ok === false) return [];
  const paper = monitor?.equities?.broker === "alpaca";
  const stops = paper && Array.isArray(tradeFloor?.live_alpaca) ? tradeFloor.live_alpaca : [];
  const equities = (Array.isArray(monitor?.equities?.positions) ? monitor.equities.positions : [])
    .filter(p => p && (p.symbol || p.ticker))
    .map(p => {
      const symbol = String(p.symbol || p.ticker || "").toUpperCase();
      const matches = stops.filter(row => String(row?.symbol || row?.ticker || "").toUpperCase() === symbol);
      const unverified = !paper || p.asset_class === "public_equity" || matches.length !== 1;
      const stopRow = unverified ? {} : matches[0];
      return {
        ...stopRow,
        ...p,
        ...(unverified ? { current_stop: null, dist_to_stop_pct: null, below_stop: null, unverified: true } : {}),
        symbol,
        display_symbol: symbol,
        route_symbol: symbol,
        instrument: "EQUITY",
        position_kind: "EQ",
      };
    });
  const options = (Array.isArray(monitor?.options?.positions) ? monitor.options.positions : []).filter(p => p?.symbol).map(p => {
    const symbol = String(p.symbol || "").toUpperCase();
    const root = optionRoot(symbol);
    return {
      ...p,
      symbol,
      display_symbol: root,
      contract_symbol: symbol,
      route_symbol: root,
      instrument: "OPTION",
      position_kind: "OPT",
    };
  });
  return [...equities, ...options];
}

function normalizeEvent(row) {
  const message = row?.message || row?.event || row?.title || "System event";
  const type = String(row?.level || row?.type || row?.event_type || "INFO").toUpperCase();
  const symbol = String(row?.ticker || row?.symbol || row?.meta?.ticker || "--").toUpperCase();
  const status = type.includes("WARN") || type.includes("ALERT") ? "ALERT" : type.includes("ERROR") ? "ERROR" : "INFO";
  return { time: row?.ts || row?.created_at || row?.at, type, symbol, message, status };
}

export default function CommandCenterPage() {
  const [status, setStatus] = useState(null);
  const [scan, setScan] = useState(null);
  const [scanFunnel, setScanFunnel] = useState(null);
  const [admin, setAdmin] = useState(null);
  const [health, setHealth] = useState(null);
  const [executionGate, setExecutionGate] = useState(null);
  const [tradeFloor, setTradeFloor] = useState(null);
  const [positionMonitor, setPositionMonitor] = useState(null);
  const [pm, setPm] = useState(null);
  const [priceSource, setPriceSource] = useState(null);
  const [activity, setActivity] = useState([]);
  const [telegramEvents, setTelegramEvents] = useState([]);
  const [qualityOverview, setQualityOverview] = useState(null);
  const [launcherOpen, setLauncherOpen] = useState(false);
  const [running, setRunning] = useState(null);
  const [backendRefreshing, setBackendRefreshing] = useState(false);
  const [backendRefresh, setBackendRefresh] = useState(null);
  const [completed, setCompleted] = useState([]);
  const [initialLoad, setInitialLoad] = useState(true);
  const [loadWarning, setLoadWarning] = useState("");
  const [lastUpdated, setLastUpdated] = useState(null);
  const [workspaceView, setWorkspaceView] = useState("overview");
  const [displayRefreshing, setDisplayRefreshing] = useState(false);
  const refreshInFlight = useRef(false);
  const refreshQueued = useRef(false);
  const mounted = useRef(false);
  const displayReads = useMemo(() => [
    ["/status", setStatus], ["/scan/latest", setScan],
    ["/position_monitor/latest", setPositionMonitor], ["/portfolio_manager/latest", setPm],
    ["/scan/funnel/today", setScanFunnel], ["/admin/integration_status", setAdmin],
    ["/system/health", setHealth], ["/execution_gate/overview", setExecutionGate],
    ["/trade_floor/positions", setTradeFloor], ["/admin/price_source", setPriceSource],
    ["/activity?limit=12", data => setActivity(Array.isArray(data) ? data : [])],
    ["/telegram/events?limit=12", data => setTelegramEvents(Array.isArray(data?.events) ? data.events : Array.isArray(data) ? data : [])],
    ["/data_quality/overview", setQualityOverview],
  ], []);
  const launcherRef = useRef(null);
  const runningRef = useRef(running);
  runningRef.current = running;

  useEffect(() => {
    if (!launcherOpen) return;
    const previousFocus = document.activeElement;
    const panel = launcherRef.current;
    panel?.focus();
    const onKeyDown = event => {
      if (event.key === "Escape" && !runningRef.current) setLauncherOpen(false);
      if (event.key !== "Tab") return;
      const controls = Array.from(panel?.querySelectorAll("button:not(:disabled)") || []);
      if (!controls.length) { event.preventDefault(); panel?.focus(); return; }
      const first = controls[0];
      const last = controls[controls.length - 1];
      if (event.shiftKey && (document.activeElement === first || document.activeElement === panel)) {
        event.preventDefault(); last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || document.activeElement === panel)) {
        event.preventDefault(); first.focus();
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => { document.removeEventListener("keydown", onKeyDown); previousFocus?.focus(); };
  }, [launcherOpen]);

  const refresh = useCallback(async (force = false) => {
    if (refreshInFlight.current) {
      if (force) refreshQueued.current = true;
      return;
    }
    refreshInFlight.current = true;
    if (mounted.current) setDisplayRefreshing(true);
    const timestamps = [];
    try {
    const read = (path, setter) => {
      const resource = displayResource(`${API}${path}`, 20000);
      const cached = resource.getSnapshot();
      if (!cached.error && cached.data != null && mounted.current) setter(cached.data);
      const promise = !force && cached.updatedAt && Date.now() - cached.updatedAt < 20000 ? Promise.resolve() : resource.refresh(force);
      return promise.then(() => {
        const state = resource.getSnapshot();
        if (state.error) {
          if (mounted.current && (setter === setPositionMonitor || setter === setTradeFloor || setter === setScan || setter === setScanFunnel)) setter(null);
          throw state.error;
        }
        if (state.updatedAt) timestamps.push(state.updatedAt);
        if (mounted.current) setter(state.data);
      });
    };
    const calls = displayReads.map(([path, setter]) => read(path, setter));
    const results = await Promise.allSettled(calls);
    const failed = results.filter(result => result.status === "rejected").length;
    if (mounted.current) {
      setLoadWarning(failed ? `${failed} DATA REQUEST(S) FAILED - LAST LOADED VALUES MAY BE OUTDATED` : "");
      if (!failed && timestamps.length === calls.length) setLastUpdated(Math.min(...timestamps));
      setInitialLoad(false);
    }
    } finally {
      refreshInFlight.current = false;
      if (mounted.current) setDisplayRefreshing(false);
      if (refreshQueued.current) {
        refreshQueued.current = false;
        if (mounted.current) refresh(true);
      }
    }
  }, [displayReads]);

  useEffect(() => {
    mounted.current = true;
    const unsubscribe = displayReads.map(([path, setter]) => {
      const resource = displayResource(`${API}${path}`, 20000);
      const applySnapshot = () => {
        const state = resource.getSnapshot();
        if (mounted.current && state.error && (setter === setPositionMonitor || setter === setTradeFloor || setter === setScan || setter === setScanFunnel)) setter(null);
        else if (mounted.current && state.data != null) setter(state.data);
      };
      const off = resource.subscribe(applySnapshot, 20000);
      applySnapshot();
      return off;
    });
    refresh();
    const visibleRefresh = () => { if (document.visibilityState !== "hidden") refresh(); };
    const id = setInterval(visibleRefresh, 20000);
    document.addEventListener("visibilitychange", visibleRefresh);
    return () => { mounted.current = false; unsubscribe.forEach(off => off()); clearInterval(id); document.removeEventListener("visibilitychange", visibleRefresh); };
  }, [refresh, displayReads]);

  const livePositions = useMemo(
    () => buildCommandPositions(tradeFloor, positionMonitor),
    [tradeFloor, positionMonitor],
  );
  const [clock, setClock] = useState(Date.now);
  useEffect(() => {
    const timer = setInterval(() => setClock(Date.now()), 1000);
    return () => clearInterval(timer);
  }, []);
  const portfolioLoaded = completeBook(positionMonitor, Math.max(clock, Date.now()));
  const portfolioTotals = useMemo(() => ({
    marketValue: knownTotal(portfolioLoaded ? livePositions : null, "market_value"),
    unrealizedPl: knownTotal(portfolioLoaded ? livePositions : null, "unrealized_pl"),
  }), [livePositions, portfolioLoaded]);
  const integrations = admin?.integrations || [];
  const pmSummary = pm?.summary || {};
  const account = health?.alpaca?.account || {};
  const scannerState = missionState(initialLoad, health?.ready_for_scanning, "READY", "BLOCKED");
  const pmState = missionState(initialLoad, health?.ready_for_pm, "READY", "WAITING");
  const tradeFloorState = missionState(initialLoad, health?.ready_for_trade_floor, "ARMED", "OFFLINE");
  const gateDecision = String(executionGate?.decision || "--").toUpperCase();
  const gateColor = gateDecision === "PASS" ? "#4ade80" : gateDecision === "WATCH" ? "#fbbf24" : "#f87171";
  const topSignals = useMemo(() => {
    const rows = [...(scan?.results || [])];
    rows.sort((a, b) => (finiteValue(b.signal_score) ?? -Infinity) - (finiteValue(a.signal_score) ?? -Infinity));
    return rows.slice(0, 5);
  }, [scan]);

  const runCommand = async (cmd) => {
    if (runningRef.current) return;
    runningRef.current = cmd.id;
    setRunning(cmd.id);
    toast(`${cmd.label.toUpperCase()} INITIATED`);
    try {
      const { data } = await guardedPost(`${API}${cmd.endpoint}`);
      if (cmd.validate && !cmd.validate(data)) {
        throw new Error(cmd.failure ? cmd.failure(data) : "command validation failed");
      }
      const detail = cmd.complete(data);
      const item = { id: cmd.id, label: cmd.label, detail, at: new Date().toISOString(), ok: true };
      setCompleted(prev => [item, ...prev.filter(x => x.id !== cmd.id)].slice(0, 8));
      toast(`${cmd.label.toUpperCase()} COMPLETE - ${detail}`);
      await refresh(true);
    } catch (e) {
      const detail = e?.response?.data?.detail || e?.message || "failed";
      const item = { id: cmd.id, label: cmd.label, detail, at: new Date().toISOString(), ok: false };
      setCompleted(prev => [item, ...prev.filter(x => x.id !== cmd.id)].slice(0, 8));
      toast(`${cmd.label.toUpperCase()} NOT CONFIRMED - ${detail}`);
    } finally {
      runningRef.current = null;
      setRunning(null);
    }
  };

  const refreshBackend = async () => {
    if (backendRefreshing) return;
    setBackendRefreshing(true);
    toast("BACKEND REFRESH INITIATED");
    try {
      const { data } = await guardedPost(`${API}/admin/backend_refresh`);
      setStatus(data.status || null);
      setHealth(data.health || null);
      setAdmin({
        integrations: data.integrations || [],
        jobs: data.jobs || [],
        commands: data.commands || [],
      });
      setPriceSource(data.price_source || null);
      setBackendRefresh({ ok: true, at: data.refreshed_at || new Date().toISOString() });
      toast("BACKEND REFRESH COMPLETE");
      await refresh(true);
    } catch (e) {
      const detail = e?.response?.data?.detail || e?.message || "failed";
      setBackendRefresh({ ok: false, at: new Date().toISOString(), detail });
      toast(`BACKEND REFRESH FAILED - ${detail}`);
    } finally {
      setBackendRefreshing(false);
    }
  };

  return (
    <CrtShell title="COMMAND CENTER"
      headerRight={
        <button data-testid="launch-control-open" onClick={() => setLauncherOpen(true)} style={launchButton}>
          <span style={launchLight} />
          LAUNCH CONTROL
        </button>
      }>
      {loadWarning && <div style={{ marginBottom: 12, padding: "10px 14px", border: "1px solid #f87171", color: "#f87171", background: "rgba(248,113,113,0.08)", fontSize: 11, letterSpacing: "0.08em" }}>{loadWarning}</div>}
      {qualityOverview?.ok === false && <div style={{ marginBottom: 12, padding: "10px 14px", border: "1px solid #fbbf24", color: "#fbbf24", background: "rgba(251,191,36,0.08)", fontSize: 11, letterSpacing: "0.08em" }}>
        DATA READINESS: {qualityOverview?.trading_gate?.decision || "CHECK"} {qualityOverview?.trading_gate?.reason ? `| ${qualityOverview.trading_gate.reason}` : "| inspect QUALITY for source-level detail"}
      </div>}
      <DataConfidenceStrip
        title="TERMINAL READINESS"
        items={[
          { label: "Scanner", value: scannerState.value, color: scannerState.color },
          { label: "Portfolio Manager", value: pmState.value, color: pmState.color },
          { label: "Trade Floor", value: tradeFloorState.value, color: tradeFloorState.color },
          { label: "Execution Gate", value: gateDecision, color: gateColor },
          { label: "Execution Score", value: qualityOverview?.execution_score == null ? "--" : qualityOverview.execution_score, color: Number(qualityOverview?.execution_score || 0) >= 100 ? "#4ade80" : "#fbbf24" },
          { label: "Data Quality", value: qualityOverview?.data_score ?? qualityOverview?.score ?? "CHECKING" },
          { label: "Last Complete Sync (ET)", value: lastUpdated ? fmtTime(lastUpdated) : "--", color: loadWarning ? "#fbbf24" : accent2 },
        ]}
      />

      <PublicProtection />
      <section className="workspace-overview" aria-label="Portfolio overview">
        <div><span>HELD POSITIONS</span><strong>{portfolioLoaded ? livePositions.length : "--"}</strong><small>Equities + paper options</small></div>
        <div><span>MARKET VALUE</span><strong>{!portfolioLoaded ? "--" : fmtMoney2(portfolioTotals.marketValue).replace("+", "")}</strong><small>Combined display, not deployable cash</small></div>
        <div><span>UNREALIZED P/L</span><strong style={{ color: portfolioTotals.unrealizedPl == null ? muted : portfolioTotals.unrealizedPl < 0 ? "#f87171" : accent2 }}>{!portfolioLoaded ? "--" : fmtMoney2(portfolioTotals.unrealizedPl)}</strong><small>Open positions only</small></div>
        <div><span>TODAY'S PM APPROVALS</span><strong>{scanFunnel?.counts?.pm_approved ?? "--"}</strong><small>Approvals are not broker fills</small></div>
      </section>
      <div className="workspace-section-toolbar">
        <div className="workspace-segmented" aria-label="Command Center view">{["overview", "operations"].map(view => <button key={view} type="button" aria-pressed={workspaceView === view} onClick={() => setWorkspaceView(view)}>{view === "overview" ? "Overview" : "Operations"}</button>)}</div>
        <button type="button" className="workspace-icon-button" title="Reload displayed data" aria-label="Reload displayed data" aria-busy={displayRefreshing} disabled={displayRefreshing} onClick={() => refresh(true)}><RefreshCw size={15} /></button>
      </div>
      <div className={`command-control-grid command-center-grid workspace-view-${workspaceView}`} style={commandGrid}>
        <OpsPanel title="SCAN FUNNEL" sub="TODAY" action={<button data-testid="backend-refresh-command-center" onClick={refreshBackend} disabled={backendRefreshing} style={tinyButton(accent2)}>{backendRefreshing ? "SYNC" : "REFRESH"}</button>}>
          <ScanEvidence scan={scan} />
          <ScanFunnel scan={scan} scanFunnel={scanFunnel} pmSummary={pmSummary} gateDecision={gateDecision} livePositions={livePositions} />
        </OpsPanel>

        <OpsPanel title="LIVE POSITIONS RISK HEAT" action={<Link to="/trade-floor" style={tinyLink}>RISK VIEW</Link>}>
          {!portfolioLoaded && <div role="status">Holdings snapshot incomplete or stale. Totals unverified.</div>}
          <PositionHeat positions={livePositions} loaded={portfolioLoaded} />
        </OpsPanel>

        <OpsPanel title="QUALITY MATRIX" live action={<Link to="/quality" style={tinyLink}>DETAILS</Link>}>
          <QualityMatrix integrations={integrations} qualityOverview={qualityOverview} priceSource={priceSource} />
        </OpsPanel>

        <OpsPanel title="EVENT TAPE" sub="LIVE" action={<button onClick={() => setLauncherOpen(true)} style={tinyButton(accent)}>ALL</button>}>
          <EventTape activity={activity} completed={completed} />
        </OpsPanel>

        <OpsPanel title="TELEGRAM DISPATCH QUEUE" live wide action={<button data-testid="launch-control-inline" onClick={() => setLauncherOpen(true)} style={tinyButton("#f87171")}>OPEN LAUNCHER</button>}>
          <TelegramQueue events={telegramEvents} completed={completed} />
        </OpsPanel>

        <OpsPanel title="EXECUTION GATE" action={<Link to="/quality" style={tinyLink}>QUALITY</Link>}>
          <GateConsole executionGate={executionGate} gateDecision={gateDecision} gateColor={gateColor} />
        </OpsPanel>

        <OpsPanel title="TOP SCANNER OUTPUT" action={<Link to="/scanner" style={tinyLink}>SCANNER</Link>}>
          <TopScanner rows={topSignals} />
        </OpsPanel>

        <OpsPanel title="SYSTEM STATE" action={<Link to="/settings" style={tinyLink}>SETTINGS</Link>}>
          <SystemState
            scannerState={scannerState}
            pmState={pmState}
            tradeFloorState={tradeFloorState}
            account={account}
            pmSummary={pmSummary}
            health={health}
            backendRefresh={backendRefresh}
          />
        </OpsPanel>
      </div>

      {launcherOpen && (
        <div data-testid="launch-modal" style={modalBackdrop} onClick={() => !running && setLauncherOpen(false)}>
          <div ref={launcherRef} role="dialog" aria-modal="true" aria-labelledby="command-launch-title" tabIndex={-1} style={modalPanel} onClick={e => e.stopPropagation()}>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 12, justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <div style={{ minWidth: 0 }}>
                <div style={{ color: "#f87171", fontSize: 10, letterSpacing: "0.22em", fontWeight: 700 }}>GUARDED LAUNCH CONTROL</div>
                <div id="command-launch-title" style={{ color: labelLight, fontSize: 18, letterSpacing: 0, marginTop: 5 }}>SELECT SCAN OR SYSTEM TRIGGER</div>
              </div>
              <button onClick={() => !running && setLauncherOpen(false)} disabled={!!running} style={closeBtn}>CLOSE</button>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 260px), 1fr))", gap: 10 }}>
              {scanCommands.map(cmd => (
                <CommandButton key={cmd.id} cmd={cmd} running={running} completed={completed} onRun={runCommand} large />
              ))}
            </div>
          </div>
        </div>
      )}
    </CrtShell>
  );
}

function OpsPanel({ title, sub, action, live = false, wide = false, children }) {
  const slug = String(title || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "");
  return (
    <section aria-label={title} className={`command-panel command-panel-${slug}${wide ? " command-panel-wide" : ""}`} style={opsPanel}>
      <div className="command-panel-header" style={opsHeader}>
        <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
          <span style={opsTitle}>{title}</span>
          {sub && <span style={opsSub}>({sub})</span>}
        </div>
        <div className="command-panel-actions" style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
          {live && <span style={livePill}>RECORDED</span>}
          {action}
        </div>
      </div>
      <div className="command-panel-body" style={opsBody}>{children}</div>
    </section>
  );
}

function membership(d,key){
 const rows=d?.members?.[key];
 return d?.ok===true&&Array.isArray(rows)&&rows.every(x=>typeof x==="string"&&x.trim())?new Set(rows).size:null;
}
export function ScanFunnel({ scan, scanFunnel, pmSummary, gateDecision, livePositions }) {
  if (!scanFunnel?.counts) return <div><div className="workspace-funnel-stats" style={funnelStats}>{["SCANNED", "PM APPROVED", "GATED", "EXECUTED"].map(label => <FunnelStat key={label} label={label} value="--" color={muted} />)}</div><Empty text="Daily terminal funnel not loaded." /></div>;
  const count = key => membership(scanFunnel,key==="scanned"?"core":key);
  const scanned = count("scanned");
  const watch = count("pm_watch");
  const rejected = count("pm_rejected");
  const approved = count("pm_approved");
  const routed = count("routed");
  const unclassified = null;
  const gated = count("gated");
  const executed = count("executed");
  const bars = [
    ["Approved", approved, "#4ade80"],
    ["Watch", watch, "#fbbf24"],
    ["Rejected", rejected, "#f87171"],
    ["Unclassified", unclassified, muted],
  ];
  return (
    <div>
      <div className="workspace-funnel-stats" style={funnelStats}>
        <FunnelStat label="SCANNED" value={scanned} color={accent2} />
        <FunnelStat label="PM APPROVED" value={approved} color={accent2} />
        <FunnelStat label="GATED" value={gated} color={accent} />
        <FunnelStat label="EXECUTED" value={executed} color="#4ade80" />
      </div>
      <div>ET {String(scanFunnel.date_et || "Unknown")} · Latest core {String(scanFunnel.latest_scan_at || "Unknown")} · PM {String(scanFunnel.latest_pm_at || "Unknown")}</div>
      <div>Unique core tickers · Combined membership is a union. Gate, order and fill coverage unknown.</div>
      <div style={funnelWave} aria-hidden="true">
        {[8, 32, 62, 88].map((left, i) => <span key={left} style={{ ...funnelMarker, left: `${left}%`, background: i < 2 ? accent2 : i === 2 ? accent : "#4ade80" }} />)}
      </div>
      <div style={rejectionTitle}>PM OUTCOME BREAKDOWN</div>
      <div style={{ display: "grid", gap: 5 }}>
        {bars.map(([label, raw, color]) => {
          const value = raw;
          const pct = value != null && routed > 0 ? value / routed * 100 : null;
          return <BarRow key={label} label={label} value={value} pct={pct} color={color} />;
        })}
      </div>
      <div style={{ marginTop: 9, color: muted, fontSize: 8, letterSpacing: 0, display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 8 }}>
        <span>FULL TERMINAL ROUTED</span>
        <span style={{ color: accent2 }}>{routed ?? "--"} UNIQUE · {finiteValue(scanFunnel?.history_rows?.core) ?? "--"} CORE CYCLES</span>
      </div>
      <div style={{ marginTop: 6, color: muted, fontSize: 8, lineHeight: 1.7 }}>
        {Object.entries(scanFunnel?.families || {}).map(([family, value]) => `${family} ${value}`).join("  ·  ") || "STRATEGY HISTORY SYNCING"}
      </div>
      <div style={totalRejected}>TOTAL PM REJECTED <span>{rejected ?? "--"} ({rejected != null && routed > 0 ? (rejected / routed * 100).toFixed(1) : "--"}%)</span></div>
    </div>
  );
}

function FunnelStat({ label, value, color }) {
  return (
    <div style={{ minWidth: 0, overflowWrap: "anywhere" }}>
      <div style={tableHead}>{label}</div>
      <div style={{ color, fontSize: 20, fontWeight: 900, marginTop: 6 }}>{value ?? "--"}</div>
    </div>
  );
}

function BarRow({ label, value, pct, color = "#f87171" }) {
  return (
    <div style={barRow}>
      <span style={{ color: labelLight }}>{label}</span>
      <div style={barTrack} aria-hidden="true"><span style={{ ...barFill, background: color, width: `${pct == null ? 0 : Math.max(0, Math.min(100, pct))}%` }} /></div>
      <span style={{ color: muted, textAlign: "right", overflowWrap: "anywhere" }}>{value ?? "--"} ({pct == null ? "--" : pct.toFixed(1)}%)</span>
    </div>
  );
}

export function PositionHeat({ positions = [], loaded = true }) {
  const [sort, setSort] = useState({ key: "risk", dir: "desc" });
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const sortedRows = useMemo(() => {
    const search = query.trim().toLowerCase();
    const rows = (positions || []).filter(position => `${position.symbol} ${position.contract_symbol || ""} ${position.instrument}`.toLowerCase().includes(search));
    rows.sort((a, b) => comparePosition(a, b, sort.key, sort.dir));
    return rows;
  }, [positions, sort, query]);
  const lastPage = Math.max(0, Math.ceil(sortedRows.length / 12) - 1);
  const currentPage = Math.min(page, lastPage);
  const rows = sortedRows.slice(currentPage * 12, currentPage * 12 + 12);
  const { totalMv, totalPl, optionCount } = useMemo(() => ({
    totalMv: knownTotal(loaded ? positions : null, "market_value"),
    totalPl: knownTotal(loaded ? positions : null, "unrealized_pl"),
    optionCount: positions.filter(p => p.instrument === "OPTION").length,
  }), [positions, loaded]);
  const exportRows = () => {
    const fields = ["symbol", "instrument", "qty", "market_value", "unrealized_pl", "current_stop", "dist_to_stop_pct"];
    const escape = value => `"${String(value ?? "").replace(/"/g, '""').replace(/^[=+@-]/, "'$&")}"`;
    const csv = [fields, ...sortedRows.map(row => fields.map(field => row[field]))].map(row => row.map(escape).join(",")).join("\r\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" }));
    const link = document.createElement("a"); link.href = url; link.download = "case-capital-holdings.csv"; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  const setSortKey = (key) => {
    setSort(prev => ({ key, dir: prev.key === key && prev.dir === "desc" ? "asc" : "desc" }));
    setPage(0);
  };
  return (
    <div style={tableWrap}>
      <div className="workspace-table-toolbar"><label><Search size={14} /><input aria-label="Filter holdings" placeholder="Filter holdings" value={query} onChange={event => { setQuery(event.target.value); setPage(0); }} /></label><span>{sortedRows.length} / {positions?.length || 0} positions</span><button type="button" className="workspace-icon-button" aria-label="Export filtered holdings" title="Export filtered holdings" onClick={exportRows}><Download size={15} /></button></div>
      <DataTableShell minWidth={620}>
      <div style={heatHeader}>
        <SortHead id="symbol" sort={sort} onSort={setSortKey}>SYMBOL</SortHead>
        <SortHead id="qty" sort={sort} onSort={setSortKey}>POS</SortHead>
        <SortHead id="market_value" sort={sort} onSort={setSortKey}>MKT VALUE</SortHead>
        <SortHead id="unrealized_pl" sort={sort} onSort={setSortKey}>UNREAL P/L</SortHead>
        <SortHead id="distance" sort={sort} onSort={setSortKey}>DIST / MARK</SortHead>
        <SortHead id="risk" sort={sort} onSort={setSortKey}>RISK</SortHead>
      </div>
      {rows.map(p => {
        const risk = riskLevel(p);
        const pl = finiteValue(p.unrealized_pl);
        const symbol = p.display_symbol || p.symbol || p.ticker;
        const routeSymbol = p.route_symbol || symbol;
        return (
          <Link key={`${p.instrument || "EQUITY"}-${p.contract_symbol || p.symbol || p.ticker}`} to={`/ticker/${routeSymbol}`} style={heatRow} title={p.contract_symbol || p.symbol || p.ticker}>
            <span style={{ color: labelLight, fontWeight: 900, minWidth: 0, overflowWrap: "anywhere" }}>
              {symbol}
              <em style={heatKind}>{p.position_kind || "EQ"}</em>
            </span>
            <span>{fmtQty(p.qty ?? p.quantity)}</span>
            <span>{fmtMoney2(p.market_value).replace("+", "")}</span>
            <span style={{ color: pl == null ? muted : pl >= 0 ? "#4ade80" : "#f87171" }}>{fmtMoney2(pl)}</span>
            <span title={p.unverified ? "No verified stop for this broker holding" : p.current_stop ? `Stop $${Number(p.current_stop).toFixed(2)}` : "No stop ledger record"} style={{ color: stopDistanceColor(p) }}>{stopDistanceLabel(p)}</span>
            <span style={{ ...riskBadge, background: `${risk.color}cc`, color: "#06100b" }}>{risk.label}</span>
          </Link>
        );
      })}
      {!rows.length && <Empty text={query ? "No matching positions." : "No positions loaded."} />}
      <div style={heatFooter}>
        <span>FULL BOOK</span><span>{loaded ? positions.length : "--"} POS</span><span>{fmtMoney2(totalMv).replace("+", "")}</span><span style={{ color: totalPl == null ? muted : totalPl >= 0 ? "#4ade80" : "#f87171" }}>{fmtMoney2(totalPl)}</span><span>{loaded ? optionCount : "--"} OPT</span><span>PORTFOLIO</span>
      </div>
      </DataTableShell>
      {lastPage > 0 && <div className="workspace-pagination"><button type="button" disabled={currentPage === 0} onClick={() => setPage(currentPage - 1)}>Previous</button><span>{currentPage + 1} / {lastPage + 1}</span><button type="button" disabled={currentPage === lastPage} onClick={() => setPage(currentPage + 1)}>Next</button></div>}
    </div>
  );
}

function SortHead({ id, children, sort, onSort }) {
  return (
    <button type="button" aria-label={`Sort by ${children}${sort.key === id ? `, ${sort.dir === "asc" ? "ascending" : "descending"}` : ""}`} onClick={() => onSort(id)} style={heatSortButton}>
      {children}
      <span aria-hidden="true" style={{ width: 8, flexShrink: 0, color: sort.key === id ? accent2 : muted }}>{sort.key === id ? (sort.dir === "desc" ? "▼" : "▲") : ""}</span>
    </button>
  );
}

function fmtQty(v) {
  const n = finiteValue(v);
  if (n == null) return "--";
  if (n === 0) return "0";
  if (Math.abs(n) >= 100) return n.toFixed(0);
  if (Math.abs(n) >= 10) return n.toFixed(2).replace(/\.00$/, "");
  return n.toFixed(4).replace(/0+$/, "").replace(/\.$/, "");
}

function positionRiskRank(pos) {
  const label = riskLevel(pos).label;
  if (label === "STOP" || label === "HIGH") return 3;
  if (label === "MED") return 2;
  if (label === "LOW") return 1;
  return 0;
}

function positionDistanceValue(pos) {
  if (pos?.instrument === "OPTION") return positionReturnPct(pos) ?? -999;
  if (pos?.below_stop) return -999;
  const dist = pos?.dist_to_stop_pct == null || pos?.dist_to_stop_pct === "" ? NaN : Number(pos.dist_to_stop_pct);
  return Number.isFinite(dist) ? dist : -998;
}

function comparePosition(a, b, key, dir) {
  const mult = dir === "asc" ? 1 : -1;
  const value = (row) => {
    if (key === "symbol") return `${row.display_symbol || row.symbol || row.ticker || ""}-${row.position_kind || ""}`;
    if (key === "qty") return finiteValue(row.qty ?? row.quantity);
    if (key === "market_value") return finiteValue(row.market_value);
    if (key === "unrealized_pl") return finiteValue(row.unrealized_pl);
    if (key === "distance") return positionDistanceValue(row);
    if (key === "risk") return positionRiskRank(row);
    return 0;
  };
  const av = value(a);
  const bv = value(b);
  if (av == null || bv == null) return av == null ? (bv == null ? 0 : 1) : -1;
  if (typeof av === "string" || typeof bv === "string") return String(av).localeCompare(String(bv)) * mult;
  return ((av || 0) - (bv || 0)) * mult;
}

function QualityMatrix({ integrations, qualityOverview, priceSource }) {
  const rows = integrations || [];
  const score = qualityOverview?.score ?? qualityOverview?.overall_quality_score ?? "--";
  return (
    <div className="command-quality-matrix">
      <DataTableShell minWidth={760}>
        <div style={qualityHeader}>
          <span>DOMAIN</span><span>SOURCE / CHECK</span><span>STATUS</span><span>FRESHNESS</span><span>NOTES</span>
        </div>
        {rows.map((i, idx) => {
          const q = qualityForIntegration(i);
          return (
            <div key={i.key || i.name} style={qualityRow}>
              <span style={{ ...qualityCell, color: idx % 3 === 0 ? labelLight : muted }}>{domainFor(i, idx)}</span>
              <span style={{ ...qualityCell, color: labelLight }}>{i.name || i.key}</span>
              <span style={{ ...qualityCell, color: q.color, fontWeight: 900 }}>{q.label}</span>
              <span style={{ ...qualityCell, color: muted }}>{i.freshness || i.latency || fmtTime(i.last)}</span>
              <span style={{ ...qualityCell, color: q.label === "FALLBACK" ? "#fbbf24" : muted }}>{i.reason || i.note || (i.ok ? "Live" : "Check")}</span>
            </div>
          );
        })}
      </DataTableShell>
      {!rows.length && <Empty text="No quality integrations loaded." />}
      <div style={qualityScore}>OVERALL QUALITY SCORE <span>{score} / 100</span></div>
      <div style={{ ...rejectionTitle, marginTop: 9, display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
        PRICE SOURCE:
        <SourceBadge source={priceSource?.provider || priceSource?.source || "--"} status={priceSource?.provider || priceSource?.source ? "CONFIGURED" : "UNKNOWN"} />
      </div>
    </div>
  );
}

function EventTape({ activity, completed }) {
  const rows = [
    ...completed.map(c => ({ time: c.at, type: c.ok ? "COMMAND" : "ALERT", symbol: c.id.toUpperCase(), message: `${c.label}: ${c.detail}`, status: c.ok ? "COMPLETE" : "ALERT" })),
    ...(activity || []).map(normalizeEvent),
  ].slice(0, 9);
  return <Tape rows={rows} empty="No recent command/event rows." />;
}

function TelegramQueue({ events, completed }) {
  const eventRows = (events || []).map(e => ({
    time: e.created_at || e.ts,
    channel: e.channel || e.batch_type || "#case-capital-alerts",
    message: e.summary || e.title || e.message || e.event_type || "Telegram event",
    status: e.status || e.delivery_status || "UNKNOWN",
  }));
  const rows = eventRows.slice(0, 9);
  return (
    <DataTableShell minWidth={560}>
      <div style={telegramHeader}><span>TIME (ET)</span><span>CHANNEL</span><span>MESSAGE PREVIEW</span><span>STATUS</span></div>
      {rows.map((r, i) => (
        <div key={`${r.time}-${i}`} style={telegramRow}>
          <span>{fmtTime(r.time)}</span>
          <span style={{ color: accent }}>#{String(r.channel || "").replace(/^#/, "")}</span>
          <span title={r.message} style={{ color: labelLight, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{r.message}</span>
          <span style={{ color: String(r.status).includes("FAIL") ? "#f87171" : ["SENT", "DELIVERED", "COMPLETE"].includes(String(r.status).toUpperCase()) ? "#4ade80" : muted, textAlign: "right" }}>{String(r.status).toUpperCase()}</span>
        </div>
      ))}
      {!rows.length && <Empty text="No telegram dispatch rows." />}
    </DataTableShell>
  );
}

function Tape({ rows, empty }) {
  return (
    <DataTableShell minWidth={560}>
      <div style={eventHeader}><span>TIME (ET)</span><span>TYPE</span><span>SYMBOL</span><span>MESSAGE</span><span>STATUS</span></div>
      {rows.map((r, i) => (
        <div key={`${r.time}-${i}`} style={eventRow}>
          <span>{fmtTime(r.time)}</span>
          <span style={{ color: r.type === "ERROR" || r.status === "ALERT" ? "#f87171" : accent }}>{r.type}</span>
          <span style={{ color: labelLight }}>{r.symbol}</span>
          <span title={r.message} style={{ color: labelLight, minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{r.message}</span>
          <span style={{ color: r.status === "ALERT" || r.status === "ERROR" ? "#f87171" : "#4ade80", textAlign: "right" }}>{r.status}</span>
        </div>
      ))}
      {!rows.length && <Empty text={empty} />}
    </DataTableShell>
  );
}

function GateConsole({ executionGate, gateDecision, gateColor }) {
  return (
    <div>
      <div className="command-mini-grid command-mini-grid-4 command-gate-grid" style={{ display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 8 }}>
        <MiniMetric k="GATE" v={gateDecision} color={gateColor} />
        <MiniMetric k="TRUTH" v={executionGate?.truth_grade || "--"} color={gateColor} />
        <MiniMetric k="EQUITY" v={executionGate?.truth?.execution?.equity_execution_enabled == null ? "--" : executionGate.truth.execution.equity_execution_enabled ? "ON" : "OFF"} color={executionGate?.truth?.execution?.equity_execution_enabled ? "#4ade80" : muted} />
        <MiniMetric k="OPTIONS" v={executionGate?.truth?.execution?.options_execution_enabled == null ? "--" : executionGate.truth.execution.options_execution_enabled ? "ON" : "OFF"} color={executionGate?.truth?.execution?.options_execution_enabled ? "#4ade80" : muted} />
      </div>
      <div className="command-mini-grid command-mini-grid-2" style={{ marginTop: 10, display: "grid", gridTemplateColumns: "repeat(2, minmax(0, 1fr))", gap: 8 }}>
        <GateList title="BLOCKERS" rows={executionGate?.blockers || []} color="#f87171" empty={executionGate?.blockers ? "No active blockers." : "Blockers unavailable."} />
        <GateList title="WARNINGS" rows={executionGate?.warnings || []} color="#fbbf24" empty={executionGate?.warnings ? "No active warnings." : "Warnings unavailable."} />
      </div>
    </div>
  );
}

function TopScanner({ rows }) {
  return !rows.length ? <Empty text="No latest scan rows. Run Full Signal Scan." /> : rows.map(r => (
    <Link key={r.ticker} to={`/ticker/${r.ticker}`} style={scannerRow}>
      <span style={{ color: accent, fontWeight: 900 }}>${r.ticker}</span>
      <span style={{ color: "#fff" }}>{finiteValue(r.signal_score) ?? "--"}/10</span>
      <span style={{ color: muted, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{(r.signals || []).slice(0, 3).join(" / ")}</span>
    </Link>
  ));
}

function SystemState({ scannerState, pmState, tradeFloorState, account, pmSummary, health, backendRefresh }) {
  const activeCount = finiteValue(pmSummary.active_count) ?? knownSum(finiteValue(pmSummary.accumulate), finiteValue(pmSummary.starter));
  return (
    <div>
      <div className="command-mini-grid command-mini-grid-3" style={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 8 }}>
        <MissionTile label="Scanner" value={scannerState.value} color={scannerState.color} detail="scan state" />
        <MissionTile label="PM" value={pmState.value} color={pmState.color} detail={`${activeCount ?? "--"} active`} />
        <MissionTile label="Trade Floor" value={tradeFloorState.value} color={tradeFloorState.color} detail={health?.alpaca?.reason || "paper execution"} />
      </div>
      <div className="command-mini-grid command-mini-grid-4" style={{ marginTop: 10, display: "grid", gridTemplateColumns: "repeat(4, minmax(0, 1fr))", gap: 8 }}>
        <MiniMetric k="MODE" v={pmSummary.mode || "--"} />
        <MiniMetric k="REGIME" v={(pmSummary.regime?.status || "--").toUpperCase()} />
        <MiniMetric k="BUYING POWER" v={fmtMoney(account.buying_power)} />
        <MiniMetric k="REFRESH" v={backendRefresh ? fmtTime(backendRefresh.at) : "AUTO"} color={backendRefresh?.ok === false ? "#f87171" : accent2} />
      </div>
    </div>
  );
}

function domainFor(i, idx) {
  const key = String(i?.key || i?.name || "").toLowerCase();
  if (key.includes("alpaca") || key.includes("option") || key.includes("price") || key.includes("market")) return "MARKET DATA";
  if (key.includes("sec") || key.includes("filing") || key.includes("fund")) return "FUNDAMENTALS";
  if (key.includes("news") || key.includes("sentiment") || key.includes("social")) return "SENTIMENT / NEWS";
  if (key.includes("postgres") || key.includes("api") || key.includes("scheduler")) return "SYSTEM HEALTH";
  return idx % 2 ? "FILL TRUTH" : "DATA CHECK";
}

function MissionTile({ label, value, color, detail }) {
  return (
    <div className="command-mission-tile" style={{ border: hairline, background: "rgba(255,255,255,0.015)", padding: 12, minWidth: 0 }}>
      <div style={{ color: dim, fontSize: 9, letterSpacing: "0.16em" }}>{label}</div>
      <div className="command-metric-value" style={{ color, fontSize: 22, fontWeight: 800, marginTop: 8, letterSpacing: "0.08em" }}>{value}</div>
      <div style={{ color: muted, fontSize: 10, marginTop: 6, lineHeight: 1.4 }}>{detail}</div>
    </div>
  );
}

function MiniMetric({ k, v, color = labelLight }) {
  return (
    <div className="command-mini-metric" style={{ border: hairline, padding: "10px 12px", background: pageBg, minWidth: 0 }}>
      <div style={{ color: dim, fontSize: 8, letterSpacing: "0.14em" }}>{k}</div>
      <div className="command-metric-value" title={String(v ?? "--")} style={{ color, fontSize: 14, marginTop: 6, fontWeight: 700, overflowWrap: "anywhere" }}>{v}</div>
    </div>
  );
}

function GateList({ title, rows, color, empty }) {
  return (
    <div style={{ border: hairline, background: pageBg, padding: "9px 10px", minHeight: 82, minWidth: 0, overflowWrap: "anywhere" }}>
      <div style={{ color, fontSize: 8, letterSpacing: "0.14em", fontWeight: 800 }}>{title}</div>
      {!rows.length ? (
        <div style={{ color: muted, fontSize: 10, marginTop: 10 }}>{empty}</div>
      ) : rows.slice(0, 5).map((row, i) => (
        <div key={`${row}-${i}`} style={{ color: labelLight, fontSize: 10, marginTop: 7, lineHeight: 1.35 }}>
          {row}
        </div>
      ))}
    </div>
  );
}

function CommandButton({ cmd, running, completed, onRun, large = false }) {
  const last = completed.find(x => x.id === cmd.id);
  const isRunning = running === cmd.id;
  return (
    <button data-testid={`command-${cmd.id}`} onClick={() => onRun(cmd)} disabled={!!running}
      style={{
        position: "relative",
        minWidth: 0,
        overflowWrap: "anywhere",
        textAlign: "left",
        minHeight: large ? 76 : 58,
        background: isRunning ? "#f871711a" : "#050509",
        border: `0.5px solid ${isRunning ? "#f87171" : last?.ok ? "#4ade8055" : "rgba(255,255,255,0.09)"}`,
        color: isRunning ? "#f87171" : labelLight,
        padding: large ? "14px 16px" : "10px 12px",
        cursor: running ? "wait" : "pointer",
        fontFamily: "JetBrains Mono",
      }}>
      {last && (
        <span style={{
          position: "absolute", top: -7, right: -7, minWidth: 18, height: 18,
          border: `1px solid ${last.ok ? "#4ade80" : "#f87171"}`,
          background: last.ok ? "#052e1a" : "#3b0808",
          color: last.ok ? "#4ade80" : "#f87171",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 10, fontWeight: 800,
        }}>{last.ok ? "1" : "!"}</span>
      )}
      <div style={{ fontSize: large ? 12 : 10, letterSpacing: "0.12em", fontWeight: 800 }}>{isRunning ? "RUNNING..." : cmd.label.toUpperCase()}</div>
      <div style={{ color: muted, fontSize: 9, marginTop: 6 }}>{last ? last.detail : cmd.endpoint}</div>
    </button>
  );
}

function Empty({ text }) {
  return <div style={{ color: muted, padding: 18, fontSize: 11 }}>{text}</div>;
}

const commandGrid = {
  display: "grid",
  gridTemplateColumns: "repeat(12, minmax(0, 1fr))",
  gap: 10,
  alignItems: "stretch",
};

const opsPanel = {
  border: "1px solid rgba(124,140,160,0.30)",
  background: "linear-gradient(180deg, rgba(8,16,20,0.94), rgba(5,7,11,0.98))",
  boxShadow: "inset 0 1px rgba(255,255,255,0.04), 0 0 18px rgba(0,0,0,0.24)",
  minHeight: 0,
  minWidth: 0,
  overflow: "hidden",
};

const opsHeader = {
  minHeight: 32,
  borderBottom: "1px solid rgba(124,140,160,0.22)",
  padding: "7px 10px",
  display: "flex",
  flexWrap: "wrap",
  alignItems: "center",
  justifyContent: "space-between",
  gap: 8,
};

const opsTitle = { color: labelLight, fontSize: 11, fontWeight: 900, letterSpacing: 0, overflowWrap: "anywhere" };
const opsSub = { color: muted, fontSize: 9, letterSpacing: "0.12em", whiteSpace: "nowrap" };
const opsBody = { padding: "9px 10px", minWidth: 0 };
const livePill = { color: "#4ade80", fontSize: 9, letterSpacing: "0.10em", display: "inline-flex", alignItems: "center", gap: 5, fontWeight: 900 };
const tableHead = { color: muted, fontSize: 8, letterSpacing: "0.13em", fontWeight: 900 };
const funnelStats = { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 90px), 1fr))", gap: 8 };
const funnelWave = {
  height: 62,
  margin: "8px 0 10px",
  position: "relative",
  borderTop: "1px solid rgba(125,247,222,0.22)",
  borderBottom: "1px solid rgba(215,189,104,0.16)",
  background: "linear-gradient(90deg, rgba(125,247,222,0.18), rgba(215,189,104,0.22), rgba(74,222,128,0.15))",
  clipPath: "polygon(0 20%, 18% 28%, 38% 30%, 58% 47%, 78% 40%, 100% 25%, 100% 78%, 78% 70%, 56% 63%, 35% 55%, 16% 46%, 0 44%)",
};
const funnelMarker = { position: "absolute", top: 0, bottom: 0, width: 2, boxShadow: "0 0 10px currentColor", opacity: 0.85 };
const rejectionTitle = { color: muted, fontSize: 9, letterSpacing: "0.12em", fontWeight: 900, margin: "8px 0" };
const barRow = { display: "grid", gridTemplateColumns: "minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1fr)", gap: 8, alignItems: "center", fontSize: 10, overflowWrap: "anywhere" };
const barTrack = { height: 7, background: "rgba(255,255,255,0.06)", overflow: "hidden" };
const barFill = { display: "block", height: "100%", background: "linear-gradient(90deg, #f87171, rgba(248,113,113,0.45))" };
const totalRejected = { borderTop: hairline, marginTop: 10, paddingTop: 10, color: "#f87171", fontSize: 10, fontWeight: 900, display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "space-between", letterSpacing: 0 };
const tableWrap = { minWidth: 0, overflowX: "auto", overflowY: "hidden" };
const heatColumns = "minmax(70px, 0.9fr) minmax(48px, 0.55fr) minmax(78px, 0.85fr) minmax(82px, 0.85fr) minmax(86px, 0.95fr) minmax(62px, 0.7fr)";
const heatHeader = { display: "grid", gridTemplateColumns: heatColumns, gap: 8, color: muted, fontSize: 8, letterSpacing: "0.10em", paddingBottom: 7, borderBottom: hairline, minWidth: 560 };
const heatRow = { display: "grid", gridTemplateColumns: heatColumns, gap: 8, alignItems: "center", textDecoration: "none", color: labelLight, fontSize: 10, padding: "6px 0", borderBottom: hairline, minWidth: 560, overflowWrap: "anywhere" };
const heatFooter = { display: "grid", gridTemplateColumns: heatColumns, gap: 8, color: labelLight, fontSize: 10, fontWeight: 900, paddingTop: 8, minWidth: 560, overflowWrap: "anywhere" };
const heatSortButton = { border: 0, background: "transparent", color: muted, padding: 0, display: "inline-flex", alignItems: "center", justifyContent: "flex-start", gap: 4, minWidth: 0, fontFamily: "JetBrains Mono", fontSize: 8, letterSpacing: "0.10em", fontWeight: 900, cursor: "pointer", textAlign: "left" };
const heatKind = { display: "inline-flex", marginLeft: 5, color: accent2, fontStyle: "normal", fontSize: 7, letterSpacing: "0.08em", verticalAlign: "middle" };
const riskBadge = { display: "inline-flex", justifyContent: "center", padding: "3px 8px", fontSize: 9, fontWeight: 900, letterSpacing: "0.08em" };
const qualityColumns = "minmax(118px, 0.9fr) minmax(190px, 1.5fr) minmax(86px, 0.7fr) minmax(90px, 0.75fr) minmax(190px, 1.25fr)";
const qualityHeader = { display: "grid", gridTemplateColumns: qualityColumns, gap: 10, color: muted, fontSize: 8, letterSpacing: "0.10em", paddingBottom: 7, borderBottom: hairline, minWidth: 760 };
const qualityRow = { display: "grid", gridTemplateColumns: qualityColumns, gap: 10, alignItems: "center", color: labelLight, fontSize: 10, padding: "7px 0", borderBottom: hairline, minWidth: 760 };
const qualityCell = { minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" };
const qualityScore = { display: "flex", justifyContent: "space-between", borderTop: "1px solid rgba(74,222,128,0.28)", marginTop: 8, paddingTop: 8, color: "#8cc665", fontSize: 11, fontWeight: 900, letterSpacing: "0.10em" };
const eventHeader = { display: "grid", gridTemplateColumns: "92px 72px 62px minmax(160px, 1fr) 64px", gap: 8, color: muted, fontSize: 8, letterSpacing: "0.10em", paddingBottom: 7, borderBottom: hairline };
const eventRow = { display: "grid", gridTemplateColumns: "92px 72px 62px minmax(160px, 1fr) 64px", gap: 8, alignItems: "center", color: labelLight, fontSize: 10, padding: "6px 0", borderBottom: hairline, overflowWrap: "anywhere" };
const telegramHeader = { display: "grid", gridTemplateColumns: "92px 150px minmax(190px, 1fr) 72px", gap: 8, color: muted, fontSize: 8, letterSpacing: "0.10em", paddingBottom: 7, borderBottom: hairline };
const telegramRow = { display: "grid", gridTemplateColumns: "92px 150px minmax(190px, 1fr) 72px", gap: 8, alignItems: "center", color: labelLight, fontSize: 10, padding: "6px 0", borderBottom: hairline, overflowWrap: "anywhere" };
const scannerRow = { display: "grid", gridTemplateColumns: "minmax(0, 70px) minmax(0, 58px) minmax(0, 1fr)", gap: 8, padding: "7px 0", borderBottom: hairline, textDecoration: "none", fontSize: 11, overflowWrap: "anywhere" };

const tinyLink = {
  color: accent2,
  border: "1px solid rgba(125,247,222,0.25)",
  background: "rgba(125,247,222,0.04)",
  padding: "4px 8px",
  fontSize: 8,
  letterSpacing: "0.12em",
  textDecoration: "none",
  fontWeight: 900,
};

function tinyButton(color) {
  return {
    color,
    border: `1px solid ${color}55`,
    background: `${color}0d`,
    padding: "4px 8px",
    fontSize: 8,
    letterSpacing: "0.12em",
    fontFamily: "JetBrains Mono",
    fontWeight: 900,
    cursor: "pointer",
  };
}

const launchButton = {
  position: "relative",
  background: "linear-gradient(180deg, #7f1d1d, #2b0606)",
  border: "1px solid #f87171",
  color: "#fecaca",
  padding: "12px 18px 12px 34px",
  cursor: "pointer",
  letterSpacing: "0.14em",
  fontFamily: "JetBrains Mono",
  fontWeight: 900,
  boxShadow: "0 0 18px rgba(248,113,113,0.35), inset 0 0 18px rgba(0,0,0,0.45)",
};

const launchLight = {
  position: "absolute",
  left: 13,
  top: "50%",
  width: 10,
  height: 10,
  transform: "translateY(-50%)",
  background: "#ef4444",
  boxShadow: "0 0 12px #ef4444",
};

const modalBackdrop = {
  position: "fixed",
  inset: 0,
  zIndex: 200,
  background: "rgba(0,0,0,0.78)",
  backdropFilter: "blur(4px)",
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  padding: 20,
};

const modalPanel = {
  width: "min(900px, 100%)",
  boxSizing: "border-box",
  maxHeight: "calc(100dvh - 40px)",
  overflowY: "auto",
  overflowWrap: "anywhere",
  background: "linear-gradient(180deg, #120707 0%, #050509 100%)",
  border: "1px solid rgba(248,113,113,0.55)",
  boxShadow: "0 0 45px rgba(248,113,113,0.18)",
  padding: 22,
};

const closeBtn = {
  background: "transparent",
  border: `0.5px solid ${dim}`,
  color: muted,
  padding: "8px 12px",
  cursor: "pointer",
  fontSize: 10,
  letterSpacing: "0.12em",
  fontFamily: "JetBrains Mono",
};
