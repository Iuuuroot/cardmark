"""v3.10.561: accessibility re-checked, one dialog at a
time and errors point at the field.

Stacked sheets left the lower dialog browsable and
activatable by a screen reader under the top one (the old
sync inerted only non-sheet background), the full pages
(stats/match/blocks/sprint, all aria-modal) never isolated
the background at all, and the toast went inert under a
sheet -- it was exempted by class although it carries only
an id -- so its Undo/Update button could not be reached.
A form error was only a passing toast on the deck/folder
name, card sides and hint, split/Quizlet/share text, the
browser tag box and the test-kind group.  Every folder row
read Practice/Edit/Delete with no folder named.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill as f

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


class ModalIsolationPlan(unittest.TestCase):
    def plan(self, open_ids, stack_ids, top=None):
        script = (
            "const m=require('./mobile/app.js');"
            "console.log(JSON.stringify(m.modalIsolationPlan("
            f"{json.dumps(open_ids)},{json.dumps(stack_ids)},"
            f"{json.dumps(top)})))")
        out = subprocess.run(
            ["node", "-e", script], cwd=ROOT,
            capture_output=True, text=True, check=True)
        return json.loads(out.stdout)

    def test_nothing_open(self):
        self.assertEqual(self.plan([], []),
                         {"top": None, "inert": []})

    def test_single_page_is_top(self):
        self.assertEqual(
            self.plan(["stats-page"], ["stats-page"]),
            {"top": "stats-page", "inert": []})

    def test_stacked_sheets_lower_is_inert(self):
        self.assertEqual(
            self.plan(["more-sheet", "folder-sheet"],
                      ["more-sheet", "folder-sheet"]),
            {"top": "folder-sheet",
             "inert": ["more-sheet"]})

    def test_sheet_over_page_inerts_page(self):
        self.assertEqual(
            self.plan(["stats-page", "goal-sheet"],
                      ["stats-page", "goal-sheet"]),
            {"top": "goal-sheet",
             "inert": ["stats-page"]})

    def test_unseen_open_follows_dom_order(self):
        # Observer has not stacked it yet: DOM order decides.
        self.assertEqual(
            self.plan(["more-sheet", "theme-sheet"],
                      ["more-sheet"]),
            {"top": "theme-sheet",
             "inert": ["more-sheet"]})

    def test_explicit_top_wins_and_junk_ignored(self):
        self.assertEqual(
            self.plan(["a-sheet", "b-sheet", "a-sheet", ""],
                      ["b-sheet", "a-sheet"], "b-sheet"),
            {"top": "b-sheet", "inert": ["a-sheet"]})
        self.assertEqual(
            self.plan(["a-sheet"], [], "ghost-sheet"),
            {"top": "a-sheet", "inert": []})


class Wiring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = read("mobile", "app.js")
        cls.html = read("mobile", "index.html")

    def test_sync_covers_pages_toast_exempt(self):
        self.assertIn("function syncModalIsolation", self.app)
        self.assertNotIn("syncBackgroundInert", self.app)
        self.assertIn(
            'el.id === "toast" || el.id === "sr-announcer"',
            self.app)
        self.assertIn(
            'el.setAttribute("aria-hidden", "true")', self.app)

    def test_activate_and_deactivate_sync(self):
        # Both activate paths sync; deactivate un-isolates
        # before focus returns to the opener.
        self.assertEqual(
            self.app.count("syncModalIsolation(id);"), 2)
        at = self.app.index("function deactivateFocusTrap")
        body = self.app[at:at + 900]
        self.assertLess(body.index("syncModalIsolation();"),
                        body.index("back.focus"))

    def test_pages_activate_and_close_isolates(self):
        for page in ("stats-page", "match-page",
                     "blocks-page", "sprint-page"):
            self.assertIn(
                f'activateFocusTrap("{page}")', self.app)
        at = self.app.index("function closePage")
        body = self.app[at:at + 1400]
        self.assertIn("deactivateFocusTrap(id);", body)
        self.assertIn("el.inert = true;", body)
        self.assertIn("syncModalIsolation();", body)

    def test_form_errors_mark_the_field(self):
        for field in ("f-q", "f-a", "f-hint",
                      "deck-rename-input", "folder-name",
                      "folder-edit-name", "split-text",
                      "quizlet-text", "share-paste",
                      "browser-tag"):
            self.assertIn(f'"{field}"', self.app)
        self.assertIn("function markFieldInvalid", self.app)
        self.assertIn(
            'el.setAttribute("aria-invalid", "true")',
            self.app)
        # Typing again clears every marked field.
        clear_at = self.app.index(
            "typing again clears the invalid mark")
        clear_block = self.app[clear_at:clear_at + 600]
        for field in ("f-q", "deck-rename-input",
                      "folder-name", "split-text",
                      "share-paste", "browser-tag"):
            self.assertIn(f'"{field}"', clear_block)

    def test_test_kind_group_marked_and_described(self):
        self.assertIn(
            'id="test-kind-grid" class="test-kind-grid" '
            'role="group" aria-labelledby="test-kinds-label" '
            'aria-describedby="test-hint"', self.html)
        self.assertIn(
            '$("test-kind-grid").setAttribute(\n'
            '        "aria-invalid", "true");', self.app)
        self.assertIn(
            '"#test-kind-grid .test-kind:not(:disabled)"',
            self.app)

    def test_bulk_no_selection_focuses_first_box(self):
        self.assertEqual(
            self.app.count(
                '"#browser-list input[type=checkbox]"'), 3)

    def test_folder_buttons_name_the_folder(self):
        for key in ("folderPractice", "folderEdit",
                    "folderDelete"):
            self.assertIn(
                f't("{key}") + "\\uFF1A" + folder.name',
                self.app)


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
