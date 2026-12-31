import pathlib, re, tempfile, unittest
from unittest import mock
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31019(unittest.TestCase):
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
        entry = log[log.index("## [3.10.19]"):log.index("## [3.10.18]")]
        self.assertIn("base snapshot", entry)
        self.assertIn("base", entry)
        self.assertIn("all-or-nothing", entry)
        self.assertIn("全有", entry)
        self.assertIn("Show-answer", entry)
        self.assertIn("不顯示、", entry)

    def _state_with_deck(self, root, text):
        deck = root / "a.md"
        deck.write_text(text, encoding="utf-8")
        state = app.AppState(stats_file=root / "stats.json")
        state.load_paths([deck])
        return state, deck

    def test_edit_form_keeps_external_hint_tags(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            state, deck = self._state_with_deck(
                root,
                "Q: q1\nA: a1\nHint: old hint\nTags: one\n")
            card = state.cards[0]
            base = flashdrill.Card(
                card.question, card.answer, list(card.tags),
                card.source, card.line, card.cloze, card.hint)
            # Another instance edits hint+tags while the
            # form is open; the user only fixes the answer.
            deck.write_text(
                "Q: q1\nA: a1\nHint: external hint\n"
                "Tags: two three\n", encoding="utf-8")
            fresh = state.edit_card(
                card, "q1", "a1 fixed", "old hint", ["one"],
                base=base)
            self.assertEqual(fresh.answer, "a1 fixed")
            self.assertEqual(fresh.hint, "external hint")
            self.assertEqual(sorted(fresh.tags), ["three", "two"])
            text = deck.read_text(encoding="utf-8")
            self.assertIn("Hint: external hint", text)
            self.assertNotIn("old hint", text)

    def test_edit_form_touched_fields_win(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            state, deck = self._state_with_deck(
                root, "Q: q1\nA: a1\nHint: old\nTags: one\n")
            card = state.cards[0]
            base = flashdrill.Card(
                card.question, card.answer, list(card.tags),
                card.source, card.line, card.cloze, card.hint)
            deck.write_text(
                "Q: q1\nA: a1\nHint: external\nTags: two\n",
                encoding="utf-8")
            fresh = state.edit_card(
                card, "q1", "a1", "mine", ["mine"], base=base)
            self.assertEqual(fresh.hint, "mine")
            self.assertEqual(fresh.tags, ["mine"])

    def test_edit_form_card_deleted_underneath_stops(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            state, deck = self._state_with_deck(
                root, "Q: q1\nA: a1\n\nQ: q2\nA: a2\n")
            card = state.cards[0]
            base = flashdrill.Card(
                card.question, card.answer, list(card.tags),
                card.source, card.line, card.cloze, card.hint)
            deck.write_text("Q: q2\nA: a2\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                state.edit_card(
                    card, "q1", "a1x", "", [], base=base)
            # Nothing resurrected.
            self.assertNotIn(
                "q1", deck.read_text(encoding="utf-8"))

    def test_photo_batch_failure_leaves_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            state, deck = self._state_with_deck(
                root, "Q: q0\nA: a0\n")
            imgs = []
            for name in ("one.jpg", "two.jpg", "three.jpg"):
                img = root / name
                img.write_bytes(b"\xff\xd8fake")
                imgs.append(img)
            items = [(str(p), "", p.stem, ()) for p in imgs]
            real_copy = app.copy_photo_asset
            calls = {"n": 0}
            def flaky(path, deck_path, now=None):
                calls["n"] += 1
                if calls["n"] == 2:
                    raise OSError("disk full mid-batch")
                return real_copy(path, deck_path, now=now)
            with mock.patch.object(
                    app, "copy_photo_asset", flaky):
                with self.assertRaises(OSError):
                    state.add_image_cards(items)
            # No partial cards, no orphan assets: a retry
            # cannot duplicate the first image.
            self.assertEqual(
                deck.read_text(encoding="utf-8"),
                "Q: q0\nA: a0\n")
            assets = deck.parent / "assets"
            leftovers = (list(assets.iterdir())
                         if assets.is_dir() else [])
            self.assertEqual(leftovers, [])
            # Retry succeeds once, exactly three cards.
            _deck, cards = state.add_image_cards(items)
            self.assertEqual(len(cards), 3)
            text = deck.read_text(encoding="utf-8")
            self.assertEqual(text.count("![photo]"), 3)

    def test_photo_batch_deck_write_failure_cleans_assets(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            state, deck = self._state_with_deck(
                root, "Q: q0\nA: a0\n")
            img = root / "one.jpg"
            img.write_bytes(b"\xff\xd8fake")
            with mock.patch.object(
                    app, "append_blocks_to_deck",
                    side_effect=OSError("read-only deck")):
                with self.assertRaises(OSError):
                    state.add_image_cards(
                        [(str(img), "", "one", ())])
            assets = deck.parent / "assets"
            leftovers = (list(assets.iterdir())
                         if assets.is_dir() else [])
            self.assertEqual(leftovers, [])
            self.assertEqual(
                deck.read_text(encoding="utf-8"),
                "Q: q0\nA: a0\n")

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
