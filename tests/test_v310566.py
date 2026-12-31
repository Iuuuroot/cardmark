"""v3.10.566: search re-checked, the tag as shown and
the fraction as typed find the card (plain words).

A multi-word tag ("Math 101", shown as #MATH 101) could
not be searched by its tag at all: "#math 101" as shown,
"#math101" and "#math-101" all found nothing, although
plain "math 101" matched.  A vulgar fraction (½) was not
the fraction typed (1/2), a spaced slash (1 / 2) was not
1/2, and a dot between letters kept node.js / U.S.A.
apart from nodejs / usa, unlike the hyphen that already
joined.  #math alone still is not the Math 101 tag, and
a decimal point stays literal (3.14 is not 314).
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
    f.Card("Math", "algebra",
           tags=["Math 101", "food", "node.js"]),
    f.Card("node.js U.S.A.", "½ cup, 1 / 2 tsp, ⅜"),
    f.Card("3.14", "pi"),
]


def found(query):
    return [c.question
            for c in f.search_cards(CARDS, query)]


class SearchShownTagTest(unittest.TestCase):
    def test_multiword_tag_as_shown(self):
        for query in ("#math 101", "#math101", "#math-101",
                      "#math_101", "math 101"):
            self.assertEqual(found(query), ["Math"], query)
        # Exact-tag rule kept: #math alone is another tag.
        self.assertEqual(found("#math"), [])
        # Tag + keyword still reads that way when no
        # multi-word tag joins them.
        self.assertEqual(found("#food algebra"), ["Math"])
        self.assertEqual(found("#node.js"), ["Math"])
        self.assertEqual(found("#nodejs"), ["Math"])

    def test_fraction_and_letter_dot(self):
        for query in ("1/2", "½", "1 / 2", "3/8", "⅜",
                      "nodejs", "node.js", "usa", "u.s.a."):
            self.assertIn(CARDS[1].question, found(query),
                          query)
        # A decimal point stays literal.
        self.assertEqual(found("314"), [])
        self.assertEqual(found("3.14"), ["3.14"])

    def test_mobile_mirror(self):
        self.assertIn("mobile v3.10.566 search tests OK",
                      read("tests", "test_mobile.mjs"))
        script = """
const m = require("./mobile/app.js");
const cards = [
  {q: "Math", a: "algebra",
   tags: ["Math 101", "food", "node.js"]},
  {q: "node.js U.S.A.", a: "½ cup, 1 / 2 tsp", tags: []},
  {q: "3.14", a: "pi", tags: []},
];
const n = (q) => m.searchCards(cards, q).length;
console.log(JSON.stringify({
  shown: n("#math 101"), joined: n("#math101"),
  hyphen: n("#math-101"), alone: n("#math"),
  tagKeyword: n("#food algebra"), nodeTag: n("#nodejs"),
  fraction: n("1/2"), vulgar: n("½"), spaced: n("1 / 2"),
  nodejs: n("nodejs"), usa: n("usa"), decimal: n("314"),
  pi: n("3.14"),
}));
"""
        result = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "shown": 1, "joined": 1, "hyphen": 1,
            "alone": 0, "tagKeyword": 1, "nodeTag": 1,
            "fraction": 1, "vulgar": 1, "spaced": 1,
            "nodejs": 2, "usa": 1, "decimal": 0, "pi": 1,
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
