"""v3.10.491: Hints re-checked, look-alike hint spellings
are the same hint.

A hint spelling the answer full-width (Ｐａｒｉｓ), with a
decomposed accent, or straße as STRASSE printed verbatim
before reveal; a whitespace-only hint printed as a blank
bubble instead of the auto hint; a full-width Ｈｉｎｔ：
marker line fell through as answer text; and the hint
under 提示 / Hint / example / sentence / 例句 or the
full-width key vanished on restore/import while
question/answer already read their long spellings.
"""
import pathlib
import re
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310491Hints(unittest.TestCase):
    def test_lookalike_answer_in_hint_does_not_leak(self):
        cases = [
            ("Paris", "Ｐａｒｉｓ"),
            ("Ｐａｒｉｓ", "Paris"),
            ("café", "café"),       # decomposed
            ("café", "café"),       # composed
            ("straße", "STRASSE"),
            ("ﬁsh", "fish"),
            ("Paris", "It is Ｐａｒｉｓ!"),
        ]
        for answer, hint in cases:
            shown = f.hint_for(
                f.Card("q?", answer, hint=hint))
            self.assertNotEqual(shown, hint, (answer, hint))
            self.assertNotIn("Ｐａｒｉｓ", shown)
        # A real hint that merely helps still shows, and a
        # different spelling is not the answer (café != cafe
        # stays distinguishable like multiple choice).
        self.assertEqual(
            f.hint_for(f.Card("q?", "photosynthesis",
                              hint="photo")),
            "photo")
        self.assertEqual(
            f.hint_for(f.Card("q?", "café", hint="cafe")),
            "cafe")

    def test_blank_hint_falls_through_to_auto(self):
        for hint in ("   ", "\t\n", "​", "　", " ​ "):
            shown = f.hint_for(
                f.Card("capital?", "Paris", hint=hint))
            self.assertIn("Paris"[0], shown, repr(hint))
            self.assertTrue(shown.strip(), repr(hint))
            self.assertNotEqual(shown, hint)

    def test_fullwidth_hint_marker_parses(self):
        cards, _ = f.parse_text(
            "Q: a\nA: b\nＨｉｎｔ： think\n\n"
            "Q: c\nA: d\nｈｉｎｔ: think2\n\n"
            "Q: e\nA: f\n**Ｈｉｎｔ** think3\n", "t")
        self.assertEqual(
            [(c.answer, c.hint) for c in cards],
            [("b", "think"), ("d", "think2"),
             ("f", "think3")])
        # A full-width marker line inside an answer is
        # structure, so the writer escapes it and it
        # round-trips as content.
        block = f.format_text_card(
            "q", "line\nＨｉｎｔ： not a marker")
        cards, _ = f.parse_text(block, "t")
        self.assertEqual(cards[0].answer,
                         "line\nＨｉｎｔ： not a marker")
        self.assertEqual(cards[0].hint, "")

    def test_hint_key_aliases(self):
        for key in ("hint", "Hint", "HINT", "ｈｉｎｔ",
                    " hint ", "hi​nt", "提示", "example",
                    "sentence", "例句"):
            self.assertEqual(
                f._card_hint({key: "h"}), "h", key)
            decks = f._clean_backup_decks([{
                "name": "d",
                "cards": [{"q": "a", "a": "b", key: "h"}]}])
            self.assertEqual(
                decks[0]["cards"][0]["hint"], "h", key)
            self.assertEqual(
                f._share_card_fields(
                    {"q": "a", "a": "b", key: "h"})["hint"],
                "h", key)
        # Canonical wins; blank canonical falls through.
        self.assertEqual(
            f._card_hint({"hint": "keep", "提示": "drop"}),
            "keep")
        self.assertEqual(
            f._card_hint({"hint": " ", "例句": "h"}), "h")
        self.assertEqual(f._card_hint({"hints": "h"}), "")
        # v3.10.522: lines shape is the same hint.
        self.assertEqual(f._card_hint({"hint": ["h"]}), "h")
        self.assertEqual(f._card_hint(None), "")

    def test_desktop_gemini_wiring(self):
        app = read("flashdrill_app.py")
        self.assertIn("flashdrill._card_hint(row)", app)
        self.assertNotIn('clean(row.get("hint"), 200)', app)

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("function cardHint(rec)", js)
        self.assertIn("cleanTextField(cardHint(raw))", js)
        self.assertIn("cardHint(src)", js)
        self.assertIn("geminiCleanText(cardHint(r), 200)", js)
        self.assertIn("(?:hint|ｈｉｎｔ|提示欄|提示|例句|example", js)
        # Behavioural check through node.
        script = """
const m = require("./mobile/app.js");
const assert = require("assert");
for (const [a, hint] of [["Paris", "Ｐａｒｉｓ"],
    ["café", "cafe\\u0301"], ["straße", "STRASSE"]]) {
  const shown = m.hintFor({q: "q?", a, tags: [], hint});
  assert.notEqual(shown, hint, a + "/" + hint);
}
assert.equal(m.hintFor({q: "q?", a: "café", tags: [],
  hint: "cafe"}), "cafe");
const blank = m.hintFor({q: "capital?", a: "Paris",
  tags: [], hint: "   "});
assert.ok(blank.trim() && blank !== "   ");
for (const key of ["提示", "Hint", "example", "例句",
                   "ｈｉｎｔ"])
  assert.equal(m.cardHint({[key]: "h"}), "h", key);
assert.equal(m.cardHint({hint: "keep", "提示": "drop"}),
  "keep");
assert.equal(m.cardHint({hint: " ", "例句": "h"}), "h");
const cleaned = m.cleanCard(
  {q: "a", a: "b", "提示": "h", tags: []});
assert.equal(cleaned.hint, "h");
assert.ok(!("提示" in cleaned));
const cards = m.parseDeck(
  "Q: a\\nA: b\\nＨｉｎｔ： think\\n");
assert.equal(cards[0].a, "b");
assert.equal(cards[0].hint, "think");
assert.ok(!m.formatDeck([{q: "q", a: "a", tags: [],
  hint: "   "}]).includes("Hint:"));
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"', read("package.json"))
        self.assertIn(f'version = "{v}"', read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}", read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{v}"'), 2)
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"- **v{v} ", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)
            # Only the four most recent notes ride along.
            notes = re.findall(r"- \*\*v(3\.10\.\d+) ", text)
            self.assertEqual(notes[0], v)
            self.assertNotIn("3.10.487", notes[:4])

if __name__ == "__main__":
    unittest.main()
