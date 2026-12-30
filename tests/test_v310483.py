"""v3.10.483: Learn re-checked, photo cards can learn.

Learn is flip + self-grade, yet eligibility only counted
words: a photo question with its meaning written (or a
word question with a photo answer) sat out entirely, and
an all-photo deck was told to add the meaning it already
had.  A side with words or a photo learns now; a blank
side or a cover with no photo under it still sits out.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


PHOTO_Q = f.Card("![cat](assets/cat.jpg)", "貓")
PHOTO_A = f.Card("dog", "![dog](assets/dog.jpg)")
PHOTO_BOTH = f.Card("![a](assets/a.jpg)", "![b](assets/b.jpg)")
OCC_PHOTO = f.Card(
    "![cat](assets/cat.jpg) {{occ:10,10,20,20:貓}}", "貓")


class V310483LearnPhoto(unittest.TestCase):
    def test_photo_sides_learn(self):
        queue = f.learn_queue(
            [PHOTO_Q, PHOTO_A, PHOTO_BOTH, OCC_PHOTO], {})
        self.assertEqual(len(queue), 4)

    def test_blank_and_cover_only_sides_sit_out(self):
        cards = [f.Card("{{occ:10,10,20,20:貓}}", "貓"),
                 f.Card("", "貓"),
                 f.Card("cat", ""),
                 f.Card("***", "貓"),
                 f.Card("cat", "***")]
        self.assertEqual(f.learn_queue(cards, {}), [])

    def test_photo_round_asks_both_ways_and_labels(self):
        session = f.LearnSession([PHOTO_Q])
        first = session.question()
        self.assertFalse(first["reverse"])
        self.assertEqual(first["prompt"], PHOTO_Q.question)
        self.assertEqual(first["correct"], "貓")
        session.answer(True)
        second = session.question()
        self.assertTrue(second["reverse"])
        self.assertEqual(second["prompt"], "貓")
        # The photo side labels as a photo, never raw markup
        # or an empty option.
        self.assertEqual(second["correct"], "（照片 / photo）")
        event = session.answer(True)
        self.assertTrue(event["mastered_now"])
        self.assertEqual(event["expected"], "（照片 / photo）")
        self.assertNotIn("![", event["expected"])

    def test_typed_still_needs_words(self):
        # Widening the shared ranking must not let photo
        # sides into Write/Spell, and must not starve the
        # round when photo cards rank weakest first.
        text = f.Card("cat", "貓")
        queue = f.typed_queue([PHOTO_Q, PHOTO_A, text], {})
        self.assertEqual([c.question for c in queue], ["cat"])

    def test_empty_note_says_words_or_photo(self):
        app = read("flashdrill_app.py")
        self.assertIn("題目和答案都要有文字或照片", app)
        self.assertIn("need words or a photo", app)
        js = read("mobile", "app.js")
        self.assertIn("題目和答案都要有文字或照片", js)
        self.assertIn("need words or a photo", js)

    def test_mobile_mirror(self):
        code = (
            "const m = require(%s);"
            "const cards = ["
            "  {q: '![cat](assets/cat.jpg)', a: '貓', tags: []},"
            "  {q: 'dog', a: '![dog](assets/dog.jpg)', tags: []},"
            "  {q: '{{occ:10,10,20,20:貓}}', a: '貓', tags: []},"
            "  {q: '', a: '貓', tags: []}];"
            "const s = m.createLearnSession([cards[0]], cards);"
            "const q1 = s.question(); s.answer(true);"
            "const q2 = s.question(); const ev = s.answer(true);"
            "console.log(JSON.stringify(["
            "  m.learnQueue(cards, {}).length,"
            "  q1.reverse, q1.correct, q2.reverse, q2.prompt,"
            "  q2.correct, ev.expected,"
            "  m.typedQueue(cards, {}, 'write').length]));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(
            json.loads(out.stdout),
            [2, False, "貓", True, "貓",
             "（照片 / photo）", "（照片 / photo）", 0])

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
