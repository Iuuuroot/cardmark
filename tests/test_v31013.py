import ast, json, os, pathlib, re, tempfile, threading, time
import unittest
from unittest import mock
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31013(unittest.TestCase):
    def test_version_and_notes_trimmed(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile/app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            self.assertIn("CHANGELOG.md", body)
            first = body.split("- **v", 1)[1].split("\n")[0]
            self.assertIn("牌組封面＋今日推薦", first)

    def _two_decks(self, d):
        a = d / "a.md"; b = d / "b.md"
        a.write_text("# A\n\nQ: q1\nA: a1\n\nQ: q2\nA: a2\n",
                     encoding="utf-8")
        b.write_text("# B\n\nQ: q3\nA: a3\n", encoding="utf-8")
        st = app.AppState(stats_file=d / "stats.json")
        st.load_paths([a, b])
        return st, a, b

    def test_bulk_delete_preflight_nothing_changed(self):
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            st, a, b = self._two_decks(d)
            b.write_bytes(b"# B\n\nQ: \xff\xfe\nA: x\n")
            with self.assertRaises((OSError, ValueError)):
                st.delete_cards(st.cards)
            self.assertIn("q1", a.read_text(encoding="utf-8"))

    def test_bulk_delete_partial_reports_and_reloads(self):
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            st, a, b = self._two_decks(d)
            real = app.atomic_write_text
            calls = {"n": 0}
            def flaky(path, text, **kw):
                calls["n"] += 1
                if calls["n"] == 2:
                    raise OSError("disk full")
                return real(path, text, **kw)
            with mock.patch.object(app, "atomic_write_text", flaky):
                with self.assertRaises(app.BulkPartialError) as ctx:
                    st.delete_cards(st.cards)
            self.assertEqual(ctx.exception.done, 2)
            self.assertEqual(ctx.exception.total, 3)
            # reloaded: only the surviving deck's card remains
            self.assertEqual([c.question for c in st.cards], ["q3"])

    def test_corrupt_backup_exclusive_atomic(self):
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            sf = d / "stats.json"
            sf.write_bytes(b"{corrupt")
            stamp = time.strftime("%Y%m%d%H%M%S")
            victim = d / "victim.txt"
            link = d / f"stats.json.corrupt-{stamp}"
            try:
                os.symlink(victim, link)
            except (OSError, NotImplementedError):
                self.skipTest("no symlink")
            self.assertTrue(
                flashdrill._backup_corrupt_stats(sf, b"{corrupt"))
            self.assertFalse(victim.exists())  # link never followed
            backups = [p for p in d.glob("stats.json.corrupt-*")
                       if not p.is_symlink()]
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), b"{corrupt")
            # identical backup is reused, not duplicated
            self.assertTrue(
                flashdrill._backup_corrupt_stats(sf, b"{corrupt"))
            self.assertEqual(len([p for p in
                d.glob("stats.json.corrupt-*")
                if not p.is_symlink()]), 1)

    def test_save_stats_stops_when_backup_fails(self):
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            sf = d / "stats.json"
            sf.write_bytes(b"{corrupt")
            with mock.patch.object(
                    flashdrill, "_backup_corrupt_stats",
                    return_value=False):
                with self.assertRaises(OSError):
                    flashdrill.save_stats({}, sf, daily={})
            self.assertEqual(sf.read_bytes(), b"{corrupt")

    def test_tts_no_overlap_and_error_surfaces(self):
        started = []
        release = threading.Event()
        def runner(argv, **kw):
            started.append(argv)
            release.wait(2)
            return type("R", (), {"returncode": 0})()
        self.assertTrue(app.speak_text("hello", runner=runner))
        time.sleep(0.05)
        errors = []
        def failing(argv, **kw):
            return type("R", (), {"returncode": 3})()
        self.assertTrue(app.speak_text(
            "world", runner=failing,
            on_error=lambda: errors.append(1)))
        release.set()
        time.sleep(0.2)
        self.assertEqual(errors, [1])
        # superseded reading's failure stays silent
        errors.clear()
        slow = threading.Event()
        def slow_fail(argv, **kw):
            slow.wait(2)
            return type("R", (), {"returncode": 3})()
        app.speak_text("first", runner=slow_fail,
                       on_error=lambda: errors.append(1))
        time.sleep(0.05)
        app.speak_text("second", runner=failing,
                       on_error=lambda: errors.append(2))
        slow.set()
        time.sleep(0.2)
        self.assertEqual(errors, [2])

    def test_icon_evidence_locked(self):
        # desktop: literal + dynamic CONTROL keys, badge ids
        src = read("flashdrill_app.py")
        tree = ast.parse(src)
        literal = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Subscript) and \
                    isinstance(node.value, ast.Name) and \
                    node.value.id == "CONTROL_ICONS" and \
                    isinstance(node.slice, ast.Constant):
                literal.add(node.slice.value)
        self.assertTrue(literal)
        self.assertLessEqual(literal, set(app.CONTROL_ICONS))
        for mode in app.MODES:
            self.assertIn(f"mode_{mode}", app.CONTROL_ICONS)
        core_ids = {b["id"] for b in
                    flashdrill.achievement_badges([], {}, {})}
        self.assertEqual(set(app.BADGE_ICONS), core_ids)
        for name in list(app.CONTROL_ICONS.values()) + \
                list(app.BADGE_ICONS.values()):
            self.assertIn(name, app.ICONS)
        # mobile: JS registry 26, More data-icon 19 all in CSS
        js = read("mobile/app.js")
        registry = re.search(
            r"const SVG_ICON_PATHS = \{(.*?)\n\};", js, re.S).group(1)
        names = re.findall(r"^  (\w+):", registry, re.M)
        self.assertEqual(len(names), 34)
        html = read("mobile/index.html")
        icons = re.findall(r'data-icon="([^"]+)"', html)
        self.assertEqual(len(icons), 30)
        self.assertEqual(len(set(icons)), 30)
        css = read("mobile/style.css")
        for icon in set(icons):
            self.assertIn(f'data-icon="{icon}"', css)

    def test_mobile_guards_present(self):
        js = read("mobile/app.js")
        # async import re-checks + cross-tab lock + session seed
        self.assertIn("ASSESSMENT_KEY", js)
        self.assertIn("publishAssessmentLock", js)
        self.assertIn("lastPersistedCore = [restored.deckId", js)
        self.assertIn("radioGroupTarget", js)
        self.assertGreaterEqual(js.count("assessmentBlocked()"), 20)
        # only the Show-answer button reveals (rule kept)
        self.assertIn("only the Show-answer button reveals",
                      read("CHANGELOG.md"))

if __name__ == "__main__":
    unittest.main()
