"""v3.5.8: folders + mastery overview + Quizlet import."""
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app
from flashdrill import Card

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 27)


def stats_for(cards, specs):
    """specs: list of (right, wrong, reps) or None per card."""
    stats = {}
    for card, spec in zip(cards, specs):
        if spec is not None:
            right, wrong, reps = spec
            stats[card.id] = {"right": right, "wrong": wrong,
                              "reps": reps, "ease": 2.5,
                              "interval": 6, "due": "2026-12-27",
                              "last_reviewed": "2026-12-26"}
    return stats


class MasteryTests(unittest.TestCase):
    def setUp(self):
        self.cards = [Card(f"題目{i}", f"answer{i}") for i in range(5)]
        # unseen, unseen(no rec), learning, learning(familiar),
        # mastered
        self.stats = stats_for(self.cards, [
            (0, 0, 0), None, (1, 2, 0), (3, 1, 1), (9, 1, 4)])

    def test_buckets(self):
        got = [flashdrill.mastery_bucket(self.stats.get(c.id))
               for c in self.cards]
        self.assertEqual(got, ["unseen", "unseen", "learning",
                               "learning", "mastered"])
        self.assertEqual(flashdrill.mastery_bucket(None), "unseen")
        self.assertEqual(flashdrill.mastery_bucket({}), "unseen")
        self.assertEqual(flashdrill.mastery_bucket(
            {"right": "junk", "wrong": None}), "unseen")

    def test_summary_counts_fractions_progress(self):
        summary = flashdrill.mastery_summary(self.cards, self.stats)
        self.assertEqual(summary["total"], 5)
        self.assertEqual(
            (summary["unseen"], summary["learning"],
             summary["mastered"]), (2, 2, 1))
        self.assertAlmostEqual(summary["fractions"]["mastered"], 0.2)
        self.assertAlmostEqual(summary["mastered_fraction"], 0.2)
        self.assertAlmostEqual(summary["progress"], (1 + 1) / 5)

    def test_summary_empty_and_duplicates(self):
        empty = flashdrill.mastery_summary([], {})
        self.assertEqual(empty["total"], 0)
        self.assertEqual(empty["progress"], 0.0)
        dup = flashdrill.mastery_summary(
            self.cards + [self.cards[4]], self.stats)
        self.assertEqual(dup["total"], 5)  # same id counts once
        one = flashdrill.mastery_summary(self.cards[:1], {})
        self.assertEqual((one["unseen"], one["progress"]), (1, 0.0))

    def test_filter_by_mastery_and_filter_cards(self):
        for bucket, expected in (("unseen", 2), ("learning", 2),
                                 ("mastered", 1)):
            self.assertEqual(len(flashdrill.filter_by_mastery(
                self.cards, self.stats, bucket)), expected)
            self.assertEqual(len(flashdrill.filter_cards(
                self.cards, self.stats, mastery=bucket)), expected)
        self.assertEqual(len(flashdrill.filter_by_mastery(
            self.cards, self.stats, None)), 5)
        self.assertEqual(len(flashdrill.filter_by_mastery(
            self.cards, self.stats, "bogus")), 5)
        self.assertEqual(len(flashdrill.filter_cards(
            self.cards, self.stats, mastery="bogus")), 5)

    def test_deck_summaries_carry_mastery(self):
        cards = [Card("a", "1", source="/x/one.md"),
                 Card("b", "2", source="/x/one.md"),
                 Card("c", "3", source="/x/two.md")]
        stats = stats_for(cards, [(9, 1, 4), None, (1, 1, 0)])
        summaries = flashdrill.deck_summaries(cards, stats, TODAY)
        by_name = {s["name"]: s for s in summaries}
        self.assertEqual(by_name["one.md"]["cards"], 2)
        self.assertEqual(
            by_name["one.md"]["mastery"]["mastered"], 1)
        self.assertEqual(
            by_name["two.md"]["mastery"]["learning"], 1)


class FolderTests(unittest.TestCase):
    def test_clean_folders_tolerates_junk(self):
        cleaned = flashdrill.clean_folders([
            {"id": "a", "name": " 英文 ", "decks": ["x", "x", " y "]},
            {"name": ""}, {"id": "a", "name": "dup id"},
            "junk", None, {"id": "b", "decks": "notalist"}])
        # v3.10.518: the two nameless junk folders are
        # same-named twins and merge into one.
        self.assertEqual([f["id"] for f in cleaned],
                         ["a", "folder-1", "folder-2"])
        self.assertEqual(cleaned[0]["name"], "英文")
        self.assertEqual(cleaned[0]["decks"], ["x", "y"])
        self.assertEqual(cleaned[1]["name"], "Folder")
        self.assertEqual(flashdrill.clean_folders(None), [])
        self.assertEqual(flashdrill.clean_folders("junk"), [])
        many = flashdrill.clean_folders(
            [{"name": str(i)} for i in range(80)])
        self.assertEqual(len(many), flashdrill.MAX_FOLDERS)

    def test_create_rename_delete_set_toggle(self):
        folders, folder = flashdrill.create_folder(
            [], "英文", ["a.md", "b.md", "a.md"])
        self.assertEqual(folder["decks"], ["a.md", "b.md"])
        folders, second = flashdrill.create_folder(folders, "數學")
        self.assertNotEqual(folder["id"], second["id"])
        folders = flashdrill.rename_folder(
            folders, folder["id"], "英文單字")
        self.assertEqual(
            flashdrill.find_folder(folders, folder["id"])["name"],
            "英文單字")
        folders = flashdrill.rename_folder(folders, folder["id"], "")
        self.assertEqual(
            flashdrill.find_folder(folders, folder["id"])["name"],
            "英文單字")  # empty rename keeps the old name
        folders, member = flashdrill.toggle_deck_in_folder(
            folders, folder["id"], "c.md")
        self.assertTrue(member)
        folders, member = flashdrill.toggle_deck_in_folder(
            folders, folder["id"], "c.md")
        self.assertFalse(member)
        folders = flashdrill.set_folder_decks(
            folders, folder["id"], ["only.md", "only.md"])
        self.assertEqual(
            flashdrill.find_folder(folders, folder["id"])["decks"],
            ["only.md"])
        folders = flashdrill.delete_folder(folders, folder["id"])
        self.assertIsNone(flashdrill.find_folder(folders,
                                                 folder["id"]))
        self.assertEqual(len(folders), 1)

    def test_folder_cards_merge_dedupe_and_summary(self):
        shared = Card("shared", "s")
        decks = [
            {"key": "a.md", "name": "a",
             "cards": [shared, Card("only-a", "1")]},
            {"key": "b.md", "name": "b",
             "cards": [Card("shared", "s"), Card("only-b", "2")]},
        ]
        folders, folder = flashdrill.create_folder(
            [], "全部", ["a.md", "b.md", "gone.md"])
        merged = flashdrill.folder_cards(folder, decks)
        self.assertEqual([c.question for c in merged],
                         ["shared", "only-a", "only-b"])
        stats = stats_for(merged, [(9, 1, 4), None, (1, 2, 0)])
        summary = flashdrill.folder_summary(
            folder, decks, stats, TODAY)
        self.assertEqual(summary["deck_count"], 2)
        self.assertEqual(summary["missing"], 1)
        self.assertEqual(summary["cards"], 3)
        self.assertEqual(summary["mastery"]["mastered"], 1)
        self.assertEqual(summary["mastery"]["learning"], 1)
        summaries = flashdrill.folder_summaries(folders, decks, stats)
        self.assertEqual(len(summaries), 1)

    def test_merged_practice_progress_writes_back(self):
        # Grading a merged card updates the shared stats, so each
        # deck's own mastery overview sees the progress.
        deck_a = [Card("apple", "蘋果"), Card("banana", "香蕉")]
        deck_b = [Card("apple", "蘋果"), Card("cat", "貓")]
        decks = [{"key": "a", "cards": deck_a},
                 {"key": "b", "cards": deck_b}]
        _folders, folder = flashdrill.create_folder(
            [], "f", ["a", "b"])
        merged = flashdrill.folder_cards(folder, decks)
        stats = {}
        for card in merged:
            rec = stats.setdefault(card.id, flashdrill._blank_record(card))
            # v3.7.6: mastery needs reviews on separate days —
            # same-day repeats no longer advance reps.
            for offset in (0, 1, 7, 22):
                flashdrill.sm2_update(
                    rec, 3, TODAY + timedelta(days=offset))
        for deck in (deck_a, deck_b):
            summary = flashdrill.mastery_summary(deck, stats)
            self.assertEqual(summary["mastered"], 2)


class QuizletTests(unittest.TestCase):
    def test_tab_newline_default_export(self):
        cards, warnings = flashdrill.parse_quizlet_text(
            "apple\t蘋果\nbanana\t香蕉, 黃色的\ncat\t貓\n")
        self.assertEqual([c.question for c in cards],
                         ["apple", "banana", "cat"])
        self.assertEqual(cards[1].answer, "香蕉, 黃色的")
        self.assertEqual(warnings, [])

    def test_comma_and_custom_separators(self):
        cards, _ = flashdrill.parse_quizlet_text(
            "apple,蘋果;banana,香蕉", "comma", ";")
        self.assertEqual(len(cards), 2)
        cards, _ = flashdrill.parse_quizlet_text(
            "apple::蘋果||banana::香蕉", "::", "||")
        self.assertEqual([c.answer for c in cards], ["蘋果", "香蕉"])
        # Escaped custom separators from a sheet input.
        cards, _ = flashdrill.parse_quizlet_text(
            "apple\t蘋果", "\\t", "newline")
        self.assertEqual(cards[0].answer, "蘋果")
        self.assertEqual(flashdrill.decode_separator("\\n", "card"),
                         "\n")
        self.assertEqual(flashdrill.decode_separator("tab"), "\t")

    def test_first_separator_only_and_long_text(self):
        long_answer = "很長的定義，" * 60
        cards, _ = flashdrill.parse_quizlet_text(
            f"term\t{long_answer}\tstill definition")
        self.assertEqual(len(cards), 1)
        self.assertIn("still definition", cards[0].answer)

    def test_skips_duplicates_blanks_and_bad_rows(self):
        existing = [Card("apple", "蘋果")]
        cards, warnings = flashdrill.parse_quizlet_text(
            "apple\t蘋果\n\nno separator here\n\t空詞彙\n"
            "banana\t\nbanana\t香蕉\nbanana\t重複",
            existing=existing)
        self.assertEqual([c.question for c in cards], ["banana"])
        self.assertEqual(len(warnings), 5)

    def test_bad_separators_and_empty_input(self):
        self.assertEqual(flashdrill.parse_quizlet_text("", "tab")[0],
                         [])
        cards, warnings = flashdrill.parse_quizlet_text(
            "a\tb", "tab", "\\t")
        self.assertEqual(cards, [])
        self.assertIn("differ", warnings[0])
        cards, warnings = flashdrill.parse_quizlet_text(
            "a\tb", "", "newline")
        self.assertEqual(cards, [])
        self.assertIn("empty", warnings[0])

    def test_bom_crlf_and_inline_tags(self):
        cards, _ = flashdrill.parse_quizlet_text(
            "\ufeffapple #fruit\t蘋果\r\nbanana\t香蕉\r\n")
        self.assertEqual(cards[0].question, "apple")
        self.assertEqual(cards[0].tags, ["fruit"])
        self.assertEqual(len(cards), 2)

    def test_preview_and_detect(self):
        text = "\n".join(f"t{i}\td{i}" for i in range(9))
        preview = flashdrill.quizlet_preview(text)
        self.assertEqual(preview["total"], 9)
        self.assertEqual(len(preview["cards"]), 5)
        self.assertEqual(flashdrill.detect_quizlet_separators(text),
                         {"term": "tab", "card": "newline"})
        self.assertEqual(
            flashdrill.detect_quizlet_separators("a,1\nb,2\nc,3"),
            {"term": "comma", "card": "newline"})
        self.assertEqual(flashdrill.quizlet_preview("")["total"], 0)


class AppStateV358Tests(unittest.TestCase):
    def make_state(self, tmp):
        state = app.AppState(stats_file=Path(tmp) / "stats.json")
        deck = Path(tmp) / "deck.md"
        deck.write_text(
            "# D\n\nQ: apple\nA: 蘋果\n\nQ: banana\nA: 香蕉\n",
            encoding="utf-8")
        state.load_paths([deck])
        return state, deck

    def test_browser_mastery_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, _deck = self.make_state(tmp)
            state.stats = stats_for(state.cards, [(9, 1, 4), None])
            self.assertEqual(
                [c.question for c in state.browser_cards(
                    mastery="mastered")], ["apple"])
            self.assertEqual(
                [c.question for c in state.browser_cards(
                    mastery="unseen")], ["banana"])
            self.assertEqual(len(state.browser_cards()), 2)

    def test_import_quizlet_text_writes_and_loads(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, _deck = self.make_state(tmp)
            with mock.patch.dict(os.environ,
                                 {"CARDMARK_HOME": str(Path(tmp) / "h")}):
                target, imported, warnings = \
                    state.import_quizlet_text(
                        "cat\t貓\ndog\t狗\napple\t蘋果",
                        title="動物")
            self.assertEqual(len(imported), 2)  # apple is a dup
            self.assertEqual(len(warnings), 1)
            self.assertTrue(target.exists())
            self.assertEqual([c.question for c in state.cards],
                             ["cat", "dog"])
            # The written deck is a plain Markdown deck.
            reparsed = flashdrill.parse_deck(target)
            self.assertEqual(len(reparsed), 2)

    def test_import_quizlet_empty_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, _deck = self.make_state(tmp)
            with mock.patch.dict(os.environ,
                                 {"CARDMARK_HOME": str(Path(tmp) / "h")}):
                target, imported, warnings = \
                    state.import_quizlet_text("no separators")
            self.assertIsNone(target)
            self.assertEqual(imported, [])
            self.assertTrue(warnings)
            self.assertEqual(len(state.cards), 2)  # unchanged

    def test_deck_entries_and_folder_summaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            state, deck = self.make_state(tmp)
            entries = state.deck_entries(
                [deck, Path(tmp) / "gone.md"])
            self.assertEqual(len(entries), 1)  # missing skipped
            self.assertEqual(len(entries[0]["cards"]), 2)
            folders, _folder = flashdrill.create_folder(
                [], "f", [str(deck), str(Path(tmp) / "gone.md")])
            summaries = state.folder_summaries(
                folders, [deck, Path(tmp) / "gone.md"])
            self.assertEqual(summaries[0]["deck_count"], 1)
            self.assertEqual(summaries[0]["missing"], 1)
            self.assertEqual(summaries[0]["cards"], 2)


class BackupCompatTests(unittest.TestCase):
    def test_old_backup_without_folders_restores(self):
        old = {"app": "cardmark", "kind": flashdrill.BACKUP_KIND,
               "backup_version": flashdrill.BACKUP_VERSION,
               "app_version": "3.5.7", "stats": {}, "daily": {},
               "settings": {"language": "zh"}}
        parsed = flashdrill.parse_backup(old)
        stats, daily, settings = flashdrill.merge_backup(
            {}, {}, parsed)
        self.assertNotIn("folders", settings)
        self.assertEqual(
            flashdrill.clean_folders(settings.get("folders")), [])

    def test_folders_roundtrip_in_settings(self):
        folders, _f = flashdrill.create_folder([], "英文", ["a.md"])
        backup = flashdrill.make_backup(
            {}, {}, {"folders": folders})
        parsed = flashdrill.parse_backup(backup)
        _s, _d, settings = flashdrill.merge_backup({}, {}, parsed)
        self.assertEqual(settings["folders"], folders)


class UiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (ROOT / "flashdrill_app.py").read_text(
            encoding="utf-8")
        cls.js = (ROOT / "mobile" / "app.js").read_text(
            encoding="utf-8")
        cls.html = (ROOT / "mobile" / "index.html").read_text(
            encoding="utf-8")
        cls.css = (ROOT / "mobile" / "style.css").read_text(
            encoding="utf-8")

    def test_desktop_wiring(self):
        for token in ("def _open_folders", "def _open_folder_edit",
                      "def _practice_folder",
                      "def _open_quizlet_import",
                      "def _mastery_bar", "btn_folders",
                      "btn_import_quizlet", "organize_row",
                      '"folders": "folder"',
                      '"import_quizlet": "cards"',
                      "quizlet_preview", "import_quizlet_text",
                      "folder_summaries", "mastery_summary",
                      "self._browser_mastery"):
            self.assertIn(token, self.app)
        # Sheets are in-app, settings-backed, rebuild-safe.
        self.assertIn('_sheet_dialog(\n            "folders_title"',
                      self.app)
        self.assertIn('_sheet_dialog(\n            "quizlet_title"',
                      self.app)
        self.assertIn('self.settings.get("folders")', self.app)
        rebuild = self.app.split("def _rebuild_ui", 1)[1] \
            .split("def _on_language", 1)[0]
        for name in ('"_folders_dialog"', '"_folder_edit_dialog"',
                     '"_quizlet_dialog"'):
            self.assertIn(name, rebuild)
        # Folder practice dedupes and never edits deck files.
        practice = self.app.split("def _practice_folder", 1)[1] \
            .split("def _open_folders", 1)[0]
        self.assertIn("seen", practice)
        self.assertNotIn("write_text", practice)

    def test_desktop_strings_both_languages(self):
        zh, en = app.STRINGS["zh"], app.STRINGS["en"]
        self.assertEqual(set(zh), set(en))
        for key in ("folders", "folder_practice", "mastery_unseen",
                    "mastery_learning", "mastery_mastered",
                    "import_quizlet", "quizlet_preview",
                    "quizlet_none"):
            self.assertIn(key, zh)
            self.assertIn(key, en)
        self.assertEqual(zh["mastery_unseen"], "還沒學過")
        self.assertEqual(zh["folders"], "資料夾")

    def test_mobile_wiring(self):
        for token in ('id="folders-open"', 'id="quizlet-open"',
                      'id="folder-sheet"', 'id="folder-list"',
                      'id="folder-edit-sheet"',
                      'id="folder-edit-list"',
                      'id="quizlet-sheet"', 'id="quizlet-text"',
                      'id="quizlet-preview"',
                      'id="quizlet-confirm"',
                      'data-mastery="unseen"',
                      'data-mastery="learning"',
                      'data-mastery="mastered"',
                      'data-term-sep="tab"',
                      'data-card-sep="newline"'):
            self.assertIn(token, self.html)
        for token in ("function renderFolders",
                      "function practiceFolder",
                      "function openFolderEdit",
                      "function openQuizletImport",
                      "function refreshQuizletPreview",
                      "function confirmQuizletImport",
                      "function masteryBarHtml",
                      "folderPractice", "ensureDeckIds",
                      "cleanFolders(state.folders)",
                      'folders: "資料夾"',
                      'importQuizlet: "匯入 Quizlet"',
                      'masteryUnseen: "還沒學過"',
                      "toast(t(\"quizletNone\")",
                      "toast(t(\"folderStarted\""):
            self.assertIn(token, self.js)
        # Merged cards never overwrite a single deck on save.
        save = self.js.split("function save(", 1)[1] \
            .split("let toastTimer", 1)[0]
        self.assertIn("if (!folderPractice", save)
        self.assertNotIn("<select", self.html)

    def test_apple_motion_tokens(self):
        block = self.css.split("v3.5.8: folders", 1)[1]
        self.assertIn("backdrop-filter:var(--glass-blur)", block)
        self.assertIn("border-radius:28px", block)
        self.assertIn(".sep-chip:active{transform:scale(.955)",
                      block)
        self.assertIn("var(--spring", block)
        self.assertIn("prefers-reduced-motion", block)
        self.assertIn(".mastery-bar .mb-mastered", block)
        self.assertIn("background:var(--green)", block)

    def test_card_tap_still_inert(self):
        self.assertNotIn("#card:active", self.css)
        self.assertIn("ONLY this button reveals", self.js)

    def test_version(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        sw = (ROOT / "mobile" / "sw.js").read_text(encoding="utf-8")
        self.assertIn(f"cardmark-v{_V}", sw)
        self.assertIn(f'app_version: "{_V}"', self.js)
        changelog = (ROOT / "CHANGELOG.md").read_text(
            encoding="utf-8")
        self.assertIn("## [3.5.8]", changelog)
        self.assertIn("資料夾", changelog)
        self.assertIn("掌握度總覽", changelog)
        self.assertIn("匯入 Quizlet", changelog)
        for workflow in ("build-apk.yml", "build-exe.yml"):
            text = (ROOT / ".github" / "workflows" / workflow) \
                .read_text(encoding="utf-8")
            self.assertIn("CHANGELOG.md", text, workflow)  # v3.10.17 notes trimmed


if __name__ == "__main__":
    unittest.main()
