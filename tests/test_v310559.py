"""v3.10.559: cross-tab sync re-checked.

A new deck/folder takes the next free deck-N / folder-N
id, so two tabs creating one mint the same id for two
different decks/folders and the pending one vanished;
same-named creations lost one side's cards/members;
both tabs editing different fields of one card kept
only the remote copy; identical-card copies were keyed
instead of counted; desktop structured settings both
instances changed landed whole from one side; a clear()
left the cleared Gemini key showing and the first-run
guide dismissed.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def node(script):
    result = subprocess.run(
        ["node", "-e", script], cwd=ROOT,
        capture_output=True, text=True, timeout=60)
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return json.loads(result.stdout.strip().splitlines()[-1])


BASE_SETTINGS = {
    "folders": [{"id": "folder-1", "name": "A", "decks": []}],
    "deck_covers": {"d1": {"color": "ink", "icon": "book"}},
    "study_plan": {"target_date": "2027-01-01",
                   "daily_new": 10, "daily_review": 20,
                   "reminder": True},
    "sprint_best": 100, "match_best_6": 30,
    "favorite_decks": ["a", "b"], "recent_decks": ["a"],
}


class DesktopSettingsMerge(unittest.TestCase):
    def test_both_changed_structured_keys_merge(self):
        local = {**BASE_SETTINGS,
                 "folders": BASE_SETTINGS["folders"] + [
                     {"id": "folder-2", "name": "Local",
                      "decks": []}],
                 "deck_covers": {
                     **BASE_SETTINGS["deck_covers"],
                     "d2": {"color": "sky", "icon": "star"}},
                 "study_plan": {
                     **BASE_SETTINGS["study_plan"],
                     "daily_new": 15},
                 "sprint_best": 120, "match_best_6": 25,
                 "favorite_decks": ["a", "c"],
                 "recent_decks": ["c", "a"]}
        existing = {**BASE_SETTINGS,
                    "folders": BASE_SETTINGS["folders"] + [
                        {"id": "folder-2", "name": "Remote",
                         "decks": []}],
                    "deck_covers": {
                        **BASE_SETTINGS["deck_covers"],
                        "d3": {"color": "mint",
                               "icon": "flame"}},
                    "study_plan": {
                        **BASE_SETTINGS["study_plan"],
                        "daily_review": 30},
                    "sprint_best": 150, "match_best_6": 20,
                    "favorite_decks": ["a", "b", "d"],
                    "recent_decks": ["d", "a"]}
        merged = f.merge_settings_external(
            local, existing, BASE_SETTINGS)
        # Same minted folder id, different names: both stay.
        self.assertEqual(
            [x["name"] for x in merged["folders"]],
            ["A", "Remote", "Local"])
        self.assertEqual(
            len({x["id"] for x in merged["folders"]}), 3)
        self.assertEqual(set(merged["deck_covers"]),
                         {"d1", "d2", "d3"})
        self.assertEqual(merged["study_plan"]["daily_new"], 15)
        self.assertEqual(
            merged["study_plan"]["daily_review"], 30)
        # The better best wins, not the local one.
        self.assertEqual(merged["sprint_best"], 150)
        self.assertEqual(merged["match_best_6"], 20)
        # Local removed b, remote added d: both land.
        self.assertEqual(merged["favorite_decks"],
                         ["a", "c", "d"])
        self.assertEqual(merged["recent_decks"],
                         ["c", "a", "d"])

    def test_same_named_folder_unions_and_delete_stands(self):
        local = {**BASE_SETTINGS, "folders": [
            {"id": "folder-1", "name": "A", "decks": ["x"]}]}
        existing = {**BASE_SETTINGS, "folders": [
            {"id": "folder-1", "name": "A", "decks": ["y"]}]}
        merged = f.merge_settings_external(
            local, existing, BASE_SETTINGS)
        self.assertEqual(merged["folders"][0]["decks"],
                         ["y", "x"])
        # Local deleted the folder, file only changed theme:
        # the deletion stands.
        merged = f.merge_settings_external(
            {**BASE_SETTINGS, "folders": []},
            {**BASE_SETTINGS, "theme": "night"},
            BASE_SETTINGS)
        self.assertEqual(merged["folders"], [])
        # Untouched local adopts the file whole.
        merged = f.merge_settings_external(
            dict(BASE_SETTINGS), existing, BASE_SETTINGS)
        self.assertEqual(merged["folders"],
                         existing["folders"])


class MobileMirror(unittest.TestCase):
    def test_merge_pending_progress(self):
        out = node("""
const m = require("./mobile/app.js");
const clone = (o) => JSON.parse(JSON.stringify(o));
const st = (decks, extra = {}) => ({ decks, stats: {},
  daily: {}, folders: [], deckCovers: {}, activeDeck: 0,
  ...extra });
const baseDeck = { id: "deck-1", name: "Base",
  favorite: false, cards: [{ q: "q1", a: "a1" }] };
const base = st([clone(baseDeck)]);
const local = st([clone(baseDeck),
  { id: "deck-2", name: "LocalNew", favorite: false,
    cards: [{ q: "lq", a: "la" }] }],
  { activeDeck: 1,
    folders: [{ id: "folder-1", name: "LF",
                decks: ["deck-2"] }],
    deckCovers: { "deck-2": { color: "sky",
                              icon: "star" } } });
const healed = st([clone(baseDeck),
  { id: "deck-2", name: "RemoteNew", favorite: false,
    cards: [{ q: "rq", a: "ra" }] }],
  { folders: [{ id: "folder-1", name: "RF",
                decks: ["deck-2"] }],
    deckCovers: { "deck-2": { color: "ink",
                              icon: "book" } } });
const merged = m.mergePendingProgress(local, healed, base);
// Same-named deck created twice merges as one.
const local2 = st([clone(baseDeck),
  { id: "deck-2", name: "Same", favorite: true,
    cards: [{ q: "lq", a: "la" }] }]);
const healed2 = st([clone(baseDeck),
  { id: "deck-2", name: "Same", favorite: false,
    cards: [{ q: "rq", a: "ra" }] }]);
const merged2 = m.mergePendingProgress(
  local2, healed2, base);
// Per-field card edit.
const card = { q: "q", a: "a", hint: "h0",
               tags: ["t0"], cloze: false };
const base3 = st([{ id: "deck-1", name: "D",
  favorite: false, cards: [clone(card)] }]);
const merged3 = m.mergePendingProgress(
  st([{ id: "deck-1", name: "D", favorite: false,
        cards: [{ ...card, hint: "hLocal" }] }]),
  st([{ id: "deck-1", name: "D", favorite: false,
        cards: [{ ...card, tags: ["tRemote"] }] }]),
  base3);
// Identical copies count by delta.
const dup = { q: "dq", a: "da", hint: "", tags: [] };
const other = { q: "oq", a: "oa", hint: "", tags: [] };
const deckOf = (cards) => st([{ id: "deck-1", name: "D",
  favorite: false, cards }]);
const merged4 = m.mergePendingProgress(
  deckOf([clone(dup), clone(other)]),
  deckOf([clone(dup), clone(dup),
          { ...other, hint: "rh" }]),
  deckOf([clone(dup), clone(dup), clone(other)]));
const merged5 = m.mergePendingProgress(
  deckOf([clone(dup), clone(dup), clone(other)]),
  deckOf([clone(dup), clone(dup),
          { ...other, hint: "rh" }]),
  deckOf([clone(dup), clone(other)]));
console.log(JSON.stringify({
  decks: merged.decks.map((d) => [d.id, d.name]),
  active: merged.decks[merged.activeDeck].name,
  folders: merged.folders,
  covers: merged.deckCovers,
  same: merged2.decks.map(
    (d) => [d.name, d.favorite,
            d.cards.map((c) => c.q)]),
  field: merged3.decks[0].cards[0],
  dupDelete: merged4.decks[0].cards.map((c) => c.q),
  dupAdd: merged5.decks[0].cards.map((c) => c.q),
}));
""")
        self.assertEqual(
            out["decks"],
            [["deck-1", "Base"], ["deck-2", "RemoteNew"],
             ["deck-3", "LocalNew"]])
        self.assertEqual(out["active"], "LocalNew")
        self.assertEqual(
            [(x["name"], x["decks"]) for x in out["folders"]],
            [("RF", ["deck-2"]), ("LF", ["deck-3"])])
        self.assertEqual(out["covers"]["deck-2"]["color"],
                         "ink")
        self.assertEqual(out["covers"]["deck-3"]["color"],
                         "sky")
        self.assertEqual(
            out["same"][1], ["Same", True, ["rq", "lq"]])
        self.assertEqual(out["field"]["hint"], "hLocal")
        self.assertEqual(out["field"]["tags"], ["tRemote"])
        self.assertEqual(out["dupDelete"], ["dq", "oq"])
        self.assertEqual(out["dupAdd"].count("dq"), 3)

    def test_clear_side_keys_wired(self):
        app = read("mobile", "app.js")
        self.assertIn("firstRunDismissed = false;", app)
        self.assertIn('keyInput.value = "";', app)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertEqual(
            json.loads(read("package.json"))["version"], v)
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"- **v{v} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)
            self.assertNotIn("v3.10.554 —", notes)


if __name__ == "__main__":
    unittest.main()
