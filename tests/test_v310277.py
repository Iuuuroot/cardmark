"""v3.10.384 settings heal."""
import pathlib, tempfile, unittest
import flashdrill as f
import flashdrill_app as a
class T(unittest.TestCase):
    def test_deep_and_nan(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"s.json"
            p.write_text('{"x":'+'['*10000+']'*10000+'}',encoding="utf-8")
            self.assertEqual(a.load_settings(p),{})
            p.write_text('{"unknown_key": NaN, "theme":"night"}',encoding="utf-8")
            s=a.load_settings(p)
            self.assertEqual(s["unknown_key"],0.0)
            a.save_settings(s,p)  # must not raise
            self.assertIn('"night"',p.read_text(encoding="utf-8"))
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
