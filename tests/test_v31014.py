import pathlib, re, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p): return ROOT.joinpath(*p).read_text(encoding="utf-8")

class V31014(unittest.TestCase):
    def test_version_global(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile", "app.js"))

    def test_release_notes_dedupe_both_workflows(self):
        for wf, kind in (("build-apk.yml", "apk"), ("build-exe.yml", "exe")):
            body = read(".github", "workflows", wf)
            # per-version section marker in the notes heredoc
            self.assertIn(f"<!-- cardmark-notes:{kind}:__VERSION__ -->", body, wf)
            # append stays (never overwrite the other section)
            self.assertIn("append_body: true", body, wf)
            self.assertIn("body_path: release-notes.md", body, wf)
            # stale intermediate run: notes not naming tag -> no append
            self.assertIn("skipping stale append", body, wf)
            self.assertIn('grep -q -- "- \\*\\*v${TAG#v} —"', body, wf)
            # duplicate re-run: marker already in body -> no append
            self.assertIn("skipping duplicate append", body, wf)
            self.assertIn(f'"cardmark-notes:{kind}:${{TAG#v}}"', body, wf)
            self.assertIn('gh release view "$TAG" --json body', body, wf)
            self.assertIn("GH_TOKEN: ${{ github.token }}", body, wf)
            self.assertIn(": > release-notes.md", body, wf)
            # notes head is current version, capped, bilingual pointer
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            first = body.split("- **v", 1)[1].split("\n")[0]
            self.assertIn("牌組封面＋今日推薦", first, wf)

    def test_icon_evidence(self):
        self.assertEqual(len(app.ICONS), 56)
        self.assertEqual(len(app.CONTROL_ICONS), 86)
        self.assertEqual(len(app.BADGE_ICONS), 12)
        for glyph in list(app.CONTROL_ICONS.values()) + list(app.BADGE_ICONS.values()):
            self.assertIn(glyph, app.ICONS)
        js = read("mobile", "app.js")
        m = re.search(r"const SVG_ICON_PATHS = \{(.*?)\n\};", js, re.S)
        self.assertIsNotNone(m)
        names = re.findall(r"^\s{2}(\w+):", m.group(1), re.M)
        self.assertEqual(len(names), 34, names)
        html = read("mobile", "index.html")
        icons = re.findall(r'data-icon="([^"]+)"', html)
        self.assertEqual(len(icons), 26)
        self.assertEqual(len(set(icons)), 26)

    def test_mobile_remote_lock_and_exam_fixes(self):
        js = read("mobile", "app.js")
        self.assertIn("function remoteAssessmentBlocked()", js)
        # reveal/next/hint/mc/learn/switch/folder all guarded
        self.assertGreaterEqual(js.count("remoteAssessmentBlocked()"), 8)
        self.assertIn('practiceKind === "exam" || practiceKind === "mc") return;', js)
        self.assertIn("pendingExamAnswer = { card, ok, exam }", js)
        self.assertIn("pendingExamAnswer.exam === exam", js)
        self.assertIn("if (mcAnswered) return;", js)
        # new-deck imports de-dupe within file only
        self.assertIn("sep.term, sep.card, []", js)
        self.assertIn("await readImportFileText(file), ext, []", js)
        self.assertIn("headerBlock", js)

    def test_desktop_speak_answer_guarded(self):
        src = read("flashdrill_app.py")
        self.assertIn('if which == "answer" and not session.revealed:',
                      src)
        self.assertIn('self._speak("question",', src)

    def test_desktop_edit_exam_cli_fixes(self):
        src = read("flashdrill_app.py")
        self.assertIn("Migrate old -> new", src)
        self.assertIn("verify EVERY card can", src)
        self.assertIn("shown_tags", src)
        core = read("flashdrill.py")
        self.assertIn("an empty import must not overwrite", core)

    def test_changelog_honest_and_reveal_rule(self):
        log = read("CHANGELOG.md")
        head = log.split("## [3.10.13]")[0]
        self.assertIn("## [3.10.25]", head)
        self.assertIn("hit-test", head)
        self.assertIn("AAB", head)
        self.assertIn("Only the Show-answer button reveals", head)
        self.assertIn("只有按「顯示答案」", head)

if __name__ == "__main__":
    unittest.main()
