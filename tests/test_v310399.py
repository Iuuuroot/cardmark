"""v3.10.399: backup safety parity (desktop + mobile).

Desktop parse_backup now rejects total-loss backups like
mobile (v3.9.4): stats/daily present and non-empty but
cleaning to nothing, and present-but-damaged decks, used to
restore silently — overwrite erased progress.  An empty
decks list (backup made with no decks open) is legal on
both sides and keeps local decks; mobile used to reject
its own such backup, making its progress unrestorable.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
K = f.BACKUP_KIND


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def node(expr):
    code = ("const m=require(%s);"
            "console.log(JSON.stringify(%s));"
            % (json.dumps(str(ROOT / "mobile" / "app.js")), expr))
    out = subprocess.run(["node", "-e", code],
                         capture_output=True, text=True, timeout=30)
    if out.returncode:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


class V310399DesktopTotalLoss(unittest.TestCase):
    def test_stats_total_loss_rejected(self):
        with self.assertRaises(ValueError):
            f.parse_backup({
                "kind": K, "backup_version": 1,
                "stats": {"x": "junk", "y": 123},
                "daily": {"2026-01-01": {"reviewed": 1,
                                         "correct": 1}}})

    def test_daily_total_loss_rejected(self):
        with self.assertRaises(ValueError):
            f.parse_backup({
                "kind": K, "backup_version": 1,
                "stats": {"a": {"right": 1}},
                "daily": {"junk": {"reviewed": "x"}}})

    def test_damaged_decks_rejected_not_dropped(self):
        for decks in ("junk", 123,
                      [{"name": "x", "cards": "junk"}],
                      [{"name": "x",
                        "cards": [{"q": "", "a": ""}]}]):
            with self.assertRaises(ValueError, msg=repr(decks)):
                f.parse_backup({
                    "kind": K, "backup_version": 1,
                    "stats": {}, "daily": {}, "decks": decks})

    def test_partial_damage_and_empty_decks_still_restore(self):
        parsed = f.parse_backup({
            "kind": K, "backup_version": 1,
            "stats": {"a": {"right": 1}, "x": "junk"},
            "daily": {}, "decks": []})
        self.assertEqual(parsed["decks"], [])
        self.assertTrue(parsed["decks_present"])
        stats, _, _ = f.merge_backup(
            {"b": {"right": 5}}, {}, parsed, mode="merge")
        self.assertIn("a", stats)
        self.assertIn("b", stats)
        # Empty deck with no cards is a real deck, kept.
        parsed = f.parse_backup({
            "kind": K, "backup_version": 1, "stats": {},
            "daily": {},
            "decks": [{"name": "x", "cards": []}]})
        self.assertEqual(len(parsed["decks"]), 1)

    def test_decks_only_overwrite_not_blocked(self):
        parsed = f.parse_backup({
            "kind": K, "backup_version": 1, "stats": {},
            "daily": {},
            "decks": [{"name": "D",
                       "cards": [{"q": "q", "a": "a"}]}]})
        stats, daily, _ = f.merge_backup(
            {"a": {"right": 5}},
            {"2026-01-02": {"reviewed": 3, "correct": 3}},
            parsed, mode="overwrite")
        self.assertEqual(stats, {})
        self.assertEqual(daily, {})


class V310399MobileEmptyDecks(unittest.TestCase):
    def test_own_no_decks_backup_restores_progress(self):
        got = node(
            "(()=>{const b=m.makeBackup({decks:[],cards:[],"
            "stats:{a:{right:1,wrong:0}},daily:{},lang:'zh'});"
            "const p=m.parseBackup(b);"
            "const merged=m.mergeBackupData("
            "{stats:{b:{right:5}},daily:{}},p,'merge');"
            "return {decks:p.decks,"
            "hasDecks:m.backupSummary(p).hasDecks,"
            "stats:Object.keys(merged.stats).sort()};})()")
        self.assertEqual(got["decks"], [])
        self.assertFalse(got["hasDecks"])
        self.assertEqual(got["stats"], ["a", "b"])

    def test_damaged_decks_still_rejected_mobile(self):
        got = node(
            "(()=>{const base={kind:'cardmark-backup',"
            "backup_version:1,stats:{},daily:{}};"
            "const throws=(d)=>{try{m.parseBackup("
            "{...base,decks:d});return false}"
            "catch(e){return /bad decks/.test(e.message)}};"
            "return [throws('junk'),"
            "throws([{name:'x',cards:[{q:'',a:''}]}]),"
            "throws([])];})()")
        self.assertEqual(got, [True, True, False])

    def test_version_consistent(self):
        self.assertTrue(f.__version__.startswith("3.10."))
        for parts in (("package.json",), ("pyproject.toml",),
                      ("mobile", "sw.js"),
                      ("mobile", "app.js")):
            self.assertIn(f.__version__, read(*parts))
        self.assertIn(f"[{f.__version__}]",
                      read("CHANGELOG.md"))


if __name__ == "__main__":
    unittest.main()
