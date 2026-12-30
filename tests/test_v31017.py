import json, os, pathlib, re, tempfile, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31017(unittest.TestCase):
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

    def test_changelog_alignment(self):
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.17]"):log.index("## [3.10.16]")]
        self.assertIn("Learn/MC", entry)
        self.assertIn("逐欄三方", entry)
        self.assertIn("Only the Show-answer button", entry)
        self.assertIn("不顯示、", entry)
        # v3.10.15 import scope aligned EN/ZH
        self.assertIn("CSV／Markdown／", log)
        self.assertIn("Quizlet／分享包匯入與備份還原", log)
        self.assertIn("徽章保留朗讀名稱／詳細資訊", log)

    def test_gbk_decode(self):
        gbk = "学习中文,汉语拼音,问题,答案".encode("gbk")
        text, warning = flashdrill.decode_text_bytes_with_info(gbk)
        self.assertEqual(text, "学习中文,汉语拼音,问题,答案")
        self.assertEqual(warning, "gbk")
        big5 = "學習中文,漢語拼音,問題,答案".encode("cp950")
        text, warning = flashdrill.decode_text_bytes_with_info(big5)
        self.assertEqual(text, "學習中文,漢語拼音,問題,答案")
        self.assertIsNone(warning)
        text, warning = flashdrill.decode_text_bytes_with_info(
            "中文,測試".encode("cp950"))
        self.assertEqual(warning, "ambiguous-big5-gbk")

    def test_merge_stats_external(self):
        base = {"a": {"right": 1, "wrong": 0}}
        local = {"a": {"right": 5, "wrong": 0}}
        file_ = {"a": {"right": 1, "wrong": 0},
                 "b": {"right": 2, "wrong": 1}}
        stats, daily = flashdrill.merge_stats_external(
            local, {"2026-12-29": {"reviewed": 3}},
            file_, {"2026-12-29": {"reviewed": 9},
                    "2026-12-28": {"reviewed": 4}},
            base, {"2026-12-29": {"reviewed": 3}})
        self.assertEqual(stats["a"]["right"], 5)
        self.assertEqual(stats["b"]["right"], 2)
        self.assertEqual(daily["2026-12-29"]["reviewed"], 9)
        self.assertEqual(daily["2026-12-28"]["reviewed"], 4)

    def test_merge_settings_external(self):
        merged = flashdrill.merge_settings_external(
            {"theme": "night", "lang": "zh"},
            {"theme": "light", "lang": "en", "future_key": 1},
            {"theme": "light", "lang": "zh"})
        self.assertEqual(merged["theme"], "night")   # local change
        self.assertEqual(merged["lang"], "en")       # external kept
        self.assertEqual(merged["future_key"], 1)    # unknown kept

    def test_save_settings_external_merge(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "settings.json"
            path.write_text(json.dumps(
                {"theme": "light", "language": "en",
                 "future_key": 7}), encoding="utf-8")
            app.save_settings(
                {"theme": "night", "language": "zh"}, path,
                base={"theme": "light", "language": "zh"})
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["theme"], "night")
            self.assertEqual(saved["language"], "en")
            self.assertEqual(saved["future_key"], 7)

    def test_collect_hardlink_and_loop(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            deck = root / "a.md"
            deck.write_text("Q: q\nA: a\n", encoding="utf-8")
            try:
                os.link(deck, root / "b.md")
            except OSError:
                self.skipTest("hardlinks unavailable")
            files, missing = flashdrill.collect_deck_files([root])
            self.assertEqual(len(files), 1)
            self.assertEqual(missing, [])
        src = read("flashdrill.py")
        self.assertIn("except (OSError, RuntimeError)", src)

    def test_export_fail_closed_wiring(self):
        src = read("flashdrill_app.py")
        body = src[src.index("def _write_export"):]
        body = body[:body.index("\n    def ", 10)]
        self.assertIn("fail CLOSED", body)
        self.assertNotIn("except Exception:\n            pass", body)
        self.assertIn("_resolve_write_target", body)
        self.assertIn("atomic_write_text(target", body)

    def test_mobile_lock_and_form_wiring(self):
        js = read("mobile", "app.js")
        for needle in ('s.learn ? "learn"', '"learn", "mc"',
                       "editingFolderBase", "planBase",
                       "coverEditing.base", "changedElsewhere",
                       '"add", "browser"'):
            self.assertIn(needle, js, needle)
        self.assertIn(
            '$("reveal").addEventListener("click", revealAnswer);',
            js)
        self.assertNotIn('cardEl.addEventListener("click"', js)

    def test_icon_evidence(self):
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        data_icons = set(re.findall(r'data-icon="([a-z]+)"', html))
        glyphs = set(re.findall(
            r'\[data-icon="([a-z]+)"\][^{]*\{[^}]*--glyph', css,
            re.S))
        self.assertEqual(len(data_icons), 26)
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
