"""v3.10.467: photo cards re-checked — covers stay on the
photo, every photo kept aside in the phone edit form.

Cropping remapped a cover crossing the crop's right/bottom
edge at full width, overflowing past 100%; a Gemini cover
entirely outside the photo was shifted back in as a cover
over unrelated content; a multi-line answer used as a cover
label broke the syntax across lines; and the phone edit form
only kept data: photos aside, so an imported assets/... or
web photo sat raw in the text box.  Cropping a photo that had
not loaded also replaced it with a 1x1 white square, and the
photo-side hint kept the previous card's side.
"""
import json
import pathlib
import unittest

import flashdrill
import flashdrill_app

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()


class CropCover(unittest.TestCase):
    def test_right_edge_intersects(self):
        self.assertEqual(
            flashdrill.crop_occlusion_syntax(
                "{{occ:40,10,30,20:heart}}",
                {"x": 0, "y": 0, "w": 50, "h": 100}),
            "{{occ:80,10,20,20:heart}}")

    def test_left_edge_intersects(self):
        self.assertEqual(
            flashdrill.crop_occlusion_syntax(
                "{{occ:40,10,30,20}}",
                {"x": 50, "y": 0, "w": 50, "h": 100}),
            "{{occ:0,10,40,20}}")

    def test_bottom_edge_and_outside_drop(self):
        self.assertEqual(
            flashdrill.crop_occlusion_syntax(
                "{{occ:10,40,20,30}}",
                {"x": 0, "y": 0, "w": 100, "h": 50}),
            "{{occ:10,80,20,20}}")
        self.assertEqual(
            flashdrill.crop_occlusion_syntax(
                "{{occ:80,10,10,20}}",
                {"x": 0, "y": 0, "w": 50, "h": 100}), "")

    def test_sliver_drops_and_junk_crop(self):
        self.assertEqual(
            flashdrill.crop_occlusion_syntax(
                "{{occ:49.9,10,10,20}}",
                {"x": 0, "y": 0, "w": 50, "h": 100}), "")
        self.assertEqual(
            flashdrill.crop_occlusion_syntax(
                "{{occ:10,10,20,20}}", {"x": 0, "y": 0}), "")

    def test_label_one_line(self):
        self.assertEqual(
            flashdrill.occlusion_syntax(1, 2, 3, 4, "a\n b {x}"),
            "{{occ:1,2,3,4:a b x}}")


class GeminiCover(unittest.TestCase):
    def test_outside_box_not_shifted_in(self):
        cards = flashdrill_app.parse_gemini_cards(json.dumps([
            {"q": "q", "a": "a",
             "occ": {"x": -50, "y": 10, "w": 10, "h": 20}}]))
        self.assertIsNone(cards[0]["occ"])

    def test_partial_box_intersects(self):
        cards = flashdrill_app.parse_gemini_cards(json.dumps([
            {"q": "q", "a": "a",
             "occ": {"x": -10, "y": 90, "w": 30, "h": 30}}]))
        self.assertEqual(cards[0]["occ"],
                         {"x": 0.0, "y": 90.0, "w": 20.0, "h": 10.0})


class Wiring(unittest.TestCase):
    def test_mobile_mirror_and_wiring(self):
        self.assertIn("function cropOcclusionSyntax(", JS)
        self.assertIn("function extractCardImages(", JS)
        self.assertIn("cropOcclusionSyntax(m, cropRect)", JS)
        self.assertIn("extractCardImages(card.q)", JS)
        self.assertIn("editingPhotoMarkdown", JS)
        # No data:-only extraction left in the edit form.
        self.assertNotIn("data:[^)]+", JS)
        # Crop refuses an unloaded/unloadable photo.
        self.assertIn("!img.naturalWidth || !img.naturalHeight",
                      JS)
        # Side hint follows the side shown.
        self.assertIn('t("photoSideHintFront")', JS)

    def test_version_consistent(self):
        self.assertRegex(flashdrill.__version__,
                         r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text()
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{flashdrill.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
