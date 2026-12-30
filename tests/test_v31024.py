import pathlib, re, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31024(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            self.assertIn("牌組封面＋今日推薦", body)
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.25]"):
                    log.index("## [3.10.23]")]
        self.assertIn("gradient", entry)
        self.assertIn("漸層", entry)
        self.assertIn("Show-answer", entry)
        self.assertIn("不顯示、", entry)

    def test_reveal_paints_above_card_shadow(self):
        css = read("mobile", "style.css")
        # root cause stays documented: card is positioned
        # with the elev-3 shadow
        self.assertIn("#card{position:relative", css)
        self.assertIn("#card{box-shadow:var(--elev-3)}", css)
        # rows below the card are positioned above its
        # shadow so the white pill has no grey band
        m = re.search(
            r"#reveal,#grades,#mc-options,#mc-feedback,"
            r"#typed-panel,\s*#empty,#done\{([^}]*)\}", css)
        self.assertIsNotNone(m)
        self.assertIn("position:relative", m.group(1))
        self.assertIn("z-index:1", m.group(1))
        # pill itself is solid accent, no gradient anywhere
        # on .pill / .big
        for sel in (r"\.pill\.black\{([^}]*)\}",
                    r"\.big\{([^}]*)\}"):
            for body in re.findall(sel, css):
                self.assertNotIn("gradient", body)
        self.assertIn(
            ".pill.black{background:var(--accent)", css)
        # night palette unchanged (no theme brightening)
        self.assertIn("--bg:#0b0b0f", css)
        self.assertIn("--accent:#f5f5f7", css)

    def test_icon_evidence_and_reveal_rule(self):
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        data_icons = set(re.findall(r'data-icon="([a-z]+)"', html))
        glyphs = set(re.findall(
            r'\[data-icon="([a-z]+)"\][^{]*\{[^}]*--glyph', css,
            re.S))
        self.assertEqual(len(data_icons), 26)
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
