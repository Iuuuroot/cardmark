"""v3.10.384: stored-boolean / ease healing parity.

Desktop _clean_bool: the string "false" is not true (only
true/1/yes/y/on strings, nonzero finite numbers and True
count); ease null/empty/non-numeric heals to 2.5.  Mobile
used JS truthiness and clamp(Number(value)): favorite
"false" starred the card on the phone only, suspended
"false" made it vanish from all practice on the phone
only, and ease null clamped to the hardest 1.3 instead of
2.5.  Mobile cleanBool now mirrors desktop in record
healing and in suspended/favorite checks, and safeEase
heals null/empty/non-numeric to 2.5.  Gemini flash-lite
concurred; no legitimate schema stores these shapes
meaning the opposite.
"""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
class BoolHealingTests(unittest.TestCase):
    def test_desktop_reference(self):
        self.assertFalse(f._clean_bool("false"))
        self.assertFalse(f._clean_bool("no"))
        self.assertTrue(f._clean_bool("yes"))
        self.assertEqual(f._clean_record({"ease": None}),
                         {"ease": 2.5})
    def test_mobile_mirrors(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("function cleanBool", js)
        self.assertIn("cleanBool(out.suspended)", js)
        self.assertIn("cleanBool(rec.suspended)", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
