"""v3.10.577: performance re-checked, plain words stop
taking the exotic-script detour.

The first search over a big deck folded every card
through every script rule (accents, katakana, Hebrew /
Arabic marks, other-script digits, fractions, dates),
even when the card was plain English and Chinese that
none of those rules can touch: 10,000 cards paid ~290ms
on desktop and ~260ms on the phone before the first
result (local headless).  Plain text now folds by case
alone; anything else takes the full fold, identical
results.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


PLAIN = [
    ("Apple 蘋果", "apple 蘋果"),
    ("#Math 101", "#math 101"),
    ("한국어", "한국어"),
    ("ひらがな", "ひらがな"),
    ("Hello, World!", None),  # comma: full fold path
    ("", ""),
    ("ABC xyz 123", "abc xyz 123"),
]

FULL = [
    ("CAFÉ", "cafe"),
    ("don't", "dont"),
    ("well-known", "wellknown"),
    ("node.js", "nodejs"),
    ("1,000", "1000"),
    ("2026/12/31", "20261231"),
    ("½", "1/2"),
    ("1 / 2", "1/2"),
    ("3.14", "3.14"),
    ("カタカナ", "かたかな"),
    ("ｶﾀｶﾅ", "かたかな"),
    ("ＡＰＰＬＥ", "apple"),
    ("straße", "strasse"),
    ("H₂O", "h2o"),
    ("①", "①"),
    ("under_score", "underscore"),
]


class PlainFastPath(unittest.TestCase):
    def test_plain_folds_by_case(self):
        for raw, want in PLAIN:
            if want is not None:
                self.assertEqual(f._search_fold(raw), want, raw)

    def test_plain_charset_really_plain(self):
        # Every codepoint the fast path admits folds to
        # its casefold under the full rules too.
        sample = "".join(
            chr(cp) for lo, hi in (
                (0x20, 0x27), (0x28, 0x2A), (0x2B, 0x2C),
                (0x30, 0x5F),
                (0x61, 0x7F), (0x3001, 0x3003),
                (0x3041, 0x3097), (0x309D, 0x30A0),
                (0x3400, 0x3500), (0x4E00, 0x4F00),
                (0xAC00, 0xAD00))
            for cp in range(lo, hi))
        self.assertTrue(
            f._SEARCH_FOLD_PLAIN_RE.match(sample))
        self.assertEqual(f._search_fold(sample),
                         sample.casefold())

    def test_exotic_still_full_fold(self):
        for raw, want in FULL:
            self.assertIsNone(
                f._SEARCH_FOLD_PLAIN_RE.match(raw), raw)
            self.assertEqual(f._search_fold(raw), want, raw)

    def test_search_same_answers(self):
        cards = [
            f.Card(question="Apple 蘋果", answer="fruit",
                   tags=["Food"]),
            f.Card(question="café", answer="coffee",
                   tags=["drink"]),
            f.Card(question="well-known", answer="famous"),
        ]
        self.assertEqual(
            [c.question for c in
             f.search_cards(cards, "APPLE")], ["Apple 蘋果"])
        self.assertEqual(
            [c.question for c in
             f.search_cards(cards, "cafe")], ["café"])
        self.assertEqual(
            [c.question for c in
             f.search_cards(cards, "wellknown")],
            ["well-known"])
        self.assertEqual(
            [c.question for c in
             f.search_cards(cards, "#food")], ["Apple 蘋果"])


class MobileMirror(unittest.TestCase):
    def test_mobile_same_answers(self):
        cases = [raw for raw, _ in PLAIN if _ is not None] \
            + [raw for raw, _ in FULL]
        script = (
            "const m=require('./mobile/app.js');"
            f"const cases={json.dumps(cases, ensure_ascii=False)};"
            "console.log(JSON.stringify("
            "cases.map((s)=>m.searchFold(s))))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(
            json.loads(out.stdout),
            [f._search_fold(raw) for raw in cases])

    def test_wiring(self):
        app = read("mobile", "app.js")
        self.assertIn("const SEARCH_FOLD_PLAIN_RE =", app)
        # v3.10.626: the fast path also skips inf /
        # sqrt(9) spellings, so the guard follows the
        # widened condition.
        self.assertIn(
            "if (SEARCH_FOLD_PLAIN_RE.test(raw)\n"
            "      && !/(?<![a-z])inf(?![a-z])/", app)
        core = read("flashdrill.py")
        self.assertIn("_SEARCH_FOLD_PLAIN_RE", core)
        self.assertIn(
            "if _SEARCH_FOLD_PLAIN_RE.match(text) and not (",
            core)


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
            notes = [line for line in
                     read(".github", "workflows", wf)
                     .splitlines()
                     if line.strip().startswith("- **v3.10.")]
            self.assertEqual(len(notes), 5, wf)
            self.assertIn(f"v{version}", notes[0])
            self.assertIn("plain words", notes[0])
            self.assertIn("Gemini photo cards", notes[0])


if __name__ == "__main__":
    unittest.main()
