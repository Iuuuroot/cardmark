"""v3.10.384 occ speech/image guard."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_speech(self):
        self.assertNotIn("heart",f.speech_text("{{occ:10,10,20,20:heart}} ![x](a.png)"))
    def test_mobile_guard(self):
        self.assertIn('includes("..")',pathlib.Path("mobile/app.js").read_text())
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
