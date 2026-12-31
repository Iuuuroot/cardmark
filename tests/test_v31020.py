import pathlib, re, tempfile, unittest
from unittest import mock
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31020(unittest.TestCase):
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
        entry = log[log.index("## [3.10.25]"):log.index("## [3.10.19]")]
        self.assertIn("remote-lock answer purge", entry)
        self.assertIn("遠端鎖定", entry)
        self.assertIn("Show-answer", entry)
        self.assertIn("不顯示、不晃動", entry)

    def test_mobile_purge_and_guards_present(self):
        js = read("mobile", "app.js")
        self.assertIn('hideSheet("test-report-sheet")', js)
        self.assertIn('review.innerHTML = ""', js)
        # done screen + MC feedback respect showAnswers
        self.assertIn("currentAssessmentLock().showAnswers\n          ? doneScreen.text()", js)
        for fn in ("function startToday() {\n    if (remoteAssessmentBlocked()) return;",
                   "function cycleScope(delta) {\n    if (remoteAssessmentBlocked()) return;"):
            self.assertIn(fn, js)
        self.assertIn('$("again").addEventListener("click", () => {\n    if (remoteAssessmentBlocked()) return;', js)
        self.assertIn('$("sample").addEventListener("click", () => {\n    if (assessmentBlocked()) return;', js)

    def test_desktop_guards_present(self):
        src = read("flashdrill_app.py")
        for fn in ("def _on_tag", "def _on_mode", "def _add_photo",
                   "def _add_photos", "def _paste_image"):
            at = src.index(fn)
            self.assertIn("_assessment_blocked()", src[at:at+400], fn)

    def test_backup_carries_current_qa(self):
        card = flashdrill.Card("new q", "new a")
        stats = {card.id: {"right": 3, "wrong": 1,
                           "question": "old q", "answer": "old a"}}
        backup = flashdrill.make_backup(stats, cards=[card])
        entry = backup["stats"][card.id]
        self.assertEqual(entry["question"], "new q")
        self.assertEqual(entry["answer"], "new a")

    def test_import_first_qa_card_not_eaten_as_header(self):
        cards, warnings = flashdrill.parse_import_text(
            "q\ta\t\nq2\ta2\t\n", fmt="tsv")
        self.assertEqual([c.question for c in cards], ["q", "q2"])
        cards2, _ = flashdrill.parse_import_text(
            "question,answer,vocab\nq2,a2,x\n", fmt="csv")
        self.assertEqual(cards2[0].question, "question")
        # a real header (>=3 mapped cells) still maps
        cards3, _ = flashdrill.parse_import_text(
            "question,answer,tags,hint\nq2,a2,t1,h1\n", fmt="csv")
        self.assertEqual([c.question for c in cards3], ["q2"])
        self.assertEqual(cards3[0].hint, "h1")

    def test_edit_migration_keeps_stronger_progress(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            deck = root / "a.md"
            deck.write_text("Q: q1\nA: a1\n\nQ: q2\nA: a2\n",
                            encoding="utf-8")
            state = app.AppState(stats_file=root / "stats.json")
            state.load_paths([deck])
            c1, c2 = state.cards
            state.stats[c1.id] = {"right": 50, "wrong": 5,
                                  "reps": 20}
            state.stats[c2.id] = {"right": 1, "wrong": 0,
                                  "reps": 1, "favorite": True}
            state.flush_stats()
            # edit q1/a1 into q2/a2: ids collide, stronger wins
            state.edit_card(c1, "q2", "a2", "", [])
            rec = state.stats[c2.id]
            self.assertEqual(rec["right"], 50)
            self.assertEqual(rec["wrong"], 5)
            self.assertTrue(rec.get("favorite"))

    def test_reload_flush_failure_base_is_file_not_local(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            deck = root / "a.md"
            deck.write_text("Q: q1\nA: a1\n", encoding="utf-8")
            stats_file = root / "stats.json"
            state = app.AppState(stats_file=stats_file)
            state.load_paths([deck])
            cid = state.cards[0].id
            state.stats[cid] = {"right": 1, "wrong": 0}
            state.flush_stats()
            # local progress pending, flush will fail on reload
            state.stats[cid] = {"right": 10, "wrong": 2}
            state.daily = {"2026-12-29": {"reviewed": 12}}
            state._stats_pending = True
            with mock.patch.object(
                    app.AppState, "flush_stats",
                    side_effect=OSError("disk busy")):
                state.load_paths([deck])
            # local kept, base is the file's older record
            self.assertEqual(state.stats[cid]["right"], 10)
            self.assertEqual(state._stats_base[cid]["right"], 1)
            # next real flush must not roll local back
            state.flush_stats()
            self.assertEqual(state.stats[cid]["right"], 10)
            self.assertEqual(
                state.daily["2026-12-29"]["reviewed"], 12)

    def test_icon_evidence_and_reveal_rule(self):
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        data_icons = set(re.findall(r'data-icon="([a-z]+)"', html))
        glyphs = set(re.findall(
            r'\[data-icon="([a-z]+)"\][^{]*\{[^}]*--glyph', css,
            re.S))
        self.assertEqual(len(data_icons), 28)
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
