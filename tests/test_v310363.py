"""v3.10.384 merge tie keeps current FSRS/due; suspend expiry survives."""
import pathlib, unittest
import flashdrill as f
CUR = {"right": 5, "wrong": 0, "last_reviewed": "2026-12-01",
       "interval": 20, "reps": 3, "ease": 2.5,
       "due": "2027-01-10", "fsrs_stability": 20,
       "fsrs_log": [[1, 3, 1]], "suspended": True,
       "suspendedUntil": 1799000000000}
class T(unittest.TestCase):
    def test_tie_keeps_current(self):
        bak = dict(CUR, due="2026-12-31")
        for k in ("fsrs_stability", "fsrs_log", "suspended",
                  "suspendedUntil"):
            bak.pop(k)
        store = {"k": dict(CUR)}
        f._keep_stronger(store, "k", bak)
        self.assertEqual(store["k"]["due"], "2027-01-10")
        self.assertEqual(store["k"]["fsrs_stability"], 20)
        self.assertEqual(store["k"]["suspendedUntil"],
                         1799000000000)
    def test_expiry_crosses_strength(self):
        store = {"k": {"right": 9}}
        f._keep_stronger(store, "k", {
            "right": 1, "suspended": True,
            "suspendedUntil": 1799000000000})
        self.assertEqual(store["k"]["suspendedUntil"],
                         1799000000000)
        stats, _ = f.merge_stats_external(
            {"k": {"right": 10}}, {},
            {"k": {"right": 1, "suspended": True,
                   "suspendedUntil": 1799000000000}}, {},
            {"k": {"right": 1}}, {})
        self.assertEqual(stats["k"]["suspendedUntil"],
                         1799000000000)
    def test_mobile_parity_source(self):
        js = pathlib.Path("mobile/app.js").read_text()
        self.assertIn("cmp === 0", js)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__":
    unittest.main()
