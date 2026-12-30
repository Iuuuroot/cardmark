"""v3.10.384 theme preload, Gemini sanitize, MC ambiguity."""
import json, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent

class T(unittest.TestCase):
    def test_version(self):
        import flashdrill as f
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
    def test_bgmap_defined(self):
        s = (ROOT / "mobile/index.html").read_text(encoding="utf-8")
        self.assertIn("var bgMap", s)
        self.assertIn('sakura:"#fff7f9"', s)
    def test_gemini_sanitize_and_error(self):
        import flashdrill_app as a
        cards = a.parse_gemini_cards(json.dumps([{
            "q": "![x](https://t.example/p.png) hi",
            "a": "ans", "hint": {}, "tags": ["##Math 101"],
            "occ": {"x": 99, "y": 99, "w": 2, "h": 2}}]))
        self.assertEqual(cards[0]["q"], "hi")
        self.assertEqual(cards[0]["hint"], "")
        self.assertEqual(cards[0]["tags"], ["math-101"])
        # v3.10.467: a corner box mostly outside the photo
        # intersects to a sliver and drops, not shifted in.
        self.assertIsNone(cards[0]["occ"])
        self.assertEqual(a.gemini_error_kind(400, "INVALID_ARGUMENT"), "other")
        self.assertEqual(a.gemini_error_kind(429, ""), "quota")
    def test_record_strength_junk_date(self):
        import flashdrill as f
        good = {"right": 5, "last_reviewed": "2026-12-29", "interval": 30}
        junk = {"right": 5, "last_reviewed": "zzzz", "interval": 1}
        self.assertGreater(f._record_strength(good),
                           f._record_strength(junk))
    def test_theme_tokens_distinct(self):
        import flashdrill_app as a
        for tid, theme in a.THEMES.items():
            if tid in ("light", "night"):
                continue
            self.assertNotEqual(theme["pill"], theme["track"], tid)
    def test_key_decode_junk(self):
        import flashdrill_app as a, tempfile, pathlib as pl
        with tempfile.TemporaryDirectory() as d:
            p = pl.Path(d) / "k"
            p.write_bytes(b"\xff\xfe")
            self.assertEqual(a.load_gemini_key(p), "")

if __name__ == "__main__":
    unittest.main()
