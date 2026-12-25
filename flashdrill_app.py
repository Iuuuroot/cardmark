#!/usr/bin/env python3
"""md-flashdrill desktop GUI — the Windows ``.exe`` entry point.

Zero dependencies: the interface is built with the standard-library
``tkinter`` toolkit and every piece of flashcard logic (parsing, SM-2
scheduling, filtering, export, statistics) is imported from the
:mod:`flashdrill` core module.  Nothing is duplicated here.

Run it directly during development::

    python flashdrill_app.py

or build the standalone Windows executable with ``BUILD_WINDOWS_EXE.bat``
(PyInstaller ``--onefile --windowed``).  The bundled ``sample_deck.md``
and ``examples/`` decks are embedded with ``--add-data`` and located at
runtime through :func:`resource_path`, which understands PyInstaller's
``sys._MEIPASS`` extraction directory.

The session logic lives in :class:`SessionController` and
:class:`AppState`, neither of which touches a single Tk widget, so the
whole behaviour is unit-testable headlessly (see ``tests/``).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path
from typing import Callable, Optional, Sequence

import flashdrill
from flashdrill import Card

try:  # tkinter is part of the standard library but may be absent on
    import tkinter as tk  # some minimal Linux installs; the controller
    from tkinter import filedialog, messagebox, scrolledtext, ttk
except ImportError:  # pragma: no cover - exercised only without Tk
    tk = None  # type: ignore[assignment]
    filedialog = messagebox = scrolledtext = ttk = None  # type: ignore[assignment]

__version__ = flashdrill.__version__

APP_NAME = "md-flashdrill"

# ---------------------------------------------------------------------------
# Paths: bundled resources, per-user data, settings
# ---------------------------------------------------------------------------

def resource_path(*parts: str) -> Path:
    """Locate a bundled resource in both dev and PyInstaller modes."""
    base = getattr(sys, "_MEIPASS", None)
    root = Path(base) if base else Path(__file__).resolve().parent
    return root.joinpath(*parts)


def builtin_deck_paths() -> list[Path]:
    """Decks shipped inside the executable (sample + examples)."""
    paths: list[Path] = []
    sample = resource_path("sample_deck.md")
    if sample.exists():
        paths.append(sample)
    examples = resource_path("examples")
    if examples.is_dir():
        paths.extend(sorted(examples.glob("*.md")))
    return paths


def app_data_dir(env: Optional[dict] = None, platform: Optional[str] = None,
                 home: Optional[Path] = None) -> Path:
    """Per-user data directory for stats and settings.

    Windows: ``%APPDATA%/md-flashdrill``; macOS:
    ``~/Library/Application Support/md-flashdrill``; Linux:
    ``$XDG_DATA_HOME/md-flashdrill`` or ``~/.local/share/md-flashdrill``.
    ``FLASHDRILL_HOME`` overrides everything (used by tests and dev runs).
    """
    env = os.environ if env is None else env
    platform = sys.platform if platform is None else platform
    home = Path.home() if home is None else home

    override = env.get("FLASHDRILL_HOME")
    if override:
        return Path(override)
    if platform.startswith("win"):
        appdata = env.get("APPDATA")
        base = Path(appdata) if appdata else home / "AppData" / "Roaming"
        return base / APP_NAME
    if platform == "darwin":
        return home / "Library" / "Application Support" / APP_NAME
    xdg = env.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else home / ".local" / "share"
    return base / APP_NAME


def default_stats_path(env: Optional[dict] = None, **kwargs) -> Path:
    """Stats file location; ``FLASHDRILL_STATS_FILE`` wins when set."""
    env = os.environ if env is None else env
    override = env.get("FLASHDRILL_STATS_FILE")
    if override:
        return Path(override)
    return app_data_dir(env=env, **kwargs) / "stats.json"


def settings_path(env: Optional[dict] = None, **kwargs) -> Path:
    return app_data_dir(env=env, **kwargs) / "settings.json"


def load_settings(path: Optional[Path] = None) -> dict:
    path = path or settings_path()
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_settings(settings: dict, path: Optional[Path] = None) -> None:
    path = path or settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2, ensure_ascii=False),
                    encoding="utf-8")


# ---------------------------------------------------------------------------
# Bilingual UI strings (default: Traditional Chinese)
# ---------------------------------------------------------------------------

STRINGS: dict[str, dict[str, str]] = {
    "zh": {
        "title": "md-flashdrill — Markdown 字卡練習",
        "open_files": "開啟牌組…",
        "open_folder": "開啟資料夾…",
        "load_examples": "載入內建範例",
        "language": "語言",
        "mode": "模式",
        "mode_all": "全部",
        "mode_due": "到期複習",
        "mode_missed": "錯題複習",
        "tag": "標籤",
        "all_tags": "全部標籤",
        "shuffle": "洗牌",
        "reverse": "反向",
        "type_answer": "打字作答",
        "start": "開始／重新開始",
        "reveal": "顯示答案（空白鍵）",
        "grade_again": "1 再來一次",
        "grade_hard": "2 困難",
        "grade_good": "3 良好",
        "grade_easy": "4 簡單",
        "stats": "統計",
        "export_csv": "匯出 CSV",
        "export_anki": "匯出 Anki TSV",
        "check": "檢查牌組",
        "question": "題目",
        "answer": "答案",
        "your_answer": "你的答案：",
        "check_answer": "核對答案",
        "correct": "✓ 答對了！",
        "not_quite": "✗ 不太對，正確答案在上面。",
        "no_cards": "沒有符合條件的卡片。請開啟牌組，或調整模式／標籤。",
        "no_deck": "尚未載入牌組。開啟 Markdown 檔案，或載入內建範例開始練習。",
        "loaded": "已載入 {cards} 張卡（{files} 個檔案）",
        "progress": "第 {current} / {total} 張",
        "streak": "連勝 {streak} · 正確率 {accuracy}",
        "session_done": "練習完成！",
        "summary": "共複習 {reviewed} 張：答對 {correct}、錯過 {missed}"
                   "（正確率 {accuracy}），最佳連勝 {best}，用時 {elapsed}。",
        "stats_title": "統計面板",
        "check_title": "牌組檢查結果",
        "check_ok": "✓ 沒有問題，共 {cards} 張卡。",
        "export_done": "已匯出 {cards} 張卡到 {path}",
        "open_deck_title": "選擇 Markdown 牌組",
        "open_folder_title": "選擇牌組資料夾",
        "save_export_title": "儲存匯出檔案",
        "stat_total": "總卡數",
        "stat_reviewed": "已複習",
        "stat_due": "到期",
        "stat_missed": "錯題",
        "stat_accuracy": "生涯正確率",
        "stat_tags": "標籤統計",
        "next_review": "下次複習：{days} 天後（{due}）",
    },
    "en": {
        "title": "md-flashdrill — Markdown Flashcard Drills",
        "open_files": "Open decks…",
        "open_folder": "Open folder…",
        "load_examples": "Load built-in examples",
        "language": "Language",
        "mode": "Mode",
        "mode_all": "All cards",
        "mode_due": "Due review",
        "mode_missed": "Missed cards",
        "tag": "Tag",
        "all_tags": "All tags",
        "shuffle": "Shuffle",
        "reverse": "Reverse",
        "type_answer": "Type answer",
        "start": "Start / Restart",
        "reveal": "Show answer (Space)",
        "grade_again": "1 Again",
        "grade_hard": "2 Hard",
        "grade_good": "3 Good",
        "grade_easy": "4 Easy",
        "stats": "Statistics",
        "export_csv": "Export CSV",
        "export_anki": "Export Anki TSV",
        "check": "Check deck",
        "question": "Question",
        "answer": "Answer",
        "your_answer": "Your answer:",
        "check_answer": "Check answer",
        "correct": "✓ Correct!",
        "not_quite": "✗ Not quite — the correct answer is above.",
        "no_cards": "No cards match. Open a deck or adjust mode/tag filters.",
        "no_deck": "No deck loaded yet. Open Markdown files or load the "
                   "built-in examples to begin.",
        "loaded": "Loaded {cards} card(s) from {files} file(s)",
        "progress": "Card {current} / {total}",
        "streak": "Streak {streak} · Accuracy {accuracy}",
        "session_done": "Session complete!",
        "summary": "Reviewed {reviewed} card(s): {correct} right, "
                   "{missed} missed ({accuracy} accuracy), best streak "
                   "{best}, time {elapsed}.",
        "stats_title": "Statistics",
        "check_title": "Deck check results",
        "check_ok": "✓ No problems found in {cards} card(s).",
        "export_done": "Exported {cards} card(s) to {path}",
        "open_deck_title": "Choose Markdown decks",
        "open_folder_title": "Choose a deck folder",
        "save_export_title": "Save export file",
        "stat_total": "Total cards",
        "stat_reviewed": "Reviewed",
        "stat_due": "Due",
        "stat_missed": "Missed",
        "stat_accuracy": "Lifetime accuracy",
        "stat_tags": "Tags",
        "next_review": "Next review in {days} day(s) ({due})",
    },
}

MODES = ("all", "due", "missed")


def translate(language: str, key: str, **kwargs) -> str:
    text = STRINGS.get(language, STRINGS["zh"]).get(key, key)
    return text.format(**kwargs) if kwargs else text


# ---------------------------------------------------------------------------
# Session controller (no Tk dependencies — fully unit-testable)
# ---------------------------------------------------------------------------

class SessionController:
    """One drill session over a fixed queue of cards."""

    def __init__(
        self,
        cards: Sequence[Card],
        stats: dict[str, dict],
        *,
        reverse: bool = False,
        type_mode: bool = False,
        on_grade: Optional[Callable[[Card, int, dict], None]] = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.cards = list(cards)
        self.stats = stats
        self.reverse = reverse
        self.type_mode = type_mode
        self.on_grade = on_grade
        self._clock = clock
        self._started = clock()
        self.index = 0
        self.revealed = False
        self.reviewed = 0
        self.correct = 0
        self.streak = 0
        self.best_streak = 0
        self.last_typed_correct: Optional[bool] = None

    # -- state ---------------------------------------------------------
    @property
    def total(self) -> int:
        return len(self.cards)

    @property
    def current(self) -> Optional[Card]:
        return self.cards[self.index] if self.index < self.total else None

    @property
    def finished(self) -> bool:
        return self.current is None

    @property
    def progress(self) -> float:
        return (self.reviewed / self.total) if self.total else 1.0

    @property
    def accuracy(self) -> float:
        return (self.correct / self.reviewed) if self.reviewed else 0.0

    @property
    def prompt(self) -> str:
        card = self.current
        if card is None:
            return ""
        return card.answer if self.reverse else card.question

    @property
    def expected(self) -> str:
        card = self.current
        if card is None:
            return ""
        return card.question if self.reverse else card.answer

    # -- actions -------------------------------------------------------
    def reveal(self) -> bool:
        if self.finished:
            return False
        self.revealed = True
        return True

    def check_typed(self, typed: str) -> bool:
        """Reveal and compare a typed answer with the core normalizer."""
        if self.finished:
            return False
        self.revealed = True
        self.last_typed_correct = (
            flashdrill.normalize_answer(typed)
            == flashdrill.normalize_answer(self.expected)
        )
        return self.last_typed_correct

    def grade(self, grade: int) -> Optional[dict]:
        """Grade the current card (1–4), advance, return its SM-2 record.

        Returns ``None`` when the session is finished or the answer has
        not been revealed yet, so the GUI can simply ignore stray keys.
        """
        card = self.current
        if card is None or not self.revealed or grade not in flashdrill.GRADES:
            return None
        record = self.stats.setdefault(card.id, {
            "right": 0, "wrong": 0, "ease": flashdrill.DEFAULT_EASE,
            "interval": 0, "reps": 0, "due": None, "last_reviewed": None,
        })
        record["question"], record["answer"] = card.question, card.answer
        flashdrill.sm2_update(record, grade)

        self.reviewed += 1
        if grade >= 2:  # Hard/Good/Easy count as recalled (matches CLI)
            self.correct += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
        else:
            self.streak = 0
        if self.on_grade is not None:
            self.on_grade(card, grade, record)

        self.index += 1
        self.revealed = False
        self.last_typed_correct = None
        return record

    def summary(self) -> dict:
        elapsed = max(0.0, self._clock() - self._started)
        minutes, seconds = divmod(int(elapsed), 60)
        return {
            "reviewed": self.reviewed,
            "correct": self.correct,
            "missed": self.reviewed - self.correct,
            "accuracy": self.accuracy,
            "best_streak": self.best_streak,
            "elapsed_seconds": elapsed,
            "elapsed_text": f"{minutes}m {seconds:02d}s",
            "total": self.total,
            "finished": self.finished,
        }


class AppState:
    """Loaded decks + persistent stats, independent of the GUI toolkit."""

    def __init__(self, stats_file: Optional[Path] = None) -> None:
        self.stats_file = Path(stats_file) if stats_file else default_stats_path()
        self.cards: list[Card] = []
        self.issues: list = []
        self.deck_paths: list[Path] = []
        self.stats: dict[str, dict] = {}

    # -- loading -------------------------------------------------------
    def load_paths(self, paths: Sequence[Path]) -> tuple[int, list[Path]]:
        """Load deck files/directories. Returns (card count, missing)."""
        files, missing = flashdrill.collect_deck_files([Path(p) for p in paths])
        cards, issues = flashdrill.load_decks(files)
        self.cards = cards
        self.issues = issues
        self.deck_paths = files
        self.stats = flashdrill.load_stats(self.stats_file, cards)
        return len(cards), missing

    def load_builtin_examples(self) -> int:
        count, _ = self.load_paths(builtin_deck_paths())
        return count

    def save_stats(self) -> None:
        self.stats_file.parent.mkdir(parents=True, exist_ok=True)
        flashdrill.save_stats(self.stats, self.stats_file)

    # -- queries -------------------------------------------------------
    def all_tags(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for card in self.cards:
            for tag in card.tags:
                counts[tag] = counts.get(tag, 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))

    def select(self, mode: str = "all", tag: Optional[str] = None,
               shuffle: bool = False, seed: Optional[int] = None) -> list[Card]:
        selected = flashdrill.filter_cards(
            self.cards, self.stats,
            tags=[tag] if tag else None,
            missed_only=(mode == "missed"),
            due_only=(mode == "due"),
        )
        if shuffle:
            random.Random(seed).shuffle(selected)
        return selected

    def start_session(self, mode: str = "all", tag: Optional[str] = None,
                      shuffle: bool = False, reverse: bool = False,
                      type_mode: bool = False,
                      seed: Optional[int] = None) -> SessionController:
        return SessionController(
            self.select(mode, tag, shuffle, seed),
            self.stats,
            reverse=reverse,
            type_mode=type_mode,
            on_grade=lambda *_: self.save_stats(),
        )

    def statistics(self) -> dict:
        cards, stats = self.cards, self.stats
        right = sum(int(stats.get(c.id, {}).get("right", 0)) for c in cards)
        wrong = sum(int(stats.get(c.id, {}).get("wrong", 0)) for c in cards)
        return {
            "total": len(cards),
            "reviewed": sum(
                1 for c in cards if stats.get(c.id, {}).get("last_reviewed")),
            "due": sum(1 for c in cards
                       if flashdrill.is_due(stats.get(c.id))),
            "missed": len(flashdrill.filter_cards(
                cards, stats, missed_only=True)),
            "right": right,
            "wrong": wrong,
            "accuracy": (right / (right + wrong)) if (right + wrong) else 0.0,
            "tags": self.all_tags(),
        }

    def check(self) -> list:
        return flashdrill.check_cards(self.cards, self.issues)

    def export(self, fmt: str, mode: str = "all",
               tag: Optional[str] = None) -> str:
        return flashdrill.export_cards(self.select(mode, tag), fmt)


# ---------------------------------------------------------------------------
# Tkinter GUI (dark theme, bilingual)
# ---------------------------------------------------------------------------

COLORS = {
    "bg": "#16161e",
    "panel": "#1f2335",
    "card": "#24283b",
    "fg": "#c0caf5",
    "muted": "#7f849c",
    "accent": "#7aa2f7",
    "green": "#9ece6a",
    "red": "#f7768e",
    "orange": "#e0af68",
    "teal": "#73daca",
}


class FlashdrillApp(tk.Tk if tk is not None else object):  # type: ignore[misc]
    """Main window. All logic delegates to AppState/SessionController."""

    def __init__(self, state: Optional[AppState] = None,
                 settings_file: Optional[Path] = None,
                 language: str = "zh") -> None:
        if tk is None:  # pragma: no cover
            raise RuntimeError("tkinter is not available on this system")
        super().__init__()
        self.state = state or AppState()
        self.settings_file = settings_file or settings_path()
        self.settings = load_settings(self.settings_file)
        self.language = self.settings.get("language", language)
        if self.language not in STRINGS:
            self.language = "zh"
        self.session: Optional[SessionController] = None
        self._tag_values: list[Optional[str]] = [None]

        self._build_ui()
        self._apply_language()
        self._restore_recent_or_examples()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # -- construction --------------------------------------------------
    def _build_ui(self) -> None:
        self.geometry("920x700")
        self.minsize(640, 520)
        self.configure(bg=COLORS["bg"])

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:  # pragma: no cover
            pass
        style.configure(".", background=COLORS["bg"], foreground=COLORS["fg"],
                        font=("Segoe UI", 11))
        style.configure("TFrame", background=COLORS["bg"])
        style.configure("Panel.TFrame", background=COLORS["panel"])
        style.configure("TLabel", background=COLORS["bg"],
                        foreground=COLORS["fg"])
        style.configure("Muted.TLabel", foreground=COLORS["muted"])
        style.configure("TButton", background=COLORS["panel"],
                        foreground=COLORS["fg"], padding=(10, 6),
                        borderwidth=0)
        style.map("TButton",
                  background=[("active", COLORS["card"]),
                              ("disabled", COLORS["bg"])],
                  foreground=[("disabled", COLORS["muted"])])
        style.configure("Accent.TButton", background=COLORS["accent"],
                        foreground="#16161e", font=("Segoe UI", 11, "bold"))
        style.configure("TCheckbutton", background=COLORS["bg"],
                        foreground=COLORS["fg"])
        style.map("TCheckbutton", background=[("active", COLORS["bg"])])
        style.configure("TCombobox", fieldbackground=COLORS["panel"],
                        background=COLORS["panel"], foreground=COLORS["fg"])
        style.configure("Horizontal.TProgressbar", background=COLORS["accent"],
                        troughcolor=COLORS["panel"], borderwidth=0)

        # Toolbar -------------------------------------------------------
        toolbar = ttk.Frame(self, padding=(12, 10, 12, 4))
        toolbar.pack(fill="x")
        self.btn_open = ttk.Button(toolbar, command=self._open_files)
        self.btn_folder = ttk.Button(toolbar, command=self._open_folder)
        self.btn_examples = ttk.Button(toolbar, command=self._load_examples)
        for btn in (self.btn_open, self.btn_folder, self.btn_examples):
            btn.pack(side="left", padx=(0, 8))
        self.lbl_language = ttk.Label(toolbar)
        self.lbl_language.pack(side="right", padx=(12, 6))
        self.cmb_language = ttk.Combobox(
            toolbar, state="readonly", width=12,
            values=["繁體中文", "English"])
        self.cmb_language.current(0 if self.language == "zh" else 1)
        self.cmb_language.pack(side="right")
        self.cmb_language.bind("<<ComboboxSelected>>", self._on_language)

        self.lbl_status = ttk.Label(self, style="Muted.TLabel",
                                    padding=(12, 0, 12, 4))
        self.lbl_status.pack(fill="x")

        # Options -------------------------------------------------------
        options = ttk.Frame(self, padding=(12, 2, 12, 6))
        options.pack(fill="x")
        self.lbl_mode = ttk.Label(options)
        self.lbl_mode.pack(side="left", padx=(0, 6))
        self.cmb_mode = ttk.Combobox(options, state="readonly", width=14)
        self.cmb_mode.pack(side="left", padx=(0, 14))
        self.lbl_tag = ttk.Label(options)
        self.lbl_tag.pack(side="left", padx=(0, 6))
        self.cmb_tag = ttk.Combobox(options, state="readonly", width=16)
        self.cmb_tag.pack(side="left", padx=(0, 14))

        self.var_shuffle = tk.BooleanVar(value=False)
        self.var_reverse = tk.BooleanVar(value=False)
        self.var_type = tk.BooleanVar(value=False)
        self.chk_shuffle = ttk.Checkbutton(options, variable=self.var_shuffle)
        self.chk_reverse = ttk.Checkbutton(options, variable=self.var_reverse)
        self.chk_type = ttk.Checkbutton(options, variable=self.var_type,
                                        command=self._toggle_typed)
        for chk in (self.chk_shuffle, self.chk_reverse, self.chk_type):
            chk.pack(side="left", padx=(0, 10))
        self.btn_start = ttk.Button(options, style="Accent.TButton",
                                    command=self._start_session)
        self.btn_start.pack(side="right")

        # Card ----------------------------------------------------------
        card_frame = ttk.Frame(self, style="Panel.TFrame", padding=6)
        card_frame.pack(fill="both", expand=True, padx=12, pady=6)
        self.txt_card = scrolledtext.ScrolledText(
            card_frame, wrap="word", font=("Segoe UI", 18),
            bg=COLORS["card"], fg=COLORS["fg"], insertbackground=COLORS["fg"],
            relief="flat", padx=18, pady=16, state="disabled")
        self.txt_card.pack(fill="both", expand=True)
        self.txt_card.tag_configure(
            "label", font=("Segoe UI", 11, "bold"), foreground=COLORS["accent"])
        self.txt_card.tag_configure(
            "answer", font=("Segoe UI", 17), foreground=COLORS["teal"])
        self.txt_card.tag_configure(
            "muted", font=("Segoe UI", 11), foreground=COLORS["muted"])
        self.txt_card.tag_configure(
            "good", font=("Segoe UI", 13, "bold"), foreground=COLORS["green"])
        self.txt_card.tag_configure(
            "bad", font=("Segoe UI", 13, "bold"), foreground=COLORS["red"])

        # Typed answer --------------------------------------------------
        self.typed_frame = ttk.Frame(self, padding=(12, 2))
        self.lbl_typed = ttk.Label(self.typed_frame)
        self.lbl_typed.pack(side="left", padx=(0, 8))
        self.ent_typed = tk.Entry(
            self.typed_frame, font=("Segoe UI", 13), bg=COLORS["panel"],
            fg=COLORS["fg"], insertbackground=COLORS["fg"], relief="flat")
        self.ent_typed.pack(side="left", fill="x", expand=True, ipady=6)
        self.ent_typed.bind("<Return>", lambda _e: self._check_typed())
        self.btn_check_typed = ttk.Button(self.typed_frame,
                                          command=self._check_typed)
        self.btn_check_typed.pack(side="left", padx=(8, 0))

        # Reveal + grades ----------------------------------------------
        actions = ttk.Frame(self, padding=(12, 6, 12, 2))
        actions.pack(fill="x")
        self.btn_reveal = ttk.Button(actions, style="Accent.TButton",
                                     command=self._reveal)
        self.btn_reveal.pack(fill="x", pady=(0, 8))
        grade_row = ttk.Frame(actions)
        grade_row.pack(fill="x")
        self.grade_buttons: list[ttk.Button] = []
        for grade in (1, 2, 3, 4):
            btn = ttk.Button(grade_row,
                             command=lambda g=grade: self._grade(g))
            btn.pack(side="left", fill="x", expand=True,
                     padx=(0, 8) if grade < 4 else 0)
            self.grade_buttons.append(btn)

        # Progress ------------------------------------------------------
        progress = ttk.Frame(self, padding=(12, 6, 12, 2))
        progress.pack(fill="x")
        self.bar = ttk.Progressbar(progress, style="Horizontal.TProgressbar",
                                   maximum=1.0)
        self.bar.pack(fill="x")
        labels = ttk.Frame(progress)
        labels.pack(fill="x", pady=(4, 0))
        self.lbl_progress = ttk.Label(labels)
        self.lbl_progress.pack(side="left")
        self.lbl_streak = ttk.Label(labels, style="Muted.TLabel")
        self.lbl_streak.pack(side="right")

        # Bottom actions ------------------------------------------------
        bottom = ttk.Frame(self, padding=(12, 4, 12, 12))
        bottom.pack(fill="x")
        self.btn_stats = ttk.Button(bottom, command=self._show_stats)
        self.btn_export_csv = ttk.Button(
            bottom, command=lambda: self._export("csv"))
        self.btn_export_anki = ttk.Button(
            bottom, command=lambda: self._export("anki"))
        self.btn_check = ttk.Button(bottom, command=self._show_check)
        for btn in (self.btn_stats, self.btn_export_csv,
                    self.btn_export_anki, self.btn_check):
            btn.pack(side="left", padx=(0, 8))

        # Keyboard shortcuts (ignored while typing in the entry) -------
        self.bind("<space>", self._on_space)
        for key in ("1", "2", "3", "4"):
            self.bind(key, lambda _e, g=int(key): self._grade(g))

    # -- language --------------------------------------------------------
    def _t(self, key: str, **kwargs) -> str:
        return translate(self.language, key, **kwargs)

    def _apply_language(self) -> None:
        self.title(self._t("title"))
        self.btn_open.configure(text=self._t("open_files"))
        self.btn_folder.configure(text=self._t("open_folder"))
        self.btn_examples.configure(text=self._t("load_examples"))
        self.lbl_language.configure(text=self._t("language"))
        self.lbl_mode.configure(text=self._t("mode"))
        self.lbl_tag.configure(text=self._t("tag"))
        mode_index = self.cmb_mode.current()
        self.cmb_mode.configure(values=[self._t(f"mode_{m}") for m in MODES])
        self.cmb_mode.current(mode_index if mode_index >= 0 else 0)
        self.chk_shuffle.configure(text=self._t("shuffle"))
        self.chk_reverse.configure(text=self._t("reverse"))
        self.chk_type.configure(text=self._t("type_answer"))
        self.btn_start.configure(text=self._t("start"))
        self.btn_reveal.configure(text=self._t("reveal"))
        for btn, key in zip(self.grade_buttons,
                            ("grade_again", "grade_hard",
                             "grade_good", "grade_easy")):
            btn.configure(text=self._t(key))
        self.btn_stats.configure(text=self._t("stats"))
        self.btn_export_csv.configure(text=self._t("export_csv"))
        self.btn_export_anki.configure(text=self._t("export_anki"))
        self.btn_check.configure(text=self._t("check"))
        self.lbl_typed.configure(text=self._t("your_answer"))
        self.btn_check_typed.configure(text=self._t("check_answer"))
        self._refresh_tags()
        self._refresh_status()
        self._show_current()

    def _on_language(self, _event=None) -> None:
        self.language = "zh" if self.cmb_language.current() == 0 else "en"
        self.settings["language"] = self.language
        save_settings(self.settings, self.settings_file)
        self._apply_language()

    # -- deck loading ----------------------------------------------------
    def _restore_recent_or_examples(self) -> None:
        recent = [Path(p) for p in self.settings.get("recent_decks", [])
                  if Path(p).exists()]
        if recent:
            self._load(recent)
        else:
            self._load_examples()

    def _load(self, paths: Sequence[Path]) -> None:
        count, missing = self.state.load_paths(list(paths))
        if missing:
            messagebox.showwarning(
                self._t("title"),
                "\n".join(str(p) for p in missing))
        if self.state.deck_paths:
            self.settings["recent_decks"] = [
                str(p) for p in self.state.deck_paths]
            save_settings(self.settings, self.settings_file)
        self._refresh_tags()
        self._refresh_status()
        self._start_session()

    def _open_files(self) -> None:
        chosen = filedialog.askopenfilenames(
            title=self._t("open_deck_title"),
            filetypes=[("Markdown", "*.md"), ("All files", "*.*")])
        if chosen:
            self._load([Path(p) for p in chosen])

    def _open_folder(self) -> None:
        chosen = filedialog.askdirectory(title=self._t("open_folder_title"))
        if chosen:
            self._load([Path(chosen)])

    def _load_examples(self) -> None:
        paths = builtin_deck_paths()
        if paths:
            self._load(paths)

    def _refresh_tags(self) -> None:
        current = self._selected_tag()
        tags = list(self.state.all_tags())
        self._tag_values = [None] + tags
        self.cmb_tag.configure(
            values=[self._t("all_tags")] + [f"#{t}" for t in tags])
        self.cmb_tag.current(
            self._tag_values.index(current) if current in self._tag_values else 0)

    def _refresh_status(self) -> None:
        if self.state.cards:
            self.lbl_status.configure(text=self._t(
                "loaded", cards=len(self.state.cards),
                files=len(self.state.deck_paths)))
        else:
            self.lbl_status.configure(text=self._t("no_deck"))

    def _selected_mode(self) -> str:
        index = self.cmb_mode.current()
        return MODES[index] if 0 <= index < len(MODES) else "all"

    def _selected_tag(self) -> Optional[str]:
        index = self.cmb_tag.current()
        if 0 <= index < len(self._tag_values):
            return self._tag_values[index]
        return None

    # -- session ---------------------------------------------------------
    def _start_session(self) -> None:
        self.session = self.state.start_session(
            mode=self._selected_mode(),
            tag=self._selected_tag(),
            shuffle=bool(self.var_shuffle.get()),
            reverse=bool(self.var_reverse.get()),
            type_mode=bool(self.var_type.get()),
        )
        self._toggle_typed()
        self._show_current()

    def _toggle_typed(self) -> None:
        if self.var_type.get():
            self.typed_frame.pack(fill="x", after=self.txt_card.master)
            self.ent_typed.focus_set()
        else:
            self.typed_frame.pack_forget()

    def _set_card_text(self, chunks: list[tuple[str, Optional[str]]]) -> None:
        self.txt_card.configure(state="normal")
        self.txt_card.delete("1.0", "end")
        for text, tag in chunks:
            self.txt_card.insert("end", text, tag or ())
        self.txt_card.configure(state="disabled")
        self.txt_card.see("1.0")

    def _show_current(self) -> None:
        session = self.session
        if session is None or not self.state.cards:
            self._set_card_text([(self._t("no_deck"), "muted")])
            self._update_progress()
            self._update_buttons()
            return
        if session.finished:
            summary = session.summary()
            self._set_card_text([
                (self._t("session_done") + "\n\n", "label"),
                (self._t("summary",
                         reviewed=summary["reviewed"],
                         correct=summary["correct"],
                         missed=summary["missed"],
                         accuracy=f"{summary['accuracy']:.0%}",
                         best=summary["best_streak"],
                         elapsed=summary["elapsed_text"]), None),
            ])
        elif session.total == 0:
            self._set_card_text([(self._t("no_cards"), "muted")])
        else:
            card = session.current
            assert card is not None
            chunks: list[tuple[str, Optional[str]]] = [
                (self._t("answer" if session.reverse else "question") + "\n",
                 "label"),
                (session.prompt + "\n", None),
            ]
            if card.tags:
                chunks.append(("\n" + " ".join("#" + t for t in card.tags)
                               + "\n", "muted"))
            if session.revealed:
                chunks.append(("\n" + self._t(
                    "question" if session.reverse else "answer") + "\n",
                    "label"))
                chunks.append((session.expected + "\n", "answer"))
                if session.last_typed_correct is not None:
                    key = "correct" if session.last_typed_correct else "not_quite"
                    chunks.append(("\n" + self._t(key) + "\n",
                                   "good" if session.last_typed_correct else "bad"))
            self._set_card_text(chunks)
            if session.revealed:
                self.txt_card.see("end")
        self._update_progress()
        self._update_buttons()

    def _update_progress(self) -> None:
        session = self.session
        if session is None or session.total == 0:
            self.bar.configure(value=0)
            self.lbl_progress.configure(text="")
            self.lbl_streak.configure(text="")
            return
        self.bar.configure(value=session.progress)
        current = min(session.index + 1, session.total)
        self.lbl_progress.configure(text=self._t(
            "progress", current=current, total=session.total))
        self.lbl_streak.configure(text=self._t(
            "streak", streak=session.streak,
            accuracy=f"{session.accuracy:.0%}"))

    def _update_buttons(self) -> None:
        session = self.session
        active = session is not None and not session.finished
        self.btn_reveal.configure(
            state="normal" if active and not session.revealed else "disabled")
        grade_state = ("normal" if active and session.revealed else "disabled")
        for btn in self.grade_buttons:
            btn.configure(state=grade_state)

    def _on_space(self, event) -> None:
        if isinstance(event.widget, tk.Entry):
            return
        self._reveal()

    def _reveal(self) -> None:
        if self.session is not None and self.session.reveal():
            self._show_current()

    def _check_typed(self) -> None:
        if self.session is None:
            return
        self.session.check_typed(self.ent_typed.get())
        self._show_current()

    def _grade(self, grade: int) -> None:
        if self.session is None:
            return
        record = self.session.grade(grade)  # saves stats via callback
        if record is None:
            return
        self.ent_typed.delete(0, "end")
        self._show_current()
        if self.session.finished:
            summary = self.session.summary()
            messagebox.showinfo(
                self._t("session_done"),
                self._t("summary",
                        reviewed=summary["reviewed"],
                        correct=summary["correct"],
                        missed=summary["missed"],
                        accuracy=f"{summary['accuracy']:.0%}",
                        best=summary["best_streak"],
                        elapsed=summary["elapsed_text"]))

    # -- panels / export -------------------------------------------------
    def _show_text_dialog(self, title: str, body: str) -> None:
        window = tk.Toplevel(self)
        window.title(title)
        window.geometry("560x480")
        window.configure(bg=COLORS["bg"])
        text = scrolledtext.ScrolledText(
            window, wrap="word", font=("Segoe UI", 12),
            bg=COLORS["card"], fg=COLORS["fg"], relief="flat",
            padx=14, pady=12)
        text.pack(fill="both", expand=True, padx=10, pady=10)
        text.insert("1.0", body)
        text.configure(state="disabled")

    def _show_stats(self) -> None:
        stats = self.state.statistics()
        lines = [
            f"{self._t('stat_total')}: {stats['total']}",
            f"{self._t('stat_reviewed')}: {stats['reviewed']}",
            f"{self._t('stat_due')}: {stats['due']}",
            f"{self._t('stat_missed')}: {stats['missed']}",
            f"{self._t('stat_accuracy')}: {stats['accuracy']:.0%} "
            f"({stats['right']}/{stats['right'] + stats['wrong']})",
        ]
        if stats["tags"]:
            lines.append("")
            lines.append(self._t("stat_tags") + ":")
            lines.extend(f"  #{tag}: {count}"
                         for tag, count in stats["tags"].items())
        self._show_text_dialog(self._t("stats_title"), "\n".join(lines))

    def _show_check(self) -> None:
        problems = self.state.check()
        if problems:
            body = "\n".join(str(p) for p in problems)
        else:
            body = self._t("check_ok", cards=len(self.state.cards))
        self._show_text_dialog(self._t("check_title"), body)

    def _export(self, fmt: str) -> None:
        extension = ".csv" if fmt == "csv" else ".tsv"
        chosen = filedialog.asksaveasfilename(
            title=self._t("save_export_title"),
            defaultextension=extension,
            initialfile=f"flashdrill-export{extension}",
            filetypes=[("CSV", "*.csv"), ("TSV", "*.tsv"),
                       ("All files", "*.*")])
        if not chosen:
            return
        selected = self.state.select(self._selected_mode(),
                                     self._selected_tag())
        Path(chosen).write_text(
            flashdrill.export_cards(selected, fmt), encoding="utf-8")
        messagebox.showinfo(
            self._t("title"),
            self._t("export_done", cards=len(selected), path=chosen))

    def _on_close(self) -> None:
        try:
            self.state.save_stats()
            save_settings(self.settings, self.settings_file)
        finally:
            self.destroy()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="md-flashdrill",
        description="md-flashdrill desktop GUI (Markdown flashcards, SM-2).")
    parser.add_argument("decks", nargs="*", type=Path,
                        help="Deck file(s)/folder(s) to open at startup")
    parser.add_argument("--stats-file", type=Path, default=None,
                        help="Override the stats file location")
    parser.add_argument("--language", choices=["zh", "en"], default="zh",
                        help="Initial UI language (default: zh)")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    if tk is None:
        print("Error: tkinter is not available on this system.",
              file=sys.stderr)
        return 2

    state = AppState(stats_file=args.stats_file)
    app = FlashdrillApp(state=state, language=args.language)
    if args.decks:
        app._load(args.decks)
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
