"""v3.9.1 round-1 audit regression (P1 1-8 + P2 9-17).

Data safety: quarantine failure holds the damaged original
and blocks saves; total-loss state quarantines; backup merge
renames same-named decks and damaged backup fields reject.
Answer rules: games locked mid-assessment/Learn/MC, speech
never leaks the answer side, typed hint/next truly disabled.
Interaction: closing sheets intercept taps.  Plus the P2
polish sweep.  Only the Show-answer button reveals.
"""
import json
import pathlib
import subprocess
import unittest

import flashdrill
_V = flashdrill.__version__

ROOT = pathlib.Path(__file__).resolve().parent.parent


def read(*parts):
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def node_eval(script):
    out = subprocess.run(
        ["node", "-e", script], cwd=ROOT, capture_output=True,
        text=True, timeout=60)
    if out.returncode != 0:
        raise AssertionError(out.stderr)
    return json.loads(out.stdout)


class PureHelperTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = node_eval(r"""
const m = require("./mobile/app.js");
const throws = (fn) => { try { fn(); return false; }
                         catch (e) { return /damaged/.test(e.message); } };
const store = { data: {}, setItem(k, v) { this.data[k] = v; } };
const full = { setItem() { throw new Error("quota"); } };
const backup = { kind: "cardmark-backup", backup_version: 1,
  stats: { a: { right: 1 } }, daily: { "2026-12-27": {} },
  decks: [{ name: "英文", cards: [{ q: "q", a: "a" }] }] };
console.log(JSON.stringify({
  // 1 quarantine attempt reporting
  qOk: m.attemptQuarantine(store, "k", "raw"),
  qStored: store.data["k.corrupt"],
  qFail: m.attemptQuarantine(full, "k", "raw"),
  // 2 total-loss heal -> null; legit empty deck survives
  healJunkDecks: m.healState({ decks: ["junk", 42] }),
  healBlankCards: m.healState(
    { decks: [{ name: "a", cards: [{ q: "", a: "" }] }] }),
  healEmptyDeck: m.healState(
    { decks: [{ name: "a", cards: [] }] }).decks.length,
  healLegacyRescue: m.healState(
    { decks: ["junk"], cards: [{ q: "q", a: "a" }] }).cards.length,
  healPartial: m.healState({ decks: [
    { name: "a", cards: [{ q: "q", a: "a" }] }, "junk"] }).decks.length,
  // 3 backup strictness + merge rename + summary
  badStats: throws(() => m.parseBackup(
    { ...backup, stats: "junk" })),
  badDaily: throws(() => m.parseBackup(
    { ...backup, daily: [] })),
  badDecks: throws(() => m.parseBackup(
    { ...backup, decks: "junk" })),
  // v3.10.399: decks: [] is legal (no-decks backup); it
  // parses to an empty list and restore keeps local decks.
  emptyDecks: m.parseBackup(
    { ...backup, decks: [] }).decks,
  lostCards: throws(() => m.parseBackup({ ...backup,
    decks: [{ name: "x", cards: [{ q: "", a: "" }] }] })),
  desktopBackup: m.parseBackup({ kind: "cardmark-backup",
    backup_version: 1, stats: {}, daily: {} }).decks,
  mergePlan: m.planBackupDeckMerge(["英文", "英文 (2)"],
    [{ name: "英文", cards: [{ q: "n", a: "n" }] },
     { name: "數學", cards: [] }]),
  summary: m.backupSummary(m.parseBackup(backup)),
  // 4/7 game entry lock kinds
  gameKinds: ["exam", "test", "typed", "learn", "mc"].map(
    (k) => m.gameEntryBlockedKind({ [k]: {} })),
  gameFree: m.gameEntryBlockedKind({}),
  // 5 speech resolver
  speakAnswerHidden: m.speakableText({ card: { q: "Q", a: "A" },
    which: "answer", revealed: false }),
  speakAnswerShown: m.speakableText({ card: { q: "Q", a: "A" },
    which: "answer", revealed: true }),
  speakReverse: m.speakableText({ card: { q: "apple", a: "蘋果" },
    which: "question", revealed: false, learnPrompt: "蘋果" }),
  // 9 slot lock / 12 transform / 15 size / 16 due
  slotLocked: m.slotInputLocked(1000, 900),
  slotFree: m.slotInputLocked(1000, 1100),
  slotMs: m.SLOT_SWAP_LOCK_MS,
  tyMatrix: m.transformTranslateY("matrix(1, 0, 0, 1, 0, 28)"),
  ty3d: m.transformTranslateY(
    "matrix3d(1,0,0,0,0,1,0,0,0,0,1,0,0,14.5,0,1)"),
  tyNone: m.transformTranslateY("none"),
  tooLarge: m.importFileTooLarge(100, 50),
  sizeOk: m.importFileTooLarge(50, 50),
  dueImpossible: m.dueDayKey({ due: "2026-02-31" }),
  dueLeap: m.dueDayKey({ due: "2024-02-29" }),
  dueImpossibleIsDue: m.isDueOn({ due: "2026-02-31" },
                                "2026-02-01"),
}));
""")

    def test_1_quarantine_failure_reported(self):
        self.assertEqual(self.r["qOk"], {"ok": True, "held": None})
        self.assertEqual(self.r["qStored"], "raw")
        self.assertFalse(self.r["qFail"]["ok"])
        self.assertEqual(self.r["qFail"]["held"],
                         {"key": "k", "raw": "raw"})

    def test_2_total_loss_quarantines(self):
        self.assertIsNone(self.r["healJunkDecks"])
        self.assertIsNone(self.r["healBlankCards"])
        self.assertEqual(self.r["healEmptyDeck"], 1)
        self.assertEqual(self.r["healLegacyRescue"], 1)
        self.assertEqual(self.r["healPartial"], 1)

    def test_3_backup_strict_and_rename(self):
        for key in ("badStats", "badDaily", "badDecks",
                    "lostCards"):
            self.assertTrue(self.r[key], key)
        self.assertEqual(self.r["emptyDecks"], [])
        self.assertIsNone(self.r["desktopBackup"])
        names = [d["name"] for d in self.r["mergePlan"]["decks"]]
        self.assertEqual(names, ["英文 (3)", "數學"])
        self.assertEqual(self.r["mergePlan"]["renamed"],
                         [{"from": "英文", "to": "英文 (3)"}])
        self.assertEqual(self.r["summary"],
                         {"decks": 1, "cards": 1,
                          "stats": 1, "daily": 1, "folders": 0,
                          "covers": 0, "dropped": 0,
                          "hasDecks": True})

    def test_3_core_daily_junk_rejects(self):
        with self.assertRaises(ValueError):
            flashdrill.parse_backup({
                "kind": "cardmark-backup", "backup_version": 1,
                "stats": {}, "daily": "junk"})
        parsed = flashdrill.parse_backup({
            "kind": "cardmark-backup", "backup_version": 1,
            "stats": {}})  # absent daily: older backup compat
        self.assertEqual(parsed["daily"], {})

    def test_4_7_game_entry_kinds(self):
        self.assertEqual(self.r["gameKinds"],
                         ["exam", "test", "typed", "learn", "mc"])
        self.assertIsNone(self.r["gameFree"])

    def test_5_speech_never_leaks(self):
        self.assertEqual(self.r["speakAnswerHidden"], "")
        self.assertEqual(self.r["speakAnswerShown"], "A")
        self.assertEqual(self.r["speakReverse"], "蘋果")

    def test_p2_helpers(self):
        self.assertTrue(self.r["slotLocked"])
        self.assertFalse(self.r["slotFree"])
        self.assertTrue(180 <= self.r["slotMs"] <= 250)
        self.assertEqual(self.r["tyMatrix"], 28)
        self.assertEqual(self.r["ty3d"], 14.5)
        self.assertEqual(self.r["tyNone"], 0)
        self.assertTrue(self.r["tooLarge"])
        self.assertFalse(self.r["sizeOk"])
        self.assertIsNone(self.r["dueImpossible"])
        self.assertEqual(self.r["dueLeap"], "2024-02-29")
        self.assertTrue(self.r["dueImpossibleIsDue"])


class WiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = read("mobile/app.js")
        cls.css = read("mobile/style.css")
        cls.html = read("mobile/index.html")
        cls.sw = read("mobile/sw.js")

    def test_1_save_blocked_and_banner(self):
        self.assertIn("const corruptHeld = new Map()", self.js)
        self.assertIn("attemptQuarantine(\n          localStorage, held.key", self.js)
        self.assertIn('showRecoveryNotice("corrupt-held")', self.js)
        self.assertIn('id="recovery-export"', self.html)
        self.assertIn('id="recovery-reset"', self.html)
        self.assertIn("cardmark-damaged-data.txt", self.js)
        # migration write must not overwrite a held main key
        self.assertIn("!corruptHeld.has(KEY)",
                      self.js)

    def test_3_backup_ui_counts_and_rename(self):
        self.assertIn("backupSummary(pendingBackup)", self.js)
        self.assertIn("planBackupDeckMerge(", self.js)
        self.assertIn("{decks} 副牌組", self.js)
        self.assertIn("{decks} decks", self.js)

    def test_4_games_guarded(self):
        for fn in ("openMatch", "openBlocks", "openSprint"):
            body = self.js.split(f"function {fn}()", 1)[1][:160]
            self.assertIn("gameEntryBlocked()", body, fn)

    def test_5_read_slow_shares_speak(self):
        self.assertIn('speak(revealed ? "answer" : "question",',
                      self.js)
        self.assertNotIn("revealed ? current().a : current().q",
                         self.js)

    def test_6_typed_disable_and_handlers(self):
        self.assertIn("answerPathLocked", self.js)
        self.assertIn('setDisabled($("hint"), true)', self.js)
        self.assertIn("TYPED_MODES.includes(practiceKind)) return;",
                      self.js)
        # dictation H still routes to its designed hint button
        self.assertIn('practiceKind === "dictation"\n        ? click("typed-hint")',
                      self.js)

    def test_8_closing_intercepts(self):
        self.assertIn(
            '[id$="-sheet"].closing,#sheet.closing'
            '{pointer-events:auto}', self.css)
        hide = self.js.split("function hideSheet(id)", 1)[1][:320]
        self.assertIn('classList.contains("closing")) return;',
                      hide)

    def test_p2_css_and_sw(self):
        # 10 scoped entrance + scrim fades
        self.assertIn('[id$="-sheet"] .sheet-card', self.css)  # v3.10.110 unified
        self.assertIn("#confirm-sheet{opacity:0}", self.css)
        self.assertIn("#confirm-sheet.show", self.css)
        # 11 transition properties + named classes
        self.assertIn("border-color .2s,opacity .2s", self.css)
        self.assertIn(".mc-option,.deck-open,.star{", self.css)
        # 13 reduced-motion leftovers
        self.assertIn(".pill.danger:active{transform:none}",
                      self.css)
        self.assertIn(
            "input[type=range]:active::-webkit-slider-thumb",
            self.css)
        # 14 SW precache bypasses HTTP cache
        self.assertIn('new Request(url, { cache: "reload" })',
                      self.sw)
        # 17 vh fallback before every dvh max-height
        self.assertEqual(
            self.css.count("dvh"),
            self.css.count("vh;max-height:") +
            self.css.count("vh);max-height:"))
        # 9/12/15 wiring
        self.assertIn("slotSwapLockUntil", self.js)
        self.assertIn("transformTranslateY(\n          getComputedStyle(card).transform)",
                      self.js)
        self.assertIn("importFileRejected(file,", self.js)
        self.assertIn("IMPORT_BACKUP_MAX_BYTES", self.js)

    def test_rules_kept(self):
        self.assertIn("html,body{overflow-x:clip}", self.css)
        self.assertIn("--icon-chip:36px", self.css)
        self.assertIn("--bg:#ffffff", self.css)
        self.assertIn("jf open huninn", self.css)
        self.assertIn("MIT", read("LICENSE"))

    def test_version_and_changelog(self):
        self.assertRegex(flashdrill.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f'__version__ = "{_V}"', read("flashdrill.py"))
        self.assertIn(f"cardmark-v{_V}", self.sw)
        self.assertIn(f'app_version: "{_V}"', self.js)
        self.assertIn(f'version = "{_V}"', read("pyproject.toml"))
        self.assertIn(f'"version": "{_V}"', read("package.json"))
        log = read("CHANGELOG.md")
        head = log.split("## [3.9.0]")[0]
        self.assertIn("## [3.9.1]", head)
        self.assertIn("Only the", head)
        self.assertIn("只有「顯示答案」", head)


if __name__ == "__main__":
    unittest.main()
