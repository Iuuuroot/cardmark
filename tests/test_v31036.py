"""v3.10.74: desktop image-occlusion covers."""
import unittest

import flashdrill as f
import flashdrill_app as app


class OcclusionPixelRectTests(unittest.TestCase):
    def test_percent_to_pixels(self):
        occ = f.parse_occlusions("{{occ:10,20,30,15:x}}")
        self.assertEqual(
            app.occlusion_pixel_rects(occ, 200, 100),
            [(20, 20, 80, 35)])

    def test_clamped_and_min_one_pixel(self):
        occ = [{"x": 99.5, "y": 99.5, "w": 50, "h": 50},
               {"x": 0, "y": 0, "w": 0.1, "h": 0.1}]
        rects = app.occlusion_pixel_rects(occ, 100, 80)
        self.assertEqual(rects[0], (99, 79, 100, 80))
        self.assertEqual(rects[1], (0, 0, 1, 1))

    def test_junk_and_empty(self):
        self.assertEqual(app.occlusion_pixel_rects([], 100, 100), [])
        self.assertEqual(app.occlusion_pixel_rects(None, 100, 100), [])
        self.assertEqual(
            app.occlusion_pixel_rects([{"x": "a"}], 100, 100), [])
        self.assertEqual(
            app.occlusion_pixel_rects(
                [{"x": 1, "y": 1, "w": 1, "h": 1}], 0, 100), [])


class PaintOcclusionTests(unittest.TestCase):
    def test_cover_is_opaque(self):
        if not app.PILLOW_AVAILABLE:
            self.skipTest("Pillow unavailable")
        from PIL import Image
        img = Image.new("RGB", (200, 100), (255, 0, 0))
        occ = f.parse_occlusions("{{occ:10,20,30,15:secret}}")
        out = app._paint_occlusions(img, occ, "#f7f7f8", "#111111")
        # centre of the rect is cover colour, outside untouched
        self.assertEqual(out.getpixel((50, 27)), (247, 247, 248))
        self.assertEqual(out.getpixel((5, 5)), (255, 0, 0))

    def test_no_occlusions_unchanged(self):
        if not app.PILLOW_AVAILABLE:
            self.skipTest("Pillow unavailable")
        from PIL import Image
        img = Image.new("RGB", (10, 10), (1, 2, 3))
        out = app._paint_occlusions(img, (), "#ffffff", "#000000")
        self.assertEqual(out.getpixel((5, 5)), (1, 2, 3))


class DesktopWiringTests(unittest.TestCase):
    def test_render_passes_occlusions_until_reveal(self):
        import inspect
        src = inspect.getsource(app.FlashdrillApp._render_current)
        self.assertIn("parse_occlusions(prompt_text)", src)
        self.assertIn("session.revealed", src)

    def test_content_chunks_strips_syntax(self):
        import inspect
        src = inspect.getsource(app.FlashdrillApp._content_chunks)
        self.assertIn("strip_occlusions(text)", src)
        self.assertIn("pending_occ", src)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")


if __name__ == "__main__":
    unittest.main()
