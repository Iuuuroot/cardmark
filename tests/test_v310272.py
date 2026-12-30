"""v3.10.276 palette completeness."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_entries(self):
        for token in ('["export", t("export")','["backup-export"',
                      '["print-export"','["quizlet"','["image"',
                      '["edit-card"','["restore-suspended"',
                      '["sample"','["haptics"'):
            self.assertIn(token,JS)
    def test_version(self): self.assertEqual(f.__version__,"3.10.276")
if __name__=="__main__": unittest.main()
