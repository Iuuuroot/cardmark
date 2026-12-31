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
        script = (
            "const m=require('./mobile/app.js');"
            "const a='\\u{20000}';"
            "const pack=m.parseSharePack({kind:'cardmark-share',"
            "share_version:1,name:'D',cards:[{q:'q',a:'x'}],"
            "images:[{card_index:0,side:'question',alt:'',"
            "reference:a.repeat(2005)}]});"
            "const s=m.makePersistedSession({practiceKind:'normal',"
            "queueIds:[a.repeat(150),'b'],index:0,"
            "deckId:a.repeat(205),deckName:a.repeat(205)},123456);"
            "const photo=m.localPhotoCards('x.png',[],[],"
            "{q:a.repeat(1005),a:a.repeat(1005)});"
            "const dup=m.parseImportText("
            "a.repeat(70)+'\\tans\\n'+a.repeat(70)+'\\tans2','tsv');"
            "const list=m.parseDeck('- '+a.repeat(60)+': answer\\n');"
            "console.log(JSON.stringify(["
            "[...m.capChars(a.repeat(70),64)].length,"
            "[...m.cleanFolders([{id:a.repeat(70),name:'F',"
            "decks:[]}])[0].id].length,"
            "[...pack.images[0].reference].length,"
            "s.queueIds.length,[...s.deckId].length,"
            "[...s.deckName].length,[...photo[0].a].length,"
            "[...dup.warnings[0].split(': ').at(-1)].length,"
            "list.length,[...list[0].q].length,"
            "m.capChars('ab'+a+'cd',3)]))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            64, 64, 2000, 2, 200, 200, 1000, 60, 1, 60,
            "ab" + ASTRAL])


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
        self.assertIn("Gemini photo cards", top)
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{version} —", text)
            self.assertIn("plain words", text)


if __name__ == "__main__":
    unittest.main()
