"""v3.10.74: removed-mode shortcuts purged (W/S/D/T/B/V
listed in the ? sheet but dead on mobile and still
launching deleted modes on desktop)."""
import pathlib, unittest
import flashdrill as f
ROOT = pathlib.Path(__file__).resolve().parent.parent
REMOVED = ("write", "spell", "dictation", "test",
           "blocks", "sprint")

class ShortcutPurgeTests(unittest.TestCase):
    def test_list_and_map(self):
        actions = [a for a, _ in f.KEYBOARD_SHORTCUTS]
        for action in REMOVED:
            self.assertNotIn(action, actions)
        for key in "wsdtbv":
            self.assertIsNone(f.shortcut_action(key), key)
        # Four working modes keep their keys.
        self.assertEqual(f.shortcut_action("l"), "learn")
        self.assertEqual(f.shortcut_action("c"), "choice")
        self.assertEqual(f.shortcut_action("x"), "exam")
        self.assertEqual(f.shortcut_action("g"), "match")

    def test_mobile_mirror(self):
        js = (ROOT / "mobile/app.js").read_text(
            encoding="utf-8")
        for frag in ('["write", "W"]', '["blocks", "B"]',
                     'w: "write"', 'b: "blocks"',
                     "Hint (Dictation"):
            self.assertNotIn(frag, js)

    def test_desktop_dispatch(self):
        src = (ROOT / "flashdrill_app.py").read_text(
            encoding="utf-8")
        self.assertNotIn('action in ("write", "spell", '
                         '"dictation")', src)
        self.assertNotIn('elif action == "blocks":', src)
        self.assertNotIn("Hint (Dictation", src)

    def test_version(self):
        self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")

if __name__ == "__main__":
    unittest.main()
