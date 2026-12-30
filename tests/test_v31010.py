import pathlib, re, unittest
import flashdrill as _fd
_V = _fd.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31010(unittest.TestCase):
    def test_version(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile/app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            first = read(".github", "workflows", wf).split("- **v", 1)[1]
            self.assertTrue(first.startswith(_V), wf)
            self.assertIn("牌組封面＋今日推薦", first.split("\n")[0])
    def test_svg_registry_uniform(self):
        js = read("mobile/app.js")
        self.assertIn('viewBox="0 0 24 24"', js)
        self.assertIn('stroke-width="1.9"', js)
        self.assertIn('stroke="currentColor"', js)
        self.assertIn('aria-hidden="true"', js)
        for name in ["speaker", "speakerLow", "turtle", "bulb",
                     "book", "star", "flame", "globe", "target",
                     "cards", "moon", "sprout", "books", "trophy",
                     "crown", "brain", "gem", "cap", "bolt",
                     "rocket", "folder"]:
            self.assertIn(name + ":", js, name)
    def test_no_emoji_icons_left(self):
        html = read("mobile/index.html"); js = read("mobile/app.js")
        for emoji in ["🔊", "🔉", "🐢", "💡"]:
            self.assertNotIn(emoji, html)
        # cover glyphs are icon names, not emoji
        m = re.search(r"DECK_COVER_GLYPHS = \{([^}]+)\}", js)
        self.assertIsNotNone(m)
        self.assertNotRegex(m.group(1), r"[\U0001F000-\U0001FAFF⭐]")
        # badge render uses SVG names, not badge.icon emoji
        self.assertIn("svgIcon(BADGE_ICON_NAMES[badge.id]", js)
        self.assertNotIn("${badge.icon}", js)
        # folder marker svg, no folder emoji in deck list render
        self.assertIn('svgIcon("folder", "folder-icon")', js)
        self.assertNotIn("📁 ${esc(folder.name)}", js)
    def test_aria_labels_kept(self):
        html = read("mobile/index.html")
        for label in ['aria-label="提示"', 'aria-label="朗讀題目"',
                      'aria-label="朗讀答案"']:
            self.assertIn(label, html)
        js = read("mobile/app.js")
        self.assertIn('t("badge_" + badge.id)', js)
        # v3.10.437: cover choices speak plain UI-language
        # names, not the English code id.
        self.assertIn('deckCoverLabel("color", name, state.lang)', js)
        self.assertIn('deckCoverLabel("icon", name, state.lang)', js)
    def test_only_reveal_button(self):
        html = read("mobile/index.html")
        self.assertIn('id="reveal"', html)
        self.assertIn("顯示答案", html)
    def test_changelog_bilingual_honest(self):
        head = read("CHANGELOG.md").split("## [3.10.9]")[0]
        self.assertIn("## [3.10.12]", head)
        for owed in ["hit-test", "AAB", "真機"]:
            self.assertIn(owed, head)
        self.assertIn("顯示答案", head)
if __name__ == "__main__":
    unittest.main()
