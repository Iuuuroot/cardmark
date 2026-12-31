"""v3.10.594: desktop parity re-checked, every count
knob reads the same number on phone and desktop.

The Learn queue limit, Learn target, typed queue, Match
pairs, preview limits, spell reveals and Blocks lives
each healed junk their own way on the phone: a junk
limit emptied the Learn queue, a junk target was NaN so
no card could ever be mastered, true read as 1, "٣" and
"1_0" were junk beside the 3 and 10 desktop read, and
999 target/lives stayed 999 beside the desktop 100/99
clamp, while "＋３" was junk on desktop beside the 3 it
plainly says.  One shared plain-integer count clean
(_clean_count / cleanCount) now reads them all.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def deck(n=30):
    return [f.Card(f"q{i}", f"a{i}") for i in range(n)]


class LearnKnobs(unittest.TestCase):
    def test_queue_limit_heals_to_round(self):
        for limit in ("junk", None, True, "3.5", [], {}):
            self.assertEqual(
                len(f.learn_queue(deck(), {}, limit=limit)),
                f.LEARN_ROUND_SIZE, limit)

    def test_queue_limit_plain_spelling(self):
        for limit, want in (("٣", 3), ("1_0", 10),
                            ("＋３", 3), ("３", 3),
                            (2.5, 2), (-1, 0), (0, 0)):
            self.assertEqual(
                len(f.learn_queue(deck(), {}, limit=limit)),
                want, limit)

    def test_target_heals_and_clamps(self):
        for target, want in (("junk", 2), (None, 2),
                             (True, 2), (999, 100),
                             (2.5, 2), (0, 1), ("٣", 3)):
            session = f.LearnSession(deck(2), target=target)
            self.assertEqual(session.target, want, target)

    def test_typed_queue_limit(self):
        self.assertEqual(
            len(f.typed_queue(deck(), {}, limit="٣")), 3)
        self.assertEqual(
            len(f.typed_queue(deck(), {}, limit="junk")),
            f.WRITE_ROUND_SIZE)


class OtherKnobs(unittest.TestCase):
    def test_match_pairs_plain_spelling(self):
        self.assertEqual(
            f.match_board(deck(), pairs="٦")["pairs"], 6)
        self.assertEqual(
            f.match_board(deck(), pairs="1_0")["pairs"], 10)
        self.assertEqual(
            f.match_board(deck(), pairs=True)["pairs"],
            f.MATCH_PAIRS)

    def test_blocks_lives_heal_and_clamp(self):
        for lives, want in ((0, 1), (999, 99), (True, 3),
                            ("٥", 5), ("junk", 3)):
            game = f.BlocksGame(deck(), lives=lives)
            self.assertEqual(game.lives, want, lives)

    def test_spell_reveals(self):
        self.assertEqual(
            f.spell_hint("apple", "", reveals="٢"),
            {"masked": "ap___", "letters": 5,
             "reveals": 2, "first_diff": None})
        self.assertEqual(
            f.spell_hint("apple", "", reveals="junk")
            ["reveals"], 0)

    def test_preview_limit_plain_spelling(self):
        text = "\n".join(f"q{i}\ta{i}" for i in range(10))
        self.assertEqual(
            len(f.import_preview(text, limit="٣")["cards"]), 3)
        self.assertEqual(
            len(f.import_preview(text, limit=True)["cards"]),
            5)


class MobileMirror(unittest.TestCase):
    def test_mobile_same_answers(self):
        script = (
            "const m=require('./mobile/app.js');"
            "const cards=Array.from({length:30},"
            "(_,i)=>({q:'q'+i,a:'a'+i}));"
            "console.log(JSON.stringify(["
            "['junk',null,true,'٣','1_0','＋３',2.5,-1,'3.5']"
            ".map(v=>m.learnQueue(cards,{},v).length),"
            "['junk',null,true,999,2.5,0,'٣']"
            ".map(v=>m.createLearnSession("
            "cards.slice(0,2),cards,v).target),"
            "m.typedQueue(cards,{},'write','٣').length,"
            "m.matchBoard(cards,'٦').pairs,"
            "m.matchBoard(cards,'1_0').pairs,"
            "[0,999,true,'٥','junk'].map(v=>"
            "m.createBlocksGame(cards,Math.random,"
            "undefined,v).lives),"
            "m.spellHint('apple','','٢'),"
            "m.spellHint('apple','','junk').reveals,"
            "m.quizletPreview('a\\t1\\nb\\t2\\nc\\t3\\nd\\t4',"
            "'tab','\\n',[],'٣').cards.length,"
            "m.cleanCount('＋３',20,0),"
            "m.cleanCount('junk',20,0)"
            "]))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            [20, 20, 20, 3, 10, 3, 2, 0, 20],
            [2, 2, 2, 100, 2, 1, 3],
            3, 6, 10,
            [1, 99, 3, 5, 3],
            {"masked": "ap___", "letters": 5,
             "reveals": 2, "firstDiff": None},
            0, 3, 3, 20])

    def test_wiring(self):
        app = read("mobile", "app.js")
        self.assertIn("function cleanCount(", app)
        self.assertIn(
            "cleanCount(limit, LEARN_ROUND_SIZE, 0)", app)
        self.assertIn(
            "cleanCount(target, LEARN_TARGET, 1, 100)", app)
        self.assertIn(
            "cleanCount(lives, BLOCKS_LIVES, 1, 99)", app)
        self.assertIn("_plain_int_value(value, MAX_SAFE_COUNT",
                      read("flashdrill.py"))


class VersionConsistency(unittest.TestCase):
    def test_version_everywhere(self):
        version = f.__version__
        self.assertTrue(version.startswith("3.10."))
        self.assertEqual(
            json.loads(read("package.json"))["version"],
            version)
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f'const CACHE = "cardmark-v{version}";',
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        changelog = read("CHANGELOG.md")
        self.assertIn(f"## [{version}]", changelog)
        top = changelog.split("## [", 2)[1]
        self.assertIn("plain words", top)
        self.assertIn("Gemini photo cards", top)
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = [line for line in
                     read(".github", "workflows", wf)
                     .splitlines()
                     if line.strip().startswith("- **v3.10.")]
            self.assertEqual(len(notes), 5, wf)
            self.assertIn(f"v{version}", notes[0])
            self.assertIn("plain words", notes[0])
            self.assertIn("Gemini photo cards", notes[0])


if __name__ == "__main__":
    unittest.main()
