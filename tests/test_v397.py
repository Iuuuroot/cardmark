"""v3.10.2 regression: desktop deck writes are atomic.

Every deck/export write in flashdrill_app goes through
atomic_write_text (no in-place write_text truncation), the
writer preserves permission bits and follows symlinks, and a
failed photo-card deck write leaves no orphan asset."""
import os
import pathlib
import tempfile
import unittest
from unittest import mock

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class AtomicDeckWrites(unittest.TestCase):
    def test_no_in_place_write_text_in_app(self):
        self.assertNotIn(".write_text(", read("flashdrill_app.py"))

    def test_atomic_preserves_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = pathlib.Path(tmp) / "deck.md"
            deck.write_text("Q: a?\nA: b\n", encoding="utf-8")
            os.chmod(deck, 0o644)
            app.atomic_write_text(deck, "Q: c?\nA: d\n")
            self.assertEqual(deck.read_text(encoding="utf-8"),
                             "Q: c?\nA: d\n")
            if os.name != "nt":
                self.assertEqual(
                    os.stat(deck).st_mode & 0o777, 0o644)

    def test_atomic_follows_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = pathlib.Path(tmp) / "real.md"
            real.write_text("old\n", encoding="utf-8")
            link = pathlib.Path(tmp) / "link.md"
            try:
                link.symlink_to(real)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            app.atomic_write_text(link, "new\n")
            self.assertTrue(link.is_symlink())
            self.assertEqual(real.read_text(encoding="utf-8"),
                             "new\n")

    def test_atomic_failure_keeps_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            deck = pathlib.Path(tmp) / "deck.md"
            deck.write_text("keep\n", encoding="utf-8")
            with mock.patch.object(
                    app.os, "replace",
                    side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    app.atomic_write_text(deck, "lost\n")
            self.assertEqual(deck.read_text(encoding="utf-8"),
                             "keep\n")
            leftovers = [p.name for p in pathlib.Path(tmp).iterdir()
                         if p.name != "deck.md"]
            self.assertEqual(leftovers, [])

    def test_photo_card_failure_leaves_no_orphan(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            image = tmp / "cat.png"
            image.write_bytes(b"\x89PNG fake")
            deck = tmp / "photos.md"
            deck.write_text("# My Photos\n", encoding="utf-8")
            with mock.patch.object(
                    app, "atomic_write_text",
                    side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    app.save_photo_card(image, deck, "q", "a")
            assets = tmp / app.PHOTO_ASSETS_DIR
            orphans = list(assets.iterdir()) if assets.is_dir() \
                else []
            self.assertEqual(orphans, [])
            self.assertEqual(deck.read_text(encoding="utf-8"),
                             "# My Photos\n")


class Version397(unittest.TestCase):
    def test_version_everywhere(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertRegex(app.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        self.assertIn("## [3.10.3]", read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
