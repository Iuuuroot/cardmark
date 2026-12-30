"""v3.10.384 CSV export tags."""
import pathlib, unittest
import flashdrill as f
ROOT=pathlib.Path(__file__).resolve().parent.parent
JS=(ROOT/"mobile/app.js").read_text(encoding="utf-8")
class T(unittest.TestCase):
    def test_export_tags(self):
        self.assertIn("exportTags(card.tags).join",JS)
    def test_desktop_reference(self):
        out=f.export_cards([f.Card(question="a",answer="b",
            tags=["my tag","#hash","x;y","my tag"])],"csv")
        self.assertIn("my_tag;hash;x_y",out)
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
