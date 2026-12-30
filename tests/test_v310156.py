"""v3.10.384: backup merge keeps orphan reconnect info.

Mobile re-keyed records with an empty question to an orphan
id no card can match, then deleted question/answer from every
merged entry — an orphan record re-exported in a backup lost
its q/a forever and could never reconnect. Now re-keying
needs a real q+a pair (desktop parity) and q/a stay on the
entry; makeBackup already refreshes matched faces.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class BackupOrphanTests(unittest.TestCase):
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        i = js.index("function mergeBackupData")
        seg = js[i:i + 1400]
        self.assertIn("entry.question && entry.answer", seg)
        self.assertNotIn("delete entry.question", seg)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
