"""v3.10.563: copy re-checked, one reads as one and the
README names the modes that exist.

Count copy with a word in front still said "1 missed
card(s) / 1 pairable pair(s) / 1 active days / 1 new cards
are ready / 1 damaged entries … were skipped", direct
import/CLI copy said "Imported 1 card(s) / 1 duplicate(s) /
1 duplicate note(s) skipped / 1 more warnings", and the
Chinese README advertised the deleted Write/Spell/Test/
Blocks modes.  Old "(s)" bulk warnings still parse.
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


class DesktopCountCopy(unittest.TestCase):
    def test_adjective_counts_singularise(self):
        t = app.translate
        self.assertIn("Only 1 pairable pair —",
                      t("en", "match_unavailable", pairs=1))
        self.assertIn("Only 2 pairable pair(s) —",
                      t("en", "match_unavailable", pairs=2))
        self.assertIn(
            "1 cover (hidden until you flip it); it is kept",
            t("en", "edit_occ_kept", n=1))
        self.assertIn("2 cover(s) (hidden", 
                      t("en", "edit_occ_kept", n=2))

    def test_direct_import_copy(self):
        card = f.Card("q", "a")
        summary = f.import_summary(
            [card], ["duplicate question skipped: q",
                     "something odd", "...and 1 more warning"])
        self.assertEqual(summary["headline_en"],
                         "Imported 1 card; 1 skipped")
        self.assertIn("1 duplicate", summary["detail_en"])
        self.assertIn("1 other warning", summary["detail_en"])
        self.assertIn("1 more warning not shown",
                      summary["detail_en"])
        self.assertNotIn("(s)", summary["detail_en"])
        capped = f._cap_import_warnings(["w"] * 101)
        self.assertIn("... and 1 more warning suppressed",
                      capped[-1])
        self.assertEqual(f._count_noun(1, "card"), "card")
        self.assertEqual(f._count_noun(2, "card"), "cards")

    def test_bulk_warnings_singular_and_old_spelling(self):
        for text in ("1 duplicate note skipped",
                     "1 duplicate note(s) skipped",
                     "1 card already in your decks skipped",
                     "1 card(s) already in your decks skipped",
                     "1 note with empty question/answer skipped",
                     "1 image-only card skipped",
                     "1 image-occlusion note skipped"):
            summary = f.import_summary([], [text])
            self.assertEqual(summary["skipped"], 1, text)


class MobileMirror(unittest.TestCase):
    def test_mobile_copy(self):
        script = (
            "const m=require('./mobile/app.js');"
            "const one=(s,v)=>m.singularizeCountCopy(s,v);"
            "console.log(JSON.stringify(["
            "one('{n} missed card(s) saved',{n:1}),"
            "one('{days} active days',{days:1}),"
            "one('{n} new cards are ready',{n:1}),"
            "one('{n} damaged entries in saved data were skipped',{n:1}),"
            "m.capImport([],Array.from({length:101},(_,i)=>'w'+i))"
            ".warnings.at(-1)]))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [
            "{n} missed card saved", "{days} active day",
            "{n} new card is ready",
            "{n} damaged entry in saved data was skipped",
            "...and 1 more warning"])


class ReadmeModes(unittest.TestCase):
    def test_readme_names_existing_modes(self):
        readme = read("README.md")
        self.assertNotIn("**書寫**、**拼字**、**測驗**產生器、**方塊**",
                         readme)
        self.assertNotIn("學習／配對／書寫／", readme)
        self.assertIn("學習／選擇題／", readme)
        self.assertIn("「更多」→「更多主題」選 24 套柔和主題",
                      readme)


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
            text = read(".github", "workflows", wf)
            self.assertIn(f"v{version} —", text)
            self.assertIn("plain words", text)


if __name__ == "__main__":
    unittest.main()
