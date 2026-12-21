import axios from "axios";
import { guardedPost } from "./guardedPost";
import { cycleResult } from "./ScanEvidence";
jest.mock("axios", () => ({ post: jest.fn() }));
const d = { snapshot_at: "2026-12-18T15:00:00Z", as_of: "2026-12-18T15:00:02Z" };
test("completion requires persisted full receipt", () => {
  const cycle = {
    ok: true,
    lock_lost: false,
    persisted: true,
    cycle_id: "c",
    scan_finished_at: d.snapshot_at,
    full_cycle_finished_at: d.as_of,
  };
  expect(cycleResult(cycle).ok).toBe(true);
  for (const change of [
    { persisted: false },
    { lock_lost: true },
    { full_cycle_finished_at: null },
    { skipped: true },
  ])
    expect(cycleResult({ ...cycle, ...change }).ok).toBe(false);
});
test("duplicate repairs blocked and unknown outcomes retained", async () => {
  const confirm = jest.spyOn(window, "confirm").mockReturnValue(true);
  const url = "/api/scheduler/watchdog";
  axios.post.mockResolvedValueOnce({ data: { ok: false } }).mockRejectedValueOnce(new Error("timeout"));
  const first = guardedPost(url);
  await Promise.all([
    expect(guardedPost(url)).rejects.toThrow("pending"),
    expect(first).rejects.toThrow("Rejected"),
  ]);
  expect(axios.post).toHaveBeenCalledTimes(1);
  await expect(guardedPost(url)).rejects.toThrow("unknown");
  confirm.mockRestore();
});


test("scan-only requires a core receipt and cancellation sends nothing", async () => {
  const confirm = jest.spyOn(window, "confirm").mockReturnValueOnce(false).mockReturnValue(true);
  axios.post.mockClear();
  await expect(guardedPost("/api/scan/run")).rejects.toThrow("Cancelled");
  expect(axios.post).not.toHaveBeenCalled();
  axios.post.mockResolvedValueOnce({data:{ok:true}});
  await expect(guardedPost("/api/scan/run")).rejects.toThrow("unknown");
  axios.post.mockResolvedValueOnce({data:{results:[],finished_at:d.as_of}});
  await expect(guardedPost("/api/scan/run")).resolves.toBeTruthy();
  confirm.mockRestore();
});
