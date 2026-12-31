"""v3.10.503: export re-checked, what you export comes back.

Look-alike tags exported three times, a full-width separator
inside a tag split it on re-import, a formula behind a
look-alike space exported bare, an 80-emoji filename broke
the 255-byte limit, desktop share export suggested the raw
deck name as a filename, and a full-width format name was
unknown.
"""
import pathlib
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class V310503Export(unittest.TestCase):
    def test_look_alike_tags_export_once(self):
        self.assertEqual(
            f._export_tags(["Food", "food", "Ｆｏｏｄ",
                            "straße", "STRASSE"]),
            ["Food", "straße"])
        card = f.Card("q", "a", tags=["Food", "food"])
        self.assertIn("q,a,Food,,", f.export_cards([card], "csv"))
        self.assertEqual(f.export_cards([card], "anki"),
                         "#separator:tab\n#html:true\nq\ta\tFood\n")

    def test_full_width_separator_and_hash_in_tag(self):
        self.assertEqual(
            f._export_tags(["a，b", "a；b", "a｜b", "＃x", "#x"]),
            ["a_b", "x"])
        card = f.Card("q", "a", tags=["a，b"])
        back, _ = f.parse_import_text(
            f.export_cards([card], "csv"))
        self.assertEqual(back[0].tags, ["a_b"])

    def test_formula_behind_look_alike_space(self):
        for lead in (" ", "\u00a0", "\u3000", "\ufeff",
                     "\u200b", "\v", "\f"):
            cell = lead + "=SUM(A1)"
            escaped = f._csv_escape_cell(cell)
            # v3.10.568: VT / FF are line breaks inside the
            # cell now, so they export as \n (still escaped
            # as a formula, still unescaped on import).
            shown = ("\n" if lead in ("\v", "\f")
                     else lead) + "=SUM(A1)"
            self.assertEqual(escaped, "'" + shown, repr(lead))
            self.assertEqual(
                f._csv_unescape_cell(escaped), shown)
        # A plain signed number behind one stays a number.
        self.assertEqual(f._csv_escape_cell("\u00a0-5"),
                         "\u00a0-5")
        self.assertEqual(f._csv_escape_cell("apple"), "apple")

    def test_safe_export_filename(self):
        self.assertEqual(f.safe_export_filename("a/b:c"),
                         "a-b-c")
        self.assertEqual(f.safe_export_filename("CON"), "_CON")
        self.assertEqual(f.safe_export_filename("com¹"),
                         "_com¹")
        self.assertEqual(f.safe_export_filename(""), "cardmark")
        self.assertEqual(f.safe_export_filename("..."), "cardmark")
        name = f.safe_export_filename("😀" * 80)
        self.assertLessEqual(len(name.encode("utf-8")), 180)
        self.assertTrue(name.endswith("😀"))
        app = read("flashdrill_app.py")
        self.assertIn("flashdrill.safe_export_filename(", app)
        self.assertNotIn(
            'initialfile=f"{pack[\'name\']}.cardmark.json"',
            app)

    def test_format_look_alike_spelling(self):
        card = f.Card("q", "a")
        for fmt in ("csv", ".csv", "csv.", "ＣＳＶ",
                    "．ｃｓｖ", " Csv "):
            self.assertIn("question",
                          f.export_cards([card], fmt), fmt)
        self.assertIn("q\ta", f.export_cards([card], "ＡＮＫＩ"))
        with self.assertRaises(ValueError):
            f.export_cards([card], "nope")

    def test_mobile_mirror(self):
        js = read("mobile", "app.js")
        self.assertIn("cleanTagName(text) || text", js)
        self.assertIn("[\\s;,，、；｜\"']+", js)
        self.assertIn("size + width > 180", js)
        self.assertIn("com[1-9¹²³]", js)

    def test_version_consistent(self):
        version = f.__version__
        self.assertIn(f'"version": "{version}"',
                      read("package.json"))
        self.assertIn(f'version = "{version}"',
                      read("pyproject.toml"))
        self.assertIn(f"cardmark-v{version}",
                      read("mobile", "sw.js"))
        self.assertEqual(
            read("mobile", "app.js").count(
                f'app_version: "{version}"'), 2)
        self.assertIn(f"## [{version}]", read("CHANGELOG.md"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            notes = read(".github", "workflows", wf)
            self.assertIn(f"v{version} — ",
                          notes)
            self.assertIn("plain words", notes)
            self.assertIn("Gemini photo cards", notes)


if __name__ == "__main__":
    unittest.main()
