export function completed(d, core = d?.finished_at) {
  return (
    typeof d?.cycle_id === "string" &&
    !!d.cycle_id.trim() &&
    d.ok !== false &&
    !d.error &&
    !d.skipped &&
    d.lock_lost === false &&
    Date.parse(d.full_cycle_finished_at) >= Date.parse(core)
  );
}
export function cycleResult(d) {
  const state =
    d?.lock_lost || d?.reason === "full_terminal_scan_lock_lost"
      ? "LOCK LOST"
      : d?.skipped
        ? "SKIPPED"
        : d?.ok === true && d.persisted === true && !!d.scan_finished_at && completed(d, d.scan_finished_at)
          ? "COMPLETED"
          : "DEGRADED / UNKNOWN · check orders before retry";
  return {
    ok: state === "COMPLETED",
    detail: [
      state,
      d?.cycle_id || "Cycle unknown",
      d?.reason,
      d?.full_cycle_finished_at,
      ...["equity_execution", "options_execution"].map(
        (k) =>
          k +
          " " +
          (d?.[k]?.skipped
            ? "Skipped"
            : d?.[k]?.ok === true
              ? "Reported success"
              : d?.[k]?.ok === false
                ? "Failed"
                : "Unknown"),
      ),
    ]
      .filter(Boolean)
      .join(" · "),
  };
}

export default function ScanEvidence({ scan }) {
  const results = Array.isArray(scan?.results) && scan.finished_at ? scan.results : null;
  const symbols = results?.map((r) => typeof r?.ticker === "string" && r.ticker.trim().toUpperCase());
  return (
    <div role="status" style={{ overflowWrap: "anywhere", fontSize: 12, lineHeight: 1.7 }}>
      Latest core · {String(scan?.finished_at || "Unknown")} · Trigger {String(scan?.triggered_by || "Unknown")} ·
      Cycle {String(scan?.cycle_id || "Unknown")}
      <div>
        Full cycle ·{" "}
        {scan?.lock_lost
          ? "LOCK LOST"
          : completed(scan) && scan.persisted !== false
            ? "Saved completion"
            : "Unknown"}{" "}
        · {String(scan?.full_cycle_finished_at || "Unknown")}
      </div>
      Universe {scan?.universe_size ?? "—"} · Prefilter {scan?.pre_filter_passed ?? "—"} · Final rows{" "}
      {results?.length ?? "—"} · Unique tickers {symbols?.every(Boolean) ? new Set(symbols).size : "—"}
      <div>See retained history for session comparisons</div>
    </div>
  );
}
