import { pages } from "../lib/pageRegistry";
import Page, { age } from "./EarlyFindingPage";
import { renderToStaticMarkup } from "react-dom/server.node";
import useDisplayResource from "../hooks/useDisplayResource";
jest.mock("./CrtShell", () => ({ tokens: {}, CrtShell: ({ children }) => children, Card: ({ children }) => children, Stat: () => null }));

test("one Early Finding discovery route", () => {
  expect(pages.filter(p => p.path === "/early-finding")).toEqual([
    expect.objectContaining({ label: "Early Finding", group: "Discovery" }),
  ]);
});

test("old, future and missing market times never appear recent", () => {
  const now = "2026-06-08T16:00:00Z";
  expect(age(now, now, 15)).toMatch(/Recent/);
  expect(age("2026-06-08T15:40:00Z", now, 15)).toMatch(/Stale/);
  expect(age("2026-06-08T15:40:00Z", now, 60)).toMatch(/Recent/);
  expect(age(null, now, 15)).toBe("Unknown");
  expect(age("2026-06-08T16:01:00Z", now, 15)).toBe("Unknown");
});

jest.mock("../hooks/useDisplayResource", () => jest.fn());

test.each([
  [null, "Scan unavailable"],
  [{ rows: [null] }, "Scan unavailable"],
  [{ rows: [], latest: null }, "No usable snapshot"],
  [{ rows: [], latest: "2026-06-08T13:00:00Z", as_of: "2026-06-08T16:00:00Z", latest_count: 0 }, "Stale"],
  [{ rows: [], latest: "2026-06-08T16:00:00Z", as_of: "2026-06-08T16:00:00Z", latest_count: 0 }, "No hits in latest saved scan"],
])("distinguishes coverage for %j", (data, message) => {
  useDisplayResource.mockReturnValue({ data });
  expect(renderToStaticMarkup(<Page />)).toContain(message);
});
