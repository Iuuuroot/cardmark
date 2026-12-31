"""v3.10.550: desktop parity re-checked, the same card
and the same limits on both ends (plain words).

A backup restored on desktop kept 33 tags where the phone
and share packs keep 32 (_tag_list's limit returns one
extra for truncation detection); a share pack whose tags
sat under 標籤/tag/labels or as one string was cut to 32
on the phone but still called whole; importing a big
desktop deck file on the phone silently kept only the
first 10,000 cards, its cap warning thrown away; and
phone length limits counted UTF-16 units, so astral-plane
characters (rare CJK, emoji) counted double — the same
card saved on desktop, was refused by the phone form and
sat out of dictation/write/spell/blocks.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopRestoreTagsTest(unittest.TestCase):
    def test_restore_keeps_32_tags_like_phone(self):
        raw = [{"name": "d", "cards": [{
            "q": "q", "a": "a",
            "tags": ["t%d" % i for i in range(40)]}]}]
        decks = f._clean_backup_decks(raw)
        self.assertEqual(len(decks[0]["cards"][0]["tags"]), 32)
        # Complete export still keeps every tag.
        decks = f._clean_backup_decks(raw, complete=True)
        self.assertEqual(len(decks[0]["cards"][0]["tags"]), 40)

    def test_share_truncation_alias_tags_desktop(self):
        pack = f.make_share_pack(
            [{"q": "q", "a": "a",
              "標籤": ["t%d" % i for i in range(40)]}], "d")
        self.assertTrue(pack["truncated"])
        self.assertEqual(len(pack["cards"][0]["tags"]), 32)


class MobileMirrorTest(unittest.TestCase):
    def test_mobile_parity(self):
        script = r"""
const m = require("./mobile/app.js");
const assert = require("node:assert");
const tags = Array.from({length: 40}, (_, i) => "t" + i);
// Share truncation is reported however tags are spelled.
for (const card of [
    {q: "q", a: "a", tags},
    {q: "q", a: "a", "標籤": tags},
    {q: "q", a: "a", labels: tags},
    {q: "q", a: "a", tags: tags.join(" ")},
    {q: "q", a: "a", "標籤": ["x".repeat(65)]},
]) {
  const pack = m.makeSharePack([card], "d");
  assert.equal(pack.truncated, true);
  assert.equal(pack.truncated_cards, 1);
  assert.ok(pack.cards[0].tags.length <= 32);
}
const whole = m.makeSharePack(
  [{q: "q", a: "a", "標籤": ["a", "b"]}], "d");
assert.equal(whole.truncated, false);
// Characters count as characters, like desktop.
const astral = "\u{20000}";
assert.equal(m.fitsChars(astral.repeat(51), 60), true);
assert.equal(m.fitsChars(astral.repeat(61), 60), false);
assert.equal(
  m.cardFormTooLong(astral.repeat(60000), "a", ""), null);
assert.equal(
  m.cardFormTooLong(astral.repeat(100001), "a", ""),
  "question");
assert.equal(
  m.textToCards(astral.repeat(300) + " - x").cards.length, 1);
assert.equal(
  m.textToCards(astral.repeat(501) + " - x").cards.length, 0);
// The import cap says what it cut.
const capped = m.capImport(
  Array.from({length: 10005}, () => ({})), []);
assert.equal(capped.cards.length, 10000);
assert.equal(capped.warnings.length, 1);
console.log("v550 mobile ok");
"""
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("v550 mobile ok", out.stdout)

    def test_import_cap_warning_is_shown(self):
        js = read("mobile", "app.js")
        # The md import path keeps the cap warning and the
        # toast names the truncated file, both languages.
        self.assertIn("capped.warnings.length", js)
        self.assertIn("truncated.push(file.name)", js)
        self.assertEqual(js.count("importTruncated:"), 2)
        self.assertIn('t("importTruncated"', js)
        # Length limits go through fitsChars, not .length.
        self.assertIn("fitsChars(answer, DICTATION_MAX_TEXT)", js)
        self.assertIn("fitsChars(answer, limit)", js)
        self.assertIn(
            "fitsChars(question, BLOCKS_MAX_QUESTION)", js)
        self.assertNotIn("answer.length <= DICTATION", js)
        self.assertNotIn("q.length > 500", js)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        version = f.__version__
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            version)
        self.assertIn('version = "%s"' % version,
                      read("pyproject.toml"))
        self.assertIn('cardmark-v%s' % version,
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                'app_version: "%s"' % version), 2)
        self.assertIn("## [%s]" % version,
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            # v3.10.555: release notes keep only the
            # latest five; this entry lives in CHANGELOG.
            self.assertIn(
                "v3.10.550 — Desktop parity re-checked",
                read("CHANGELOG.md"))
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
