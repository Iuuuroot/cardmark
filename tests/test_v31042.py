"""v3.10.74: desktop FSRS optimizer button."""
import pathlib
import unittest

import flashdrill as f

APP = (pathlib.Path(__file__).resolve().parent.parent
       / "flashdrill_app.py").read_text(encoding="utf-8")


class DesktopOptimizerTests(unittest.TestCase):
    def test_button_wired(self):
        self.assertIn("fsrs_optimize(self.state.stats)", APP)
        self.assertIn('"fsrs_optimize"', APP)
        self.assertIn('self.settings["fsrs_scale"]', APP)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
