import React from "react";
import { renderToString } from "react-dom/server.node";
import EquityShadowLab from "./EquityShadowLab";
import useDisplayResource from "../hooks/useDisplayResource";

jest.mock("../hooks/useDisplayResource", () => ({ __esModule: true, default: jest.fn() }));
jest.mock("./CrtShell", () => ({ Card: ({ title, children }) => <section>{title}{children}</section>, tokens: {} }));

test("empty forward sample is not presented as calibrated or profitable", () => {
  useDisplayResource.mockReturnValue({ data: { mode: "SHADOW_ONLY" }, refresh: jest.fn() });
  const html = renderToString(<EquityShadowLab />);
  expect(html).toContain("LIVE RULES UNCHANGED");
  expect(html).toContain("Awaiting nonoverlapping");
  expect(html).not.toContain("NaN");
});

test("insufficient probability is withheld and live points stay separate", () => {
  useDisplayResource.mockReturnValue({ data: {
    strategy_coverage: [{ strategy_id: "CORE", mature_episodes: 2 }],
    strategy_scorecards: [{ strategy_id: "CORE", horizon_sessions: 3, episodes: 2, baseline_mean_net_pct: -1, daily_ratchet_mean_net_pct: .5 }],
    calibration: { "CORE|APPROVED|raw|7": { samples: 2, observed_win_rate: .5, smoothed_win_probability: .5, status: "INSUFFICIENT_DATA" } },
    recent_evidence: [{ ticker: "TEST", strategy_id: "CORE", observed_at: "today", pm_score: 75,
      evidence_audit: { shadow_overlap_adjusted_points: 60, raw_label_count: 4, evidence_family_count: 2, direction_conflicts: [] } }],
  }, refresh: jest.fn() });
  const html = renderToString(<EquityShadowLab />);
  expect(html).toContain("Insufficient data");
  expect(html).toContain("Shadow overlap points");
  expect(html).toContain("-1.00%");
  expect(html).toContain("NOT ACTUAL FILLS");
});

test("unavailable provider is not silently shown as a zero return", () => {
  useDisplayResource.mockReturnValue({ data: null, error: new Error("unavailable"), refresh: jest.fn() });
  const html = renderToString(<EquityShadowLab />);
  expect(html).toContain("Shadow research unavailable");
  expect(html).not.toContain("0.00%");
});

test("forward progress shows sample targets but does not invent empty returns", () => {
  useDisplayResource.mockReturnValue({ data: { registered_at: "2026-12-11T23:00:00Z", strategies: [{
    strategy_id: "CORE", fully_paired_closed: 0, distinct_entry_days: 0, distinct_tickers: 0,
    comparisons: {}, judgment: "COLLECTING_OR_INCONCLUSIVE", reasons: ["insufficient_samples"],
  }] }, refresh: jest.fn() });
  const html = renderToString(<EquityShadowLab />);
  expect(html).toContain("Core · next open / 10 sessions");
  expect(html).toContain("Collecting / inconclusive");
  expect(html).toContain("Paired closes / 30");
  expect(html).not.toContain("$0.00");
});
