"""v3.10.590: PWA update re-checked, offline files
survive the update that replaces the shell.

Runtime files (deck images, data) were stored in the
versioned shell cache, and activate deleted every older
cache whole once the new shell was complete — so each
update silently threw away every offline file, and the
next offline open had placeholders where the photos had
been.  A 429 for a runtime file also replaced its cached
copy with the error, and a Vary header listing * among
other fields was stored although the Cache API forbids
it.  The worker tests execute sw.js in Node.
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
const OLD = "cardmark-v3.10.589";
const OLDER = "cardmark-v3.10.588";
const NEWER = "cardmark-v3.10.999";
const BASE = "https://x.test/app/";
const SHELL = ["", "index.html", "style.css", "app.js",
  "manifest.json", "icon-180.png", "icon-192.png",
  "icon-512.png", "icon-maskable-512.png", "icon.svg",
  "fonts/jf-openhuninn-2.1.woff2",
  "fonts/OFL-openhuninn.txt"];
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
const shellSeed = () => Object.fromEntries(
  SHELL.map((rel) => [BASE + rel, { body: "shell" }]));
function makeWorld(seed, fetchImpl) {
  const stores = new Map();
  for (const [name, entries] of Object.entries(seed)) {
    stores.set(name, new Map(Object.entries(entries)));
  }
  const handlers = {};
  const world = { stores, handlers, claimed: 0 };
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
        if (res && res.body === "FAILPUT") {
          return Promise.reject(new Error("quota"));
        }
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
    clients: { claim: () => { world.claimed++; } },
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
async function dispatchActivate(w) {
  let done;
  w.handlers.activate({ waitUntil: (p) => { done = p; } });
  await done;
  await tick();
}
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
const bodyOf = (w, cache, path) => {
  const hit = w.stores.get(cache) &&
    w.stores.get(cache).get(BASE + path);
  return hit ? hit.body : null;
};
(async () => {
  const out = {};
  // Activate migrates runtime files, then deletes old.
  {
    const seed = {};
    seed[CUR] = shellSeed();
    seed[CUR][BASE + "assets/keep.jpg"] = { body: "KEEP" };
    seed[OLD] = shellSeed();
    seed[OLD][BASE + "assets/cat.jpg"] = { body: "CAT" };
    seed[OLD][BASE + "assets/plain.jpg"] =
      { body: "PLAIN" };
    seed[OLD][BASE + "assets/secret.json"] = fresh(
      "SECRET", 200, { "cache-control": "no-store" });
    seed[OLD][BASE + "assets/vary.jpg"] = fresh(
      "VARY", 200, { vary: "Accept, *" });
    seed[OLDER] = shellSeed();
    seed[OLDER][BASE + "assets/cat.jpg"] =
      { body: "OLDCAT" };
    seed[OLDER][BASE + "assets/older.jpg"] =
      { body: "OLDER" };
    seed[NEWER] = {};
    seed[NEWER][BASE + "assets/new.jpg"] = { body: "NEW" };
    const w = makeWorld(seed, () =>
      Promise.reject(new Error("offline")));
    await dispatchActivate(w);
    out.cat = bodyOf(w, CUR, "assets/cat.jpg");
    out.plain = bodyOf(w, CUR, "assets/plain.jpg");
    out.older = bodyOf(w, CUR, "assets/older.jpg");
    out.keep = bodyOf(w, CUR, "assets/keep.jpg");
    out.secret = bodyOf(w, CUR, "assets/secret.json");
    out.vary = bodyOf(w, CUR, "assets/vary.jpg");
    out.oldGone = !w.stores.has(OLD);
    out.olderGone = !w.stores.has(OLDER);
    out.newerKept = bodyOf(w, NEWER, "assets/new.jpg");
    out.claimed = w.claimed;
  }
  // Migration respects the 64 cap, newest first.
  {
    const seed = {};
    seed[CUR] = shellSeed();
    seed[CUR][BASE + "assets/keep.jpg"] = { body: "KEEP" };
    seed[OLD] = shellSeed();
    for (let i = 0; i < 70; i++) {
      seed[OLD][BASE + "assets/" + i + ".jpg"] =
        { body: "img" + i };
    }
    const w = makeWorld(seed, () =>
      Promise.reject(new Error("offline")));
    await dispatchActivate(w);
    const keys = [...w.stores.get(CUR).keys()];
    out.capRuntime = keys.filter(
      (k) => k.includes("/assets/")).length;
    out.capNewest = bodyOf(w, CUR, "assets/69.jpg");
    out.capEdge = bodyOf(w, CUR, "assets/7.jpg");
    out.capDropped = bodyOf(w, CUR, "assets/6.jpg");
    out.capKeep = bodyOf(w, CUR, "assets/keep.jpg");
    out.capOrder = keys.filter(
      (k) => k.includes("/assets/")).slice(0, 3)
      .map((k) => k.split("/").pop());
  }
  // A copy that fails keeps its source cache.
  {
    const seed = {};
    seed[CUR] = shellSeed();
    seed[OLD] = shellSeed();
    seed[OLD][BASE + "assets/fail.jpg"] =
      { body: "FAILPUT" };
    seed[OLD][BASE + "assets/ok.jpg"] = { body: "OK" };
    const w = makeWorld(seed, () =>
      Promise.reject(new Error("offline")));
    await dispatchActivate(w);
    out.failOk = bodyOf(w, CUR, "assets/ok.jpg");
    out.failSourceKept = w.stores.has(OLD);
    out.failClaimed = w.claimed;
  }
  // 429 keeps the cached runtime file; 404 still gone.
  {
    const seed = {};
    seed[CUR] = {};
    seed[CUR][BASE + "assets/cat.jpg"] = { body: "CAT" };
    const w429 = makeWorld(seed, () =>
      Promise.resolve(fresh("SLOW DOWN", 429)));
    out.runtime429 = (await dispatchFetch(w429,
      get("assets/cat.jpg"))).body;
    const w404 = makeWorld(seed, () =>
      Promise.resolve(fresh("NOT FOUND", 404)));
    out.runtime404 = (await dispatchFetch(w404,
      get("assets/cat.jpg"))).body;
  }
  // Vary listing * is never stored; plain still is.
  for (const [name, headers] of [
      ["varyList", { vary: "Accept, *" }],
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


class V310590PwaUpdate(unittest.TestCase):
    def run_worker(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS,
             str(ROOT / "mobile" / "sw.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_offline_files_survive_update(self):
        out = self.run_worker()
        self.assertEqual(out["cat"], "CAT")
        self.assertEqual(out["plain"], "PLAIN")
        self.assertEqual(out["older"], "OLDER")
        self.assertEqual(out["keep"], "KEEP")
        self.assertIsNone(out["secret"])
        self.assertIsNone(out["vary"])
        self.assertTrue(out["oldGone"])
        self.assertTrue(out["olderGone"])
        self.assertEqual(out["newerKept"], "NEW")
        self.assertEqual(out["claimed"], 1)

    def test_migration_cap_and_failure(self):
        out = self.run_worker()
        self.assertEqual(out["capRuntime"], 64)
        self.assertEqual(out["capNewest"], "img69")
        self.assertEqual(out["capEdge"], "img7")
        self.assertIsNone(out["capDropped"])
        self.assertEqual(out["capKeep"], "KEEP")
        self.assertEqual(out["capOrder"],
                         ["keep.jpg", "7.jpg", "8.jpg"])
        self.assertEqual(out["failOk"], "OK")
        self.assertTrue(out["failSourceKept"])
        self.assertEqual(out["failClaimed"], 1)

    def test_transient_error_and_vary(self):
        out = self.run_worker()
        self.assertEqual(out["runtime429"], "CAT")
        self.assertEqual(out["runtime404"], "NOT FOUND")
        self.assertEqual(out["varyListBody"], "DATA")
        self.assertFalse(out["varyListStored"])
        self.assertEqual(out["plainBody"], "DATA")
        self.assertTrue(out["plainStored"])

    def test_focus_recheck_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn('window.addEventListener("focus"',
                      js)
        sw = read("mobile", "sw.js")
        self.assertIn("function migrateRuntime(cache)", sw)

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
            self.assertNotIn("v3.10.585 —", notes)


if __name__ == "__main__":
    unittest.main()
