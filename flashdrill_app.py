#!/usr/bin/env python3
"""CardMark desktop GUI — the Windows ``.exe`` entry point.

The interface is built with the standard-library ``tkinter`` toolkit
and every piece of flashcard logic (parsing, SM-2 scheduling,
filtering, export, statistics) is imported from the :mod:`flashdrill`
core module.  Nothing is duplicated here.  The one optional
dependency is Pillow, used to decode image-card pictures (JPEG/WebP
from a phone camera, EXIF orientation, rounded corners, clipboard
paste); the
Windows exe bundles it, and without it the app still runs — PNG/GIF
photos render through Tk itself and other formats show a graceful
placeholder instead of crashing.

Run it directly during development::

    python flashdrill_app.py

or build the standalone Windows executable with ``BUILD_WINDOWS_EXE.bat``
(PyInstaller ``--onefile --windowed``).  The bundled ``sample_deck.md``, ``examples/`` decks and ``fonts/``
(Playfair Display + Inter, SIL OFL) are embedded with ``--add-data``
and located at runtime through :func:`resource_path`, which understands
PyInstaller's ``sys._MEIPASS`` extraction directory.  The fonts are
registered privately at startup (never installed system-wide); if
registration fails for any reason the UI falls back to system fonts.

The session logic lives in :class:`SessionController` and
:class:`AppState`, neither of which touches a single Tk widget, so the
whole behaviour is unit-testable headlessly (see ``tests/``).
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional, Sequence

import flashdrill
from flashdrill import Card

try:  # tkinter is part of the standard library but may be absent on
    import tkinter as tk  # some minimal Linux installs; the controller
    from tkinter import filedialog, scrolledtext, ttk
except ImportError:  # pragma: no cover - exercised only without Tk
    tk = None  # type: ignore[assignment]
    filedialog = scrolledtext = ttk = None  # type: ignore[assignment]

try:  # Pillow decodes images (JPEG/WebP, EXIF rotation, clipboard).
    from PIL import Image, ImageDraw, ImageGrab, ImageOps, ImageTk
except ImportError:  # pragma: no cover - exercised by forcing the flag
    Image = ImageDraw = ImageGrab = ImageOps = ImageTk = None  # type: ignore[assignment]

PILLOW_AVAILABLE = Image is not None

__version__ = flashdrill.__version__

APP_NAME = "cardmark"  # technical name: paths, repo, commands
DISPLAY_NAME = "CardMark"
WORDMARK = "CARDMARK"  # display name: masthead + window title
LEGACY_APP_NAME = "md-flashdrill"  # pre-v3.2 data folder, migrated on startup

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
                 home: Optional[Path] = None,
                 name: str = APP_NAME) -> Path:
    """Per-user data directory for stats and settings.

    Windows: ``%APPDATA%/cardmark``; macOS:
    ``~/Library/Application Support/cardmark``; Linux:
    ``$XDG_DATA_HOME/cardmark`` or ``~/.local/share/cardmark``.
    ``CARDMARK_HOME`` (legacy ``FLASHDRILL_HOME``) overrides everything
    (used by tests and dev runs).  ``name`` selects the folder, used
    to locate the pre-v3.2 ``md-flashdrill`` folder for migration.
    """
    env = os.environ if env is None else env
    platform = sys.platform if platform is None else platform
    home = Path.home() if home is None else home

    override = env.get("CARDMARK_HOME") or env.get("FLASHDRILL_HOME")
    if override:
        return Path(override)
    if platform.startswith("win"):
        appdata = env.get("APPDATA")
        base = Path(appdata) if appdata else home / "AppData" / "Roaming"
        return base / name
    if platform == "darwin":
        return home / "Library" / "Application Support" / name
    xdg = env.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else home / ".local" / "share"
    return base / name


def migrate_legacy_data(env: Optional[dict] = None, **kwargs) -> list[str]:
    """Copy pre-v3.2 ``md-flashdrill`` data into the CardMark folder.

    Only files that do not exist yet in the new folder are copied
    (stats, settings, user decks); the legacy folder is never
    deleted or modified.  Returns the names copied.  No-op when an
    explicit home override is set or there is nothing to migrate.
    """
    env = os.environ if env is None else env
    if env.get("CARDMARK_HOME") or env.get("FLASHDRILL_HOME"):
        return []
    new_dir = app_data_dir(env=env, **kwargs)
    legacy_dir = app_data_dir(env=env, name=LEGACY_APP_NAME, **kwargs)
    if legacy_dir == new_dir or not legacy_dir.is_dir():
        return []
    copied: list[str] = []
    for item in sorted(legacy_dir.rglob("*")):
        if not item.is_file():
            continue
        rel = item.relative_to(legacy_dir)
        dest = new_dir / rel
        if dest.exists():
            continue
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, dest)
            copied.append(rel.as_posix())  # posix on every platform
        except OSError:
            continue
    return copied


def default_stats_path(env: Optional[dict] = None, **kwargs) -> Path:
    """Stats file location; ``FLASHDRILL_STATS_FILE`` wins when set."""
    env = os.environ if env is None else env
    override = env.get("CARDMARK_STATS_FILE") or env.get("FLASHDRILL_STATS_FILE")
    if override:
        return Path(override)
    return app_data_dir(env=env, **kwargs) / "stats.json"


def settings_path(env: Optional[dict] = None, **kwargs) -> Path:
    return app_data_dir(env=env, **kwargs) / "settings.json"


def _clean_str_list(value, limit: int = 50) -> list[str]:
    """list[str] only: a bare string / nested junk never iterates
    into characters or paths (recent decks must not walk a tree)."""
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value:
        if isinstance(item, str) and item.strip() \
                and item not in result:
            result.append(item)
        if len(result) >= limit:
            break
    return result


def _clean_best(value):
    """Finite, non-negative best score, else None (drop the key)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value) or value < 0:
        return None
    return value


# ---------------------------------------------------------------------------
# Session resume (additive settings field ``session_resume``)
#
# Only the plain normal drill session is ever persisted — never
# exam / multiple-choice / Learn / Write / Spell / Dictation /
# Test / games, whose rounds must not silently resume.  The
# stored form is the exact queue (card ids), position and
# counters plus scope/tag/options, so a reopen lands on the same
# card in the same order.  Anything corrupt, expired, from
# different deck files, or naming a card that no longer exists
# is discarded whole and the app starts its usual fresh
# session.  ``revealed`` is never stored: a resumed card always
# starts unrevealed, so the answer still appears only via the
# Show-answer button.  Queues over the cap are not persisted
# (rewriting tens of thousands of ids into settings on every
# grade would cost more than the resume is worth).
# ---------------------------------------------------------------------------

SESSION_RESUME_KEY = "session_resume"
SESSION_RESUME_VERSION = 1
SESSION_RESUME_MAX_AGE = 7 * 24 * 3600  # seconds
SESSION_RESUME_MAX_CARDS = 2000
_HEX_DIGITS = frozenset("0123456789abcdef")


def _resume_count(value, cap: int) -> Optional[int]:
    """A stored counter: int (never bool) within [0, cap]."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= cap else None


def clean_session_resume(raw, now: Optional[float] = None
                         ) -> Optional[dict]:
    """Validate a stored session-resume dict; ``None`` = discard.

    Strict on structure (any junk field discards the whole
    resume rather than guessing), lenient only where the value
    cannot mislead: unknown extra fields are dropped and
    ``correct`` is clamped to ``reviewed``.
    """
    if not isinstance(raw, dict):
        return None
    if raw.get("v") != SESSION_RESUME_VERSION \
            or isinstance(raw.get("v"), bool):
        return None
    now = time.time() if now is None else now
    saved_at = raw.get("saved_at")
    if isinstance(saved_at, bool) \
            or not isinstance(saved_at, (int, float)) \
            or not math.isfinite(saved_at) \
            or saved_at <= 0 \
            or saved_at > now + 86400 \
            or now - saved_at > SESSION_RESUME_MAX_AGE:
        return None
    deck_paths = raw.get("deck_paths")
    if not isinstance(deck_paths, list) or len(deck_paths) > 50 \
            or any(not isinstance(p, str) or not p
                   or len(p) > 4096 for p in deck_paths):
        return None
    scope = raw.get("scope")
    if scope not in flashdrill.PRACTICE_SCOPES:
        return None
    tag = raw.get("tag")
    if tag == "":
        tag = None
    if tag is not None and (not isinstance(tag, str)
                            or len(tag) > 200):
        return None
    for key in ("shuffle", "reverse", "type_mode"):
        if not isinstance(raw.get(key), bool):
            return None
    card_ids = raw.get("card_ids")
    if not isinstance(card_ids, list) \
            or not 1 <= len(card_ids) <= SESSION_RESUME_MAX_CARDS \
            or any(not isinstance(cid, str) or len(cid) != 16
                   or not _HEX_DIGITS.issuperset(cid)
                   for cid in card_ids):
        return None
    total = len(card_ids)
    index = _resume_count(raw.get("index"), total - 1)
    if index is None:  # finished sessions do not resume
        return None
    counters = {}
    for key in ("reviewed", "correct", "skipped", "streak",
                "best_streak"):
        value = _resume_count(raw.get(key), total)
        if value is None:
            return None
        counters[key] = value
    counters["correct"] = min(counters["correct"],
                              counters["reviewed"])
    grade_counts_raw = raw.get("grade_counts")
    if not isinstance(grade_counts_raw, dict):
        return None
    grade_counts = {}
    for grade in (1, 2, 3, 4):
        value = _resume_count(
            grade_counts_raw.get(str(grade), 0), total)
        if value is None:
            return None
        grade_counts[str(grade)] = value
    if any(key not in ("1", "2", "3", "4")
           for key in grade_counts_raw):
        return None
    graded_raw = raw.get("graded")
    if not isinstance(graded_raw, list) \
            or len(graded_raw) > total:
        return None
    known_ids = set(card_ids)
    graded = []
    for entry in graded_raw:
        if not isinstance(entry, (list, tuple)) \
                or len(entry) != 2 \
                or not isinstance(entry[0], str) \
                or entry[0] not in known_ids \
                or isinstance(entry[1], bool) \
                or not isinstance(entry[1], int) \
                or entry[1] not in (1, 2, 3, 4):
            return None
        graded.append([entry[0], entry[1]])
    return {
        "v": SESSION_RESUME_VERSION,
        "saved_at": int(saved_at),
        "deck_paths": list(deck_paths),
        "scope": scope,
        "tag": tag,
        "shuffle": raw["shuffle"],
        "reverse": raw["reverse"],
        "type_mode": raw["type_mode"],
        "card_ids": list(card_ids),
        "index": index,
        **counters,
        "grade_counts": grade_counts,
        "graded": graded,
    }


def make_session_resume(session, deck_paths, scope: str,
                        tag: Optional[str], shuffle: bool,
                        now: Optional[float] = None
                        ) -> Optional[dict]:
    """Snapshot a normal SessionController for settings.

    ``None`` when there is nothing worth resuming (no session,
    finished, empty, or over the queue cap).
    """
    if session is None or session.finished \
            or not 1 <= session.total <= SESSION_RESUME_MAX_CARDS \
            or scope not in flashdrill.PRACTICE_SCOPES:
        return None
    return {
        "v": SESSION_RESUME_VERSION,
        "saved_at": int(time.time() if now is None else now),
        "deck_paths": [str(p) for p in deck_paths or []],
        "scope": scope,
        "tag": tag or None,
        "shuffle": bool(shuffle),
        "reverse": bool(session.reverse),
        "type_mode": bool(session.type_mode),
        "card_ids": [card.id for card in session.cards],
        "index": session.index,
        # Clamped to the queue size: jump-to-card + re-grading
        # can push live counters past it, and the stored form
        # must always pass clean_session_resume.
        "reviewed": min(session.reviewed, session.total),
        "correct": min(session.correct, session.reviewed,
                       session.total),
        "skipped": min(session.skipped, session.total),
        "streak": min(session.streak, session.total),
        "best_streak": min(session.best_streak, session.total),
        "grade_counts": {
            str(g): min(session.grade_counts.get(g, 0),
                        session.total)
            for g in (1, 2, 3, 4)},
        "graded": [[card.id, grade]
                   for card, grade in
                   session.graded[-session.total:]],
    }


def restore_session_resume(resume, cards, deck_paths, stats,
                           daily=None, on_grade=None,
                           now: Optional[float] = None):
    """Rebuild the persisted session, or ``None`` to discard it.

    Discards when the resume is corrupt/expired, the open deck
    files differ from the stored ones, or any queued card no
    longer exists (edited/deleted since).  The restored card is
    always unrevealed with no hint shown.
    """
    cleaned = clean_session_resume(resume, now=now)
    if cleaned is None:
        return None
    if cleaned["deck_paths"] != [str(p) for p in deck_paths or []]:
        return None
    by_id: dict = {}
    for card in cards or []:
        by_id.setdefault(card.id, card)
    if any(cid not in by_id for cid in cleaned["card_ids"]):
        return None
    session = SessionController(
        [by_id[cid] for cid in cleaned["card_ids"]], stats,
        reverse=cleaned["reverse"],
        type_mode=cleaned["type_mode"],
        on_grade=on_grade, daily=daily)
    session.index = cleaned["index"]
    session.reviewed = cleaned["reviewed"]
    session.correct = cleaned["correct"]
    session.skipped = cleaned["skipped"]
    session.streak = cleaned["streak"]
    session.best_streak = cleaned["best_streak"]
    session.grade_counts = {
        int(g): n for g, n in cleaned["grade_counts"].items()}
    session.graded = [(by_id[cid], grade)
                      for cid, grade in cleaned["graded"]]
    session.revealed = False
    session.hint_shown = False
    return session


def clean_settings(data) -> dict:
    """Heal a hand-edited / corrupt settings dict at the boundary.

    Unknown keys survive (forward compatibility); known keys are
    type-checked so unhashable theme/language, string recent_decks,
    NaN/inf best scores and friends can never crash startup.
    """
    if not isinstance(data, dict):
        return {}
    cleaned = dict(data)
    if cleaned.get("theme") not in ("light", "night"):
        cleaned["theme"] = "light"
    if cleaned.get("language") not in ("zh", "en"):
        cleaned["language"] = "zh"
    if not isinstance(cleaned.get("reduce_motion"), bool):
        cleaned["reduce_motion"] = bool(
            cleaned.get("reduce_motion")) \
            if isinstance(cleaned.get("reduce_motion"), (int, float)) \
            and not isinstance(cleaned.get("reduce_motion"), bool) \
            else False
    for key in ("recent_decks", "deck_history", "favorite_decks"):
        if key in cleaned:
            cleaned[key] = _clean_str_list(cleaned[key])
    for key in list(cleaned):
        if key in ("blocks_best", "sprint_best") \
                or str(key).startswith("match_best_"):
            best = _clean_best(cleaned[key])
            if best is None:
                del cleaned[key]
            else:
                cleaned[key] = best
    if SESSION_RESUME_KEY in cleaned:
        resume = clean_session_resume(cleaned[SESSION_RESUME_KEY])
        if resume is None:
            del cleaned[SESSION_RESUME_KEY]
        else:
            cleaned[SESSION_RESUME_KEY] = resume
    return cleaned


def load_settings(path: Optional[Path] = None) -> dict:
    path = path or settings_path()
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # ValueError covers JSONDecodeError and UnicodeDecodeError
        # (a non-UTF-8 settings file must not crash startup).
        return {}
    return clean_settings(data)


def atomic_write_text(path: Path, text: str) -> None:
    """Write via a temp file in the same folder + os.replace, so a
    crash / full disk never leaves a half-written JSON behind."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def save_settings(settings: dict, path: Optional[Path] = None) -> None:
    path = path or settings_path()
    # Serialise first: unserialisable junk fails before touching disk.
    text = json.dumps(clean_settings(settings), indent=2,
                      ensure_ascii=False, allow_nan=False)
    atomic_write_text(Path(path), text)



# ---------------------------------------------------------------------------
# Text-to-speech (v3.4.0) — zero dependencies, OS voices only.
# Windows: built-in SAPI via PowerShell (text passed through an
# environment variable, never interpolated into the script, so card
# text cannot inject commands).  macOS: ``say``.  Linux:
# ``spd-say`` / ``espeak-ng`` / ``espeak`` when installed.  When no
# voice exists the caller shows a gentle hint instead of crashing;
# nothing extra is bundled into the exe.
# ---------------------------------------------------------------------------

def tts_command(text: str, language: str,
                platform: Optional[str] = None,
                which=None, rate: float = 1.0) -> Optional[tuple[list, dict]]:
    """(argv, extra_env) to speak ``text``, or None if unavailable.

    ``rate`` is a multiplier (v3.6.2 Dictation slow replay uses
    0.65); each engine gets its native spelling of it — SAPI
    Rate -10..10, macOS/espeak words-per-minute, spd-say -100..100.
    """
    platform = sys.platform if platform is None else platform
    which = shutil.which if which is None else which
    clean = flashdrill.speech_text(text)
    if not clean:
        return None
    rate = flashdrill.clean_speech_rate(rate)
    if platform.startswith("win"):
        script = (
            "Add-Type -AssemblyName System.Speech;"
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            "$want = $env:CARDMARK_TTS_LANG;"
            "foreach ($v in $s.GetInstalledVoices()) {"
            "  if ($v.VoiceInfo.Culture.Name -eq $want) {"
            "    $s.SelectVoice($v.VoiceInfo.Name); break } };"
            "$s.Rate = [int]$env:CARDMARK_TTS_RATE;"
            "$s.Speak($env:CARDMARK_TTS_TEXT)")
        exe = which("powershell") or which("pwsh") or "powershell"
        sapi_rate = max(-10, min(10, round((rate - 1.0) * 10)))
        return ([exe, "-NoProfile", "-NonInteractive", "-Command", script],
                {"CARDMARK_TTS_TEXT": clean,
                 "CARDMARK_TTS_LANG": language,
                 "CARDMARK_TTS_RATE": str(sapi_rate)})
    if platform == "darwin":
        voice = {"zh-TW": "Mei-Jia", "ja-JP": "Kyoko",
                 "ko-KR": "Yuna"}.get(language)
        argv = ["say"] + (["-v", voice] if voice else []) + \
            ["-r", str(max(60, round(175 * rate))), clean]
        return argv, {}
    spd_rate = str(max(-100, min(100, round((rate - 1.0) * 100))))
    wpm = str(max(60, round(175 * rate)))
    for exe, args in (("spd-say", ["-l", language, "-r", spd_rate,
                                   "-w", clean]),
                      ("espeak-ng", ["-v", language, "-s", wpm, clean]),
                      ("espeak", ["-v", language, "-s", wpm, clean])):
        if which(exe):
            return [exe] + args, {}
    return None


def speak_text(text: str, language: Optional[str] = None,
               runner=None, rate: float = 1.0) -> bool:
    """Speak in a background thread; False when no voice is available."""
    clean = flashdrill.speech_text(text)
    if not clean:
        return False
    language = language or flashdrill.detect_speech_language(clean)
    built = tts_command(clean, language, rate=rate)
    if built is None:
        return False
    argv, extra_env = built

    def run() -> None:
        env = dict(os.environ)
        env.update(extra_env)
        try:
            (runner or subprocess.run)(
                argv, env=env, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, timeout=120, check=False)
        except Exception:
            pass  # a missing/broken voice must never crash study

    threading.Thread(target=run, daemon=True,
                     name="cardmark-tts").start()
    return True


# ---------------------------------------------------------------------------
# Bilingual UI strings (default: Traditional Chinese)
# ---------------------------------------------------------------------------

STRINGS: dict[str, dict[str, str]] = {
    "zh": {
        "title": "CARDMARK — Markdown 字卡練習",
        "open_files": "開啟",
        "photo": "拍照/圖片",
        "image": "拍照/圖片",
        "photo_capture": "拍照上傳",
        "image_upload": "上傳圖片",
        "image_upload_many": "多張上傳",
        "image_paste": "貼上圖片",
        "photo_title": "新增圖片卡",
        "photo_choose_title": "選擇圖片",
        "photo_question": "題目（可留空）",
        "photo_question_required": "題目（必填）",
        "photo_answer": "答案（必填）",
        "photo_answer_optional": "答案文字（可留空）",
        "photo_tags": "標籤（以空格分隔）",
        "photo_target": "儲存到 {deck}，圖片放在旁邊的 assets 資料夾",
        "photo_save": "儲存圖片卡",
        "cancel": "取消",
        "notice_ok": "好",
        "confirm_delete": "刪除",
        "save_failed": "儲存失敗，請稍後再試",
        "load_warning": "部分檔案無法讀取（可能不是 UTF-8），已略過：{files}",
        "photo_saved": "✓ 已加入圖片卡",
        "images_saved": "✓ 已加入 {count} 張圖片卡",
        "photo_answer_required": "請先填寫答案",
        "photo_question_required_hint": "圖片放在答案時，請先填寫題目",
        "photo_missing": "〔圖片遺失：{path}〕",
        "photo_needs_pillow": "〔此格式需要 Pillow 才能顯示：{path}〕",
        "photo_preview_unavailable": "無法預覽此圖片，仍可儲存",
        "image_placement": "圖片放在",
        "image_in_question": "題目",
        "image_in_answer": "答案",
        "image_queue": "第 {current} / 共 {total} 張",
        "image_skip": "跳過此張",
        "image_cancel_all": "全部取消",
        "image_quick_filename": "全部用檔名當答案",
        "image_paste_empty": "剪貼簿裡沒有圖片，先複製一張圖片再貼上",
        "image_paste_needs_pillow": "貼上圖片需要 Pillow（exe 已內建）",
        "open_folder": "資料夾",
        "load_examples": "範例",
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
        "reduce_motion": "減少動態",
        "start": "開始",
        "adjust": "調整",
        "more": "更多",
        "import_deck": "匯入",
        "more_group_import_export": "匯入匯出",
        "more_group_tools": "工具",
        "more_export_csv": "匯出 CSV",
        "more_export_anki": "匯出 Anki",
        "more_start": "開始練習",
        "more_open_folder": "開啟資料夾",
        "reveal": "顯示答案",
        "grade_again": "1 再來一次",
        "grade_hard": "2 困難",
        "grade_good": "3 良好",
        "grade_easy": "4 簡單",
        "stats": "統計",
        "export_csv": "CSV",
        "export_anki": "Anki",
        "check": "檢查",
        "question": "題目",
        "answer": "答案",
        "your_answer": "你的答案：",
        "check_answer": "核對",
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
        "mode_favorites": "收藏",
        "dashboard_due": "今日到期",
        "dashboard_total": "總卡數",
        "dashboard_accuracy": "正確率",
        "dashboard_streak": "連續學習",
        "dashboard_days": "{days} 天",
        "dashboard_week": "最近 7 天",
        "dashboard_today": "今天已複習 {count} 張",
        "search": "搜尋",
        "search_title": "搜尋卡片",
        "search_hint": "輸入題目、答案或 #標籤",
        "search_empty": "找不到符合的卡片，換個關鍵字試試。",
        "search_count": "共 {count} 張",
        "new_card": "新增卡",
        "new_card_title": "新增文字卡",
        "new_card_question": "題目（必填）",
        "new_card_answer": "答案（必填）",
        "new_card_save": "儲存卡片",
        "new_card_saved": "✓ 已加入文字卡",
        "new_card_required": "題目和答案都要填寫",
        "favorite": "收藏",
        "favorited": "已收藏",
        "undo": "復原",
        "undo_done": "已復原上一次評分",
        "summary_title": "本輪總結",
        "summary_accuracy": "答對率",
        "summary_time": "用時",
        "summary_reviewed": "複習",
        "summary_again": "再練一次",
        "summary_missed": "只練錯題",
        "summary_no_missed": "全部答對，沒有錯題 🎉",
        "theme": "主題",
        "theme_light": "淺色",
        "theme_night": "夜晚",
        "hint": "提示",
        "next_card": "下一題",
        "speak_question": "朗讀題目",
        "speak_answer": "朗讀答案",
        "tts_unavailable": "這台電腦找不到系統語音（Windows 內建 SAPI 即可），無法朗讀。",
        "tts_empty": "這張卡沒有可朗讀的文字。",
        "decks": "牌組",
        "decks_title": "牌組管理",
        "decks_recent": "最近使用",
        "decks_favorite": "收藏牌組",
        "decks_current": "目前牌組",
        "decks_empty": "還沒有紀錄，開啟一個牌組後會出現在這裡。",
        "deck_meta": "{cards} 張 · 到期 {due}",
        "deck_star": "☆ 收藏",
        "deck_starred": "★ 已收藏",
        "multiple_choice": "選擇題",
        "mc_title": "選擇題 — 選出正確答案",
        "mc_correct": "✓ 答對了",
        "mc_wrong": "✗ 正確答案：{answer}",
        "mc_unavailable": "牌組卡片太少，無法產生選項，先用一般模式練習。",
        "exam": "計時考試",
        "exam_title": "計時考試",
        "exam_count": "題數",
        "exam_minutes": "時間（分鐘）",
        "exam_start": "開始考試",
        "exam_remaining": "⏱ 剩 {time} · 第 {current}/{total} 題",
        "exam_done_title": "考試成績單",
        "exam_score": "分數 {score} · 答對 {correct}/{total}（{accuracy}）· 用時 {elapsed}",
        "exam_time_up": "時間到，自動交卷。",
        "exam_missed": "錯題 {count} 張",
        "exam_retry_missed": "重練錯題",
        "learn": "學習模式",
        "learn_title": "學習模式 — 答對升級、答錯重來（已掌握 {mastered}/{total}）",
        "learn_reverse_title": "學習模式 — 反向出題：選出題目（已掌握 {mastered}/{total}）",
        "learn_level": "這張 Lv.{level}/{target}",
        "learn_unavailable": "牌組卡片太少，無法開始學習模式，先用一般模式練習。",
        "learn_done_title": "學習完成",
        "learn_done": "掌握 {mastered}/{total} · 答對率 {accuracy} · 用時 {elapsed}",
        "learn_again": "再學一輪",
        "match": "配對遊戲",
        "match_title": "配對遊戲",
        "match_status": "⏱ {time} · 已配對 {matched}/{pairs} · 失誤 {mistakes}",
        "match_restart": "重玩",
        "match_unavailable": "可配對的卡片太少（至少 2 對短題目/答案）。",
        "match_done": "🎉 配對完成！用時 {time} · 失誤 {mistakes} 次",
        "match_best": "最佳成績 {time}",
        "match_record": "🏆 新紀錄！",
        "practice": "練習",
        "write": "書寫",
        "spell": "拼字",
        "write_title": "書寫模式 — 看題目打字作答（已完成 {done}/{total}）",
        "spell_title": "拼字模式 — 聽發音拼出答案（已完成 {done}/{total}）",
        "write_chip": "✍️ 打出答案",
        "spell_chip": "🔊 聽發音，拼出答案",
        "spell_mask": "字母提示：{mask}",
        "spell_replay": "重播發音",
        "spell_your_answer": "拼寫答案：",
        "typed_check": "核對",
        "typed_copy_check": "打對一次",
        "typed_empty": "先輸入答案再核對",
        "typed_correct": "✓ 答對了！",
        "typed_near": "差一點點！拼字接近了，再試一次",
        "typed_wrong": "✗ 正確答案：{answer} — 請照著打對一次",
        "typed_copy_wrong": "還沒打對，照著正確答案再打一次：{answer}",
        "spell_wrong": "✗ 再聽一次，提示多一個字母",
        "spell_copy": "字母都提示完了，請照著打對一次：{answer}",
        "write_unavailable": "沒有適合書寫的卡片（答案太長或只有圖片），先用一般模式練習。",
        "spell_unavailable": "沒有適合拼字的卡片（答案太長或只有圖片），先用一般模式練習。",
        "write_done_title": "書寫完成",
        "spell_done_title": "拼字完成",
        "typed_done": "完成 {done}/{total} · 一次答對率 {accuracy} · 用時 {elapsed}",
        "write_again": "再寫一輪",
        "spell_again": "再拼一輪",
        "dictation": "聽寫",
        "dictation_title": "聽寫模式 — 聽語音打字（已完成 {done}/{total}）",
        "dictation_chip": "🎧 聽語音，寫下聽到的內容",
        "dictation_your_answer": "聽寫答案：",
        "dictation_replay": "重播",
        "dictation_slow": "慢速重播",
        "dictation_hint_btn": "首字提示",
        "dictation_hint_text": "首字提示：「{first}」· 共 {characters} 字",
        "dictation_wrong": "✗ 再聽一次（已給首字提示），或按慢速重播",
        "dictation_copy": "✗ 正確內容：{answer} — 請照著打對一次",
        "dictation_unavailable": "沒有適合聽寫的卡片（太長或只有圖片），先用一般模式練習。",
        "dictation_done_title": "聽寫完成",
        "dictation_again": "再聽一輪",
        "dictation_no_tts": "這台電腦找不到系統語音，無法朗讀；可看題目線索＋首字提示繼續，或換裝置練習聽寫。",
        "practice2": "測驗遊戲",
        "test": "測驗",
        "blocks": "方塊遊戲",
        "test_title": "測驗產生器",
        "test_count": "題數",
        "test_kinds": "題型（可複選）",
        "test_kind_choice": "選擇題",
        "test_kind_truefalse": "是非題",
        "test_kind_matching": "配對題",
        "test_kind_written": "書寫題",
        "test_start": "開始測驗",
        "test_none_kind": "至少選一種題型",
        "test_unavailable": "沒有適合出題的卡片（太少、太長或只有圖片），先用一般模式練習。",
        "test_chip_choice": "選擇題 — 選出正確答案",
        "test_chip_truefalse": "是非題 — 這組題目與答案配對正確嗎？",
        "test_chip_matching": "配對題 — 選出屬於這題的答案",
        "test_chip_written": "書寫題 — 打出答案",
        "test_statement": "配對答案：{statement}",
        "test_true": "正確",
        "test_false": "錯誤",
        "test_progress": "測驗 · 第 {current}/{total} 題 · 已答對 {correct}",
        "test_done_title": "測驗成績單",
        "test_score": "分數 {score} · 答對 {correct}/{total}（{accuracy}）· 用時 {elapsed}",
        "test_kind_line": "{kind} {correct}/{total}",
        "test_your": "你的答案：{given}",
        "test_correct_answer": "正確答案：{answer}",
        "test_review_missed": "複習錯題",
        "test_again": "再測一次",
        "test_no_missed": "全部答對，沒有錯題 🎉",
        "blocks_title": "方塊遊戲",
        "blocks_status": "分數 {score} · 生命 {lives} · Lv.{level} · 已消除 {cleared}",
        "blocks_best": "最佳成績 {score}",
        "blocks_record": "🏆 新紀錄！",
        "blocks_unavailable": "沒有適合方塊遊戲的卡片（答案太長或只有圖片）。",
        "blocks_your_answer": "打出答案：",
        "blocks_submit": "消除",
        "blocks_restart": "重玩",
        "blocks_cleared": "✓ 消除！+{points}",
        "blocks_near": "差一點點！拼字接近了",
        "blocks_wrong": "✗ 不對，再想想",
        "blocks_landed": "💥 方塊落地！正確答案：{answer}",
        "blocks_game_over": "遊戲結束！分數 {score} · 消除 {cleared} · Lv.{level}",
        "blocks_hint": "方塊落地前打出答案消除它，速度會越來越快。",
        "backup": "備份",
        "backup_export": "匯出備份",
        "backup_import": "匯入備份",
        "backup_title": "進度備份 / 還原",
        "backup_exported": "✓ 備份已匯出到 {path}",
        "backup_choose_mode": "備份來自 {when}。合併會保留較新的進度；覆蓋會完全取代目前進度。",
        "backup_merge": "合併還原",
        "backup_overwrite": "覆蓋還原",
        "backup_done": "✓ 已還原進度（{mode}）",
        "backup_bad": "無法還原：{error}",
        "mode_leeches": "困難卡",
        "leech_badge": "⚠ 困難卡",
        "library": "卡片庫",
        "browser": "瀏覽器",
        "browser_title": "卡片瀏覽器",
        "edit_card": "編輯卡",
        "edit_card_title": "編輯卡片",
        "delete_card": "刪除卡",
        "delete_confirm": "確定刪除這張卡？此動作無法復原。",
        "delete_many_confirm": "確定刪除選取的 {count} 張卡？此動作無法復原。",
        "card_saved": "✓ 卡片已更新",
        "card_deleted": "✓ 卡片已刪除",
        "cards_deleted": "✓ 已刪除 {count} 張卡",
        "import_csv": "匯入 CSV",
        "import_title": "匯入 CSV / TSV / Anki",
        "import_done": "✓ 已匯入 {count} 張卡到 {deck}",
        "import_none": "沒有可匯入的卡片（重複或空白列已跳過）",
        "print_export": "列印 HTML",
        "print_title": "儲存列印 HTML",
        "daily_goal": "每日目標",
        "daily_goal_title": "每日目標（張）",
        "goal_progress": "今日目標 {today}/{goal}",
        "goal_reached": "🎉 今日目標達成！{today}/{goal}",
        "goal_saved": "✓ 每日目標已設為 {goal} 張",
        "heatmap": "近 12 週",
        "stats_page": "統計",
        "stats_back": "← 返回",
        "stats_today": "今天",
        "stats_date": "{month} 月 {day} 日",
        "stats_weekdays": "一二三四五六日",
        "stats_weekday": "星期{weekday}",
        "stats_goal_done": "今日完成 {today} / {goal} 張",
        "stats_goal_remaining": "還差 {count} 張達標",
        "stats_goal_reached": "🎉 今日目標達成！",
        "stats_streak": "連續學習",
        "stats_total_reviewed": "總複習數",
        "stats_accuracy": "正確率",
        "stats_due": "今日到期",
        "stats_total_cards": "總卡數",
        "stats_heatmap_legend": "顏色越深 = 當天複習越多（0 / 1–4 / 5–9 / 10–19 / 20+ 張），黑框是今天",
        "stats_week": "近 7 天",
        "stats_cards_unit": "張",
        "sort_due": "排序：到期",
        "sort_accuracy": "排序：正確率",
        "sort_added": "排序：新增",
        "sort_question": "排序：題目",
        "bulk_favorite": "批量收藏",
        "bulk_delete": "批量刪除",
        "bulk_tag": "加標籤",
        "bulk_tag_hint": "標籤（空格分隔）",
        "bulk_done": "✓ 已處理 {count} 張卡",
        "browser_hint": "搜尋題目 / 答案 / #標籤，可多選（Ctrl/Shift）",
        "hint_field": "提示 Hint（可留空）",
        "organize": "整理匯入",
        "folders": "資料夾",
        "folders_title": "資料夾",
        "folder_new": "新增資料夾",
        "folder_name": "資料夾名稱",
        "folder_create": "建立",
        "folder_practice": "用整個資料夾練習",
        "folder_edit": "編輯",
        "folder_delete": "刪除資料夾",
        "folder_save": "儲存資料夾",
        "folder_meta": "{decks} 個牌組 · {cards} 張 · 到期 {due}",
        "folder_empty": "還沒有資料夾。建立一個，把多個牌組歸在一起，一鍵合併練習。",
        "folder_no_decks": "這個資料夾還沒有牌組，先編輯加入牌組。",
        "folder_saved": "✓ 資料夾已儲存",
        "folder_deleted": "✓ 資料夾已刪除（牌組與進度保留）",
        "folder_started": "📁 資料夾「{name}」· {cards} 張合併練習",
        "folder_pick_decks": "勾選要放入這個資料夾的牌組",
        "folder_decks_empty": "還沒有可加入的牌組，先開啟幾個牌組。",
        "mastery_unseen": "未學",
        "mastery_learning": "學習中",
        "mastery_mastered": "已掌握",
        "mastery_all": "全部掌握度",
        "mastery_line": "未學 {unseen} · 學習中 {learning} · 已掌握 {mastered}（{percent}%）",
        "import_quizlet": "匯入 Quizlet",
        "quizlet_title": "匯入 Quizlet 格式",
        "quizlet_hint": "貼上 Quizlet 匯出的文字（或選檔案），選分隔方式，先預覽再匯入成新牌組。",
        "quizlet_paste": "貼上詞彙與定義…",
        "quizlet_file": "選檔案",
        "quizlet_name": "新牌組名稱",
        "quizlet_term_sep": "詞彙／定義分隔",
        "quizlet_card_sep": "卡片分隔",
        "sep_tab": "Tab",
        "sep_comma": "逗號",
        "sep_newline": "換行",
        "sep_custom": "自訂",
        "sep_custom_hint": "自訂分隔符（可用 \\t \\n）",
        "quizlet_preview": "預覽：可匯入 {count} 張",
        "quizlet_preview_empty": "預覽：還沒有可匯入的卡片，檢查分隔方式。",
        "quizlet_confirm": "匯入 {count} 張",
        "quizlet_none": "沒有可匯入的卡片，請檢查分隔方式（重複或空白已跳過）。",
        "quizlet_done": "✓ 已匯入 {count} 張卡到 {deck}",
        "starred_practice": "星號專練",
        "starred_empty": "還沒有星號卡，先點收藏幾張再來專練。",
        "starred_started": "★ 星號專練 · {count} 張（所有模式都只出星號卡）",
        "scope_empty": "這個範圍沒有卡片，換個範圍或標籤試試。",
        "mode_mistakes": "錯題本",
        "mistakes_practice": "錯題本專練",
        "mistakes_empty": "錯題本是空的，答錯的卡會自動收集到這裡。",
        "mistakes_started": "✗ 錯題本 · {count} 張（最弱的先練，連對兩次畢業）",
        "badges_title": "成就徽章",
        "badges_count": "已解鎖 {unlocked} / {total}",
        "badge_progress": "{current} / {target}",
        "badge_match_best": "最佳 {seconds} 秒",
        "badge_match_none": "尚未完成配對遊戲",
        "shortcuts_title": "鍵盤快捷鍵",
        "shortcuts_hint": "打字輸入時單鍵快捷鍵不會觸發；Ctrl 組合與 Esc 仍可用。",
        "shortcut_shortcuts": "開啟快捷鍵一覽",
        "shortcut_reveal": "顯示答案（只有此按鈕／空白鍵）",
        "shortcut_grade": "評分：再來一次／困難／良好／簡單",
        "shortcut_option": "選擇題選項 A–D",
        "shortcut_next": "下一題（不評分）",
        "shortcut_hint": "提示（聽寫：首字提示）",
        "shortcut_favorite": "收藏／取消星號",
        "shortcut_read_aloud": "朗讀／重播",
        "shortcut_read_slow": "慢速重播（聽寫）",
        "shortcut_scope_prev": "上一個練習範圍",
        "shortcut_scope_next": "下一個練習範圍",
        "shortcut_mistakes": "錯題本專練",
        "shortcut_starred": "星號專練",
        "shortcut_learn": "學習模式",
        "shortcut_write": "書寫模式",
        "shortcut_spell": "拼字模式",
        "shortcut_dictation": "聽寫模式",
        "shortcut_choice": "選擇題模式",
        "shortcut_test": "測驗產生器",
        "shortcut_exam": "計時考試",
        "shortcut_match": "配對遊戲",
        "shortcut_blocks": "方塊遊戲",
        "shortcut_stats": "統計頁",
        "shortcut_search": "搜尋卡片",
        "shortcut_theme": "切換淺色／夜晚",
        "shortcut_language": "切換繁中／English",
        "shortcut_undo": "復原上一次評分",
        "shortcut_new_card": "新增卡片",
        "shortcut_close": "關閉彈窗／返回",
        "shortcut_sprint": "打字競速",
        "plan": "學習計畫",
        "plan_title": "學習計畫排程",
        "plan_hint": "設定目標日期（如考試日）與每日新卡／複習量，CardMark 會依 SM-2 到期分布自動算今日配額與完成預測。",
        "plan_target": "目標日期（YYYY-MM-DD，可留空）",
        "plan_daily_new": "每日新卡（張）",
        "plan_daily_review": "每日複習（張）",
        "plan_reminder": "本地提醒（開啟 App 時提示）",
        "plan_save": "儲存計畫",
        "plan_clear": "清除計畫",
        "plan_saved": "✓ 學習計畫已儲存",
        "plan_cleared": "學習計畫已清除",
        "plan_bad_date": "日期格式不對，請用 YYYY-MM-DD（例如 2027-01-15），或留空只用每日配額。",
        "plan_today": "今日計畫 {done}/{target} 張 · 新卡 {new} · 複習 {review}",
        "plan_none": "尚未設定學習計畫 — 點這裡設定目標日期與每日配額",
        "plan_status_ahead": "超前進度",
        "plan_status_on_track": "進度正常",
        "plan_status_behind": "落後進度，建議提高每日配額",
        "plan_status_done": "計畫完成 🎉",
        "plan_status_past": "目標日期已過，重新設定一個吧",
        "plan_status_none": "",
        "plan_forecast": "目標 {target}（剩 {days} 天）· 預計 {finish} 完成 · 未學 {unseen} · 今日到期 {due}",
        "plan_forecast_no_target": "未學 {unseen} · 今日到期 {due} · 預計 {finish} 完成",
        "plan_ring": "{percent}%",
        "today_title": "今日推薦",
        "today_mix": "錯題 {mistakes} · 到期 {due} · 新卡 {new}",
        "today_start": "一鍵開始 {count} 張",
        "today_empty": "今天沒有到期／錯題／新卡，休息一下 🎉",
        "today_started": "今日推薦 {count} 張 · 錯題 {mistakes} · 到期 {due} · 新卡 {new}",
        "today_none": "今日推薦是空的 — 沒有到期、錯題或新卡",
        "cover_title": "牌組封面",
        "cover_hint": "為「{name}」選封面色與圖示（只存在本機，不改牌組檔）。",
        "cover_color": "封面色",
        "cover_icon": "圖示",
        "cover_reset": "恢復預設",
        "cover_done": "完成",
        "cover_saved": "✓ 封面已更新",
        "cover_edit": "封面",
        "shortcut_today": "今日推薦一鍵開始",
        "reminder_streak_risk": "🔥 連續學習 {streak} 天 — 今天還沒開始，今日計畫還差 {remaining} 張，別讓連續紀錄中斷！",
        "reminder_behind": "📅 學習計畫落後了 — 今日還差 {remaining} 張，目標剩 {days} 天。",
        "reminder_due_today": "⏰ 今天有 {due} 張到期卡，今日計畫還差 {remaining} 張。",
        "reminder_today_done": "🎉 今日計畫完成！連續學習 {streak} 天。",
        "reminder_plan_done": "🎓 學習計畫全部完成，太強了！",
        "reminder_start_new": "🌱 今天來學新卡吧，今日計畫還差 {remaining} 張。",
        "reminder_rest": "☕ 今天沒有到期卡，可以休息或預習新卡。",
        "share": "分享包",
        "share_title": "分享包（.cardmark.json）",
        "share_hint": "把目前牌組匯出成單一分享包檔案，或複製分享文字／分享碼傳給朋友；匯入時會先預覽張數與名稱，確認後才加入。",
        "share_current": "目前牌組：{name} · {count} 張卡 · {images} 個圖片引用",
        "share_export_file": "匯出分享包檔案",
        "share_copy_text": "複製分享文字",
        "share_copy_code": "複製分享碼",
        "share_import_file": "匯入分享包檔案",
        "share_paste_hint": "或貼上分享碼（CM1.…）",
        "share_paste_import": "用分享碼匯入",
        "share_exported": "✓ 分享包已匯出：{path}",
        "share_copied_text": "✓ 分享文字已複製，貼給朋友即可",
        "share_copied_code": "✓ 分享碼已複製",
        "share_code_too_big": "牌組太大，分享碼不適合複製 — 請改用分享包檔案匯出。",
        "share_bad": "分享包無法匯入：{error}",
        "share_preview_title": "匯入分享包預覽",
        "share_preview": "「{name}」· {count} 張卡 · {images} 個圖片引用",
        "share_preview_samples": "預覽：{samples}",
        "share_preview_images": "注意：圖片檔案未內嵌，照片卡會先顯示預留位置（引用清單在分享包內）。",
        "share_confirm": "確認匯入 {count} 張",
        "share_done": "✓ 已匯入分享包「{name}」{count} 張卡到 {deck}",
        "share_empty": "目前沒有卡片可分享，先開啟或新增牌組。",
        "sprint": "打字競速",
        "sprint_title": "打字競速（60 秒）",
        "sprint_hint": "限時打答案計分：答對得分＋連擊加成，差一點得部分分，跳過斷連擊。不影響 SM-2 進度。",
        "sprint_status": "⏱ {seconds} 秒 · 分數 {score} · 連擊 ×{combo} · 答對 {correct}",
        "sprint_best": "最佳 {score} 分",
        "sprint_your_answer": "答案：",
        "sprint_submit": "送出",
        "sprint_skip": "跳過",
        "sprint_restart": "再來一局",
        "sprint_correct": "✓ +{points} 分",
        "sprint_near": "差一點 +{points} 分（正確：{answer}）",
        "sprint_wrong": "✗ 正確答案：{answer}",
        "sprint_skipped": "已跳過（正確：{answer}）",
        "sprint_done": "🏁 時間到！分數 {score} · 答對 {correct} · 最高連擊 ×{combo}",
        "sprint_record": "🏆 新紀錄！",
        "sprint_unavailable": "沒有適合打字競速的卡片（答案太長或只有圖片），換個範圍試試。",
        "badge_first_steps": "初試身手",
        "badge_answers_100": "累積百題",
        "badge_answers_500": "五百題挑戰",
        "badge_answers_1000": "千題大師",
        "badge_streak_3": "三日連續",
        "badge_streak_7": "七日連續",
        "badge_streak_30": "三十日連續",
        "badge_mastered_10": "掌握十張",
        "badge_mastered_50": "掌握五十張",
        "badge_mastered_100": "掌握百張",
        "badge_match_60": "配對一分鐘",
        "badge_match_30": "配對三十秒",
    },
    "en": {
        "title": "CARDMARK — Markdown Flashcard Drills",
        "open_files": "Open",
        "photo": "Photo",
        "image": "Photo",
        "photo_capture": "Take / upload photo",
        "image_upload": "Upload image",
        "image_upload_many": "Upload multiple",
        "image_paste": "Paste image",
        "photo_title": "New image card",
        "photo_choose_title": "Choose an image",
        "photo_question": "Question (optional)",
        "photo_question_required": "Question (required)",
        "photo_answer": "Answer (required)",
        "photo_answer_optional": "Answer text (optional)",
        "photo_tags": "Tags (space-separated)",
        "photo_target": "Saved to {deck}, image in its assets folder",
        "photo_save": "Save image card",
        "cancel": "Cancel",
        "notice_ok": "OK",
        "confirm_delete": "Delete",
        "save_failed": "Could not save — please try again",
        "load_warning": "Some files could not be read (not UTF-8?) and were skipped: {files}",
        "photo_saved": "✓ Image card added",
        "images_saved": "✓ {count} image cards added",
        "photo_answer_required": "Please fill in the answer first",
        "photo_question_required_hint":
            "Fill in the question when the image is the answer",
        "photo_missing": "[Image missing: {path}]",
        "photo_needs_pillow": "[Install Pillow to view this format: {path}]",
        "photo_preview_unavailable": "Preview unavailable — you can "
                                     "still save it",
        "image_placement": "Image in",
        "image_in_question": "Question",
        "image_in_answer": "Answer",
        "image_queue": "Image {current} of {total}",
        "image_skip": "Skip this one",
        "image_cancel_all": "Cancel all",
        "image_quick_filename": "Use filenames as answers",
        "image_paste_empty": "No image on the clipboard — copy one first",
        "image_paste_needs_pillow":
            "Pasting images needs Pillow (bundled in the exe)",
        "open_folder": "Folder",
        "load_examples": "Examples",
        "language": "Language",
        "mode": "Mode",
        "mode_all": "All",
        "mode_due": "Due",
        "mode_missed": "Missed",
        "tag": "Tag",
        "all_tags": "All tags",
        "shuffle": "Shuffle",
        "reverse": "Reverse",
        "type_answer": "Type answer",
        "reduce_motion": "Reduce motion",
        "start": "Start",
        "adjust": "Adjust",
        "more": "More",
        "import_deck": "Import",
        "more_group_import_export": "Import & export",
        "more_group_tools": "Tools",
        "more_export_csv": "Export CSV",
        "more_export_anki": "Export Anki",
        "more_start": "Start session",
        "more_open_folder": "Open folder",
        "reveal": "Show answer",
        "grade_again": "1 Again",
        "grade_hard": "2 Hard",
        "grade_good": "3 Good",
        "grade_easy": "4 Easy",
        "stats": "Stats",
        "export_csv": "CSV",
        "export_anki": "Anki",
        "check": "Check",
        "question": "Question",
        "answer": "Answer",
        "your_answer": "Your answer:",
        "check_answer": "Check",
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
        "mode_favorites": "Starred",
        "dashboard_due": "Due today",
        "dashboard_total": "Total cards",
        "dashboard_accuracy": "Accuracy",
        "dashboard_streak": "Study streak",
        "dashboard_days": "{days} days",
        "dashboard_week": "Last 7 days",
        "dashboard_today": "{count} reviewed today",
        "search": "Search",
        "search_title": "Search cards",
        "search_hint": "Type a question, answer or #tag",
        "search_empty": "No cards match — try another keyword.",
        "search_count": "{count} card(s)",
        "new_card": "New card",
        "new_card_title": "New text card",
        "new_card_question": "Question (required)",
        "new_card_answer": "Answer (required)",
        "new_card_save": "Save card",
        "new_card_saved": "✓ Text card added",
        "new_card_required": "Fill in both question and answer",
        "favorite": "Star",
        "favorited": "Starred",
        "undo": "Undo",
        "undo_done": "Last grade undone",
        "summary_title": "Session summary",
        "summary_accuracy": "Accuracy",
        "summary_time": "Time",
        "summary_reviewed": "Reviewed",
        "summary_again": "Practice again",
        "summary_missed": "Missed only",
        "summary_no_missed": "All correct — no missed cards 🎉",
        "theme": "Theme",
        "theme_light": "Light",
        "theme_night": "Night",
        "hint": "Hint",
        "next_card": "Next",
        "speak_question": "Read question",
        "speak_answer": "Read answer",
        "tts_unavailable": "No system voice found on this computer, so reading aloud is unavailable.",
        "tts_empty": "This card has no text to read aloud.",
        "decks": "Decks",
        "decks_title": "Deck library",
        "decks_recent": "Recent",
        "decks_favorite": "Starred decks",
        "decks_current": "Current deck",
        "decks_empty": "Nothing yet — open a deck and it will appear here.",
        "deck_meta": "{cards} cards · {due} due",
        "deck_star": "☆ Star",
        "deck_starred": "★ Starred",
        "multiple_choice": "Multiple choice",
        "mc_title": "Multiple choice — pick the right answer",
        "mc_correct": "✓ Correct",
        "mc_wrong": "✗ Correct answer: {answer}",
        "mc_unavailable": "Too few cards to build options — use normal mode for now.",
        "exam": "Timed exam",
        "exam_title": "Timed exam",
        "exam_count": "Questions",
        "exam_minutes": "Time (minutes)",
        "exam_start": "Start exam",
        "exam_remaining": "⏱ {time} left · Q {current}/{total}",
        "exam_done_title": "Exam report",
        "exam_score": "Score {score} · {correct}/{total} correct ({accuracy}) · {elapsed}",
        "exam_time_up": "Time is up — handed in automatically.",
        "exam_missed": "{count} missed",
        "exam_retry_missed": "Retry missed",
        "learn": "Learn",
        "learn_title": "Learn — correct levels up, wrong restarts (mastered {mastered}/{total})",
        "learn_reverse_title": "Learn — reversed: pick the question (mastered {mastered}/{total})",
        "learn_level": "This card Lv.{level}/{target}",
        "learn_unavailable": "Too few cards to start Learn — use normal mode for now.",
        "learn_done_title": "Learn complete",
        "learn_done": "Mastered {mastered}/{total} · accuracy {accuracy} · {elapsed}",
        "learn_again": "Learn again",
        "match": "Match",
        "match_title": "Match",
        "match_status": "⏱ {time} · matched {matched}/{pairs} · mistakes {mistakes}",
        "match_restart": "Restart",
        "match_unavailable": "Too few pairable cards (need 2+ short Q/A pairs).",
        "match_done": "🎉 Matched! Time {time} · {mistakes} mistakes",
        "match_best": "Best {time}",
        "match_record": "🏆 New record!",
        "practice": "Practice",
        "write": "Write",
        "spell": "Spell",
        "write_title": "Write — type the answer ({done}/{total} done)",
        "spell_title": "Spell — listen and spell it ({done}/{total} done)",
        "write_chip": "✍️ Type the answer",
        "spell_chip": "🔊 Listen, then spell it",
        "spell_mask": "Letters: {mask}",
        "spell_replay": "Replay",
        "spell_your_answer": "Spelling:",
        "typed_check": "Check",
        "typed_copy_check": "Type it right",
        "typed_empty": "Type an answer first",
        "typed_correct": "✓ Correct!",
        "typed_near": "Almost! The spelling is close — try again",
        "typed_wrong": "✗ Correct answer: {answer} — type it correctly once",
        "typed_copy_wrong": "Not quite — type it exactly: {answer}",
        "spell_wrong": "✗ Listen again — one more letter revealed",
        "spell_copy": "All letters revealed — type it correctly: {answer}",
        "write_unavailable": "No cards suit Write (answers too long or photo-only) — use normal mode for now.",
        "spell_unavailable": "No cards suit Spell (answers too long or photo-only) — use normal mode for now.",
        "write_done_title": "Write complete",
        "spell_done_title": "Spell complete",
        "typed_done": "{done}/{total} done · first-try {accuracy} · {elapsed}",
        "write_again": "Write again",
        "spell_again": "Spell again",
        "dictation": "Dictation",
        "dictation_title": "Dictation — type what you hear ({done}/{total} done)",
        "dictation_chip": "🎧 Listen, then type what you hear",
        "dictation_your_answer": "Dictation:",
        "dictation_replay": "Replay",
        "dictation_slow": "Slow replay",
        "dictation_hint_btn": "First-letter hint",
        "dictation_hint_text": "Starts with \u201c{first}\u201d · {characters} characters",
        "dictation_wrong": "✗ Listen again (first letter shown), or use slow replay",
        "dictation_copy": "✗ It was: {answer} — type it correctly once",
        "dictation_unavailable": "No cards suit Dictation (too long or photo-only) — use normal mode for now.",
        "dictation_done_title": "Dictation complete",
        "dictation_again": "Dictate again",
        "dictation_no_tts": "No system voice found, so nothing can be read aloud; use the clue + first-letter hint, or try Dictation on another device.",
        "practice2": "Test & game",
        "test": "Test",
        "blocks": "Blocks",
        "test_title": "Test generator",
        "test_count": "Questions",
        "test_kinds": "Question types (pick any)",
        "test_kind_choice": "Multiple choice",
        "test_kind_truefalse": "True / false",
        "test_kind_matching": "Matching",
        "test_kind_written": "Written",
        "test_start": "Start test",
        "test_none_kind": "Pick at least one question type",
        "test_unavailable": "No cards suit a test (too few, too long or photo-only) — use normal mode for now.",
        "test_chip_choice": "Multiple choice — pick the right answer",
        "test_chip_truefalse": "True / false — is this pairing correct?",
        "test_chip_matching": "Matching — pick this question's answer",
        "test_chip_written": "Written — type the answer",
        "test_statement": "Paired answer: {statement}",
        "test_true": "True",
        "test_false": "False",
        "test_progress": "Test · Q {current}/{total} · {correct} correct",
        "test_done_title": "Test report",
        "test_score": "Score {score} · {correct}/{total} correct ({accuracy}) · {elapsed}",
        "test_kind_line": "{kind} {correct}/{total}",
        "test_your": "Your answer: {given}",
        "test_correct_answer": "Correct answer: {answer}",
        "test_review_missed": "Review missed",
        "test_again": "Test again",
        "test_no_missed": "All correct — no missed cards 🎉",
        "blocks_title": "Blocks",
        "blocks_status": "Score {score} · Lives {lives} · Lv.{level} · Cleared {cleared}",
        "blocks_best": "Best {score}",
        "blocks_record": "🏆 New record!",
        "blocks_unavailable": "No cards suit Blocks (answers too long or photo-only).",
        "blocks_your_answer": "Type the answer:",
        "blocks_submit": "Clear it",
        "blocks_restart": "Restart",
        "blocks_cleared": "✓ Cleared! +{points}",
        "blocks_near": "Almost! The spelling is close",
        "blocks_wrong": "✗ Not quite — think again",
        "blocks_landed": "💥 It landed! Correct answer: {answer}",
        "blocks_game_over": "Game over! Score {score} · cleared {cleared} · Lv.{level}",
        "blocks_hint": "Type the answer before the block lands — it keeps speeding up.",
        "backup": "Backup",
        "backup_export": "Export backup",
        "backup_import": "Import backup",
        "backup_title": "Progress backup / restore",
        "backup_exported": "✓ Backup exported to {path}",
        "backup_choose_mode": "Backup from {when}. Merge keeps the newer progress; overwrite replaces it entirely.",
        "backup_merge": "Merge restore",
        "backup_overwrite": "Overwrite restore",
        "backup_done": "✓ Progress restored ({mode})",
        "backup_bad": "Could not restore: {error}",
        "mode_leeches": "Leeches",
        "leech_badge": "⚠ Leech",
        "library": "Library",
        "browser": "Browser",
        "browser_title": "Card browser",
        "edit_card": "Edit card",
        "edit_card_title": "Edit card",
        "delete_card": "Delete card",
        "delete_confirm": "Delete this card? This cannot be undone.",
        "delete_many_confirm": "Delete the {count} selected cards? "
                                "This cannot be undone.",
        "card_saved": "✓ Card updated",
        "card_deleted": "✓ Card deleted",
        "cards_deleted": "✓ {count} cards deleted",
        "import_csv": "Import CSV",
        "import_title": "Import CSV / TSV / Anki",
        "import_done": "✓ Imported {count} cards to {deck}",
        "import_none": "No importable cards (duplicates/blanks skipped)",
        "print_export": "Print HTML",
        "print_title": "Save printable HTML",
        "daily_goal": "Daily goal",
        "daily_goal_title": "Daily goal (cards)",
        "goal_progress": "Today {today}/{goal}",
        "goal_reached": "🎉 Daily goal reached! {today}/{goal}",
        "goal_saved": "✓ Daily goal set to {goal} cards",
        "heatmap": "Last 12 weeks",
        "stats_page": "Statistics",
        "stats_back": "← Back",
        "stats_today": "Today",
        "stats_date": "{month}/{day}",
        "stats_weekdays": "Mon Tue Wed Thu Fri Sat Sun",
        "stats_weekday": "{weekday}",
        "stats_goal_done": "{today} / {goal} cards today",
        "stats_goal_remaining": "{count} more to reach the goal",
        "stats_goal_reached": "🎉 Daily goal reached!",
        "stats_streak": "Study streak",
        "stats_total_reviewed": "Total reviews",
        "stats_accuracy": "Accuracy",
        "stats_due": "Due today",
        "stats_total_cards": "Total cards",
        "stats_heatmap_legend": "Darker = more reviews that day (0 / 1-4 / 5-9 / 10-19 / 20+), outlined cell is today",
        "stats_week": "Last 7 days",
        "stats_cards_unit": "cards",
        "sort_due": "Sort: due",
        "sort_accuracy": "Sort: accuracy",
        "sort_added": "Sort: newest",
        "sort_question": "Sort: question",
        "bulk_favorite": "Star selected",
        "bulk_delete": "Delete selected",
        "bulk_tag": "Add tags",
        "bulk_tag_hint": "Tags (space-separated)",
        "bulk_done": "✓ {count} cards updated",
        "browser_hint": "Search question / answer / #tag; "
                        "multi-select with Ctrl/Shift",
        "hint_field": "Hint (optional)",
        "organize": "Organize",
        "folders": "Folders",
        "folders_title": "Folders",
        "folder_new": "New folder",
        "folder_name": "Folder name",
        "folder_create": "Create",
        "folder_practice": "Practice whole folder",
        "folder_edit": "Edit",
        "folder_delete": "Delete folder",
        "folder_save": "Save folder",
        "folder_meta": "{decks} decks · {cards} cards · {due} due",
        "folder_empty": "No folders yet. Create one to group decks and practise them together in one tap.",
        "folder_no_decks": "This folder has no decks yet — edit it to add some.",
        "folder_saved": "✓ Folder saved",
        "folder_deleted": "✓ Folder deleted (decks and progress kept)",
        "folder_started": "📁 Folder “{name}” · {cards} cards merged",
        "folder_pick_decks": "Tick the decks that belong in this folder",
        "folder_decks_empty": "No decks to add yet — open a few decks first.",
        "mastery_unseen": "Unseen",
        "mastery_learning": "Learning",
        "mastery_mastered": "Mastered",
        "mastery_all": "All mastery",
        "mastery_line": "Unseen {unseen} · Learning {learning} · Mastered {mastered} ({percent}%)",
        "import_quizlet": "Import Quizlet",
        "quizlet_title": "Import Quizlet format",
        "quizlet_hint": "Paste a Quizlet export (or pick a file), choose the separators, preview, then import as a new deck.",
        "quizlet_paste": "Paste terms and definitions…",
        "quizlet_file": "Pick file",
        "quizlet_name": "New deck name",
        "quizlet_term_sep": "Term / definition separator",
        "quizlet_card_sep": "Card separator",
        "sep_tab": "Tab",
        "sep_comma": "Comma",
        "sep_newline": "New line",
        "sep_custom": "Custom",
        "sep_custom_hint": "Custom separator (\\t \\n ok)",
        "quizlet_preview": "Preview: {count} cards ready",
        "quizlet_preview_empty": "Preview: no importable cards yet — check the separators.",
        "quizlet_confirm": "Import {count} cards",
        "quizlet_none": "No importable cards — check the separators (duplicates/blanks skipped).",
        "quizlet_done": "✓ Imported {count} cards to {deck}",
        "starred_practice": "Starred only",
        "starred_empty": "No starred cards yet — star a few first.",
        "starred_started": "★ Starred only · {count} cards (every mode uses starred cards)",
        "scope_empty": "No cards in this scope — try another scope or tag.",
        "mode_mistakes": "Mistakes",
        "mistakes_practice": "Mistake book",
        "mistakes_empty": "The mistake book is empty — missed cards collect here automatically.",
        "mistakes_started": "\u2717 Mistake book \u00b7 {count} cards (weakest first; two correct in a row graduates)",
        "badges_title": "Achievements",
        "badges_count": "{unlocked} of {total} unlocked",
        "badge_progress": "{current} / {target}",
        "badge_match_best": "Best {seconds}s",
        "badge_match_none": "No finished Match game yet",
        "shortcuts_title": "Keyboard shortcuts",
        "shortcuts_hint": "Single-key shortcuts pause while you type; Ctrl combos and Esc still work.",
        "shortcut_shortcuts": "Open this shortcut sheet",
        "shortcut_reveal": "Show answer (button / Space only)",
        "shortcut_grade": "Grade Again / Hard / Good / Easy",
        "shortcut_option": "Pick multiple-choice option A–D",
        "shortcut_next": "Next card (no grade)",
        "shortcut_hint": "Hint (Dictation: first letter)",
        "shortcut_favorite": "Star / unstar card",
        "shortcut_read_aloud": "Read aloud / replay",
        "shortcut_read_slow": "Slow replay (Dictation)",
        "shortcut_scope_prev": "Previous practice scope",
        "shortcut_scope_next": "Next practice scope",
        "shortcut_mistakes": "Mistake-book practice",
        "shortcut_starred": "Starred-only practice",
        "shortcut_learn": "Learn mode",
        "shortcut_write": "Write mode",
        "shortcut_spell": "Spell mode",
        "shortcut_dictation": "Dictation mode",
        "shortcut_choice": "Multiple-choice mode",
        "shortcut_test": "Test generator",
        "shortcut_exam": "Timed exam",
        "shortcut_match": "Match game",
        "shortcut_blocks": "Blocks game",
        "shortcut_stats": "Statistics page",
        "shortcut_search": "Search cards",
        "shortcut_theme": "Toggle light / night",
        "shortcut_language": "Toggle 繁中 / English",
        "shortcut_undo": "Undo last grade",
        "shortcut_new_card": "New card",
        "shortcut_close": "Close sheet / go back",
        "shortcut_sprint": "Typing sprint",
        "plan": "Study plan",
        "plan_title": "Study plan",
        "plan_hint": "Set a target date (e.g. exam day) and daily new/review budgets; CardMark derives today's quota and a finish forecast from the SM-2 due distribution.",
        "plan_target": "Target date (YYYY-MM-DD, optional)",
        "plan_daily_new": "New cards per day",
        "plan_daily_review": "Reviews per day",
        "plan_reminder": "Local reminder (on app open)",
        "plan_save": "Save plan",
        "plan_clear": "Clear plan",
        "plan_saved": "✓ Study plan saved",
        "plan_cleared": "Study plan cleared",
        "plan_bad_date": "Date must be YYYY-MM-DD (e.g. 2027-01-15), or empty for quota-only.",
        "plan_today": "Today's plan {done}/{target} · new {new} · review {review}",
        "plan_none": "No study plan yet — tap to set a target date and daily quotas",
        "plan_status_ahead": "Ahead of schedule",
        "plan_status_on_track": "On track",
        "plan_status_behind": "Behind — consider raising the daily quota",
        "plan_status_done": "Plan complete 🎉",
        "plan_status_past": "Target date passed — set a new one",
        "plan_status_none": "",
        "plan_forecast": "Target {target} ({days} days left) · projected finish {finish} · unseen {unseen} · due today {due}",
        "plan_forecast_no_target": "Unseen {unseen} · due today {due} · projected finish {finish}",
        "plan_ring": "{percent}%",
        "today_title": "Today's picks",
        "today_mix": "Mistakes {mistakes} · due {due} · new {new}",
        "today_start": "Start {count} cards",
        "today_empty": "Nothing due, missed or new today — rest day 🎉",
        "today_started": "Today's picks: {count} cards · mistakes {mistakes} · due {due} · new {new}",
        "today_none": "Today's picks are empty — nothing due, missed or new",
        "cover_title": "Deck cover",
        "cover_hint": "Pick a cover colour and icon for \u201c{name}\u201d (stored locally; the deck file is untouched).",
        "cover_color": "Colour",
        "cover_icon": "Icon",
        "cover_reset": "Reset to default",
        "cover_done": "Done",
        "cover_saved": "\u2713 Cover updated",
        "cover_edit": "Cover",
        "shortcut_today": "Start today's picks",
        "reminder_streak_risk": "🔥 {streak}-day streak — not started today, {remaining} cards left in today's plan. Keep it alive!",
        "reminder_behind": "📅 The study plan is behind — {remaining} cards left today, {days} days to the target.",
        "reminder_due_today": "⏰ {due} cards due today, {remaining} left in today's plan.",
        "reminder_today_done": "🎉 Today's plan complete! {streak}-day streak.",
        "reminder_plan_done": "🎓 Study plan fully complete. Amazing!",
        "reminder_start_new": "🌱 Learn some new cards today — {remaining} left in today's plan.",
        "reminder_rest": "☕ Nothing due today. Rest, or preview new cards.",
        "share": "Share pack",
        "share_title": "Share pack (.cardmark.json)",
        "share_hint": "Export the current deck as one share-pack file, or copy share text / a share code for a friend; imports preview name and card count before anything is added.",
        "share_current": "Current deck: {name} · {count} cards · {images} image reference(s)",
        "share_export_file": "Export pack file",
        "share_copy_text": "Copy share text",
        "share_copy_code": "Copy share code",
        "share_import_file": "Import pack file",
        "share_paste_hint": "Or paste a share code (CM1.…)",
        "share_paste_import": "Import from code",
        "share_exported": "✓ Share pack exported: {path}",
        "share_copied_text": "✓ Share text copied — paste it to a friend",
        "share_copied_code": "✓ Share code copied",
        "share_code_too_big": "Deck too big for a copyable code — export the pack file instead.",
        "share_bad": "Share pack cannot be imported: {error}",
        "share_preview_title": "Import share pack preview",
        "share_preview": "“{name}” · {count} cards · {images} image reference(s)",
        "share_preview_samples": "Preview: {samples}",
        "share_preview_images": "Note: image files are not embedded; photo cards show a placeholder first (references are listed in the pack).",
        "share_confirm": "Import {count} cards",
        "share_done": "✓ Imported share pack “{name}” ({count} cards) to {deck}",
        "share_empty": "No cards to share yet — open or add a deck first.",
        "sprint": "Sprint",
        "sprint_title": "Typing sprint (60s)",
        "sprint_hint": "Type answers against the clock: correct scores with combo bonus, near misses score partly, skipping breaks the combo. SM-2 progress is untouched.",
        "sprint_status": "⏱ {seconds}s · score {score} · combo ×{combo} · correct {correct}",
        "sprint_best": "Best {score}",
        "sprint_your_answer": "Answer:",
        "sprint_submit": "Submit",
        "sprint_skip": "Skip",
        "sprint_restart": "Play again",
        "sprint_correct": "✓ +{points}",
        "sprint_near": "Near +{points} (answer: {answer})",
        "sprint_wrong": "✗ Answer: {answer}",
        "sprint_skipped": "Skipped (answer: {answer})",
        "sprint_done": "🏁 Time! Score {score} · correct {correct} · best combo ×{combo}",
        "sprint_record": "🏆 New record!",
        "sprint_unavailable": "No cards suit the typing sprint (too long or photo-only) — try another scope.",
        "badge_first_steps": "First steps",
        "badge_answers_100": "100 answers",
        "badge_answers_500": "500 answers",
        "badge_answers_1000": "1,000 answers",
        "badge_streak_3": "3-day streak",
        "badge_streak_7": "7-day streak",
        "badge_streak_30": "30-day streak",
        "badge_mastered_10": "10 mastered",
        "badge_mastered_50": "50 mastered",
        "badge_mastered_100": "100 mastered",
        "badge_match_60": "Match under 1:00",
        "badge_match_30": "Match under 0:30",
    },
}

MODES = ("all", "due", "missed", "favorites", "leeches",
         "mistakes")  # v3.6.1: mistake book scope


def translate(language: str, key: str, **kwargs) -> str:
    table = STRINGS.get(language) if isinstance(language, str) \
        else None
    text = (table or STRINGS["zh"]).get(key, key)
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
        daily: Optional[dict] = None,
    ) -> None:
        self.cards = list(cards)
        self.stats = stats
        self.reverse = reverse
        self.type_mode = type_mode
        self.on_grade = on_grade
        self.daily = daily
        self._clock = clock
        self._started = clock()
        self.index = 0
        self.revealed = False
        self.reviewed = 0
        self.skipped = 0
        self.hint_shown = False
        self.correct = 0
        self.streak = 0
        self.best_streak = 0
        self.last_typed_correct: Optional[bool] = None
        self.grade_counts = {1: 0, 2: 0, 3: 0, 4: 0}
        self.graded: list = []  # (card, grade) in order
        self._undo_stack: list = []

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

    def skip(self) -> bool:
        """下一題: advance without grading — no stats, no daily
        count, no streak change.  Returns False when finished."""
        if self.finished:
            return False
        self.skipped += 1
        self.index += 1
        self.revealed = False
        self.hint_shown = False
        self.last_typed_correct = None
        return True

    def show_hint(self, language: str = "zh") -> str:
        """Reveal the hint (deck ``Hint:`` or auto) without
        revealing the answer."""
        card = self.current
        if card is None:
            return ""
        self.hint_shown = True
        return flashdrill.hint_for(card, language, reverse=self.reverse)

    def answer_multiple_choice(self, correct: bool) -> Optional[dict]:
        """Grade a multiple-choice pick: right = Good, wrong = Again."""
        if self.finished:
            return None
        self.revealed = True
        return self.grade(3 if correct else 1)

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
        # Snapshot everything undo must restore, before mutating.
        self._undo_stack.append({
            "card": card, "grade": grade, "index": self.index,
            "record": copy.deepcopy(self.stats.get(card.id)),
            "reviewed": self.reviewed, "correct": self.correct,
            "streak": self.streak, "best_streak": self.best_streak,
            "grade_counts": dict(self.grade_counts),
            "daily": copy.deepcopy(self.daily) if self.daily is not None
                     else None,
        })
        record = self.stats.setdefault(card.id, {
            "right": 0, "wrong": 0, "ease": flashdrill.DEFAULT_EASE,
            "interval": 0, "reps": 0, "due": None, "last_reviewed": None,
        })
        record["question"], record["answer"] = card.question, card.answer
        flashdrill.sm2_update(record, grade)
        if self.daily is not None:
            flashdrill.record_review_day(self.daily, grade)
        self.grade_counts[grade] += 1
        self.graded.append((card, grade))
        _snap = self._undo_stack[-1]

        self.reviewed += 1
        self.hint_shown = False
        if grade >= 2:  # Hard/Good/Easy count as recalled (matches CLI)
            self.correct += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
        else:
            self.streak = 0
        if self.on_grade is not None:
            try:
                self.on_grade(card, grade, record)
            except Exception:
                # Save failed: roll everything back so retrying the
                # grade counts it exactly once, never twice.
                self._undo_stack.pop()
                if _snap["record"] is None:
                    self.stats.pop(card.id, None)
                else:
                    self.stats[card.id] = _snap["record"]
                if self.daily is not None \
                        and _snap["daily"] is not None:
                    self.daily.clear()
                    self.daily.update(_snap["daily"])
                self.reviewed = _snap["reviewed"]
                self.correct = _snap["correct"]
                self.streak = _snap["streak"]
                self.best_streak = _snap["best_streak"]
                self.grade_counts = _snap["grade_counts"]
                if self.graded:
                    self.graded.pop()
                self.hint_shown = False
                raise

        self.index += 1
        self.revealed = False
        self.last_typed_correct = None
        return record

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    @property
    def missed_cards(self) -> list:
        """Cards graded Again (1) this session, in order, deduped."""
        seen, result = set(), []
        for card, grade in self.graded:
            if grade == 1 and card.id not in seen:
                seen.add(card.id)
                result.append(card)
        return result

    def undo(self) -> Optional[Card]:
        """Restore the state before the last grade; return its card.

        Stats record, daily counts, counters and position all go
        back, and the card is shown revealed so it can be re-graded.
        """
        if not self._undo_stack:
            return None
        _before = {
            "index": self.index, "reviewed": self.reviewed,
            "correct": self.correct, "streak": self.streak,
            "best_streak": self.best_streak,
            "grade_counts": dict(self.grade_counts),
            "graded": list(self.graded),
            "revealed": self.revealed,
            "stats": copy.deepcopy(self.stats),
            "daily": copy.deepcopy(self.daily)
                     if self.daily is not None else None,
        }
        snap = self._undo_stack.pop()
        card = snap["card"]
        if snap["record"] is None:
            self.stats.pop(card.id, None)
        else:
            self.stats[card.id] = snap["record"]
        if self.daily is not None and snap["daily"] is not None:
            self.daily.clear()
            self.daily.update(snap["daily"])
        self.index = snap["index"]
        self.reviewed = snap["reviewed"]
        self.correct = snap["correct"]
        self.streak = snap["streak"]
        self.best_streak = snap["best_streak"]
        self.grade_counts = snap["grade_counts"]
        if self.graded:
            self.graded.pop()
        self.revealed = True
        self.last_typed_correct = None
        if self.on_grade is not None:
            record = self.stats.get(card.id, {})
            try:
                self.on_grade(card, 0, record)  # persist the restore
            except Exception:
                self._undo_stack.append(snap)
                self.stats.clear()
                self.stats.update(_before["stats"])
                if self.daily is not None \
                        and _before["daily"] is not None:
                    self.daily.clear()
                    self.daily.update(_before["daily"])
                self.index = _before["index"]
                self.reviewed = _before["reviewed"]
                self.correct = _before["correct"]
                self.streak = _before["streak"]
                self.best_streak = _before["best_streak"]
                self.grade_counts = _before["grade_counts"]
                self.graded = _before["graded"]
                self.revealed = _before["revealed"]
                raise
        return card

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
            "grade_counts": dict(self.grade_counts),
            "missed_cards": self.missed_cards,
        }


class AppState:
    """Loaded decks + persistent stats, independent of the GUI toolkit."""

    def __init__(self, stats_file: Optional[Path] = None) -> None:
        if stats_file is None:
            migrate_legacy_data()
        self.stats_file = Path(stats_file) if stats_file else default_stats_path()
        self.cards: list[Card] = []
        self.issues: list = []
        self.deck_paths: list[Path] = []
        self.stats: dict[str, dict] = {}
        # Files skipped because they were not readable UTF-8; the
        # GUI surfaces these instead of crashing (core loaders raise
        # UnicodeDecodeError, which is not an OSError).
        self.load_warnings: list[str] = []
        try:
            self.daily: dict[str, dict] = flashdrill.load_daily(
                self.stats_file)
        except (OSError, ValueError):
            self.daily = {}
            self.load_warnings.append(str(self.stats_file))

    # -- loading -------------------------------------------------------
    def load_paths(self, paths: Sequence[Path]) -> tuple[int, list[Path]]:
        """Load deck files/directories. Returns (card count, missing).

        Non-UTF-8 / unreadable decks and stats are skipped with a
        recorded warning (``load_warnings``) instead of crashing.
        """
        files, missing = flashdrill.collect_deck_files(
            [Path(p) for p in paths])
        cards: list[Card] = []
        issues: list = []
        warnings: list[str] = []
        kept: list[Path] = []
        for path in files:
            try:
                text = Path(path).read_text(encoding="utf-8")
            except (OSError, ValueError):
                warnings.append(str(path))
                issues.append(flashdrill.Issue(
                    str(path), 0, "not readable as UTF-8; skipped"))
                continue
            deck_cards, deck_issues = flashdrill.parse_text(
                text, str(path))
            cards.extend(deck_cards)
            issues.extend(deck_issues)
            kept.append(path)
        self.cards = cards
        self.issues = issues
        self.deck_paths = kept
        try:
            self.stats = flashdrill.load_stats(self.stats_file, cards)
        except (OSError, ValueError):
            self.stats = {}
            warnings.append(str(self.stats_file))
        try:
            self.daily = flashdrill.load_daily(self.stats_file)
        except (OSError, ValueError):
            self.daily = {}
            if str(self.stats_file) not in warnings:
                warnings.append(str(self.stats_file))
        self.load_warnings = warnings
        return len(cards), missing

    def load_builtin_examples(self) -> int:
        count, _ = self.load_paths(builtin_deck_paths())
        return count

    def save_stats(self) -> None:
        # Same v3 payload core writes, atomically (temp +
        # os.replace); core save_stats is atomic too now, but
        # the desktop writes its in-memory records as-is.
        payload = {"version": 3, "cards": self.stats,
                   "daily": self.daily}
        atomic_write_text(
            self.stats_file,
            json.dumps(payload, indent=2, ensure_ascii=False,
                       allow_nan=False))

    # -- queries -------------------------------------------------------
    def all_tags(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for card in self.cards:
            for tag in card.tags:
                counts[tag] = counts.get(tag, 0) + 1
        return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))

    def select(self, mode: str = "all", tag: Optional[str] = None,
               shuffle: bool = False, seed: Optional[int] = None) -> list[Card]:
        if mode == "mistakes":
            # v3.6.1 mistake book: weakest first; a tag filter
            # narrows the book without losing that order.
            selected = flashdrill.mistake_cards(self.cards, self.stats)
            if tag:
                wanted = tag.lstrip("#").lower()
                selected = [c for c in selected
                            if wanted in c.tags]
        else:
            selected = flashdrill.filter_cards(
                self.cards, self.stats,
                tags=[tag] if tag else None,
                missed_only=(mode == "missed"),
                due_only=(mode == "due"),
                favorites_only=(mode == "favorites"),
                leeches_only=(mode == "leeches"),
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
            daily=self.daily,
        )

    def statistics(self) -> dict:
        # Duplicate card ids (folder decks / double load) count once.
        cards = list({c.id: c for c in self.cards}.values())
        stats = self.stats
        right = sum(max(0, flashdrill._safe_int(
            flashdrill._as_rec(stats.get(c.id)).get("right", 0)))
            for c in cards)
        wrong = sum(max(0, flashdrill._safe_int(
            flashdrill._as_rec(stats.get(c.id)).get("wrong", 0)))
            for c in cards)
        return {
            "total": len(cards),
            "reviewed": sum(
                1 for c in cards
                if isinstance(stats.get(c.id), dict)
                and stats[c.id].get("last_reviewed")),
            "due": sum(1 for c in cards
                       if flashdrill.is_due(stats.get(c.id))),
            "missed": len(flashdrill.filter_cards(
                cards, stats, missed_only=True)),
            "right": right,
            "wrong": wrong,
            "accuracy": (right / (right + wrong)) if (right + wrong) else 0.0,
            "tags": self.all_tags(),
            "dashboard": self.dashboard(),
        }

    def dashboard(self) -> dict:
        return flashdrill.dashboard_stats(self.cards, self.stats, self.daily)

    def search(self, query: str) -> list[Card]:
        return flashdrill.search_cards(self.cards, query)

    def starred_cards(self) -> list[Card]:
        return flashdrill.starred_cards(self.cards, self.stats)

    def starred_summary(self) -> dict:
        return flashdrill.starred_summary(self.cards, self.stats)

    def mistake_cards(self) -> list[Card]:
        return flashdrill.mistake_cards(self.cards, self.stats)

    def mistake_summary(self) -> dict:
        return flashdrill.mistake_summary(self.cards, self.stats)

    def achievement_badges(self, match_best_seconds=None) -> list[dict]:
        return flashdrill.achievement_badges(
            self.cards, self.stats, self.daily,
            match_best_seconds=match_best_seconds)

    def study_plan_forecast(self, plan=None) -> dict:
        return flashdrill.study_plan_forecast(
            self.cards, self.stats, self.daily, plan)

    def today_recommendation(self, plan=None) -> dict:
        """v3.7.1 smart today session (mistakes + due + new)."""
        return flashdrill.today_recommendation(
            self.cards, self.stats, self.daily, plan)

    def start_session_cards(self, cards, reverse: bool = False,
                            type_mode: bool = False
                            ) -> SessionController:
        return SessionController(
            list(cards), self.stats, reverse=reverse,
            type_mode=type_mode,
            on_grade=lambda *_: self.save_stats(),
            daily=self.daily)

    def deck_display_name(self) -> str:
        if self.deck_paths:
            return Path(self.deck_paths[0]).stem
        return "CardMark deck"

    def make_share_pack(self, name: str = "") -> dict:
        return flashdrill.make_share_pack(
            self.cards, name or self.deck_display_name())

    def import_share_pack(self, parsed: dict):
        """Write a parsed share pack as a new deck and load it.

        Returns (deck path, cards).  The deck lands beside the
        other imports in app-data; image references stay in the
        card text exactly as the pack carried them.
        """
        cards = list(parsed.get("cards") or [])
        stem = "".join(
            ch if ch.isalnum() or ch in "-_ " else "-"
            for ch in str(parsed.get("name") or "Shared deck")
        ).strip() or "Shared deck"
        target_dir = app_data_dir() / "decks" / "imported"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / (stem + ".md")
        suffix = 2
        while target.exists():
            target = target_dir / f"{stem}-{suffix}.md"
            suffix += 1
        target.write_text(flashdrill.cards_to_deck_text(
            cards, title=stem), encoding="utf-8")
        self.load_paths([target])
        return target, cards

    def practice_cards(self, mode: str = "all",
                       tag: Optional[str] = None) -> list[Card]:
        """Scope subset for any practice mode (v3.5.9).

        Empty stays empty — modes must say so instead of silently
        falling back to the whole deck.
        """
        return self.select(mode, tag, shuffle=False)

    def is_favorite(self, card: Card) -> bool:
        return flashdrill.is_favorite(self.stats, card)

    def toggle_favorite(self, card: Card) -> bool:
        state = flashdrill.set_favorite(
            self.stats, card, not self.is_favorite(card))
        self.save_stats()
        return state

    def text_target_deck(self) -> Path:
        """Deck a new text card is appended to (mirrors photo cards).

        The open deck when writable; otherwise a personal
        ``decks/my-cards.md`` in the app-data folder.
        """
        builtin = {str(p.resolve()) for p in builtin_deck_paths()}
        for path in self.deck_paths:
            if str(Path(path).resolve()) not in builtin:
                return Path(path)
        return app_data_dir() / "decks" / "my-cards.md"

    def add_text_card(self, question: str, answer: str,
                      tags: Sequence[str] = ()) -> tuple[Path, Card]:
        """Append a Q/A card to the target deck, reload, return it."""
        block = flashdrill.format_text_card(question, answer, list(tags))
        deck = self.text_target_deck()
        deck.parent.mkdir(parents=True, exist_ok=True)
        if deck.exists():
            current = deck.read_text(encoding="utf-8")
            separator = "" if current.endswith("\n\n") else \
                "\n" if current.endswith("\n") else "\n\n"
            deck.write_text(current + separator + block, encoding="utf-8")
        else:
            deck.write_text("# My Cards\n\n" + block, encoding="utf-8")
        if deck in self.deck_paths:
            self.load_paths(self.deck_paths)
        else:
            self.load_paths([deck])
        parsed, _issues = flashdrill.parse_text(block, str(deck))
        by_id = {card.id: card for card in self.cards}
        card = by_id.get(parsed[0].id) if parsed else None
        if card is None:  # pragma: no cover - defensive
            card = self.cards[-1]
        return deck, card

    # -- v3.5 card library: edit / delete / bulk / import / print --
    def _writable_card_source(self, card: Card) -> tuple[Path, Card]:
        """Deck file that may be rewritten for ``card``.

        Built-in example decks live inside the exe/repo and must
        never be modified: the first edit/delete materializes a
        personal copy under app-data and reloads from there.
        """
        builtin = {str(p.resolve()) for p in builtin_deck_paths()}
        source = Path(card.source) if card.source else self.text_target_deck()
        if str(source.resolve()) not in builtin:
            return source, card
        target_dir = app_data_dir() / "decks"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / source.name
        if not target.exists():
            target.write_text(source.read_text(encoding="utf-8"),
                              encoding="utf-8")
        paths = [target if str(Path(p).resolve()) in builtin else Path(p)
                 for p in self.deck_paths] or [target]
        # De-duplicate while keeping order (sample + examples).
        seen, unique = set(), []
        for path in paths:
            if str(path) not in seen:
                seen.add(str(path)); unique.append(path)
        self.load_paths(unique)
        for candidate in self.cards:
            if candidate.id == card.id and candidate.line == card.line:
                return target, candidate
        for candidate in self.cards:
            if candidate.id == card.id:
                return target, candidate
        return target, card

    def edit_card(self, card: Card, question: str, answer: str,
                  hint: str = "", tags: Sequence[str] = ()) -> Card:
        """Rewrite a card in its deck file; returns the fresh card."""
        path, current = self._writable_card_source(card)
        text = path.read_text(encoding="utf-8")
        path.write_text(flashdrill.replace_card_in_text(
            text, current, question, answer, hint, list(tags)),
            encoding="utf-8")
        self.load_paths(self.deck_paths or [path])
        new_id = flashdrill.Card(question.strip(), answer.strip()).id
        for candidate in self.cards:
            if candidate.id == new_id:
                return candidate
        return self.cards[-1] if self.cards else current

    def delete_cards(self, cards: Sequence[Card]) -> int:
        """Delete cards from their deck files (grouped by source)."""
        by_source: dict[str, list[Card]] = {}
        for card in cards:
            _path, current = self._writable_card_source(card)
            by_source.setdefault(current.source, []).append(current)
        removed = 0
        for source, group in by_source.items():
            path = Path(source)
            text = path.read_text(encoding="utf-8")
            path.write_text(
                flashdrill.delete_cards_from_text(text, group),
                encoding="utf-8")
            removed += len(group)
        if self.deck_paths:
            self.load_paths(self.deck_paths)
        return removed

    def bulk_favorite(self, cards: Sequence[Card]) -> int:
        for card in cards:
            flashdrill.set_favorite(self.stats, card, True)
        self.save_stats()
        return len(cards)

    def bulk_add_tags(self, cards: Sequence[Card],
                      tags: Sequence[str]) -> int:
        by_source: dict[str, list[Card]] = {}
        for card in cards:
            _path, current = self._writable_card_source(card)
            by_source.setdefault(current.source, []).append(current)
        for source, group in by_source.items():
            path = Path(source)
            path.write_text(flashdrill.add_tags_in_text(
                path.read_text(encoding="utf-8"), group, list(tags)),
                encoding="utf-8")
        if self.deck_paths:
            self.load_paths(self.deck_paths)
        return len(cards)

    def import_file(self, path: Path) -> tuple[Path, list[Card], list[str]]:
        """Import CSV/TSV/Anki txt as a new deck in app-data.

        Duplicates against the currently loaded cards are skipped
        with warnings.  Returns (deck path, imported, warnings).
        """
        path = Path(path)
        imported, warnings = flashdrill.parse_import_text(
            path.read_text(encoding="utf-8-sig"), fmt=path.suffix,
            source=str(path), existing=self.cards)
        target_dir = app_data_dir() / "decks" / "imported"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / (path.stem + ".md")
        suffix = 2
        while target.exists():
            target = target_dir / f"{path.stem}-{suffix}.md"
            suffix += 1
        target.write_text(flashdrill.cards_to_deck_text(
            imported, title=path.stem or "Imported"), encoding="utf-8")
        if imported:
            self.load_paths([target])
        return target, imported, warnings

    def browser_cards(self, query: str = "",
                      sort: str = "added",
                      mastery: Optional[str] = None) -> list[Card]:
        return flashdrill.sort_cards(
            flashdrill.filter_by_mastery(
                flashdrill.search_cards(self.cards, query),
                self.stats, mastery),
            self.stats, sort)

    # -- v3.5.8 folders + Quizlet import --
    def deck_entries(self, paths: Sequence[Path]) -> list[dict]:
        """Folder-ready deck entries keyed by file path.

        Unreadable/missing files yield an empty entry instead of
        raising, so a folder overview never crashes on a deck
        that was moved away."""
        entries = []
        for path in paths:
            path = Path(path)
            if not path.exists():
                continue  # missing decks count as missing, not empty
            try:
                cards = flashdrill.parse_deck(path)
            except Exception:
                cards = []
            entries.append({"key": str(path), "name": path.name,
                            "cards": cards})
        return entries

    def folder_summaries(self, folders: list[dict],
                         paths: Sequence[Path]) -> list[dict]:
        return flashdrill.folder_summaries(
            folders, self.deck_entries(paths), self.stats)

    def import_quizlet_text(self, text: str, term_sep: str = "tab",
                            card_sep: str = "newline",
                            title: str = "Quizlet",
                            ) -> tuple[Optional[Path], list[Card],
                                       list[str]]:
        """Import Quizlet-style text as a new deck in app-data.

        Returns (deck path or None when nothing imported, cards,
        warnings).  Duplicates against loaded cards are skipped."""
        imported, warnings = flashdrill.parse_quizlet_text(
            text, term_sep, card_sep, existing=self.cards)
        if not imported:
            return None, [], warnings
        stem = "".join(
            ch if ch.isalnum() or ch in "-_ " else "-"
            for ch in (title or "Quizlet")).strip() or "Quizlet"
        target_dir = app_data_dir() / "decks" / "imported"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / (stem + ".md")
        suffix = 2
        while target.exists():
            target = target_dir / f"{stem}-{suffix}.md"
            suffix += 1
        target.write_text(flashdrill.cards_to_deck_text(
            imported, title=stem), encoding="utf-8")
        self.load_paths([target])
        return target, imported, warnings

    def printable_html(self, language: str = "zh",
                       mode: str = "all",
                       tag: Optional[str] = None) -> str:
        cards = self.select(mode, tag)
        title = self.deck_paths[0].stem if self.deck_paths else "CardMark"
        return flashdrill.printable_html(cards, title=title,
                                         language=language)

    def deck_summaries(self) -> list[dict]:
        return flashdrill.deck_summaries(self.cards, self.stats)

    def make_backup(self, settings: Optional[dict] = None) -> dict:
        return flashdrill.make_backup(
            self.stats, self.daily, settings or {}, cards=self.cards)

    def apply_backup(self, backup: dict, mode: str = "merge") -> dict:
        """Restore a parsed backup into stats/daily; returns settings."""
        stats, daily, settings = flashdrill.merge_backup(
            self.stats, self.daily, backup, mode=mode, cards=self.cards)
        self.stats, self.daily = stats, daily
        self.save_stats()
        return settings

    def check(self) -> list:
        return flashdrill.check_cards(self.cards, self.issues)

    def export(self, fmt: str, mode: str = "all",
               tag: Optional[str] = None) -> str:
        return flashdrill.export_cards(self.select(mode, tag), fmt)

    # -- photo cards ---------------------------------------------------
    def photo_target_deck(self) -> Path:
        """Deck a new photo card is appended to.

        The currently open deck when there is one; the built-in
        examples live inside the exe and are not writable, so with
        only examples (or nothing) loaded, photo cards go to a
        personal ``decks/my-photos.md`` in the app-data folder.
        """
        builtin = {str(p.resolve()) for p in builtin_deck_paths()}
        for path in self.deck_paths:
            if str(Path(path).resolve()) not in builtin:
                return Path(path)
        return app_data_dir() / "decks" / "my-photos.md"

    def add_photo_card(self, image_path: Path, question: str,
                       answer: str, tags: Sequence[str] = (),
                       now: Optional[datetime] = None,
                       placement: str = "question") -> tuple[Path, Card]:
        """Save an image card, reload, and return (deck, new card)."""
        deck, cards = self.add_image_cards(
            [(Path(image_path), question, answer, tags, placement)],
            now=now)
        return deck, cards[0]

    def add_image_cards(self, items: Sequence[tuple],
                        now: Optional[datetime] = None
                        ) -> tuple[Path, list[Card]]:
        """Save several image cards, reload once, return (deck, cards).

        Each item is ``(image_path, question, answer, tags)`` or the
        same plus ``placement`` (``"question"`` / ``"answer"``).
        """
        deck = self.photo_target_deck()
        blocks = []
        for item in items:
            image_path, question, answer, tags = item[:4]
            placement = item[4] if len(item) > 4 else "question"
            _asset, block = save_photo_card(
                Path(image_path), deck, question, answer, tags,
                now=now, placement=placement)
            blocks.append(block)
        if deck in self.deck_paths:
            self.load_paths(self.deck_paths)
        else:
            self.load_paths([deck])
        by_id = {card.id: card for card in self.cards}
        cards = []
        for block in blocks:
            parsed, _issues = flashdrill.parse_text(block, str(deck))
            if parsed and parsed[0].id in by_id:
                cards.append(by_id[parsed[0].id])
        if not cards and self.cards:  # pragma: no cover - defensive
            cards = [self.cards[-1]]
        return deck, cards


# ---------------------------------------------------------------------------
# Image cards (v2.8.0 photo, v2.9.0 upload) — drill a picture
#
# The photo file is copied next to its deck under ``assets/`` with a
# timestamped name (never overwriting), and the card is appended to
# the deck as plain Markdown: ``Q: ![photo](assets/...)``.  The deck
# stays a normal text file — diffable, portable, and the photo
# travels with it.  All helpers here are pure or plain file I/O so
# they unit-test headlessly; only load_tk_photo touches Tk/Pillow.
# ---------------------------------------------------------------------------

PHOTO_EXTENSIONS = flashdrill.IMAGE_EXTENSIONS
PHOTO_ASSETS_DIR = "assets"
# Card photos are capped so a portrait phone shot never squeezes the
# question/answer off the card; the cap also shrinks with the card
# height at render time (see _set_card_text).
PHOTO_MAX_HEIGHT = 280
PHOTO_ANSWER_MAX_HEIGHT = 220


def is_photo_file(path: Path) -> bool:
    return Path(path).suffix.lower() in PHOTO_EXTENSIONS


def parse_tag_input(text: str) -> list[str]:
    """Tags field text -> clean tag list (``#cat, cute`` -> both)."""
    return sorted({part.lstrip("#").strip().lower()
                   for part in re.split(r"[,\s]+", text or "")
                   if part.strip("# ")})


class ImageUploadQueue:
    """A batch of images being turned into cards, one sheet at a time.

    Pure state (no Tk): the dialog asks for ``current``, then calls
    ``advance(saved)`` on save/skip.  ``saved`` collects the cards
    already written so finishing can jump to the first new one.
    """

    def __init__(self, paths: Sequence[Path]) -> None:
        self.paths = [Path(p) for p in paths]
        self.index = 0
        self.saved: list = []
        self.deck: Optional[Path] = None

    @property
    def total(self) -> int:
        return len(self.paths)

    @property
    def current(self) -> Optional[Path]:
        if 0 <= self.index < len(self.paths):
            return self.paths[self.index]
        return None

    @property
    def remaining(self) -> list[Path]:
        return self.paths[self.index:]

    @property
    def done(self) -> bool:
        return self.index >= len(self.paths)

    def advance(self, card=None, deck: Optional[Path] = None) -> bool:
        """Record an outcome and move on; True when more remain."""
        if card is not None:
            self.saved.append(card)
        if deck is not None:
            self.deck = deck
        self.index += 1
        return not self.done


def filename_answer(path: Path) -> str:
    """Quick-batch answer from a filename: ``red-cat_2.jpg`` -> text."""
    stem = re.sub(r"[-_]+", " ", Path(path).stem).strip()
    stem = re.sub(r"\s+", " ", stem)
    return stem or "image"


def grab_clipboard_image(grabber=None,
                         directory: Optional[Path] = None,
                         now: Optional[datetime] = None
                         ) -> Optional[Path]:
    """Clipboard image as a temp PNG file, or ``None`` when empty.

    Uses Pillow's ``ImageGrab`` (bundled in the Windows exe).  On
    Windows it may return a list of copied file paths instead of
    pixels; the first image file wins.  No Pillow, an empty
    clipboard, or any grab failure all return ``None`` — the caller
    shows a quiet hint, never a crash.  ``grabber`` is injectable
    for tests.
    """
    if grabber is None:
        if ImageGrab is None:
            return None
        grabber = ImageGrab.grabclipboard
    try:
        grabbed = grabber()
    except Exception:
        return None
    if grabbed is None:
        return None
    if isinstance(grabbed, (list, tuple)):
        for entry in grabbed:
            path = Path(str(entry))
            if is_photo_file(path) and path.is_file():
                return path
        return None
    if isinstance(grabbed, (str, Path)):
        path = Path(grabbed)
        return path if is_photo_file(path) and path.is_file() else None
    # A Pillow image: persist it so the normal upload flow applies.
    directory = Path(directory) if directory else \
        app_data_dir() / "clipboard"
    try:
        directory.mkdir(parents=True, exist_ok=True)
        name = photo_asset_name("clipboard.png", now,
                                [p.name for p in directory.iterdir()])
        target = directory / name
        grabbed.convert("RGB").save(target, "PNG")
    except Exception:
        return None
    return target


def photo_asset_name(original: str, now: Optional[datetime] = None,
                     existing: Sequence[str] = ()) -> str:
    """Timestamped asset filename that never collides.

    ``IMG_1234.JPG`` -> ``img-1234-20261225-154500.jpg``; a second
    upload in the same second gets ``-2``, ``-3``, ...
    """
    now = now or datetime.now()
    path = Path(original)
    stem = re.sub(r"[^A-Za-z0-9]+", "-", path.stem).strip("-").lower()
    stem = stem or "photo"
    suffix = path.suffix.lower() or ".jpg"
    stamp = now.strftime("%Y%m%d-%H%M%S")
    taken = set(existing)
    candidate = f"{stem}-{stamp}{suffix}"
    counter = 2
    while candidate in taken:
        candidate = f"{stem}-{stamp}-{counter}{suffix}"
        counter += 1
    return candidate


def save_photo_card(image_path: Path, deck_path: Path, question: str,
                    answer: str, tags: Sequence[str] = (),
                    now: Optional[datetime] = None,
                    placement: str = "question") -> tuple[Path, str]:
    """Copy ``image_path`` into ``<deck dir>/assets/`` and append the
    card to ``deck_path`` (created with a heading when new).

    Returns ``(asset_path, markdown_block)``.
    """
    image_path, deck_path = Path(image_path), Path(deck_path)
    assets = deck_path.parent / PHOTO_ASSETS_DIR
    assets.mkdir(parents=True, exist_ok=True)
    existing = [p.name for p in assets.iterdir()] if assets.is_dir() else []
    asset = assets / photo_asset_name(image_path.name, now, existing)
    shutil.copyfile(image_path, asset)
    block = flashdrill.format_photo_card(
        f"{PHOTO_ASSETS_DIR}/{asset.name}", question, answer, list(tags),
        placement=placement)
    deck_path.parent.mkdir(parents=True, exist_ok=True)
    if deck_path.exists():
        current = deck_path.read_text(encoding="utf-8")
        separator = "" if current.endswith("\n\n") else \
            "\n" if current.endswith("\n") else "\n\n"
        deck_path.write_text(current + separator + block,
                             encoding="utf-8")
    else:
        deck_path.write_text("# My Photos\n\n" + block, encoding="utf-8")
    return asset, block


def fit_image_size(width: int, height: int, max_width: int,
                   max_height: int) -> tuple[int, int]:
    """Aspect-preserving fit inside the box; never upscales (pure)."""
    if width <= 0 or height <= 0:
        return (max(1, max_width), max(1, max_height))
    scale = min(max_width / width, max_height / height, 1.0)
    return (max(1, round(width * scale)), max(1, round(height * scale)))


def photo_decode_plan(path: Path,
                      pillow_available: bool = PILLOW_AVAILABLE) -> str:
    """How a photo would be decoded: ``pillow`` / ``tk`` / ``none``.

    Pillow handles every accepted format.  Without it, Tk's own
    PhotoImage covers PNG/GIF (Tk 8.6+); JPEG/WebP/BMP then degrade
    to a placeholder rather than an error.
    """
    if pillow_available:
        return "pillow"
    if Path(path).suffix.lower() in (".png", ".gif"):
        return "tk"
    return "none"


def _rounded_photo(image, radius: int, background: str):
    """Pillow image with rounded corners on the card-face colour."""
    if radius <= 0:
        return image
    mask = Image.new("L", image.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, image.width - 1, image.height - 1), radius, fill=255)
    backdrop = Image.new("RGB", image.size, background)
    backdrop.paste(image, (0, 0), mask)
    return backdrop


def load_tk_photo(path: Path, max_width: int, max_height: int,
                  background: str = "#fbfcfb", radius: int = 24):
    """Decode ``path`` to a Tk image fitted in the box, or ``None``.

    Phone photos get EXIF orientation applied and rounded corners;
    any failure (missing file, corrupt data, no Pillow for JPEG)
    returns ``None`` so callers show a placeholder, never crash.
    The caller must keep a reference to the returned image.
    """
    path = Path(path)
    if not path.is_file():
        return None
    plan = photo_decode_plan(path)
    try:
        if plan == "pillow":
            with Image.open(path) as opened:
                image = ImageOps.exif_transpose(opened).convert("RGB")
            size = fit_image_size(image.width, image.height,
                                  max_width, max_height)
            if size != image.size:
                image = image.resize(size, Image.LANCZOS)
            image = _rounded_photo(
                image, min(radius, size[0] // 2, size[1] // 2), background)
            return ImageTk.PhotoImage(image)
        if plan == "tk" and tk is not None:
            image = tk.PhotoImage(file=str(path))
            factor = max(1, -(-image.width() // max(1, max_width)),
                         -(-image.height() // max(1, max_height)))
            if factor > 1:
                image = image.subsample(factor, factor)
            return image
    except Exception:  # corrupt/unsupported photo -> placeholder
        return None
    return None


# ---------------------------------------------------------------------------
# Fluid motion engine (pure logic — headless-testable, no Tk dependencies)
#
# The GUI mirrors Apple's fluid-interface language: interruptible,
# spring-driven motion that always continues from the *current* value
# and velocity, never from a queued start point.  Everything in this
# section is plain math so it can be unit-tested without a display.
# ---------------------------------------------------------------------------

import math

# Motion tokens (milliseconds) — tuned to the iOS spec.
SEGMENT_MS = 320          # segmented-control pill travel
SWITCH_MS = 280           # UISwitch thumb travel
PRESS_IN_MS = 80          # button press-down shrink
PRESS_OUT_MS = 220        # button release rebound
FLIP_HALF_MS = 190        # one half of the card flip
SLIDE_MS = 320            # directional content slide / fade
HEIGHT_MS = 320           # panel height morph
PROGRESS_MS = 340         # progress-bar glide
NUMBER_MS = 300           # streak / accuracy number transition
FRAME_MS = 8              # ~120 Hz animation tick


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if value < low else high if value > high else value


def lerp(start: float, end: float, t: float) -> float:
    return start + (end - start) * t


def cubic_bezier(x1: float, y1: float, x2: float, y2: float):
    """Return a CSS-style cubic-bezier easing function f(t) -> progress.

    Solves the parametric curve for x with Newton iterations plus a
    bisection fallback, exactly like a browser compositor would.
    """
    def curve(a1: float, a2: float, t: float) -> float:
        u = 1.0 - t
        return 3.0 * u * u * t * a1 + 3.0 * u * t * t * a2 + t * t * t

    def slope(a1: float, a2: float, t: float) -> float:
        u = 1.0 - t
        return (3.0 * u * u * a1 + 6.0 * u * t * (a2 - a1)
                + 3.0 * t * t * (1.0 - a2))

    def easing(t: float) -> float:
        t = clamp(t)
        if t in (0.0, 1.0):
            return t
        guess = t
        for _ in range(8):  # Newton–Raphson
            err = curve(x1, x2, guess) - t
            if abs(err) < 1e-6:
                break
            deriv = slope(x1, x2, guess)
            if abs(deriv) < 1e-6:
                break
            guess -= err / deriv
        else:  # pragma: no cover - bisection fallback
            lo, hi = 0.0, 1.0
            guess = t
            for _ in range(32):
                if curve(x1, x2, guess) < t:
                    lo = guess
                else:
                    hi = guess
                guess = (lo + hi) / 2.0
        return curve(y1, y2, clamp(guess))

    return easing


# iOS damping curves from the design spec.
IOS_EASE = cubic_bezier(0.22, 1.0, 0.36, 1.0)       # decisive, soft landing
SPRING_EASE = cubic_bezier(0.34, 1.32, 0.42, 1.0)   # slight overshoot
EASE_OUT = cubic_bezier(0.0, 0.0, 0.58, 1.0)
EASE_IN = cubic_bezier(0.42, 0.0, 1.0, 1.0)


class Spring:
    """Damped harmonic oscillator integrated with semi-implicit Euler.

    ``stiffness``/``damping`` follow the SwiftUI spring model: the
    damping ratio zeta = damping / (2*sqrt(stiffness*mass)); zeta < 1
    overshoots, zeta ~= 1 settles without oscillation.  Retargeting
    keeps the current value *and* velocity, which is what makes rapid
    re-taps redirect smoothly instead of restarting.
    """

    def __init__(self, value: float = 0.0, target: Optional[float] = None,
                 stiffness: float = 260.0, damping: float = 30.0,
                 mass: float = 1.0, velocity: float = 0.0) -> None:
        self.value = float(value)
        self.target = float(value if target is None else target)
        self.velocity = float(velocity)
        self.stiffness = float(stiffness)
        self.damping = float(damping)
        self.mass = float(mass)

    @property
    def damping_ratio(self) -> float:
        return self.damping / (2.0 * math.sqrt(self.stiffness * self.mass))

    def retarget(self, target: float) -> None:
        """Aim at a new target, preserving value and velocity."""
        self.target = float(target)

    def step(self, dt: float) -> float:
        """Advance by ``dt`` seconds (sub-stepped for stability)."""
        if dt <= 0:
            return self.value
        steps = max(1, int(dt / 0.004) + 1)
        h = dt / steps
        for _ in range(steps):
            force = (-self.stiffness * (self.value - self.target)
                     - self.damping * self.velocity)
            self.velocity += (force / self.mass) * h
            self.value += self.velocity * h
        return self.value

    def settled(self, epsilon: float = 0.001,
                velocity_epsilon: float = 0.01) -> bool:
        return (abs(self.value - self.target) <= epsilon
                and abs(self.velocity) <= velocity_epsilon)

    def snap(self) -> float:
        self.value = self.target
        self.velocity = 0.0
        return self.value


class Animation:
    """One timed tween; retargeting continues from the live value."""

    def __init__(self, start: float, target: float, duration_ms: float,
                 easing, start_time: float) -> None:
        self.start = float(start)
        self.target = float(target)
        self.duration = max(0.0, float(duration_ms)) / 1000.0
        self.easing = easing
        self.start_time = float(start_time)

    def value_at(self, now: float) -> float:
        if self.duration <= 0:
            return self.target
        t = clamp((now - self.start_time) / self.duration)
        return lerp(self.start, self.target, self.easing(t))

    def done_at(self, now: float) -> bool:
        return self.duration <= 0 or now - self.start_time >= self.duration

    def retarget(self, target: float, now: float,
                 duration_ms: Optional[float] = None,
                 easing=None) -> "Animation":
        return Animation(
            self.value_at(now), target,
            self.duration * 1000.0 if duration_ms is None else duration_ms,
            easing or self.easing, now)


def motion_duration(base_ms: float, reduce_motion: bool) -> float:
    """Reduced motion collapses every travel to an instant cut/fade."""
    return 0.0 if reduce_motion else float(base_ms)


def parse_color(color: str) -> tuple[int, int, int]:
    text = color.lstrip("#")
    return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))


def lerp_color(start: str, end: str, t: float) -> str:
    """Crossfade two ``#rrggbb`` colors (t may overshoot; it clamps)."""
    t = clamp(t)
    a, b = parse_color(start), parse_color(end)
    channels = [round(lerp(a[i], b[i], t)) for i in range(3)]
    return "#{:02x}{:02x}{:02x}".format(*channels)


def segment_rects(width: float, count: int, pad: float = 3.0):
    """Equal-width option rects (x, w) inside a segmented track."""
    if count <= 0:
        return []
    inner = max(0.0, width - 2 * pad)
    slot = inner / count
    return [(pad + i * slot, slot) for i in range(count)]


def toggle_thumb(t: float, track_w: float = 52.0, thumb_d: float = 28.0,
                 pad: float = 2.0, stretch: float = 0.0):
    """UISwitch thumb geometry: (x, width) for travel ``t`` in [0, 1].

    ``stretch`` (0..1) is the press-and-hold elongation: the thumb
    grows up to 6 px toward its direction of travel, iOS-style.
    """
    travel = track_w - thumb_d - 2 * pad
    grow = 6.0 * clamp(stretch)
    if t < 0.5:  # anchored left, grows rightward
        return pad + travel * t, thumb_d + grow
    return pad + travel * t - grow, thumb_d + grow


def press_inset(scale: float, width: float, height: float):
    """Pixel insets that simulate scaling a rect about its centre."""
    return (width * (1.0 - scale) / 2.0, height * (1.0 - scale) / 2.0)


class Animator:
    """Drives tweens and springs from one ~120 Hz ``after`` loop.

    Animations are keyed; starting a new one under an existing key
    *interrupts* it — tweens continue from the current value, springs
    keep their velocity — so frantic clicking redirects motion instead
    of queueing it.  Only the affected widget redraws each frame.
    """

    def __init__(self, root, clock: Callable[[], float] = time.monotonic,
                 reduce_motion: Callable[[], bool] = lambda: False) -> None:
        self._root = root
        self._clock = clock
        self._reduce_motion = reduce_motion
        self._entries: dict = {}
        self._after_id = None
        self._last_tick: Optional[float] = None

    # -- public API ----------------------------------------------------
    def animate(self, key, start: float, target: float, duration_ms: float,
                easing, on_update, on_done=None) -> None:
        now = self._clock()
        existing = self._entries.get(key)
        if existing is not None and existing["kind"] == "tween" \
                and not self._reduce_motion():
            # Interrupt: hand the live value *and velocity* to a spring
            # aimed at the new target, so motion redirects with its
            # momentum intact instead of restarting a tween.
            old = existing["anim"]
            current = old.value_at(now)
            velocity = (current - old.value_at(now - 0.016)) / 0.016
            spring = Spring(current, target, stiffness=300.0,
                            damping=31.0, velocity=velocity)
            self._entries[key] = {
                "kind": "spring", "spring": spring,
                "epsilon": max(0.001, abs(target - current) * 0.001),
                "on_update": on_update, "on_done": on_done}
            self._schedule()
            return
        anim = Animation(start, target, duration_ms, easing, now)
        duration = motion_duration(duration_ms, self._reduce_motion())
        if duration <= 0:
            self._entries.pop(key, None)
            on_update(float(target))
            if on_done is not None:
                on_done()
            return
        anim.duration = duration / 1000.0
        self._entries[key] = {"kind": "tween", "anim": anim,
                              "on_update": on_update, "on_done": on_done}
        self._schedule()

    def spring_to(self, key, start: float, target: float, on_update,
                  stiffness: float = 260.0, damping: float = 30.0,
                  epsilon: float = 0.001, on_done=None) -> None:
        existing = self._entries.get(key)
        if existing is not None and existing["kind"] == "spring":
            spring = existing["spring"]
            spring.stiffness, spring.damping = stiffness, damping
            spring.retarget(target)  # velocity preserved: true redirect
        else:
            spring = Spring(start, target, stiffness, damping)
        if self._reduce_motion():
            self._entries.pop(key, None)
            on_update(float(target))
            if on_done is not None:
                on_done()
            return
        self._entries[key] = {"kind": "spring", "spring": spring,
                              "epsilon": epsilon,
                              "on_update": on_update, "on_done": on_done}
        self._schedule()

    def cancel(self, key) -> None:
        self._entries.pop(key, None)

    def cancel_all(self) -> None:
        self._entries = {}

    def finish_all(self) -> None:
        """Snap every running animation to its target (reduced motion)."""
        entries, self._entries = self._entries, {}
        for entry in entries.values():
            try:
                target = (entry["anim"].target
                          if entry["kind"] == "tween"
                          else entry["spring"].target)
                entry["on_update"](float(target))
                if entry["on_done"] is not None:
                    entry["on_done"]()
            except Exception:
                continue  # one dead widget must not stop the rest

    def is_running(self, key) -> bool:
        return key in self._entries

    # -- frame loop ------------------------------------------------------
    def _schedule(self) -> None:
        if self._after_id is None and self._entries:
            self._last_tick = self._clock()
            self._after_id = self._root.after(FRAME_MS, self._tick)

    def _tick(self) -> None:
        self._after_id = None
        now = self._clock()
        dt = 0.016 if self._last_tick is None else min(
            0.05, max(0.0, now - self._last_tick))
        self._last_tick = now
        finished = []
        try:
            for key, entry in list(self._entries.items()):
                try:
                    if entry["kind"] == "tween":
                        anim = entry["anim"]
                        entry["on_update"](anim.value_at(now))
                        if anim.done_at(now):
                            finished.append((key, entry))
                    else:
                        spring = entry["spring"]
                        spring.step(dt)
                        if spring.settled(entry["epsilon"],
                                          entry["epsilon"] * 20.0):
                            spring.snap()
                            entry["on_update"](spring.value)
                            finished.append((key, entry))
                        else:
                            entry["on_update"](spring.value)
                except Exception:
                    # Bad entry (destroyed widget, broken callback):
                    # drop it and keep every other animation alive.
                    if self._entries.get(key) is entry:
                        del self._entries[key]
            for key, entry in finished:
                if self._entries.get(key) is entry:
                    del self._entries[key]
                    if entry["on_done"] is not None:
                        try:
                            entry["on_done"]()
                        except Exception:
                            continue
        finally:
            # Always keep the frame loop alive while work remains,
            # even if a callback above misbehaved.
            if self._entries and self._after_id is None:
                try:
                    self._after_id = self._root.after(
                        FRAME_MS, self._tick)
                except Exception:
                    self._after_id = None


# ---------------------------------------------------------------------------
# Tkinter GUI — cool mist light edition (bilingual)
# ---------------------------------------------------------------------------

# Design tokens — pure-white light + night themes (v3.1.0).
# Light: a pure-white field; cards/panels are a whisper-grey surface
# (#f7f7f8) with a 1px hairline and soft shadow so layers still read
# on white.  Night inverts the monochrome system: near-black field,
# dark-grey cards, white labels, white pill with black text.  Black
# (light) / white (night) stays the single accent; semantic colours
# survive only as small desaturated icons and feedback text, lifted
# slightly at night so they stay readable on dark surfaces.
THEMES = {
    "light": {
        "void": "#f2f2f4",      # behind everything (popover shadow bed)
        "bg": "#ffffff",        # pure-white field
        "panel": "#f7f7f8",     # whisper-grey floating surface
        "card": "#f7f7f8",      # card face, one step off the field
        "badge": "#efeff1",     # icon-badge container
        "track": "#e8e8ea",     # segmented / progress track
        "hairline": "#e1e1e4",  # fine divider
        "specular": "#ffffff",  # top-edge highlight
        "pill": "#ffffff",      # selected segmented pill
        "pill_fg": "#111111",
        "fg": "#111111",        # near-black primary label
        "muted": "#55565a",     # secondary label
        "faint": "#76777c",     # tertiary label
        "accent": "#111111",    # black is the single accent
        "accent_fg": "#ffffff",  # text/icon on the accent pill
        "green": "#4e7a5f",     # desaturated semantics (icons/text)
        "red": "#a85a54",
        "orange": "#a9824f",
        "teal": "#5e6e82",
        "shadow": "#e4e4e7",    # soft shadow under floating cards
    },
    "night": {
        "void": "#000000",
        "bg": "#0b0b0f",        # deep-black field
        "panel": "#1a1a1f",     # dark-grey floating surface
        "card": "#1c1c21",      # card face
        "badge": "#26262c",
        "track": "#2a2a30",
        "hairline": "#33333a",
        "specular": "#3a3a42",
        "pill": "#3a3a42",      # selected segmented pill
        "pill_fg": "#f5f5f7",
        "fg": "#f5f5f7",        # near-white primary label
        "muted": "#b8b8bf",
        "faint": "#9a9aa2",
        "accent": "#f5f5f7",    # white pill…
        "accent_fg": "#111111",  # …with black text (inverted)
        "green": "#8fb8a0",
        "red": "#d79a94",
        "orange": "#d3b183",
        "teal": "#9db3cc",
        "shadow": "#000000",
    },
}
THEME_NAMES = tuple(THEMES)


def normalize_theme(name) -> str:
    """Unknown / missing / unhashable theme settings -> light."""
    return name if isinstance(name, str) and name in THEMES \
        else "light"


# Live token dict every widget reads at draw time.  apply_theme()
# mutates it in place so existing references stay valid.
COLORS = dict(THEMES["light"])
CURRENT_THEME = "light"


def apply_theme(name) -> str:
    """Switch the live palette; returns the theme actually applied."""
    global CURRENT_THEME
    CURRENT_THEME = normalize_theme(name)
    COLORS.clear()
    COLORS.update(THEMES[CURRENT_THEME])
    return CURRENT_THEME


# Spacing scale (px): generous, consistent breathing room.
SPACE = {"page": 40, "section": 24, "group": 16, "item": 10, "tight": 6}
# Concentric corner radii: inner = outer - padding.
RADIUS = {"card": 34.0, "panel": 26.0, "sheet": 28.0, "menu": 20.0,
          "control": 18.0, "input": 16.0, "pill": 999.0}
# Apple popover geometry: generous padding, tall touch rows, and a
# hover highlight whose radius is concentric with the menu shell.
MENU_PAD = 8.0
MENU_ROW_H = 48.0
MENU_SHADOW = 18.0  # transparent margin the soft shadow lives in


def concentric_radius(outer: float, padding: float) -> float:
    """Inner corner radius that stays concentric with its container."""
    return max(0.0, outer - padding)


def menu_row_radius() -> float:
    """Hover-row radius, concentric inside the popover shell."""
    return concentric_radius(RADIUS["menu"], MENU_PAD)


# ---------------------------------------------------------------------------
# Fashion editorial typography (v2.7.0; all-caps wordmark v2.7.1)
#
# Three bundled OFL families carry the whole interface, registered
# privately at startup so the Windows .exe looks identical everywhere:
#   * Playfair Display SemiBold — high-contrast display serif for the
#     masthead wordmark and Latin card questions (the fashion voice).
#   * Inter Regular / Medium / SemiBold — the quiet UI sans for Latin
#     buttons, labels, answers and numbers.
#   * jf open 粉圓 2.1 (justfont open huninn) — a rounded
#     Traditional-Chinese face for every Chinese UI label and Chinese
#     card content, so the toolbar （開啟／拍照圖片／搜尋／新增卡）
#     matches the squircle surfaces instead of a square system font.
# CJK text is routed to huninn first, then the platform's
# Traditional-Chinese system font (JhengHei UI on Windows, PingFang TC
# on macOS, Noto Sans CJK TC on Linux).  Every stack ends in a system
# font, so a missing or unregistrable bundled font degrades gracefully.
FONT_FILES = {
    "PlayfairDisplay-SemiBold.ttf": "Playfair Display SemiBold",
    "Inter-Regular.ttf": "Inter",
    "Inter-Medium.ttf": "Inter Medium",
    "Inter-SemiBold.ttf": "Inter SemiBold",
    "jf-openhuninn-2.1.ttf": "jf-openhuninn-2.1",
}
FONT_LICENSE_FILES = ("OFL-PlayfairDisplay.txt", "OFL-Inter.txt",
                      "OFL-openhuninn.txt")

FONT_DISPLAY_STACK = ("Playfair Display SemiBold", "Playfair Display",
                      "Georgia", "Times New Roman", "DejaVu Serif")
FONT_STACK = ("Inter", "SF Pro Text", "Segoe UI", "Helvetica Neue",
              "DejaVu Sans")
FONT_MEDIUM_STACK = ("Inter Medium", "Inter", "SF Pro Text",
                     "Segoe UI", "DejaVu Sans")
FONT_SEMIBOLD_STACK = ("Inter SemiBold", "Inter", "SF Pro Display",
                       "Segoe UI", "DejaVu Sans")
# Huninn's family name is localised in the font itself: the English
# name table says "jf-openhuninn-2.1", the zh-TW one "jf open 粉圓 2.1";
# list both so whichever the platform reports wins before system fonts.
FONT_CJK_STACK = ("jf-openhuninn-2.1", "jf open 粉圓 2.1",
                  "Microsoft JhengHei UI", "Microsoft JhengHei",
                  "PingFang TC", "Noto Sans TC", "Noto Sans CJK TC",
                  "DejaVu Sans")
# Pure numbers keep a fixed-width face so counting values never jitter
# (Tk cannot switch on Inter's tabular-figure OpenType feature).
FONT_NUM_STACK = ("SF Mono", "Consolas", "DejaVu Sans Mono")

# Editorial type scale (pt): masthead > question > answer > body >
# button > micro-label.  The contrast between levels is the design.
TYPE_SCALE = {
    # All-caps Playfair runs wider than lowercase, so the masthead
    # steps down 38 -> 35 to keep clear air before the arch motif
    # and language switch even at the minimum window width.
    "wordmark": 35,
    "kicker": 10,
    "card_question": 27,
    "card_answer": 20,
    "body": 12,
    "button": 12,
    "label": 10,
    "micro": 11,
}


def choose_font_family(stack, available) -> str:
    """First family from ``stack`` present in ``available`` (pure)."""
    available = set(available)
    for family in stack:
        if family in available:
            return family
    return stack[-1]


# Resolved against installed/registered families in _build_ui.
FONT = "Inter"
FONT_MEDIUM = "Inter Medium"
FONT_SEMIBOLD = "Inter SemiBold"
FONT_DISPLAY = "Playfair Display SemiBold"
FONT_CJK = "jf-openhuninn-2.1"
FONT_NUM = "Consolas"


def contains_cjk(text: str) -> bool:
    """True when ``text`` contains a CJK ideograph/kana/hangul (pure)."""
    return any("\u3400" <= ch <= "\u9fff" or "\uf900" <= ch <= "\ufaff"
               or "\u3040" <= ch <= "\u30ff" or "\uac00" <= ch <= "\ud7a3"
               for ch in text or "")


def text_font_family(text: str, latin_family: str, cjk_family: str) -> str:
    """Family for a UI string: CJK system font iff it contains CJK."""
    return cjk_family if contains_cjk(text) else latin_family


def letterspace(text: str) -> str:
    """Editorial letterspacing for micro-labels (pure).

    Tk has no letter-spacing, so tracked-out labels are built with
    thin spaces (U+2009, present in Inter and CJK system fonts):
    Latin micro-labels are upper-cased like a magazine folio line,
    CJK labels get a wider track between characters.
    """
    text = (text or "").strip()
    if not text:
        return text
    if contains_cjk(text):
        return "\u2009\u2009".join(text.replace(" ", ""))
    words = text.upper().split(" ")
    return "\u2009\u2009\u2009".join(
        "\u2009".join(word) for word in words if word)


def bundled_font_paths(font_dir: Optional[Path] = None) -> list[Path]:
    """Bundled TTF paths that actually exist (dev and _MEIPASS modes)."""
    directory = Path(font_dir) if font_dir is not None \
        else resource_path("fonts")
    return [directory / name for name in FONT_FILES
            if (directory / name).is_file()]


def register_bundled_fonts(platform: Optional[str] = None,
                           font_dir: Optional[Path] = None) -> list[Path]:
    """Register bundled fonts privately for this process only.

    Windows: ``AddFontResourceExW`` with ``FR_PRIVATE`` — the fonts are
    visible to this process, never installed, and vanish on exit.
    Linux: fontconfig's app-font set, which Tk/Xft then resolves.
    macOS: CoreText registration scoped to the process.
    Any failure (missing files, missing library, wrong platform) is
    swallowed and reported as an empty/partial list: the caller falls
    back to system font stacks and the app never crashes over a font.
    """
    platform = sys.platform if platform is None else platform
    paths = bundled_font_paths(font_dir)
    if not paths:
        return []
    registered: list[Path] = []
    try:
        if platform.startswith("win"):
            import ctypes
            fr_private = 0x10
            add_font = ctypes.windll.gdi32.AddFontResourceExW  # type: ignore[attr-defined]
            add_font.restype = ctypes.c_int
            for path in paths:
                if add_font(str(path), fr_private, 0):
                    registered.append(path)
        elif platform == "darwin":
            import ctypes
            import ctypes.util
            core_text = ctypes.CDLL(
                ctypes.util.find_library("CoreText")
                or "/System/Library/Frameworks/CoreText.framework/CoreText")
            core_foundation = ctypes.CDLL(
                ctypes.util.find_library("CoreFoundation")
                or "/System/Library/Frameworks/CoreFoundation.framework"
                   "/CoreFoundation")
            for path in paths:
                url = core_foundation.CFURLCreateFromFileSystemRepresentation(
                    None, str(path).encode("utf-8"), len(str(path)), False)
                if not url:
                    continue
                # kCTFontManagerScopeProcess = 1
                ok = core_text.CTFontManagerRegisterFontsForURL(url, 1, None)
                core_foundation.CFRelease(url)
                if ok:
                    registered.append(path)
        else:
            import ctypes
            import ctypes.util
            library = ctypes.util.find_library("fontconfig") \
                or "libfontconfig.so.1"
            fontconfig = ctypes.CDLL(library)
            fontconfig.FcConfigAppFontAddFile.restype = ctypes.c_int
            for path in paths:
                if fontconfig.FcConfigAppFontAddFile(
                        None, str(path).encode("utf-8")):
                    registered.append(path)
    except Exception:  # fonts must never take the app down
        return registered
    return registered


def _round_rect(canvas, x, y, w, h, r, **kwargs):
    """Draw a continuous-curvature (squircle) rounded rectangle.

    Corners are sampled as superellipse arcs (exponent ~0.55) rather
    than circular arcs, so curvature eases in and out of the straight
    edges the way Apple's continuous corners do — no visible seam
    where the corner meets the side, at any radius.
    """
    r = max(0.0, min(r, w / 2.0, h / 2.0))
    if r <= 0.5:
        return canvas.create_rectangle(x, y, x + w, y + h, **kwargs)
    exponent = 0.55
    steps = 12
    corners = (
        (x + w - r, y + r, -90.0),        # top-right
        (x + w - r, y + h - r, 0.0),      # bottom-right
        (x + r, y + h - r, 90.0),         # bottom-left
        (x + r, y + r, 180.0),            # top-left
    )
    points = []
    for cx, cy, start in corners:
        for i in range(steps + 1):
            angle = math.radians(start + 90.0 * i / steps)
            cos, sin = math.cos(angle), math.sin(angle)
            points.append(cx + r * math.copysign(abs(cos) ** exponent, cos))
            points.append(cy + r * math.copysign(abs(sin) ** exponent, sin))
    return canvas.create_polygon(points, smooth=False,
                                 joinstyle="round", **kwargs)


def _text_width(widget, text: str, font) -> int:
    import tkinter.font as tkfont
    return tkfont.Font(widget, font=font).measure(text)

# ---------------------------------------------------------------------------
# SF Symbols-grade icon system (v2.4.0)
#
# Every glyph is data: primitives on a shared 24x24 design grid, drawn
# with one stroke weight, round caps/joins, and at most two tonal
# layers (primary + a quieter secondary).  No emoji, no mixed styles —
# the same geometry renders at 16/18/20 px everywhere, optically
# centred next to its label.  Primitives are pure data so the whole
# registry is unit-testable headlessly (tests/test_icons.py).
#
# Primitive forms (layer 0 = primary, 1 = secondary):
#   ("line",  ((x, y), ...), layer)        polyline, round caps/joins
#   ("curve", ((x, y), ...), layer)        smoothed polyline
#   ("rect",  (x, y, w, h, r), layer)      rounded-rect outline
#   ("oval",  (x, y, w, h), layer)         ellipse outline
#   ("arc",   (x, y, w, h, start, extent), layer)
#   ("dot",   (x, y, r), layer)            filled circle
#   ("fill",  ((x, y), ...), layer)        filled polygon
# ---------------------------------------------------------------------------

ICON_GRID = 24.0
ICON_STROKE = 1.875          # design-grid stroke (SF 1.75-2 range)
ICON_CAP = "round"
ICON_JOIN = "round"
ICON_SIZES = (16, 18, 20)    # the only rendered sizes
ICON_BADGE_SIZE = 32.0       # micro-container for setting-row icons
ICON_BADGE_PAD = 5.0

ICONS: dict[str, tuple] = {
    "doc": (("rect", (6, 3, 12, 18, 2.5), 0),
            ("line", ((9.5, 8.5), (14.5, 8.5)), 1),
            ("line", ((9.5, 12.5), (14.5, 12.5)), 1)),
    "folder": (("line", ((3, 18.5), (3, 6), (9, 6), (11.5, 9),
                         (21, 9), (21, 18.5), (3, 18.5)), 0),),
    "book": (("curve", ((12, 6.5), (8.5, 4.8), (4, 5.2), (4, 19),
                        (8.5, 18.2), (12, 20), (15.5, 18.2),
                        (20, 19), (20, 5.2), (15.5, 4.8), (12, 6.5)), 0),
             ("line", ((12, 6.5), (12, 20)), 1)),
    "play": (("fill", ((8.5, 5.5), (18, 12), (8.5, 18.5)), 0),),
    "restart": (("arc", (4.5, 4.5, 15, 15, 55, 305), 0),
                ("line", ((19.5, 4.2), (19.3, 8.6), (15, 7.6)), 0)),
    "stack": (("rect", (4.5, 8.5, 15, 11, 2.5), 0),
              ("line", ((7.5, 5), (19.5, 5), (19.5, 15.5)), 1)),
    "clock": (("oval", (4, 4, 16, 16), 0),
              ("line", ((12, 7.5), (12, 12), (15.5, 14)), 1)),
    "missed": (("oval", (4, 4, 16, 16), 0),
               ("line", ((12, 7.5), (12, 13)), 1),
               ("dot", (12, 16.3, 1.05), 1)),
    "tag": (("line", ((4, 4), (11.5, 4), (20, 12.5), (12.5, 20),
                      (4, 12), (4, 4)), 0),
            ("dot", (8.2, 8.2, 1.15), 1)),
    "shuffle": (("curve", ((4, 7), (9, 7), (15, 17), (19.5, 17)), 0),
                ("line", ((16.8, 14.2), (19.8, 17), (16.8, 19.8)), 0),
                ("curve", ((4, 17), (9, 17), (15, 7), (19.5, 7)), 1),
                ("line", ((16.8, 4.2), (19.8, 7), (16.8, 9.8)), 1)),
    "reverse": (("line", ((5, 8.5), (18.5, 8.5)), 0),
                ("line", ((15.5, 5.5), (18.8, 8.5), (15.5, 11.5)), 0),
                ("line", ((19, 15.5), (5.5, 15.5)), 1),
                ("line", ((8.5, 12.5), (5.2, 15.5), (8.5, 18.5)), 1)),
    "keyboard": (("rect", (2.8, 7, 18.4, 10.5, 2.2), 0),
                 ("dot", (6.2, 10.4, 0.85), 1), ("dot", (9.7, 10.4, 0.85), 1),
                 ("dot", (13.2, 10.4, 0.85), 1), ("dot", (16.7, 10.4, 0.85), 1),
                 ("line", ((8, 14.8), (16, 14.8)), 1)),
    "tortoise": (("curve", ((4.5, 15.5), (5.5, 10), (10, 8.2),
                            (14.5, 9.5), (16.5, 13), (16.5, 15.5)), 0),
                 ("line", ((3.8, 15.5), (17.2, 15.5)), 0),
                 ("oval", (17.3, 11.3, 4.2, 4.2), 0),
                 ("line", ((7.5, 15.5), (7.5, 18.5)), 1),
                 ("line", ((13.5, 15.5), (13.5, 18.5)), 1),
                 ("dot", (19.6, 12.9, 0.7), 1)),
    "eye": (("curve", ((2.8, 12), (6, 6.8), (12, 5.2), (18, 6.8),
                       (21.2, 12), (18, 17.2), (12, 18.8), (6, 17.2),
                       (2.8, 12)), 0),
            ("oval", (9.2, 9.2, 5.6, 5.6), 1)),
    "eye_slash": (("curve", ((2.8, 12), (6, 6.8), (12, 5.2), (18, 6.8),
                             (21.2, 12), (18, 17.2), (12, 18.8),
                             (6, 17.2), (2.8, 12)), 0),
                  ("oval", (9.2, 9.2, 5.6, 5.6), 1),
                  ("line", ((4.5, 19.5), (19.5, 4.5)), 0)),
    "grade_again": (("arc", (4.5, 4.5, 15, 15, 125, 305), 0),
                    ("line", ((4.5, 4.2), (4.7, 8.6), (9, 7.6)), 0)),
    "grade_hard": (("line", ((6, 12), (18, 12)), 0),),
    "grade_good": (("line", ((5, 12.8), (10, 17.6), (19, 7)), 0),),
    "grade_easy": (("line", ((12, 3.8), (14.3, 9.1), (20, 9.7),
                             (15.7, 13.6), (17.1, 19.3), (12, 16.3),
                             (6.9, 19.3), (8.3, 13.6), (4, 9.7),
                             (9.7, 9.1), (12, 3.8)), 0),),
    "chart": (("line", ((4, 4.5), (4, 20), (20.5, 20)), 1),
              ("line", ((8, 16.5), (8, 11.5)), 0),
              ("line", ((12.5, 16.5), (12.5, 7.5)), 0),
              ("line", ((17, 16.5), (17, 13.5)), 0)),
    "export": (("line", ((12, 14.5), (12, 4.5)), 0),
               ("line", ((8.2, 8), (12, 4.2), (15.8, 8)), 0),
               ("line", ((5, 11), (5, 19.5), (19, 19.5), (19, 11)), 1)),
    "shield": (("curve", ((12, 3.2), (18.8, 5.6), (18.8, 11),
                          (12, 20.8), (5.2, 11), (5.2, 5.6),
                          (12, 3.2)), 0),
               ("line", ((8.8, 11.8), (11.2, 14.2), (15.4, 9.4)), 1)),
    "globe": (("oval", (4, 4, 16, 16), 0),
              ("oval", (8.4, 4, 7.2, 16), 1),
              ("line", ((4.3, 9.2), (19.7, 9.2)), 1),
              ("line", ((4.3, 14.8), (19.7, 14.8)), 1)),
    "flame": (("curve", ((12, 3.2), (14.8, 7.8), (17.8, 11),
                         (17.2, 16), (14.8, 20), (9.2, 20),
                         (6.8, 16), (7.2, 11.5), (9.6, 8.2),
                         (12, 3.2)), 0),
              ("curve", ((12, 11.5), (14, 14), (13.6, 17),
                         (12, 18.2), (10.4, 17), (10, 14),
                         (12, 11.5)), 1)),
    "target": (("oval", (4, 4, 16, 16), 0),
               ("oval", (8, 8, 8, 8), 1),
               ("dot", (12, 12, 1.5), 0)),
    "cards": (("rect", (7.5, 4, 12.5, 15.5, 2.5), 1),
              ("rect", (4, 6.5, 12.5, 15.5, 2.5), 0)),
    "complete": (("oval", (4, 4, 16, 16), 0),
                 ("line", ((8.3, 12.4), (11, 15.1), (15.8, 9.2)), 1)),
    "question": (("oval", (4, 4, 16, 16), 0),
                 ("curve", ((9.6, 9.4), (10.2, 7.6), (12.2, 7.2),
                            (13.8, 8.6), (12, 11), (12, 13.2)), 1),
                 ("dot", (12, 16.2, 1.0), 1)),
    "bulb": (("curve", ((12, 3.8), (15.8, 5.4), (17.2, 9.4),
                        (15.4, 13.2), (14.2, 15), (9.8, 15),
                        (8.6, 13.2), (6.8, 9.4), (8.2, 5.4),
                        (12, 3.8)), 0),
             ("line", ((9.8, 18), (14.2, 18)), 1),
             ("line", ((10.6, 20.8), (13.4, 20.8)), 1)),
    "checkmark": (("line", ((5, 12.8), (10, 17.6), (19, 7)), 0),),
    "sliders": (("line", ((4, 7.5), (20, 7.5)), 1),
                ("line", ((4, 16.5), (20, 16.5)), 1),
                ("oval", (13.5, 4.8, 5.4, 5.4), 0),
                ("oval", (5.1, 13.8, 5.4, 5.4), 0)),
    "camera": (("rect", (3, 7.5, 18, 12.5, 3), 0),
               ("line", ((8.5, 7.5), (10, 4.8), (14, 4.8),
                         (15.5, 7.5)), 0),
               ("oval", (9.2, 10.7, 5.6, 5.6), 1),
               ("dot", (18.2, 10.6, 0.95), 1)),
    "image": (("rect", (3.5, 5, 17, 14, 2.5), 0),
              ("dot", (8.6, 9.6, 1.25), 1),
              ("line", ((4.2, 17.8), (9.5, 12.2), (13.2, 15.4),
                        (15.8, 13.2), (19.8, 17.8)), 0)),
    "paste": (("rect", (6, 4.5, 12, 16, 2.5), 0),
              ("rect", (9, 2.8, 6, 3.4, 1.4), 1),
              ("line", ((9.5, 11), (14.5, 11)), 1),
              ("line", ((9.5, 14.8), (14.5, 14.8)), 1)),
    "stack_images": (("rect", (7, 7, 13.5, 12.5, 2.5), 0),
                     ("line", ((4.5, 16.5), (4.5, 5.5), (15.5, 5.5)), 1),
                     ("dot", (11, 11, 1.1), 1)),
    "search": (("oval", (4, 4, 12.5, 12.5), 0),
               ("line", ((15.8, 15.8), (20.5, 20.5)), 0)),
    "plus": (("line", ((12, 5), (12, 19)), 0),
             ("line", ((5, 12), (19, 12)), 0)),
    "star": (("line", ((12, 3.8), (14.3, 9.1), (20, 9.7),
                        (15.7, 13.6), (17.1, 19.3), (12, 16.3),
                        (6.9, 19.3), (8.3, 13.6), (4, 9.7),
                        (9.7, 9.1), (12, 3.8)), 0),),
    "star_filled": (("fill", ((12, 3.8), (14.3, 9.1), (20, 9.7),
                              (15.7, 13.6), (17.1, 19.3), (12, 16.3),
                              (6.9, 19.3), (8.3, 13.6), (4, 9.7),
                              (9.7, 9.1)), 0),),
    "undo": (("arc", (5, 5, 14.5, 14.5, 55, 300), 0),
             ("line", ((5.2, 4.2), (5, 8.8), (9.4, 7.6)), 0)),
    "sun": (("oval", (8, 8, 8, 8), 0),
            ("line", ((12, 3), (12, 5.2)), 1),
            ("line", ((12, 18.8), (12, 21)), 1),
            ("line", ((3, 12), (5.2, 12)), 1),
            ("line", ((18.8, 12), (21, 12)), 1),
            ("line", ((5.6, 5.6), (7.2, 7.2)), 1),
            ("line", ((16.8, 16.8), (18.4, 18.4)), 1),
            ("line", ((18.4, 5.6), (16.8, 7.2)), 1),
            ("line", ((7.2, 16.8), (5.6, 18.4)), 1)),
    "arrow_right": (("line", ((4, 12), (19, 12)), 0),
                    ("line", ((13.5, 5.5), (20, 12), (13.5, 18.5)), 0)),
    "speaker": (("line", ((4, 9.5), (8, 9.5), (14, 5), (14, 19),
                           (8, 14.5), (4, 14.5), (4, 9.5)), 0),
                ("arc", (13.5, 8.5, 5, 7, -55, 110), 1),
                ("arc", (15, 6, 7, 12, -55, 110), 1)),
    "ellipsis": (("dot", (5.5, 12, 1.6), 0),
                 ("dot", (12, 12, 1.6), 0),
                 ("dot", (18.5, 12, 1.6), 0)),
    "moon": (("curve", ((19.5, 15.5), (15.8, 18.6), (10.8, 18.9),
                         (6.9, 15.6), (4.9, 11.3), (6.4, 6.7),
                         (10.2, 4.2), (13.8, 4.3), (11.4, 7.2),
                         (11.2, 11.2), (13.6, 14.6), (16.8, 15.4),
                         (19.5, 15.5)), 0),),
    "tray_import": (("line", ((12, 4), (12, 14)), 0),
                    ("line", ((7, 9.5), (12, 14.5), (17, 9.5)), 0),
                    ("line", ((4, 15.5), (4, 19.5), (20, 19.5),
                              (20, 15.5)), 1)),
    "pencil": (("line", ((4.5, 19.5), (5.5, 15.7), (16.2, 5),
                         (19, 7.8), (8.3, 18.5), (4.5, 19.5)), 0),
               ("line", ((14.5, 6.7), (17.3, 9.5)), 1)),
    "trash": (("line", ((4, 7), (20, 7)), 0),
              ("line", ((9.5, 7), (9.5, 4), (14.5, 4), (14.5, 7)), 1),
              ("line", ((6, 7), (6.8, 19.5), (17.2, 19.5),
                        (18, 7)), 0),
              ("line", ((10, 11), (10, 16.5)), 1),
              ("line", ((14, 11), (14, 16.5)), 1)),
    "calendar": (("rect", (3.5, 5, 17, 15.5, 2.5), 0),
                 ("line", ((3.5, 10), (20.5, 10)), 1),
                 ("line", ((8, 3), (8, 7)), 0),
                 ("line", ((16, 3), (16, 7)), 0),
                 ("dot", (8.2, 14.2, 1.0), 1),
                 ("dot", (12, 14.2, 1.0), 1),
                 ("dot", (15.8, 14.2, 1.0), 1)),
    "table": (("rect", (3.5, 4.5, 17, 15, 2), 0),
              ("line", ((3.5, 9.5), (20.5, 9.5)), 1),
              ("line", ((3.5, 14.5), (20.5, 14.5)), 1),
              ("line", ((9.2, 4.5), (9.2, 19.5)), 1),
              ("line", ((15, 4.5), (15, 19.5)), 1)),
    "printer": (("line", ((7, 8), (7, 3.5), (17, 3.5), (17, 8)), 1),
                ("rect", (3.5, 8, 17, 8, 2), 0),
                ("line", ((7, 13.5), (17, 13.5), (17, 20.5),
                          (7, 20.5), (7, 13.5)), 1),
                ("dot", (17.5, 11, 0.9), 0)),
    "drive": (("rect", (4, 6, 16, 12, 2.5), 0),
              ("line", ((4, 12), (20, 12)), 1),
              ("dot", (7, 15, 0.95), 0)),
    "link": (("curve", ((10, 14), (12, 16.5), (15, 16.5),
                        (17.5, 14), (19.5, 11.5), (19.5, 8.5),
                        (17, 6), (14, 6.5), (12.5, 8)), 0),
             ("curve", ((14, 10), (12, 7.5), (9, 7.5),
                        (6.5, 10), (4.5, 12.5), (4.5, 15.5),
                        (7, 18), (10, 17.5), (11.5, 16)), 0)),
    "list": (("line", ((9, 6), (20, 6)), 0),
             ("line", ((9, 12), (20, 12)), 0),
             ("line", ((9, 18), (20, 18)), 0),
             ("dot", (4.8, 6, 1.1), 1),
             ("dot", (4.8, 12, 1.1), 1),
             ("dot", (4.8, 18, 1.1), 1)),
    "folder_open": (("line", ((3, 18.5), (5, 10), (21, 10),
                              (19, 18.5), (3, 18.5)), 0),
                    ("line", ((3, 10), (3, 6), (9, 6),
                              (11.5, 9)), 1)),
}

# Which glyph each control wears — one registry, no ad-hoc choices.
CONTROL_ICONS = {
    "open_files": "doc", "open_folder": "folder", "photo": "camera",
    "image": "camera", "photo_capture": "camera",
    "image_upload": "image",
    "image_upload_many": "stack_images", "image_paste": "paste",
    "load_examples": "bulb", "start": "restart",
    "mode_all": "stack", "mode_due": "clock", "mode_missed": "missed",
    "tag": "tag", "language": "globe",
    "shuffle": "shuffle", "reverse": "reverse",
    "type_answer": "keyboard", "reduce_motion": "tortoise",
    "reveal": "eye", "reveal_done": "eye_slash",
    "grade_again": "grade_again", "grade_hard": "grade_hard",
    "grade_good": "grade_good", "grade_easy": "grade_easy",
    "stats": "chart", "export_csv": "export", "export_anki": "export",
    "check": "shield", "check_answer": "checkmark",
    "adjust": "sliders", "more": "ellipsis",
    "import_deck": "tray_import",
    "question": "question", "answer": "bulb",
    "streak": "flame", "accuracy": "target",
    "progress": "cards", "session_done": "complete",
    "mode_favorites": "star", "search": "search",
    "new_card": "plus", "favorite": "star",
    "favorited": "star_filled", "undo": "undo",
    "summary_again": "restart", "summary_missed": "missed",
    "theme": "moon", "theme_light": "sun", "theme_night": "moon",
    "hint": "bulb", "next_card": "arrow_right",
    "speak_question": "speaker", "speak_answer": "speaker",
    "decks": "stack", "multiple_choice": "target", "exam": "clock",
     "backup_export": "drive", "backup_import": "undo",
    "mode_leeches": "missed", "mode_mistakes": "missed",
    "library": "cards", "browser": "list",
    "learn": "complete", "match": "cards",
    "write": "keyboard", "spell": "speaker", "dictation": "speaker",
    "shortcuts": "keyboard",
    "test": "doc", "blocks": "stack",
    "edit_card": "pencil", "delete_card": "trash",
    "import_csv": "table", "print_export": "printer",
    "daily_goal": "target",
    "folders": "folder", "folder_open": "folder_open",
    "examples_book": "book", "import_quizlet": "cards",
    "study_plan": "calendar", "share_pack": "link",
    "sprint": "keyboard", "today": "flame", "cover": "cards",
    "folder_practice": "stack",
}

# iOS Settings-style colored squircle behind each More-menu glyph:
# one distinct colour per row so items read at a glance.
MORE_CHIP_COLORS = {
    "decks": "#5e5ce6", "search": "#8e8e93", "folders": "#0a84ff",
    "import_deck": "#0a84ff", "image": "#30b0c7",
    "open_folder": "#64d2ff", "load_examples": "#ffd60a",
    "import_csv": "#30d158", "import_quizlet": "#bf5af2",
    "export_csv": "#30d158", "export_anki": "#5e5ce6",
    "start": "#ff9f0a", "adjust": "#636366", "stats": "#ff453a",
    "check": "#30d158", "shortcuts": "#8e8e93",
    "edit_card": "#ff9f0a", "delete_card": "#ff3b30",
    "browser": "#5e5ce6", "study_plan": "#ff453a",
    "share_pack": "#ff6482", "print_export": "#636366",
    "backup_export": "#8e8e93", "backup_import": "#30d158",
}

# The image popover, in order: taking/uploading a phone photo leads
# (it is the headline action), then generic image upload, batch
# upload, and clipboard paste.  (string key, shortcut hint)
IMAGE_MENU_ITEMS = (
    ("photo_capture", ""),
    ("image_upload", ""),
    ("image_upload_many", ""),
    ("image_paste", "Ctrl+V"),
)


def icon_badge_radius() -> float:
    """Badge corner radius, concentric with its container circle."""
    return concentric_radius(ICON_BADGE_SIZE / 2.0, ICON_BADGE_PAD)


def scaled_icon_primitives(name: str, size: float, scale: float = 1.0):
    """Icon primitives mapped to centred pixel coords (pure).

    Returns ``(kind, coords, layer)`` tuples with coordinates relative
    to the icon centre, so rendering is a plain translation and the
    geometry is testable without a display.
    """
    factor = (size / ICON_GRID) * scale

    def pt(x, y):
        return ((x - ICON_GRID / 2.0) * factor,
                (y - ICON_GRID / 2.0) * factor)

    scaled = []
    for kind, data, layer in ICONS[name]:
        if kind in ("line", "curve", "fill"):
            coords = tuple(pt(x, y) for x, y in data)
        elif kind == "rect":
            x, y, w, h, r = data
            coords = (*pt(x, y), w * factor, h * factor, r * factor)
        elif kind == "oval":
            x, y, w, h = data
            coords = (*pt(x, y), w * factor, h * factor)
        elif kind == "arc":
            x, y, w, h, start, extent = data
            coords = (*pt(x, y), w * factor, h * factor, start, extent)
        elif kind == "dot":
            x, y, r = data
            coords = (*pt(x, y), r * factor)
        else:  # pragma: no cover - registry is validated by tests
            raise ValueError(f"unknown icon primitive {kind!r}")
        scaled.append((kind, coords, layer))
    return tuple(scaled)


def draw_icon(canvas, name: str, cx: float, cy: float, size: float,
              color: str, secondary: Optional[str] = None,
              scale: float = 1.0) -> None:
    """Draw one glyph centred at (cx, cy) with the shared stroke."""
    if secondary is None:
        secondary = lerp_color(color, COLORS["bg"], 0.45)
    width = max(1.25, ICON_STROKE * size / ICON_GRID * scale)
    for kind, coords, layer in scaled_icon_primitives(name, size, scale):
        paint = color if layer == 0 else secondary
        if kind in ("line", "curve"):
            points = [v for x, y in coords for v in (cx + x, cy + y)]
            canvas.create_line(
                points, fill=paint, width=width, capstyle=ICON_CAP,
                joinstyle=ICON_JOIN, smooth=(kind == "curve"))
        elif kind == "fill":
            points = [v for x, y in coords for v in (cx + x, cy + y)]
            canvas.create_polygon(points, fill=paint, outline=paint,
                                  joinstyle=ICON_JOIN)
        elif kind == "rect":
            x, y, w, h, r = coords
            _round_rect(canvas, cx + x, cy + y, w, h, r,
                        fill="", outline=paint, width=width)
        elif kind == "oval":
            x, y, w, h = coords
            canvas.create_oval(cx + x, cy + y, cx + x + w, cy + y + h,
                               outline=paint, width=width)
        elif kind == "arc":
            x, y, w, h, start, extent = coords
            canvas.create_arc(cx + x, cy + y, cx + x + w, cy + y + h,
                              start=start, extent=extent, style="arc",
                              outline=paint, width=width)
        elif kind == "dot":
            x, y, r = coords
            canvas.create_oval(cx + x - r, cy + y - r,
                               cx + x + r, cy + y + r,
                               fill=paint, outline="")


class IconBadge(tk.Canvas if tk is not None else object):  # type: ignore[misc]
    """A glyph in its soft concentric micro-container (Apple Settings).

    ``set_active`` crossfades the glyph toward the accent and gives it
    a restrained elastic scale pulse — the icon breathes, quietly.
    """

    def __init__(self, master, animator: Animator, icon: str,
                 size: float = ICON_BADGE_SIZE, icon_size: float = 20,
                 bg: Optional[str] = None) -> None:
        self.animator = animator
        self.icon = icon
        self._size = size
        self._icon_size = icon_size
        self._active = 0.0
        self._scale = 1.0
        self._key = f"badge-{id(self)}"
        super().__init__(master, width=size, height=size,
                         bg=bg or COLORS["bg"], highlightthickness=0, bd=0)
        self.bind("<Configure>", lambda _e: self._draw())

    def set_icon(self, icon: str) -> None:
        self.icon = icon
        self._draw()

    def set_active(self, active: bool, animate: bool = True) -> None:
        target = 1.0 if active else 0.0
        if animate:
            self.animator.animate(f"{self._key}-a", self._active, target,
                                  220, IOS_EASE, self._set_active)
            self.animator.animate(f"{self._key}-s", 0.9, 1.0,
                                  PRESS_OUT_MS, IOS_EASE, self._set_scale)
        else:
            self._active = target
            self._draw()

    def _set_active(self, value: float) -> None:
        self._active = value
        self._draw()

    def _set_scale(self, value: float) -> None:
        self._scale = value
        self._draw()

    def _draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        self.delete("all")
        fill = lerp_color(COLORS["badge"], COLORS["accent"],
                          0.22 * clamp(self._active))
        _round_rect(self, 0.5, 0.5, w - 1, h - 1, icon_badge_radius(),
                    fill=fill, outline=COLORS["hairline"])
        # Specular top edge — the metal chamfer catching light.
        r = icon_badge_radius()
        self.create_line(r * 0.7, 1, w - r * 0.7, 1,
                         fill=COLORS["specular"], width=1)
        colour = lerp_color(COLORS["muted"], COLORS["accent"],
                            clamp(self._active))
        draw_icon(self, self.icon, w / 2, h / 2, self._icon_size,
                  colour, scale=self._scale)



class AnimatedButton(tk.Canvas if tk is not None else object):  # type: ignore[misc]
    """Canvas button with iOS tactile press feedback.

    Press: shrink to scale 0.965 + brighten in 80 ms.  Release:
    rebound to 1.0 on the iOS damping curve over 220 ms.  Tk has no
    transforms, so the rect/text are redrawn inset about the centre —
    visually identical, zero layout thrash (the widget box never moves).
    """

    def __init__(self, master, animator: Animator, text: str = "",
                 command=None, fill: Optional[str] = None,
                 fg: Optional[str] = None, height: int = 38,
                 font_size: int = 11, bold: bool = False,
                 radius: float = 14.0, min_width: int = 0,
                 dot: Optional[str] = None,
                 icon: Optional[str] = None, icon_size: float = 20,
                 icon_color: Optional[str] = None,
                 bg: Optional[str] = None,
                 align: str = "center",
                 badge: Optional[str] = None,
                 chevron: bool = False,
                 chip_color: Optional[str] = None) -> None:
        self.animator = animator
        self.command = command
        self.fill = fill or COLORS["panel"]
        self.fg = fg or COLORS["fg"]
        self._text = text
        self._state = "normal"
        self._scale = 1.0
        self._hover = 0.0
        self._pressed = False
        self._height = height
        self._font_size = font_size
        self._bold = bold
        self._font = self._effective_font()
        self._radius = radius
        self._min_width = min_width
        self._dot = dot
        self._icon = icon
        self._icon_size = icon_size
        self._icon_color = icon_color
        self._align = align
        self._badge = badge
        self._chevron = chevron
        self._chip_color = chip_color
        self._icon_scale = 1.0
        self._focused = False
        self._key = f"btn-{id(self)}"
        super().__init__(master, height=height, bg=bg or COLORS["bg"],
                         highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self._fit_width()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        # v3.6.2 accessibility: Tab reaches every button, the
        # focus ring is drawn in _draw, Enter/Space activates.
        self.bind("<FocusIn>", self._on_focus)
        self.bind("<FocusOut>", self._on_blur)
        self.bind("<Return>", self._on_activate_key)
        self.bind("<space>", self._on_activate_key)

    def _on_focus(self, _event) -> None:
        self._focused = True
        self._draw()

    def _on_blur(self, _event) -> None:
        self._focused = False
        self._draw()

    def _on_activate_key(self, _event):
        if self._state == "normal" and self.command is not None:
            self.command()
        return "break"

    def _effective_font(self):
        """Inter Medium/SemiBold for Latin, CJK system font for 中文."""
        latin = FONT_SEMIBOLD if self._bold else FONT_MEDIUM
        family = text_font_family(self._text, latin, FONT_CJK)
        style = "bold" if (self._bold and family == FONT_CJK) else "normal"
        return (family, self._font_size, style)

    # -- ttk-like compatibility -----------------------------------------
    def configure(self, **kwargs):  # type: ignore[override]
        if "text" in kwargs:
            self._text = kwargs.pop("text")
            self._font = self._effective_font()
            self._fit_width()
        if "icon" in kwargs:
            self.set_icon(kwargs.pop("icon"))
        if "fill" in kwargs:
            self.fill = kwargs.pop("fill")
        if "fg" in kwargs:
            self.fg = kwargs.pop("fg")
        if "badge" in kwargs:
            self._badge = kwargs.pop("badge")
        if "icon_color" in kwargs:
            self._icon_color = kwargs.pop("icon_color")
        if "height" in kwargs:
            self._height = kwargs["height"]
        if "state" in kwargs:
            self._state = kwargs.pop("state")
            super().configure(
                cursor="hand2" if self._state == "normal" else "arrow")
        if kwargs:
            super().configure(**kwargs)
        self._draw()

    config = configure

    def set_icon(self, icon: Optional[str], pulse: bool = True) -> None:
        """Swap the glyph with a restrained scale crossfade."""
        if icon == self._icon:
            return
        self._icon = icon
        self._fit_width()
        if pulse:
            self.animator.animate(f"{self._key}-icon", 0.82, 1.0,
                                  PRESS_OUT_MS, IOS_EASE,
                                  self._set_icon_scale)
        self._draw()

    def _set_icon_scale(self, value: float) -> None:
        self._icon_scale = value
        self._draw()

    def _fit_width(self) -> None:
        extra = (14 if self._dot else 0) + \
            (self._icon_size + 8 if self._icon else 0)
        width = max(self._min_width,
                    _text_width(self, self._text, self._font) + 36 + extra)
        super().configure(width=width)

    # -- interaction ------------------------------------------------------
    def _on_enter(self, _event) -> None:
        if self._state != "normal":
            return
        self.animator.animate(f"{self._key}-hover", self._hover, 1.0,
                              140, EASE_OUT, self._set_hover)

    def _on_leave(self, _event) -> None:
        self._pressed = False
        self.animator.animate(f"{self._key}-hover", self._hover, 0.0,
                              180, EASE_OUT, self._set_hover)
        if self._scale != 1.0:
            self.animator.animate(self._key, self._scale, 1.0,
                                  PRESS_OUT_MS, IOS_EASE, self._set_scale)

    def _on_press(self, _event) -> None:
        if self._state != "normal":
            return
        self._pressed = True
        self.animator.animate(self._key, self._scale, 0.965,
                              PRESS_IN_MS, EASE_OUT, self._set_scale)

    def _on_release(self, event) -> None:
        was_pressed, self._pressed = self._pressed, False
        self.animator.animate(self._key, self._scale, 1.0,
                              PRESS_OUT_MS, IOS_EASE, self._set_scale)
        inside = (0 <= event.x <= self.winfo_width()
                  and 0 <= event.y <= self.winfo_height())
        if was_pressed and inside and self._state == "normal" \
                and self.command is not None:
            self.command()

    def _set_scale(self, value: float) -> None:
        self._scale = value
        self._draw()

    def _set_hover(self, value: float) -> None:
        self._hover = value
        self._draw()

    def _draw(self) -> None:
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1 or h <= 1:
            return
        self.delete("all")
        ix, iy = press_inset(self._scale, w, h)
        disabled = self._state != "normal"
        press_glow = clamp((1.0 - self._scale) / 0.035)
        fill = self.fill
        if disabled:
            fill = COLORS["panel"] if fill == COLORS["accent"] \
                else lerp_color(fill, COLORS["bg"], 0.55)
        else:
            target = COLORS["bg"] if fill == COLORS["accent"] else COLORS["badge"]
            fill = lerp_color(fill, target,
                              0.10 * self._hover + 0.16 * press_glow)
        outline = "" if fill == COLORS["accent"] else COLORS["hairline"]
        _round_rect(self, ix, iy, w - 2 * ix, h - 2 * iy,
                    min(self._radius, h / 2) * self._scale,
                    fill=fill, outline=outline)
        if not disabled and self.fill != COLORS["accent"]:
            # Specular top edge, inset by the corner radius.
            r = min(self._radius, h / 2)
            self.create_line(ix + r * 0.8, iy + 1, w - ix - r * 0.8,
                             iy + 1, fill=COLORS["specular"], width=1)
        fg = COLORS["faint"] if disabled else self.fg
        lead = (14 if self._dot else 0) + \
            (self._icon_size + 8 if self._icon else 0)
        text_x = w / 2 + lead / 2
        if self._dot:
            dot = COLORS["faint"] if disabled else self._dot
            text_w = _text_width(self, self._text, self._font)
            cx = w / 2 - text_w / 2 - 2
            self.create_oval(cx - 3.5, h / 2 - 3.5, cx + 3.5, h / 2 + 3.5,
                             fill=dot, outline="")
        if self._icon:
            text_w = _text_width(self, self._text, self._font)
            icon_cx = (ix + 30 if self._align == "left"
                       else w / 2 - text_w / 2 - 4
                       - self._icon_size / 2)
            if self._dot:
                icon_cx -= 7
            colour = COLORS["faint"] if disabled else \
                (self._icon_color or fg)
            if self._chip_color and not disabled:
                # iOS Settings squircle: saturated chip, white glyph.
                chip = 34.0
                _round_rect(self, icon_cx - chip / 2, h / 2 - chip / 2,
                            chip, chip, 10,
                            fill=self._chip_color, outline="")
                self.create_line(icon_cx - chip / 2 + 7,
                                 h / 2 - chip / 2 + 1,
                                 icon_cx + chip / 2 - 7,
                                 h / 2 - chip / 2 + 1,
                                 fill=lerp_color(self._chip_color,
                                                 "#ffffff", 0.35),
                                 width=1)
                colour = "#ffffff"
            # The glyph rides the press scale — one physical object.
            draw_icon(self, self._icon, icon_cx, h / 2, self._icon_size,
                      colour,
                      secondary=lerp_color(colour, self._chip_color or fill, 0.45),
                      scale=self._scale * self._icon_scale)
        if self._badge:
            # MC option card: circular letter badge + left-aligned
            # wrapping label (long answers stack full-width).
            cx, cy, r = ix + 33, iy + 31, 15
            badge_fill = COLORS["badge"] if self.fill == COLORS["panel"] \
                else lerp_color(fill, "#ffffff", 0.22)
            self.create_oval(cx - r, cy - r, cx + r, cy + r,
                             fill=badge_fill,
                             outline=COLORS["hairline"]
                             if self.fill == COLORS["panel"] else "")
            self.create_text(cx, cy, text=self._badge, fill=fg,
                             font=(FONT_SEMIBOLD, 11))
            self.create_text(ix + 62, iy + 16, text=self._text, fill=fg,
                             font=self._font, anchor="nw",
                             width=max(40, w - 2 * ix - 80),
                             justify="left")
        elif self._align == "left":
            tx = ix + (58 if self._icon else 18)
            self.create_text(tx, h / 2, text=self._text, fill=fg,
                             font=self._font, anchor="w",
                             width=max(40, w - tx - ix - 30),
                             justify="left")
            if self._chevron:
                self.create_text(w - ix - 18, h / 2, text="›",
                                 fill=COLORS["faint"],
                                 font=(FONT_SEMIBOLD, 16))
        else:
            self.create_text(text_x, h / 2, text=self._text, fill=fg,
                             font=self._font)
        if getattr(self, "_focused", False) and not disabled:
            _round_rect(self, 1.5, 1.5, w - 3, h - 3,
                        min(self._radius, h / 2), fill="",
                        outline=COLORS["teal"], width=2)


class SegmentedControl(tk.Canvas if tk is not None else object):  # type: ignore[misc]
    """iOS segmented control: one white pill glides on a spring.

    The pill is an independent shape whose x/width are spring-driven;
    labels crossfade between muted and dark as the pill passes under
    them.  Re-tapping mid-flight retargets the spring with its velocity
    intact — no queueing, no hard cuts.
    """

    HEIGHT = 38

    def __init__(self, master, animator: Animator, options,
                 selected: int = 0, command=None, width: int = 260,
                 bg: Optional[str] = None) -> None:
        self.animator = animator
        self.options = list(options)
        self.selected = selected
        self.command = command
        self._pill_x: Optional[float] = None
        self._pill_w: Optional[float] = None
        self._key = f"seg-{id(self)}"
        self._focused = False
        super().__init__(master, width=width, height=self.HEIGHT,
                         bg=bg or COLORS["bg"], highlightthickness=0, bd=0,
                         cursor="hand2", takefocus=1)
        self.bind("<Configure>", self._on_resize)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        self.bind("<Left>", lambda _e: self._step(-1))
        self.bind("<Right>", lambda _e: self._step(1))

    def _set_focus(self, focused: bool) -> None:
        self._focused = focused
        self._draw()

    def _step(self, delta: int):
        if self.options:
            self.select((self.selected + delta) % len(self.options))
        return "break"

    def set_options(self, options, selected: Optional[int] = None) -> None:
        self.options = list(options)
        if selected is not None:
            self.selected = selected
        self.selected = clamp(self.selected, 0, max(0, len(options) - 1))  # type: ignore[assignment]
        self.selected = int(self.selected)
        self._snap_pill()
        self._draw()

    def select(self, index: int, animate: bool = True,
               notify: bool = True) -> None:
        index = int(clamp(index, 0, max(0, len(self.options) - 1)))
        changed = index != self.selected
        self.selected = index
        rects = segment_rects(self.winfo_width(), len(self.options))
        if rects:
            target_x, target_w = rects[index]
            if animate and self._pill_x is not None:
                # Spring stiffness/damping land in ~320 ms with the
                # faintest overshoot — the iOS segmented feel.
                self.animator.spring_to(
                    f"{self._key}-x", self._pill_x, target_x,
                    self._set_pill_x, stiffness=300.0, damping=31.0,
                    epsilon=0.05)
                self.animator.spring_to(
                    f"{self._key}-w", self._pill_w or target_w, target_w,
                    self._set_pill_w, stiffness=300.0, damping=31.0,
                    epsilon=0.05)
            else:
                self._pill_x, self._pill_w = target_x, target_w
                self._draw()
        if changed and notify and self.command is not None:
            self.command(index)

    def _snap_pill(self) -> None:
        rects = segment_rects(self.winfo_width(), len(self.options))
        if rects and 0 <= self.selected < len(rects):
            self._pill_x, self._pill_w = rects[self.selected]

    def _on_resize(self, _event) -> None:
        if self.animator.is_running(f"{self._key}-x"):
            self.select(self.selected, animate=True, notify=False)
        else:
            self._snap_pill()
            self._draw()

    def _on_press(self, event) -> None:
        rects = segment_rects(self.winfo_width(), len(self.options))
        for index, (x, w) in enumerate(rects):
            if x <= event.x <= x + w:
                self.select(index)
                return

    def _set_pill_x(self, value: float) -> None:
        self._pill_x = value
        self._draw()

    def _set_pill_w(self, value: float) -> None:
        self._pill_w = value
        self._draw()

    def _draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1 or not self.options:
            return
        if self._pill_x is None:
            self._snap_pill()
        self.delete("all")
        _round_rect(self, 0, 0, w, h, RADIUS["control"],
                    fill=COLORS["track"], outline=COLORS["hairline"])
        pill_x = self._pill_x or 3.0
        pill_w = self._pill_w or 10.0
        # Soft shadow under the pill, then the pill itself.
        inner_r = concentric_radius(RADIUS["control"], 3)
        _round_rect(self, pill_x, 4.5, pill_w, h - 6, inner_r,
                    fill=COLORS["shadow"], outline="")
        _round_rect(self, pill_x, 3, pill_w, h - 6, inner_r,
                    fill=COLORS["pill"], outline="")
        rects = segment_rects(w, len(self.options))
        pill_centre = pill_x + pill_w / 2.0
        for (x, slot), option in zip(rects, self.options):
            label, icon = option if isinstance(option, tuple) \
                else (option, None)
            centre = x + slot / 2.0
            proximity = clamp(1.0 - abs(centre - pill_centre)
                              / max(1.0, slot))
            colour = lerp_color(COLORS["muted"], COLORS["pill_fg"],
                                proximity)
            latin = FONT_SEMIBOLD if proximity > 0.6 else FONT_MEDIUM
            family = text_font_family(label, latin, FONT_CJK)
            font = (family, 11,
                    "bold" if proximity > 0.6 and family == FONT_CJK
                    else "normal")
            text_x = centre
            if icon:
                # Glyph + label as one optically centred unit; the
                # glyph brightens and settles as the pill arrives.
                text_w = _text_width(self, label, font)
                draw_icon(self, icon,
                          centre - text_w / 2 - 14, h / 2, 18, colour,
                          secondary=lerp_color(
                              colour, COLORS["pill"]
                              if proximity > 0.5 else COLORS["track"],
                              0.45),
                          scale=0.94 + 0.06 * proximity)
                text_x = centre + 14
            self.create_text(text_x, h / 2, text=label, fill=colour,
                             font=font)
        if getattr(self, "_focused", False):
            _round_rect(self, 1.5, 1.5, w - 3, h - 3,
                        RADIUS["control"], fill="",
                        outline=COLORS["teal"], width=2)


class IOSSwitch(tk.Canvas if tk is not None else object):  # type: ignore[misc]
    """Native-feel UISwitch: spring thumb, press-stretch, color crossfade.

    Press and hold: the thumb elongates toward its travel direction.
    Release: it springs to the other side with a slight overshoot
    while the track crossfades light grey -> black.  Dragging tracks the
    pointer and snaps to the nearest side on release.
    """

    TRACK_W, TRACK_H, THUMB_D = 52.0, 32.0, 28.0
    HEIGHT = 36

    def __init__(self, master, animator: Animator, text: str = "",
                 variable=None, command=None,
                 icon: Optional[str] = None,
                 bg: Optional[str] = None) -> None:
        self.animator = animator
        self._text = text
        self._icon = icon
        self.variable = variable
        self.command = command
        self._t = 1.0 if (variable is not None and variable.get()) else 0.0
        self._stretch = 0.0
        self._press_x: Optional[float] = None
        self._dragged = False
        self._syncing = False
        self._trace_id = None
        self._key = f"sw-{id(self)}"
        self._focused = False
        super().__init__(master, height=self.HEIGHT, bg=bg or COLORS["bg"],
                         highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self._fit_width()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        self.bind("<space>", self._on_toggle_key)
        self.bind("<Return>", self._on_toggle_key)
        if variable is not None:
            try:
                self._trace_id = variable.trace_add(
                    "write", self._on_variable_write)
            except Exception:
                self._trace_id = None

    def _on_variable_write(self, *_args) -> None:
        """External variable.set() (theme rebuild, mode switches)
        must move the thumb too, not leave it stale."""
        if self._syncing or self.variable is None:
            return
        try:
            if not self.winfo_exists():
                return
            target = 1.0 if self.variable.get() else 0.0
        except Exception:
            return
        if abs(self._t - target) > 0.001:
            self.animator.spring_to(
                self._key, self._t, target, self._set_t,
                stiffness=340.0, damping=23.0, epsilon=0.001)

    def _set_focus(self, focused: bool) -> None:
        self._focused = focused
        self._draw()

    def _on_toggle_key(self, _event):
        self.set(not self.get())
        if self.command is not None:
            self.command()
        return "break"

    def configure(self, **kwargs):  # type: ignore[override]
        if "text" in kwargs:
            self._text = kwargs.pop("text")
            self._fit_width()
        if kwargs:
            super().configure(**kwargs)
        self._draw()

    config = configure

    def _label_font(self):
        return (text_font_family(self._text, FONT_MEDIUM, FONT_CJK),
                11)

    def _fit_width(self) -> None:
        label_w = _text_width(self, self._text, self._label_font()) \
            if self._text else 0
        self._label_w = label_w
        badge_w = ICON_BADGE_SIZE + 10 if self._icon else 0
        super().configure(
            width=int(badge_w + label_w + 12 + self.TRACK_W))

    def get(self) -> bool:
        return bool(self.variable.get()) if self.variable is not None \
            else self._t > 0.5

    def set(self, value: bool, animate: bool = True) -> None:
        if self.variable is not None:
            self._syncing = True
            try:
                self.variable.set(bool(value))
            finally:
                self._syncing = False
        target = 1.0 if value else 0.0
        if animate:
            self.animator.spring_to(
                self._key, self._t, target, self._set_t,
                stiffness=340.0, damping=23.0, epsilon=0.001)
        else:
            self.animator.cancel(self._key)
            self._set_t(target)

    # -- interaction ------------------------------------------------------
    def _track_x(self) -> float:
        return self.winfo_width() - self.TRACK_W

    def _on_press(self, event) -> None:
        self._press_x = event.x
        self._dragged = False
        self.animator.cancel(self._key)
        self.animator.animate(f"{self._key}-stretch", self._stretch, 1.0,
                              160, EASE_OUT, self._set_stretch)

    def _on_drag(self, event) -> None:
        if self._press_x is None or abs(event.x - self._press_x) < 4:
            return
        self._dragged = True
        travel = self.TRACK_W - self.THUMB_D - 4
        local = event.x - self._track_x() - self.THUMB_D / 2.0
        self._set_t(clamp(local / travel))

    def _on_release(self, event) -> None:
        was_pressed = self._press_x is not None
        self._press_x = None
        self.animator.animate(f"{self._key}-stretch", self._stretch, 0.0,
                              PRESS_OUT_MS, IOS_EASE, self._set_stretch)
        inside = (0 <= event.x <= self.winfo_width()
                  and 0 <= event.y <= self.winfo_height())
        if not was_pressed or not inside:
            # Released outside: cancel, thumb returns to the
            # variable's value, command never fires.
            self.set(self.get())
            return
        new_value = (self._t > 0.5) if self._dragged else not self.get()
        self.set(new_value)
        if self.command is not None:
            self.command()

    def _set_t(self, value: float) -> None:
        self._t = value
        self._draw()

    def _set_stretch(self, value: float) -> None:
        self._stretch = value
        self._draw()

    def _draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        self.delete("all")
        label_x = 0.0
        if self._icon:
            # Apple-Settings micro-container: the glyph brightens
            # toward the accent and breathes with the press stretch.
            t = clamp(self._t)
            badge_fill = lerp_color(COLORS["badge"], COLORS["accent"],
                                    0.22 * t)
            by = (h - ICON_BADGE_SIZE) / 2.0
            _round_rect(self, 0.5, by + 0.5, ICON_BADGE_SIZE - 1,
                        ICON_BADGE_SIZE - 1, icon_badge_radius(),
                        fill=badge_fill, outline=COLORS["hairline"])
            r = icon_badge_radius()
            self.create_line(r * 0.7, by + 1, ICON_BADGE_SIZE - r * 0.7,
                             by + 1, fill=COLORS["specular"], width=1)
            colour = lerp_color(COLORS["muted"], COLORS["accent"], t)
            draw_icon(self, self._icon, ICON_BADGE_SIZE / 2, h / 2, 20,
                      colour,
                      secondary=lerp_color(colour, badge_fill, 0.45),
                      scale=1.0 + 0.07 * self._stretch)
            label_x = ICON_BADGE_SIZE + 10
        if self._text:
            self.create_text(label_x, h / 2, text=self._text, anchor="w",
                             fill=COLORS["muted"],
                             font=self._label_font())
        tx = self._track_x()
        ty = (h - self.TRACK_H) / 2.0
        track = lerp_color(COLORS["track"], COLORS["accent"], clamp(self._t))
        _round_rect(self, tx, ty, self.TRACK_W, self.TRACK_H,
                    self.TRACK_H / 2, fill=track, outline="")
        thumb_x, thumb_w = toggle_thumb(
            clamp(self._t), self.TRACK_W, self.THUMB_D, 2.0, self._stretch)
        # Overshoot lets the thumb kiss past the end stop, then settle.
        if self._t > 1.0:
            thumb_x += (self._t - 1.0) * 8.0
        elif self._t < 0.0:
            thumb_x += self._t * 8.0
        ty_thumb = ty + (self.TRACK_H - self.THUMB_D) / 2.0
        self.create_oval(tx + thumb_x, ty_thumb + 1.5,
                         tx + thumb_x + thumb_w, ty_thumb + 1.5 + self.THUMB_D,
                         fill=COLORS["shadow"], outline="")
        self.create_oval(tx + thumb_x, ty_thumb,
                         tx + thumb_x + thumb_w, ty_thumb + self.THUMB_D,
                         fill=COLORS["pill"] if CURRENT_THEME == "light" else COLORS["accent"], outline="")
        if getattr(self, "_focused", False):
            _round_rect(self, tx - 3, ty - 3, self.TRACK_W + 6,
                        self.TRACK_H + 6, self.TRACK_H / 2 + 3,
                        fill="", outline=COLORS["teal"], width=2)


class AnimatedProgress(tk.Canvas if tk is not None else object):  # type: ignore[misc]
    """Rounded progress bar that glides to its new value (340 ms)."""

    def __init__(self, master, animator: Animator, height: int = 4) -> None:
        self.animator = animator
        self._value = 0.0
        self._key = f"bar-{id(self)}"
        super().__init__(master, height=height, bg=COLORS["bg"],
                         highlightthickness=0, bd=0)
        self.bind("<Configure>", lambda _e: self._draw())

    def set_value(self, value: float, animate: bool = True) -> None:
        value = clamp(value)
        if animate:
            self.animator.animate(self._key, self._value, value,
                                  PROGRESS_MS, IOS_EASE, self._set)
        else:
            self.animator.cancel(self._key)
            self._set(value)

    def _set(self, value: float) -> None:
        self._value = value
        self._draw()

    def _draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            return
        self.delete("all")
        _round_rect(self, 0, 0, w, h, h / 2, fill=COLORS["track"],
                    outline="")
        fill_w = w * clamp(self._value)
        if fill_w > h:
            _round_rect(self, 0, 0, fill_w, h, h / 2,
                        fill=COLORS["accent"], outline="")



class RoundedPanel(tk.Frame if tk is not None else object):  # type: ignore[misc]
    """White surface with real continuous corners and a soft shadow.

    A canvas behind the content paints the squircle shell; the inner
    frame is inset far enough that its square corners never poke past
    the curve.  Children pack into ``.inner``.  This replaces bare
    square ``tk.Frame`` panels (adjust / stats / sheets) everywhere.
    """

    def __init__(self, master, radius: float = 26.0,
                 fill: Optional[str] = None,
                 bg: Optional[str] = None, height: int = 0,
                 inset: int = 16) -> None:
        self._radius = radius
        self._fill = fill or COLORS["panel"]
        self._inset = inset
        super().__init__(master, bg=bg or COLORS["bg"], height=height,
                         highlightthickness=0, bd=0)
        self.pack_propagate(False)
        self._canvas = tk.Canvas(self, bg=bg or COLORS["bg"],
                                 highlightthickness=0, bd=0)
        self._canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self.inner = tk.Frame(self, bg=self._fill,
                              highlightthickness=0, bd=0)
        self.bind("<Configure>", self._layout)

    def _layout(self, _event=None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 4 or h <= 4:
            return
        canvas = self._canvas
        canvas.delete("all")
        # Diffuse shadow: stacked, near-background squircle layers.
        for offset, shade in ((10, lerp_color(COLORS["bg"], COLORS["shadow"], 0.55)),
                              (6, lerp_color(COLORS["bg"], COLORS["shadow"], 0.75)),
                              (3, COLORS["shadow"])): 
            _round_rect(canvas, 2, offset, w - 4, h - offset - 2,
                        self._radius, fill=shade, outline="")
        _round_rect(canvas, 1, 1, w - 2, h - 8, self._radius,
                    fill=self._fill, outline=COLORS["hairline"])
        canvas.create_line(self._radius * 0.8, 2,
                           w - self._radius * 0.8, 2,
                           fill=COLORS["specular"], width=1)
        inset = self._inset
        self.inner.place(x=inset, y=max(6, inset - 6),
                         width=max(10, w - 2 * inset),
                         height=max(10, h - 8 - 2 * max(6, inset - 6)))


class RoundedEntry(tk.Canvas if tk is not None else object):  # type: ignore[misc]
    """Text field in a squircle container — no square Entry border.

    The real ``tk.Entry`` lives borderless inside a canvas shell that
    paints the rounded fill + hairline, thickening to the accent on
    focus the way iOS fields ring.  Delegates the small API the app
    uses (get/delete/insert/focus/bind) to the inner entry.
    """

    def __init__(self, master, font=None, height: int = 44,
                 fill: Optional[str] = None,
                 bg: Optional[str] = None,
                 radius: float = 16.0) -> None:
        self._fill = fill or COLORS["card"]
        self._radius = radius
        self._focused = False
        super().__init__(master, height=height, bg=bg or COLORS["panel"],
                         highlightthickness=0, bd=0)
        self.entry = tk.Entry(
            self, font=font or (FONT_CJK, 14), bg=self._fill,
            fg=COLORS["fg"], insertbackground=COLORS["fg"],
            relief="flat", highlightthickness=0, bd=0)
        self.entry.bind("<FocusIn>", self._on_focus)
        self.entry.bind("<FocusOut>", self._on_blur)
        self.bind("<Configure>", self._layout)
        self.bind("<ButtonPress-1>", lambda _e: self.entry.focus_set())

    def _layout(self, _event=None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 4 or h <= 4:
            return
        tk.Canvas.delete(self, "all")  # .delete is the entry API below
        _round_rect(self, 1, 1, w - 2, h - 2, self._radius,
                    fill=self._fill,
                    outline=COLORS["accent"] if self._focused
                    else COLORS["hairline"],
                    width=1.6 if self._focused else 1.0)
        self.entry.place(x=16, y=4, width=max(10, w - 32),
                         height=max(10, h - 8))

    def _on_focus(self, _event) -> None:
        self._focused = True
        self._layout()

    def _on_blur(self, _event) -> None:
        self._focused = False
        self._layout()

    # -- delegated entry API -------------------------------------------
    def get(self) -> str:
        return self.entry.get()

    def delete(self, first, last=None) -> None:
        self.entry.delete(first, last)

    def insert(self, index, text) -> None:
        self.entry.insert(index, text)

    def focus_set(self) -> None:  # type: ignore[override]
        self.entry.focus_set()

    def bind(self, sequence=None, func=None, add=None):  # type: ignore[override]
        if sequence and sequence.startswith(("<Key", "<Return",
                                             "<Escape", "<Focus")):
            return self.entry.bind(sequence, func, add)
        return super().bind(sequence, func, add)


class RoundedPopover(tk.Canvas if tk is not None else object):  # type: ignore[misc]
    """Apple-style floating menu, fully canvas-drawn (no native Menu).

    Squircle shell (radius 20) on a soft stacked shadow, hairline
    edge, icon-badge rows with right-aligned shortcut hints, a
    concentric rounded hover highlight, hairline group separators,
    spring scale entrance anchored at the invoking button,
    outside-click / Esc dismissal, and Up/Down + Enter selection.

    It lives as an overlay canvas inside the main window, painting
    over a captured snapshot of whatever is beneath it — so the
    corners outside the squircle show the real card/mist behind,
    never a square window edge, on every platform.
    """

    def __init__(self, app, anchor, items, on_close=None,
                 separator_after: Sequence[int] = (),
                 selected: int = -1) -> None:
        """``items``: (label, icon, shortcut, command) tuples."""
        self.app = app
        self.animator = app.animator
        self.items = list(items)
        self.on_close = on_close
        self.separator_after = set(separator_after)
        self.selected = selected
        self.hover = (selected if 0 <= selected < len(self.items)
                      else 0 if self.items else -1)
        self._scroll = 0  # first visible row index
        self._outside_func = None
        self._resize_func = None
        self._progress = 0.0
        self._closed = False
        self._opened_at = time.monotonic()
        self._key = f"popover-{id(self)}"
        self._backdrop = None
        # Measure: badge + label + shortcut + breathing room.
        width = 252
        for label, _icon, shortcut, _cmd in self.items:
            font = app._ui_font(label, 12)
            need = 76 + _text_width(app, label, font)
            if shortcut:
                need += 22 + _text_width(
                    app, shortcut, (FONT_MEDIUM, 11))
            width = max(width, int(need) + 24)
        app.update_idletasks()
        # Clamp to the window: long menus scroll row-by-row inside
        # a shell that never exceeds the window height.
        max_content_h = min(
            528, max(72, app.winfo_height()
                     - 2 * int(MENU_SHADOW) - 16))
        full_h = int(2 * MENU_PAD + len(self.items) * MENU_ROW_H
                     + 9 * len(self.separator_after))
        if not self.items:
            full_h = 64
        if full_h > max_content_h:
            visible = max(1, int((max_content_h - 2 * MENU_PAD)
                                 // MENU_ROW_H))
            self._visible_rows = visible
            self._content_h = int(2 * MENU_PAD
                                  + visible * MENU_ROW_H)
        else:
            self._visible_rows = max(1, len(self.items))
            self._content_h = full_h
        # Keep the selected/hover row visible from the start.
        if self.hover >= self._visible_rows:
            self._scroll = self.hover - self._visible_rows + 1
        self._content_w = min(
            width, max(200, app.winfo_width()
                       - 2 * int(MENU_SHADOW) - 16))
        margin = int(MENU_SHADOW)
        self._margin = margin
        total_w = self._content_w + 2 * margin
        total_h = self._content_h + 2 * margin
        # Position inside the main window, under the anchor button.
        x = anchor.winfo_rootx() - app.winfo_rootx() - margin
        y = (anchor.winfo_rooty() - app.winfo_rooty()
             + anchor.winfo_height() + 8 - margin)
        x = max(4, min(x, app.winfo_width() - total_w - 4))
        y = max(4, min(y, app.winfo_height() - total_h - 4))
        # Snapshot what is beneath, before we cover it.
        self._backdrop = self._capture(app, x, y, total_w, total_h)
        super().__init__(app, width=total_w, height=total_h,
                         bg=COLORS["bg"], highlightthickness=0, bd=0,
                         cursor="hand2", takefocus=1)
        self.canvas = self  # alias: drawing code reads naturally
        self.place(x=x, y=y, width=total_w, height=total_h)
        tk.Misc.lift(self)  # Canvas.lift is tag_raise
        self.bind("<Motion>", self._on_motion)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<Escape>", lambda _e: self.close() or "break")
        self.bind("<Up>", lambda _e: self._move(-1) or "break")
        self.bind("<Down>", lambda _e: self._move(1) or "break")
        self.bind("<Return>",
                  lambda _e: self._choose(self.hover) or "break")
        self.bind("<space>",
                  lambda _e: self._choose(self.hover) or "break")
        # Plain keys belong to the menu while it is open: they must
        # not fall through to grade/reveal shortcuts underneath.
        self.bind("<KeyPress>", self._on_key)
        self.bind("<MouseWheel>", self._on_wheel)
        self.bind("<Button-4>", lambda _e: self._scroll_by(-1))
        self.bind("<Button-5>", lambda _e: self._scroll_by(1))
        self.bind("<FocusOut>", self._on_focus_out)
        self._outside_func = app.bind_all(
            "<ButtonPress-1>", self._on_outside, add="+")
        self._resize_func = app.bind(
            "<Configure>", self._on_app_resize, add="+")
        app._active_popover = self
        self.focus_set()
        self._draw()
        # Spring entrance: scale from the anchor corner.
        self.animator.animate(self._key, 0.0, 1.0, 240, SPRING_EASE,
                              self._set_progress)

    @staticmethod
    def _capture(app, x, y, w, h):
        """Backdrop snapshot under the popover, or ``None``."""
        if not PILLOW_AVAILABLE:
            return None
        try:
            from PIL import ImageGrab
            app.update_idletasks()
            root_x, root_y = app.winfo_rootx(), app.winfo_rooty()
            image = ImageGrab.grab(
                bbox=(root_x + x, root_y + y,
                      root_x + x + w, root_y + y + h))
            return ImageTk.PhotoImage(image)
        except Exception:  # backdrop is cosmetic; never crash a menu
            return None

    def _on_app_resize(self, event) -> None:
        if event.widget is self.app and not self._closed:
            self.close()

    def _on_key(self, event):
        # Specific Up/Down/Return/Escape bindings win over this
        # generic one in Tk; everything plain is swallowed here.
        if getattr(event, "state", 0) & 0x4:
            return None  # Ctrl combos stay global
        return "break"

    def _max_scroll(self) -> int:
        return max(0, len(self.items) - self._visible_rows)

    def _scroll_by(self, delta: int):
        self._scroll = int(clamp(self._scroll + delta, 0,
                                 self._max_scroll()))
        self._draw()
        return "break"

    def _on_wheel(self, event):
        return self._scroll_by(-1 if event.delta > 0 else 1)

    def _ensure_visible(self, index: int) -> None:
        if index < self._scroll:
            self._scroll = index
        elif index >= self._scroll + self._visible_rows:
            self._scroll = index - self._visible_rows + 1
        self._scroll = int(clamp(self._scroll, 0,
                                 self._max_scroll()))

    # -- geometry --------------------------------------------------------
    def _row_rects(self, scale: float):
        """(index, x, y, w, h) per row at the given entrance scale."""
        margin = self._margin
        # Anchor the scale at the shell's top-left (near the button).
        ox, oy = margin, margin
        rects = []
        y = MENU_PAD
        end = min(len(self.items),
                  self._scroll + self._visible_rows)
        for index in range(self._scroll, end):
            rects.append((index,
                          ox + MENU_PAD * scale,
                          oy + y * scale,
                          (self._content_w - 2 * MENU_PAD) * scale,
                          MENU_ROW_H * scale))
            y += MENU_ROW_H
            if index in self.separator_after and index + 1 < end:
                y += 9
        return rects

    def _set_progress(self, value: float) -> None:
        self._progress = clamp(value, 0.0, 1.08)
        if not self._closed:
            self._draw()

    def _draw(self) -> None:
        if self._closed:
            return
        canvas = self.canvas
        canvas.delete("all")
        if self._backdrop is not None:
            canvas.create_image(0, 0, anchor="nw",
                                image=self._backdrop)
        scale = 0.92 + 0.08 * clamp(self._progress)
        margin = self._margin
        x, y = margin, margin
        w = self._content_w * scale
        h = self._content_h * scale
        radius = RADIUS["menu"] * scale
        # Soft shadow layers inside the transparent margin.
        for offset, shade in ((12, lerp_color(COLORS["bg"], COLORS["shadow"], 0.55)),
                              (8, lerp_color(COLORS["bg"], COLORS["shadow"], 0.75)),
                              (4, COLORS["shadow"])): 
            _round_rect(canvas, x + 1, y + offset * scale, w - 2,
                        h - 2, radius, fill=shade, outline="")
        # Frosted white shell + hairline + specular top edge.
        _round_rect(canvas, x, y, w, h, radius,
                    fill=COLORS["panel"], outline=COLORS["hairline"])
        canvas.create_line(x + radius * 0.8, y + 1.5,
                           x + w - radius * 0.8, y + 1.5,
                           fill=COLORS["specular"], width=1)
        for index, rx, ry, rw, rh in self._row_rects(scale):
            label, icon, shortcut, _cmd = self.items[index]
            cy = ry + rh / 2.0
            if index == self.hover:
                _round_rect(canvas, rx, ry + 2 * scale, rw,
                            rh - 4 * scale, menu_row_radius() * scale,
                            fill=COLORS["track"], outline="")
            # Icon badge, concentric micro-container.
            badge = ICON_BADGE_SIZE * scale
            bx = rx + 10 * scale
            by = cy - badge / 2.0
            _round_rect(canvas, bx, by, badge, badge,
                        icon_badge_radius() * scale,
                        fill=COLORS["panel"] if index == self.hover
                        else COLORS["badge"],
                        outline=COLORS["hairline"])
            draw_icon(canvas, icon, bx + badge / 2.0, cy,
                      18 * scale, COLORS["fg"],
                      secondary=lerp_color(COLORS["fg"],
                                           COLORS["panel"], 0.45))
            font = self.app._ui_font(label, max(9, round(12 * scale)),
                                     semibold=index == 0)
            canvas.create_text(bx + badge + 12 * scale, cy,
                               text=label, anchor="w",
                               fill=COLORS["fg"], font=font)
            if index == self.selected:
                draw_icon(canvas, "checkmark", rx + rw - 20 * scale, cy,
                          16 * scale, COLORS["fg"])
            elif shortcut:
                canvas.create_text(rx + rw - 14 * scale, cy,
                                   text=shortcut, anchor="e",
                                   fill=COLORS["faint"],
                                   font=(FONT_MEDIUM,
                                         max(9, round(11 * scale))))
            if index in self.separator_after:
                sy = ry + rh + 4.5 * scale
                canvas.create_line(rx + 12 * scale, sy,
                                   rx + rw - 12 * scale, sy,
                                   fill=COLORS["hairline"], width=1)
        if not self.items:
            canvas.create_text(
                x + w / 2, y + h / 2, text="—",
                fill=COLORS["faint"], font=(FONT_MEDIUM, 12))
        if self._max_scroll() > 0:
            # Slim scroll thumb on the shell's right edge.
            track_h = h - 24 * scale
            thumb_h = max(24.0, track_h * self._visible_rows
                          / max(1, len(self.items)))
            thumb_y = y + 12 * scale + (track_h - thumb_h) * (
                self._scroll / self._max_scroll())
            _round_rect(canvas, x + w - 7 * scale, thumb_y,
                        3.5 * scale, thumb_h, 2 * scale,
                        fill=COLORS["faint"], outline="")

    # -- interaction -----------------------------------------------------
    def _index_at(self, event) -> int:
        scale = 0.92 + 0.08 * clamp(self._progress)
        for index, rx, ry, rw, rh in self._row_rects(scale):
            if rx <= event.x <= rx + rw and ry <= event.y <= ry + rh:
                return index
        return -1

    def set_hover(self, index: int) -> None:
        """Move the highlight (mouse, keyboard, and smoke tests)."""
        if 0 <= index < len(self.items):
            self.hover = index
            self._ensure_visible(index)
            self._draw()

    def _move(self, delta: int) -> None:
        if not self.items:
            return
        self.set_hover((self.hover + delta) % len(self.items))

    def _on_motion(self, event) -> None:
        index = self._index_at(event)
        if index >= 0:
            self.set_hover(index)

    def _on_press(self, event) -> None:
        index = self._index_at(event)
        if index >= 0:
            self._choose(index)

    def _on_outside(self, event) -> None:
        if self._closed or time.monotonic() - self._opened_at < 0.25:
            return  # the very click that opened us must not close us
        widget = event.widget
        if widget is self:
            return
        # Clicks anywhere else in the app dismiss, Apple-style.
        self.close()

    def _on_focus_out(self, _event) -> None:
        # Defer: choosing an item also moves focus; _choose wins.
        (getattr(self.app, "_after", None) or self.after)(
            60, lambda: None if self._closed else self.close())

    def _choose(self, index: int) -> None:
        if not (0 <= index < len(self.items)):
            return
        command = self.items[index][3]
        self.close()
        if command is not None:
            after = getattr(self.app, "_after", None)
            if after is not None:
                after(10, command)
            else:
                self.app.after(10, command)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self.animator.cancel(self._key)
        if getattr(self.app, "_active_popover", None) is self:
            self.app._active_popover = None
        # Remove exactly our global handlers (by funcid), leaving
        # the app's own bind_all handlers untouched.
        if self._resize_func:
            try:
                self.app.unbind("<Configure>", self._resize_func)
            except Exception:
                pass
            self._resize_func = None
        if self._outside_func:
            try:
                script = self.app.tk.call(
                    "bind", "all", "<ButtonPress-1>")
                kept = [line for line in str(script).splitlines()
                        if self._outside_func not in line]
                self.app.tk.call("bind", "all", "<ButtonPress-1>",
                                 "\n".join(kept))
            except Exception:
                pass
            self._outside_func = None
        self.place_forget()
        self.destroy()
        if self.on_close is not None:
            self.on_close()


class RoundedDropdown(tk.Canvas if tk is not None else object):  # type: ignore[misc]
    """Tag picker: pill field + the same rounded popover (no Combobox).

    Keeps the tiny slice of the ttk.Combobox API the app used —
    ``configure(values=...)``, ``current([index])``, ``get()`` and
    ``<<ComboboxSelected>>`` binding — so call sites stay identical
    while the square native listbox disappears for good.
    """

    def __init__(self, master, app, width: int = 196,
                 height: int = 40, bg: Optional[str] = None) -> None:
        self.app = app
        self._values: list[str] = []
        self._current = 0
        self._callback = None
        self._popover = None
        self._hover = 0.0
        self._focused = False
        self._key = f"dropdown-{id(self)}"
        super().__init__(master, width=width, height=height,
                         bg=bg or COLORS["panel"],
                         highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", lambda _e: self._set_hover(1.0))
        self.bind("<Leave>", lambda _e: self._set_hover(0.0))
        self.bind("<ButtonPress-1>", lambda _e: self._open())
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        self.bind("<Return>", lambda _e: self._open() or "break")
        self.bind("<space>", lambda _e: self._open() or "break")
        self.bind("<Down>", lambda _e: self._open() or "break")

    def _set_focus(self, focused: bool) -> None:
        self._focused = focused
        self._draw()

    def configure(self, **kwargs):  # type: ignore[override]
        if "values" in kwargs:
            self._values = list(kwargs.pop("values"))
            self._current = int(clamp(self._current, 0,
                                      max(0, len(self._values) - 1)))
            self._draw()
        if kwargs:
            super().configure(**kwargs)

    config = configure

    def current(self, index: Optional[int] = None) -> int:
        if index is not None:
            self._current = int(clamp(index, 0,
                                      max(0, len(self._values) - 1)))
            self._draw()
        return self._current

    def get(self) -> str:
        return self._values[self._current] if self._values else ""

    def bind(self, sequence=None, func=None, add=None):  # type: ignore[override]
        if sequence == "<<ComboboxSelected>>":
            self._callback = func
            return None
        return super().bind(sequence, func, add)

    def _set_hover(self, value: float) -> None:
        self._hover = value
        self._draw()

    def _open(self) -> None:
        if self._popover is not None or not self._values:
            return
        items = []
        for index, value in enumerate(self._values):
            items.append((value, CONTROL_ICONS["tag"], "",
                          lambda i=index: self._pick(i)))
        self._popover = RoundedPopover(
            self.app, self, items,
            on_close=lambda: setattr(self, "_popover", None),
            selected=self._current)
        self.app._tag_popover = self._popover

    def _pick(self, index: int) -> None:
        self.current(index)
        if self._callback is not None:
            self._callback(None)

    def _draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 4 or h <= 4:
            return
        self.delete("all")
        fill = lerp_color(COLORS["card"], COLORS["badge"],
                          0.6 * self._hover)
        _round_rect(self, 1, 1, w - 2, h - 2, h / 2.0 - 1,
                    fill=fill, outline=COLORS["hairline"])
        text = self.get()
        self.create_text(18, h / 2, text=text, anchor="w",
                         fill=COLORS["fg"],
                         font=self.app._ui_font(text, 11))
        # Chevron, round caps, quiet grey.
        cx, cy = w - 22, h / 2
        self.create_line(cx - 5, cy - 2.5, cx, cy + 3, cx + 5, cy - 2.5,
                         fill=COLORS["faint"], width=1.75,
                         capstyle="round", joinstyle="round")
        if getattr(self, "_focused", False):
            _round_rect(self, 1.5, 1.5, w - 3, h - 3, h / 2.0 - 1,
                        fill="", outline=COLORS["teal"], width=2)



class FlashdrillApp(tk.Tk if tk is not None else object):  # type: ignore[misc]
    """Main window. All logic delegates to AppState/SessionController."""

    def __init__(self, state: Optional[AppState] = None,
                 settings_file: Optional[Path] = None,
                 language: str = "zh") -> None:
        if tk is None:  # pragma: no cover
            raise RuntimeError("tkinter is not available on this system")
        # Private font registration must precede root creation so
        # fontconfig/GDI resolve Playfair + Inter from the first frame.
        register_bundled_fonts()
        super().__init__()
        self.state = state or AppState()
        self.settings_file = settings_file or settings_path()
        self.settings = load_settings(self.settings_file)
        self.language = self.settings.get("language", language)
        if not isinstance(self.language, str) \
                or self.language not in STRINGS:
            self.language = "zh"
        self._reduce_motion = bool(self.settings.get("reduce_motion", False))
        self.theme = apply_theme(self.settings.get("theme", "light"))
        self.daily_goal = flashdrill.clean_daily_goal(
            self.settings.get("daily_goal",
                              flashdrill.DEFAULT_DAILY_GOAL))
        self.study_plan = flashdrill.clean_study_plan(
            self.settings.get("study_plan"))
        # v3.7.1: deck covers (additive settings, local only).
        self.deck_covers = flashdrill.clean_deck_covers(
            self.settings.get("deck_covers"))
        # Session resume: capture before the startup load starts
        # its fresh session (which must not overwrite the stored
        # one before it has had a chance to restore).
        self._pending_resume = clean_session_resume(
            self.settings.get(SESSION_RESUME_KEY))
        self._suppress_resume_persist = True
        self._cover_dialog = None
        self._today_rects: dict = {}
        self.animator = Animator(
            self, reduce_motion=lambda: self._reduce_motion)
        self.session: Optional[SessionController] = None
        self._tag_values: list[Optional[str]] = [None]
        self._mode_index = 0
        self._card_dx = 0.0
        self._card_dy = 0.0
        self._card_fade = 1.0
        self._card_scale = 1.0
        self._card_token = 0
        self._disp_streak = 0.0
        self._disp_accuracy = 0.0
        self._stats_open = False
        self._stats_page_window = None
        self._adjust_open = False
        self._typed_open = False
        self._card_icons: list = []  # (canvas, glyph, base colour)
        self._card_photos: list = []  # embedded photo widgets + images
        self._photo_dialog = None
        self._image_queue: Optional[ImageUploadQueue] = None
        self._image_placement = 0  # 0 = question, 1 = answer
        self._image_menu = None  # legacy name; the popover lives below
        self._image_popover = None
        self._tag_popover = None
        self._photo_resize_after = None
        self._search_dialog = None
        self._new_card_dialog = None
        self._summary_open = False
        self._card_photo_width = 0
        # v3.4.0 practice kinds: normal / multiple-choice / exam
        self.practice_kind = "normal"
        self._mc_current: Optional[dict] = None
        self._mc_answered = False
        self._mc_feedback = ""
        self.exam: Optional[flashdrill.ExamSession] = None
        self._exam_after = None
        self._decks_dialog = None
        self._exam_dialog = None
        # v3.5.5 Learn round + Match game
        self.learn: Optional[flashdrill.LearnSession] = None
        self._learn_question: Optional[dict] = None
        self._match_dialog = None
        self._match_game: Optional[flashdrill.MatchGame] = None
        self._match_after = None
        # v3.5.6 Write/Spell typed round
        self.typed: Optional[flashdrill.TypedSession] = None
        self._typed_feedback = ""
        self._typed_feedback_kind = ""
        self._typed_busy = False
        # v3.5.7 Test generator + Blocks game
        self.test: Optional[flashdrill.TestSession] = None
        self._test_config: tuple = (flashdrill.TEST_DEFAULT_COUNT,
                                    list(flashdrill.TEST_KINDS))
        self._test_feedback = ""
        self._test_feedback_kind = ""
        self._test_busy = False
        self._test_display_item: Optional[dict] = None
        self._test_dialog = None
        self._blocks_dialog = None
        self._blocks_game: Optional[flashdrill.BlocksGame] = None
        self._blocks_after = None
        self._blocks_last_tick = 0.0
        self._browser_dialog = None
        self._edit_dialog = None
        # v3.5.8 folders + Quizlet import sheets
        self._folders_dialog = None
        self._folder_edit_dialog = None
        self._quizlet_dialog = None
        self._shortcuts_dialog = None  # v3.6.2 ? sheet
        self._more_dialog = None  # v3.7.4 toolbar overflow sheet
        # v3.7.0 study plan / share pack / typing sprint
        self._plan_dialog = None
        self._share_dialog = None
        self._sprint_dialog = None
        self._sprint_game: Optional[flashdrill.SprintGame] = None
        self._sprint_after = None
        self._stats_back_btn = None
        self._stats_title_label = None
        # v3.7.2 QA: app-level after registry (rebuild cancels all),
        # flash/MC tokens, exam-finished latch, popover + toast.
        self._after_ids: set = set()
        self._flash_token = 0
        self._flash_after = None
        self._mc_token = 0
        self._exam_finished = False
        self._active_popover = None
        self._toast = None
        self._notice_dialog = None
        self._dashboard_h = 240
        self._relayouting = False

        self._build_ui()
        # Ctrl+V pastes a clipboard image into a new card — but never
        # hijacks text paste inside entries (see _on_paste_key).
        self.bind_all("<Control-v>", self._on_paste_key)
        self.bind_all("<Control-V>", self._on_paste_key)
        self._apply_language()
        self._restore_recent_or_examples()
        self._try_restore_session_resume()
        if not self._reduce_motion:
            # Restrained entrance: the card fades in, rising 14 px.
            # Render first so the entrance fade cannot cancel the
            # load transition's pending content swap.
            self.animator.cancel("card-dx")
            self._card_dx = 0.0
            self._render_current()
            self._card_dy = 14.0
            self._set_card_fade(0.0)
            self.animator.animate("card-dy", 14.0, 0.0, 460, IOS_EASE,
                                  self._set_card_dy)
            self.animator.animate("card-fade", 0.0, 1.0, 460, IOS_EASE,
                                  self._set_card_fade)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # -- app-level timers / persistence helpers ----------------------
    def _after(self, ms, callback):
        """after() tracked in a registry so a theme rebuild can
        cancel every pending app callback (flash/badge/MC/typed/
        test/match/exam...) before their widgets die."""
        holder: dict = {}

        def run():
            self._after_ids.discard(holder.get("id"))
            callback()

        holder["id"] = super().after(ms, run)
        self._after_ids.add(holder["id"])
        return holder["id"]

    def _cancel_after(self, after_id) -> None:
        if after_id is None:
            return
        self._after_ids.discard(after_id)
        try:
            super().after_cancel(after_id)
        except Exception:
            pass

    def _cancel_all_afters(self) -> None:
        for after_id in list(self._after_ids):
            try:
                super().after_cancel(after_id)
            except Exception:
                pass
        self._after_ids.clear()
        self._exam_after = None
        self._match_after = None
        self._blocks_after = None
        self._sprint_after = None
        self._photo_resize_after = None
        self._flash_after = None

    def _save_settings_quiet(self, flash: bool = True) -> bool:
        try:
            save_settings(self.settings, self.settings_file)
            return True
        except Exception:
            if flash:
                try:
                    self._flash_summary(self._t("save_failed"))
                except Exception:
                    pass
            return False

    def _save_stats_quiet(self) -> bool:
        """For learn/typed/test commits: the event is already
        consumed exactly once, so keep the in-memory record and
        warn instead of letting a retry double-grade."""
        try:
            self.state.save_stats()
            return True
        except Exception:
            self._flash_summary(self._t("save_failed"))
            return False

    # -- session resume ------------------------------------------------
    def _update_session_resume(self) -> None:
        """Refresh settings[SESSION_RESUME_KEY] from live state.

        Only a plain normal session persists; exam/MC/learn/
        typed/test (and a finished session) clear it, so those
        rounds can never resume after a reopen or a crash.
        """
        if getattr(self, "_suppress_resume_persist", False):
            return
        resume = None
        if getattr(self, "practice_kind", "normal") == "normal" \
                and getattr(self, "exam", None) is None \
                and hasattr(self, "var_shuffle") \
                and hasattr(self, "cmb_tag"):
            resume = make_session_resume(
                self.session, self.state.deck_paths,
                self._selected_mode(), self._selected_tag(),
                bool(self.var_shuffle.get()))
        if resume is None:
            self.settings.pop(SESSION_RESUME_KEY, None)
        else:
            self.settings[SESSION_RESUME_KEY] = resume

    def _persist_session_resume(self) -> None:
        if getattr(self, "_suppress_resume_persist", False):
            return
        self._update_session_resume()
        self._save_settings_quiet(flash=False)

    def _clear_session_resume(self) -> None:
        if getattr(self, "_suppress_resume_persist", False):
            return
        if self.settings.pop(SESSION_RESUME_KEY, None) is not None:
            self._save_settings_quiet(flash=False)

    def _try_restore_session_resume(self) -> None:
        """Resume the stored normal session after startup load.

        Any mismatch (deck files changed, card gone, tag gone,
        expired/corrupt) keeps the fresh session the load just
        started; either way the stored resume is then refreshed
        from live state so a stale one cannot resurrect later.
        """
        resume = getattr(self, "_pending_resume", None)
        self._pending_resume = None
        self._suppress_resume_persist = False
        restored = None
        if resume is not None and (
                resume["tag"] is None
                or resume["tag"] in self._tag_values):
            restored = restore_session_resume(
                resume, self.state.cards, self.state.deck_paths,
                self.state.stats, daily=self.state.daily,
                on_grade=lambda *_: self.state.save_stats())
        if restored is None:
            self._persist_session_resume()
            return
        self.practice_kind = "normal"
        self.exam = None
        self.learn = None
        self.typed = None
        self.test = None
        self._mode_index = MODES.index(resume["scope"])
        self.seg_mode.select(self._mode_index, animate=False)
        self.badge_mode.set_icon(
            CONTROL_ICONS[f"mode_{resume['scope']}"])
        if resume["tag"] is not None:
            self.cmb_tag.current(
                self._tag_values.index(resume["tag"]))
        self.var_shuffle.set(resume["shuffle"])
        self.var_reverse.set(resume["reverse"])
        self.var_type.set(resume["type_mode"])
        self.session = restored
        self.ent_typed.delete(0, "end")
        self._set_typed_frame(resume["type_mode"])
        self._hide_summary()
        self._show_current("fade", 1)
        self._refresh_summary()
        self._persist_session_resume()

    # -- construction --------------------------------------------------
    def _build_ui(self) -> None:
        # Resolve bundled-first stacks against registered/installed
        # families; every stack ends in a system font as fallback.
        global FONT, FONT_MEDIUM, FONT_SEMIBOLD, FONT_DISPLAY, FONT_CJK
        global FONT_NUM
        try:
            import tkinter.font as tkfont
            available = tkfont.families(self)
            FONT = choose_font_family(FONT_STACK, available)
            FONT_MEDIUM = choose_font_family(FONT_MEDIUM_STACK, available)
            FONT_SEMIBOLD = choose_font_family(FONT_SEMIBOLD_STACK,
                                               available)
            FONT_DISPLAY = choose_font_family(FONT_DISPLAY_STACK, available)
            FONT_CJK = choose_font_family(FONT_CJK_STACK, available)
            FONT_NUM = choose_font_family(FONT_NUM_STACK, available)
        except Exception:  # pragma: no cover - font listing is best-effort
            pass
        self.geometry("1040x1000")
        self.minsize(760, 720)
        self.configure(bg=COLORS["bg"])
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:  # pragma: no cover
            pass
        style.configure(".", background=COLORS["bg"],
                        foreground=COLORS["fg"], font=(FONT, 11))
        style.configure("TFrame", background=COLORS["bg"])
        style.configure("TLabel", background=COLORS["bg"],
                        foreground=COLORS["muted"])
        style.configure("Muted.TLabel", foreground=COLORS["muted"])
        style.configure("Title.TLabel", foreground=COLORS["fg"],
                        font=(FONT_DISPLAY, TYPE_SCALE["wordmark"]))
        style.configure("Kicker.TLabel", foreground=COLORS["faint"],
                        font=(FONT_SEMIBOLD, TYPE_SCALE["kicker"]))
        style.configure("Subtitle.TLabel", foreground=COLORS["muted"],
                        font=(FONT, TYPE_SCALE["micro"]))
        style.configure("Num.TLabel", foreground=COLORS["muted"],
                        font=(FONT_NUM, 11))

        anim = self.animator
        page = SPACE["page"]
        # Header: quiet wordmark + status on the left, language right.
        header = ttk.Frame(self, padding=(page, 34, page, 0))
        header.pack(fill="x")
        heading = ttk.Frame(header)
        heading.pack(side="left")
        # Magazine masthead: tracked folio line over a display-serif
        # wordmark, status as the quiet standfirst below.
        self._kicker_label = ttk.Label(
            heading, text=letterspace("Flashcards · SM-2"),
            style="Kicker.TLabel")
        self._kicker_label.pack(anchor="w")
        # All-caps wordmark, subtly tracked (Playfair's thin space is
        # only ~0.05 em) for the fashion-masthead voice.
        ttk.Label(heading, text=letterspace(WORDMARK),
                  style="Title.TLabel").pack(anchor="w", pady=(1, 0))
        self.lbl_status = ttk.Label(heading, style="Subtitle.TLabel")
        self.lbl_status.pack(anchor="w", pady=(2, 0))
        self.seg_language = SegmentedControl(
            header, anim, ["繁體中文", "English"],
            selected=0 if self.language == "zh" else 1,
            command=self._on_language, width=216)
        self.seg_language.pack(side="right", pady=(8, 0))
        self.btn_theme = AnimatedButton(
            header, anim, command=self._toggle_theme, height=38,
            radius=RADIUS["pill"],
            icon=CONTROL_ICONS[f"theme_{self.theme}"])
        self.btn_theme.pack(side="right", padx=(0, SPACE["item"]),
                            pady=(8, 0))
        # Quiet arch + sparkle motif echoing the reference artwork:
        # one thin arch outline and a single four-point star, drawn in
        # the same monochrome line language as the icon system.
        deco = tk.Canvas(header, width=44, height=56, bg=COLORS["bg"],
                         highlightthickness=0, bd=0)
        self._header_deco = deco
        deco.pack(side="right", padx=(0, 18))
        # The all-caps wordmark is wide: on narrow windows the arch
        # motif yields (hidden below 900 px) instead of being crowded
        # by the masthead; it returns when there is room again.
        self.bind("<Configure>", self._on_window_resize)
        deco.create_arc(10, 8, 38, 36, start=0, extent=180,
                        style="arc", outline=COLORS["faint"], width=1.25)
        deco.create_line(10, 22, 10, 50, fill=COLORS["faint"], width=1.25)
        deco.create_line(38, 22, 38, 50, fill=COLORS["faint"], width=1.25)
        deco.create_line(10, 50, 38, 50, fill=COLORS["faint"], width=1.25)
        for x1, y1, x2, y2 in ((24, 24, 24, 36), (18, 30, 30, 30),
                               (20, 26, 28, 34), (28, 26, 20, 34)):
            deco.create_line(x1, y1, x2, y2, fill=COLORS["muted"], width=1.25,
                             capstyle="round")

        # v3.7.4 slim toolbar: only the everyday actions stay —
        # new card / import / photo-image — plus a More (⋯) overflow
        # on the right.  Search, decks, stats, adjust and start
        # live grouped in the custom More sheet (_open_more), and
        # the rest stays in the collapsible adjust panel, so the
        # main screen is header, card, answer, grades, progress —
        # nothing competing with the card.
        toolbar = ttk.Frame(self, padding=(page, 24, page, 0))
        toolbar.pack(fill="x")
        self.toolbar = toolbar
        self.btn_new_card = AnimatedButton(
            toolbar, anim, command=self._open_new_card, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["new_card"])
        self.btn_new_card.pack(side="left", padx=(0, SPACE["item"]))
        self.btn_more = AnimatedButton(
            toolbar, anim, command=self._open_more, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["more"])
        self.btn_more.pack(side="right")
        # v3.7.4 minimal pass 2: import / image moved into the
        # More sheet; aliases keep popover anchors working.
        self.btn_open = self.btn_more
        self.btn_image = self.btn_more
        self.btn_photo = self.btn_more

        # One quiet summary line: current mode + active options, so the
        # collapsed state still says exactly how the session is set up.
        summary_row = ttk.Frame(self, padding=(page, 10, page, 0))
        summary_row.pack(fill="x")
        self.lbl_summary = ttk.Label(
            summary_row, style="Subtitle.TLabel", font=(FONT_MEDIUM, 11))
        self.lbl_summary.pack(side="left", pady=(6, 0))
        self.lbl_exam = ttk.Label(
            summary_row, style="Subtitle.TLabel",
            font=(FONT_SEMIBOLD, 12), foreground=COLORS["red"])
        self.lbl_exam.pack(side="left", padx=(18, 0), pady=(6, 0))
        self.btn_undo = AnimatedButton(
            summary_row, anim, command=self._undo_grade, height=32,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["undo"])
        self.btn_undo.pack(side="right")
        self.btn_favorite = AnimatedButton(
            summary_row, anim, command=self._toggle_favorite, height=32,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["favorite"])
        self.btn_favorite.pack(side="right", padx=(0, SPACE["item"]))
        self.btn_shortcuts = AnimatedButton(
            summary_row, anim, text="?",
            command=self._open_shortcuts, height=32,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["shortcuts"])
        self.btn_shortcuts.pack(side="right", padx=(0, SPACE["item"]))

        # Dashboard strip (v3.5.1): concise numbers only — due /
        # total / accuracy / streak + goal bar.  The 12-week
        # heatmap lives on the dedicated Statistics page now.
        self.dashboard = tk.Canvas(
            self, height=240, bg=COLORS["bg"], highlightthickness=0, bd=0)
        self.dashboard.pack(fill="x", padx=page, pady=(10, 0))
        self.dashboard.bind("<Configure>", lambda _e: self._draw_dashboard())
        # v3.7.0 plan strip + v3.7.1 cover chip / today start pill.
        self.dashboard.bind("<Button-1>", self._on_dashboard_click)

        # Adjust panel — white, height-morphing, Apple Settings rows.
        # Default collapsed; opening it never moves the buttons below
        # the card, it only borrows card height.
        self.adjust_panel = RoundedPanel(
            self, radius=RADIUS["panel"], height=0)
        # Overlay (placed, never packed): opening adjust floats
        # over dashboard/card instead of squeezing the card to 1px.
        # Content scrolls when the window is too short for it all.
        self._adjust_canvas = tk.Canvas(
            self.adjust_panel.inner, bg=COLORS["panel"],
            highlightthickness=0, bd=0)
        self._adjust_scrollbar = tk.Scrollbar(
            self.adjust_panel.inner, orient="vertical",
            command=self._adjust_canvas.yview, width=8,
            bg=COLORS["track"], troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0)
        self._adjust_hscrollbar = tk.Scrollbar(
            self.adjust_panel.inner, orient="horizontal",
            command=self._adjust_canvas.xview, width=8,
            bg=COLORS["track"], troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0)
        self._adjust_canvas.configure(
            yscrollcommand=self._adjust_scrollbar.set,
            xscrollcommand=self._adjust_hscrollbar.set)
        self._adjust_hscrollbar.pack(side="bottom", fill="x")
        self._adjust_scrollbar.pack(side="right", fill="y")
        self._adjust_canvas.pack(side="left", fill="both",
                                 expand=True, padx=8, pady=4)
        panel = tk.Frame(self._adjust_canvas, bg=COLORS["panel"])
        self._adjust_window = self._adjust_canvas.create_window(
            (0, 0), window=panel, anchor="nw")

        def _adjust_layout(_event=None):
            width = self._adjust_canvas.winfo_width()
            height = self._adjust_canvas.winfo_height()
            if width > 1:
                self._adjust_canvas.itemconfigure(
                    self._adjust_window,
                    width=max(width, panel.winfo_reqwidth()))
            self._adjust_canvas.configure(
                scrollregion=self._adjust_canvas.bbox("all"))
            # Scrollbars appear only when content actually overflows.
            need_v = panel.winfo_reqheight() > height + 4
            need_h = panel.winfo_reqwidth() > width + 4
            if need_v and not self._adjust_scrollbar.winfo_ismapped():
                self._adjust_scrollbar.pack(side="right", fill="y")
            elif not need_v \
                    and self._adjust_scrollbar.winfo_ismapped():
                self._adjust_scrollbar.pack_forget()
            if need_h \
                    and not self._adjust_hscrollbar.winfo_ismapped():
                self._adjust_hscrollbar.pack(side="bottom", fill="x")
            elif not need_h \
                    and self._adjust_hscrollbar.winfo_ismapped():
                self._adjust_hscrollbar.pack_forget()
        self._adjust_layout_fn = _adjust_layout
        panel.bind("<Configure>", _adjust_layout)
        self._adjust_canvas.bind("<Configure>", _adjust_layout)
        white = COLORS["panel"]

        def row(parent):
            frame = tk.Frame(parent, bg=white)
            frame.pack(fill="x", pady=2)
            return frame

        def divider(parent):
            tk.Frame(parent, bg=COLORS["hairline"], height=1).pack(
                fill="x", pady=1)

        def row_label(parent, icon, text_key):
            badge = IconBadge(parent, anim, icon, bg=white)
            badge.pack(side="left", padx=(0, 12))
            label = tk.Label(parent, bg=white, fg=COLORS["fg"],
                             font=(FONT_MEDIUM, TYPE_SCALE["body"]))
            label.pack(side="left", pady=(6, 0))
            return badge, label, text_key

        # Mode + tag on one settings row.
        mode_row = row(panel)
        self.badge_mode, self.lbl_mode, _ = row_label(
            mode_row, CONTROL_ICONS["mode_all"], "mode")
        self.seg_mode = SegmentedControl(
            mode_row, anim, [""] * len(MODES), selected=0,
            command=self._on_mode, width=548, bg=white)
        self.seg_mode.pack(side="left", padx=(14, 0))
        self.cmb_tag = RoundedDropdown(mode_row, self, bg=white)
        self.cmb_tag.pack(side="right", pady=(0, 0))
        self.cmb_tag.bind("<<ComboboxSelected>>",
                          lambda _e: self._on_tag())
        self.badge_tag = IconBadge(mode_row, anim, CONTROL_ICONS["tag"],
                                   bg=white)
        self.badge_tag.pack(side="right", padx=(0, 12))
        divider(panel)

        # Switches, two per row: badge + label left, switch right.
        self.var_shuffle = tk.BooleanVar(value=False)
        self.var_reverse = tk.BooleanVar(value=False)
        self.var_type = tk.BooleanVar(value=False)
        self.var_reduce = tk.BooleanVar(value=self._reduce_motion)
        self._switch_labels = []
        switch_specs = [
            ("shuffle", self.var_shuffle,
             lambda: self._on_option(lambda: self._start_session("fade"))),
            ("reverse", self.var_reverse,
             lambda: self._on_option(self._on_reverse)),
            ("type_answer", self.var_type,
             lambda: self._on_option(self._toggle_typed)),
            ("reduce_motion", self.var_reduce,
             lambda: self._on_option(self._on_reduce_motion)),
        ]
        switches = {}
        for pair in (switch_specs[:2], switch_specs[2:]):
            switch_row = row(panel)
            for key, variable, command in pair:
                cell = tk.Frame(switch_row, bg=white)
                cell.pack(side="left", fill="x", expand=True)
                badge, label, _ = row_label(
                    cell, CONTROL_ICONS[key], key)
                switch = IOSSwitch(cell, anim, variable=variable,
                                   command=command, bg=white)
                switch.pack(side="right", padx=(0, 18))
                self._switch_labels.append((label, key))
                switches[key] = switch
            divider(panel)
        self.sw_shuffle = switches["shuffle"]
        self.sw_reverse = switches["reverse"]
        self.sw_type = switches["type_answer"]
        self.sw_reduce = switches["reduce_motion"]

        # More: deck sources + statistics / export / check.
        more_row = row(panel)
        _badge, self.lbl_more, _ = row_label(
            more_row, CONTROL_ICONS["adjust"], "more")
        self.btn_folder = AnimatedButton(
            more_row, anim, command=self._open_folder, height=36,
            radius=RADIUS["pill"], fill=COLORS["badge"], bg=white,
            icon=CONTROL_ICONS["open_folder"])
        self.btn_examples = AnimatedButton(
            more_row, anim, command=self._load_examples, height=36,
            radius=RADIUS["pill"], fill=COLORS["badge"], bg=white,
            icon=CONTROL_ICONS["load_examples"])
        self.btn_stats = AnimatedButton(
            more_row, anim, command=self._open_stats_page, height=36,
            radius=RADIUS["pill"], fill=COLORS["badge"], bg=white,
            icon=CONTROL_ICONS["stats"])
        self.btn_export_csv = AnimatedButton(
            more_row, anim, command=lambda: self._export("csv"),
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["export_csv"])
        self.btn_export_anki = AnimatedButton(
            more_row, anim, command=lambda: self._export("anki"),
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["export_anki"])
        self.btn_check = AnimatedButton(
            more_row, anim, command=self._show_check, height=36,
            radius=RADIUS["pill"], fill=COLORS["badge"], bg=white,
            icon=CONTROL_ICONS["check"])
        for btn in (self.btn_folder, self.btn_examples, self.btn_stats,
                    self.btn_export_csv, self.btn_export_anki,
                    self.btn_check):
            btn.pack(side="left", padx=(10, 0))
        divider(panel)
        practice_row = row(panel)
        _badge, self.lbl_practice, _ = row_label(
            practice_row, CONTROL_ICONS["multiple_choice"],
            "practice")
        self.btn_mc = AnimatedButton(
            practice_row, anim, command=self._toggle_multiple_choice,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["multiple_choice"])
        self.btn_exam = AnimatedButton(
            practice_row, anim, command=self._open_exam_dialog,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["exam"])
        self.btn_learn = AnimatedButton(
            practice_row, anim, command=self._toggle_learn,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["learn"])
        self.btn_match = AnimatedButton(
            practice_row, anim, command=self._open_match,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["match"])
        self.btn_write = AnimatedButton(
            practice_row, anim, command=lambda: self._toggle_typed_mode("write"),
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["write"])
        self.btn_spell = AnimatedButton(
            practice_row, anim, command=lambda: self._toggle_typed_mode("spell"),
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["spell"])
        for btn in (self.btn_mc, self.btn_exam, self.btn_learn,
                    self.btn_match, self.btn_write, self.btn_spell):
            btn.pack(side="left", padx=(10, 0))
        divider(panel)
        # v3.5.7: Test generator + Blocks get their own row so the
        # practice row never squeezes buttons off in either language.
        practice2_row = row(panel)
        _badge, self.lbl_practice2, _ = row_label(
            practice2_row, CONTROL_ICONS["test"], "practice2")
        self.btn_test = AnimatedButton(
            practice2_row, anim, command=self._open_test_dialog,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["test"])
        self.btn_blocks = AnimatedButton(
            practice2_row, anim, command=self._open_blocks,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["blocks"])
        # v3.5.9: one-tap starred-only practice.  It just selects
        # the favourites scope, which now drives every mode.
        self.btn_starred = AnimatedButton(
            practice2_row, anim, command=self._start_starred,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["mode_favorites"])
        # v3.6.1: one-tap mistake book beside starred practice.
        self.btn_mistakes = AnimatedButton(
            practice2_row, anim, command=self._start_mistakes,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["mode_mistakes"])
        # v3.6.2: Dictation joins the second practice row so the
        # first row never squeezes in either language.
        self.btn_dictation = AnimatedButton(
            practice2_row, anim,
            command=lambda: self._toggle_typed_mode("dictation"),
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["dictation"])
        self.btn_sprint = AnimatedButton(
            practice2_row, anim, command=self._open_sprint,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["sprint"])
        for btn in (self.btn_test, self.btn_blocks,
                    self.btn_starred, self.btn_mistakes,
                    self.btn_dictation, self.btn_sprint):
            btn.pack(side="left", padx=(10, 0))
        divider(panel)
        library_row = row(panel)
        _badge, self.lbl_library, _ = row_label(
            library_row, CONTROL_ICONS["library"], "library")
        self.btn_browser = AnimatedButton(
            library_row, anim, command=self._open_browser, height=36,
            radius=RADIUS["pill"], fill=COLORS["badge"], bg=white,
            icon=CONTROL_ICONS["browser"])
        self.btn_edit_card = AnimatedButton(
            library_row, anim, command=self._open_edit_card, height=36,
            radius=RADIUS["pill"], fill=COLORS["badge"], bg=white,
            icon=CONTROL_ICONS["edit_card"])
        self.btn_delete_card = AnimatedButton(
            library_row, anim, command=self._delete_current_card,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["delete_card"])
        self.btn_import_csv = AnimatedButton(
            library_row, anim, command=self._import_csv, height=36,
            radius=RADIUS["pill"], fill=COLORS["badge"], bg=white,
            icon=CONTROL_ICONS["import_csv"])
        self.btn_print = AnimatedButton(
            library_row, anim, command=self._export_print, height=36,
            radius=RADIUS["pill"], fill=COLORS["badge"], bg=white,
            icon=CONTROL_ICONS["print_export"])
        for btn in (self.btn_browser, self.btn_edit_card,
                    self.btn_delete_card, self.btn_import_csv,
                    self.btn_print):
            btn.pack(side="left", padx=(10, 0))
        divider(panel)
        # Backup + daily goal get their own row: the practice row
        # gained Write/Spell (v3.5.6) and every row must fit
        # without cutting buttons off in either language.
        backup_row = row(panel)
        _badge, self.lbl_backup, _ = row_label(
            backup_row, CONTROL_ICONS["backup_export"], "backup")
        self.btn_backup_export = AnimatedButton(
            backup_row, anim, command=self._export_backup,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["backup_export"])
        self.btn_backup_import = AnimatedButton(
            backup_row, anim, command=self._import_backup,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["backup_import"])
        self.btn_goal = AnimatedButton(
            backup_row, anim, command=self._open_goal_dialog,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["daily_goal"])
        self.btn_plan = AnimatedButton(
            backup_row, anim, command=self._open_plan_dialog,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["study_plan"])
        for btn in (self.btn_backup_export, self.btn_backup_import,
                    self.btn_goal, self.btn_plan):
            btn.pack(side="left", padx=(10, 0))
        divider(panel)
        # v3.5.8: folders + Quizlet import get their own row so no
        # existing row squeezes in either language.
        organize_row = row(panel)
        _badge, self.lbl_organize, _ = row_label(
            organize_row, CONTROL_ICONS["folders"], "organize")
        self.btn_folders = AnimatedButton(
            organize_row, anim, command=self._open_folders,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["folders"])
        self.btn_import_quizlet = AnimatedButton(
            organize_row, anim, command=self._open_quizlet_import,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["import_quizlet"])
        self.btn_share = AnimatedButton(
            organize_row, anim, command=self._open_share_dialog,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["share_pack"])
        for btn in (self.btn_folders, self.btn_import_quizlet,
                    self.btn_share):
            btn.pack(side="left", padx=(10, 0))

        # Card — the single focal point, floating on the cool mist field.
        self.card_outer = tk.Frame(self, bg=COLORS["bg"])
        self.card_outer.pack(fill="both", expand=True, padx=page,
                             pady=(20, 18))
        self.card_bg = tk.Canvas(self.card_outer, bg=COLORS["bg"],
                                 highlightthickness=0, bd=0)
        self.card_bg.place(x=0, y=0, relwidth=1, relheight=1)
        self.txt_card = scrolledtext.ScrolledText(
            self.card_outer, wrap="word",
            font=(FONT_DISPLAY, TYPE_SCALE["card_question"]),
            bg=COLORS["card"], fg=COLORS["fg"],
            insertbackground=COLORS["fg"], relief="flat",
            padx=38, pady=16, spacing1=2, spacing2=5, spacing3=4,
            state="disabled", takefocus=0,
            highlightthickness=0, bd=0)
        frame = getattr(self.txt_card, "frame", None)
        if frame is not None:
            frame.configure(bg=COLORS["card"], bd=0, highlightthickness=0)
        self.txt_card.vbar.configure(
            bg=COLORS["track"], troughcolor=COLORS["card"],
            activebackground=COLORS["faint"], highlightthickness=0, bd=0,
            width=8)
        # Labels stay neutral; semantics are small and desaturated.
        self._tag_colours = {
            "label": COLORS["faint"], "answer": COLORS["fg"],
            "muted": COLORS["faint"], "good": COLORS["green"],
            "bad": COLORS["red"],
        }
        self.txt_card.tag_configure(
            "label", font=(FONT_SEMIBOLD, TYPE_SCALE["label"]),
            foreground=self._tag_colours["label"], spacing3=6)
        self.txt_card.tag_configure(
            "answer", font=(FONT, TYPE_SCALE["card_answer"]),
            foreground=self._tag_colours["answer"], spacing2=5)
        self.txt_card.tag_configure(
            "muted", font=(FONT_MEDIUM, TYPE_SCALE["label"]),
            foreground=self._tag_colours["muted"])
        self.txt_card.tag_configure(
            "body", font=(FONT, 14), foreground=COLORS["muted"],
            spacing2=5)
        self.txt_card.tag_configure(
            "display_body", font=(FONT_DISPLAY, TYPE_SCALE["card_answer"]),
            foreground=COLORS["fg"], spacing2=5)
        self.txt_card.tag_configure(
            "hint_text", font=(FONT_MEDIUM, 13),
            foreground=COLORS["muted"], spacing2=5)
        self.txt_card.tag_configure(
            "good", font=(FONT_SEMIBOLD, 13),
            foreground=self._tag_colours["good"])
        self.txt_card.tag_configure(
            "bad", font=(FONT_SEMIBOLD, 13),
            foreground=self._tag_colours["bad"])
        # Rounded-huninn twins of every card tag: _set_card_text swaps
        # a chunk to its *_cjk tag when the text contains CJK, so
        # Chinese questions/answers/hints match the Chinese UI font
        # while Latin keeps Playfair/Inter.
        for cjk_tag, size, colour in (
                ("question_cjk", TYPE_SCALE["card_question"],
                 COLORS["fg"]),
                ("answer_cjk", TYPE_SCALE["card_answer"],
                 self._tag_colours["answer"]),
                ("display_body_cjk", TYPE_SCALE["card_answer"],
                 COLORS["fg"]),
                ("body_cjk", 14, COLORS["muted"]),
                ("hint_text_cjk", 13, COLORS["muted"]),
                ("label_cjk", TYPE_SCALE["label"],
                 self._tag_colours["label"]),
                ("muted_cjk", TYPE_SCALE["label"],
                 self._tag_colours["muted"]),
                ("good_cjk", 13, self._tag_colours["good"]),
                ("bad_cjk", 13, self._tag_colours["bad"])):
            self.txt_card.tag_configure(
                cjk_tag, font=(FONT_CJK, size), foreground=colour,
                spacing2=5)
        # v3.5 Markdown formatting tags (bold/italic/code/link/list).
        # Question-size and answer-size variants so emphasis never
        # shrinks the card typography.
        for prefix, size in (("mdq", TYPE_SCALE["card_question"]),
                             ("mda", TYPE_SCALE["card_answer"])):
            self.txt_card.tag_configure(
                f"{prefix}_bold", font=(FONT_SEMIBOLD, size, "bold"))
            self.txt_card.tag_configure(
                f"{prefix}_bold_cjk", font=(FONT_CJK, size, "bold"))
            self.txt_card.tag_configure(
                f"{prefix}_italic", font=(FONT_DISPLAY, size, "italic"))
            self.txt_card.tag_configure(
                f"{prefix}_code", font=("Consolas", max(13, size - 5)),
                background=COLORS["track"])
            self.txt_card.tag_configure(
                f"{prefix}_link", font=(FONT_MEDIUM, size),
                foreground=COLORS["teal"], underline=True)
            self.txt_card.tag_configure(
                f"{prefix}_list", lmargin1=26, lmargin2=26)
        self.card_outer.bind("<Configure>", self._on_card_resize)
        self.card_bg.configure(takefocus=0)
        # v3.4.3: clicking the card body deliberately does nothing
        # (no reveal, no press/flip animation) — only the
        # Show-answer button (or Space) reveals the answer.
        self._layout_card()

        # Multiple-choice options: full-width stacked cards (one
        # per row, v3.5.4) under the card, shown only in MC / exam
        # practice, so long answers are never squeezed into a 2x2
        # pill grid.  Packed on demand.
        self.mc_frame = ttk.Frame(self, padding=(page, 0, page, 12))
        self.lbl_mc = ttk.Label(self.mc_frame, style="Subtitle.TLabel")
        self.lbl_mc.pack(anchor="w", pady=(0, 6))
        self.mc_buttons: list[AnimatedButton] = []
        for index in range(4):
            btn = AnimatedButton(
                self.mc_frame, anim,
                command=lambda i=index: self._answer_mc(i),
                fill=COLORS["panel"], fg=COLORS["fg"], height=62,
                font_size=12, radius=22.0, align="left",
                badge="ABCD"[index])
            btn.pack(fill="x", pady=(0, 6) if index < 3 else 0)
            self.mc_buttons.append(btn)

        # Typed answer (height-morphing row) -----------------------------
        self.typed_frame = ttk.Frame(self, padding=(page, 0, page, 14),
                                     height=0)
        self.typed_frame.pack_propagate(False)
        self.lbl_typed = ttk.Label(self.typed_frame)
        self.lbl_typed.pack(side="left", padx=(0, 12))
        self.ent_typed = RoundedEntry(
            self.typed_frame, font=(FONT_CJK, 14), height=44,
            fill=COLORS["panel"], bg=COLORS["bg"],
            radius=RADIUS["input"] + 6)
        self.ent_typed.pack(side="left", fill="x", expand=True)
        self.ent_typed.bind("<Return>", lambda _e: self._check_typed())
        self.btn_check_typed = AnimatedButton(
            self.typed_frame, anim, command=self._check_typed, height=40,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["check_answer"])
        self.btn_check_typed.pack(side="left", padx=(12, 0))

        # Reveal + grades: one black pill action, white grade cards. ----
        actions = ttk.Frame(self, padding=(page, 0, page, 0))
        self.actions_frame = actions
        actions.pack(fill="x")
        self.btn_reveal = AnimatedButton(
            actions, anim, command=self._reveal, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], height=52, font_size=13, bold=True,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["reveal"],
            icon_size=20)
        self.btn_reveal.pack(fill="x", pady=(0, 10))
        hint_row = ttk.Frame(actions)
        self._hint_row = hint_row
        hint_row.pack(anchor="center", pady=(0, 10))
        self.btn_hint = AnimatedButton(
            hint_row, anim, command=self._show_hint, height=44,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["hint"])
        self.btn_hint.pack(side="left", padx=(0, 10))
        self.btn_next = AnimatedButton(
            hint_row, anim, command=self._next_card, height=44,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["next_card"])
        self.btn_next.pack(side="left", padx=(0, 10))
        self.btn_speak_q = AnimatedButton(
            hint_row, anim, command=lambda: self._speak("question"),
            height=44, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["speak_question"])
        self.btn_speak_q.pack(side="left", fill="x", expand=True,
                              padx=(0, 12))
        self.btn_speak_a = AnimatedButton(
            hint_row, anim, command=lambda: self._speak("answer"),
            height=44, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["speak_answer"])
        self.btn_speak_a.pack(side="left")
        grade_row = ttk.Frame(actions)
        self._grade_row = grade_row
        # v3.7.4 minimal: grades appear only after reveal.
        grade_row.pack(fill="x")
        grade_row.pack_forget()
        self.grade_buttons: list[AnimatedButton] = []
        grade_tints = [COLORS["red"], COLORS["orange"],
                       COLORS["green"], COLORS["teal"]]
        grade_icons = [CONTROL_ICONS[k] for k in
                       ("grade_again", "grade_hard",
                        "grade_good", "grade_easy")]
        for grade, tint, glyph in zip((1, 2, 3, 4), grade_tints,
                                      grade_icons):
            btn = AnimatedButton(
                grade_row, anim,
                command=lambda g=grade: self._grade(g),
                fill=COLORS["panel"], fg=COLORS["fg"], icon=glyph,
                icon_color=tint, height=50, font_size=12, bold=True,
                radius=RADIUS["pill"])
            btn.pack(side="left", fill="x", expand=True,
                     padx=(0, 12) if grade < 4 else 0)
            self.grade_buttons.append(btn)

        # Progress: a hairline of black, tabular numbers. ---------------
        progress = ttk.Frame(self, padding=(page, 20, page, 0))
        progress.pack(fill="x")
        self.bar = AnimatedProgress(progress, anim)
        self.bar.pack(fill="x")
        labels = ttk.Frame(progress)
        labels.pack(fill="x", pady=(9, 0))
        self.lbl_progress = ttk.Label(labels, style="Num.TLabel")
        self.lbl_progress.pack(side="left")
        self.lbl_accuracy = ttk.Label(labels, style="Num.TLabel")
        self.lbl_accuracy.pack(side="right")
        self.lbl_streak = ttk.Label(labels, style="Num.TLabel")
        self.lbl_streak.pack(side="right", padx=(0, 20))

        # Statistics panel (height-morphing, directional slide) ----------
        self.stats_panel = RoundedPanel(
            self.card_outer, radius=RADIUS["sheet"], height=0,
            bg=COLORS["card"])
        self.lbl_stats = tk.Label(
            self.stats_panel.inner, bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=(FONT_CJK, TYPE_SCALE["body"]), justify="left", anchor="nw")
        self.lbl_stats.pack(fill="both", expand=True, padx=10, pady=8)
        self.stats_panel.bind(
            "<Configure>",
            lambda e: self.lbl_stats.configure(
                wraplength=max(200, e.width - 48)))

        # Session summary sheet: floats over the card's lower edge
        # when a round finishes (accuracy, time, grade distribution,
        # practice-again / missed-only actions).
        self.summary_panel = RoundedPanel(
            self.card_outer, radius=RADIUS["sheet"], height=0,
            bg=COLORS["card"])
        summary_body = tk.Frame(self.summary_panel.inner,
                                bg=COLORS["panel"])
        summary_body.pack(fill="both", expand=True, padx=28, pady=16)
        self.lbl_summary_title = tk.Label(
            summary_body, bg=COLORS["panel"], fg=COLORS["fg"])
        self.lbl_summary_title.pack(anchor="w")
        self.summary_canvas = tk.Canvas(
            summary_body, height=118, bg=COLORS["panel"],
            highlightthickness=0, bd=0)
        self.summary_canvas.pack(fill="x", pady=(4, 2))
        self.summary_canvas.bind(
            "<Configure>", lambda _e: self._draw_summary())
        summary_actions = tk.Frame(summary_body, bg=COLORS["panel"])
        summary_actions.pack(fill="x", pady=(6, 4))
        self.btn_summary_again = AnimatedButton(
            summary_actions, anim, command=self._summary_again,
            height=44, bold=True, radius=RADIUS["pill"],
            fill=COLORS["accent"], fg=COLORS["accent_fg"], bg=COLORS["panel"],
            icon=CONTROL_ICONS["summary_again"])
        self.btn_summary_again.pack(side="left", fill="x", expand=True,
                                    padx=(0, 10))
        self.btn_summary_missed = AnimatedButton(
            summary_actions, anim, command=self._summary_missed,
            height=44, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=COLORS["panel"], icon=CONTROL_ICONS["summary_missed"])
        self.btn_summary_missed.pack(side="left", fill="x", expand=True)

        # Safe-area margin only — no bottom button row any more.
        self.bottom = ttk.Frame(self, height=28)
        self.bottom.pack(fill="x")
        self.bottom.pack_propagate(False)

        # Pill toast for flash messages (accent + check), floating
        # over the lower edge; click dismisses.
        self._toast = tk.Canvas(
            self, height=42, bg=COLORS["bg"],
            highlightthickness=0, bd=0, takefocus=0)
        self._toast.bind("<ButtonPress-1>",
                         lambda _e: self._hide_toast())
        # Keyboard shortcuts (v3.6.2: one core mapping, ? sheet;
        # plain keys pause while typing — see _on_shortcut_key).
        self.bind_all("<KeyPress>", self._on_shortcut_key)

    # -- card geometry / transitions ------------------------------------
    def _layout_card(self) -> None:
        w = self.card_outer.winfo_width()
        h = self.card_outer.winfo_height()
        if w <= 1 or h <= 1:
            return
        scale = max(0.02, self._card_scale)
        card_w = w * scale
        x = (w - card_w) / 2.0 + self._card_dx
        y = self._card_dy
        canvas = self.card_bg
        canvas.delete("all")
        # Extremely diffuse shadow: several large, near-bg layers.
        for offset, shade in ((16, lerp_color(COLORS["bg"], COLORS["shadow"], 0.45)),
                              (11, lerp_color(COLORS["bg"], COLORS["shadow"], 0.7)),
                              (7, COLORS["shadow"])): 
            _round_rect(canvas, x + 1, y + offset, card_w - 2,
                        h - offset - 4, RADIUS["card"], fill=shade,
                        outline="")
        face = lerp_color(COLORS["bg"], COLORS["card"],
                          0.35 + 0.65 * self._card_fade)
        hairline = lerp_color(COLORS["bg"], COLORS["hairline"],
                              self._card_fade)
        _round_rect(canvas, x, y, card_w, h - 10, RADIUS["card"],
                    fill=face, outline=hairline)
        # Specular top edge: the chamfer catching light, one step
        # brighter than the hairline, fading with the card.
        specular = lerp_color(COLORS["bg"], COLORS["specular"],
                              self._card_fade)
        canvas.create_line(x + RADIUS["card"] * 0.75, y + 1,
                           x + card_w - RADIUS["card"] * 0.75, y + 1,
                           fill=specular, width=1)
        # Short card (minimum window + options): shrink the
        # question type so the prompt itself stays visible.
        qsize = 19 if h < 160 else TYPE_SCALE["card_question"]
        if getattr(self, "_card_qsize", None) != qsize:
            self._card_qsize = qsize
            self.txt_card.configure(
                font=(FONT_DISPLAY, qsize),
                pady=4 if h < 160 else 16)
            self.txt_card.tag_configure(
                "question_cjk", font=(FONT_CJK, qsize))
            self.txt_card.tag_configure(
                "mdq_bold", font=(FONT_SEMIBOLD, qsize, "bold"))
            self.txt_card.tag_configure(
                "mdq_bold_cjk", font=(FONT_CJK, qsize, "bold"))
            self.txt_card.tag_configure(
                "mdq_italic", font=(FONT_DISPLAY, qsize, "italic"))
            self.txt_card.tag_configure(
                "mdq_code",
                font=("Consolas", max(12, qsize - 5)))
            self.txt_card.tag_configure(
                "mdq_link", font=(FONT_MEDIUM, qsize))
        inset = 14
        text_w = max(10.0, card_w - 2 * inset)
        self.txt_card.place(x=x + inset, y=y + inset, width=text_w,
                            height=max(10, h - 10 - 2 * inset))
        self.txt_card.configure(bg=face)

    def _on_window_resize(self, event) -> None:
        if event.widget is not self:
            return
        deco = getattr(self, "_header_deco", None)
        if deco is not None:
            if event.width < 900 and deco.winfo_ismapped():
                deco.pack_forget()
            elif event.width >= 900 and not deco.winfo_ismapped():
                deco.pack(side="right", padx=(0, 18),
                          after=self.seg_language)
        self._relayout_chrome()
        toast = getattr(self, "_toast", None)
        if toast is not None and toast.winfo_ismapped() \
                and getattr(self, "_toast_text", ""):
            token = self._flash_token
            self.after_idle(
                lambda: token == self._flash_token
                and self._toast is not None
                and self._toast.winfo_ismapped()
                and self._show_toast(self._toast_text))
        if self._adjust_open:
            self._place_adjust()
        if self._options_visible():
            # Option row caps depend on window height.
            self._refresh_mc_panel()

    def _options_visible(self) -> bool:
        frame = getattr(self, "mc_frame", None)
        if frame is not None and frame.winfo_ismapped():
            return True
        # Frame may not be mapped yet during a resize race; the
        # practice kind + live question already say options show.
        return bool(getattr(self, "_mc_current", None) is not None
                    and getattr(self, "practice_kind", "")
                    in ("mc", "exam", "learn", "test"))

    def _dashboard_target_height(self, options: bool = False) -> int:
        """Dashboard scales/collapses with window height and yields
        entirely while MC options are the answer path, so the card
        never collapses to 1px at default or minimum size."""
        if options:
            return 0
        height = self.winfo_height()
        if height <= 1:
            height = 1000
        if height < 800:
            return 0
        if height < 940:
            return 148
        return 240

    def _relayout_chrome(self, options: bool = None) -> None:
        if self._relayouting:
            return
        dashboard = getattr(self, "dashboard", None)
        if dashboard is None or not hasattr(self, "card_outer"):
            return
        if options is None:
            options = self._options_visible()
        target = self._dashboard_target_height(options)
        # Short windows: masthead kicker/status and the bottom
        # safe-area yield their height to the card.
        short = self.winfo_height() < 800
        for name in ("_kicker_label", "lbl_status"):
            widget = getattr(self, name, None)
            if widget is None:
                continue
            if short and widget.winfo_ismapped():
                widget.pack_forget()
            elif not short and not widget.winfo_ismapped():
                widget.pack(anchor="w",
                            pady=(2, 0) if name == "lbl_status"
                            else 0)
        # v3.7.4: the slim toolbar (new card / import / image /
        # more) fits narrow windows as-is; nothing yields.
        bottom = getattr(self, "bottom", None)
        if bottom is not None:
            if self.winfo_height() < 800 \
                    and bottom.winfo_ismapped():
                bottom.pack_forget()
            elif self.winfo_height() >= 800 \
                    and not bottom.winfo_ismapped():
                bottom.pack(fill="x")
        if target == self._dashboard_h and (
                (target > 0) == bool(dashboard.winfo_ismapped())):
            return
        self._relayouting = True
        try:
            self._dashboard_h = target
            if target <= 0:
                dashboard.pack_forget()
            else:
                dashboard.configure(height=target)
                if not dashboard.winfo_ismapped():
                    dashboard.pack(fill="x", padx=SPACE["page"],
                                   pady=(10, 0),
                                   before=self.card_outer)
                self._draw_dashboard()
        finally:
            self._relayouting = False

    def _place_adjust(self) -> None:
        """Adjust as a floating overlay under the toolbar, height
        clamped to the window (content scrolls inside)."""
        page = SPACE["page"]
        width = max(320, self.winfo_width() - 2 * page)
        try:
            y = (self.btn_more.winfo_rooty() - self.winfo_rooty()
                 + self.btn_more.winfo_height() + 54)
        except Exception:
            y = 210
        height = min(self.ADJUST_HEIGHT,
                     max(240, self.winfo_height() - y - 20))
        self.adjust_panel.place(x=page, y=y, width=width,
                                height=height)
        tk.Misc.lift(self.adjust_panel)
        self.update_idletasks()
        layout = getattr(self, "_adjust_layout_fn", None)
        if layout is not None:
            layout()

    def _on_card_resize(self, _event) -> None:
        self._layout_card()
        if self._stats_open:
            self._place_stats(self.stats_panel.winfo_height())
        # A photo fitted to the old card width is refitted (debounced)
        # when the window is resized by a meaningful amount.
        if self._card_photos and abs(
                self.txt_card.winfo_width() - 92
                - self._card_photo_width) > 48:
            if self._photo_resize_after is not None:
                self._cancel_after(self._photo_resize_after)
            self._photo_resize_after = self._after(
                180, self._render_current)

    def _set_card_dy(self, value: float) -> None:
        self._card_dy = value
        self._layout_card()

    def _set_card_dx(self, value: float) -> None:
        self._card_dx = value
        self._layout_card()

    def _set_card_fade(self, value: float) -> None:
        self._card_fade = clamp(value)
        for tag, colour in self._tag_colours.items():
            self.txt_card.tag_configure(
                tag, foreground=lerp_color(COLORS["card"], colour,
                                           self._card_fade))
        self.txt_card.configure(
            fg=lerp_color(COLORS["card"], COLORS["fg"], self._card_fade))
        for canvas, glyph, colour in self._card_icons:
            canvas.configure(bg=lerp_color(
                COLORS["bg"], COLORS["card"],
                0.35 + 0.65 * self._card_fade))
            self._draw_card_icon(canvas, glyph, colour)
        self._layout_card()

    def _set_card_scale(self, value: float) -> None:
        self._card_scale = value
        self._layout_card()

    def _transition_card(self, kind: Optional[str], render,
                         direction: int = 1) -> None:
        """Flip / directional slide / fade the card around a re-render.

        Every channel (dx/dy/fade/scale) is cancelled and reset
        first, so interrupting a flip with a slide (or vice versa)
        can never strand the card at scale 0.04 or fade 0.
        """
        self._card_token += 1
        token = self._card_token
        for channel in ("card-dx", "card-dy", "card-fade",
                        "card-scale"):
            self.animator.cancel(channel)
        self._card_dx = 0.0
        self._card_dy = 0.0
        self._card_scale = 1.0
        if kind is None or self._reduce_motion:
            render()
            self._set_card_fade(1.0)
            self._layout_card()
            return
        self._set_card_fade(1.0)
        if kind == "flip":
            def midpoint():
                if token != self._card_token:
                    return
                render()
                self.animator.animate(
                    "card-scale", self._card_scale, 1.0,
                    FLIP_HALF_MS + 30, IOS_EASE, self._set_card_scale)
            self.animator.animate(
                "card-scale", 1.0, 0.04, FLIP_HALF_MS,
                EASE_IN, self._set_card_scale, on_done=midpoint)
            return
        # Directional slide: old content drifts out, new slides in
        # from the side the user is travelling toward.
        slide = 30.0 if kind == "slide" else 10.0

        def swap():
            if token != self._card_token:
                return
            render()
            self._card_dx = direction * slide
            self._card_scale = 1.0
            self._set_card_fade(0.0)
            self.animator.animate("card-dx", self._card_dx, 0.0,
                                  SLIDE_MS, IOS_EASE,
                                  self._set_card_dx)
            self.animator.animate("card-fade", 0.0, 1.0, SLIDE_MS,
                                  IOS_EASE, self._set_card_fade)

        self.animator.animate("card-dx", 0.0, -direction * 16.0,
                              120, EASE_IN, self._set_card_dx)
        self.animator.animate("card-fade", 1.0, 0.0, 120,
                              EASE_IN, self._set_card_fade,
                              on_done=swap)

    def _morph_height(self, frame, target: int, on_done=None) -> None:
        """Smoothly grow/collapse a packed panel instead of snapping."""
        try:
            if not frame.winfo_exists():
                return
            current = frame.winfo_height() \
                if frame.winfo_ismapped() else 0
        except Exception:
            return

        def apply(value):
            try:
                if frame.winfo_exists():
                    frame.configure(height=max(0, int(value)))
            except Exception:
                pass

        def done():
            try:
                if frame.winfo_exists() and on_done is not None:
                    on_done()
            except Exception:
                pass
        self.animator.animate(
            f"height-{id(frame)}", float(current), float(target),
            HEIGHT_MS, IOS_EASE, apply, on_done=done)

    # -- language / mode -------------------------------------------------
    def _t(self, key: str, **kwargs) -> str:
        return translate(self.language, key, **kwargs)

    def _ui_font(self, text: str, size: int, semibold: bool = False):
        """Font tuple for a UI string in the current language."""
        latin = FONT_SEMIBOLD if semibold else FONT_MEDIUM
        family = text_font_family(text, latin, FONT_CJK)
        style = "bold" if semibold and family == FONT_CJK else "normal"
        return (family, size, style)

    def _apply_language(self, transition: Optional[str] = None,
                        direction: int = 1) -> None:
        self.title(self._t("title"))
        self.btn_folder.configure(text=self._t("open_folder"))
        self.btn_examples.configure(text=self._t("load_examples"))
        self.seg_mode.set_options(
            [(self._t(f"mode_{m}"), CONTROL_ICONS[f"mode_{m}"])
             for m in MODES], selected=self._mode_index)
        self.badge_mode.set_icon(
            CONTROL_ICONS[f"mode_{MODES[self._mode_index]}"])
        self.btn_theme.configure(
            text=self._t(f"theme_{self.theme}"),
            icon=CONTROL_ICONS[f"theme_{self.theme}"])
        self.btn_more.configure(text=self._t("more"))
        self.btn_new_card.configure(text=self._t("new_card"))
        self.btn_undo.configure(text=self._t("undo"))
        self.btn_summary_again.configure(text=self._t("summary_again"))
        self.btn_summary_missed.configure(text=self._t("summary_missed"))
        title = self._t("summary_title")
        self.lbl_summary_title.configure(
            text=letterspace(title),
            font=(text_font_family(title, FONT_SEMIBOLD, FONT_CJK), 13,
                  "bold" if contains_cjk(title) else "normal"))
        self._draw_dashboard()
        # Section labels are tracked micro-labels; switch rows stay in
        # the readable UI voice.  CJK strings route to the CJK family.
        for label, key in ((self.lbl_mode, "mode"),
                           (self.lbl_more, "more"),
                           (self.lbl_library, "library"),
                           (self.lbl_backup, "backup")):
            text = self._t(key)
            label.configure(
                text=letterspace(text),
                font=(text_font_family(text, FONT_SEMIBOLD, FONT_CJK),
                      TYPE_SCALE["label"],
                      "bold" if contains_cjk(text) else "normal"))
        for label, key in self._switch_labels:
            text = self._t(key)
            label.configure(
                text=text,
                font=(text_font_family(text, FONT_MEDIUM, FONT_CJK),
                      TYPE_SCALE["body"]))
        self.btn_reveal.configure(text=letterspace(self._t("reveal")))
        # v3.7.4 minimal: icon-only card actions.
        self.btn_hint.configure(text="")
        self.btn_next.configure(text="")
        self.btn_speak_q.configure(text="")
        self.btn_speak_a.configure(text="")
        self.btn_mc.configure(text=self._t("multiple_choice"))
        self.btn_exam.configure(text=self._t("exam"))
        self.btn_learn.configure(text=self._t("learn"))
        self.btn_match.configure(text=self._t("match"))
        self.btn_write.configure(text=self._t("write"))
        self.btn_spell.configure(text=self._t("spell"))
        self.btn_dictation.configure(text=self._t("dictation"))
        self.btn_sprint.configure(text=self._t("sprint"))
        self.btn_plan.configure(text=self._t("plan"))
        self.btn_share.configure(text=self._t("share"))
        self.btn_test.configure(text=self._t("test"))
        self.btn_blocks.configure(text=self._t("blocks"))
        self.btn_starred.configure(text=self._t("starred_practice"))
        self.btn_mistakes.configure(text=self._t("mistakes_practice"))
        self.btn_backup_export.configure(text=self._t("backup_export"))
        self.btn_backup_import.configure(text=self._t("backup_import"))
        self.btn_browser.configure(text=self._t("browser"))
        self.btn_edit_card.configure(text=self._t("edit_card"))
        self.btn_delete_card.configure(text=self._t("delete_card"))
        self.btn_import_csv.configure(text=self._t("import_csv"))
        self.btn_print.configure(text=self._t("print_export"))
        self.btn_goal.configure(text=self._t("daily_goal"))
        self.btn_folders.configure(text=self._t("folders"))
        self.btn_import_quizlet.configure(
            text=self._t("import_quizlet"))
        organize = self._t("organize")
        self.lbl_organize.configure(
            text=letterspace(organize),
            font=(text_font_family(organize, FONT_SEMIBOLD, FONT_CJK),
                  TYPE_SCALE["label"],
                  "bold" if contains_cjk(organize) else "normal"))
        practice = self._t("practice")
        self.lbl_practice.configure(
            text=letterspace(practice),
            font=(text_font_family(practice, FONT_SEMIBOLD, FONT_CJK),
                  TYPE_SCALE["label"],
                  "bold" if contains_cjk(practice) else "normal"))
        practice2 = self._t("practice2")
        self.lbl_practice2.configure(
            text=letterspace(practice2),
            font=(text_font_family(practice2, FONT_SEMIBOLD, FONT_CJK),
                  TYPE_SCALE["label"],
                  "bold" if contains_cjk(practice2) else "normal"))
        self._refresh_mc_panel()
        for btn, key in zip(self.grade_buttons,
                            ("grade_again", "grade_hard",
                             "grade_good", "grade_easy")):
            btn.configure(text=self._t(key))
        self.btn_stats.configure(text=self._t("stats"))
        self.btn_export_csv.configure(text=self._t("export_csv"))
        self.btn_export_anki.configure(text=self._t("export_anki"))
        self.btn_check.configure(text=self._t("check"))
        self._refresh_typed_labels()
        self._refresh_tags()
        self._refresh_status()
        self._refresh_summary()
        if self._stats_open:
            self._fill_stats()
        # v3.6.2 regression fix: an open Statistics page follows
        # the language switch (badges/heatmap labels included).
        self._refresh_stats_page_language()
        self._show_current(transition, direction)

    # -- adjust panel / summary -------------------------------------------
    ADJUST_HEIGHT = 434  # +1 row for folders/Quizlet (v3.5.8)

    def _toggle_adjust(self) -> None:
        self._adjust_open = not self._adjust_open
        if self._adjust_open:
            self._place_adjust()
            self._adjust_canvas.yview_moveto(0)
            self._adjust_canvas.xview_moveto(0)
            # Wheel scrolling while the overlay is open.
            self.bind_all("<MouseWheel>", self._adjust_wheel,
                          add="+")
            self.bind_all("<Button-4>", self._adjust_wheel,
                          add="+")
            self.bind_all("<Button-5>", self._adjust_wheel,
                          add="+")
        else:
            self._close_adjust()

    def _adjust_wheel(self, event):
        if not self._adjust_open:
            return None
        delta = getattr(event, "delta", 0)
        step = -1 if delta > 0 or getattr(event, "num", 0) == 4 \
            else 1
        if getattr(event, "state", 0) & 0x1:  # Shift: horizontal
            self._adjust_canvas.xview_scroll(step, "units")
        else:
            self._adjust_canvas.yview_scroll(step, "units")
        return "break"

    def _close_adjust(self) -> None:
        self._adjust_open = False
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            try:
                self.unbind_all(sequence)
            except Exception:
                pass
        try:
            self.adjust_panel.place_forget()
        except Exception:
            pass

    def _on_option(self, action) -> None:
        action()
        self._refresh_summary()

    def _on_tag(self) -> None:
        self._start_session("fade")
        self._refresh_summary()

    def _refresh_summary(self) -> None:
        """One quiet line: mode · tag · enabled options."""
        parts = [self._t(f"mode_{self._selected_mode()}")]
        tag = self._selected_tag()
        if tag:
            parts.append(f"#{tag}")
        for key, variable in (("shuffle", self.var_shuffle),
                              ("reverse", self.var_reverse),
                              ("type_answer", self.var_type),
                              ("reduce_motion", self.var_reduce)):
            if variable.get():
                parts.append(self._t(key))
        summary = "  ·  ".join(parts)
        self.lbl_summary.configure(
            text=summary, font=self._ui_font(summary, 11))

    def _toggle_theme(self) -> None:
        """Flip light/night instantly, persist, keep session state.
        A save failure still completes the switch, with a hint."""
        self.theme = apply_theme(
            "night" if self.theme == "light" else "light")
        self.settings["theme"] = self.theme
        saved = True
        try:
            save_settings(self.settings, self.settings_file)
        except Exception:
            saved = False
        self._rebuild_ui()
        if not saved:
            self._flash_summary(self._t("save_failed"))

    def _rebuild_ui(self) -> None:
        """Recreate every widget so stored fills pick up new tokens.

        Session, deck, mode and option variables survive; only the
        widget tree is rebuilt.  Adjust/stats/summary overlays close.
        """
        keep = {}
        for name in ("var_shuffle", "var_reverse", "var_type"):
            var = getattr(self, name, None)
            keep[name] = bool(var.get()) if var is not None else False
        stats_was_open = getattr(self, "_stats_page_window",
                                 None) is not None
        typed_text = ""
        if getattr(self, "ent_typed", None) is not None:
            try:
                typed_text = self.ent_typed.get()
            except Exception:
                typed_text = ""
        # Cancel every app-level timer first: flash/badge/MC commit/
        # typed+test advance/match restore/exam+game ticks all point
        # at widgets that are about to die (exam rescheduled below,
        # exactly once).
        self._cancel_all_afters()
        if self._active_popover is not None:
            try:
                self._active_popover.close()
            except Exception:
                pass
            self._active_popover = None
        if self._adjust_open:
            self._close_adjust()
        # Pending feedback commits were cancelled: un-latch them so
        # the round is usable again instead of stuck busy/answered.
        if self._mc_answered:
            self._mc_answered = False
            self._mc_feedback = ""
        was_typed_busy = self._typed_busy
        was_test_busy = self._test_busy
        self._typed_busy = False
        self._test_busy = False
        self.animator.cancel_all()  # springs point at dying widgets
        for child in list(self.winfo_children()):
            child.destroy()
        self._adjust_open = False
        self._stats_open = False
        self._summary_open = False
        self._typed_open = False
        self._image_popover = None
        self._tag_popover = None
        # Dialogs are children too: they die in the rebuild, so
        # drop stale references (and the Match timer) with them.
        for name in ("_match_dialog", "_decks_dialog", "_exam_dialog",
                     "_browser_dialog", "_edit_dialog",
                     "_search_dialog", "_new_card_dialog",
                     "_photo_dialog", "_stats_page_window",
                     "_test_dialog", "_blocks_dialog",
                     "_folders_dialog", "_folder_edit_dialog",
                     "_quizlet_dialog", "_shortcuts_dialog",
                     "_more_dialog",
                     "_plan_dialog", "_share_dialog",
                     "_sprint_dialog", "_notice_dialog",
                     "_cover_dialog"):
            setattr(self, name, None)
        self._match_game = None
        if self._match_after is not None:
            try:
                self._cancel_after(self._match_after)
            except Exception:
                pass
            self._match_after = None
        self._blocks_game = None
        self._sprint_game = None
        if getattr(self, "_sprint_after", None) is not None:
            try:
                self._cancel_after(self._sprint_after)
            except Exception:
                pass
            self._sprint_after = None
        if self._blocks_after is not None:
            try:
                self._cancel_after(self._blocks_after)
            except Exception:
                pass
            self._blocks_after = None
        self._card_icons = []
        self._card_photos = []
        self._card_dx = self._card_dy = 0.0
        self._card_fade = 1.0
        self._card_scale = 1.0
        self.configure(bg=COLORS["bg"])
        self._dashboard_h = 240
        self._build_ui()
        for name, value in keep.items():
            getattr(self, name).set(value)
        # Switch thumbs must match their variables immediately
        # (setting the var alone left thumbs at the old side).
        for switch, name in ((self.sw_shuffle, "var_shuffle"),
                             (self.sw_reverse, "var_reverse"),
                             (self.sw_type, "var_type")):
            switch.set(keep.get(name, False), animate=False)
        self.sw_reduce.set(self._reduce_motion, animate=False)
        self._relayout_chrome()
        self._apply_language()
        self.update_idletasks()
        self._layout_card()
        self._draw_dashboard()
        if self.typed is not None and self.practice_kind in (
                "write", "spell", "dictation"):
            # A Write/Spell round survives the rebuild: reopen the
            # typed row with the half-typed answer intact.
            self._set_typed_frame(True)
            if typed_text:
                self.ent_typed.insert(0, typed_text)
            self._refresh_typed_labels()
        elif self.test is not None and self.practice_kind == "test" \
                and self.test.current is not None \
                and self.test.current["kind"] == "written":
            # A Test written item survives the rebuild the same way.
            self._set_typed_frame(True)
            if typed_text:
                self.ent_typed.insert(0, typed_text)
            self._refresh_typed_labels()
        elif keep.get("var_type"):
            self._set_typed_frame(True)
            if typed_text:
                self.ent_typed.insert(0, typed_text)
        if self.exam is not None and not self.exam.done:
            # Exactly one exam timer chain after a rebuild.
            self._cancel_after(self._exam_after)
            self._exam_after = self._after(250, self._exam_tick)
        if was_typed_busy and self.typed is not None:
            # The advance timer was cancelled above; re-arm it so
            # the answered card is not submitted twice.
            self._typed_busy = True
            session = self.typed
            self._after(300, lambda: self._advance_typed(session))
        if was_test_busy and self.test is not None:
            self._test_busy = True
            session = self.test
            self._after(300, lambda: self._advance_test(session))
        if self.session is not None and self.session.finished \
                and self.practice_kind == "normal" \
                and not self._exam_finished:
            self._after(300, self._show_summary)
        if stats_was_open:
            # Theme rebuild destroyed the stats window with the
            # rest of the tree; reopen it in the new theme.
            self._open_stats_page()

    def _on_language(self, index: int) -> None:
        direction = 1 if index == 1 else -1
        self.language = "zh" if index == 0 else "en"
        self.settings["language"] = self.language
        saved = True
        try:
            save_settings(self.settings, self.settings_file)
        except Exception:
            saved = False
        self._apply_language("slide", direction)
        if not saved:
            self._flash_summary(self._t("save_failed"))

    def _on_mode(self, index: int) -> None:
        direction = 1 if index > self._mode_index else -1
        self._mode_index = index
        self.badge_mode.set_icon(CONTROL_ICONS[f"mode_{MODES[index]}"])
        self.badge_mode.set_active(True)
        badge = self.badge_mode
        self._after(650, lambda: badge.winfo_exists()
                    and badge.set_active(False))
        self._start_session("slide", direction)
        self._refresh_summary()

    def _on_reverse(self) -> None:
        if self.session is not None:
            self.session.reverse = bool(self.var_reverse.get())
            self.session.revealed = False
            self._show_current("flip")
            self._persist_session_resume()

    def _on_reduce_motion(self) -> None:
        self._reduce_motion = bool(self.var_reduce.get())
        self.settings["reduce_motion"] = self._reduce_motion
        self._save_settings_quiet()
        if self._reduce_motion:
            self.animator.finish_all()
            self._card_dx, self._card_scale = 0.0, 1.0
            self._set_card_fade(1.0)

    # -- deck loading ----------------------------------------------------
    def _restore_recent_or_examples(self) -> None:
        # list[str] of files only: a directory entry must never
        # trigger a recursive walk of the filesystem at startup.
        recent = [Path(p) for p in _clean_str_list(
                      self.settings.get("recent_decks", []), limit=20)
                  if Path(p).is_file()]
        if recent:
            self._load(recent)
        else:
            self._load_examples()

    def _load(self, paths: Sequence[Path]) -> None:
        count, missing = self.state.load_paths(list(paths))
        if missing:
            self._show_notice(
                self._t("title"), "\n".join(str(p) for p in missing))
        if self.state.load_warnings:
            self._flash_summary(self._t(
                "load_warning",
                files=", ".join(Path(p).name for p in
                                self.state.load_warnings[:3])))
        if self.state.deck_paths:
            self.settings["recent_decks"] = [
                str(p) for p in self.state.deck_paths]
            builtin = {str(p.resolve())
                       for p in builtin_deck_paths()}
            history = [str(p) for p in self.state.deck_paths
                       if str(Path(p).resolve()) not in builtin]
            for old in _clean_str_list(
                    self.settings.get("deck_history", [])):
                if old not in history:
                    history.append(old)
            self.settings["deck_history"] = history[:12]
            self._save_settings_quiet()
        self._refresh_tags()
        self._refresh_status()
        self._start_session("slide", 1)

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

    # -- image upload --------------------------------------------------
    def _show_image_menu(self) -> None:
        """Apple popover under 拍照/圖片: photo first, then image.

        拍照上傳 (phone photo -> card, the v2.8.0 flow) leads, then
        上傳圖片 / 多張上傳 / 貼上圖片.  Canvas-drawn squircle shell —
        the square native menu is gone for good.
        """
        if self._image_popover is not None:
            self._image_popover.close()
            return
        commands = {
            "photo_capture": self._add_photo,
            "image_upload": self._add_photo,
            "image_upload_many": self._add_photos,
            "image_paste": self._paste_image,
        }
        items = [(self._t(key), CONTROL_ICONS[key], shortcut,
                  commands[key])
                 for key, shortcut in IMAGE_MENU_ITEMS]
        self._image_popover = RoundedPopover(
            self, self.btn_image, items,
            on_close=lambda: setattr(self, "_image_popover", None),
            separator_after=(0,))
        self._image_menu = self._image_popover

    def _image_filetypes(self):
        patterns = " ".join(f"*{ext}" for ext in PHOTO_EXTENSIONS)
        return [(self._t("image"), patterns), ("All files", "*.*")]

    def _add_photo(self) -> None:
        chosen = filedialog.askopenfilename(
            title=self._t("photo_choose_title"),
            filetypes=self._image_filetypes())
        if chosen:
            self._open_image_queue([Path(chosen)])

    def _add_photos(self) -> None:
        chosen = filedialog.askopenfilenames(
            title=self._t("photo_choose_title"),
            filetypes=self._image_filetypes())
        paths = [Path(p) for p in chosen if is_photo_file(Path(p))]
        if paths:
            self._open_image_queue(paths)

    def _on_paste_key(self, _event=None):
        """Ctrl+V: paste an image, unless typing in a text field."""
        focus = self.focus_get()
        if focus is not None and focus.winfo_class() in (
                "Entry", "Text", "TEntry"):
            return None  # ordinary text paste wins inside fields
        if self._photo_dialog is not None:
            return None
        self._paste_image()
        return "break"

    def _paste_image(self) -> None:
        path = grab_clipboard_image()
        if path is None:
            key = "image_paste_empty" if PILLOW_AVAILABLE \
                else "image_paste_needs_pillow"
            self._flash_summary(self._t(key))
            return
        self._open_image_queue([path])

    def _flash_summary(self, text: str) -> None:
        """Transient message: summary line + accent pill toast.

        A token guards the timers: a newer flash cancels/replaces
        the older one, so a stale timer can never erase fresh text.
        """
        self._flash_token += 1
        token = self._flash_token
        self._cancel_after(self._flash_after)
        self.lbl_summary.configure(
            text=text, font=self._ui_font(text, 11))
        self._show_toast(text)

        def expire():
            if token != self._flash_token:
                return
            self._hide_toast()
            self._refresh_summary()
        self._flash_after = self._after(4000, expire)

    def _show_toast(self, text: str) -> None:
        toast = getattr(self, "_toast", None)
        if toast is None:
            return
        try:
            if not toast.winfo_exists():
                return
        except Exception:
            return
        self._toast_text = text
        label = text if text.startswith("✓") else f"✓ {text}"
        font = self._ui_font(label, 12, semibold=True)
        width = min(max(180, _text_width(self, label, font) + 56),
                    max(200, self.winfo_width() - 80))
        # Truncate to the pill so long paths never overflow it.
        while label and _text_width(self, label, font) > width - 48:
            label = label[:-2].rstrip() + "…"
        toast.configure(width=width, height=42)
        toast.delete("all")
        _round_rect(toast, 1, 1, width - 2, 40, 20,
                    fill=COLORS["accent"], outline="")
        toast.create_text(width / 2, 21, text=label,
                          fill=COLORS["accent_fg"], font=font)
        try:
            self.update_idletasks()
            card_bottom = (self.card_outer.winfo_rooty()
                           - self.winfo_rooty()
                           + self.card_outer.winfo_height())
            toast_y = (self.winfo_height() - 34
                       if self.card_outer.winfo_height() < 160
                       else max(80, card_bottom - 30))
        except Exception:
            toast_y = self.winfo_height() - 96
        toast.place(relx=0.5, y=toast_y, anchor="center")
        tk.Misc.lift(toast)

    def _hide_toast(self) -> None:
        toast = getattr(self, "_toast", None)
        if toast is not None:
            try:
                toast.place_forget()
            except Exception:
                pass

    def _show_notice(self, title: str, body: str) -> None:
        """Custom sheet replacing native info/warning/
        error dialogs (filedialogs stay native, per design)."""
        existing = getattr(self, "_notice_dialog", None)
        if existing is not None:
            try:
                existing.destroy()
            except Exception:
                pass
        window = tk.Toplevel(self)
        self._notice_dialog = window
        window.title(title)
        window.configure(bg=COLORS["bg"])
        width, height = 560, 420
        try:
            x = self.winfo_rootx() + max(
                0, (self.winfo_width() - width) // 2)
            y = self.winfo_rooty() + max(
                0, (self.winfo_height() - height) // 2)
            window.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            window.geometry(f"{width}x{height}")
        window.transient(self)
        sheet = RoundedPanel(window, radius=RADIUS["sheet"],
                             bg=COLORS["bg"], inset=18)
        sheet.pack(fill="both", expand=True, padx=14, pady=14)
        inner = tk.Frame(sheet.inner, bg=COLORS["panel"])
        inner.pack(fill="both", expand=True, padx=20, pady=14)
        tk.Label(inner, text=letterspace(title),
                 bg=COLORS["panel"], fg=COLORS["fg"],
                 font=(text_font_family(title, FONT_SEMIBOLD,
                                        FONT_CJK), 13,
                       "bold" if contains_cjk(title)
                       else "normal")).pack(anchor="w", pady=(4, 10))
        text = scrolledtext.ScrolledText(
            inner, wrap="word", font=self._ui_font(body, 13),
            bg=COLORS["card"], fg=COLORS["fg"], relief="flat",
            padx=14, pady=12, highlightthickness=0, bd=0,
            takefocus=0)
        text.pack(fill="both", expand=True, pady=(0, 12))
        text.insert("1.0", body)
        text.configure(state="disabled")
        text.vbar.configure(
            bg=COLORS["track"], troughcolor=COLORS["card"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, width=8)

        def close():
            if self._notice_dialog is window:
                self._notice_dialog = None
            window.destroy()
        AnimatedButton(
            inner, self.animator, text=self._t("notice_ok"),
            command=close, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=46,
            bold=True, radius=RADIUS["pill"]).pack(fill="x")
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)

    def _confirm_sheet(self, title: str, body: str,
                       on_confirm) -> None:
        """Custom confirm sheet (no native yes/no dialog)."""
        window = tk.Toplevel(self)
        window.title(title)
        window.configure(bg=COLORS["bg"])
        width, height = 520, 340
        try:
            x = self.winfo_rootx() + max(
                0, (self.winfo_width() - width) // 2)
            y = self.winfo_rooty() + max(
                0, (self.winfo_height() - height) // 2)
            window.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            window.geometry(f"{width}x{height}")
        window.transient(self)
        sheet = RoundedPanel(window, radius=RADIUS["sheet"],
                             bg=COLORS["bg"], inset=18)
        sheet.pack(fill="both", expand=True, padx=14, pady=14)
        inner = tk.Frame(sheet.inner, bg=COLORS["panel"])
        inner.pack(fill="both", expand=True, padx=20, pady=14)
        tk.Label(inner, text=letterspace(title),
                 bg=COLORS["panel"], fg=COLORS["fg"],
                 font=(text_font_family(title, FONT_SEMIBOLD,
                                        FONT_CJK), 13,
                       "bold" if contains_cjk(title)
                       else "normal")).pack(anchor="w", pady=(4, 10))
        tk.Label(inner, text=body, bg=COLORS["panel"],
                 fg=COLORS["muted"], font=self._ui_font(body, 13),
                 wraplength=420, justify="left").pack(
                     anchor="w", pady=(0, 18))
        actions = tk.Frame(inner, bg=COLORS["panel"])
        actions.pack(fill="x", side="bottom")

        def confirm():
            window.destroy()
            on_confirm()
        AnimatedButton(
            actions, self.animator,
            text=self._t("confirm_delete"), command=confirm,
            fill=COLORS["accent"], fg=COLORS["accent_fg"],
            bg=COLORS["panel"], height=46, bold=True,
            radius=RADIUS["pill"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=window.destroy, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(
                side="left", fill="x", expand=True)
        window.bind("<Escape>", lambda _e: window.destroy())
        window.protocol("WM_DELETE_WINDOW", window.destroy)

    def _open_image_queue(self, paths: Sequence[Path]) -> None:
        self._image_queue = ImageUploadQueue(paths)
        self._image_placement = 0
        current = self._image_queue.current
        if current is not None:
            self._open_photo_dialog(current)

    def _open_photo_dialog(self, image_path: Path) -> None:
        """Preview sheet: image, placement, question, answer, tags.

        In a batch the sheet shows ``第 n / 共 m 張`` and offers skip /
        cancel-all / quick-filename actions; saving advances the
        queue until every image is a card (or skipped).
        """
        queue = self._image_queue
        batch = queue is not None and queue.total > 1
        if self._photo_dialog is not None:
            self._photo_dialog.destroy()
        window = tk.Toplevel(self)
        self._photo_dialog = window
        window.title(self._t("photo_title"))
        window.configure(bg=COLORS["bg"])
        window.geometry("596x916" if batch else "596x876")
        window.minsize(480, 700)
        window.transient(self)
        page = 32
        sheet = RoundedPanel(window, radius=RADIUS["sheet"],
                             bg=COLORS["bg"], inset=18)
        sheet.pack(fill="both", expand=True, padx=14, pady=14)
        body = tk.Frame(sheet.inner, bg=COLORS["panel"])
        body.pack(fill="both", expand=True, padx=page - 18, pady=12)

        header = tk.Frame(body, bg=COLORS["panel"])
        header.pack(fill="x")
        badge = IconBadge(header, self.animator, CONTROL_ICONS["image"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        title_text = self._t("photo_title")
        tk.Label(header, text=letterspace(title_text),
                 bg=COLORS["panel"], fg=COLORS["fg"],
                 font=(text_font_family(title_text, FONT_SEMIBOLD,
                                        FONT_CJK),
                       13, "bold" if contains_cjk(title_text)
                       else "normal")).pack(side="left", pady=(5, 0))
        if batch:
            progress = self._t("image_queue",
                               current=queue.index + 1,
                               total=queue.total)
            tk.Label(header, text=progress, bg=COLORS["panel"],
                     fg=COLORS["faint"],
                     font=self._ui_font(progress, 11)).pack(
                         side="right", pady=(7, 0))

        preview = tk.Label(body, bg=COLORS["panel"], bd=0,
                           highlightthickness=0)
        preview.pack(fill="x", pady=(16, 8))
        image = load_tk_photo(image_path, 496, 210,
                              background=COLORS["panel"], radius=22)
        if image is not None:
            preview.configure(image=image)
            preview.image = image  # keep the reference alive
        else:
            preview.configure(
                text=self._t("photo_preview_unavailable"),
                fg=COLORS["muted"], font=(FONT_MEDIUM, 12), pady=42)
        target = self.state.photo_target_deck()
        target_text = self._t("photo_target", deck=target.name)
        tk.Label(body, text=target_text, bg=COLORS["panel"],
                 fg=COLORS["faint"],
                 font=self._ui_font(target_text, 11)).pack(anchor="w")

        # Placement: image as the prompt, or image as the reveal.
        placement_row = tk.Frame(body, bg=COLORS["panel"])
        placement_row.pack(fill="x", pady=(14, 0))
        placement_text = self._t("image_placement")
        tk.Label(placement_row, text=letterspace(placement_text),
                 bg=COLORS["panel"], fg=COLORS["faint"],
                 font=(text_font_family(placement_text, FONT_SEMIBOLD,
                                        FONT_CJK),
                       TYPE_SCALE["label"],
                       "bold" if contains_cjk(placement_text)
                       else "normal")).pack(side="left", pady=(9, 0))
        self._seg_placement = SegmentedControl(
            placement_row, self.animator,
            [self._t("image_in_question"), self._t("image_in_answer")],
            selected=self._image_placement,
            command=self._on_placement, width=220, bg=COLORS["panel"])
        self._seg_placement.pack(side="right")

        entries = {}
        self._photo_labels = {}
        for key in ("photo_question", "photo_answer", "photo_tags"):
            label = tk.Label(body, bg=COLORS["panel"],
                             fg=COLORS["faint"])
            label.pack(anchor="w", pady=(13, 5))
            self._photo_labels[key] = label
            entry = RoundedEntry(
                body, font=(FONT_CJK, 14), height=46,
                fill=COLORS["card"], bg=COLORS["panel"],
                radius=RADIUS["input"] + 4)
            entry.pack(fill="x")
            entries[key] = entry
        self._photo_entries = entries
        self._photo_image_path = Path(image_path)
        self._refresh_placement_labels()
        self._photo_hint = tk.Label(
            body, text="", bg=COLORS["panel"], fg=COLORS["red"],
            font=self._ui_font(self._t("photo_answer_required"), 11))
        self._photo_hint.pack(anchor="w", pady=(10, 0))

        if batch:
            quick = AnimatedButton(
                body, self.animator,
                text=self._t("image_quick_filename"),
                command=self._quick_filename_batch, height=40,
                radius=RADIUS["pill"], fill=COLORS["badge"],
                bg=COLORS["panel"], icon=CONTROL_ICONS["image_upload_many"])
            quick.pack(fill="x", pady=(4, 0))

        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(14, 0))
        if batch:
            btn_skip = AnimatedButton(
                actions, self.animator, text=self._t("image_skip"),
                command=self._skip_photo_dialog, height=48,
                radius=RADIUS["pill"], fill=COLORS["badge"],
                bg=COLORS["panel"])
            btn_skip.pack(side="left", padx=(0, 10))
            cancel_text, cancel_cmd = (self._t("image_cancel_all"),
                                       self._cancel_image_queue)
        else:
            cancel_text, cancel_cmd = (self._t("cancel"),
                                       self._cancel_image_queue)
        btn_cancel = AnimatedButton(
            actions, self.animator, text=cancel_text,
            command=cancel_cmd, height=48, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["panel"])
        btn_cancel.pack(side="left", padx=(0, 10))
        btn_save = AnimatedButton(
            actions, self.animator, text=self._t("photo_save"),
            command=self._save_photo_dialog, height=48, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"], fg=COLORS["accent_fg"],
            bg=COLORS["panel"], icon=CONTROL_ICONS["image"])
        btn_save.pack(side="left", fill="x", expand=True)
        self._photo_save_button = btn_save
        entries["photo_answer"].bind(
            "<Return>", lambda _e: self._save_photo_dialog())
        window.bind("<Escape>", lambda _e: self._cancel_image_queue())
        window.protocol("WM_DELETE_WINDOW", self._cancel_image_queue)
        entries["photo_question"].focus_set()
        window.grab_set()

    def _on_placement(self, index: int) -> None:
        self._image_placement = int(index)
        self._refresh_placement_labels()

    def _placement_name(self) -> str:
        return "answer" if self._image_placement == 1 else "question"

    def _refresh_placement_labels(self) -> None:
        """Required/optional wording follows the placement choice."""
        in_answer = self._image_placement == 1
        keys = {
            "photo_question": "photo_question_required" if in_answer
                              else "photo_question",
            "photo_answer": "photo_answer_optional" if in_answer
                            else "photo_answer",
            "photo_tags": "photo_tags",
        }
        for entry_key, string_key in keys.items():
            label = self._photo_labels.get(entry_key)
            if label is None:
                continue
            text = self._t(string_key)
            label.configure(
                text=letterspace(text),
                font=(text_font_family(text, FONT_SEMIBOLD, FONT_CJK),
                      TYPE_SCALE["label"],
                      "bold" if contains_cjk(text) else "normal"))

    def _close_photo_dialog(self) -> None:
        if self._photo_dialog is not None:
            self._photo_dialog.destroy()
            self._photo_dialog = None

    def _advance_image_queue(self) -> None:
        queue = self._image_queue
        if queue is not None and not queue.done:
            self._open_photo_dialog(queue.current)
            return
        self._finish_image_upload()

    def _skip_photo_dialog(self) -> None:
        if self._image_queue is not None:
            self._image_queue.advance()
        self._advance_image_queue()

    def _cancel_image_queue(self) -> None:
        queue = self._image_queue
        self._close_photo_dialog()
        if queue is not None and queue.saved:
            self._finish_image_upload()
        else:
            self._image_queue = None

    def _quick_filename_batch(self) -> None:
        """Save current + remaining images, filename as the answer."""
        queue = self._image_queue
        if queue is None:
            return
        items = [(path, "", filename_answer(path), (), "question")
                 for path in queue.remaining]
        try:
            deck, cards = self.state.add_image_cards(items)
        except OSError as error:
            self._photo_hint.configure(text=str(error))
            return
        queue.saved.extend(cards)
        queue.deck = deck
        queue.index = queue.total
        self._close_photo_dialog()
        self._finish_image_upload()

    def _save_photo_dialog(self) -> None:
        question = self._photo_entries["photo_question"].get().strip()
        answer = self._photo_entries["photo_answer"].get().strip()
        if self._placement_name() == "question" and not answer:
            self._photo_hint.configure(
                text=self._t("photo_answer_required"))
            self._photo_entries["photo_answer"].focus_set()
            return
        if self._placement_name() == "answer" and not question:
            self._photo_hint.configure(
                text=self._t("photo_question_required_hint"))
            self._photo_entries["photo_question"].focus_set()
            return
        tags = parse_tag_input(self._photo_entries["photo_tags"].get())
        try:
            deck, card = self.state.add_photo_card(
                self._photo_image_path, question, answer, tags,
                placement=self._placement_name())
        except OSError as error:
            self._photo_hint.configure(text=str(error))
            return
        if self._image_queue is None:
            self._image_queue = ImageUploadQueue([self._photo_image_path])
        self._image_queue.advance(card, deck)
        self._close_photo_dialog()
        self._advance_image_queue()

    def _finish_image_upload(self) -> None:
        queue = self._image_queue
        self._image_queue = None
        self._close_photo_dialog()
        if queue is None or not queue.saved:
            return
        deck = queue.deck or self.state.photo_target_deck()
        first = queue.saved[0]
        self.settings["recent_decks"] = [
            str(p) for p in self.state.deck_paths]
        self._save_settings_quiet()
        # Jump straight to the first new card: clear filters that
        # could hide it, start a fresh session, land on the image.
        self._mode_index = 0
        self.seg_mode.select(0, animate=False)
        self.badge_mode.set_icon(CONTROL_ICONS["mode_all"])
        self.var_shuffle.set(False)
        self.var_reverse.set(False)
        self._refresh_tags()
        self.cmb_tag.current(0)
        self._refresh_status()
        self._start_session("slide", 1)
        if self.session is not None:
            for index, candidate in enumerate(self.session.cards):
                if candidate.id == first.id:
                    self.session.index = index
                    self.session.revealed = False
                    break
            self._show_current("slide", 1)
            self._persist_session_resume()
        self._refresh_summary()
        if len(queue.saved) == 1:
            saved_text = f"{self._t('photo_saved')} · {deck.name}"
        else:
            saved_text = (f"{self._t('images_saved', count=len(queue.saved))}"
                          f" · {deck.name}")
        self._flash_summary(saved_text)

    def _refresh_tags(self) -> None:
        current = self._selected_tag()
        tags = list(self.state.all_tags())
        self._tag_values = [None] + tags
        self.cmb_tag.configure(
            values=[self._t("all_tags")] + [f"#{t}" for t in tags])
        self.cmb_tag.current(
            self._tag_values.index(current)
            if current in self._tag_values else 0)

    def _refresh_status(self) -> None:
        if self.state.cards:
            text = self._t("loaded", cards=len(self.state.cards),
                           files=len(self.state.deck_paths))
        else:
            text = self._t("no_deck")
        self.lbl_status.configure(
            text=text, font=self._ui_font(text, TYPE_SCALE["micro"]))

    def _selected_mode(self) -> str:
        return MODES[self._mode_index] \
            if 0 <= self._mode_index < len(MODES) else "all"

    def _practice_cards(self) -> list[Card]:
        """Current scope+tag subset driving every mode (v3.5.9)."""
        return self.state.practice_cards(
            self._selected_mode(), self._selected_tag())

    def _flash_scope_empty(self) -> None:
        mode = self._selected_mode()
        self._flash_summary(self._t(
            "starred_empty" if mode == "favorites"
            else "mistakes_empty" if mode == "mistakes"
            else "scope_empty"))

    def _start_starred(self) -> None:
        """One-tap starred-only practice (quick entry)."""
        count = len(self.state.practice_cards(
            "favorites", self._selected_tag()))
        if not count:
            self._flash_summary(self._t("starred_empty"))
            return
        self._mode_index = MODES.index("favorites")
        self.seg_mode.select(self._mode_index, animate=False)
        self.badge_mode.set_icon(CONTROL_ICONS["mode_favorites"])
        if self._adjust_open:
            self._toggle_adjust()
        self._start_session("slide", 1)
        self._refresh_summary()
        self._flash_summary(self._t(
            "starred_started", count=count))

    def _start_mistakes(self) -> None:
        """One-tap mistake-book practice (v3.6.1 quick entry).

        Selects the mistakes scope, which drives every mode like
        starred does; the normal session starts weakest-first.
        """
        count = len(self.state.practice_cards(
            "mistakes", self._selected_tag()))
        if not count:
            self._flash_summary(self._t("mistakes_empty"))
            return
        self._mode_index = MODES.index("mistakes")
        self.seg_mode.select(self._mode_index, animate=False)
        self.badge_mode.set_icon(CONTROL_ICONS["mode_mistakes"])
        if self._adjust_open:
            self._toggle_adjust()
        self._start_session("slide", 1)
        self._refresh_summary()
        self._flash_summary(self._t(
            "mistakes_started", count=count))

    def _selected_tag(self) -> Optional[str]:
        index = self.cmb_tag.current()
        if 0 <= index < len(self._tag_values):
            return self._tag_values[index]
        return None

    # -- session ---------------------------------------------------------
    def _start_session(self, transition: Optional[str] = "slide",
                       direction: int = 1,
                       _kind: str = "normal",
                       cards_override=None) -> None:
        if _kind == "normal":
            self.practice_kind = "normal"
            self.exam = None
            self.learn = None
            self._learn_question = None
            self.typed = None
            self._typed_feedback = ""
            self._typed_busy = False
            self.test = None
            self._test_feedback = ""
            self._test_busy = False
            if self._typed_open and not bool(self.var_type.get()):
                self._set_typed_frame(False)
            if self._exam_after is not None:
                try:
                    self._cancel_after(self._exam_after)
                except Exception:
                    pass
                self._exam_after = None
            if hasattr(self, "lbl_exam"):
                self.lbl_exam.configure(text="")
        self._mc_current = None
        self._mc_answered = False
        self._mc_feedback = ""
        self._mc_token += 1
        if _kind == "normal":
            self._exam_finished = False
        self._hide_summary()
        if cards_override is not None:
            self.session = self.state.start_session_cards(
                cards_override,
                reverse=bool(self.var_reverse.get()),
                type_mode=bool(self.var_type.get()))
        else:
            self.session = self.state.start_session(
                mode=self._selected_mode(),
                tag=self._selected_tag(),
                shuffle=bool(self.var_shuffle.get()),
                reverse=bool(self.var_reverse.get()),
                type_mode=bool(self.var_type.get()),
            )
        self.ent_typed.delete(0, "end")
        self._show_current(transition, direction)
        self._persist_session_resume()

    def _set_typed_frame(self, want_open: bool) -> None:
        if want_open == self._typed_open:
            if want_open:
                self.ent_typed.focus_set()
            return
        self._typed_open = want_open
        if want_open:
            self.typed_frame.configure(height=0)
            self.typed_frame.pack(fill="x", after=self.card_outer)
            self._morph_height(self.typed_frame, 50)
            self.ent_typed.focus_set()
        else:
            self._morph_height(
                self.typed_frame, 0,
                on_done=lambda: self.typed_frame.pack_forget())

    def _toggle_typed(self) -> None:
        want_open = bool(self.var_type.get())
        if self.session is not None:
            self.session.type_mode = want_open
        self._set_typed_frame(want_open)

    def _refresh_typed_labels(self) -> None:
        spell = self.practice_kind == "spell" and self.typed is not None
        dictation = self.practice_kind == "dictation" \
            and self.typed is not None
        typed_text = self._t("spell_your_answer" if spell
                             else "dictation_your_answer" if dictation
                             else "your_answer")
        self.lbl_typed.configure(
            text=typed_text,
            font=self._ui_font(typed_text, TYPE_SCALE["body"]))
        copying = self.typed is not None \
            and self.typed.phase == "copying"
        self.btn_check_typed.configure(
            text=self._t("typed_copy_check" if copying
                         else "typed_check"))

    def _set_card_text(self, chunks: list[tuple[str, Optional[str]]]) -> None:
        self.txt_card.configure(state="normal")
        for canvas, _glyph, _colour in self._card_icons:
            canvas.destroy()
        self._card_icons = []
        for widget, _image in self._card_photos:
            widget.destroy()
        self._card_photos = []
        self.txt_card.delete("1.0", "end")
        for chunk in chunks:
            text, tag = chunk[0], chunk[1]
            md_styles = chunk[2] if len(chunk) > 2 else ()
            if text.startswith("\0photo:"):
                # Embedded photo, fitted to the card width (recomputed
                # on window resize), aspect preserved, rounded corners.
                path = Path(text[len("\0photo:"):])
                max_w = max(240, self.txt_card.winfo_width() - 92)
                cap = PHOTO_ANSWER_MAX_HEIGHT if tag == "answer" \
                    else PHOTO_MAX_HEIGHT
                # Leave room for the label + question/answer text so
                # the whole card face stays visible without scrolling.
                room = self.txt_card.winfo_height() - 202
                max_h = max(140, min(cap, room)) if room > 0 else cap
                self._card_photo_width = max_w
                image = load_tk_photo(path, max_w, max_h,
                                      background=COLORS["card"])
                if image is None:
                    key = "photo_needs_pillow" \
                        if photo_decode_plan(path) == "none" \
                        else "photo_missing"
                    self.txt_card.insert(
                        "end", self._t(key, path=path.name) + "\n", "muted")
                    continue
                label = tk.Label(self.txt_card, image=image,
                                 bg=COLORS["card"], bd=0,
                                 highlightthickness=0)
                self._card_photos.append((label, image))
                self.txt_card.tag_configure("photo_center",
                                            justify="center")
                start = self.txt_card.index("end-1c")
                self.txt_card.window_create("end", window=label,
                                            align="center")
                self.txt_card.insert("end", "\n")
                self.txt_card.tag_add("photo_center", start, "end-1c")
                continue
            if text.startswith("\0icon:"):
                # Embedded glyph before a card label — same registry,
                # same stroke, optically centred on the label line.
                glyph = text[len("\0icon:"):]
                canvas = tk.Canvas(self.txt_card, width=22, height=20,
                                   bg=COLORS["card"],
                                   highlightthickness=0, bd=0)
                self._card_icons.append(
                    (canvas, glyph, self._tag_colours["label"]))
                self._draw_card_icon(canvas, glyph,
                                     self._tag_colours["label"])
                self.txt_card.window_create("end", window=canvas,
                                            align="center")
                self.txt_card.insert("end", " ")
                continue
            base_tag = tag
            if contains_cjk(text):
                tag = {None: "question_cjk", "answer": "answer_cjk",
                       "display_body": "display_body_cjk",
                       "body": "body_cjk", "hint_text": "hint_text_cjk",
                       "label": "label_cjk", "muted": "muted_cjk",
                       "good": "good_cjk",
                       "bad": "bad_cjk"}.get(tag, tag)
            tags = [tag] if tag else []
            prefix = "mda" if base_tag == "answer" else "mdq"
            for style in md_styles:
                name = f"{prefix}_{style}"
                if style == "bold" and contains_cjk(text):
                    name += "_cjk"
                tags.append(name)
            self.txt_card.insert("end", text, tuple(tags))
        self.txt_card.configure(state="disabled")
        self.txt_card.see("1.0")

    def _draw_card_icon(self, canvas, glyph: str, colour: str) -> None:
        canvas.delete("all")
        faded = lerp_color(COLORS["card"], colour, self._card_fade)
        draw_icon(canvas, glyph, 11, 10, 18, faded,
                  secondary=lerp_color(faded, COLORS["card"], 0.45))

    def _content_chunks(self, text: str, source: str,
                        tag: Optional[str]) -> list[tuple[str, Optional[str]]]:
        """Card content as chunks, photos embedded where Markdown puts
        them; surrounding text keeps its tag, photos resolve relative
        to the deck file the card came from."""
        chunks: list[tuple] = []
        for segment in flashdrill.split_image_segments(text):
            if segment[0] == "text":
                if segment[1].strip():
                    # v3.5 Markdown formatting -> styled sub-chunks.
                    for md in flashdrill.markdown_segments(
                            segment[1].strip("\n")):
                        if md["kind"] == "image":
                            path = flashdrill.resolve_image_path(
                                source, md["src"])
                            chunks.append(
                                (f"\0photo:{path}", tag) if path
                                else (f"[{md['src']}]\n", "muted"))
                        elif md["text"]:
                            chunks.append(
                                (md["text"], tag,
                                 tuple(md.get("styles") or ())))
                    chunks.append(("\n", tag))
            else:
                _kind, _alt, reference = segment
                path = flashdrill.resolve_image_path(source, reference)
                if path is None:
                    chunks.append((f"[{reference}]\n", "muted"))
                else:
                    chunks.append((f"\0photo:{path}", tag))
        if not chunks:
            chunks.append(("\n", tag))
        return chunks

    def _render_current(self) -> None:
        session = self.session
        if session is None or not self.state.cards:
            self._set_card_text([(self._t("no_deck"), "body")])
            return
        if session.finished and session.total > 0:
            summary = session.summary()
            self._set_card_text([
                ("\0icon:" + CONTROL_ICONS["session_done"], None),
                (letterspace(self._t("session_done")) + "\n\n", "label"),
                (self._t("summary",
                         reviewed=summary["reviewed"],
                         correct=summary["correct"],
                         missed=summary["missed"],
                         accuracy=f"{summary['accuracy']:.0%}",
                         best=summary["best_streak"],
                         elapsed=summary["elapsed_text"]), "display_body"),
            ])
        elif session.total == 0:
            self._set_card_text([(self._t("no_cards"), "body")])
        else:
            card = session.current
            assert card is not None
            prompt_key = "answer" if session.reverse else "question"
            chunks: list[tuple[str, Optional[str]]] = [
                ("\0icon:" + CONTROL_ICONS[prompt_key], None),
                (letterspace(self._t(prompt_key)) + "\n", "label"),
            ]
            if self.practice_kind == "learn" \
                    and self._learn_question is not None:
                level = self._learn_question["level"]
                pips = "●" * level + "○" * (
                    flashdrill.LEARN_TARGET - level)
                chunks.append((
                    self._t("learn_level", level=level,
                            target=flashdrill.LEARN_TARGET)
                    + "  " + pips + "\n", "muted"))
            if self.typed is not None and self.practice_kind in (
                    "write", "spell", "dictation"):
                chip = self._t(
                    "spell_chip" if self.practice_kind == "spell"
                    else "dictation_chip"
                    if self.practice_kind == "dictation"
                    else "write_chip")
                chunks.append((chip + "\n", "muted"))
            test_item = None
            if self.test is not None and self.practice_kind == "test":
                # While written feedback shows, the session has
                # already advanced — keep rendering the answered
                # item (the 1-card session still shows its card).
                test_item = self._test_display_item \
                    if self._test_busy and self._test_display_item \
                    else self.test.current
            if test_item is not None:
                chunks.append((
                    self._t(f"test_chip_{test_item['kind']}") + "\n",
                    "muted"))
            prompt_text = self.typed.prompt \
                if self.typed is not None \
                and self.practice_kind == "dictation" \
                else session.prompt
            chunks.extend(self._content_chunks(
                prompt_text, card.source, None))
            if test_item is not None \
                    and test_item["kind"] == "truefalse":
                chunks.append((
                    "\n" + self._t(
                        "test_statement",
                        statement=test_item["statement"]) + "\n",
                    "display_body"))
            if test_item is not None and self._test_feedback:
                kind = {"good": "good", "bad": "bad"}.get(
                    self._test_feedback_kind, "hint_text")
                chunks.append(
                    ("\n" + self._test_feedback + "\n", kind))
            if self.typed is not None and self.practice_kind == "spell":
                mask = self.typed.hint()["masked"]
                chunks.append((
                    self._t("spell_mask", mask=" ".join(mask)) + "\n",
                    "hint_text"))
            if self.typed is not None \
                    and self.practice_kind == "dictation" \
                    and self.typed.hint()["reveals"]:
                first = flashdrill.dictation_hint(
                    self.typed.expected)
                chunks.append((
                    self._t("dictation_hint_text",
                            first=first["first"],
                            characters=first["characters"]) + "\n",
                    "hint_text"))
            if self.typed is not None and self.practice_kind in (
                    "write", "spell", "dictation") \
                    and self._typed_feedback:
                kind = {"good": "good", "bad": "bad"}.get(
                    self._typed_feedback_kind, "hint_text")
                chunks.append(
                    ("\n" + self._typed_feedback + "\n", kind))
            if card.tags:
                chunks.append(("\n" + "   ".join(
                    "#" + t.upper() for t in card.tags) + "\n", "muted"))
            if flashdrill.is_leech(self.state.stats.get(card.id)):
                chunks.append((self._t("leech_badge") + "\n", "bad"))
            if session.hint_shown and not session.revealed:
                chunks.append(("\0icon:" + CONTROL_ICONS["hint"], None))
                chunks.append(
                    (letterspace(self._t("hint")) + "\n", "label"))
                chunks.append((
                    flashdrill.hint_for(card, self.language,
                                        reverse=session.reverse)
                    + "\n", "hint_text"))
            if session.revealed:
                revealed_key = "question" if session.reverse else "answer"
                chunks.append(("\n", None))
                chunks.append(
                    ("\0icon:" + CONTROL_ICONS[revealed_key], None))
                chunks.append(
                    (letterspace(self._t(revealed_key)) + "\n", "label"))
                chunks.extend(self._content_chunks(
                    session.expected, card.source, "answer"))
                if session.last_typed_correct is not None:
                    key = "correct" if session.last_typed_correct \
                        else "not_quite"
                    chunks.append(("\n" + self._t(key) + "\n",
                                   "good" if session.last_typed_correct
                                   else "bad"))
            self._set_card_text(chunks)
            if session.revealed:
                self.txt_card.see("end")
            elif session.hint_shown:
                # Scroll just enough to show the hint while keeping
                # the question on screen when it fits.
                self.txt_card.update_idletasks()
                box = self.txt_card.bbox("end-2c")
                if box is None or box[1] + box[3] > \
                        self.txt_card.winfo_height():
                    self.txt_card.yview_moveto(0.24)

    def _show_current(self, transition: Optional[str] = None,
                      direction: int = 1) -> None:
        self._refresh_mc_panel()
        self._update_progress()
        self._update_buttons()
        self._draw_dashboard()
        if self.session is None or not self.session.finished:
            self._hide_summary()
        if self._stats_open:
            self._fill_stats()
        self._transition_card(transition, self._render_current, direction)

    def _update_progress(self) -> None:
        if self.typed is not None and self.practice_kind in (
                "write", "spell", "dictation"):
            report = self.typed.report()
            self.bar.set_value(self.typed.progress)
            text = self._t(
                "spell_title" if self.practice_kind == "spell"
                else "dictation_title"
                if self.practice_kind == "dictation"
                else "write_title",
                done=report["completed"], total=report["total"])
            self.lbl_progress.configure(
                text=text, font=self._ui_font(text, 11))
            self.lbl_streak.configure(text="")
            self.lbl_accuracy.configure(
                text=f"{report['accuracy']:.0%}"
                if report["attempts"] else "")
            return
        if self.practice_kind == "test" and self.test is not None:
            self.bar.set_value(self.test.progress)
            current = min(
                self.test.answered + (0 if self._test_busy else 1),
                self.test.total)
            text = self._t(
                "test_progress", current=max(1, current),
                total=self.test.total,
                correct=self.test.correct_count)
            self.lbl_progress.configure(
                text=text, font=self._ui_font(text, 11))
            self.lbl_streak.configure(text="")
            self.lbl_accuracy.configure(
                text=f"{self.test.correct_count / self.test.answered:.0%}"
                if self.test.answered else "")
            return
        if self.practice_kind == "learn" and self.learn is not None:
            report = self.learn.report()
            self.bar.set_value(self.learn.progress)
            text = self._t("learn_title",
                           mastered=report["mastered"],
                           total=report["total"])
            self.lbl_progress.configure(
                text=text, font=self._ui_font(text, 11))
            self.lbl_streak.configure(text="")
            self.lbl_accuracy.configure(
                text=f"{report['accuracy']:.0%}"
                if report["attempts"] else "")
            return
        session = self.session
        if session is None or session.total == 0:
            self.bar.set_value(0.0)
            self.lbl_progress.configure(text="")
            self.lbl_streak.configure(text="")
            self.lbl_accuracy.configure(text="")
            self._disp_streak = self._disp_accuracy = 0.0
            return
        self.bar.set_value(session.progress)
        current = min(session.index + 1, session.total)
        progress_text = self._t("progress", current=current,
                                total=session.total)
        self.lbl_progress.configure(
            text=progress_text, font=self._ui_font(progress_text, 11))
        # Streak / accuracy numbers count smoothly to their new values.
        self.animator.animate(
            "num-streak", self._disp_streak, float(session.streak),
            NUMBER_MS, IOS_EASE, self._set_disp_streak)
        self.animator.animate(
            "num-accuracy", self._disp_accuracy, session.accuracy,
            NUMBER_MS, IOS_EASE, self._set_disp_accuracy)
        self._refresh_streak_label()

    def _set_disp_streak(self, value: float) -> None:
        self._disp_streak = value
        self._refresh_streak_label()

    def _set_disp_accuracy(self, value: float) -> None:
        self._disp_accuracy = value
        self._refresh_streak_label()

    def _refresh_streak_label(self) -> None:
        if self.session is None or self.session.total == 0:
            return
        self.lbl_streak.configure(text=str(round(self._disp_streak)))
        self.lbl_accuracy.configure(text=f"{self._disp_accuracy:.0%}")

    def _update_buttons(self) -> None:
        session = self.session
        active = session is not None and not session.finished \
            and not self._exam_finished
        self.btn_reveal.configure(
            state="normal" if active and not session.revealed else "disabled")
        self.btn_reveal.set_icon(
            CONTROL_ICONS["reveal_done"]
            if active and session.revealed else CONTROL_ICONS["reveal"])
        self.btn_hint.configure(
            state="normal" if active and not session.revealed
            and not session.hint_shown else "disabled")
        self.btn_next.configure(
            state="normal" if active else "disabled")
        grade_state = ("normal" if active and session.revealed
                       else "disabled")
        for btn in self.grade_buttons:
            btn.configure(state=grade_state)
        if hasattr(self, "_grade_row"):
            if active and session.revealed:
                if not self._grade_row.winfo_ismapped():
                    self._grade_row.pack(fill="x",
                                         after=self._hint_row)
            else:
                self._grade_row.pack_forget()
        card = session.current if session is not None else None
        fav = bool(card is not None and self.state.is_favorite(card))
        self.btn_favorite.configure(
            state="normal" if card is not None else "disabled",
            text=self._t("favorited" if fav else "favorite"))
        self.btn_favorite.set_icon(
            CONTROL_ICONS["favorited" if fav else "favorite"],
            pulse=False)
        self.btn_undo.configure(
            state="normal" if session is not None and session.can_undo
            and self.practice_kind == "normal"
            and self.exam is None and not self._exam_finished
            else "disabled")
        if hasattr(self, "btn_speak_q"):
            self.btn_speak_q.configure(
                state="normal" if active else "disabled")
            self.btn_speak_a.configure(
                state="normal" if active and session.revealed
                else "disabled")
            if self.practice_kind in ("mc", "exam", "learn") \
                    and self._mc_current is not None:
                # Options are the answer path; reveal/grades would
                # let a pick be gamed after seeing the answer.
                self.btn_reveal.configure(state="disabled")
                for btn in self.grade_buttons:
                    btn.configure(state="disabled")
            if self.practice_kind in ("learn", "test"):
                # Options/typing are the answer path: no hint/skip/
                # reveal bypass (reveal+grades hidden by MC panel).
                self.btn_reveal.configure(state="disabled")
                for btn in self.grade_buttons:
                    btn.configure(state="disabled")
                self.btn_hint.configure(state="disabled")
                self.btn_next.configure(state="disabled")
                self.btn_speak_a.configure(state="disabled")
            if self.typed is not None and self.practice_kind in (
                    "write", "spell", "dictation"):
                # Typing is the answer path: no reveal/grade/skip
                # bypass.  Spell reuses speak-answer as replay;
                # Dictation: speak-question = replay, speak-answer
                # = slow replay, hint = first-letter hint.
                self.btn_reveal.configure(state="disabled")
                for btn in self.grade_buttons:
                    btn.configure(state="disabled")
                self.btn_next.configure(state="disabled")
                if self.practice_kind == "dictation":
                    self.btn_hint.configure(
                        state="normal" if active else "disabled",
                        text=self._t("dictation_hint_btn"))
                    self.btn_speak_q.configure(
                        state="normal" if active else "disabled",
                        text=self._t("dictation_replay"))
                    self.btn_speak_a.configure(
                        state="normal" if active else "disabled",
                        text=self._t("dictation_slow"))
                elif self.practice_kind == "spell":
                    self.btn_hint.configure(state="disabled")
                    self.btn_speak_a.configure(
                        state="normal" if active else "disabled",
                        text=self._t("spell_replay"))
                else:
                    self.btn_hint.configure(state="disabled")
                    self.btn_speak_a.configure(state="disabled")
            elif hasattr(self, "btn_speak_a"):
                self.btn_hint.configure(text="")
                self.btn_speak_q.configure(text="")
                self.btn_speak_a.configure(text="")

    def _typing(self, event) -> bool:
        widget = getattr(event, "widget", None)
        if widget is getattr(self, "txt_card", None):
            return False  # card focus must not eat Space / 1-4
        return isinstance(widget, (tk.Entry, tk.Text))

    def _on_space(self, event) -> None:
        # Keyboard equivalent of the Show-answer button (reveal
        # only, never hide); card clicks do nothing (v3.4.3).
        if self._typing(event):
            return
        if self.practice_kind in ("mc", "exam", "learn") \
                and self._mc_current is not None:
            return
        if self.practice_kind in ("write", "spell", "dictation", "test"):
            return
        self._reveal()

    def _on_grade_key(self, event, grade: int) -> None:
        if not self._typing(event):
            self._grade(grade)

    def _reveal(self) -> None:
        # Only the Show-answer button reveals, and never while
        # typing/options are the answer path (Write/Spell/MC/
        # exam/Learn) — that would bypass the round.
        if self.practice_kind in ("write", "spell", "dictation", "test"):
            return
        if self.practice_kind in ("mc", "exam", "learn") \
                and self._mc_current is not None:
            return
        if self._exam_finished or self.session is None \
                or self.session.finished or self.session.revealed:
            return  # repeat reveal is a no-op, not a re-flip
        if self.exam is not None and self.exam.expired:
            self._finish_exam(time_up=True)
            return
        if self.session.reveal():
            self._show_current("flip")

    def _show_hint(self) -> None:
        if self.practice_kind == "dictation" \
                and self.typed is not None:
            self.typed.request_hint()
            self._show_current("fade")
            self.ent_typed.focus_set()
            return
        if self.practice_kind in ("learn", "write", "spell", "dictation", "test"):
            return
        if self._exam_finished or self.session is None \
                or self.session.finished or self.session.revealed \
                or self.session.hint_shown:
            return  # repeat hint is a no-op
        self.session.show_hint(self.language)
        self._show_current("fade")

    def _next_card(self) -> None:
        """下一題: skip without grading (no stats recorded)."""
        if self.practice_kind in ("learn", "write", "spell", "dictation", "test"):
            return  # adaptive/typed/test rounds: no skipping
        if self._exam_finished:
            return
        if self.session is not None and self.session.skip():
            self.ent_typed.delete(0, "end")
            self._hide_summary()
            self._show_current("slide", 1)
            self._persist_session_resume()
            if self.session.finished:
                if self.exam is not None:
                    self._finish_exam()
                else:
                    delay = 0 if self._reduce_motion else SLIDE_MS + 60
                    self._after(delay, self._show_summary)

    def _on_next_key(self, event):
        # Plain N / Right only; Ctrl+N stays 新增卡 (bind_all above).
        if self._typing(event) or event.state & 0x4:
            return None
        self._next_card()
        return "break"

    def _on_hint_key(self, event):
        if self._typing(event) or event.state & 0x4:
            return None
        self._show_hint()
        return "break"


    # -- v3.6.2 keyboard shortcuts + ? sheet ---------------------------
    def _on_shortcut_key(self, event):
        """Resolve every key through the core mapping.

        Plain keys pause while typing (a Dictation answer may
        contain any letter) and while a sheet/dialog owns focus;
        Ctrl combos, Escape and the ? sheet still work.  Card
        clicks stay inert — Space here is the Show-answer
        button's keyboard twin, nothing more.
        """
        widget = getattr(event, "widget", None)
        try:
            top = widget.winfo_toplevel() if widget is not None \
                else self
        except Exception:
            top = self
        state = getattr(event, "state", 0) or 0
        ctrl = bool(state & 0x4)
        popover = getattr(self, "_active_popover", None)
        if popover is not None and not popover._closed and not ctrl:
            # Menu open: plain keys (Space/1-4/letters) belong to
            # it; its own Up/Down/Return/Escape bindings handle
            # navigation, nothing leaks to grade/reveal below.
            return "break"
        alt = bool(state & 0x8)
        shift = bool(state & 0x1)
        key = getattr(event, "char", "") or ""
        if not key or ord(key[0]) < 32:
            key = getattr(event, "keysym", "") or ""
        if key == "space":
            key = " "
        options = bool(self._mc_current is not None
                       and getattr(self, "mc_frame", None) is not None
                       and self.mc_frame.winfo_ismapped())
        action = flashdrill.shortcut_action(
            key, ctrl=ctrl, shift=shift, alt=alt,
            typing=self._typing(event), options_visible=options)
        if action is None:
            # Legacy U = undo (kept from before the mapping).
            if (not ctrl and not self._typing(event)
                    and key.lower() == "u" and top is self):
                self._undo_grade()
                return "break"
            return None
        if top is not self:
            # A sheet/dialog owns the keyboard; only the stats
            # page (a reading surface) takes a few global keys.
            if top is getattr(self, "_stats_page_window", None) \
                    and action in ("close", "stats", "theme",
                                   "language", "shortcuts"):
                pass
            else:
                return None
        return self._dispatch_shortcut(action, event)

    def _dispatch_shortcut(self, action: str, event=None):
        if action.startswith("grade_"):
            self._grade(int(action[-1]))
        elif action.startswith("option_"):
            self._answer_mc(int(action[-1]))
        elif action == "shortcuts":
            self._open_shortcuts()
        elif action == "reveal":
            self._on_space(event)
        elif action == "next":
            self._next_card()
        elif action == "hint":
            self._show_hint()
        elif action == "favorite":
            self._toggle_favorite()
        elif action == "read_aloud":
            if self.practice_kind in ("spell", "dictation"):
                self._speak("question"
                            if self.practice_kind == "dictation"
                            else "answer")
            elif self.session is not None \
                    and self.session.revealed:
                self._speak("answer")
            else:
                self._speak("question")
        elif action == "read_slow":
            if self.practice_kind == "dictation":
                self._speak("answer")  # slow replay button twin
            elif self.practice_kind == "spell":
                self._speak_typed_answer(
                    rate=flashdrill.DICTATION_SLOW_RATE)
            else:
                self._speak("answer")
        elif action in ("scope_prev", "scope_next"):
            delta = -1 if action == "scope_prev" else 1
            index = (self._mode_index + delta) % len(MODES)
            self.seg_mode.select(index, animate=False)
            self._on_mode(index)
        elif action == "mistakes":
            self._start_mistakes()
        elif action == "starred":
            self._start_starred()
        elif action == "learn":
            self._toggle_learn()
        elif action in ("write", "spell", "dictation"):
            self._toggle_typed_mode(action)
        elif action == "choice":
            self._toggle_multiple_choice()
        elif action == "test":
            self._open_test_dialog()
        elif action == "exam":
            self._open_exam_dialog()
        elif action == "match":
            self._open_match()
        elif action == "blocks":
            self._open_blocks()
        elif action == "sprint":
            self._open_sprint()
        elif action == "today":
            self._start_today()
        elif action == "stats":
            if getattr(self, "_stats_page_window", None) is not None:
                try:
                    self._stats_page_window.destroy()
                except Exception:
                    pass
                self._stats_page_window = None
            else:
                self._open_stats_page()
        elif action == "search":
            self._open_search()
        elif action == "theme":
            self._toggle_theme()
        elif action == "language":
            self._on_language(1 if self.language == "zh" else 0)
        elif action == "undo":
            if event is not None:
                return self._on_undo_key(event)
            self._undo_grade()
        elif action == "new_card":
            self._open_new_card()
        elif action == "close":
            if getattr(self, "_shortcuts_dialog", None) is not None:
                self._close_shortcuts()
            elif getattr(self, "_stats_page_window",
                         None) is not None:
                try:
                    self._stats_page_window.destroy()
                except Exception:
                    pass
                self._stats_page_window = None
            elif self._adjust_open:
                self._toggle_adjust()
            else:
                return None
        else:
            return None
        return "break"

    def _open_shortcuts(self) -> None:
        """Custom ? sheet (never a native menu): every shortcut
        from the core list, bilingual, scrollable, Esc closes."""
        existing = getattr(self, "_shortcuts_dialog", None)
        if existing is not None:
            try:
                existing.lift()
                return
            except Exception:
                self._shortcuts_dialog = None
        window, body, header = self._sheet_dialog(
            "shortcuts_title", "640x760")
        self._shortcuts_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["shortcuts"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        hint = self._t("shortcuts_hint")
        tk.Label(body, text=hint, bg=COLORS["panel"],
                 fg=COLORS["muted"], font=self._ui_font(hint, 12),
                 wraplength=520, justify="left").pack(
                     anchor="w", pady=(14, 8))
        canvas = tk.Canvas(body, bg=COLORS["panel"],
                           highlightthickness=0, bd=0, takefocus=1)
        canvas.pack(fill="both", expand=True)
        rows = tk.Frame(canvas, bg=COLORS["panel"])
        rows_id = canvas.create_window((0, 0), window=rows,
                                       anchor="nw")
        for action, keys in flashdrill.KEYBOARD_SHORTCUTS:
            row = tk.Frame(rows, bg=COLORS["panel"])
            row.pack(fill="x", pady=3)
            key_label = tk.Label(
                row, text=f"  {keys}  ", bg=COLORS["badge"],
                fg=COLORS["fg"], font=(FONT_SEMIBOLD, 12),
                padx=10, pady=5)
            key_label.pack(side="left")
            text = self._t(f"shortcut_{action}")
            tk.Label(row, text=text, bg=COLORS["panel"],
                     fg=COLORS["fg"],
                     font=self._ui_font(text, 13)).pack(
                         side="left", padx=(14, 0))

        def _layout(_event=None):
            canvas.itemconfigure(rows_id, width=canvas.winfo_width())
            canvas.configure(scrollregion=canvas.bbox("all"))
        rows.bind("<Configure>", _layout)
        canvas.bind("<Configure>", _layout)
        window.bind("<MouseWheel>", lambda e: canvas.yview_scroll(
            -1 if e.delta > 0 else 1, "units"))
        window.bind("<Button-4>",
                    lambda _e: canvas.yview_scroll(-1, "units"))
        window.bind("<Button-5>",
                    lambda _e: canvas.yview_scroll(1, "units"))
        window.bind("<Prior>",
                    lambda _e: canvas.yview_scroll(-1, "pages"))
        window.bind("<Next>",
                    lambda _e: canvas.yview_scroll(1, "pages"))
        close_btn = AnimatedButton(
            body, self.animator, text=self._t("cancel"),
            command=self._close_shortcuts, height=44, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"])
        close_btn.pack(fill="x", pady=(12, 0))
        window.bind("<Escape>", lambda _e: self._close_shortcuts())
        window.protocol("WM_DELETE_WINDOW", self._close_shortcuts)
        window.bind("<Destroy>", lambda _e: setattr(
            self, "_shortcuts_dialog", None)
            if getattr(self, "_shortcuts_dialog", None) is window
            else None)
        canvas.focus_set()

    def _close_shortcuts(self) -> None:
        window = getattr(self, "_shortcuts_dialog", None)
        self._shortcuts_dialog = None
        if window is not None:
            try:
                window.destroy()
            except Exception:
                pass

    # -- v3.7.4 More (⋯) overflow sheet -------------------------------
    def _open_more(self) -> None:
        """Custom grouped sheet behind the toolbar More (⋯) pill.

        Everything that left the slim toolbar lives here, grouped
        as deck management / import & export / tools, in the same
        sheet style as the shortcuts sheet (never a native menu).
        Every row calls the exact callback its old toolbar or
        adjust-panel button called; the sheet closes first so the
        target sheet/panel never opens underneath it.
        """
        existing = getattr(self, "_more_dialog", None)
        if existing is not None:
            try:
                existing.lift()
                return
            except Exception:
                self._more_dialog = None
        window, body, header = self._sheet_dialog("more", "560x720")
        self._more_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["more"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        groups = (
            ("decks_title", (
                ("decks", "decks", self._open_decks),
                ("search", "search", self._open_search),
                ("folders", "folders", self._open_folders),
            )),
            ("more_group_import_export", (
                ("import_deck", "import_deck", self._open_files),
                ("image", "image", self._show_image_menu),
                ("more_open_folder", "folder_open",
                 self._open_folder),
                ("load_examples", "load_examples",
                 self._load_examples),
                ("import_csv", "import_csv", self._import_csv),
                ("import_quizlet", "import_quizlet",
                 self._open_quizlet_import),
                ("more_export_csv", "export_csv",
                 lambda: self._export("csv")),
                ("more_export_anki", "export_anki",
                 lambda: self._export("anki")),
            )),
            ("more_group_tools", (
                ("more_start", "start",
                 lambda: self._start_session("slide", 1)),
                ("adjust", "adjust", self._toggle_adjust),
                ("stats", "stats", self._open_stats_page),
                ("check", "check", self._show_check),
                ("shortcuts_title", "shortcuts",
                 self._open_shortcuts),
            )),
        )
        self._more_buttons = []
        for group_key, items in groups:
            title = self._t(group_key)
            tk.Label(
                body, text=letterspace(title), bg=COLORS["panel"],
                fg=COLORS["muted"],
                font=(text_font_family(title, FONT_SEMIBOLD,
                                       FONT_CJK),
                      TYPE_SCALE["label"],
                      "bold" if contains_cjk(title)
                      else "normal")).pack(anchor="w",
                                           pady=(18, 8))
            # A real menu: one grouped rounded card, full-width
            # rows (icon + label + chevron), like iOS Settings.
            card = RoundedPanel(body, radius=20,
                                bg=COLORS["panel"], inset=6)
            card.pack(fill="x")
            for label_key, icon_key, command in items:
                def run(cmd=command):
                    self._close_more()
                    cmd()
                btn = AnimatedButton(
                    card.inner, self.animator,
                    text=self._t(label_key), command=run,
                    height=50, radius=14, align="left",
                    chevron=True, font_size=12,
                    fill=COLORS["card"], bg=COLORS["panel"],
                    icon=CONTROL_ICONS.get(icon_key, icon_key),
                    chip_color=MORE_CHIP_COLORS.get(icon_key))
                btn.pack(fill="x", pady=2)
                self._more_buttons.append((label_key, btn))
        close_btn = AnimatedButton(
            body, self.animator, text=self._t("cancel"),
            command=self._close_more, height=44, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"])
        close_btn.pack(fill="x", side="bottom", pady=(16, 0))
        window.bind("<Escape>", lambda _e: self._close_more())
        window.protocol("WM_DELETE_WINDOW", self._close_more)
        window.bind("<Destroy>", lambda _e: setattr(
            self, "_more_dialog", None)
            if getattr(self, "_more_dialog", None) is window
            else None)
        if self._more_buttons:
            self._more_buttons[0][1].focus_set()

    def _close_more(self) -> None:
        window = getattr(self, "_more_dialog", None)
        self._more_dialog = None
        if window is not None:
            try:
                window.destroy()
            except Exception:
                pass

    def _check_typed(self) -> None:
        if self.practice_kind in ("write", "spell", "dictation") \
                and self.typed is not None:
            self._submit_typed()
            return
        if self.practice_kind == "test" and self.test is not None:
            self._submit_test_written()
            return
        if self.practice_kind in ("learn", "mc", "exam"):
            return
        if self._exam_finished or self.session is None \
                or self.session.finished or self.session.revealed:
            return
        if not self.ent_typed.get().strip():
            self._flash_summary(self._t("typed_empty"))
            self.ent_typed.focus_set()
            return
        self.session.check_typed(self.ent_typed.get())
        self._show_current("flip")

    def _grade(self, grade: int) -> None:
        if self.session is None or self.practice_kind in (
                "learn", "write", "spell", "dictation", "test", "mc"):
            return
        if self._exam_finished:
            return
        if self.exam is not None and self.exam.expired:
            self._finish_exam(time_up=True)
            return
        card = self.session.current
        try:
            record = self.session.grade(grade)  # saves via callback
        except Exception:
            # Rolled back in the controller: still revealed, retry
            # grades exactly once.
            self._flash_summary(self._t("save_failed"))
            self._update_buttons()
            return
        if record is None:
            return
        if self.exam is not None and card is not None:
            self.exam.answer(card, grade >= 3)
        self.ent_typed.delete(0, "end")
        self._show_current("slide", 1)
        self._persist_session_resume()
        goal = flashdrill.daily_goal_progress(
            self.state.daily, self.daily_goal)
        if goal["reached"] and goal["today"] == goal["goal"]:
            self._flash_summary(self._t(
                "goal_reached", today=goal["today"], goal=goal["goal"]))
        if self.session.finished:
            if self.exam is not None:
                self._finish_exam()
            else:
                delay = 0 if self._reduce_motion else SLIDE_MS + 60
                self._after(delay, self._show_summary)

    # -- v3.4.0: TTS / multiple choice / exam / decks / backup --------
    def _speak(self, which: str) -> None:
        if self.practice_kind == "dictation" \
                and self.typed is not None:
            # speak-question button = replay, speak-answer = slow.
            self._speak_typed_answer(
                rate=flashdrill.DICTATION_SLOW_RATE
                if which == "answer"
                else flashdrill.DICTATION_NORMAL_RATE)
            return
        if self.practice_kind == "spell" and self.typed is not None \
                and which == "answer":
            self._speak_typed_answer()
            return
        session = self.session
        if session is None or session.finished:
            return
        text = session.prompt if which == "question" else session.expected
        if not flashdrill.speech_text(text):
            self._flash_summary(self._t("tts_empty"))
            return
        if not speak_text(text):
            self._flash_summary(self._t("tts_unavailable"))

    def _toggle_multiple_choice(self) -> None:
        if self.practice_kind == "mc":
            self._start_session("fade")
            return
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        if len(self.state.cards) < 2:
            self._flash_summary(self._t("mc_unavailable"))
            return
        # Pseudo-MC guard: without at least two distinct option
        # texts for the first card, do not enter the mode at all.
        first = self._practice_cards()[0]
        probe = flashdrill.make_multiple_choice(
            first, self.state.cards,
            reverse=bool(self.var_reverse.get()),
            rng=random.Random())
        if not probe or len(probe.get("options") or []) < 2:
            self._flash_summary(self._t("mc_unavailable"))
            return
        self._exam_finished = False
        self.practice_kind = "mc"
        self.exam = None
        self.learn = None
        self._learn_question = None
        self.typed = None
        self.test = None
        self._test_busy = False
        if self._typed_open and not bool(self.var_type.get()):
            self._set_typed_frame(False)
        if self._adjust_open:
            self._toggle_adjust()  # give the card its height back
        self._start_session("fade", _kind="mc")
        if self._mc_current is None and self.session is not None \
                and not self.session.finished:
            # Options vanished: fall back to a normal session
            # instead of stranding the user in a fake MC mode.
            self._flash_summary(self._t("mc_unavailable"))
            self._start_session("fade")

    def _refresh_mc_panel(self) -> None:
        frame = getattr(self, "mc_frame", None)
        if frame is None:
            return
        session = self.session
        card = session.current if session is not None else None
        if self.practice_kind in ("write", "spell", "dictation") \
                and self.typed is not None and card is not None:
            # Typed panel is the answer path; hide reveal/grades
            # and give the height back to the card (as for MC).
            frame.pack_forget()
            self._mc_current = None
            self._set_option_actions(True)
            self._relayout_chrome(options=False)
            return
        if self.practice_kind == "test" and self.test is not None \
                and card is not None:
            # Test reuses the MC panel for choice/true-false/
            # matching; written items use the typed row instead.
            item = self._test_display_item \
                if self._test_busy and self._test_display_item \
                else self.test.current
            if item is None or item["kind"] == "written":
                frame.pack_forget()
                self._mc_current = None
                self._set_option_actions(True)
                return
            if item["kind"] == "truefalse":
                options = [self._t("test_true"),
                           self._t("test_false")]
            else:
                options = list(item["options"])
            self._mc_current = {
                "card_id": card.id, "options": options,
                "correct_index": item["correct_index"],
                "correct": options[item["correct_index"]]
                if item["kind"] == "truefalse" else item["correct"]}
        elif self.practice_kind not in ("mc", "exam", "learn") \
                or card is None:
            frame.pack_forget()
            if card is None:
                self._mc_current = None
            self._set_option_actions(False)
            self._relayout_chrome(options=False)
            return
        elif self.practice_kind == "learn":
            if self._learn_question is None:
                frame.pack_forget()
                self._set_option_actions(False)
                self._relayout_chrome(options=False)
                return
            self._mc_current = {
                "card_id": card.id,
                "options": self._learn_question["options"],
                "correct_index": self._learn_question["correct_index"],
                "correct": self._learn_question["correct"]}
        elif self._mc_current is None or \
                self._mc_current.get("card_id") != card.id:
            built = flashdrill.make_multiple_choice(
                card, self.state.cards, reverse=session.reverse,
                rng=random.Random())
            self._mc_current = ({"card_id": card.id, **built}
                                if built else None)
            self._mc_answered = False
            self._mc_token += 1
            if built is None or len(built.get("options") or []) < 2:
                self._mc_current = None
                frame.pack_forget()
                self._set_option_actions(False)
                self._relayout_chrome(options=False)
                return
        options = self._mc_current["options"]
        if len(options) < 2 or not (
                0 <= self._mc_current.get("correct_index", -1)
                < len(options)):
            # Invalid/pseudo options never render as a question.
            self._mc_current = None
            frame.pack_forget()
            self._set_option_actions(False)
            self._relayout_chrome(options=False)
            return
        if self._mc_feedback:
            title = self._mc_feedback
        elif self.practice_kind == "test" and self.test is not None \
                and self.test.current is not None:
            title = self._t(
                f"test_chip_{self.test.current['kind']}")
        elif self.practice_kind == "learn" and self.learn is not None:
            key = ("learn_reverse_title"
                   if self._learn_question["reverse"] else "learn_title")
            title = self._t(key, mastered=self.learn.mastered_count,
                            total=self.learn.total)
        else:
            title = self._t("mc_title")
        self.lbl_mc.configure(text=title, font=self._ui_font(title, 11))
        avail = max(320, self.winfo_width() - 2 * SPACE["page"] - 80)
        # Long options: cap each row by window height and truncate
        # with an ellipsis instead of eating the whole card.
        win_h = self.winfo_height() or 1000
        max_row = 46 if win_h < 800 else 62 if win_h < 940 else 84
        for i, btn in enumerate(self.mc_buttons):
            if i < len(options):
                text = options[i].replace("\n", " ")
                lines = max(1, -(-_text_width(self, text, btn._font)
                                   // avail))
                max_lines = max(1, (max_row - 24) // 22)
                if lines > max_lines:
                    budget = avail * max_lines
                    while text and _text_width(
                            self, text + "…", btn._font) > budget:
                        text = text[:-8].rstrip()
                    text = text + "…"
                    lines = max_lines
                badge = ("✓✗"[i] if self.practice_kind == "test"
                         and self.test is not None
                         and self.test.current is not None
                         and self.test.current["kind"] == "truefalse"
                         and i < 2 else "ABCD"[i])
                btn.configure(text=text, badge=badge,
                              height=min(max_row,
                                         max(44, lines * 22 + 24)),
                              state="disabled" if self._mc_answered
                              else "normal")
                if not self._mc_answered:
                    btn.fill = COLORS["panel"]
                    btn.fg = COLORS["fg"]
                    btn._draw()
            else:
                btn.configure(text="", state="disabled", height=1)
        self._set_option_actions(True)
        self._relayout_chrome(options=True)
        if not frame.winfo_ismapped():
            frame.pack(fill="x", padx=SPACE["page"],
                       before=self.actions_frame)

    def _set_option_actions(self, options_shown: bool) -> None:
        """MC/exam/Learn: reveal + grade rows are disabled while
        options are the answer path, so hide them and give the
        height back to the card (it collapsed to ~11 px at the
        default window size).  Hint/next/speak stay."""
        if not hasattr(self, "_grade_row"):
            return
        if options_shown:
            self.btn_reveal.pack_forget()
            self._grade_row.pack_forget()
        else:
            if not self.btn_reveal.winfo_ismapped():
                self.btn_reveal.pack(fill="x", pady=(0, 10),
                                     before=self._hint_row)
            if (self.session is not None
                    and self.session.revealed
                    and not self._grade_row.winfo_ismapped()):
                self._grade_row.pack(fill="x", after=self._hint_row)

    def _answer_mc(self, index: int) -> None:
        session = self.session
        if session is None or self._mc_current is None \
                or self._mc_answered or self._exam_finished:
            return
        if self.exam is not None and self.exam.expired:
            self._finish_exam(time_up=True)
            return
        card = session.current
        if card is None or not (0 <= index
                                < len(self._mc_current["options"])):
            return
        correct = index == self._mc_current["correct_index"]
        self._mc_answered = True
        self._mc_feedback = self._t("mc_correct") if correct else \
            self._t("mc_wrong", answer=self._mc_current["correct"][:60])
        for i, btn in enumerate(self.mc_buttons):
            if i == self._mc_current["correct_index"]:
                btn.fill, btn.fg = COLORS["green"], "#ffffff"
            elif i == index:
                btn.fill, btn.fg = COLORS["red"], "#ffffff"
            btn.configure(state="disabled")
            btn._draw()
        self.lbl_mc.configure(
            text=self._mc_feedback,
            font=self._ui_font(self._mc_feedback, 12, semibold=True))
        delay = 250 if self._reduce_motion else 950
        token = self._mc_token
        kind = self.practice_kind
        exam, learn, test = self.exam, self.learn, self.test
        self._after(delay, lambda: self._commit_mc(
            card, correct, index, session=session, token=token,
            kind=kind, exam=exam, learn=learn, test=test))

    def _commit_mc(self, card, correct: bool,
                   index: int = -1, session=None, token=None,
                   kind=None, exam=None, learn=None,
                   test=None) -> None:
        # Session guard: a timer from a previous session/mode must
        # never grade the new session's card (even the same card).
        if session is not None and self.session is not session:
            return
        if token is not None and token != self._mc_token:
            return
        if kind is not None and kind != self.practice_kind:
            return
        if exam is not None and self.exam is not exam:
            return
        if learn is not None and self.learn is not learn:
            return
        if test is not None and self.test is not test:
            return
        session = self.session
        if session is None or session.current is not card:
            return
        if self.practice_kind not in ("mc", "exam", "learn", "test"):
            return  # switched away during the feedback delay
        if self.practice_kind == "test" and self.test is not None:
            self._commit_test_choice(card, index)
            return
        if self.practice_kind == "learn" and self.learn is not None:
            self._commit_learn(card, correct)
            return
        try:
            session.answer_multiple_choice(correct)
        except Exception:
            # Rolled back: let the user pick again, grade once.
            self._mc_answered = False
            self._mc_feedback = ""
            self._flash_summary(self._t("save_failed"))
            self._refresh_mc_panel()
            self._update_buttons()
            return
        if self.exam is not None:
            self.exam.answer(card, correct)
        self._mc_current = None
        self._mc_answered = False
        self._mc_token += 1
        self._show_current("slide", 1)
        if session.finished:
            if self.exam is not None:
                self._finish_exam()
            else:
                delay = 0 if self._reduce_motion else SLIDE_MS + 60
                self._after(delay, self._show_summary)

    # -- v3.5.5: adaptive Learn mode ------------------------------------
    def _toggle_learn(self) -> None:
        if self.practice_kind == "learn":
            self._start_session("fade")
            return
        self._start_learn()

    def _start_learn(self) -> None:
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        round_cards = flashdrill.learn_queue(
            self._practice_cards(), self.state.stats)
        session = flashdrill.LearnSession(
            round_cards, pool=self.state.cards)
        question = session.question(random.Random())
        if not round_cards or question is None \
                or len(question.get("options") or []) < 2:
            self._flash_summary(self._t("learn_unavailable"))
            return
        if self._adjust_open:
            self._toggle_adjust()  # give the card its height back
        if self._typed_open:
            self.var_type.set(False)
            self._toggle_typed()
        self._exam_finished = False
        self.practice_kind = "learn"
        self.typed = None
        self.test = None
        self._test_busy = False
        self.exam = None
        if self._exam_after is not None:
            try:
                self._cancel_after(self._exam_after)
            except Exception:
                pass
            self._exam_after = None
        self.lbl_exam.configure(text="")
        self.learn = session
        self._learn_question = question
        self._mc_current = None
        self._mc_answered = False
        self._mc_feedback = ""
        self._hide_summary()
        self._clear_session_resume()
        self._show_learn_card("fade")

    def _show_learn_card(self, transition: str = "slide") -> None:
        """Display the Learn engine's current card via a 1-card
        session (reverse at level 1+), options in the MC panel."""
        assert self.learn is not None and self._learn_question is not None
        card = self.learn.current
        assert card is not None
        self.session = SessionController(
            [card], self.state.stats,
            reverse=self._learn_question["reverse"],
            on_grade=lambda *_: self.state.save_stats(),
            daily=self.state.daily)
        self.ent_typed.delete(0, "end")
        self._show_current(transition, 1)

    def _commit_learn(self, card, correct: bool) -> None:
        assert self.learn is not None
        event = self.learn.answer(correct)
        self._mc_current = None
        self._mc_answered = False
        self._mc_feedback = ""
        if event is not None and event["grade"]:
            # SM-2 + daily exactly once per mastered card.
            record = self.state.stats.setdefault(card.id, {
                "right": 0, "wrong": 0, "ease": flashdrill.DEFAULT_EASE,
                "interval": 0, "reps": 0, "due": None,
                "last_reviewed": None})
            record["question"], record["answer"] = \
                card.question, card.answer
            flashdrill.sm2_update(record, event["grade"])
            flashdrill.record_review_day(
                self.state.daily, event["grade"])
            self._save_stats_quiet()
            goal = flashdrill.daily_goal_progress(
                self.state.daily, self.daily_goal)
            if goal["reached"] and goal["today"] == goal["goal"]:
                self._flash_summary(self._t(
                    "goal_reached", today=goal["today"],
                    goal=goal["goal"]))
        if self.learn.done:
            self._finish_learn()
            return
        self._learn_question = self.learn.question(random.Random())
        if self._learn_question is None:
            self._finish_learn()
            return
        self._show_learn_card("slide")

    def _finish_learn(self) -> None:
        report = self.learn.report() if self.learn is not None else None
        self.learn = None
        self._learn_question = None
        self.practice_kind = "normal"
        self.mc_frame.pack_forget()
        self._start_session("fade")
        if report is None:
            return
        window, body, header = self._sheet_dialog(
            "learn_done_title", "640x560")
        badge = IconBadge(header, self.animator, CONTROL_ICONS["learn"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        lines = [self._t(
            "learn_done", mastered=report["mastered"],
            total=report["total"],
            accuracy=f"{report['accuracy']:.0%}",
            elapsed=report["elapsed_text"])]
        for card in report["still_learning"][:12]:
            q = flashdrill.strip_images(card.question) \
                .replace("\n", " ").strip()
            a = flashdrill.strip_images(card.answer) \
                .replace("\n", " ").strip()
            lines.append(f"• {q[:52]} → {a[:52]}")
        text = "\n".join(lines)
        tk.Label(body, text=text, bg=COLORS["panel"], fg=COLORS["fg"],
                 font=self._ui_font(text, 13), justify="left",
                 anchor="nw", wraplength=540).pack(
                     fill="both", expand=True, pady=(18, 10))
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x")

        def again():
            window.destroy()
            self._start_learn()

        AnimatedButton(
            actions, self.animator, text=self._t("learn_again"),
            command=again, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=46,
            bold=True, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["summary_again"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=window.destroy, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(side="left", fill="x",
                                         expand=True)

    # -- v3.5.6: Write + Spell typed modes ------------------------------
    def _toggle_typed_mode(self, mode: str) -> None:
        if self.practice_kind == mode and self.typed is not None:
            self._start_session("fade")
            return
        self._start_typed(mode)

    def _start_typed(self, mode: str) -> None:
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        round_cards = flashdrill.typed_queue(
            self._practice_cards(), self.state.stats, mode=mode)
        session = flashdrill.TypedSession(round_cards, mode=mode)
        if not session.total:
            self._flash_summary(self._t(
                "spell_unavailable" if mode == "spell"
                else "dictation_unavailable"
                if mode == "dictation"
                else "write_unavailable"))
            return
        if self._adjust_open:
            self._toggle_adjust()  # give the card its height back
        self._exam_finished = False
        self.practice_kind = mode
        self.learn = None
        self._learn_question = None
        self.test = None
        self._test_busy = False
        self.exam = None
        if self._exam_after is not None:
            try:
                self._cancel_after(self._exam_after)
            except Exception:
                pass
            self._exam_after = None
        self.lbl_exam.configure(text="")
        self.typed = session
        self._typed_feedback = ""
        self._typed_feedback_kind = ""
        self._typed_busy = False
        self._mc_current = None
        self._mc_answered = False
        self._mc_feedback = ""
        self._hide_summary()
        self._clear_session_resume()
        self._set_typed_frame(True)
        self._refresh_typed_labels()
        self._show_typed_card("fade")
        if mode in ("spell", "dictation"):
            self._speak_typed_answer()

    def _show_typed_card(self, transition: str = "slide") -> None:
        """Display the typed round's current card via a 1-card
        session (question only — the answer is typed, never
        revealed by tapping the card or the reveal button)."""
        assert self.typed is not None
        card = self.typed.current
        assert card is not None
        self.session = SessionController(
            [card], self.state.stats,
            on_grade=lambda *_: self.state.save_stats(),
            daily=self.state.daily)
        self.ent_typed.delete(0, "end")
        self._refresh_typed_labels()
        self._show_current(transition, 1)
        self.ent_typed.focus_set()

    def _speak_typed_answer(
            self, rate: float = flashdrill.DICTATION_NORMAL_RATE
    ) -> bool:
        """Read the Spell/Dictation text aloud; False (with a
        gentle in-app hint) when no voice exists — the round
        continues on clue + hint instead of dying."""
        if self.typed is None or self.practice_kind not in (
                "spell", "dictation"):
            return False
        text = self.typed.speak_text
        if not text:
            return False
        if not speak_text(text, rate=rate):
            self._flash_summary(self._t(
                "dictation_no_tts"
                if self.practice_kind == "dictation"
                else "tts_unavailable"))
            return False
        return True

    def _submit_typed(self) -> None:
        if self.typed is None or self._typed_busy:
            return
        typed_text = self.ent_typed.get()
        event = self.typed.answer(typed_text)
        if event is None:
            return
        spell = self.practice_kind == "spell"
        dictation = self.practice_kind == "dictation"
        if event["result"] == "empty":
            self._typed_feedback = self._t("typed_empty")
            self._typed_feedback_kind = "near"
            self._show_current("fade")
            self.ent_typed.focus_set()
            return
        if event["grade"]:
            # SM-2 + daily exactly once per finished card.
            card = event["card"]
            record = self.state.stats.setdefault(card.id, {
                "right": 0, "wrong": 0, "ease": flashdrill.DEFAULT_EASE,
                "interval": 0, "reps": 0, "due": None,
                "last_reviewed": None})
            record["question"], record["answer"] = \
                card.question, card.answer
            flashdrill.sm2_update(record, event["grade"])
            flashdrill.record_review_day(
                self.state.daily, event["grade"])
            self._save_stats_quiet()
            goal = flashdrill.daily_goal_progress(
                self.state.daily, self.daily_goal)
            if goal["reached"] and goal["today"] == goal["goal"]:
                self._flash_summary(self._t(
                    "goal_reached", today=goal["today"],
                    goal=goal["goal"]))
        if event["result"] in ("correct", "copy_correct"):
            self._typed_feedback = self._t("typed_correct")
            self._typed_feedback_kind = "good"
            self._typed_busy = True
            self._show_current("fade")
            delay = 250 if self._reduce_motion else 700
            session = self.typed
            self._after(delay, lambda: self._advance_typed(session))
            return
        if event["result"] == "near":
            self._typed_feedback = self._t("typed_near")
            self._typed_feedback_kind = "near"
            # Keep the text so one letter can be fixed.
        elif event["result"] == "copy_wrong":
            self._typed_feedback = self._t(
                "typed_copy_wrong", answer=event["expected"])
            self._typed_feedback_kind = "bad"
            self.ent_typed.delete(0, "end")
        elif dictation and self.typed.phase != "copying":
            self._typed_feedback = self._t("dictation_wrong")
            self._typed_feedback_kind = "bad"
            self.ent_typed.delete(0, "end")
        elif dictation:
            self._typed_feedback = self._t(
                "dictation_copy", answer=event["expected"])
            self._typed_feedback_kind = "bad"
            self.ent_typed.delete(0, "end")
        elif spell and self.typed.phase != "copying":
            self._typed_feedback = self._t("spell_wrong")
            self._typed_feedback_kind = "bad"
            self.ent_typed.delete(0, "end")
        elif spell:
            self._typed_feedback = self._t(
                "spell_copy", answer=event["expected"])
            self._typed_feedback_kind = "bad"
            self.ent_typed.delete(0, "end")
        else:
            self._typed_feedback = self._t(
                "typed_wrong", answer=event["expected"])
            self._typed_feedback_kind = "bad"
            self.ent_typed.delete(0, "end")
        self._refresh_typed_labels()
        self._show_current("fade")
        self.ent_typed.focus_set()
        if event["replay"]:
            self._speak_typed_answer()

    def _advance_typed(self, session=None) -> None:
        if session is not None and self.typed is not session:
            return  # user switched modes during the feedback delay
        self._typed_busy = False
        self._typed_feedback = ""
        self._typed_feedback_kind = ""
        if self.typed is None or self.typed.done:
            self._finish_typed()
            return
        self._show_typed_card("slide")
        if self.practice_kind in ("spell", "dictation"):
            self._speak_typed_answer()

    def _finish_typed(self) -> None:
        mode = self.practice_kind
        report = self.typed.report() if self.typed is not None else None
        self.typed = None
        self._typed_feedback = ""
        self.practice_kind = "normal"
        self._start_session("fade")
        if report is None:
            return
        title_key = ("spell_done_title" if mode == "spell"
                     else "dictation_done_title"
                     if mode == "dictation"
                     else "write_done_title")
        window, body, header = self._sheet_dialog(title_key, "640x560")
        badge = IconBadge(
            header, self.animator,
            CONTROL_ICONS[mode if mode in CONTROL_ICONS else "write"],
            bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        lines = [self._t(
            "typed_done", done=report["completed"],
            total=report["total"],
            accuracy=f"{report['accuracy']:.0%}",
            elapsed=report["elapsed_text"])]
        for card in report["missed_cards"][:12]:
            q = flashdrill.strip_images(card.question) \
                .replace("\n", " ").strip()
            a = flashdrill.strip_images(card.answer) \
                .replace("\n", " ").strip()
            lines.append(f"• {q[:52]} → {a[:52]}")
        text = "\n".join(lines)
        tk.Label(body, text=text, bg=COLORS["panel"], fg=COLORS["fg"],
                 font=self._ui_font(text, 13), justify="left",
                 anchor="nw", wraplength=540).pack(
                     fill="both", expand=True, pady=(18, 10))
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x")

        def again():
            window.destroy()
            self._start_typed(mode)

        AnimatedButton(
            actions, self.animator,
            text=self._t("spell_again" if mode == "spell"
                         else "dictation_again"
                         if mode == "dictation"
                         else "write_again"),
            command=again, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=46,
            bold=True, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["summary_again"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=window.destroy, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(side="left", fill="x",
                                         expand=True)

    # -- v3.5.7: Test generator -----------------------------------------
    def _test_source_cards(self):
        # v3.5.9: empty scope stays empty (was whole-deck fallback).
        return self._practice_cards()

    def _open_test_dialog(self) -> None:
        if self._test_dialog is not None:
            self._test_dialog.lift()
            return
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        counts = flashdrill.test_kind_counts(
            self._test_source_cards(), pool=self.state.cards)
        if not any(counts.values()):
            self._flash_summary(self._t("test_unavailable"))
            return
        window, body, header = self._sheet_dialog(
            "test_title", "560x560")
        self._test_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["test"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        last_count, last_kinds = self._test_config
        selected = {k for k in last_kinds if counts.get(k, 0) > 0}
        if not selected:
            selected = {k for k, n in counts.items() if n > 0}
        label = self._t("test_count")
        tk.Label(body, text=label, bg=COLORS["panel"],
                 fg=COLORS["muted"],
                 font=self._ui_font(label, 12)).pack(
                     anchor="w", pady=(18, 6))
        entry = RoundedEntry(body, font=(FONT_NUM, 15), height=46,
                             fill=COLORS["card"], bg=COLORS["panel"],
                             radius=RADIUS["input"] + 4)
        entry.pack(fill="x")
        entry.insert(0, str(last_count))
        kinds_label = self._t("test_kinds")
        tk.Label(body, text=kinds_label, bg=COLORS["panel"],
                 fg=COLORS["muted"],
                 font=self._ui_font(kinds_label, 12)).pack(
                     anchor="w", pady=(18, 8))
        hint = tk.Label(body, text="", bg=COLORS["panel"],
                        fg=COLORS["red"])
        kind_buttons = {}

        def paint_kinds():
            for kind, btn in kind_buttons.items():
                on = kind in selected
                btn.fill = COLORS["accent"] if on else COLORS["card"]
                btn.fg = COLORS["accent_fg"] if on else COLORS["fg"]
                btn._draw()

        def toggle(kind):
            if kind in selected:
                selected.discard(kind)
            else:
                selected.add(kind)
            hint.configure(text="")
            paint_kinds()

        grid = tk.Frame(body, bg=COLORS["panel"])
        grid.pack(fill="x")
        for column in range(2):
            grid.grid_columnconfigure(column, weight=1,
                                      uniform="test-kinds")
        for index, kind in enumerate(flashdrill.TEST_KINDS):
            text = f"{self._t(f'test_kind_{kind}')} · {counts[kind]}"
            btn = AnimatedButton(
                grid, self.animator, text=text,
                command=lambda k=kind: toggle(k),
                fill=COLORS["card"], fg=COLORS["fg"],
                bg=COLORS["panel"], height=48, radius=22.0)
            btn.grid(row=index // 2, column=index % 2, sticky="ew",
                     padx=(0, 8) if index % 2 == 0 else 0,
                     pady=(0, 8))
            if counts[kind] == 0:
                btn.configure(state="disabled")
            kind_buttons[kind] = btn
        paint_kinds()
        hint.pack(anchor="w", pady=(2, 0))

        def close():
            self._test_dialog = None
            window.destroy()

        def begin():
            kinds = [k for k in flashdrill.TEST_KINDS
                     if k in selected]
            if not kinds:
                text = self._t("test_none_kind")
                hint.configure(text=text,
                               font=self._ui_font(text, 12))
                return
            count = flashdrill.clean_test_count(entry.get())
            close()
            self._start_test(count, kinds)

        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(18, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("test_start"),
            command=begin, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=50,
            bold=True, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["test"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=close, fill=COLORS["badge"], bg=COLORS["panel"],
            height=50, radius=RADIUS["pill"]).pack(
                side="left", fill="x", expand=True)
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)

    def _start_test(self, count: int, kinds: list) -> bool:
        paper = flashdrill.build_test_paper(
            self._test_source_cards(), count=count, kinds=kinds,
            pool=self.state.cards, rng=random.Random())
        if not paper:
            self._flash_summary(self._t("test_unavailable"))
            return False
        if self._adjust_open:
            self._toggle_adjust()  # give the card its height back
        self._exam_finished = False
        self.practice_kind = "test"
        self._test_config = (flashdrill.clean_test_count(count),
                             list(kinds))
        self.learn = None
        self._learn_question = None
        self.typed = None
        self.exam = None
        if self._exam_after is not None:
            try:
                self._cancel_after(self._exam_after)
            except Exception:
                pass
            self._exam_after = None
        self.lbl_exam.configure(text="")
        self.test = flashdrill.TestSession(paper)
        self._test_feedback = ""
        self._test_feedback_kind = ""
        self._test_busy = False
        self._mc_current = None
        self._mc_answered = False
        self._mc_feedback = ""
        self._hide_summary()
        self._clear_session_resume()
        self._show_test_item("fade")
        return True

    def _show_test_item(self, transition: str = "slide") -> None:
        """Display the test's current item via a 1-card session;
        options in the MC panel, written items in the typed row.
        The flashcard itself never reacts to taps."""
        assert self.test is not None
        item = self.test.current
        assert item is not None
        self._test_display_item = item
        self.session = SessionController(
            [item["card"]], self.state.stats,
            on_grade=lambda *_: self.state.save_stats(),
            daily=self.state.daily)
        self.ent_typed.delete(0, "end")
        self.btn_check_typed.configure(state="normal")
        self._refresh_typed_labels()
        written = item["kind"] == "written"
        self._set_typed_frame(written)
        self._show_current(transition, 1)
        if written:
            self.ent_typed.focus_set()

    def _record_test_grade(self, event: dict) -> None:
        """SM-2 + daily exactly once per answered test item — the
        same policy as the timed exam (Good/Again), never per retry
        (a test item is answered exactly once)."""
        if not event.get("grade"):
            return
        card = event["card"]
        record = self.state.stats.setdefault(card.id, {
            "right": 0, "wrong": 0, "ease": flashdrill.DEFAULT_EASE,
            "interval": 0, "reps": 0, "due": None,
            "last_reviewed": None})
        record["question"], record["answer"] = \
            card.question, card.answer
        flashdrill.sm2_update(record, event["grade"])
        flashdrill.record_review_day(self.state.daily, event["grade"])
        self._save_stats_quiet()
        goal = flashdrill.daily_goal_progress(
            self.state.daily, self.daily_goal)
        if goal["reached"] and goal["today"] == goal["goal"]:
            self._flash_summary(self._t(
                "goal_reached", today=goal["today"],
                goal=goal["goal"]))

    def _commit_test_choice(self, card, index: int) -> None:
        if self.test is None or self._test_busy:
            return
        item = self.test.current
        if item is None or item["card"] is not card:
            return
        value = index == 0 if item["kind"] == "truefalse" else index
        event = self.test.answer(value)
        if event is None:
            return
        self._record_test_grade(event)
        self._mc_current = None
        self._mc_answered = False
        self._mc_feedback = ""
        if self.test.done:
            self._finish_test()
            return
        self._show_test_item("slide")

    def _submit_test_written(self) -> None:
        if self.test is None or self._test_busy:
            return
        item = self.test.current
        if item is None or item["kind"] != "written":
            return
        event = self.test.answer(self.ent_typed.get())
        if event is None:
            return
        if event["result"] == "empty":
            self._test_feedback = self._t("typed_empty")
            self._test_feedback_kind = "near"
            self._show_current("fade")
            self.ent_typed.focus_set()
            return
        self._record_test_grade(event)
        self._test_feedback = self._t("mc_correct") \
            if event["correct"] else self._t(
                "mc_wrong", answer=event["correct_answer"][:60])
        self._test_feedback_kind = "good" if event["correct"] \
            else "bad"
        self._test_busy = True
        self.btn_check_typed.configure(state="disabled")
        self._show_current("fade")
        delay = 250 if self._reduce_motion else 950
        session = self.test
        self._after(delay, lambda: self._advance_test(session))

    def _advance_test(self, session=None) -> None:
        if session is not None and self.test is not session:
            return  # user switched modes during the feedback delay
        self._test_busy = False
        self._test_feedback = ""
        self._test_feedback_kind = ""
        if self.test is None or self.test.done:
            self._finish_test()
            return
        self._show_test_item("slide")

    def _finish_test(self) -> None:
        report = self.test.report() if self.test is not None else None
        config = self._test_config
        self.test = None
        self._test_display_item = None
        self._test_busy = False
        self._test_feedback = ""
        self.practice_kind = "normal"
        self.mc_frame.pack_forget()
        self._start_session("fade")
        if bool(self.var_type.get()):
            self._set_typed_frame(True)
        if report is None:
            return
        window, body, header = self._sheet_dialog(
            "test_done_title", "680x680")
        badge = IconBadge(header, self.animator, CONTROL_ICONS["test"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        lines = [self._t(
            "test_score", score=report["score"],
            correct=report["correct"], total=report["total"],
            accuracy=f"{report['accuracy']:.0%}",
            elapsed=report["elapsed_text"])]
        kind_bits = [
            self._t("test_kind_line",
                    kind=self._t(f"test_kind_{kind}"),
                    correct=data["correct"], total=data["total"])
            for kind, data in report["by_kind"].items()]
        if kind_bits:
            lines.append(" · ".join(kind_bits))
        if not report["missed_cards"]:
            lines.append(self._t("test_no_missed"))
        text = "\n".join(lines)
        tk.Label(body, text=text, bg=COLORS["panel"], fg=COLORS["fg"],
                 font=self._ui_font(text, 14, semibold=True),
                 justify="left", anchor="nw",
                 wraplength=580).pack(fill="x", pady=(16, 10))
        review = scrolledtext.ScrolledText(
            body, wrap="word", height=14, bg=COLORS["card"],
            fg=COLORS["fg"], relief="flat", highlightthickness=0,
            bd=0, padx=18, pady=14, spacing2=4)
        review.pack(fill="both", expand=True, pady=(0, 12))
        review.vbar.configure(
            bg=COLORS["track"], troughcolor=COLORS["card"],
            activebackground=COLORS["faint"], highlightthickness=0,
            bd=0, width=8)
        review_lines = []
        for record in report["items"]:
            mark = "✓" if record["correct"] else "✗"
            prompt = flashdrill.speech_text(record["prompt"]) \
                or record["prompt"].replace("\n", " ")
            if record["kind"] == "truefalse":
                prompt += " → " + record["statement"]
            given = record["given"]
            if isinstance(given, bool):
                given = self._t("test_true" if given else "test_false")
            review_lines.append(
                f"{mark} {record['number']}. "
                f"[{self._t('test_kind_' + record['kind'])}] {prompt}")
            review_lines.append(
                "    " + self._t("test_your", given=given))
            if not record["correct"]:
                review_lines.append(
                    "    " + self._t(
                        "test_correct_answer",
                        answer=record["correct_answer"]))
        review_text = "\n".join(review_lines)
        review.insert("1.0", review_text)
        review.configure(
            state="disabled",
            font=self._ui_font(review_text, 13))
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x")
        missed = report["missed_cards"]

        def review_missed():
            window.destroy()
            if missed:
                self.practice_kind = "normal"
                self.session = SessionController(
                    missed, self.state.stats,
                    reverse=bool(self.var_reverse.get()),
                    on_grade=lambda *_: self.state.save_stats(),
                    daily=self.state.daily)
                self._show_current("slide", 1)
                self._persist_session_resume()

        def again():
            window.destroy()
            self._start_test(config[0], list(config[1]))

        missed_btn = AnimatedButton(
            actions, self.animator,
            text=self._t("test_review_missed"), command=review_missed,
            fill=COLORS["accent"], fg=COLORS["accent_fg"],
            bg=COLORS["panel"], height=46, bold=True,
            radius=RADIUS["pill"],
            icon=CONTROL_ICONS["summary_missed"])
        missed_btn.pack(side="left", fill="x", expand=True,
                        padx=(0, 10))
        if not missed:
            missed_btn.configure(state="disabled")
        AnimatedButton(
            actions, self.animator, text=self._t("test_again"),
            command=again, fill=COLORS["badge"], bg=COLORS["panel"],
            height=46, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["summary_again"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=window.destroy, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(side="left", fill="x",
                                         expand=True)

    # -- v3.5.7: Blocks falling-word game (pure game, no SM-2) ----------
    def _open_blocks(self) -> None:
        if self._blocks_dialog is not None:
            self._blocks_dialog.lift()
            return
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        game = flashdrill.BlocksGame(self._practice_cards(),
                                     rng=random.Random())
        if not game.pool:
            self._flash_summary(self._t("blocks_unavailable"))
            return
        self._blocks_game = game
        window, body, header = self._sheet_dialog(
            "blocks_title", "760x760")
        self._blocks_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["blocks"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        self._blocks_status = tk.Label(
            body, bg=COLORS["panel"], fg=COLORS["muted"])
        self._blocks_status.pack(pady=(14, 4))
        self._blocks_canvas = tk.Canvas(
            body, height=400, bg=COLORS["card"],
            highlightthickness=0, bd=0)
        self._blocks_canvas.pack(fill="x", pady=(6, 4))
        self._blocks_canvas.bind(
            "<Configure>", lambda _e: self._draw_blocks())
        self._blocks_feedback = tk.Label(
            body, bg=COLORS["panel"], fg=COLORS["muted"],
            wraplength=640, justify="center")
        self._blocks_feedback.pack(pady=(6, 2))
        entry_row = tk.Frame(body, bg=COLORS["panel"])
        entry_row.pack(fill="x", pady=(8, 0))
        answer_label = self._t("blocks_your_answer")
        tk.Label(entry_row, text=answer_label, bg=COLORS["panel"],
                 fg=COLORS["muted"],
                 font=self._ui_font(answer_label, 12)).pack(
                     side="left", padx=(0, 12))
        self._blocks_entry = RoundedEntry(
            entry_row, font=(FONT_CJK, 15), height=48,
            fill=COLORS["card"], bg=COLORS["panel"],
            radius=RADIUS["input"] + 6)
        self._blocks_entry.pack(side="left", fill="x", expand=True)
        self._blocks_entry.bind(
            "<Return>", lambda _e: self._submit_blocks())
        self._blocks_submit_btn = AnimatedButton(
            entry_row, self.animator, text=self._t("blocks_submit"),
            command=self._submit_blocks, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=48,
            bold=True, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["check_answer"])
        self._blocks_submit_btn.pack(side="left", padx=(12, 0))
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(14, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("blocks_restart"),
            command=self._restart_blocks, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["summary_again"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=self._close_blocks, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(side="left", fill="x",
                                         expand=True)
        window.bind("<Escape>", lambda _e: self._close_blocks())
        window.protocol("WM_DELETE_WINDOW", self._close_blocks)
        self._set_blocks_feedback(self._t("blocks_hint"), "muted")
        self._refresh_blocks_status()
        self._blocks_entry.focus_set()
        self._blocks_last_tick = time.monotonic()
        self._blocks_tick()

    def _restart_blocks(self) -> None:
        self._record_blocks_best()
        game = flashdrill.BlocksGame(self._practice_cards(),
                                     rng=random.Random())
        if not game.pool:
            self._close_blocks()
            self._flash_summary(self._t("blocks_unavailable"))
            return
        self._blocks_game = game
        self._blocks_entry.delete(0, "end")
        self._blocks_submit_btn.configure(state="normal")
        self._set_blocks_feedback(self._t("blocks_hint"), "muted")
        self._refresh_blocks_status()
        self._draw_blocks()
        self._blocks_entry.focus_set()
        if self._blocks_after is None:
            self._blocks_last_tick = time.monotonic()
            self._blocks_tick()

    def _blocks_best(self) -> int:
        best = _clean_best(self.settings.get("blocks_best"))
        return int(best) if best is not None else 0

    def _record_blocks_best(self) -> bool:
        """Persist the best Blocks score locally (settings only —
        the game never touches SM-2 stats or daily counts)."""
        game = self._blocks_game
        if game is None or game.score <= self._blocks_best():
            return False
        self.settings["blocks_best"] = game.score
        self._save_settings_quiet()
        return True

    def _refresh_blocks_status(self) -> None:
        game = self._blocks_game
        if game is None or self._blocks_dialog is None:
            return
        hearts = "♥" * max(0, game.lives) + \
            "♡" * max(0, flashdrill.BLOCKS_LIVES - game.lives)
        text = self._t("blocks_status", score=game.score,
                       lives=hearts, level=game.level,
                       cleared=game.cleared)
        best = max(self._blocks_best(), game.score)
        text += " · " + self._t("blocks_best", score=best)
        self._blocks_status.configure(
            text=text, font=self._ui_font(text, 14))

    def _set_blocks_feedback(self, text: str, kind: str) -> None:
        colour = {"good": COLORS["green"], "bad": COLORS["red"],
                  "near": COLORS["orange"]}.get(kind, COLORS["muted"])
        self._blocks_feedback.configure(
            text=text, fg=colour,
            font=self._ui_font(text, 13, semibold=kind != "muted"))

    def _draw_blocks(self) -> None:
        canvas = getattr(self, "_blocks_canvas", None)
        game = self._blocks_game
        if canvas is None or game is None:
            return
        try:
            width, height = canvas.winfo_width(), canvas.winfo_height()
        except Exception:
            return
        if width <= 40 or height <= 40:
            return
        canvas.delete("all")
        ground = height - 26
        canvas.create_line(18, ground, width - 18, ground,
                           fill=COLORS["hairline"], width=2,
                           capstyle="round")
        if game.current is None:
            return
        block_w = min(540, width - 56)
        block_h = 96
        x = (width - block_w) / 2
        y = 14 + game.y * max(0.0, ground - block_h - 14)
        fill = lerp_color(COLORS["card"], COLORS["red"],
                          min(1.0, game.y) * 0.30)
        outline = COLORS["red"] if game.y > 0.8 else COLORS["hairline"]
        _round_rect(canvas, x, y, block_w, block_h, 24.0,
                    fill=fill, outline=outline,
                    width=1.6 if game.y > 0.8 else 1.0)
        prompt = flashdrill.speech_text(game.prompt) or game.prompt
        canvas.create_text(
            width / 2, y + block_h / 2, text=prompt,
            width=block_w - 40, justify="center",
            fill=COLORS["fg"], font=self._ui_font(prompt, 17))

    def _blocks_tick(self) -> None:
        self._blocks_after = None
        game = self._blocks_game
        if self._blocks_dialog is None or game is None or game.done:
            return
        now = time.monotonic()
        dt = min(0.1, max(0.0, now - self._blocks_last_tick))
        self._blocks_last_tick = now
        event = game.tick(dt)
        if event["result"] in ("landed", "game_over"):
            self._blocks_entry.delete(0, "end")
            if event["result"] == "game_over":
                self._finish_blocks()
                return
            self._set_blocks_feedback(
                self._t("blocks_landed",
                        answer=event["expected"]), "bad")
        self._draw_blocks()
        self._refresh_blocks_status()
        self._blocks_after = self._after(50, self._blocks_tick)

    def _submit_blocks(self) -> None:
        game = self._blocks_game
        if game is None or game.done:
            return
        event = game.submit(self._blocks_entry.get())
        if event["result"] == "empty":
            self._set_blocks_feedback(self._t("typed_empty"), "near")
        elif event["result"] == "cleared":
            self._blocks_entry.delete(0, "end")
            self._set_blocks_feedback(
                self._t("blocks_cleared", points=event["points"]),
                "good")
        elif event["result"] == "near":
            self._set_blocks_feedback(self._t("blocks_near"), "near")
        else:
            self._set_blocks_feedback(self._t("blocks_wrong"), "bad")
        self._draw_blocks()
        self._refresh_blocks_status()
        self._blocks_entry.focus_set()

    def _finish_blocks(self) -> None:
        game = self._blocks_game
        if game is None:
            return
        if self._blocks_after is not None:
            try:
                self._cancel_after(self._blocks_after)
            except Exception:
                pass
            self._blocks_after = None
        report = game.report()
        is_record = self._record_blocks_best()
        text = self._t("blocks_game_over", score=report["score"],
                       cleared=report["cleared"],
                       level=report["level"])
        text += "\n" + (self._t("blocks_record") + " "
                        if is_record else "") + self._t(
                            "blocks_best", score=self._blocks_best())
        self._set_blocks_feedback(text, "good")
        self._blocks_submit_btn.configure(state="disabled")
        self._draw_blocks()
        self._refresh_blocks_status()

    def _close_blocks(self) -> None:
        self._record_blocks_best()
        if self._blocks_after is not None:
            try:
                self._cancel_after(self._blocks_after)
            except Exception:
                pass
            self._blocks_after = None
        if self._blocks_dialog is not None:
            self._blocks_dialog.destroy()
            self._blocks_dialog = None
        self._blocks_game = None

    # -- v3.5.5: timed Match game ---------------------------------------
    def _open_match(self) -> None:
        if self._match_dialog is not None:
            self._match_dialog.lift()
            return
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        game = flashdrill.MatchGame(self._practice_cards(),
                                    rng=random.Random())
        if game.pairs < 2:
            self._flash_summary(self._t("match_unavailable"))
            return
        self._match_game = game
        window, body, header = self._sheet_dialog(
            "match_title", "860x780")
        self._match_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["match"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        self._match_status = tk.Label(
            body, bg=COLORS["panel"], fg=COLORS["muted"],
            font=(FONT_NUM, 14))
        self._match_status.pack(pady=(16, 4))
        self._match_grid = tk.Frame(body, bg=COLORS["panel"])
        self._match_grid.pack(fill="both", expand=True, pady=(8, 4))
        for column in range(3):
            self._match_grid.grid_columnconfigure(column, weight=1,
                                                  uniform="match")
        self._match_done_label = tk.Label(
            body, bg=COLORS["panel"], fg=COLORS["fg"],
            justify="center")
        self._match_done_label.pack(pady=(8, 2))
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(10, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("match_restart"),
            command=self._restart_match, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=46,
            bold=True, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["summary_again"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=self._close_match, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(side="left", fill="x",
                                         expand=True)
        window.bind("<Escape>", lambda _e: self._close_match())
        window.protocol("WM_DELETE_WINDOW", self._close_match)
        self._build_match_tiles()
        self._match_tick()

    def _restart_match(self) -> None:
        game = flashdrill.MatchGame(self._practice_cards(),
                                    rng=random.Random())
        if game.pairs < 2:
            self._close_match()
            self._flash_summary(self._t("match_unavailable"))
            return
        self._match_game = game
        self._match_done_label.configure(text="")
        self._build_match_tiles()
        if self._match_after is None:
            self._match_tick()

    def _build_match_tiles(self) -> None:
        for child in self._match_grid.winfo_children():
            child.destroy()
        self._match_tiles: dict = {}
        assert self._match_game is not None
        for index, tile in enumerate(self._match_game.tiles):
            btn = AnimatedButton(
                self._match_grid, self.animator, text=tile["text"],
                command=lambda t=tile: self._pick_match_tile(t),
                fill=COLORS["card"], fg=COLORS["fg"],
                bg=COLORS["panel"], height=104, font_size=13,
                radius=24.0, align="left")
            btn.grid(row=index // 3, column=index % 3, sticky="nsew",
                     padx=6, pady=6)
            self._match_tiles[tile["tile_id"]] = btn
            if not self._reduce_motion:
                # Staggered spring entrance, tile by tile.
                btn._set_scale(0.92)
                self._after(index * 45, lambda b=btn: self.animator
                           .spring_to(f"match-in-{id(b)}", 0.92, 1.0,
                                      b._set_scale, stiffness=320.0,
                                      damping=24.0))
        self._refresh_match_status()

    def _refresh_match_status(self) -> None:
        if self._match_game is None or self._match_dialog is None:
            return
        report = self._match_game.report()
        text = self._t("match_status", time=report["elapsed_text"],
                       matched=report["matched"],
                       pairs=report["pairs"],
                       mistakes=report["mistakes"])
        self._match_status.configure(
            text=text, font=self._ui_font(text, 14))

    def _match_tick(self) -> None:
        self._match_after = None
        if self._match_dialog is None or self._match_game is None \
                or self._match_game.done:
            return
        self._refresh_match_status()
        self._match_after = self._after(100, self._match_tick)

    def _pick_match_tile(self, tile: dict) -> None:
        game = self._match_game
        if game is None:
            return
        event = game.pick(tile["tile_id"])
        result = event["result"]
        if result == "selected":
            btn = self._match_tiles[tile["tile_id"]]
            btn.fill, btn.fg = COLORS["accent"], COLORS["accent_fg"]
            btn._draw()
        elif result == "deselected":
            btn = self._match_tiles[tile["tile_id"]]
            btn.fill, btn.fg = COLORS["card"], COLORS["fg"]
            btn._draw()
        elif result == "matched":
            for tile_id in (event["tile_id"], event["other_tile_id"]):
                btn = self._match_tiles[tile_id]
                btn.fill, btn.fg = COLORS["green"], "#ffffff"
                btn.configure(state="disabled")
                btn._draw()
                if not self._reduce_motion:
                    self.animator.spring_to(
                        f"match-pop-{id(btn)}", 1.06, 1.0,
                        btn._set_scale, stiffness=340.0, damping=20.0)
            if event.get("done"):
                self._finish_match()
        elif result == "wrong":
            for tile_id in (event["tile_id"], event["other_tile_id"]):
                btn = self._match_tiles[tile_id]
                btn.fill, btn.fg = COLORS["red"], "#ffffff"
                btn._draw()

                def restore(b=btn, tid=tile_id, g=game):
                    # Race guard: only restore if this is still the
                    # same game, tile not re-selected/matched since.
                    if self._match_game is not g:
                        return
                    try:
                        if not b.winfo_exists():
                            return
                    except Exception:
                        return
                    tile = g._by_tile.get(tid)
                    if tile is None or g.selected == tid \
                            or tile["card_id"] in g.matched:
                        return
                    if b._state == "normal":
                        b.fill, b.fg = COLORS["card"], COLORS["fg"]
                        b._draw()
                self._after(420, restore)
        self._refresh_match_status()

    def _finish_match(self) -> None:
        assert self._match_game is not None
        if self._match_after is not None:
            try:
                self._cancel_after(self._match_after)
            except Exception:
                pass
            self._match_after = None
        report = self._match_game.report()
        key = f"match_best_{report['pairs']}"
        previous = _clean_best(self.settings.get(key))
        is_record = previous is None \
            or report["elapsed_seconds"] < float(previous)
        if is_record:
            self.settings[key] = report["elapsed_seconds"]
            self._save_settings_quiet()
        best = float(self.settings[key])
        minutes = int(best) // 60
        best_text = f"{minutes}:{best - minutes * 60:04.1f}"
        text = self._t("match_done", time=report["elapsed_text"],
                       mistakes=report["mistakes"]) + "\n" + \
            (self._t("match_record") + " "
             if is_record and previous is not None
             else "") + self._t("match_best", time=best_text)
        self._match_done_label.configure(
            text=text, font=self._ui_font(text, 15, semibold=True))
        self._refresh_match_status()

    def _close_match(self) -> None:
        if self._match_after is not None:
            try:
                self._cancel_after(self._match_after)
            except Exception:
                pass
            self._match_after = None
        if self._match_dialog is not None:
            self._match_dialog.destroy()
            self._match_dialog = None
        self._match_game = None

    def _open_exam_dialog(self) -> None:
        if self._exam_dialog is not None:
            self._exam_dialog.lift()
            return
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        window, body, header = self._sheet_dialog("exam_title", "520x430")
        self._exam_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["exam"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        entries = {}
        for key, default in (("exam_count", "20"),
                             ("exam_minutes", "10")):
            label = self._t(key)
            tk.Label(body, text=label, bg=COLORS["panel"],
                     fg=COLORS["muted"],
                     font=self._ui_font(label, 12)).pack(
                         anchor="w", pady=(18, 6))
            entry = RoundedEntry(body, font=(FONT_NUM, 15), height=46,
                                 fill=COLORS["card"], bg=COLORS["panel"],
                                 radius=RADIUS["input"] + 4)
            entry.pack(fill="x")
            entry.insert(0, default)
            entries[key] = entry

        def close():
            self._exam_dialog = None
            window.destroy()

        def begin():
            try:
                count = max(1, int(entries["exam_count"].get()))
                minutes = max(1.0, float(entries["exam_minutes"].get()))
            except ValueError:
                count, minutes = 20, 10.0
            close()
            self._start_exam(count, minutes)

        start = AnimatedButton(
            body, self.animator, text=self._t("exam_start"),
            command=begin, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=50,
            bold=True, radius=RADIUS["pill"], icon=CONTROL_ICONS["exam"])
        start.pack(fill="x", pady=(26, 0))
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)

    def _start_exam(self, count: int = 20, minutes: float = 10) -> None:
        cards = self.state.select(
            self._selected_mode(), self._selected_tag(), shuffle=True)
        if not cards:
            self._flash_scope_empty()
            return
        cards = cards[:max(1, count)]
        probe = flashdrill.make_multiple_choice(
            cards[0], self.state.cards,
            reverse=bool(self.var_reverse.get()),
            rng=random.Random())
        if not probe or len(probe.get("options") or []) < 2:
            self._flash_summary(self._t("mc_unavailable"))
            return
        if self._adjust_open:
            self._toggle_adjust()
        self._exam_finished = False
        self._cancel_after(self._exam_after)
        self._exam_after = None
        self.practice_kind = "exam"
        self.typed = None
        self.test = None
        self._test_busy = False
        if self._typed_open and not bool(self.var_type.get()):
            self._set_typed_frame(False)
        self.learn = None
        self._learn_question = None
        self.exam = flashdrill.ExamSession(cards, minutes=minutes)
        self._mc_current = None
        self._mc_feedback = ""
        self._hide_summary()
        self.session = SessionController(
            cards, self.state.stats,
            reverse=bool(self.var_reverse.get()),
            on_grade=lambda *_: self.state.save_stats(),
            daily=self.state.daily)
        self._clear_session_resume()
        self._show_current("slide", 1)
        self._exam_tick()

    def _exam_tick(self) -> None:
        self._exam_after = None
        exam = self.exam
        if exam is None or self._exam_finished:
            return
        if exam.expired:
            self._finish_exam(time_up=True)
            return
        remaining = int(exam.remaining())
        text = self._t(
            "exam_remaining",
            time=f"{remaining // 60}:{remaining % 60:02d}",
            current=min(exam.answered + 1, exam.total),
            total=exam.total)
        self.lbl_exam.configure(text=text, font=self._ui_font(text, 12))
        self._exam_after = self._after(250, self._exam_tick)

    def _finish_exam(self, time_up: bool = False) -> None:
        exam = self.exam
        if exam is None:
            return
        report = exam.finish()
        self.exam = None
        self.practice_kind = "normal"
        # Latch: the leftover exam session behind the sheet must
        # not accept reveal/grade/typed/undo after time is up.
        self._exam_finished = True
        self._mc_current = None
        self._mc_answered = False
        self._mc_token += 1
        if self._exam_after is not None:
            try:
                self._cancel_after(self._exam_after)
            except Exception:
                pass
            self._exam_after = None
        self.lbl_exam.configure(text="")
        self.mc_frame.pack_forget()
        self._set_option_actions(False)
        self._relayout_chrome(options=False)
        self._update_buttons()
        window, body, header = self._sheet_dialog(
            "exam_done_title", "640x620")
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["session_done"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        lines = []
        if time_up:
            lines.append(self._t("exam_time_up"))
        lines.append(self._t(
            "exam_score", score=report["score"],
            correct=report["correct"], total=report["total"],
            accuracy=f"{report['accuracy']:.0%}",
            elapsed=report["elapsed_text"]))
        lines.append(self._t("exam_missed",
                             count=len(report["missed_cards"])))
        for card in report["missed_cards"][:12]:
            q = flashdrill.strip_images(card.question) \
                .replace("\n", " ").strip()
            a = flashdrill.strip_images(card.answer) \
                .replace("\n", " ").strip()
            lines.append(f"• {q[:52]} → {a[:52]}")
        text = "\n".join(lines)
        tk.Label(body, text=text, bg=COLORS["panel"], fg=COLORS["fg"],
                 font=self._ui_font(text, 13), justify="left",
                 anchor="nw", wraplength=540).pack(
                     fill="both", expand=True, pady=(18, 10))
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x")
        missed = report["missed_cards"]

        def retry():
            window.destroy()
            if missed:
                self._exam_finished = False
                self.practice_kind = "normal"
                self.session = SessionController(
                    missed, self.state.stats,
                    reverse=bool(self.var_reverse.get()),
                    on_grade=lambda *_: self.state.save_stats(),
                    daily=self.state.daily)
                self._show_current("slide", 1)
                self._persist_session_resume()

        retry_btn = AnimatedButton(
            actions, self.animator, text=self._t("exam_retry_missed"),
            command=retry, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=46,
            bold=True, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["summary_missed"])
        retry_btn.pack(side="left", fill="x", expand=True, padx=(0, 10))
        if not missed:
            retry_btn.configure(state="disabled")
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=window.destroy, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(side="left", fill="x",
                                         expand=True)

    def _deck_file_meta(self, path: Path) -> tuple[int, int]:
        try:
            cards = flashdrill.parse_deck(Path(path))
        except Exception:
            return 0, 0
        due = sum(1 for c in cards
                  if flashdrill.is_due(self.state.stats.get(c.id)))
        return len(cards), due

    def _open_decks(self) -> None:
        if self._decks_dialog is not None:
            self._decks_dialog.lift()
            return
        window, body, header = self._sheet_dialog("decks_title", "700x720")
        self._decks_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["decks"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        favorites = _clean_str_list(
            self.settings.get("favorite_decks", []))
        history = _clean_str_list(
            self.settings.get("deck_history", []))
        current = [str(p) for p in self.state.deck_paths]
        ordered: list[tuple[str, str]] = []
        for path in current:
            ordered.append((path, self._t("decks_current")))
        for path in favorites:
            if path not in [p for p, _ in ordered]:
                ordered.append((path, self._t("decks_favorite")))
        for path in history:
            if path not in [p for p, _ in ordered]:
                ordered.append((path, self._t("decks_recent")))
        if not ordered:
            text = self._t("decks_empty")
            tk.Label(body, text=text, bg=COLORS["panel"],
                     fg=COLORS["muted"],
                     font=self._ui_font(text, 13)).pack(pady=24)

        def close():
            self._decks_dialog = None
            window.destroy()

        for path_text, section in ordered[:14]:
            path = Path(path_text)
            if not path.exists():
                continue
            cards_n, due_n = self._deck_file_meta(path)
            try:
                mastery = flashdrill.mastery_summary(
                    flashdrill.parse_deck(path), self.state.stats)
            except Exception:
                mastery = flashdrill.mastery_summary(
                    [], self.state.stats)
            block = tk.Frame(body, bg=COLORS["panel"])
            block.pack(fill="x", pady=5)
            row = tk.Frame(block, bg=COLORS["panel"])
            row.pack(fill="x")
            meta = self._t("deck_meta", cards=cards_n, due=due_n)
            label = f"{path.name} · {meta} · {section}"
            cover = self._deck_cover(path_text)
            AnimatedButton(
                row, self.animator, text="",
                command=lambda p=path_text, n=path.name: (
                    close(), self._open_cover_sheet(
                        p, n, on_done=self._open_decks)),
                fill=cover["color_hex"], fg="#ffffff",
                bg=COLORS["panel"], height=44, min_width=52,
                radius=RADIUS["pill"], icon=cover["icon"],
                icon_color="#ffffff").pack(side="left", padx=(0, 10))
            load_btn = AnimatedButton(
                row, self.animator, text=label[:58],
                command=lambda p=path: (close(), self._load([p])),
                fill=COLORS["card"], bg=COLORS["panel"], height=44,
                font_size=12, radius=RADIUS["pill"],
                icon=cover["icon"])
            load_btn.pack(side="left", fill="x", expand=True,
                          padx=(0, 10))
            starred = path_text in favorites

            def toggle(p=path_text):
                favs = _clean_str_list(
                    self.settings.get("favorite_decks", []))
                if p in favs:
                    favs.remove(p)
                else:
                    favs.insert(0, p)
                self.settings["favorite_decks"] = favs[:20]
                self._save_settings_quiet()
                close()
                self._open_decks()

            AnimatedButton(
                row, self.animator,
                text=self._t("deck_starred" if starred else "deck_star"),
                command=toggle, fill=COLORS["badge"],
                bg=COLORS["panel"], height=44, font_size=12,
                radius=RADIUS["pill"],
                icon=CONTROL_ICONS["favorited" if starred
                                    else "favorite"]).pack(side="left")
            mastery_text = self._mastery_line(mastery)
            tk.Label(block, text=mastery_text, bg=COLORS["panel"],
                     fg=COLORS["muted"],
                     font=self._ui_font(mastery_text, 11)).pack(
                         anchor="w", pady=(4, 3))
            self._mastery_bar(block, mastery).pack(fill="x")
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)

    def _backup_settings(self) -> dict:
        keep = ("language", "theme", "reduce_motion", "daily_goal",
                "deck_history", "favorite_decks", "folders",
                "study_plan", "sprint_best", "deck_covers")
        return {k: self.settings[k] for k in keep if k in self.settings}

    def _export_backup(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d")
        path = filedialog.asksaveasfilename(
            title=self._t("backup_title"),
            defaultextension=".json",
            initialfile=f"cardmark-backup-{stamp}.json",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if not path:
            return
        backup = self.state.make_backup(self._backup_settings())
        Path(path).write_text(
            json.dumps(backup, indent=2, ensure_ascii=False),
            encoding="utf-8")
        self._flash_summary(
            self._t("backup_exported", path=Path(path).name))

    def _import_backup(self) -> None:
        path = filedialog.askopenfilename(
            title=self._t("backup_title"),
            filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            backup = flashdrill.parse_backup(
                Path(path).read_text(encoding="utf-8"))
        except Exception as exc:
            self._show_notice(
                self._t("backup_title"),
                self._t("backup_bad", error=str(exc)))
            return
        window, body, header = self._sheet_dialog(
            "backup_title", "560x400")
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["backup_import"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        when = str(backup.get("exported_at") or "?")[:19] \
            .replace("T", " ")
        text = self._t("backup_choose_mode", when=when)
        tk.Label(body, text=text, bg=COLORS["panel"], fg=COLORS["fg"],
                 font=self._ui_font(text, 13), justify="left",
                 wraplength=460).pack(anchor="w", pady=(20, 22))

        def apply(mode: str):
            settings = clean_settings(
                self.state.apply_backup(backup, mode))
            for key in ("language", "theme", "reduce_motion",
                        "deck_history", "favorite_decks", "folders",
                        "study_plan", "sprint_best", "deck_covers"):
                if key in settings:
                    self.settings[key] = settings[key]
            self._save_settings_quiet()
            if isinstance(settings.get("language"), str) \
                    and settings["language"] in STRINGS:
                self.language = settings["language"]
            self.study_plan = flashdrill.clean_study_plan(
                self.settings.get("study_plan"))
            self.deck_covers = flashdrill.clean_deck_covers(
                self.settings.get("deck_covers"))
            window.destroy()
            self._refresh_tags()
            self._refresh_status()
            self._apply_language()
            self._start_session("fade")
            self._flash_summary(self._t("backup_done", mode=mode))

        for mode, key, primary in (
                ("merge", "backup_merge", True),
                ("overwrite", "backup_overwrite", False)):
            AnimatedButton(
                body, self.animator, text=self._t(key),
                command=lambda m=mode: apply(m),
                fill=COLORS["accent"] if primary else COLORS["badge"],
                fg=COLORS["accent_fg"] if primary else COLORS["fg"],
                bg=COLORS["panel"], height=48, bold=primary,
                radius=RADIUS["pill"]).pack(fill="x", pady=(0, 10))
        AnimatedButton(
            body, self.animator, text=self._t("cancel"),
            command=window.destroy, fill=COLORS["badge"],
            bg=COLORS["panel"], height=44,
            radius=RADIUS["pill"]).pack(fill="x")


    # -- dashboard / search / new card / favourite / undo / summary --
    def _draw_dashboard(self) -> None:
        canvas = getattr(self, "dashboard", None)
        if canvas is None:
            return
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w <= 10 or h <= 10:
            return
        canvas.delete("all")
        # White rounded shell + soft shadow, same language as panels.
        _round_rect(canvas, 2, 6, w - 4, h - 8, RADIUS["panel"],
                    fill=COLORS["shadow"], outline="")
        _round_rect(canvas, 1, 1, w - 2, h - 8, RADIUS["panel"],
                    fill=COLORS["panel"], outline=COLORS["hairline"])
        data = self.state.dashboard()
        metrics = [
            (self._t("dashboard_due"), str(data["due"]), "clock"),
            (self._t("dashboard_total"), str(data["total"]), "cards"),
            (self._t("dashboard_accuracy"),
             f"{data['accuracy']:.0%}", "target"),
            (self._t("dashboard_streak"),
             self._t("dashboard_days", days=data["streak_days"]), "flame"),
        ]
        compact = h < 200
        # v3.5.1: no heatmap here — metrics span the full strip.
        metrics_w = w - 24
        cell = metrics_w / len(metrics)
        for i, (label, value, glyph) in enumerate(metrics):
            x = 26 + i * cell
            draw_icon(canvas, glyph, x + 9, 22 if compact else 26,
                      18, COLORS["muted"])
            canvas.create_text(
                x + 24, 22 if compact else 26, anchor="w",
                text=value, fill=COLORS["fg"],
                font=(FONT_DISPLAY, 18 if compact else 20))
            canvas.create_text(
                x + 2, 44 if compact else 52, anchor="w", text=label,
                fill=COLORS["faint"], font=self._ui_font(label, 10))
        # Daily goal progress bar (v3.5) under the metrics.
        goal = flashdrill.daily_goal_progress(
            self.state.daily, self.daily_goal)
        goal_text = self._t(
            "goal_reached" if goal["reached"] else "goal_progress",
            today=goal["today"], goal=goal["goal"])
        canvas.create_text(
            28, 64 if compact else 76, anchor="w", text=goal_text,
            fill=COLORS["green"] if goal["reached"] else COLORS["muted"],
            font=self._ui_font(goal_text, 11, semibold=goal["reached"]))
        bar_x, bar_y, bar_w = 28, 78 if compact else 92, max(120, metrics_w - 40)
        _round_rect(canvas, bar_x, bar_y, bar_w, 10, 5,
                    fill=COLORS["track"], outline="")
        filled = bar_w * goal["ratio"]
        if filled > 0:
            _round_rect(canvas, bar_x, bar_y, max(10, filled), 10, 5,
                        fill=COLORS["green"] if goal["reached"]
                        else COLORS["accent"], outline="")
        info = self._plan_info()
        if compact:
            # Short window: metrics + goal + today row only; the
            # plan card returns at full height.
            self._draw_today_row(canvas, w, h, row_y=96)
            self._maybe_plan_reminder(info)
            return
        today_text = self._t("dashboard_today",
                             count=data["today_reviewed"])
        canvas.create_text(
            28, 112, anchor="w", text=today_text,
            fill=COLORS["muted"], font=self._ui_font(today_text, 10))
        # --- v3.7.0 today plan card: completion ring + quota ---
        plan_y = 124
        _round_rect(canvas, 18, plan_y, w - 36, 48,
                    RADIUS["control"], fill=COLORS["badge"],
                    outline="")
        ring_d = 40
        ring_x, ring_y = w - 36 - ring_d - 14, plan_y + 4
        canvas.create_oval(ring_x, ring_y, ring_x + ring_d,
                           ring_y + ring_d,
                           outline=COLORS["hairline"], width=5)
        if info["active"] and info["today_ratio"] > 0:
            canvas.create_arc(
                ring_x, ring_y, ring_x + ring_d, ring_y + ring_d,
                start=90, extent=-359.9 * info["today_ratio"],
                style="arc", width=5,
                outline=COLORS["green"]
                if info["today_remaining"] == 0
                else COLORS["accent"])
        percent_text = self._t(
            "plan_ring",
            percent=info["today_percent"] if info["active"]
            else 0)
        canvas.create_text(
            ring_x + ring_d / 2, ring_y + ring_d / 2,
            text=percent_text, fill=COLORS["fg"],
            font=(FONT_DISPLAY, 11))
        if info["active"]:
            plan_text = self._t(
                "plan_today", done=info["today_done"],
                target=info["today_target"],
                new=info["new_quota"],
                review=info["review_quota"])
            status_text = self._t(
                f"plan_status_{info['status']}")
            reminder_text = self._reminder_text(info)
            second = " · ".join(
                part for part in (status_text, reminder_text)
                if part)
        else:
            plan_text = self._t("plan")
            second = self._t("plan_none")
        # Truncate to the strip so long reminder copy / deck
        # names never run under the ring.
        max_chars = max(24, int((ring_x - 56) / 7))
        if len(second) > max_chars:
            second = second[:max_chars - 1] + "…"
        canvas.create_text(
            36, plan_y + 15, anchor="w", text=plan_text,
            fill=COLORS["fg"],
            font=self._ui_font(plan_text, 12, semibold=True))
        canvas.create_text(
            36, plan_y + 35, anchor="w", text=second,
            fill=COLORS["muted"], font=self._ui_font(second, 11))
        self._draw_today_row(canvas, w, h)
        self._maybe_plan_reminder(info)
    # -- v3.7.1 deck covers + today recommendation --------------------
    def _current_deck_key(self) -> str:
        if self.state.deck_paths:
            return str(self.state.deck_paths[0])
        return "cardmark-deck"

    def _deck_cover(self, deck_key: str) -> dict:
        return flashdrill.deck_cover_for(self.deck_covers, deck_key)

    def _save_deck_covers(self) -> None:
        self.settings["deck_covers"] = self.deck_covers
        self._save_settings_quiet()

    def _draw_today_row(self, canvas, w: float, h: float,
                        row_y: float = 180) -> None:
        """Cover chip (left, tap to customise) + today's picks mix
        + the primary one-tap start pill (right)."""
        rec = self.state.today_recommendation(self.study_plan)
        cover = self._deck_cover(self._current_deck_key())
        deck_name = self.state.deck_display_name()
        # Cover chip: coloured rounded square + white glyph.
        chip_x, chip_d = 28, 36 if row_y < 180 else 40
        _round_rect(canvas, chip_x, row_y, chip_d, chip_d, 13,
                    fill=cover["color_hex"], outline="")
        draw_icon(canvas, cover["icon"], chip_x + chip_d / 2,
                  row_y + chip_d / 2, 20, "#ffffff")
        title = self._t("today_title")
        canvas.create_text(
            chip_x + chip_d + 12, row_y + 11, anchor="w",
            text=f"{title} · {deck_name[:24]}",
            fill=COLORS["fg"],
            font=self._ui_font(title, 12, semibold=True))
        mix = (self._t("today_mix", mistakes=rec["mistakes"],
                       due=rec["due"], new=rec["new"])
               if rec["total"] else self._t("today_empty"))
        canvas.create_text(
            chip_x + chip_d + 12, row_y + 30, anchor="w", text=mix,
            fill=COLORS["muted"], font=self._ui_font(mix, 11))
        # Primary start pill (the dashboard main button).
        label = self._t("today_start", count=rec["total"])
        pill_w = max(150, _text_width(
            canvas, label, self._ui_font(label, 12, semibold=True))
            + 58)
        pill_x = w - 28 - pill_w
        pill_y, pill_h = row_y + 2, 36
        ready = rec["total"] > 0
        _round_rect(canvas, pill_x, pill_y, pill_w, pill_h,
                    pill_h / 2,
                    fill=COLORS["accent"] if ready
                    else COLORS["badge"], outline="")
        draw_icon(canvas, "play", pill_x + 22, pill_y + pill_h / 2,
                  16, COLORS["accent_fg"] if ready
                  else COLORS["faint"])
        canvas.create_text(
            pill_x + 36, pill_y + pill_h / 2, anchor="w",
            text=label,
            fill=COLORS["accent_fg"] if ready else COLORS["faint"],
            font=self._ui_font(label, 12, semibold=True))
        self._today_rects = {
            "cover": (chip_x, row_y, chip_x + chip_d, row_y + chip_d),
            "start": (pill_x, pill_y, pill_x + pill_w,
                      pill_y + pill_h),
            "plan": (18, 124, w - 18, 172) if row_y >= 180
                    else (0, 0, 0, 0),
        }

    def _on_dashboard_click(self, event) -> None:
        rects = getattr(self, "_today_rects", {}) or {}
        for name, action in (
                ("start", self._start_today),
                ("cover", lambda: self._open_cover_sheet(
                    self._current_deck_key(),
                    self.state.deck_display_name())),
                ("plan", self._open_plan_dialog)):
            box = rects.get(name)
            if box and box[0] <= event.x <= box[2] \
                    and box[1] <= event.y <= box[3]:
                action()
                return
        if event.y >= 118 and event.y < 180:
            self._open_plan_dialog()

    def _start_today(self) -> None:
        """One-tap smart session: mistakes + due + new, interleaved.
        Empty stays empty (rest-day message, never whole deck)."""
        rec = self.state.today_recommendation(self.study_plan)
        if not rec["total"]:
            self._flash_summary(self._t("today_none"))
            return
        if self._adjust_open:
            self._toggle_adjust()
        self._start_session("slide", 1,
                            cards_override=rec["cards"])
        self._refresh_summary()
        self._flash_summary(self._t(
            "today_started", count=rec["total"],
            mistakes=rec["mistakes"], due=rec["due"],
            new=rec["new"]))

    def _open_cover_sheet(self, deck_key: str, deck_name: str,
                          on_done=None) -> None:
        """Custom cover sheet: preview + colour swatches + icon
        row, Apple-spring buttons, no native pickers."""
        existing = getattr(self, "_cover_dialog", None)
        if existing is not None:
            try:
                existing.lift()
                return
            except Exception:
                self._cover_dialog = None
        window, body, header = self._sheet_dialog(
            "cover_title", "560x560")
        self._cover_dialog = window
        current = self._deck_cover(deck_key)
        picked = {"color": current["color"], "icon": current["icon"]}
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["cover"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        hint = self._t("cover_hint", name=deck_name[:40])
        tk.Label(body, text=hint, bg=COLORS["panel"],
                 fg=COLORS["muted"], font=self._ui_font(hint, 12),
                 wraplength=480, justify="left").pack(
                     anchor="w", pady=(14, 10))
        preview = tk.Canvas(body, width=84, height=84,
                            bg=COLORS["panel"],
                            highlightthickness=0, bd=0)
        preview.pack(pady=(2, 6))
        color_btns: dict = {}
        icon_btns: dict = {}

        def paint():
            preview.delete("all")
            hex_value = dict(flashdrill.DECK_COVER_COLORS)[
                picked["color"]]
            _round_rect(preview, 6, 6, 72, 72, 22,
                        fill=hex_value, outline="")
            draw_icon(preview, picked["icon"], 42, 42, 34,
                      "#ffffff")
            for name, btn in color_btns.items():
                btn.configure(
                    text="✓" if name == picked["color"] else " ")
            for name, btn in icon_btns.items():
                selected = name == picked["icon"]
                btn.configure(
                    fill=COLORS["accent"] if selected
                    else COLORS["badge"],
                    fg=COLORS["accent_fg"] if selected
                    else COLORS["fg"],
                    icon_color=COLORS["accent_fg"] if selected
                    else COLORS["fg"])

        def pick_color(name):
            picked["color"] = name
            paint()

        def pick_icon(name):
            picked["icon"] = name
            paint()

        label = self._t("cover_color")
        tk.Label(body, text=label, bg=COLORS["panel"],
                 fg=COLORS["fg"],
                 font=self._ui_font(label, 12, semibold=True)).pack(
                     anchor="w", pady=(8, 6))
        swatches = tk.Frame(body, bg=COLORS["panel"])
        swatches.pack(fill="x")
        for name, hex_value in flashdrill.DECK_COVER_COLORS:
            btn = AnimatedButton(
                swatches, self.animator, text=" ",
                command=lambda n=name: pick_color(n),
                fill=hex_value, fg="#ffffff", bg=COLORS["panel"],
                height=44, min_width=52, radius=14, bold=True)
            btn.pack(side="left", padx=(0, 8))
            color_btns[name] = btn
        label = self._t("cover_icon")
        tk.Label(body, text=label, bg=COLORS["panel"],
                 fg=COLORS["fg"],
                 font=self._ui_font(label, 12, semibold=True)).pack(
                     anchor="w", pady=(16, 6))
        icons_row = tk.Frame(body, bg=COLORS["panel"])
        icons_row.pack(fill="x")
        for name in flashdrill.DECK_COVER_ICONS:
            btn = AnimatedButton(
                icons_row, self.animator, text="",
                command=lambda n=name: pick_icon(n),
                fill=COLORS["badge"], bg=COLORS["panel"],
                height=44, min_width=52, radius=14, icon=name)
            btn.pack(side="left", padx=(0, 8))
            icon_btns[name] = btn

        def close():
            self._cover_dialog = None
            window.destroy()
            if on_done is not None:
                on_done()

        def save():
            self.deck_covers = flashdrill.set_deck_cover(
                self.deck_covers, deck_key,
                picked["color"], picked["icon"])
            self._save_deck_covers()
            self._draw_dashboard()
            close()
            self._flash_summary(self._t("cover_saved"))

        def reset():
            self.deck_covers = flashdrill.set_deck_cover(
                self.deck_covers, deck_key, None, None)
            self._save_deck_covers()
            self._draw_dashboard()
            close()
            self._flash_summary(self._t("cover_saved"))

        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(24, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("cover_reset"),
            command=reset, fill=COLORS["badge"], bg=COLORS["panel"],
            height=48, radius=RADIUS["pill"]).pack(
                side="left", padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=close, fill=COLORS["badge"], bg=COLORS["panel"],
            height=48, radius=RADIUS["pill"]).pack(
                side="left", padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cover_done"),
            command=save, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=48,
            bold=True, radius=RADIUS["pill"]).pack(
                side="left", fill="x", expand=True)
        paint()
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)

    def _toggle_favorite(self) -> None:
        session = self.session
        card = session.current if session is not None else None
        if card is None:
            return
        self.state.toggle_favorite(card)
        self._update_buttons()
        self._draw_dashboard()

    def _undo_grade(self) -> None:
        if self.session is None or not self.session.can_undo:
            return
        if self.practice_kind != "normal" or self.exam is not None \
                or self._exam_finished \
                or self._mc_current is not None:
            return  # no undo inside MC/exam/learn/typed/test
        self._hide_summary()
        try:
            undone = self.session.undo()
        except Exception:
            self._flash_summary(self._t("save_failed"))
            return
        if undone is not None:
            self.ent_typed.delete(0, "end")
            self._show_current("slide", -1)
            self._persist_session_resume()
            self._flash_summary(self._t("undo_done"))

    def _on_undo_key(self, event):
        focus = self.focus_get()
        if focus is not None and focus.winfo_class() in (
                "Entry", "Text", "TEntry"):
            return None
        self._undo_grade()
        return "break"

    def _on_search_key(self, _event):
        self._open_search()
        return "break"

    def _on_new_card_key(self, _event):
        self._open_new_card()
        return "break"

    def _jump_to_card(self, card) -> None:
        """Clear filters and land on ``card`` in a fresh session."""
        self._mode_index = 0
        self.seg_mode.select(0, animate=False)
        self.badge_mode.set_icon(CONTROL_ICONS["mode_all"])
        self.var_shuffle.set(False)
        self._refresh_tags()
        self.cmb_tag.current(0)
        self._refresh_status()
        self._start_session("slide", 1)
        if self.session is not None:
            for index, candidate in enumerate(self.session.cards):
                if candidate.id == card.id:
                    self.session.index = index
                    self.session.revealed = False
                    break
            self._show_current("slide", 1)
            self._persist_session_resume()
        self._refresh_summary()

    def _sheet_dialog(self, title_key: str, geometry: str):
        window = tk.Toplevel(self)
        window.title(self._t(title_key))
        window.configure(bg=COLORS["bg"])
        # Centre the sheet over the main window (v3.5.8) instead
        # of letting the window manager drop it in a corner.
        try:
            width, height = (int(part) for part in
                             geometry.lower().split("x", 1))
            x = self.winfo_rootx() + max(
                0, (self.winfo_width() - width) // 2)
            y = self.winfo_rooty() + max(
                0, (self.winfo_height() - height) // 2)
            window.geometry(f"{width}x{height}+{x}+{y}")
        except (ValueError, tk.TclError):
            window.geometry(geometry)
        window.transient(self)
        sheet = RoundedPanel(window, radius=RADIUS["sheet"],
                             bg=COLORS["bg"], inset=18)
        sheet.pack(fill="both", expand=True, padx=14, pady=14)
        body = tk.Frame(sheet.inner, bg=COLORS["panel"])
        body.pack(fill="both", expand=True, padx=20, pady=14)
        header = tk.Frame(body, bg=COLORS["panel"])
        header.pack(fill="x")
        title = self._t(title_key)
        tk.Label(header, text=letterspace(title), bg=COLORS["panel"],
                 fg=COLORS["fg"],
                 font=(text_font_family(title, FONT_SEMIBOLD, FONT_CJK),
                       13, "bold" if contains_cjk(title)
                       else "normal")).pack(side="left", pady=(4, 0))
        return window, body, header

    def _open_search(self) -> None:
        if self._search_dialog is not None:
            self._search_dialog.lift()
            return
        window, body, header = self._sheet_dialog("search_title", "640x620")
        self._search_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["search"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        entry = RoundedEntry(body, font=(FONT_CJK, 14), height=46,
                             fill=COLORS["card"], bg=COLORS["panel"],
                             radius=RADIUS["input"] + 4)
        entry.pack(fill="x", pady=(16, 6))
        hint = self._t("search_hint")
        lbl_hint = tk.Label(body, text=hint, bg=COLORS["panel"],
                            fg=COLORS["faint"],
                            font=self._ui_font(hint, 11))
        lbl_hint.pack(anchor="w")
        results_frame = tk.Frame(body, bg=COLORS["panel"])
        results_frame.pack(fill="both", expand=True, pady=(10, 0))
        scrollbar = tk.Scrollbar(results_frame, width=8,
                                 bg=COLORS["track"],
                                 troughcolor=COLORS["panel"],
                                 activebackground=COLORS["faint"],
                                 highlightthickness=0, bd=0)
        scrollbar.pack(side="right", fill="y")
        listbox = tk.Listbox(
            results_frame, font=self._ui_font("字", 13), bg=COLORS["card"],
            fg=COLORS["fg"], selectbackground=COLORS["accent"],
            selectforeground=COLORS["accent_fg"], relief="flat", bd=0,
            highlightthickness=1, highlightbackground=COLORS["hairline"],
            activestyle="none", yscrollcommand=scrollbar.set)
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=listbox.yview)
        self._search_entry = entry
        self._search_listbox = listbox
        self._search_hint_label = lbl_hint
        self._search_results: list = []

        def refresh(_event=None):
            query = entry.get().strip()
            self._search_results = self.state.search(query)
            listbox.delete(0, "end")
            for card in self._search_results:
                question = flashdrill.strip_images(
                    card.question).replace("\n", " ").strip() or "🖼"
                answer = flashdrill.strip_images(
                    card.answer).replace("\n", " ").strip()
                star = "★ " if self.state.is_favorite(card) else ""
                tags = " ".join("#" + t for t in card.tags)
                line = f"{star}{question}  →  {answer}"
                if tags:
                    line += f"   {tags}"
                listbox.insert("end", line[:110])
            if self._search_results:
                lbl_hint.configure(
                    text=self._t("search_count",
                                 count=len(self._search_results)))
                listbox.selection_set(0)
            else:
                lbl_hint.configure(text=self._t("search_empty"))

        def choose(_event=None):
            selection = listbox.curselection()
            if not selection:
                return
            card = self._search_results[selection[0]]
            close()
            self._jump_to_card(card)

        def close():
            self._search_dialog = None
            window.destroy()

        entry.bind("<KeyRelease>", refresh)
        entry.bind("<Return>", choose)
        listbox.bind("<Double-Button-1>", choose)
        listbox.bind("<Return>", choose)
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)
        refresh()
        entry.focus_set()

    def _open_new_card(self) -> None:
        if self._new_card_dialog is not None:
            self._new_card_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "new_card_title", "596x560")
        self._new_card_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["new_card"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        target = self.state.text_target_deck()
        target_text = self._t("photo_target", deck=target.name) \
            .split("，")[0].split(",")[0]
        tk.Label(body, text=target_text, bg=COLORS["panel"],
                 fg=COLORS["faint"],
                 font=self._ui_font(target_text, 11)).pack(
                     anchor="w", pady=(10, 0))
        entries = {}
        for key in ("new_card_question", "new_card_answer", "photo_tags"):
            label_text = self._t(key)
            tk.Label(body, text=letterspace(label_text),
                     bg=COLORS["panel"], fg=COLORS["faint"],
                     font=(text_font_family(label_text, FONT_SEMIBOLD,
                                            FONT_CJK),
                           TYPE_SCALE["label"],
                           "bold" if contains_cjk(label_text)
                           else "normal")).pack(anchor="w", pady=(16, 5))
            entry = RoundedEntry(body, font=(FONT_CJK, 14), height=46,
                                 fill=COLORS["card"], bg=COLORS["panel"],
                                 radius=RADIUS["input"] + 4)
            entry.pack(fill="x")
            entries[key] = entry
        self._new_card_entries = entries
        hint = tk.Label(body, text="", bg=COLORS["panel"],
                        fg=COLORS["red"],
                        font=self._ui_font(
                            self._t("new_card_required"), 11))
        hint.pack(anchor="w", pady=(10, 0))
        self._new_card_hint = hint
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(14, 0))
        btn_cancel = AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=self._close_new_card, height=48,
            radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=COLORS["panel"])
        btn_cancel.pack(side="left", padx=(0, 10))
        btn_save = AnimatedButton(
            actions, self.animator, text=self._t("new_card_save"),
            command=self._save_new_card, height=48, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"], fg=COLORS["accent_fg"],
            bg=COLORS["panel"], icon=CONTROL_ICONS["new_card"])
        btn_save.pack(side="left", fill="x", expand=True)
        entries["new_card_answer"].bind(
            "<Return>", lambda _e: self._save_new_card())
        window.bind("<Escape>", lambda _e: self._close_new_card())
        window.protocol("WM_DELETE_WINDOW", self._close_new_card)
        entries["new_card_question"].focus_set()
        window.grab_set()

    def _close_new_card(self) -> None:
        if self._new_card_dialog is not None:
            self._new_card_dialog.destroy()
            self._new_card_dialog = None

    def _save_new_card(self) -> None:
        entries = self._new_card_entries
        question = entries["new_card_question"].get().strip()
        answer = entries["new_card_answer"].get().strip()
        if not question or not answer:
            self._new_card_hint.configure(
                text=self._t("new_card_required"))
            entries["new_card_question" if not question
                    else "new_card_answer"].focus_set()
            return
        tags = parse_tag_input(entries["photo_tags"].get())
        try:
            deck, card = self.state.add_text_card(question, answer, tags)
        except (OSError, ValueError) as error:
            self._new_card_hint.configure(text=str(error))
            return
        self._close_new_card()
        self.settings["recent_decks"] = [
            str(p) for p in self.state.deck_paths]
        self._save_settings_quiet()
        self._jump_to_card(card)
        self._flash_summary(f"{self._t('new_card_saved')} · {deck.name}")

    # -- session summary sheet -------------------------------------------
    def _place_summary(self, height: float) -> None:
        card_w = self.card_outer.winfo_width()
        card_h = self.card_outer.winfo_height()
        inset = 18
        self.summary_panel.place(
            x=inset, y=max(0.0, card_h - height - inset - 10),
            width=max(10, card_w - 2 * inset), height=max(0.0, height))
        self.summary_panel.lift()

    def _show_summary(self) -> None:
        if self.session is None or not self.session.finished \
                or self.session.total == 0:
            return
        self._summary_open = True
        summary = self.session.summary()
        missed = summary["missed_cards"]
        self.btn_summary_missed.configure(
            state="normal" if missed else "disabled",
            text=self._t("summary_missed") if missed
            else self._t("summary_no_missed"))
        self._draw_summary()
        target = 252
        self._place_summary(0)
        self.animator.animate(
            "summary-height", 0.0, float(target), HEIGHT_MS, IOS_EASE,
            self._place_summary)

    def _hide_summary(self) -> None:
        if not self._summary_open:
            return
        self._summary_open = False
        current = self.summary_panel.winfo_height()
        self.animator.animate(
            "summary-height", float(current), 0.0, HEIGHT_MS, IOS_EASE,
            self._place_summary,
            on_done=lambda: self.summary_panel.place_forget())

    def _draw_summary(self) -> None:
        canvas = getattr(self, "summary_canvas", None)
        if canvas is None or self.session is None:
            return
        w = canvas.winfo_width()
        if w <= 10:
            return
        canvas.delete("all")
        summary = self.session.summary()
        metrics = [
            (self._t("summary_accuracy"),
             f"{summary['accuracy']:.0%}"),
            (self._t("summary_reviewed"),
             f"{summary['correct']}/{summary['reviewed']}"),
            (self._t("summary_time"), summary["elapsed_text"]),
        ]
        cell = min(150, w // 4)
        for i, (label, value) in enumerate(metrics):
            x = 4 + i * cell
            canvas.create_text(
                x, 26, anchor="w", text=value, fill=COLORS["fg"],
                font=(FONT_SEMIBOLD, 20) if i == 2
                else (FONT_DISPLAY, 24))
            canvas.create_text(x + 2, 52, anchor="w", text=label,
                               fill=COLORS["faint"],
                               font=self._ui_font(label, 10))
        # Grade distribution: four labelled bars.
        counts = summary["grade_counts"]
        peak = max(list(counts.values()) + [1])
        bar_x = 4 + 3 * cell + 16
        bar_w = max(80, w - bar_x - 44)
        tints = [COLORS["red"], COLORS["orange"],
                 COLORS["green"], COLORS["teal"]]
        keys = ("grade_again", "grade_hard", "grade_good", "grade_easy")
        for i, grade in enumerate((1, 2, 3, 4)):
            y = 14 + i * 27
            label = self._t(keys[i])
            canvas.create_text(bar_x, y + 7, anchor="w", text=label,
                               fill=COLORS["muted"],
                               font=self._ui_font(label, 10))
            track_x = bar_x + 86
            track_w = max(30, bar_w - 86)
            _round_rect(canvas, track_x, y, track_w, 14, 7,
                        fill=COLORS["track"], outline="")
            filled = track_w * counts[grade] / peak
            if filled > 0:
                _round_rect(canvas, track_x, y, max(14, filled), 14, 7,
                            fill=tints[i], outline="")
            canvas.create_text(track_x + track_w + 10, y + 7,
                               anchor="w", text=str(counts[grade]),
                               fill=COLORS["fg"], font=(FONT_NUM, 11))

    def _summary_again(self) -> None:
        self._hide_summary()
        self._start_session("slide", 1)

    def _summary_missed(self) -> None:
        if self.session is None:
            return
        missed = self.session.missed_cards
        if not missed:
            return
        self._hide_summary()
        self.session = SessionController(
            missed, self.state.stats,
            reverse=bool(self.var_reverse.get()),
            type_mode=bool(self.var_type.get()),
            on_grade=lambda *_: self.state.save_stats(),
            daily=self.state.daily)
        self.ent_typed.delete(0, "end")
        self._show_current("slide", 1)
        self._persist_session_resume()

    # -- panels / export -------------------------------------------------
    # -- v3.5 card library dialogs --------------------------------------
    def _current_card(self):
        session = self.session
        return session.current if session is not None else None

    def _after_library_change(self, card=None) -> None:
        self._refresh_tags()
        self._refresh_status()
        if card is not None:
            self._jump_to_card(card)
        else:
            self._start_session("fade")
        self._refresh_summary()
        self._draw_dashboard()

    def _open_edit_card(self, card=None) -> None:
        card = card or self._current_card()
        if card is None:
            return
        if self._edit_dialog is not None:
            self._edit_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "edit_card_title", "640x680")
        self._edit_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["edit_card"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        fields = {}
        specs = (("new_card_question", card.question, 3),
                 ("new_card_answer", card.answer, 3),
                 ("hint_field", card.hint, 2),
                 ("photo_tags", " ".join(card.tags), 1))
        for key, value, height in specs:
            label_text = self._t(key)
            tk.Label(body, text=letterspace(label_text),
                     bg=COLORS["panel"], fg=COLORS["faint"],
                     font=self._ui_font(label_text, 10,
                                        semibold=True)).pack(
                         anchor="w", pady=(14, 5))
            text = tk.Text(body, height=height, wrap="word",
                           font=(FONT_CJK, 14), bg=COLORS["card"],
                           fg=COLORS["fg"], relief="flat", bd=0,
                           highlightthickness=1,
                           highlightbackground=COLORS["hairline"],
                           padx=14, pady=10)
            text.insert("1.0", value)
            text.pack(fill="x")
            fields[key] = text
        hint = tk.Label(body, text="", bg=COLORS["panel"],
                        fg=COLORS["red"], font=self._ui_font("x", 11))
        hint.pack(anchor="w", pady=(8, 0))

        def close():
            self._edit_dialog = None
            window.destroy()

        def save():
            question = fields["new_card_question"].get(
                "1.0", "end").strip()
            answer = fields["new_card_answer"].get(
                "1.0", "end").strip()
            if not question or not answer:
                hint.configure(text=self._t("new_card_required"))
                return
            try:
                fresh = self.state.edit_card(
                    card, question, answer,
                    fields["hint_field"].get("1.0", "end").strip(),
                    parse_tag_input(
                        fields["photo_tags"].get("1.0", "end")))
            except (OSError, ValueError) as error:
                hint.configure(text=str(error))
                return
            close()
            self._after_library_change(fresh)
            self._flash_summary(self._t("card_saved"))

        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(12, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=close, height=48, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                side="left", padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("new_card_save"),
            command=save, height=48, bold=True, radius=RADIUS["pill"],
            fill=COLORS["accent"], fg=COLORS["accent_fg"],
            bg=COLORS["panel"],
            icon=CONTROL_ICONS["edit_card"]).pack(
                side="left", fill="x", expand=True)
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)
        fields["new_card_question"].focus_set()

    def _delete_current_card(self, card=None) -> None:
        card = card or self._current_card()
        if card is None:
            return

        def confirmed():
            try:
                self.state.delete_cards([card])
            except (OSError, ValueError) as error:
                self._show_notice(self._t("title"), str(error))
                return
            self._after_library_change()
            self._flash_summary(self._t("card_deleted"))
        self._confirm_sheet(self._t("delete_card"),
                            self._t("delete_confirm"), confirmed)

    def _open_browser(self) -> None:
        if self._browser_dialog is not None:
            self._browser_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "browser_title", "760x700")
        self._browser_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["browser"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        entry = RoundedEntry(body, font=(FONT_CJK, 14), height=46,
                             fill=COLORS["card"], bg=COLORS["panel"],
                             radius=RADIUS["input"] + 4)
        entry.pack(fill="x", pady=(16, 6))
        lbl_hint = tk.Label(body, text=self._t("browser_hint"),
                            bg=COLORS["panel"], fg=COLORS["faint"],
                            font=self._ui_font(
                                self._t("browser_hint"), 11))
        lbl_hint.pack(anchor="w")
        sort_row = tk.Frame(body, bg=COLORS["panel"])
        sort_row.pack(fill="x", pady=(10, 0))
        self._browser_sort = "added"
        self._browser_mastery = None
        sort_buttons = {}
        mastery_buttons = {}
        results_frame = tk.Frame(body, bg=COLORS["panel"])
        results_frame.pack(fill="both", expand=True, pady=(10, 0))
        scrollbar = tk.Scrollbar(
            results_frame, width=8, bg=COLORS["track"],
            troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0)
        scrollbar.pack(side="right", fill="y")
        listbox = tk.Listbox(
            results_frame, font=self._ui_font("字", 13), bg=COLORS["card"],
            fg=COLORS["fg"], selectbackground=COLORS["accent"],
            selectforeground=COLORS["accent_fg"], relief="flat", bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["hairline"],
            activestyle="none", selectmode="extended",
            yscrollcommand=scrollbar.set)
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=listbox.yview)
        self._browser_cards: list = []

        def refresh(_event=None):
            self._browser_cards = self.state.browser_cards(
                entry.get().strip(), self._browser_sort,
                mastery=self._browser_mastery)
            listbox.delete(0, "end")
            for card in self._browser_cards:
                rec = self.state.stats.get(card.id, {})
                acc = flashdrill.card_accuracy(rec)
                marks = ("★ " if rec.get("favorite") else "") + \
                    ("⚠ " if flashdrill.is_leech(rec) else "")
                question = flashdrill.strip_images(
                    card.question).replace("\n", " ").strip() or "🖼"
                meta = f"due {rec.get('due') or 'new'}"
                if acc is not None:
                    meta += f" · {acc:.0%}"
                tags = " ".join("#" + t for t in card.tags)
                listbox.insert(
                    "end",
                    f"{marks}{question}  →  "
                    f"{flashdrill.strip_images(card.answer).replace(chr(10), ' ')}"
                    f"   [{meta}] {tags}"[:130])
            for key, btn in sort_buttons.items():
                btn.configure(
                    fill=COLORS["accent"] if key == self._browser_sort
                    else COLORS["badge"],
                    fg=COLORS["accent_fg"] if key == self._browser_sort
                    else COLORS["fg"])
            for key, btn in mastery_buttons.items():
                btn.configure(
                    fill=COLORS["accent"]
                    if key == self._browser_mastery
                    else COLORS["badge"],
                    fg=COLORS["accent_fg"]
                    if key == self._browser_mastery
                    else COLORS["fg"])

        def set_sort(key):
            self._browser_sort = key
            refresh()

        for key in ("due", "accuracy", "added", "question"):
            btn = AnimatedButton(
                sort_row, self.animator,
                text=self._t(f"sort_{key}"),
                command=lambda k=key: set_sort(k), height=36,
                radius=RADIUS["pill"], fill=COLORS["badge"],
                bg=COLORS["panel"])
            btn.pack(side="left", padx=(0, 8))
            sort_buttons[key] = btn
        # v3.5.8: filter the browser by mastery bucket.
        mastery_row = tk.Frame(body, bg=COLORS["panel"])
        mastery_row.pack(fill="x", pady=(8, 0), before=results_frame)

        def set_mastery(key):
            self._browser_mastery = key
            refresh()

        for key, label_key in ((None, "mastery_all"),
                               ("unseen", "mastery_unseen"),
                               ("learning", "mastery_learning"),
                               ("mastered", "mastery_mastered")):
            btn = AnimatedButton(
                mastery_row, self.animator,
                text=self._t(label_key),
                command=lambda k=key: set_mastery(k), height=36,
                radius=RADIUS["pill"], fill=COLORS["badge"],
                bg=COLORS["panel"])
            btn.pack(side="left", padx=(0, 8))
            mastery_buttons[key] = btn

        def selected():
            return [self._browser_cards[i]
                    for i in listbox.curselection()]

        tag_entry = RoundedEntry(body, font=(FONT_CJK, 13), height=42,
                                 fill=COLORS["card"],
                                 bg=COLORS["panel"],
                                 radius=RADIUS["input"] + 4)
        tag_entry.pack(fill="x", pady=(10, 0))

        def close():
            self._browser_dialog = None
            window.destroy()

        def jump(_event=None):
            cards = selected()
            if cards:
                close()
                self._jump_to_card(cards[0])

        def bulk_favorite():
            cards = selected()
            if cards:
                self.state.bulk_favorite(cards)
                refresh()
                self._draw_dashboard()
                self._flash_summary(
                    self._t("bulk_done", count=len(cards)))

        def bulk_delete():
            cards = selected()
            if not cards:
                return

            def confirmed():
                try:
                    removed = self.state.delete_cards(cards)
                except (OSError, ValueError) as error:
                    self._show_notice(self._t("title"), str(error))
                    return
                refresh()
                self._after_library_change()
                self._flash_summary(
                    self._t("cards_deleted", count=removed))
            self._confirm_sheet(
                self._t("bulk_delete"),
                self._t("delete_many_confirm", count=len(cards)),
                confirmed)

        def bulk_tag():
            cards = selected()
            tags = parse_tag_input(tag_entry.get())
            if not cards or not tags:
                return
            try:
                self.state.bulk_add_tags(cards, tags)
            except (OSError, ValueError) as error:
                self._show_notice(self._t("title"), str(error))
                return
            tag_entry.delete(0, "end")
            refresh()
            self._refresh_tags()
            self._flash_summary(
                self._t("bulk_done", count=len(cards)))

        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(12, 0))
        for text_key, command in (
                ("bulk_favorite", bulk_favorite),
                ("bulk_tag", bulk_tag),
                ("bulk_delete", bulk_delete),
                ("edit_card", lambda: selected() and
                 (close(), self._open_edit_card(selected()[0]))),
                ("start", jump)):
            AnimatedButton(
                actions, self.animator, text=self._t(text_key),
                command=command, height=42, radius=RADIUS["pill"],
                fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                    side="left", fill="x", expand=True, padx=(0, 8))
        entry.bind("<KeyRelease>", refresh)
        listbox.bind("<Double-Button-1>", jump)
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)
        refresh()
        entry.focus_set()


    # -- v3.5.8 folders / mastery / Quizlet import -------------------
    def _folders(self) -> list[dict]:
        """Folders from settings (deck files are never touched)."""
        return flashdrill.clean_folders(self.settings.get("folders"))

    def _save_folders(self, folders: list[dict]) -> None:
        self.settings["folders"] = flashdrill.clean_folders(folders)
        self._save_settings_quiet()

    def _known_deck_paths(self) -> list[Path]:
        """Current + favourite + recent decks that still exist."""
        ordered: list[str] = []
        for path in ([str(p) for p in self.state.deck_paths]
                     + _clean_str_list(
                         self.settings.get("favorite_decks", []))
                     + _clean_str_list(
                         self.settings.get("deck_history", []))):
            if path not in ordered and Path(path).is_file():
                ordered.append(path)
        return [Path(p) for p in ordered]

    def _mastery_line(self, mastery: dict) -> str:
        return self._t(
            "mastery_line", unseen=mastery.get("unseen", 0),
            learning=mastery.get("learning", 0),
            mastered=mastery.get("mastered", 0),
            percent=round(100 * mastery.get("progress", 0.0)))

    def _mastery_bar(self, parent, mastery: dict):
        """Segmented unseen/learning/mastered progress bar."""
        canvas = tk.Canvas(parent, height=10, bg=COLORS["panel"],
                           highlightthickness=0, bd=0)

        def draw(_event=None):
            w = canvas.winfo_width()
            if w <= 4:
                return
            canvas.delete("all")
            _round_rect(canvas, 0, 1, w, 8, 4, fill=COLORS["track"],
                        outline="")
            fractions = mastery.get("fractions", {})
            x = 0.0
            for bucket, colour in (("learning", COLORS["orange"]),
                                   ("mastered", COLORS["green"])):
                width = w * fractions.get(bucket, 0.0)
                if width >= 3:
                    _round_rect(canvas, x, 1, width, 8, 4,
                                fill=colour, outline="")
                x += width

        canvas.bind("<Configure>", draw)
        return canvas

    def _practice_folder(self, folder: dict) -> None:
        """One tap: merged practice over every deck in the folder.

        Loading the deck files together means grading writes SM-2
        progress back through the shared stats (keyed by card id),
        so each deck sees the progress; deck files stay untouched.
        Duplicate cards across decks are practised once."""
        paths = [Path(k) for k in folder.get("decks", [])
                 if Path(k).exists()]
        if not paths or not flashdrill.folder_cards(
                folder, self.state.deck_entries(paths)):
            self._flash_summary(self._t("folder_no_decks"))
            return
        self._load(paths)
        seen: set[str] = set()
        merged = []
        for card in self.state.cards:
            if card.id not in seen:
                seen.add(card.id)
                merged.append(card)
        self.state.cards = merged
        self._refresh_tags()
        self._refresh_status()
        self._start_session("slide", 1)
        self._flash_summary(self._t(
            "folder_started", name=folder.get("name", ""),
            cards=len(merged)))

    def _open_folders(self) -> None:
        if self._folders_dialog is not None:
            self._folders_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "folders_title", "720x700")
        self._folders_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["folders"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))

        def close():
            self._folders_dialog = None
            window.destroy()

        def reopen():
            close()
            self._open_folders()

        # New-folder row: name + create (then pick decks in edit).
        create_row = tk.Frame(body, bg=COLORS["panel"])
        create_row.pack(fill="x", pady=(16, 6))
        name_entry = RoundedEntry(
            create_row, font=(FONT_CJK, 14), height=46,
            fill=COLORS["card"], bg=COLORS["panel"],
            radius=RADIUS["input"] + 4)
        name_entry.pack(side="left", fill="x", expand=True,
                        padx=(0, 10))

        def create():
            name = name_entry.get().strip() or self._t("folders")
            folders, folder = flashdrill.create_folder(
                self._folders(), name)
            self._save_folders(folders)
            close()
            self._open_folder_edit(folder["id"])

        AnimatedButton(
            create_row, self.animator, text=self._t("folder_new"),
            command=create, height=46, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"],
            icon=CONTROL_ICONS["folders"]).pack(side="left")
        hint = self._t("folder_name")
        tk.Label(body, text=hint, bg=COLORS["panel"],
                 fg=COLORS["faint"],
                 font=self._ui_font(hint, 11)).pack(anchor="w")

        folders = self._folders()
        if not folders:
            text = self._t("folder_empty")
            tk.Label(body, text=text, bg=COLORS["panel"],
                     fg=COLORS["muted"], wraplength=600,
                     justify="left",
                     font=self._ui_font(text, 13)).pack(
                         anchor="w", pady=24)
        summaries = self.state.folder_summaries(
            folders, self._known_deck_paths())
        for folder, summary in zip(folders, summaries):
            card = tk.Frame(body, bg=COLORS["panel"])
            card.pack(fill="x", pady=(14, 0))
            title = tk.Label(
                card, text=f"📁 {folder['name']}",
                bg=COLORS["panel"], fg=COLORS["fg"],
                font=self._ui_font(folder["name"], 15, True))
            title.pack(anchor="w")
            meta = self._t("folder_meta",
                           decks=summary["deck_count"],
                           cards=summary["cards"],
                           due=summary["due"]) + " · " + \
                self._mastery_line(summary["mastery"])
            tk.Label(card, text=meta, bg=COLORS["panel"],
                     fg=COLORS["muted"],
                     font=self._ui_font(meta, 12)).pack(anchor="w",
                                                        pady=(2, 6))
            self._mastery_bar(card, summary["mastery"]).pack(
                fill="x", pady=(0, 8))
            actions = tk.Frame(card, bg=COLORS["panel"])
            actions.pack(fill="x")

            def practice(f=folder):
                close()
                self._practice_folder(f)

            def edit(f=folder):
                close()
                self._open_folder_edit(f["id"])

            def delete(f=folder):
                self._save_folders(flashdrill.delete_folder(
                    self._folders(), f["id"]))
                self._flash_summary(self._t("folder_deleted"))
                reopen()

            AnimatedButton(
                actions, self.animator,
                text=self._t("folder_practice"), command=practice,
                height=42, bold=True, radius=RADIUS["pill"],
                fill=COLORS["accent"], fg=COLORS["accent_fg"],
                bg=COLORS["panel"],
                icon=CONTROL_ICONS["folder_practice"]).pack(
                    side="left", fill="x", expand=True, padx=(0, 8))
            AnimatedButton(
                actions, self.animator,
                text=self._t("folder_edit"), command=edit,
                height=42, radius=RADIUS["pill"],
                fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                    side="left", padx=(0, 8))
            AnimatedButton(
                actions, self.animator,
                text=self._t("folder_delete"), command=delete,
                height=42, radius=RADIUS["pill"],
                fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                    side="left")
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)
        name_entry.focus_set()

    def _open_folder_edit(self, folder_id: str) -> None:
        folder = flashdrill.find_folder(self._folders(), folder_id)
        if folder is None:
            return
        if self._folder_edit_dialog is not None:
            self._folder_edit_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "folders_title", "680x680")
        self._folder_edit_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["folders"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        members = set(folder["decks"])

        def close():
            self._folder_edit_dialog = None
            window.destroy()

        name_entry = RoundedEntry(
            body, font=(FONT_CJK, 15), height=50,
            fill=COLORS["card"], bg=COLORS["panel"],
            radius=RADIUS["input"] + 4)
        name_entry.pack(fill="x", pady=(16, 4))
        name_entry.insert(0, folder["name"])
        hint = self._t("folder_pick_decks")
        tk.Label(body, text=hint, bg=COLORS["panel"],
                 fg=COLORS["faint"],
                 font=self._ui_font(hint, 11)).pack(anchor="w",
                                                    pady=(0, 8))
        paths = self._known_deck_paths()
        entries = self.state.deck_entries(paths)
        if not paths:
            text = self._t("folder_decks_empty")
            tk.Label(body, text=text, bg=COLORS["panel"],
                     fg=COLORS["muted"],
                     font=self._ui_font(text, 13)).pack(pady=16)
        for path, entry in zip(paths[:14], entries[:14]):
            key = str(path)
            mastery = flashdrill.mastery_summary(
                entry["cards"], self.state.stats)
            row = tk.Frame(body, bg=COLORS["panel"])
            row.pack(fill="x", pady=4)
            label = (f"{'✓' if key in members else '○'} {path.name}"
                     f" · {len(entry['cards'])} · "
                     + self._mastery_line(mastery))
            holder = {}

            def toggle(k=key, p=path, m=mastery, h=holder):
                if k in members:
                    members.discard(k)
                else:
                    members.add(k)
                on = k in members
                h["btn"].configure(
                    text=(f"{'✓' if on else '○'} {p.name} · "
                          + self._mastery_line(m))[:72],
                    fill=COLORS["accent"] if on else COLORS["card"],
                    fg=COLORS["accent_fg"] if on else COLORS["fg"])

            btn = AnimatedButton(
                row, self.animator, text=label[:72], command=toggle,
                fill=COLORS["accent"] if key in members
                else COLORS["card"],
                fg=COLORS["accent_fg"] if key in members
                else COLORS["fg"],
                bg=COLORS["panel"], height=44, font_size=12,
                radius=RADIUS["pill"],
                icon=CONTROL_ICONS["decks"])
            holder["btn"] = btn
            btn.pack(fill="x")
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(16, 0))

        def save():
            folders = flashdrill.rename_folder(
                self._folders(), folder_id,
                name_entry.get().strip() or folder["name"])
            folders = flashdrill.set_folder_decks(
                folders, folder_id,
                [str(p) for p in paths if str(p) in members]
                + [k for k in folder["decks"]
                   if k in members
                   and k not in {str(p) for p in paths}])
            self._save_folders(folders)
            close()
            self._flash_summary(self._t("folder_saved"))
            self._open_folders()

        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=close, height=48, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                side="left", padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("folder_save"),
            command=save, height=48, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"]).pack(
                side="left", fill="x", expand=True)
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)
        name_entry.focus_set()

    def _open_quizlet_import(self) -> None:
        """Quizlet-format sheet: paste/file, separators, preview."""
        if self._quizlet_dialog is not None:
            self._quizlet_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "quizlet_title", "720x760")
        self._quizlet_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["import_quizlet"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))

        def close():
            self._quizlet_dialog = None
            window.destroy()

        hint = self._t("quizlet_hint")
        tk.Label(body, text=hint, bg=COLORS["panel"],
                 fg=COLORS["muted"], wraplength=620, justify="left",
                 font=self._ui_font(hint, 12)).pack(
                     anchor="w", pady=(14, 8))
        name_row = tk.Frame(body, bg=COLORS["panel"])
        name_row.pack(fill="x", pady=(0, 8))
        name_entry = RoundedEntry(
            name_row, font=(FONT_CJK, 14), height=44,
            fill=COLORS["card"], bg=COLORS["panel"],
            radius=RADIUS["input"] + 4)
        name_entry.pack(side="left", fill="x", expand=True,
                        padx=(0, 10))
        name_entry.insert(0, "Quizlet")
        text_box = tk.Text(
            body, height=7, wrap="word", font=(FONT_CJK, 13),
            bg=COLORS["card"], fg=COLORS["fg"],
            insertbackground=COLORS["fg"], relief="flat", bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["hairline"],
            highlightcolor=COLORS["accent"], padx=14, pady=10)
        text_box.pack(fill="x")

        def pick_file():
            chosen = filedialog.askopenfilename(
                title=self._t("quizlet_title"),
                filetypes=[("Text", "*.txt *.csv *.tsv"),
                           ("All files", "*.*")])
            if not chosen:
                return
            try:
                content = Path(chosen).read_text(
                    encoding="utf-8-sig")
            except (OSError, ValueError) as error:
                self._show_notice(self._t("title"), str(error))
                return
            text_box.delete("1.0", "end")
            text_box.insert("1.0", content)
            detected = flashdrill.detect_quizlet_separators(content)
            state["term"] = detected["term"]
            state["card"] = detected["card"]
            refresh()

        AnimatedButton(
            name_row, self.animator, text=self._t("quizlet_file"),
            command=pick_file, height=44, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["panel"],
            icon=CONTROL_ICONS["import_quizlet"]).pack(side="left")

        state = {"term": "tab", "card": "newline"}
        custom_entries = {}
        sep_buttons = {}

        def sep_row(label_key, kind, options):
            row = tk.Frame(body, bg=COLORS["panel"])
            row.pack(fill="x", pady=(10, 0))
            text = self._t(label_key)
            tk.Label(row, text=text, bg=COLORS["panel"],
                     fg=COLORS["fg"],
                     font=self._ui_font(text, 12, True)).pack(
                         side="left", padx=(0, 10))
            for value, key in options:
                def choose(k=kind, v=value):
                    state[k] = v
                    refresh()

                btn = AnimatedButton(
                    row, self.animator, text=self._t(key),
                    command=choose,
                    height=38, radius=RADIUS["pill"],
                    fill=COLORS["badge"], bg=COLORS["panel"],
                    font_size=12)
                btn.pack(side="left", padx=(0, 8))
                sep_buttons[(kind, value)] = btn
            entry = RoundedEntry(
                row, font=(FONT_CJK, 13), height=38,
                fill=COLORS["card"], bg=COLORS["panel"],
                radius=RADIUS["input"] + 4)
            entry.pack(side="left", fill="x", expand=True)
            custom_entries[kind] = entry
            entry.bind("<KeyRelease>", lambda _e: refresh())

        sep_row("quizlet_term_sep", "term",
                (("tab", "sep_tab"), ("comma", "sep_comma"),
                 ("custom", "sep_custom")))
        sep_row("quizlet_card_sep", "card",
                (("newline", "sep_newline"),
                 ("custom", "sep_custom")))
        custom_hint = self._t("sep_custom_hint")
        tk.Label(body, text=custom_hint, bg=COLORS["panel"],
                 fg=COLORS["faint"],
                 font=self._ui_font(custom_hint, 11)).pack(
                     anchor="w", pady=(4, 0))
        preview_label = tk.Label(
            body, bg=COLORS["panel"], fg=COLORS["fg"],
            font=self._ui_font("x", 13, True))
        preview_label.pack(anchor="w", pady=(14, 4))
        preview_box = tk.Label(
            body, bg=COLORS["card"], fg=COLORS["muted"],
            justify="left", anchor="nw", wraplength=620,
            font=self._ui_font("x", 12), padx=14, pady=10)
        preview_box.pack(fill="x")
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(16, 0))
        confirm_btn = AnimatedButton(
            actions, self.animator, command=lambda: confirm(),
            text=self._t("quizlet_confirm", count=0),
            height=50, bold=True, radius=RADIUS["pill"],
            fill=COLORS["accent"], fg=COLORS["accent_fg"],
            bg=COLORS["panel"])
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=close, height=50, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                side="left", padx=(0, 10))
        confirm_btn.pack(side="left", fill="x", expand=True)

        def separators():
            term = custom_entries["term"].get() \
                if state["term"] == "custom" else state["term"]
            card = custom_entries["card"].get() \
                if state["card"] == "custom" else state["card"]
            return term, card

        def refresh(_event=None):
            for (kind, value), btn in sep_buttons.items():
                on = state[kind] == value
                btn.configure(
                    fill=COLORS["accent"] if on else COLORS["badge"],
                    fg=COLORS["accent_fg"] if on else COLORS["fg"])
            term, card = separators()
            preview = flashdrill.quizlet_preview(
                text_box.get("1.0", "end"), term, card,
                existing=self.state.cards)
            total = preview["total"]
            preview_label.configure(text=self._t(
                "quizlet_preview" if total
                else "quizlet_preview_empty", count=total))
            lines = [f"{c.question}  →  {c.answer}"
                     for c in preview["cards"]]
            if preview["warnings"]:
                lines.append("⚠ " + preview["warnings"][0])
            preview_box.configure(
                text="\n".join(lines)[:900] or "—")
            confirm_btn.configure(text=self._t(
                "quizlet_confirm", count=total))

        def confirm():
            term, card = separators()
            try:
                deck, imported, warnings = \
                    self.state.import_quizlet_text(
                        text_box.get("1.0", "end"), term, card,
                        title=name_entry.get().strip() or "Quizlet")
            except (OSError, ValueError) as error:
                self._show_notice(self._t("title"), str(error))
                return
            if not imported:
                # Import always gives feedback, even on failure.
                self._flash_summary(self._t("quizlet_none"))
                preview_label.configure(
                    text=self._t("quizlet_none"))
                return
            close()
            self.settings["recent_decks"] = [
                str(p) for p in self.state.deck_paths]
            self._save_settings_quiet()
            self._after_library_change()
            message = self._t("quizlet_done", count=len(imported),
                              deck=deck.name)
            self._flash_summary(message)
            if warnings:
                self._show_text_dialog(
                    self._t("quizlet_title"),
                    message + "\n\n" + "\n".join(warnings))

        text_box.bind("<KeyRelease>", refresh)
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)
        refresh()
        text_box.focus_set()

    def _import_csv(self) -> None:
        chosen = filedialog.askopenfilename(
            title=self._t("import_title"),
            filetypes=[("CSV/TSV/Anki", "*.csv *.tsv *.txt"),
                       ("All files", "*.*")])
        if not chosen:
            return
        try:
            deck, imported, warnings = self.state.import_file(
                Path(chosen))
        except (OSError, ValueError) as error:
            self._show_notice(self._t("title"), str(error))
            return
        if not imported:
            body = self._t("import_none")
            if warnings:
                body += "\n\n" + "\n".join(warnings)
            self._show_text_dialog(self._t("import_title"), body)
            return
        self.settings["recent_decks"] = [
            str(p) for p in self.state.deck_paths]
        self._save_settings_quiet()
        self._after_library_change()
        message = self._t("import_done", count=len(imported),
                          deck=deck.name)
        self._flash_summary(message)
        if warnings:
            self._show_text_dialog(
                self._t("import_title"),
                message + "\n\n" + "\n".join(warnings))

    def _export_print(self) -> None:
        chosen = filedialog.asksaveasfilename(
            title=self._t("print_title"), defaultextension=".html",
            initialfile="cardmark-print.html",
            filetypes=[("HTML", "*.html"), ("All files", "*.*")])
        if not chosen:
            return
        Path(chosen).write_text(
            self.state.printable_html(
                self.language, self._selected_mode(),
                self._selected_tag()), encoding="utf-8")
        self._show_notice(
            self._t("title"),
            self._t("export_done",
                    cards=len(self.state.select(
                        self._selected_mode(), self._selected_tag())),
                    path=chosen))

    # -- v3.7.0 study plan / share pack / typing sprint ---------------
    def _plan_info(self) -> dict:
        return self.state.study_plan_forecast(self.study_plan)

    def _reminder_text(self, info: dict) -> str:
        reminder = info.get("reminder") or {}
        code = reminder.get("code", "rest")
        return self._t(
            f"reminder_{code}", streak=reminder.get("streak", 0),
            remaining=reminder.get("remaining", 0),
            due=reminder.get("due_today", 0),
            days=reminder.get("days_left")
            if reminder.get("days_left") is not None else "—")

    def _maybe_plan_reminder(self, info: dict) -> None:
        """Local reminder, at most once a day (no push, no nagging).

        Fires from the dashboard draw after the UI exists; the
        date stamp in settings keeps rapid redraws / theme
        rebuilds from repeating it.
        """
        plan = self.study_plan
        if not plan or not plan.get("reminder", True):
            return
        code = (info.get("reminder") or {}).get("code")
        if code not in ("streak_risk", "behind", "due_today"):
            return
        from datetime import date as _date
        today = _date.today().isoformat()
        if self.settings.get("plan_reminded_date") == today:
            return
        if getattr(self, "lbl_summary", None) is None:
            return
        self.settings["plan_reminded_date"] = today
        self._save_settings_quiet()
        self._flash_summary(self._reminder_text(info))

    def _open_plan_dialog(self) -> None:
        existing = getattr(self, "_plan_dialog", None)
        if existing is not None:
            try:
                existing.lift()
                return
            except Exception:
                self._plan_dialog = None
        window, body, header = self._sheet_dialog(
            "plan_title", "560x640")
        self._plan_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["study_plan"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        hint = self._t("plan_hint")
        tk.Label(body, text=hint, bg=COLORS["panel"],
                 fg=COLORS["muted"], font=self._ui_font(hint, 12),
                 wraplength=480, justify="left").pack(
                     anchor="w", pady=(14, 10))
        plan = self.study_plan or {}
        entries = {}
        for key, value in (
                ("plan_target", plan.get("target_date", "")),
                ("plan_daily_new", str(plan.get(
                    "daily_new", flashdrill.PLAN_DEFAULT_NEW))),
                ("plan_daily_review", str(plan.get(
                    "daily_review",
                    flashdrill.PLAN_DEFAULT_REVIEW)))):
            label = self._t(key)
            tk.Label(body, text=label, bg=COLORS["panel"],
                     fg=COLORS["fg"],
                     font=self._ui_font(label, 13)).pack(
                         anchor="w", pady=(8, 4))
            entry = RoundedEntry(
                body, font=(FONT_CJK, 16), height=48,
                fill=COLORS["card"], bg=COLORS["panel"],
                radius=RADIUS["input"] + 4)
            entry.pack(fill="x")
            entry.insert(0, value)
            entries[key] = entry
        reminder_var = tk.BooleanVar(
            value=bool(plan.get("reminder", True)))
        reminder_row = tk.Frame(body, bg=COLORS["panel"])
        reminder_row.pack(fill="x", pady=(14, 0))
        reminder_label = self._t("plan_reminder")
        tk.Label(reminder_row, text=reminder_label,
                 bg=COLORS["panel"], fg=COLORS["fg"],
                 font=self._ui_font(reminder_label, 13)).pack(
                     side="left")
        IOSSwitch(reminder_row, self.animator,
                  variable=reminder_var,
                  bg=COLORS["panel"]).pack(side="right")
        preview = tk.Label(body, bg=COLORS["panel"],
                           fg=COLORS["muted"], justify="left",
                           wraplength=480)
        preview.pack(anchor="w", pady=(16, 0))

        def draft_plan():
            return flashdrill.clean_study_plan({
                "target_date": entries["plan_target"].get().strip(),
                "daily_new": entries["plan_daily_new"].get(),
                "daily_review":
                    entries["plan_daily_review"].get(),
                "reminder": bool(reminder_var.get()),
            })

        def refresh_preview(_event=None):
            info = self.state.study_plan_forecast(draft_plan())
            if info["target_date"]:
                text = self._t(
                    "plan_forecast", target=info["target_date"],
                    days=info["days_left"],
                    finish=info["projected_finish"] or "—",
                    unseen=info["unseen"], due=info["due_today"])
            else:
                text = self._t(
                    "plan_forecast_no_target",
                    unseen=info["unseen"], due=info["due_today"],
                    finish=info["projected_finish"] or "—")
            status = self._t(f"plan_status_{info['status']}")
            today_line = self._t(
                "plan_today", done=info["today_done"],
                target=info["today_target"],
                new=info["new_quota"],
                review=info["review_quota"])
            preview.configure(
                text="\n".join(
                    part for part in (today_line, text, status)
                    if part),
                font=self._ui_font(text, 12))

        for entry in entries.values():
            entry.bind("<KeyRelease>", refresh_preview)
        refresh_preview()

        def close():
            self._plan_dialog = None
            window.destroy()

        def save():
            target = entries["plan_target"].get().strip()
            if target:
                try:
                    from datetime import date as _date
                    _date.fromisoformat(target)
                except ValueError:
                    preview.configure(
                        text=self._t("plan_bad_date"),
                        fg=COLORS["red"],
                        font=self._ui_font(
                            self._t("plan_bad_date"), 12))
                    return
            self.study_plan = draft_plan()
            if self.study_plan is None:
                self.settings.pop("study_plan", None)
            else:
                self.settings["study_plan"] = self.study_plan
            self._save_settings_quiet()
            close()
            self._draw_dashboard()
            self._flash_summary(self._t("plan_saved"))

        def clear():
            self.study_plan = None
            self.settings.pop("study_plan", None)
            self._save_settings_quiet()
            close()
            self._draw_dashboard()
            self._flash_summary(self._t("plan_cleared"))

        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(18, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=close, height=48, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                side="left", padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("plan_clear"),
            command=clear, height=48, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                side="left", padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("plan_save"),
            command=save, height=48, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"]).pack(
                side="left", fill="x", expand=True)
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)
        entries["plan_target"].focus_set()

    def _open_share_dialog(self) -> None:
        existing = getattr(self, "_share_dialog", None)
        if existing is not None:
            try:
                existing.lift()
                return
            except Exception:
                self._share_dialog = None
        window, body, header = self._sheet_dialog(
            "share_title", "560x680")
        self._share_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["share_pack"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        pack = self.state.make_share_pack()
        hint = self._t("share_hint")
        tk.Label(body, text=hint, bg=COLORS["panel"],
                 fg=COLORS["muted"], font=self._ui_font(hint, 12),
                 wraplength=480, justify="left").pack(
                     anchor="w", pady=(14, 8))
        current = self._t(
            "share_current", name=pack["name"],
            count=pack["card_count"],
            images=len(pack["images"]))
        tk.Label(body, text=current, bg=COLORS["panel"],
                 fg=COLORS["fg"],
                 font=self._ui_font(current, 13),
                 wraplength=480, justify="left").pack(
                     anchor="w", pady=(0, 12))

        def close():
            self._share_dialog = None
            window.destroy()

        def export_file():
            if not pack["card_count"]:
                self._flash_summary(self._t("share_empty"))
                return
            chosen = filedialog.asksaveasfilename(
                title=self._t("share_title"),
                defaultextension=".cardmark.json",
                initialfile=f"{pack['name']}.cardmark.json",
                filetypes=[("CardMark share pack",
                            "*.cardmark.json"),
                           ("JSON", "*.json"),
                           ("All files", "*.*")])
            if not chosen:
                return
            Path(chosen).write_text(
                flashdrill.share_pack_json(pack),
                encoding="utf-8")
            close()
            self._flash_summary(self._t(
                "share_exported", path=Path(chosen).name))

        def copy_text(text, done_key):
            self.clipboard_clear()
            self.clipboard_append(text)
            self.update()
            close()
            self._flash_summary(self._t(done_key))

        def copy_share_text():
            if not pack["card_count"]:
                self._flash_summary(self._t("share_empty"))
                return
            copy_text(flashdrill.share_text(
                pack, language=self.language),
                "share_copied_text")

        def copy_code():
            if not pack["card_count"]:
                self._flash_summary(self._t("share_empty"))
                return
            code = flashdrill.encode_share_code(pack)
            if len(code) > 8000:
                self._flash_summary(
                    self._t("share_code_too_big"))
                return
            copy_text(code, "share_copied_code")

        def import_file():
            chosen = filedialog.askopenfilename(
                title=self._t("share_title"),
                filetypes=[("CardMark share pack",
                            "*.cardmark.json"),
                           ("JSON", "*.json"),
                           ("All files", "*.*")])
            if not chosen:
                return
            try:
                parsed = flashdrill.parse_share_pack(
                    Path(chosen).read_text(encoding="utf-8"))
            except Exception as exc:
                self._show_notice(
                    self._t("share_title"),
                    self._t("share_bad", error=str(exc)))
                return
            close()
            self._open_share_preview(parsed)

        for key, command, primary in (
                ("share_export_file", export_file, True),
                ("share_copy_text", copy_share_text, False),
                ("share_copy_code", copy_code, False),
                ("share_import_file", import_file, False)):
            AnimatedButton(
                body, self.animator, text=self._t(key),
                command=command, height=48, bold=primary,
                radius=RADIUS["pill"],
                fill=COLORS["accent"] if primary
                else COLORS["badge"],
                fg=COLORS["accent_fg"] if primary
                else COLORS["fg"],
                bg=COLORS["panel"]).pack(fill="x", pady=(0, 10))
        paste_label = self._t("share_paste_hint")
        tk.Label(body, text=paste_label, bg=COLORS["panel"],
                 fg=COLORS["muted"],
                 font=self._ui_font(paste_label, 12)).pack(
                     anchor="w", pady=(6, 4))
        paste_entry = RoundedEntry(
            body, font=(FONT_CJK, 13), height=48,
            fill=COLORS["card"], bg=COLORS["panel"],
            radius=RADIUS["input"] + 4)
        paste_entry.pack(fill="x")

        def import_code():
            try:
                parsed = flashdrill.decode_share_code(
                    paste_entry.get())
            except Exception as exc:
                self._show_notice(
                    self._t("share_title"),
                    self._t("share_bad", error=str(exc)))
                return
            close()
            self._open_share_preview(parsed)

        paste_entry.bind("<Return>", lambda _e: import_code())
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(14, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=close, height=48, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["panel"]).pack(
                side="left", padx=(0, 10))
        AnimatedButton(
            actions, self.animator,
            text=self._t("share_paste_import"),
            command=import_code, height=48, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"]).pack(
                side="left", fill="x", expand=True)
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)

    def _open_share_preview(self, parsed: dict) -> None:
        """Custom confirm sheet: name/count/images/samples first,
        nothing is imported until the user confirms."""
        window, body, header = self._sheet_dialog(
            "share_preview_title", "560x520")
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["share_pack"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        preview = flashdrill.share_pack_preview(
            flashdrill.make_share_pack(
                parsed["cards"], parsed["name"],
                exported_at=parsed.get("exported_at") or None))
        lines = [self._t(
            "share_preview", name=parsed["name"],
            count=parsed["card_count"],
            images=len(parsed["images"]))]
        if preview["samples"]:
            lines.append(self._t(
                "share_preview_samples",
                samples=" · ".join(preview["samples"])))
        if parsed["images"]:
            lines.append(self._t("share_preview_images"))
        text = "\n\n".join(lines)
        tk.Label(body, text=text, bg=COLORS["panel"],
                 fg=COLORS["fg"], font=self._ui_font(text, 13),
                 wraplength=480, justify="left").pack(
                     anchor="w", pady=(18, 18))

        def confirm():
            target, cards = self.state.import_share_pack(parsed)
            window.destroy()
            self._refresh_tags()
            self._refresh_status()
            self._start_session("fade")
            self._draw_dashboard()
            self._flash_summary(self._t(
                "share_done", name=parsed["name"],
                count=len(cards), deck=target.name))

        AnimatedButton(
            body, self.animator,
            text=self._t("share_confirm",
                         count=parsed["card_count"]),
            command=confirm, height=52, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"]).pack(
                fill="x", pady=(0, 10))
        AnimatedButton(
            body, self.animator, text=self._t("cancel"),
            command=window.destroy, height=48,
            radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=COLORS["panel"]).pack(fill="x")
        window.bind("<Escape>", lambda _e: window.destroy())

    def _open_sprint(self) -> None:
        if getattr(self, "_sprint_dialog", None) is not None:
            try:
                self._sprint_dialog.lift()
                return
            except Exception:
                self._sprint_dialog = None
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        game = flashdrill.SprintGame(
            self._practice_cards(), rng=random.Random())
        if not game.pool:
            self._flash_summary(self._t("sprint_unavailable"))
            return
        self._sprint_game = game
        window, body, header = self._sheet_dialog(
            "sprint_title", "700x560")
        self._sprint_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["sprint"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        hint = self._t("sprint_hint")
        tk.Label(body, text=hint, bg=COLORS["panel"],
                 fg=COLORS["muted"], font=self._ui_font(hint, 12),
                 wraplength=600, justify="center").pack(
                     pady=(12, 4))
        self._sprint_status = tk.Label(
            body, bg=COLORS["panel"], fg=COLORS["muted"])
        self._sprint_status.pack(pady=(6, 4))
        self._sprint_prompt = tk.Label(
            body, bg=COLORS["card"], fg=COLORS["fg"],
            wraplength=580, justify="center", padx=24, pady=28)
        self._sprint_prompt.pack(fill="x", pady=(8, 4))
        self._sprint_feedback = tk.Label(
            body, bg=COLORS["panel"], fg=COLORS["muted"],
            wraplength=600, justify="center")
        self._sprint_feedback.pack(pady=(8, 2))
        entry_row = tk.Frame(body, bg=COLORS["panel"])
        entry_row.pack(fill="x", pady=(8, 0))
        answer_label = self._t("sprint_your_answer")
        tk.Label(entry_row, text=answer_label,
                 bg=COLORS["panel"], fg=COLORS["muted"],
                 font=self._ui_font(answer_label, 12)).pack(
                     side="left", padx=(0, 12))
        self._sprint_entry = RoundedEntry(
            entry_row, font=(FONT_CJK, 15), height=48,
            fill=COLORS["card"], bg=COLORS["panel"],
            radius=RADIUS["input"] + 6)
        self._sprint_entry.pack(side="left", fill="x",
                                expand=True)
        self._sprint_entry.bind(
            "<Return>", lambda _e: self._submit_sprint())
        self._sprint_submit_btn = AnimatedButton(
            entry_row, self.animator,
            text=self._t("sprint_submit"),
            command=self._submit_sprint, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"],
            height=48, bold=True, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["check_answer"])
        self._sprint_submit_btn.pack(side="left", padx=(12, 0))
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(14, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("sprint_skip"),
            command=self._skip_sprint, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator,
            text=self._t("sprint_restart"),
            command=self._restart_sprint, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["summary_again"]).pack(
                side="left", fill="x", expand=True, padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=self._close_sprint, fill=COLORS["badge"],
            bg=COLORS["panel"], height=46,
            radius=RADIUS["pill"]).pack(side="left", fill="x",
                                         expand=True)
        window.bind("<Escape>", lambda _e: self._close_sprint())
        window.protocol("WM_DELETE_WINDOW", self._close_sprint)
        self._refresh_sprint()
        self._sprint_entry.focus_set()
        self._sprint_tick()

    def _sprint_best(self) -> int:
        best = _clean_best(self.settings.get("sprint_best"))
        return int(best) if best is not None else 0

    def _record_sprint_best(self) -> bool:
        game = getattr(self, "_sprint_game", None)
        if game is None or game.score <= self._sprint_best():
            return False
        self.settings["sprint_best"] = game.score
        self._save_settings_quiet()
        return True

    def _refresh_sprint(self, feedback: str = "",
                        kind: str = "muted") -> None:
        game = getattr(self, "_sprint_game", None)
        if game is None or \
                getattr(self, "_sprint_dialog", None) is None:
            return
        text = self._t(
            "sprint_status",
            seconds=max(0, int(game.remaining + 0.999)),
            score=game.score, combo=game.combo,
            correct=game.correct)
        text += " · " + self._t(
            "sprint_best",
            score=max(self._sprint_best(), game.score))
        self._sprint_status.configure(
            text=text, font=self._ui_font(text, 14))
        prompt = flashdrill.speech_text(game.prompt) or game.prompt
        self._sprint_prompt.configure(
            text=prompt, font=self._ui_font(prompt, 20))
        if feedback:
            colour = {"good": COLORS["green"],
                      "bad": COLORS["red"],
                      "near": COLORS["orange"]}.get(
                          kind, COLORS["muted"])
            self._sprint_feedback.configure(
                text=feedback, fg=colour,
                font=self._ui_font(feedback, 13,
                                   semibold=kind != "muted"))

    def _sprint_tick(self) -> None:
        self._sprint_after = None
        game = getattr(self, "_sprint_game", None)
        if getattr(self, "_sprint_dialog", None) is None \
                or game is None:
            return
        if game.done:
            self._finish_sprint()
            return
        self._refresh_sprint()
        self._sprint_after = self._after(100, self._sprint_tick)

    def _submit_sprint(self) -> None:
        game = getattr(self, "_sprint_game", None)
        if game is None or game.done:
            return
        event = game.submit(self._sprint_entry.get())
        if event["result"] == "empty":
            self._refresh_sprint(self._t("typed_empty"), "near")
            return
        self._sprint_entry.delete(0, "end")
        if event["result"] == "correct":
            self._refresh_sprint(self._t(
                "sprint_correct", points=event["points"]), "good")
        elif event["result"] == "near":
            self._refresh_sprint(self._t(
                "sprint_near", points=event["points"],
                answer=event["expected"]), "near")
        else:
            self._refresh_sprint(self._t(
                "sprint_wrong", answer=event["expected"]), "bad")
        self._sprint_entry.focus_set()

    def _skip_sprint(self) -> None:
        game = getattr(self, "_sprint_game", None)
        if game is None or game.done:
            return
        event = game.skip()
        self._sprint_entry.delete(0, "end")
        self._refresh_sprint(self._t(
            "sprint_skipped", answer=event["expected"]), "muted")
        self._sprint_entry.focus_set()

    def _restart_sprint(self) -> None:
        self._record_sprint_best()
        game = flashdrill.SprintGame(
            self._practice_cards(), rng=random.Random())
        if not game.pool:
            self._close_sprint()
            self._flash_summary(self._t("sprint_unavailable"))
            return
        self._sprint_game = game
        self._sprint_entry.delete(0, "end")
        self._sprint_submit_btn.configure(state="normal")
        self._refresh_sprint(self._t("sprint_hint"), "muted")
        self._sprint_entry.focus_set()
        if getattr(self, "_sprint_after", None) is None:
            self._sprint_tick()

    def _finish_sprint(self) -> None:
        game = getattr(self, "_sprint_game", None)
        if game is None:
            return
        if getattr(self, "_sprint_after", None) is not None:
            try:
                self._cancel_after(self._sprint_after)
            except Exception:
                pass
            self._sprint_after = None
        report = game.report()
        is_record = self._record_sprint_best()
        text = self._t(
            "sprint_done", score=report["score"],
            correct=report["correct"],
            combo=report["best_combo"])
        text += "\n" + (self._t("sprint_record") + " "
                        if is_record else "") + self._t(
                            "sprint_best",
                            score=self._sprint_best())
        self._refresh_sprint(text, "good")
        self._sprint_submit_btn.configure(state="disabled")

    def _close_sprint(self) -> None:
        self._record_sprint_best()
        if getattr(self, "_sprint_after", None) is not None:
            try:
                self._cancel_after(self._sprint_after)
            except Exception:
                pass
            self._sprint_after = None
        if getattr(self, "_sprint_dialog", None) is not None:
            self._sprint_dialog.destroy()
            self._sprint_dialog = None
        self._sprint_game = None

    def _open_goal_dialog(self) -> None:
        window, body, header = self._sheet_dialog(
            "daily_goal_title", "440x340")
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["daily_goal"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        entry = RoundedEntry(body, font=(FONT_CJK, 18), height=52,
                             fill=COLORS["card"], bg=COLORS["panel"],
                             radius=RADIUS["input"] + 4)
        entry.pack(fill="x", pady=(22, 0))
        entry.insert(0, str(self.daily_goal))

        def save():
            self.daily_goal = flashdrill.clean_daily_goal(entry.get())
            self.settings["daily_goal"] = self.daily_goal
            self._save_settings_quiet()
            window.destroy()
            self._draw_dashboard()
            self._flash_summary(
                self._t("goal_saved", goal=self.daily_goal))

        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(18, 0))
        AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=window.destroy, height=48,
            radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=COLORS["panel"]).pack(side="left", padx=(0, 10))
        AnimatedButton(
            actions, self.animator, text=self._t("new_card_save"),
            command=save, height=48, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"]).pack(
                side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda _e: save())
        window.bind("<Escape>", lambda _e: window.destroy())
        entry.focus_set()

    def _fill_stats(self) -> int:
        stats = self.state.statistics()
        lines = [
            f"{self._t('stat_total')}: {stats['total']}    "
            f"{self._t('stat_reviewed')}: {stats['reviewed']}    "
            f"{self._t('stat_due')}: {stats['due']}    "
            f"{self._t('stat_missed')}: {stats['missed']}",
            f"{self._t('stat_accuracy')}: {stats['accuracy']:.0%} "
            f"({stats['right']}/{stats['right'] + stats['wrong']})    "
            f"{self._t('dashboard_streak')}: "
            f"{stats['dashboard']['streak_days']}    "
            f"{self._t('favorite')}: {stats['dashboard']['favorites']}",
        ]
        if stats["tags"]:
            lines.append(self._t("stat_tags") + ": " + "   ".join(
                f"#{tag} {count}" for tag, count in stats["tags"].items()))
        stats_text = "\n".join(lines)
        self.lbl_stats.configure(
            text=stats_text,
            font=self._ui_font(stats_text, TYPE_SCALE["body"]))
        return min(200, 62 + 24 * len(lines))

    def _place_stats(self, height: float) -> None:
        """Float the stats sheet over the card's lower edge.

        Overlaying (instead of packing) means opening statistics never
        squeezes the card — the focal point keeps its full height.
        """
        card_w = self.card_outer.winfo_width()
        card_h = self.card_outer.winfo_height()
        inset = 18
        self.stats_panel.place(
            x=inset, y=max(0.0, card_h - height - inset - 10),
            width=max(10, card_w - 2 * inset), height=max(0.0, height))
        self.stats_panel.lift()

    # -- dedicated Statistics page (v3.5.1) ------------------------------
    def _open_stats_page(self) -> None:
        """Independent Statistics page: today, goal %, streak, totals,
        accuracy, due, 12-week heatmap (with legend), 7-day bars.
        The home dashboard keeps only concise numbers."""
        existing = getattr(self, "_stats_page_window", None)
        if existing is not None:
            try:
                existing.lift()
                return
            except tk.TclError:
                pass
        window = tk.Toplevel(self)
        self._stats_page_window = window
        window.title(self._t("stats_page"))
        window.configure(bg=COLORS["bg"])
        window.geometry("920x1120")
        window.minsize(720, 720)
        window.transient(self)
        header = tk.Frame(window, bg=COLORS["bg"])
        header.pack(fill="x", padx=28, pady=(22, 4))
        self._stats_back_btn = AnimatedButton(
            header, self.animator, text=self._t("stats_back"),
            command=window.destroy, height=40, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["bg"],
            icon=CONTROL_ICONS["stats"])
        self._stats_back_btn.pack(side="left")
        title = self._t("stats_page")
        self._stats_title_label = tk.Label(
            header, text=letterspace(title), bg=COLORS["bg"],
            fg=COLORS["fg"],
            font=(text_font_family(title, FONT_SEMIBOLD, FONT_CJK),
                  20, "bold" if contains_cjk(title)
                  else "normal"))
        self._stats_title_label.pack(side="left", padx=(18, 0))
        canvas = tk.Canvas(window, bg=COLORS["bg"],
                           highlightthickness=0, bd=0, takefocus=1)
        canvas.pack(fill="both", expand=True, padx=12, pady=(4, 16))
        self._stats_page_canvas = canvas
        canvas.bind("<Configure>",
                    lambda _e: self._draw_stats_page(canvas))
        # v3.6.1: the badges panel made the page taller than some
        # screens — scroll instead of clipping the week chart.
        window.bind("<MouseWheel>", lambda e: canvas.yview_scroll(
            -1 if e.delta > 0 else 1, "units"))
        window.bind("<Button-4>",
                    lambda _e: canvas.yview_scroll(-1, "units"))
        window.bind("<Button-5>",
                    lambda _e: canvas.yview_scroll(1, "units"))
        # v3.6.2: keyboard scrolling too (PageUp/Down, arrows,
        # Home/End) — the badges panel made this page long.
        window.bind("<Prior>",
                    lambda _e: canvas.yview_scroll(-1, "pages"))
        window.bind("<Next>",
                    lambda _e: canvas.yview_scroll(1, "pages"))
        window.bind("<Up>",
                    lambda _e: canvas.yview_scroll(-3, "units"))
        window.bind("<Down>",
                    lambda _e: canvas.yview_scroll(3, "units"))
        window.bind("<Home>", lambda _e: canvas.yview_moveto(0))
        window.bind("<End>", lambda _e: canvas.yview_moveto(1))
        window.bind("<Escape>", lambda _e: window.destroy())
        canvas.focus_set()

        def _closed(_event=None):
            if getattr(self, "_stats_page_window", None) is window:
                self._stats_page_window = None
        window.bind("<Destroy>", _closed)
        self._after(30, lambda: self._draw_stats_page(canvas))

    def _refresh_stats_page_language(self) -> None:
        """An open Statistics page follows language switches."""
        window = getattr(self, "_stats_page_window", None)
        if window is None:
            return
        try:
            window.title(self._t("stats_page"))
            if self._stats_back_btn is not None:
                self._stats_back_btn.configure(
                    text=self._t("stats_back"))
            if self._stats_title_label is not None:
                title = self._t("stats_page")
                self._stats_title_label.configure(
                    text=letterspace(title),
                    font=(text_font_family(
                        title, FONT_SEMIBOLD, FONT_CJK), 20,
                        "bold" if contains_cjk(title) else "normal"))
            canvas = getattr(self, "_stats_page_canvas", None)
            if canvas is not None:
                self._draw_stats_page(canvas)
        except Exception:
            pass  # window died mid-switch; Destroy clears the ref

    def _match_best_seconds(self) -> Optional[float]:
        """Fastest finished Match game across pair counts."""
        best = None
        for key, value in (self.settings or {}).items():
            if not str(key).startswith("match_best_"):
                continue
            if (isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and value == value
                    and abs(value) != float("inf") and value > 0):
                best = value if best is None else min(best, value)
        return float(best) if best is not None else None

    def _draw_stats_page(self, canvas) -> None:
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w <= 10 or h <= 10:
            return
        canvas.delete("all")
        data = flashdrill.statistics_page_data(
            self.state.cards, self.state.stats, self.state.daily,
            self.daily_goal)
        pad = 24
        inner_w = w - 2 * pad
        # --- today + goal ring panel ---
        panel_h = 214
        _round_rect(canvas, pad, 8, inner_w, panel_h, RADIUS["panel"],
                    fill=COLORS["panel"], outline=COLORS["hairline"])
        weekdays = self._t("stats_weekdays").split() \
            if self.language == "en" else list(self._t("stats_weekdays"))
        weekday = weekdays[data["weekday"]] \
            if data["weekday"] < len(weekdays) else ""
        today_label = self._t("stats_today")
        canvas.create_text(
            pad + 34, 44, anchor="w", text=letterspace(today_label),
            fill=COLORS["faint"], font=self._ui_font(today_label, 11))
        date_text = self._t("stats_date", month=data["month"],
                            day=data["day"])
        canvas.create_text(
            pad + 34, 104, anchor="w", text=date_text,
            fill=COLORS["fg"],
            font=(text_font_family(date_text, FONT_DISPLAY, FONT_CJK), 52))
        weekday_text = self._t("stats_weekday", weekday=weekday)
        canvas.create_text(
            pad + 36, 152, anchor="w", text=weekday_text,
            fill=COLORS["muted"], font=self._ui_font(weekday_text, 16))
        done_text = self._t("stats_goal_done",
                            today=data["today_reviewed"],
                            goal=data["daily_goal"])
        canvas.create_text(
            pad + 36, 184, anchor="w", text=done_text,
            fill=COLORS["fg"], font=self._ui_font(done_text, 15))
        sub_text = (self._t("stats_goal_reached")
                    if data["goal_reached"] else
                    self._t("stats_goal_remaining",
                            count=data["goal_remaining"]))
        canvas.create_text(
            pad + 36, 206, anchor="w", text=sub_text,
            fill=COLORS["green"] if data["goal_reached"]
            else COLORS["muted"], font=self._ui_font(sub_text, 13))
        # progress ring (right side)
        ring_d = 168
        rx = pad + inner_w - ring_d - 44
        ry = 8 + (panel_h - ring_d) // 2
        canvas.create_oval(rx, ry, rx + ring_d, ry + ring_d,
                           outline=COLORS["track"], width=16)
        extent = -359.9 * data["goal_ratio"]
        if extent:
            canvas.create_arc(
                rx, ry, rx + ring_d, ry + ring_d, start=90,
                extent=extent, style="arc",
                outline=COLORS["green"] if data["goal_reached"]
                else COLORS["accent"], width=16)
        percent_text = f"{data['goal_percent']}%"
        canvas.create_text(
            rx + ring_d / 2, ry + ring_d / 2, text=percent_text,
            fill=COLORS["fg"], font=(FONT_DISPLAY, 40))
        # --- metric cards ---
        y = 8 + panel_h + 18
        metrics = [
            (self._t("stats_streak"),
             self._t("dashboard_days", days=data["streak_days"])),
            (self._t("stats_total_reviewed"),
             f"{data['total_reviewed']}"),
            (self._t("stats_accuracy"), f"{data['accuracy']:.0%}"),
            (self._t("stats_due"), f"{data['due']}"),
        ]
        gap = 14
        card_w = (inner_w - gap * 3) / 4
        for i, (label, value) in enumerate(metrics):
            x = pad + i * (card_w + gap)
            _round_rect(canvas, x, y, card_w, 104, RADIUS["panel"],
                        fill=COLORS["panel"], outline=COLORS["hairline"])
            canvas.create_text(
                x + card_w / 2, y + 38, text=value,
                fill=COLORS["fg"], font=(FONT_DISPLAY, 30))
            canvas.create_text(
                x + card_w / 2, y + 76, text=label,
                fill=COLORS["faint"], font=self._ui_font(label, 12))
        # --- achievement badges (v3.6.1) ---
        y += 104 + 18
        badges = self.state.achievement_badges(
            self._match_best_seconds())
        summary = flashdrill.achievement_summary(badges)
        badge_cols = 4
        badge_rows = (len(badges) + badge_cols - 1) // badge_cols
        cell_h = 74
        badges_h = 64 + badge_rows * cell_h + 14
        _round_rect(canvas, pad, y, inner_w, badges_h,
                    RADIUS["panel"], fill=COLORS["panel"],
                    outline=COLORS["hairline"])
        badges_label = self._t("badges_title")
        canvas.create_text(
            pad + 30, y + 32, anchor="w",
            text=letterspace(badges_label), fill=COLORS["fg"],
            font=self._ui_font(badges_label, 14))
        count_text = self._t("badges_count",
                             unlocked=summary["unlocked"],
                             total=summary["total"])
        canvas.create_text(
            pad + inner_w - 30, y + 32, anchor="e", text=count_text,
            fill=COLORS["muted"], font=self._ui_font(count_text, 12))
        cell_w = (inner_w - 48 - (badge_cols - 1) * 12) / badge_cols
        for i, badge in enumerate(badges):
            col, row = i % badge_cols, i // badge_cols
            x = pad + 24 + col * (cell_w + 12)
            cy = y + 56 + row * cell_h
            unlocked = badge["unlocked"]
            _round_rect(
                canvas, x, cy, cell_w, cell_h - 10, RADIUS["control"],
                fill=COLORS["badge"] if unlocked else COLORS["bg"],
                outline=COLORS["hairline"])
            canvas.create_text(
                x + 26, cy + 24, text=badge["icon"],
                fill=COLORS["fg"] if unlocked else COLORS["faint"],
                font=(FONT_DISPLAY, 20))
            name = self._t(f"badge_{badge['id']}")
            canvas.create_text(
                x + 48, cy + 17, anchor="w", text=name,
                fill=COLORS["fg"] if unlocked else COLORS["muted"],
                font=self._ui_font(name, 12, semibold=unlocked))
            if badge["kind"] == "match":
                detail = (self._t(
                    "badge_match_best",
                    seconds=f"{badge['current']:.0f}")
                    if badge["current"] else
                    self._t("badge_match_none"))
            else:
                detail = self._t("badge_progress",
                                 current=badge["current"],
                                 target=badge["target"])
            canvas.create_text(
                x + 48, cy + 37, anchor="w", text=detail,
                fill=COLORS["green"] if unlocked else COLORS["faint"],
                font=self._ui_font(detail, 11))
            bar_x, bar_w = x + 14, cell_w - 28
            _round_rect(canvas, bar_x, cy + cell_h - 24, bar_w, 5, 2,
                        fill=COLORS["track"], outline="")
            fill_w = bar_w * badge["progress"]
            if fill_w > 4:
                _round_rect(canvas, bar_x, cy + cell_h - 24, fill_w,
                            5, 2, fill=COLORS["green"]
                            if unlocked else COLORS["muted"],
                            outline="")
        # --- heatmap panel with legend ---
        y += badges_h + 18
        heat_h = 262
        _round_rect(canvas, pad, y, inner_w, heat_h, RADIUS["panel"],
                    fill=COLORS["panel"], outline=COLORS["hairline"])
        heat_label = self._t("heatmap")
        canvas.create_text(
            pad + 30, y + 30, anchor="w",
            text=letterspace(heat_label), fill=COLORS["fg"],
            font=self._ui_font(heat_label, 14))
        legend = self._t("stats_heatmap_legend")
        canvas.create_text(
            pad + 30, y + 56, anchor="w", text=legend,
            fill=COLORS["muted"], font=self._ui_font(legend, 12))
        shades = [COLORS["track"],
                  lerp_color(COLORS["track"], COLORS["green"], 0.35),
                  lerp_color(COLORS["track"], COLORS["green"], 0.6),
                  lerp_color(COLORS["track"], COLORS["green"], 0.85),
                  COLORS["green"]]
        cell = min(19, max(14, (inner_w - 160) // 12 - 4))
        cgap = 4
        grid_w = 12 * cell + 11 * cgap
        gx = pad + (inner_w - grid_w) / 2
        gy = y + 72
        for i, day in enumerate(data["heatmap"]):
            col, row = divmod(i, 7)
            cx = gx + col * (cell + cgap)
            cy = gy + row * (cell + cgap)
            _round_rect(canvas, cx, cy, cell, cell, 7,
                        fill=shades[day["level"]],
                        outline=COLORS["accent"] if day["is_today"]
                        else "")
        # legend swatches: 少 -> 多
        lx = gx
        ly = gy + 7 * (cell + cgap) + 8
        for level in range(5):
            _round_rect(canvas, lx + level * (cell + cgap), ly,
                        cell, 14, 5, fill=shades[level], outline="")
        # --- last 7 days bars ---
        y += heat_h + 18
        week_h = 196  # fixed; the page scrolls (v3.6.1)
        _round_rect(canvas, pad, y, inner_w, week_h, RADIUS["panel"],
                    fill=COLORS["panel"], outline=COLORS["hairline"])
        week_label = self._t("stats_week")
        canvas.create_text(
            pad + 30, y + 30, anchor="w",
            text=letterspace(week_label), fill=COLORS["fg"],
            font=self._ui_font(week_label, 14))
        week = data["week"]
        peak = max(1, max(d["reviewed"] for d in week))
        chart_x, chart_w = pad + 44, inner_w - 88
        base_y = y + week_h - 44
        top_y = y + 58
        slot = chart_w / 7
        bar_w = min(54, slot * 0.55)
        for i, day in enumerate(week):
            cx = chart_x + slot * i + slot / 2
            bar_h = (base_y - top_y) * day["reviewed"] / peak
            if bar_h > 0:
                _round_rect(canvas, cx - bar_w / 2, base_y - bar_h,
                            bar_w, bar_h, 9,
                            fill=COLORS["accent"] if day["is_today"]
                            else lerp_color(COLORS["track"],
                                            COLORS["green"], 0.65),
                            outline="")
            else:
                _round_rect(canvas, cx - bar_w / 2, base_y - 5,
                            bar_w, 5, 2, fill=COLORS["track"],
                            outline="")
            canvas.create_text(
                cx, base_y - bar_h - 14, text=str(day["reviewed"]),
                fill=COLORS["fg"], font=(FONT_NUM, 13))
            wd = weekdays[day["weekday"]] \
                if day["weekday"] < len(weekdays) else ""
            canvas.create_text(
                cx, base_y + 18, text=wd, fill=COLORS["faint"],
                font=self._ui_font(wd, 12))
        canvas.configure(scrollregion=(0, 0, w, y + week_h + 16))

    def _toggle_stats(self) -> None:
        if self._stats_open:
            self._stats_open = False
            current = self.stats_panel.winfo_height()
            self.animator.animate(
                "stats-height", float(current), 0.0, HEIGHT_MS, IOS_EASE,
                self._place_stats,
                on_done=lambda: self.stats_panel.place_forget())
            return
        self._stats_open = True
        target = self._fill_stats()
        self._place_stats(0)
        # Content slides in from the right as the sheet grows.
        self.lbl_stats.pack_configure(padx=(52, 24))
        self.animator.animate(
            "stats-slide", 52.0, 24.0, SLIDE_MS, IOS_EASE,
            lambda v: self.lbl_stats.pack_configure(padx=(int(v), 24)))
        self.animator.animate(
            "stats-height", 0.0, float(target), HEIGHT_MS, IOS_EASE,
            self._place_stats)

    def _show_text_dialog(self, title: str, body: str) -> None:
        window = tk.Toplevel(self)
        window.title(title)
        window.geometry("560x480")
        window.configure(bg=COLORS["bg"])
        sheet = RoundedPanel(window, radius=RADIUS["sheet"],
                             bg=COLORS["bg"], inset=18)
        sheet.pack(fill="both", expand=True, padx=14, pady=14)
        text = scrolledtext.ScrolledText(
            sheet.inner, wrap="word",
            font=self._ui_font(body, TYPE_SCALE["body"]),
            bg=COLORS["panel"], fg=COLORS["fg"], relief="flat",
            padx=14, pady=12, highlightthickness=0, bd=0)
        text.pack(fill="both", expand=True, padx=6, pady=6)
        text.insert("1.0", body)
        text.configure(state="disabled")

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
            initialfile=f"cardmark-export{extension}",
            filetypes=[("CSV", "*.csv"), ("TSV", "*.tsv"),
                       ("All files", "*.*")])
        if not chosen:
            return
        selected = self.state.select(self._selected_mode(),
                                     self._selected_tag())
        Path(chosen).write_text(
            flashdrill.export_cards(selected, fmt), encoding="utf-8")
        self._show_notice(
            self._t("title"),
            self._t("export_done", cards=len(selected), path=chosen))

    def _on_close(self) -> None:
        try:
            self.animator.finish_all()
            self._update_session_resume()
            self.state.save_stats()
            save_settings(self.settings, self.settings_file)
        finally:
            self.destroy()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cardmark",
        description="CardMark desktop GUI (Markdown flashcards, SM-2).")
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
