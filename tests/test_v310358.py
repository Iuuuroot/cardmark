"""v3.10.384 BOM-less CJK UTF-16/32 decoding."""
import unittest
import flashdrill as f
TEXT = ("Q: 蘋果是什麼水果？\nA: 蘋果是水果，香蕉也是。\n\n"
        "Q: 學習中文\nA: 每天練習中文，進步很快。\n")
class T(unittest.TestCase):
    def test_utf16_32_cjk(self):
        for enc in ("utf-16-le", "utf-16-be",
                    "utf-32-le", "utf-32-be"):
            self.assertEqual(
                f.decode_text_bytes(TEXT.encode(enc)), TEXT, enc)
    def test_stray_nul_still_raises(self):
        with self.assertRaises(UnicodeDecodeError):
            f.decode_text_bytes(b"abc\x00def")
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__ == "__main__": unittest.main()
