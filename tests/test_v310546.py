"""v3.10.546: PWA update re-checked, the new version
never mixes with the old shell.

While a newer version was still downloading, a missing
file in the current shell could be borrowed from that
half-downloaded newer cache (new code, old page);
activating could delete the newer cache mid-install;
and a missing icon/font could be filled from another
app's cache on the same origin via the global match.
The update check could read a browser-cached worker
script and miss the new version, a foreground app never
checked again, a back-forward-cache restore neither
checked nor re-showed the pending notice, and Update
now only reloaded while the waiting worker stayed
waiting.  The worker tests below execute sw.js in Node
against stubbed caches, not just string wiring.
"""
import json
import pathlib
import re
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
const ver = (patch) =>
  `cardmark-v${cur[1]}.${cur[2]}.${patch}`;
const CUR = ver(Number(cur[3]));
const OLDER = ver(Number(cur[3]) - 1);
const NEWER = ver(Number(cur[3]) + 1);
const SHELL = ["./", "index.html", "style.css", "app.js",
  "manifest.json", "icon-180.png", "icon-192.png",
  "icon-512.png", "icon-maskable-512.png", "icon.svg",
  "fonts/jf-openhuninn-2.1.woff2",
  "fonts/OFL-openhuninn.txt"];
const keyOf = (req) => {
  const u = typeof req === "string" ? req : req.url;
  return u.replace("https://x.test/app/", "")
          .split("?")[0];
};
function makeWorld(seed, failAdd) {
  const stores = new Map();
  for (const [name, entries] of Object.entries(seed)) {
    stores.set(name, new Map(Object.entries(entries)));
  }
  const handlers = {};
  const world = { stores, handlers, skipped: 0,
                  claimed: 0, deleted: [] };
  const cacheOf = (name) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const store = stores.get(name);
    return {
      add: (req) => {
        const k = keyOf(req);
        if (failAdd && failAdd.has(k)) {
          return Promise.reject(new Error("404 " + k));
        }
        store.set(k, { body: CUR + ":" + k });
        return Promise.resolve();
      },
      match: (req) =>
        Promise.resolve(store.get(keyOf(req))),
      put: (req, res) => {
        store.set(keyOf(req), res);
        return Promise.resolve();
      },
      // v3.10.604: the real Cache API always has
      // keys/delete; migration lists runtime entries.
      keys: () => Promise.resolve(
        [...store.keys()].map((k) => ({
          url: "https://x.test/app/" + k }))),
      delete: (key) => Promise.resolve(
        store.delete(keyOf(key))),
    };
  };
  const sandbox = {
    console,
    URL,
    Request: undefined,
    Response: { error: () => ({ body: "ERROR" }) },
    fetch: () => Promise.reject(new Error("offline")),
    caches: {
      open: (name) => Promise.resolve(cacheOf(name)),
      keys: () => Promise.resolve([...stores.keys()]),
      delete: (name) => {
        world.deleted.push(name);
        return Promise.resolve(stores.delete(name));
      },
      // Global match would hand back another app's copy;
      // the worker must never use it for the shell fill.
      match: () => Promise.resolve({ body: "OTHER-APP" }),
    },
  };
  sandbox.self = {
    addEventListener: (type, fn) => { handlers[type] = fn; },
    registration: { scope: "https://x.test/app/" },
    location: { origin: "https://x.test",
                pathname: "/app/sw.js" },
    skipWaiting: () => { world.skipped++; },
    clients: { claim: () => { world.claimed++; } },
  };
  vm.createContext(sandbox);
  vm.runInContext(src, sandbox);
  return world;
}
const fullShell = (tag) => Object.fromEntries(
  SHELL.map((k) => [k, { body: tag + ":" + k }]));
(async () => {
  const out = {};
  // Fetch: evicted entry borrows from the OLDER cache,
  // never the newer half-downloaded one.
  {
    const seed = {};
    seed[CUR] = fullShell("cur");
    delete seed[CUR]["app.js"];
    seed[OLDER] = { "app.js": { body: "OLDER" } };
    seed[NEWER] = { "app.js": { body: "NEWER" } };
    const w = makeWorld(seed);
    let answered;
    w.handlers.fetch({
      request: { method: "GET",
                 url: "https://x.test/app/app.js",
                 mode: "cors" },
      respondWith: (p) => { answered = p; },
    });
    out.fetchBorrowed = (await answered).body;
  }
  // Activate: older + legacy caches go, the newer
  // update's cache survives.
  {
    const seed = {};
    seed[CUR] = fullShell("cur");
    seed[OLDER] = fullShell("old");
    seed[NEWER] = fullShell("new");
    seed["cardmark-legacy"] = {};
    seed["other-app"] = {};
    const w = makeWorld(seed);
    let done;
    w.handlers.activate({ waitUntil: (p) => { done = p; } });
    await done;
    out.deleted = w.deleted.sort();
    out.kept = [...w.stores.keys()].sort();
    out.claimed = w.claimed;
  }
  // Install: a failed non-core asset fills from the
  // older cache only (v3.10.560: no skipWaiting).
  {
    const seed = {};
    seed[OLDER] = { "icon.svg": { body: "OLDER-ICON" } };
    seed[NEWER] = { "icon.svg": { body: "NEWER-ICON" } };
    const w = makeWorld(seed, new Set(["icon.svg"]));
    let done;
    w.handlers.install({ waitUntil: (p) => { done = p; } });
    await done;
    out.filledIcon =
      w.stores.get(CUR).get("icon.svg").body;
    out.installSkipped = w.skipped;
  }
  // Message: SKIP_WAITING takes over; junk does not.
  {
    const w = makeWorld({});
    w.handlers.message({ data: { type: "JUNK" } });
    out.junkSkipped = w.skipped;
    w.handlers.message({ data: { type: "SKIP_WAITING" } });
    out.messageSkipped = w.skipped;
  }
  console.log(JSON.stringify(out));
})().catch((err) => { console.error(err); process.exit(1); });
"""


class V310546PwaUpdate(unittest.TestCase):
    def run_worker(self):
        proc = subprocess.run(
            ["node", "-e", NODE_HARNESS,
             str(ROOT / "mobile" / "sw.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_worker_never_mixes_versions(self):
        out = self.run_worker()
        # Evicted entry: older shell lends, newer does not.
        self.assertEqual(out["fetchBorrowed"], "OLDER")
        # Activate cleans older + legacy, keeps the newer
        # update and other apps' caches.
        major, minor, patch = f.__version__.split(".")
        older = f"cardmark-v{major}.{minor}.{int(patch) - 1}"
        newer = f"cardmark-v{major}.{minor}.{int(patch) + 1}"
        self.assertEqual(out["deleted"],
                         sorted([older, "cardmark-legacy"]))
        self.assertIn(newer, out["kept"])
        self.assertIn("other-app", out["kept"])
        self.assertEqual(out["claimed"], 1)
        # Install fill: older icon, not newer/other-app.
        self.assertEqual(out["filledIcon"], "OLDER-ICON")
        # v3.10.560: install no longer skipWaiting — the
        # update waits for the Update-now tap.
        self.assertEqual(out["installSkipped"], 0)
        # Waiting worker takes over on request only.
        self.assertEqual(out["junkSkipped"], 0)
        self.assertEqual(out["messageSkipped"], 1)

    def test_update_check_and_apply_wiring(self):
        js = read("mobile", "app.js")
        # Worker script fetched fresh, plain fallback once.
        self.assertIn('{ updateViaCache: "none" }', js)
        self.assertIn("swPlainRegister", js)
        # Foreground + back-forward-cache restore check
        # and re-show the pending notice.
        self.assertIn(
            "setInterval(maybeCheck, UPDATE_POLL_MS)", js)
        self.assertIn('window.addEventListener("pageshow"',
                      js)
        self.assertIn("if (!e.persisted) return;", js)
        # Update now asks the waiting worker to take over
        # and reloads on the takeover.
        self.assertIn("const applyUpdate = () => {", js)
        self.assertIn(
            'waiting.postMessage({ type: "SKIP_WAITING" })',
            js)
        self.assertIn("updateReloadArmed", js)
        sw = read("mobile", "sw.js")
        self.assertNotIn("caches.match(url)", sw)
        self.assertIn("function matchOlder(request, ignoreSearch)", sw)
        self.assertIn("cacheCmp(k) !== 1", sw)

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


if __name__ == "__main__":
    unittest.main()
