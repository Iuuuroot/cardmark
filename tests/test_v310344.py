"""v3.10.384 suspend feature removed."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_no_suspend_ui(self):
        html = pathlib.Path("mobile/index.html").read_text()
        js = pathlib.Path("mobile/app.js").read_text()
        app = pathlib.Path("flashdrill_app.py").read_text()
        for needle in ('id="suspended-sheet"', 'id="suspend"',
                       'id="restore-suspended"', '暫停這張', '暫停的卡'):
            self.assertNotIn(needle, html)
            self.assertNotIn(needle, js)
        self.assertNotIn("btn_suspend", app)
        self.assertNotIn("暫停這張", app)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
