"""v3.10.485: Folders re-checked, emoji names count
characters and look-alike names are one folder.

The phone counted each emoji in a folder name as two
characters (UTF-16 units): a 40-emoji name — 40
characters, inside the 60 limit desktop allows — was
refused as too long, a stored name was cut to 30 emoji,
and a name ending near the limit could be cut
mid-emoji, leaving a lone surrogate.  The name boxes
also silently cut pasted names at maxlength=60.  A
full-width ＭＡＴＨ folder could sit next to MATH (tags
folded full-width letters since v3.10.472, deck/folder
names did not), and desktop backup merge kept a
colliding incoming folder id (both folder-1).
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310485Folders(unittest.TestCase):
    def test_fullwidth_name_is_the_same_name(self):
        self.assertEqual(f.deck_name_key("ＭＡＴＨ"),
                         f.deck_name_key("MATH"))
        self.assertEqual(
            f.folder_name_problem(
                [{"id": "1", "name": "MATH", "decks": []}],
                "ＭＡＴＨ"),
            "duplicate")
        # Full-width punctuation folds too, but real
        # punctuation still distinguishes.
        self.assertEqual(f.deck_name_key("英文！"),
                         f.deck_name_key("英文!"))
        self.assertNotEqual(f.deck_name_key("英文!"),
                            f.deck_name_key("英文"))

    def test_desktop_emoji_name_within_limit(self):
        name = "\U0001F4DA" * 40
        self.assertIsNone(f.folder_name_problem([], name))
        cleaned = f.clean_folders(
            [{"id": "f1", "name": name, "decks": []}])
        self.assertEqual(cleaned[0]["name"], name)

    def test_merge_collision_gets_own_id(self):
        # The desktop merge path now cleans the merged
        # list; a colliding incoming id is reassigned
        # instead of duplicating folder-1 in settings.
        merged = f.clean_folders([
            {"id": "folder-1", "name": "英文",
             "decks": ["a.md"]},
            {"id": "folder-1", "name": "日文",
             "decks": ["b.md"]}])
        self.assertEqual([x["id"] for x in merged],
                         ["folder-1", "folder-2"])
        app = read("flashdrill_app.py")
        self.assertIn("flashdrill.clean_folders(merged)",
                      app)

    def test_name_boxes_do_not_silently_cut(self):
        html = read("mobile", "index.html")
        self.assertNotIn('id="folder-name" type="text" '
                         'autocomplete="off" maxlength', html)
        self.assertNotIn('id="folder-edit-name" rows="2" '
                         'autocomplete="off" maxlength', html)

    def test_mobile_mirror(self):
        code = (
            "const m = require(%s);"
            "const name = '\\u{1F4DA}'.repeat(40);"
            "const edge = 'a'.repeat(59) + '\\u{1F4DA}\\u{1F4DA}';"
            "const out = ["
            "  m.folderNameProblem([], name),"
            "  [...m.cleanFolders([{id:'f1',name,decks:[]}])"
            "    [0].name].length,"
            "  [...m.createFolder([], name, []).folder.name]"
            "    .length,"
            "  [...m.renameFolder([{id:'f1',name:'x',decks:[]}],"
            "    'f1', name)[0].name].length,"
            "  m.folderNameProblem([], edge),"
            "  m.cleanFolders([{id:'f1',name:edge,decks:[]}])"
            "    [0].name,"
            "  m.folderNameProblem("
            "    [{id:'1',name:'MATH',decks:[]}], 'ＭＡＴＨ'),"
            "  m.deckNameKey('英文！') === m.deckNameKey('英文!'),"
            "  m.deckNameKey('英文!') !== m.deckNameKey('英文')];"
            "console.log(JSON.stringify(out));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(
            json.loads(out.stdout),
            [None, 40, 40, 40, "too_long",
             "a" * 59 + "\U0001F4DA",
             "duplicate", True, True])

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
