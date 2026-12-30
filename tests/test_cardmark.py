"""v3.2.0 rename to CardMark: names, data migration, icons, store kit."""

import json
import tempfile
import unittest
from pathlib import Path

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = Path(__file__).resolve().parent.parent


class TestRename(unittest.TestCase):
    def test_names_and_version(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertEqual(app.DISPLAY_NAME, "CardMark")
        self.assertEqual(app.WORDMARK, "CARDMARK")
        self.assertEqual(app.APP_NAME, "cardmark")
        self.assertEqual(app.LEGACY_APP_NAME, "md-flashdrill")

    def test_packaging_metadata(self):
        pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('name = "cardmark"', pyproject)
        self.assertIn(f'version = "{_V}"', pyproject)
        self.assertIn('cardmark = "flashdrill:main"', pyproject)
        self.assertIn('flashdrill = "flashdrill:main"', pyproject)
        self.assertIn("github.com/Iuuuroot/cardmark", pyproject)
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertEqual(package["name"], "cardmark")
        self.assertEqual(package["version"], _V)
        cap = json.loads(
            (ROOT / "capacitor.config.json").read_text(encoding="utf-8"))
        self.assertEqual(cap["appName"], "CardMark")
        self.assertEqual(cap["appId"], "com.iuuuroot.cardmark")

    def test_mobile_branding_and_key_migration(self):
        html = (ROOT / "mobile" / "index.html").read_text(encoding="utf-8")
        self.assertIn("<title>CardMark</title>", html)
        self.assertIn("<h1>CARDMARK</h1>", html)
        manifest = json.loads(
            (ROOT / "mobile" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["name"], "CardMark")
        js = (ROOT / "mobile" / "app.js").read_text(encoding="utf-8")
        self.assertIn('const KEY = "cardmark.mobile.v1"', js)
        self.assertIn('LEGACY_KEY = "mdflashdrill.mobile.v1"', js)
        self.assertIn("localStorage.setItem(KEY, JSON.stringify(migrated))", js)
        sw = (ROOT / "mobile" / "sw.js").read_text(encoding="utf-8")
        self.assertIn(f"cardmark-v{_V}", sw)

    def test_workflow_artifact_names(self):
        exe = (ROOT / ".github/workflows/build-exe.yml").read_text(
            encoding="utf-8")
        self.assertIn("--name cardmark", exe)
        self.assertIn("--icon assets/icon.ico", exe)
        self.assertIn("dist/cardmark.exe", exe)
        apk = (ROOT / ".github/workflows/build-apk.yml").read_text(
            encoding="utf-8")
        self.assertIn("cardmark-v${{ steps.version.outputs.version }}.apk", apk)
        self.assertIn("capacitor-assets generate --android", apk)
        # v3.4.5: fixed signing + monotonic versionCode so APKs
        # install over previous builds.  The password-protected
        # keystore lives in the repo (signing/cardmark-release
        # .keystore, alias cardmark); only its password is a
        # secret, and the key password is the same password.
        self.assertIn("secrets.ANDROID_KEYSTORE_PASSWORD", apk)
        self.assertIn("signing/cardmark-release.keystore", apk)
        self.assertIn('android.injected.signing.key.alias="cardmark"', apk)
        self.assertIn(
            'android.injected.signing.key.password="$KEYSTORE_PASS"', apk)
        for old_secret in ("ANDROID_KEYSTORE_BASE64",
                           "ANDROID_KEY_ALIAS",
                           "ANDROID_KEY_PASSWORD"):
            self.assertNotIn(old_secret, apk)
        self.assertIn("assembleRelease", apk)
        self.assertIn("android.injected.signing.store.file", apk)
        self.assertIn("github.run_number", apk)
        self.assertIn("versionCode", apk)
        self.assertNotIn("assembleDebug", apk)  # v3.10.5: fail, no debug fallback
        aab = (ROOT / ".github/workflows/build-aab.yml").read_text(
            encoding="utf-8")
        self.assertIn("bundleRelease", aab)
        self.assertIn("secrets.ANDROID_KEYSTORE_PASSWORD", aab)
        self.assertIn("signing/cardmark-release.keystore", aab)
        self.assertIn('android.injected.signing.key.alias="cardmark"', aab)
        self.assertIn(
            'android.injected.signing.key.password="$KEYSTORE_PASS"', aab)
        for old_secret in ("ANDROID_KEYSTORE_BASE64",
                           "ANDROID_KEY_ALIAS",
                           "ANDROID_KEY_PASSWORD"):
            self.assertNotIn(old_secret, aab)


class TestLegacyMigration(unittest.TestCase):
    def _dirs(self, tmp):
        env = {"XDG_DATA_HOME": tmp}
        new = app.app_data_dir(env=env, platform="linux", home=Path(tmp))
        legacy = app.app_data_dir(env=env, platform="linux",
                                  home=Path(tmp), name=app.LEGACY_APP_NAME)
        return env, new, legacy

    def test_copies_missing_files_and_keeps_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, new, legacy = self._dirs(tmp)
            (legacy / "decks").mkdir(parents=True)
            (legacy / "stats.json").write_text("{}", encoding="utf-8")
            (legacy / "settings.json").write_text(
                '{"theme": "night"}', encoding="utf-8")
            (legacy / "decks" / "my-cards.md").write_text(
                "Q: a\nA: b\n", encoding="utf-8")
            copied = app.migrate_legacy_data(
                env=env, platform="linux", home=Path(tmp))
            self.assertEqual(
                sorted(copied),
                ["decks/my-cards.md", "settings.json", "stats.json"])
            self.assertTrue((new / "stats.json").exists())
            self.assertTrue((legacy / "stats.json").exists())  # kept

    def test_never_overwrites_existing_new_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, new, legacy = self._dirs(tmp)
            legacy.mkdir(parents=True)
            new.mkdir(parents=True)
            (legacy / "stats.json").write_text("old", encoding="utf-8")
            (new / "stats.json").write_text("new", encoding="utf-8")
            copied = app.migrate_legacy_data(
                env=env, platform="linux", home=Path(tmp))
            self.assertEqual(copied, [])
            self.assertEqual(
                (new / "stats.json").read_text(encoding="utf-8"), "new")

    def test_no_legacy_no_op_and_override_no_op(self):
        with tempfile.TemporaryDirectory() as tmp:
            env, _new, _legacy = self._dirs(tmp)
            self.assertEqual(app.migrate_legacy_data(
                env=env, platform="linux", home=Path(tmp)), [])
            self.assertEqual(app.migrate_legacy_data(
                env={"CARDMARK_HOME": tmp}, platform="linux",
                home=Path(tmp)), [])


class TestIconsAndStoreKit(unittest.TestCase):
    def test_icon_assets_exist(self):
        for rel in ("assets/icon.png", "assets/icon.ico",
                    "resources/icon.png", "resources/icon-foreground.png",
                    "resources/icon-background.png",
                    "mobile/icon-192.png", "mobile/icon-512.png",
                    "store/icon-512.png"):
            path = ROOT / rel
            self.assertTrue(path.exists() and path.stat().st_size > 0, rel)

    def test_icon_full_bleed_black_corners_2048(self):
        # v3.4.1: no white frame — master is 2048 and corners black.
        import struct
        data = (ROOT / "assets/icon.png").read_bytes()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (2048, 2048))
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        for rel in ("assets/icon.png", "resources/icon.png",
                    "resources/icon-background.png",
                    "mobile/icon-192.png", "mobile/icon-512.png",
                    "store/icon-512.png"):
            img = Image.open(ROOT / rel).convert("RGB")
            w, h = img.size
            for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
                self.assertEqual(img.getpixel(xy), (0, 0, 0), (rel, xy))
        fg = Image.open(ROOT / "resources/icon-foreground.png")
        self.assertEqual(fg.getpixel((0, 0))[3], 0)  # transparent corner

    def test_icon_no_white_edge_line(self):
        # v3.4.5: outer 8% ring has no near-white pixels (the
        # original outline stroke showed as a white border line
        # under launcher masks on a real device).
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        for rel in ("assets/icon.png", "resources/icon.png",
                    "mobile/icon-192.png", "mobile/icon-512.png",
                    "store/icon-512.png"):
            img = Image.open(ROOT / rel).convert("RGB")
            w, h = img.size
            band = max(1, int(w * 0.08))
            strips = [img.crop((0, 0, w, band)),
                      img.crop((0, h - band, w, h)),
                      img.crop((0, 0, band, h)),
                      img.crop((w - band, 0, w, h))]
            worst = max(max(px) for s in strips for px in s.getdata())
            self.assertLess(worst, 100, (rel, worst))

    def test_store_kit_files(self):
        for rel in ("store/README.md", "store/listing.md",
                    "store/privacy.html", "store/content-rating.md",
                    "store/closed-testing.md", "store/screenshots.md",
                    "store/signing.md"):
            self.assertTrue((ROOT / rel).exists(), rel)
        privacy = (ROOT / "store/privacy.html").read_text(encoding="utf-8")
        self.assertIn("不收集", privacy)
        self.assertIn("do <strong>not collect", privacy)
        listing = (ROOT / "store/listing.md").read_text(encoding="utf-8")
        self.assertIn("你的 Markdown 筆記就是字卡", listing)
        self.assertIn("Your Markdown notes are already flashcards", listing)


if __name__ == "__main__":
    unittest.main()
