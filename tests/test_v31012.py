import json, math, os, pathlib, tempfile, unittest
from unittest import mock
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31012(unittest.TestCase):
    def test_version(self):
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile/sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile/app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            first = read(".github", "workflows", wf).split("- **v", 1)[1]
            self.assertTrue(first.startswith(_V), wf)
            self.assertIn("牌組封面＋今日推薦", first.split("\n")[0])

    def test_debounce_reload_keeps_progress(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); deck = d / "a.md"
            deck.write_text("# A\n\nQ: q\nA: a\n", encoding="utf-8")
            st = app.AppState(stats_file=d / "stats.json")
            st.load_paths([deck])
            st.deferred_save = lambda: None  # debounce: not on disk
            cid = st.cards[0].id
            st.stats[cid] = {"right": 1, "wrong": 0}
            st.daily["2026-12-28"] = {"reviewed": 1, "correct": 1}
            st.save_stats()
            self.assertTrue(st._stats_pending)
            st.load_paths([deck])  # reload inside debounce window
            self.assertEqual(st.stats[cid]["right"], 1)
            self.assertEqual(st.daily["2026-12-28"]["reviewed"], 1)
            on_disk = json.loads((d / "stats.json").read_text("utf-8"))
            self.assertEqual(on_disk["cards"][cid]["right"], 1)

    def test_flush_via_core_backs_up_corrupt(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); sf = d / "stats.json"
            sf.write_text('{"version":99,"cards":{},"daily":{}}',
                          encoding="utf-8")
            st = app.AppState(stats_file=sf)
            st.stats = {"x": {"right": float("nan")}}
            st.flush_stats()  # cleans instead of allow_nan failure
            self.assertTrue(list(d.glob("stats.json.corrupt-*")))
            json.loads(sf.read_text("utf-8"))

    def test_import_zero_cards_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d); bad = d / "bad.csv"
            bad.write_text("onlyone\n", encoding="utf-8")
            st = app.AppState(stats_file=d / "stats.json")
            with mock.patch.object(app, "app_data_dir", return_value=d):
                _, imported, _ = st.import_file(bad)
                _, imported2, _ = st.import_file(bad)
            self.assertEqual(imported, []); self.assertEqual(imported2, [])
            self.assertFalse((d / "decks" / "imported" / "bad.md").exists())
            self.assertFalse((d / "decks" / "imported" / "bad-2.md").exists())

    def test_import_dangling_symlink_target_taken(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            imp = d / "decks" / "imported"; imp.mkdir(parents=True)
            outside = d / "outside.md"
            try:
                os.symlink(outside, imp / "x.md")
            except (OSError, NotImplementedError):
                self.skipTest("no symlink")
            src = d / "x.csv"; src.write_text("question,answer\nq1,a1\n", encoding="utf-8")
            st = app.AppState(stats_file=d / "stats.json")
            with mock.patch.object(app, "app_data_dir", return_value=d):
                target, imported, _ = st.import_file(src)
            self.assertTrue(imported)
            self.assertFalse(outside.exists())
            self.assertEqual(target.name, "x-2.md")

    def test_badge_vector_icons_and_fallback(self):
        self.assertEqual(len(app.BADGE_ICONS), 12)
        for name in app.BADGE_ICONS.values():
            self.assertIn(name, app.ICONS)
        # unknown icon falls back to bulb primitives, no KeyError
        self.assertEqual(app.scaled_icon_primitives("nope", 24, 1.0),
                         app.scaled_icon_primitives("bulb", 24, 1.0))
        self.assertNotIn('text=badge["icon"]', read("flashdrill_app.py"))

    def test_leading_emoji_stripper(self):
        f = app.without_leading_emoji
        self.assertEqual(f("☕ rest"), "rest")
        self.assertEqual(f("⚠ folder"), "folder")
        self.assertEqual(f("✗ wrong"), "wrong")
        self.assertEqual(f("𠀀abc"), "𠀀abc")  # astral CJK kept
        self.assertEqual(f("🎉 hi"), "hi")

    def test_animator_junk_settles(self):
        a = app.Animation(0, 100, math.inf, lambda t: t, 0.0)
        self.assertTrue(a.done_at(0.0)); self.assertEqual(a.value_at(0), 100)
        sp = app.Spring(0, 100, stiffness=math.nan, damping=math.inf,
                        mass=0)
        for _ in range(600): sp.step(1 / 60)
        self.assertTrue(math.isfinite(sp.value))
        self.assertTrue(sp.settled(1.0, 1.0))

    def test_printable_hint_plain(self):
        html = flashdrill.printable_html(
            [flashdrill.Card(question="q", answer="a", hint="h")])
        self.assertNotIn("💡", html); self.assertIn("提示 / Hint", html)

    def test_backup_restore_present_keys_only(self):
        src = read("flashdrill_app.py")
        self.assertIn('"daily_goal", "scheduler_algorithm"', src)
        self.assertIn("if key in present and key in settings", src)
        self.assertIn("theme_changed", src)

    def test_mobile_sync_esc_haptics_overflow(self):
        js = read("mobile/app.js"); css = read("mobile/style.css")
        self.assertIn("mergePendingProgress(state, healed, base)", js)
        self.assertIn("hadPendingWrite", js)
        self.assertIn("sheetFocusStack.length - 1", js)
        self.assertIn('closest("#haptics-toggle")', js)
        self.assertIn(".sheet-actions .pill{flex:1 1 0;min-width:0", css)
        self.assertIn('practiceKind !== "normal" || exam || mcCurrent', js)
        self.assertIn("pendingExamAnswer", js)
        # v3.10.384 superseded the delete: q/a stay for orphan
        # reconnect; makeBackup refreshes matched faces instead.
        self.assertIn("entry.question && entry.answer", js)
        self.assertIn("shareFieldText(shareScalar(question", js)
        self.assertIn('icon: "cards"', js)
        self.assertIn("#haptics-toggle::after{content:none}", css)

    def test_only_reveal_and_changelog(self):
        self.assertIn('id="reveal"', read("mobile/index.html"))
        head = read("CHANGELOG.md").split("## [3.10.11]")[0]
        self.assertIn("## [3.10.12]", head)
        for owed in ("hit-test", "AAB", "真機"):
            self.assertIn(owed, head)
        self.assertIn("顯示答案", head)

if __name__ == "__main__":
    unittest.main()
