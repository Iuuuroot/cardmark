"""v3.10.465: deck management re-checked — look-alike
names are the same name.

Manual rename already refused a name differing only by
case, but imports and backup merge compared exact strings,
so ENGLISH beside English (or a name carrying invisible
zero-width characters, or café with a combining accent)
made a second, indistinguishable deck, and a same-named
folder in a backup split into two instead of merging.
One identity key now, phone and desktop; a deck name over
80 characters is refused in plain words instead of being
silently cut.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()
INDEX = (ROOT / "mobile/index.html").read_text()


class NameKey(unittest.TestCase):
    def test_look_alikes_fold(self):
        key = flashdrill.deck_name_key
        self.assertEqual(key("ENGLISH"), key("English"))
        self.assertEqual(key("café"), key("café"))
        self.assertEqual(key("英​文"), key("英文"))
        self.assertEqual(key("  English   101 "), key("english 101"))
        self.assertEqual(key("STRASSE"), key("straße"))

    def test_real_punctuation_distinguishes(self):
        key = flashdrill.deck_name_key
        self.assertNotEqual(key("英文!"), key("英文"))
        self.assertNotEqual(key("English (2)"), key("English"))


class FolderProblem(unittest.TestCase):
    def test_look_alike_folder_is_duplicate(self):
        folders = [{"id": "f1", "name": "School", "decks": []}]
        self.assertEqual(
            flashdrill.folder_name_problem(folders, "SCHOOL"),
            "duplicate")
        self.assertEqual(
            flashdrill.folder_name_problem(
                folders, "Scho​ol"), "duplicate")
        self.assertIsNone(
            flashdrill.folder_name_problem(folders, "School!"))
        self.assertIsNone(
            flashdrill.folder_name_problem(
                folders, "SCHOOL", exclude_id="f1"))


class Wiring(unittest.TestCase):
    def test_desktop_backup_folder_merge_by_key(self):
        self.assertIn("flashdrill.deck_name_key(f[\"name\"])", APP)
        self.assertNotIn('by_name.get(folder["name"])', APP)

    def test_mobile_mirror_and_too_long(self):
        self.assertIn("function deckNameKey(name)", JS)
        self.assertIn("deckNameKey(f.name) === deckNameKey(next)",
                      JS)
        self.assertIn("tooLong: true", JS)
        self.assertIn("deckNameTooLong", JS)
        self.assertIn("最多 80 個字", JS)
        self.assertIn("80 characters at most", JS)
        # paste is no longer silently cut by the field cap
        self.assertNotIn('deck-rename-input" type="text" '
                         'autocomplete="off" maxlength', INDEX)

    def test_version_consistent(self):
        self.assertRegex(flashdrill.__version__,
                         r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text()
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{flashdrill.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
