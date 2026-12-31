"""v3.10.609: desktop parity re-checked, reduce-motion.

The desktop 減少動畫 switch travelled in a backup, but the
phone ignored it: restoring a desktop backup left every
animation playing (JS and CSS motion followed only the
phone OS), a phone backup dropped the switch beside
shuffle/haptics, and a recognisable spelling (開啟 /
enabled / full-width / 0) stayed a raw string restore
never applied.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopSwitchTravels(unittest.TestCase):
    def test_desktop_backup_carries_switch(self):
        backup = f.make_backup(
            {}, {}, {"reduce_motion": True}, decks=[])
        self.assertIs(
            backup["settings"]["reduce_motion"], True)
        parsed = f.parse_backup(backup)
        self.assertIs(
            parsed["settings"]["reduce_motion"], True)

    def test_desktop_heal_spellings(self):
        for raw, want in (("開啟", True), ("enabled", True),
                          ("１", True), (1, True),
                          ("關閉", False), (0, False)):
            cleaned = app.clean_settings(
                {"reduce_motion": raw})
            self.assertIs(cleaned["reduce_motion"], want,
                          repr(raw))

    def test_resolve_never_reenables_os_motion(self):
        self.assertTrue(app.resolve_reduce_motion(
            False, None, True))
        self.assertTrue(app.resolve_reduce_motion(
            True, None, False))
        self.assertFalse(app.resolve_reduce_motion(
            False, None, False))


class MobileMirror(unittest.TestCase):
    def test_phone_backup_round_trip(self):
        script = (
            "const m=require('./mobile/app.js');"
            "const deck=[{name:'D',cards:[{q:'a',a:'b'}]}];"
            "const cases=[true,'開啟','enabled','１',1,"
            "false,'關閉',0,'junk'];"
            "const parsed=cases.map(v=>{const p=m.parseBackup("
            "{app:'cardmark',kind:'backup',"
            "settings:{reduce_motion:v},decks:deck,"
            "stats:{},daily:{}});"
            "return 'reduce_motion' in p.settings"
            "?p.settings.reduce_motion:null;});"
            "const alias=m.parseBackup({app:'cardmark',"
            "kind:'backup',settings:{'減少動畫':'開啟'},"
            "decks:deck,stats:{},daily:{}})"
            ".settings.reduce_motion;"
            "const made=m.makeBackup({decks:deck,stats:{},"
            "daily:{},reduceMotion:true})"
            ".settings.reduce_motion;"
            "const madeOff=m.makeBackup({decks:deck,stats:{},"
            "daily:{}}).settings.reduce_motion;"
            "console.log(JSON.stringify("
            "{parsed,alias,made,madeOff}))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), {
            "parsed": [True, True, True, True, True,
                       False, False, False, None],
            "alias": True, "made": True, "madeOff": False})

    def test_phone_wiring(self):
        js = read("mobile", "app.js")
        self.assertIn(
            "state.reduceMotion = "
            "reminderSwitchValue(src.reduceMotion)", js)
        self.assertIn(
            "state.reduceMotion = settings.reduce_motion",
            js)
        self.assertIn("!!(state && state.reduceMotion)", js)
        self.assertIn('"reduce-motion"', js)
        self.assertIn("html.reduce-motion *",
                      read("mobile", "style.css"))

    def test_mobile_suite(self):
        out = subprocess.run(
            ["node", "tests/test_mobile.mjs"], cwd=ROOT,
            capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn(
            "mobile v3.10.609 desktop parity tests OK",
            out.stdout)

    def test_version_consistent(self):
        version = f.__version__
        for rel in ("package.json", "pyproject.toml",
                    "mobile/sw.js", "CHANGELOG.md"):
            self.assertIn(version, read(rel), rel)
        self.assertIn(f'app_version: "{version}"',
                      read("mobile", "app.js"))


if __name__ == "__main__":
    unittest.main()
