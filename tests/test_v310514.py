"""v3.10.514: multiple choice re-checked, options that
look the same are the same option.

A letter that looks exactly like a Latin one — Cyrillic
а in Pаris, Greek ο in Tοkyo — sat next to its twin as
two options that look identical and are both right.
Superscript and subscript digits did the same (x² next
to x2, H₂O next to H2O), and a digit written in another
script (٢ for 2) was a different option on the phone
while the desktop keyed it as the same number.  The
same value written another way also shared a question:
1e3 next to 1000, 50 percent next to 50%, 1'000 next
to 1000, 2026/12/31 next to 2026-12-31, and a
full-width percent sign broke the mixed-fraction key
("1 1/2％" keyed as 11/2).  Genuinely different letters
and spellings still distinguish.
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


class V310514Choice(unittest.TestCase):
    def test_look_alike_letters_never_both_offered(self):
        # Cyrillic а (U+0430) inside an otherwise Latin word.
        opts = options_for("capital", "Paris",
                           [("a", "P\u0430ris"),
                            ("b", "London"), ("c", "Berlin")])
        self.assertEqual(sorted(opts),
                         ["Berlin", "London", "Paris"])
        # Greek omicron (U+03BF).
        opts = options_for("city", "Tokyo",
                           [("a", "T\u03bfkyo"),
                            ("b", "Osaka"), ("c", "Kyoto")])
        self.assertEqual(sorted(opts),
                         ["Kyoto", "Osaka", "Tokyo"])
        self.assertEqual(f.normalize_answer("P\u0430ris"),
                         f.normalize_answer("Paris"))
        self.assertEqual(f.normalize_answer("\u0420aris"),
                         f.normalize_answer("Paris"))

    def test_super_subscript_and_other_script_digits(self):
        opts = options_for("power", "x2",
                           [("a", "x\u00b2"), ("b", "x3"),
                            ("c", "x4")])
        self.assertEqual(sorted(opts), ["x2", "x3", "x4"])
        opts = options_for("water", "H2O",
                           [("a", "H\u2082O"), ("b", "CO2"),
                            ("c", "O2")])
        self.assertEqual(sorted(opts),
                         ["CO2", "H2O", "O2"])
        # Arabic-Indic two is two, on both sides now.
        opts = options_for("how many", "2",
                           [("a", "\u0662"), ("b", "3"),
                            ("c", "4")])
        self.assertEqual(sorted(opts), ["2", "3", "4"])
        self.assertEqual(f.normalize_answer("\u0662"),
                         f.normalize_answer("2"))
        self.assertEqual(f.mc_equiv_key("\u0662"),
                         f.mc_equiv_key("2"))

    def test_same_value_other_spelling(self):
        for spelling, plain in (
                ("1e3", "1000"), ("1.5e-3", "0.0015"),
                ("50 percent", "50%"),
                ("50 per cent", "50%"),
                ("1'000", "1000"),
                ("1\u2019000", "1000"),
                ("2026/12/31", "2026-12-31"),
                ("2026.12.31", "2026-12-31"),
                ("1 1/2\uff05", "3/2%")):
            self.assertEqual(f.mc_equiv_key(spelling),
                             f.mc_equiv_key(plain), spelling)
        opts = options_for("how much", "1000",
                           [("a", "1e3"), ("b", "2000"),
                            ("c", "3000")])
        self.assertNotIn("1e3", opts)
        opts = options_for("when", "2026-12-31",
                           [("a", "2026/12/31"),
                            ("b", "2026-12-30"),
                            ("c", "2027-01-01")])
        self.assertNotIn("2026/12/31", opts)
        # Not a real day, not a date key; a huge exponent
        # is not keyed either (no giant fraction).
        self.assertIsNone(f.mc_equiv_key("2026-13-01"))
        self.assertIsNone(f.mc_equiv_key("2026-02-30"))
        self.assertIsNone(f.mc_equiv_key("1e401"))
        # Percent still keeps its own lane.
        self.assertNotEqual(f.mc_equiv_key("50 percent"),
                            f.mc_equiv_key("0.5"))

    def test_real_differences_still_distinguish(self):
        self.assertNotEqual(f.normalize_answer("café"),
                            f.normalize_answer("cafe"))
        self.assertNotEqual(f.normalize_answer("\u0434"),
                            f.normalize_answer("d"))
        self.assertNotEqual(f.normalize_answer("\u03bb"),
                            f.normalize_answer("l"))
        opts = options_for("drink", "café",
                           [("a", "cafe"), ("b", "tea"),
                            ("c", "milk")])
        self.assertIn("cafe", opts)

    def test_mobile_mirror(self):
        code = (
            "const m = require(__APP__);"
            "const card = {q: 'capital', a: 'Paris'};"
            "const pool = [card, {q: 'a', a: 'P\\u0430ris'},"
            "  {q: 'b', a: 'London'}, {q: 'c', a: 'Berlin'}];"
            "const built = m.makeMultipleChoice(card, pool,"
            "  () => 0.5);"
            "console.log(JSON.stringify(["
            "  m.normalizeChoice('P\\u0430ris'),"
            "  m.normalizeChoice('Paris'),"
            "  m.normalizeChoice('x\\u00b2'),"
            "  m.normalizeChoice('H\\u2082O'),"
            "  m.normalizeChoice('\\u0662'),"
            "  m.mcEquivKey('\\u0662'), m.mcEquivKey('2'),"
            "  m.mcEquivKey('1e3'), m.mcEquivKey('1000'),"
            "  m.mcEquivKey('50 percent'),"
            "  m.mcEquivKey('50%'),"
            "  m.mcEquivKey(\"1'000\"),"
            "  m.mcEquivKey('2026/12/31'),"
            "  m.mcEquivKey('2026-12-31'),"
            "  m.mcEquivKey('2026-13-01'),"
            "  m.mcEquivKey('1 1/2\\uff05'),"
            "  m.mcEquivKey('3/2%'),"
            "  built.options.slice().sort()]));"
        ).replace("__APP__",
                      json.dumps(str(ROOT / "mobile" / "app.js")))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertEqual(got[0], got[1])
        self.assertEqual(got[2], "x2")
        self.assertEqual(got[3], "h2o")
        self.assertEqual(got[4], "2")
        self.assertEqual(got[5], got[6])
        self.assertEqual(got[7], got[8])
        self.assertEqual(got[9], got[10])
        self.assertEqual(got[11], got[8])
        self.assertEqual(got[12], got[13])
        self.assertIsNone(got[14])
        self.assertEqual(got[15], got[16])
        self.assertEqual(got[17],
                         ["Berlin", "London", "Paris"])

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
