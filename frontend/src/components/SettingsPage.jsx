import { guardedPost } from "./guardedPost";
import { useEffect, useState } from "react";
import useDisplayResource from "../hooks/useDisplayResource";
import { API, BACKEND_BASE_URL } from "../config";
import { toast } from "sonner";
import { CrtShell, Card, tokens } from "./CrtShell";

const { accent, accent2, dim, muted, labelLight, hairline, cardBg } = tokens;

const isRecord = value => value != null && typeof value === "object" && !Array.isArray(value);
const isText = value => typeof value === "string" || (typeof value === "number" && Number.isFinite(value));
const displayText = value => isText(value) ? value : "--";
const records = value => Array.isArray(value) ? value.filter(isRecord) : [];
const texts = value => Array.isArray(value) ? value.filter(isText) : [];
const responsiveColumns = width => `repeat(auto-fit, minmax(min(${width}px, 100%), 1fr))`;

function useSettingsDisplay(path, setter) {
  const resource = useDisplayResource(`${API}${path}`, 30000);
  useEffect(() => { setter(resource.data); }, [resource.data, resource.updatedAt, setter]);
  return resource;
}

export default function SettingsPage() {
  const [status, setStatus] = useState(null);
  const [criteria, setCriteria] = useState(null);
  const [admin, setAdmin] = useState(null);
  const [backendRefreshing, setBackendRefreshing] = useState(false);
  const [backendBooting, setBackendBooting] = useState(false);
  const [backendLink, setBackendLink] = useState(null);
  const [diagnostics, setDiagnostics] = useState(null);
  const [updateStrategy, setUpdateStrategy] = useState(null);
  const [research, setResearch] = useState(null);
  const [telegramOps, setTelegramOps] = useState(null);
  const [truth, setTruth] = useState(null);

  const statusDisplay = useSettingsDisplay("/status", setStatus);
  const criteriaDisplay = useSettingsDisplay("/admin/pipeline_criteria", setCriteria);
  const adminDisplay = useSettingsDisplay("/admin/integration_status", setAdmin);
  const diagnosticsDisplay = useSettingsDisplay("/desktop/diagnostics", setDiagnostics);
  const updateDisplay = useSettingsDisplay("/desktop/update_strategy", setUpdateStrategy);
  const researchDisplay = useSettingsDisplay("/research/dashboard?limit_scans=180", setResearch);
  const telegramDisplay = useSettingsDisplay("/telegram/events?limit=20", setTelegramOps);
  const truthDisplay = useSettingsDisplay("/data_truth/overview", setTruth);
  const displaySources = [
    ["System status", statusDisplay], ["Pipeline criteria", criteriaDisplay], ["Integration status", adminDisplay],
    ["Desktop diagnostics", diagnosticsDisplay], ["Update strategy", updateDisplay],
    ["Research", researchDisplay], ["Telegram", telegramDisplay], ["Data truth", truthDisplay],
  ];
  const failedSources = displaySources.filter(([, resource]) => resource.error || resource.data?.ok === false).map(([label]) => label);
  const malformedSources = displaySources.filter(([, resource]) => resource.updatedAt != null && !isRecord(resource.data)).map(([label]) => label);
  const listFields = [
    ["diagnostics.checklist", diagnostics, "checklist", isRecord],
    ["update_strategy.next_steps", updateStrategy, "next_steps", isText],
    ["research.promotion_gates", research, "promotion_gates", isRecord],
    ["telegram.events", telegramOps, "events", isRecord], ["telegram.deliveries", telegramOps, "deliveries", isRecord],
    ["admin.integrations", admin, "integrations", isRecord], ["admin.jobs", admin, "jobs", isRecord],
    ["admin.commands", admin, "commands", item => isRecord(item) && typeof item.cmd === "string"],
    ["criteria.pre_filter", criteria, "pre_filter", isRecord],
    ["criteria.final_screener", criteria, "final_screener", item => isRecord(item) && typeof item.weight === "number" && Number.isFinite(item.weight)],
  ];
  const malformedLists = listFields.filter(([, data, field, valid]) => data != null &&
    (!Array.isArray(data[field]) || data[field].some(item => !valid(item)))).map(([label]) => label);

  // Only the existing manual actions request immediate display refreshes.
  const loadSystem = async () => { await Promise.allSettled(displaySources.map(([, resource]) => resource.refresh())); };

  const refreshBackendLink = async () => {
    if (backendRefreshing) return;
    setBackendRefreshing(true);
    toast("BACKEND LINK REFRESH INITIATED");
    try {
      const { data } = await guardedPost(`${API}/admin/backend_refresh`);
      setStatus(data.status || {});
      setAdmin({
        integrations: data.integrations || [],
        jobs: data.jobs || [],
        commands: data.commands || [],
      });
      setBackendLink({ ok: true, at: data.refreshed_at || new Date().toISOString() });
      await loadSystem();
      toast("BACKEND LINK REFRESHED");
    } catch (e) {
      const detail = e?.response?.data?.detail || e?.message || "failed";
      setBackendLink({ ok: false, at: new Date().toISOString(), detail });
      toast(`BACKEND LINK REFRESH FAILED - ${detail}`);
    } finally {
      setBackendRefreshing(false);
    }
  };
  const forceBootBackend = async () => {
    if (backendBooting) return;
    setBackendBooting(true);
    toast("FORCE BACKEND BOOT INITIATED");
    try {
      if (!window.__TAURI_INTERNALS__) {
        toast("FORCE BOOT IS AVAILABLE IN THE DESKTOP APP ONLY");
        return;
      }
      const { invoke } = await import("@tauri-apps/api/core");
      const result = await invoke("force_boot_backend");
      setBackendLink({
        ok: result.ok,
        at: new Date().toISOString(),
        detail: result.message,
      });
      toast(result.ok ? `BACKEND BOOT OK - ${result.message}` : `BACKEND BOOT FAILED - ${result.message}`);
      try {
        const { data } = await guardedPost(`${API}/admin/backend_refresh`);
        setStatus(data.status || {});
        setAdmin({
          integrations: data.integrations || [],
          jobs: data.jobs || [],
          commands: data.commands || [],
        });
        await loadSystem();
      } catch {}
    } catch (e) {
      const detail = e?.message || "failed";
      setBackendLink({ ok: false, at: new Date().toISOString(), detail });
      toast(`BACKEND BOOT FAILED - ${detail}`);
    } finally {
      setBackendBooting(false);
    }
  };

  const runLearning = async () => {
    toast("LEARNING CYCLE INITIATED");
    try {
      const { data } = await guardedPost(`${API}/learning/run`);
      toast(data.skipped ? `SKIPPED — ${data.reason}` : `COMPLETE — ${data.trades} TRADES`);
    } catch (error) { toast(error.message); }
  };
  const resetWeights = async () => {
    try { await guardedPost(`${API}/learning/reset`); } catch (error) { toast(error.message); return; }
    toast("WEIGHTS RESET");
  };
  const triggerPnl = async () => {
    toast("REFRESHING P&L RETURNS...");
    try {
      const { data } = await guardedPost(`${API}/pnl/refresh`);
      toast(`P&L: ${data.signals_refreshed || 0} SIGNALS · ${data.options_rows_refreshed || 0} OPTIONS`);
    } catch (error) { toast(error.message); }
  };
  const seedBacktest = async () => {
    toast("SEEDING BACKTEST...");
    try {
      const { data } = await guardedPost(`${API}/backtest/seed`);
      toast(`SEEDED ${data.written || 0} ROWS`);
    } catch (error) { toast(error.message); }
  };

  const copyDiagnostics = async () => {
    const payload = {
      copied_at: new Date().toISOString(),
      diagnostics,
      updateStrategy,
      status,
    };
    const text = JSON.stringify(payload, null, 2);
    try {
      await navigator.clipboard.writeText(text);
      toast("DESKTOP DIAGNOSTICS COPIED");
    } catch {
      window.prompt("Copy diagnostics", text);
    }
  };

  const sendTelegramOps = async (kind) => {
    const paths = {
      scan: "/telegram/events/flush_scan",
      qc: "/telegram/events/qc?send_if_clean=true",
      daily: "/telegram/events/daily_report",
      weekly: "/telegram/events/weekly_report",
    };
    toast(`TELEGRAM ${kind.toUpperCase()} DISPATCH`);
    try {
      const { data } = await guardedPost(`${API}${paths[kind]}`);
      toast(data.sent ? "TELEGRAM SENT" : `TELEGRAM NOT SENT - ${data.deduped ? "DEDUPED" : data.reason || "NO CHANGE"}`);
      await loadSystem();
    } catch (e) {
      toast(`TELEGRAM DISPATCH FAILED - ${e?.message || "ERROR"}`);
    }
  };

  return (
    <CrtShell title="SETTINGS & SYSTEM">
      {(failedSources.length > 0 || malformedSources.length > 0 || malformedLists.length > 0) && <div role="status" data-testid="settings-display-warning" className="workspace-data-warning">
        {failedSources.length > 0 && <div>Some settings data could not refresh: {failedSources.join(", ")}. Last loaded values may be outdated.</div>}
        {malformedSources.length > 0 && <div>Malformed settings responses: {malformedSources.join(", ")}.</div>}
        {malformedLists.length > 0 && <div>Settings lists are unavailable or malformed: {malformedLists.join(", ")}.</div>}
      </div>}
      <div className="settings-display-grid" style={{ display: "grid", gridTemplateColumns: responsiveColumns(360), gap: 14, marginBottom: 18 }}>
        <Card title="DESKTOP DIAGNOSTICS" accentColor={diagnostics?.ok ? "#4ade80" : "#fbbf24"}
          action={<button data-testid="copy-desktop-diagnostics" onClick={copyDiagnostics} style={btnTeal}>[ COPY DIAGNOSTICS ]</button>}>
          <div style={{ display: "grid", gridTemplateColumns: responsiveColumns(110), gap: 8, marginBottom: 12 }}>
            {records(diagnostics?.checklist).slice(0, 8).map(item => (
              <div key={item.key} style={{ border: hairline, background: item.ok ? "rgba(74,222,128,0.055)" : "rgba(250,204,21,0.055)", padding: 9 }}>
                <div style={{ color: item.ok ? "#4ade80" : "#fbbf24", fontSize: 10, fontWeight: 900 }}>{item.ok ? "READY" : "SYNC"}</div>
                <div style={{ color: labelLight, fontSize: 9, letterSpacing: "0.1em", marginTop: 5 }}>{displayText(item.label)}</div>
              </div>
            ))}
          </div>
          <Row k="APP VERSION" v={diagnostics?.app?.version || "0.1.0"} c={accent} />
          <Row k="BACKEND PID" v={diagnostics?.backend?.pid || "--"} c={accent2} />
          <Row k="BACKEND URL" v={diagnostics?.backend?.url || BACKEND_BASE_URL || "--"} />
          <Row k="LATEST SCAN" v={diagnostics?.signals?.latest_scan_at || status?.last_scan_at || "UNKNOWN"} />
          <Row k="X FACTOR 2D" v={diagnostics?.signals?.xfactor_2d ?? "--"} c={accent2} />
          <Row k="EARNINGS CACHE" v={diagnostics?.earnings_cache?.created_at || "--"} />
          <Row k="PRICE SOURCE" v={diagnostics?.backend?.price_source || "--"} c={accent2} />
        </Card>

        <Card title="UPDATE STRATEGY" accentColor={accent}>
          <Row k="CHANNEL" v={typeof updateStrategy?.channel === "string" ? updateStrategy.channel.toUpperCase() : "--"} c={accent} />
          <Row k="CURRENT VERSION" v={updateStrategy?.current_version || "0.1.0"} />
          <Row k="INSTALLER EXISTS" v={updateStrategy?.installer_exists ? "YES" : "NO"} c={updateStrategy?.installer_exists ? "#4ade80" : "#f87171"} />
          <div style={{ color: muted, fontSize: 11, lineHeight: 1.6, margin: "10px 0 12px" }}>
            {displayText(updateStrategy?.recommended_strategy)}
          </div>
          {texts(updateStrategy?.next_steps).map((step, i) => (
            <div key={i} style={{ color: labelLight, fontSize: 10, padding: "5px 0", borderBottom: hairline }}>
              <span style={{ color: accent }}>{String(i + 1).padStart(2, "0")}</span> {step}
            </div>
          ))}
          <div style={{ color: dim, fontSize: 9, marginTop: 10, overflowWrap: "anywhere" }}>
            {displayText(updateStrategy?.installer_path)}
          </div>
        </Card>
      </div>
      {/* v5.1 — Integration Status / Scheduled Jobs / Telegram Commands */}
      <Card title="R&D ENGINE STATUS" accentColor={(research?.stats?.matured_outcomes || 0) > 0 ? accent2 : "#fbbf24"}>
        <div style={{ display: "grid", gridTemplateColumns: responsiveColumns(110), gap: 8, marginBottom: 12 }}>
          <MiniStatus label="MODE" value="HOURLY" color={accent2} />
          <MiniStatus label="DECISIONS" value={research?.stats?.reconstructed_decisions ?? "--"} color={accent} />
          <MiniStatus label="MATURED" value={research?.stats?.matured_outcomes ?? "--"} color={(research?.stats?.matured_outcomes || 0) > 0 ? "#4ade80" : "#fbbf24"} />
          <MiniStatus label="PENDING" value={research?.stats?.pending_outcomes ?? "--"} color={labelLight} />
          <MiniStatus label="EXPERIMENTS" value={research?.stats?.active_experiments ?? "--"} color="#a78bfa" />
          <MiniStatus label="QLIB" value={research?.qlib?.installed ? "LIVE" : "OPTIONAL"} color={research?.qlib?.installed ? "#4ade80" : "#fbbf24"} />
        </div>
        <Row k="LATEST SCAN" v={research?.source_map?.latest_scan_at || "--"} c={accent2} />
        <Row k="LSE MARKET DATA" v={research?.source_map?.lse?.ok ? "LIVE" : "DEGRADED"} c={research?.source_map?.lse?.ok ? "#4ade80" : "#fbbf24"} />
        <Row k="PROMOTION GATE" v={records(research?.promotion_gates).find(g => g.name === "Matured outcomes")?.detail || "--"} c="#fbbf24" />
        <div style={{ color: muted, fontSize: 11, lineHeight: 1.55, marginTop: 10 }}>
          R&D stays in the background until enough 7D/30D/90D outcomes mature. It collects evidence and snapshots, but the full tab is hidden for now.
        </div>
      </Card>
      <Card title="TELEGRAM OPS LAYER" accentColor={truth?.decision === "BLOCK" ? "#f87171" : accent2}>
        <div style={{ display: "grid", gridTemplateColumns: responsiveColumns(110), gap: 8, marginBottom: 12 }}>
          <MiniStatus label="TRUTH" value={truth?.truth_grade || "--"} color={truth?.truth_grade === "A" || truth?.truth_grade === "B" ? "#4ade80" : truth?.truth_grade === "C" ? "#fbbf24" : "#f87171"} />
          <MiniStatus label="GATE" value={truth?.decision || "--"} color={truth?.decision === "BLOCK" ? "#f87171" : accent2} />
          <MiniStatus label="EVENTS" value={Array.isArray(telegramOps?.events) ? records(telegramOps.events).length : "--"} color={accent} />
          <MiniStatus label="DELIVERIES" value={Array.isArray(telegramOps?.deliveries) ? records(telegramOps.deliveries).length : "--"} color={labelLight} />
          <MiniStatus label="MODE" value="GROUPED" color={accent2} />
        </div>
        <div style={{ display: "grid", gridTemplateColumns: responsiveColumns(150), gap: 8, marginBottom: 12 }}>
          <button onClick={() => sendTelegramOps("scan")} style={btnTeal}>[ SEND SCAN REPORT ]</button>
          <button onClick={() => sendTelegramOps("qc")} style={btnGold}>[ SEND QC REPORT ]</button>
          <button onClick={() => sendTelegramOps("daily")} style={btnGold}>[ SEND DAILY ]</button>
          <button onClick={() => sendTelegramOps("weekly")} style={btnDim}>[ SEND WEEKLY ]</button>
        </div>
        {records(telegramOps?.deliveries).slice(0, 5).map((d, i) => (
          <div key={`${d.created_at}-${i}`} style={{ display: "grid", gridTemplateColumns: "minmax(0, 140px) minmax(0, 1fr) 50px", gap: 8, borderTop: hairline, padding: "7px 0", fontSize: 10, overflowWrap: "anywhere" }}>
            <span style={{ color: accent }}>{displayText(d.batch_type || "batch")}</span>
            <span style={{ color: labelLight }}>{displayText(d.title || d.message_preview)}</span>
            <span style={{ color: d.sent ? "#4ade80" : "#fbbf24", textAlign: "right" }}>{d.sent ? "SENT" : "HELD"}</span>
          </div>
        ))}
        <div style={{ color: muted, fontSize: 10, lineHeight: 1.55, marginTop: 10 }}>
          Telegram is grouped by scan, execution, QC, and scheduled reports. Routine refreshes stay silent unless status changes or severity rises.
        </div>
      </Card>
      <div className="settings-display-grid" style={{ display: "grid", gridTemplateColumns: responsiveColumns(280), gap: 14, marginBottom: 18 }}>
        <Card title={`INTEGRATION STATUS · ${Array.isArray(admin?.integrations) ? records(admin.integrations).length : "--"}`} accentColor={accent}>
          {!admin ? <div style={{ color: muted, padding: 8 }}>Loading...</div> :
            (Array.isArray(admin.integrations) ? admin.integrations : []).filter(isRecord).map((i, idx) => (
              <div key={idx} data-testid={`integ-${i.key}`} style={{
                display: "grid", gridTemplateColumns: "minmax(0, 1fr) 60px 80px", overflowWrap: "anywhere",
                padding: "6px 0", borderBottom: hairline, fontSize: 10, gap: 8, alignItems: "center",
              }}>
                <span style={{ color: labelLight }}>{displayText(i.name)}</span>
                <span style={{ color: i.ok ? "#4ade80" : "#f87171", fontWeight: 700, fontSize: 9, letterSpacing: "0.1em" }}>
                  {i.ok ? "● LIVE" : "○ DOWN"}
                </span>
                <span style={{ color: dim, fontSize: 9 }}>{typeof i.last === "string" ? i.last.slice(5, 16) || "—" : "—"}</span>
              </div>
            ))}
        </Card>
        <Card title={`SCHEDULED JOBS · ${Array.isArray(admin?.jobs) ? records(admin.jobs).length : "--"}`} accentColor={accent2}>
          {!admin ? <div style={{ color: muted, padding: 8 }}>Loading...</div> :
            (Array.isArray(admin.jobs) ? admin.jobs : []).filter(isRecord).map((j, idx) => (
              <div key={idx} data-testid={`job-${j.id}`} style={{
                padding: "6px 0", borderBottom: hairline, fontSize: 10,
              }}>
                <div style={{ color: accent2, fontWeight: 700 }}>{displayText(j.name)}</div>
                <div style={{ color: dim, fontSize: 9, marginTop: 2 }}>{displayText(j.cron)}</div>
              </div>
            ))}
        </Card>
        <Card title={`TELEGRAM COMMANDS · ${Array.isArray(admin?.commands) ? records(admin.commands).length : "--"}`} accentColor="#4ade80">
          {!admin ? <div style={{ color: muted, padding: 8 }}>Loading...</div> :
            (Array.isArray(admin.commands) ? admin.commands : []).filter(isRecord).map((c, idx) => (
              <div key={idx} data-testid={`cmd-${typeof c.cmd === "string" ? c.cmd.replace('/', '') : idx}`} style={{
                display: "grid", gridTemplateColumns: "minmax(0, 100px) minmax(0, 1fr)", overflowWrap: "anywhere",
                padding: "6px 0", borderBottom: hairline, fontSize: 10, gap: 8,
              }}>
                <span style={{ color: "#4ade80", fontFamily: "JetBrains Mono", fontWeight: 700 }}>{displayText(c.cmd)}</span>
                <span style={{ color: dim }}>{displayText(c.desc)}</span>
              </div>
            ))}
        </Card>
      </div>

      {/* ── Pipeline Criteria ── */}
      <div className="settings-display-grid" style={{ display: "grid", gridTemplateColumns: responsiveColumns(360), gap: 20, marginBottom: 4 }}>
        <Card title="PIPELINE CRITERIA · PRE-FILTER SCREENER" accentColor={accent2}>
          <div style={{ color: muted, fontSize: 11, marginBottom: 12, letterSpacing: "0.04em", lineHeight: 1.6 }}>
            What has to be true about a ticker for it to get flagged and passed to the scoring engine.
          </div>
          {!criteria ? (
            <div style={{ color: muted, padding: 10 }}>Loading...</div>
          ) : (
            (Array.isArray(criteria.pre_filter) ? criteria.pre_filter : []).filter(isRecord).map((r, i) => (
              <div key={i} style={{
                display: "grid", gridTemplateColumns: "minmax(0, 180px) minmax(0, 1fr)", overflowWrap: "anywhere",
                padding: "8px 0", borderBottom: hairline, fontSize: 12, gap: 12,
              }}>
                <span style={{ color: accent2, letterSpacing: "0.08em", fontWeight: 700 }}>
                  {displayText(r.rule)}
                </span>
                <span style={{ color: labelLight, fontSize: 11, lineHeight: 1.5 }}>{displayText(r.detail)}</span>
              </div>
            ))
          )}
        </Card>

        <Card title="PIPELINE CRITERIA · FINAL SCREENER · LIVE WEIGHTS" accentColor={accent}>
          <div style={{ color: muted, fontSize: 11, marginBottom: 12, letterSpacing: "0.04em", lineHeight: 1.6 }}>
            Case Score formula components — weights live from the learning engine.
          </div>
          {!criteria ? (
            <div style={{ color: muted, padding: 10 }}>Loading...</div>
          ) : (
            <>
              {(Array.isArray(criteria.final_screener) ? criteria.final_screener : []).filter(isRecord).map((w, i) => (
                <div key={i} style={{
                  display: "grid", gridTemplateColumns: "minmax(0, 1.6fr) 60px minmax(0, 1fr)", overflowWrap: "anywhere",
                  padding: "8px 0", borderBottom: hairline, fontSize: 12, gap: 12, alignItems: "center",
                }}>
                  <span style={{ color: accent, letterSpacing: "0.06em", fontWeight: 700, fontSize: 11 }}>
                    {displayText(w.key)}
                  </span>
                  <span className="num" style={{
                    color: accent, fontWeight: 700, fontSize: 14, textAlign: "right",
                    fontFamily: "JetBrains Mono",
                  }}>{typeof w.weight === "number" && Number.isFinite(w.weight) ? w.weight.toFixed(2) : "--"}</span>
                  <span style={{ color: muted, fontSize: 10, lineHeight: 1.5 }}>{displayText(w.description)}</span>
                </div>
              ))}
              <div style={{ marginTop: 12, padding: "10px 0", borderTop: `0.5px solid ${accent}33`,
                              color: labelLight, fontSize: 10, letterSpacing: "0.08em", lineHeight: 1.6 }}>
                <span style={{ color: dim }}>FORMULA:</span> {displayText(criteria.axiom_score_formula)}
              </div>
            </>
          )}
        </Card>
      </div>

      <div className="settings-display-grid" style={{ display: "grid", gridTemplateColumns: responsiveColumns(360), gap: 20 }}>
        <div style={{ minWidth: 0 }}>
          <Card title="INTEGRATIONS STATUS">
            <Row k="POSTGRESQL" v="[CONNECTED]" c="#4ade80" />
            <Row k="TELEGRAM BOT" v="[ACTIVE — @CaseCapitalTerminalQuant]" c="#4ade80" />
            <Row k="CLAUDE LLM" v="[ANTHROPIC KEY - 24H CACHE]" c="#4ade80" />
            <Row k="USASPENDING API" v="[PUBLIC ENDPOINT]" c="#4ade80" />
            <Row k="OPENINSIDER" v="[HTML SCRAPE]" c="#4ade80" />
            <Row k="FINVIZ" v="[HTML SCRAPE]" c="#4ade80" />
            <Row k="YAHOO FINANCE" v="[YFINANCE — DEFAULT PRICE SRC]" c="#4ade80" />
          </Card>

          <Card title="SCHEDULER JOBS">
            <Row k="08:00 ET MON-FRI" v="DAILY SCAN" />
            <Row k="12:01 ET MON-FRI" v="MID-DAY SCAN" />
            <Row k="15:30 ET MON-FRI" v="PRE-CLOSE SCAN" />
            <Row k="EVERY 15 MIN" v="UNUSUAL FLOW REFRESH" />
            <Row k="EVERY 5 MIN" v="PRICE ALERT CHECKS" />
            <Row k="23:00 ET DAILY" v="P&L REFRESH" />
            <Row k="02:00 ET DAILY" v="P&L SECOND PASS" />
            <Row k="02:00 ET SUNDAY" v="LEARNING CYCLE" c={accent} />
          </Card>

          <Card title="LEARNING ENGINE CONFIG">
            <Row k="MIN SAMPLES BEFORE ADJUST" v="10" />
            <Row k="MAX WEIGHT CHANGE PER CYCLE" v="±15%" />
            <Row k="BASELINE WIN RATE" v="50%" />
            <Row k="RETURN BASIS" v="30-DAY" />
            <Row k="HARD FLOOR/CEILING" v="ENFORCED" c={accent} />
            <Row k="FEATURE VERSION" v="3.0" />
          </Card>
        </div>

        <div style={{ minWidth: 0 }}>
          <Card title="SYSTEM STATUS"
            action={<div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              <button data-testid="settings-force-backend-boot" onClick={forceBootBackend} disabled={backendBooting} style={btnDanger}>
                [ {backendBooting ? "BOOTING" : "FORCE BOOT BACKEND"} ]
              </button>
              <button data-testid="settings-backend-link-refresh" onClick={refreshBackendLink} disabled={backendRefreshing} style={btnTeal}>
                [ {backendRefreshing ? "REFRESHING" : "BACKEND LINK REFRESH"} ]
              </button>
            </div>}>
            <Row k="BACKEND PORT" v="8001" />
            <Row k="BACKEND LINK" v={backendLink ? (backendLink.ok ? `OK ${new Date(backendLink.at).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "2-digit", minute: "2-digit" })}` : "FAILED") : "AUTO"} c={backendLink?.ok === false ? "#f87171" : accent2} />
            {backendLink?.detail && <Row k="BACKEND DETAIL" v={backendLink.detail} c={backendLink.ok ? accent2 : "#f87171"} />}
            <Row k="BOT BACKEND VERSION" v="3.0.0" c={accent} />
            <Row k="LAST SCAN" v={status?.last_scan_at || "UNKNOWN"} />
            <Row k="NEXT SCHEDULED SCAN" v="08:00 ET" />
            <Row k="SCAN IN PROGRESS" v={status?.scan_in_progress ? "YES" : "NO"}
                 c={status?.scan_in_progress ? "#fb923c" : "#4ade80"} />
            <Row k="UNIVERSE SIZE" v="~25 PRE-FILTERED CANDIDATES" />
            <Row k="CACHE STRATEGY" v="24H CLAUDE · 6H NLQ" />
          </Card>

          <Card title="MANUAL TRIGGERS">
            <div style={{ display: "grid", gridTemplateColumns: responsiveColumns(160), gap: 10 }}>
              <button data-testid="trigger-learning-btn" onClick={runLearning} style={btnGold}>
                [ RUN LEARNING CYCLE ]
              </button>
              <button data-testid="reset-weights-btn" onClick={resetWeights} style={btnDim}>
                [ RESET WEIGHTS ]
              </button>
              <button data-testid="trigger-pnl-btn" onClick={triggerPnl} style={btnGold}>
                [ REFRESH P&L ]
              </button>
              <button data-testid="seed-backtest-btn-settings" onClick={seedBacktest} style={btnGold}>
                [ SEED BACKTEST ]
              </button>
            </div>
            <div style={{ marginTop: 14, fontSize: 11, color: muted, lineHeight: 1.6 }}>
              All triggers also accessible from Telegram: /scan, /performance, /backtest_seed
            </div>
          </Card>

          <Card title="TELEGRAM COMMANDS">
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", fontSize: 12,
                            color: labelLight, gap: 6, letterSpacing: "0.04em" }}>
              <span style={{ color: accent }}>/scan</span><span>Daily scan</span>
              <span style={{ color: accent }}>/scan_gov</span><span>Gov-only scan</span>
              <span style={{ color: accent }}>/analyze TICKER</span><span>Deep dive</span>
              <span style={{ color: accent }}>/options TICKER</span><span>Options play</span>
              <span style={{ color: accent }}>/flow TICKER</span><span>Unusual flow</span>
              <span style={{ color: accent }}>/iv TICKER</span><span>IV rank</span>
              <span style={{ color: accent }}>/spread TICKER</span><span>Spread analysis</span>
              <span style={{ color: accent }}>/calls /puts</span><span>Filter today's scan</span>
              <span style={{ color: accent }}>/noiv</span><span>Low IV picks</span>
              <span style={{ color: accent }}>/performance</span><span>P&L summary</span>
              <span style={{ color: accent }}>/backtest</span><span>Backtest stats</span>
              <span style={{ color: accent }}>/backtest_seed</span><span>Seed congress data</span>
            </div>
          </Card>
        </div>
      </div>
    </CrtShell>
  );
}

function Row({ k, v, c = "#e5e7eb" }) {
  return (
    <div style={{
      display: "flex", justifyContent: "space-between", padding: "7px 0",
      fontSize: 13, letterSpacing: "0.04em", flexWrap: "wrap", gap: 8, minWidth: 0, overflowWrap: "anywhere",
    }}>
      <span style={{ color: dim, fontSize: 11, letterSpacing: "0.12em" }}>{k}</span>
      <span style={{ color: c, fontWeight: c === "#e5e7eb" ? 400 : 700, minWidth: 0 }}>{displayText(v)}</span>
    </div>
  );
}

function MiniStatus({ label, value, color }) {
  return (
    <div style={{ border: hairline, background: `${color}0d`, padding: 9, minWidth: 0 }}>
      <div style={{ color, fontSize: 14, fontWeight: 900, overflow: "hidden", textOverflow: "ellipsis" }}>{displayText(value)}</div>
      <div style={{ color: dim, fontSize: 9, letterSpacing: "0.12em", marginTop: 5 }}>{label}</div>
    </div>
  );
}

const btnGold = {
  background: "transparent", border: `0.5px solid ${accent}`,
  color: accent, fontSize: 12, padding: "10px 14px", cursor: "pointer",
  letterSpacing: "0.1em", fontFamily: "Courier New", fontWeight: 700,
};
const btnDim = {
  background: "transparent", border: `0.5px solid ${dim}`,
  color: muted, fontSize: 12, padding: "10px 14px", cursor: "pointer",
  letterSpacing: "0.1em", fontFamily: "Courier New",
};
const btnTeal = {
  background: "transparent", border: `0.5px solid ${accent2}`,
  color: accent2, fontSize: 10, padding: "7px 10px", cursor: "pointer",
  letterSpacing: "0.1em", fontFamily: "Courier New", fontWeight: 700,
};
const btnDanger = {
  background: "transparent", border: "0.5px solid #f87171",
  color: "#f87171", fontSize: 10, padding: "7px 10px", cursor: "pointer",
  letterSpacing: "0.1em", fontFamily: "Courier New", fontWeight: 700,
};
