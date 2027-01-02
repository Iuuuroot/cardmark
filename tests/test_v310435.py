"""v3.10.435: photo cards in plain words.

The Gemini hint now says the photo is uploaded (network +
key) and the on-device hint says it never leaves the
device.  A busy Gemini (503) and a timeout get their own
plain messages instead of "made no cards" / "no network".
An empty or blocked Gemini reply on the phone is a failure,
not "nothing could be split into cards".  Occlusion boxes
answered in 0-1 fractions are scaled to percents instead of
vanishing.  Desktop photo save failures say what to do
instead of showing a raw OS error with a file path.
"""
import json
import pathlib
import unittest
import urllib.error

import flashdrill as f
import flashdrill_app as a

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310435PhotoCards(unittest.TestCase):
    def test_fraction_occlusion_scales_to_percent(self):
        cards = a.parse_gemini_cards(json.dumps([{
            "q": "蘋果", "a": "apple",
            "occ": {"x": 0.1, "y": 0.2, "w": 0.3, "h": 0.1}}]))
        self.assertEqual(cards[0]["occ"],
                         {"x": 10.0, "y": 20.0,
                          "w": 30.0, "h": 10.0})
        # Percent answers stay percents.
        cards = a.parse_gemini_cards(json.dumps([{
            "q": "蘋果", "a": "apple",
            "occ": {"x": 10, "y": 20, "w": 30, "h": 10}}]))
        self.assertEqual(cards[0]["occ"]["w"], 30.0)

    def test_busy_and_timeout_kinds(self):
        self.assertEqual(a.gemini_error_kind(503, ""), "busy")
        self.assertEqual(a.gemini_error_kind(500, ""), "busy")
        self.assertEqual(
            a.gemini_error_kind(400, "UNAVAILABLE"), "busy")
        self.assertEqual(a.gemini_error_kind(429, ""), "quota")
        self.assertEqual(a.gemini_error_kind(403, ""), "auth")
        self.assertEqual(
            a.gemini_error_kind(400, "INVALID_ARGUMENT"),
            "other")

        def slow(request, timeout=None):
            raise TimeoutError("timed out")

        with self.assertRaises(a.GeminiError) as caught:
            a.gemini_request_cards(b"x", "image/jpeg", "k",
                                   opener=slow)
        self.assertEqual(caught.exception.kind, "timeout")

        def wrapped(request, timeout=None):
            raise urllib.error.URLError(TimeoutError("t"))

        with self.assertRaises(a.GeminiError) as caught:
            a.gemini_request_cards(b"x", "image/jpeg", "k",
                                   opener=wrapped)
        self.assertEqual(caught.exception.kind, "timeout")

        def offline(request, timeout=None):
            raise urllib.error.URLError("no route")

        with self.assertRaises(a.GeminiError) as caught:
            a.gemini_request_cards(b"x", "image/jpeg", "k",
                                   opener=offline)
        self.assertEqual(caught.exception.kind, "network")

    def test_plain_words_both_platforms(self):
        # superseded by v701: on-device OCR removed, Gemini only
        app=(pathlib.Path(__file__).resolve().parent.parent
             /"mobile"/"app.js").read_text(encoding="utf-8")
        self.assertNotIn("photo-local",app)
        self.assertIn('$("photo-auto")',app)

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


if __name__ == "__main__":
    unittest.main()
