"""v3.10.602: restore re-checked, progress naming its
card q/a re-keys onto that card and a day's counts
read as written (plain words).
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class RestoreFaceDailyRecentTest(unittest.TestCase):
    def test_qa_progress_rekeys_onto_card(self):
        card = f.Card("apple", "蘋果")
        for rec in (
                {"q": "apple", "a": "蘋果", "right": 2},
                {"front": "apple", "back": "蘋果", "right": 2},
                {"題目": ["apple"],
                 "答案": {"text": "蘋果"}, "right": 2},
                {"question": "", "題目": "apple",
                 "answer": "蘋果", "right": 2}):
            stats, _daily, _settings = f.merge_backup(
                {}, {}, {"stats": {"old-key": rec}})
            self.assertIn(card.id, stats, rec)
            self.assertEqual(stats[card.id]["right"], 2)
            self.assertEqual(
                stats[card.id]["question"], "apple")
            self.assertNotIn("q", stats[card.id])
            self.assertNotIn("題目", stats[card.id])

    def test_canonical_face_wins_over_alias(self):
        rec = f._clean_record({
            "question": "apple", "q": "banana",
            "answer": "蘋果", "a": "香蕉", "right": 1})
        self.assertEqual(rec["question"], "apple")
        self.assertEqual(rec["answer"], "蘋果")

    def test_daily_counts_read_as_written(self):
        self.assertEqual(f._clean_daily({
            "2026-12-31": {"複習": 5, "答對": 4},
            "2026-12-30": {"total": 3, "right": 2},
            "2026-12-29": {"reviewed": 1, "複習": 7,
                           "correct": 1, "答對": 6},
        }), {
            "2026-12-31": {"reviewed": 5, "correct": 4},
            "2026-12-30": {"reviewed": 3, "correct": 2},
            "2026-12-29": {"reviewed": 7, "correct": 6},
        })

    def test_recent_history_shapes_heal(self):
        self.assertEqual(f.canonical_settings(
            {"最近使用": ["食物"]})["recent_decks"], ["食物"])
        self.assertEqual(f.canonical_settings(
            {"最近牌組": {"動物": True, "x": False}}
        )["recent_decks"], ["動物"])
        self.assertEqual(f.canonical_settings(
            {"deck_history": {"動物": True}}
        )["deck_history"], ["動物"])
        # Ordinary list unchanged.
        self.assertEqual(f.canonical_settings(
            {"recent_decks": ["食物", "動物"]}
        )["recent_decks"], ["食物", "動物"])

    def test_parse_backup_restores_all_three(self):
        parsed = f.parse_backup({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": {"x": {"q": "apple", "a": "蘋果",
                            "right": 2}},
            "daily": {"2026-12-31": {"複習": 5, "答對": 4}},
            "decks": [],
            "settings": {"最近使用": ["食物"]}})
        self.assertEqual(
            parsed["settings"]["recent_decks"], ["食物"])
        stats, daily, _settings = f.merge_backup(
            {}, {}, parsed)
        self.assertIn(f.Card("apple", "蘋果").id, stats)
        self.assertEqual(daily["2026-12-31"],
                         {"reviewed": 5, "correct": 4})

    def test_mobile_mirror(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("mobile v3.10.602 restore tests OK",
                      out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md",
                    ".github/workflows/build-apk.yml",
                    ".github/workflows/build-exe.yml"):
            self.assertIn(version, read(rel), rel)
        self.assertIn(f'app_version: "{version}"',
                      read("mobile", "app.js"))
        self.assertIn("plain words", read("CHANGELOG.md"))
        self.assertIn("Gemini photo cards",
                      read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
