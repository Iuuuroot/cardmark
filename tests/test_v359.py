"""v3.5.9: starred-only practice, offline/PWA, mode sheet, bug sweep."""
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

import flashdrill
import flashdrill_app as app
from flashdrill import Card

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 27)


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class StarredCoreTests(unittest.TestCase):
    def setUp(self):
        self.cards = [Card(f"題目{i}", f"answer{i}")
                      for i in range(6)]
        self.stats = {
            self.cards[1].id: {"favorite": True},
            self.cards[4].id: {"favorite": True, "right": 3,
                               "wrong": 0, "reps": 2},
            self.cards[0].id: {"right": 0, "wrong": 5, "reps": 0},
        }

    def test_starred_cards_order_dedupe_empty_junk(self):
        got = flashdrill.starred_cards(
            self.cards + [self.cards[1]], self.stats)
        self.assertEqual([c.question for c in got],
                         ["題目1", "題目4"])
        self.assertEqual(flashdrill.starred_cards([], {}), [])
        self.assertEqual(
            flashdrill.starred_cards(self.cards, {}), [])
        junk = {self.cards[0].id: None, self.cards[1].id: "x"}
        self.assertEqual(
            flashdrill.starred_cards(self.cards, junk), [])

    def test_starred_summary(self):
        summary = flashdrill.starred_summary(
            self.cards + [self.cards[1]], self.stats)
        self.assertEqual(summary["total"], 6)
        self.assertEqual(summary["starred"], 2)
        self.assertAlmostEqual(summary["fraction"], 2 / 6)
        self.assertEqual(
            flashdrill.starred_summary([], {}),
            {"total": 0, "starred": 0, "fraction": 0.0})

    def test_practice_scope_every_scope(self):
        scope = flashdrill.practice_scope_cards
        self.assertEqual(len(scope(self.cards, self.stats, "all")), 6)
        self.assertEqual(
            [c.question for c in scope(
                self.cards, self.stats, "favorites")],
            ["題目1", "題目4"])
        self.assertEqual(
            [c.question for c in scope(
                self.cards, self.stats, "missed")], ["題目0"])
        self.assertEqual(
            [c.question for c in scope(
                self.cards, self.stats, "leeches")], ["題目0"])
        # Unknown / missing scope heals to "all" (never crashes).
        for bad in (None, "", "bogus", 42):
            self.assertEqual(
                len(scope(self.cards, self.stats, bad)), 6)
        # Empty scope stays empty: no whole-deck fallback.
        self.assertEqual(scope(self.cards, {}, "favorites"), [])
        self.assertEqual(scope([], self.stats, "favorites"), [])

    def test_one_starred_card_can_start_modes(self):
        one = flashdrill.starred_cards(self.cards, self.stats)[:1]
        # Learn: round is the starred card, distractors from deck.
        round_cards = flashdrill.learn_queue(one, self.stats)
        self.assertEqual(len(round_cards), 1)
        session = flashdrill.LearnSession(
            round_cards, pool=self.cards)
        self.assertIsNotNone(session.question())
        # Write/Spell/Test/Blocks accept the single starred card.
        self.assertEqual(len(flashdrill.typed_queue(
            one, self.stats, mode="write")), 1)
        paper = flashdrill.build_test_paper(
            one, count=5, kinds=list(flashdrill.TEST_KINDS),
            pool=self.cards)
        self.assertTrue(paper)
        self.assertTrue(all(
            item["card"].id == one[0].id for item in paper))
        self.assertEqual(
            len(flashdrill.BlocksGame(one).pool), 1)
        # Match honestly needs 2+ pairs.
        self.assertLess(flashdrill.MatchGame(one).pairs, 2)

    def test_long_and_image_starred_cards(self):
        long_card = Card("長" * 200, "答" * 200)
        image = Card("![x](assets/a.png)", "![y](assets/b.png)")
        cards = [long_card, image] + self.cards[:2]
        stats = {c.id: {"favorite": True} for c in cards}
        starred = flashdrill.starred_cards(cards, stats)
        self.assertEqual(len(starred), 4)  # listed for normal mode
        # Typed/Blocks/Match exclude unsuitable cards, keep rest.
        typed = flashdrill.typed_queue(
            starred, stats, mode="write")
        self.assertEqual(
            {c.question for c in typed}, {"題目0", "題目1"})
        self.assertEqual(
            len(flashdrill.BlocksGame(starred).pool), 2)
        self.assertEqual(flashdrill.MatchGame(starred).pairs, 2)


class BugSweepTests(unittest.TestCase):
    """Boundary regressions fixed in v3.5.9 (each failed before)."""

    def test_junk_stats_never_crash(self):
        cards = [Card("q", "a"), Card("q2", "a2")]
        junk = {cards[0].id: {"right": "junk", "wrong": None,
                              "interval": "x", "ease": "y"},
                cards[1].id: None}
        dash = flashdrill.dashboard_stats(cards, junk)
        self.assertEqual((dash["right"], dash["wrong"]), (0, 0))
        self.assertIn("Favourites:", flashdrill.stats_report(
            cards, junk))
        self.assertFalse(flashdrill.is_leech({"wrong": "x"}))
        self.assertIsNone(flashdrill.card_accuracy({"right": "x"}))
        self.assertTrue(flashdrill.is_due("junk"))
        self.assertEqual(flashdrill.filter_cards(
            cards, junk, missed_only=True), [])
        self.assertEqual(flashdrill.filter_cards(
            cards, junk, favorites_only=True), [])

    def test_mobile_scope_buttons_cannot_reset_scope(self):
        js = read("mobile", "app.js")
        # Only scope chips carry the generic handler now.
        self.assertIn('querySelectorAll(".mode.scope[data-mode]")',
                      js)
        self.assertNotIn('querySelectorAll(".mode")', js)
        self.assertIn("state.mode = cleanScope(raw.mode)", js)
        self.assertIn("cleanScope(b.dataset.mode)", js)

    def test_mobile_empty_scope_no_fallback(self):
        js = read("mobile", "app.js")
        self.assertNotIn("cards.length ? cards : state.cards", js)
        self.assertNotIn(
            "if (!cards.length) cards = state.cards.slice()", js)
        for token in ("function practiceCards()",
                      "learnQueue(practiceCards()",
                      "typedQueue(practiceCards()",
                      "createMatchGame(practiceCards()",
                      "createBlocksGame(practiceCards()",
                      "scopeEmptyToast()"):
            self.assertIn(token, js)

    def test_mobile_stale_again_handler_reset(self):
        js = read("mobile", "app.js")
        self.assertIn("function resetAgain()", js)
        start = js.split("function start(jumpTo, keepKind, cardsOverride) {", 1)[1]
        self.assertIn("resetAgain();", start.split("}", 1)[0] +
                      start[:200])

    def test_desktop_empty_scope_no_fallback(self):
        src = read("flashdrill_app.py")
        self.assertNotIn(
            "return cards if cards else list(self.state.cards)",
            src)
        self.assertNotIn("cards = list(self.state.cards)", src)
        for token in ("def _practice_cards(self)",
                      "def _start_starred(self)",
                      "self.btn_starred",
                      "learn_queue(\n            "
                      "self._practice_cards()",
                      "typed_queue(\n            "
                      "self._practice_cards()",
                      "BlocksGame(self._practice_cards()",
                      "MatchGame(self._practice_cards()"):
            self.assertIn(token, src)

    def test_appstate_starred_and_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = app.AppState(
                stats_file=Path(tmp) / "stats.json")
            state.cards = [Card(f"q{i}", f"a{i}")
                           for i in range(4)]
            state.stats = {
                state.cards[2].id: {"favorite": True},
                state.cards[0].id: {"right": "junk"}}
            self.assertEqual(
                [c.question for c in state.starred_cards()],
                ["q2"])
            self.assertEqual(state.starred_summary()["starred"], 1)
            self.assertEqual(
                [c.question for c in state.practice_cards(
                    "favorites")], ["q2"])
            self.assertEqual(
                state.practice_cards("missed"), [])
            # Junk stats survive the statistics page data path.
            self.assertEqual(state.statistics()["right"], 0)

    def test_empty_and_single_card_boundaries(self):
        self.assertEqual(flashdrill.learn_queue([], {}), [])
        self.assertEqual(
            flashdrill.typed_queue([], {}, mode="spell"), [])
        self.assertEqual(flashdrill.BlocksGame([]).pool, [])
        self.assertEqual(flashdrill.MatchGame([]).pairs, 0)
        self.assertEqual(flashdrill.build_test_paper(
            [], count=5, kinds=list(flashdrill.TEST_KINDS),
            pool=[]), [])
        one = [Card("only", "one")]
        self.assertIsNone(
            flashdrill.make_multiple_choice(one[0], one))
        exam = flashdrill.ExamSession([], minutes=1)
        self.assertEqual(exam.finish()["total"], 0)


class OfflinePwaTests(unittest.TestCase):
    def shell_list(self, text, marker):
        block = text.split(marker, 1)[1].split("]", 1)[0]
        return re.findall(r'"([^"]+)"', block)

    def test_precache_covers_every_static_asset(self):
        sw = read("mobile", "sw.js")
        js = read("mobile", "app.js")
        shell = self.shell_list(sw, "const SHELL = [")
        offline = self.shell_list(js, "const OFFLINE_SHELL = [")
        self.assertEqual(shell, offline)
        mobile = ROOT / "mobile"
        on_disk = {
            p.relative_to(mobile).as_posix()
            for p in mobile.rglob("*") if p.is_file()}
        # Everything except the worker itself must be precached.
        self.assertEqual(set(shell) - {"./"},
                         on_disk - {"sw.js"})
        for entry in shell:
            if entry != "./":
                self.assertTrue((mobile / entry).is_file(), entry)
        for needed in ("fonts/jf-openhuninn-2.1.woff2",
                       "icon-192.png", "icon-512.png", "icon.svg",
                       "manifest.json", "index.html", "app.js",
                       "style.css"):
            self.assertIn(needed, shell)

    def test_service_worker_hardening(self):
        sw = read("mobile", "sw.js")
        self.assertIn('const CACHE = "cardmark-v3.10.11"', sw)
        self.assertNotIn(".addAll(", sw)  # per-asset precache
        # v3.9.1: precache bypasses the HTTP cache
        self.assertIn('new Request(url, { cache: "reload" })', sw)
        self.assertIn("url.origin !== self.location.origin", sw)
        self.assertIn("res.ok", sw)
        self.assertIn('e.request.mode === "navigate"', sw)
        self.assertIn("Response.error()", sw)
        self.assertIn("ignoreSearch: true", sw)

    def test_offline_and_update_toasts_wired(self):
        js = read("mobile", "app.js")
        html = read("mobile", "index.html")
        self.assertIn('id="offline-bar"', html)
        for token in ('addEventListener("offline"',
                      'addEventListener("online"',
                      '"controllerchange"',
                      '"updatefound"',
                      't("offlineNow")', 't("onlineBack")',
                      't("offlineReady")', 't("updateReady")',
                      "refreshOfflineBar()"):
            self.assertIn(token, js)
        for text in ("目前離線", "已回到線上", "已可離線使用",
                     "有新版本可用", "You are offline",
                     "Back online", "Ready to use offline",
                     "A new version is ready"):
            self.assertIn(text, js)


class ModeSheetUiTests(unittest.TestCase):
    def test_mode_sheet_structure(self):
        html = read("mobile", "index.html")
        self.assertIn('id="modes-open"', html)
        self.assertIn('id="mode-sheet"', html)
        self.assertIn('id="starred-practice"', html)
        self.assertIn('id="starred-count"', html)
        # 6 scope chips since v3.6.1 added the mistake book.
        self.assertEqual(html.count('class="mode scope'), 6)
        # 10 tiles since v3.7.0 added the typing sprint.
        self.assertEqual(html.count('class="mode-tile"'), 10)
        for mode_id in ("learn-mode", "mc-mode", "write-mode",
                        "spell-mode", "dictation-mode", "test-mode", "exam-mode",
                        "match-mode", "blocks-mode", "sprint-mode"):
            self.assertIn(f'id="{mode_id}"', html)
        # Tiles live in the sheet, not the home nav.
        nav = html.split('<nav class="modes"', 1)[1] \
                  .split("</nav>", 1)[0]
        self.assertNotIn("learn-mode", nav)
        self.assertNotIn("<select", html)

    def test_mode_sheet_css_tokens(self):
        css = read("mobile", "style.css")
        block = css.split("v3.5.9: mode sheet", 1)[1]
        for token in ("backdrop-filter:var(--glass-blur)",
                      "border-radius:28px",
                      ".mode-tile:active{transform:scale(.955)",
                      ".starred-banner:active{transform:scale(.97)",
                      "var(--spring", "min-height:52px",
                      "min-height:48px",
                      "prefers-reduced-motion",
                      "grid-template-columns:1fr 1fr"):
            self.assertIn(token, block)
        self.assertNotIn("#card:active", css)

    def test_starred_strings_both_languages(self):
        js = read("mobile", "app.js")
        for text in ("收藏專練", "只練收藏卡", "還沒有收藏卡",  # v3.8.6 術語統一
                     "Starred only", "No starred cards yet",
                     "練習模式", "Practice modes"):
            self.assertIn(text, js)
        for lang in ("zh", "en"):
            for key in ("starred_practice", "starred_empty",
                        "starred_started", "scope_empty"):
                self.assertTrue(
                    app.translate(lang, key) != key,
                    (lang, key))

    def test_card_tap_still_inert_and_reveal_only(self):
        js = read("mobile", "app.js")
        self.assertIn("ONLY this button reveals", js)
        html = read("mobile", "index.html")
        self.assertIn('id="reveal"', html)


class VersionTests(unittest.TestCase):
    def test_version_everywhere(self):
        self.assertEqual(flashdrill.__version__, "3.10.11")
        self.assertIn('version = "3.10.11"',
                      read("pyproject.toml"))
        self.assertIn('"version": "3.10.11"', read("package.json"))
        self.assertIn("cardmark-v3.10.11", read("mobile", "sw.js"))
        self.assertIn('app_version: "3.10.11"',
                      read("mobile", "app.js"))
        changelog = read("CHANGELOG.md")
        self.assertIn("## [3.6.1]", changelog)
        self.assertIn("星號專練", changelog)
        self.assertIn("離線", changelog)
        for workflow in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", workflow)
            self.assertIn("v3.7.4", text, workflow)
            self.assertIn("星號專練", text, workflow)
            self.assertIn("Starred", text, workflow)


if __name__ == "__main__":
    unittest.main()
