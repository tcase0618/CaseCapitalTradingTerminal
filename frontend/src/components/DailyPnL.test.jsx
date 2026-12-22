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
});
