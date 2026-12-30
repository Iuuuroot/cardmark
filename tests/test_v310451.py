"""v3.10.451: plain-words sweep.

Leftover jargon said what it meant nowhere: English
"Leech"/"Leeches" (zh already said 常答錯), recovery
"quarantined"/「隔離備份」, 「預設參數」, plan 「配額」,
exam 「評量」, 「本地解析」, 「恢復排程」, Big5/GB18030
codes, and bare SM-2/FSRS schedule buttons.  All now
say it in everyday words, phone and desktop.
"""
import pathlib
import unittest

import flashdrill

ROOT = pathlib.Path(__file__).resolve().parent.parent
JS = (ROOT / "mobile/app.js").read_text()
HTML = (ROOT / "mobile/index.html").read_text()
APP = (ROOT / "flashdrill_app.py").read_text()


class PlainWordsSweep(unittest.TestCase):
    def test_no_leftover_jargon_in_user_copy(self):
        for text in (JS, HTML, APP):
            for jargon in ("⚠ Leech", '"Leeches"', "quarantined and reset", "Damaged data quarantined",
                           "logged FSRS", "隔離", "預設參數",
                           "每日配額", "評量", "本地解析",
                           "恢復排程"):
                self.assertNotIn(jargon, text)

    def test_plain_replacements_both_platforms(self):
        # Often missed, both languages/platforms.
        self.assertIn('leechBadge: "⚠ Often missed"', JS)
        self.assertIn('"mode_leeches": "Often missed"', APP)
        self.assertIn("常答錯", JS)
        # Recovery: set aside safely, not overwritten.
        self.assertIn("另外存好", JS)
        self.assertIn("set aside safely", JS)
        # Plan: how many cards per day.
        self.assertIn("每天學幾張", JS)
        self.assertIn("每天學幾張", APP)
        self.assertIn("how many cards per day", APP)
        # Encoding: likely format + UTF-8 next step.
        self.assertIn("繁體中文常見格式", JS)
        self.assertIn("另存為 UTF-8", JS)
        self.assertNotIn("（Big5/GB18030）", JS)
        # Desktop Gemini key explained like mobile.
        self.assertIn("Gemini 的鑰匙（API Key", APP)
        self.assertIn("Gemini 的鑰匙（API Key", JS)

    def test_schedule_buttons_say_what_they_do(self):
        self.assertIn('schedulerClassic: "經典排程 SM-2"', JS)
        self.assertIn('schedulerMemory: "依記憶調整 FSRS"', JS)
        self.assertIn('schedulerClassic: "Classic SM-2"', JS)
        self.assertIn(
            'schedulerMemory: "Memory-based FSRS"', JS)
        self.assertIn('data-i18n="schedulerClassic"', HTML)
        self.assertIn('data-i18n="schedulerMemory"', HTML)
        self.assertIn("經典排程 SM-2", HTML)
        self.assertIn("不確定就用經典排程", JS)
        self.assertIn("不確定就用經典排程", APP)
        self.assertIn('"Classic SM-2"', APP)
        self.assertIn('"Memory-based FSRS"', APP)

    def test_version_consistent(self):
        for name in ("package.json", "pyproject.toml"):
            self.assertIn(flashdrill.__version__,
                          (ROOT / name).read_text())
        self.assertIn(f'cardmark-v{flashdrill.__version__}',
                      (ROOT / "mobile/sw.js").read_text())
        self.assertEqual(JS.count(
            f'app_version: "{flashdrill.__version__}"'), 2)
        for name in ("build-apk.yml", "build-exe.yml"):
            top = [line for line in
                   (ROOT / ".github/workflows" / name)
                   .read_text().splitlines()
                   if "- **v" in line][0]
            self.assertIn(flashdrill.__version__, top)
            self.assertIn("plain words", top)
            self.assertIn("Gemini photo cards", top)


if __name__ == "__main__":
    unittest.main()
