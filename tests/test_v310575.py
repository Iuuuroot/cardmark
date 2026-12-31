"""v3.10.575: PWA update re-checked, the hourly check
runs hourly and a server error keeps the cached app.

The foreground timer ticked exactly UPDATE_CHECK_MS
after start, but lastCheck is stamped when registration
finishes, a moment later, so every tick fell just short
of due and the check slipped a whole extra hour.  A
worker another tab had already set installing fired no
updatefound here, and an update finished in another tab
left this registration waiting unannounced.  A server
error during a deploy replaced the app with the error
page although a complete shell was cached, an evicted
shell asset 404ed although the previous cache held it,
a runtime file answered 500 instead of its cached copy,
and no-store/private responses were stored in the
runtime cache.  The worker tests execute sw.js in Node.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


NODE_HARNESS = r"""
const fs = require("fs");
const vm = require("vm");
const src = fs.readFileSync(process.argv[1], "utf8");
const cur = /const CACHE = "cardmark-v(\d+)\.(\d+)\.(\d+)";/
  .exec(src);
const CUR = `cardmark-v${cur[1]}.${cur[2]}.${cur[3]}`;
const OLD = "cardmark-v3.10.574";
const BASE = "https://x.test/app/";
function Response(body, opts) {
  this.body = body;
  this.status = (opts && opts.status) || 200;
  this.headers = opts && opts.headers;
}
Response.error = () => ({ body: "ERROR" });
const fresh = (body, status, headers) => ({
  body, ok: (status || 200) < 400, status: status || 200,
  type: "basic",
  headers: { get: (name) =>
    (headers || {})[name.toLowerCase()] || null },
  clone() { return fresh(body, status, headers); },
});
function makeWorld(seed, fetchImpl) {
  const stores = new Map();
  for (const [name, entries] of Object.entries(seed)) {
    stores.set(name, new Map(Object.entries(entries)));
  }
  const handlers = {};
  const world = { stores, handlers };
  const urlOf = (req) => typeof req === "string"
    ? new URL(req, BASE).href : req.url;
  const cacheOf = (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const store = stores.get(name);
    return {
      add: (req) => {
        store.set(urlOf(req), { body: "shell" });
        return Promise.resolve();
      },
      match: (req, opts) => {
        const url = urlOf(req);
        if (opts && opts.ignoreSearch) {
          const bare = url.split("?")[0];
          for (const [k, v] of store) {
            if (k.split("?")[0] === bare) {
              return Promise.resolve(v);
            }
          }
          return Promise.resolve(undefined);
        }
        return Promise.resolve(store.get(url));
      },
      put: (req, res) => {
        store.set(urlOf(req), res);
        return Promise.resolve();
      },
      keys: () => Promise.resolve(
        [...store.keys()].map((url) => ({ url }))),
      delete: (key) => Promise.resolve(
        store.delete(key.url)),
    };
  };
  const sandbox = {
    console, URL, Response, Request: undefined,
    fetch: (req) => fetchImpl(req),
    caches: {
      open: (name) => Promise.resolve(cacheOf(name)),
      keys: () => Promise.resolve([...stores.keys()]),
      delete: (name) => Promise.resolve(
        stores.delete(name)),
      match: () => Promise.resolve(undefined),
    },
  };
  sandbox.self = {
    addEventListener: (type, fn) => { handlers[type] = fn; },
    registration: { scope: BASE },
    location: { origin: "https://x.test",
                pathname: "/app/sw.js" },
    skipWaiting: () => {},
    clients: { claim: () => {} },
  };
  vm.createContext(sandbox);
  vm.runInContext(src, sandbox);
  return world;
}
const tick = async () => {
  for (let i = 0; i < 5; i++) {
    await new Promise((r) => setImmediate(r));
  }
};
async function dispatchFetch(w, request) {
  let answered;
  w.handlers.fetch({ request,
    respondWith: (p) => { answered = p; } });
  const res = await answered;
  await tick();
  return res;
}
const get = (path, extra) => Object.assign(
  { method: "GET", url: BASE + path, mode: "cors" },
  extra || {});
(async () => {
  const out = {};
  // Navigation 500 during a deploy: cached shell wins.
  {
    const seed = {};
    seed[CUR] = {};
    seed[CUR][BASE + "index.html"] = { body: "INDEX" };
    const w = makeWorld(seed, () =>
      Promise.resolve(fresh("SERVER ERROR", 500)));
    out.nav500 = (await dispatchFetch(w,
      get("", { mode: "navigate" }))).body;
    // No cache at all: the server error still shows.
    const w2 = makeWorld({}, () =>
      Promise.resolve(fresh("SERVER ERROR", 500)));
    out.nav500NoCache = (await dispatchFetch(w2,
      get("", { mode: "navigate" }))).body;
  }
  // Evicted shell asset 404s online: previous cache fills.
  {
    const seed = {};
    seed[CUR] = {};
    seed[OLD] = {};
    seed[OLD][BASE + "app.js"] = { body: "OLDAPP" };
    const w = makeWorld(seed, () =>
      Promise.resolve(fresh("NOT FOUND", 404)));
    out.shell404 = (await dispatchFetch(w,
      get("app.js"))).body;
  }
  // Runtime file: 500 falls back to the cached copy,
  // a plain 404 still reads as gone.
  {
    const seed = {};
    seed[CUR] = {};
    seed[CUR][BASE + "assets/cat.jpg"] = { body: "CAT" };
    const w500 = makeWorld(seed, () =>
      Promise.resolve(fresh("SERVER ERROR", 500)));
    out.runtime500 = (await dispatchFetch(w500,
      get("assets/cat.jpg"))).body;
    const w404 = makeWorld(seed, () =>
      Promise.resolve(fresh("NOT FOUND", 404)));
    out.runtime404 = (await dispatchFetch(w404,
      get("assets/cat.jpg"))).body;
  }
  // no-store / private / Vary:* are never stored; a
  // plain response still is.
  for (const [name, headers] of [
      ["noStore", { "cache-control": "no-store" }],
      ["privateCc", { "cache-control": "private, max-age=0" }],
      ["varyStar", { vary: "*" }],
      ["plain", { "cache-control": "public, max-age=60" }]]) {
    const seed = {};
    seed[CUR] = {};
    const w = makeWorld(seed, () =>
      Promise.resolve(fresh("DATA", 200, headers)));
    out[name + "Body"] = (await dispatchFetch(w,
      get("assets/data.json"))).body;
    out[name + "Stored"] = w.stores.get(CUR)
      .has(BASE + "assets/data.json");
  }
  console.log(JSON.stringify(out));
})().catch((err) => { console.error(err); process.exit(1); });
"""


class V310575PwaUpdate(unittest.TestCase):
    def run_worker(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS,
             str(ROOT / "mobile" / "sw.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_server_error_keeps_cached_app(self):
        out = self.run_worker()
        self.assertEqual(out["nav500"], "INDEX")
        self.assertEqual(out["nav500NoCache"], "SERVER ERROR")
        self.assertEqual(out["shell404"], "OLDAPP")
        self.assertEqual(out["runtime500"], "CAT")
        self.assertEqual(out["runtime404"], "NOT FOUND")

    def test_no_store_never_stored(self):
        out = self.run_worker()
        for name in ("noStore", "privateCc", "varyStar"):
            self.assertEqual(out[name + "Body"], "DATA")
            self.assertFalse(out[name + "Stored"], name)
        self.assertEqual(out["plainBody"], "DATA")
        self.assertTrue(out["plainStored"])

    def test_hourly_check_and_announce_wiring(self):
        js = read("mobile", "app.js")
        # Five-minute poll, hourly throttle unchanged.
        self.assertIn("const UPDATE_POLL_MS = 5 * 60 * 1000;",
                      js)
        self.assertIn("setInterval(maybeCheck, UPDATE_POLL_MS)",
                      js)
        self.assertIn("const UPDATE_CHECK_MS = 60 * 60 * 1000;",
                      js)
        # Installing/waiting workers announced however found.
        self.assertIn("watchWorker(reg.installing)", js)
        self.assertIn("swReg.update().then(", js)
        self.assertIn("if (swReg.waiting &&", js)
        sw = read("mobile", "sw.js")
        self.assertIn("function storable(res)", sw)
        self.assertIn("const errorFallback = (res)", sw)

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            top = [line for line in notes.splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{f.__version__} —", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)
            self.assertNotIn("v3.10.570 —", notes)


if __name__ == "__main__":
    unittest.main()
