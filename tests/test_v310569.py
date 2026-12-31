"""v3.10.569: print re-checked, a photo that cannot print
keeps its words and a tag prints one hash (plain words).

Desktop treated HTTPS:// / DATA:IMAGE/ as no question
while the phone rendered them and the linked count
missed the web photo; an unrenderable photo vanished
with its alt on desktop and printed "!cat diagram" on
the phone; a percent-encoded parent path rendered and
counted on desktop only; a tag stored with its hash
printed ##Food / #＃food / ###.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


def sheet(question, tags=(), hint=""):
    return f.printable_html(
        [f.Card(question, "a", list(tags), hint=hint)])


class PrintImages(unittest.TestCase):
    def test_scheme_case_renders_and_counts(self):
        web = f.Card("![cat](HTTPS://example.com/cat.png)", "a")
        self.assertIn('<img alt="cat" '
                      'src="HTTPS://example.com/cat.png">',
                      f.printable_html([web]))
        self.assertEqual(f._print_linked_images([web]), 1)
        embedded = f.Card(
            "![cat](DATA:IMAGE/PNG;base64,AAAA)", "a")
        self.assertIn("DATA:IMAGE/PNG;base64,AAAA",
                      f.printable_html([embedded]))
        self.assertEqual(f._print_linked_images([embedded]), 0)

    def test_unrenderable_photo_keeps_alt_in_plain_words(self):
        for src in ("javascript:alert(1)", "file:///tmp/cat.png",
                    "/cat.png", "../cat.png", "//e.com/cat.png",
                    r"C:\pics\cat.png"):
            out = sheet(f"![cat diagram]({src})")
            self.assertIn("（圖片：cat diagram / "
                          "image: cat diagram）", out, src)
            self.assertNotIn("沒有題目", out, src)
            self.assertNotIn("!cat", out, src)
        self.assertIn("（圖片 / image）", sheet("![](../cat.png)"))
        # A hint whose only content is such a photo prints.
        self.assertIn("提示 / Hint: （圖片：cat / image: cat）",
                      sheet("q", hint="![cat](../cat.png)"))
        # Code is the lesson: syntax stays literal.
        self.assertIn("<code>![cat](../x.png)</code>",
                      sheet("`![cat](../x.png)`"))

    def test_encoded_parent_is_not_a_relative_photo(self):
        for src in ("assets/%2e%2e/cat.png",
                    "assets/%2E%2E%5Ccat.png",
                    "assets/%2e%2e%2fcat.png",
                    r"assets\..\cat.png"):
            card = f.Card(f"![cat]({src})", "a")
            self.assertFalse(f._safe_image_src(src), src)
            self.assertEqual(f._print_linked_images([card]), 0, src)
            self.assertIn("（圖片：cat / image: cat）",
                          f.printable_html([card]), src)
        self.assertTrue(f._safe_image_src("assets/cat.png"))
        self.assertTrue(f._safe_image_src("assets/%2e/cat.png"))


class PrintTags(unittest.TestCase):
    def test_one_hash_and_hash_only_tag_dropped(self):
        out = sheet("q", ["#Food", "＃food", " food "])
        self.assertIn("標籤 / Tags: </span>#Food</div>", out)
        self.assertNotIn("##", out)
        self.assertNotIn("#＃", out)
        self.assertIn("#Ｆｏｏｄ",
                      sheet("q", ["＃Ｆｏｏｄ"]))
        self.assertNotIn("標籤 / Tags:", sheet("q", ["##"]))


class MobileMirror(unittest.TestCase):
    def test_mobile_print_images_and_tags(self):
        script = """
const m = require("./mobile/app.js");
const assert = require("node:assert");
const web = {q: "![cat](HTTPS://example.com/cat.png)", a: "a"};
assert.equal(m.printLinkedImages([web]), 1);
assert.ok(m.printableHtml([web]).includes(
  'src="HTTPS://example.com/cat.png"'));
const embedded = {q: "![cat](DATA:IMAGE/PNG;base64,AAAA)", a: "a"};
assert.equal(m.printLinkedImages([embedded]), 0);
assert.ok(m.printableHtml([embedded]).includes("DATA:IMAGE/"));
for (const src of ["javascript:alert(1)", "../cat.png",
                   "assets/%2e%2e/cat.png",
                   "assets/%2E%2E%5Ccat.png"]) {
  const c = {q: `![cat diagram](${src})`, a: "a"};
  const out = m.printableHtml([c]);
  assert.ok(out.includes(
    "（圖片：cat diagram / image: cat diagram）"), src);
  assert.ok(!out.includes("!cat"), src);
  assert.equal(m.printLinkedImages([c]), 0, src);
}
assert.ok(m.printableHtml([{q: "`![cat](../x.png)`", a: "a"}])
  .includes("<code>![cat](../x.png)</code>"));
const tagged = m.printableHtml(
  [{q: "q", a: "a", tags: ["#Food", "＃food", " food "]}]);
assert.ok(tagged.includes("#Food") && !tagged.includes("##"));
assert.ok(!m.printableHtml([{q: "q", a: "a", tags: ["##"]}])
  .includes("標籤 / Tags:"));
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_wiring_and_version(self):
        self.assertIn("function safeImageSrc(src)", JS)
        self.assertIn("v3.10.569: a photo that may not render", JS)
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
