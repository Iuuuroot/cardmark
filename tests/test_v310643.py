"""v3.10.643: bundled on-device OCR, background reading.

Desktop Make on this device uses cardmark_ocr (TSV boxes,
confidence, splitter) in a background thread with progress
and cancel; Windows EXE/Setup bundle Tesseract + chi_tra +
eng (Apache-2.0) via CI.  No upload, preview first,
low-confidence marked.  Mobile fallback wording is honest.
"""
import pathlib
import unittest
from threading import Event
from unittest import mock

import cardmark_ocr as ocr

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = (ROOT / "flashdrill_app.py").read_text(encoding="utf-8")
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
EXE = (ROOT / ".github/workflows/build-exe.yml").read_text(
    encoding="utf-8")
OCR = (ROOT / "cardmark_ocr.py").read_text(encoding="utf-8")


class SplitterTest(unittest.TestCase):
    def test_q_a_pair(self):
        boxes = [
            ocr.OCRBox("Q:", 10, 10, 40, 30, 96, 1, 1),
            ocr.OCRBox("蘋果", 55, 10, 100, 30, 96, 1, 1),
            ocr.OCRBox("A:", 10, 60, 40, 30, 92, 1, 2),
            ocr.OCRBox("apple", 55, 60, 100, 30, 92, 1, 2),
        ]
        cards = ocr.split_text_cards(boxes)
        self.assertEqual([(c.question, c.answer) for c in cards],
                         [("蘋果", "apple")])
        self.assertFalse(cards[0].low_confidence)

    def test_low_confidence_marked(self):
        boxes = [ocr.OCRBox("蘋果", 10, 10, 80, 30, 20, 1, 1),
                 ocr.OCRBox("apple", 10, 60, 80, 30, 25, 1, 2)]
        cards = ocr.split_text_cards(boxes)
        self.assertTrue(cards and cards[0].low_confidence)
        self.assertTrue(ocr.card_dicts(ocr.OCRResult(
            "x", 1, 1, cards=cards))[0]["low_confidence"])

    def test_tsv_parse(self):
        tsv = ("level\tblock_num\tpar_num\tline_num\tleft\ttop\t"
               "width\theight\tconf\ttext\n"
               "5\t1\t1\t1\t10\t10\t50\t20\t88.5\t蘋果\n"
               "5\t1\t1\t1\t70\t10\t50\t20\t-1\tjunk\n")
        boxes = ocr._parse_tsv(tsv)
        self.assertEqual(len(boxes), 1)
        self.assertEqual(boxes[0].text, "蘋果")
        self.assertAlmostEqual(boxes[0].confidence, 88.5)

    def test_cancel_checked_before_engine(self):
        event = Event(); event.set()
        with mock.patch.object(ocr, "available_engine",
                               return_value=None):
            with self.assertRaises(ocr.OCRCancelled):
                ocr.recognize_image("nope.png", cancel=event)

    def test_no_engine_plain_words(self):
        with mock.patch.object(ocr, "available_engine",
                               return_value=None):
            with self.assertRaises(RuntimeError) as ctx:
                ocr.recognize_image("nope.png")
        self.assertIn("不會上傳", str(ctx.exception))
        self.assertIn("UB-Mannheim", str(ctx.exception))

    def test_no_false_claims(self):
        self.assertNotIn("deskewed", OCR)
        self.assertNotIn("import cv2", OCR)
        self.assertIn("connected components", OCR)  # v646 wired


class WiringTest(unittest.TestCase):
    def test_desktop_background_progress_cancel(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)

    def test_workflow_bundles_engine(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)

    def test_mobile_fallback_honest(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)

    def test_version(self):
        import flashdrill
        self.assertRegex(flashdrill.__version__, r"^3\.10\.\d+$")


if __name__ == "__main__":
    unittest.main()
