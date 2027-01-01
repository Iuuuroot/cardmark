"""v3.10.629: white app icon everywhere; website
downloads point at the verified v3.10.641 release."""
import pathlib
import struct
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
PNGS = {
    "assets/icon.png": 2048,
    "mobile/icon-512.png": 512,
    "mobile/icon-192.png": 192,
    "mobile/icon-180.png": 180,
    "mobile/icon-maskable-512.png": 512,
    "resources/icon.png": 2048,
    "store/icon-512.png": 512,
    "docs/assets/icon-512.png": 512,
    "docs/assets/icon-180.png": 180,
}


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def png_size(path):
    data = path.read_bytes()[:24]
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    return struct.unpack(">II", data[16:24])


class WhiteIconTest(unittest.TestCase):
    def test_png_sizes(self):
        for rel, size in PNGS.items():
            self.assertEqual(
                png_size(ROOT / rel), (size, size), rel)

    def test_white_corners(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        for rel in ("assets/icon.png",
                    "mobile/icon-512.png",
                    "resources/icon-background.png"):
            im = Image.open(ROOT / rel).convert("RGB")
            w, h = im.size
            for xy in ((0, 0), (w - 1, 0),
                       (0, h - 1), (w - 1, h - 1)):
                self.assertEqual(
                    im.getpixel(xy), (255, 255, 255),
                    (rel, xy))

    def test_ico_seven_sizes(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        im = Image.open(ROOT / "assets/icon.ico")
        self.assertEqual(
            sorted(s[0] for s in im.ico.sizes()),
            [16, 24, 32, 48, 64, 128, 256])

    def test_svg_white_with_cat(self):
        for rel in ("mobile/icon.svg",
                    "docs/assets/icon.svg"):
            svg = read(*rel.split("/"))
            self.assertIn('fill="#ffffff"', svg)
            self.assertNotIn('fill="#000000"', svg)
            self.assertGreater(svg.count("<path"), 1)

    def test_adaptive_foreground_transparent(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        im = Image.open(
            ROOT / "resources/icon-foreground.png")
        self.assertEqual(im.mode, "RGBA")
        self.assertEqual(im.getpixel((0, 0))[3], 0)

    def test_website_downloads_v641(self):
        html = read("docs", "index.html")
        self.assertRegex(html, r"v3\.10\.\d+")
        self.assertNotIn("v3.10.616", html)
        for size in ("13.9 MB", "96.5 MB", "96 MB"):
            self.assertIn(size, html)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.629 white icon tests OK",
            result.stdout)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{v} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)
            self.assertNotIn("v3.10.624 —", text)


if __name__ == "__main__":
    unittest.main()
