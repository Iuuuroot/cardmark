"""v3.10.570: share re-checked, the pack warns about the
photos that are really missing (plain words).

An image note pointing at a card the pack does not carry
(or at an embedded data: photo) inflated the preview and
share-message counts, while a pack with no images list
stayed silent about the photos its card text references
although parse derives them; alt text rode raw and
uncapped, a web-copy separator stayed inside a reference,
exported_at could break the preview rows, the share
message printed a hand-written name past the 120 cap,
and a share code split by zero-width marks from a chat
copy reported damaged.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text(encoding="utf-8")


def pack(**over):
    base = f.make_share_pack(
        [{"question": "![cat](cat.png) q", "answer": "a"}],
        name="Deck")
    base.update(over)
    return base


class ShareImages(unittest.TestCase):
    def test_ghost_and_embedded_notes_do_not_count(self):
        p = pack(images=[
            {"card_index": 999, "reference": "ghost.png"},
            {"card_index": -1, "reference": "neg.png"},
            {"card_index": 0,
             "reference": "data:image/png;base64,AAAA"}])
        # No usable notes: the card-text photo is derived.
        self.assertEqual(
            [i["reference"]
             for i in f.parse_share_pack(p)["images"]],
            ["cat.png"])
        self.assertEqual(f.share_pack_preview(p)["image_count"], 1)
        self.assertIn("列出 1 個圖片引用", f.share_text(p))

    def test_no_images_list_still_warns(self):
        p = pack()
        del p["images"]
        self.assertIn("列出 1 個圖片引用", f.share_text(p))
        self.assertIn("1 image reference is",
                      f.share_text(p, "en"))

    def test_alt_and_reference_heal(self):
        p = pack(images=[{
            "reference": "cat\u2028.png",
            "alt": "x\ny\u202e" + "z" * 600}])
        parsed = f.parse_share_pack(p)
        image = parsed["images"][0]
        self.assertEqual(image["reference"], "cat.png")
        self.assertNotIn("\n", image["alt"])
        self.assertLessEqual(len(image["alt"]), 500)
        self.assertTrue(parsed["truncated"])


class ShareMessageAndCode(unittest.TestCase):
    def test_name_capped_and_metadata_one_line(self):
        p = pack(name="y" * 500,
                 exported_at="2026\nFAKE")
        first = f.share_text(p).splitlines()[0]
        self.assertLess(len(first), 160)
        self.assertEqual(
            f.share_pack_preview(p)["exported_at"],
            "2026 FAKE")

    def test_zero_width_split_code_decodes(self):
        code = f.encode_share_code(pack())
        for split in ("\u200b", "\u00ad", "\ufeff"):
            wrapped = code[:10] + split + code[10:]
            self.assertEqual(
                f.decode_share_code(wrapped)["name"],
                "Deck", repr(split))
        self.assertEqual(
            f.decode_share_code(
                "CM1\u200b." + code[4:])["name"], "Deck")


class MobileMirror(unittest.TestCase):
    def test_mobile_share_images_and_code(self):
        script = """
const m = require("./mobile/app.js");
const assert = require("node:assert");
const pack = m.makeSharePack(
  [{q: "![cat](cat.png) q", a: "a"}], "Deck");
const ghost = {...pack, images: [
  {card_index: 999, reference: "ghost.png"},
  {card_index: 0,
   reference: "data:image/png;base64,AAAA"}]};
assert.deepEqual(
  m.parseSharePack(ghost).images.map((i) => i.reference),
  ["cat.png"]);
assert.equal(m.sharePackPreview(ghost).imageCount, 1);
assert.ok(m.shareText(ghost, "zh")
  .includes("列出 1 個圖片引用"));
const noList = {...pack};
delete noList.images;
assert.ok(m.shareText(noList, "zh")
  .includes("列出 1 個圖片引用"));
const healed = m.parseSharePack({...pack, images: [{
  reference: "cat\\u2028.png",
  alt: "x\\ny" + "z".repeat(600)}]});
assert.equal(healed.images[0].reference, "cat.png");
assert.ok(!healed.images[0].alt.includes("\\n"));
assert.ok([...healed.images[0].alt].length <= 500);
assert.ok(healed.truncated);
const code = m.encodeShareCode(pack);
for (const split of ["\\u200b", "\\u00ad", "\\ufeff"]) {
  assert.equal(m.decodeShareCode(
    code.slice(0, 10) + split + code.slice(10)).name,
    "Deck");
}
assert.equal(m.decodeShareCode(
  "CM1\\u200b." + code.slice(4)).name, "Deck");
assert.ok(m.shareText({...pack, name: "y".repeat(500)},
  "zh").split("\\n")[0].length < 160);
assert.equal(m.sharePackPreview(
  {...pack, exported_at: "2026\\nFAKE"}).exportedAt,
  "2026 FAKE");
console.log("ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok", out.stdout)

    def test_wiring_and_version(self):
        self.assertIn("function shareImageNoteRef(entry)", JS)
        self.assertIn("a note for a card", JS)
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
