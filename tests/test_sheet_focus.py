"""Browser focus restore for the More sheet, when Chrome exists."""
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class SheetFocusBrowser(unittest.TestCase):
    def test_more_sheet_focus_cycles(self):
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        if not chrome:
            self.skipTest("Chrome not installed")
        ran = subprocess.run(
            ["node", "tests/test_sheet_focus.mjs"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertIn("sheet focus browser test OK", ran.stdout)


if __name__ == "__main__":
    unittest.main()
