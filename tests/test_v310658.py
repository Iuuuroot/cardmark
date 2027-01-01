"""v3.10.658: diagram label pins."""
import json, pathlib, re, unittest
import flashdrill as fd
ROOT = pathlib.Path(__file__).resolve().parent.parent
def read(p): return (ROOT / p).read_text(encoding="utf-8")
class V658(unittest.TestCase):
    def test_version(self):
        v = json.loads(read("package.json"))["version"]
        self.assertTrue(v.startswith("3.10."))
        self.assertIn(f'app_version: "{v}"', read("mobile/app.js"))
        self.assertTrue(read("CHANGELOG.md").split("## [")[1].startswith(v + "]"))
    def test_pins(self):
        self.assertEqual(fd.parse_pins("x {{pin:30,40:心臟}}"),
            [{"x": 30.0, "y": 40.0, "label": "心臟"}])
        self.assertEqual(fd.pin_syntax(30, 40, "心臟"), "{{pin:30,40:心臟}}")
        self.assertEqual(fd.strip_occlusions("圖 {{pin:1,2:a}}"), "圖")
        self.assertEqual(fd.extract_occlusions("圖 {{pin:1,2:a}}")[1],
                         ["{{pin:1,2:a}}"])
    def test_mobile_pin(self):
        js = read("mobile/app.js")
        for k in ["parsePins", "pinSyntax", "diagramHtml",
                  'data-photo-mode="pin"', "先在答案框寫名稱"]:
            self.assertIn(k, js + read("mobile/index.html"))
        self.assertIn(".pin-mark", read("mobile/style.css"))
if __name__ == "__main__":
    unittest.main()
