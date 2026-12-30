"""v3.10.74: IME Enter guard, batch-delete occurrences,
palette/split sheet overlay positioning."""
import pathlib, subprocess, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class P1FixTests(unittest.TestCase):
    def test_ime_guards(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        for anchor in ('$("typed-input").addEventListener("keydown"',
                       '$("blocks-input").addEventListener("keydown"',
                       '$("sprint-input").addEventListener("keydown"'):
            at = js.index(anchor)
            seg = js[at:at + 400]
            # v3.10.417: shared imeKey guard (incl. Safari).
            self.assertIn("imeKey(e)", seg,
                          anchor)
    def test_remove_occurrences(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const dup = {q:"a", a:"1", tags:[]};
const cards = [dup, {q:"b", a:"2", tags:[]},
               {q:"a", a:"1", tags:[]}, {q:"a", a:"1", tags:[]}];
const left = m.removeCardOccurrences(cards, [dup]);
console.log(left.length);
const left2 = m.removeCardOccurrences(cards, [dup, dup]);
console.log(left2.length);
console.log(m.removeCardOccurrences(cards, []).length);
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.split(), ["3", "2", "4"])
    def test_selection_by_index(self):
        js = (ROOT / "mobile/app.js").read_text(encoding="utf-8")
        self.assertIn("box.dataset.idx = String(idx)", js)
        self.assertIn("browserCards[Number(b.dataset.idx)]", js)
        self.assertIn("removeCardOccurrences(state.cards, cards)", js)
    def test_palette_split_overlay(self):
        css = (ROOT / "mobile/style.css").read_text(encoding="utf-8")
        self.assertIn("#palette-sheet,#split-sheet{position:fixed", css)
        self.assertIn("#share-sheet,#palette-sheet,#split-sheet"
                      "{--sheet-z:20", css)
        self.assertIn("#palette-sheet.show .palette-card", css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
