"""v3.10.384 edit-collision strength compare."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_no_array_compare(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertNotIn("recordStrength(state.stats[oldId]) >",js)
        self.assertIn("keepStronger(state.stats, newId",js)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
