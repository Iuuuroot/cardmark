"""v3.10.438: big-deck performance (plain words).

The phone scanned all 20,000 cards for every MC question
(~100ms/question locally; desktop sampled a batch since
v3.7.5, the phone missed it).  Mobile now samples the same
batch and only scans the rest when the batch cannot fill
the options, so small decks / no-distractor stay exact.
Entering MC/exam counted the deck seven ways (~150ms);
four mutually different valid entries now prove every
askable card buildable (a card blocks at most one witness
per field), with exact counting kept for constrained
pools.  Locally at 20,000 cards: question ~100ms -> ~3ms,
entering the mode ~150ms -> ~7ms.
"""
import pathlib
import random
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def exact_buildable(cards, pool, reverse=False):
    out = []
    for card in cards:
        if not f._card_speech(card, not reverse):
            continue
        a_key = f._card_normalized(card, not reverse)
        q_key = f._card_normalized(card, reverse)
        for entry in pool:
            clean, key = f._card_speech_norm(entry, not reverse)
            if not clean or not key:
                continue
            if entry.id == card.id or key == a_key:
                continue
            if q_key and f._card_normalized(
                    entry, reverse) == q_key:
                continue
            out.append(card)
            break
    return out


class V310438Performance(unittest.TestCase):
    def test_witness_fast_path_matches_exact(self):
        rng = random.Random(438)
        questions = ["q1", "q2", "q3", "", "![x](y)",
                     "Paris", "paris!"]
        answers = ["a1", "a2", "a3", "", "!!!",
                   "![cat](data:x)", "Paris, France"]
        for _ in range(600):
            pool = [f.Card(rng.choice(questions),
                           rng.choice(answers))
                    for _ in range(rng.randrange(0, 10))]
            cards = [f.Card(rng.choice(questions),
                            rng.choice(answers))
                     for _ in range(rng.randrange(0, 7))]
            for reverse in (False, True):
                self.assertEqual(
                    f.mc_buildable_cards(
                        cards, pool, reverse=reverse),
                    exact_buildable(cards, pool, reverse))

    def test_big_deck_all_buildable_photo_card_not(self):
        cards = [f.Card("question %d" % i, "answer %d" % i)
                 for i in range(2000)]
        photo = f.Card("這是什麼?",
                       "![cat](data:image/png;base64,AAAA)")
        got = f.mc_buildable_cards(cards + [photo], cards)
        self.assertEqual(len(got), 2000)
        # Mostly-duplicate pool: exact counting still says
        # no distractor exists for the duplicated answer.
        dup = [f.Card("q%d" % i, "same") for i in range(50)]
        self.assertEqual(f.mc_buildable_cards(dup, dup), [])
        rare = dup + [f.Card("qx", "other")]
        self.assertEqual(
            len(f.mc_buildable_cards(rare, rare)), 51)

    def test_mobile_samples_batch_with_exact_fallback(self):
        js = read("mobile", "app.js")
        self.assertIn("v3.10.438: sample a small batch first",
                      js)
        self.assertIn("Math.max(64, need * 16)", js)
        self.assertIn(
            "if (sameTag.length + other.length < "
            "Math.max(need, 1))", js)
        self.assertIn("v3.10.438 witness fast path", js)
        self.assertIn("witnesses.length === 4", js)
        # Desktop prompt key hoisted out of the scan loop.
        core = read("flashdrill.py")
        self.assertIn("Hoisted (v3.10.438)", core)
        self.assertEqual(
            core.count("prompt_key = _card_normalized("), 1)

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
