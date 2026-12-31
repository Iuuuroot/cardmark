import pathlib, re, tempfile, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31018(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            self.assertIn("牌組封面＋今日推薦", body)
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.18]"):log.index("## [3.10.17]")]
        self.assertIn("learning-progress record is kept", entry)
        self.assertIn("學習進度紀錄保留", entry)
        self.assertIn("Only the Show-answer button", entry)
        self.assertIn("不顯示、", entry)

    def test_delete_wording_bilingual(self):
        js = read("mobile", "app.js")
        self.assertIn("學習進度紀錄會保留", js)
        self.assertIn("learning-progress record is kept", js)
        self.assertIn("learning-progress records are kept", js)
        self.assertIn("牌組與學習進度會保留", js)  # folder
        src = read("flashdrill_app.py")
        self.assertIn("學習進度紀錄會保留", src)
        self.assertIn("learning-progress record is kept", src)
        self.assertIn("learning-progress records", src)
        self.assertIn("牌組與進度保留", src)  # folder

    def test_mobile_remote_guards_and_expiry(self):
        js = read("mobile", "app.js")
        for frag in ("scope chips restart the queue",
                     "remoteLockExpiryTimer",
                     "expiresAt - Date.now() + 50"):
            self.assertIn(frag, js, frag)
        # starred/mistakes/shuffle handlers guard first
        for handler in ('$("starred-practice").addEventListener',
                        '$("mistakes-practice").addEventListener',
                        '$("shuffle").addEventListener'):
            body = js[js.index(handler):][:220]
            self.assertIn("remoteAssessmentBlocked()", body,
                          handler)
        self.assertIn(
            '$("reveal").addEventListener("click", revealAnswer);',
            js)
        self.assertNotIn('cardEl.addEventListener("click"', js)

    def test_bulk_rewrite_rechecks_before_write(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            deck = root / "a.md"
            deck.write_text("Q: q1\nA: a1\n\nQ: q2\nA: a2\n",
                            encoding="utf-8")
            state = app.AppState(
                stats_file=root / "stats.json")
            state.load_paths([deck])
            self.assertEqual(len(state.cards), 2)
            # Simulate the other instance editing between
            # planning and writing: transform runs at plan
            # time, so mutate inside transform.
            def sneaky(text, group):
                deck.write_text(
                    text + "\nQ: other\nA: edit\n",
                    encoding="utf-8")
                return flashdrill.delete_cards_from_text(
                    text, group)
            with self.assertRaises(app.BulkPartialError) as cm:
                state._bulk_rewrite(state.cards[:1], sneaky)
            self.assertEqual(cm.exception.done, 0)
            # The external edit survived, nothing deleted.
            self.assertIn("Q: other",
                          deck.read_text(encoding="utf-8"))
            self.assertIn("Q: q1",
                          deck.read_text(encoding="utf-8"))

    def test_close_keeps_window_on_failed_save(self):
        src = read("flashdrill_app.py")
        body = src[src.index("def _on_close"):]
        body = body[:body.index("\n\ndef main")]
        self.assertIn("_stats_dirty", body)
        self.assertIn("_settings_dirty", body)
        self.assertIn('self._t("save_failed")', body)
        self.assertLess(body.index("return"),
                        body.index("self.destroy()"))

    def test_icon_evidence(self):
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        data_icons = set(re.findall(r'data-icon="([a-z]+)"', html))
        glyphs = set(re.findall(
            r'\[data-icon="([a-z]+)"\][^{]*\{[^}]*--glyph', css,
            re.S))
        self.assertEqual(len(data_icons), 30)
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

if __name__ == "__main__":
    unittest.main()
