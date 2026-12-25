"""Headless tests for the GUI controller, app state and path logic.

No window is ever opened: SessionController/AppState are toolkit-free,
and the tkinter import itself is allowed to be missing.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import flashdrill
import flashdrill_app as app

DECK = """# Demo

Q: What does HTTP 404 mean? #web
A: Resource not found.

Q: Capital of France is {{Paris}}. #geo

Q: Multi-line answer?
A: First line.
Second line.

```python
print("hi")
```

Q: Missing answer card
"""


def make_cards():
    cards, issues = flashdrill.parse_text(DECK, "demo.md")
    assert len(cards) == 3, cards
    return cards, issues


class PathLogicTests(unittest.TestCase):
    def test_resource_path_dev_mode(self):
        path = app.resource_path("sample_deck.md")
        self.assertEqual(path.name, "sample_deck.md")
        self.assertTrue(path.exists())

    def test_builtin_decks_found(self):
        paths = app.builtin_deck_paths()
        names = [p.name for p in paths]
        self.assertIn("sample_deck.md", names)
        self.assertTrue(any(p.parent.name == "examples" for p in paths))

    def test_windows_appdata_path(self):
        env = {"APPDATA": r"C:\Users\me\AppData\Roaming"}
        result = app.app_data_dir(env=env, platform="win32",
                                  home=Path("/home/me"))
        self.assertEqual(
            result, Path(r"C:\Users\me\AppData\Roaming") / "md-flashdrill")
        stats = app.default_stats_path(env=env, platform="win32",
                                       home=Path("/home/me"))
        self.assertEqual(stats.name, "stats.json")
        self.assertEqual(stats.parent.name, "md-flashdrill")

    def test_linux_xdg_and_fallback(self):
        xdg = app.app_data_dir(env={"XDG_DATA_HOME": "/data"},
                               platform="linux", home=Path("/home/me"))
        self.assertEqual(xdg, Path("/data/md-flashdrill"))
        fallback = app.app_data_dir(env={}, platform="linux",
                                    home=Path("/home/me"))
        self.assertEqual(fallback, Path("/home/me/.local/share/md-flashdrill"))

    def test_macos_path(self):
        result = app.app_data_dir(env={}, platform="darwin",
                                  home=Path("/Users/me"))
        self.assertEqual(
            result,
            Path("/Users/me/Library/Application Support/md-flashdrill"))

    def test_env_overrides(self):
        env = {"FLASHDRILL_HOME": "/tmp/fd-home",
               "FLASHDRILL_STATS_FILE": "/tmp/custom-stats.json"}
        self.assertEqual(app.app_data_dir(env=env), Path("/tmp/fd-home"))
        self.assertEqual(app.default_stats_path(env=env),
                         Path("/tmp/custom-stats.json"))

    def test_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "settings.json"
            app.save_settings({"language": "en",
                               "recent_decks": ["/a.md"]}, path)
            loaded = app.load_settings(path)
            self.assertEqual(loaded["language"], "en")
            self.assertEqual(loaded["recent_decks"], ["/a.md"])
            self.assertEqual(app.load_settings(Path(tmp) / "nope.json"), {})


class SessionControllerTests(unittest.TestCase):
    def setUp(self):
        self.cards, _ = make_cards()
        self.stats = {}

    def test_grade_requires_reveal(self):
        session = app.SessionController(self.cards, self.stats)
        self.assertIsNone(session.grade(3))
        self.assertEqual(session.reviewed, 0)
        self.assertTrue(session.reveal())
        record = session.grade(3)
        self.assertIsNotNone(record)
        self.assertEqual(session.reviewed, 1)
        self.assertEqual(session.correct, 1)
        self.assertEqual(session.index, 1)
        self.assertFalse(session.revealed)

    def test_full_session_summary_and_streaks(self):
        ticks = iter([0.0, 65.0])
        session = app.SessionController(
            self.cards, self.stats, clock=lambda: next(ticks))
        for grade in (3, 4, 1):
            session.reveal()
            session.grade(grade)
        self.assertTrue(session.finished)
        summary = session.summary()
        self.assertEqual(summary["reviewed"], 3)
        self.assertEqual(summary["correct"], 2)
        self.assertEqual(summary["missed"], 1)
        self.assertEqual(summary["best_streak"], 2)
        self.assertEqual(summary["elapsed_text"], "1m 05s")
        self.assertAlmostEqual(summary["accuracy"], 2 / 3)
        # SM-2 records were written for every card.
        self.assertEqual(len(self.stats), 3)
        for record in self.stats.values():
            self.assertIsNotNone(record["due"])

    def test_reverse_prompt_and_expected(self):
        session = app.SessionController(self.cards, self.stats, reverse=True)
        self.assertEqual(session.prompt, self.cards[0].answer)
        self.assertEqual(session.expected, self.cards[0].question)

    def test_typed_answer_checking(self):
        session = app.SessionController(self.cards, self.stats,
                                        type_mode=True)
        self.assertTrue(session.check_typed("resource NOT found"))
        self.assertTrue(session.revealed)
        session.grade(3)
        self.assertFalse(session.check_typed("London"))
        self.assertFalse(session.last_typed_correct)

    def test_on_grade_callback_and_progress(self):
        seen = []
        session = app.SessionController(
            self.cards, self.stats,
            on_grade=lambda card, grade, rec: seen.append((card.id, grade)))
        session.reveal()
        session.grade(2)
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][1], 2)
        self.assertAlmostEqual(session.progress, 1 / 3)

    def test_empty_session(self):
        session = app.SessionController([], {})
        self.assertTrue(session.finished)
        self.assertEqual(session.prompt, "")
        self.assertFalse(session.reveal())
        self.assertIsNone(session.grade(3))
        self.assertEqual(session.summary()["reviewed"], 0)


class AppStateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.deck = Path(self.tmp.name) / "demo.md"
        self.deck.write_text(DECK, encoding="utf-8")
        self.stats_file = Path(self.tmp.name) / "data" / "stats.json"
        self.state = app.AppState(stats_file=self.stats_file)

    def test_load_select_and_tags(self):
        count, missing = self.state.load_paths([self.deck])
        self.assertEqual(count, 3)
        self.assertEqual(missing, [])
        self.assertEqual(self.state.all_tags(), {"geo": 1, "web": 1})
        self.assertEqual(len(self.state.select("all")), 3)
        self.assertEqual(len(self.state.select("all", tag="web")), 1)
        self.assertEqual(len(self.state.select("due")), 3)  # all new
        self.assertEqual(len(self.state.select("missed")), 0)

    def test_missing_path_reported(self):
        _, missing = self.state.load_paths([Path(self.tmp.name) / "no.md"])
        self.assertEqual(len(missing), 1)

    def test_session_persists_stats_to_disk(self):
        self.state.load_paths([self.deck])
        session = self.state.start_session()
        session.reveal()
        session.grade(1)  # Again -> becomes a missed card
        self.assertTrue(self.stats_file.exists())
        payload = json.loads(self.stats_file.read_text(encoding="utf-8"))
        self.assertEqual(payload["version"], 3)
        self.assertEqual(len(payload["cards"]), 1)
        # A fresh AppState sees the missed card.
        reloaded = app.AppState(stats_file=self.stats_file)
        reloaded.load_paths([self.deck])
        self.assertEqual(len(reloaded.select("missed")), 1)
        stats = reloaded.statistics()
        self.assertEqual(stats["total"], 3)
        self.assertEqual(stats["reviewed"], 1)
        self.assertEqual(stats["missed"], 1)
        self.assertEqual(stats["accuracy"], 0.0)

    def test_check_and_export(self):
        self.state.load_paths([self.deck])
        problems = self.state.check()
        self.assertTrue(any("missing answer" in str(p) for p in problems))
        csv_text = self.state.export("csv")
        self.assertIn("question,answer,tags,source", csv_text)
        self.assertIn("HTTP 404", csv_text)
        anki_text = self.state.export("anki", tag="geo")
        self.assertIn("Paris", anki_text)
        self.assertNotIn("HTTP 404", anki_text)

    def test_builtin_examples_load(self):
        count = self.state.load_builtin_examples()
        self.assertGreater(count, 3)


class I18nTests(unittest.TestCase):
    def test_both_languages_have_same_keys(self):
        self.assertEqual(set(app.STRINGS["zh"]), set(app.STRINGS["en"]))

    def test_translate_formatting_and_fallback(self):
        self.assertIn("3", app.translate("zh", "loaded", cards=3, files=1))
        self.assertIn("3", app.translate("en", "loaded", cards=3, files=1))
        self.assertEqual(app.translate("xx", "stats"),
                         app.STRINGS["zh"]["stats"])


@unittest.skipIf(app.tk is None, "tkinter not available")
class GuiModuleTests(unittest.TestCase):
    def test_gui_class_exists_without_opening_window(self):
        self.assertTrue(hasattr(app, "FlashdrillApp"))
        self.assertTrue(callable(app.main))

    def test_version_matches_core(self):
        self.assertEqual(app.__version__, flashdrill.__version__)


if __name__ == "__main__":
    unittest.main()
