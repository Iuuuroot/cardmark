"""v3.10.383 auto photo cards."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_bands(self):
        rows=[0]*1000
        for y in range(100,160): rows[y]=.2
        for y in range(300,380): rows[y]=.2
        self.assertEqual(len(f.content_bands(rows)),2)
    def test_auto_ui(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("photo-auto",pathlib.Path("mobile/index.html").read_text())
        self.assertIn("parseGeminiCards",js); self.assertIn("geminiQuota",js)
        self.assertIn("editingPhoto",js)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
