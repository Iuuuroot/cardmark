"""v3.10.410: paste-text auto-split preview in plain words."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
CSS = (ROOT / "mobile/style.css").read_text()


class SplitPreview(unittest.TestCase):
    def test_preview_state_helper_and_samples(self):
        self.assertIn("function splitPreviewState", JS)
        self.assertIn("splitPreviewState, SPLIT_MAX_CARDS", JS)
        self.assertIn('kind: "empty"', JS)
        self.assertIn("samples: cards.slice(0, 3)", JS)
        self.assertIn("truncated: cards.length > SPLIT_MAX_CARDS", JS)

    def test_plain_word_strings_both_languages(self):
        self.assertIn("先貼上筆記，這裡會先給你看", JS)
        self.assertIn("apple - 蘋果", JS)
        self.assertIn("原本的牌組沒有被改動", JS)
        self.assertIn("只會存前面 {n} 張", JS)
        self.assertIn("Paste your notes first", JS)
        self.assertIn("Your decks were not changed", JS)
        self.assertIn("only the first {n} cards will be saved", JS)
        # confirm path distinguishes empty from none and
        # reports truncation instead of silently capping
        self.assertIn('preview.kind === "empty"', JS)
        self.assertIn("preview.truncated", JS)
        self.assertIn("white-space:pre-line", CSS)

    def test_cli_no_cards_explains_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "notes.txt"
            src.write_text("just a sentence\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(ROOT / "flashdrill.py"),
                 "--split-text", str(src)],
                capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn("no cards could be split", proc.stderr)
        self.assertIn("切不出卡片", proc.stderr)

    def test_version_consistent(self):
        import flashdrill
        self.assertTrue(flashdrill.__version__.startswith("3.10."))
        for name in ("package.json", "pyproject.toml",
                     "mobile/sw.js"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text(), name)


if __name__ == "__main__":
    unittest.main()
