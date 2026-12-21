import axios from "axios";
import { cycleResult } from "./ScanEvidence";

const pending = new Set();
export function scope(path, body, config) {
  if (path === "/scan/full_terminal") return "Run a full terminal cycle including eligible orders and Telegram reports";
  if (path === "/scan/run") return "Save a scan without placing orders and possibly send Telegram reports";
  if (path === "/scan/dispatch") return "Send the latest scan report to Telegram";
  if (path.endsWith("/lottery/ticket")) return `Open paper ticket for ${body.ticker} at ${body.entry_price} · ${body.variant}`;
  if (path.endsWith("/ticket/settle")) return `Settle paper ticket ${config.params.ticket_id} at ${config.params.exit_price}`;
  if (path.includes("earnings_pm")) return "Persist earnings PM decisions for week offset " + config.params.week_offset;
  if (path.includes("earnings_divergences")) return "Send Telegram divergences for week offset " + config.params.week_offset;
  if (path.endsWith("/halt")) return "Halt live and paper execution, request stale-order cancellation and notify Telegram";
  if (path.endsWith("/resume")) return "Resume live and paper execution and snapshot the daily loss baseline";
  if (path.endsWith("/learning/reset")) return "Reset all learning weights to defaults";
  if (path.endsWith("/execute")) return "Submit options order for candidate " + body?.candidate_id;
  if (path.includes("/rulesets")) return (body && !body.activate ? "Save draft " : "Activate trading rules ") + (body?.name || path);
  if (path.includes("/scheduler/")) return "Run repairs which can restart trading jobs · " + path;
  if (path.includes("/telegram/")) return "Send external Telegram messages · " + path;
  if (path.includes("/options_desk/")) return "Update options desk · risk or sync can close positions · " + path;
  return "Change server state · " + path;
}

export async function guardedPost(url, body, config) {
  const path = url.split("/api/").pop();
  const group = path.split("/")[0];
  if (pending.has(group)) throw new Error("Already pending");
  if (path.endsWith("/execute") && !body?.candidate_id) throw new Error("Missing candidate ID");
  if (!window.confirm(scope("/" + path, body, config) + "?")) throw new Error("Cancelled");
  pending.add(group);
  try {
    const response = config ? await axios.post(url, body, config) : await axios.post(url, body);
    const d = response?.data;
    if (path === "scan/full_terminal" && !cycleResult(d).ok) throw new Error("Not confirmed · " + cycleResult(d).detail);
    if (d?.ok === false || d?.skipped === true || d?.error || d?.lock_lost || d?.strategy_screener_error) {
      throw new Error("Rejected or skipped · " + (d.reason || d.outcome || d.error || path));
    }
    if (path === "scan/run" && !(Array.isArray(d?.results) && Number.isFinite(Date.parse(d?.finished_at)))) throw new Error("Missing core");
    if (path === "scan/dispatch" && !(Number.isInteger(d?.messages_built) && d.messages_built > 0 && d.messages_sent === d.messages_built))
      throw new Error("Not confirmed · incomplete Telegram delivery");
    if (path.endsWith("/execute") && !(d?.ok === true && d?.order && (d.order.id || d.order.order_id))) throw new Error("Missing order receipt");
    const acknowledged = d?.ok === true || path === "scan/run" || path === "scan/dispatch"
      || (["scan/gov", "pharma/scan", "lottery/scan"].includes(path) && (Array.isArray(d?.results) || Array.isArray(d?.candidates)))
      || (path === "pharma/shocks/scan" && Number.isFinite(d?.candidate_count))
      || (path === "options_desk/risk/check" && Number.isFinite(d?.positions_checked))
      || (path === "options_desk/sync" && d?.fill && d?.risk)
      || (["options_desk/tail/refresh", "options_desk/leaps/refresh"].includes(path) && Array.isArray(d?.candidates)) || (path.endsWith("/rulesets") && d?.ruleset_id)
      || (path === "learning/reset" && d?.reset === true)
      || (path === "learning/run" && Number.isFinite(d?.trades))
      || (path === "backtest/seed" && Number.isFinite(d?.written))
      || (path === "pnl/refresh" && Number.isFinite(d?.signals_refreshed) && Number.isFinite(d?.options_rows_refreshed))
      || (path === "options_desk/candidates/refresh" && Array.isArray(d?.candidates))
      || (path === "admin/backend_refresh" && d?.refreshed_at)
      || (path.startsWith("telegram/") && typeof d?.sent === "boolean")
      || (path === "data_quality/refresh" && Array.isArray(d?.checks));
    if (!acknowledged) throw new Error("Unrecognized response");

    return response;
  } catch (error) {
    if (error.message?.startsWith("Rejected") || error.message?.startsWith("Not confirmed")) throw error;
    const status = error.response?.status;
    throw new Error(status >= 400 && status < 500 && status !== 408
      ? "Rejected · HTTP " + status : "Outcome unknown · reconcile before retrying " + path);
  } finally {
    pending.delete(group);
  }
}
