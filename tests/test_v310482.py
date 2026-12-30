"""v3.10.482: multiple choice re-checked, look-alike
options never share a question.

A composed café and the same word with a decomposed
accent normalised differently ("café" vs "cafe" — the
combining mark was stripped as punctuation), so both
could appear as options: two right answers that look
identical.  Full-width Ｐａｒｉｓ sat next to Paris, and
a card whose question only differed that way could
distract for its twin.  Mixed numbers keyed wrong too:
"1 1/2" lost its space and counted as 11/2, and
"½" / "1½" / "1⁄2" keyed as nothing next to "1/2".
Desktop wrong-answer feedback cut a long correct answer
at 60 characters with no sign it was cut.
"""
import json
import pathlib
import random
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def options_for(question, answer, pool):
    card = f.Card(question, answer)
    cards = [card] + [f.Card(q, a) for q, a in pool]
    built = f.make_multiple_choice(card, cards,
                                   rng=random.Random(1))
    return built["options"] if built else None


class V310482Choice(unittest.TestCase):
    def test_look_alike_options_never_both_offered(self):
        opts = options_for("drink", "café",
                           [("a", "cafe\u0301"), ("b", "tea"),
                            ("c", "milk")])
        self.assertEqual(sorted(opts), ["café", "milk", "tea"])
        opts = options_for("capital", "Paris",
                           [("a", "Ｐａｒｉｓ"), ("b", "London"),
                            ("c", "Berlin")])
        self.assertEqual(sorted(opts),
                         ["Berlin", "London", "Paris"])
        # Invisible joiner inside the word, same option.
        opts = options_for("capital", "Paris",
                           [("a", "Par​is"), ("b", "London"),
                            ("c", "Berlin")])
        self.assertNotIn("Par​is", opts)

    def test_real_spelling_still_distinguishes(self):
        # café is not cafe: the accent is the lesson, so
        # the unaccented spelling stays a usable distractor.
        opts = options_for("drink", "café",
                           [("a", "cafe"), ("b", "tea"),
                            ("c", "milk")])
        self.assertIn("cafe", opts)
        self.assertNotEqual(f.normalize_answer("café"),
                            f.normalize_answer("cafe"))
        self.assertEqual(f.normalize_answer("café"),
                         f.normalize_answer("cafe\u0301"))
        self.assertEqual(f.normalize_answer("Ｐａｒｉｓ"),
                         f.normalize_answer("Paris"))
        self.assertEqual(f.normalize_answer("−5"),
                         f.normalize_answer("-5"))

    def test_same_prompt_look_alike_cannot_distract(self):
        # The twin question (decomposed accent) has its own
        # answer, which is also correct for this prompt.
        opts = options_for("café?", "yes",
                           [("cafe\u0301?", "no"), ("b?", "maybe"),
                            ("c?", "never")])
        self.assertEqual(sorted(opts),
                         ["maybe", "never", "yes"])

    def test_mixed_and_vulgar_fractions_key_as_value(self):
        self.assertEqual(f.mc_equiv_key("1 1/2"),
                         f.mc_equiv_key("3/2"))
        self.assertNotEqual(f.mc_equiv_key("1 1/2"),
                            f.mc_equiv_key("11/2"))
        for spelling in ("½", "1⁄2", "0.5", "2/4"):
            self.assertEqual(f.mc_equiv_key(spelling),
                             f.mc_equiv_key("1/2"), spelling)
        self.assertEqual(f.mc_equiv_key("1½"),
                         f.mc_equiv_key("3/2"))
        self.assertEqual(f.mc_equiv_key("-1 1/2"),
                         f.mc_equiv_key("-3/2"))
        self.assertEqual(f.mc_equiv_key("−5"),
                         f.mc_equiv_key("-5"))
        # Percent keeps its own lane.
        self.assertNotEqual(f.mc_equiv_key("½%"),
                            f.mc_equiv_key("1/2"))
        opts = options_for("how much", "1 1/2",
                           [("a", "3/2"), ("b", "11/2"),
                            ("c", "2")])
        self.assertNotIn("3/2", opts)
        self.assertIn("11/2", opts)

    def test_desktop_feedback_cut_shows_ellipsis(self):
        app = read("flashdrill_app.py")
        self.assertEqual(app.count('shown = shown[:59] + "…"'),
                         2)
        self.assertNotIn('["correct"][:60]', app)
        self.assertNotIn('["correct_answer"][:60]', app)

    def test_mobile_mirror(self):
        code = (
            "const m = require(%s);"
            "const card = {q: 'drink', a: 'café'};"
            "const pool = [card, {q: 'a', a: 'cafe\\u0301'},"
            "  {q: 'b', a: 'tea'}, {q: 'c', a: 'milk'}];"
            "const built = m.makeMultipleChoice(card, pool,"
            "  () => 0.5);"
            "console.log(JSON.stringify(["
            "  m.normalizeChoice('café'),"
            "  m.normalizeChoice('cafe\\u0301'),"
            "  m.normalizeChoice('Ｐａｒｉｓ'),"
            "  m.normalizeChoice('cafe'),"
            "  m.mcEquivKey('1 1/2'), m.mcEquivKey('3/2'),"
            "  m.mcEquivKey('11/2'), m.mcEquivKey('½'),"
            "  m.mcEquivKey('1½'), m.mcEquivKey('1⁄2'),"
            "  built.options.slice().sort()]));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertEqual(got[0], got[1])
        self.assertEqual(got[2], "paris")
        self.assertNotEqual(got[0], got[3])
        self.assertEqual(got[4], got[5])
        self.assertNotEqual(got[4], got[6])
        self.assertEqual(got[7], got[9])
        self.assertEqual(got[8], got[5])
        self.assertEqual(got[10], ["café", "milk", "tea"])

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
