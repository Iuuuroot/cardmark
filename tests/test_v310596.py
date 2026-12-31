"""v3.10.596: search re-checked, a Greek letter reads
as the name typed for it and plus-minus and degrees
read as typed.

pi already read as pi, but alpha / theta / omega found
nothing on their cards, +-5 nothing on a plus-minus
card (the typed hyphen joined away), and 25 deg C
nothing on a 25-degree card.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def card(q, a="x", tags=None):
    return f.Card(question=q, answer=a, tags=tags or [])


class GreekNames(unittest.TestCase):
    def test_every_greek_letter_reads_as_its_name(self):
        names = {
            "α": "alpha", "β": "beta", "γ": "gamma",
            "δ": "delta", "ε": "epsilon", "ζ": "zeta",
            "η": "eta", "θ": "theta", "ι": "iota",
            "κ": "kappa", "λ": "lambda", "μ": "mu",
            "ν": "nu", "ξ": "xi", "ο": "omicron",
            "π": "pi", "ρ": "rho", "σ": "sigma",
            "τ": "tau", "υ": "upsilon", "φ": "phi",
            "χ": "chi", "ψ": "psi", "ω": "omega",
        }
        for letter, name in names.items():
            self.assertEqual(f._search_fold(letter), name)
            self.assertEqual(
                f._search_fold(letter.upper()), name)

    def test_typed_name_and_letter_both_find_card(self):
        cards = [card("α decay"), card("θ angle"),
                 card("Ω resistance"), card("apple", "蘋果")]
        for query, want in (
                ("alpha", "α decay"), ("α", "α decay"),
                ("theta", "θ angle"),
                ("omega", "Ω resistance"),
                ("apple", "apple")):
            self.assertEqual(
                [c.question
                 for c in f.search_cards(cards, query)],
                [want], query)

    def test_lookalikes_read_the_same(self):
        # final sigma, micro sign, ohm sign, tonos
        self.assertEqual(f._search_fold("ς"), "sigma")
        self.assertEqual(f._search_fold("µ"), "mu")
        self.assertEqual(f._search_fold("Ω"), "omega")
        self.assertEqual(f._search_fold("ά"), "alpha")

    def test_greek_tag_by_name(self):
        cards = [card("q", tags=["α"])]
        self.assertEqual(
            len(f.search_cards(cards, "#alpha")), 1)
        self.assertEqual(
            len(f.search_cards(cards, "#beta")), 0)


class PlusMinusDegree(unittest.TestCase):
    def test_plus_minus_both_ways(self):
        cards = [card("±5"), card("∓5")]
        self.assertEqual(
            [c.question for c in f.search_cards(cards, "+-5")],
            ["±5"])
        self.assertEqual(
            [c.question for c in f.search_cards(cards, "±5")],
            ["±5"])
        self.assertEqual(
            [c.question for c in f.search_cards(cards, "-+5")],
            ["∓5"])

    def test_joining_hyphen_unchanged(self):
        self.assertEqual(f._search_fold("well-known"),
                         "wellknown")
        self.assertEqual(f._search_fold("don't"), "dont")

    def test_degrees(self):
        cards = [card("25°C"), card("77℉")]
        for query in ("25 deg c", "25degc", "25°C", "25℃"):
            self.assertEqual(
                [c.question
                 for c in f.search_cards(cards, query)],
                ["25°C"], query)
        self.assertEqual(
            [c.question
             for c in f.search_cards(cards, "77 deg f")],
            ["77℉"])


class MobileMirror(unittest.TestCase):
    def test_mobile_search_fold_matches(self):
        script = (
            "const m=require('./mobile/app.js');"
            "const xs=['α','Θ','Ω','ς','µ','±5','+-5',"
            "'-+5','25°C','25℃','well-known'];"
            "console.log(JSON.stringify("
            "xs.map(x=>m.searchFold(x))));")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(
            json.loads(out.stdout),
            ["alpha", "theta", "omega", "sigma", "mu",
             "+-5", "+-5", "-+5", "25degc", "25degc",
             "wellknown"])


class VersionConsistency(unittest.TestCase):
    def test_versions_agree(self):
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            f.__version__)
        self.assertIn(f'version = "{f.__version__}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{f.__version__}",
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(
            js.count(f'app_version: "{f.__version__}"'), 2)
        self.assertIn(f"## [{f.__version__}]",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{f.__version__} —", notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)
            self.assertNotIn("v3.10.591 —", notes)


if __name__ == "__main__":
    unittest.main()
