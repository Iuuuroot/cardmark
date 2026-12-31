"""v3.10.581: search re-checked, math symbols read as
the keys typed for them and a long query still answers
(plain words).

A card written 3×4 / 12÷3 / a≤b / √9 / π could not be
found from a plain keyboard (3x4, 3*4, 12/3, a<=b,
sqrt9, pi all found nothing), and the typed spelling
did not find the symbol card either.  A pasted query of
thousands of matching words also blew the desktop
recursion limit and crashed the search instead of
answering it; repeated words count once on the phone
now, like desktop.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


CARDS = [
    f.Card("3×4=12 12÷3=4 a≤b √9 π ∞", "math",
           tags=["Math 101", "food"]),
    f.Card("3*4", "typed"),
    f.Card("約翰·史密斯", "name"),
]


def found(query):
    return [c.question
            for c in f.search_cards(CARDS, query)]


class MathSymbolSearchTest(unittest.TestCase):
    def test_symbol_as_typed(self):
        for query in ("3x4", "3*4", "3×4", "3·4"):
            self.assertEqual(
                found(query),
                [CARDS[0].question, "3*4"], query)
        for query in ("12/3", "12÷3", "a<=b", "a≤b",
                      "sqrt9", "sqrt 9", "√9", "pi", "π",
                      "infinity", "∞"):
            self.assertEqual(
                found(query), [CARDS[0].question], query)
        # A middle dot between CJK names is not a
        # multiplication sign.
        self.assertEqual(
            f._search_fold("約翰·史密斯"), "約翰·史密斯")
        self.assertEqual(found("約翰·史密斯"),
                         ["約翰·史密斯"])
        # Tag rules unchanged.
        self.assertEqual(found("#math 101"),
                         [CARDS[0].question])
        self.assertEqual(found("#math"), [])

    def test_long_query_answers(self):
        words = [f"w{i}" for i in range(3000)]
        cards = [f.Card(" ".join(words), "y",
                        tags=["Math 101"])]
        self.assertEqual(
            len(f.search_cards(cards, " ".join(words))), 1)
        self.assertEqual(
            len(f.search_cards(
                cards, "#math 101 " + " ".join(words))), 1)
        self.assertEqual(
            f.search_cards(cards, " ".join(words) + " zzz"),
            [])

    def test_mobile_mirror(self):
        self.assertIn("mobile v3.10.581 search tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const cards = [
  {q: "3×4=12 12÷3=4 a≤b √9 π ∞", a: "math",
   tags: ["Math 101", "food"]},
  {q: "3*4", a: "typed", tags: []},
  {q: "約翰·史密斯", a: "name", tags: []},
];
const n = (q) => m.searchCards(cards, q).length;
const words = Array.from({length: 3000},
  (_, i) => "w" + i);
const big = [{q: words.join(" "), a: "y",
              tags: ["Math 101"]}];
console.log(JSON.stringify({
  x: n("3x4"), star: n("3*4"), symbol: n("3×4"),
  divide: n("12/3"), le: n("a<=b"), sqrt: n("sqrt9"),
  pi: n("pi"), infinity: n("infinity"),
  name: n("約翰·史密斯"), tag: n("#math 101"),
  alone: n("#math"),
  long: m.searchCards(big, words.join(" ")).length,
  longTag: m.searchCards(
    big, "#math 101 " + words.join(" ")).length,
  repeated: m.searchCards(cards, "math math math")
    .length,
}));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "x": 2, "star": 2, "symbol": 2, "divide": 1,
            "le": 1, "sqrt": 1, "pi": 1, "infinity": 1,
            "name": 1, "tag": 1, "alone": 0, "long": 1,
            "longTag": 1, "repeated": 1,
        })

    def test_version_consistent(self):
        self.assertIn(f'__version__ = "{f.__version__}"',
                      read("flashdrill.py"))
        self.assertIn(f'"version": "{f.__version__}"',
                      read("package.json"))
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
