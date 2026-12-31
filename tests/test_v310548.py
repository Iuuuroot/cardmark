"""v3.10.548: performance re-checked, a big deck deals a
board without scanning every card (plain words).

Phone Match tile-texted, keyed and shuffled the whole pool
to deal 6 pairs (desktop sampled first since v3.8.5); MC
allocated a pool-sized index array per question to sample
a few dozen candidates; both ends re-keyed every sampled
candidate's numeric/date value and re-normalised its clean
text per question although that text was cached per card.
Match samples first, sampling is sparse (identical picks
for identical rng draws), equiv/containment keys are
cached per card; small decks and boards a sample cannot
fill still run the exact full scan.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class DesktopCacheTest(unittest.TestCase):
    def test_mc_equiv_cached_and_correct(self):
        card = f.Card("two", "2.0")
        self.assertEqual(f._card_mc_equiv(card),
                         f.mc_equiv_key("2.0"))
        cache = f._card_cache(card)
        self.assertIn("mc_equiv_a", cache)
        # Edit invalidates: the cache key carries q/a.
        card.answer = "50 percent"
        self.assertEqual(f._card_mc_equiv(card),
                         f.mc_equiv_key("50%"))
        self.assertEqual(f._card_mc_equiv(card, False),
                         f.mc_equiv_key("two"))

    def test_mc_still_excludes_equiv_and_containing(self):
        pool = [f.Card("two", "2"),
                f.Card("two point oh", "2.0"),
                f.Card("capital", "Paris"),
                f.Card("capital long", "Paris, France"),
                f.Card("other", "London"),
                f.Card("other2", "Tokyo"),
                f.Card("other3", "Berlin")]
        made = f.make_multiple_choice(pool[0], pool)
        self.assertNotIn("2.0", made["options"])
        made = f.make_multiple_choice(pool[2], pool)
        self.assertNotIn("Paris, France", made["options"])

    def test_match_big_deck_and_fallback(self):
        cards = [f.Card("q%d" % i, "a%d" % i)
                 for i in range(5000)]
        self.assertEqual(f.match_board(cards, 6)["pairs"], 6)
        dup = [f.Card("same", "same2")] * 3000
        good = [f.Card("gq%d" % i, "ga%d" % i)
                for i in range(6)]
        self.assertEqual(
            f.match_board(dup + good, 6)["pairs"], 6)


class PhoneMirrorTest(unittest.TestCase):
    def test_phone_sample_and_match(self):
        out = subprocess.run(
            ["node", "-e", """
const m = require('./mobile/app.js');
const cards = Array.from({length: 10000}, (_, i) =>
  ({q: 'question ' + i, a: 'answer ' + i, tags: ['food']}));
const board = m.matchBoard(cards, 6, () => 0.42);
const dup = Array.from({length: 5000},
  () => ({q: 'same', a: 'same2'}));
const good = Array.from({length: 6}, (_, i) =>
  ({q: 'gq' + i, a: 'ga' + i}));
const fallback = m.matchBoard([...dup, ...good], 6,
                              () => 0.99);
// Sparse sampling: distinct picks even for a constant rng,
// and the same picks the dense Fisher-Yates made.
const {batch, picked} = m.sampleBatch(cards, 64, () => 0.42);
const order = cards.map((_, i) => i);
for (let i = 0; i < 64; i++) {
  const j = i + Math.min(cards.length - 1 - i,
    Math.floor(0.42 * (cards.length - i)));
  [order[i], order[j]] = [order[j], order[i]];
}
const mc = m.makeMultipleChoice(
  {q: 'two', a: '2'},
  [{q: 'two', a: '2'}, {q: 'x', a: '2.0'},
   {q: 'y', a: 'London'}, {q: 'z', a: 'Tokyo'},
   {q: 'w', a: 'Berlin'}], () => 0.42);
console.log(JSON.stringify({
  pairs: board.pairs, tiles: board.tiles.length,
  fallback: fallback.pairs,
  distinct: new Set(picked).size,
  samePicks: [...picked].join() ===
             order.slice(0, 64).join(),
  batchLen: batch.length,
  mcHasEquiv: mc.options.includes('2.0'),
}));
"""],
            cwd=ROOT, capture_output=True, text=True,
            timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout)
        self.assertEqual(got, {
            "pairs": 6, "tiles": 12, "fallback": 6,
            "distinct": 64, "samePicks": True,
            "batchLen": 64, "mcHasEquiv": False})

    def test_wiring(self):
        src = read("mobile", "app.js")
        self.assertIn("function sampleBatch(", src)
        self.assertIn(
            "collect(sampleBatch(entries, batchSize, rng)"
            ".batch)", src)
        self.assertNotIn(
            "Array.from({ length: entries.length }", src)
        self.assertIn("qEquiv:", src)
        self.assertIn("mcContainsAnswer(correctNorm, key)",
                      src)
        core = read("flashdrill.py")
        self.assertIn("def _card_mc_equiv(", core)
        self.assertIn("_card_speech_key(other_card, not reverse)",
                      core)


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
        # v3.10.553: release notes keep only the latest
        # five; this version's entry lives in CHANGELOG.
        self.assertIn("v3.10.548 — Performance re-checked",
                      read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
