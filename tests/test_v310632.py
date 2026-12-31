"""v3.10.632: hints/tags must not spell a symbol answer.

Duplicate detection, search, grading, multiple choice and
Match already read !=, pi, inf and -> like the symbols,
but the hint check only compared letters/digits: a symbol
answer folded to nothing, so a hint "It is !=" printed
verbatim before reveal and a #pi tag sat under the pi
card.  Either spelling now stays hidden; pine/info hints
are unchanged.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class HintSymbolLeakTest(unittest.TestCase):
    def test_typed_hint_does_not_print(self):
        for answer, hint in [
                ("≠", "It is !="), ("π", "It is pi"),
                ("∞", "inf"), ("→", "->"), ("√9", "sqrt9"),
                ("≤", "<="), ("a≠b", "a != b"),
                ("≮", "!<")]:
            card = f.Card(question="q", answer=answer,
                          hint=hint)
            self.assertNotEqual(
                f.hint_for(card, "en"), hint, answer)

    def test_symbol_hint_does_not_print(self):
        card = f.Card(question="q", answer="!=", hint="≠")
        self.assertNotEqual(f.hint_for(card, "en"), "≠")

    def test_plain_word_hints_unchanged(self):
        for answer, hint in [("π", "pine tree"),
                             ("∞", "info"),
                             ("Paris", "capital city")]:
            card = f.Card(question="q", answer=answer,
                          hint=hint)
            self.assertEqual(f.hint_for(card, "en"), hint)

    def test_leaking_tag_hidden(self):
        card = f.Card(question="q", answer="π",
                      tags=["pi", "math"])
        hint = f.hint_for(card, "en")
        self.assertNotIn("#pi", hint)
        self.assertIn("#math", hint)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.632 hint symbol tests OK",
            result.stdout)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertRegex(v, r"^3\.10\.\d+$")
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{v} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)
            self.assertNotIn("v3.10.627 —", text)


if __name__ == "__main__":
    unittest.main()
