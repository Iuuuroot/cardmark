"""v3.10.383 share pack disclosure."""
import pathlib, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_data_url_not_listed(self):
        pack=f.make_share_pack([{"q":"![p](data:image/png;base64,"+"A"*50000+")","a":"x"}])
        self.assertEqual(pack["images"],[])
    def test_mobile_truncated(self):
        js=pathlib.Path("mobile/app.js").read_text()
        self.assertIn("truncated_cards: truncatedCards",js)
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
