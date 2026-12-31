"""v3.10.604: PWA update re-checked, offline files
survive a failed migration and private answers stay
out of the offline cache.

The root duplicate of index.html being
evicted kept every older cache forever; a wholesale
migration failure resolved as success and activate
deleted the unmigrated offline files; and a
cookie-setting or authorized runtime answer landed
in the offline cache.  The worker tests
execute sw.js in Node.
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
const OLD = "cardmark-v3.10.603";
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
const fresh = (body, status, headers, extra) =>
  Object.assign({
    body, ok: (status || 200) < 400,
    status: status || 200, type: "basic",
    headers: { get: (name) =>
      (headers || {})[name.toLowerCase()] || null },
    clone() { return fresh(body, status, headers, extra); },
  }, extra || {});
const shellSeed = (skip) => Object.fromEntries(
  SHELL.filter((rel) => rel !== skip)
    .map((rel) => [BASE + rel, { body: "shell" }]));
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
        store.set(urlOf(req), res);
        return Promise.resolve();
      },
      keys: () => store.has(BASE + "__failkeys__")
        ? Promise.reject(new Error("keys boom"))
        : Promise.resolve(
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
  { method: "GET", url: BASE + path, mode: "cors",
    headers: { get: () => null } },
  extra || {});
const bodyOf = (w, cache, path) => {
  const hit = w.stores.get(cache) &&
    w.stores.get(cache).get(BASE + path);
  return hit ? hit.body : null;
};
(async () => {
  const out = {};
  // Activate: root duplicate missing still cleans the
  // older cache; unparseable/newer caches survive.
  {
    const seed = {};
    seed[CUR] = shellSeed("");
    seed[OLD] = shellSeed();
    seed[OLD][BASE + "assets/cat.jpg"] = { body: "CAT" };
    seed[NEWER] = { [BASE + "x"]: { body: "NEW" } };
    seed["cardmark-other"] = { [BASE + "y"]: { body: "O" } };
    seed["cardmark-v3.10"] = { [BASE + "z"]: { body: "Z" } };
    seed["other-app"] = { [BASE + "w"]: { body: "W" } };
    const w = makeWorld(seed, () =>
      Promise.reject(new Error("offline")));
    await dispatchActivate(w);
    out.oldGone = !w.stores.has(OLD);
    out.migrated = bodyOf(w, CUR, "assets/cat.jpg");
    out.newerKept = w.stores.has(NEWER);
    out.legacyGone = !w.stores.has("cardmark-other") &&
      !w.stores.has("cardmark-v3.10");
    out.otherKept = w.stores.has("other-app");
    out.claimed = w.claimed;
  }
  // Wholesale migration failure keeps every source.
  {
    const seed = {};
    seed[CUR] = shellSeed();
    seed[CUR][BASE + "__failkeys__"] = { body: "X" };
    seed[OLD] = shellSeed();
    seed[OLD][BASE + "assets/cat.jpg"] = { body: "CAT" };
    const w = makeWorld(seed, () =>
      Promise.reject(new Error("offline")));
    await dispatchActivate(w);
    out.migrateFailOldKept = w.stores.has(OLD);
    out.migrateFailCat = bodyOf(w, OLD, "assets/cat.jpg");
    out.migrateFailClaimed = w.claimed;
  }
  // An older cache's copy still wins (no heal fetch
  // pairing a newer deploy into this shell), and a
  // bypass reload / error / redirect is never stored.
  {
    const seed = {};
    seed[CUR] = shellSeed("app.js");
    seed[OLD] = { [BASE + "app.js"]: { body: "OLDAPP" } };
    let fetches = 0;
    const w = makeWorld(seed, () => {
      fetches++;
      return Promise.resolve(fresh("NEWAPP", 200));
    });
    out.olderWins = (await dispatchFetch(w,
      get("app.js"))).body;
    out.olderFetches = fetches;
    out.olderNotHealed = bodyOf(w, CUR, "app.js");
  }
  for (const [name, req, res] of [
      ["bypass", get("app.js", { cache: "reload" }),
       fresh("APPJS", 200)],
      ["shellError", get("app.js"), fresh("NO", 500)],
      ["shellRedirect", get("app.js"),
       fresh("LOGIN", 200, null, { redirected: true })],
      ["shellPrivate", get("app.js"),
       fresh("APPJS", 200, { "cache-control": "private" })],
  ]) {
    const seed = {};
    seed[CUR] = shellSeed("app.js");
    const w = makeWorld(seed, () => Promise.resolve(res));
    out[name + "Body"] = (await dispatchFetch(w, req)).body;
    out[name + "Stored"] = bodyOf(w, CUR, "app.js");
  }
  // Runtime: cookie-setting / authorized answers stay
  // out; a plain public answer still stores.
  for (const [name, req, res] of [
      ["cookie", get("assets/data.json"),
       fresh("DATA", 200, { "set-cookie": "sid=1" })],
      ["authorized", get("assets/data.json", {
         headers: { get: (n) =>
           n === "authorization" ? "Bearer x" : null } }),
       fresh("DATA", 200)],
      ["plain", get("assets/data.json"),
       fresh("DATA", 200,
             { "cache-control": "public, max-age=60" })],
  ]) {
    const seed = {};
    seed[CUR] = {};
    const w = makeWorld(seed, () => Promise.resolve(res));
    out[name + "Body"] = (await dispatchFetch(w, req)).body;
    out[name + "Stored"] = w.stores.get(CUR)
      .has(BASE + "assets/data.json");
  }
  console.log(JSON.stringify(out));
})().catch((err) => { console.error(err); process.exit(1); });
"""


class V310604PwaUpdate(unittest.TestCase):
    def run_worker(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS,
             str(ROOT / "mobile" / "sw.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_activate_cleanup_and_migration_failure(self):
        out = self.run_worker()
        self.assertTrue(out["oldGone"])
        self.assertEqual(out["migrated"], "CAT")
        self.assertTrue(out["newerKept"])
        self.assertTrue(out["legacyGone"])
        self.assertTrue(out["otherKept"])
        self.assertEqual(out["claimed"], 1)
        self.assertTrue(out["migrateFailOldKept"])
        self.assertEqual(out["migrateFailCat"], "CAT")
        self.assertEqual(out["migrateFailClaimed"], 1)

    def test_shell_fresh_copy_not_stored(self):
        # Deliberate v3.10.497 design: a fresh shell copy
        # is served, never stored into this version (no
        # mixed shell); an older cache's copy still wins.
        out = self.run_worker()
        self.assertEqual(out["olderWins"], "OLDAPP")
        self.assertEqual(out["olderFetches"], 0)
        self.assertIsNone(out["olderNotHealed"])
        for name in ("bypass", "shellError",
                     "shellRedirect", "shellPrivate"):
            self.assertIsNone(out[name + "Stored"], name)
        self.assertEqual(out["bypassBody"], "APPJS")

    def test_private_runtime_not_stored(self):
        out = self.run_worker()
        self.assertEqual(out["cookieBody"], "DATA")
        self.assertFalse(out["cookieStored"])
        self.assertEqual(out["authorizedBody"], "DATA")
        self.assertFalse(out["authorizedStored"])
        self.assertEqual(out["plainBody"], "DATA")
        self.assertTrue(out["plainStored"])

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
            self.assertNotIn("v3.10.599 —", notes)


if __name__ == "__main__":
    unittest.main()
