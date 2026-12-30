"""v3.10.434: card editing in plain words.

Deleting a card on the phone can now be undone: the
deleted note carries an Undo button for a few seconds and
the card returns to its original position (single and
bulk).  Cancelling an edit no longer leaves that card's
text in the form for the next add-card sheet.  Desktop
delete confirmations say desktop has no Undo button and
to export a backup first.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310434CardEditing(unittest.TestCase):
    def test_mobile_undo_delete_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn("function restoreRemovedCards(", js)
        self.assertIn("restoreRemovedCards,", js)
        # Single + bulk delete both offer Undo, held 8s.
        self.assertEqual(
            js.count('t("undoDelete")'), 2)
        self.assertEqual(js.count("}, 8000);"), 2)
        self.assertIn('toast(t("cardRestored"))', js)
        self.assertIn(
            'toast(t("cardsRestored", { n: gone.length }))',
            js)
        # Undo resolves the deck by id at tap time, so a
        # deck switch during the toast cannot misfile it.
        self.assertIn("d.id === deleteDeckId", js)
        self.assertIn("d.id === deckId", js)

    def test_edit_cancel_does_not_leak_into_add(self):
        js = read("mobile", "app.js")
        close = js.split("function closeSheet() {", 1)[1]
        close = close.split("hideSheet(", 1)[0]
        self.assertIn("if (editingCard) {", close)
        self.assertIn('$("f-q").value = $("f-a").value', close)

    def test_plain_confirmations_both_platforms(self):
        js = read("mobile", "app.js")
        app = read("flashdrill_app.py")
        for needle in (
                "刪掉後馬上可以按「復原」救回；過了就不能復原",
                "刪掉後馬上可以按「復原」全部救回",
                "You can tap Undo right after to get it back",
                "You can tap Undo right after to get them all",
                'undoDelete: "復原"',
                'undoDelete: "Undo"',
                "✓ 已復原這張卡",
                "✓ Card restored"):
            self.assertIn(needle, js)
        for needle in (
                "無法復原（桌面版沒有復原按鈕）",
                "想救回卡片，先匯出備份再刪",
                "cannot be undone (desktop has no Undo button)",
                "Export a backup first if you may want "
                "the card back"):
            self.assertIn(needle, app)

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v, read("package.json"))
        self.assertIn('version = "%s"' % v, read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v, read("mobile", "sw.js"))
        self.assertIn('app_version: "%s"' % v,
                      read("mobile", "app.js"))
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for name in ("build-apk.yml", "build-exe.yml"):
            top = read(".github", "workflows", name)
            self.assertIn("- **v%s —" % v, top, name)
            self.assertIn("plain words", top, name)
            self.assertIn("Gemini photo cards", top, name)


if __name__ == "__main__":
    unittest.main()
