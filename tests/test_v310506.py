"""v3.10.506: share re-checked, a look-alike field is
the same field and a wrapped code is the same code.

Only exact spellings were read, so a pack carrying Cards
was rejected as damaged, Name silently became the default
deck name, Question/Answer cards dropped as unusable, a
newer shareVersion: 2 read as version 0 on desktop and
was accepted (the phone called it damaged), True / -5 /
missing versions passed on desktop only, and a share code
wrapped across lines by a chat app — or full-width
ＣＭ１．, or lower-cased cm1. — reported damaged/not found.
"""
import copy
import json
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


BASE = f.make_share_pack(
    [{"question": "apple", "answer": "蘋果",
      "tags": ["fruit"], "hint": "h", "cloze": True}],
    name="Deck")


def parse(mod):
    return f.parse_share_pack(json.loads(json.dumps(mod)))


class V310506Share(unittest.TestCase):
    def test_look_alike_top_level_and_card_fields(self):
        mod = {k: v for k, v in BASE.items()
               if k not in ("cards", "name", "share_version",
                            "dropped_cards")}
        mod.update({
            "Cards": [{"Question": "apple",
                       "Answer": "蘋果",
                       "Tags": ["fruit"], "Hint": "h",
                       "Cloze": True}],
            "Name": "Deck",
            "shareVersion": "１",
            "Dropped_Cards": 7,
        })
        got = parse(mod)
        self.assertEqual(got["name"], "Deck")
        self.assertEqual(got["dropped_cards"], 7)
        card = got["cards"][0]
        self.assertEqual(
            (card.question, card.answer, card.tags,
             card.hint, card.cloze),
            ("apple", "蘋果", ["fruit"], "h", True))
        # The canonical spelling wins over a twin.
        self.assertEqual(
            parse({**BASE, "Name": "Twin"})["name"], "Deck")
        # Full-width kind / keys are the same pack.
        fw = {"ｋｉｎｄ": "ｃａｒｄｍａｒｋ－ｓｈａｒｅ",
              "ｓｈａｒｅ＿ｖｅｒｓｉｏｎ": 1,
              "ｃａｒｄｓ": BASE["cards"]}
        self.assertEqual(parse(fw)["card_count"], 1)
        with self.assertRaises(ValueError):
            parse({**BASE, "kind": "cardmark-backup"})

    def test_one_version_reading(self):
        for good in (1, 1.0, "1", "１"):
            self.assertEqual(
                parse({**BASE,
                       "share_version": good})["card_count"],
                1, good)
        for bad in (True, -5, 0, 1.5, "1_0", "1abc", None,
                    [1]):
            with self.assertRaises(ValueError, msg=repr(bad)):
                parse({**BASE, "share_version": bad})
        mod = {k: v for k, v in BASE.items()
               if k != "share_version"}
        with self.assertRaises(ValueError):
            parse(mod)  # missing is damaged, both sides
        # A newer version under a look-alike key is newer,
        # not version 0.
        with self.assertRaises(ValueError) as ctx:
            parse({**mod, "shareVersion": 2})
        self.assertIn("newer", str(ctx.exception))

    def test_wrapped_and_look_alike_code(self):
        code = f.encode_share_code(BASE)
        wrapped = "\n".join(
            code[i:i + 30] for i in range(0, len(code), 30))
        self.assertEqual(
            f.decode_share_code(wrapped)["name"], "Deck")
        self.assertEqual(f.decode_share_code(
            code[:30] + " " + code[30:]
            + " thanks friend")["name"], "Deck")
        # Prose after an unwrapped code is not glued on.
        self.assertEqual(
            f.decode_share_code(code + " thanks")["name"],
            "Deck")
        fw = "ＣＭ１．" + "".join(
            chr(ord(c) + 0xFEE0) for c in code[4:])
        self.assertEqual(
            f.decode_share_code(fw)["name"], "Deck")
        self.assertEqual(f.decode_share_code(
            "cm1." + code[4:])["name"], "Deck")
        # A fake code first does not hide / swallow the real.
        self.assertEqual(f.decode_share_code(
            "CM1.abc 朋友重傳 " + code)["name"], "Deck")
        self.assertEqual(f.decode_share_code(
            "CM1.invalid!!! CM1.aaaa " + code
            + " thanks")["name"], "Deck")
        with self.assertRaises(ValueError):
            f.decode_share_code("no code here")

    def test_secret_never_rides_and_share_text_alias(self):
        pack = {**copy.deepcopy(BASE),
                "Gemini_Api_Key": "SECRET"}
        self.assertNotIn("SECRET", f.encode_share_code(pack))
        self.assertNotIn("SECRET", f.share_pack_json(pack))
        text = f.share_text(
            {"Name": "N", "Cards": [{"q": "a", "a": "b"},
             {"q": "c", "a": "d"}], "Images": ["x.png"],
             "Dropped_Cards": 3}, include_code=False)
        self.assertIn("N（2 張卡）", text)
        self.assertIn("3 張卡未包含", text)

    def test_mobile_mirror_wiring(self):
        js = read("mobile", "app.js")
        for needle in ("backupKindOk(data.kind)",
                       "function shareTokenFold",
                       "function sharePackOut",
                       "BACKUP_SECRET_KEYS.has(backupFold(key))",
                       "mobile v3.10.506 share tests OK"):
            self.assertIn(
                needle,
                js + read("tests", "test_mobile.mjs"))

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        self.assertIn(f"## [{version}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{version} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)


if __name__ == "__main__":
    unittest.main()
