import pathlib, unittest
import flashdrill as _fd
_V = _fd.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31011(unittest.TestCase):
    def test_version(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile/app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            first = read(".github", "workflows", wf).split("- **v", 1)[1]
            self.assertTrue(first.startswith(_V), wf)
            self.assertIn("牌組封面＋今日推薦", first.split("\n")[0])
    def test_chip_no_emoji_prefix(self):
        js = read("mobile/app.js"); app = read("flashdrill_app.py")
        for emoji in ["✍️", "🎧"]:
            self.assertNotIn(emoji, js)
            self.assertNotIn(emoji, app)
        # spell chip speaker emoji gone from chip strings both sides
        self.assertNotIn('spellChip: "🔊', js)
        self.assertNotIn('"spell_chip": "🔊', app)
        # mobile chip leads with unified SVG
        for name in ["pencil", "headphones"]:
            self.assertIn(name + ":", js, name)
        self.assertIn('"chip-icon"', js)
        self.assertIn(".chip-icon{width:16px", read("mobile/style.css"))
    def test_desktop_folder_image_fallback(self):
        app = read("flashdrill_app.py"); js = read("mobile/app.js")
        self.assertNotIn("📁", app)
        self.assertNotIn("📁", js)
        self.assertNotIn("🖼", app)
        self.assertIn('or "(image)"', app)
        self.assertIn('text=folder["name"]', app)
    def test_animator_comment_version(self):
        app = read("flashdrill_app.py")
        self.assertIn("h <= 0.1/omega (v3.10.9)", app)
        self.assertIn("Omega = 11 / T (v3.10.9,", app)
        self.assertNotIn("(v3.10.10)", app)
    def test_only_reveal_button(self):
        html = read("mobile/index.html")
        self.assertIn('id="reveal"', html)
        self.assertIn("顯示答案", html)
    def test_changelog_bilingual_honest(self):
        head = read("CHANGELOG.md").split("## [3.10.10]")[0]
        self.assertIn("## [3.10.12]", head)
        for owed in ["hit-test", "AAB", "真機"]:
            self.assertIn(owed, head)
        self.assertIn("顯示答案", head)
if __name__ == "__main__":
    unittest.main()
