"""v3.10.384: cross-tab sync skips re-serialise.

Adopting a remote save re-serialised the healed state to
mark it saved, and overwrote the mark with unmerged state
in the pending path.  Received JSON is the mark now.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class SyncMarkTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("if (!hadPendingWrite) lastSavedJson = e.newValue;", js)
        self.assertNotIn("lastSavedJson = serializeState(healed);", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
