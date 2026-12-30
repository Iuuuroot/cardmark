"""v3.10.74: built-in per-interface UI audit harness."""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


class UiAuditTests(unittest.TestCase):
    def test_harness_present(self):
        harness = (ROOT / "tests" / "ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("UI AUDIT", harness)
        self.assertIn("stress", harness)
        self.assertIn("CHROME_BIN", harness)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
