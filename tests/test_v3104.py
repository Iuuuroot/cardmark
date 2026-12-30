"""v3.10.5 regression: parseDeck/parseBackup control cleaning.

Markdown deck parsing and backup restore were the last entry
points that did not clean display-unsafe control / bidi
override characters (imported fields cleaned since v3.10.2).
A crafted deck or backup could smuggle U+202E into rendered
cards and spoof visible order.  Both platforms clean now;
tab/newline survive.  Release workflows also move notes to
body_path (21,000-char expression limit).
"""
import pathlib
import re
import unittest

import flashdrill
_V = flashdrill.__version__

ROOT = pathlib.Path(__file__).resolve().parent.parent
RLO = "\u202e"
BEL = "\x07"
FFFD = "\ufffd"


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopParseTextCleans(unittest.TestCase):
    def test_q_a_hint_tags_cleaned(self):
        cards, issues = flashdrill.parse_text(
            f"Q: a{RLO}b{BEL}\nA: c{RLO}d\n"
            f"Hint: h{BEL}\nTags: x{RLO}y\n")
        self.assertEqual(issues, [])
        self.assertEqual(len(cards), 1)
        card = cards[0]
        self.assertEqual(card.question, f"a{FFFD}b{FFFD}")
        self.assertEqual(card.answer, f"c{FFFD}d")
        self.assertEqual(card.hint, f"h{FFFD}")
        self.assertEqual(card.tags, [f"x{FFFD}y"])

    def test_heading_and_cloze_cleaned_tab_newline_kept(self):
        cards, _ = flashdrill.parse_text(
            f"## cap{RLO}ital?\nPar{BEL}is\tline\nsecond\n")
        self.assertEqual(cards[0].question, f"cap{FFFD}ital?")
        self.assertIn("\t", cards[0].answer)
        self.assertIn("\n", cards[0].answer)
        self.assertNotIn(RLO, cards[0].answer)
        self.assertNotIn(BEL, cards[0].answer)

    def test_backup_metadata_cleaned(self):
        parsed = flashdrill.parse_backup({
            "kind": flashdrill.BACKUP_KIND, "backup_version": 1,
            "stats": {}, "daily": {}, "settings": {},
            "exported_at": f"2026{RLO}-12-28",
            "app_version": f"3{BEL}.10.4"})
        self.assertEqual(parsed["exported_at"],
                         f"2026{FFFD}-12-28")
        self.assertEqual(parsed["app_version"], f"3{FFFD}.10.4")


class MobileWiring(unittest.TestCase):
    def test_parse_deck_and_backup_clean(self):
        js = read("mobile", "app.js")
        self.assertIn("function displaySafe", js)
        flush = js[js.index("const flush = () => {"):]
        flush = flush[:flush.index("const discardable")]
        self.assertIn("displaySafe(question)", flush)
        self.assertIn("displaySafe(answer)", flush)
        field = js[js.index("function cleanTextField"):]
        field = field[:field.index("function cleanCard")]
        self.assertIn("displaySafe(value)", field)
        backup = js[js.index("function parseBackup"):]
        backup = backup[:backup.index("function recordStrength")]
        self.assertIn("displaySafe(data.exported_at)", backup)
        self.assertIn("displaySafe(data.app_version)", backup)
        # exactly one regex definition (moved to the top)
        self.assertEqual(js.count("const DISPLAY_UNSAFE_RE"), 1)
        self.assertLess(js.index("const DISPLAY_UNSAFE_RE"),
                        js.index("function parseDeck"))


class WorkflowBodyPath(unittest.TestCase):
    def test_both_workflows_body_path_no_inline_body(self):
        for name in ("build-apk.yml", "build-exe.yml"):
            wf = read(".github", "workflows", name)
            self.assertIn("body_path: release-notes.md", wf, name)
            self.assertNotIn("\n          body: |", wf, name)
            self.assertIn("cat > release-notes.md", wf, name)
            # no expression inside the generated notes heredoc:
            # every ${{ }} in the file is a short one-liner
            for line in wf.splitlines():
                if "${{" in line:
                    self.assertLess(len(line), 200, (name, line))
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", wf)
            self.assertEqual(notes[0], _V, name)
            line = next(ln for ln in wf.splitlines()
                        if f"- **v{_V} —" in ln)
            self.assertIn("牌組封面＋今日推薦", line)


class Version(unittest.TestCase):
    def test_version_everywhere(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f'const CACHE = "cardmark-v{_V}"',
                      read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        head = read("CHANGELOG.md").split("## [3.10.3]")[0]
        self.assertIn("## [3.10.5]", head)
        self.assertIn("Only the Show-answer button reveals", head)
        self.assertIn("只有「顯示答案」按鈕顯示答案", head)


if __name__ == "__main__":
    unittest.main()
