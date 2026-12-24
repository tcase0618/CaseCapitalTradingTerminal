import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { DailyPnLEvidence } from "./DailyPnL";

jest.mock("./CrtShell", () => ({ Card: ({ children }) => <section>{children}</section>, tokens: {} }));

test("shows unknown components without implying zero", () => {
  const html = renderToStaticMarkup(<DailyPnLEvidence data={{status:"PARTIAL", components:{external_flows:null, trade_fees:0}, notes:["Missing closing snapshot"]}} />);
  expect(html).toContain("Unexplained residual");
  expect(html).toContain("Unknown");
  expect(html).toContain("$0.00");
  expect(html).toContain("Missing closing snapshot");
});

test("reports the observed move and the residual separately", () => {
  const html = renderToStaticMarkup(<DailyPnLEvidence data={{equity_change:-3, equity_change_pct:-3, components:{unexplained_residual:-1}}} />);
  expect(html).toContain("-$3.00 (-3.00%)");
  expect(html).toContain("-$1.00");
  expect(html).toContain("Prior-close to opening movement is excluded.");
});

test("uses receipt cutoffs and labels retained row timestamps separately", () => {
  const html = renderToStaticMarkup(<DailyPnLEvidence data={{
    status:"PARTIAL",
    opening:{ledger_cutoff:"2026-12-21T14:29:50Z", timestamp:"2026-12-21T14:30:00Z", equity:100},
    closing:{ledger_cutoff:"2026-12-21T20:59:50Z", timestamp:"2026-12-21T21:00:00Z", equity:110},
    components:{external_flows:null, unexplained_residual:null},
    notes:["Posted activity overlaps an uncertain broker snapshot boundary; ledger attribution is unavailable."]
  }} />);
  expect(html).toContain("9:29:50");
  expect(html).toContain("9:30:00");
  expect(html).toContain("3:59:50");
  expect(html).toContain("4:00:00");
  expect(html).toContain("not guaranteed server valuation times");
  expect(html).toContain("uncertain broker snapshot boundary");
});
