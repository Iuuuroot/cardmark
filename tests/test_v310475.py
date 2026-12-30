"""v3.10.475: performance re-checked, photo cards.

An embedded photo is a megabyte-long data: path in the card
text.  Finding where that path ends walked it character by
character (~330ms per photo card on desktop, ~70ms on the
phone) in every first search / speech / duplicate scan, so
a deck full of photo cards froze for seconds.  The bare-
destination scan now jumps between the only characters
that can end or nest it, the phone's image/link rendering
jumps the same way, and the phone card-id hash no longer
copies the photo text (ids unchanged).  Grammar is pinned
below so the jump can never drift from the old walk.
"""
import pathlib
import shutil
import subprocess
import time
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


class BareDestGrammar(unittest.TestCase):
    def test_scan_cases(self):
        scan = f._scan_bare_dest
        # (text, start, (end, depth))
        cases = [
            ("a.png)", 0, (5, 0)),
            ("a.png", 0, (5, 0)),
            ("photo(1).jpg)", 0, (12, 0)),
            ("a(b(c).png)", 0, (11, 0)),
            ("a b.png)", 0, (1, 0)),
            ("a\tb", 0, (1, 0)),
            ("a\u3000b", 0, (1, 0)),   # ideographic space
            ("a\xa0b", 0, (1, 0)),     # no-break space
            ("a\x1cb", 0, (1, 0)),     # file separator
            (")", 0, (0, 0)),
            ("", 0, (0, 0)),
            ("((a)", 0, (4, 1)),
            ("x" * 5000 + ")", 0, (5000, 0)),
            ("x" * 5000 + " y", 0, (5000, 0)),
            ("é" * 200 + " y)", 0, (200, 0)),
            ("(" * 200 + ")" * 200 + ")", 0, (400, 0)),
        ]
        for text, start, expected in cases:
            self.assertEqual(scan(text, start), expected,
                             text[:30])

    def test_image_spans_unchanged(self):
        spans = f._image_spans
        self.assertEqual(
            spans("![p](assets/photo(1).jpg) x"),
            [(0, 25, "p", "assets/photo(1).jpg")])
        self.assertEqual(
            spans('![p](<my photo (1).jpg> "t") x'),
            [(0, 28, "p", "my photo (1).jpg")])
        self.assertEqual(spans("![p](a.png 't')"),
                         [(0, 15, "p", "a.png")])
        self.assertEqual(spans("![p](  a.png  )"),
                         [(0, 15, "p", "a.png")])
        self.assertEqual(spans("![p](a(b(c).png)"), [])
        self.assertEqual(spans("![p](a.png"), [])
        self.assertEqual(spans("![p](a b.png)"), [])
        self.assertEqual(
            f.strip_images("x ![a](1.png) y ![b](2.png)"),
            "x  y ")

    def test_photo_cards_scan_fast(self):
        # Ten 2MB photo cards: the char walk needed ~3.3s
        # here; the jump needs milliseconds.  The bound is
        # deliberately loose so slow CI cannot flake it.
        cards = [f.Card(
            f"![p](data:image/jpeg;base64,{'A' * 2000000}{i})"
            f" what{i}", "x") for i in range(10)]
        start = time.perf_counter()
        hits = f.search_cards(cards, "what7")
        elapsed = time.perf_counter() - start
        self.assertEqual(len(hits), 1)
        self.assertLess(elapsed, 1.0)
        for card in cards:
            self.assertEqual(
                f.normalize_question(card.question),
                card.question.rsplit(" ", 1)[1])


class MobileMirror(unittest.TestCase):
    def test_pure_helpers_via_node(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not available")
        script = (
            "const m = require(process.argv[1]);"
            "const scan = (s) => { const r = m.scanBareDest(s, 0);"
            " return [r.end, r.depth]; };"
            "const photo = '![p](data:image/jpeg;base64,' +"
            " 'A'.repeat(500000) + ') what';"
            "const out = ["
            "scan('photo(1).jpg)'), scan('a b.png)'),"
            "scan('a(b(c).png)'), scan('a.png'),"
            "m.cardId({q: '', a: ''}),"
            "m.cardId({q: 'apple', a: '蘋果'}),"
            "m.searchCards([{q: photo, a: 'x', tags: []}],"
            " 'what').length,"
            "m.normalizeQuestion(photo),"
            "m.markdownToHtml("
            " '![p](assets/photo(1).jpg)').includes('card-img')];"
            "process.stdout.write(JSON.stringify(out));")
        proc = subprocess.run(
            [node, "-e", script,
             str(ROOT / "mobile" / "app.js")],
            capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            proc.stdout,
            '[[12,0],[1,0],[11,0],[5,0],'
            '"050c5d1f1f0030cd",'
            f'"{self._old_card_id("apple", "蘋果")}",'
            '1,"what",true]')

    @staticmethod
    def _old_card_id(q, a):
        # The pre-v475 char-walk hash, spelled out so a
        # faster hash can never silently change ids (stats
        # are keyed by them).
        h1, h2 = 0x811C9DC5, 0x01000193
        for ch in q + "\0" + a:
            c = ord(ch)
            h1 = ((h1 ^ c) * 0x01000193) & 0xFFFFFFFF
            h2 = ((h2 + c) * 31) & 0xFFFFFFFF
        return f"{h1:08x}{h2:08x}"

    def test_jump_wiring(self):
        self.assertIn("function scanBareDest(text, i)", JS)
        self.assertEqual(JS.count("scanBareDest("), 4)
        self.assertNotIn("while (j < n && !/\\s/.test(", JS)


class VersionConsistent(unittest.TestCase):
    def test_version_consistent(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = (ROOT / ".github/workflows" / wf).read_text(
                encoding="utf-8")
            first = [line for line in body.splitlines()
                     if line.lstrip().startswith("- **v")][0]
            self.assertIn(f"v{f.__version__}", first)
            self.assertIn("plain words", first)
            self.assertIn("Gemini photo cards", first)


if __name__ == "__main__":
    unittest.main()
