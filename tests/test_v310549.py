"""v3.10.549: copy re-checked, the words say what the app
actually does (plain words).

English count copy said "1 cards / 1 decks / 1 days" beside
the one card/deck/day it meant; a deck-less backup was
called a desktop backup that restored progress only,
although settings restore too and any backup can carry no
decks; the share message sent people to a Share pack ->
Import path that is not the buttons on screen (More ->
Share pack -> Import pack file / Import from code); and
the HTML defaults plus README still described local photo
cards as cover/draw/crop-it-yourself with the meaning
optional, although they are made automatically with the
question and answer prefilled.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopCopyTest(unittest.TestCase):
    def test_english_counts_singularise(self):
        self.assertEqual(
            app.translate("en", "scope_count", count=1),
            "1 card")
        self.assertEqual(
            app.translate("en", "scope_count", count=2),
            "2 cards")
        self.assertEqual(
            app.translate("en", "dashboard_days", days=1),
            "1 day")
        self.assertIn(
            "1 deck, 1 card, 1 progress record, "
            "1 daily entry",
            app.translate(
                "en", "backup_choose_mode", when="today",
                decks=1, cards=1, stats=1, daily=1))
        self.assertIn(
            "1 question",
            app.translate("en", "exam_available", count=1))
        self.assertNotIn(
            "1-1 questions",
            app.translate("en", "exam_available", count=1))
        # A deck named like the old bug keeps its own name:
        # only the template is singularised.
        self.assertEqual(
            app.translate(
                "en", "share_current", name="1 cards",
                count=1, images=1),
            "Current deck: 1 cards · 1 card · "
            "1 image reference")

    def test_backup_no_decks_copy_is_true(self):
        zh = app.STRINGS["zh"]["backup_no_decks"]
        en = app.STRINGS["en"]["backup_no_decks"]
        self.assertIn("設定", zh)
        self.assertIn("settings", en)
        self.assertNotIn("只還原進度", zh)
        self.assertNotIn("only progress", en)
        mobile = read("mobile", "app.js")
        self.assertIn("資料夾與封面都保留", mobile)
        self.assertIn("folders and covers stay either way",
                      mobile)
        self.assertNotIn("desktop backup): overwrite",
                         mobile)
        self.assertNotIn("桌面版備份", mobile)

    def test_share_text_names_the_real_buttons(self):
        pack = {"name": "1 cards",
                "cards": [{"question": "q", "answer": "a"}],
                "images": [{"reference": "x.png"}],
                "truncated": True, "truncated_cards": 1}
        en = f.share_text(pack, "en-US", include_code=False)
        self.assertIn("1 cards (1 card)", en)
        self.assertIn("tap More", en)
        self.assertIn("Import pack file", en)
        self.assertIn("1 image reference is listed", en)
        self.assertIn("1 long card shortened", en)
        zh = f.share_text(pack, "zh", include_code=True)
        self.assertIn("點「更多」", zh)
        self.assertIn("「匯入分享包檔案」", zh)
        self.assertIn("「用分享碼匯入」", zh)


class PhoneMirrorTest(unittest.TestCase):
    def test_phone_copy(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require('./mobile/app.js');
const one = m.shareText({name: '1 cards',
  cards: [{question: 'q', answer: 'a'}],
  images: [{reference: 'x.png'}],
  truncated: true, truncated_cards: 1}, 'en-US', false);
const zh = m.shareText({name: 'x',
  cards: [{question: 'q', answer: 'a'}], images: []},
  'zh', true);
console.log(JSON.stringify({
  singular: m.singularizeCountCopy(
    '{n} cards · {d} decks · {y} days',
    {n: 1, d: 1, y: 1}),
  plural: m.singularizeCountCopy(
    '{n} cards · {d} decks', {n: 2, d: 1}),
  range: m.singularizeCountCopy('1-{n} questions', {n: 1}),
  one, zh,
}));
"""],
            cwd=ROOT, capture_output=True, text=True,
            timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertEqual(
            got["singular"], "{n} card · {d} deck · {y} day")
        self.assertEqual(
            got["plural"], "{n} cards · {d} deck")
        self.assertEqual(got["range"], "1 question")
        self.assertIn("1 cards (1 card)", got["one"])
        self.assertIn("tap More", got["one"])
        self.assertIn("Import pack file", got["one"])
        self.assertIn("1 long card shortened", got["one"])
        self.assertIn("點「更多」", got["zh"])
        self.assertIn("「匯入分享包檔案」", got["zh"])
        self.assertIn("「用分享碼匯入」", got["zh"])

    def test_defaults_and_readme_match_the_app(self):
        html = read("mobile", "index.html")
        self.assertIn("成果跟「Gemini 自動做卡」一模一樣", html)
        self.assertNotIn("意思可以自己補，也可以先留空", html)
        self.assertIn("翻卡自己評：不會／有點難／記得／很熟",
                      html)
        readme = read("README.md")
        self.assertIn("ready cards are made on the device",
                      readme)
        self.assertIn("直接在本機做成字卡", readme)
        self.assertIn("More → **More themes**", readme)
        self.assertIn("「更多」→「更多主題」", readme)
        self.assertNotIn("cover, draw, crop and annotate",
                         readme)
        self.assertNotIn("自己遮擋、繪製、裁切、標註。", readme)
        self.assertNotIn("meaning optional", readme)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        version = f.__version__
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            version)
        self.assertIn('version = "%s"' % version,
                      read("pyproject.toml"))
        self.assertIn('cardmark-v%s' % version,
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                'app_version: "%s"' % version), 2)
        self.assertIn("## [%s]" % version,
                      read("CHANGELOG.md"))
        # v3.10.554: release notes keep only the latest
        # five; this version's entry lives in CHANGELOG.
        self.assertIn("v3.10.549 — Copy re-checked",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
