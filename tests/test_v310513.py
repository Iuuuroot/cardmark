"""v3.10.513: Learn re-checked, look-alike progress counts.

Only exact progress spellings were read, so a hand-edited
backup/stats file (or IME left in full-width mode) carrying
Right/Wrong/Reps/Due or recentResults cleaned with counters
kept as unknown extras: Learn read a mastered card as unseen
and due and queued it first.  An upper-case/full-width stats
key never matched its card either.
"""
import json
import pathlib
import subprocess
import unittest
from datetime import date

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 31)
MASTERED = f.Card("mastered", "m")
NEW = f.Card("new", "n")
ALIAS = {"Right": 20, "Wrong": 0, "Reps": 5,
         "Due": "2999-01-01", "recentResults": [1, 0]}


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310513LearnProgress(unittest.TestCase):
    def test_alias_fields_clean_to_canonical(self):
        cleaned = f._clean_record(dict(ALIAS, custom=1))
        self.assertEqual(cleaned["right"], 20)
        self.assertEqual(cleaned["reps"], 5)
        self.assertEqual(cleaned["due"], "2999-01-01")
        self.assertEqual(cleaned["recent_results"], [1, 0])
        self.assertEqual(cleaned["custom"], 1)
        self.assertNotIn("Right", cleaned)
        self.assertNotIn("Due", cleaned)

    def test_stronger_count_and_usable_date_win(self):
        cleaned = f._clean_record(
            {"right": 0, "Right": 20, "due": "",
             "Due": "2999-01-01", "ease": "junk", "Ease": 2.8})
        self.assertEqual(cleaned["right"], 20)
        self.assertEqual(cleaned["due"], "2999-01-01")
        self.assertEqual(cleaned["ease"], 2.8)

    def test_mastered_alias_card_queues_last(self):
        for key in (MASTERED.id, MASTERED.id.upper(),
                    " " + MASTERED.id + " "):
            stats = {key: dict(ALIAS)}
            queue = f.learn_queue(
                [MASTERED, NEW], stats, today=TODAY)
            self.assertEqual(
                [c.question for c in queue],
                ["new", "mastered"], key)
            cleaned = f._clean_stats(stats)
            self.assertEqual(list(cleaned), [MASTERED.id])
            self.assertEqual(
                cleaned[MASTERED.id]["right"], 20)

    def test_direct_reads_and_backup_boundaries(self):
        self.assertEqual(f.mastery_level(dict(ALIAS)), 3)
        self.assertFalse(f.is_due(dict(ALIAS), TODAY))
        stats = {MASTERED.id.upper(): dict(ALIAS)}
        backup = f.make_backup(stats, cards=[MASTERED])
        entry = backup["stats"][MASTERED.id]
        self.assertEqual(entry["right"], 20)
        self.assertEqual(entry["question"], "mastered")
        merged, _daily, _settings = f.merge_backup(
            {}, {}, {"stats": stats})
        self.assertEqual(merged[MASTERED.id]["right"], 20)

    def test_mobile_mirror(self):
        code = (
            "const m = require(%s);"
            "const cards = [{q:'mastered',a:'m',tags:[]},"
            "               {q:'new',a:'n',tags:[]}];"
            "const id = m.cardId(cards[0]);"
            "const stats = {};"
            "stats[id.toUpperCase()] = {Right:20,Wrong:0,"
            "  Reps:5,Due:'2999-01-01',recentResults:[1,0]};"
            "const cleaned = m.cleanStats(stats);"
            "const backup = m.makeBackup({stats, cards,"
            "  decks:[{name:'D',cards}], daily:{}, lang:'zh',"
            "  theme:'light'});"
            "const merged = m.mergeBackupData("
            "  {stats:{},daily:{}}, {stats}, 'merge');"
            "console.log(JSON.stringify(["
            "  Object.keys(cleaned), cleaned[id].right,"
            "  cleaned[id].due, cleaned[id].recent_results,"
            "  m.learnQueue(cards, stats, 20,"
            "    new Date(2026,11,31)).map(c=>c.q),"
            "  m.masteryLevel(stats[id.toUpperCase()]),"
            "  Object.keys(backup.stats),"
            "  backup.stats[id].right,"
            "  backup.stats[id].question,"
            "  merged.stats[id].right]));"
        ) % json.dumps(str(ROOT / "mobile" / "app.js"))
        out = subprocess.run(["node", "-e", code],
                             capture_output=True, text=True,
                             timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        rows = json.loads(out.stdout)
        self.assertEqual(len(rows[0]), 1)
        self.assertEqual(rows[1:4], [20, "2999-01-01", [1, 0]])
        self.assertEqual(rows[4], ["new", "mastered"])
        self.assertEqual(rows[5], 3)
        self.assertEqual(rows[6], rows[0])
        self.assertEqual(rows[7:], [20, "mastered", 20])

    def test_version_consistent(self):
        v = f.__version__
        self.assertIn('"version": "%s"' % v,
                      read("package.json"))
        self.assertIn('version = "%s"' % v,
                      read("pyproject.toml"))
        self.assertIn("cardmark-v%s" % v,
                      read("mobile", "sw.js"))
        js = read("mobile", "app.js")
        self.assertEqual(js.count('app_version: "%s"' % v), 2)
        self.assertIn("## [%s]" % v, read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("- **v%s —" % v, notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
