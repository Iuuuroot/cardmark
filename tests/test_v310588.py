"""v3.10.588: restore re-checked.

Active deck named by name/id restored onto deck 0; same
deck with stray spaces renamed into a second copy on the
phone; sprint/blocks best written as text was lost there.
"""
import json, pathlib, subprocess, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
DECKS = [
    {"id": "deck-1", "name": "食物",
     "cards": [{"q": "apple", "a": "蘋果"}]},
    {"id": "deck-2", "name": "動物",
     "cards": [{"q": "cat", "a": "貓"}]},
]

def parsed(active, **extra):
    return f.parse_backup({
        "kind": "cardmark-backup", "backup_version": 1,
        "decks": DECKS, "active_deck": active, **extra})

class Restore588(unittest.TestCase):
    def test_active_deck_named(self):
        for active in ("動物", "deck-2", {"name": "動物"},
                       {"id": "deck-2"}, " 動物 "):
            self.assertEqual(parsed(active)["active_deck"], 1,
                             active)
        self.assertEqual(parsed("不存在")["active_deck"], 0)
        self.assertEqual(parsed(1)["active_deck"], 1)
        self.assertEqual(parsed("第1副")["active_deck"], 0)
    def test_active_twin_rules(self):
        # A named canonical wins over an index twin; a junk
        # name falls through to the good twin.
        self.assertEqual(
            parsed("動物", current_deck=0)["active_deck"], 1)
        self.assertEqual(
            parsed("不存在", current_deck=1)["active_deck"], 1)
    def test_mobile_mirror(self):
        script = """
const m = require("./mobile/app.js");
const decks = [
  {id:"deck-1",name:"食物",cards:[{q:"apple",a:"蘋果",
    tags:["Food"],hint:"h"}]},
  {id:"deck-2",name:"動物",cards:[{q:"cat",a:"貓"}]}];
const parse = (active, extra={}) => m.parseBackup({
  kind:"cardmark-backup", backup_version:1, decks,
  active_deck:active, ...extra});
for (const active of ["動物","deck-2",{name:"動物"},
                      {id:"deck-2"}," 動物 "]) {
  if (parse(active).active_deck !== 1)
    throw new Error("active " + JSON.stringify(active));
}
if (parse("不存在").active_deck !== 0) throw new Error("junk");
if (parse("動物",{current_deck:0}).active_deck !== 1)
  throw new Error("twin name");
if (parse("不存在",{current_deck:1}).active_deck !== 1)
  throw new Error("twin junk");
const merged = m.mergeBackupData({stats:{},daily:{}},
  {decks, active_deck:"動物"}, "overwrite");
if (merged.active_deck !== 1) throw new Error("direct");
// Stray-space twin is the same deck, skipped not renamed.
const plan = m.planBackupDeckMerge(["食物"],
  [{id:"x",name:"食物",cards:[{q:"apple ",a:" 蘋果",
    tags:["food"],hint:"h "}]}], [decks[0]]);
if (plan.decks.length || plan.renamed.length ||
    plan.skipped.length !== 1)
  throw new Error("plan " + JSON.stringify(plan));
// Text bests restore as numbers.
const bests = m.parseBackup({kind:"cardmark-backup",
  backup_version:1, stats:{}, daily:{}, decks:[],
  settings:{sprint_best:"12", blocks_best:"３０",
            match_best_6:"45.5"}}).settings;
if (bests.sprint_best !== 12 || bests.blocks_best !== 30)
  throw new Error("bests " + JSON.stringify(bests));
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
