import pathlib, re, tempfile, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31016(unittest.TestCase):
    def test_version_global(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —",
                               read(".github", "workflows", wf))
            self.assertEqual(notes[0], _V, wf)
            self.assertIn("牌組封面＋今日推薦",
                          read(".github", "workflows", wf))

    def test_changelog_bilingual_first(self):
        log = read("CHANGELOG.md")
        self.assertLess(log.index("## [3.10.17]"),
                        log.index("## [3.10.15]"))
        entry = log[log.index("## [3.10.17]"):
                    log.index("## [3.10.15]")]
        self.assertIn("stale-form", entry)
        self.assertIn("Stale 表單", entry)
        self.assertIn("hit-test", entry)
        self.assertIn("Only the Show-answer button", entry)

    def test_decode_bomless_utf16(self):
        text = "Q: cat\nA: 貓\n"
        self.assertEqual(
            flashdrill.decode_text_bytes(text.encode("utf-16-le")),
            text)
        self.assertEqual(
            flashdrill.decode_text_bytes(text.encode("utf-16-be")),
            text)
        ascii_only = "Q: cat\nA: dog\n"
        self.assertEqual(
            flashdrill.decode_text_bytes(
                ascii_only.encode("utf-16-le")), ascii_only)
        with self.assertRaises(UnicodeDecodeError):
            flashdrill.decode_text_bytes(b"a\x00b\x00\x00c")

    def test_csv_export_bom_roundtrip(self):
        cards = [flashdrill.Card(question="蘋果", answer="apple",
                                 tags=["fruit"], source="d.md",
                                 hint="")]
        out = flashdrill.export_cards(cards, "csv")
        self.assertTrue(out.startswith("\ufeffquestion,answer"))
        back, warnings = flashdrill.parse_import_text(out, fmt="csv")
        self.assertEqual([(c.question, c.answer) for c in back],
                         [("蘋果", "apple")])

    def test_atomic_newline_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "deck.md"
            app.atomic_write_text(path, "Q: a\r\nA: b\r\n")
            self.assertEqual(path.read_bytes(),
                             b"Q: a\r\nA: b\r\n")
            flashdrill._atomic_write_text(path, "Q: a\nA: b\n")
            self.assertEqual(path.read_bytes(), b"Q: a\nA: b\n")

    def test_assessment_lock_guards(self):
        src = read("flashdrill_app.py")
        self.assertIn("def _assessment_blocked", src)
        for fn in ("_load", "_open_blocks", "_open_match",
                   "_export_backup", "_import_backup",
                   "_open_new_card", "_import_csv",
                   "_export_print", "_open_share_dialog",
                   "_open_sprint", "_export"):
            body = src[src.index(f"def {fn}("):]
            body = body[:body.index("\n    def ", 10)]
            self.assertIn("_assessment_blocked()", body, fn)

    def test_writable_source_strict_utf8(self):
        src = read("flashdrill_app.py")
        self.assertIn("Big5/UTF-16 copy is not a writable deck",
                      src)
        self.assertNotIn(
            "decode_text_bytes(\n                        target.read_bytes())",
            src)

    def test_mobile_stale_and_backup_wiring(self):
        js = read("mobile", "app.js")
        for needle in ("hasStats", "hasDaily",
                       "mergePendingProgress(state, healed, base)",
                       "editingBase", "addDeckId",
                       "visibleTags", "tagLeaksAnswer",
                       'renderDecks(true)'):
            self.assertIn(needle, js, needle)

    def test_icon_evidence_cross_check(self):
        # Mobile: every HTML data-icon has a CSS --glyph, and
        # CSS has no orphan glyph names.
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        data_icons = set(re.findall(r'data-icon="([a-z]+)"', html))
        glyphs = set(re.findall(
            r'\[data-icon="([a-z]+)"\][^{]*\{[^}]*--glyph', css,
            re.S))
        self.assertEqual(len(data_icons), 27)
        self.assertEqual(data_icons, glyphs)
        js = read("mobile", "app.js")
        registry = re.search(
            r"SVG_ICON_PATHS = \{(.*?)\n\};", js, re.S).group(1)
        names = re.findall(r"^\s{2}(\w+):", registry, re.M)
        self.assertEqual(len(names), 34)
        # Desktop registries all resolve inside ICONS.
        for name in app.CONTROL_ICONS.values():
            self.assertIn(name, app.ICONS)
        for name in app.BADGE_ICONS.values():
            self.assertIn(name, app.ICONS)
        self.assertEqual(len(app.ICONS), 56)

    def test_only_reveal_button(self):
        js = read("mobile", "app.js")
        self.assertIn(
            '$("reveal").addEventListener("click", revealAnswer);',
            js)
        self.assertNotIn('cardEl.addEventListener("click"', js)

if __name__ == "__main__":
    unittest.main()
