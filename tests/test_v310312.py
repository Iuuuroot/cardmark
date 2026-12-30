"""v3.10.383 crop occ remap."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_src(self):
        self.assertIn("Remap occlusion",pathlib.Path("mobile/app.js").read_text())
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
