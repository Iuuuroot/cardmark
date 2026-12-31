"""v3.10.560: PWA update re-checked, the new version
waits for your tap and other files stay fresh.

A downloaded update took over at once (install called
skipWaiting) and deleted the old cache while the open
page still ran the old shell, so anything it fetched
next came from the new version mixed into the old page,
although Update now already asked the waiting worker
to take over.  Every other same-origin file was
cache-first with the query ignored, so a deck image or
data file changed on the server (or requested as
cat.jpg?v=2) served the first copy forever, and runtime
entries grew without a cap.  A hard reload was answered
from cache too, and a cached redirect could be handed
to a navigation.  The worker tests below execute sw.js
in Node against stubbed caches, not just string wiring.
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
const BASE = "https://x.test/app/";
function Response(body, opts) {
  this.body = body;
  this.status = (opts && opts.status) || 200;
  this.headers = opts && opts.headers;
}
Response.error = () => ({ body: "ERROR" });
const fresh = (body, status) => ({
  body, ok: true, status: status || 200, type: "basic",
  clone() { return fresh(body, status); },
});
function makeWorld(seed, fetchImpl) {
  const stores = new Map();
  for (const [name, entries] of Object.entries(seed)) {
    stores.set(name, new Map(Object.entries(entries)));
  }
  const handlers = {};
  const world = { stores, handlers, skipped: 0,
                  fetched: [] };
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
    fetch: (req) => {
      world.fetched.push(req.url);
      return fetchImpl(req);
    },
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
    skipWaiting: () => { world.skipped++; },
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
  // Install completes without taking over; only the
  // Update-now message asks it to.
  {
    const w = makeWorld({}, () =>
      Promise.reject(new Error("offline")));
    let done;
    w.handlers.install({ waitUntil: (p) => { done = p; } });
    await done;
    out.installSkipped = w.skipped;
    w.handlers.message({ data: { type: "SKIP_WAITING" } });
    out.messageSkipped = w.skipped;
  }
  // Non-shell online: network-first, exact URL stored.
  {
    const seed = {};
    seed[CUR] = {};
    seed[CUR][BASE + "assets/cat.jpg?v=1"] =
      { body: "OLD1" };
    const w = makeWorld(seed, () =>
      Promise.resolve(fresh("FRESH")));
    out.onlineV2 = (await dispatchFetch(w,
      get("assets/cat.jpg?v=2"))).body;
    out.onlineV1 = (await dispatchFetch(w,
      get("assets/cat.jpg?v=1"))).body;
    out.storedV2 = w.stores.get(CUR)
      .get(BASE + "assets/cat.jpg?v=2").body;
  }
  // Non-shell offline: exact URL only, never ?v=1 for ?v=3.
  {
    const seed = {};
    seed[CUR] = {};
    seed[CUR][BASE + "assets/cat.jpg?v=1"] =
      { body: "OLD1" };
    seed[CUR][BASE + "assets/cat.jpg?v=2"] =
      { body: "OLD2" };
    const w = makeWorld(seed, () =>
      Promise.reject(new Error("offline")));
    out.offlineV2 = (await dispatchFetch(w,
      get("assets/cat.jpg?v=2"))).body;
    out.offlineV3 = (await dispatchFetch(w,
      get("assets/cat.jpg?v=3"))).body;
  }
  // Shell: normal load cache-first, hard reload bypasses
  // and does not store the fresh copy into this version.
  {
    const seed = {};
    seed[CUR] = {};
    seed[CUR][BASE + "app.js"] = { body: "OLDAPP" };
    const w = makeWorld(seed, () =>
      Promise.resolve(fresh("FRESHAPP")));
    out.shellNormal = (await dispatchFetch(w,
      get("app.js"))).body;
    out.shellReload = (await dispatchFetch(w,
      get("app.js", { cache: "reload" }))).body;
    out.shellStored = w.stores.get(CUR)
      .get(BASE + "app.js").body;
    out.shellFetches = w.fetched.length;
  }
  // Range: served from the network, never stored.
  {
    const seed = {};
    seed[CUR] = {};
    const w = makeWorld(seed, () =>
      Promise.resolve(fresh("PART", 206)));
    const headers = { get: (name) =>
      name === "range" ? "bytes=0-99" : null };
    out.rangeBody = (await dispatchFetch(w,
      get("assets/clip.mp4", { headers }))).body;
    out.rangeStored = w.stores.get(CUR)
      .has(BASE + "assets/clip.mp4");
  }
  // Cached redirect navigation: plain 200 body.
  {
    const seed = {};
    seed[CUR] = {};
    seed[CUR][BASE] = { body: "INDEX",
                        redirected: true, headers: {} };
    const w = makeWorld(seed, () =>
      Promise.reject(new Error("offline")));
    const res = await dispatchFetch(w,
      get("", { mode: "navigate" }));
    out.redirectStatus = res.status;
    out.redirectBody = res.body;
    out.redirectFlag = !!res.redirected;
  }
  // Runtime cap: oldest entries go, shell stays.
  {
    const seed = {};
    seed[CUR] = {};
    seed[CUR][BASE + "app.js"] = { body: "APP" };
    for (let i = 0; i < 70; i++) {
      seed[CUR][BASE + "assets/" + i + ".jpg"] =
        { body: "img" + i };
    }
    const w = makeWorld(seed, () =>
      Promise.resolve(fresh("NEW")));
    await dispatchFetch(w, get("assets/new.jpg"));
    const keys = [...w.stores.get(CUR).keys()];
    out.runtimeKept = keys.filter(
      (k) => k.includes("/assets/")).length;
    out.shellKept = keys.includes(BASE + "app.js");
    out.newestKept = keys.includes(BASE + "assets/new.jpg");
    out.oldestKept = keys.includes(BASE + "assets/0.jpg");
  }
  console.log(JSON.stringify(out));
})().catch((err) => { console.error(err); process.exit(1); });
"""


class V310560PwaUpdate(unittest.TestCase):
    def run_worker(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS,
             str(ROOT / "mobile" / "sw.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_worker_waits_and_stays_fresh(self):
        out = self.run_worker()
        # Update waits for the tap; message takes over.
        self.assertEqual(out["installSkipped"], 0)
        self.assertEqual(out["messageSkipped"], 1)
        # Non-shell network-first with the exact URL.
        self.assertEqual(out["onlineV2"], "FRESH")
        self.assertEqual(out["onlineV1"], "FRESH")
        self.assertEqual(out["storedV2"], "FRESH")
        self.assertEqual(out["offlineV2"], "OLD2")
        self.assertEqual(out["offlineV3"], "ERROR")
        # Shell cache-first; hard reload bypasses, and
        # the fresh copy is not stored into this version.
        self.assertEqual(out["shellNormal"], "OLDAPP")
        self.assertEqual(out["shellReload"], "FRESHAPP")
        self.assertEqual(out["shellStored"], "OLDAPP")
        self.assertEqual(out["shellFetches"], 1)
        # Range served, not stored.
        self.assertEqual(out["rangeBody"], "PART")
        self.assertFalse(out["rangeStored"])
        # Redirected cached page served as plain 200.
        self.assertEqual(out["redirectStatus"], 200)
        self.assertEqual(out["redirectBody"], "INDEX")
        self.assertFalse(out["redirectFlag"])
        # Runtime cache capped, shell and newest kept.
        self.assertLessEqual(out["runtimeKept"], 64)
        self.assertTrue(out["shellKept"])
        self.assertTrue(out["newestKept"])
        self.assertFalse(out["oldestKept"])

    def test_update_tap_wiring_kept(self):
        js = read("mobile", "app.js")
        # Update now still asks the waiting worker over.
        self.assertIn(
            'waiting.postMessage({ type: "SKIP_WAITING" })',
            js)
        sw = read("mobile", "sw.js")
        self.assertIn("function matchRuntime(request)", sw)
        self.assertIn("function serveCached(hit, request)",
                      sw)
        self.assertIn("const RUNTIME_MAX = 64;", sw)
        # skipWaiting only from the message handler.
        self.assertEqual(sw.count("self.skipWaiting()"), 1)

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
            self.assertNotIn("v3.10.555 —", notes)


if __name__ == "__main__":
    unittest.main()
