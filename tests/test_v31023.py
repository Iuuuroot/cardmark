import pathlib, re, tempfile, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31023(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"',
                      read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            self.assertIn("牌組封面＋今日推薦", body)
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.25]"):
                    log.index("## [3.10.22]")]
        self.assertIn("per-tab", entry)
        self.assertIn("回滾", entry)
        self.assertIn("Show-answer", entry)
        self.assertIn("不顯示、不晃動", entry)

    def test_prefixes_plain_text(self):
        for lang in ("zh", "en"):
            for key, value in app.STRINGS[lang].items():
                if key.startswith("reminder_"):
                    self.assertTrue(value[0].isascii() or
                                    ord(value[0]) > 0x2fff,
                                    (lang, key, value))
                    self.assertNotIn(value[0],
                                     "🔥📅⏰🎓🌱☕")
        js = read("mobile", "app.js")
        for key in ("examLocked", "gameLocked", "goalReached",
                    "shuffleOn"):
            for m in re.finditer(key + r': "([^"]*)"', js):
                self.assertNotIn(m.group(1)[0], "🔒🎉🔀", key)

    def test_mobile_source_guards(self):
        js = read("mobile", "app.js")
        self.assertIn("OWN_ASSESSMENT_KEY", js)
        self.assertIn("pickRemoteAssessmentLock(records", js)
        self.assertIn("rollbackState(snapshot)", js)
        self.assertIn("removeOneCard(deck.cards, deleteId)", js)
        self.assertIn("healDropped", js)
        self.assertIn("dropped_cards", js)
        self.assertIn('t("shareDropped"', js)

    def test_settings_written_base_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "settings.json"
            path.write_text('{"theme": "night"}',
                            encoding="utf-8")
            written = app.save_settings(
                {"theme": "light", "daily_goal": 5}, path,
                base={"theme": "light"})
            # external night kept (local untouched), returned
            self.assertEqual(written["theme"], "night")
            self.assertEqual(written["daily_goal"], 5)
            # explicit local change against written base wins
            written2 = app.save_settings(
                {"theme": "light", "daily_goal": 5}, path,
                base=written)
            self.assertEqual(written2["theme"], "light")
            # permission-style OSError propagates, no overwrite
            orig = pathlib.Path.read_bytes
            def boom(self):
                raise PermissionError("locked")
            pathlib.Path.read_bytes = boom
            try:
                with self.assertRaises(PermissionError):
                    app.save_settings({"theme": "night"}, path)
            finally:
                pathlib.Path.read_bytes = orig
            self.assertIn('"light"',
                          path.read_text(encoding="utf-8"))

    def test_csv_preview_snapshot(self):
        # preview dict carries the full snapshot; confirm
        # path uses import_previewed, never re-reads the file
        src = read("flashdrill_app.py")
        self.assertIn("import_previewed(preview)", src)
        self.assertIn('preview["_imported"]', src)

    def test_icon_evidence_and_reveal_rule(self):
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        data_icons = set(re.findall(r'data-icon="([a-z]+)"', html))
        glyphs = set(re.findall(
            r'\[data-icon="([a-z]+)"\][^{]*\{[^}]*--glyph', css,
            re.S))
        self.assertEqual(len(data_icons), 27)
        self.assertEqual(data_icons, glyphs)
        js = read("mobile", "app.js")
        registry = re.search(
            r"SVG_ICON_PATHS = \{(.*?)\n\};", js, re.S).group(1)
        names = re.findall(r"^\s{2}(\w+):", registry, re.M)
        self.assertEqual(len(names), 34)
        for name in app.CONTROL_ICONS.values():
            self.assertIn(name, app.ICONS)
        for name in app.BADGE_ICONS.values():
            self.assertIn(name, app.ICONS)
        self.assertEqual(len(app.ICONS), 56)
        self.assertIn(
            '$("reveal").addEventListener("click", revealAnswer);',
            js)
        self.assertNotIn('cardEl.addEventListener("click"', js)

if __name__ == "__main__":
    unittest.main()
