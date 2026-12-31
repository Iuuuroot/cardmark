"""v3.10.603: cross-tab sync re-checked.

A star/pause the other tab removed resurrected when this
tab had only graded the card; the pause expiry used max()
and resurrected the longer old one.  Deck fields beyond
name/star/cards, a folder's membership order, the desktop
folder list order and a nested structured setting all
landed whole from one side, losing the other side's half.
"""
import json, pathlib, subprocess, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")

class Sync603(unittest.TestCase):
    def test_desktop_folder_order_and_nested(self):
        merge = f.merge_settings_external
        base = {"folders": [
            {"id": "folder-1", "name": "F",
             "decks": ["deck-1", "deck-2"]},
            {"id": "folder-2", "name": "G", "decks": []}]}
        local = {"folders": [
            {"id": "folder-2", "name": "G", "decks": []},
            {"id": "folder-1", "name": "F",
             "decks": ["deck-2", "deck-1"]}]}
        existing = {"folders": [
            {"id": "folder-1", "name": "F2",
             "decks": ["deck-1", "deck-2"]},
            {"id": "folder-2", "name": "G", "decks": []}]}
        out = merge(local, existing, base)["folders"]
        self.assertEqual([x["id"] for x in out],
                         ["folder-2", "folder-1"])
        self.assertEqual(out[1]["name"], "F2")
        self.assertEqual(out[1]["decks"],
                         ["deck-2", "deck-1"])
        # Both sides reordered differently: file order stands.
        def one(decks):
            return {"folders": [{"id": "folder-1",
                                 "name": "F",
                                 "decks": decks}]}
        out = merge(one(["deck-3", "deck-1", "deck-2"]),
                    one(["deck-2", "deck-3", "deck-1"]),
                    one(["deck-1", "deck-2",
                         "deck-3"]))["folders"]
        self.assertEqual(out[0]["decks"],
                         ["deck-2", "deck-3", "deck-1"])
        # Nested structured setting merges per subfield.
        self.assertEqual(
            merge({"x": {"a": {"p": 2, "q": 1}}},
                  {"x": {"a": {"p": 1, "q": 2}}},
                  {"x": {"a": {"p": 1, "q": 1}}}),
            {"x": {"a": {"p": 2, "q": 2}}})
        self.assertEqual(
            merge({"x": {"a": {"p": 2}}},
                  {"x": {"a": {"q": 2}}}, {}),
            {"x": {"a": {"p": 2, "q": 2}}})
    def test_mobile_mirror(self):
        script = """
const m = require("./mobile/app.js");
const clone = (o) => JSON.parse(JSON.stringify(o));
const deck = (id, name) => ({id, name, favorite: false,
  cards: [{q: name, a: name, tags: [], hint: ""}]});
const base = () => ({decks: [deck("deck-1", "A"),
  deck("deck-2", "B")], activeDeck: 0, cards: [],
  stats: {c1: {right: 1, wrong: 0, favorite: true}},
  daily: {}, folders: [{id: "folder-1", name: "F",
    decks: ["deck-1", "deck-2"]}],
  deckCovers: {}, studyPlan: null, lang: "zh",
  theme: "light", themeLight: "light", themeDark: "dark",
  mode: "learn", shuffle: false, haptics: true,
  dailyGoal: 20, schedulerAlgorithm: "sm2",
  fsrsRetention: 0.9, fsrsScale: 1, planNotify: true,
  planRemindedDate: ""});
// Other tab unstars, this tab only grades: stays unstarred.
let b = base(), l = clone(b), h = clone(b);
l.stats.c1.right = 2; delete h.stats.c1.favorite;
let r = m.mergePendingProgress(l, h, b);
if (r.stats.c1.favorite || r.stats.c1.right !== 2)
  throw new Error("unstar " + JSON.stringify(r.stats.c1));
// Other tab unpauses, this tab only grades: stays unpaused.
b = base();
b.stats.c1 = {right: 1, wrong: 0, suspended: true,
              suspendedUntil: 9999};
l = clone(b); h = clone(b);
l.stats.c1.right = 2;
delete h.stats.c1.suspended;
delete h.stats.c1.suspendedUntil;
r = m.mergePendingProgress(l, h, b);
if (r.stats.c1.suspended || r.stats.c1.suspendedUntil)
  throw new Error("unpause " + JSON.stringify(r.stats.c1));
// Shortened expiry here, grade there: the short one wins.
b = base();
b.stats.c1 = {right: 1, wrong: 0, suspended: true,
              suspendedUntil: 9999};
l = clone(b); h = clone(b);
l.stats.c1.suspendedUntil = 1000; h.stats.c1.right = 2;
r = m.mergePendingProgress(l, h, b);
if (r.stats.c1.suspendedUntil !== 1000)
  throw new Error("expiry " + JSON.stringify(r.stats.c1));
// Pending star here, grade there: the star survives.
b = base(); delete b.stats.c1.favorite;
l = clone(b); h = clone(b);
l.stats.c1.favorite = true; h.stats.c1.right = 5;
r = m.mergePendingProgress(l, h, b);
if (!r.stats.c1.favorite || r.stats.c1.right !== 5)
  throw new Error("star " + JSON.stringify(r.stats.c1));
// Deck extra field here, card edit there: both stay.
b = base(); l = clone(b); h = clone(b);
l.decks[0].description = "local note";
h.decks[0].cards[0].hint = "remote hint";
r = m.mergePendingProgress(l, h, b);
if (r.decks[0].description !== "local note" ||
    r.decks[0].cards[0].hint !== "remote hint")
  throw new Error("deck extra " +
    JSON.stringify(r.decks[0]));
// Folder membership reorder here, rename there: both stay.
b = base(); l = clone(b); h = clone(b);
l.folders[0].decks = ["deck-2", "deck-1"];
h.folders[0].name = "F2";
r = m.mergePendingProgress(l, h, b);
if (r.folders[0].name !== "F2" ||
    r.folders[0].decks.join() !== "deck-2,deck-1")
  throw new Error("folder " + JSON.stringify(r.folders[0]));
// Nested structured setting merges per subfield.
b = base(); b.myExtra = {x: {p: 1, q: 1}};
l = clone(b); h = clone(b);
l.myExtra.x.p = 2; h.myExtra.x.q = 2;
r = m.mergePendingProgress(l, h, b);
if (r.myExtra.x.p !== 2 || r.myExtra.x.q !== 2)
  throw new Error("nested " + JSON.stringify(r.myExtra));
console.log("ok");
"""
        out = subprocess.run(["node", "-e", script], cwd=ROOT,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
    def test_version_consistent(self):
        v = f.__version__
        self.assertEqual(json.loads((ROOT / "package.json")
                         .read_text())["version"], v)
        self.assertIn(f'version = "{v}"',
                      (ROOT / "pyproject.toml").read_text())
        self.assertIn(f"cardmark-v{v}",
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(f'app_version: "{v}"'), 2)
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = (ROOT / ".github/workflows" / wf).read_text()
            notes = [l for l in text.splitlines()
                     if "- **v" in l]
            self.assertEqual(len(notes), 5, wf)
            self.assertIn(f"v{v} —", notes[0])
            self.assertIn("plain words", notes[0])
            self.assertIn("Gemini photo cards", notes[0])
if __name__ == "__main__":
    unittest.main()
