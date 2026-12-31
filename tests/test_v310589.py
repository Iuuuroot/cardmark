"""v3.10.589: cross-tab sync re-checked.

Active deck compared by index, not identity: deleting a
deck before it or reordering swallowed the other tab's
switch.  A structured extra setting both sides changed
landed whole, losing the other side's field.
"""
import json, pathlib, subprocess, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")

class Sync589(unittest.TestCase):
    def test_desktop_extra_per_field(self):
        merge = f.merge_settings_external
        self.assertEqual(
            merge({"x": {"a": 2, "b": 1}},
                  {"x": {"a": 1, "b": 2}},
                  {"x": {"a": 1, "b": 1}}),
            {"x": {"a": 2, "b": 2}})
        # Made on both sides: fields union.
        self.assertEqual(
            merge({"x": {"a": 2}}, {"x": {"b": 2}}, {}),
            {"x": {"a": 2, "b": 2}})
        # A field deleted here, untouched in file, stays gone;
        # scalar and list settings keep the old rule.
        self.assertEqual(
            merge({"x": {"a": 2}}, {"x": {"a": 1, "b": 2}},
                  {"x": {"a": 1, "b": 1}}),
            {"x": {"a": 2}})
        self.assertEqual(
            merge({"x": [2]}, {"x": [3]}, {"x": [1]}),
            {"x": [2]})
        self.assertEqual(
            merge({"x": "local"}, {"x": "file"}, {"x": "base"}),
            {"x": "local"})
    def test_mobile_mirror(self):
        script = """
const m = require("./mobile/app.js");
const clone = (o) => JSON.parse(JSON.stringify(o));
const deck = (id, name) => ({id, name, favorite: false,
  cards: [{q: name, a: name, tags: [], hint: ""}]});
const base = () => ({decks: [deck("deck-1", "A"),
  deck("deck-2", "B"), deck("deck-3", "C")], activeDeck: 1,
  cards: [], stats: {}, daily: {}, folders: [],
  deckCovers: {}, studyPlan: null, lang: "zh",
  theme: "light", themeLight: "light", themeDark: "dark",
  mode: "learn", shuffle: false, haptics: true,
  dailyGoal: 20, schedulerAlgorithm: "sm2",
  fsrsRetention: 0.9, fsrsScale: 1, planNotify: true,
  planRemindedDate: ""});
const activeName = (r) => r.decks[r.activeDeck].name;
// Delete a deck before the active one here (active follows
// B), other tab switches to C: C wins, not B by index.
let b = base(), l = clone(b), h = clone(b);
l.decks = l.decks.filter((d) => d.id !== "deck-1");
l.activeDeck = 0; h.activeDeck = 2;
let r = m.mergePendingProgress(l, h, b);
if (activeName(r) !== "C")
  throw new Error("delete-before " + activeName(r));
// Reorder here (active follows B), other tab switches to A.
b = base(); l = clone(b); h = clone(b);
l.decks.reverse(); l.activeDeck = 1; h.activeDeck = 0;
r = m.mergePendingProgress(l, h, b);
if (activeName(r) !== "A")
  throw new Error("reorder " + activeName(r));
// Both tabs really switch: pending local intent wins.
b = base(); b.activeDeck = 0; l = clone(b); h = clone(b);
l.activeDeck = 1; h.activeDeck = 2;
r = m.mergePendingProgress(l, h, b);
if (activeName(r) !== "B")
  throw new Error("both switch " + activeName(r));
// Other tab's active deck deleted here: clamp, no crash.
b = base(); b.activeDeck = 0; l = clone(b); h = clone(b);
l.decks = l.decks.filter((d) => d.id !== "deck-2");
h.activeDeck = 1;
r = m.mergePendingProgress(l, h, b);
if (!r.decks[r.activeDeck]) throw new Error("clamp");
// Structured extra: per field, and union when both made it.
b = base(); b.myExtra = {x: 1, y: 1};
l = clone(b); h = clone(b);
l.myExtra.x = 2; h.myExtra.y = 2;
r = m.mergePendingProgress(l, h, b);
if (r.myExtra.x !== 2 || r.myExtra.y !== 2)
  throw new Error("extra " + JSON.stringify(r.myExtra));
b = base(); l = clone(b); h = clone(b);
l.myExtra = {x: 2}; h.myExtra = {y: 2};
r = m.mergePendingProgress(l, h, b);
if (r.myExtra.x !== 2 || r.myExtra.y !== 2)
  throw new Error("extra made " + JSON.stringify(r.myExtra));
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
