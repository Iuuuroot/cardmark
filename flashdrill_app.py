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
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime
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
                which=None) -> Optional[tuple[list, dict]]:
    """(argv, extra_env) to speak ``text``, or None if unavailable."""
    platform = sys.platform if platform is None else platform
    which = shutil.which if which is None else which
    clean = flashdrill.speech_text(text)
    if not clean:
        return None
    if platform.startswith("win"):
        script = (
            "Add-Type -AssemblyName System.Speech;"
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            "$want = $env:CARDMARK_TTS_LANG;"
            "foreach ($v in $s.GetInstalledVoices()) {"
            "  if ($v.VoiceInfo.Culture.Name -eq $want) {"
            "    $s.SelectVoice($v.VoiceInfo.Name); break } };"
            "$s.Speak($env:CARDMARK_TTS_TEXT)")
        exe = which("powershell") or which("pwsh") or "powershell"
        return ([exe, "-NoProfile", "-NonInteractive", "-Command", script],
                {"CARDMARK_TTS_TEXT": clean,
                 "CARDMARK_TTS_LANG": language})
    if platform == "darwin":
        voice = {"zh-TW": "Mei-Jia", "ja-JP": "Kyoko",
                 "ko-KR": "Yuna"}.get(language)
        argv = ["say"] + (["-v", voice] if voice else []) + [clean]
        return argv, {}
    for exe, args in (("spd-say", ["-l", language, "-w", clean]),
                      ("espeak-ng", ["-v", language, clean]),
                      ("espeak", ["-v", language, clean])):
        if which(exe):
            return [exe] + args, {}
    return None


def speak_text(text: str, language: Optional[str] = None,
               runner=None) -> bool:
    """Speak in a background thread; False when no voice is available."""
    clean = flashdrill.speech_text(text)
    if not clean:
        return False
    language = language or flashdrill.detect_speech_language(clean)
    built = tts_command(clean, language)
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
    },
    "en": {
        "title": "CARDMARK — Markdown Flashcard Drills",
        "open_files": "Open",
        "photo": "Photo / Image",
        "image": "Photo / Image",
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
        "mode_all": "All cards",
        "mode_due": "Due review",
        "mode_missed": "Missed cards",
        "tag": "Tag",
        "all_tags": "All tags",
        "shuffle": "Shuffle",
        "reverse": "Reverse",
        "type_answer": "Type answer",
        "reduce_motion": "Reduce motion",
        "start": "Start",
        "adjust": "Adjust",
        "more": "More",
        "reveal": "Show answer",
        "grade_again": "1 Again",
        "grade_hard": "2 Hard",
        "grade_good": "3 Good",
        "grade_easy": "4 Easy",
        "stats": "Statistics",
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
    },
}

MODES = ("all", "due", "missed", "favorites", "leeches")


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

        self.reviewed += 1
        self.hint_shown = False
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
            self.on_grade(card, 0, record)  # persist the restore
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
        self.daily: dict[str, dict] = flashdrill.load_daily(self.stats_file)

    # -- loading -------------------------------------------------------
    def load_paths(self, paths: Sequence[Path]) -> tuple[int, list[Path]]:
        """Load deck files/directories. Returns (card count, missing)."""
        files, missing = flashdrill.collect_deck_files([Path(p) for p in paths])
        cards, issues = flashdrill.load_decks(files)
        self.cards = cards
        self.issues = issues
        self.deck_paths = files
        self.stats = flashdrill.load_stats(self.stats_file, cards)
        self.daily = flashdrill.load_daily(self.stats_file)
        return len(cards), missing

    def load_builtin_examples(self) -> int:
        count, _ = self.load_paths(builtin_deck_paths())
        return count

    def save_stats(self) -> None:
        self.stats_file.parent.mkdir(parents=True, exist_ok=True)
        flashdrill.save_stats(self.stats, self.stats_file, daily=self.daily)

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
            "dashboard": self.dashboard(),
        }

    def dashboard(self) -> dict:
        return flashdrill.dashboard_stats(self.cards, self.stats, self.daily)

    def search(self, query: str) -> list[Card]:
        return flashdrill.search_cards(self.cards, query)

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
                      sort: str = "added") -> list[Card]:
        return flashdrill.sort_cards(
            flashdrill.search_cards(self.cards, query), self.stats, sort)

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
            target = (entry["anim"].target if entry["kind"] == "tween"
                      else entry["spring"].target)
            entry["on_update"](float(target))
            if entry["on_done"] is not None:
                entry["on_done"]()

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
        for key, entry in list(self._entries.items()):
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
        for key, entry in finished:
            if self._entries.get(key) is entry:
                del self._entries[key]
                if entry["on_done"] is not None:
                    entry["on_done"]()
        if self._entries:
            self._after_id = self._root.after(FRAME_MS, self._tick)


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
    """Unknown / missing theme settings fall back to light."""
    return name if name in THEMES else "light"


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
    "moon": (("curve", ((19.5, 15.5), (15.8, 18.6), (10.8, 18.9),
                         (6.9, 15.6), (4.9, 11.3), (6.4, 6.7),
                         (10.2, 4.2), (13.8, 4.3), (11.4, 7.2),
                         (11.2, 11.2), (13.6, 14.6), (16.8, 15.4),
                         (19.5, 15.5)), 0),),
}

# Which glyph each control wears — one registry, no ad-hoc choices.
CONTROL_ICONS = {
    "open_files": "doc", "open_folder": "folder", "photo": "camera",
    "image": "camera", "photo_capture": "camera",
    "image_upload": "image",
    "image_upload_many": "stack_images", "image_paste": "paste",
    "load_examples": "book", "start": "restart",
    "mode_all": "stack", "mode_due": "clock", "mode_missed": "missed",
    "tag": "tag", "language": "globe",
    "shuffle": "shuffle", "reverse": "reverse",
    "type_answer": "keyboard", "reduce_motion": "tortoise",
    "reveal": "eye", "reveal_done": "eye_slash",
    "grade_again": "grade_again", "grade_hard": "grade_hard",
    "grade_good": "grade_good", "grade_easy": "grade_easy",
    "stats": "chart", "export_csv": "export", "export_anki": "export",
    "check": "shield", "check_answer": "checkmark",
    "adjust": "sliders",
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
     "backup_export": "export", "backup_import": "doc",
    "mode_leeches": "missed", "library": "cards", "browser": "search",
    "edit_card": "paste", "delete_card": "missed",
    "import_csv": "doc", "print_export": "export",
    "daily_goal": "target",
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
                 bg: Optional[str] = None) -> None:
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
        self._icon_scale = 1.0
        self._key = f"btn-{id(self)}"
        super().__init__(master, height=height, bg=bg or COLORS["bg"],
                         highlightthickness=0, bd=0, cursor="hand2")
        self._fit_width()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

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
            icon_cx = w / 2 - text_w / 2 - 4 - self._icon_size / 2
            if self._dot:
                icon_cx -= 7
            colour = COLORS["faint"] if disabled else \
                (self._icon_color or fg)
            # The glyph rides the press scale — one physical object.
            draw_icon(self, self._icon, icon_cx, h / 2, self._icon_size,
                      colour,
                      secondary=lerp_color(colour, fill, 0.45),
                      scale=self._scale * self._icon_scale)
        self.create_text(text_x, h / 2, text=self._text, fill=fg,
                         font=self._font)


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
        super().__init__(master, width=width, height=self.HEIGHT,
                         bg=bg or COLORS["bg"], highlightthickness=0, bd=0,
                         cursor="hand2")
        self.bind("<Configure>", self._on_resize)
        self.bind("<ButtonPress-1>", self._on_press)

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
        self._key = f"sw-{id(self)}"
        super().__init__(master, height=self.HEIGHT, bg=bg or COLORS["bg"],
                         highlightthickness=0, bd=0, cursor="hand2")
        self._fit_width()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)

    def configure(self, **kwargs):  # type: ignore[override]
        if "text" in kwargs:
            self._text = kwargs.pop("text")
            self._fit_width()
        if kwargs:
            super().configure(**kwargs)
        self._draw()

    config = configure

    def _fit_width(self) -> None:
        label_w = _text_width(self, self._text, (FONT_MEDIUM, 11)) \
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
            self.variable.set(bool(value))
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

    def _on_release(self, _event) -> None:
        self._press_x = None
        self.animator.animate(f"{self._key}-stretch", self._stretch, 0.0,
                              PRESS_OUT_MS, IOS_EASE, self._set_stretch)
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
                             fill=COLORS["muted"], font=(FONT_MEDIUM, 11))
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
            self, font=font or (FONT, 14), bg=self._fill,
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
        self.hover = selected if selected >= 0 else 0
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
        self._content_w = width
        self._content_h = int(2 * MENU_PAD + len(self.items) * MENU_ROW_H
                              + 9 * len(self.separator_after))
        margin = int(MENU_SHADOW)
        self._margin = margin
        total_w = width + 2 * margin
        total_h = self._content_h + 2 * margin
        # Position inside the main window, under the anchor button.
        app.update_idletasks()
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
        self.bind("<Escape>", lambda _e: self.close())
        self.bind("<Up>", lambda _e: self._move(-1))
        self.bind("<Down>", lambda _e: self._move(1))
        self.bind("<Return>", lambda _e: self._choose(self.hover))
        self.bind("<FocusOut>", self._on_focus_out)
        app.bind_all("<ButtonPress-1>", self._on_outside, add="+")
        app.bind("<Configure>", self._on_app_resize, add="+")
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

    # -- geometry --------------------------------------------------------
    def _row_rects(self, scale: float):
        """(index, x, y, w, h) per row at the given entrance scale."""
        margin = self._margin
        # Anchor the scale at the shell's top-left (near the button).
        ox, oy = margin, margin
        rects = []
        y = MENU_PAD
        for index in range(len(self.items)):
            rects.append((index,
                          ox + MENU_PAD * scale,
                          oy + y * scale,
                          (self._content_w - 2 * MENU_PAD) * scale,
                          MENU_ROW_H * scale))
            y += MENU_ROW_H
            if index in self.separator_after:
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

    # -- interaction -----------------------------------------------------
    def _index_at(self, event) -> int:
        scale = 0.92 + 0.08 * clamp(self._progress)
        for index, rx, ry, rw, rh in self._row_rects(scale):
            if rx <= event.x <= rx + rw and ry <= event.y <= ry + rh:
                return index
        return -1

    def set_hover(self, index: int) -> None:
        """Move the highlight (mouse, keyboard, and smoke tests)."""
        if 0 <= index < len(self.items) and index != self.hover:
            self.hover = index
            self._draw()

    def _move(self, delta: int) -> None:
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
        self.after(60, lambda: None if self._closed else self.close())

    def _choose(self, index: int) -> None:
        if not (0 <= index < len(self.items)):
            return
        command = self.items[index][3]
        self.close()
        if command is not None:
            self.app.after(10, command)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self.animator.cancel(self._key)
        # Global handlers check _closed and go quiet; removing them
        # would clobber the app's own bindings, so they stay inert.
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
        self._key = f"dropdown-{id(self)}"
        super().__init__(master, width=width, height=height,
                         bg=bg or COLORS["panel"],
                         highlightthickness=0, bd=0, cursor="hand2")
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", lambda _e: self._set_hover(1.0))
        self.bind("<Leave>", lambda _e: self._set_hover(0.0))
        self.bind("<ButtonPress-1>", lambda _e: self._open())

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
        if self.language not in STRINGS:
            self.language = "zh"
        self._reduce_motion = bool(self.settings.get("reduce_motion", False))
        self.theme = apply_theme(self.settings.get("theme", "light"))
        self.daily_goal = flashdrill.clean_daily_goal(
            self.settings.get("daily_goal",
                              flashdrill.DEFAULT_DAILY_GOAL))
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
        self._browser_dialog = None
        self._edit_dialog = None

        self._build_ui()
        # Ctrl+V pastes a clipboard image into a new card — but never
        # hijacks text paste inside entries (see _on_paste_key).
        self.bind_all("<Control-v>", self._on_paste_key)
        self.bind_all("<Control-V>", self._on_paste_key)
        self._apply_language()
        self._restore_recent_or_examples()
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
        self.minsize(760, 680)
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
        ttk.Label(heading, text=letterspace("Flashcards · SM-2"),
                  style="Kicker.TLabel").pack(anchor="w")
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

        # One slim toolbar: open / photo-image / adjust / start.  Else
        # lives in the collapsible adjust panel below, so the main
        # screen is header, card, answer, grades, progress — nothing
        # competing with the card.
        toolbar = ttk.Frame(self, padding=(page, 24, page, 0))
        toolbar.pack(fill="x")
        self.btn_open = AnimatedButton(
            toolbar, anim, command=self._open_files, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["open_files"])
        self.btn_open.pack(side="left", padx=(0, SPACE["item"]))
        self.btn_image = AnimatedButton(
            toolbar, anim, command=self._show_image_menu, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["image"])
        self.btn_image.pack(side="left", padx=(0, SPACE["item"]))
        self.btn_photo = self.btn_image  # v2.8 name, kept as alias
        self.btn_search = AnimatedButton(
            toolbar, anim, command=self._open_search, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["search"])
        self.btn_search.pack(side="left", padx=(0, SPACE["item"]))
        self.btn_new_card = AnimatedButton(
            toolbar, anim, command=self._open_new_card, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["new_card"])
        self.btn_new_card.pack(side="left", padx=(0, SPACE["item"]))
        self.btn_decks = AnimatedButton(
            toolbar, anim, command=self._open_decks, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["decks"])
        self.btn_decks.pack(side="left", padx=(0, SPACE["item"]))
        self.btn_stats_page = AnimatedButton(
            toolbar, anim, command=self._open_stats_page, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["stats"])
        self.btn_stats_page.pack(side="left", padx=(0, SPACE["item"]))
        self.btn_adjust = AnimatedButton(
            toolbar, anim, command=self._toggle_adjust, height=38,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["adjust"])
        self.btn_adjust.pack(side="left")
        self.btn_start = AnimatedButton(
            toolbar, anim, command=lambda: self._start_session("slide", 1),
            bold=True, height=38, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["start"])
        self.btn_start.pack(side="right")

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

        # Dashboard strip (v3.5.1): concise numbers only — due /
        # total / accuracy / streak + goal bar.  The 12-week
        # heatmap lives on the dedicated Statistics page now.
        self.dashboard = tk.Canvas(
            self, height=118, bg=COLORS["bg"], highlightthickness=0, bd=0)
        self.dashboard.pack(fill="x", padx=page, pady=(10, 0))
        self.dashboard.bind("<Configure>", lambda _e: self._draw_dashboard())

        # Adjust panel — white, height-morphing, Apple Settings rows.
        # Default collapsed; opening it never moves the buttons below
        # the card, it only borrows card height.
        self.adjust_panel = RoundedPanel(
            self, radius=RADIUS["panel"], height=0)
        # Not packed at all while collapsed — zero pixels, no seam.
        panel = tk.Frame(self.adjust_panel.inner, bg=COLORS["panel"])
        panel.pack(fill="both", expand=True, padx=8, pady=4)
        white = COLORS["panel"]

        def row(parent):
            frame = tk.Frame(parent, bg=white)
            frame.pack(fill="x", pady=5)
            return frame

        def divider(parent):
            tk.Frame(parent, bg=COLORS["hairline"], height=1).pack(
                fill="x", pady=3)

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
            mode_row, anim, ["", "", "", "", ""], selected=0,
            command=self._on_mode, width=524, bg=white)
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
            btn.pack(side="left", padx=(14, 0))
        divider(panel)
        practice_row = row(panel)
        _badge, self.lbl_practice, _ = row_label(
            practice_row, CONTROL_ICONS["multiple_choice"],
            "multiple_choice")
        self.btn_mc = AnimatedButton(
            practice_row, anim, command=self._toggle_multiple_choice,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["multiple_choice"])
        self.btn_exam = AnimatedButton(
            practice_row, anim, command=self._open_exam_dialog,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["exam"])
        self.btn_backup_export = AnimatedButton(
            practice_row, anim, command=self._export_backup,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["backup_export"])
        self.btn_backup_import = AnimatedButton(
            practice_row, anim, command=self._import_backup,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["backup_import"])
        for btn in (self.btn_mc, self.btn_exam,
                    self.btn_backup_export, self.btn_backup_import):
            btn.pack(side="left", padx=(14, 0))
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
        self.btn_goal = AnimatedButton(
            library_row, anim, command=self._open_goal_dialog,
            height=36, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=white, icon=CONTROL_ICONS["daily_goal"])
        for btn in (self.btn_browser, self.btn_edit_card,
                    self.btn_delete_card, self.btn_import_csv,
                    self.btn_print, self.btn_goal):
            btn.pack(side="left", padx=(12, 0))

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
            state="disabled",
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
        # v3.4.3: clicking the card body deliberately does nothing
        # (no reveal, no press/flip animation) — only the
        # Show-answer button (or Space) reveals the answer.
        self._layout_card()

        # Multiple-choice options (v3.4.0): 2x2 pill grid under the
        # card, shown only in MC / exam practice.  Packed on demand.
        self.mc_frame = ttk.Frame(self, padding=(page, 0, page, 12))
        self.lbl_mc = ttk.Label(self.mc_frame, style="Subtitle.TLabel")
        self.lbl_mc.pack(anchor="w", pady=(0, 8))
        self.mc_buttons: list[AnimatedButton] = []
        for r in range(2):
            mc_row = ttk.Frame(self.mc_frame)
            mc_row.pack(fill="x", pady=(0, 8) if r == 0 else 0)
            for c in range(2):
                index = r * 2 + c
                btn = AnimatedButton(
                    mc_row, anim,
                    command=lambda i=index: self._answer_mc(i),
                    fill=COLORS["panel"], fg=COLORS["fg"], height=46,
                    font_size=12, radius=RADIUS["pill"])
                btn.pack(side="left", fill="x", expand=True,
                         padx=(0, 12) if c == 0 else 0)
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
        hint_row.pack(fill="x", pady=(0, 10))
        self.btn_hint = AnimatedButton(
            hint_row, anim, command=self._show_hint, height=44,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["hint"])
        self.btn_hint.pack(side="left", fill="x", expand=True,
                           padx=(0, 12))
        self.btn_next = AnimatedButton(
            hint_row, anim, command=self._next_card, height=44,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["next_card"])
        self.btn_next.pack(side="left", fill="x", expand=True,
                           padx=(0, 12))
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
        self.btn_speak_a.pack(side="left", fill="x", expand=True)
        grade_row = ttk.Frame(actions)
        grade_row.pack(fill="x")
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
            font=(FONT, TYPE_SCALE["body"]), justify="left", anchor="nw")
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

        # Keyboard shortcuts (ignored while typing) ----------------------
        self.bind("<space>", self._on_space)
        for key in ("1", "2", "3", "4"):
            self.bind(key, lambda e, g=int(key): self._on_grade_key(e, g))
        self.bind_all("<Control-z>", lambda e: self._on_undo_key(e))
        self.bind_all("<Control-Z>", lambda e: self._on_undo_key(e))
        self.bind("<KeyPress-u>", lambda e: self._on_undo_key(e))
        self.bind_all("<Control-f>", lambda e: self._on_search_key(e))
        self.bind_all("<Control-n>", lambda e: self._on_new_card_key(e))
        self.bind("<Right>", self._on_next_key)
        self.bind("<KeyPress-n>", self._on_next_key)
        self.bind("<KeyPress-h>", self._on_hint_key)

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
        inset = 14
        text_w = max(10.0, card_w - 2 * inset)
        self.txt_card.place(x=x + inset, y=y + inset, width=text_w,
                            height=max(10, h - 10 - 2 * inset))
        self.txt_card.configure(bg=face)

    def _on_window_resize(self, event) -> None:
        if event.widget is not self:
            return
        deco = getattr(self, "_header_deco", None)
        if deco is None:
            return
        if event.width < 900 and deco.winfo_ismapped():
            deco.pack_forget()
        elif event.width >= 900 and not deco.winfo_ismapped():
            deco.pack(side="right", padx=(0, 18),
                      after=self.seg_language)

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
                self.after_cancel(self._photo_resize_after)
            self._photo_resize_after = self.after(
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
        """Flip / directional slide / fade the card around a re-render."""
        self._card_token += 1
        token = self._card_token
        if kind is None or self._reduce_motion:
            self.animator.cancel("card-dx")
            self.animator.cancel("card-fade")
            self.animator.cancel("card-scale")
            self._card_dx, self._card_scale = 0.0, 1.0
            render()
            self._set_card_fade(1.0)
            return
        if kind == "flip":
            def midpoint():
                if token != self._card_token:
                    return
                render()
                self.animator.animate(
                    "card-scale", self._card_scale, 1.0, FLIP_HALF_MS + 30,
                    IOS_EASE, self._set_card_scale)
            self.animator.animate(
                "card-scale", self._card_scale, 0.04, FLIP_HALF_MS,
                EASE_IN, self._set_card_scale, on_done=midpoint)
            return
        # Directional slide: old content drifts out, new slides in from
        # the side the user is travelling toward, fading throughout.
        slide = 30.0 if kind == "slide" else 10.0

        def swap():
            if token != self._card_token:
                return
            render()
            self._card_dx = direction * slide
            self._set_card_fade(0.0)
            self.animator.animate("card-dx", self._card_dx, 0.0, SLIDE_MS,
                                  IOS_EASE, self._set_card_dx)
            self.animator.animate("card-fade", 0.0, 1.0, SLIDE_MS,
                                  IOS_EASE, self._set_card_fade)

        self.animator.animate("card-dx", self._card_dx, -direction * 16.0,
                              120, EASE_IN, self._set_card_dx)
        self.animator.animate("card-fade", self._card_fade, 0.0, 120,
                              EASE_IN, self._set_card_fade, on_done=swap)

    def _morph_height(self, frame, target: int, on_done=None) -> None:
        """Smoothly grow/collapse a packed panel instead of snapping."""
        current = frame.winfo_height() if frame.winfo_ismapped() else 0
        self.animator.animate(
            f"height-{id(frame)}", float(current), float(target),
            HEIGHT_MS, IOS_EASE,
            lambda v: frame.configure(height=max(0, int(v))),
            on_done=on_done)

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
        self.btn_open.configure(text=self._t("open_files"))
        self.btn_image.configure(text=self._t("image"))
        self.btn_folder.configure(text=self._t("open_folder"))
        self.btn_examples.configure(text=self._t("load_examples"))
        self.seg_mode.set_options(
            [(self._t(f"mode_{m}"), CONTROL_ICONS[f"mode_{m}"])
             for m in MODES], selected=self._mode_index)
        self.badge_mode.set_icon(
            CONTROL_ICONS[f"mode_{MODES[self._mode_index]}"])
        self.btn_adjust.configure(text=self._t("adjust"))
        self.btn_theme.configure(
            text=self._t(f"theme_{self.theme}"),
            icon=CONTROL_ICONS[f"theme_{self.theme}"])
        self.btn_search.configure(text=self._t("search"))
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
                           (self.lbl_library, "library")):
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
        self.btn_start.configure(text=self._t("start"))
        self.btn_reveal.configure(text=letterspace(self._t("reveal")))
        self.btn_hint.configure(text=self._t("hint"))
        self.btn_next.configure(text=self._t("next_card"))
        self.btn_decks.configure(text=self._t("decks"))
        self.btn_speak_q.configure(text=self._t("speak_question"))
        self.btn_speak_a.configure(text=self._t("speak_answer"))
        self.btn_mc.configure(text=self._t("multiple_choice"))
        self.btn_exam.configure(text=self._t("exam"))
        self.btn_backup_export.configure(text=self._t("backup_export"))
        self.btn_backup_import.configure(text=self._t("backup_import"))
        self.btn_browser.configure(text=self._t("browser"))
        self.btn_edit_card.configure(text=self._t("edit_card"))
        self.btn_delete_card.configure(text=self._t("delete_card"))
        self.btn_import_csv.configure(text=self._t("import_csv"))
        self.btn_print.configure(text=self._t("print_export"))
        self.btn_goal.configure(text=self._t("daily_goal"))
        practice = self._t("multiple_choice")
        self.lbl_practice.configure(
            text=letterspace(practice),
            font=(text_font_family(practice, FONT_SEMIBOLD, FONT_CJK),
                  TYPE_SCALE["label"],
                  "bold" if contains_cjk(practice) else "normal"))
        self._refresh_mc_panel()
        for btn, key in zip(self.grade_buttons,
                            ("grade_again", "grade_hard",
                             "grade_good", "grade_easy")):
            btn.configure(text=self._t(key))
        self.btn_stats.configure(text=self._t("stats"))
        self.btn_stats_page.configure(text=self._t("stats_page"))
        self.btn_export_csv.configure(text=self._t("export_csv"))
        self.btn_export_anki.configure(text=self._t("export_anki"))
        self.btn_check.configure(text=self._t("check"))
        typed_text = self._t("your_answer")
        self.lbl_typed.configure(
            text=typed_text,
            font=self._ui_font(typed_text, TYPE_SCALE["body"]))
        self.btn_check_typed.configure(text=self._t("check_answer"))
        self._refresh_tags()
        self._refresh_status()
        self._refresh_summary()
        if self._stats_open:
            self._fill_stats()
        self._show_current(transition, direction)

    # -- adjust panel / summary -------------------------------------------
    ADJUST_HEIGHT = 388

    def _toggle_adjust(self) -> None:
        self._adjust_open = not self._adjust_open
        if self._adjust_open:
            self.adjust_panel.configure(height=0)
            self.adjust_panel.pack(fill="x", padx=SPACE["page"],
                                   pady=(12, 4), before=self.card_outer)
            self._morph_height(self.adjust_panel, self.ADJUST_HEIGHT)
        else:
            self._morph_height(
                self.adjust_panel, 0,
                on_done=lambda: self.adjust_panel.pack_forget())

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
        """Flip light/night instantly, persist, keep session state."""
        self.theme = apply_theme(
            "night" if self.theme == "light" else "light")
        self.settings["theme"] = self.theme
        save_settings(self.settings, self.settings_file)
        self._rebuild_ui()

    def _rebuild_ui(self) -> None:
        """Recreate every widget so stored fills pick up new tokens.

        Session, deck, mode and option variables survive; only the
        widget tree is rebuilt.  Adjust/stats/summary overlays close.
        """
        keep = {}
        for name in ("var_shuffle", "var_reverse", "var_type"):
            var = getattr(self, name, None)
            keep[name] = bool(var.get()) if var is not None else False
        self.animator.cancel_all()  # springs point at dying widgets
        for child in list(self.winfo_children()):
            child.destroy()
        self._adjust_open = False
        self._stats_open = False
        self._summary_open = False
        self._typed_open = False
        self._image_popover = None
        self._tag_popover = None
        self._card_icons = []
        self._card_photos = []
        self._card_dx = self._card_dy = 0.0
        self._card_fade = 1.0
        self._card_scale = 1.0
        self.configure(bg=COLORS["bg"])
        self._build_ui()
        for name, value in keep.items():
            getattr(self, name).set(value)
        self._apply_language()
        self.update_idletasks()
        self._layout_card()
        self._draw_dashboard()
        if self.exam is not None and not self.exam.done:
            self._exam_after = self.after(250, self._exam_tick)

    def _on_language(self, index: int) -> None:
        direction = 1 if index == 1 else -1
        self.language = "zh" if index == 0 else "en"
        self.settings["language"] = self.language
        save_settings(self.settings, self.settings_file)
        self._apply_language("slide", direction)

    def _on_mode(self, index: int) -> None:
        direction = 1 if index > self._mode_index else -1
        self._mode_index = index
        self.badge_mode.set_icon(CONTROL_ICONS[f"mode_{MODES[index]}"])
        self.badge_mode.set_active(True)
        self.after(650, lambda: self.badge_mode.set_active(False))
        self._start_session("slide", direction)
        self._refresh_summary()

    def _on_reverse(self) -> None:
        if self.session is not None:
            self.session.reverse = bool(self.var_reverse.get())
            self.session.revealed = False
            self._show_current("flip")

    def _on_reduce_motion(self) -> None:
        self._reduce_motion = bool(self.var_reduce.get())
        self.settings["reduce_motion"] = self._reduce_motion
        save_settings(self.settings, self.settings_file)
        if self._reduce_motion:
            self.animator.finish_all()
            self._card_dx, self._card_scale = 0.0, 1.0
            self._set_card_fade(1.0)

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
                self._t("title"), "\n".join(str(p) for p in missing))
        if self.state.deck_paths:
            self.settings["recent_decks"] = [
                str(p) for p in self.state.deck_paths]
            builtin = {str(p.resolve())
                       for p in builtin_deck_paths()}
            history = [str(p) for p in self.state.deck_paths
                       if str(Path(p).resolve()) not in builtin]
            for old in self.settings.get("deck_history", []):
                if old not in history:
                    history.append(old)
            self.settings["deck_history"] = history[:12]
            save_settings(self.settings, self.settings_file)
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
        self.lbl_summary.configure(
            text=text, font=self._ui_font(text, 11))
        self.after(4000, self._refresh_summary)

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
        save_settings(self.settings, self.settings_file)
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

    def _selected_tag(self) -> Optional[str]:
        index = self.cmb_tag.current()
        if 0 <= index < len(self._tag_values):
            return self._tag_values[index]
        return None

    # -- session ---------------------------------------------------------
    def _start_session(self, transition: Optional[str] = "slide",
                       direction: int = 1,
                       _kind: str = "normal") -> None:
        if _kind == "normal":
            self.practice_kind = "normal"
            self.exam = None
            if self._exam_after is not None:
                try:
                    self.after_cancel(self._exam_after)
                except Exception:
                    pass
                self._exam_after = None
            if hasattr(self, "lbl_exam"):
                self.lbl_exam.configure(text="")
        self._mc_current = None
        self._mc_answered = False
        self._mc_feedback = ""
        self._hide_summary()
        self.session = self.state.start_session(
            mode=self._selected_mode(),
            tag=self._selected_tag(),
            shuffle=bool(self.var_shuffle.get()),
            reverse=bool(self.var_reverse.get()),
            type_mode=bool(self.var_type.get()),
        )
        self.ent_typed.delete(0, "end")
        self._show_current(transition, direction)

    def _toggle_typed(self) -> None:
        want_open = bool(self.var_type.get())
        if self.session is not None:
            self.session.type_mode = want_open
        if want_open == self._typed_open:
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
            chunks.extend(self._content_chunks(
                session.prompt, card.source, None))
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
        active = session is not None and not session.finished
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
            and self.practice_kind == "normal" else "disabled")
        if hasattr(self, "btn_speak_q"):
            self.btn_speak_q.configure(
                state="normal" if active else "disabled")
            self.btn_speak_a.configure(
                state="normal" if active and session.revealed
                else "disabled")
            if self.practice_kind in ("mc", "exam") \
                    and self._mc_current is not None:
                # Options are the answer path; reveal/grades would
                # let a pick be gamed after seeing the answer.
                self.btn_reveal.configure(state="disabled")
                for btn in self.grade_buttons:
                    btn.configure(state="disabled")

    def _typing(self, event) -> bool:
        return isinstance(event.widget, tk.Entry)

    def _on_space(self, event) -> None:
        # Keyboard equivalent of the Show-answer button (reveal
        # only, never hide); card clicks do nothing (v3.4.3).
        if self._typing(event):
            return
        if self.practice_kind in ("mc", "exam") \
                and self._mc_current is not None:
            return
        self._reveal()

    def _on_grade_key(self, event, grade: int) -> None:
        if not self._typing(event):
            self._grade(grade)

    def _reveal(self) -> None:
        if self.session is not None and self.session.reveal():
            self._show_current("flip")

    def _show_hint(self) -> None:
        if self.session is not None and not self.session.revealed:
            self.session.show_hint(self.language)
            self._show_current("fade")

    def _next_card(self) -> None:
        """下一題: skip without grading (no stats recorded)."""
        if self.session is not None and self.session.skip():
            self.ent_typed.delete(0, "end")
            self._hide_summary()
            self._show_current("slide", 1)
            if self.session.finished:
                if self.exam is not None:
                    self._finish_exam()
                else:
                    delay = 0 if self._reduce_motion else SLIDE_MS + 60
                    self.after(delay, self._show_summary)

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

    def _check_typed(self) -> None:
        if self.session is None or self.session.finished:
            return
        self.session.check_typed(self.ent_typed.get())
        self._show_current("flip")

    def _grade(self, grade: int) -> None:
        if self.session is None:
            return
        card = self.session.current
        record = self.session.grade(grade)  # saves stats via callback
        if record is None:
            return
        if self.exam is not None and card is not None:
            self.exam.answer(card, grade >= 3)
        self.ent_typed.delete(0, "end")
        self._show_current("slide", 1)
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
                self.after(delay, self._show_summary)

    # -- v3.4.0: TTS / multiple choice / exam / decks / backup --------
    def _speak(self, which: str) -> None:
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
        if len(self.state.cards) < 2:
            self._flash_summary(self._t("mc_unavailable"))
            return
        self.practice_kind = "mc"
        self.exam = None
        if self._adjust_open:
            self._toggle_adjust()  # give the card its height back
        self._start_session("fade", _kind="mc")
        if self._mc_current is None and self.session is not None \
                and not self.session.finished:
            self._flash_summary(self._t("mc_unavailable"))

    def _refresh_mc_panel(self) -> None:
        frame = getattr(self, "mc_frame", None)
        if frame is None:
            return
        session = self.session
        card = session.current if session is not None else None
        if self.practice_kind not in ("mc", "exam") or card is None:
            frame.pack_forget()
            if card is None:
                self._mc_current = None
            return
        if self._mc_current is None or \
                self._mc_current.get("card_id") != card.id:
            built = flashdrill.make_multiple_choice(
                card, self.state.cards, reverse=session.reverse,
                rng=random.Random())
            self._mc_current = ({"card_id": card.id, **built}
                                if built else None)
            self._mc_answered = False
            if built is None:
                frame.pack_forget()
                return
        options = self._mc_current["options"]
        title = self._mc_feedback or self._t("mc_title")
        self.lbl_mc.configure(text=title, font=self._ui_font(title, 11))
        for i, btn in enumerate(self.mc_buttons):
            if i < len(options):
                text = options[i].replace("\n", " ")
                if len(text) > 44:
                    text = text[:43] + "…"
                btn.configure(text=f"{'ABCD'[i]}. {text}",
                              state="disabled" if self._mc_answered
                              else "normal")
                if not self._mc_answered:
                    btn.fill = COLORS["panel"]
                    btn.fg = COLORS["fg"]
                    btn._draw()
            else:
                btn.configure(text="", state="disabled")
        if not frame.winfo_ismapped():
            frame.pack(fill="x", padx=SPACE["page"],
                       before=self.actions_frame)

    def _answer_mc(self, index: int) -> None:
        session = self.session
        if session is None or self._mc_current is None \
                or self._mc_answered:
            return
        card = session.current
        if card is None or index >= len(self._mc_current["options"]):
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
        self.after(delay, lambda: self._commit_mc(card, correct))

    def _commit_mc(self, card, correct: bool) -> None:
        session = self.session
        if session is None or session.current is not card:
            return
        if self.exam is not None:
            self.exam.answer(card, correct)
        session.answer_multiple_choice(correct)
        self._mc_current = None
        self._mc_answered = False
        self._show_current("slide", 1)
        if session.finished:
            if self.exam is not None:
                self._finish_exam()
            else:
                delay = 0 if self._reduce_motion else SLIDE_MS + 60
                self.after(delay, self._show_summary)

    def _open_exam_dialog(self) -> None:
        if self._exam_dialog is not None:
            self._exam_dialog.lift()
            return
        if not self.state.cards:
            self._flash_summary(self._t("mc_unavailable"))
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
            cards = list(self.state.cards)
            random.shuffle(cards)
        cards = cards[:max(1, count)]
        if self._adjust_open:
            self._toggle_adjust()
        self.practice_kind = "exam"
        self.exam = flashdrill.ExamSession(cards, minutes=minutes)
        self._mc_current = None
        self._mc_feedback = ""
        self._hide_summary()
        self.session = SessionController(
            cards, self.state.stats,
            reverse=bool(self.var_reverse.get()),
            on_grade=lambda *_: self.state.save_stats(),
            daily=self.state.daily)
        self._show_current("slide", 1)
        self._exam_tick()

    def _exam_tick(self) -> None:
        exam = self.exam
        if exam is None:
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
        self._exam_after = self.after(250, self._exam_tick)

    def _finish_exam(self, time_up: bool = False) -> None:
        exam = self.exam
        if exam is None:
            return
        report = exam.finish()
        self.exam = None
        self.practice_kind = "normal"
        if self._exam_after is not None:
            try:
                self.after_cancel(self._exam_after)
            except Exception:
                pass
            self._exam_after = None
        self.lbl_exam.configure(text="")
        self.mc_frame.pack_forget()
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
                self.practice_kind = "normal"
                self.session = SessionController(
                    missed, self.state.stats,
                    reverse=bool(self.var_reverse.get()),
                    on_grade=lambda *_: self.state.save_stats(),
                    daily=self.state.daily)
                self._show_current("slide", 1)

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
        window, body, header = self._sheet_dialog("decks_title", "680x640")
        self._decks_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["decks"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        favorites = list(self.settings.get("favorite_decks", []))
        history = list(self.settings.get("deck_history", []))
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
            row = tk.Frame(body, bg=COLORS["panel"])
            row.pack(fill="x", pady=5)
            meta = self._t("deck_meta", cards=cards_n, due=due_n)
            label = f"{path.name} · {meta} · {section}"
            load_btn = AnimatedButton(
                row, self.animator, text=label[:58],
                command=lambda p=path: (close(), self._load([p])),
                fill=COLORS["card"], bg=COLORS["panel"], height=44,
                font_size=12, radius=RADIUS["pill"],
                icon=CONTROL_ICONS["decks"])
            load_btn.pack(side="left", fill="x", expand=True,
                          padx=(0, 10))
            starred = path_text in favorites

            def toggle(p=path_text):
                favs = list(self.settings.get("favorite_decks", []))
                if p in favs:
                    favs.remove(p)
                else:
                    favs.insert(0, p)
                self.settings["favorite_decks"] = favs[:20]
                save_settings(self.settings, self.settings_file)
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
        window.bind("<Escape>", lambda _e: close())
        window.protocol("WM_DELETE_WINDOW", close)

    def _backup_settings(self) -> dict:
        keep = ("language", "theme", "reduce_motion", "daily_goal",
                "deck_history", "favorite_decks")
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
            messagebox.showwarning(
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
            settings = self.state.apply_backup(backup, mode)
            for key in ("language", "theme", "reduce_motion",
                        "deck_history", "favorite_decks"):
                if key in settings:
                    self.settings[key] = settings[key]
            save_settings(self.settings, self.settings_file)
            if settings.get("language") in STRINGS:
                self.language = settings["language"]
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
        # v3.5.1: no heatmap here — metrics span the full strip.
        metrics_w = w - 24
        cell = metrics_w / len(metrics)
        for i, (label, value, glyph) in enumerate(metrics):
            x = 26 + i * cell
            draw_icon(canvas, glyph, x + 9, 26, 18, COLORS["muted"])
            canvas.create_text(
                x + 24, 26, anchor="w", text=value, fill=COLORS["fg"],
                font=(FONT_DISPLAY, 20))
            canvas.create_text(
                x + 2, 52, anchor="w", text=label, fill=COLORS["faint"],
                font=self._ui_font(label, 10))
        # Daily goal progress bar (v3.5) under the metrics.
        goal = flashdrill.daily_goal_progress(
            self.state.daily, self.daily_goal)
        goal_text = self._t(
            "goal_reached" if goal["reached"] else "goal_progress",
            today=goal["today"], goal=goal["goal"])
        canvas.create_text(
            28, 76, anchor="w", text=goal_text,
            fill=COLORS["green"] if goal["reached"] else COLORS["muted"],
            font=self._ui_font(goal_text, 11, semibold=goal["reached"]))
        bar_x, bar_y, bar_w = 28, 92, max(120, metrics_w - 40)
        _round_rect(canvas, bar_x, bar_y, bar_w, 10, 5,
                    fill=COLORS["track"], outline="")
        filled = bar_w * goal["ratio"]
        if filled > 0:
            _round_rect(canvas, bar_x, bar_y, max(10, filled), 10, 5,
                        fill=COLORS["green"] if goal["reached"]
                        else COLORS["accent"], outline="")
        today_text = self._t("dashboard_today",
                             count=data["today_reviewed"])
        canvas.create_text(
            28, h - 20, anchor="w", text=today_text,
            fill=COLORS["muted"], font=self._ui_font(today_text, 10))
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
        self._hide_summary()
        if self.session.undo() is not None:
            self.ent_typed.delete(0, "end")
            self._show_current("slide", -1)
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
        self._refresh_summary()

    def _sheet_dialog(self, title_key: str, geometry: str):
        window = tk.Toplevel(self)
        window.title(self._t(title_key))
        window.configure(bg=COLORS["bg"])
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
            results_frame, font=(FONT, 13), bg=COLORS["card"],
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
        save_settings(self.settings, self.settings_file)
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
        if not messagebox.askyesno(self._t("delete_card"),
                                   self._t("delete_confirm")):
            return
        try:
            self.state.delete_cards([card])
        except (OSError, ValueError) as error:
            messagebox.showerror(self._t("title"), str(error))
            return
        self._after_library_change()
        self._flash_summary(self._t("card_deleted"))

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
        sort_buttons = {}
        results_frame = tk.Frame(body, bg=COLORS["panel"])
        results_frame.pack(fill="both", expand=True, pady=(10, 0))
        scrollbar = tk.Scrollbar(
            results_frame, width=8, bg=COLORS["track"],
            troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0)
        scrollbar.pack(side="right", fill="y")
        listbox = tk.Listbox(
            results_frame, font=(FONT, 13), bg=COLORS["card"],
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
                entry.get().strip(), self._browser_sort)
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
            if not messagebox.askyesno(
                    self._t("bulk_delete"),
                    self._t("delete_many_confirm", count=len(cards))):
                return
            try:
                removed = self.state.delete_cards(cards)
            except (OSError, ValueError) as error:
                messagebox.showerror(self._t("title"), str(error))
                return
            refresh()
            self._after_library_change()
            self._flash_summary(
                self._t("cards_deleted", count=removed))

        def bulk_tag():
            cards = selected()
            tags = parse_tag_input(tag_entry.get())
            if not cards or not tags:
                return
            try:
                self.state.bulk_add_tags(cards, tags)
            except (OSError, ValueError) as error:
                messagebox.showerror(self._t("title"), str(error))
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
            messagebox.showerror(self._t("title"), str(error))
            return
        if not imported:
            body = self._t("import_none")
            if warnings:
                body += "\n\n" + "\n".join(warnings)
            self._show_text_dialog(self._t("import_title"), body)
            return
        self.settings["recent_decks"] = [
            str(p) for p in self.state.deck_paths]
        save_settings(self.settings, self.settings_file)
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
        messagebox.showinfo(
            self._t("title"),
            self._t("export_done",
                    cards=len(self.state.select(
                        self._selected_mode(), self._selected_tag())),
                    path=chosen))

    def _open_goal_dialog(self) -> None:
        window, body, header = self._sheet_dialog(
            "daily_goal_title", "440x340")
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["daily_goal"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, 12))
        entry = RoundedEntry(body, font=(FONT, 18), height=52,
                             fill=COLORS["card"], bg=COLORS["panel"],
                             radius=RADIUS["input"] + 4)
        entry.pack(fill="x", pady=(22, 0))
        entry.insert(0, str(self.daily_goal))

        def save():
            self.daily_goal = flashdrill.clean_daily_goal(entry.get())
            self.settings["daily_goal"] = self.daily_goal
            save_settings(self.settings, self.settings_file)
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
        window.geometry("920x900")
        window.minsize(720, 720)
        window.transient(self)
        header = tk.Frame(window, bg=COLORS["bg"])
        header.pack(fill="x", padx=28, pady=(22, 4))
        AnimatedButton(
            header, self.animator, text=self._t("stats_back"),
            command=window.destroy, height=40, radius=RADIUS["pill"],
            fill=COLORS["badge"], bg=COLORS["bg"],
            icon=CONTROL_ICONS["stats"]).pack(side="left")
        title = self._t("stats_page")
        tk.Label(header, text=letterspace(title), bg=COLORS["bg"],
                 fg=COLORS["fg"],
                 font=(text_font_family(title, FONT_SEMIBOLD, FONT_CJK),
                       20, "bold" if contains_cjk(title)
                       else "normal")).pack(side="left", padx=(18, 0))
        canvas = tk.Canvas(window, bg=COLORS["bg"],
                           highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True, padx=12, pady=(4, 16))
        self._stats_page_canvas = canvas
        canvas.bind("<Configure>",
                    lambda _e: self._draw_stats_page(canvas))
        window.bind("<Escape>", lambda _e: window.destroy())

        def _closed(_event=None):
            if getattr(self, "_stats_page_window", None) is window:
                self._stats_page_window = None
        window.bind("<Destroy>", _closed)
        window.after(30, lambda: self._draw_stats_page(canvas))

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
        # --- heatmap panel with legend ---
        y += 104 + 18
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
        week_h = max(150, h - y - 16)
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
            sheet.inner, wrap="word", font=(FONT, TYPE_SCALE["body"]),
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
        messagebox.showinfo(
            self._t("title"),
            self._t("export_done", cards=len(selected), path=chosen))

    def _on_close(self) -> None:
        try:
            self.animator.finish_all()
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
