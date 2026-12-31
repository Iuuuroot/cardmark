"""v3.10.619: share message says the import loss.

A hand-made pack with a blank card or an over-long card
and no truncated flag printed a clean share message,
then the import preview reported the loss.  The message
now counts actual dropped/shortened in the pack plus
the maker's recorded loss, like parse, phone+desktop.
"""
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
HAND = {
    "kind": "cardmark-share", "share_version": 1,
    "name": "d",
    "cards": [
        {"question": "q", "answer": "a"},
        {"question": "", "answer": "x"},
        {"question": "q2", "answer": "a" * 100001},
        "junk",
    ],
}


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class ShareMessageLossTest(unittest.TestCase):
    def test_hand_pack_loss_is_said(self):
        text = f.share_text(HAND, "en", False)
        self.assertIn("(2 cards)", text)
        self.assertIn("2 cards left out, 1 shortened", text)
        zh = f.share_text(HAND, "zh", False)
        self.assertIn("2 張卡未包含，1 張被截短", zh)
        parsed = f.parse_share_pack(HAND)
        self.assertEqual(parsed["dropped_cards"], 2)
        self.assertEqual(parsed["truncated_cards"], 1)

    def test_maker_loss_still_said_once(self):
        pack = f.make_share_pack(
            [{"question": "q", "answer": "a"},
             {"question": "", "answer": "x"}], "d")
        text = f.share_text(pack, "en", False)
        self.assertIn("1 card left out", text)
        self.assertNotIn("2 cards left out", text)

    def test_clean_pack_stays_clean(self):
        pack = f.make_share_pack(
            [{"question": "q", "answer": "a"}], "d")
        self.assertNotIn(
            "truncated", f.share_text(pack, "en", False))

    def test_recorded_plus_actual(self):
        pack = dict(HAND, dropped_cards=3,
                    truncated_cards=2)
        text = f.share_text(pack, "en", False)
        self.assertIn("5 cards left out, 3 shortened", text)

    def test_mobile_mirror(self):
        result = subprocess.run(
            ["node", "tests/test_mobile.mjs"],
            cwd=ROOT, capture_output=True, text=True,
            timeout=600)
        self.assertEqual(
            result.returncode, 0,
            result.stdout[-2000:] + result.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.619 share message tests OK",
            result.stdout)


class VersionTest(unittest.TestCase):
    def test_version_consistent(self):
        v = f.__version__
        self.assertIn(f'"version": "{v}"',
                      read("package.json"))
        self.assertIn(f'version = "{v}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{v}",
                      read("mobile", "sw.js"))
        self.assertIn(f"## [{v}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{v} —", text)
            self.assertIn("plain words", text)
            self.assertIn("Gemini photo cards", text)
            self.assertNotIn("v3.10.614 —", text)


if __name__ == "__main__":
    unittest.main()
