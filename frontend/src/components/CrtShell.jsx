// Shared CRT shell — sidebar nav + page wrapper. Used by all sub-pages.
// Refined Bloomberg terminal aesthetic: corner brackets, live system bar,
// status dots, micro-animations.
import { Link, useLocation } from "react-router-dom";
import { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import useDisplayResource, { refreshActiveDisplays } from "../hooks/useDisplayResource";
import { prefetchPage } from "../lib/pageRegistry";
import WorkspaceSearch from "./WorkspaceSearch";
import { API } from "../config";
import {
  Activity,
  Archive,
  Banknote,
  BriefcaseBusiness,
  ClipboardPenLine,
  Cog,
  FileCheck2,
  Gavel,
  Globe2,
  GraduationCap,
  LampDesk,
  Landmark,
  Monitor,
  Phone,
  Pill,
  Radar,
  RefreshCw,
  Search,
  PanelLeftClose,
  PanelLeftOpen,
  Eye,
  EyeOff,
  Video,
  X,
} from "lucide-react";
import terminalLogo from "../assets/case-terminal-logo.png";

const accent = "#d7bd68";
const accent2 = "#7df7de";
const dim = "#3f4857";
const muted = "#7d8796";
const labelLight = "#c4c9d2";
const cardBg = "#0b0d12";
const cardBgHi = "#12151d";
const pageBg = "#05070b";
const hairline = "1px solid rgba(198,207,224,0.08)";
const hairlineAccent = "1px solid rgba(215,189,104,0.22)";

function readPreference(key) {
  try { return localStorage.getItem(key) === "true"; } catch { return false; }
}

function savePreference(key, value) {
  try { localStorage.setItem(key, String(value)); } catch { /* Preferences remain usable without storage. */ }
}

const NAV = [
  { to: "/portfolio-manager", label: "PORTFOLIO MGR", icon: "PM", group: "TRADE FLOOR" },
  { to: "/",            label: "COMMAND CENTER", icon: "CC", group: "CORE" },
  { to: "/scanner",     label: "SCANNER",     icon: "SC", group: "CORE" },
  { to: "/intel",       label: "INTEL FEED",  icon: "◉", group: "CORE" },
  { to: "/contracts",   label: "CONTRACTS",   icon: "▦", group: "CORE" },
  { to: "/sec",         label: "SEC FILINGS", icon: "§", group: "CORE" },
  { to: "/earnings",    label: "EARNINGS",    icon: "▤", group: "CORE" },
  { to: "/lottery",     label: "LOTTERY",     icon: "◈", group: "TRADE FLOOR" },
  { to: "/pharma",      label: "PHARMA",      icon: "🧬", group: "CORE" },
  { to: "/early-finding", label: "EARLY FINDING", icon: "EF", group: "CORE" },
  { to: "/trade-floor", label: "TRADE FLOOR", icon: "⚡", group: "TRADE FLOOR" },
  { to: "/options-desk", label: "OPTIONS DESK", icon: "OD", group: "TRADE FLOOR" },
  { to: "/kronos",      label: "KRONOS",      icon: "KR", group: "ANALYSIS" },
  { to: "/case-court",  label: "CASE COURT",  icon: "CC", group: "ANALYSIS" },
  { to: "/performance", label: "PERFORMANCE", icon: "▶", group: "ANALYSIS" },
  { to: "/learning",    label: "LEARNING",    icon: "◆", group: "ANALYSIS" },
  { to: "/tf-engine",   label: "TRADE ENGINE", icon: "▼", group: "ANALYSIS" },
  { to: "/audit-logs",  label: "AUDIT LOGS",  icon: "AL", group: "SYSTEM" },
  { to: "/quality",     label: "QUALITY",     icon: "QC", group: "SYSTEM" },
  { to: "/truth-review", label: "TRUTH REVIEW", icon: "TR", group: "SYSTEM" },
  { to: "/settings",    label: "SETTINGS",    icon: "▥", group: "SYSTEM" },
];

if (!NAV.some(n => n.to === "/georisk")) {
  NAV.splice(8, 0, { to: "/georisk", label: "GEORISK", icon: "GR", group: "CORE" });
}

if (!NAV.some(n => n.to === "/macro")) {
  NAV.splice(9, 0, { to: "/macro", label: "MACRO", icon: "MX", group: "CORE" });
}

const NAV_LOGOS = {
  "/portfolio-manager": { logo: "PM", Icon: BriefcaseBusiness, color: "#c8a84b" },
  "/": { logo: "CC", Icon: CommandCapIcon, color: "#ef4444" },
  "/scanner": { logo: "SC", Icon: Radar, color: "#5eead4" },
  "/intel": { logo: "IF", Icon: Monitor, color: "#60a5fa" },
  "/contracts": { logo: "CT", Icon: ClipboardPenLine, color: "#f59e0b" },
  "/sec": { logo: "SEC", Icon: Landmark, color: "#a78bfa" },
  "/earnings": { logo: "ER", Icon: Banknote, color: "#4ade80" },
  "/lottery": { logo: "LT", Icon: SlotMachineIcon, color: "#facc15" },
  "/pharma": { logo: "RX", Icon: Pill, color: "#f472b6" },
  "/georisk": { logo: "GR", Icon: Video, color: "#fb7185" },
  "/macro": { logo: "MX", Icon: Globe2, color: "#38bdf8" },
  "/trade-floor": { logo: "TF", Icon: Phone, color: "#4ade80" },
  "/options-desk": { logo: "OD", Icon: LampDesk, color: "#c8a84b" },
  "/kronos": { logo: "KR", Icon: MagicBallIcon, color: "#a78bfa" },
  "/case-court": { logo: "CC", Icon: Gavel, color: "#fbbf24" },
  "/performance": { logo: "PX", Icon: Activity, color: "#22c55e" },
  "/learning": { logo: "LN", Icon: GraduationCap, color: "#5eead4" },
  "/tf-engine": { logo: "TE", Icon: Cog, color: "#f97316" },
  "/audit-logs": { logo: "AL", Icon: Archive, color: "#e879f9" },
  "/quality": { logo: "QC", Icon: SprayBottleIcon, color: "#5eead4" },
  "/truth-review": { logo: "TR", Icon: FileCheck2, color: "#7df7de" },
  "/settings": { logo: "ST", Icon: Cog, color: "#9ca3af" },
};

NAV.forEach(item => Object.assign(item, NAV_LOGOS[item.to] || { logo: item.icon, color: accent }));

function getEtParts(date = new Date()) {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/New_York",
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(date);
  return Object.fromEntries(parts.map(p => [p.type, p.value]));
}

// Clock windows only; broker calendars determine holiday/symbol eligibility.
function getMarketStatus() {
  const et = getEtParts();
  const hour = Number(et.hour === "24" ? 0 : et.hour);
  const minute = Number(et.minute);
  const minutes = hour * 60 + minute;
  const openMin = 9 * 60 + 30;
  const closeMin = 16 * 60;
  if (et.weekday === "Sat" || (et.weekday === "Sun" && minutes < 1200) || (et.weekday === "Fri" && minutes >= 1200)) return { state: "WEEKEND", color: "#6b7280" };
  if (minutes < 240 || minutes >= 1200) return { state: "OVERNIGHT", color: accent2 };
  if (minutes < openMin) return { state: "PRE-MARKET", color: "#fb923c" };
  if (minutes < closeMin) return { state: "LIVE", color: "#4ade80" };
  return { state: "POST", color: "#fb923c" };
}

// Compute precise days/hours/minutes until the event timestamp.
function timeUntilEvent(event) {
  try {
    if (!event?.datetime_et || !/(Z|[+-]\d{2}:?\d{2})$/.test(event.datetime_et)) return null;
    const target = new Date(event.datetime_et);
    if (!Number.isFinite(target.getTime())) return null;
    const diffMs = target - new Date();
    if (diffMs <= 0) return null;
    const days = Math.floor(diffMs / 86400000);
    const hours = Math.floor((diffMs % 86400000) / 3600000);
    const mins = Math.floor((diffMs % 3600000) / 60000);
    if (days >= 1) return `${days}D ${hours}H`;
    if (hours >= 1) return `${hours}H ${mins}M`;
    return `${mins}M`;
  } catch {
    return null;
  }
}

function useNextMacroEvent() {
  const { data, error } = useDisplayResource(`${API}/v32/macro?days_ahead=14`, 300000);
  return error ? null : data?.next_event || data?.events?.find(event => event.days_until >= 0) || null;
}

function useClock() {
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  return now;
}

function SystemBar({ safety = {} }) {
  const now = useClock();
  const market = getMarketStatus();
  const nextMacro = useNextMacroEvent();
  const dateStr = now.toLocaleDateString("en-US", {
    timeZone: "America/New_York",
    weekday: "short", month: "short", day: "2-digit",
  }).toUpperCase();
  const timeStr = now.toLocaleTimeString("en-US", {
    timeZone: "America/New_York",
    hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false,
  });
  const countdown = nextMacro ? timeUntilEvent(nextMacro) : null;
  const macroColor = nextMacro
    ? (nextMacro.is_imminent ? "#fb923c" : (nextMacro.warns_sectors?.length ? "#fbbf24" : "#5eead4"))
    : muted;
  return (
    <div data-testid="system-bar" style={{
      display: "flex", alignItems: "center", gap: 18,
      padding: "6px 18px", background: "#03030680",
      borderBottom: hairline, fontSize: 10, letterSpacing: "0.14em",
      color: muted, fontFamily: "JetBrains Mono, Courier New",
      backdropFilter: "blur(6px)",
    }}>
      <span style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <span className={`dot dot-${market.color === "#4ade80" ? "green" : market.color === "#fb923c" ? "amber" : "red"} pulse-dot`} />
        <span title="Clock-based session window; exchange holidays and symbol eligibility are broker-dependent" style={{ color: market.color, fontWeight: 700 }}>ET WINDOW · {market.state}</span>
      </span>
      <span style={{ color: dim }}>│</span>
      <span className="num" style={{ color: labelLight }}>{dateStr}</span>
      <span style={{ color: dim }}>│</span>
      <span className="num" style={{ color: accent, fontWeight: 600 }}>
        {timeStr} ET<span className="blink">_</span>
      </span>
      <span style={{ color: dim }}>│</span>
      {nextMacro ? (
        <span data-testid="macro-countdown" style={{
          display: "flex", alignItems: "center", gap: 6,
          padding: "2px 10px",
          border: `0.5px solid ${macroColor}55`,
          background: `${macroColor}10`,
        }}>
          <span style={{ color: macroColor }}>🌐</span>
          <span style={{ color: muted }}>NEXT:</span>
          <span style={{ color: macroColor, fontWeight: 700 }}>{nextMacro.tag}</span>
          <span style={{ color: muted }}>IN</span>
          <span className="num" style={{ color: macroColor, fontWeight: 700 }}>{countdown}</span>
        </span>
      ) : (
        <span style={{ color: muted }}>MACRO --</span>
      )}
      <span style={{ marginLeft: "auto", display: "flex", gap: 14 }}>
        <span style={{ color: safety.error ? "#fbbf24" : muted }}>{safety.error ? "DISPLAY DEGRADED" : safety.updatedAt ? `SYNC ${new Date(safety.updatedAt).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit" })} ET` : "CONNECTING"}</span>
      </span>
    </div>
  );
}

function useLiveAlertCounts() {
  const dh = useDisplayResource(`${API}/v32/dark_horse?days=2`, 60000, -1);
  const xf = useDisplayResource(`${API}/v32/x_factor?days=2`, 60000, -1);
  const conv = useDisplayResource(`${API}/v32/conviction`, 60000, -1);
  const lot = useDisplayResource(`${API}/v32/lottery/current`, 60000, -1);
  return {
    dh: dh.error || !Array.isArray(dh.data) ? null : dh.data.length,
    xf: xf.error || !Array.isArray(xf.data) ? null : xf.data.length,
    locks: conv.error || !Array.isArray(conv.data?.narrative_locks_14d) ? null : conv.data.narrative_locks_14d.length,
    lottery_hot: lot.error || !Array.isArray(lot.data?.picks) ? null : lot.data.picks.filter(p => p.tier === "JACKPOT" || p.tier === "HOT").length,
  };
}

function useNewsStrip() {
  const active = useDisplayResource(`${API}/news_intel/latest?limit=18&lane=active`, 120000, -1);
  const discovery = useDisplayResource(`${API}/news_intel/latest?limit=18&lane=discovery`, 120000, -1);
  const lane = resource => ({
    items: resource.data?.articles?.slice(0, 14) || [],
    loading: resource.loading,
    cache: resource.error ? "DOWN" : resource.data?.cache || (resource.data ? "LOADED" : "SYNC"),
  });
  return { active: lane(active), discovery: lane(discovery) };
}

function NewsTapes() {
  const news = useNewsStrip();
  return <>{[["ACTIVE", news.active, accent2, 42], ["DISCOVERY", news.discovery, accent, 54]].map(([name, lane, color, speed]) => (
    <GlobalNewsStrip key={name} label={name} items={lane.items} loading={lane.loading} cache={lane.cache} accentColor={color} speed={speed} />
  ))}</>;
}

function useSafetyFrame() {
  const trading = useDisplayResource(`${API}/admin/trading_status`, 15000);
  const gate = useDisplayResource(`${API}/execution_gate/overview`, 15000);
  const regime = useDisplayResource(`${API}/trade_floor/regime`, 15000);
  return {
    trading: trading.error ? null : trading.data,
    gate: gate.error ? null : gate.data,
    regime: regime.error ? null : regime.data,
    loading: trading.loading || gate.loading || regime.loading,
    error: trading.error || gate.error || regime.error,
    updatedAt: trading.updatedAt && gate.updatedAt && regime.updatedAt ? Math.min(trading.updatedAt, gate.updatedAt, regime.updatedAt) : null,
    refresh: async () => { await trading.refresh(); await gate.refresh(); await regime.refresh(); },
  };
}

function ExecutionControlStrip({ safety }) {
  const tradingKnown = safety.trading?.trading_enabled != null;
  const tradingEnabled = safety.trading?.trading_enabled === true;
  const gateDecision = String(safety.gate?.decision || "SYNC").toUpperCase();
  const regime = safety.regime || {};
  const breaker = safety.trading?.daily_loss_breaker?.last_check || safety.trading?.daily_loss_breaker || {};
  const gateColor = gateDecision === "PASS" || gateDecision === "ALLOW" ? "#4ade80" : gateDecision === "WATCH" ? "#fbbf24" : "#f87171";
  const regimeText = regime.status ? `${String(regime.status).toUpperCase()}${regime.halt_new_entries ? " / HALT" : ""}` : "SYNC";
  const regimeColor = regime.halt_new_entries || regime.status === "doomsday"
    ? "#f87171"
    : regime.status === "red"
      ? "#fb7185"
      : regime.status === "yellow" || regime.status === "downtrend"
        ? "#fbbf24"
        : regime.status === "green" ? "#4ade80" : muted;
  const ddText = breaker.drawdown_pct != null
    ? `${Number(breaker.drawdown_pct).toFixed(2)}% / ${breaker.threshold_pct || 3}%`
    : "--";

  const halt = async () => {
    if (!window.confirm("Halt new execution for configured live and paper workflows?")) return;
    await axios.post(`${API}/admin/halt`, null, { params: { reason: "operator_shell_halt" } });
    await safety.refresh();
  };

  const resume = async () => {
    if (!window.confirm("Resume execution for configured live and paper workflows?")) return;
    await axios.post(`${API}/admin/resume`, null, { params: { reason: "operator_shell_resume" } });
    await safety.refresh();
  };

  return (
    <div className="terminal-execution-strip">
      <StripMetric
        label="EXECUTION"
        value={tradingKnown ? (tradingEnabled ? "ENABLED" : "HALTED") : "SYNC"}
        color={tradingKnown ? (tradingEnabled ? "#4ade80" : "#f87171") : muted}
      />
      <StripMetric label="GATE" value={gateDecision} color={gateColor} />
      <StripMetric label="REGIME" value={regimeText} color={regimeColor} />
      <StripMetric label="DAILY DD" value={ddText} color={breaker.tripped ? "#f87171" : accent2} />
      <div className="terminal-execution-actions">
        <button type="button" onClick={halt} style={stripButton("#f87171")}>HALT</button>
        <button type="button" onClick={resume} style={stripButton(accent2)}>RESUME</button>
      </div>
    </div>
  );
}

function StripMetric({ label, value, color }) {
  return (
    <div className="terminal-execution-metric">
      <span>{label}</span>
      <strong style={{ color }}>{value}</strong>
    </div>
  );
}

function stripButton(color) {
  return {
    border: `0.5px solid ${color}88`,
    color,
    background: `${color}10`,
    padding: "5px 10px",
    fontFamily: "inherit",
    fontSize: 9,
    letterSpacing: "0.14em",
    fontWeight: 900,
    cursor: "pointer",
  };
}

function GlobalNewsStrip({ label = "NEWSWIRE", items, loading, cache, accentColor = accent2, speed = 42 }) {
  const tape = Array.isArray(items) ? items : [];
  const loopTape = tape.length ? [...tape, ...tape] : [];
  return (
    <div data-testid="global-news-strip" style={{
      display: "grid",
      gridTemplateColumns: "120px minmax(0, 1fr) 78px",
      alignItems: "center",
      gap: 12,
      padding: "7px 18px",
      borderBottom: hairline,
      background: "rgba(5,5,10,0.92)",
      backdropFilter: "blur(8px)",
      fontFamily: "JetBrains Mono, Courier New",
      minHeight: 34,
      boxShadow: "0 8px 22px rgba(0,0,0,0.24)",
    }}>
      <div style={{
        color: accentColor,
        fontSize: 9,
        letterSpacing: "0.22em",
        fontWeight: 900,
        whiteSpace: "nowrap",
      }}>
        {label}
      </div>
      <div style={{ overflow: "hidden", position: "relative" }}>
        {tape.length ? (
          <div className="newswire-marquee" style={{ animationDuration: `${speed}s` }}>
            {loopTape.map((item, idx) => {
              const ticker = cleanNewsTicker(item?.tickers?.[0]);
              const tone = item?.bias === "BULLISH" ? "bullish" : item?.bias === "BEARISH" ? "bearish" : item?.tone || "neutral";
              const color = tone === "bullish" ? "#4ade80" : tone === "bearish" ? "#f87171" : accent;
              const content = (
                <>
                  {ticker && <span style={{ color, marginRight: 6 }}>${ticker}</span>}
                  <span style={{ color: labelLight }}>{String(item?.title || "Untitled headline").slice(0, 92)}</span>
                  <span style={{ color: dim, marginLeft: 7 }}>{item?.source || "RSS"}</span>
                </>
              );
              return ticker ? (
                <Link key={`${item?.id || item?.url || item?.title}-${idx}`} to={`/ticker/${ticker}`} style={newsStripItem(color)}>
                  {content}
                </Link>
              ) : (
                <span key={`${item?.id || item?.url || item?.title}-${idx}`} style={newsStripItem(color)}>
                  {content}
                </span>
              );
            })}
          </div>
        ) : (
          <span style={{ color: loading ? accent : muted, fontSize: 10, letterSpacing: "0.12em" }}>
            {cache === "DOWN" ? `${label} UNAVAILABLE` : loading ? `SYNCING ${label}...` : "NO MAPPED HEADLINES ON THE TAPE"}
          </span>
        )}
      </div>
      <div className="terminal-shell" style={{
        justifySelf: "end",
        color: cache === "DOWN" ? "#f87171" : cache === "CACHE" ? "#fb923c" : "#4ade80",
        fontSize: 9,
        letterSpacing: "0.16em",
        fontWeight: 900,
      }}>
        {cache || "UNKNOWN"}
      </div>
      <style>{`
        @keyframes case-newswire-scroll {
          from { transform: translateX(0); }
          to { transform: translateX(-50%); }
        }
        .newswire-marquee {
          display: flex;
          gap: 10px;
          width: max-content;
          white-space: nowrap;
          animation: case-newswire-scroll 42s linear infinite;
          will-change: transform;
        }
        .newswire-marquee:hover {
          animation-play-state: paused;
        }
      `}</style>
    </div>
  );
}

function cleanNewsTicker(ticker) {
  const value = String(ticker || "").replace(/^\$/, "").trim().toUpperCase();
  return /^[A-Z][A-Z0-9.]{0,9}$/.test(value) ? value : "";
}

function newsStripItem(color) {
  return {
    border: `0.5px solid ${color}33`,
    background: `${color}0d`,
    color: labelLight,
    textDecoration: "none",
    padding: "4px 9px",
    fontSize: 10,
    letterSpacing: "0.06em",
    flex: "0 0 auto",
    maxWidth: 520,
    overflow: "hidden",
    textOverflow: "ellipsis",
  };
}

export function CrtShell({ title, children, headerRight = null }) {
  const loc = useLocation();
  const nextMacro = useNextMacroEvent();
  const alerts = useLiveAlertCounts();
  const safety = useSafetyFrame();
  const [isMobile, setIsMobile] = useState(() => window.innerWidth <= 768);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [compactNav, setCompactNav] = useState(() => readPreference("cc-compact-nav"));
  const [focusMode, setFocusMode] = useState(() => readPreference("cc-focus-mode"));
  const sidebar = useRef(null);
  const closeSearch = useCallback(() => setSearchOpen(false), []);
  const activeNav = NAV.find(n => loc.pathname === n.to || (n.to !== "/" && loc.pathname.startsWith(`${n.to}/`)))
    || (loc.pathname.startsWith("/ticker/") ? { label: "COMPANY PROFILE", color: accent2, Icon: BriefcaseBusiness } : { label: "WORKSPACE", color: accent });
  const market = getMarketStatus();
  useEffect(() => {
    const check = () => setIsMobile(window.innerWidth <= 768);
    check();
    window.addEventListener("resize", check);
    return () => window.removeEventListener("resize", check);
  }, []);
  // Close drawer on route change
  useEffect(() => { setDrawerOpen(false); }, [loc.pathname]);
  useEffect(() => {
    if (!isMobile || !drawerOpen || searchOpen) return;
    const previous = document.activeElement;
    const controls = () => sidebar.current?.querySelectorAll('a[href], button:not(:disabled)');
    controls()?.[0]?.focus();
    const trap = event => {
      if (event.key !== "Tab") return;
      const items = controls();
      if (!items?.length) return;
      const first = items[0], last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    };
    document.addEventListener("keydown", trap);
    return () => {
      document.removeEventListener("keydown", trap);
      if (previous?.isConnected) previous.focus?.();
    };
  }, [isMobile, drawerOpen, searchOpen]);
  useEffect(() => {
    const shortcut = event => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") { event.preventDefault(); setSearchOpen(value => !value); }
      if (event.key === "Escape") setDrawerOpen(false);
    };
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  return (
    <>
      <a className="terminal-skip-link" href="#workspace-content" onClick={() => document.getElementById("workspace-content")?.focus()}>Skip to workspace</a>
      <div className="crt-vignette" />
      <div className="scanline-overlay" />
      <div className="crt-grain" />
      <WorkspaceSearch open={searchOpen} onClose={closeSearch} />
      <div className={`terminal-frame${focusMode ? " terminal-focus-mode" : ""}${compactNav && !isMobile ? " terminal-compact-nav" : ""}`} style={{
        height: "100vh", overflow: "hidden",
        background: pageBg, color: "#e5e7eb",
        display: "grid",
        gridTemplateColumns: isMobile ? "1fr" : compactNav ? "72px minmax(0, 1fr)" : "224px minmax(0, 1fr)",
        fontFamily: "JetBrains Mono, Courier New, monospace",
        position: "relative", zIndex: 1,
      }}>
        {/* Mobile drawer backdrop */}
        {isMobile && drawerOpen && (
          <div data-testid="drawer-backdrop"
            onClick={() => setDrawerOpen(false)}
            style={{
              position: "fixed", inset: 0, background: "rgba(0,0,0,0.65)",
              zIndex: 90, backdropFilter: "blur(2px)",
              }} />
        )}
        {/* ── Sidebar ── */}
        <aside ref={sidebar} id="terminal-navigation" className="terminal-sidebar" role={isMobile && drawerOpen ? "dialog" : undefined} aria-modal={isMobile && drawerOpen ? true : undefined} aria-label="Terminal navigation" aria-hidden={isMobile && !drawerOpen ? true : undefined} inert={isMobile && !drawerOpen} style={{
          background: `linear-gradient(180deg, rgba(14,17,24,0.98) 0%, rgba(5,7,11,0.99) 100%)`,
          borderRight: hairline,
          padding: "18px 14px 18px 16px",
          display: "flex", flexDirection: "column", gap: 16,
          height: "100vh", overflowY: "auto",
          position: isMobile ? "fixed" : "static",
          top: 0, left: 0, width: isMobile ? 260 : "auto",
          transform: isMobile && !drawerOpen ? "translateX(-100%)" : "translateX(0)",
          transition: "transform 0.28s ease-out",
          zIndex: 100,
          boxShadow: isMobile && drawerOpen ? "6px 0 30px rgba(0,0,0,0.6)" : "none",
        }}>
          <div className="workspace-nav-tools">
            {isMobile && <button type="button" title="Close navigation" aria-label="Close navigation" onClick={() => setDrawerOpen(false)}><X size={16} /></button>}
            <button type="button" title="Find workspace or company (Ctrl+K)" aria-label="Find workspace or company" onClick={() => setSearchOpen(true)}><Search size={16} /><span>Find workspace</span></button>
            {!isMobile && <button type="button" title={compactNav ? "Expand navigation" : "Collapse navigation"} aria-label={compactNav ? "Expand navigation" : "Collapse navigation"} aria-expanded={!compactNav} aria-controls="terminal-navigation" onClick={() => setCompactNav(value => { savePreference("cc-compact-nav", !value); return !value; })}>{compactNav ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}</button>}
          </div>
          {/* Brand block */}
          <Link to="/" style={{ textDecoration: "none" }}>
            <div className="corner-brackets terminal-brand-card" style={{
              padding: "14px 12px",
              border: hairlineAccent,
              background: `linear-gradient(135deg, rgba(200,168,75,0.06) 0%, transparent 70%)`,
              position: "relative", overflow: "hidden",
            }}>
              {/* animated scanline inside brand */}
              <div style={{
                position: "absolute", left: 0, right: 0, top: "30%", height: 1,
                background: `linear-gradient(90deg, transparent, ${accent}80, transparent)`,
                opacity: 0.4,
              }} />
              <div className="terminal-brand-logo-wrap" style={{ position: "relative", display: "flex", justifyContent: "center" }}>
                <img className="terminal-brand-logo" src={terminalLogo} alt="Case Capital Trading Terminal" style={{
                  display: "block",
                  objectFit: "contain",
                  objectPosition: "center center",
                  filter: "drop-shadow(0 0 10px rgba(200,168,75,0.42))",
                }} />
              </div>
              {/* macro micro-row inside brand */}
              {nextMacro && (
                <div style={{
                  marginTop: 10, paddingTop: 8, borderTop: hairline,
                  fontSize: 9, color: muted, letterSpacing: "0.14em",
                  display: "flex", justifyContent: "space-between", gap: 6,
                }}>
                  <span style={{ color: nextMacro.is_imminent ? "#fb923c" : accent2 }}>
                    🌐 {nextMacro.tag}
                  </span>
                  <span className="num" style={{
                    color: nextMacro.is_imminent ? "#fb923c" : labelLight, fontWeight: 700,
                  }}>{timeUntilEvent(nextMacro) || "—"}</span>
                </div>
              )}
            </div>
          </Link>

          {/* Discovery counters */}
          <div className="sidebar-alerts" style={{
            padding: "10px 10px",
            border: hairline,
            background: "rgba(255,255,255,0.012)",
          }}>
            <div style={{
              fontSize: 8, color: dim, letterSpacing: "0.22em", marginBottom: 8,
              display: "flex", alignItems: "center", gap: 6, fontWeight: 700,
            }}>
              <span className="dot dot-green pulse-dot" />
              {"// DISCOVERY ALERTS"}
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 5 }}>
              <AlertChip icon="DH" label="DARK HORSE" count={alerts.dh} color="#fb923c" to="/intel" />
              <AlertChip icon="XF" label="X FACTOR" count={alerts.xf} color={accent2} to="/intel" />
              <AlertChip icon="NL" label="N. LOCK" count={alerts.locks} color="#a78bfa" to="/intel" />
              <AlertChip icon="LT" label="LOTTERY HOT" count={alerts.lottery_hot} color={accent} to="/lottery" />
            </div>
          </div>

          {/* Navigation — grouped */}
          <nav aria-label="Workspaces" style={{ display: "flex", flexDirection: "column", gap: 1 }}>
            {["CORE", "TRADE FLOOR", "ANALYSIS", "SYSTEM"].map((group, gi) => {
              const groupItems = NAV.filter(n => n.group === group);
              if (groupItems.length === 0) return null;
              return (
                <div key={group} style={{ marginBottom: 6 }}>
                  <div className="nav-group-heading" style={{
                    fontSize: 8, color: dim, letterSpacing: "0.22em",
                    marginBottom: 4, marginTop: gi === 0 ? 0 : 6,
                    paddingLeft: 4, fontWeight: 700,
                    display: "flex", alignItems: "center", gap: 8,
                  }}>
                    <span>{"// "+group}</span>
                    <span style={{ flex: 1, height: 1, background: "rgba(255,255,255,0.04)" }} />
                  </div>
                  {groupItems.map((n, i) => {
                    const isActive = loc.pathname === n.to ||
                      (n.to !== "/" && loc.pathname.startsWith(`${n.to}/`));
                    const hue = n.color || accent;
                    return (
                      <Link key={n.to} to={n.to}
                        title={n.label}
                        aria-label={n.label}
                        aria-current={isActive ? "page" : undefined}
                        onFocus={() => prefetchPage(n.to)}
                        data-testid={`nav-${n.label.toLowerCase().replace(' ', '-')}`}
                        className="workspace-nav-link"
                        style={{
                          display: "flex", alignItems: "center", gap: 10,
                          padding: "7px 10px",
                          fontSize: 11.5,
                          color: isActive ? hue : labelLight,
                          background: isActive ? `${hue}10` : "transparent",
                          borderLeft: `3px solid ${isActive ? hue : "transparent"}`,
                          textDecoration: "none",
                          letterSpacing: "0.08em",
                          fontWeight: isActive ? 700 : 500,
                          transition: "all 0.18s",
                          boxShadow: isActive ? `inset 0 0 14px ${hue}14` : "none",
                        }}
                        onMouseEnter={e => {
                          prefetchPage(n.to);
                          if (!isActive) {
                            e.currentTarget.style.background = "rgba(255,255,255,0.025)";
                            e.currentTarget.style.color = "#e5e7eb";
                          }
                        }}
                        onMouseLeave={e => {
                          if (!isActive) {
                            e.currentTarget.style.background = "transparent";
                            e.currentTarget.style.color = labelLight;
                          }
                        }}>
                        <span style={{
                          display: "none",
                          color: isActive ? hue : dim,
                          fontSize: 10, width: 12,
                          textShadow: isActive ? `0 0 6px ${hue}` : "none",
                        }}>{isActive ? "▸" : n.icon}</span>
                        <NavLogo item={n} active={isActive} />
                        <span className="workspace-nav-label" style={{ flex: 1 }}>{n.label}</span>
                        {isActive && <span className="blink" style={{ color: hue, fontSize: 8 }}>●</span>}
                      </Link>
                    );
                  })}
                </div>
              );
            })}
          </nav>

          {/* Status block */}
          <div className="sidebar-system-health" style={{ borderTop: hairline, paddingTop: 12 }}>
            <div style={{
              fontSize: 8, color: dim, letterSpacing: "0.22em", marginBottom: 6,
              paddingLeft: 4, fontWeight: 700,
            }}>{"// SYSTEM HEALTH"}</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 10 }}>
              <StatusRow label={safety.error ? "DISPLAY DEGRADED" : safety.loading ? "CONNECTING" : "STATUS LOADED"} color={safety.error ? "#fbbf24" : muted} />
              <StatusRow label={`GATE: ${safety.gate?.decision || "UNKNOWN"}`} color={["PASS", "ALLOW"].includes(safety.gate?.decision) ? "#4ade80" : muted} />
            </div>
          </div>

          {/* Footer */}
          <div className="sidebar-footer" style={{
            marginTop: "auto", fontSize: 8, color: dim, letterSpacing: "0.14em",
            paddingTop: 10, borderTop: hairline,
          }}>
            <div>CASE CAPITAL WORKSPACE</div>
            <div style={{ marginTop: 3, color: muted }}>@CaseCapitalTerminalQuant</div>
            <div style={{ marginTop: 6, color: accent2, opacity: 0.6 }}>
              {"// THE MARKET NEVER SLEEPS"}
            </div>
          </div>
        </aside>

        {/* ── Main column ── */}
        <main className="terminal-main" inert={isMobile && drawerOpen} style={{ overflowY: "auto", height: "100vh", display: "flex", flexDirection: "column" }}>
          {/* Sticky system bar */}
          <div className="terminal-sticky-bars" style={{ position: "sticky", top: 0, zIndex: 20 }}>
            <SystemBar safety={safety} />
            <ExecutionControlStrip safety={safety} />
            {!focusMode && <NewsTapes />}
          </div>

          {/* Page header */}
          <div className="terminal-page-header" style={{
            padding: isMobile ? "14px 14px" : "22px 30px",
            borderBottom: hairline,
            display: "flex", alignItems: "center", justifyContent: "space-between",
          background: "linear-gradient(180deg, rgba(13,16,23,0.94) 0%, rgba(5,7,11,0.98) 100%)",
          boxShadow: "0 16px 42px rgba(0,0,0,0.18)",
          gap: 10,
          }}>
            {isMobile && (
              <button
                data-testid="mobile-menu-toggle"
                onClick={() => setDrawerOpen(v => !v)}
                aria-label="Toggle nav"
                aria-expanded={drawerOpen}
                aria-controls="terminal-navigation"
                style={{
                  background: "transparent", border: `0.5px solid ${accent}66`,
                  color: accent, padding: "8px 10px", cursor: "pointer",
                  fontSize: 14, letterSpacing: "0.14em", fontFamily: "inherit",
                  lineHeight: 1,
                }}>
                MENU
              </button>
            )}
            <div className="terminal-page-title fade-in" style={{ flex: 1, minWidth: 0 }}>
              <div style={{
                fontSize: 9, color: muted, letterSpacing: "0.22em",
                display: "flex", alignItems: "center", gap: 8,
                whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis",
              }}>
                <span style={{ color: accent }}>▣</span>
                {!isMobile && (
                  <>
                    CASE CAP TERMINAL
                    <span style={{ color: dim }}>│</span>
                  </>
                )}
                <span style={{ color: accent2 }}>{loc.pathname.toUpperCase()}</span>
              </div>
              <div style={{
                fontSize: isMobile ? 18 : 26, color: accent, fontWeight: 700,
                letterSpacing: "0.08em", marginTop: 6,
                textShadow: "0 0 12px rgba(200,168,75,0.15)",
                whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis",
              }}>
                {title}
              </div>
            </div>
            <div className="terminal-page-actions fade-in fade-in-1" style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <button type="button" className="workspace-icon-button" title="Find workspace or company (Ctrl+K)" aria-label="Search workspaces" onClick={() => setSearchOpen(true)}><Search size={16} /></button>
              <button type="button" className="workspace-icon-button" title={focusMode ? "Show news tapes" : "Focus view"} aria-label={focusMode ? "Show news tapes" : "Focus view"} aria-pressed={focusMode} onClick={() => setFocusMode(value => { savePreference("cc-focus-mode", !value); return !value; })}>{focusMode ? <EyeOff size={16} /> : <Eye size={16} />}</button>
              <button
                data-testid="global-refresh-tab"
                type="button"
                aria-label="Refresh this terminal page"
                title="Refresh this terminal page"
                onClick={refreshActiveDisplays}
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 8,
                  minHeight: 34,
                  background: "rgba(255,255,255,0.018)",
                  border: `0.5px solid ${accent2}66`,
                  color: accent2,
                  padding: "8px 11px",
                  cursor: "pointer",
                  fontSize: 10,
                  letterSpacing: "0.12em",
                  fontFamily: "JetBrains Mono, Courier New",
                  fontWeight: 800,
                }}>
                <RefreshCw size={13} strokeWidth={2} />
              </button>
              {headerRight}
            </div>
          </div>

          <MobileCommandDeck
            title={title}
            activeNav={activeNav}
            market={market}
            safety={safety}
            alerts={alerts}
          />

          <TabMotionStrip pathname={loc.pathname} title={title} />

          {/* Page body */}
          <div className="terminal-page-body" id="workspace-content" tabIndex={-1} style={{ padding: isMobile ? "14px 12px" : "20px 24px 32px", flex: 1, minWidth: 0 }}>
            {children}
          </div>
        </main>

        {isMobile && (
          <MobileBottomDock
            pathname={loc.pathname}
            drawerOpen={drawerOpen}
            openMenu={() => setDrawerOpen(true)}
          />
        )}
      </div>
    </>
  );
}

function MobileCommandDeck({ title, activeNav, market, safety, alerts }) {
  const gate = String(safety.gate?.decision || "SYNC").toUpperCase();
  const trading = safety.trading?.trading_enabled === true ? "ENABLED" : safety.trading?.trading_enabled === false ? "HALT" : "SYNC";
  const qcColor = gate === "PASS" || gate === "ALLOW" ? "#4ade80" : gate === "WATCH" ? "#fbbf24" : "#f87171";
  const ActiveIcon = activeNav?.Icon || Activity;
  return (
    <section className="mobile-command-deck" aria-label="Mobile command status">
      <div className="mobile-command-hero">
        <div className="mobile-command-emblem" style={{ "--mobile-accent": activeNav?.color || accent }}>
          <ActiveIcon size={21} strokeWidth={1.8} />
        </div>
        <div className="mobile-command-title">
          <span>{activeNav?.label || "TERMINAL"}</span>
          <strong>{title}</strong>
        </div>
        <div className="mobile-command-live">
          <span className={`dot ${market.state === "LIVE" ? "dot-green" : "dot-amber"} pulse-dot`} />
          {market.state}
        </div>
      </div>
      <div className="mobile-command-grid">
        <MobileStatusPill label="Gate" value={gate} color={qcColor} />
        <MobileStatusPill label="Trading" value={trading} color={trading === "LIVE" ? "#4ade80" : trading === "HALT" ? "#f87171" : muted} />
        <MobileStatusPill label="X-Factors" value={alerts.xf ?? "--"} color={accent2} />
        <MobileStatusPill label="Lottery" value={alerts.lottery_hot ?? "--"} color={accent} />
      </div>
    </section>
  );
}

function MobileStatusPill({ label, value, color }) {
  return (
    <div className="mobile-status-pill">
      <span>{label}</span>
      <strong style={{ color }}>{value}</strong>
    </div>
  );
}

function MobileBottomDock({ pathname, openMenu, drawerOpen }) {
  const items = [
    { to: "/", label: "Command", Icon: CommandCapIcon, match: p => p === "/" },
    { to: "/scanner", label: "Scan", Icon: Radar },
    { to: "/portfolio-manager", label: "PM", Icon: BriefcaseBusiness },
    { to: "/options-desk", label: "Options", Icon: LampDesk },
  ];
  return (
    <nav className="mobile-bottom-dock" aria-label="Mobile primary navigation" inert={drawerOpen}>
      {items.map(item => {
        const active = item.match ? item.match(pathname) : pathname.startsWith(item.to);
        const Icon = item.Icon;
        return (
          <Link key={item.to} to={item.to} aria-current={active ? "page" : undefined} className={`mobile-dock-item ${active ? "active" : ""}`}>
            <Icon size={18} strokeWidth={1.9} />
            <span>{item.label}</span>
          </Link>
        );
      })}
      <button type="button" className="mobile-dock-item mobile-dock-menu" aria-expanded={drawerOpen} aria-controls="terminal-navigation" onClick={openMenu}>
        <Cog size={18} strokeWidth={1.9} />
        <span>More</span>
      </button>
    </nav>
  );
}

function TabMotionStrip({ pathname, title }) {
  const cfg = motionConfig(pathname, title);
  if (!cfg) return null;
  const nodes = cfg.nodes || [];
  const metrics = cfg.metrics || [];
  return (
    <div className={`tab-motion-strip tab-motion-${cfg.variant || "flow"}`} style={{ "--motion-accent": cfg.color || accent }}>
      <div className="tab-motion-meta">
        <span className="tab-motion-kicker">{cfg.kicker}</span>
        <strong>{cfg.label}</strong>
      </div>
      <div className="tab-motion-canvas" aria-hidden="true">
        <div className="tab-motion-rail" />
        {nodes.map((node, idx) => (
          <span
            key={`${node}-${idx}`}
            className={`tab-motion-node tab-motion-node-${idx + 1}`}
            style={{ "--node-delay": `${idx * 0.44}s` }}
          >
            {node}
          </span>
        ))}
        <span className="tab-motion-packet tab-motion-packet-a" />
        <span className="tab-motion-packet tab-motion-packet-b" />
        <span className="tab-motion-pulse tab-motion-pulse-a" />
        <span className="tab-motion-pulse tab-motion-pulse-b" />
      </div>
      <div className="tab-motion-metrics">
        {metrics.map((metric, idx) => (
          <span key={`${metric}-${idx}`}>{metric}</span>
        ))}
      </div>
    </div>
  );
}

function motionConfig(pathname, title) {
  const path = pathname === "/" ? "/" : pathname.replace(/\/$/, "");
  const configs = {
    "/": {
      kicker: "MISSION FLOW",
      label: "SCAN -> PM -> GATE -> EXECUTE",
      color: "#ef4444",
      variant: "flow",
      nodes: ["SCAN", "PM", "QC", "ORDER"],
      metrics: ["live funnel", "gate pressure", "dispatch tape"],
    },
    "/scanner": {
      kicker: "RADAR SWEEP",
      label: "CANDIDATES ENTER SIGNAL FIELD",
      color: "#5eead4",
      variant: "radar",
      nodes: ["SIG", "RR", "PM", "CARD"],
      metrics: ["signal pulse", "score heat", "battle card"],
    },
    "/contracts": {
      kicker: "MONEY FLOW",
      label: "AGENCY -> PRIME -> SUBS",
      color: "#f59e0b",
      variant: "sankey",
      nodes: ["AGENCY", "PRIME", "SUB", "TICKER"],
      metrics: ["award stream", "sub flow", "institutional read"],
    },
    "/sec": {
      kicker: "EDGAR INTAKE",
      label: "FILING QUEUE -> REACTION MAP",
      color: "#a78bfa",
      variant: "filing",
      nodes: ["8-K", "FORM 4", "S-1", "REACT"],
      metrics: ["freshness", "insider cluster", "1M reaction"],
    },
    "/earnings": {
      kicker: "EVENT PULSE",
      label: "CALENDAR -> CALL TONE -> PRICE REACTION",
      color: "#4ade80",
      variant: "pulse",
      nodes: ["PRE", "CALL", "MOVE", "TRACK"],
      metrics: ["week board", "bull/bear tone", "post reaction"],
    },
    "/lottery": {
      kicker: "TICKET LADDER",
      label: "BORN DEAD -> VERIFIED FILL -> GRADED EDGE",
      color: "#facc15",
      variant: "slot",
      nodes: ["TRIG", "TICKET", "MFE", "GRADE"],
      metrics: ["tail risk", "haircut EV", "league score"],
    },
    "/georisk": {
      kicker: "GLOBAL EVENT MAP",
      label: "PINPOINTED NEWS RINGS BY SEVERITY",
      color: "#fb7185",
      variant: "map",
      nodes: ["LOW", "WATCH", "HIGH", "CRIT"],
      metrics: ["cluster rings", "held exposure", "source sync"],
    },
    "/macro": {
      kicker: "CAPITAL CURRENT",
      label: "GROWTH -> INFLATION -> RATES -> RISK",
      color: "#38bdf8",
      variant: "macro",
      nodes: ["GDP", "CPI", "RATE", "YIELD"],
      metrics: ["country tabs", "trend arrows", "market tone"],
    },
    "/pharma": {
      kicker: "TRIAL PIPELINE",
      label: "CATALYSTS MOVE THROUGH FDA GATES",
      color: "#f472b6",
      variant: "pipeline",
      nodes: ["P1", "P2", "P3", "FDA"],
      metrics: ["trial phase", "PDUFA", "openFDA"],
    },
    "/portfolio-manager": {
      kicker: "PM ROUTER",
      label: "CANDIDATE -> EQUITY / OPTION / BOTH / PASS",
      color: "#c8a84b",
      variant: "judge",
      nodes: ["CASE", "RISK", "ALLOC", "RULE"],
      metrics: ["fund totals", "allocation", "learning"],
    },
    "/trade-floor": {
      kicker: "ORDER LANE",
      label: "APPROVED -> SENT -> FILLED -> MANAGED",
      color: "#4ade80",
      variant: "orders",
      nodes: ["PM", "SEND", "FILL", "STOP"],
      metrics: ["equity orders", "ratchet", "24h queue"],
    },
    "/options-desk": {
      kicker: "VOL CURVE",
      label: "GRIND CENTER / TAIL WINGS",
      color: "#d7bd68",
      variant: "curve",
      nodes: ["CHAIN", "DELTA", "MID", "EXIT"],
      metrics: ["spread truth", "tail hunter", "expectancy"],
    },
    "/kronos": {
      kicker: "FORECAST CONE",
      label: "PRICE PATH BREATHES AGAINST PROBABILITY",
      color: "#a78bfa",
      variant: "cone",
      nodes: ["SPY", "CONE", "PM", "DRIFT"],
      metrics: ["forecast", "calendar", "alignment"],
    },
    "/case-court": {
      kicker: "CASE WEIGHT",
      label: "DEFENSE AND PROSECUTOR BALANCE EVIDENCE",
      color: "#fbbf24",
      variant: "scales",
      nodes: ["DOCS", "DEF", "PROS", "JUDGE"],
      metrics: ["applicable exhibits", "neutralized", "ruling"],
    },
    "/performance": {
      kicker: "EQUITY RACE",
      label: "FUND CURVE RUNS AGAINST SPY",
      color: "#22c55e",
      variant: "race",
      nodes: ["FUND", "SPY", "ALPHA", "EDGE"],
      metrics: ["return spread", "drawdown", "truth score"],
    },
    "/learning": {
      kicker: "MODEL LOOP",
      label: "DECISION -> OUTCOME -> LESSON -> WEIGHT",
      color: "#5eead4",
      variant: "loop",
      nodes: ["DATA", "TEST", "LEARN", "ADJUST"],
      metrics: ["sample", "win rate", "rubric"],
    },
    "/tf-engine": {
      kicker: "ENGINE CYCLE",
      label: "SIGNAL COMPRESSION THROUGH TRADE PHASES",
      color: "#f97316",
      variant: "engine",
      nodes: ["SPARK", "PH1", "PH2", "PH3"],
      metrics: ["ratchet", "phase exits", "risk"],
    },
    "/audit-logs": {
      kicker: "EVENT TAPE",
      label: "EVERY SYSTEM ACTION GETS STAMPED",
      color: "#e879f9",
      variant: "tape",
      nodes: ["API", "BOT", "ORDER", "LOG"],
      metrics: ["append only", "operator", "verified"],
    },
    "/quality": {
      kicker: "DATA HEARTBEAT",
      label: "SOURCES PULSE GREEN / AMBER / RED",
      color: "#5eead4",
      variant: "heartbeat",
      nodes: ["MKT", "FILL", "SEC", "API"],
      metrics: ["repull", "gate", "remediate"],
    },
    "/truth-review": {
      kicker: "TRUTH TABLE",
      label: "CLAIMS ARE SCORED AGAINST EVIDENCE",
      color: "#7df7de",
      variant: "truth",
      nodes: ["CLAIM", "DATA", "EDGE", "GAP"],
      metrics: ["sample size", "holes", "constraints"],
    },
    "/settings": {
      kicker: "CONNECTION BUS",
      label: "KEYS AND ENDPOINTS LIGHT UP BY SERVICE",
      color: "#9ca3af",
      variant: "bus",
      nodes: ["DB", "API", "BOT", "BROKER"],
      metrics: ["config", "backend", "auth"],
    },
  };
  if (path === "/intel") return null;
  if (path.startsWith("/ticker/")) {
    return {
      kicker: "TICKER PROFILE",
      label: "PRICE / FUNDAMENTALS / KRONOS CONE",
      color: "#d7bd68",
      variant: "profile",
      nodes: ["QUOTE", "RATIO", "CHART", "CONE"],
      metrics: ["live chart", "key ratios", "company brief"],
    };
  }
  return configs[path] || {
    kicker: "LIVE VIEW",
    label: `${title || "TERMINAL"} STATE STREAM`,
    color: accent2,
    variant: "flow",
    nodes: ["LOAD", "SYNC", "SCORE", "VIEW"],
    metrics: ["active", "fresh", "monitored"],
  };
}

function NavLogo({ item, active }) {
  const color = item.color || accent;
  const logo = item.logo || item.icon || "";
  const Icon = item.Icon;
  return (
    <span style={{
      width: 26,
      height: 22,
      minWidth: 26,
      border: `0.5px solid ${active ? color : "rgba(255,255,255,0.12)"}`,
      background: active ? `${color}18` : "rgba(255,255,255,0.025)",
      color: active ? color : muted,
      display: "inline-flex",
      alignItems: "center",
      justifyContent: "center",
      fontSize: 8,
      fontWeight: 900,
      letterSpacing: "0.06em",
      boxShadow: active ? `0 0 10px ${color}33, inset 0 0 8px ${color}14` : "none",
      position: "relative",
    }}>
      <span style={{
        position: "absolute",
        left: 2,
        top: 2,
        width: 3,
        height: 3,
        background: color,
        opacity: active ? 1 : 0.45,
      }} />
      {Icon ? <Icon size={14} strokeWidth={1.9} /> : logo}
    </span>
  );
}

function CommandCapIcon({ size = 14, strokeWidth = 1.9 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M5 12.5c3.4-1.7 10.6-1.7 14 0" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" />
      <path d="M7.5 12.2 9.2 7h5.6l1.7 5.2" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
      <path d="M9 7c1.8-1.1 4.2-1.1 6 0" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" />
      <path d="M4 14.5c4.3 1.7 11.7 1.7 16 0" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" />
      <circle cx="12" cy="9.7" r="1.1" fill="currentColor" />
    </svg>
  );
}

function SlotMachineIcon({ size = 14, strokeWidth = 1.9 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="5" y="6" width="12" height="13" rx="1.8" stroke="currentColor" strokeWidth={strokeWidth} />
      <path d="M17 9h2.2v5" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="19.2" cy="7" r="1.4" stroke="currentColor" strokeWidth={strokeWidth} />
      <path d="M7.5 11h7M7.5 15h7" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" />
      <circle cx="8.4" cy="11" r=".65" fill="currentColor" />
      <circle cx="11" cy="11" r=".65" fill="currentColor" />
      <circle cx="13.6" cy="11" r=".65" fill="currentColor" />
    </svg>
  );
}

function MagicBallIcon({ size = 14, strokeWidth = 1.9 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="10" r="6.2" stroke="currentColor" strokeWidth={strokeWidth} />
      <path d="M8.2 18.4h7.6l1.4 2.1H6.8l1.4-2.1Z" stroke="currentColor" strokeWidth={strokeWidth} strokeLinejoin="round" />
      <path d="M9.3 8.1c1.4-1.5 3.8-1.9 5.7-.8" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" opacity=".75" />
      <path d="M12 5.1v2.1M7.1 10h2.1M14.8 14.9l1.5 1.5" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" opacity=".85" />
      <circle cx="14.8" cy="9.3" r=".75" fill="currentColor" />
    </svg>
  );
}

function SprayBottleIcon({ size = 14, strokeWidth = 1.9 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M9 6h6l2 3v10a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V9l2-3Z" stroke="currentColor" strokeWidth={strokeWidth} strokeLinejoin="round" />
      <path d="M10 3h5v3h-5V3Z" stroke="currentColor" strokeWidth={strokeWidth} strokeLinejoin="round" />
      <path d="M15 5h4l2 2h-4" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round" />
      <path d="M5 7H3M5 11H2M5 15H3" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" />
      <path d="M9 13h6" stroke="currentColor" strokeWidth={strokeWidth} strokeLinecap="round" />
    </svg>
  );
}

function StatusRow({ label, color }) {
  return (
    <div style={{
      display: "flex", alignItems: "center", gap: 8,
      padding: "4px 8px", color: labelLight, letterSpacing: "0.1em",
    }}>
      <span className="dot pulse-dot" style={{ background: color, boxShadow: `0 0 6px ${color}66` }} />
      <span style={{ flex: 1 }}>{label}</span>
    </div>
  );
}

function AlertChip({ icon, label, count, color, to }) {
  return (
    <Link to={to} style={{
      display: "flex", alignItems: "center", gap: 8,
      padding: "6px 8px",
      background: count > 0 ? `${color}10` : "transparent",
      border: `0.5px solid ${count > 0 ? color + "55" : "transparent"}`,
      textDecoration: "none",
      transition: "all 0.18s",
    }}>
      <span style={{
        width: 20,
        height: 18,
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        border: `0.5px solid ${count > 0 ? color + "66" : "rgba(255,255,255,0.10)"}`,
        color: count > 0 ? color : muted,
        background: count > 0 ? `${color}12` : "rgba(255,255,255,0.02)",
        fontSize: 8,
        fontWeight: 900,
        letterSpacing: "0.04em",
      }}>{icon}</span>
      <span style={{
        flex: 1, fontSize: 9.5, letterSpacing: "0.14em",
        color: count > 0 ? color : muted, fontWeight: 600,
      }}>{label}</span>
      <span style={{
        fontSize: 11, fontWeight: 700, fontFamily: "JetBrains Mono",
        color: count > 0 ? color : muted,
        textShadow: count > 0 ? `0 0 6px ${color}80` : "none",
        minWidth: 16, textAlign: "right",
      }}>{count ?? "--"}</span>
    </Link>
  );
}

export { SystemBar };

export const tokens = {
  accent, accent2, dim, muted, labelLight, cardBg, cardBgHi, pageBg,
  hairline, hairlineAccent,
};

/**
 * Card — Bloomberg-style data panel with corner brackets and optional
 * accent stripe along the top edge.
 */
export function Card({ title, children, action = null, accentColor = accent }) {
  return (
    <div className="corner-brackets fade-in terminal-card" style={{
      background: `linear-gradient(180deg, rgba(18,21,29,0.86) 0%, rgba(8,10,16,0.94) 100%)`,
      border: hairline,
      marginBottom: 20,
      position: "relative",
      boxShadow: "0 18px 48px rgba(0,0,0,0.26), inset 0 1px 0 rgba(255,255,255,0.035)",
      backdropFilter: "blur(10px)",
      overflow: "hidden",
    }}>
      {/* Accent stripe */}
      <div style={{
        position: "absolute", top: 0, left: 0, right: 0,
        height: 1, background: `linear-gradient(90deg, ${accentColor} 0%, ${accentColor}33 30%, transparent 100%)`,
      }} />
      <div className="terminal-card-inner" style={{ padding: "17px 22px 20px" }}>
        <div className="terminal-card-header" style={{
          display: "flex", justifyContent: "space-between", alignItems: "center",
          marginBottom: 16, paddingBottom: 11, borderBottom: hairline,
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span style={{ color: accentColor, fontSize: 9 }}>▸</span>
            <span style={{
              fontSize: 10, color: labelLight, letterSpacing: "0.18em", fontWeight: 800,
            }}>{title}</span>
          </div>
          {action}
        </div>
        {children}
      </div>
    </div>
  );
}

/**
 * Stat — KPI tile with optional trend indicator + tabular numerals.
 * `trend` can be "up" | "down" | null. `accentBar` paints a thin colored
 * bar on the left edge to call attention to the most-important metric.
 */
export function Stat({ label, value, color = "#e5e7eb", sub = null,
                       trend = null, accentBar = false, testid = null }) {
  const trendColor = trend === "up" ? "#4ade80" : trend === "down" ? "#f87171" : muted;
  return (
    <div data-testid={testid} className="terminal-stat row-hover" style={{
      padding: "17px 22px", borderRight: hairline, flex: 1,
      position: "relative", transition: "background 0.15s",
      background: accentBar ? `linear-gradient(90deg, rgba(215,189,104,0.06) 0%, transparent 88%)` : "transparent",
      minWidth: 0,
    }}>
      {accentBar && (
        <div style={{
          position: "absolute", left: 0, top: 14, bottom: 14, width: 2,
          background: accent, boxShadow: `0 0 6px ${accent}80`,
        }} />
      )}
      <div style={{
        fontSize: 9, color: muted, letterSpacing: "0.18em", fontWeight: 800,
        display: "flex", alignItems: "center", gap: 6,
      }}>
        <span style={{ color: dim, fontSize: 8 }}>▸</span>
        {label}
      </div>
      <div className="num" style={{
        fontSize: 25, color, marginTop: 8, fontWeight: 800,
        fontFamily: "JetBrains Mono", letterSpacing: "0.02em",
        display: "flex", alignItems: "baseline", gap: 6,
        minWidth: 0,
        overflowWrap: "normal",
        wordBreak: "normal",
        lineHeight: 1.12,
      }}>
        {value}
        {trend && (
          <span style={{
            fontSize: 10, color: trendColor, fontWeight: 700,
            letterSpacing: "0.1em",
          }}>{trend === "up" ? "▲" : "▼"}</span>
        )}
      </div>
      {sub && <div style={{
        fontSize: 9, color: muted, marginTop: 6, letterSpacing: "0.14em",
      }}>{sub}</div>}
    </div>
  );
}

