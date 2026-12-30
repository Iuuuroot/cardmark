"""v3.10.448: empty states name the real cause.

Today's picks on an empty deck read as a rest day, and
folder practice always said "no decks" even when member
decks existed but held no cards.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()
CORE = (ROOT / "flashdrill.py").read_text()


class EmptyStates(unittest.TestCase):
    def test_today_empty_deck_not_rest(self):
        self.assertIn("function todayEmptyKind(", JS)
        self.assertIn('"todayNoCards"', JS)
        self.assertIn("這個牌組還沒有卡", JS)
        self.assertIn("This deck has no cards yet", JS)
        self.assertIn('"today_no_cards"', APP)
        self.assertIn("today_empty\" if self.state.cards",
                      APP)
        self.assertIn("today_none\" if self.state.cards",
                      APP)
        # A real rest day offers the next step too.
        self.assertIn("換「全部」學新卡", JS)
        self.assertIn("換「全部」學新卡", APP)

    def test_folder_empty_names_cause(self):
        self.assertIn("function folderEmptyKind(", JS)
        self.assertIn('"folderNoCards"', JS)
        self.assertIn("牌組還沒有卡", JS)
        self.assertIn('"folder_no_cards"', APP)
        # Desktop splits no-paths from paths-but-no-cards.
        self.assertIn("if not paths:", APP)
        self.assertIn('self._t("folder_no_cards")', APP)

    def test_cli_today_empty(self):
        self.assertIn("This deck has no cards yet", CORE)
        self.assertIn("No cards match the current filter",
                      CORE)
        self.assertIn("rest day", CORE)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(f"v{flashdrill.__version__}", top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
