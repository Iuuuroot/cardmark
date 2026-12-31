"""v3.10.406: print / save as PDF in plain words."""
import pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()
HTML = (ROOT / "mobile/index.html").read_text()

class PrintPlainWords(unittest.TestCase):
    def test_button_says_what_it_does(self):
        self.assertIn('printExport: "列印／存成 PDF"', JS)
        self.assertIn('printExport: "Print / save as PDF"', JS)
        self.assertIn('data-i18n="printExport">列印／存成 PDF<', HTML)
        self.assertIn('"print_export": "列印／存成 PDF"', APP)
        self.assertIn('"print_export": "Print / save as PDF"', APP)
        self.assertNotIn("列印 HTML", JS)
        self.assertNotIn("列印 HTML", APP)
    def test_next_step_after_export(self):
        self.assertIn("用瀏覽器開啟它，按列印就能印出來，或選另存為 PDF", JS)
        self.assertIn("open it in your browser, then Print, or Save as PDF", JS)
        self.assertIn('"print_done"', APP)
        self.assertIn("用瀏覽器開啟這個檔案，按列印就能印出來", APP)
        # desktop print export uses the guidance notice
        i = APP.index("def _export_print")
        self.assertIn('self._t("print_done"', APP[i:i+1200])
    def test_mobile_empty_deck_and_feedback(self):
        i = JS.index('$("print-export").addEventListener')
        block = JS[i:i+700]
        self.assertIn('toast(t("exportEmptyDeck"))', block)
        self.assertIn('toast(t("printExported"))', block)
    def test_mobile_print_page_matches_desktop(self):
        i = JS.index("function printableHtml")
        block = JS[i:i+6400]  # v3.10.555: function grew
        self.assertIn('scope="row"', block)
        self.assertIn("尚無字卡 / No flashcards yet.", block)
        self.assertIn("#595959", block)
        self.assertNotIn("#888", block)
        self.assertIn("overflow-wrap:anywhere", block)
if __name__ == "__main__":
    unittest.main()
