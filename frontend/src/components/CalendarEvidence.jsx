import { useState, useEffect } from "react";

// Re-evaluate the existing receipt locally without increasing provider traffic.
export function useCalendarClock() {
  const [, tick] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => tick((n) => n + 1), 30000);
    return () => clearInterval(timer);
  }, []);
}

const rows = (x) =>
  Array.isArray(x) ? x.filter((r) => r && typeof r === "object" && !Array.isArray(r)) : [];
const text = (x) => (typeof x === "string" && x.trim() ? x : "Unknown");
export function timed(e) {
  return (
    e?.time_status !== "unknown" &&
    e?.hours_until !== null &&
    (e?.hours_until === undefined || Number.isFinite(e.hours_until)) &&
    /(?:Z|[+-]\d\d:\d\d)$/.test(e?.datetime_et) &&
    Number.isFinite(Date.parse(e.datetime_et))
  );
}

export function macroView(data, failed = false) {
  const s = data?.source;
  const events = rows(data?.events);
  const valid = events.length === data?.events?.length && Array.isArray(data?.events);
  // Forex Factory cache lifetime in services/macro_pulse.py.
  const expired = s?.fetched_at && Date.now() - Date.parse(s.fetched_at) > 15 * 60000;
  const status = failed
    ? "failed"
    : expired
      ? "stale"
      : s?.status || (s?.fresh === false ? "stale" : s?.fresh === true ? "fresh" : "unknown");
  const fresh =
    valid &&
    (!s?.coverage_end || Date.parse(s.coverage_end) > Date.now()) &&
    s?.fresh === true &&
    ["fresh", "empty"].includes(status);
  const active = fresh || (s?.fresh !== false && valid && status === "unknown" && events.length > 0);
  const next =
    data?.next_event === undefined ? events.find((e) => timed(e) && e.hours_until >= 0) : data.next_event;
  const prior = rows(data?.last_good_events);
  return {
    status: !fresh && ["empty", "fresh"].includes(status) ? "unavailable" : status,
    fresh,
    active,
    events: active ? events : [],
    prior: active ? [] : prior.length ? prior : events,
    next: fresh && timed(next) && Date.parse(next.datetime_et) > Date.now() ? next : null,
    warnings: fresh && s.warning_coverage === "feed_window",
  };
}
export function MacroCoverage({ data, failed }) {
  const view = macroView(data, failed),
    s = data?.source;
  return (
    <div role="status" style={{ fontSize: 12, lineHeight: 1.7, overflowWrap: "anywhere", marginBottom: 12 }}>
      Forex Factory · {String(view.status).toUpperCase()} · Fetched {text(s?.fetched_at)} · Attempt{" "}
      {text(s?.attempted_at)}
      <div>
        Requested range{" "}
        {view.fresh && typeof s?.window_covered === "boolean"
          ? s.window_covered
            ? "covered"
            : "partial"
          : "unknown"}{" "}
        · Feed ends {text(s?.coverage_end)} · 48h warning coverage{" "}
        {view.fresh ? text(s?.warning_coverage) : "unknown"}
      </div>
      {view.prior.length > 0 && (
        <div>
          Last good · historical display only
          {view.prior.map((r, i) => (
            <div key={i}>
              {text(r.date)} · {r.time_status !== "unknown" && r.time_et ? text(r.time_et) : "TBA"} ·{" "}
              {text(r.name)}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
export function earningsEvidence(r) {
  const proof =
    r.date_status === "confirmed" &&
    r.earnings_date &&
    !r.identity_conflict &&
    Array.isArray(r.confirmation_urls) &&
    r.confirmation_urls.some((url) => typeof url === "string" && /^https:\/\/[^/]+\//.test(url));
  const conflicts = Array.isArray(r.conflicting_dates)
    ? r.conflicting_dates.filter((x) => typeof x === "string")
    : [];
  const date = proof
    ? "Confirmed date · reviewed issuer or SEC"
    : r.identity_conflict
      ? "Identity conflict"
      : r.corroborated
        ? "Corroborated provider date · unconfirmed"
        : r.date_status === "estimated"
          ? "Provider estimate"
          : "Date unconfirmed";
  const slot =
    ["AM", "PM"].includes(r.am_pm) && r.time_status !== "unknown" && !r.identity_conflict
      ? r.am_pm + (proof && r.time_status === "confirmed" ? " confirmed" : " provider only")
      : "Time unknown";
  return [date, slot, conflicts.length ? "Conflicting dates " + conflicts.join(", ") : null]
    .filter(Boolean)
    .join(" · ");
}
export function WeekCoverage({ data }) {
  return (
    <div style={{ fontSize: 12, lineHeight: 1.7, overflowWrap: "anywhere" }} role="status">
      {["requested_week_coverage", "calendar_coverage"].map((key) => {
        const coverage = data?.[key];
        const providers = Object.entries(coverage?.providers || {});
        const days = providers.flatMap(([provider, values]) =>
          Object.entries(values || {}).map(([date, status]) => ({ provider, date, status })),
        );
        const partial =
          ["Nasdaq", "FMP", "Alpha Vantage"].some(
            (name) => Object.keys(coverage?.providers?.[name] || {}).length < 5,
          ) || days.some((d) => d.status !== "observed");
        const dates = [...new Set(days.map((d) => d.date))].sort();
        return (
          <details key={key}>
            <summary>
              {key === "calendar_coverage" ? "Displayed week" : "Requested week"} ·{" "}
              {days.length
                ? partial
                  ? "Partial coverage"
                  : "Rows observed · completeness unknown"
                : "Coverage unknown"}
              {dates.length > 0 && " · " + dates[0] + " – " + dates[dates.length - 1]}
            </summary>
            {days.map(({ provider, date, status }) => (
              <div key={provider + date}>
                {provider} · {date} · {text(status)}
              </div>
            ))}
          </details>
        );
      })}
      Provider agreement alone cannot confirm a release date or time.
    </div>
  );
}
