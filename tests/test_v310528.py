"""v3.10.528: achievement badges re-checked.

Progress under a look-alike card id ranked as mastered in
Learn (v3.10.513) yet counted zero answers / zero mastered
in the badge and dashboard sweeps; on the phone Right/Wrong
fields unlocked mastered while answers read zero.  A match
best written match_best_6 / matchBest06 or as text missed
the badge collector, 60.04s displayed as "60" beside the
locked one-minute badge, and the summary counted unlocked
written "false" / 未解鎖 as unlocked.
"""
import pathlib
import unittest
from datetime import date

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 31)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def badges(cards, stats, best=None):
    return {b["id"]: b for b in f.achievement_badges(
        cards, stats, {}, best, TODAY)}


class V310528Badges(unittest.TestCase):
    def test_lookalike_id_and_fields_count(self):
        cards = [f.Card(f"q{i}", f"a{i}") for i in range(10)]
        for key in (lambda c: c.id.upper(),
                    lambda c: "".join(
                        chr(ord(ch) + 0xFEE0) for ch in c.id),
                    lambda c: " " + c.id + " "):
            stats = {key(c): {"Right": 5, "Wrong": 0,
                              "Reps": 5} for c in cards}
            got = badges(cards, stats)
            self.assertEqual(got["first_steps"]["current"], 50)
            self.assertTrue(got["mastered_10"]["unlocked"])
            dash = f.dashboard_stats(cards, stats, {}, TODAY)
            self.assertEqual(dash["right"], 50)
        # Exact spelling still wins over the alias twin.
        stats = {cards[0].id: {"right": 1, "wrong": 0,
                               "reps": 1},
                 cards[0].id.upper(): {"right": 99, "wrong": 0,
                                       "reps": 9}}
        self.assertEqual(
            badges(cards[:1], stats)["first_steps"]["current"],
            1)

    def test_match_best_hundredths_not_whole_seconds(self):
        got = badges([], {}, 60.04)
        self.assertEqual(got["match_60"]["current"], 60.04)
        self.assertFalse(got["match_60"]["unlocked"])
        got = badges([], {}, 59.99)
        self.assertEqual(got["match_60"]["current"], 59.99)
        self.assertTrue(got["match_60"]["unlocked"])
        self.assertFalse(badges([], {}, "junk")
                         ["match_60"]["unlocked"])

    def test_summary_reads_unlocked_the_way_it_reads(self):
        summary = f.achievement_summary([
            {"unlocked": "false"}, {"unlocked": "未解鎖"},
            {"unlocked": "已解鎖"}, {"unlocked": "✓"},
            {"unlocked": True}, {"unlocked": False}, None])
        self.assertEqual(summary["total"], 6)
        self.assertEqual(summary["unlocked"], 3)

    def test_mobile_and_desktop_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("function aliasStatsIndex(stats)", js)
        self.assertIn('recordCount(rec, "right")', js)
        self.assertIn("Math.round(best * 100) / 100", js)
        self.assertIn("/^matchbest\\d+$/", js)
        self.assertIn('"已解鎖", "✓", "✔"', js)
        app = read("flashdrill_app.py")
        self.assertIn('folded.startswith("matchbest")', app)
        self.assertIn('seconds=f"{badge[\'current\']:.2f}"',
                      app)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"', read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}", read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            first = [line for line in notes.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{v}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
