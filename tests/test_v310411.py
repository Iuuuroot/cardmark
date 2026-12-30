"""v3.10.411: image-occlusion editing in plain words."""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class OcclusionEditor(unittest.TestCase):
    def test_extract_and_reattach_round_trip(self):
        text, syntax = flashdrill.extract_occlusions(
            "![photo](x.jpg) {{occ:10,10,20,20:蘋果}} 這是什麼")
        self.assertEqual(text, "![photo](x.jpg) 這是什麼")
        self.assertEqual(syntax, ["{{occ:10,10,20,20:蘋果}}"])
        joined = flashdrill.with_occlusions(text, syntax)
        self.assertEqual(
            len(flashdrill.parse_occlusions(joined)), 1)
        # Re-attaching twice never duplicates a cover.
        self.assertEqual(
            flashdrill.with_occlusions(joined, syntax), joined)
        self.assertEqual(flashdrill.extract_occlusions("plain"),
                         ("plain", []))
        self.assertEqual(flashdrill.with_occlusions("q", []), "q")

    def test_mobile_editor_shows_covers_not_syntax(self):
        self.assertIn("function extractOcclusions", JS)
        self.assertIn("extractOcclusions, withOcclusions", JS)
        self.assertIn("pendingOcc = extracted.syntax", JS)
        self.assertIn("function renderOccCovers", JS)
        self.assertIn('id="occ-clear"', HTML)
        self.assertIn('id="occ-count"', HTML)
        # Dragging adds a cover, not raw syntax in the box.
        self.assertIn("pendingOcc.push(", JS)
        self.assertNotIn('occlusionSyntax(x, y, w, h, $("f-a").value)).trim()',
                         JS)
        # Save re-attaches; crop remaps covers kept aside.
        self.assertIn("q = withOcclusions(q, pendingOcc)", JS)
        self.assertIn("cropOcclusionSyntax(syntax, cropRect)", JS)

    def test_plain_word_strings_both_languages(self):
        self.assertIn("清除遮蓋", JS)
        self.assertIn("還沒有遮蓋", JS)
        self.assertIn("框太小了", JS)
        self.assertIn("已有 {n} 個遮蓋", JS)
        self.assertIn("Clear covers", JS)
        self.assertIn("That box is too small", JS)
        # Too-small drags explain instead of vanishing.
        self.assertIn('"cropTooSmall" : "occTooSmall"', JS)
        self.assertIn("edit_occ_kept", APP)
        self.assertIn("儲存時會保留，不用打任何語法", APP)
        self.assertIn("no syntax to type", APP)
        self.assertIn("flashdrill.extract_occlusions(", APP)
        self.assertIn("flashdrill.with_occlusions(", APP)

    def test_version_consistent(self):
        self.assertTrue(flashdrill.__version__.startswith("3.10."))
        for name in ("package.json", "pyproject.toml",
                     "mobile/sw.js"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text(), name)


if __name__ == "__main__":
    unittest.main()
