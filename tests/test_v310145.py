"""v3.10.384: Taste typography pass (native).

Design-resources sweep (Taste Skill: whitespace/type):
card Q/A already used text-wrap balance/pretty, the chrome
around it did not — sheet/stats/match headings could orphan
a last character, insight/empty prose wrapped ragged.
Headings balance, prose pretty. Zero dependencies.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class TasteTypeTests(unittest.TestCase):
    def test_css(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn(".sheet-card h2,.stats-head h2", css)
        self.assertIn("text-wrap:balance", css)
        self.assertIn(".stats-insight p,.empty-state p", css)
        self.assertIn("text-wrap:pretty", css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
