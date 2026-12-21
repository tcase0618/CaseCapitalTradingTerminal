const isDesktopShell = Boolean(window.__TAURI_INTERNALS__ || window.__TAURI__);
// The desktop (Tauri) shell has no page origin of its own, so it needs an
// absolute backend address. Browser builds must NOT bake one in: served from
// the VPS, the terminal calls its own origin (`/api`), which keeps working
// unchanged when nginx moves from http://<ip> to https://<domain>. A
// hard-coded http:// address here is blocked as mixed content under HTTPS.
export const CLOUD_BACKEND_URL = "http://129.121.101.96";

export const BACKEND_BASE_URL = (
  process.env.REACT_APP_BACKEND_URL ||
  (isDesktopShell ? CLOUD_BACKEND_URL : "")
).replace(/\/$/, "");
export const API = BACKEND_BASE_URL ? `${BACKEND_BASE_URL}/api` : "/api";
