"""v3.10.574: cross-tab sync re-checked.

Bests merged by max/min against the other tab's copy, so
a reset/restored-away best resurrected on any unrelated
save from the other tab; a cover or study plan made in
both tabs kept one side whole; a pending unknown extra
setting reverted; a pending reorder of decks/cards/
folders lost its order.  Desktop cover/plan mirror.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopCoverPlanBothCreated(unittest.TestCase):
    def test_cover_halves_from_both_instances_stay(self):
        # d1's derived default is mint/globe: local chose
        # the colour, the file chose the icon.
        merged = f.merge_settings_external(
            {"deck_covers": {
                "d1": {"color": "sky", "icon": "globe"}}},
            {"deck_covers": {
                "d1": {"color": "mint", "icon": "star"}}},
            {"deck_covers": {}})
        self.assertEqual(merged["deck_covers"]["d1"],
                         {"color": "sky", "icon": "star"})

    def test_plan_fields_from_both_instances_stay(self):
        merged = f.merge_settings_external(
            {"study_plan": {"target_date": "",
                            "daily_new": 15,
                            "daily_review": 50,
                            "reminder": True}},
            {"study_plan": {"target_date": "2027-01-01",
                            "daily_new": 10,
                            "daily_review": 30,
                            "reminder": False}},
            {"study_plan": None})
        self.assertEqual(merged["study_plan"], {
            "target_date": "2027-01-01", "daily_new": 15,
            "daily_review": 30, "reminder": False})


class MobileMerge(unittest.TestCase):
    def test_cross_tab_merge(self):
        out = subprocess.run(
            ["node", "-e", """
const assert = require("node:assert");
const m = require("./mobile/app.js");
const deck = (id, name, cards = []) =>
  ({ id, name, favorite: false, cards });
const card = (q, a) =>
  ({ q, a, hint: "", tags: [], cloze: false });
const state = (decks, active, extra = {}) => ({
  decks, activeDeck: active,
  cards: decks[active] ? decks[active].cards : [],
  stats: {}, daily: {}, folders: [], deckCovers: {},
  ...extra });
const one = [deck("deck-1", "A", [card("q", "a")])];
// A reset best stays reset when the other tab only
// changed the theme; a deleted match best stays gone.
let base = state(one, 0, { sprintBest: 100,
  blocksBest: 50, matchBest6: 30, theme: "light" });
let local = state(one, 0, { sprintBest: 0,
  theme: "light" });
let healed = state(one, 0, { sprintBest: 100,
  blocksBest: 50, matchBest6: 30, theme: "night" });
let mg = m.mergePendingProgress(local, healed, base);
assert.equal(mg.sprintBest, 0);
assert.equal(mg.blocksBest, 0);
assert.equal("matchBest6" in mg, false);
// Both tabs changed a best: the better one wins.
// Only the other tab changed it: theirs lands.
local = state(one, 0, { sprintBest: 120, matchBest6: 25 });
healed = state(one, 0, { sprintBest: 150, matchBest6: 20 });
mg = m.mergePendingProgress(local, healed, base);
assert.equal(mg.sprintBest, 150);
assert.equal(mg.matchBest6, 20);
local = state(one, 0, { sprintBest: 100, matchBest6: 30 });
mg = m.mergePendingProgress(local, healed, base);
assert.equal(mg.sprintBest, 150);
assert.equal(mg.matchBest6, 20);
// Cover made in both tabs: deck-1's derived default is
// amber/target, so sky here + star there both stay.
base = state(one, 0);
local = state(one, 0, { deckCovers: {
  "deck-1": { color: "sky", icon: "target" } } });
healed = state(one, 0, { deckCovers: {
  "deck-1": { color: "amber", icon: "star" } } });
mg = m.mergePendingProgress(local, healed, base);
assert.deepEqual(mg.deckCovers["deck-1"],
                 { color: "sky", icon: "star" });
// Plan made in both tabs keeps both choices.
base = state(one, 0, { studyPlan: null });
local = state(one, 0, { studyPlan: { target_date: "",
  daily_new: 15, daily_review: 50, reminder: true } });
healed = state(one, 0, { studyPlan: {
  target_date: "2027-01-01", daily_new: 10,
  daily_review: 30, reminder: false } });
mg = m.mergePendingProgress(local, healed, base);
assert.deepEqual(mg.studyPlan, {
  target_date: "2027-01-01", daily_new: 15,
  daily_review: 30, reminder: false });
// Unknown extra settings merge three-way: a pending
// change lands, a pending delete of an untouched extra
// stands, the other tab's changed extra stays.
base = state(one, 0, { customThing: 1, other: 1 });
local = state(one, 0, { customThing: 2 });
healed = state(one, 0, { customThing: 1, other: 9,
                         theme: "night" });
mg = m.mergePendingProgress(local, healed, base);
assert.equal(mg.customThing, 2);
assert.equal(mg.other, 9);
// A reorder only this tab made keeps its order for
// decks, cards and folders.
base = state([deck("deck-1", "A", [card("q1", "a1")]),
              deck("deck-2", "B", [card("q2", "a2")])], 0);
local = state([deck("deck-2", "B", [card("q2", "a2")]),
               deck("deck-1", "A", [card("q1", "a1")])], 0);
healed = state([deck("deck-1", "A", [card("q1", "a1x")]),
                deck("deck-2", "B", [card("q2", "a2")])], 0);
mg = m.mergePendingProgress(local, healed, base);
assert.deepEqual(mg.decks.map((d) => d.name), ["B", "A"]);
assert.equal(mg.decks[mg.activeDeck].name, "B");
base = state([deck("deck-1", "A", [card("q1", "a1"),
  card("q2", "a2"), card("q3", "a3")])], 0);
local = state([deck("deck-1", "A", [card("q3", "a3"),
  card("q1", "a1"), card("q2", "a2")])], 0);
healed = state([deck("deck-1", "A", [card("q1", "a1"),
  card("q2", "a2x"), card("q3", "a3")])], 0);
mg = m.mergePendingProgress(local, healed, base);
assert.deepEqual(
  mg.decks[0].cards.map((c) => c.q + ":" + c.a),
  ["q3:a3", "q1:a1", "q2:a2x"]);
// Both tabs reordered differently: healed order stays.
healed = state([deck("deck-1", "A", [card("q2", "a2"),
  card("q3", "a3"), card("q1", "a1")])], 0);
mg = m.mergePendingProgress(local, healed, base);
assert.deepEqual(mg.decks[0].cards.map((c) => c.q),
                 ["q2", "q3", "q1"]);
base = state(one, 0, { folders: [
  { id: "folder-1", name: "F", decks: [] },
  { id: "folder-2", name: "G", decks: [] }] });
local = state(one, 0, { folders: [
  { id: "folder-2", name: "G", decks: [] },
  { id: "folder-1", name: "F", decks: [] }] });
healed = state(one, 0, { folders: [
  { id: "folder-1", name: "F2", decks: [] },
  { id: "folder-2", name: "G", decks: [] }] });
mg = m.mergePendingProgress(local, healed, base);
assert.deepEqual(mg.folders.map((x) => x.name),
                 ["G", "F2"]);
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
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
            self.assertNotIn("v3.10.569 —", notes)


if __name__ == "__main__":
    unittest.main()
