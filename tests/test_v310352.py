"""v3.10.384 CLI --today honours filters, banner off stdout."""
import contextlib, io, pathlib, tempfile, unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_today_tag_export_csv_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = pathlib.Path(tmp) / "deck.md"
            deck.write_text("Q: apple #fruit\nA: 蘋果\n\n"
                            "Q: dog #animal\nA: 狗\n",
                            encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                code = f.main([str(deck), "--today", "--tag",
                               "fruit", "--export", "csv",
                               "--stats-file",
                               str(pathlib.Path(tmp) / "s.json")])
        self.assertEqual(code, 0)
        self.assertIn("apple", out.getvalue())
        self.assertNotIn("dog", out.getvalue())
        self.assertNotIn("recommendation", out.getvalue())
        self.assertIn("recommendation", err.getvalue())
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
