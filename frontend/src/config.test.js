// Browser builds must call their own origin so HTTPS deployments never hit a
// hard-coded http:// backend (mixed content). Only the desktop shell keeps the
// absolute cloud address.
function loadConfig({ envUrl, desktop }) {
  const saved = process.env.REACT_APP_BACKEND_URL;
  if (envUrl === undefined) delete process.env.REACT_APP_BACKEND_URL;
  else process.env.REACT_APP_BACKEND_URL = envUrl;
  if (desktop) window.__TAURI_INTERNALS__ = {};
  let config;
  jest.isolateModules(() => { config = require("./config"); });
  delete window.__TAURI_INTERNALS__;
  if (saved === undefined) delete process.env.REACT_APP_BACKEND_URL;
  else process.env.REACT_APP_BACKEND_URL = saved;
  return config;
}

test("browser build without a backend URL uses same-origin /api", () => {
  const config = loadConfig({ envUrl: undefined, desktop: false });
  expect(config.BACKEND_BASE_URL).toBe("");
  expect(config.API).toBe("/api");
});

test("empty REACT_APP_BACKEND_URL also means same-origin", () => {
  const config = loadConfig({ envUrl: "", desktop: false });
  expect(config.API).toBe("/api");
});

test("explicit backend URL wins and drops a trailing slash", () => {
  const config = loadConfig({ envUrl: "https://terminal.example.test/", desktop: false });
  expect(config.API).toBe("https://terminal.example.test/api");
});

test("desktop shell keeps the absolute cloud backend", () => {
  const config = loadConfig({ envUrl: undefined, desktop: true });
  expect(config.BACKEND_BASE_URL).toBe(config.CLOUD_BACKEND_URL);
  expect(config.API).toBe(`${config.CLOUD_BACKEND_URL}/api`);
});
