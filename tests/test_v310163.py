"""v3.10.384: cross-tab sync skips the merge-base heal.

The storage handler parsed+healed the entire last-saved
state as the three-way merge base on every sync, even when
no local write was pending and the merge never ran. The
base is now built only when a pending write exists.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class StorageSyncTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index('addEventListener("storage"')
        seg = js[i:i + 9000]  # v3.10.545 cleared/damaged branches
        self.assertLess(seg.index("hadPendingWrite"),
                        seg.index("healState(JSON.parse(lastSavedJson))"))
        self.assertIn("if (hadPendingWrite && lastSavedJson)", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
