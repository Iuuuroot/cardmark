"""v3.10.384: changelog zh version numbers match headings."""
import pathlib, re, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class ChangelogVersionTests(unittest.TestCase):
    def test_no_drift(self):
        text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        for sec in re.split(r"\n## \[", text)[1:12]:
            ver = sec.split("]")[0]
            for m in re.finditer(r"v(3\.10\.\d+)", sec):
                if sec[m.end():m.end()+1] == "-":
                    continue  # range start
                self.assertEqual(m.group(1), ver,
                                 f"{ver} mentions {m.group(1)}")
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
