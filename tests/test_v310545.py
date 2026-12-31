"""v3.10.545 cross-tab / external sync re-checked.

Desktop external merge merges counts by delta like the
phone (v3.10.495); the phone keeps one card per question
when both tabs edit/add it, adopts a clear instead of
resurrecting stale data, and quarantines damaged synced
writes instead of silently overwriting them.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopDeltaMerge(unittest.TestCase):
    def test_both_graded_same_card_counts_add_up(self):
        base = {"a": {"right": 1, "wrong": 1, "reps": 2,
                      "recent_results": [1, 0]}}
        local = {"a": {"right": 2, "wrong": 1, "reps": 3,
                       "recent_results": [1, 0, 1]}}
        file_ = {"a": {"right": 1, "wrong": 2, "reps": 0,
                       "recent_results": [1, 0, 0]}}
        stats, daily = f.merge_stats_external(
            local, {"2026-12-31": {"reviewed": 6,
                                   "correct": 5}},
            file_, {"2026-12-31": {"reviewed": 7,
                                   "correct": 4}},
            base, {"2026-12-31": {"reviewed": 5,
                                  "correct": 4}})
        self.assertEqual(stats["a"]["right"], 2)
        self.assertEqual(stats["a"]["wrong"], 2)
        self.assertEqual(stats["a"]["recent_results"],
                         [1, 0, 0, 1])
        self.assertEqual(daily["2026-12-31"],
                         {"reviewed": 8, "correct": 5})

    def test_independent_creation_sums_and_undo_subtracts(self):
        # Same card first graded on both sides: counts sum.
        stats, daily = f.merge_stats_external(
            {"a": {"right": 1, "wrong": 0}},
            {"2026-12-31": {"reviewed": 1, "correct": 1}},
            {"a": {"right": 0, "wrong": 1}},
            {"2026-12-31": {"reviewed": 1, "correct": 0}},
            {}, {})
        self.assertEqual(
            (stats["a"]["right"], stats["a"]["wrong"]), (1, 1))
        self.assertEqual(daily["2026-12-31"]["reviewed"], 2)
        # Local undo removed the day; file graded it: only
        # the base part is subtracted, file grades survive.
        stats, daily = f.merge_stats_external(
            {}, {},
            {"a": {"right": 3, "wrong": 0}},
            {"2026-12-31": {"reviewed": 7, "correct": 6}},
            {"a": {"right": 1, "wrong": 0}},
            {"2026-12-31": {"reviewed": 5, "correct": 4}})
        self.assertEqual(daily["2026-12-31"],
                         {"reviewed": 2, "correct": 2})

    def test_untouched_side_still_wins_whole(self):
        base = {"a": {"right": 1, "wrong": 0}}
        # Local untouched, file reset: reset stands.
        stats, _ = f.merge_stats_external(
            dict(base), {}, {}, {}, base, {})
        self.assertEqual(stats, {})
        # File untouched, local graded: local stands.
        stats, _ = f.merge_stats_external(
            {"a": {"right": 4, "wrong": 0}}, {},
            dict(base), {}, base, {})
        self.assertEqual(stats["a"]["right"], 4)
        # Star on the file side survives a local grade.
        stats, _ = f.merge_stats_external(
            {"a": {"right": 2, "wrong": 0}}, {},
            {"a": {"right": 1, "wrong": 0,
                   "favorite": True}}, {}, base, {})
        self.assertEqual(stats["a"]["right"], 2)
        self.assertTrue(stats["a"]["favorite"])


class MobileSyncMirror(unittest.TestCase):
    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const assert = require("node:assert");
const clone = (o) => JSON.parse(JSON.stringify(o));
const base = { decks: [{ id: "d1", name: "A",
    cards: [{ q: "q1", a: "a1" }] }],
  stats: {}, daily: {}, folders: [], deckCovers: {},
  activeDeck: 0 };
// Both tabs rewrite the answer: one card, local answer,
// remote hint fills the gap.
let local = clone(base), healed = clone(base);
local.decks[0].cards[0].a = "local";
healed.decks[0].cards[0].a = "remote";
healed.decks[0].cards[0].hint = "hh";
let merged = m.mergePendingProgress(local, healed, base);
assert.equal(merged.decks[0].cards.length, 1);
assert.equal(merged.decks[0].cards[0].a, "local");
assert.equal(merged.decks[0].cards[0].hint, "hh");
// Both tabs add the same question: still one card.
local = clone(base); healed = clone(base);
local.decks[0].cards.push({ q: "new", a: "local" });
healed.decks[0].cards.push(
  { q: "new", a: "remote", tags: ["t"] });
merged = m.mergePendingProgress(local, healed, base);
assert.equal(merged.decks[0].cards.length, 2);
assert.equal(merged.decks[0].cards[1].a, "local");
assert.deepEqual(merged.decks[0].cards[1].tags, ["t"]);
// Storage event plan: clear/removal is adopted, side
// keys sync, junk keys are ignored.
const keys = { state: "K", assessment: "A",
  geminiKey: "G", firstRun: "F",
  lastSavedJson: "{\\"x\\":1}" };
assert.equal(m.storageSyncPlan({ key: null }, keys),
             "cleared");
assert.equal(m.storageSyncPlan(
  { key: "K", newValue: null }, keys), "cleared");
assert.equal(m.storageSyncPlan(
  { key: "K", newValue: "{\\"x\\":1}" }, keys), "same");
assert.equal(m.storageSyncPlan(
  { key: "K", newValue: "{}" }, keys), "adopt");
assert.equal(m.storageSyncPlan({ key: "A.tab1" }, keys),
             "lock");
assert.equal(m.storageSyncPlan(
  { key: "G", newValue: "k" }, keys), "gemini-key");
assert.equal(m.storageSyncPlan(
  { key: "F", newValue: "done" }, keys), "first-run");
assert.equal(m.storageSyncPlan({ key: "other" }, keys),
             "ignore");
console.log("ok");
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_handler_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("storageSyncPlan(e, {", js)
        self.assertIn('plan === "cleared"', js)
        self.assertIn('toast(t("storageCleared"))', js)
        self.assertIn('toast(t("storageDamaged"))', js)
        self.assertIn("attemptQuarantine(\n        localStorage, KEY, e.newValue)", js)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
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


if __name__ == "__main__":
    unittest.main()
