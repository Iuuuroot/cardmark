import json, pathlib, re, struct, tempfile, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")
def png_size(p):
    data = ROOT.joinpath(*p).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])

class V31015(unittest.TestCase):
    def test_version_global(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile", "app.js"))

    def test_ios_pwa_gaps(self):
        html = read("mobile", "index.html")
        self.assertIn('apple-touch-icon" sizes="180x180" '
                      'href="icon-180.png"', html)
        self.assertIn('name="apple-mobile-web-app-capable" '
                      'content="yes"', html)
        self.assertIn("apple-mobile-web-app-status-bar-style", html)
        self.assertIn("apple-mobile-web-app-title", html)
        self.assertEqual(png_size(("mobile", "icon-180.png")),
                         (180, 180))
        self.assertEqual(
            png_size(("mobile", "icon-maskable-512.png")),
            (512, 512))
        manifest = json.loads(read("mobile", "manifest.json"))
        purposes = {i["purpose"] for i in manifest["icons"]}
        self.assertIn("maskable", purposes)
        sw = read("mobile", "sw.js")
        self.assertIn("icon-180.png", sw)
        self.assertIn("icon-maskable-512.png", sw)

    def test_empty_backup_overwrite_blocked(self):
        cur_stats = {"x": {"right": 1, "wrong": 0}}
        with self.assertRaises(ValueError):
            flashdrill.merge_backup(
                cur_stats, {}, {"stats": {}, "daily": {}},
                mode="overwrite")
        stats, daily, _ = flashdrill.merge_backup(
            {}, {}, {"stats": {}, "daily": {}}, mode="overwrite")
        self.assertEqual((stats, daily), ({}, {}))
        js = read("mobile", "app.js")
        self.assertIn("backup is empty; overwrite blocked", js)

    def test_settings_corrupt_backed_up(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "settings.json"
            path.write_text("{broken", encoding="utf-8")
            self.assertEqual(app.load_settings(path), {})
            backups = list(pathlib.Path(d).glob(
                "settings.json.corrupt-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(
                backups[0].read_text(encoding="utf-8"), "{broken")
            app.save_settings({"theme": "night"}, path)
            self.assertIn("night", path.read_text(encoding="utf-8"))
            self.assertTrue(backups[0].exists())

    def test_decode_and_header_and_long_names(self):
        big5 = "題目,答案\n台灣,玉山\n".encode("cp950")
        self.assertIn("玉山", flashdrill.decode_text_bytes(big5))
        utf16 = "q,a\nx,y\n".encode("utf-16")
        self.assertIn("x,y", flashdrill.decode_text_bytes(utf16))
        cards, _ = flashdrill.parse_import_text(
            "question,answer\nhello,world\n", fmt="csv")
        self.assertEqual([c.question for c in cards],
                         ["question", "hello"])
        cards, _ = flashdrill.parse_import_text(
            "question,answer,tags\nhello,world,\n", fmt="csv")
        self.assertEqual([c.question for c in cards], ["hello"])
        stem = flashdrill.safe_stem_bytes("台" * 120)
        self.assertLessEqual(len(stem.encode("utf-8")), 180)
        self.assertLessEqual(
            len(app.photo_asset_name("x" * 240 + ".jpg")
                .encode("utf-8")), 120)

    def test_desktop_lock_reverse_mc_materialize(self):
        src = read("flashdrill_app.py")
        self.assertIn("def _assessment_active", src)
        self.assertGreaterEqual(
            src.count("self._assessment_active()"), 5)
        self.assertIn("direction is locked once a round starts",
                      src)
        self.assertIn("def _flush_mc_pending", src)
        self.assertGreaterEqual(
            src.count("self._flush_mc_pending()"), 3)
        self.assertIn("Only the edited built-in is replaced", src)
        self.assertIn("never let an export overwrite", src)
        self.assertIn("validate every source before writing",
                      src)

    def test_mobile_backup_lock_sync_persist(self):
        js = read("mobile", "app.js")
        self.assertIn("blocks_best", js)
        self.assertIn("match_best", js)
        self.assertIn("ASSESSMENT_LOCK_TTL_MS = 90000", js)
        self.assertIn("local-only decks", js)
        self.assertIn("function flushSaveChecked()", js)
        self.assertGreaterEqual(js.count("flushSaveChecked()"), 3)
        self.assertIn('["q", "a", "tags", "hint", "ignore"].includes(h)', js)

    def test_icon_evidence_and_workflow_notes(self):
        self.assertEqual(len(app.ICONS), 56)
        self.assertEqual(len(app.CONTROL_ICONS), 86)
        self.assertEqual(len(app.BADGE_ICONS), 12)
        for glyph in list(app.CONTROL_ICONS.values()) + \
                list(app.BADGE_ICONS.values()):
            self.assertIn(glyph, app.ICONS)
        js = read("mobile", "app.js")
        m = re.search(r"const SVG_ICON_PATHS = \{(.*?)\n\};",
                      js, re.S)
        names = re.findall(r"^\s{2}(\w+):", m.group(1), re.M)
        self.assertEqual(len(names), 34, names)
        icons = re.findall(r'data-icon="([^"]+)"',
                           read("mobile", "index.html"))
        self.assertEqual(len(set(icons)), 28)
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            first = body.split("- **v", 1)[1].split("\n")[0]
            self.assertIn("牌組封面＋今日推薦", first, wf)

    def test_changelog_honest_and_reveal_rule(self):
        head = read("CHANGELOG.md").split("## [3.10.14]")[0]
        self.assertIn("## [3.10.25]", head)
        self.assertIn("hit-test", head)
        self.assertIn("AAB", head)
        self.assertIn("Only the Show-answer button", head)
        self.assertIn("只有「顯示答案」", head)

if __name__ == "__main__":
    unittest.main()
