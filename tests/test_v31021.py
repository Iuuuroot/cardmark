import pathlib, re, unittest
import flashdrill, flashdrill_app as app
_V = flashdrill.__version__
ROOT = pathlib.Path(__file__).resolve().parents[1]
def read(*p):
    # Normalize CRLF (Windows checkout) so \n patterns match everywhere.
    return ROOT.joinpath(*p).read_text(
        encoding="utf-8").replace("\r\n", "\n")

class V31021(unittest.TestCase):
    def test_version_and_notes(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        self.assertIn(f"cardmark-v{_V}", read("mobile", "sw.js"))
        self.assertIn(f'app_version: "{_V}"', read("mobile", "app.js"))
        for wf in ("build-apk.yml", "build-exe.yml"):
            body = read(".github", "workflows", wf)
            notes = re.findall(r"- \*\*v(\d+\.\d+\.\d+) —", body)
            self.assertEqual(notes[0], _V, wf)
            self.assertLessEqual(len(notes), 8, wf)
            self.assertIn("牌組封面＋今日推薦", body)
        log = read("CHANGELOG.md")
        entry = log[log.index("## [3.10.25]"):log.index("## [3.10.20]")]
        self.assertIn("reminder copy", entry)
        self.assertIn("提醒文案", entry)
        self.assertIn("Show-answer", entry)
        self.assertIn("不顯示、不晃動", entry)

    def test_reminder_copy_has_no_emoji_prefix(self):
        js = read("mobile", "app.js")
        for m in re.finditer(r'reminder\w+: "([^"]*)"', js):
            first = m.group(1)[:1]
            self.assertTrue(first.isalnum() or first in "{一今連學已照",
                            m.group(0))
        self.assertIn('reminderStreakRisk: "{streak} days', js)
        self.assertIn('reminderDueToday: "{due} cards', js)

    def test_save_delete_flush_before_success(self):
        js = read("mobile", "app.js")
        self.assertIn("function flushOrWarn()", js)
        for ok in ('toast(t("cardSaved"))', 'toast(t("added"))',
                   'toast(t("cardDeleted"),',
                   'toast(t("cardsDeleted"',
                   'toast(t("folderDeleted"))',
                   'toast(t("folderSaved"))',
                   'toast(t("planSaved"))',
                   'toast(t("coverSaved"))'):
            at = js.index(ok)
            self.assertIn("flushOrWarn()", js[max(0, at-400):at], ok)
        # No bare (unguarded) success toast left: the guarded form
        # `if (flushOrWarn()) toast(t("cardSaved"));` then start()
        # is correct; only a line-leading toast would be bare.
        self.assertNotIn('\n      toast(t("cardSaved"));\n      start',
                         js)
        self.assertIn(
            'if (flushOrWarn()) toast(t("cardSaved"));\n'
            '      start(card);', js)

    def test_sw_atomic_shell(self):
        sw = read("mobile", "sw.js")
        self.assertIn("SHELL.map((url) => cache.match(url))", sw)
        # v3.10.546: the non-core fill borrows only from
        # older cardmark caches, never the global match
        # (another app on this origin / a newer update).
        self.assertIn("matchOlder(url).then((hit)", sw)
        self.assertNotIn("caches.match(url)", sw)
        self.assertNotIn("caches.match(e.request", sw)
        # v3.10.497: fetch goes through matchShell (current
        # cache first, previous only for an evicted entry).
        self.assertIn("function matchShell(request)", sw)
        self.assertIn("cache.match(request", sw)

    def test_icon_evidence_and_reveal_rule(self):
        html = read("mobile", "index.html")
        css = read("mobile", "style.css")
        data_icons = set(re.findall(r'data-icon="([a-z]+)"', html))
        glyphs = set(re.findall(
            r'\[data-icon="([a-z]+)"\][^{]*\{[^}]*--glyph', css,
            re.S))
        self.assertEqual(len(data_icons), 28)
        self.assertEqual(data_icons, glyphs)
        js = read("mobile", "app.js")
        registry = re.search(
            r"SVG_ICON_PATHS = \{(.*?)\n\};", js, re.S).group(1)
        names = re.findall(r"^\s{2}(\w+):", registry, re.M)
        self.assertEqual(len(names), 34)
        for name in app.CONTROL_ICONS.values():
            self.assertIn(name, app.ICONS)
        for name in app.BADGE_ICONS.values():
            self.assertIn(name, app.ICONS)
        self.assertEqual(len(app.ICONS), 56)
        self.assertIn(
            '$("reveal").addEventListener("click", revealAnswer);',
            js)
        self.assertNotIn('cardEl.addEventListener("click"', js)

if __name__ == "__main__":
    unittest.main()
