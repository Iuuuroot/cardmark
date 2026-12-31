import pathlib, re, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    # Normalize CRLF (Windows checkout) so \n patterns match everywhere.
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31022(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            self.assertIn("牌組封面＋今日推薦", body)
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.25]"):log.index("## [3.10.21]")]
        self.assertIn("cross-tab merge", entry)
        self.assertIn("跨分頁合併", entry)
        self.assertIn("Show-answer", entry)
        self.assertIn("不顯示、不晃動", entry)


    def test_mobile_merge_lock_sw_hint(self):
        js = read("mobile", "app.js")
        self.assertIn("merged.cards = merged.decks.length", js)
        self.assertIn('mc: practiceKind === "mc" && mcCurrent', js)
        for fn in ("function answerMc", "function submitTyped",
                   "function submitTestWritten"):
            at = js.index(fn)
            self.assertIn("remoteAssessmentBlocked()", js[at:at+900], fn)
        sw = read("mobile", "sw.js")
        self.assertIn("throw", sw)
        self.assertIn("flushOrWarn()", js)

    def test_desktop_guards_and_parity(self):
        import tempfile, os
        # tag/hint punctuation
        card = flashdrill.Card(question="Capital?", answer="Paris.",
                               tags=["paris"])
        self.assertNotIn("paris", flashdrill.hint_for(card).lower())
        # stats deletion not resurrected
        base = {"a": {"right": 1}, "b": {"right": 2}}
        merged_stats, _merged_daily = flashdrill.merge_stats_external(
            {"a": {"right": 1}}, {}, dict(base), {}, base, {})
        self.assertNotIn("b", merged_stats)
        # cloze round trip
        text = flashdrill.cards_to_deck_text(
            [flashdrill.Card(question="Capital is [...]",
                             answer="Paris", cloze=True)])
        self.assertIn("{{Paris}}", text)
        app_src = read("flashdrill_app.py")
        self.assertIn("utf-8-sig", app_src)
        self.assertIn("blocks_best", app_src)

    def test_icon_evidence_and_reveal_rule(self):
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        data_icons = set(re.findall(r'data-icon="([a-z]+)"', html))
        glyphs = set(re.findall(
            r'\[data-icon="([a-z]+)"\][^{]*\{[^}]*--glyph', css,
            re.S))
        self.assertEqual(len(data_icons), 28)
        self.assertEqual(data_icons, glyphs)
        js = read("mobile", "app.js")
        registry = re.search(
            r"SVG_ICON_PATHS = \{(.*?)\n\};", js, re.S).group(1)
        names = re.findall(r"^\s{2}(\w+):", registry, re.M)
        self.assertEqual(len(names), 34)
        for name in app.CONTROL_ICONS.values():
            self.assertIn(name, app.ICONS)
        for name in app.BADGE_ICONS.values():
            self.assertIn(name, app.ICONS)
        self.assertEqual(len(app.ICONS), 56)
        self.assertIn(
            '$("reveal").addEventListener("click", revealAnswer);',
            js)
        self.assertNotIn('cardEl.addEventListener("click"', js)

if __name__ == "__main__":
    unittest.main()
