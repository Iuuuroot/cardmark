"""v3.10.383 daily_goal heal."""
import math, unittest
import flashdrill as f, flashdrill_app as app
class T(unittest.TestCase):
    def test_nan(self):
        out=app.clean_settings({"daily_goal":float("nan")})
        self.assertTrue(math.isfinite(out["daily_goal"]))
    def test_version(self): self.assertEqual(f.__version__,"3.10.383")
if __name__=="__main__": unittest.main()
