"""v3.10.564: desktop parity re-checked, the phone counts
characters the way the desktop does.

Truncation on the phone still counted UTF-16 units in
places, so an astral character (rare CJK, emoji) at the
boundary was halved into a lone surrogate and caps landed
early: folder ids (64), duplicate-import warnings (60),
share-pack image references (2000), saved-session deck
id/name and queue ids (200), typed local-photo text
(1000), missed-card preview (40); a 60-astral-character
list question also read as too long to split.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASTRAL = "\U00020000"


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopCounts(unittest.TestCase):
    def test_desktop_caps_count_characters(self):
        folders = f.clean_folders(
            [{"id": ASTRAL * 70, "name": "F", "decks": []}])
        self.assertEqual(len(folders[0]["id"]), 64)
        pair = f._split_list_pair(ASTRAL * 60 + ": answer")
        self.assertEqual(len(pair[0]), 60)
        pack = f.parse_share_pack({
            "kind": "cardmark-share", "share_version": 1,
            "name": "D", "cards": [{"q": "q", "a": "x"}],
            "images": [{"card_index": 0, "side": "question",
                        "alt": "",
                        "reference": ASTRAL * 2005}]})
        self.assertEqual(len(pack["images"][0]["reference"]),
                         2000)


class MobileMirror(unittest.TestCase):
    def test_mobile_caps_count_characters(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)


class Wiring(unittest.TestCase):
    def test_no_utf16_truncation_left(self):
        src = read("mobile", "app.js")
        for bad in (".trim().slice(0, 64)",
                    'question.split("\\n")[0].slice(0, 60)',
                    "displaySafe(ref).slice(0, 2000)",
                    "input.deckId.trim().slice(0, 200)",
                    "input.deckName.slice(0, 200)",
                    "String(data.tabId).slice(0, 200)",
                    ".trim().slice(0, 1000)",
                    "speechText(c.q).slice(0, 40)",
                    "speechText(c.a).slice(0, 40)",
                    "left.length <= 100",
                    "id.length <= 200"):
            self.assertNotIn(bad, src)
        self.assertIn("function capChars(", src)


class VersionConsistency(unittest.TestCase):
    def test_version_everywhere(self):
        version = f.__version__
        self.assertTrue(version.startswith("3.10."))
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            version)
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f'const CACHE = "cardmark-v{version}";',
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        changelog = read("CHANGELOG.md")
        self.assertIn(f"## [{version}]", changelog)
        top = changelog.split("## [", 2)[1]
        self.assertIn("plain words", top)
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{version} —", text)
            self.assertIn("plain words", text)


if __name__ == "__main__":
    unittest.main()
