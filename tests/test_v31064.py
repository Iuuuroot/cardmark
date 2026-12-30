"""v3.10.74: P2 hardening — identity-first batch delete,
IME guards on every Enter handler, closing hit-test."""
import pathlib, subprocess, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent

class P2HardeningTests(unittest.TestCase):
    def test_delete_exact_selected_duplicate(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require("./mobile/app.js");
const first = {q:"a", a:"1", tags:["keep"]};
const second = {q:"a", a:"1", tags:["drop"]};
const other = {q:"b", a:"2", tags:[]};
const cards = [first, second, other];
// selecting the second copy must keep the first
let left = m.removeCardOccurrences(cards, [second]);
console.log(left.length, left[0] === first,
            left[1] === other);
// non-identity selection falls back to id count
left = m.removeCardOccurrences(cards,
  [{q:"a", a:"1", tags:[]}]);
console.log(left.length, left[0] === second);
// same reference twice removes two occurrences
left = m.removeCardOccurrences(
  [first, second, {q:"a", a:"1", tags:[]}],
  [first, first]);
console.log(left.length);
"""], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.split(),
                         ["2", "true", "true",
                          "2", "true", "1"])
    def test_ime_guard_every_enter_handler(self):
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        for anchor in ('$("typed-input")',
                       '$("blocks-input")',
                       '$("sprint-input")',
                       '$("search")',
                       '$("browser-search")',
                       '$("palette-input")'):
            at = js.index(anchor + '.addEventListener("keydown"')
            seg = js[at:at + 500]
            self.assertIn("isComposing", seg, anchor)
        # global shortcut dispatch is composing-guarded too
        at = js.index('document.addEventListener("keydown", (e) => {\n'
                      '    // IME composition')
        self.assertIn("e.isComposing || e.keyCode === 229",
                      js[at:at + 300])
    def test_closing_fallthrough_guard_in_audit(self):
        audit = (ROOT / "tests/ui_audit.mjs").read_text(
            encoding="utf-8")
        self.assertIn("closing-hit", audit)
        self.assertIn("elementFromPoint", audit)
        self.assertIn("SHEET CLOSING FALLTHROUGH", audit)
        css = (ROOT / "mobile/style.css").read_text(
            encoding="utf-8")
        self.assertIn(
            '[id$="-sheet"].closing,#sheet.closing'
            '{pointer-events:auto}', css)
    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
