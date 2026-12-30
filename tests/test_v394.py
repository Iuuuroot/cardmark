"""v3.9.4 P2 D-G + supplement regression.

D pending overlay deferred, E 220ms rebound everywhere
(folder pills too), F sheet-drag opacity, G photo 25 MB
cap; banner entrance/auto-dismiss, parseBackup total-loss
rejection + duplicate-deck skip, Animator omega cap,
More-chip coordinate scaling.
"""
import json
import math
import pathlib
import subprocess
import unittest

import flashdrill
_V = flashdrill.__version__
import flashdrill_app as app

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def node(expr):
    code = (
        "const m=require(%s);"
        "console.log(JSON.stringify(%s));"
        % (json.dumps(str(ROOT / "mobile" / "app.js")), expr))
    out = subprocess.run(["node", "-e", code], capture_output=True,
                         text=True, timeout=30)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


class V394Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read("mobile", "app.js")
        cls.css = read("mobile", "style.css")
        cls.tail = cls.css.split("v3.9.4 P2 D-G", 1)[1]

    def test_d_pending_overlay_deferred(self):
        self.assertIn(':not(.show):not(.closing){pointer-events:none}',
                      self.tail)
        # closing shell still catches taps (v3.9.3)
        self.assertIn(".closing{pointer-events:auto}", self.css)

    def test_e_button_220ms_everywhere(self):
        for sel in (".folder-create .pill", ".folder-actions .pill",
                    ".folder-deck-row", ".test-kind", ".match-tile"):
            self.assertIn(sel, self.tail)
        self.assertIn("transition:transform .22s var(--fluid-switch)",
                      self.tail)

    def test_f_sheet_drag_opacity_not_forced(self):
        self.assertIn("opacity:inherit", self.tail)
        self.assertNotIn(
            ".sheet-dragging .sheet-card,.sheet-settling .sheet-card{\n"
            "  transition:none;opacity:1}", self.tail)
        self.assertIn('card.style.opacity = ""', self.js)

    def test_g_photo_25mb_cap(self):
        got = node("{cap:m.PHOTO_MAX_BYTES,"
                   "over:m.importFileTooLarge(m.PHOTO_MAX_BYTES+1,"
                   "m.PHOTO_MAX_BYTES),"
                   "at:m.importFileTooLarge(m.PHOTO_MAX_BYTES,"
                   "m.PHOTO_MAX_BYTES)}")
        self.assertEqual(got["cap"], 25 * 1024 * 1024)
        self.assertTrue(got["over"])
        self.assertFalse(got["at"])
        handler = self.js.split("const onPhotoFile", 1)[1]
        self.assertLess(handler.index("PHOTO_MAX_BYTES"),
                        handler.index("createObjectURL"))
        self.assertIn("photoTooLarge", self.js)

    def test_banner_entrance_and_auto_dismiss(self):
        self.assertIn("@keyframes banner-in", self.tail)
        self.assertIn('classList.add("banner-in")', self.js)
        got = node("{runtime:m.recoveryAutoDismissMs('runtime'),"
                   "corrupt:m.recoveryAutoDismissMs('corrupt'),"
                   "held:m.recoveryAutoDismissMs('corrupt-held'),"
                   "storage:m.recoveryAutoDismissMs('storage')}")
        self.assertEqual(got["runtime"], 12000)
        self.assertEqual(got["corrupt"], 0)
        self.assertEqual(got["held"], 0)
        self.assertEqual(got["storage"], 0)

    def test_parse_backup_total_loss_rejected(self):
        got = node(
            "(()=>{const base={kind:'cardmark-backup'};"
            "const tries=["
            "{...base,stats:{a:5},daily:{}},"
            "{...base,stats:{},daily:{'2026-13-99':{reviewed:1}}},"
            "{...base,stats:{},daily:{}}];"
            "return tries.map((b)=>{try{m.parseBackup(b);"
            "return 'ok'}catch(e){return 'reject'}})})()")
        self.assertEqual(got, ["reject", "reject", "ok"])

    def test_duplicate_deck_merge_skipped(self):
        got = node(
            "(()=>{const deck={name:'A',cards:[{q:'q',a:'a'}]};"
            "const diff={name:'A',cards:[{q:'x',a:'y'}]};"
            "const p=m.planBackupDeckMerge(['A'],[deck,diff,deck],"
            "[deck]);"
            "return {decks:p.decks.map(d=>d.name),"
            "skipped:p.skipped,renamed:p.renamed}})()")
        self.assertEqual(got["decks"], ["A (2)"])
        self.assertEqual(got["skipped"], ["A", "A"])

    def test_animator_omega_finite_capped(self):
        self.assertAlmostEqual(app.animator_omega(300), 11.0 / 0.3)
        self.assertAlmostEqual(app.animator_omega(80), 11.0 / 0.08)  # v3.10.5 short duration honoured
        for junk in (0, -5, float("nan"), float("inf"), None, "x"):
            value = app.animator_omega(junk)
            self.assertTrue(math.isfinite(value))
            self.assertLessEqual(value, 180.0)

    def test_chip_coordinates_scale(self):
        src = read("flashdrill_app.py")
        self.assertIn("ix + 30 * UI_SCALE", src)
        self.assertIn("58 * UI_SCALE if self._icon", src)
        self.assertIn("chip = 34.0 * UI_SCALE", src)

    def test_rules_kept(self):
        self.assertIn("html,body{overflow-x:clip}", self.css)
        self.assertIn("--icon-chip:36px", self.css)
        self.assertIn("--bg:#ffffff", self.css)
        self.assertIn("jf open huninn", self.css)
        self.assertIn("MIT", read("LICENSE"))

    def test_version_and_changelog(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', self.js)
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        head = read("CHANGELOG.md").split("## [3.9.3]")[0]
        self.assertIn("## [3.9.6]", head)
        self.assertIn("Only the Show-answer button reveals", head)
        self.assertIn("只有「顯示答案」按鈕顯示答案", head)


if __name__ == "__main__":
    unittest.main()
