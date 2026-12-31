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
import base64
import copy
import errno
import json
import math
import os
import random
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime
from functools import lru_cache as _lru_cache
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


def atomic_copy_file(source: Path, dest: Path, *,
                     preserve_metadata: bool = False,
                     new_file_mode: int = 0o644) -> None:
    """Copy ``source`` to a brand-new ``dest`` atomically.

    v3.9.8: legacy migration (shutil.copy2) and photo assets
    (shutil.copyfile) used to write the destination in place,
    so a crash / full disk left a half-copied file that later
    runs mistook for a finished copy.  The bytes now land in
    a temp file beside ``dest`` (fsynced), then os.link puts
    it in place — link fails if ``dest`` appeared meanwhile,
    so an existing file is never overwritten; filesystems
    without hardlinks fall back to a checked os.replace.
    ``preserve_metadata`` keeps copy2 semantics (mode +
    timestamps); otherwise the new file gets
    ``new_file_mode`` (assets are meant to travel with the
    deck folder, not stay mkstemp-private).  Any failure
    removes the temp file and propagates."""
    source, dest = Path(source), Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(dest.parent), prefix=flashdrill.safe_stem_bytes(dest.name, 64) + ".",
        suffix=".tmp")
    try:
        # v3.9.9 TOCTOU: a source rewritten mid-copy would
        # land torn (half old, half new) with fresh metadata
        # claiming it is whole.  Fingerprint before/after
        # and refuse a changed source; migration retries on
        # the next startup, a photo save reports the error.
        before = os.stat(source)
        with os.fdopen(fd, "wb") as out, \
                open(source, "rb") as inp:
            shutil.copyfileobj(inp, out)
            out.flush()
            os.fsync(out.fileno())
        after = os.stat(source)
        if (before.st_ino, before.st_size, before.st_mtime_ns) != \
                (after.st_ino, after.st_size, after.st_mtime_ns):
            raise OSError(f"source changed during copy: {source}")
        if preserve_metadata:
            shutil.copystat(source, tmp_name)
            # v3.10.0: copystat carries the full mode; special
            # bits (setuid/setgid/sticky) must never travel
            # into the migrated copy (atomic writers mask to
            # 0o777, this path now matches).
            os.chmod(tmp_name,
                     os.stat(tmp_name).st_mode & 0o777)
        else:
            os.chmod(tmp_name, new_file_mode)
        try:
            os.link(tmp_name, dest)
        except FileExistsError:
            raise
        except OSError:
            # No hardlinks here.  The old exists()-then-replace
            # fallback could overwrite a dest that appeared
            # between the check and the replace; claim dest
            # exclusively first, then replace only while the
            # placeholder is still the inode we created.
            try:
                claim_fd = os.open(
                    dest, os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                    0o600)
            except FileExistsError:
                raise FileExistsError(dest)
            try:
                claimed = os.fstat(claim_fd)
            finally:
                os.close(claim_fd)
            current = os.stat(dest)
            if (current.st_ino, current.st_dev) != \
                    (claimed.st_ino, claimed.st_dev):
                raise FileExistsError(dest)
            try:
                os.replace(tmp_name, dest)
            except OSError:
                # v3.10.0 placeholder rescue: a failed replace
                # must not strand our empty placeholder at
                # dest — every later copy/migration would see
                # it as "already exists" and never retry.
                # Remove it only while it is still our inode.
                try:
                    now = os.stat(dest)
                    if (now.st_ino, now.st_dev) == \
                            (claimed.st_ino, claimed.st_dev):
                        os.unlink(dest)
                except OSError:
                    pass
                raise
            tmp_name = None
    finally:
        if tmp_name is not None:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass


_ATOMIC_TMP_RE = re.compile(r"^.+\.[A-Za-z0-9_]{8}\.tmp$")


def _is_atomic_tmp(name: str) -> bool:
    """An mkstemp leftover from atomic_copy_file (crash/kill)."""
    return bool(_ATOMIC_TMP_RE.match(name))


def _clean_stale_atomic_tmps(dest: Path,
                             max_age_s: float = 86400.0) -> None:
    """Remove day-old atomic-copy temp files beside ``dest``.

    A crashed copy leaves ``<dest>.<random>.tmp`` behind;
    without cleanup every crash adds one forever.  Only
    temps for this exact dest and older than a day go, so a
    concurrently running copy is never disturbed.
    """
    import time
    try:
        entries = list(dest.parent.iterdir())
    except OSError:
        return
    cutoff = time.time() - max_age_s
    for entry in entries:
        if not entry.name.startswith(dest.name + "."):
            continue
        if not _is_atomic_tmp(entry.name):
            continue
        try:
            # v3.10.0: never follow/delete through a symlink,
            # and re-verify identity+age immediately before
            # unlinking — a look-alike user file (or a fresh
            # temp swapped in since listing) must not be
            # deleted by name alone.
            first = entry.lstat()
            if not stat.S_ISREG(first.st_mode):
                continue
            if first.st_mtime >= cutoff:
                continue
            again = entry.lstat()
            if (again.st_ino, again.st_dev, again.st_mtime) != \
                    (first.st_ino, first.st_dev, first.st_mtime):
                continue
            if again.st_mtime < cutoff:
                entry.unlink()
        except OSError:
            pass


_MIGRATION_WARNED_NAME = ".cardmark-migration-warned.json"


def _warn_dangling_migration_dest(new_dir: Path, rel: str,
                                  dest: Path,
                                  warnings: list) -> None:
    """Tell once about a dangling-symlink migration dest.

    The link itself is never touched.  The told set lives in
    a dotfile in the new data folder; a junk/unreadable
    record heals to empty (one extra prompt beats silence),
    and a failed record write still prompts this launch.
    """
    record = new_dir / _MIGRATION_WARNED_NAME
    told = []
    try:
        data = json.loads(record.read_text(encoding="utf-8"))
        if isinstance(data, list):
            told = [x for x in data if isinstance(x, str)]
    except (OSError, ValueError):
        told = []
    if rel in told:
        return
    warnings.append(str(dest))
    told.append(rel)
    try:
        new_dir.mkdir(parents=True, exist_ok=True)
        atomic_write_text(record, json.dumps(told) + "\n")
    except OSError:
        pass


def migrate_legacy_data(env: Optional[dict] = None,
                        warnings: Optional[list] = None,
                        **kwargs) -> list[str]:
    """Copy pre-v3.2 ``md-flashdrill`` data into the CardMark folder.

    Only files that do not exist yet in the new folder are copied
    (stats, settings, user decks); the legacy folder is never
    deleted or modified.  Returns the names copied.  No-op when an
    explicit home override is set or there is nothing to migrate.

    v3.10.1: a destination that is a dangling symlink is kept
    untouched — exists() said "free", so the copy failed
    silently on every launch and migration never landed.
    lexists() sees the link; the user is told once via
    ``warnings`` (dest paths appended) and the told set is
    recorded beside the data so later launches stay silent.
    Fixing or removing the link lets the next launch migrate.
    Without a ``warnings`` list nothing is recorded, so a
    headless call never consumes the one prompt unseen.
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
        # v3.9.9: never migrate an atomic-copy temp leftover
        # as if it were data, and clear day-old temps beside
        # the target so crashes do not accumulate them.
        if _is_atomic_tmp(item.name):
            continue
        rel = item.relative_to(legacy_dir)
        dest = new_dir / rel
        _clean_stale_atomic_tmps(dest)
        if os.path.lexists(dest):
            if dest.is_symlink() and not dest.exists() \
                    and warnings is not None:
                _warn_dangling_migration_dest(
                    new_dir, rel.as_posix(), dest, warnings)
            continue
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            atomic_copy_file(item, dest,
                             preserve_metadata=True)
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
    """Finite, non-negative best score, else None (drop the key).

    v3.10.516: a best written as text ("25", full-width
    "２５" from an IME left in full-width mode) is the same
    best — it used to drop on desktop and phone alike while
    other numeric settings healed.  Bool/junk still drop.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, str):
        value = flashdrill._safe_float(value, None)
        if value is None:
            return None
    if not isinstance(value, (int, float)):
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
    # v3.10.521: a starred scope written 收藏/starred
    # heals instead of voiding the resume; junk still
    # rejects (clean_scope alone would read it "all").
    raw_scope = raw.get("scope")
    if not isinstance(raw_scope, str) or (
            flashdrill._backup_fold(raw_scope)
            not in flashdrill.PRACTICE_SCOPES
            and flashdrill._backup_fold(raw_scope)
            not in flashdrill._SCOPE_ALIASES):
        return None
    scope = flashdrill.clean_scope(raw_scope)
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
    scope = flashdrill.clean_scope(scope)
    if session is None or session.finished \
            or not 1 <= session.total <= SESSION_RESUME_MAX_CARDS:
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
                           now: Optional[float] = None,
                           scheduler_algorithm: str = "sm2",
                           fsrs_retention: float = flashdrill.DEFAULT_RETENTION,
                           fsrs_scale: float = 1.0):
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
        on_grade=on_grade, daily=daily,
        scheduler_algorithm=scheduler_algorithm,
        fsrs_retention=fsrs_retention, fsrs_scale=fsrs_scale)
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


def _merge_best(key, local, incoming):
    """Best scores never regress on backup restore: sprint/
    blocks keep the higher score, match keeps the lower time
    (0/None means never played).  Mirrors mobile (v3.10.384)."""
    try:
        local = float(local) if local is not None else 0
    except (TypeError, ValueError):
        local = 0
    try:
        incoming = float(incoming) if incoming is not None else 0
    except (TypeError, ValueError):
        incoming = 0
    if str(key).startswith("match_best"):
        positives = [v for v in (local, incoming) if v > 0]
        result = min(positives) if positives else 0
    else:
        result = max(local, incoming)
    return int(result) if float(result).is_integer() else result


def clean_settings(data) -> dict:
    """Heal a hand-edited / corrupt settings dict at the boundary.

    Unknown keys survive (forward compatibility); known keys are
    type-checked so unhashable theme/language, string recent_decks,
    NaN/inf best scores and friends can never crash startup.
    """
    if not isinstance(data, dict):
        return {}
    # v3.10.509: look-alike keys (Theme, Language,
    # DailyGoal, full-width) are the same settings — they
    # used to sit as unknown extras while every choice
    # healed back to its default beside them.
    data = flashdrill.canonical_settings(data)
    cleaned = flashdrill._heal_json_value(data)
    if not isinstance(cleaned, dict):
        return {}
    # The Gemini key is device-local only (its own 0600 file,
    # never settings): strip any copy a hand-edited settings
    # file or an imported backup tries to smuggle in, so it
    # can never ride along in a backup/share export either.
    # v3.10.505: look-alike spellings too (Gemini_Api_Key,
    # the full-width key) — they rode through the exact
    # list and into the next backup export.
    for key in [k for k in cleaned
                if flashdrill._backup_fold(k) in
                flashdrill._BACKUP_SECRET_SETTING_KEYS]:
        cleaned.pop(key, None)
    # Known keys keep their original values for their own
    # validators below: healing first clamped the resume
    # timestamp to 1e9 (expired) and turned NaN bests into
    # a kept 0.0.  Unknown keys stay healed (depth/NaN-safe).
    for key in ("theme", "theme_light", "theme_dark",
                "language", "reduce_motion",
                "recent_decks", "deck_history", "favorite_decks",
                "match_best", "blocks_best", "sprint_best",
                "scheduler_algorithm", "fsrs_retention",
                "fsrs_scale", "daily_goal", SESSION_RESUME_KEY):
        if key in data:
            cleaned[key] = data[key]
    for key in data:
        if str(key).startswith("match_best_"):
            cleaned[key] = data[key]
    cleaned["theme"] = normalize_theme(cleaned.get("theme"))
    # v3.10.414: remembered per-side picks heal like mobile.
    _mem = clean_theme_memory(cleaned)
    cleaned["theme_light"] = _mem["theme_light"]
    cleaned["theme_dark"] = _mem["theme_dark"]
    # v3.10.509: "EN" / "zh-TW" are the same language, not
    # junk healing to Chinese.
    cleaned["language"] = flashdrill.clean_language(
        cleaned.get("language")) or "zh"
    # v3.10.464: heal like core _clean_bool — a stored
    # "true" string is on, "false" is off (only numbers
    # healed before, so "true" silently became off).
    # v3.10.536: 開啟 / enabled is on, like the reminder
    # switch — _clean_bool healed it off beside the word.
    cleaned["reduce_motion"] = \
        flashdrill._reminder_switch_value(
            cleaned.get("reduce_motion"))
    if "plan_notify" in cleaned:
        cleaned["plan_notify"] = \
            flashdrill._reminder_switch_value(
                cleaned.get("plan_notify"))
    for key in ("recent_decks", "deck_history", "favorite_decks"):
        if key in cleaned:
            cleaned[key] = _clean_str_list(cleaned[key])
    # v3.10.384: phone backups carry match bests as one
    # match_best object ({matchBest6: seconds}); flatten to
    # the desktop match_best_<pairs> keys before validating.
    match_best_obj = cleaned.pop("match_best", None)
    if isinstance(match_best_obj, dict):
        for key, value in match_best_obj.items():
            # v3.10.509: MatchBest6 / full-width digits are
            # the same best.
            text = flashdrill._backup_fold(key)
            if text.startswith("matchbest") \
                    and text[9:].isdigit():
                # v3.10.516: matchBest06 is the 6-pair best;
                # twins merge to the faster time.
                canon = f"match_best_{int(text[9:])}"
                if canon in cleaned:
                    times = [t for t in (
                        flashdrill._safe_float(
                            cleaned[canon], 0.0),
                        flashdrill._safe_float(value, 0.0))
                        if t > 0]
                    if times:
                        cleaned[canon] = min(times)
                else:
                    cleaned[canon] = value
    for key in list(cleaned):
        if key in ("blocks_best", "sprint_best") \
                or str(key).startswith("match_best_"):
            best = _clean_best(cleaned[key])
            # v3.10.480: a match best of 0 means never played
            # (backup merge writes it), not an unbeatable
            # 0:00.0 record; score bests may honestly be 0.
            if best is None or (str(key).startswith(
                    "match_best_") and best <= 0):
                del cleaned[key]
            else:
                cleaned[key] = best
    if "scheduler_algorithm" in cleaned:
        cleaned["scheduler_algorithm"] = \
            flashdrill.clean_scheduler_algorithm(
                cleaned["scheduler_algorithm"])
    if "fsrs_retention" in cleaned:
        cleaned["fsrs_retention"] = flashdrill.clean_retention(
            cleaned["fsrs_retention"])
    if "daily_goal" in cleaned:
        cleaned["daily_goal"] = flashdrill.clean_daily_goal(
            cleaned["daily_goal"])
    if "fsrs_scale" in cleaned:
        cleaned["fsrs_scale"] = flashdrill.clean_fsrs_scale(
            cleaned["fsrs_scale"])
    if SESSION_RESUME_KEY in cleaned:
        resume = clean_session_resume(cleaned[SESSION_RESUME_KEY])
        if resume is None:
            del cleaned[SESSION_RESUME_KEY]
        else:
            cleaned[SESSION_RESUME_KEY] = resume
    # v3.10.502: heal the once-a-day reminder stamp (and
    # its alias spellings) to ISO — a compact/full-width
    # stamp of today missed the exact-string check and
    # the reminder fired again the same day.
    # v3.10.527: every name for the stamp counts and twins
    # keep the latest valid day (canonical_settings folds
    # the aliases in; this is the same rule at the heal
    # boundary, phone mirror in healState).
    reminded = max(
        (flashdrill.clean_reminded_day(cleaned.get(key))
         for key in ("plan_reminded_date",
                     "planRemindedDate", "reminded_date",
                     "remindedDate", "last_reminded",
                     "lastRemindedDate", "提醒日期",
                     "上次提醒")),
        default="")
    for key in ("planRemindedDate", "reminded_date",
                "remindedDate", "last_reminded",
                "lastRemindedDate", "提醒日期", "上次提醒"):
        cleaned.pop(key, None)
    if reminded:
        cleaned["plan_reminded_date"] = reminded
    else:
        cleaned.pop("plan_reminded_date", None)
    return cleaned


def load_settings(path: Optional[Path] = None) -> dict:
    path = Path(path or settings_path())
    try:
        raw = path.read_bytes()
    except OSError:
        return {}
    try:
        # utf-8-sig: a BOM'd settings file (Notepad re-save)
        # is valid settings, not corruption (v3.10.25).
        data = flashdrill._loads_json_healed(raw.decode("utf-8-sig"))
    except (ValueError, RecursionError):
        # v3.10.16: back up corrupt settings like corrupt stats
        # instead of silently overwriting them on next save.
        flashdrill._backup_corrupt_stats(path, raw)
        return {}
    if not isinstance(data, dict):
        flashdrill._backup_corrupt_stats(path, raw)
        return {}
    return clean_settings(data)


def atomic_write_text(path: Path, text: str, *,
                      new_file_mode: Optional[int] = None) -> None:
    """Write via a temp file in the same folder + os.replace, so a
    crash / full disk never leaves a half-written file behind.

    v3.9.7: matches the core writer — an existing file keeps its
    permission bits (mkstemp's 0o600 must not silently tighten a
    deck on every save) and a symlink is followed (the link stays
    a link, its target is replaced; a dangling link creates its
    target).  A brand-new file keeps mkstemp's private mode
    unless ``new_file_mode`` says otherwise (exports pass
    0o644: a file the user asked to share must not come out
    owner-only).  v3.9.8 side effects, decided: a read-only
    existing file is refused with PermissionError instead of
    being silently replaced through its writable folder;
    setuid/setgid/sticky bits are never carried onto the
    replacement (mode is masked to 0o777); replacing a
    hardlinked file breaks the link — the other name keeps
    the old content, inherent to atomic replace."""
    path = Path(path)
    # v3.10.3: chain-walking loop detection (Windows stat()
    # does not raise ELOOP); dangling still creates target.
    target = flashdrill._resolve_write_target(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        mode = os.stat(target).st_mode & 0o777
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise
        mode = None
    if mode is not None and not mode & 0o222:
        raise PermissionError(
            f"{target} is read-only; refusing to replace it")
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent), prefix=flashdrill.safe_stem_bytes(target.name, 64) + ".",
        suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        if mode is not None:
            os.chmod(tmp_name, mode)
        elif new_file_mode is not None:
            os.chmod(tmp_name, new_file_mode)
        os.replace(tmp_name, target)
        # v3.10.16: fsync the directory so the rename
        # itself survives power loss (POSIX; Windows
        # has no directory fsync and skips silently).
        try:
            dir_fd = os.open(str(target.parent), os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def save_settings(settings: dict, path: Optional[Path] = None,
                  base: Optional[dict] = None) -> dict:
    path = path or settings_path()
    target = Path(path)
    try:
        raw = target.read_bytes()
    except FileNotFoundError:
        raw = None
    # v3.10.25: other OSErrors (permission, transient sync
    # lock) propagate — treating them as "no file" silently
    # overwrote external changes without merging.
    if raw:
        try:
            existing = flashdrill._loads_json_healed(raw.decode("utf-8-sig"))
            corrupt = not isinstance(existing, dict)
        except (ValueError, RecursionError):
            corrupt = True
        if corrupt and not flashdrill._backup_corrupt_stats(
                target, raw):
            raise OSError(
                "corrupt settings backup failed; original kept")
        elif base is not None and isinstance(existing, dict):
            # v3.10.17: another instance / sync folder changed
            # settings since load — merge per key instead of
            # overwriting external changes with stale state.
            settings = flashdrill.merge_settings_external(
                settings, existing, base)
    # Serialise before touching disk.
    written = clean_settings(settings)
    text = json.dumps(written, indent=2,
                      ensure_ascii=False, allow_nan=False)
    atomic_write_text(target, text)
    # v3.10.25: return what was actually written (cleaned +
    # externally merged) so the caller's base matches disk.
    return written



# ---------------------------------------------------------------------------
# Gemini full-auto photo cards (desktop parity with mobile v3.10.384)
#
# The photo goes to Gemini with the user's own key.  The key
# lives only in a private file beside settings.json on this
# device — never in settings, backups or share packs (the
# backup exporter is an allowlist and clean_settings strips
# key-shaped fields).  Quota exhaustion stops and notifies:
# no silent fallback to fake cards, no account switching,
# no payment.  Pure helpers below are headless-testable; the
# HTTP opener is injectable so tests never touch the network.
# ---------------------------------------------------------------------------

GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_ENDPOINT = ("https://generativelanguage.googleapis.com"
                   f"/v1beta/models/{GEMINI_MODEL}:generateContent")
GEMINI_KEY_FILENAME = ".cardmark-gemini-key"
GEMINI_PROMPT = (
    "把這張照片做成字卡。只回 JSON 陣列，"
    "最多 20 張，每張 {q,a,hint,tags,occ}。"
    "q 是問題或挖空題，a 是答案與意思（全部填好，"
    "使用者不用打字，之後可修改），hint 簡短提示，"
    "tags 陣列。occ 是要遮住的區域百分比 "
    "{x,y,w,h}（0-100），不遮就 null。"
    "語言跟照片內容一致，意思用繁體中文說明。")


class GeminiError(Exception):
    """kind: quota / auth / other — the UI stops and notifies."""

    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


def gemini_key_path(settings_file: Optional[Path] = None) -> Path:
    """Device-local key file, beside the settings file."""
    base = Path(settings_file).parent if settings_file \
        else settings_path().parent
    return base / GEMINI_KEY_FILENAME


def load_gemini_key(path: Optional[Path] = None) -> str:
    try:
        return Path(path or gemini_key_path()) \
            .read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        return ""


def save_gemini_key(key: str, path: Optional[Path] = None) -> None:
    """Persist the user's own key locally (0600); empty clears."""
    target = Path(path or gemini_key_path())
    key = (key or "").strip()
    if not key:
        try:
            target.unlink()
        except OSError:
            pass
        return
    atomic_write_text(target, key + "\n", new_file_mode=0o600)
    try:  # an existing file kept its old mode; tighten it
        os.chmod(target, 0o600)
    except OSError:
        pass


def parse_gemini_cards(text) -> list[dict]:
    """Gemini JSON -> [{q,a,hint,tags,occ}] (mobile parity)."""
    data = None
    try:
        data = json.loads(str(text or ""))
    except ValueError:
        match = re.search(r"\[[\s\S]*\]", str(text or ""))
        if match:
            try:
                data = json.loads(match.group(0))
            except ValueError:
                data = None
    rows = data if isinstance(data, list) else (
        data.get("cards") if isinstance(data, dict)
        and isinstance(data.get("cards"), list) else [])
    def scalar(value):
        return str(value) if isinstance(
            value, (str, int, float)) and not isinstance(
                value, bool) else ""
    def clean(value, cap):
        text = scalar(value)
        text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
        text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
        text = re.sub(r"\{\{[^}]*\}\}", " ", text)
        text = re.sub(r"https?://\S+", " ", text)
        return re.sub(r"[ \t]+", " ", text).strip()[:cap]
    out, seen = [], set()
    for row in rows[:20]:
        if not isinstance(row, dict):
            continue
        question = clean(flashdrill._card_question(row), 500)
        answer = clean(flashdrill._card_answer(row)
                       or row.get("meaning"), 1000)
        if not answer or (question, answer) in seen:
            continue
        seen.add((question, answer))
        occ = None
        raw_occ = row.get("occ") or row.get("occlusion")
        if isinstance(raw_occ, dict):
            try:
                x, y = float(raw_occ["x"]), float(raw_occ["y"])
                w, h = float(raw_occ["w"]), float(raw_occ["h"])
            except (KeyError, TypeError, ValueError):
                x = y = w = h = float("nan")
            if all(math.isfinite(v) for v in (x, y, w, h)):
                # v3.10.435: 0-1 fractions (despite the percent
                # prompt) used to shrink under the 2% floor.
                if max(x, y, w, h) <= 1:
                    x, y, w, h = x * 100, y * 100, w * 100, h * 100
                # v3.10.467: intersect with the photo — a box
                # entirely outside used to be shifted back in
                # (x=-50,w=10 became a cover at 0..10).
                left, top = max(0.0, x), max(0.0, y)
                w = min(100.0, x + w) - left
                h = min(100.0, y + h) - top
                x, y = left, top
                if w >= 2 and h >= 2:
                    occ = {"x": x, "y": y, "w": w, "h": h}
        # v3.10.520: tags under any spelling/shape (tag/
        # 標籤, one string, a map), deduped like mobile.
        tags = flashdrill._card_tags(row)
        out.append({
            "q": question, "a": answer,
            # v3.10.491: hint under any spelling (提示 /
            # example / full-width key), like q/a aliases.
            "hint": clean(flashdrill._card_hint(row), 200),
            "tags": list(dict.fromkeys(
                tag for tag in (
                    re.sub(r"[^\w-]+", "-",
                           scalar(t).lstrip("#")
                           .lower()).strip("-")[:64]
                    for t in tags)
                if tag))[:5],
            "occ": occ})
    return out


def gemini_error_kind(status: int, body_text) -> str:
    body = str(body_text or "")
    if status == 429 or "RESOURCE_EXHAUSTED" in body:
        return "quota"
    if status in (401, 403) or re.search(
            r"API_KEY_INVALID|API key not valid", body,
            re.IGNORECASE):
        return "auth"
    # v3.10.435: busy/overloaded (503 is common on the free
    # tier) is not "made no cards" — wait and retry, or
    # make it on this device.
    if status in (500, 502, 503, 504) or re.search(
            r"UNAVAILABLE|overloaded", body, re.IGNORECASE):
        return "busy"
    return "other"


def gemini_request_cards(image_bytes: bytes, mime_type: str,
                         api_key: str, opener=None,
                         timeout: float = 60.0) -> list[dict]:
    """One Gemini call -> parsed cards; raises GeminiError.

    Exactly one attempt: on quota/auth/network failure the
    caller stops and notifies — never retries onto another
    account and never pays.  The key travels only in the
    x-goog-api-key header to Google's endpoint.
    """
    payload = json.dumps({
        "contents": [{"parts": [
            {"text": GEMINI_PROMPT},
            {"inline_data": {
                "mime_type": mime_type,
                "data": base64.b64encode(image_bytes)
                .decode("ascii")}}]}],
        "generationConfig": {
            "responseMimeType": "application/json"},
    }).encode("utf-8")
    request = urllib.request.Request(
        GEMINI_ENDPOINT, data=payload, method="POST",
        headers={"Content-Type": "application/json",
                 "x-goog-api-key": api_key})
    open_url = opener or urllib.request.urlopen
    try:
        with open_url(request, timeout=timeout) as response:
            status = getattr(response, "status", 200) or 200
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        try:
            body = error.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        raise GeminiError(
            gemini_error_kind(error.code, body)) from None
    except TimeoutError:
        raise GeminiError("timeout") from None
    except urllib.error.URLError as error:
        # v3.10.435: a wrapped socket timeout is "waited too
        # long", not "no network".
        if isinstance(getattr(error, "reason", None),
                      TimeoutError):
            raise GeminiError("timeout") from None
        raise GeminiError("network") from None
    except OSError:
        raise GeminiError("network") from None
    except Exception:
        raise GeminiError("other") from None
    if status < 200 or status >= 300:
        raise GeminiError(gemini_error_kind(status, body))
    try:
        parsed = json.loads(body)
        parts = parsed["candidates"][0]["content"]["parts"]
        text = "".join(str(part.get("text") or "")
                       for part in parts
                       if isinstance(part, dict))
    except (ValueError, KeyError, IndexError, TypeError):
        raise GeminiError("other") from None
    return parse_gemini_cards(text)


def gemini_card_blocks(cards: Sequence[dict],
                       asset_name: str) -> list[str]:
    """Parsed Gemini cards -> editable deck blocks.

    Meaning lands in A:, the occlusion rectangle rides in Q:
    beside the photo (hidden until reveal, exactly like a
    hand-annotated card), hint/tags keep their fields — every
    card is a normal quiz-able, editable deck card.
    """
    blocks = []
    for card in cards:
        occ = card.get("occ")
        question = card.get("q") or ""
        if occ:
            syntax = ("{{occ:%.1f,%.1f,%.1f,%.1f}}"
                      % (occ["x"], occ["y"], occ["w"], occ["h"]))
            question = syntax + ("\n" + question if question
                                 else "")
        # v3.10.587: no #AUTO tag on a normal card.
        tags = [t for t in dict.fromkeys(
            card.get("tags") or [])
            if str(t).lstrip("#").lower() != "auto"]
        blocks.append(flashdrill.format_photo_card(
            f"{PHOTO_ASSETS_DIR}/{asset_name}", question,
            card.get("a") or "", tags,
            hint=card.get("hint") or ""))
    return blocks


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
    # v3.10.534: "zh_TW" / "zh-Hant" / "中文" used to find
    # no macOS voice beside the voice that fits, and a
    # junk/missing language crashed here or rode into
    # the engine as-is.  Canonicalise, else detect.
    language = flashdrill.clean_speech_language(language) \
        or flashdrill.detect_speech_language(clean)
    rate = flashdrill.clean_speech_rate(rate)
    if platform.startswith("win"):
        script = (
            "Add-Type -AssemblyName System.Speech;"
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer;"
            "$want = $env:CARDMARK_TTS_LANG;"
            # v3.10.441: exact culture only meant a zh-TW card
            # on a machine with only a zh-CN voice fell back
            # to the default (often English) voice and read
            # garbled with no note.  Prefer exact, then any
            # voice for the same language; none at all exits
            # non-zero so the caller explains instead.
            "$primary = $want.Split('-')[0];"
            "$picked = $null; $fallback = $null;"
            "foreach ($v in $s.GetInstalledVoices()) {"
            "  $culture = $v.VoiceInfo.Culture.Name;"
            "  if ($culture -eq $want) { $picked = $v; break }"
            "  if (-not $fallback -and"
            "      $culture.Split('-')[0] -eq $primary) {"
            "    $fallback = $v } };"
            "if (-not $picked) { $picked = $fallback };"
            "if (-not $picked) { exit 3 };"
            "$s.SelectVoice($picked.VoiceInfo.Name);"
            "$s.Rate = [int]$env:CARDMARK_TTS_RATE;"
            "$s.Speak($env:CARDMARK_TTS_TEXT)")
        exe = which("powershell") or which("pwsh") or "powershell"
        sapi_rate = max(-10, min(10, round((rate - 1.0) * 10)))
        return ([exe, "-NoProfile", "-NonInteractive", "-Command", script],
                {"CARDMARK_TTS_TEXT": clean,
                 "CARDMARK_TTS_LANG": language,
                 "CARDMARK_TTS_RATE": str(sapi_rate)})
    # v3.10.0: card text is untrusted (imported decks).  A
    # leading "-" would be parsed as an engine flag —
    # espeak "-w file" / say "-o file" write audio over an
    # arbitrary file.  A leading space keeps the argument
    # from ever looking like an option; engines ignore it.
    spoken = " " + clean if clean.startswith("-") else clean
    if platform == "darwin":
        # v3.10.478: standard macOS voice per detected
        # language.  ``say`` never switches voice by text, so
        # an unmapped non-English card used to be garbled by
        # the default voice; a named voice that is not
        # downloaded fails honestly (caller explains), and a
        # language with no standard voice is unavailable
        # rather than misread.
        voice = {"zh-TW": "Mei-Jia", "zh-CN": "Ting-Ting",
                 "zh-HK": "Sin-ji", "en-GB": "Daniel",
                 "en-AU": "Karen", "es-MX": "Paulina",
                 "pt-BR": "Luciana", "ja-JP": "Kyoko",
                 "ko-KR": "Yuna", "ru-RU": "Milena",
                 "uk-UA": "Lesya", "el-GR": "Melina",
                 "he-IL": "Carmit", "ar-SA": "Maged",
                 "fa-IR": "Dariush", "th-TH": "Kanya",
                 "hi-IN": "Lekha", "es-ES": "Mónica",
                 "de-DE": "Anna", "tr-TR": "Yelda",
                 "pl-PL": "Zosia", "hu-HU": "Mariska",
                 "cs-CZ": "Zuzana", "ro-RO": "Ioana",
                 "pt-PT": "Joana", "vi-VN": "Linh",
                 "fr-FR": "Thomas"}.get(language)
        if voice is None and not language.lower().startswith("en"):
            return None
        argv = ["say"] + (["-v", voice] if voice else []) + \
            ["-r", str(max(60, round(175 * rate))), spoken]
        return argv, {}
    spd_rate = str(max(-100, min(100, round((rate - 1.0) * 100))))
    wpm = str(max(60, round(175 * rate)))
    for exe, args in (("spd-say", ["-l", language, "-r", spd_rate,
                                   "-w", spoken]),
                      ("espeak-ng", ["-v", language, "-s", wpm,
                                     spoken]),
                      ("espeak", ["-v", language, "-s", wpm,
                                  spoken])):
        if which(exe):
            return [exe] + args, {}
    return None


# v3.10.13: one voice at a time.  Every call used to spawn its
# own engine process, so rapid replays / auto-speak overlapped,
# and async engine failures were swallowed (stderr DEVNULL,
# check=False, except: pass) so "unavailable" never showed on
# Windows/macOS.  A generation counter + the live process let a
# new reading stop the previous one, and a failure of the
# current generation reaches on_error instead of silence.
_TTS_LOCK = threading.Lock()
_TTS_STATE: dict = {"generation": 0, "process": None}


def speak_text(text: str, language: Optional[str] = None,
               runner=None, rate: float = 1.0,
               on_error=None) -> bool:
    """Speak in a background thread; False when no voice is
    available.  on_error (called from the worker thread) fires
    when the engine exits non-zero or cannot start, unless a
    newer reading superseded this one."""
    clean = flashdrill.speech_text(text)
    if not clean:
        return False
    language = flashdrill.clean_speech_language(language) \
        or flashdrill.detect_speech_language(clean)
    built = tts_command(clean, language, rate=rate)
    if built is None:
        if runner is None:
            return False
        built = (["tts"], {})  # injected runner (tests)
    argv, extra_env = built
    if runner is None and shutil.which(argv[0]) is None \
            and not os.path.isfile(argv[0]):
        return False  # win/darwin used to assume the engine
    with _TTS_LOCK:
        _TTS_STATE["generation"] += 1
        generation = _TTS_STATE["generation"]
        previous = _TTS_STATE["process"]
        _TTS_STATE["process"] = None
    if previous is not None:
        try:
            if previous.poll() is None:
                previous.terminate()
        except Exception:
            pass

    def current() -> bool:
        with _TTS_LOCK:
            return _TTS_STATE["generation"] == generation

    def run() -> None:
        env = dict(os.environ)
        env.update(extra_env)
        try:
            if runner is not None:
                result = runner(
                    argv, env=env, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=120,
                    check=False)
                returncode = getattr(result, "returncode", 0)
            else:
                process = subprocess.Popen(
                    argv, env=env, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL)
                with _TTS_LOCK:
                    if _TTS_STATE["generation"] == generation:
                        _TTS_STATE["process"] = process
                    else:
                        process.terminate()
                try:
                    returncode = process.wait(timeout=120)
                except subprocess.TimeoutExpired:
                    process.kill()
                    returncode = process.wait()
        except Exception:
            returncode = -1
        if returncode and current() and on_error is not None:
            try:
                on_error()
            except Exception:
                pass  # a broken voice must never crash study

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
        "photo_tags": "標籤（空格或逗號分隔）",
        "photo_target": "儲存到 {deck}，圖片放在旁邊的 assets 資料夾",
        "photo_save": "儲存圖片卡",
        "cancel": "取消",
        "notice_ok": "好",
        "confirm_delete": "刪除",
        "save_failed": "還沒存下來 — 先不要關閉。清出磁碟空間或檢查檔案權限，進度還在畫面上；之後再操作一次或關閉時會自動重試",
        "load_warning": "部分檔案無法讀取（可能不是 UTF-8），已略過：{files}",
        "migration_dangling": "舊資料未遷移：{files} 是懸空連結，已保留未覆寫；修好或移除連結後重新啟動即可遷移",
        "load_missing": "找不到這些牌組檔案（可能已移動或刪除），"
                        "重新開啟檔案即可繼續：\n\n{files}",
        "export_failed": "匯出失敗：{error}\n\n換一個可寫入的資料夾，"
                         "或先關閉正在開啟該檔案的程式後再試。",
        "scope_count": "{count} 張",
        "action_failed": "操作失敗：{error}\n\n目前資料沒有被改動，"
                         "確認牌組檔案可寫入後再試。",
        "bulk_partial": "只完成一部分：{done}／{total} 張已改動，"
                        "其餘牌組寫入失敗（{error}）。畫面已重新"
                        "載入，請確認後再試。",
        "photo_saved": "✓ 已加入圖片卡", "photo_auto": "Gemini 自動做卡（需 Key）", "photo_local": "本機做卡（不用 Key、不用網路）", "photo_local_hint": "照片不會傳出去。按「本機做卡」直接讀出照片裡的文字、做成跟一般卡片一樣的文字卡（題目和答案先填好、可改），馬上開始測驗，不用自己打。", "photo_local_none": "這台電腦讀不到這張照片裡的文字，所以沒有做卡，也不會拿圖片條冒充。換一張清楚一點的照片、改用 Gemini 自動做卡，或自己填題目與意思再儲存。", "photo_gemini_hint": "照片會上傳給 Gemini（需要網路和 Key），自動填好題目與意思；不想上傳就用本機做卡。", "photo_save_fail": "卡片還沒存下來，照片還在這裡。清出磁碟空間或檢查檔案權限，再按一次儲存。", "photo_auto_save_fail": "Gemini 做好的卡還沒存下來，照片還在這裡。清出磁碟空間或檢查檔案權限，再按一次「Gemini 自動做卡」（會再辨識一次），或改用本機做卡自己填。", "photo_side_hint_q": "測驗時會先看到這張照片，再想答案。", "photo_side_hint_a": "測驗時先看題目，翻面才會看到這張照片。", "photo_auto_done": "✓ 已自動做成 {n} 張卡，開始測驗", "photo_auto_none": "這張照片找不到可以切成卡的內容。換一張清楚一點的，或自己填題目與意思",
        "gemini_key": "Gemini 的鑰匙（API Key，拍照自動做卡，只存這台裝置）", "gemini_key_ph": "貼上你的 Gemini API Key", "gemini_need_key": "還沒貼 Gemini Key — 貼上才能自動做卡；不想用 Key 就自己填題目與意思", "gemini_working": "Gemini 辨識中…", "gemini_quota": "Gemini 額度用完了，已停止，不會自動付費。換一支 Key，或自己填題目與意思", "gemini_fail": "Gemini 沒做成卡，照片還在。可以再試一次，或自己填題目與意思", "gemini_busy": "Gemini 現在忙不過來（不是你的照片或 Key 的問題），照片還在。等一下再試，或自己填題目與意思", "gemini_timeout": "等 Gemini 等太久了，照片還在。可以再試一次，或自己填題目與意思", "gemini_offline": "連不上網路，Gemini 用不了。改用本機做卡（不用網路），或連上網路再試。", "gemini_auth": "Gemini Key 不能用（打錯或沒權限），已停止。檢查 Key，或自己填題目與意思",
        "images_saved": "✓ 已加入 {count} 張圖片卡",
        "photo_answer_required": "請先填寫答案",
        "photo_question_required_hint": "圖片放在答案時，請先填寫題目",
        "photo_missing": "〔圖片遺失：{path}〕",
        "photo_needs_pillow": "〔此格式需要 Pillow 才能顯示：{path}〕",
        "photo_preview_unavailable": "無法預覽此圖片，仍可儲存",
        "image_placement": "照片放在",
        "image_in_question": "題目面",
        "image_in_answer": "答案面",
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
        "mode_due": "今天要複習",
        "mode_missed": "錯多於對",
        "tag": "標籤",
        "all_tags": "全部標籤",
        "shuffle": "洗牌",
        "reverse": "反過來練（先看答案）",
        "type_answer": "打字作答",
        "reduce_motion": "減少動畫",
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
        "grade_again": "1 不會",
        "grade_hard": "2 有點難",
        "grade_good": "3 記得",
        "grade_easy": "4 很熟",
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
        "no_cards": "沒有符合條件的卡片。調整模式／標籤試試。",
        "empty_deck": "已載入 {files} 個檔案，但裡面沒有卡片（0 張）。"
                      "檢查格式（## 題目）或新增卡片後再試。",
        "no_deck": "尚未載入牌組。開啟 Markdown 檔案，或載入內建範例開始練習。",
        "first_run_examples": "第一次使用？這是內建範例，可以先練看看。做自己的卡：點「新增卡」或拍照做卡；已有檔案就開啟或匯入，自己的卡不會混進範例裡。",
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
        "stat_due": "今天要複習",
        "stat_missed": "錯題",
        "stat_accuracy": "生涯正確率",
        "stat_tags": "標籤統計",
                "next_review": "下次複習：{when}（{due}）",
        "mode_favorites": "收藏",
        "dashboard_due": "今天要複習",
        "dashboard_total": "總卡數",
        "dashboard_accuracy": "正確率",
        "dashboard_streak": "連續學習",
        "dashboard_days": "{days} 天",
        "dashboard_week": "最近 7 天",
        "dashboard_today": "今天已複習 {count} 張",
        "search": "搜尋",
        "search_title": "搜尋卡片",
        "assessment_locked": "練習／考試進行中，不能搜尋、瀏覽或編輯卡片",
        "search_hint": "輸入題目、答案或 #標籤",
        "search_empty": "找不到符合的卡片 — 換個關鍵字、用 #標籤搜尋，或清掉搜尋看全部。",
        "browser_empty_filter": "這個掌握度還沒有卡，換「全部（不篩選）」看看，或先練習幾張。",
        "browser_empty_deck": "這個牌組還沒有卡片，先新增卡片或開啟牌組。",
        "search_count": "共 {count} 張",
        "new_card": "新增卡",
        "new_card_title": "新增文字卡",
        "new_card_question": "題目（必填）",
        "new_card_answer": "答案（必填）",
        "new_card_save": "儲存卡片",
        "new_card_saved": "✓ 已加入文字卡",
        "new_card_required": "題目和答案都要填寫",
        "new_card_required_q": "還沒填題目 — 先寫題目再儲存",
        "new_card_required_a": "還沒填答案 — 先寫答案再儲存",
        "duplicate_card_warn": "這個牌組已經有一張一樣的題目了。確定還要再加一張，就再按一次儲存；不想重複就改一下題目。",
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
        "theme": "主題", "theme_more": "更多主題", "theme_pick": "主題（點選即時預覽）",
        "theme_light": "淺色",
        "theme_night": "夜晚",
        "theme_sakura": "櫻吹雪粉",
        "theme_matcha": "宇治抹茶",
        "theme_apricot": "杏桃晚霞",
        "theme_lagoon": "晴空潟湖",
        "theme_lavender": "薰衣草雲",
        "theme_butter": "香草奶油",
        "theme_aurora": "極光午夜",
        "theme_peach": "蜜桃汽水",
        "theme_mint": "薄荷蘇打",
        "theme_lemon": "檸檬雪酪",
        "theme_blueberry": "藍莓優格",
        "theme_rose": "玫瑰拿鐵",
        "theme_ocean": "深海藍調",
        "theme_coral": "落日珊瑚",
        "theme_nebula": "霧紫星雲",
        "theme_caramel": "焦糖布丁",
        "theme_mist": "霧灰藍",        "theme_sage": "鼠尾草",        "theme_sand": "燕麥沙",        "theme_plum": "梅灰紫",        "theme_forest": "松林夜",        "theme_cocoa": "可可夜",
        "hint": "提示",
        "next_card": "下一題",
        "speak_question": "朗讀題目",
        "speak_answer": "朗讀答案",
        "tts_unavailable": "剛才唸不出來。先確認音量沒關，再按一次；還是不行，可能是這台電腦沒有裝這個語言的語音 — 到系統的語音設定加裝後再試，或自己唸出聲練習。",
        "tts_empty": "這一面沒有文字可以唸（可能是照片卡）。翻面或換一張試試。",
        "decks": "牌組",
        "decks_title": "牌組管理",
        "decks_recent": "最近使用",
        "decks_favorite": "收藏牌組",
        "decks_current": "目前牌組",
        "decks_empty": "還沒有紀錄，開啟一個牌組後會出現在這裡。",
        "deck_meta": "{cards} 張 · 今天要複習 {due} 張",
        "deck_meta_none": "{cards} 張 · 今天不用複習",
        "deck_meta_empty": "還沒有卡，先新增或匯入",
        "deck_star": "☆ 收藏",
        "deck_starred": "★ 已收藏",
        "multiple_choice": "選擇題",
        "mc_title": "選擇題 — 選出正確答案",
        "mc_correct": "✓ 答對了",
        "mc_wrong": "✗ 正確答案：{answer}",
        "mc_unavailable": "湊不出選項：需要至少兩張答案不一樣的卡，照片答案要先補上文字意思。先新增幾張卡，或先用學習模式練習。",
        "mc_skipped": "略過 {n} 張無法產生選項的卡",
        "exam": "計時考試",
        "exam_title": "計時考試",
        "exam_count": "題數",
        "exam_minutes": "時間（分鐘）",
        "exam_start": "開始考試",
        "exam_remaining": "⏱ 剩 {time} · 第 {current}/{total} 題",
        "exam_warning": "剩不到 1 分鐘",
        "exam_critical": "最後 10 秒",
        "exam_exit": "結束考試",
        "exam_exited": "已結束考試：答過的照算，沒答的不計分",
        "exam_done_title": "考試成績單",
        "exam_score": "{score} 分（滿分 100）· 答對 {correct}/{total} 題（{accuracy}）· 用了 {elapsed}",
        "exam_time_up": "時間到，自動交卷。",
        "exam_missed": "答錯或沒作答 {count} 張",
        "exam_retry_missed": "重練答錯和沒答的",
        "exam_available": "目前有 {count} 張可出題 · 題數 1–{count} · 時間 1–180 分鐘",
        "exam_invalid": "題數與時間都要填數字（題數 1–{count}、時間 1–180 分鐘），改好再開始。",
        "exam_no_missed": "全部答對，沒有要重練的。",
        "exam_missed_more": "…還有 {count} 張（重練會全部練到）",
        "learn": "學習模式",
        "learn_title": "學習模式 — 答對往前一格、答錯重來（已學會 {mastered}/{total}）",
        "learn_reverse_title": "學習模式 — 反過來問：先看答案想題目（已學會 {mastered}/{total}）",
        "learn_level": "這張答對 {level}/{target} 次，答對 {target} 次就學會",
        "learn_unavailable": "這些卡還不能學 — 題目和答案都要有文字或照片，或先新增幾張卡。",
        "learn_done_title": "學習完成",
        "learn_done": "已學會 {mastered}/{total} · 答對率 {accuracy} · 用時 {elapsed}",
        "learn_again": "再學一輪",
        "match": "配對遊戲",
        "match_title": "配對遊戲",
        "match_status": "⏱ {time} · 已配對 {matched}/{pairs} · 配錯 {mistakes} 次",
        "match_restart": "重玩",
        "match_unavailable": "能配對的只有 {pairs} 對，至少要 2 對（題目和答案都要在 80 字內）。先新增幾張短卡，再來玩配對。",
        "match_same_kind": "這兩張都是同一邊 — 要一張題目配一張答案，已經幫你改選這張",
        "match_done": "🎉 配對完成！用時 {time} · 配錯 {mistakes} 次",
        "match_best": "最佳成績 {time}",
        "match_record": "🏆 新紀錄！",
        "practice": "練習",
        "write": "書寫",
        "spell": "拼字",
        "write_title": "書寫模式 — 看題目打字作答（已完成 {done}/{total}）",
        "spell_title": "拼字模式 — 聽發音拼出答案（已完成 {done}/{total}）",
        "write_chip": "打出答案",
        "spell_chip": "聽發音，拼出答案",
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
        "dictation_chip": "聽語音，寫下聽到的內容",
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
        "blocks_lives_left": "還剩 {n} 條命",
        "browser_due": "到期 {date}",
        "browser_new": "還沒學過",
        "browser_accuracy": "答對率 {n}%",
        "blocks_game_over": "遊戲結束！分數 {score} · 消除 {cleared} · Lv.{level}",
        "blocks_hint": "方塊落地前打出答案消除它，速度會越來越快。",
        "backup": "備份",
        "backup_export": "匯出備份",
        "backup_import": "匯入備份",
        "backup_title": "進度備份 / 還原",
        "backup_exported": "✓ 備份已匯出到 {path}",
        "backup_choose_mode": "備份來自 {when}，含 {decks} 副牌組、{cards} 張卡、{stats} 筆進度、{daily} 天紀錄。合併還原不會刪掉你現在的牌組與進度，只把備份裡較新的進度併進來、牌組另外加入；覆蓋還原會用備份取代目前進度（現在的牌組檔案仍保留，備份牌組另外加入）。不確定就選合併。",
        "backup_dropped": "⚠ 這份備份有 {n} 筆損壞資料已被略過，內容不完整；覆蓋會讓遺失變成永久的，選合併比較安全。",
        "backup_no_decks": "這份備份沒有牌組：不管選合併或覆蓋，你現在的牌組檔案都保留；備份裡的進度與設定會照你選的方式還原。",
        "backup_merge": "合併還原",
        "backup_overwrite": "覆蓋還原",
        "backup_done": "✓ 已還原進度（{mode}）",
        "backup_done_decks": "✓ 已還原進度（{mode}），並匯入 {n} 張牌組卡片",
        "backup_bad": "無法還原：{error}\n\n確認選的是 CardMark 備份 JSON 後再試；"
                      "目前進度沒有被改動。",
        "mode_leeches": "常答錯",
        "leech_badge": "⚠ 常答錯",
        "library": "卡片庫",
        "browser": "瀏覽器",
        "browser_title": "卡片瀏覽器",
        "edit_card": "編輯卡",
        "edit_card_title": "編輯卡片",
        "edit_occ_kept": "這張卡有 {n} 個遮蓋（測驗時先蓋住、翻面才看得到），儲存時會保留，不用打任何語法。",
        "edit_photo_kept": "這張卡有 {n} 張照片，儲存時會保留，不用打任何語法。",
        "card_too_long": "內容太長了 — 一格最多 100,000 個字，刪掉一些再儲存",
        "delete_card": "刪除卡",
        "delete_confirm": "確定刪除這張卡？卡片會離開牌組且無法復原（桌面版沒有復原按鈕）；學習進度紀錄會保留，重新加入同一張卡，複習時間會接著算。想救回卡片，先匯出備份再刪。",
        "delete_many_confirm": "確定刪除選取的 {count} 張卡？卡片會離開牌組且無法復原（桌面版沒有復原按鈕）；學習進度紀錄會保留，重新加入同一張卡，複習時間會接著算。想救回卡片，先匯出備份再刪。",
        "card_saved": "✓ 卡片已更新",
        "card_deleted": "✓ 卡片已刪除",
        "cards_deleted": "✓ 已刪除 {count} 張卡",
        "import_csv": "匯入 CSV／Anki",
        "import_title": "匯入 CSV / TSV / Anki（.txt 或 .apkg）",
        "import_done": "✓ 已匯入 {count} 張卡到 {deck}",
        "import_none": "沒有可匯入的卡片（重複或空白列已跳過）。"
                       "每一列要有題目和答案，中間用逗號、分號或 Tab 分隔，"
                       "例如「apple,蘋果」；確認不是全部重複後再匯入。",
        "import_failed": "匯入失敗：{error}\n\n檢查檔案是 CSV／TSV／Anki 匯出、"
                         "UTF-8 編碼，前兩欄是題目與答案後再試；目前牌組沒有被改動。",
        "print_export": "列印／存成 PDF",
        "print_title": "儲存列印檔",
        "print_done": "已匯出 {cards} 張卡到 {path}\n用瀏覽器開啟這個檔案，按列印就能印出來，或選「另存為 PDF」。",
        "daily_goal": "每日目標",
        "daily_goal_title": "每日目標（張）",
        "daily_goal_hint": "每天想複習幾張就填幾張（1–500）。達到了只會輕輕提示一次，不會催你。",
        "daily_goal_bad": "每日目標還沒填好 — 請填 1 到 500 的整數，原本的目標沒有改。",
        "scheduler_title": "複習排程（決定下次何時複習）",
        "scheduler_hint": "經典排程（SM-2）不用調；依記憶調整（FSRS）會看你記得多少來決定下次複習，下面的設定只在選 FSRS 時有用。不確定就用經典排程。",
        "retention_title": "想記住多少（80–97%，90 是一般建議）— 越高複習越勤",
        "retention_bad": "「想記住多少」還沒填好 — 請填 80 到 97 的整數（90 是一般建議），原本的設定沒有改。",
        "fsrs_optimize": "依我的紀錄調整複習間隔",
        "fsrs_optimize_need": "需要至少 50 筆複習紀錄（目前 {samples} 筆）",
        "fsrs_optimize_done": "✓ 已依 {samples} 筆紀錄調整：之後複習間隔會{dir}一點，不用再設定。",
        "fsrs_optimize_keep": "已檢查 {samples} 筆紀錄，現在的複習間隔已經適合你，不用改",
        "goal_progress": "今日目標 {today}/{goal}",
        "goal_reached": "今日目標達成！{today}/{goal}",
        "goal_saved": "✓ 每日目標已設為 {goal} 張",
        "heatmap": "近 12 週每天複習多少",
        "stats_page": "統計",
        "stats_back": "← 返回",
        "stats_today": "今天",
        "stats_date": "{month} 月 {day} 日",
        "stats_weekdays": "一二三四五六日",
        "stats_weekday": "星期{weekday}",
        "stats_goal_done": "今日完成 {today} / {goal} 張",
        "stats_goal_remaining": "還差 {count} 張就到今天的目標，不用急",
        "stats_goal_reached": "今日目標達成！",
        "stats_streak": "連續學習",
        "stats_total_reviewed": "總複習數",
        "stats_accuracy": "正確率",
        "stats_due": "今天要複習",
        "stats_total_cards": "總卡數",
        "stats_heatmap_legend": "顏色越深 = 當天複習越多（0 / 1–4 / 5–9 / 10–19 / 20+ 張），外框是今天",
        "stats_heatmap_less": "少",
        "stats_heatmap_more": "多",
        "stats_week": "近 7 天每天複習幾張",
        "stats_week_hint": "柱子越高，那天複習越多；數字是那天複習的張數，最右邊是今天。",
        "stats_week_empty": "近 7 天還沒有複習紀錄 — 今天複習幾張，這裡就會出現柱子。",
        "stats_forecast": "未來 14 天要複習幾張",
        "stats_forecast_hint": "柱子是那天要複習的張數；最左邊是今天，之前沒複習完的也算在今天。",
        "stats_forecast_empty": "未來 14 天沒有排定的複習 — 學新卡或複習之後，這裡會顯示之後要複習的日子。",
        "stats_empty_title": "還沒有學習紀錄",
        "stats_empty_hint": "回主畫面複習第一張卡，這裡就會開始記錄連續天數與正確率。",
        "stats_empty_no_cards": "先新增一張卡、開啟牌組，或拍照做卡，複習後這裡就會有紀錄。",
        "stats_cards_unit": "張",
        "sort_due": "排序：先複習的在前",
        "sort_accuracy": "排序：最弱的在前",
        "sort_added": "排序：最新加入在前",
        "sort_question": "排序：題目 A→Z",
        "bulk_favorite": "批量收藏",
        "bulk_delete": "批量刪除",
        "bulk_tag": "加標籤",
        "bulk_tag_hint": "標籤（空格或逗號分隔，之後搜 #標籤）",
        "bulk_done": "✓ 已處理 {count} 張卡",
        "bulk_fav_done": "★ 已收藏 {count} 張 — 選「收藏」範圍就只練這些",
        "bulk_tag_done": "✓ 已幫 {count} 張加上標籤 — 搜尋 #標籤 就找得到",
        "bulk_fav_already": "★ 選的卡都已經收藏了，不用再按",
        "bulk_tag_already": "✓ 選的卡都已經有這些標籤了",
        "select_first": "先勾選卡片，再按收藏或加標籤",
        "tag_first": "先輸入標籤，再按加標籤",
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
        "folder_meta": "{decks} 個牌組 · {cards} 張 · 今天要複習 {due} 張",
        "folder_meta_none": "{decks} 個牌組 · {cards} 張 · 今天不用複習",
        "folder_meta_empty": "{decks} 個牌組 · 還沒有卡，先加入有卡的牌組",
        "folder_empty": "還沒有資料夾。建立一個，把多個牌組歸在一起，一鍵合併練習。",
        "folder_no_decks": "這個資料夾還沒有牌組，先編輯加入牌組。",
        "folder_no_cards": "這個資料夾裡的牌組還沒有卡 — 先在牌組裡新增或匯入卡片，再回來合併練習。",
        "folder_limit": "⚠ 資料夾已達上限（{n} 個），先刪除一個再新增",
        "folder_name_empty": "⚠ 先幫資料夾取個名字",
        "folder_name_duplicate": "⚠ 已有同名資料夾，換一個名稱",
        "folder_name_too_long": "⚠ 資料夾名稱太長 — 最多 60 個字，縮短一點再存，原本沒有改",
        "folder_delete_confirm": "刪除資料夾「{name}」？裡面 {n} 副牌組只是不再歸在一起，牌組與學習進度會保留；資料夾本身刪掉不能復原（之後可重新建立）。",
        "folder_deck_limit": "⚠ 一個資料夾最多放 {n} 個牌組",
        "folder_decks_more": "還有 {n} 副牌組沒顯示（已在資料夾裡的排在前面）",
        "folder_saved": "✓ 資料夾已儲存",
        "folder_deleted": "✓ 資料夾已刪除（牌組與進度保留）",
        "folder_started": "資料夾「{name}」· {cards} 張合併練習",
        "folder_pick_decks": "勾選要放入這個資料夾的牌組",
        "folder_decks_empty": "還沒有可加入的牌組，先開啟幾個牌組。",
        "mastery_unseen": "還沒學過",
        "mastery_learning": "學習中",
        "mastery_mastered": "已學會",
        "mastery_all": "全部（不篩選）",
        "mastery_line": "還沒學 {unseen} · 學習中 {learning} · 已學會 {mastered} · 熟練度 {percent}%",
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
        "quizlet_failed": "匯入失敗：{error}\n\n檢查文字／檔案可讀、分隔方式正確後再試；"
                          "目前牌組沒有被改動。",
        "starred_practice": "收藏專練",
        "starred_empty": "還沒有收藏卡。練習時點星星收藏幾張，再回來只練這些。",
        "starred_started": "★ 收藏專練 · {count} 張（所有模式都只出收藏卡）",
        "scope_empty": "這個範圍沒有卡片，換個範圍或標籤試試。",
        "mode_mistakes": "錯題本",
        "mistakes_practice": "錯題本專練",
        "mistakes_empty": "錯題本是空的。先練「全部」，答錯的卡會自動收集到這裡；答對一次還在，連續答對兩次就會離開錯題本。配對配錯、考試沒作答不會進來。",
        "missed_empty": "沒有答錯比較多的卡，很好 🎉 這裡放歷來答錯次數不少於答對的卡；答對多了就會離開這裡。",
        "leeches_empty": "沒有常答錯的卡，很好 🎉",
        "due_empty": "今天要複習的都清完了 🎉 可以換「全部」學新卡，或今天先休息。",
        "mistakes_started": "✗ 錯題本 · {count} 張（最弱的先練，連續答對兩次就離開錯題本）",
        "mistakes_started_shuffled": "✗ 錯題本 · {count} 張（洗牌開啟，順序已打亂；連續答對兩次就離開錯題本）",
        "badges_title": "成就徽章",
        "badges_count": "已解鎖 {unlocked} / {total}",
        "badge_progress": "{current} / {target}",
        "badge_match_best": "最佳 {seconds} 秒",
        "badge_match_none": "尚未完成配對遊戲",
        "shortcuts_title": "鍵盤快捷鍵",
        "shortcuts_hint": "不用背，忘了就按 ? 回來看。打字輸入時單鍵快捷鍵不會觸發，Ctrl+Z 是復原文字；其他 Ctrl 組合與 Esc 仍可用。",
        "shortcut_shortcuts": "開啟快捷鍵一覽",
        "shortcut_reveal": "顯示答案（只有此按鈕／空白鍵）",
        "shortcut_grade": "評分：不會／有點難／記得／很熟",
        "shortcut_option": "選擇題選項 A–D（或 1–4）",
        "shortcut_next": "下一題（不評分）",
        "shortcut_hint": "提示",
        "shortcut_favorite": "收藏／取消收藏",
        "shortcut_read_aloud": "朗讀／重播",
        "shortcut_read_slow": "慢速重播",
        "shortcut_scope_prev": "上一個練習範圍",
        "shortcut_scope_next": "下一個練習範圍",
        "shortcut_mistakes": "錯題本專練",
        "shortcut_starred": "收藏專練",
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
        "shortcut_paste_photo": "貼上複製好的圖片做卡（輸入欄外）",
        "shortcut_new_card": "新增卡片",
        "shortcut_palette": "快速搜尋卡片",
        "shortcut_close": "關閉彈窗／返回",
        "shortcut_sprint": "打字競速",
        "plan": "學習計畫",
        "plan_title": "學習計畫（每天學幾張）",
        "plan_hint": "設定目標日期（如考試日）與每天想學的新卡／複習量，CardMark 會自動算今天要做多少、預計何時完成。",
        "plan_target": "目標日期（YYYY-MM-DD，可留空）",
        "plan_daily_new": "每日新卡（張，0–500）",
        "plan_daily_review": "每日複習（張，0–1000）",
        "plan_reminder": "提醒（開啟 App 時提示，一天最多一次）",
        "plan_save": "儲存計畫",
        "plan_clear": "清除計畫",
        "plan_saved": "✓ 學習計畫已儲存",
        "plan_cleared": "學習計畫已清除",
        "plan_bad_date": "日期格式不對，請用 YYYY-MM-DD（例如 2027-01-15），或留空只設定每天學幾張。",
        "plan_quota_bad": "每日張數還沒填好 — 新卡請填 0 到 500、複習請填 0 到 1000 的整數，原本的計畫沒有改。",
        "plan_today": "今日計畫 {done}/{target} 張 · 新卡 {new} · 複習 {review}",
        "plan_none": "尚未設定學習計畫 — 點這裡設定目標日期與每天學幾張",
        "plan_status_ahead": "超前進度",
        "plan_status_on_track": "進度正常",
        "plan_status_behind": "比原計畫慢一點，照自己的步調就好",
        "plan_status_done": "計畫完成",
        "plan_status_past": "目標日期已過，重新設定一個吧",
        "plan_status_none": "",
        "plan_forecast": "目標 {target}（剩 {days} 天）· 預計 {finish} 完成 · 還沒學 {unseen} · 今天要複習 {due}",
        "plan_forecast_no_target": "還沒學 {unseen} · 今天要複習 {due} · 預計 {finish} 完成",
        "plan_ring": "{percent}%",
        "today_title": "今日推薦",
        "today_mix": "錯題 {mistakes} · 要複習 {due} · 新卡 {new}",
        "today_start": "一鍵開始 {count} 張",
        "today_empty": "今天沒有要複習的，也沒有錯題和新卡，休息一下",
        "today_started": "今日推薦 {count} 張 · 錯題 {mistakes} · 要複習 {due} · 新卡 {new}",
        "today_none": "今日推薦是空的 — 沒有要複習的、錯題或新卡。換「全部」學新卡，或今天先休息。",
        "today_no_cards": "這個牌組還沒有卡 — 先新增卡、開啟牌組，或拍照做卡，今日推薦就會出現。",
        "cover_title": "牌組封面",
        "cover_hint": "為「{name}」選封面色與圖示（只記在這台裝置，不會改牌組內容）。",
        "cover_color": "封面色",
        "cover_icon": "圖示",
        "cover_reset": "恢復預設",
        "cover_done": "完成",
        "cover_saved": "✓ 封面已更新",
        "cover_edit": "封面",
        "shortcut_today": "今日推薦一鍵開始",
        "reminder_streak_risk": "已連續學習 {streak} 天。今天有空的話，複習幾張就好。",
        "reminder_behind": "照自己的步調來就好 — 今日計畫還差 {remaining} 張，不用一次做完。",
        "reminder_past": "目標日期過了也沒關係 — 有空再慢慢來，或重新設一個日期。",
        "reminder_due_today": "今天有 {due} 張要複習，有空再慢慢來就好。",
        "reminder_today_done": "今日計畫完成！連續學習 {streak} 天。",
        "reminder_plan_done": "學習計畫全部完成，太強了！",
        "reminder_start_new": "今天有新卡可以學，有空再開始就好（今日計畫還差 {remaining} 張）。",
        "reminder_rest": "今天照自己的步調來就好。",
        "share": "分享包",
        "share_title": "分享包（.cardmark.json）",
        "share_hint": "把目前牌組傳給朋友：小牌組複製分享碼貼給對方就好；大牌組匯出分享包檔案再傳。照片檔案不會跟著走。匯入時會先預覽，確認後才加入，不會蓋掉你現在的牌組。",
        "share_current": "目前牌組：{name} · {count} 張卡 · {images} 個圖片引用",
        "share_export_file": "匯出分享包檔案",
        "share_copy_text": "複製分享文字",
        "share_copy_code": "複製分享碼",
        "share_import_file": "匯入分享包檔案",
        "share_paste_hint": "或貼上分享碼（CM1.…）",
        "share_paste_import": "用分享碼匯入",
        "share_exported": "✓ 分享包已匯出：{path}",
        "share_copied_text": "✓ 分享文字已複製，貼給朋友即可",
        "share_copy_failed": "複製失敗，請手動選取文字複製",
        "share_copied_code": "✓ 分享碼已複製",
        "share_code_too_big": "牌組太大，分享碼不適合複製 — 請改用分享包檔案匯出。",
        "share_bad": "分享包無法匯入：{error}\n\n確認分享碼完整複製／檔案沒損壞後再試；"
                     "目前牌組沒有被改動。",
        "share_preview_title": "匯入分享包預覽",
        "share_preview": "「{name}」· {count} 張卡 · {images} 個圖片引用",
        "share_preview_samples": "預覽：{samples}",
        "share_preview_images": "注意：圖片檔案未內嵌，照片卡會先顯示預留位置（引用清單在分享包內）。",
        "share_dropped": "⚠ 另有 {n} 張卡超過上限或損壞，未包含在分享包中",
        "share_truncated": "⚠ 有 {n} 張卡太長，內容被截短了",
        "share_preview_note": "確認後會新增一副牌組，不會蓋掉你現在的牌組。",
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
        "photo_tags": "Tags (space- or comma-separated)",
        "photo_target": "Saved to {deck}, image in its assets folder",
        "photo_save": "Save image card",
        "cancel": "Cancel",
        "notice_ok": "OK",
        "confirm_delete": "Delete",
        "save_failed": "Not saved yet — do not close yet. Free up disk space or check file permissions; your progress is still on screen and saving retries on the next action or when you close",
        "load_warning": "Some files could not be read (not UTF-8?) and were skipped: {files}",
        "migration_dangling": "Legacy data not migrated: {files} is a dangling link, kept untouched; fix or remove the link and restart to migrate",
        "load_missing": "These deck files were not found (moved or deleted?) — "
                        "open them again to continue:\n\n{files}",
        "export_failed": "Export failed: {error}\n\nPick a writable folder, "
                         "or close the app holding that file, then try again.",
        "scope_count": "{count} cards",
        "action_failed": "That did not work: {error}\n\nNothing was changed — "
                         "check the deck file is writable and try again.",
        "bulk_partial": "Only part finished: {done} of {total} cards "
                        "changed, the rest failed to write ({error}). "
                        "The view has reloaded — check and try again.",
        "photo_saved": "✓ Image card added", "photo_auto": "Gemini auto-make cards (key needed)", "photo_local": "Make on this device (no key, no network)", "photo_local_hint": "The photo never leaves this device. Tap Make on this device to read the words in the photo and make normal text cards — question and answer prefilled (editable), quiz starts at once, no typing.", "photo_local_none": "This computer could not read words in this photo, so no card was made — no image strip pretending to be one. Try a clearer photo, use Gemini auto-make, or fill in the question and meaning yourself and save.", "photo_gemini_hint": "The photo is uploaded to Gemini (network and key needed); it fills in question and meaning. Use on-device making if you do not want to upload.", "photo_save_fail": "The card was not saved yet; your photo is still here. Free disk space or check file permissions, then save again.", "photo_auto_save_fail": "The cards Gemini made were not saved yet; your photo is still here. Free disk space or check file permissions, then tap Gemini auto-make again (it reads the photo again), or fill in the card yourself.", "photo_side_hint_q": "You see this photo first, then recall the answer.", "photo_side_hint_a": "You see the question first; the photo appears on reveal.", "photo_auto_done": "✓ Made {n} cards — quiz starts now", "photo_auto_none": "Nothing in this photo could be split into cards. Try a clearer photo, or fill in the card yourself",
        "gemini_key": "Gemini API Key (photo auto-cards, this device only)", "gemini_key_ph": "Paste your Gemini API Key", "gemini_need_key": "No Gemini key yet — paste one for auto cards, or fill in the card yourself", "gemini_working": "Gemini is reading the photo…", "gemini_quota": "Gemini quota is used up — stopped, no auto payment. Use another key, or fill in the card yourself", "gemini_fail": "Gemini made no cards; your photo is still here. Retry, or fill in the card yourself", "gemini_busy": "Gemini is busy right now (not your photo or key); your photo is still here. Wait and retry, or fill in the card yourself", "gemini_timeout": "Gemini took too long; your photo is still here. Retry, or fill in the card yourself", "gemini_offline": "Cannot reach the network, so Gemini cannot run. Make the card on this device instead, or reconnect and retry.", "gemini_auth": "That Gemini key does not work (typo or no permission) — stopped. Check the key, or fill in the card yourself",
        "images_saved": "✓ {count} image cards added",
        "photo_answer_required": "Please fill in the answer first",
        "photo_question_required_hint":
            "Fill in the question when the image is the answer",
        "photo_missing": "[Image missing: {path}]",
        "photo_needs_pillow": "[Install Pillow to view this format: {path}]",
        "photo_preview_unavailable": "Preview unavailable — you can "
                                     "still save it",
        "image_placement": "Photo on",
        "image_in_question": "Question side",
        "image_in_answer": "Answer side",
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
        "mode_due": "To review",
        "mode_missed": "More misses",
        "tag": "Tag",
        "all_tags": "All tags",
        "shuffle": "Shuffle",
        "reverse": "Answer first",
        "type_answer": "Type answer",
        "reduce_motion": "Reduce animation",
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
        "grade_again": "1 Forgot",
        "grade_hard": "2 Shaky",
        "grade_good": "3 Got it",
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
        "no_cards": "No cards match. Adjust the mode/tag filters.",
        "empty_deck": "Loaded {files} file(s), but they contain no "
                      "cards (0). Check the format (## Question) or "
                      "add a card.",
        "no_deck": "No deck loaded yet. Open Markdown files or load the "
                   "built-in examples to begin.",
        "first_run_examples": "First time here? These are the built-in "
                              "examples — try practising. For your own "
                              "cards, add a card or make one from a "
                              "photo; if you already have a file, open "
                              "or import it, so your cards do not mix "
                              "into the examples.",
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
        "stat_due": "To review today",
        "stat_missed": "Missed",
        "stat_accuracy": "Lifetime accuracy",
        "stat_tags": "Tags",
                "next_review": "Next review: {when} ({due})",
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
        "assessment_locked": "Search, browse and edit are locked during practice/exam",
        "search_hint": "Type a question, answer or #tag",
        "search_empty": "No cards match — try another keyword, search by #tag, or clear the search to see everything.",
        "browser_empty_filter": "No cards at this level yet — switch to All (no filter), or practice a few first.",
        "browser_empty_deck": "This deck has no cards yet — add a card or open a deck first.",
        "search_count": "{count} card(s)",
        "new_card": "New card",
        "new_card_title": "New text card",
        "new_card_question": "Question (required)",
        "new_card_answer": "Answer (required)",
        "new_card_save": "Save card",
        "new_card_saved": "✓ Text card added",
        "new_card_required": "Fill in both question and answer",
        "new_card_required_q": "Question is empty — write the question first",
        "new_card_required_a": "Answer is empty — write the answer first",
        "duplicate_card_warn": "This deck already has a card with the same question. Press Save again to add it anyway, or change the question.",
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
        "theme": "Theme", "theme_more": "More themes", "theme_pick": "Theme (tap to preview)",
        "theme_light": "Light",
        "theme_night": "Night",
        "theme_sakura": "Sakura Pink",
        "theme_matcha": "Uji Matcha",
        "theme_apricot": "Apricot Dusk",
        "theme_lagoon": "Sky Lagoon",
        "theme_lavender": "Lavender Cloud",
        "theme_butter": "Vanilla Butter",
        "theme_aurora": "Aurora Midnight",
        "theme_peach": "Peach Soda",
        "theme_mint": "Mint Soda",
        "theme_lemon": "Lemon Sorbet",
        "theme_blueberry": "Blueberry Yogurt",
        "theme_rose": "Rose Latte",
        "theme_ocean": "Deep Ocean",
        "theme_coral": "Sunset Coral",
        "theme_nebula": "Nebula Violet",
        "theme_caramel": "Caramel Pudding",
        "theme_mist": "Mist Grey-Blue",        "theme_sage": "Sage",        "theme_sand": "Oat Sand",        "theme_plum": "Plum Grey",        "theme_forest": "Pine Night",        "theme_cocoa": "Cocoa Night",
        "hint": "Hint",
        "next_card": "Next",
        "speak_question": "Read question",
        "speak_answer": "Read answer",
        "tts_unavailable": "It could not read just now. Check the volume is on and try again; if it still fails, this computer may not have a voice for this language — add one in the system speech settings, or say it out loud yourself.",
        "tts_empty": "No words to read on this side (it may be a photo card). Flip the card or try the next one.",
        "decks": "Decks",
        "decks_title": "Deck library",
        "decks_recent": "Recent",
        "decks_favorite": "Starred decks",
        "decks_current": "Current deck",
        "decks_empty": "Nothing yet — open a deck and it will appear here.",
        "deck_meta": "{cards} cards · {due} to review today",
        "deck_meta_none": "{cards} cards · nothing to review today",
        "deck_meta_empty": "No cards yet — add or import some",
        "deck_star": "☆ Star",
        "deck_starred": "★ Starred",
        "multiple_choice": "Multiple choice",
        "mc_title": "Multiple choice — pick the right answer",
        "mc_correct": "✓ Correct",
        "mc_wrong": "✗ Correct answer: {answer}",
        "mc_unavailable": "Cannot build options: you need at least two cards with different answers, and photo answers need a written meaning first. Add a few cards, or practise in Learn mode.",
        "mc_skipped": "Skipped {n} card(s) with no possible options",
        "exam": "Timed exam",
        "exam_title": "Timed exam",
        "exam_count": "Questions",
        "exam_minutes": "Time (minutes)",
        "exam_start": "Start exam",
        "exam_remaining": "⏱ {time} left · Q {current}/{total}",
        "exam_warning": "Under a minute left",
        "exam_critical": "Last 10 seconds",
        "exam_exit": "End exam",
        "exam_exited": "Exam ended — answered cards count, "
            "unanswered ones do not",
        "exam_done_title": "Exam report",
        "exam_score": "{score} points (out of 100) · {correct}/{total} correct ({accuracy}) · took {elapsed}",
        "exam_time_up": "Time is up — handed in automatically.",
        "exam_missed": "{count} wrong or unanswered",
        "exam_retry_missed": "Retry wrong & unanswered",
        "exam_available": "{count} cards can be asked · 1-{count} questions · 1-180 minutes",
        "exam_invalid": "Questions and time must be numbers "
                        "(1-{count} questions, 1-180 minutes) — fix them to start.",
        "exam_no_missed": "All correct — nothing to retry.",
        "exam_missed_more": "…and {count} more (retry covers them all)",
        "learn": "Learn",
        "learn_title": "Learn — correct levels up, wrong restarts (mastered {mastered}/{total})",
        "learn_reverse_title": "Learn — reversed: see the answer, think of the question (mastered {mastered}/{total})",
        "learn_level": "This card: {level}/{target} right — {target} right means learned",
        "learn_unavailable": "These cards cannot be learned yet — question and answer both need words or a photo, or add a few cards first.",
        "learn_done_title": "Learn complete",
        "learn_done": "Learned {mastered}/{total} · accuracy {accuracy} · {elapsed}",
        "learn_again": "Learn again",
        "match": "Match",
        "match_title": "Match",
        "match_status": "⏱ {time} · matched {matched}/{pairs} · mistakes {mistakes}",
        "match_restart": "Restart",
        "match_unavailable": "Only {pairs} pairable pair(s) — need at least 2, with question and answer each within 80 characters. Add a few short cards, then play Match.",
        "match_same_kind": "Those are both on the same side — pair one question with one answer. Switched your pick to this tile.",
        "match_done": "🎉 Matched! Time {time} · {mistakes} mistakes",
        "match_best": "Best {time}",
        "match_record": "🏆 New record!",
        "practice": "Practice",
        "write": "Write",
        "spell": "Spell",
        "write_title": "Write — type the answer ({done}/{total} done)",
        "spell_title": "Spell — listen and spell it ({done}/{total} done)",
        "write_chip": "Type the answer",
        "spell_chip": "Listen, then spell it",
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
        "dictation_chip": "Listen, then type what you hear",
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
        "blocks_lives_left": "{n} lives left",
        "browser_due": "Due {date}",
        "browser_new": "Not studied yet",
        "browser_accuracy": "{n}% correct",
        "blocks_game_over": "Game over! Score {score} · cleared {cleared} · Lv.{level}",
        "blocks_hint": "Type the answer before the block lands — it keeps speeding up.",
        "backup": "Backup",
        "backup_export": "Export backup",
        "backup_import": "Import backup",
        "backup_title": "Progress backup / restore",
        "backup_exported": "✓ Backup exported to {path}",
        "backup_choose_mode": "Backup from {when}: {decks} decks, {cards} cards, {stats} progress records, {daily} daily entries. Merge restore never deletes your current decks or progress — it folds in the backup's newer progress and adds its decks alongside; overwrite restore replaces your current progress with the backup (your current deck files stay, backup decks are added alongside). If unsure, choose merge.",
        "backup_dropped": "⚠ This backup had {n} damaged entries that were dropped — it is incomplete; overwriting makes the loss permanent. Merge is safer.",
        "backup_no_decks": "This backup has no decks: your current deck files stay either way; its progress and settings restore the way you choose.",
        "backup_merge": "Merge restore",
        "backup_overwrite": "Overwrite restore",
        "backup_done": "✓ Progress restored ({mode})",
        "backup_done_decks": "✓ Progress restored ({mode}); imported {n} deck cards",
        "backup_bad": "Could not restore: {error}\n\nCheck that this is a CardMark "
                      "backup JSON and try again; your progress was not changed.",
        "mode_leeches": "Often missed",
        "leech_badge": "⚠ Often missed",
        "library": "Library",
        "browser": "Browser",
        "browser_title": "Card browser",
        "edit_card": "Edit card",
        "edit_card_title": "Edit card",
        "edit_occ_kept": "This card has {n} cover(s) (hidden until you flip it); they are kept when you save — no syntax to type.",
        "edit_photo_kept": "This card has {n} photo(s); they are kept when you save — no syntax to type.",
        "card_too_long": "Too long — one box holds at most 100,000 characters; delete some and save again",
        "delete_card": "Delete card",
        "delete_confirm": "Delete this card? It leaves the deck and cannot be undone (desktop has no Undo button); its learning-progress record is kept, so re-adding the same card restores its schedule. Export a backup first if you may want the card back.",
        "delete_many_confirm": "Delete the {count} selected cards? "
                                "They leave the deck and cannot be "
                                "undone (desktop has no Undo "
                                "button); "
                                "learning-progress records "
                                "are kept, so re-adding "
                                "the same card restores its "
                                "schedule. Export a backup first "
                                "to keep a copy.",
        "card_saved": "✓ Card updated",
        "card_deleted": "✓ Card deleted",
        "cards_deleted": "✓ {count} cards deleted",
        "import_csv": "Import CSV / Anki",
        "import_title": "Import CSV / TSV / Anki (.txt or .apkg)",
        "import_done": "✓ Imported {count} cards to {deck}",
        "import_none": "No importable cards (duplicates/blanks skipped). "
                       "Each row needs a question and an answer separated by a comma, semicolon or tab, like \"apple,蘋果\"; check it is not all duplicates, then import again.",
        "import_failed": "Import failed: {error}\n\nCheck the file is a CSV/TSV/Anki "
                         "export in UTF-8 with question and answer in the first two columns; your decks were not changed.",
        "print_export": "Print / save as PDF",
        "print_title": "Save print file",
        "print_done": "Exported {cards} card(s) to {path}\nOpen this file in your browser, then Print, or Save as PDF.",
        "daily_goal": "Daily goal",
        "daily_goal_title": "Daily goal (cards)",
        "daily_goal_hint": "How many cards a day feels right (1-500). Reaching it gets one gentle note, never nagging.",
        "daily_goal_bad": "Daily goal not saved — enter a whole number from 1 to 500. Your current goal is unchanged.",
        "scheduler_title": "Review schedule (when cards come back)",
        "scheduler_hint": "Classic schedule (SM-2) needs no tuning; memory-based spacing (FSRS) decides the next review from how well you remember, and the settings below only apply with FSRS. Not sure? Stay with Classic.",
        "retention_title": "How much you want to remember (80-97%, 90 is a good default) — higher means reviewing more often",
        "retention_bad": "How much to remember is not saved — enter a whole number from 80 to 97 (90 is a good default). Your current setting is unchanged.",
        "fsrs_optimize": "Tune review spacing from my history",
        "fsrs_optimize_need": "Needs 50+ review records first (have {samples}); review for a while, then come back",
        "fsrs_optimize_done": "✓ Adjusted from {samples} reviews: gaps between reviews will get a bit {dir}. Nothing else to set.",
        "fsrs_optimize_keep": "Checked {samples} reviews; your current review spacing already fits you, so nothing changed",
        "goal_progress": "Today {today}/{goal}",
        "goal_reached": "Daily goal reached! {today}/{goal}",
        "goal_saved": "✓ Daily goal set to {goal} cards",
        "heatmap": "Reviews per day, last 12 weeks",
        "stats_page": "Statistics",
        "stats_back": "← Back",
        "stats_today": "Today",
        "stats_date": "{month}/{day}",
        "stats_weekdays": "Mon Tue Wed Thu Fri Sat Sun",
        "stats_weekday": "{weekday}",
        "stats_goal_done": "{today} / {goal} cards today",
        "stats_goal_remaining": "{count} more to today's goal — no rush",
        "stats_goal_reached": "Daily goal reached!",
        "stats_streak": "Study streak",
        "stats_total_reviewed": "Total reviews",
        "stats_accuracy": "Accuracy",
        "stats_due": "Due today",
        "stats_total_cards": "Total cards",
        "stats_heatmap_legend": "Darker = more reviews that day (0 / 1-4 / 5-9 / 10-19 / 20+), outlined cell is today",
        "stats_heatmap_less": "Less",
        "stats_heatmap_more": "More",
        "stats_week": "Reviews per day, last 7 days",
        "stats_week_hint": "Taller bar = more reviews that day; the number is how many cards, and the rightmost bar is today.",
        "stats_week_empty": "No reviews in the last 7 days yet — review a few cards today and bars will appear here.",
        "stats_forecast": "Cards to review, next 14 days",
        "stats_forecast_hint": "Each bar is how many cards come back that day; the leftmost bar is today, including anything left over from before.",
        "stats_forecast_empty": "Nothing scheduled in the next 14 days — after you learn or review cards, upcoming review days will show here.",
        "stats_empty_title": "No study history yet",
        "stats_empty_hint": "Review your first card on the main screen and your streak and accuracy will start here.",
        "stats_empty_no_cards": "Add a card, open a deck, or make one from a photo first — records appear after you review.",
        "stats_cards_unit": "cards",
        "sort_due": "Sort: review first",
        "sort_accuracy": "Sort: weakest first",
        "sort_added": "Sort: newest first",
        "sort_question": "Sort: question A-Z",
        "bulk_favorite": "Star selected",
        "bulk_delete": "Delete selected",
        "bulk_tag": "Add tags",
        "bulk_tag_hint": "Tags (space- or comma-separated; search #tag later)",
        "bulk_done": "✓ {count} cards updated",
        "bulk_fav_done": "★ Starred {count} cards — pick the Starred scope to practise only these",
        "bulk_tag_done": "✓ Tags added to {count} cards — search #tag to find them",
        "bulk_fav_already": "★ Those cards are already starred",
        "bulk_tag_already": "✓ Those cards already have those tags",
        "select_first": "Select cards first, then star or tag them",
        "tag_first": "Type a tag first, then tap Add tags",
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
        "folder_meta": "{decks} decks · {cards} cards · {due} to review today",
        "folder_meta_none": "{decks} decks · {cards} cards · nothing to review today",
        "folder_meta_empty": "{decks} decks · no cards yet — add a deck with cards",
        "folder_empty": "No folders yet. Create one to group decks and practise them together in one tap.",
        "folder_no_decks": "This folder has no decks yet — edit it to add some.",
        "folder_no_cards": "The decks in this folder have no cards yet — add or import cards in a deck first, then come back to practise them together.",
        "folder_limit": "⚠ Folder limit reached ({n}); delete one first",
        "folder_name_empty": "⚠ Give the folder a name first",
        "folder_name_duplicate": "⚠ A folder with that name exists",
        "folder_name_too_long": "⚠ Folder name is too long — 60 characters at most; shorten it and save again, nothing was changed",
        "folder_delete_confirm": "Delete folder \u201c{name}\u201d? Its {n} decks just stop being grouped together — decks and progress are kept. The folder itself cannot be undone (you can create it again later).",
        "folder_deck_limit": "⚠ A folder holds at most {n} decks",
        "folder_decks_more": "{n} more decks not shown (folder members come first)",
        "folder_saved": "✓ Folder saved",
        "folder_deleted": "✓ Folder deleted (decks and progress kept)",
        "folder_started": "Folder “{name}” · {cards} cards merged",
        "folder_pick_decks": "Tick the decks that belong in this folder",
        "folder_decks_empty": "No decks to add yet — open a few decks first.",
        "mastery_unseen": "Not studied yet",
        "mastery_learning": "Learning",
        "mastery_mastered": "Learned",
        "mastery_all": "All (no filter)",
        "mastery_line": "Not started {unseen} · Learning {learning} · Learned {mastered} · {percent}% there",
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
        "quizlet_failed": "Import failed: {error}\n\nCheck the text/file is readable "
                          "and the separators are right, then try again; your decks were not changed.",
        "starred_practice": "Starred only",
        "starred_empty": "No starred cards yet — star a few first.",
        "starred_started": "★ Starred only · {count} cards (every mode uses starred cards)",
        "scope_empty": "No cards in this scope — try another scope or tag.",
        "mode_mistakes": "Mistakes",
        "mistakes_practice": "Mistake book",
        "mistakes_empty": "The mistake book is empty. Practise under All first — missed cards collect here automatically; one correct keeps a card in, and two correct in a row moves a card out. Match misses and unanswered exam cards do not enter.",
        "missed_empty": "No cards missed more than answered right. Cards missed at least as often as answered right live here; more right answers move them out.",
        "leeches_empty": "No often-missed cards. Well done.",
        "due_empty": "All caught up for today. Switch to All for new cards, or rest.",
        "mistakes_started": "\u2717 Mistake book \u00b7 {count} cards (weakest first; two correct in a row moves a card out)",
        "mistakes_started_shuffled": "\u2717 Mistake book \u00b7 {count} cards (Shuffle is on, so the order is shuffled; two correct in a row moves a card out)",
        "badges_title": "Achievements",
        "badges_count": "{unlocked} of {total} unlocked",
        "badge_progress": "{current} / {target}",
        "badge_match_best": "Best {seconds}s",
        "badge_match_none": "No finished Match game yet",
        "shortcuts_title": "Keyboard shortcuts",
        "shortcuts_hint": "No need to memorise — press ? any time to check. Single-key shortcuts pause while you type and Ctrl+Z undoes text there; other Ctrl combos and Esc still work.",
        "shortcut_shortcuts": "Open this shortcut sheet",
        "shortcut_reveal": "Show answer (button / Space only)",
        "shortcut_grade": "Grade Forgot / Shaky / Got it / Easy",
        "shortcut_option": "Pick multiple-choice option A–D (or 1–4)",
        "shortcut_next": "Next card (no grade)",
        "shortcut_hint": "Hint",
        "shortcut_favorite": "Star / unstar card",
        "shortcut_read_aloud": "Read aloud / replay",
        "shortcut_read_slow": "Slow replay",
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
        "shortcut_paste_photo": "Paste a copied picture as a card (outside text fields)",
        "shortcut_new_card": "New card",
        "shortcut_palette": "Quick-search cards",
        "shortcut_close": "Close sheet / go back",
        "shortcut_sprint": "Typing sprint",
        "plan": "Study plan",
        "plan_title": "Study plan",
        "plan_hint": "Set a target date (e.g. exam day) and how many new/review cards per day; CardMark works out today's amount and when you will finish.",
        "plan_target": "Target date (YYYY-MM-DD, optional)",
        "plan_daily_new": "New cards per day (0-500)",
        "plan_daily_review": "Reviews per day (0-1000)",
        "plan_reminder": "Reminder (on app open, at most once a day)",
        "plan_save": "Save plan",
        "plan_clear": "Clear plan",
        "plan_saved": "✓ Study plan saved",
        "plan_cleared": "Study plan cleared",
        "plan_bad_date": "Date must be YYYY-MM-DD (e.g. 2027-01-15), or empty to set only how many cards per day.",
        "plan_quota_bad": "Daily amounts not saved — enter whole numbers: new cards 0 to 500, reviews 0 to 1000. Your current plan is unchanged.",
        "plan_today": "Today's plan {done}/{target} · new {new} · review {review}",
        "plan_none": "No study plan yet — tap to set a target date and how many cards per day",
        "plan_status_ahead": "Ahead of schedule",
        "plan_status_on_track": "On track",
        "plan_status_behind": "A little slower than planned — your own pace is fine",
        "plan_status_done": "Plan complete",
        "plan_status_past": "Target date passed — set a new one",
        "plan_status_none": "",
        "plan_forecast": "Target {target} ({days} days left) · projected finish {finish} · not started {unseen} · to review today {due}",
        "plan_forecast_no_target": "Not started {unseen} · to review today {due} · projected finish {finish}",
        "plan_ring": "{percent}%",
        "today_title": "Today's picks",
        "today_mix": "Mistakes {mistakes} · to review {due} · new {new}",
        "today_start": "Start {count} cards",
        "today_empty": "Nothing to review, no mistakes or new cards today — rest day",
        "today_started": "Today's picks: {count} cards · mistakes {mistakes} · to review {due} · new {new}",
        "today_none": "Today's picks are empty — nothing to review, no mistakes or new cards. Switch to All to learn new cards, or rest today.",
        "today_no_cards": "This deck has no cards yet — add a card, open a deck, or make one from a photo and today's picks will appear.",
        "cover_title": "Deck cover",
        "cover_hint": "Pick a cover colour and icon for \u201c{name}\u201d (remembered on this device only; your cards do not change).",
        "cover_color": "Colour",
        "cover_icon": "Icon",
        "cover_reset": "Reset to default",
        "cover_done": "Done",
        "cover_saved": "\u2713 Cover updated",
        "cover_edit": "Cover",
        "shortcut_today": "Start today's picks",
        "reminder_streak_risk": "{streak} days in a row. If you have a moment today, a few cards is plenty.",
        "reminder_behind": "At your own pace — {remaining} cards left in today's plan, no need to finish them all at once.",
        "reminder_past": "The target date has passed, and that is fine — carry on when you have time, or set a new date.",
        "reminder_due_today": "{due} cards to review today — whenever you have a moment.",
        "reminder_today_done": "Today's plan complete! {streak}-day streak.",
        "reminder_plan_done": "Study plan fully complete. Amazing!",
        "reminder_start_new": "New cards are ready when you are ({remaining} left in today's plan).",
        "reminder_rest": "Take today at your own pace.",
        "share": "Share pack",
        "share_title": "Share pack (.cardmark.json)",
        "share_hint": "Send this deck to a friend: copy a share code for a small deck, or export the pack file for a big one. Photo files do not travel with it. Imports preview first and never replace your current decks.",
        "share_current": "Current deck: {name} · {count} cards · {images} image reference(s)",
        "share_export_file": "Export pack file",
        "share_copy_text": "Copy share text",
        "share_copy_code": "Copy share code",
        "share_import_file": "Import pack file",
        "share_paste_hint": "Or paste a share code (CM1.…)",
        "share_paste_import": "Import from code",
        "share_exported": "✓ Share pack exported: {path}",
        "share_copied_text": "✓ Share text copied — paste it to a friend",
        "share_copy_failed": "Copy failed — select the text and copy manually",
        "share_copied_code": "✓ Share code copied",
        "share_code_too_big": "Deck too big for a copyable code — export the pack file instead.",
        "share_bad": "Share pack cannot be imported: {error}\n\nCheck the code was copied "
                     "in full / the file is intact and try again; your decks were not changed.",
        "share_preview_title": "Import share pack preview",
        "share_preview": "“{name}” · {count} cards · {images} image reference(s)",
        "share_preview_samples": "Preview: {samples}",
        "share_preview_images": "Note: image files are not embedded; photo cards show a placeholder first (references are listed in the pack).",
        "share_dropped": "⚠ {n} more cards were over the limit or damaged and are not in this pack",
        "share_truncated": "⚠ {n} card(s) were too long and got shortened",
        "share_preview_note": "Importing adds a new deck and never replaces yours.",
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


# v3.10.549: English count copy reads the count it shows —
# "1 cards / 1 decks / 1 days" used to sit beside the one
# card/deck/day it plainly meant.  Only the template is
# singularised, before values are substituted, so a deck
# named "1 cards" keeps its own name (mirrors mobile
# singularizeCountCopy).
_COUNT_COPY_SINGULARS = (
    ("file(s), but they contain", "file, but it contains"),
    ("missed card(s)", "missed card"),
    ("pairable pair(s)", "pairable pair"),
    ("active days", "active day"),
    ("lives left", "life left"),
    ("new cards are", "new card is"),
    ("damaged entries in saved data were", "damaged entry in saved data was"),
    ("cover(s) (hidden until you flip it); they are", "cover (hidden until you flip it); it is"),
    ("duplicate(s)", "duplicate"),
    ("warning(s)", "warning"),
    ("warnings", "warning"),
    ("selected cards? They leave", "selected card? It leaves"),
    ("selected cards? You can tap Undo right after to get them all back",
     "selected card? You can tap Undo right after to get it back"),
    ("more cards were over the limit or damaged and are not",
     "more card was over the limit or damaged and is not"),
    ("cards left in today's plan, no need to finish them all at once",
     "card left in today's plan, no need to finish it all at once"),
    ("more (retry covers them all)", "more (retry covers it too)"),
    ("more cards were", "more card was"),
    ("were imported", "was imported"),
    ("more file(s) were", "more file was"),
    ("damaged entries that were", "damaged entry that was"),
    ("photo(s); they are", "photo; it is"),
    ("cover(s); they are", "cover; it is"),
    ("daily entries", "daily entry"),
    ("progress records", "progress record"),
    ("image reference(s)", "image reference"),
    ("image cards", "image card"),
    ("deck cards", "deck card"),
    ("cards are", "card is"),
    ("cards were", "card was"),
    ("decks just stop", "deck just stops"),
    ("file(s) were", "file was"),
    ("folder(s) were", "folder was"),
    ("card(s) were", "card was"),
    ("more decks", "more deck"),
    ("entries", "entry"),
    ("duplicates", "duplicate"),
    ("characters", "character"),
    ("questions", "question"),
    ("minutes", "minute"),
    ("seconds", "second"),
    ("mistakes", "mistake"),
    ("reviews", "review"),
    ("records", "record"),
    ("folders", "folder"),
    ("covers", "cover"),
    ("points", "point"),
    ("pairs", "pair"),
    ("decks", "deck"),
    ("cards", "card"),
    ("days", "day"),
    ("rows", "row"),
    ("card(s)", "card"),
    ("file(s)", "file"),
    ("folder(s)", "folder"),
    ("line(s)", "line"),
    ("photo(s)", "photo"),
    ("cover(s)", "cover"),
    ("pair(s)", "pair"),
)

# v3.10.578: the plural side reads as the count too —
# "2 card(s) / 2 file(s)" beside two plain cards/files.
_COUNT_COPY_PLURALS = (
    ("file(s), but they contain", "files, but they contain"),
    ("missed card(s)", "missed cards"),
    ("pairable pair(s)", "pairable pairs"),
    ("cover(s) (hidden until you flip it); they are",
     "covers (hidden until you flip it); they are"),
    ("duplicate(s)", "duplicates"),
    ("warning(s)", "warnings"),
    ("more file(s) were", "more files were"),
    ("photo(s); they are", "photos; they are"),
    ("cover(s); they are", "covers; they are"),
    ("image reference(s)", "image references"),
    ("file(s) were", "files were"),
    ("folder(s) were", "folders were"),
    ("card(s) were", "cards were"),
    ("card(s)", "cards"),
    ("file(s)", "files"),
    ("folder(s)", "folders"),
    ("line(s)", "lines"),
    ("photo(s)", "photos"),
    ("cover(s)", "covers"),
    ("pair(s)", "pairs"),
)


def singularize_count_copy(template: str, values: dict) -> str:
    if not isinstance(template, str) or not values:
        return template
    out = template
    for name, value in values.items():
        one = value == 1 and not isinstance(value, bool) or \
            (isinstance(value, str) and value.strip() == "1")
        esc = re.escape(str(name))
        if not one:
            for bracketed, plural in _COUNT_COPY_PLURALS:
                out = re.sub(
                    r"(\{" + esc + r"\}\s+)"
                    + re.escape(bracketed) + r"(?![A-Za-z])",
                    r"\g<1>" + plural, out)
            continue
        out = re.sub(r"\b1-\{" + esc + r"\}\s+questions\b",
                     "1 question", out)
        for plural, singular in _COUNT_COPY_SINGULARS:
            out = re.sub(
                r"(\{" + esc + r"\}\s+)"
                + re.escape(plural) + r"(?![A-Za-z])",
                r"\g<1>" + singular, out)
    return out


def translate(language: str, key: str, **kwargs) -> str:
    table = STRINGS.get(language) if isinstance(language, str) \
        else None
    text = (table or STRINGS["zh"]).get(key, key)
    if kwargs and language == "en":
        text = singularize_count_copy(text, kwargs)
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
        scheduler_algorithm: str = "sm2",
        fsrs_retention: float = flashdrill.DEFAULT_RETENTION,
        fsrs_scale: float = 1.0,
    ) -> None:
        self.cards = list(cards)
        self.stats = stats
        self.reverse = reverse
        self.type_mode = type_mode
        self.on_grade = on_grade
        self.daily = daily
        self.scheduler_algorithm = \
            flashdrill.clean_scheduler_algorithm(scheduler_algorithm)
        self.fsrs_retention = flashdrill.clean_retention(fsrs_retention)
        self.fsrs_scale = flashdrill.clean_fsrs_scale(fsrs_scale)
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

    def _daily_entry_snapshot(self, key: Optional[str] = None):
        """(day key, deep copy of that day's entry or None).

        The only daily mutation a grade/undo performs is on one
        day's entry, so snapshots carry that entry alone instead
        of the whole history (v3.8.5 scale pass).
        """
        if self.daily is None:
            return None, None
        if key is None:
            key = datetime.now().date().isoformat()
        entry = self.daily.get(key)
        return key, copy.deepcopy(entry) if entry is not None else None

    def _restore_daily_entry(self, key, entry) -> None:
        if self.daily is None or key is None:
            return
        if entry is None:
            self.daily.pop(key, None)
        else:
            self.daily[key] = copy.deepcopy(entry)

    def grade(self, grade: int) -> Optional[dict]:
        """Grade the current card (1–4), advance, return its SM-2 record.

        Returns ``None`` when the session is finished or the answer has
        not been revealed yet, so the GUI can simply ignore stray keys.
        """
        card = self.current
        if card is None or not self.revealed or grade not in flashdrill.GRADES:
            return None
        # Snapshot everything undo must restore, before mutating.
        # Only today's daily entry can move (record_review_day
        # touches exactly one day), so the snapshot carries that
        # entry alone — a full daily deepcopy per grade made a
        # 20,000-card session retain a copy of the whole history
        # for every card graded (v3.8.5).
        today = datetime.now().date()
        daily_key, daily_entry = self._daily_entry_snapshot(
            today.isoformat())
        self._undo_stack.append({
            "card": card, "grade": grade, "index": self.index,
            "record": copy.deepcopy(self.stats.get(card.id)),
            "reviewed": self.reviewed, "correct": self.correct,
            "streak": self.streak, "best_streak": self.best_streak,
            "grade_counts": dict(self.grade_counts),
            "daily_key": daily_key, "daily_entry": daily_entry,
        })
        record = self.stats.setdefault(card.id, {
            "right": 0, "wrong": 0, "ease": flashdrill.DEFAULT_EASE,
            "interval": 0, "reps": 0, "due": None, "last_reviewed": None,
        })
        record["question"], record["answer"] = card.question, card.answer
        flashdrill.schedule_update(
            record, grade, algorithm=self.scheduler_algorithm,
            retention=self.fsrs_retention,
            scale=getattr(self, "fsrs_scale", 1.0))
        if self.daily is not None:
            # Same explicit day the snapshot took, so a grade
            # landing on midnight still undoes the day it moved.
            flashdrill.record_review_day(self.daily, grade,
                                         today=today)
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
                self._restore_daily_entry(
                    _snap["daily_key"], _snap["daily_entry"])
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
        snap = self._undo_stack[-1]
        card = snap["card"]
        # Rollback snapshot for a failed persist: only this
        # card's record and the one daily entry undo moves.
        # Deep-copying the whole stats dict here froze undo for
        # ~0.2 s on a 20,000-card deck (v3.8.5).
        _before = {
            "index": self.index, "reviewed": self.reviewed,
            "correct": self.correct, "streak": self.streak,
            "best_streak": self.best_streak,
            "grade_counts": dict(self.grade_counts),
            "graded": list(self.graded),
            "revealed": self.revealed,
            "record": copy.deepcopy(self.stats.get(card.id)),
            "daily": self._daily_entry_snapshot(snap["daily_key"]),
        }
        self._undo_stack.pop()
        if snap["record"] is None:
            self.stats.pop(card.id, None)
        else:
            self.stats[card.id] = snap["record"]
        self._restore_daily_entry(snap["daily_key"],
                                  snap["daily_entry"])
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
                if _before["record"] is None:
                    self.stats.pop(card.id, None)
                else:
                    self.stats[card.id] = _before["record"]
                self._restore_daily_entry(*_before["daily"])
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


class BulkPartialError(Exception):
    """A bulk deck rewrite changed some files, then failed."""

    def __init__(self, done: int, total: int, error: Exception):
        super().__init__(str(error))
        self.done = done
        self.total = total
        self.error = error


class AppState:
    """Loaded decks + persistent stats, independent of the GUI toolkit."""

    def __init__(self, stats_file: Optional[Path] = None) -> None:
        # v3.10.1: dangling-symlink migration dests, told once;
        # the GUI flashes these at startup.
        self.migration_warnings: list[str] = []
        if stats_file is None:
            migrate_legacy_data(warnings=self.migration_warnings)
        self.stats_file = Path(stats_file) if stats_file else default_stats_path()
        self.cards: list[Card] = []
        self.issues: list = []
        self.deck_paths: list[Path] = []
        self.stats: dict[str, dict] = {}
        # Files skipped because they were not readable UTF-8; the
        # GUI surfaces these instead of crashing (core loaders raise
        # UnicodeDecodeError, which is not an OSError).
        self.load_warnings: list[str] = []
        # GUI installs a debounced saver here (v3.7.6): grading a
        # large deck then coalesces the full-stats JSON + fsync
        # instead of paying it on every grade.  Headless use keeps
        # the synchronous write.  flush_stats() always writes now.
        self.deferred_save = None
        self._stats_pending = False  # v3.10.12: deferred, not on disk
        # Dashboard data cache (v3.7.8): dashboard metrics, plan
        # forecast and today recommendation are each O(deck) and
        # the strip redraws on resize/theme/language/grade.  Every
        # stats/daily mutation funnels through save_stats() (grade,
        # undo, favourite, backup…) or load_paths(), so one
        # revision counter is a sound invalidation key; the GUI
        # debounces the redraw while the cache is cold (grading
        # burst) and paints on idle while it is warm (theme flip).
        self._data_revision = 0
        self._dashboard_cache: dict = {}
        # v3.8.5 scale caches, all keyed by the same revision:
        # tag counts, the statistics summary and the Statistics
        # page bundle were each recomputed O(deck) per repaint /
        # resize frame / grade-with-stats-open.
        self._tags_cache: tuple = (None, None)
        self._statistics_cache: tuple = (None, None)
        self._stats_page_cache: tuple = (None, None)
        # The stats file is parsed once at startup (v3.8.5): the
        # payload read here for ``daily`` is handed to the first
        # load_paths() for the per-card records instead of the
        # file being JSON-parsed three times (init daily +
        # load_stats + load_daily) before the first frame.  The
        # cache is consumed by that load (or dropped on save), so
        # the duplicate payload never outlives startup.
        self._stats_payload_cache: tuple = (None, None)
        self._stats_base: dict = {}
        self._daily_base: dict = {}
        try:
            payload = self._read_stats_payload()
            self.daily: dict[str, dict] = self._daily_from_payload(
                payload)
        except (OSError, ValueError):
            self.daily = {}
            self._stats_payload_cache = (None, None)
            self.load_warnings.append(str(self.stats_file))

    # -- stats file: one parse, shared by daily + records --------
    def _stats_file_signature(self):
        try:
            info = self.stats_file.stat()
        except OSError:
            return None
        return (info.st_ino, info.st_size, info.st_mtime_ns)

    def _read_stats_payload(self) -> dict:
        """Core payload read (corrupt/future files are backed up
        and heal to ``{}`` exactly as load_stats/load_daily do),
        cached against the file signature for the first load."""
        signature = self._stats_file_signature()
        cached_sig, cached = self._stats_payload_cache
        if cached is not None and cached_sig == signature:
            return cached
        reader = getattr(flashdrill, "_read_stats_payload", None)
        if reader is None:  # pragma: no cover - core always has it
            payload = {}
        else:
            payload = reader(self.stats_file)
        if not isinstance(payload, dict):
            payload = {}
        self._stats_payload_cache = (signature, payload)
        return payload

    @staticmethod
    def _daily_from_payload(payload: dict) -> dict:
        cleaner = getattr(flashdrill, "_clean_daily", None)
        if cleaner is None:  # pragma: no cover
            return {}
        return cleaner(payload.get("daily"))

    def _stats_from_payload(self, payload: dict, cards) -> dict:
        """Per-card records from an already-parsed payload.

        Mirrors core load_stats: v2/v3 wrapped payloads clean in
        place; a legacy v1 question-keyed file still goes
        through the core migrator (rare, and it needs the cards).
        """
        if not payload:
            return {}
        if payload.get("version") in (2, 3) \
                and isinstance(payload.get("cards"), dict):
            cleaner = getattr(flashdrill, "_clean_stats", None)
            if cleaner is not None:
                return cleaner(payload["cards"])
        return flashdrill.load_stats(self.stats_file, cards)

    # -- loading -------------------------------------------------------
    def load_paths(self, paths: Sequence[Path]) -> tuple[int, list[Path]]:
        """Load deck files/directories. Returns (card count, missing).

        Non-UTF-8 / unreadable decks and stats are skipped with a
        recorded warning (``load_warnings``) instead of crashing.
        """
        # v3.10.12: a reload inside the debounce window used to
        # re-read the stale stats file over just-graded progress
        # (edit/delete/import all reload).  Land pending stats
        # first; if the flush fails keep the in-memory records
        # rather than overwriting them with the old file.
        keep_stats = None
        if getattr(self, "_stats_pending", False):
            try:
                self.flush_stats()
            except Exception:
                keep_stats = (self.stats, self.daily)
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
        # One payload parse feeds both records and daily
        # (v3.8.5); at startup it is the parse __init__ already
        # paid for, reused while the file signature holds.
        try:
            payload = self._read_stats_payload()
            self.stats = self._stats_from_payload(payload, cards)
            self.daily = self._daily_from_payload(payload)
        except (OSError, ValueError):
            self.stats = {}
            self.daily = {}
            warnings.append(str(self.stats_file))
        finally:
            # Consumed: the raw payload duplicates the cleaned
            # records, so it never outlives the load.
            self._stats_payload_cache = (None, None)
        import copy as _copy
        if keep_stats is not None:
            # v3.10.20: base is what the FILE held, not the
            # kept local progress — base==local made the next
            # flush treat local as untouched and roll it back
            # to the stale file.
            self._stats_base = _copy.deepcopy(self.stats)
            self._daily_base = _copy.deepcopy(self.daily)
            self.stats, self.daily = keep_stats
        else:
            self._stats_base = _copy.deepcopy(self.stats)
            self._daily_base = _copy.deepcopy(self.daily)
        self.load_warnings = warnings
        self._data_revision += 1
        self._dashboard_cache = {}
        self._tags_cache = (None, None)
        self._statistics_cache = (None, None)
        self._stats_page_cache = (None, None)
        return len(cards), missing

    def load_builtin_examples(self) -> int:
        count, _ = self.load_paths(builtin_deck_paths())
        return count

    def save_stats(self) -> None:
        """Persist stats, via the GUI's debounced saver if set."""
        # A mutation just happened (grade/undo/favourite/…):
        # dashboard aggregates are stale until recomputed.
        self._data_revision += 1
        if self.deferred_save is not None:
            self._stats_pending = True
            self.deferred_save()
            return
        self.flush_stats()

    def flush_stats(self) -> None:
        """Write stats synchronously, bypassing any debounce.

        v3.10.12: go through the core writer — it backs up a
        corrupt / future-version stats file before rebuilding
        over it and cleans in-memory records (a NaN used to make
        every desktop flush fail with allow_nan=False, dirty
        forever).  The desktop writer bypassed both guards.
        """
        # v3.10.476: a failed flush stays pending even on
        # the synchronous path — _stats_pending was only set
        # by the deferred saver, so after a failed direct
        # save a reload (edit/delete/import) re-read the
        # stale file over the unsaved progress.
        self._stats_pending = True
        Path(self.stats_file).parent.mkdir(parents=True,
                                           exist_ok=True)
        # v3.10.17: external change (second instance / sync
        # folder) since load — merge instead of last-writer
        # -wins wiping the other side's progress.
        try:
            payload = flashdrill._read_stats_payload(
                self.stats_file, strict_backup=True)
        except Exception:
            payload = {}
        if isinstance(payload, dict) and payload:
            file_stats = self._stats_from_payload(
                payload, self.cards)
            file_daily = self._daily_from_payload(payload)
            if file_stats != self._stats_base or \
                    file_daily != self._daily_base:
                merged_stats, merged_daily = \
                    flashdrill.merge_stats_external(
                        self.stats, self.daily,
                        file_stats, file_daily,
                        self._stats_base, self._daily_base)
                # Mutate in place: the live session holds
                # references to these dicts, and rebinding
                # stranded its later grades in the old dict
                # (v3.10.384).
                self.stats.clear()
                self.stats.update(merged_stats)
                self.daily.clear()
                self.daily.update(merged_daily)
        flashdrill.save_stats(self.stats, self.stats_file,
                              daily=self.daily)
        import copy as _copy
        self._stats_base = _copy.deepcopy(self.stats)
        self._daily_base = _copy.deepcopy(self.daily)
        self._stats_pending = False
        self._stats_payload_cache = (None, None)

    # -- queries -------------------------------------------------------
    def all_tags(self) -> dict[str, int]:
        # Cached per data revision (v3.8.5): theme rebuilds and
        # language switches re-ask for the tag list, and counting
        # is O(deck).  Tag mutations all funnel through
        # load_paths(), which bumps the revision.  A copy is
        # returned so callers cannot mutate the cached counts.
        key = (self._data_revision, id(self.cards), len(self.cards))
        cached_key, cached = self._tags_cache
        if cached is not None and cached_key == key:
            return dict(cached)
        counts: dict[str, int] = {}
        for card in self.cards:
            # v3.10.520: canonical tags once per card —
            # Food/food/ＦＯＯＤ listed as three tags.
            for tag in flashdrill._tag_list(card.tags):
                counts[tag] = counts.get(tag, 0) + 1
        counts = dict(sorted(counts.items(),
                             key=lambda kv: (-kv[1], kv[0])))
        self._tags_cache = (key, counts)
        return dict(counts)

    def select(self, mode: str = "all", tag: Optional[str] = None,
               shuffle: bool = False, seed: Optional[int] = None) -> list[Card]:
        # Suspend feature removed (v3.10.384): clear legacy
        # flags so previously suspended cards return.
        if flashdrill.restore_suspended(self.stats):
            self.save_stats()
        if mode == "mistakes":
            # v3.6.1 mistake book: weakest first; a tag filter
            # narrows the book without losing that order.
            selected = flashdrill.mistake_cards(self.cards, self.stats)
            if tag:
                # v3.10.444: normalise like filter_cards —
                # exact matching made a capitalised tag
                # (Math) match nothing here while every
                # other scope matched it.
                wanted = tag.strip().lstrip("#").strip().casefold()
                selected = [
                    c for c in selected
                    if wanted in {
                        str(t).strip().lstrip("#").strip().casefold()
                        for t in (c.tags or [])}]
        else:
            selected = flashdrill.filter_cards(
                self.cards, self.stats,
                tags=[tag] if tag else None,
                missed_only=(mode == "missed"),
                due_only=(mode == "due"),
                favorites_only=(mode == "favorites"),
                leeches_only=(mode == "leeches"),
                exclude_suspended=True,
            )
        if shuffle:
            random.Random(seed).shuffle(selected)
        return selected

    def start_session(self, mode: str = "all", tag: Optional[str] = None,
                      shuffle: bool = False, reverse: bool = False,
                      type_mode: bool = False,
                      seed: Optional[int] = None,
                      scheduler_algorithm: str = "sm2",
                      fsrs_retention: float = flashdrill.DEFAULT_RETENTION,
                      fsrs_scale: float = 1.0) -> SessionController:
        return SessionController(
            self.select(mode, tag, shuffle, seed),
            self.stats,
            reverse=reverse,
            type_mode=type_mode,
            on_grade=lambda *_: self.save_stats(),
            daily=self.daily,
            scheduler_algorithm=scheduler_algorithm,
            fsrs_retention=fsrs_retention,
            fsrs_scale=fsrs_scale,
        )

    def statistics(self) -> dict:
        # Cached per data revision (v3.8.5): the stats panel
        # re-fills on every grade while open, and this used to
        # re-run five O(deck) generator passes (right / wrong /
        # reviewed / due / missed) plus all_tags on each one.
        # Total/reviewed/due/right/wrong/accuracy are exactly the
        # dashboard aggregate (same duplicate-id and junk-record
        # semantics), so only the missed count needs its own
        # pass, and only on a cold revision.
        key = self._dashboard_keys()[0]
        cached_key, cached = self._statistics_cache
        if cached is None or cached_key != key:
            # Duplicate card ids (folder decks / double load)
            # count once.
            cards = list({c.id: c for c in self.cards}.values())
            dash = self.dashboard()
            cached = {
                "total": dash["total"],
                "reviewed": dash["reviewed_cards"],
                "due": dash["due"],
                "missed": len(flashdrill.filter_cards(
                    cards, self.stats, missed_only=True)),
                "right": dash["right"],
                "wrong": dash["wrong"],
                "accuracy": dash["accuracy"],
                "tags": self.all_tags(),
                "dashboard": dash,
            }
            self._statistics_cache = (key, cached)
        return {
            **cached,
            "tags": dict(cached["tags"]),
            "dashboard": self._copy_aggregate(cached["dashboard"]),
        }

    def stats_page_bundle(self, daily_goal,
                          match_best_seconds=None) -> tuple:
        """(Statistics page data, achievement badges), cached.

        Both core aggregates are O(deck) and the page redraws on
        every Configure frame while resizing; at 20,000 cards a
        resize drag re-ran them per frame (v3.8.5).  Keyed by
        the data revision + goal + match best, like the
        dashboard cache.
        """
        key = (self._dashboard_keys()[0], daily_goal,
               match_best_seconds)
        cached_key, cached = self._stats_page_cache
        if cached is None or cached_key != key:
            cached = (
                flashdrill.statistics_page_data(
                    self.cards, self.stats, self.daily, daily_goal),
                self.achievement_badges(match_best_seconds),
            )
            self._stats_page_cache = (key, cached)
        data, badges = cached
        return (self._copy_aggregate(data),
                [dict(badge) for badge in badges])

    # -- dashboard aggregates, cached per data revision ----------
    def _dashboard_keys(self, plan=None) -> tuple:
        try:
            plan_key = json.dumps(plan, sort_keys=True, default=str)
        except (TypeError, ValueError):
            plan_key = repr(plan)
        base = (self._data_revision, id(self.cards), len(self.cards),
                id(self.stats), id(self.daily),
                datetime.now().date().isoformat())
        return base, plan_key

    def dashboard_cache_fresh(self, plan=None) -> bool:
        """True when a dashboard repaint needs no O(deck) pass."""
        base, plan_key = self._dashboard_keys(plan)
        cache = self._dashboard_cache
        return cache.get("base") == base \
            and cache.get("plan") == plan_key

    def _cached_dashboard(self, plan=None) -> dict:
        base, plan_key = self._dashboard_keys(plan)
        cache = self._dashboard_cache
        if cache.get("base") != base:
            cache = {"base": base, "plan": None,
                     "dashboard": flashdrill.dashboard_stats(
                         self.cards, self.stats, self.daily)}
            self._dashboard_cache = cache
        if cache.get("plan") != plan_key:
            cache["plan"] = plan_key
            cache["forecast"] = flashdrill.study_plan_forecast(
                self.cards, self.stats, self.daily, plan)
            cache["today"] = flashdrill.today_recommendation(
                self.cards, self.stats, self.daily, plan)
        return cache

    @staticmethod
    def _copy_aggregate(data: dict) -> dict:
        # Shallow copy (+ list fields) so callers can never mutate
        # the cached aggregate the next repaint relies on.
        copied = dict(data)
        for name, value in copied.items():
            if isinstance(value, list):
                copied[name] = list(value)
            elif isinstance(value, dict):
                copied[name] = dict(value)
        return copied

    def dashboard(self) -> dict:
        return self._copy_aggregate(
            self._cached_dashboard()["dashboard"])

    def dashboard_bundle(self, plan=None) -> tuple:
        """(metrics, plan forecast, today picks) in one cached pass.

        The strip used to run all three O(deck) aggregates (the
        forecast twice — today_recommendation computes its own);
        now one revision computes once and every repaint, theme
        flip and resize reuses it.
        """
        cache = self._cached_dashboard(plan)
        return (self._copy_aggregate(cache["dashboard"]),
                self._copy_aggregate(cache["forecast"]),
                self._copy_aggregate(cache["today"]))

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
        return self._copy_aggregate(
            self._cached_dashboard(plan)["forecast"])

    def today_recommendation(self, plan=None) -> dict:
        """v3.7.1 smart today session (mistakes + due + new)."""
        return self._copy_aggregate(
            self._cached_dashboard(plan)["today"])

    def start_session_cards(self, cards, reverse: bool = False,
                            type_mode: bool = False,
                            scheduler_algorithm: str = "sm2",
                            fsrs_retention: float = flashdrill.DEFAULT_RETENTION,
                            fsrs_scale: float = 1.0
                            ) -> SessionController:
        return SessionController(
            list(cards), self.stats, reverse=reverse,
            type_mode=type_mode,
            on_grade=lambda *_: self.save_stats(),
            daily=self.daily,
            scheduler_algorithm=scheduler_algorithm,
            fsrs_retention=fsrs_retention,
            fsrs_scale=fsrs_scale)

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
        stem = flashdrill.safe_stem_bytes(stem)
        target_dir = app_data_dir() / "decks" / "imported"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / (stem + ".md")
        suffix = 2
        while os.path.lexists(target):  # v3.10.12 dangling link = taken
            target = target_dir / f"{stem}-{suffix}.md"
            suffix += 1
        atomic_write_text(target, flashdrill.cards_to_deck_text(
            cards, title=stem))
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
            atomic_write_text(deck, current + separator + block)
        else:
            atomic_write_text(deck, "# My Cards\n\n" + block)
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
        # v3.10.16: reuse an existing copy only when it really
        # holds this card; a same-named user deck is not ours.
        stem, suffix = source.stem, source.suffix or ".md"
        target = target_dir / source.name
        counter = 2
        while os.path.lexists(target):
            try:
                # v3.10.16: decks are strict UTF-8 — a
                # Big5/UTF-16 copy is not a writable deck
                # (load_paths would skip it, edit would
                # crash); treat it as not ours, build fresh.
                existing_cards, _ = flashdrill.parse_text(
                    target.read_text(encoding="utf-8"),
                    str(target))
            except (OSError, ValueError):
                existing_cards = []
            if any(c.id == card.id for c in existing_cards):
                break
            target = target_dir / f"{stem}-{counter}{suffix}"
            counter += 1
        if not os.path.lexists(target):
            atomic_write_text(target,
                              source.read_text(encoding="utf-8"))
        # Only the edited built-in is replaced; other example
        # decks stay in the library.
        paths = [target if str(Path(p).resolve())
                 == str(source.resolve()) else Path(p)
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
                  hint: str = "", tags: Sequence[str] = (),
                  base: Optional[Card] = None) -> Card:
        """Rewrite a card in its deck file; returns the fresh card.

        ``base`` is the edit form's snapshot (v3.10.19): fields
        the user did not touch keep whatever the deck file holds
        now, so another instance editing hint/tags while the
        form was open is not overwritten by stale form values.
        If the card itself changed or vanished underneath, the
        save stops instead of resurrecting stale text."""
        path, current = self._writable_card_source(card)
        text = path.read_text(encoding="utf-8")
        if base is not None:
            parsed, _issues = flashdrill.parse_text(text, str(path))
            fresh = None
            for candidate in parsed:
                if candidate.id == base.id and \
                        candidate.line == base.line:
                    fresh = candidate
                    break
            if fresh is None:
                for candidate in parsed:
                    if candidate.id == base.id:
                        fresh = candidate
                        break
            if fresh is None:
                raise ValueError(
                    "card changed or deleted in the deck file; "
                    "reopen the editor"
                    "（卡片已在牌組檔中被修改或刪除，"
                    "請重新開啟編輯）")
            if question.strip() == base.question.strip():
                question = fresh.question
            if answer.strip() == base.answer.strip():
                answer = fresh.answer
            if hint.strip() == (base.hint or "").strip():
                hint = fresh.hint
            if sorted(tags) == sorted(base.tags):
                tags = list(fresh.tags)
            current = fresh
        old_id = current.id
        atomic_write_text(path, flashdrill.replace_card_in_text(
            text, current, question, answer, hint, list(tags)))
        self.load_paths(self.deck_paths or [path])
        # The parsed card is the identity: cloze {{...}} -> [...],
        # inline #tags and escapes all change the id from the raw
        # form text, so migrate to the reloaded card at the same
        # block line, not to a hash of the unparsed question.
        edited = None
        for candidate in self.cards:
            if candidate.source == str(path) and \
                    candidate.line == current.line:
                edited = candidate
                break
        if edited is None:
            parsed, _issues = flashdrill.parse_text(
                flashdrill.format_text_card(
                    question, answer, list(tags), hint), str(path))
            edited = parsed[0] if parsed else None
        new_id = edited.id if edited is not None else \
            flashdrill.Card(question.strip(), answer.strip()).id
        # v3.10.14: card id hashes q+a, so an edit orphaned
        # SM-2/favorite progress.  Migrate old -> new.
        if old_id != new_id and old_id in self.stats:
            old_rec = self.stats.pop(old_id)
            new_rec = self.stats.get(new_id)
            if new_rec is None:
                self.stats[new_id] = old_rec
            else:
                # v3.10.490: truthiness starred a record
                # whose favorite was the string "false"
                # (and missed alias spellings) on edit.
                if flashdrill._record_favorite(old_rec):
                    flashdrill._pop_favorite_keys(new_rec)
                    new_rec["favorite"] = True
                if flashdrill._clean_bool(
                        old_rec.get("suspended")):
                    new_rec["suspended"] = True
                # v3.10.20: records carry right/wrong, never
                # "answers" — the old comparison always saw
                # 0>0 and dropped the stronger progress.
                if flashdrill._record_strength(old_rec) > \
                        flashdrill._record_strength(new_rec):
                    keep_fav = flashdrill._record_favorite(
                        new_rec) or flashdrill._record_favorite(
                        old_rec)
                    keep_susp = flashdrill._clean_bool(
                        new_rec.get("suspended"))
                    self.stats[new_id] = old_rec
                    flashdrill._pop_favorite_keys(old_rec)
                    if keep_fav:
                        old_rec["favorite"] = True
                    if keep_susp:
                        old_rec["suspended"] = True
            self.save_stats()
        if edited is not None:
            for candidate in self.cards:
                if candidate.id == edited.id and \
                        candidate.line == edited.line and \
                        candidate.source == edited.source:
                    return candidate
            return edited
        for candidate in self.cards:
            if candidate.id == new_id:
                return candidate
        return self.cards[-1] if self.cards else current

    def _bulk_rewrite(self, cards, transform) -> int:
        """Rewrite grouped deck files for a bulk edit (v3.10.13).

        Every source is read and transformed before the first
        write, so an unreadable deck fails with nothing changed.
        A write failure part-way reloads the decks and raises
        BulkPartialError with the count that did change — the
        old code left earlier decks edited, the in-memory cards
        stale, and the UI claiming nothing was changed."""
        by_source: dict[str, list[Card]] = {}
        for card in cards:
            _path, current = self._writable_card_source(card)
            by_source.setdefault(current.source, []).append(current)
        planned = []
        for source, group in by_source.items():
            path = Path(source)
            original = path.read_text(encoding="utf-8")
            planned.append((path, len(group), original,
                            transform(original, group)))
        done = 0
        try:
            for path, count, original, text in planned:
                # v3.10.18:: another instance may have edited
                # this deck since planning — never overwrite
                # its change with a transform of stale text.
                if path.read_text(encoding="utf-8") != original:
                    raise BulkPartialError(
                        done, len(cards),
                        OSError(f"deck changed during bulk "
                                f"edit: {path}"))
                atomic_write_text(path, text)
                done += count
        except BulkPartialError:
            if self.deck_paths:
                self.load_paths(self.deck_paths)
            raise
        except (OSError, ValueError) as error:
            if self.deck_paths:
                self.load_paths(self.deck_paths)
            raise BulkPartialError(done, len(cards), error) from error
        if self.deck_paths:
            self.load_paths(self.deck_paths)
        return done

    def delete_cards(self, cards: Sequence[Card]) -> int:
        """Delete cards from their deck files (grouped by source)."""
        return self._bulk_rewrite(
            cards, flashdrill.delete_cards_from_text)

    def bulk_favorite(self, cards: Sequence[Card]) -> int:
        # v3.10.443: count only newly starred — re-starring
        # already-starred cards used to report them as new.
        newly = 0
        seen = set()
        for card in cards:
            if card.id in seen:
                continue
            seen.add(card.id)
            if not flashdrill.is_favorite(self.stats, card):
                newly += 1
            flashdrill.set_favorite(self.stats, card, True)
        self.save_stats()
        return newly

    def bulk_add_tags(self, cards: Sequence[Card],
                      tags: Sequence[str]) -> int:
        return self._bulk_rewrite(
            cards, lambda text, group: flashdrill.add_tags_in_text(
                text, group, list(tags)))

    def _parse_apkg_dedup(self, path: Path):
        """parse_apkg + skip questions already loaded, like
        the CSV path and the CLI (v3.10.409)."""
        imported, warnings = flashdrill.parse_apkg(path)
        known = {flashdrill.normalize_question(c.question)
                 for c in self.cards}
        kept = [c for c in imported
                if flashdrill.normalize_question(c.question)
                not in known]
        if len(kept) < len(imported):
            warnings = [*warnings,
                        f"{len(imported) - len(kept)} "
                        f"{'card' if len(imported) - len(kept) == 1 else 'cards'} "
                        "already in your decks skipped "
                        "（已有相同題目，已略過）"]
        return kept, warnings

    def preview_import_file(self, path: Path) -> dict:
        """Import preview + encoding warning (v3.10.17):
        nothing lands until the user confirms the sample."""
        path = Path(path)
        if path.suffix.lower() == ".apkg":
            # v3.10.409: .apkg used to fall into the text
            # reader and report misleading "empty answer"
            # rows; the core parser existed but only the CLI
            # used it.  Preview exactly what confirm writes.
            imported, warnings = self._parse_apkg_dedup(path)
            preview = {"cards": imported[:5],
                       "total": len(imported),
                       "warnings": warnings,
                       "summary": flashdrill.import_summary(
                           imported, warnings),
                       "decode_warning": None}
            preview["_imported"] = imported
            preview["_warnings"] = warnings
            preview["_stem"] = path.stem
            return preview
        text, decode_warning = \
            flashdrill.decode_text_bytes_with_info(
                path.read_bytes())
        preview = flashdrill.import_preview(
            text, fmt=path.suffix, source=str(path),
            existing=self.cards)
        preview["decode_warning"] = decode_warning
        # v3.10.25: keep the full parsed snapshot — confirm
        # writes exactly what was previewed, even if the
        # file changes (or vanishes) before confirming.
        imported, warnings = flashdrill.parse_import_text(
            text, fmt=path.suffix, source=str(path),
            existing=self.cards)
        preview["_imported"] = imported
        preview["_warnings"] = warnings
        preview["_stem"] = path.stem
        return preview

    def import_previewed(self, preview: dict):
        """Write a preview_import_file snapshot (v3.10.25)."""
        imported = list(preview.get("_imported") or [])
        warnings = list(preview.get("_warnings") or [])
        decode_warning = preview.get("decode_warning")
        if decode_warning == "gbk":
            warnings = ["encoding: GBK simplified Chinese "
                        "detected and decoded as GB18030 "
                        "（偵測為 GBK 簡體，已以 GB18030 解碼）",
                        *warnings]
        elif decode_warning:
            warnings = ["encoding: Big5/GBK ambiguous — "
                        "decoded as Big5; check the preview "
                        "sample for mojibake（Big5/GBK 無法"
                        "確定，已以 Big5 解碼，請檢查預覽）",
                        *warnings]
        stem_text = str(preview.get("_stem") or "Imported")
        target_dir = app_data_dir() / "decks" / "imported"
        target_dir.mkdir(parents=True, exist_ok=True)
        if not imported:
            return target_dir / (flashdrill.safe_stem_bytes(
                stem_text) + ".md"), imported, warnings
        stem = flashdrill.safe_stem_bytes(stem_text)
        target = target_dir / (stem + ".md")
        suffix = 2
        while os.path.lexists(target):
            target = target_dir / f"{stem}-{suffix}.md"
            suffix += 1
        atomic_write_text(target, flashdrill.cards_to_deck_text(
            imported, title=stem_text or "Imported"))
        self.load_paths([target])
        return target, imported, warnings

    def import_file(self, path: Path) -> tuple[Path, list[Card], list[str]]:
        """Import CSV/TSV/Anki txt as a new deck in app-data.

        Duplicates against the currently loaded cards are skipped
        with warnings.  Returns (deck path, imported, warnings).
        """
        path = Path(path)
        if path.suffix.lower() == ".apkg":
            imported, warnings = self._parse_apkg_dedup(path)
            decode_warning = None
        else:
            text, decode_warning = \
                flashdrill.decode_text_bytes_with_info(
                    path.read_bytes())
            imported, warnings = flashdrill.parse_import_text(
                text, fmt=path.suffix,
                source=str(path), existing=self.cards)
        if decode_warning == "gbk":
            warnings = ["encoding: GBK simplified Chinese "
                        "detected and decoded as GB18030 "
                        "（偵測為 GBK 簡體，已以 GB18030 解碼）",
                        *warnings]
        elif decode_warning:
            warnings = ["encoding: Big5/GBK ambiguous — "
                        "decoded as Big5; check the preview "
                        "sample for mojibake（Big5/GBK 無法"
                        "確定，已以 Big5 解碼，請檢查預覽）",
                        *warnings]
        target_dir = app_data_dir() / "decks" / "imported"
        target_dir.mkdir(parents=True, exist_ok=True)
        if not imported:
            # v3.10.12: zero-card import wrote an empty deck file
            # every time (bad.md, bad-2.md, ...).  Write nothing.
            return target_dir / (flashdrill.safe_stem_bytes(
                path.stem) + ".md"), imported, warnings
        stem = flashdrill.safe_stem_bytes(path.stem)
        target = target_dir / (stem + ".md")
        suffix = 2
        while os.path.lexists(target):
            target = target_dir / f"{stem}-{suffix}.md"
            suffix += 1
        atomic_write_text(target, flashdrill.cards_to_deck_text(
            imported, title=path.stem or "Imported"))
        if imported:
            self.load_paths([target])
        return target, imported, warnings

    def browser_cards(self, query: str = "",
                      sort: str = "added",
                      mastery: Optional[str] = None) -> list[Card]:
        searched = flashdrill.search_cards(self.cards, query)
        # v3.10.398: no mastery filter = no extra 20,000-card
        # copy between search and sort (sort never mutates
        # its input; an unknown bucket also keeps everything,
        # exactly as filter_by_mastery did).
        if mastery in flashdrill.MASTERY_BUCKETS:
            searched = flashdrill.filter_by_mastery(
                searched, self.stats, mastery)
        return flashdrill.sort_cards(searched, self.stats, sort)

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
        stem = flashdrill.safe_stem_bytes(stem)
        target_dir = app_data_dir() / "decks" / "imported"
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / (stem + ".md")
        suffix = 2
        while os.path.lexists(target):  # v3.10.12 dangling link = taken
            target = target_dir / f"{stem}-{suffix}.md"
            suffix += 1
        atomic_write_text(target, flashdrill.cards_to_deck_text(
            imported, title=stem))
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
        # Decks travel too: group loaded cards by source deck
        # and embed local photo assets as data URLs so the
        # phone can display them.  Deck id (the source path,
        # matching desktop folder/cover keys) and favourite
        # flag travel so folders/covers remap on the phone;
        # empty open decks are included, not dropped.
        settings = settings or {}
        favorites = set(_clean_str_list(
            settings.get("favorite_decks", [])))
        decks: dict[str, dict] = {}

        def ensure(source: str) -> dict:
            name = Path(source).stem if source else "Deck"
            return decks.setdefault(source or name, {
                "name": name, "id": source or name,
                "favorite": source in favorites, "cards": []})

        for path in self.deck_paths:
            ensure(str(path))
        for card in self.cards:
            source = str(getattr(card, "source", "") or "")
            deck = ensure(source)
            deck["cards"].append({
                "q": self._embed_asset_images(card.question, source),
                "a": self._embed_asset_images(card.answer, source),
                "tags": list(card.tags), "hint": card.hint,
                "cloze": bool(card.cloze)})
        return flashdrill.make_backup(
            self.stats, self.daily, settings,
            cards=self.cards, decks=list(decks.values()))

    @staticmethod
    def _embed_asset_images(text: str, source: str) -> str:
        if not text or "![" not in text or not source:
            return text
        import base64 as _base64
        import re as _re
        base = Path(source).parent
        mime_by_ext = {".png": "image/png", ".jpg": "image/jpeg",
                       ".jpeg": "image/jpeg", ".gif": "image/gif",
                       ".webp": "image/webp"}

        def repl(match):
            alt, ref = match.group(1), match.group(2).strip()
            if ref.startswith(("data:", "http://", "https://")):
                return match.group(0)
            try:
                base_resolved = base.resolve()
                target = (base / ref).resolve()
                # is_relative_to, not string prefix: a sibling
                # "decks-private" passed startswith("decks")
                # and leaked files outside the deck folder.
                if not target.is_relative_to(base_resolved):
                    return match.group(0)
                mime = mime_by_ext.get(target.suffix.lower())
                if mime is None or not target.is_file():
                    return match.group(0)
                if target.stat().st_size > 2_000_000:
                    return match.group(0)
                data = target.read_bytes()
            except OSError:
                return match.group(0)
            encoded = _base64.b64encode(data).decode("ascii")
            return f"![{alt}](data:{mime};base64,{encoded})"
        return _re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", repl, text)

    def import_backup_decks(self, decks) -> int:
        """Write backup decks as .md files in app-data and load
        them; returns cards imported.  Data-URL photos become
        asset files.  Decks already open or already imported
        are not duplicated; a deck that fails to write does
        not strand the ones that succeeded, and retrying
        loads a previously written deck instead of skipping
        it forever."""
        import base64 as _base64
        import hashlib as _hashlib
        import re as _re
        target_dir = app_data_dir() / "decks" / "imported"
        existing_by_digest: dict[str, Path] = {}
        if target_dir.is_dir():
            for path in target_dir.glob("*.md"):
                try:
                    existing_by_digest[_hashlib.sha256(
                        path.read_bytes()).hexdigest()] = path
                except OSError:
                    pass

        def signature(name, cards):
            # v3.10.573: the same deck reads as itself on
            # desktop too — cards in another order, a
            # full-width / look-alike name and tags written
            # Food / ＦＯＯＤ renamed the identical deck
            # into a second file (mobile fixed the order
            # in v3.10.558; this signature stayed exact).
            def norm(text):
                return _re.sub(
                    r"!\[([^\]]*)\]\([^)]+\)",
                    r"![\1](IMAGE)", str(text or "")).strip()
            return (flashdrill.deck_name_key(name), tuple(
                sorted(
                    (norm(c.question), norm(c.answer),
                     tuple(sorted({
                         flashdrill._clean_tag_name(tag)
                         for tag in c.tags
                         if flashdrill._clean_tag_name(tag)})),
                     norm(c.hint), bool(c.cloze))
                    for c in cards)))

        existing_by_signature: dict[tuple, Path] = {}
        if target_dir.is_dir():
            for path in target_dir.glob("*.md"):
                try:
                    existing_by_signature.setdefault(
                        signature(path.stem,
                                  flashdrill.parse_deck(path)),
                        path)
                except (OSError, ValueError):
                    pass

        open_by_signature: dict[tuple, Path] = {}
        grouped: dict[str, list] = {}
        for card in self.cards:
            grouped.setdefault(
                str(getattr(card, "source", "") or ""),
                []).append(card)
        for path in self.deck_paths:
            cards = grouped.get(str(path), [])
            open_by_signature.setdefault(
                signature(Path(path).stem, cards), Path(path))
        for source, cards in grouped.items():
            if source:
                open_by_signature.setdefault(
                    signature(Path(source).stem, cards),
                    Path(source))

        imported_paths: list[Path] = []
        imported_cards = 0
        failures = 0
        id_map: dict[str, str] = {}
        favorite_paths: list[str] = []

        def note(deck, path):
            deck_id = str(deck.get("id") or "")
            if deck_id:
                id_map[deck_id] = str(path)
            if flashdrill._record_favorite(deck) and \
                    str(path) not in favorite_paths:
                favorite_paths.append(str(path))

        for deck in decks or []:
            try:
                cards = []
                for entry in deck.get("cards", []):
                    def extract(text, _dir=target_dir):
                        def repl(match):
                            alt, ref = match.group(1), match.group(2)
                            parsed = _re.match(
                                r"data:image/(png|jpeg|gif|webp);"
                                r"base64,([A-Za-z0-9+/=]+)$", ref)
                            if not parsed:
                                return match.group(0)
                            try:
                                data = _base64.b64decode(
                                    parsed.group(2), validate=True)
                            except Exception:
                                return match.group(0)
                            if len(data) > 4_000_000:
                                return match.group(0)
                            ext = {"jpeg": "jpg"}.get(
                                parsed.group(1), parsed.group(1))
                            digest = _hashlib.sha256(
                                data).hexdigest()[:16]
                            assets = _dir / "assets"
                            assets.mkdir(parents=True, exist_ok=True)
                            asset = assets / f"photo-{digest}.{ext}"
                            if not asset.exists():
                                asset.write_bytes(data)
                            return f"![{alt}](assets/{asset.name})"
                        return _re.sub(
                            r"!\[([^\]]*)\]\((data:[^)]+)\)",
                            repl, text or "")
                    cards.append(Card(
                        question=extract(entry.get("q", "")),
                        answer=extract(entry.get("a", "")),
                        tags=list(entry.get("tags") or []),
                        hint=entry.get("hint", ""),
                        cloze=flashdrill._clean_bool(entry.get("cloze"))))
                stem = "".join(
                    ch if ch.isalnum() or ch in "-_ " else "-"
                    for ch in str(deck.get("name") or "Deck")
                    ).strip() or "Deck"
                stem = flashdrill.safe_stem_bytes(stem)
                sig = signature(deck.get("name") or stem, cards)
                already_open = open_by_signature.get(sig)
                if already_open is not None:
                    note(deck, already_open)
                    continue
                # v3.10.573: written by an earlier restore
                # with its cards in another order — the
                # byte digest missed it and wrote a second
                # copy; load the file that is already there.
                already_written = existing_by_signature.get(sig)
                if already_written is not None:
                    if already_written not in imported_paths:
                        imported_paths.append(already_written)
                        imported_cards += len(cards)
                    note(deck, already_written)
                    continue
                text = flashdrill.cards_to_deck_text(
                    cards, title=stem)
                digest = _hashlib.sha256(
                    text.encode("utf-8")).hexdigest()
                existing = existing_by_digest.get(digest)
                if existing is not None:
                    # Written by an earlier (partial) restore:
                    # load it now instead of skipping forever.
                    if existing not in imported_paths:
                        imported_paths.append(existing)
                        imported_cards += len(cards)
                    note(deck, existing)
                    continue
                target_dir.mkdir(parents=True, exist_ok=True)
                target = target_dir / (stem + ".md")
                suffix = 2
                while os.path.lexists(target):
                    target = target_dir / f"{stem}-{suffix}.md"
                    suffix += 1
                atomic_write_text(target, text)
                existing_by_digest[digest] = target
                existing_by_signature.setdefault(sig, target)
                open_by_signature[sig] = target
                imported_paths.append(target)
                imported_cards += len(cards)
                note(deck, target)
            except OSError:
                failures += 1
                continue
        if imported_paths:
            # Keep previously open decks in the session too;
            # restore adds decks, it does not close others.
            current = [str(p) for p in self.deck_paths]
            fresh = [p for p in imported_paths
                     if str(p) not in current]
            if fresh:
                self.load_paths([*self.deck_paths, *fresh])
        if failures:
            self.load_warnings.append(
                f"backup decks ({failures} failed)")
        self.last_backup_deck_cards = imported_cards
        self.last_backup_deck_paths = id_map
        self.last_backup_favorite_paths = favorite_paths
        return imported_cards

    def apply_backup(self, backup: dict, mode: str = "merge") -> dict:
        """Restore a parsed backup into stats/daily; returns settings."""
        # v3.10.544: alias fields / map decks restore as
        # the same backup here too, not only in parse.
        if isinstance(backup, dict):
            backup = flashdrill._normalize_backup_data(backup)
        stats, daily, settings = flashdrill.merge_backup(
            self.stats, self.daily, backup, mode=mode, cards=self.cards)
        # In place: live session references stay valid.
        self.stats.clear(); self.stats.update(stats)
        self.daily.clear(); self.daily.update(daily)
        self.save_stats()
        if backup.get("decks"):
            try:
                self.import_backup_decks(backup["decks"])
            except OSError:
                # Progress already restored; deck import
                # failure must not report the whole restore
                # as failed.
                self.last_backup_deck_cards = 0
                self.load_warnings.append("backup decks")
            # Folders/covers/favourites keyed by backup deck
            # id become desktop file paths, so they survive
            # the phone -> desktop restore instead of dangling.
            id_map = getattr(self, "last_backup_deck_paths", {})
            if id_map and isinstance(settings, dict):
                if isinstance(settings.get("folders"), list):
                    remapped = []
                    for folder in settings["folders"]:
                        if not isinstance(folder, dict):
                            continue
                        entry = dict(folder)
                        entry["decks"] = [
                            id_map.get(str(k), str(k))
                            for k in folder.get("decks") or []]
                        remapped.append(entry)
                    settings["folders"] = remapped
                if isinstance(settings.get("deck_covers"), dict):
                    settings["deck_covers"] = {
                        id_map.get(str(k), str(k)): v
                        for k, v in
                        settings["deck_covers"].items()}
                for key in ("favorite_decks", "deck_history"):
                    if isinstance(settings.get(key), list):
                        settings[key] = [
                            id_map.get(str(k), str(k))
                            for k in settings[key]]
            favorite_paths = getattr(
                self, "last_backup_favorite_paths", [])
            if favorite_paths and isinstance(settings, dict):
                current = settings.get("favorite_decks")
                merged = list(current) \
                    if isinstance(current, list) else []
                for path in favorite_paths:
                    if path not in merged:
                        merged.append(path)
                settings["favorite_decks"] = merged
        else:
            self.last_backup_deck_cards = 0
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
        # v3.10.16: validate every source before writing any
        # card, so a missing file mid-batch cannot leave a
        # partial import that a retry would duplicate.
        for item in items:
            source = Path(item[0])
            if not source.is_file():
                raise FileNotFoundError(str(source))
            with source.open("rb") as handle:
                handle.read(1)
        deck = self.photo_target_deck()
        # v3.10.19: all-or-nothing batch.  Copy every asset
        # first, then append every block in one deck write;
        # a failure mid-batch used to leave earlier cards in
        # the deck, so retrying duplicated them.  On failure
        # the copied assets are removed again.
        assets: list[Path] = []
        blocks = []
        try:
            for item in items:
                image_path, question, answer, tags = item[:4]
                placement = item[4] if len(item) > 4 else "question"
                asset = copy_photo_asset(
                    Path(image_path), deck, now=now)
                assets.append(asset)
                blocks.append(flashdrill.format_photo_card(
                    f"{PHOTO_ASSETS_DIR}/{asset.name}",
                    question, answer, list(tags),
                    placement=placement))
            append_blocks_to_deck(deck, blocks)
        except BaseException:
            for asset in assets:
                try:
                    asset.unlink()
                except OSError:
                    pass
            raise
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
    """Tags field text -> clean tag list; core parser, so
    full-width separators (數學，英文) split like spaces
    (v3.10.443)."""
    return flashdrill.parse_tag_input(text)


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
        image = grabbed.convert("RGB")
        # v3.9.9: claim the name exclusively and bump the
        # counter on a same-second race instead of two
        # grabs overwriting one file.
        for _attempt in range(100):
            name = photo_asset_name(
                "clipboard.png", now,
                [p.name for p in directory.iterdir()])
            target = directory / name
            try:
                fd = os.open(target,
                             os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                             0o644)
            except FileExistsError:
                continue
            try:
                with os.fdopen(fd, "wb") as out:
                    image.save(out, "PNG")
            except BaseException:
                try:
                    target.unlink()
                except OSError:
                    pass
                raise
            return target
        return None
    except Exception:
        return None


def photo_asset_name(original: str, now: Optional[datetime] = None,
                     existing: Sequence[str] = ()) -> str:
    """Timestamped asset filename that never collides.

    ``IMG_1234.JPG`` -> ``img-1234-20261225-154500.jpg``; a second
    upload in the same second gets ``-2``, ``-3``, ...
    """
    now = now or datetime.now()
    path = Path(original)
    stem = re.sub(r"[^A-Za-z0-9]+", "-", path.stem).strip("-").lower()
    stem = (stem or "photo")[:80].strip("-") or "photo"
    suffix = path.suffix.lower() or ".jpg"
    stamp = now.strftime("%Y%m%d-%H%M%S")
    # v3.10.1: candidate is lower-case; on a case-insensitive
    # filesystem an upper-case twin already owns the name,
    # so compare lower-cased or the retry loop recomputes
    # the same taken name until it gives up.
    taken = {str(name).lower() for name in existing}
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
    asset = copy_photo_asset(image_path, deck_path, now=now)
    try:
        block = flashdrill.format_photo_card(
            f"{PHOTO_ASSETS_DIR}/{asset.name}", question, answer,
            list(tags), placement=placement)
        append_blocks_to_deck(deck_path, [block])
    except BaseException:
        # v3.9.7: a failed deck write must not orphan the asset.
        try:
            asset.unlink()
        except OSError:
            pass
        raise
    return asset, block


def copy_photo_asset(image_path: Path, deck_path: Path,
                     now: Optional[datetime] = None) -> Path:
    """Copy one image into ``<deck dir>/assets/`` (no deck write)."""
    image_path, deck_path = Path(image_path), Path(deck_path)
    assets = deck_path.parent / PHOTO_ASSETS_DIR
    assets.mkdir(parents=True, exist_ok=True)
    # v3.9.9: two saves in the same second compute the same
    # counter name; the atomic copy refuses to overwrite,
    # so retry with the next counter instead of failing
    # the second save outright.
    asset = None
    for _attempt in range(100):
        existing = [p.name for p in assets.iterdir()] \
            if assets.is_dir() else []
        candidate = assets / photo_asset_name(
            image_path.name, now, existing)
        try:
            atomic_copy_file(image_path, candidate)
        except FileExistsError:
            continue
        asset = candidate
        break
    if asset is None:
        raise FileExistsError(
            f"no free photo asset name in {assets}")
    return asset


def append_blocks_to_deck(deck_path: Path,
                          blocks: Sequence[str]) -> None:
    """Append card blocks to a deck in one atomic write."""
    deck_path = Path(deck_path)
    deck_path.parent.mkdir(parents=True, exist_ok=True)
    joined = "".join(
        block if block.endswith("\n\n") else
        block + "\n" if block.endswith("\n") else block + "\n\n"
        for block in blocks)
    if deck_path.exists():
        current = deck_path.read_text(encoding="utf-8")
        separator = "" if current.endswith("\n\n") else \
            "\n" if current.endswith("\n") else "\n\n"
        atomic_write_text(deck_path, current + separator + joined)
    else:
        atomic_write_text(deck_path, "# My Photos\n\n" + joined)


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


def occlusion_pixel_rects(occlusions, width: int,
                          height: int) -> list[tuple[int, int, int, int]]:
    """Percent occlusion rects -> clamped pixel (x1,y1,x2,y2) (pure).

    Mirrors the mobile overlay: each rect covers x%/y%..(x+w)%/(y+h)%
    of the displayed image, always at least 1px and inside bounds.
    """
    rects = []
    if width <= 0 or height <= 0:
        return rects
    for occ in occlusions or ():
        try:
            x, y = float(occ["x"]), float(occ["y"])
            w, h = float(occ["w"]), float(occ["h"])
        except (KeyError, TypeError, ValueError):
            continue
        x1 = min(width - 1, max(0, round(x / 100 * width)))
        y1 = min(height - 1, max(0, round(y / 100 * height)))
        x2 = min(width, max(x1 + 1, round((x + w) / 100 * width)))
        y2 = min(height, max(y1 + 1, round((y + h) / 100 * height)))
        rects.append((x1, y1, x2, y2))
    return rects


def _paint_occlusions(image, occlusions, cover: str, accent: str):
    """Draw opaque covers on a Pillow image (v3.10.36 desktop).

    Same look as mobile .occ-cover: panel fill, accent outline,
    small radius.  Painted into the bitmap, so the covered pixels
    never reach the screen before reveal.
    """
    rects = occlusion_pixel_rects(occlusions, image.width, image.height)
    if not rects:
        return image
    draw = ImageDraw.Draw(image)
    for x1, y1, x2, y2 in rects:
        r = max(0, min(6, (x2 - x1) // 2, (y2 - y1) // 2))
        draw.rounded_rectangle(
            (x1, y1, x2 - 1, y2 - 1), radius=r,
            fill=cover, outline=accent, width=2)
    return image


def load_tk_photo(path: Path, max_width: int, max_height: int,
                  background: str = "#fbfcfb", radius: int = 24,
                  occlusions=(), cover: str = "#f7f7f8",
                  accent: str = "#111111"):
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
                # Draft-decode JPEGs near display size and
                # thumbnail before RGB conversion, so a huge
                # photo never fully decodes at native pixels
                # just to fit a card (v3.10.384).
                if opened.width * opened.height > 200_000_000:
                    return None
                try:
                    opened.draft("RGB", (max_width * 2,
                                         max_height * 2))
                except Exception:
                    pass
                image = ImageOps.exif_transpose(opened)
                image.thumbnail((max_width * 2, max_height * 2),
                                Image.LANCZOS)
                image = image.convert("RGB")
            size = fit_image_size(image.width, image.height,
                                  max_width, max_height)
            if size != image.size:
                image = image.resize(size, Image.LANCZOS)
            image = _rounded_photo(
                image, min(radius, size[0] // 2, size[1] // 2), background)
            image = _paint_occlusions(image, occlusions, cover, accent)
            return ImageTk.PhotoImage(image)
        if plan == "tk" and tk is not None:
            image = tk.PhotoImage(file=str(path))
            factor = max(1, -(-image.width() // max(1, max_width)),
                         -(-image.height() // max(1, max_height)))
            if factor > 1:
                image = image.subsample(factor, factor)
            # No Pillow: Tk PhotoImage.put fills a rectangle, so the
            # cover is still opaque (square corners, no outline).
            for x1, y1, x2, y2 in occlusion_pixel_rects(
                    occlusions, image.width(), image.height()):
                image.put(cover, to=(x1, y1, x2, y2))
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


def card_transition_input_locked(phase) -> bool:
    """True while the card content swap is still pending.

    v3.10.477: _show_current refreshes the chrome (grade row,
    MC options, speak/favorite/undo) for the NEW card state
    immediately, but the card text itself only swaps at the
    flip midpoint / slide swap.  In between, the old card is
    still on screen while every button already acts on the
    new one: Space then 3 inside the 190ms flip-out graded a
    card whose answer had never been rendered, grade then
    Space inside the 120ms slide-out revealed the next card
    before its question appeared, and star/edit/delete hit
    the next card while the old one was still visible.  The
    phone already slot-locks reveal/grade for 200ms; desktop
    locks study input until the swap lands.  flip-in / in
    are unlocked: the new content is on screen, only still
    expanding / fading in.
    """
    return phase in ("flip-out", "out")


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if value < low else high if value > high else value


def clamp_sheet_size(width: int, height: int, main_width: int,
                     main_height: int, screen_width: int,
                     screen_height: int) -> tuple[int, int]:
    """Sheet size that never outgrows its main window (v3.7.7).

    Height is capped by the main window (so a sheet opened from
    the minimum 760x720 window fits inside it, with a margin)
    and by the screen; width is capped only by the screen, so
    wide game sheets keep their width on a large display.
    """
    caps_h = [height]
    if main_height > 1:
        caps_h.append(max(320, main_height - 24))
    if screen_height > 1:
        caps_h.append(max(320, screen_height - 48))
    cap_w = width
    if screen_width > 1:
        cap_w = min(width, max(320, screen_width - 32))
    return int(cap_w), int(min(caps_h))


def scrollbar_needed(first, last) -> bool:
    """True when a yview fraction shows only part of the content."""
    try:
        return float(first) > 0.001 or float(last) < 0.999
    except (TypeError, ValueError):
        return True


def style_scrollbar(scrollbar, trough: str) -> None:
    """Thin, flat, arrow-quiet scrollbar in the app palette.

    The native tk scrollbar's raised arrows/bevel are the one
    stock-widget tell left on desktop; flattening every relief
    and matching the trough to the surface it sits on makes it
    read as part of the panel (v3.7.7).
    """
    try:
        scrollbar.configure(
            width=SCROLLBAR_W, bg=COLORS["track"], troughcolor=trough,
            activebackground=COLORS["faint"], relief="flat",
            activerelief="flat", elementborderwidth=0,
            highlightthickness=0, bd=0, takefocus=0)
    except Exception:
        pass


def autohide_scrollbar(widget, scrollbar,
                       pack_options: Optional[dict] = None):
    """Show a vertical scrollbar only while content overflows.

    Wraps the widget's yscrollcommand: when the whole content
    fits (fraction 0..1) the bar unmaps and the content takes
    the width back; the first overflow brings it back.  The
    wider/narrower feedback is stable — hiding only widens the
    content area (still fits), showing only narrows it (still
    overflows).
    """
    options = {"side": "right", "fill": "y"}
    if pack_options:
        options.update(pack_options)

    def _set(first, last):
        try:
            scrollbar.set(first, last)
        except Exception:
            pass
        try:
            if scrollbar_needed(first, last):
                if not scrollbar.winfo_ismapped():
                    # Pack before the content slave: an expanding
                    # content packed first would swallow the
                    # whole cavity and the bar would never map
                    # again after its first hide.  (For
                    # ScrolledText the content slave is the inner
                    # Text, not the frame the caller holds.)
                    pack_options = dict(options)
                    try:
                        # Tcl paths, not pack_slaves() objects:
                        # ScrolledText's inner Text reports the
                        # frame path through the Python wrapper.
                        slaves = [path for path in
                                  scrollbar.tk.splitlist(
                                      scrollbar.tk.call(
                                          "pack", "slaves",
                                          str(scrollbar.master)))
                                  if path != str(scrollbar)]
                        if slaves:
                            pack_options["before"] = slaves[0]
                    except Exception:
                        pass
                    scrollbar.pack(**pack_options)
            elif scrollbar.winfo_ismapped():
                scrollbar.pack_forget()
        except Exception:
            pass

    widget.configure(yscrollcommand=_set)
    return _set


def selection_colors() -> dict:
    """One soft selection palette for Entry/Text/Listbox (v3.9.2).

    Entry-safe: Tk Entry has no inactiveselectbackground.
    """
    return {"selectbackground": COLORS["badge"],
            "selectforeground": COLORS["fg"]}


def inactive_selection_colors() -> dict:
    """Selection palette for Text (v3.9.5): inactive
    selection keeps the same badge colour instead of Tk's
    grey/blue fallback once focus leaves the widget.
    Entry/Listbox reject the option, so they keep the base
    palette above."""
    return {**selection_colors(),
            "inactiveselectbackground": COLORS["badge"]}


def style_listbox(listbox) -> None:
    """Listbox in the app palette instead of stock selection blue
    / black: soft badge selection, hairline frame that turns
    teal on focus, no active-item underline (v3.7.7)."""
    try:
        listbox.configure(
            bg=COLORS["card"], fg=COLORS["fg"],
            **selection_colors(), relief="flat", bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["hairline"],
            highlightcolor=focus_ring_color(), activestyle="none",
            cursor="hand2")
    except Exception:
        pass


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
        # v3.10.12: junk (nan/inf/<=0) parameters settle instead
        # of emitting nan forever and never finishing.
        def _pos(v, fallback):
            v = float(v)
            return v if math.isfinite(v) and v > 0 else fallback
        def _fin(v, fallback=0.0):
            v = float(v)
            return v if math.isfinite(v) else fallback
        self.value = _fin(value)
        self.target = _fin(value if target is None else target,
                           self.value)
        self.velocity = _fin(velocity)
        self.stiffness = _pos(stiffness, 260.0)
        self.damping = _pos(damping, 30.0)
        self.mass = _pos(mass, 1.0)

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
        # h <= 0.1/omega (v3.10.9): the fixed 4 ms sub-step
        # (h*omega ~= 0.46 at omega 115) integrated too
        # coarsely and stretched short settles further.
        omega = math.sqrt(max(0.0, self.stiffness / self.mass)) \
            if self.mass > 0 else 0.0
        h_max = min(0.004, 0.1 / omega) if omega > 0 else 0.004
        steps = max(1, int(dt / h_max) + 1)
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
        self.start = float(start) if math.isfinite(float(start)) else 0.0
        self.target = (float(target)
                       if math.isfinite(float(target)) else self.start)
        _d = float(duration_ms)
        # v3.10.12: inf/nan duration never finished; settle now.
        self.duration = (max(0.0, _d) / 1000.0
                         if math.isfinite(_d) else 0.0)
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


def animator_omega(duration_ms) -> float:
    """Spring omega for an interrupted tween (v3.9.5).

    Omega = 11 / T (v3.10.9, measured at the real 120 Hz
    frame step): 9.2 / T only satisfies the position epsilon
    (0.1% of travel at wt ~= 9.23); the velocity settle
    criterion (epsilon * 20) needs wt ~= 11, so an
    interrupted 80 ms press actually settled in 125 ms
    (1.56x) when stepped per frame.  The caller's easing is
    deliberately not replayed — the spring keeps live value
    + velocity, which is what makes the redirect feel
    continuous.  Finite and capped at 180 (40 ms settles in
    ~75 ms at the cap floor; 80 ms in ~92 ms, 1.15x).  A junk
    duration (nan/inf/negative) still falls back to 300 ms
    instead of producing unbounded stiffness.
    """
    try:
        seconds = float(duration_ms) / 1000.0
    except (TypeError, ValueError, OverflowError):
        seconds = 0.3
    if not math.isfinite(seconds) or seconds <= 0:
        seconds = 0.3
    return min(180.0, 11.0 / max(0.016, seconds))


class Animator:
    """Drives tweens and springs from one ~120 Hz ``after`` loop.

    Animations are keyed; starting a new one under an existing key
    *interrupts* it — whichever kind was running, the replacement
    continues from the live value *and velocity* (a tween hands its
    instantaneous velocity to a spring, a spring keeps its own), so
    frantic clicking redirects motion instead of queueing it or
    snapping back to a stale start value.  The interrupted entry's
    ``on_done`` callbacks are chained into the replacement, never
    dropped: they fire (oldest first) when the replacement settles,
    so a state machine waiting on completion cannot strand.  Callers
    whose completion is only valid for the latest intent guard it
    with their own token (card swap, panel morph).  Only the
    affected widget redraws each frame.
    """

    def __init__(self, root, clock: Callable[[], float] = time.monotonic,
                 reduce_motion: Callable[[], bool] = lambda: False) -> None:
        self._root = root
        self._clock = clock
        self._reduce_motion = reduce_motion
        self._entries: dict = {}
        self._after_id = None
        self._last_tick: Optional[float] = None

    # -- helpers ---------------------------------------------------------
    @staticmethod
    def _live(entry, now: float) -> tuple[float, float]:
        """Current (value, velocity) of a running entry."""
        if entry["kind"] == "spring":
            spring = entry["spring"]
            return spring.value, spring.velocity
        anim = entry["anim"]
        current = anim.value_at(now)
        velocity = (current - anim.value_at(now - 0.016)) / 0.016
        return current, velocity

    @staticmethod
    def _chained(existing, on_done) -> list:
        callbacks = list(existing["done"]) if existing else []
        if on_done is not None and on_done not in callbacks:
            callbacks.append(on_done)
        return callbacks

    @staticmethod
    def _fire(callbacks) -> None:
        for callback in callbacks:
            try:
                callback()
            except Exception:
                continue  # one dead widget must not stop the rest

    def _reduced(self) -> bool:
        """Reduced-motion probe; a broken probe fails *safe*.

        The callable reads live app state (setting / system /
        env); if it ever raises, landing instantly is the
        accessible failure mode, never a crash mid-press or a
        stranded half-flipped card (v3.8.4).
        """
        try:
            return bool(self._reduce_motion())
        except Exception:
            return True

    def _settle_now(self, key, target: float, on_update,
                    callbacks) -> None:
        """Reduced motion: land on the target, keep every on_done.

        Synchronous like the frame loop's finish path: a dead
        widget's on_update must not raise into the button press
        that asked for the animation (the tick path already
        swallowed it; the reduced path used to propagate).
        """
        self._entries.pop(key, None)
        try:
            on_update(float(target))
        except Exception:
            pass
        finally:
            self._fire(callbacks)

    # -- public API ----------------------------------------------------
    def animate(self, key, start: float, target: float, duration_ms: float,
                easing, on_update, on_done=None) -> None:
        now = self._clock()
        existing = self._entries.get(key)
        callbacks = self._chained(existing, on_done)
        if self._reduced() \
                or motion_duration(duration_ms, False) <= 0:
            self._settle_now(key, target, on_update, callbacks)
            return
        if existing is not None:
            # Interrupt: continue from the live value + velocity,
            # whatever kind was running — never from ``start``,
            # which the caller captured before the interruption.
            current, velocity = self._live(existing, now)
            # Honour the caller's duration (v3.9.2): derive a
            # near-critically-damped spring that settles in about
            # duration_ms instead of a fixed 300/31 spring, while
            # keeping live value + velocity continuity.
            omega = animator_omega(duration_ms)
            stiffness, damping = omega * omega, 2.0 * omega
            if existing["kind"] == "spring":
                spring = existing["spring"]
                spring.stiffness, spring.damping = stiffness, damping
                spring.retarget(target)
            else:
                spring = Spring(current, target, stiffness=stiffness,
                                damping=damping, velocity=velocity)
            self._entries[key] = {
                "kind": "spring", "spring": spring,
                "epsilon": max(0.001, abs(target - current) * 0.001),
                "on_update": on_update, "done": callbacks}
            self._schedule()
            return
        anim = Animation(start, target, duration_ms, easing, now)
        self._entries[key] = {"kind": "tween", "anim": anim,
                              "on_update": on_update, "done": callbacks}
        self._schedule()

    def spring_to(self, key, start: float, target: float, on_update,
                  stiffness: float = 260.0, damping: float = 30.0,
                  epsilon: float = 0.001, on_done=None) -> None:
        now = self._clock()
        existing = self._entries.get(key)
        callbacks = self._chained(existing, on_done)
        if self._reduced():
            self._settle_now(key, target, on_update, callbacks)
            return
        if existing is not None and existing["kind"] == "spring":
            spring = existing["spring"]
            _clean = Spring(0, stiffness=stiffness, damping=damping)
            spring.stiffness = _clean.stiffness
            spring.damping = _clean.damping
            spring.retarget(target)  # velocity preserved: true redirect
        elif existing is not None:
            # Tween -> spring handoff keeps value and velocity.
            current, velocity = self._live(existing, now)
            spring = Spring(current, target, stiffness, damping,
                            velocity=velocity)
        else:
            spring = Spring(start, target, stiffness, damping)
        self._entries[key] = {"kind": "spring", "spring": spring,
                              "epsilon": epsilon,
                              "on_update": on_update, "done": callbacks}
        self._schedule()

    def cancel(self, key) -> None:
        # Explicit cancel is the caller taking ownership (widget
        # dying, rebuild): on_done deliberately does not fire.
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
            except Exception:
                pass  # one dead widget must not stop the rest
            finally:
                self._fire(entry["done"])

    def is_running(self, key) -> bool:
        return key in self._entries

    # -- frame loop ------------------------------------------------------
    def _schedule(self) -> None:
        if self._after_id is None and self._entries:
            self._last_tick = self._clock()
            self._after_id = self._root.after(FRAME_MS, self._tick)

    def _tick(self) -> None:
        self._after_id = None
        if self._reduced():
            # Reduced motion switched on mid-flight (system
            # setting, env, in-app toggle): every running
            # channel lands on its target this frame instead
            # of travelling on to the end (v3.8.4).
            self.finish_all()
            return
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
                    # drop it, keep every other animation alive, and
                    # still fire its on_done so waiters cannot strand.
                    # If on_update already replaced this key, the
                    # replacement chained these callbacks — firing
                    # here would double them, so only fire when the
                    # entry is still the registered one.
                    if self._entries.get(key) is entry:
                        del self._entries[key]
                        self._fire(entry["done"])
            for key, entry in finished:
                if self._entries.get(key) is entry:
                    del self._entries[key]
                    self._fire(entry["done"])
                # Replaced mid-frame: the replacement chained this
                # entry's callbacks, so they fire when it settles.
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
        # Card face lifts one step above the panel in both themes
        # (v3.8.0): near-white here, #1c1c21 over #1a1a1f at
        # night — rows/entries/card read as raised, not flat.
        "card": "#fbfbfb",
        "badge": "#efeff1",     # icon-badge container
        "track": "#e8e8ea",     # segmented / progress track
        "hairline": "#e1e1e4",  # fine divider
        "specular": "#ffffff",  # top-edge highlight
        "pill": "#ffffff",      # selected segmented pill
        "pill_fg": "#111111",
        "fg": "#111111",        # near-black primary label
        "muted": "#55565a",     # secondary label
        "faint": "#66676d",     # tertiary label (>=4.5:1 on badge)
        "accent": "#111111",    # black is the single accent
        "accent_fg": "#ffffff",  # text/icon on the accent pill
        "green": "#4b755b",     # desaturated semantics (icons/text)
        "red": "#a15651",
        "orange": "#84673e",  # desaturated desktop variant of mobile effective #8a6535 (sat<0.55, AA); see test_v31032
        "teal": "#5d6d81",
        "shadow": "#e4e4e7",    # soft shadow under floating cards
    },
    "night": {
        "void": "#000000",
        "bg": "#0b0b0f",        # deep-black field
        "panel": "#1a1a1f",     # dark-grey floating surface
        "card": "#1c1c21",      # card face
        "badge": "#26262c",
        "track": "#2e2e36",
        "hairline": "#3d3d48",  # lifted (v3.7.8): layers read on panel
        "specular": "#484854",
        "pill": "#3a3a42",      # selected segmented pill
        "pill_fg": "#f5f5f7",
        "fg": "#f5f5f7",        # near-white primary label
        "muted": "#b8b8bf",
        "faint": "#a7a7b0",
        "accent": "#f5f5f7",    # white pill…
        "accent_fg": "#111111",  # …with black text (inverted)
        "green": "#8fb8a0",
        "red": "#d79a94",
        "orange": "#d3b183",
        "teal": "#9db3cc",
        "shadow": "#000000",
    },
}

# 16 colour themes (v3.10.384): derived from the light/night
# token sets so every widget token exists; accent + tinted
# surfaces only, text tokens keep AA contrast on bg/panel.
_COLOUR_THEMES = [
    ("sakura", False, "#fff7f9", "#fef2f6", "#8a5868", "#fdfdfd"),
    ("matcha", False, "#f6f8f0", "#eff4e6", "#4d5c40", "#fdfdfd"),
    ("apricot", False, "#fff8f1", "#fef0e6", "#805740", "#fdfdfd"),
    ("lagoon", False, "#f2f9fb", "#e8f4f7", "#325b66", "#fdfdfd"),
    ("lavender", False, "#f8f6fd", "#f1eefa", "#6b628e", "#fdfdfd"),
    ("butter", False, "#fffaf0", "#fbf2e1", "#665632", "#fdfdfd"),
    ("aurora", True, "#0a1210", "#101a17", "#94c6ae", "#06251a"),
    ("peach", False, "#fff6f3", "#feede7", "#87544a", "#fdfdfd"),
    ("mint", False, "#f2fbf7", "#e8f7ef", "#355d4b", "#fdfdfd"),
    ("lemon", False, "#fffdf2", "#faf5db", "#5d532a", "#fdfdfd"),
    ("blueberry", False, "#f5f7fe", "#ebeffc", "#58628a", "#fdfdfd"),
    ("rose", False, "#fbf5f2", "#f7ece6", "#7b5951", "#fdfdfd"),
    ("ocean", True, "#08131d", "#0c1b29", "#a4c6d8", "#06202f"),
    ("coral", True, "#1d100e", "#251612", "#e5beb2", "#33150c"),
    ("nebula", True, "#120e1f", "#19142a", "#cbc3ea", "#241547"),
    ("caramel", False, "#fbf6ec", "#f5ecd8", "#674c2f", "#fdfdfd"),
    ("mist", False, "#f4f6f8", "#eaeef2", "#4e5d6a", "#fdfdfd"),
    ("sage", False, "#f5f7f2", "#ecf0e4", "#535f4c", "#fdfdfd"),
    ("sand", False, "#faf7f0", "#f4eee1", "#6c5c44", "#fdfdfd"),
    ("plum", False, "#f8f4f7", "#f0e8ef", "#665363", "#fdfdfd"),
    ("forest", True, "#0b1410", "#111d17", "#9cbea9", "#0a2417"),
    ("cocoa", True, "#171009", "#1f160d", "#d3bfaa", "#2e1c08"),
]
for _tid, _dark, _bg, _panel, _acc, _accfg in _COLOUR_THEMES:
    _base = dict(THEMES["night" if _dark else "light"])
    _base.update({
        "void": _bg, "bg": _bg, "panel": _panel,
        "card": {"aurora": "#1a2b24", "ocean": "#162c42", "coral": "#36221c", "nebula": "#282040", "forest": "#1a2a20", "cocoa": "#2c2013"}.get(_tid, _panel) if _dark else _bg, "badge": _bg if _dark else _panel,
        "track": _panel, "accent": _acc, "accent_fg": _accfg,
        "teal": _acc, "pill": {"aurora": "#24382f", "ocean": "#1d3a56", "coral": "#472e27", "nebula": "#342a57", "forest": "#24382c", "cocoa": "#3a2c1c"}.get(_tid, "#fefefe") if _dark else "#fefefe",
        "pill_fg": "#f5f5f7" if _dark else "#23211f",
    })
    if not _dark:
        # v3.10.436: ink-step semantics — the light base
        # red/orange/green as text on a tinted panel fell to
        # 4.38-4.48:1 (caramel/plum); these clear AA on
        # every light colour panel, mobile parity.
        _base.update({"fg": "#23211f", "muted": "#4c4a47",
                      "faint": "#5c5a56", "hairline": "#e3ded8",
                      "shadow": "#e8e2da", "specular": "#ffffff",
                      "red": "#8f4a44", "orange": "#75603f",
                      "green": "#3d654b"})
    THEMES[_tid] = _base
THEME_LABELS = {
    "light": ("淺色", "Light"), "night": ("夜晚", "Night"),
    "sakura": ("櫻吹雪粉", "Sakura Pink"),
    "matcha": ("宇治抹茶", "Uji Matcha"),
    "apricot": ("杏桃晚霞", "Apricot Dusk"),
    "lagoon": ("晴空潟湖", "Sky Lagoon"),
    "lavender": ("薰衣草雲", "Lavender Cloud"),
    "butter": ("香草奶油", "Vanilla Butter"),
    "aurora": ("極光午夜", "Aurora Midnight"),
    "peach": ("蜜桃汽水", "Peach Soda"),
    "mint": ("薄荷蘇打", "Mint Soda"),
    "lemon": ("檸檬雪酪", "Lemon Sorbet"),
    "blueberry": ("藍莓優格", "Blueberry Yogurt"),
    "rose": ("玫瑰拿鐵", "Rose Latte"),
    "ocean": ("深海藍調", "Deep Ocean"),
    "coral": ("落日珊瑚", "Sunset Coral"),
    "nebula": ("霧紫星雲", "Nebula Violet"),
    "caramel": ("焦糖布丁", "Caramel Pudding"),
    "mist": ("霧灰藍", "Mist Grey-Blue"),
    "sage": ("鼠尾草", "Sage"),
    "sand": ("燕麥沙", "Oat Sand"),
    "plum": ("梅灰紫", "Plum Grey"),
    "forest": ("松林夜", "Pine Night"),
    "cocoa": ("可可夜", "Cocoa Night"),
}
THEME_NAMES = tuple(THEMES)


# v3.10.510: the name shown on screen is the same theme
# too — a hand-edited settings file / backup carrying the
# label the picker actually shows ("櫻吹雪粉" /
# "Sakura Pink" / "夜晚", or the plain word "dark" /
# "深色") healed back to light or dropped on restore,
# un-choosing the pick.  Mobile THEME_ALIASES mirrors this.
_THEME_ALIASES = {}
for _tid, (_zh, _en) in THEME_LABELS.items():
    _THEME_ALIASES[flashdrill._backup_fold(_tid)] = _tid
    _THEME_ALIASES[flashdrill._backup_fold(_zh)] = _tid
    _THEME_ALIASES[flashdrill._backup_fold(_en)] = _tid
_THEME_ALIASES["dark"] = "night"
_THEME_ALIASES[flashdrill._backup_fold("深色")] = "night"


def theme_id_or_none(name):
    """The theme a spelling names, or None when junk.

    v3.10.536: "dark mode" / 深色模式 / 櫻吹雪粉主題 /
    {id: "sakura"} are the pick they read as — core owns
    the word table (clean_theme_setting) so backup
    canonicalisation tells junk from a real pick too."""
    return flashdrill.clean_theme_setting(name)


def normalize_theme(name) -> str:
    """Unknown / missing / unhashable theme settings -> light.

    v3.10.509: a look-alike spelling is the same theme —
    "Night" / full-width "ｎｉｇｈｔ" used to heal back to
    light, silently un-choosing the night theme."""
    return theme_id_or_none(name) or "light"


DARK_THEMES = frozenset(
    tid for tid, dark, *_ in _COLOUR_THEMES if dark) | {"night"}


def clean_theme_side(name, dark: bool) -> str:
    """A remembered pick must belong to its side (v3.10.414)."""
    theme = normalize_theme(name)
    if (theme in DARK_THEMES) == bool(dark):
        return theme
    return "night" if dark else "light"


def clean_theme_memory(settings) -> dict:
    """Current theme + remembered pick per side (v3.10.414).

    The main button only flips light/night, but it used to
    throw away the colour theme picked in More — sakura ->
    night -> light, and the sakura choice was gone.  Remember
    one pick per side; flipping back returns to it.  Junk or
    wrong-side memories heal from the current theme/default.
    """
    # v3.10.509: look-alike keys/values (themeLight,
    # "Sakura") are the same remembered pick.
    src = flashdrill.canonical_settings(settings)
    theme = normalize_theme(src.get("theme"))
    dark = theme in DARK_THEMES
    light = theme_id_or_none(src.get("theme_light"))
    night = theme_id_or_none(src.get("theme_dark"))
    return {
        "theme": theme,
        "theme_light": light if light is not None
            and light not in DARK_THEMES
            else ("light" if dark else theme),
        "theme_dark": night if night is not None
            and night in DARK_THEMES
            else (theme if dark else "night"),
    }


def toggle_theme_choice(settings) -> dict:
    """Flip light/night, returning to the remembered pick."""
    mem = clean_theme_memory(settings)
    mem["theme"] = (mem["theme_light"]
                    if mem["theme"] in DARK_THEMES
                    else mem["theme_dark"])
    return mem


# Live token dict every widget reads at draw time.  apply_theme()
# mutates it in place so existing references stay valid.
COLORS = dict(THEMES["light"])
CURRENT_THEME = "light"
# Bumped on every palette switch (v3.8.5): canvas controls memoise
# their last painted frame, and the generation is part of that
# signature so a light/night flip always repaints even when a
# control's own fields did not change.
THEME_GENERATION = 0


def apply_theme(name) -> str:
    """Switch the live palette; returns the theme actually applied."""
    global CURRENT_THEME, THEME_GENERATION
    CURRENT_THEME = normalize_theme(name)
    COLORS.clear()
    COLORS.update(THEMES[CURRENT_THEME])
    THEME_GENERATION += 1
    return CURRENT_THEME


def theme_swatches() -> list[dict]:
    """All 24 themes as picker swatches (mobile parity):
    bg/panel/accent preview dots + bilingual label, in the
    same order the theme button cycles through."""
    return [{
        "id": name,
        "zh": THEME_LABELS[name][0],
        "en": THEME_LABELS[name][1],
        "bg": THEMES[name]["bg"],
        "panel": THEMES[name]["panel"],
        "accent": THEMES[name]["accent"],
    } for name in THEME_NAMES]


# Spacing scale (px): generous, consistent breathing room.
SPACE = {"page": 40, "section": 24, "group": 16, "item": 10, "tight": 6}
# Concentric corner radii: inner = outer - padding.
RADIUS = {"card": 34.0, "panel": 26.0, "sheet": 28.0, "menu": 20.0,
          "control": 18.0, "input": 16.0, "pill": 999.0}
# Apple popover geometry: generous padding, tall touch rows, and a
# hover highlight whose radius is concentric with the menu shell.
MENU_PAD = 8.0
MENU_ROW_H = 48.0
# One scrollbar thickness everywhere; sheets with a pinned footer
# reserve this gutter so the footer edge aligns with the scrolled
# cards instead of protruding past them (v3.8.0).
SCROLLBAR_W = 8
MENU_SHADOW = 18.0  # transparent margin the soft shadow lives in
# One hairline weight + one soft-shadow recipe for every floating
# surface (card / panel / sheet / popover / dashboard, v3.7.8):
# stacked squircle layers easing from the field toward the shadow
# token, so elevation reads the same everywhere instead of each
# surface inventing its own offsets and blends.
HAIRLINE_W = 1.0
SHADOW_LAYERS = ((9.0, 0.50), (6.0, 0.72), (3.0, 1.0))
# Dashboard content column: one left/right inset for metrics, goal
# bar, plan card and the today row (was 18/26/28/36 mixed).
DASH_PAD = 28.0
# Sheet header: badge sits left of the title with this one gap.
SHEET_BADGE_GAP = 12
# Cold-cache dashboard repaint debounce (v3.7.8): grading a
# large deck invalidates the aggregates per grade; repainting
# O(deck) on the grade frame froze the slide, so cold repaints
# coalesce for this long (warm repaints still paint on idle).
DASHBOARD_DEBOUNCE_MS = 140
DASHBOARD_MAX_STALE_MS = 700


def dashboard_debounce(card_count: int) -> tuple[int, int]:
    """(debounce, max-stale) ms for a cold dashboard repaint.

    The cold aggregate bundle is O(deck): at 20,000 cards it is
    a few hundred ms of work, so forcing it every 700 ms during
    a grading burst froze the slide again and again (v3.8.5).
    Large decks coalesce longer — the strip catches up the
    moment grading pauses, and grade feedback (the thing under
    the user's finger) never waits on statistics.  Small decks
    keep the original snappy timing.
    """
    try:
        count = int(card_count)
    except (TypeError, ValueError):
        count = 0
    if count > 8000:
        return 400, 3000
    if count > 2000:
        return 250, 1500
    return DASHBOARD_DEBOUNCE_MS, DASHBOARD_MAX_STALE_MS


def shadow_layers(bg: Optional[str] = None):
    """(y-offset, shade) layers of the shared soft shadow (pure)."""
    field = bg or COLORS["bg"]
    return tuple(
        (offset, lerp_color(field, COLORS["shadow"], blend))
        for offset, blend in SHADOW_LAYERS)


def relative_luminance(color: str) -> float:
    """WCAG relative luminance of a ``#rrggbb`` colour (pure)."""
    def linear(channel: int) -> float:
        value = channel / 255.0
        return (value / 12.92 if value <= 0.03928
                else ((value + 0.055) / 1.055) ** 2.4)
    r, g, b = parse_color(color)
    return 0.2126 * linear(r) + 0.7152 * linear(g) \
        + 0.0722 * linear(b)


def contrast_ratio(first: str, second: str) -> float:
    """WCAG contrast ratio between two colours (pure)."""
    light, dark = sorted(
        (relative_luminance(first), relative_luminance(second)),
        reverse=True)
    return (light + 0.05) / (dark + 0.05)


@_lru_cache(maxsize=512)
def on_solid_color(fill: str) -> str:
    """Readable ink/white foreground on a solid colour (pure).

    White text was hard-coded on every solid fill, but the night
    green/red are pastel (#8fb8a0/#d79a94: white reads at 2.2:1)
    and light cover colours (amber 2.0:1) washed out the same
    way (v3.8.6 sweep).  Pick whichever of ink/white contrasts
    more; deep fills keep white, pastel/bright fills take ink.
    """
    if contrast_ratio("#111111", fill) \
            >= contrast_ratio("#ffffff", fill):
        return "#111111"
    return "#ffffff"


@_lru_cache(maxsize=512)
def icon_secondary(color: str, surface: str) -> str:
    """Quieter second tone of a glyph, contrast-floored (v3.7.8).

    Fading 45% toward the *field* made night dashboard secondaries
    sink into the panel (and light ones wash out); fade toward the
    surface the glyph actually sits on, only as far as a 3:1 floor
    against that surface allows.
    """
    for blend in (0.45, 0.35, 0.25, 0.15, 0.0):
        candidate = lerp_color(color, surface, blend)
        if contrast_ratio(candidate, surface) >= 3.0:
            return candidate
    return color


def ellipsize_to_width(text: str, max_width: float, measure) -> str:
    """``text`` fitted to ``max_width`` px via ``measure`` (pure).

    Binary search on the prefix; a single ellipsis marks the cut
    so narrow rows never paint under a neighbouring pill.
    """
    if max_width <= 0:
        return ""
    if measure(text) <= max_width:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if measure(text[:mid] + "…") <= max_width:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo].rstrip() + "…" if lo else "…"


_LEADING_SYMBOL_GLYPHS = frozenset(
    "🎉🏆🔥⭐✅✓★☆✗⚠☕⏰📅🎓🌱🔒🔀💥🏁♥♡○")
def without_leading_emoji(text: str) -> str:
    """Drop a leading emoji/check glyph + space (pure, v3.7.8).

    Goal/plan copy is drawn with a vector glyph beside it now;
    any legacy string still carrying 🎉/✓ must not double up.
    v3.10.12: explicit glyph set — the old ord>0xFFFF rule
    missed BMP symbols (☕⏰⚠✗ stayed, doubling the vector
    icon) and ate astral CJK (𠀀 is a hanzi, not an emoji).
    """
    stripped = (text or "").lstrip()
    while stripped and (stripped[0] in _LEADING_SYMBOL_GLYPHS
                        or 0x1F000 <= ord(stripped[0]) <= 0x1FAFF):
        stripped = stripped[1:].lstrip()
        if stripped[:1] == "\ufe0f":  # variation selector
            stripped = stripped[1:].lstrip()
    return stripped


# Toast kinds (v3.8.1): one glyph per meaning, so a failure no
# longer arrives wearing the success check.  Warning/error pills
# also linger longer — they carry the recovery hint.
TOAST_ICONS = {"success": "checkmark", "info": "bulb",
               "warning": "missed", "error": "missed"}
TOAST_DURATIONS = {"success": 4000, "info": 4000,
                   "warning": 6000, "error": 7000}


def toast_duration(kind: str, text: str,
                   queued: bool = False) -> int:
    """How long a pill stays (pure, v3.10.449).

    Fixed per-kind dwell cut long plain guidance off
    mid-read (a 90-character recovery hint got the same
    4s as "Saved"); reading time now grows with length,
    matching the phone.  A queued pill still moves on
    sooner so a burst cannot replay for half a minute,
    but never below its reading floor.
    """
    base = TOAST_DURATIONS.get(kind, TOAST_DURATIONS["info"])
    reading = min(10000, 2600 + len(str(text or "")) * 70)
    duration = max(base, reading)
    if queued:
        duration = min(duration, max(TOAST_QUEUED_MS,
                                     reading // 2))
    return duration


def toast_wrap(label: str, max_width: int, measure,
               max_lines: int = 3) -> list:
    """Wrap a pill label instead of truncating it (pure).

    v3.10.449: the desktop pill was one line and long
    messages were cut with "…" -- often exactly the
    next-step half.  Wrap on spaces (CJK runs break by
    character), at most ``max_lines``; only the overflow
    beyond that earns the ellipsis.
    """
    text = " ".join(str(label or "").split())
    if not text:
        return [""]
    if measure(text) <= max_width:
        return [text]
    lines, line = [], ""
    tokens = []  # (text, joiner before it)
    for word in text.split(" "):
        # Long unbroken runs (CJK sentences, paths) break
        # per character so they can still wrap.
        if measure(word) > max_width:
            tokens.extend((ch, "" if i else " ")
                          for i, ch in enumerate(word))
        else:
            tokens.append((word, " "))
    for token, joiner in tokens:
        trial = token if not line else line + joiner + token
        if line and measure(trial) > max_width:
            lines.append(line)
            line = token
            if len(lines) == max_lines:
                break
        else:
            line = trial
    else:
        if line:
            lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
    joined = "".join(lines).replace(" ", "")
    if len(joined) < len(text.replace(" ", "")) and lines:
        last = lines[-1].rstrip()
        while last and measure(last + "…") > max_width:
            last = last[:-1].rstrip()
        lines[-1] = last + "…"
    return lines or [text]


def toast_kind(text: str, kind: Optional[str] = None) -> str:
    """Resolve a toast kind (pure, v3.8.1).

    An explicit valid kind wins; otherwise a leading check reads
    as success, a leading warning sign as warning, and anything
    else is neutral info — never a check by default.
    """
    if kind in TOAST_ICONS:
        return str(kind)
    stripped = (text or "").lstrip()
    if stripped[:1] in ("✓", "✅"):
        return "success"
    if stripped[:1] in ("⚠", "✗"):
        return "warning"
    return "info"


# Interaction parity (v3.8.3): one focus ring + one hover tempo
# for every custom control.  The ring is the theme's teal (the
# slate-blue that already marked listbox focus) at one weight —
# buttons/segments/switches/dropdowns used teal 2px while the
# entry rang accent 1.6px and two Text fields kept the stock
# highlight colour, so Tabbing across a sheet changed dialect
# mid-row.  Hover fades in/out on the button tempo everywhere;
# the segmented control, switch and entry had no hover at all
# and the dropdown snapped instantly.
FOCUS_RING_W = 2.0
HOVER_IN_MS = 140
HOVER_OUT_MS = 180


def focus_ring_color() -> str:
    """The one Tab-focus ring colour, per theme (pure-ish)."""
    return COLORS["teal"]


# ---------------------------------------------------------------------------
# Accessibility & high-DPI completeness (v3.8.4)
#
# Reduced motion: the in-app switch was the only source, so a
# user who already told Windows/macOS/GNOME "reduce motion"
# still got springs until they found the toggle.  Now the
# effective state is env override > (in-app setting OR system
# setting), exactly the mobile rule (prefers-reduced-motion OR
# the in-app switch).  The Animator already lands instantly
# when reduced; this section only decides *whether*.
#
# High DPI: the exe never declared DPI awareness, so Windows
# bitmap-stretched the whole window at 125%/150% (blurry text,
# soft icons/shadows) — and had it been aware, point-sized
# fonts would have grown inside fixed-pixel boxes and clipped.
# Now the process declares per-monitor awareness before the
# root exists, tk scaling is read once, and every logical
# pixel size that frames text (control heights/widths, menu
# rows, sheet/window geometry, dashboard rows, icon/badge
# sizes, shadow/hairline weights) is multiplied by the
# quantised scale.  Font *point* sizes are left alone: Tk
# already converts pt -> px through the same scaling, so
# multiplying them too would double-scale the type.
# ---------------------------------------------------------------------------

# Smallest pointer target anywhere (logical px): the summary
# icon trio sat at 32 while every other control was >= 36;
# WCAG 2.5.8 asks 24, Apple asks 44pt on touch — 36 logical
# is the desktop floor this UI already mostly honoured.
MIN_HIT_H = 36

# Logical-pixel multiplier for the running display (1.0 at
# 96 dpi, 1.25 / 1.5 / 1.75 / 2.0 at the Windows steps).
# Set once per app creation from tk scaling (or the
# CARDMARK_UI_SCALE override); controls read it at build time.
UI_SCALE = 1.0


def parse_flag(value) -> Optional[bool]:
    """Env-style flag -> True/False, or None when unset/junk."""
    if value is None:
        return None
    text = str(value).strip().lower()
    if text in ("1", "true", "yes", "on", "reduce"):
        return True
    if text in ("0", "false", "no", "off", "full"):
        return False
    return None


def resolve_reduce_motion(setting, env_value, system) -> bool:
    """Effective reduced motion (pure).

    An explicit CARDMARK_REDUCE_MOTION wins both ways (tests,
    kiosks, a user overriding a locked-down system image);
    otherwise the in-app switch OR the OS setting reduces —
    turning the switch off can never re-enable motion the
    operating system asked to remove.
    """
    env = parse_flag(env_value)
    if env is not None:
        return env
    return bool(setting) or bool(system)


def parse_gnome_animations(text) -> Optional[bool]:
    """`gsettings get ... enable-animations` -> reduce? (pure)."""
    value = parse_flag(text)
    return None if value is None else not value


def parse_macos_reduce_motion(text) -> Optional[bool]:
    """`defaults read com.apple.universalaccess reduceMotion`."""
    return parse_flag(text)


_SYSTEM_REDUCE_CACHE: dict = {}


def system_reduce_motion(platform: Optional[str] = None,
                         runner=None) -> Optional[bool]:
    """The OS reduced-motion setting, or None when unknown.

    Windows: SPI_GETCLIENTAREAANIMATION (the "Show animations
    in Windows" accessibility toggle).  macOS: the
    universalaccess reduceMotion default.  Linux/GNOME:
    enable-animations.  Every probe is best-effort with a
    short timeout and the result is cached per platform, so
    app creation (and test suites creating many roots) pays
    it once; any failure reads as "unknown", never a crash
    and never a guessed True.
    """
    platform = sys.platform if platform is None else platform
    if runner is None and platform in _SYSTEM_REDUCE_CACHE:
        return _SYSTEM_REDUCE_CACHE[platform]
    result: Optional[bool] = None
    try:
        if platform.startswith("win"):
            import ctypes
            enabled = ctypes.c_bool(True)
            # SPI_GETCLIENTAREAANIMATION = 0x1042
            ok = ctypes.windll.user32.SystemParametersInfoW(  # type: ignore[attr-defined]
                0x1042, 0, ctypes.byref(enabled), 0)
            if ok:
                result = not enabled.value
        elif platform == "darwin":
            run = runner or (lambda cmd: subprocess.run(
                cmd, capture_output=True, text=True, timeout=1.0))
            out = run(["defaults", "read",
                       "com.apple.universalaccess", "reduceMotion"])
            if getattr(out, "returncode", 1) == 0:
                result = parse_macos_reduce_motion(out.stdout)
        else:
            run = runner or (lambda cmd: subprocess.run(
                cmd, capture_output=True, text=True, timeout=1.0))
            out = run(["gsettings", "get",
                       "org.gnome.desktop.interface",
                       "enable-animations"])
            if getattr(out, "returncode", 1) == 0:
                result = parse_gnome_animations(out.stdout)
    except Exception:
        result = None
    if runner is None:
        _SYSTEM_REDUCE_CACHE[platform] = result
    return result


_DPI_AWARENESS_SET = False


def enable_dpi_awareness(platform: Optional[str] = None) -> bool:
    """Declare per-monitor DPI awareness before the root (Win).

    Without this Windows renders the app at 96 dpi and
    bitmap-stretches it at 125%/150% — every glyph, icon and
    shadow soft.  Must run before the first window exists;
    a second call (relaunch in-process, tests) is a no-op
    because Windows refuses to change it once set.  Returns
    True only when this call set it.
    """
    global _DPI_AWARENESS_SET
    platform = sys.platform if platform is None else platform
    if _DPI_AWARENESS_SET or not platform.startswith("win"):
        return False
    _DPI_AWARENESS_SET = True
    try:
        import ctypes
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        if user32.SetProcessDpiAwarenessContext(
                ctypes.c_void_p(-4 & (2 ** 64 - 1))):
            return True
    except Exception:
        pass
    try:
        import ctypes
        # PROCESS_PER_MONITOR_DPI_AWARE = 2 (Win 8.1+)
        if ctypes.windll.shcore.SetProcessDpiAwareness(2) == 0:  # type: ignore[attr-defined]
            return True
    except Exception:
        pass
    try:
        import ctypes
        return bool(ctypes.windll.user32.SetProcessDPIAware())  # type: ignore[attr-defined]
    except Exception:
        return False


def dpi_scale(tk_scaling=None, env=None) -> float:
    """Logical-pixel scale from tk scaling (pure).

    Tk scaling is px per point: 96 dpi -> 96/72 = 1.333, so
    the Windows 125%/150% steps report 1.667/2.0 and the
    logical scale is scaling * 72/96.  Quantised to the
    quarter steps Windows actually uses (a 100 dpi X display
    stays 1.0 instead of inflating every row by 4%) and
    clamped to [1.0, 2.0]: below 96 dpi the fixed layout is
    already roomier than designed, above 200% the window
    geometry clamp takes over.  CARDMARK_UI_SCALE overrides
    (manual fix on a misreporting display; tests).
    """
    env = os.environ if env is None else env
    override = env.get("CARDMARK_UI_SCALE")
    if override:
        try:
            value = float(override)
        except (TypeError, ValueError):
            value = 0.0
        if value > 0:
            return min(2.5, max(0.75, round(value * 4) / 4.0))
    try:
        scaling = float(tk_scaling)
    except (TypeError, ValueError):
        return 1.0
    if not math.isfinite(scaling) or scaling <= 0:
        return 1.0
    return min(2.0, max(1.0, round(scaling * 72.0 / 96.0 * 4) / 4.0))


def set_ui_scale(scale: float) -> float:
    """Publish the display scale controls build against."""
    global UI_SCALE
    UI_SCALE = float(scale) if scale and scale > 0 else 1.0
    return UI_SCALE


def scaled_px(value: float, scale: Optional[float] = None) -> int:
    """A logical pixel size at the display scale (pure)."""
    factor = UI_SCALE if scale is None else scale
    return int(round(float(value) * factor))


def hit_height(base: float, scale: Optional[float] = None) -> int:
    """Control height: never below the hit floor, DPI-scaled."""
    return max(scaled_px(MIN_HIT_H, scale),
               scaled_px(base, scale))


def hairline_w(scale: Optional[float] = None) -> float:
    """Hairline weight that stays one *logical* px at any DPI."""
    factor = UI_SCALE if scale is None else scale
    return max(1.0, float(factor))


def focus_ring_w(scale: Optional[float] = None) -> float:
    """Focus-ring weight, scaled with the hairline."""
    factor = UI_SCALE if scale is None else scale
    return FOCUS_RING_W * max(1.0, float(factor))


# Dashboard regions in reading order (plan row, then the
# today row left-to-right): the strip is one Tab stop and
# Left/Right walk these, Enter/Space activates — the three
# click targets finally have a keyboard path that does not
# require knowing the global shortcuts (v3.8.4).
DASHBOARD_REGIONS = ("plan", "cover", "start")


def dashboard_region_step(current, delta: int, rects=None):
    """Next dashboard region (pure): wraps, skips empty rects.

    A region whose rect collapsed (compact dashboard hides
    the plan card) is skipped, so keyboard focus can never
    land on a target that is not drawn.
    """
    regions = [name for name in DASHBOARD_REGIONS
               if not rects or (rects.get(name)
                                and rects[name][2] > rects[name][0]
                                and rects[name][3] > rects[name][1])]
    if not regions:
        return None
    if current not in regions:
        return regions[0] if delta >= 0 else regions[-1]
    return regions[(regions.index(current) + delta) % len(regions)]


def esc_layer(*, popover: bool = False, sheet: bool = False,
              summary: bool = False, stats: bool = False,
              adjust: bool = False, toast: bool = False):
    """What one Esc press dismisses (pure, v3.8.4).

    One hierarchy everywhere: popover > sheet > summary >
    stats panel > adjust overlay > toast.  The summary and
    stats overlays used to be missing entirely — Esc over a
    finished round did nothing, or closed the adjust panel
    *behind* the summary it was floating over.
    """
    for name, present in (("popover", popover), ("sheet", sheet),
                          ("summary", summary), ("stats", stats),
                          ("adjust", adjust), ("toast", toast)):
        if present:
            return name
    return None


# Toast queue (v3.8.3): a burst of flashes used to replace the
# pill instantly, so the first message could vanish unread in
# the same frame it appeared.  Now the pill keeps a minimum
# dwell, later messages queue FIFO behind it (summary line
# still updates instantly), warning/error preempt — they carry
# the recovery hint — duplicates coalesce, and the queue is
# capped so a stale backlog never replays for half a minute.
TOAST_MIN_MS = 900       # minimum dwell before the next pill
TOAST_QUEUED_MS = 2400   # dwell for a pill that waited in queue
TOAST_QUEUE_MAX = 3
TOAST_URGENT = ("warning", "error")


def toast_enqueue(queue: list, text: str, kind: str) -> list:
    """Queue ``(text, kind)`` behind the pill (pure).

    An exact duplicate already waiting coalesces; beyond the
    cap the oldest waiting message drops (the newest feedback
    is the one the user just caused).
    """
    item = (text, kind)
    if item in queue:
        return list(queue)
    return (list(queue) + [item])[-TOAST_QUEUE_MAX:]


def clamp_window_position(x: int, y: int, width: int, height: int,
                          screen_width: int,
                          screen_height: int) -> tuple[int, int]:
    """Top-left clamped fully on screen (pure, v3.8.3).

    A sheet larger than the screen pins to the origin instead
    of sliding negative; used when placing sheets and when
    re-clamping open sheets after the main window moves.
    """
    return (min(max(0, int(x)),
                max(0, int(screen_width) - int(width))),
            min(max(0, int(y)),
                max(0, int(screen_height) - int(height))))


def popover_origin(anchor_x: int, anchor_y: int, anchor_w: int,
                   anchor_h: int, total_w: int, total_h: int,
                   window_w: int, window_h: int,
                   margin: int) -> tuple[int, int]:
    """Popover top-left inside the window (pure, v3.8.3).

    Below the anchor by preference; when the shell would spill
    past the bottom and there is room above, it flips above
    the anchor (Apple menu behaviour) instead of clamping over
    the very button that opened it — the tag dropdown low in
    the adjust overlay used to cover its own field.  Either
    way the result never leaves the window.
    """
    x = anchor_x - margin
    below = anchor_y + anchor_h + 8 - margin
    above = anchor_y - total_h - 8 + margin
    y = below
    if below + total_h > window_h - 4 and above >= 4:
        y = above
    x = max(4, min(x, window_w - total_w - 4))
    y = max(4, min(y, window_h - total_h - 4))
    return int(x), int(y)


def attach_listbox_hover(listbox) -> None:
    """Row hover wash for the search/browser listboxes (v3.8.3).

    Selection alone marked the row before, so the pointer gave
    no feedback until a click landed — every other row surface
    (popover, More sheet) highlights under the pointer.  The
    wash is lighter than the selection badge so hover and
    selection stay distinguishable when they differ.
    """
    state = {"index": None}

    def paint(index, colour):
        if index is None:
            return
        try:
            if 0 <= index < listbox.size():
                listbox.itemconfig(index, background=colour)
        except Exception:
            pass

    def on_motion(event):
        try:
            index = listbox.nearest(event.y)
            if not (0 <= index < listbox.size()):
                index = None
            elif listbox.bbox(index) is None:
                index = None
        except Exception:
            index = None
        if index != state["index"]:
            paint(state["index"], COLORS["card"])
            state["index"] = index
            paint(index, lerp_color(COLORS["card"],
                                    COLORS["badge"], 0.55))

    def on_leave(_event):
        paint(state["index"], COLORS["card"])
        state["index"] = None

    listbox.bind("<Motion>", on_motion, add="+")
    listbox.bind("<Leave>", on_leave, add="+")


EXAM_MAX_MINUTES = 180.0
EXAM_URGENT_SECONDS = 60


def parse_exam_config(count_text, minutes_text, available: int):
    """Validate the exam sheet inputs (pure, v3.8.1).

    Returns ``(count, minutes, error)`` where ``error`` is True
    when either field is blank, non-numeric, or out of range
    (count 1..available, minutes 1..EXAM_MAX_MINUTES).  Invalid
    input used to silently become 20 questions / 10 minutes;
    now the sheet stays open with an inline recovery hint.
    """
    try:
        count = int(str(count_text).strip())
        minutes = float(str(minutes_text).strip())
    except (TypeError, ValueError):
        return 0, 0.0, True
    # v3.10.515: a junk available count heals to 1 like the
    # phone instead of crashing the sheet (int(None) /
    # int(nan) raised outside the try above).
    try:
        avail = max(1, int(available))
    except (TypeError, ValueError, OverflowError):
        avail = 1
    if not 1 <= count <= avail \
            or not 1.0 <= minutes <= EXAM_MAX_MINUTES \
            or minutes != minutes:  # NaN guard
        return 0, 0.0, True
    return count, minutes, False


def exam_error_field(count_text, minutes_text, available: int):
    """Which exam field is wrong (pure, v3.10.547).

    Returns "exam_count", "exam_minutes", or None when
    both are valid.  The sheet used to focus the count
    box even when only the minutes were invalid (phone
    parity: parseExamConfig's errorField).
    """
    try:
        avail = max(1, int(available))
    except (TypeError, ValueError, OverflowError):
        avail = 1
    try:
        count = int(str(count_text).strip())
        count_bad = not 1 <= count <= avail
    except (TypeError, ValueError):
        count_bad = True
    if count_bad:
        return "exam_count"
    try:
        minutes = float(str(minutes_text).strip())
        minutes_bad = not 1.0 <= minutes <= EXAM_MAX_MINUTES \
            or minutes != minutes
    except (TypeError, ValueError):
        minutes_bad = True
    return "exam_minutes" if minutes_bad else None


def exam_urgent(remaining_seconds: float) -> bool:
    """True in the exam's last minute (pure, v3.8.1): the
    countdown stays quiet muted until then, red only when it
    actually demands attention."""
    return 0 < remaining_seconds <= EXAM_URGENT_SECONDS


def exam_time_warning_key(remaining_seconds: float):
    """Warning words for the exam countdown (pure, v3.10.474).

    Desktop urgency was colour alone — the countdown turned
    red in the last minute with no words, unlike the phone
    bar.  Returns the string key to append, or None while
    calm (and at/after zero, when the exam hands itself in).
    """
    if 0 < remaining_seconds <= 10:
        return "exam_critical"
    if 0 < remaining_seconds <= EXAM_URGENT_SECONDS:
        return "exam_warning"
    return None


# Long-card typography + keyboard flow + resize coalescing
# (v3.8.2).  A 900-character question at the display size used
# to scroll for screens while a one-word card sat in acres of
# air; the type now steps down with content length (CJK counts
# double-width, a newline costs a line) so long cards read as
# text, short cards keep the editorial display size.  The
# keypad is a first-class keyboard too: KP_1..KP_4 grade/pick
# exactly like 1..4 (Tk reports an empty char for them, so
# they used to fall through the shortcut mapping), and the
# card itself scrolls from the keyboard (it is takefocus=0,
# so PageDown/Down/Home/End used to do nothing at all on a
# long card — mouse wheel was the only way down).
RESIZE_FRAME_MS = 16  # one layout per frame during a drag


def card_content_units(text: str) -> int:
    """Rough display width of card text (pure): wide glyphs 2,
    a newline a line's worth, everything else 1."""
    units = 0
    for ch in text or "":
        if ch == "\n":
            units += 28
        elif ("\u1100" <= ch <= "\u115f"
              or "\u2e80" <= ch <= "\u9fff"
              or "\uac00" <= ch <= "\ud7a3"
              or "\uf900" <= ch <= "\ufaff"
              or "\ufe30" <= ch <= "\ufe6f"
              or "\uff00" <= ch <= "\uff60"):
            units += 2
        elif ch != "\0":
            units += 1
    return units


def card_type_sizes(question_units: int,
                    answer_units: int) -> tuple[int, int]:
    """(question, answer) point sizes for the content (pure).

    Short cards keep TYPE_SCALE; each step down trades display
    drama for lines on screen, never below a readable floor.
    """
    question = (TYPE_SCALE["card_question"] if question_units <= 140
                else 24 if question_units <= 320
                else 21 if question_units <= 700 else 18)
    answer = (TYPE_SCALE["card_answer"] if answer_units <= 220
              else 18 if answer_units <= 520
              else 16 if answer_units <= 1100 else 15)
    return question, answer


_KEYPAD_KEYS = {
    **{f"KP_{digit}": str(digit) for digit in range(10)},
    "KP_Space": " ", "KP_Divide": "/", "KP_Multiply": "*",
    "KP_Subtract": "-", "KP_Add": "+", "KP_Decimal": ".",
    "KP_Enter": "Return",
    # v3.10.525: NumLock-off keypad navigation is the same
    # keyboard — KP_Right (keypad 6) used to do nothing
    # while Right skipped to the next card, and the other
    # KP_ arrows/Home/End/Page keys were dead in menus.
    "KP_Left": "Left", "KP_Right": "Right",
    "KP_Up": "Up", "KP_Down": "Down",
    "KP_Home": "Home", "KP_End": "End",
    "KP_Prior": "Prior", "KP_Next": "Next",
}


def fold_fullwidth_key(text: str) -> str:
    """Fullwidth ASCII twins fold to ASCII (pure, v3.8.3).

    A Chinese IME/keyboard in fullwidth mode sends １-４, ａ-ｄ,
    ／, ？ and the ideographic space U+3000; mobile folds them
    to their ASCII twins (v3.8.2) and desktop now matches, so
    全形空白 still reveals and ３ still grades.
    """
    out = []
    for ch in text or "":
        if ch == "\u3000":
            out.append(" ")
        elif "\uff01" <= ch <= "\uff5e":
            out.append(chr(ord(ch) - 0xFEE0))
        else:
            out.append(ch)
    return "".join(out)


# IME composition / dead-key keysyms never resolve to a
# shortcut: the composition owns the key (Esc cancels the
# composition, it must not close a sheet), exactly as mobile
# ignores composing keydowns.
_COMPOSE_KEYSYMS = frozenset({
    "Multi_key", "Mode_switch", "ISO_Level3_Shift",
    "ISO_Level5_Shift", "dead_grave", "dead_acute",
    "dead_circumflex", "dead_tilde", "dead_macron",
    "dead_breve", "dead_abovedot", "dead_diaeresis",
    "dead_abovering", "dead_doubleacute", "dead_caron",
    "dead_cedilla", "dead_ogonek", "dead_iota",
    "dead_voiced_sound", "dead_semivoiced_sound",
    "dead_belowdot", "dead_hook", "dead_horn",
})


def normalize_shortcut_key(keysym: str, char: str) -> str:
    """The key the shortcut mapping should see (pure).

    Keypad keys resolve by keysym (their char is empty or a
    control code on some platforms); a printable char wins
    otherwise (``?`` / ``*`` / ``[`` arrive as chars), and
    named keys (Right, Escape, Next...) pass through.
    Fullwidth chars fold to ASCII and composition keysyms
    resolve to nothing (v3.8.3).
    """
    if keysym in _KEYPAD_KEYS:
        return _KEYPAD_KEYS[keysym]
    if keysym in _COMPOSE_KEYSYMS:
        return ""
    # v3.10.473: Ctrl+/ and Ctrl+? arrive with a control
    # char, so the printable-char rule below never saw the
    # "/" / "?" and the ? sheet combo was dead on desktop;
    # the keysym names the symbol itself.
    if keysym in ("slash", "question"):
        return "/" if keysym == "slash" else "?"
    if keysym == "ideographic_space":
        return " "
    if char and len(char) == 1 and ord(char) >= 32:
        return fold_fullwidth_key(char)
    return keysym or ""


def shortcut_modifiers(state: int) -> dict:
    """Modifier flags from a Tk event state mask (pure).

    Shift 0x1, Control 0x4, Mod1/Alt 0x8, Mod4/Super 0x40,
    Mod5/AltGr 0x80.  Super used to be invisible here, so
    Win+N skipped a card instead of belonging to the OS
    (desktop_shortcut_action now leaves Win/Super combos to
    the OS off macOS, v3.10.473); AltGr combos likewise
    leaked into plain shortcuts.  Caps Lock (0x2) is
    deliberately not Shift: Caps+N still works, matching
    mobile.
    """
    state = int(state or 0)
    return {"shift": bool(state & 0x1),
            "ctrl": bool(state & 0x4),
            "alt": bool(state & 0x88),
            "meta": bool(state & 0x40)}


def key_chord_blocked(state: int) -> bool:
    """True when a key press carries a modifier chord.

    v3.10.565: activation/navigation bindings are the plain
    key only (mobile plainKeyPress twin).  Ctrl+Space on a
    focused button activated it instead of toggling the IME,
    Ctrl+Enter submitted typed answers and confirm fields,
    and Ctrl/Alt+arrows stepped segmented/switch/dropdown
    controls instead of belonging to the OS.  Caps/Num/Scroll
    Lock are not chords.  Intentional chords (search
    Ctrl+Home/End, browser Shift+Down extend) keep their own
    explicit bindings and never consult this.
    """
    mods = shortcut_modifiers(state)
    return any(mods.values())


def plain_key_event(event) -> bool:
    return not key_chord_blocked(
        getattr(event, "state", 0) or 0)


def close_key_event(event) -> bool:
    """True when Escape is the plain close key (v3.10.595).

    Shift+Escape still closes, like mobile; Ctrl/Alt/Meta+
    Escape belong to the OS (Start menu, window switching)
    and used to close the sheet behind it too, because a
    bare <Escape> binding matches every chord.
    """
    mods = shortcut_modifiers(getattr(event, "state", 0) or 0)
    return not (mods["ctrl"] or mods["alt"] or mods["meta"])


def pointer_chord_blocked(state: int) -> bool:
    """True when a pointer press carries an OS chord.

    v3.10.610: Ctrl/Alt/Meta+click belongs to the OS/browser
    (Ctrl+click menu, Alt+click, Cmd/Win+click) — the phone
    drag rule (v3.10.580) and click rule refuse it, but the
    desktop custom controls still activated: a chorded click
    graded, toggled a switch, picked a segment/menu row or
    opened a dropdown behind the menu.  Shift+click stays a
    plain click, like the phone; Caps/Num/Scroll Lock and
    the button bits in the state mask are not chords.
    """
    mods = shortcut_modifiers(state)
    return mods["ctrl"] or mods["alt"] or mods["meta"]


def pointer_chord_event(event) -> bool:
    return pointer_chord_blocked(
        getattr(event, "state", 0) or 0)


def extend_key_event(event) -> bool:
    """Shift alone extends a selection (v3.10.595).

    Ctrl+Shift+Arrow is an OS/browser chord, not the
    browser sheet's Shift+Arrow extend-selection.
    """
    mods = shortcut_modifiers(getattr(event, "state", 0) or 0)
    return mods["shift"] and not (
        mods["ctrl"] or mods["alt"] or mods["meta"])


def desktop_shortcut_action(key: str, *, ctrl: bool = False,
                            meta: bool = False,
                            shift: bool = False,
                            alt: bool = False,
                            typing: bool = False,
                            options_visible: bool = False,
                            platform=None):
    """Core mapping + the mobile rulebook (pure, v3.8.3).

    One keyboard rulebook across core/mobile/desktop: Shift+
    letter is not the plain shortcut the ? sheet lists
    (Shift+N must not skip a card; Shift+R/T/L keep their
    listed actions, Shift symbols ?/* fall through), and
    Ctrl+Shift+Z/N/F belong to the OS/browser, not to undo /
    new-card / search (Ctrl+? still opens the ? sheet).
    Meta is Cmd only on macOS (v3.10.473): off macOS it is
    the Win/Super key, whose combos (Win+N notification
    centre, Win+V clipboard history, Win+Z snap layouts)
    belong to the OS — they used to open a new card, paste
    a photo and undo a grade behind the OS surface.
    """
    platform = sys.platform if platform is None else platform
    if meta and platform != "darwin":
        return None
    # v3.10.525: fold the look-alike/fullwidth twin first,
    # like the core mapping — Shift+Т (Cyrillic Te, looks
    # exactly like T) was blocked here as a Shift+letter
    # while phone/core read it as Shift+T theme.
    _key = fold_fullwidth_key(str(key or ""))
    if len(_key) == 1:
        _key = flashdrill._NORM_LOOKALIKE.get(ord(_key), _key)
    lowered = _key.lower()
    if (ctrl or meta) and shift and lowered not in ("/", "?"):
        return None
    if shift and not (ctrl or meta) and len(lowered) == 1 \
            and lowered.isalpha() and lowered not in "rtl":
        return None
    return flashdrill.shortcut_action(
        key, ctrl=ctrl, meta=meta, shift=shift, alt=alt,
        typing=typing, options_visible=options_visible)


class KeyRepeatGuard:
    """One physical press is one action (v3.8.3).

    Tk has no ``event.repeat``; auto-repeat simply re-fires
    KeyPress with no KeyRelease between.  Mobile ignores
    repeat keydowns, and desktop must too: holding Space on a
    popover row chose the item, then the repeats landed on
    the main window and revealed the answer — the one thing
    only the Show-answer button may do.  Holding 3 graded
    card after card.  A press of a keysym still held (no
    release seen, last press fresh) is a repeat; a stale
    entry expires so a release lost to a focus change can
    never mute a key forever.
    """

    STALE_SECONDS = 1.1
    _MODIFIERS = frozenset({
        "Shift_L", "Shift_R", "Control_L", "Control_R",
        "Alt_L", "Alt_R", "Meta_L", "Meta_R", "Super_L",
        "Super_R", "Caps_Lock", "Num_Lock", "Scroll_Lock",
        "ISO_Level3_Shift", "Mode_switch"})

    # v3.10.551: the same physical key under a different
    # keysym is still held.  Holding 1 graded, then pressing
    # Shift turned its auto-repeat into "exclam" — a new
    # keysym the guard had never seen — and Shift+1 grades,
    # so the next card graded without the digit ever being
    # released.  Shifted symbols and capitals canonicalise
    # to the unshifted key (keypad keys are separate physical
    # keys and stay separate), for press and
    # release alike (releasing Shift first reports "1").
    _SHIFTED = {
        "exclam": "1", "at": "2", "numbersign": "3",
        "dollar": "4", "percent": "5", "asciicircum": "6",
        "ampersand": "7", "asterisk": "8", "parenleft": "9",
        "parenright": "0", "underscore": "minus",
        "plus": "equal", "braceleft": "bracketleft",
        "braceright": "bracketright", "bar": "backslash",
        "colon": "semicolon", "quotedbl": "apostrophe",
        "less": "comma", "greater": "period",
        "question": "slash", "asciitilde": "grave",
    }

    def __init__(self) -> None:
        self._held: dict = {}

    @classmethod
    def _canonical(cls, keysym: str) -> str:
        key = cls._SHIFTED.get(keysym, keysym)
        if len(key) == 1 and key.isalpha():
            key = key.lower()
        return key

    def press(self, keysym: str, now: float = None) -> bool:
        """Register a KeyPress; True when it is auto-repeat."""
        if not keysym or keysym in self._MODIFIERS:
            return False
        key = self._canonical(keysym)
        moment = time.monotonic() if now is None else now
        last = self._held.get(key)
        self._held[key] = moment
        return last is not None \
            and moment - last <= self.STALE_SECONDS

    def release(self, keysym: str) -> None:
        self._held.pop(self._canonical(keysym or ""), None)

    def clear(self) -> None:
        self._held.clear()


# Shared by the app's global handler and the custom controls
# whose own bindings run first (button/switch/dropdown/
# popover): whichever surface sees the first press registers
# it, so repeats landing on a different surface after the
# first one closes are still recognised as repeats.
KEY_REPEAT_GUARD = KeyRepeatGuard()


def attach_repeat_guard(widget, sequences) -> None:
    """Register key presses before the widget's own binding.

    A custom bindtag ahead of the widget tag sees the press
    first: a fresh press registers and falls through to the
    widget binding; auto-repeat breaks here, so holding Space
    on a segmented control / dropdown neither re-fires it nor
    leaks repeats to the global Show-answer handler after
    focus moves (v3.8.3).
    """
    tag = f"RepeatGuard{id(widget)}"
    try:
        widget.bindtags((tag,) + tuple(widget.bindtags()))
        for sequence in sequences:
            widget.bind_class(
                tag, sequence,
                lambda e: "break" if KEY_REPEAT_GUARD.press(
                    getattr(e, "keysym", "") or "") else None)
    except Exception:
        pass


# keysym -> (yview mode, amount); "end" amounts are fractions.
_CARD_SCROLL_KEYS = {
    "Next": ("pages", 1), "KP_Next": ("pages", 1),
    "Prior": ("pages", -1), "KP_Prior": ("pages", -1),
    "Down": ("units", 2), "KP_Down": ("units", 2),
    "Up": ("units", -2), "KP_Up": ("units", -2),
    "End": ("end", 1.0), "KP_End": ("end", 1.0),
    "Home": ("end", 0.0), "KP_Home": ("end", 0.0),
}


def card_scroll_delta(keysym: str):
    """Keyboard scroll for the card surface (pure), or None."""
    return _CARD_SCROLL_KEYS.get(keysym or "")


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
_FONT_FAMILIES_RESOLVED = False


def contains_cjk(text: str) -> bool:
    """True for CJK ideograph/kana/hangul/Bopomofo/fullwidth.

    Bopomofo (注音 U+3100-312F, extended U+31A0-31BF),
    fullwidth forms (U+FF00-FFEF, e.g. ＡＢＣ１２３，。) and
    CJK punctuation (U+3000-303F: 。、・「」) need the
    rounded CJK font too (v3.9.2, v3.9.5); CJK ext-B+
    included.  Halfwidth katakana (U+FF61-FFDC) is carved
    back out: the rounded font has no glyphs for it, so it
    must not force the whole string onto that family.
    """
    return any("\u3400" <= ch <= "\u9fff" or "\uf900" <= ch <= "\ufaff"
               or "\u3000" <= ch <= "\u30ff" or "\uac00" <= ch <= "\ud7a3"
               or "\u3100" <= ch <= "\u312f"
               or "\u31a0" <= ch <= "\u31bf"
               or "\uff00" <= ch <= "\uff60"
               or "\uffdd" <= ch <= "\uffef"
               or "\U00020000" <= ch <= "\U0002fa1f"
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


# Successful registrations, keyed by (platform, font dir): private
# fonts live for the whole process, so re-registering on every app
# creation (relaunch-in-process, test suites) only re-pays the
# fontconfig/GDI walk.  Failures are not cached — a later call may
# still succeed once the files/library appear (v3.7.9).
_REGISTERED_FONTS: dict = {}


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
    cache_key = (platform, str(font_dir) if font_dir is not None
                 else str(resource_path("fonts")))
    cached = _REGISTERED_FONTS.get(cache_key)
    if cached is not None:
        return list(cached)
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
        if registered and len(registered) == len(paths):
            _REGISTERED_FONTS[cache_key] = list(registered)
        return registered
    if registered and len(registered) == len(paths):
        _REGISTERED_FONTS[cache_key] = list(registered)
    return registered


def round_rect_steps(radius: float) -> int:
    """Corner samples for a squircle of ``radius`` (pure, v3.8.5).

    Small radii (progress bars, heatmap cells, chips) are
    indistinguishable with fewer samples, and every sample is a
    coordinate pair Tk must parse on every repaint — a dashboard
    frame or a button press animation redraws a dozen of these.
    Large panel/sheet corners keep the full 12-step curve.
    """
    if radius <= 6.0:
        return 6
    if radius <= 10.0:
        return 8
    if radius <= 18.0:
        return 10
    return 12


# Unit superellipse offsets per step count, computed once: the
# corner shape never changes, only its centre and radius do, so
# repainting used to redo 52 trig/power evaluations per rect.
_ROUND_RECT_UNITS: dict = {}


def _round_rect_units(steps: int) -> tuple:
    units = _ROUND_RECT_UNITS.get(steps)
    if units is None:
        exponent = 0.55
        built = []
        for corner, start in enumerate((-90.0, 0.0, 90.0, 180.0)):
            for i in range(steps + 1):
                angle = math.radians(start + 90.0 * i / steps)
                cos, sin = math.cos(angle), math.sin(angle)
                built.append((
                    corner,
                    math.copysign(abs(cos) ** exponent, cos),
                    math.copysign(abs(sin) ** exponent, sin)))
        units = _ROUND_RECT_UNITS[steps] = tuple(built)
    return units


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
    corners = (
        (x + w - r, y + r),               # top-right
        (x + w - r, y + h - r),           # bottom-right
        (x + r, y + h - r),               # bottom-left
        (x + r, y + r),                   # top-left
    )
    points = []
    append = points.append
    for corner, ux, uy in _round_rect_units(round_rect_steps(r)):
        cx, cy = corners[corner]
        append(cx + r * ux)
        append(cy + r * uy)
    return canvas.create_polygon(points, smooth=False,
                                 joinstyle="round", **kwargs)


def draw_soft_shadow(canvas, x, y, w, h, r, scale: float = 1.0,
                     bg: Optional[str] = None) -> None:
    """The one soft shadow (v3.7.8) under a squircle at (x, y, w, h).

    Every floating surface paints these exact layers; ``scale``
    only stretches the offsets with a popover's spring, never the
    recipe, so card/panel/sheet/dashboard elevation matches.
    """
    # The recipe is in logical px: at 150% the offsets grow
    # with everything else instead of collapsing to a hard edge.
    scale = scale * UI_SCALE
    for offset, shade in shadow_layers(bg):
        # Larger (lighter) layers reach further below and a touch
        # wider than the shell, so each shade keeps a visible band
        # instead of the darkest layer painting over the rest.
        spread = offset * scale / 3.0
        _round_rect(canvas, x + 1 - spread, y + offset * scale,
                    w - 2 + 2 * spread,
                    h - offset * scale + offset * scale * 0.75,
                    r, fill=shade, outline="")


# A live widget per root token, for cache misses (see _text_width).
_TEXT_WIDTH_WIDGETS: dict = {}
# One tkfont.Font per (root, font) instead of one per measured
# string: constructing the Font (fontconfig face lookup) cost as
# much as the measure itself at startup (v3.7.9).
_FONT_OBJECTS: dict = {}


@_lru_cache(maxsize=4096)
def _measure_cached(token, text: str, font_key) -> int:
    import tkinter.font as tkfont
    widget = _TEXT_WIDTH_WIDGETS[id(token)]
    key = (id(token), font_key)
    font = _FONT_OBJECTS.get(key)
    if font is None:
        if len(_FONT_OBJECTS) > 256:  # bound dead-root fonts
            _FONT_OBJECTS.clear()
        font = _FONT_OBJECTS[key] = tkfont.Font(widget, font=font_key)
    return font.measure(text)


def estimate_text_width(text: str, font) -> int:
    """Rough label width without touching Tk font metrics (pure).

    Only a provisional size for controls in a hidden subtree
    (collapsed adjust panel, grade row before reveal): measuring
    every hidden label was the bulk of startup font work, and the
    exact fit happens on <Map>, before the control is seen.
    CJK glyphs are ~1 em, Latin ~0.55 em at UI sizes.
    """
    try:
        size = float(font[1]) if len(font) > 1 else 11.0
    except (TypeError, ValueError, IndexError):
        size = 11.0
    width = 0.0
    for ch in text or "":
        if ch == " ":
            width += 0.30
        elif contains_cjk(ch):
            width += 1.0
        elif ch.isupper() or ch.isdigit():
            width += 0.62
        else:
            width += 0.52
    return int(width * size + 0.5)


def _ancestor_hidden(widget) -> bool:
    """True when an ancestor container is unpacked/unplaced.

    The widget itself may simply not be packed yet (construction);
    a hidden *ancestor* (collapsed adjust panel, forgotten grade
    row, unplaced summary) means nobody can see it, so exact font
    measurement can wait for <Map> (v3.7.9 startup).
    """
    try:
        node = widget.master
        top = widget.winfo_toplevel()
        while node is not None and node is not top:
            if not node.winfo_manager():
                return True
            node = node.master
    except Exception:
        return False
    return False


def _text_width(widget, text: str, font) -> int:
    """Measured text width, LRU-cached (v3.7.5).

    Creating a fresh ``tkfont.Font`` per call was the main cost of
    a theme rebuild (every button/segment re-measures its label,
    ~1.2 s freeze); labels repeat constantly, so cache by
    (root, text, font).  The per-root token keeps widths measured
    under a dead interpreter (tests, relaunch) from being reused,
    while font metrics themselves do not change with theme or
    language, so neither switch needs cache invalidation.
    """
    try:
        root = widget.winfo_toplevel()
    except Exception:
        root = widget
    token = getattr(root, "_text_width_token", None)
    if token is None:
        token = object()
        try:
            root._text_width_token = token  # type: ignore[attr-defined]
        except Exception:
            pass
    if len(_TEXT_WIDTH_WIDGETS) > 128:  # bound dead-sheet refs
        _measure_cached.cache_clear()
        _TEXT_WIDTH_WIDGETS.clear()
        _FONT_OBJECTS.clear()
    _TEXT_WIDTH_WIDGETS[id(token)] = widget
    font_key = tuple(font) if isinstance(font, (list, tuple)) \
        else (str(font),)
    return _measure_cached(token, text, font_key)


_text_width.cache_info = _measure_cached.cache_info  # type: ignore[attr-defined]


def _clear_text_width_cache() -> None:
    _measure_cached.cache_clear()
    _FONT_OBJECTS.clear()


_text_width.cache_clear = _clear_text_width_cache  # type: ignore[attr-defined]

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
              ("rect", (4, 5, 12.5, 15.5, 2.5), 0)),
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
                ("arc", (14.5, 6.5, 6, 11, -55, 110), 1)),
    # Read-answer: same speaker, one sound arc + a check badge so
    # it never reads as a second read-question button (v3.7.6).
    "speaker_answer": (
        ("line", ((3.5, 9.5), (7.5, 9.5), (13, 5), (13, 19),
                  (7.5, 14.5), (3.5, 14.5), (3.5, 9.5)), 0),
        ("arc", (12.5, 8.5, 5, 7, -55, 110), 1),
        ("line", ((15.5, 16.5), (17.8, 18.8), (21.5, 13.5)), 0)),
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

# Desktop achievement badges wear vector glyphs (v3.10.12);
# core badge["icon"] emoji stays for other surfaces.  Mobile
# switched in v3.10.10, desktop stats page still drew emoji.
BADGE_ICONS = {
    "first_steps": "play", "answers_100": "book",
    "answers_500": "target", "answers_1000": "complete",
    "streak_3": "flame", "streak_7": "star",
    "streak_30": "star_filled", "mastered_10": "bulb",
    "mastered_50": "shield", "mastered_100": "chart",
    "match_60": "clock", "match_30": "restart",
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
    "speak_question": "speaker", "speak_answer": "speaker_answer",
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
# v3.10.420: every chip is deep enough for the white glyph
# to clear 4.5:1 (folder_open was #64d2ff at ~1.7:1, the
# orange/green rows ~2:1 — washed out, mobile darkened its
# chips long ago and desktop missed it).
MORE_CHIP_COLORS = {
    "decks": "#5e5ce6", "search": "#636366", "folders": "#0071e3",
    "import_deck": "#0071e3", "image": "#0e7490",
    # Keyed by the More row's icon_key ("folder_open", not the
    # label key "open_folder" — that mismatch left the row
    # chipless).  Examples amber is deepened from #ffd60a so the
    # white glyph clears 4.5:1 contrast (was ~1.4:1).
    "folder_open": "#0b6e99", "load_examples": "#a16207",
    "import_csv": "#12805c", "import_quizlet": "#9333c9",
    "export_csv": "#14713a", "export_anki": "#5e5ce6",
    "start": "#c2410c", "adjust": "#636366", "stats": "#d70015",
    "check": "#12805c", "shortcuts": "#636366",
    "edit_card": "#c2410c", "delete_card": "#d70015",
    "browser": "#5e5ce6", "study_plan": "#d70015",
    "share_pack": "#c21847", "print_export": "#636366",
    "backup_export": "#636366", "backup_import": "#12805c",
    "theme": "#7c3aed",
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
    geometry is testable without a display.  The common scale=1
    geometry is LRU-cached (size quantised to 0.5 px, sub-pixel)
    instead of recomputed on every redraw/animation frame; a live
    press/popover scale still computes exact geometry (v3.7.9).
    """
    if scale == 1.0:
        return _scaled_icon_cached(name, round(size * 2) / 2.0)
    return _scaled_icon_primitives(name, size, scale)


@_lru_cache(maxsize=512)
def _scaled_icon_cached(name: str, size: float):
    return _scaled_icon_primitives(name, size, 1.0)


def _scaled_icon_primitives(name: str, size: float, scale: float):
    factor = (size / ICON_GRID) * scale

    def pt(x, y):
        return ((x - ICON_GRID / 2.0) * factor,
                (y - ICON_GRID / 2.0) * factor)

    scaled = []
    # v3.10.12: unknown name falls back, never KeyError mid-paint
    for kind, data, layer in ICONS.get(name) or ICONS["bulb"]:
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
              scale: float = 1.0, tags=None) -> None:
    """Draw one glyph centred at (cx, cy) with the shared stroke."""
    if secondary is None:
        secondary = icon_secondary(color, COLORS["bg"])
    width = max(1.25, ICON_STROKE * size / ICON_GRID * scale)
    for kind, coords, layer in scaled_icon_primitives(name, size, scale):
        paint = color if layer == 0 else secondary
        if kind in ("line", "curve"):
            points = [v for x, y in coords for v in (cx + x, cy + y)]
            canvas.create_line(
                points, fill=paint, width=width, capstyle=ICON_CAP,
                joinstyle=ICON_JOIN, smooth=(kind == "curve"), tags=tags)
        elif kind == "fill":
            points = [v for x, y in coords for v in (cx + x, cy + y)]
            canvas.create_polygon(points, fill=paint, outline=paint,
                                  joinstyle=ICON_JOIN, tags=tags)
        elif kind == "rect":
            x, y, w, h, r = coords
            _round_rect(canvas, cx + x, cy + y, w, h, r,
                        fill="", outline=paint, width=width, tags=tags)
        elif kind == "oval":
            x, y, w, h = coords
            canvas.create_oval(cx + x, cy + y, cx + x + w, cy + y + h,
                               outline=paint, width=width, tags=tags)
        elif kind == "arc":
            x, y, w, h, start, extent = coords
            canvas.create_arc(cx + x, cy + y, cx + x + w, cy + y + h,
                              start=start, extent=extent, style="arc",
                              outline=paint, width=width, tags=tags)
        elif kind == "dot":
            x, y, r = coords
            canvas.create_oval(cx + x - r, cy + y - r,
                               cx + x + r, cy + y + r,
                               fill=paint, outline="", tags=tags)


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
        self._size = scaled_px(size)
        self._icon_size = icon_size * UI_SCALE
        self._active = 0.0
        self._scale = 1.0
        self._drawn_sig = None
        self._key = f"badge-{id(self)}"
        super().__init__(master, width=self._size,
                         height=self._size,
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
        # Frame memo (v3.8.5): Configure repeats, language
        # re-applies and animator settle frames re-ask for the
        # identical badge; deleting/recreating its items each
        # time was pure Tk traffic.  Theme generation is in the
        # signature, so a palette flip always repaints.
        sig = (w, h, self.icon, self._icon_size, self._active,
               self._scale, THEME_GENERATION, UI_SCALE)
        if sig == self._drawn_sig:
            return
        self._drawn_sig = sig
        self.delete("all")
        fill = lerp_color(COLORS["badge"], COLORS["accent"],
                          0.22 * clamp(self._active))
        _round_rect(self, 0.5, 0.5, w - 1, h - 1,
                    icon_badge_radius() * UI_SCALE,
                    fill=fill, outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
        # Specular top edge — the metal chamfer catching light.
        r = icon_badge_radius()
        self.create_line(r * 0.7, 1, w - r * 0.7, 1,
                         fill=COLORS["specular"], width=1)
        colour = lerp_color(COLORS["muted"], COLORS["accent"],
                            clamp(self._active))
        draw_icon(self, self.icon, w / 2, h / 2, self._icon_size,
                  colour, secondary=icon_secondary(colour, fill),
                  scale=self._scale)



# ---------------------------------------------------------------------------
# Unified empty state (v3.7.9): one centred icon badge + one muted
# line, same paddings everywhere a list/sheet can be empty (search,
# browser, decks, folders) instead of ad-hoc left-aligned labels
# with per-sheet pady.  The copy itself stays in STRINGS.
# ---------------------------------------------------------------------------
EMPTY_STATE_BADGE = 48
EMPTY_STATE_ICON = 24
EMPTY_STATE_PADY = (28, 28)


def make_empty_state(parent, animator, icon: str, text: str,
                     bg: Optional[str] = None, wraplength: int = 420):
    """The one empty-state block; tagged for tests/accessibility."""
    surface = bg or COLORS["panel"]
    frame = tk.Frame(parent, bg=surface)
    badge = IconBadge(frame, animator, icon, size=EMPTY_STATE_BADGE,
                      icon_size=EMPTY_STATE_ICON, bg=surface)
    badge.pack(pady=(EMPTY_STATE_PADY[0], 12))
    label = tk.Label(
        frame, text=text, bg=surface, fg=COLORS["muted"],
        font=(text_font_family(text, FONT_MEDIUM, FONT_CJK), 13),
        wraplength=wraplength, justify="center")
    label.pack(padx=24, pady=(0, EMPTY_STATE_PADY[1]))
    frame._empty_state = True  # type: ignore[attr-defined]
    frame._empty_icon = icon  # type: ignore[attr-defined]
    frame._empty_text = text  # type: ignore[attr-defined]
    frame._empty_label = label  # type: ignore[attr-defined]
    frame._empty_badge = badge  # type: ignore[attr-defined]
    return frame


# Search/browser list rendering (v3.7.9): typing coalesces for
# SEARCH_DEBOUNCE_MS, rows render in chunks (a 5000-card deck no
# longer inserts 5000 rows to show the first screenful; arrowing
# or scrolling near the end extends the chunk), and the composed
# row text is cached per card content instead of re-stripping
# image markup on every keystroke.
SEARCH_DEBOUNCE_MS = 90
SEARCH_RENDER_CHUNK = 300
_CARD_LINE_CACHE: dict = {}


def chunk_extend_target(last_fraction, rendered: int, total: int,
                        chunk: int = SEARCH_RENDER_CHUNK):
    """Row index a scroll should render up to, or None (pure).

    The listbox only contains the rendered chunk, so its scroll
    fractions describe that chunk, not the whole result set:
    nearing the bottom of what exists (last >= 0.85) while more
    results wait means render one more chunk.  Before v3.8.5
    only keyboard/selection movement extended the chunk, so a
    mouse wheel or scrollbar drag hit a wall at row 300 of
    20,000 with the remaining rows unreachable by pointer.
    """
    try:
        last = float(last_fraction)
    except (TypeError, ValueError):
        return None
    if rendered <= 0 or rendered >= total or last < 0.85:
        return None
    return min(total, rendered + max(1, int(chunk))) - 1


def attach_chunk_scroll(listbox, scrollbar, rendered, total,
                        ensure_rendered):
    """Autohide scrollbar + scroll-driven chunk extension.

    ``rendered``/``total`` are callables reading the dialog's
    live counts; ``ensure_rendered(index)`` extends the chunk.
    The rendered==size consistency check keeps refresh/insert
    transients (when the count and the widget disagree for a
    moment) from extending into duplicate rows.
    """
    base = autohide_scrollbar(listbox, scrollbar)

    def on_yscroll(first, last):
        base(first, last)
        try:
            size = listbox.size()
        except Exception:
            return
        rendered_now = rendered()
        if rendered_now != size:
            return
        target = chunk_extend_target(last, rendered_now, total())
        if target is not None:
            ensure_rendered(target)

    listbox.configure(yscrollcommand=on_yscroll)
    return on_yscroll


def card_list_line(card, include_tags: bool = True) -> str:
    """``question → answer   #tags`` row text, content-cached."""
    key = (card.question, card.answer, tuple(card.tags), include_tags)
    line = _CARD_LINE_CACHE.get(key)
    if line is None:
        if len(_CARD_LINE_CACHE) > 8192:
            _CARD_LINE_CACHE.clear()
        question = flashdrill.strip_occlusions(
            flashdrill.strip_images(card.question)) \
            .replace("\n", " ").strip() or "(image)"
        answer = flashdrill.strip_occlusions(
            flashdrill.strip_images(card.answer)) \
            .replace("\n", " ").strip()
        line = f"{question}  →  {answer}"
        if include_tags and card.tags:
            line += "   " + " ".join("#" + t for t in card.tags)
        _CARD_LINE_CACHE[key] = line
    return line


def listbox_move_index(current, delta: int, count: int):
    """Next selection index for arrow/page keys (pure, clamped).

    No selection yet: Down lands on the first row, Up on the last
    (the usual list convention); movement never wraps, so holding
    Down settles on the final card instead of jumping to the top.
    """
    if count <= 0:
        return None
    if current is None:
        return 0 if delta >= 0 else count - 1
    return int(clamp(current + delta, 0, count - 1))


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
                 # Default label size is the type-scale button
                 # token (v3.8.0; was a stray 11 while rows/grades
                 # already used 12, so pills read smaller).
                 font_size: int = TYPE_SCALE["button"],
                 bold: bool = False,
                 radius: float = 14.0, min_width: int = 0,
                 dot: Optional[str] = None,
                 icon: Optional[str] = None, icon_size: float = 20,
                 icon_color: Optional[str] = None,
                 bg: Optional[str] = None,
                 align: str = "center",
                 badge: Optional[str] = None,
                 chevron: bool = False,
                 chip_color: Optional[str] = None,
                 tooltip: Optional[str] = None,
                 accessible_name: Optional[str] = None) -> None:
        self.animator = animator
        self.command = command
        self.fill = fill or COLORS["panel"]
        self.fg = fg or COLORS["fg"]
        self._text = text
        self._state = "normal"
        self._scale = 1.0
        self._hover = 0.0
        self._pressed = False
        # Hit floor + DPI: a 32px icon pill is 36 logical, and
        # every height grows with the display scale so the
        # point-sized label never clips inside its box.
        self._height = hit_height(height)
        self._font_size = font_size
        self._bold = bold
        self._font = self._effective_font()
        self._radius = radius
        self._min_width = scaled_px(min_width)
        self._dot = dot
        self._icon = icon
        self._icon_size = icon_size * UI_SCALE
        self._icon_color = icon_color
        self._align = align
        self._badge = badge
        self._chevron = chevron
        self._chip_color = chip_color
        # Icon-only buttons carry a tooltip + accessible name so
        # hover and assistive tech can tell them apart (v3.7.6).
        self._tooltip = tooltip
        self._accessible_name = accessible_name
        self._tooltip_after = None
        self._tooltip_window = None
        self._tooltip_top = None
        self._tooltip_func = None
        self._icon_scale = 1.0
        self._focused = False
        self._fit_dirty = False
        self._drawn_sig = None
        self._key = f"btn-{id(self)}"
        super().__init__(master, height=self._height,
                         bg=bg or COLORS["bg"],
                         highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self._fit_width()
        self.bind("<Configure>", lambda _e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        # v3.10.565: a right-button chord mid-press cancels,
        # like the phone gesture chord rule — releasing the
        # left button after the menu used to still activate.
        self.bind("<ButtonPress-3>", self._on_chord_cancel)
        self.bind("<ButtonPress-2>", self._on_chord_cancel)
        # v3.6.2 accessibility: Tab reaches every button, the
        # focus ring is drawn in _draw, Enter/Space activates.
        self.bind("<FocusIn>", self._on_focus)
        self.bind("<FocusOut>", self._on_blur)
        self.bind("<Return>", self._on_activate_key)
        self.bind("<KP_Enter>", self._on_activate_key)
        self.bind("<space>", self._on_activate_key)
        # Exact label fit deferred while hidden lands on map,
        # before the button is actually seen (v3.7.9).
        self.bind("<Map>", lambda _e: self._fit_width()
                  if self._fit_dirty else None)
        self.bind("<Destroy>", lambda _e: self._hide_tooltip())

    def focus_set(self) -> None:  # type: ignore[override]
        # Focusing before the sheet maps loses the pending focus
        # to the sheet grab; defer to idle, after the grab, so
        # the opener's chosen control really gets the keyboard.
        if self.winfo_ismapped():
            super().focus_set()
        else:
            self.after_idle(lambda: self.winfo_exists()
                            and super(AnimatedButton, self).focus_set())

    def accessible_name(self) -> str:
        """Name for assistive tech / tests: explicit name wins,
        then tooltip, then the visible label."""
        return (self._accessible_name or self._tooltip
                or self._text.strip())

    # -- tooltip ---------------------------------------------------------
    def _schedule_tooltip(self) -> None:
        self._hide_tooltip()
        if not self._tooltip:
            return
        try:
            self._tooltip_after = self.after(450, self._show_tooltip)
        except Exception:
            self._tooltip_after = None

    def _show_tooltip(self) -> None:
        self._tooltip_after = None
        if not self._tooltip:
            return
        try:
            if not self.winfo_exists() or not self.winfo_ismapped():
                return
            window = tk.Toplevel(self)
            window.overrideredirect(True)
            try:
                window.attributes("-topmost", True)
            except Exception:
                pass
            tk.Label(window, text=self._tooltip, bg=COLORS["accent"],
                     fg=COLORS["accent_fg"],
                     font=(text_font_family(self._tooltip, FONT_MEDIUM,
                                            FONT_CJK), 11),
                     padx=10, pady=5).pack()
            window.update_idletasks()
            x = self.winfo_rootx() + max(
                0, (self.winfo_width() - window.winfo_width()) // 2)
            y = self.winfo_rooty() + self.winfo_height() + 6
            if y + window.winfo_height() \
                    > self.winfo_screenheight():
                # No room below (bottom toolbar): flip above
                # instead of spilling off screen (v3.8.3).
                y = self.winfo_rooty() - window.winfo_height() - 6
            x, y = clamp_window_position(
                x, y, window.winfo_width(),
                window.winfo_height(), self.winfo_screenwidth(),
                self.winfo_screenheight())
            window.geometry(f"+{x}+{y}")
            self._tooltip_window = window
            # The tooltip is a root-coords toplevel: moving or
            # resizing its window would strand it floating
            # detached from the button, so any Configure of
            # the owning toplevel dismisses it (v3.8.3).
            top = self.winfo_toplevel()
            self._tooltip_top = top
            # Only the toplevel's own Configure (move/resize):
            # child Configure events reach this binding through
            # their toplevel bindtag and must not dismiss it.
            self._tooltip_func = top.bind(
                "<Configure>",
                lambda e: e.widget is top
                and self._hide_tooltip(), add="+")
        except Exception:
            self._tooltip_window = None

    def _hide_tooltip(self) -> None:
        if getattr(self, "_tooltip_after", None) is not None:
            try:
                self.after_cancel(self._tooltip_after)
            except Exception:
                pass
            self._tooltip_after = None
        window = getattr(self, "_tooltip_window", None)
        self._tooltip_window = None
        top = getattr(self, "_tooltip_top", None)
        func = getattr(self, "_tooltip_func", None)
        self._tooltip_top = None
        self._tooltip_func = None
        if top is not None and func is not None:
            try:
                top.unbind("<Configure>", func)
            except Exception:
                pass
        if window is not None:
            try:
                window.destroy()
            except Exception:
                pass

    def _on_focus(self, _event) -> None:
        self._focused = True
        self._draw()

    def _on_blur(self, _event) -> None:
        self._focused = False
        self._draw()

    def _on_chord_cancel(self, _event) -> None:
        self._pressed = False
        if self._scale != 1.0:
            self.animator.animate(self._key, self._scale, 1.0,
                                  PRESS_OUT_MS, IOS_EASE,
                                  self._set_scale)

    def _on_activate_key(self, event):
        # Holding Space/Enter activates once: auto-repeat must
        # not grade through the deck or, after this button's
        # sheet closes, reveal the card behind it (v3.8.3).
        if not plain_key_event(event):
            return None
        if KEY_REPEAT_GUARD.press(
                getattr(event, "keysym", "") or ""):
            return "break"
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
        # Unchanged fields are no-ops (v3.8.5): _update_buttons
        # and _apply_language re-configure every control on each
        # grade / language pass, and re-fitting + repainting a
        # button whose text/state/colours did not move was most
        # of the grade-frame Tk traffic.  _draw() still runs at
        # the end; its frame memo decides whether anything
        # actually repaints (theme flips included).
        if "text" in kwargs:
            text = kwargs.pop("text")
            if text != self._text or self._fit_dirty:
                self._text = text
                self._font = self._effective_font()
                self._fit_width()
            elif _ancestor_hidden(self):
                # Same label, hidden subtree: the exact fit is
                # still deferred to <Map> (v3.7.9), exactly as
                # the old unconditional _fit_width marked it.
                self._fit_dirty = True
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
            height = hit_height(kwargs["height"])
            if height == self._height:
                kwargs.pop("height")
            else:
                self._height = height
                kwargs["height"] = height
        if "tooltip" in kwargs:
            self._tooltip = kwargs.pop("tooltip")
            if not self._tooltip:
                self._hide_tooltip()
        if "accessible_name" in kwargs:
            self._accessible_name = kwargs.pop("accessible_name")
        state = kwargs.pop("state", self._state)
        if state != self._state:
            self._state = state
            enabled = self._state == "normal"
            # Disabled buttons leave the Tab order entirely and
            # give up focus, so Space/Enter cannot land on a dead
            # control (v3.7.6).
            super().configure(
                cursor="hand2" if enabled else "arrow",
                takefocus=1 if enabled else 0)
            if not enabled:
                self._pressed = False
                # A button disabled under the pointer kept its
                # hover glow lit for when it re-enabled.
                self._hover = 0.0
                self.animator.cancel(f"{self._key}-hover")
                if self._focused:
                    self._focused = False
                    try:
                        if self.focus_get() is self:
                            self.winfo_toplevel().focus_set()
                    except Exception:
                        pass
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
        extra = (scaled_px(14) if self._dot else 0) + \
            (self._icon_size + scaled_px(8) if self._icon else 0)
        if self._text and _ancestor_hidden(self):
            # Hidden subtree (collapsed adjust / grade row): keep a
            # provisional width and measure exactly on <Map> —
            # hidden labels were most of startup's font work.
            self._fit_dirty = True
            width = max(self._min_width,
                        estimate_text_width(self._text, self._font)
                        + scaled_px(36) + extra)
            super().configure(width=width)
            return
        self._fit_dirty = False
        width = max(self._min_width,
                    _text_width(self, self._text, self._font)
                    + scaled_px(36) + extra)
        super().configure(width=width)

    # -- interaction ------------------------------------------------------
    def _on_enter(self, _event) -> None:
        # Tooltip shows even when disabled (it explains the icon);
        # hover motion stays normal-only.
        self._schedule_tooltip()
        if self._state != "normal":
            return
        self.animator.animate(f"{self._key}-hover", self._hover, 1.0,
                              HOVER_IN_MS, EASE_OUT, self._set_hover)

    def _on_leave(self, _event) -> None:
        self._hide_tooltip()
        self._pressed = False
        self.animator.animate(f"{self._key}-hover", self._hover, 0.0,
                              HOVER_OUT_MS, EASE_OUT, self._set_hover)
        if self._scale != 1.0:
            self.animator.animate(self._key, self._scale, 1.0,
                                  PRESS_OUT_MS, IOS_EASE, self._set_scale)

    def _on_press(self, event) -> None:
        self._hide_tooltip()
        if self._state != "normal" \
                or pointer_chord_event(event):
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
        # Pressing Ctrl/Alt/Meta before release chords the
        # press away, like a second button landing (v3.10.610).
        if was_pressed and inside and self._state == "normal" \
                and not pointer_chord_event(event) \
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
        # Frame memo (v3.8.5): every field the paint below reads
        # is in the signature, so an unchanged frame (repeat
        # Configure, _update_buttons on a grade, animator settle
        # ticks) skips the delete/recreate entirely, while any
        # real change — including a theme flip via the
        # generation — repaints exactly as before.
        sig = (w, h, self._scale, self._hover, self._state,
               self._text, self._font, self.fill, self.fg,
               self._icon, self._icon_size, self._icon_scale,
               self._icon_color, self._dot, self._badge,
               self._chevron, self._chip_color, self._align,
               self._radius, getattr(self, "_focused", False),
               THEME_GENERATION, UI_SCALE)
        if sig == self._drawn_sig:
            return
        self._drawn_sig = sig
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
            icon_cx = (ix + 30 * UI_SCALE if self._align == "left"
                       else w / 2 - text_w / 2 - 4
                       - self._icon_size / 2)
            if self._dot:
                icon_cx -= 7
            colour = COLORS["faint"] if disabled else \
                (self._icon_color or fg)
            if self._chip_color and not disabled:
                # iOS Settings squircle: saturated chip, white glyph.
                chip = 34.0 * UI_SCALE
                _round_rect(self, icon_cx - chip / 2, h / 2 - chip / 2,
                            chip, chip, 10 * UI_SCALE,
                            fill=self._chip_color, outline="")
                self.create_line(icon_cx - chip / 2 + 7 * UI_SCALE,
                                 h / 2 - chip / 2 + UI_SCALE,
                                 icon_cx + chip / 2 - 7 * UI_SCALE,
                                 h / 2 - chip / 2 + UI_SCALE,
                                 fill=lerp_color(self._chip_color,
                                                 "#ffffff", 0.35),
                                 width=1)
                colour = "#ffffff"
            # The glyph rides the press scale — one physical object.
            draw_icon(self, self._icon, icon_cx, h / 2, self._icon_size,
                      colour,
                      secondary=icon_secondary(
                          colour, self._chip_color or fill),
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
            tx = ix + (58 * UI_SCALE if self._icon
                       else 18 * UI_SCALE)
            # v3.10.7: text reserve + chevron scale with
            # UI_SCALE (was fixed 30/18px, so at high DPI the
            # label ran under the chevron / chevron sat tight
            # against the edge).
            self.create_text(tx, h / 2, text=self._text, fill=fg,
                             font=self._font, anchor="w",
                             width=max(40, w - tx - ix
                                       - 30 * UI_SCALE),
                             justify="left")
            if self._chevron:
                self.create_text(w - ix - 18 * UI_SCALE, h / 2,
                                 text="›",
                                 fill=COLORS["faint"],
                                 font=(FONT_SEMIBOLD,
                                       max(10, round(
                                           16 * UI_SCALE))))
        else:
            self.create_text(text_x, h / 2, text=self._text, fill=fg,
                             font=self._font)
        if getattr(self, "_focused", False) and not disabled:
            _round_rect(self, 1.5, 1.5, w - 3, h - 3,
                        min(self._radius, h / 2), fill="",
                        outline=focus_ring_color(),
                        width=focus_ring_w())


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
        self._hover_index = -1
        self._hover_t = 0.0
        super().__init__(master, width=scaled_px(width),
                         height=hit_height(self.HEIGHT),
                         bg=bg or COLORS["bg"], highlightthickness=0, bd=0,
                         cursor="hand2", takefocus=1)
        self.bind("<Configure>", self._on_resize)
        self.bind("<ButtonPress-1>", self._on_press)
        # Hover wash on the slot under the pointer (v3.8.3):
        # every other control answered the pointer, the
        # segmented track sat inert until the click landed.
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        self.bind("<Left>", lambda _e: self._step(-1)
                  if plain_key_event(_e) else None)
        self.bind("<Right>", lambda _e: self._step(1)
                  if plain_key_event(_e) else None)
        self.bind("<KP_Left>", lambda _e: self._step(-1)
                  if plain_key_event(_e) else None)
        self.bind("<KP_Right>", lambda _e: self._step(1)
                  if plain_key_event(_e) else None)
        # Space/Return must not fall through to the global
        # Show-answer shortcut while a segment has focus (v3.7.5):
        # the control is adjusted with Left/Right or a tap only.
        # The repeat guard registers the press first (v3.8.3),
        # so holding Space here can never reveal on auto-repeat
        # after focus moves mid-hold.
        attach_repeat_guard(self, ("<space>", "<Return>",
                                   "<KP_Enter>"))
        self.bind("<space>", lambda _e: "break")
        self.bind("<Return>", lambda _e: "break")
        self.bind("<KP_Enter>", lambda _e: "break")

    def _set_focus(self, focused: bool) -> None:
        self._focused = focused
        self._draw()

    def _on_motion(self, event) -> None:
        index = -1
        for slot, (x, w) in enumerate(segment_rects(
                self.winfo_width(), len(self.options))):
            if x <= event.x <= x + w:
                index = slot
                break
        if index != self._hover_index:
            self._hover_index = index
            self._draw()
        if index >= 0 and self._hover_t < 1.0:
            self.animator.animate(
                f"{self._key}-hover", self._hover_t, 1.0,
                HOVER_IN_MS, EASE_OUT, self._set_hover_t)

    def _on_leave(self, _event) -> None:
        self.animator.animate(
            f"{self._key}-hover", self._hover_t, 0.0,
            HOVER_OUT_MS, EASE_OUT, self._set_hover_t)

    def _set_hover_t(self, value: float) -> None:
        self._hover_t = value
        self._draw()

    def _step(self, delta: int):
        # Clamp at both ends — Left on the first segment and
        # Right on the last stay put instead of wrapping around.
        if self.options:
            index = int(clamp(self.selected + delta, 0,
                              len(self.options) - 1))
            if index != self.selected:
                self.select(index)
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
        if pointer_chord_event(event):
            return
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
        # Hover wash under the pointer slot, below the pill so
        # the selected segment keeps its white face (v3.8.3).
        hover_t = getattr(self, "_hover_t", 0.0)
        hover_index = getattr(self, "_hover_index", -1)
        rects_all = segment_rects(w, len(self.options))
        if hover_t > 0.01 and 0 <= hover_index < len(rects_all):
            hx, hw = rects_all[hover_index]
            _round_rect(
                self, hx, 3, hw, h - 6,
                concentric_radius(RADIUS["control"], 3),
                fill=lerp_color(COLORS["track"], COLORS["pill"],
                                0.45 * hover_t),
                outline="")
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
            # Segment labels stay at the micro size: six mode
            # slots share one row, icon + label must fit the slot.
            font = (family, TYPE_SCALE["micro"],
                    "bold" if proximity > 0.6 and family == FONT_CJK
                    else "normal")
            text_x = centre
            if icon:
                # Glyph + label as one optically centred unit; the
                # glyph brightens and settles as the pill arrives.
                text_w = _text_width(self, label, font)
                draw_icon(self, icon,
                          centre - text_w / 2 - scaled_px(14), h / 2,
                          18 * UI_SCALE, colour,
                          secondary=icon_secondary(
                              colour, COLORS["pill"]
                              if proximity > 0.5 else COLORS["track"]),
                          scale=0.94 + 0.06 * proximity)
                text_x = centre + scaled_px(14)
            self.create_text(text_x, h / 2, text=label, fill=colour,
                             font=font)
        if getattr(self, "_focused", False):
            _round_rect(self, 1.5, 1.5, w - 3, h - 3,
                        RADIUS["control"], fill="",
                        outline=focus_ring_color(),
                        width=focus_ring_w())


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
        self._press_value: Optional[bool] = None
        self._dragged = False
        self._syncing = False
        self._trace_id = None
        self._key = f"sw-{id(self)}"
        self._focused = False
        self._hover_t = 0.0
        self._fit_dirty = False
        self.TRACK_W = type(self).TRACK_W * UI_SCALE
        self.TRACK_H = type(self).TRACK_H * UI_SCALE
        self.THUMB_D = type(self).THUMB_D * UI_SCALE
        super().__init__(master, height=hit_height(self.HEIGHT),
                         bg=bg or COLORS["bg"],
                         highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self._fit_width()
        self.bind("<Configure>", lambda _e: self._draw())
        # Hover answers like every other control (v3.8.3).
        self.bind("<Enter>", lambda _e: self._animate_hover(1.0))
        self.bind("<Leave>", lambda _e: self._animate_hover(0.0))
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<ButtonPress-3>", self._on_chord_cancel)
        self.bind("<ButtonPress-2>", self._on_chord_cancel)
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        self.bind("<space>", self._on_toggle_key)
        self.bind("<Return>", self._on_toggle_key)
        self.bind("<KP_Enter>", self._on_toggle_key)
        # Left/Right set the switch instead of leaking to the
        # global next-card / scope shortcuts (v3.7.9).
        self.bind("<Left>", lambda _e: self._set_key(False)
                  if plain_key_event(_e) else None)
        self.bind("<Right>", lambda _e: self._set_key(True)
                  if plain_key_event(_e) else None)
        self.bind("<KP_Left>", lambda _e: self._set_key(False)
                  if plain_key_event(_e) else None)
        self.bind("<KP_Right>", lambda _e: self._set_key(True)
                  if plain_key_event(_e) else None)
        self.bind("<Map>", lambda _e: self._fit_width()
                  if getattr(self, "_fit_dirty", False) else None)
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

    def _animate_hover(self, target: float) -> None:
        self.animator.animate(
            f"{self._key}-hover", self._hover_t, target,
            HOVER_IN_MS if target else HOVER_OUT_MS,
            EASE_OUT, self._set_hover_t)

    def _set_hover_t(self, value: float) -> None:
        self._hover_t = value
        self._draw()

    def _commit(self, new_value: bool,
                old_value: Optional[bool] = None) -> bool:
        """Apply a user toggle; command fires only on real change.

        Dragging the thumb back to its original side (or any
        release landing on the current value) must not re-run the
        command — e.g. restarting a session for a no-op shuffle
        toggle.  Returns whether the value changed.
        """
        old = self.get() if old_value is None else old_value
        self.set(bool(new_value))
        changed = bool(new_value) != bool(old)
        if changed and self.command is not None:
            self.command()
        return changed

    def _on_chord_cancel(self, _event) -> None:
        if self._press_x is None:
            return
        self._press_x = None
        self.animator.animate(f"{self._key}-stretch",
                              self._stretch, 0.0,
                              PRESS_OUT_MS, IOS_EASE,
                              self._set_stretch)
        self.set(getattr(self, "_press_value", self.get()))

    def _on_toggle_key(self, event):
        # Holding Space toggles once, never flip-flops on
        # auto-repeat (v3.8.3, mobile repeat rule).
        if not plain_key_event(event):
            return None
        if KEY_REPEAT_GUARD.press(
                getattr(event, "keysym", "") or ""):
            return "break"
        self._commit(not self.get())
        return "break"

    def _set_key(self, value: bool):
        self._commit(value)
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
        if self._text and _ancestor_hidden(self):
            self._fit_dirty = True
            label_w = estimate_text_width(self._text,
                                          self._label_font())
        else:
            self._fit_dirty = False
            label_w = _text_width(self, self._text,
                                  self._label_font()) \
                if self._text else 0
        self._label_w = label_w
        badge_w = scaled_px(ICON_BADGE_SIZE + 10) if self._icon else 0
        super().configure(
            width=int(badge_w + label_w + scaled_px(12)
                      + self.TRACK_W))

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
        if pointer_chord_event(event):
            return
        self._press_x = event.x
        # Value before the drag moves _t (get() reads _t when no
        # variable is bound), so release can tell a no-op drag.
        self._press_value = self.get()
        self._dragged = False
        self.animator.cancel(self._key)
        self.animator.animate(f"{self._key}-stretch", self._stretch, 1.0,
                              160, EASE_OUT, self._set_stretch)

    def _on_drag(self, event) -> None:
        if pointer_chord_event(event):
            # Chord mid-drag cancels home, never toggles.
            self._on_chord_cancel(event)
            return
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
        if not was_pressed or not inside \
                or pointer_chord_event(event):
            # Released outside: cancel, thumb returns to the
            # variable's value, command never fires.
            self.set(getattr(self, "_press_value", self.get()))
            return
        old_value = getattr(self, "_press_value", self.get())
        new_value = (self._t > 0.5) if self._dragged \
            else not old_value
        self._commit(new_value, old_value=old_value)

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
            badge_d = ICON_BADGE_SIZE * UI_SCALE
            by = (h - badge_d) / 2.0
            _round_rect(self, 0.5, by + 0.5, badge_d - 1,
                        badge_d - 1,
                        icon_badge_radius() * UI_SCALE,
                        fill=badge_fill, outline=COLORS["hairline"],
                        width=HAIRLINE_W * UI_SCALE)
            r = icon_badge_radius() * UI_SCALE
            self.create_line(r * 0.7, by + 1, badge_d - r * 0.7,
                             by + 1, fill=COLORS["specular"], width=1)
            colour = lerp_color(COLORS["muted"], COLORS["accent"], t)
            draw_icon(self, self._icon, badge_d / 2, h / 2,
                      20 * UI_SCALE,
                      colour,
                      secondary=icon_secondary(colour, badge_fill),
                      scale=1.0 + 0.07 * self._stretch)
            label_x = badge_d + scaled_px(10)
        hover_t = getattr(self, "_hover_t", 0.0)
        if self._text:
            self.create_text(
                label_x, h / 2, text=self._text, anchor="w",
                fill=lerp_color(COLORS["muted"], COLORS["fg"],
                                0.55 * hover_t),
                font=self._label_font())
        tx = self._track_x()
        ty = (h - self.TRACK_H) / 2.0
        track = lerp_color(COLORS["track"], COLORS["accent"], clamp(self._t))
        if hover_t > 0.01:
            # Off track deepens toward faint, on track lifts
            # toward the field — same hover direction as the
            # buttons' fill shift (v3.8.3).
            track = lerp_color(
                track,
                COLORS["faint"] if clamp(self._t) < 0.5
                else COLORS["bg"],
                0.16 * hover_t)
        _round_rect(self, tx, ty, self.TRACK_W, self.TRACK_H,
                    self.TRACK_H / 2, fill=track, outline="")
        thumb_x, thumb_w = toggle_thumb(
            clamp(self._t), self.TRACK_W, self.THUMB_D,
            2.0 * UI_SCALE, self._stretch)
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
                        fill="", outline=focus_ring_color(),
                        width=focus_ring_w())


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
        # The shared soft shadow + hairline (v3.7.8); the shell
        # stops 8px short of the bottom so the shadow breathes.
        draw_soft_shadow(canvas, 1, 1, w - 2, h - 8, self._radius,
                         bg=canvas.cget("bg"))
        _round_rect(canvas, 1, 1, w - 2, h - 8, self._radius,
                    fill=self._fill, outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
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
        self._hovered = False
        super().__init__(master, height=hit_height(height),
                         bg=bg or COLORS["panel"],
                         highlightthickness=0, bd=0)
        self.entry = tk.Entry(
            self, font=font or (FONT_CJK, 14), bg=self._fill,
            fg=COLORS["fg"], insertbackground=COLORS["fg"],
            **selection_colors(),
            relief="flat", highlightthickness=0, bd=0)
        # v3.10.455: holding Enter in a field auto-repeats
        # Return; one press submits once (typed answer,
        # save fields), like the phone and the custom
        # controls.  Fresh presses fall through unchanged.
        attach_repeat_guard(self.entry,
                            ("<Return>", "<KP_Enter>"))
        self.entry.bind("<FocusIn>", self._on_focus)
        self.entry.bind("<FocusOut>", self._on_blur)
        self.bind("<Configure>", self._layout)
        self.bind("<ButtonPress-1>", lambda _e: self.entry.focus_set())
        # Hover ring (v3.8.3): the field answered only focus
        # before, while buttons around it answered the pointer.
        # Shell and inner entry both report; a Leave that lands
        # still inside the shell is just crossing between them.
        self.bind("<Enter>", self._on_hover_enter)
        self.bind("<Leave>", self._on_hover_leave)
        self.entry.bind("<Enter>", self._on_hover_enter)
        self.entry.bind("<Leave>",
                        lambda e: self._on_hover_leave(e, 16, 4))

    def _shell_fill(self) -> str:
        if self._hovered and not self._focused:
            return lerp_color(self._fill, COLORS["badge"], 0.35)
        return self._fill

    def _layout(self, _event=None) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 4 or h <= 4:
            return
        tk.Canvas.delete(self, "all")  # .delete is the entry API below
        if self._focused:
            outline, width = focus_ring_color(), focus_ring_w()
        elif self._hovered:
            outline = lerp_color(COLORS["hairline"],
                                 focus_ring_color(), 0.45)
            width = 1.2
        else:
            outline, width = COLORS["hairline"], 1.0
        _round_rect(self, 1, 1, w - 2, h - 2, self._radius,
                    fill=self._shell_fill(), outline=outline,
                    width=width)
        try:
            self.entry.configure(bg=self._shell_fill())
        except Exception:
            pass
        self.entry.place(x=16, y=4, width=max(10, w - 32),
                         height=max(10, h - 8))

    def _on_hover_enter(self, _event) -> None:
        if not self._hovered:
            self._hovered = True
            self._layout()

    def _on_hover_leave(self, event, dx: int = 0,
                        dy: int = 0) -> None:
        x = getattr(event, "x", -1) + dx
        y = getattr(event, "y", -1) + dy
        if 0 <= x <= self.winfo_width() \
                and 0 <= y <= self.winfo_height():
            return  # crossed shell <-> entry, still hovering
        if self._hovered:
            self._hovered = False
            self._layout()

    def _on_focus(self, _event) -> None:
        self._focused = True
        self._layout()

    def _on_blur(self, _event) -> None:
        self._focused = False
        self._layout()

    def set_enabled(self, enabled: bool) -> None:
        # v3.10.391: FSRS-only fields grey out under SM-2
        # (mobile parity) instead of silently doing nothing.
        self.entry.configure(
            state="normal" if enabled else "disabled",
            fg=COLORS["fg"] if enabled else COLORS["muted"],
            disabledbackground=self._fill,
            disabledforeground=COLORS["muted"])

    # -- delegated entry API -------------------------------------------
    def get(self) -> str:
        return self.entry.get()

    def delete(self, first, last=None) -> None:
        self.entry.delete(first, last)

    def insert(self, index, text) -> None:
        self.entry.insert(index, text)

    def focus_set(self) -> None:  # type: ignore[override]
        # Same pending-focus loss as AnimatedButton: a sheet
        # opener focusing its entry before mapping must win over
        # the sheet grab scheduled at registration (v3.7.9).
        if self.entry.winfo_ismapped():
            self.entry.focus_set()
        else:
            entry = self.entry
            entry.after_idle(lambda: entry.winfo_exists()
                             and entry.focus_set())

    # Keyboard sequences belong to the inner Entry, not the shell
    # canvas: binding <Down>/<KP_Enter>/<Prior> on the shell used
    # to silently never fire while typing (v3.7.9 search flow).
    _ENTRY_SEQUENCES = (
        "<Key", "<Return", "<KP_", "<Escape", "<Focus", "<Up>",
        "<Down>", "<Left>", "<Right>", "<Prior>", "<Next>",
        "<Home>", "<End>", "<Tab>", "<space>", "<BackSpace>",
        "<Delete>", "<Control-", "<Alt-", "<Shift-")

    def bind(self, sequence=None, func=None, add=None):  # type: ignore[override]
        if sequence and sequence.startswith(self._ENTRY_SEQUENCES):
            result = self.entry.bind(sequence, func, add)
            if sequence == "<Return>":
                # Numpad Enter is Enter everywhere a field submits.
                self.entry.bind("<KP_Enter>", func, add)
            return result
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
        # Row geometry in device px (logical tokens x DPI
        # scale): at 150% a 48px row under 12pt text that Tk
        # already enlarged would clip its own label.
        self._row_h = MENU_ROW_H * UI_SCALE
        self._pad = MENU_PAD * UI_SCALE
        self._shadow = MENU_SHADOW * UI_SCALE
        # Measure: badge + label + shortcut + breathing room.
        width = scaled_px(252)
        for label, _icon, shortcut, _cmd in self.items:
            font = app._ui_font(label, 12)
            need = scaled_px(76) + _text_width(app, label, font)
            if shortcut:
                need += scaled_px(22) + _text_width(
                    app, shortcut, (FONT_MEDIUM, 11))
            width = max(width, int(need) + scaled_px(24))
        app.update_idletasks()
        # Clamp to the window: long menus scroll row-by-row inside
        # a shell that never exceeds the window height.
        max_content_h = min(
            scaled_px(528), max(scaled_px(72), app.winfo_height()
                     - 2 * int(self._shadow) - scaled_px(16)))
        full_h = int(2 * self._pad + len(self.items) * self._row_h
                     + scaled_px(9) * len(self.separator_after))
        if not self.items:
            full_h = scaled_px(64)
        if full_h > max_content_h:
            visible = max(1, int((max_content_h - 2 * self._pad)
                                 // self._row_h))
            self._visible_rows = visible
            self._content_h = int(2 * self._pad
                                  + visible * self._row_h)
        else:
            self._visible_rows = max(1, len(self.items))
            self._content_h = full_h
        # Keep the selected/hover row visible from the start.
        if self.hover >= self._visible_rows:
            self._scroll = self.hover - self._visible_rows + 1
        self._content_w = min(
            width, max(scaled_px(200), app.winfo_width()
                       - 2 * int(self._shadow) - scaled_px(16)))
        margin = int(self._shadow)
        self._margin = margin
        total_w = self._content_w + 2 * margin
        total_h = self._content_h + 2 * margin
        # Position inside the main window, under the anchor
        # button — flipping above it when the bottom of the
        # window leaves no room (v3.8.3, popover_origin).
        self._anchor = anchor
        self._app_size = (app.winfo_width(), app.winfo_height())
        x, y = popover_origin(
            anchor.winfo_rootx() - app.winfo_rootx(),
            anchor.winfo_rooty() - app.winfo_rooty(),
            anchor.winfo_width(), anchor.winfo_height(),
            total_w, total_h, app.winfo_width(),
            app.winfo_height(), margin)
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
        self.bind("<Escape>", lambda _e: self.close() or "break"
                  if close_key_event(_e) else None)
        self.bind("<Up>", lambda _e: self._move(-1) or "break"
                  if plain_key_event(_e) else None)
        self.bind("<Down>", lambda _e: self._move(1) or "break"
                  if plain_key_event(_e) else None)
        self.bind("<KP_Up>", lambda _e: self._move(-1) or "break"
                  if plain_key_event(_e) else None)
        self.bind("<KP_Down>", lambda _e: self._move(1) or "break"
                  if plain_key_event(_e) else None)
        self.bind("<Return>", self._choose_key)
        self.bind("<KP_Enter>", self._choose_key)
        self.bind("<space>", self._choose_key)
        # Menu keyboard parity (v3.8.3): Home/End jump to the
        # ends, PageUp/PageDown move a visible page, like the
        # search listbox — long More/tag menus were Up/Down
        # only, one row per press.
        self.bind("<Home>",
                  lambda _e: self.set_hover(0) or "break"
                  if plain_key_event(_e) else None)
        self.bind("<End>",
                  lambda _e: self.set_hover(
                      len(self.items) - 1) or "break"
                  if plain_key_event(_e) else None)
        self.bind("<Next>", lambda _e: self._page(1)
                  if plain_key_event(_e) else None)
        self.bind("<Prior>", lambda _e: self._page(-1)
                  if plain_key_event(_e) else None)
        self.bind("<KP_Home>",
                  lambda _e: self.set_hover(0) or "break"
                  if plain_key_event(_e) else None)
        self.bind("<KP_End>",
                  lambda _e: self.set_hover(
                      len(self.items) - 1) or "break"
                  if plain_key_event(_e) else None)
        self.bind("<KP_Next>", lambda _e: self._page(1)
                  if plain_key_event(_e) else None)
        self.bind("<KP_Prior>", lambda _e: self._page(-1)
                  if plain_key_event(_e) else None)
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
            # master=: a PhotoImage belongs to one interpreter;
            # the default root may be a dead/relaunched one.
            return ImageTk.PhotoImage(image, master=app)
        except Exception:  # backdrop is cosmetic; never crash a menu
            return None

    def _on_app_resize(self, event) -> None:
        if event.widget is not self.app or self._closed:
            return
        # A window *move* keeps the popover: it is a child of
        # the window, so it already follows its anchor exactly
        # — closing on every Configure made dragging the
        # window dismiss the menu (v3.8.3).  A real resize
        # relayouts what is beneath (backdrop + anchor move),
        # so the menu closes cleanly instead of drifting.
        if (event.width, event.height) != self._app_size:
            self.close()
            return
        anchor = getattr(self, "_anchor", None)
        try:
            if anchor is None or not anchor.winfo_exists() \
                    or not anchor.winfo_ismapped():
                self.close()
        except Exception:
            self.close()

    def _choose_key(self, event):
        # Holding Space/Enter chooses once; the repeats must
        # not land on the window behind and reveal (v3.8.3).
        if not plain_key_event(event):
            return None
        if KEY_REPEAT_GUARD.press(
                getattr(event, "keysym", "") or ""):
            return "break"
        self._choose(self.hover)
        return "break"

    def _page(self, delta: int):
        if self.items:
            step = max(1, self._visible_rows - 1)
            self.set_hover(int(clamp(
                self.hover + delta * step, 0,
                len(self.items) - 1)))
        return "break"

    def _on_key(self, event):
        # Specific Up/Down/Return/Escape bindings win over this
        # generic one in Tk; everything plain is swallowed here.
        # App-level combos still reach the global handler, which
        # dismisses the menu first: Ctrl combos always did, but
        # Shift+T/L and ? were swallowed by this break, so the
        # theme/language/shortcut actions the global handler
        # promises over a live popover never fired (v3.8.3).
        mods = shortcut_modifiers(getattr(event, "state", 0))
        if mods["ctrl"] or mods["meta"]:
            return None
        key = normalize_shortcut_key(
            getattr(event, "keysym", "") or "",
            getattr(event, "char", "") or "")
        if desktop_shortcut_action(key, **mods) in (
                "shortcuts", "theme", "language"):
            return None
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
        y = self._pad
        end = min(len(self.items),
                  self._scroll + self._visible_rows)
        for index in range(self._scroll, end):
            rects.append((index,
                          ox + self._pad * scale,
                          oy + y * scale,
                          (self._content_w - 2 * self._pad) * scale,
                          self._row_h * scale))
            y += self._row_h
            if index in self.separator_after and index + 1 < end:
                y += scaled_px(9)
        return rects

    def _set_progress(self, value: float) -> None:
        self._progress = clamp(value, 0.0, 1.08)
        if not self._closed:
            self._draw()

    def _draw_row(self, index, rx, ry, rw, rh, scale) -> None:
        """One menu row, tagged ``row-<index>`` (v3.9.5) so a
        hover change repaints only the two affected rows
        instead of deleting and redrawing the whole popover
        (backdrop, shadow, every row) per mouse move."""
        canvas = self.canvas
        tag = f"row-{index}"
        label, icon, shortcut, _cmd = self.items[index]
        cy = ry + rh / 2.0
        if index == self.hover:
            _round_rect(canvas, rx, ry + 2 * scale, rw,
                        rh - 4 * scale,
                        menu_row_radius() * UI_SCALE * scale,
                        fill=COLORS["track"], outline="", tags=tag)
        # Icon badge, concentric micro-container.
        badge = ICON_BADGE_SIZE * UI_SCALE * scale
        bx = rx + scaled_px(10) * scale
        by = cy - badge / 2.0
        _round_rect(canvas, bx, by, badge, badge,
                    icon_badge_radius() * UI_SCALE * scale,
                    fill=COLORS["panel"] if index == self.hover
                    else COLORS["badge"],
                    outline=COLORS["hairline"], tags=tag)
        draw_icon(canvas, icon, bx + badge / 2.0, cy,
                  18 * UI_SCALE * scale, COLORS["fg"],
                  secondary=icon_secondary(COLORS["fg"],
                                           COLORS["panel"]),
                  tags=tag)
        font = self.app._ui_font(label, max(9, round(12 * scale)),
                                 semibold=index == 0)
        canvas.create_text(bx + badge + scaled_px(12) * scale, cy,
                           text=label, anchor="w",
                           fill=COLORS["fg"], font=font, tags=tag)
        if index == self.selected:
            draw_icon(canvas, "checkmark",
                      rx + rw - scaled_px(20) * scale, cy,
                      16 * UI_SCALE * scale, COLORS["fg"], tags=tag)
        elif shortcut:
            canvas.create_text(rx + rw - scaled_px(14) * scale, cy,
                               text=shortcut, anchor="e",
                               fill=COLORS["faint"],
                               font=(FONT_MEDIUM,
                                     max(9, round(11 * scale))),
                               tags=tag)
        if index in self.separator_after:
            sy = ry + rh + 4.5 * scale
            canvas.create_line(rx + 12 * scale, sy,
                               rx + rw - 12 * scale, sy,
                               fill=COLORS["hairline"], width=1,
                               tags=tag)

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
        radius = RADIUS["menu"] * UI_SCALE * scale
        # The shared soft shadow inside the transparent margin.
        draw_soft_shadow(canvas, x, y, w, h, radius, scale=scale)
        # Frosted white shell + hairline + specular top edge.
        _round_rect(canvas, x, y, w, h, radius,
                    fill=COLORS["panel"], outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
        canvas.create_line(x + radius * 0.8, y + 1.5,
                           x + w - radius * 0.8, y + 1.5,
                           fill=COLORS["specular"], width=1)
        for index, rx, ry, rw, rh in self._row_rects(scale):
            self._draw_row(index, rx, ry, rw, rh, scale)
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
        """Move the highlight (mouse, keyboard, and smoke tests).

        Guard (v3.9.2): closed popovers and no-change motion
        must not redraw — Motion fires per pixel.  A real
        change repaints only the old and new rows (v3.9.5);
        scrolling or a mid-entrance scale still redraws all.
        """
        if self._closed or index == self.hover:
            return
        if 0 <= index < len(self.items):
            previous = self.hover
            scroll_before = self._scroll
            self.hover = index
            self._ensure_visible(index)
            scale = 0.92 + 0.08 * clamp(self._progress)
            if (self._scroll != scroll_before
                    or self._progress < 0.999):
                self._draw()
                return
            rects = {i: (rx, ry, rw, rh) for i, rx, ry, rw, rh
                     in self._row_rects(scale)}
            for changed in (previous, index):
                if changed in rects:
                    self.canvas.delete(f"row-{changed}")
                    self._draw_row(changed, *rects[changed], scale)

    def _move(self, delta: int) -> None:
        if not self.items:
            return
        self.set_hover((self.hover + delta) % len(self.items))

    def _on_motion(self, event) -> None:
        index = self._index_at(event)
        if index >= 0:
            self.set_hover(index)

    def _on_press(self, event) -> None:
        if pointer_chord_event(event):
            return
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
        super().__init__(master, width=scaled_px(width),
                         height=hit_height(height),
                         bg=bg or COLORS["panel"],
                         highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self.bind("<Configure>", lambda _e: self._draw())
        # Hover fades on the shared tempo instead of snapping
        # (v3.8.3); _set_hover stays the animator callback.
        self.bind("<Enter>", lambda _e: self._animate_hover(1.0))
        self.bind("<Leave>", lambda _e: self._animate_hover(0.0))
        self.bind("<ButtonPress-1>",
                  lambda _e: None if pointer_chord_event(_e)
                  else self._open())
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        attach_repeat_guard(self, ("<space>", "<Return>",
                                   "<KP_Enter>", "<Down>",
                                   "<KP_Down>"))
        self.bind("<Return>", lambda _e: self._open() or "break"
                  if plain_key_event(_e) else None)
        self.bind("<KP_Enter>", lambda _e: self._open() or "break"
                  if plain_key_event(_e) else None)
        self.bind("<space>", lambda _e: self._open() or "break"
                  if plain_key_event(_e) else None)
        self.bind("<Down>", lambda _e: self._open() or "break"
                  if plain_key_event(_e) else None)
        self.bind("<KP_Down>", lambda _e: self._open() or "break"
                  if plain_key_event(_e) else None)
        # Left/Right step the value instead of leaking to the
        # global next-card shortcut while adjusting (v3.7.9).
        self.bind("<Left>", lambda _e: self._step(-1)
                  if plain_key_event(_e) else None)
        self.bind("<Right>", lambda _e: self._step(1)
                  if plain_key_event(_e) else None)
        self.bind("<KP_Left>", lambda _e: self._step(-1)
                  if plain_key_event(_e) else None)
        self.bind("<KP_Right>", lambda _e: self._step(1)
                  if plain_key_event(_e) else None)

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

    def _animate_hover(self, target: float) -> None:
        self.app.animator.animate(
            f"{self._key}-hover", self._hover, target,
            HOVER_IN_MS if target else HOVER_OUT_MS,
            EASE_OUT, self._set_hover)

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

    def _step(self, delta: int):
        if self._values:
            index = int(clamp(self._current + delta, 0,
                              len(self._values) - 1))
            if index != self._current:
                self._pick(index)
        return "break"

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
        self.create_text(scaled_px(18), h / 2, text=text, anchor="w",
                         fill=COLORS["fg"],
                         font=self.app._ui_font(text, 11))
        # Chevron, round caps, quiet grey.
        cx, cy = w - scaled_px(22), h / 2
        self.create_line(cx - 5, cy - 2.5, cx, cy + 3, cx + 5, cy - 2.5,
                         fill=COLORS["faint"], width=1.75,
                         capstyle="round", joinstyle="round")
        if getattr(self, "_focused", False):
            _round_rect(self, 1.5, 1.5, w - 3, h - 3, h / 2.0 - 1,
                        fill="", outline=focus_ring_color(),
                        width=focus_ring_w())



# Startup phase timings (ms) from the most recent app creation:
# fonts / build / language / restore / total.  Measured every
# launch (five perf_counter calls) so startup regressions are
# visible in tests and diagnostics instead of guessed (v3.7.9).
STARTUP_PHASES = ("fonts", "build", "language", "restore", "total")
LAST_STARTUP_TIMINGS: dict = {}


class FlashdrillApp(tk.Tk if tk is not None else object):  # type: ignore[misc]
    """Main window. All logic delegates to AppState/SessionController."""

    def __init__(self, state: Optional[AppState] = None,
                 settings_file: Optional[Path] = None,
                 language: str = "zh") -> None:
        if tk is None:  # pragma: no cover
            raise RuntimeError("tkinter is not available on this system")
        _startup_t0 = time.perf_counter()
        self._startup_timings: dict = {}
        # Private font registration must precede root creation so
        # fontconfig/GDI resolve Playfair + Inter from the first frame.
        # Once per process after the first success (v3.7.9).
        register_bundled_fonts()
        self._startup_timings["fonts"] = (
            time.perf_counter() - _startup_t0) * 1000.0
        # DPI awareness must be declared before the first
        # window exists or Windows bitmap-stretches the app
        # at 125%/150% (v3.8.4).
        enable_dpi_awareness()
        super().__init__()
        try:
            tk_scaling = float(self.tk.call("tk", "scaling"))
        except Exception:
            tk_scaling = None
        self._dpi_scale = set_ui_scale(dpi_scale(tk_scaling))
        self.state = state or AppState()
        self.settings_file = settings_file or settings_path()
        self.settings = load_settings(self.settings_file)
        import copy as _copy
        self._settings_base = _copy.deepcopy(self.settings)
        self.language = self.settings.get("language", language)
        if not isinstance(self.language, str) \
                or self.language not in STRINGS:
            self.language = "zh"
        # Effective reduced motion: env override, else the
        # in-app switch OR the OS setting (v3.8.4) — a user
        # who reduced motion system-wide gets instant cuts
        # from the first frame, switch or no switch.
        self._reduce_motion_setting = bool(
            self.settings.get("reduce_motion", False))
        self._reduce_motion_system = system_reduce_motion()
        self._reduce_motion_env = os.environ.get(
            "CARDMARK_REDUCE_MOTION")
        self._reduce_motion = resolve_reduce_motion(
            self._reduce_motion_setting, self._reduce_motion_env,
            self._reduce_motion_system)
        _theme_mem = clean_theme_memory(self.settings)
        self.theme_light = _theme_mem["theme_light"]
        self.theme_dark = _theme_mem["theme_dark"]
        self.theme = apply_theme(_theme_mem["theme"])
        self.daily_goal = flashdrill.clean_daily_goal(
            self.settings.get("daily_goal",
                              flashdrill.DEFAULT_DAILY_GOAL))
        self.scheduler_algorithm = \
            flashdrill.clean_scheduler_algorithm(
                self.settings.get("scheduler_algorithm"))
        self.fsrs_retention = flashdrill.clean_retention(
            self.settings.get("fsrs_retention"))
        self.fsrs_scale = flashdrill.clean_fsrs_scale(
            self.settings.get("fsrs_scale"))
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
        # Interruptible card transition (v3.7.6): the phase +
        # pending render let a rapid next/reveal redirect the
        # running motion instead of cancelling + resetting it.
        self._card_phase: Optional[str] = None
        self._card_pending_render = None
        # v3.8.2: content-driven card type sizes, the layout
        # signature that lets an unchanged frame skip the
        # canvas redraw, and the frame-coalesced resize settle.
        self._content_qsize = TYPE_SCALE["card_question"]
        self._content_asize = TYPE_SCALE["card_answer"]
        self._card_qsize = None
        self._card_asize = None
        self._card_padx = None
        self._layout_signature = None
        self._resize_after = None
        self._window_size = None
        self._morph_tokens: dict = {}
        self._answer_scroll_token = 0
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
        self._mc_pending = None
        self.exam: Optional[flashdrill.ExamSession] = None
        self._exam_after = None
        self._decks_dialog = None
        self._exam_dialog = None
        self._exam_entries: dict = {}
        self._exam_hint = None
        self._exam_start_btn = None
        self._exam_cancel_btn = None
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
        self._more_buttons: list = []
        self._more_group_labels: list = []
        self._more_close_btn = None
        self._more_canvas = None
        # v3.7.5 modal sheet stack: top sheet grabs input, Esc
        # closes only the top, language/theme sync or reopen it.
        self._sheet_stack: list = []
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
        self._toast_text = ""
        self._toast_kind = "info"
        # v3.8.3 toast queue: waiting (text, kind) pills, when
        # the current pill landed, and its stable geometry so
        # a burst never jumps width/position mid-queue.
        self._toast_queue: list = []
        self._toast_shown_at = 0.0
        self._toast_width = 0
        self._toast_y = None
        self._dashboard_hover = None
        self._notice_dialog = None
        self._dashboard_h = scaled_px(240)
        self._relayouting = False
        # v3.7.6 debounced persistence: stats + session-resume
        # writes coalesce for 500 ms so grading a large deck
        # never pays a full JSON serialise + fsync per grade;
        # close/destroy/theme-rebuild flush synchronously.
        self._stats_save_after = None
        self._stats_dirty = False
        self._settings_save_after = None
        self._settings_dirty = False
        self._save_fail_warned = False
        self._dashboard_after = None
        self._dashboard_after_kind = None
        self._dashboard_cold_since = None
        self._ui_rebuilding = False
        self._destroying = False
        self.state.deferred_save = self._schedule_stats_save

        _phase_t0 = time.perf_counter()
        self._build_ui()
        self._startup_timings["build"] = (
            time.perf_counter() - _phase_t0) * 1000.0
        # Ctrl+V pastes a clipboard image into a new card — but never
        # hijacks text paste inside entries (see _on_paste_key).
        self.bind_all("<Control-v>", self._on_paste_key)
        self.bind_all("<Control-V>", self._on_paste_key)
        _phase_t0 = time.perf_counter()
        self._apply_language()
        self._startup_timings["language"] = (
            time.perf_counter() - _phase_t0) * 1000.0
        _phase_t0 = time.perf_counter()
        self._restore_recent_or_examples()
        self._try_restore_session_resume()
        self._startup_timings["restore"] = (
            time.perf_counter() - _phase_t0) * 1000.0
        self._startup_timings["total"] = (
            time.perf_counter() - _startup_t0) * 1000.0
        LAST_STARTUP_TIMINGS.clear()
        LAST_STARTUP_TIMINGS.update(self._startup_timings)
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
        # Theme rebuild: pending debounced writes flush first so
        # no grade/resume is lost with the dying widgets.
        self._flush_pending_saves()
        if getattr(self, "_dashboard_after", None) is not None:
            try:
                super().after_cancel(self._dashboard_after)
            except Exception:
                pass
            self._dashboard_after = None
        self._dashboard_after_kind = None
        self._dashboard_cold_since = None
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
        # The toast widget dies in the rebuild; its queue must
        # not replay stale pills into the new theme (v3.8.3).
        self._toast_queue = []
        self._toast_text = ""
        self._toast_width = 0
        self._toast_y = None
        self._resize_after = None

    # -- debounced persistence (v3.7.6) --------------------------------
    SAVE_DEBOUNCE_MS = 500

    def _schedule_stats_save(self) -> None:
        """AppState.deferred_save hook: coalesce stats writes.

        v3.10.476: the FIRST schedule arms the timer and
        later grades only mark dirty — they never extend
        the deadline (the phone scheduler's rule).  Every
        grade used to cancel and re-arm the 500ms timer, so
        grading steadily faster than twice a second
        postponed the write indefinitely and a crash in a
        long burst lost the whole burst.
        """
        self._stats_dirty = True
        if self._stats_save_after is not None:
            return
        try:
            self._stats_save_after = super().after(
                self.SAVE_DEBOUNCE_MS, self._flush_stats_save)
        except Exception:
            # Root is going away: write now rather than lose it.
            self._stats_save_after = None
            self._flush_stats_save()

    def _warn_save_failed(self) -> None:
        # v3.10.422: warn once per failure episode (mobile
        # already did); a full disk used to flash the error
        # on every debounced grade.  Closing still warns
        # every time via _on_close.
        if getattr(self, "_save_fail_warned", False):
            return
        self._save_fail_warned = True
        try:
            self._flash_summary(self._t("save_failed"),
                                kind="error")
        except Exception:
            pass

    def _flush_stats_save(self) -> bool:
        if self._stats_save_after is not None:
            try:
                super().after_cancel(self._stats_save_after)
            except Exception:
                pass
            self._stats_save_after = None
        if not self._stats_dirty:
            return True
        try:
            self.state.flush_stats()
        except Exception:
            # Keep dirty so close/destroy retries; warn once here.
            try:
                self._warn_save_failed()
            except Exception:
                pass
            return False
        self._stats_dirty = False
        self._save_fail_warned = False
        return True

    def _schedule_settings_save(self) -> None:
        """Coalesce session-resume settings writes (per grade).

        v3.10.476: first deadline wins, like stats above —
        re-arming on every grade let a steady burst keep
        the resume record off disk indefinitely.
        """
        self._settings_dirty = True
        if self._settings_save_after is not None:
            return
        try:
            self._settings_save_after = super().after(
                self.SAVE_DEBOUNCE_MS, self._flush_settings_save)
        except Exception:
            self._settings_save_after = None
            self._flush_settings_save()

    def _flush_settings_save(self) -> bool:
        if self._settings_save_after is not None:
            try:
                super().after_cancel(self._settings_save_after)
            except Exception:
                pass
            self._settings_save_after = None
        if not self._settings_dirty:
            return True
        if self._save_settings_quiet(flash=False):
            self._settings_dirty = False
            return True
        return False

    def _flush_pending_saves(self) -> None:
        if getattr(self, "_stats_dirty", False):
            self._flush_stats_save()
        if getattr(self, "_settings_dirty", False):
            self._flush_settings_save()

    def destroy(self) -> None:  # type: ignore[override]
        if getattr(self, "_destroying", False):
            return
        self._destroying = True
        try:
            self._flush_pending_saves()
        finally:
            state = getattr(self, "state", None)
            if state is not None and \
                    getattr(state, "deferred_save", None) == \
                    getattr(self, "_schedule_stats_save", None):
                state.deferred_save = None
            super().destroy()

    def _save_settings_quiet(self, flash: bool = True) -> bool:
        try:
            written = save_settings(
                self.settings, self.settings_file,
                base=getattr(self, "_settings_base", None))
            import copy as _copy
            # Adopt the merged/cleaned value in place (dict
            # identity kept for holders) and base on it.
            self.settings.clear()
            self.settings.update(_copy.deepcopy(written))
            self._settings_base = _copy.deepcopy(written)
            # An immediate write also covers any pending resume.
            self._save_fail_warned = False
            if getattr(self, "_settings_dirty", False):
                self._settings_dirty = False
                if self._settings_save_after is not None:
                    try:
                        super().after_cancel(
                            self._settings_save_after)
                    except Exception:
                        pass
                    self._settings_save_after = None
            return True
        except Exception:
            # v3.10.25: stay dirty so close/flush retries.
            self._settings_dirty = True
            if flash:
                try:
                    self._warn_save_failed()
                except Exception:
                    pass
            return False

    def _save_stats_quiet(self) -> bool:
        """For learn/typed/test commits: the event is already
        consumed exactly once, so keep the in-memory record and
        warn instead of letting a retry double-grade.  The write
        itself is debounced (v3.7.6); a flush failure flashes
        save_failed and stays dirty for the close retry."""
        try:
            self.state.save_stats()  # schedules the debounced write
            return True
        except Exception:
            self._warn_save_failed()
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
        # Debounced (v3.7.6): called on every grade/next, and a
        # synchronous settings fsync per grade froze large decks.
        # Close/destroy/theme-rebuild flush it.
        self._schedule_settings_save()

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
                on_grade=lambda *_: self.state.save_stats(),
                scheduler_algorithm=self.scheduler_algorithm,
                fsrs_retention=self.fsrs_retention,
                fsrs_scale=self.fsrs_scale)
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
        global FONT_NUM, _FONT_FAMILIES_RESOLVED
        # Families cannot change between theme rebuilds; listing
        # every installed font per flip was pure overhead (v3.7.8).
        if not _FONT_FAMILIES_RESOLVED:
            try:
                import tkinter.font as tkfont
                available = tkfont.families(self)
                FONT = choose_font_family(FONT_STACK, available)
                FONT_MEDIUM = choose_font_family(
                    FONT_MEDIUM_STACK, available)
                FONT_SEMIBOLD = choose_font_family(
                    FONT_SEMIBOLD_STACK, available)
                FONT_DISPLAY = choose_font_family(
                    FONT_DISPLAY_STACK, available)
                FONT_CJK = choose_font_family(FONT_CJK_STACK, available)
                FONT_NUM = choose_font_family(FONT_NUM_STACK, available)
                _FONT_FAMILIES_RESOLVED = True
            except Exception:  # font listing is best-effort
                pass
        # Only the first build sizes the window: a theme flip must
        # not snap a resized/maximised window back to 1040x1000.
        screen_w = max(320, self.winfo_screenwidth())
        screen_h = max(320, self.winfo_screenheight() - 48)
        if not getattr(self, "_ui_built", False):
            self.geometry(
                f"{min(scaled_px(1040), screen_w)}x"
                f"{min(scaled_px(1000), screen_h)}")
            self._ui_built = True
        self.minsize(min(scaled_px(760), screen_w),
                     min(scaled_px(720), screen_h))
        self.configure(bg=COLORS["bg"])
        style = ttk.Style(self)
        try:
            if style.theme_use() != "clam":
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
            heading, text=letterspace("Flashcards"),
            style="Kicker.TLabel")
        self._kicker_label.pack(anchor="w")
        # All-caps wordmark, subtly tracked (Playfair's thin space is
        # only ~0.05 em) for the fashion-masthead voice.
        ttk.Label(heading, text=letterspace(WORDMARK),
                  style="Title.TLabel").pack(anchor="w", pady=(1, 0))
        self.lbl_status = ttk.Label(heading, style="Subtitle.TLabel")
        self.lbl_status.pack(anchor="w", pady=(2, 0))
        # Creation order is the Tab order: header controls come
        # first, left to right as drawn — theme, then language
        # (v3.7.7; packing side="right" in reverse keeps the
        # visual order identical).
        self.btn_theme = AnimatedButton(
            header, anim, command=self._toggle_theme, height=38,
            radius=RADIUS["pill"],
            icon=CONTROL_ICONS.get(f"theme_{self.theme}", "moon"))
        self.seg_language = SegmentedControl(
            header, anim, ["繁體中文", "English"],
            selected=0 if self.language == "zh" else 1,
            command=self._on_language, width=216)
        self.seg_language.pack(side="right", pady=(8, 0))
        self.btn_theme.pack(side="right", padx=(0, SPACE["item"]),
                            pady=(8, 0))
        # Quiet arch + sparkle motif echoing the reference artwork:
        # one thin arch outline and a single four-point star, drawn in
        # the same monochrome line language as the icon system.
        # Same 38 px height and top offset as the theme/language
        # controls beside it (v3.8.0 screenshot audit: at 56 px it
        # read as a stray clipped pill between the two controls).
        deco = tk.Canvas(header, width=44, height=38, bg=COLORS["bg"],
                         highlightthickness=0, bd=0, takefocus=0)
        self._header_deco = deco
        deco.pack(side="right", padx=(0, 18), pady=(8, 0))
        # The all-caps wordmark is wide: on narrow windows the arch
        # motif yields (hidden below 900 px) instead of being crowded
        # by the masthead; it returns when there is room again.
        self.bind("<Configure>", self._on_window_resize)
        deco.create_arc(10, 3, 38, 31, start=0, extent=180,
                        style="arc", outline=COLORS["faint"], width=1.25)
        deco.create_line(10, 17, 10, 35, fill=COLORS["faint"], width=1.25)
        deco.create_line(38, 17, 38, 35, fill=COLORS["faint"], width=1.25)
        deco.create_line(10, 35, 38, 35, fill=COLORS["faint"], width=1.25)
        for x1, y1, x2, y2 in ((24, 14, 24, 26), (18, 20, 30, 20),
                               (20, 16, 28, 24), (28, 16, 20, 24)):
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
            font=(FONT_SEMIBOLD, 12), foreground=COLORS["muted"])
        self.lbl_exam.pack(side="left", padx=(18, 0), pady=(6, 0))
        self.btn_exam_exit = AnimatedButton(
            summary_row, anim, command=self._exit_exam, height=32,
            radius=RADIUS["pill"], text=self._t("exam_exit"))
        # v3.7.7 minimal summary row: shortcuts / star / undo are
        # one consistent icon-only trio (same size, tooltip +
        # accessible name carry the label, like the hint row) —
        # no mixed "?" text + labelled pills competing with the
        # summary line.  Created left-to-right so Tab matches
        # the drawing; packed right in reverse.
        self.btn_shortcuts = AnimatedButton(
            summary_row, anim, command=self._open_shortcuts,
            height=32, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["shortcuts"],
            tooltip=self._t("shortcuts_title"),
            accessible_name=self._t("shortcuts_title"))
        self.btn_favorite = AnimatedButton(
            summary_row, anim, command=self._toggle_favorite,
            height=32, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["favorite"],
            tooltip=self._t("favorite"),
            accessible_name=self._t("favorite"))
        self.btn_undo = AnimatedButton(
            summary_row, anim, command=self._undo_grade, height=32,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["undo"],
            tooltip=self._t("undo"), accessible_name=self._t("undo"))
        self.btn_undo.pack(side="right")
        self.btn_favorite.pack(side="right", padx=(0, SPACE["item"]))
        self.btn_shortcuts.pack(side="right", padx=(0, SPACE["item"]))

        # Dashboard strip (v3.5.1): concise numbers only — due /
        # total / accuracy / streak + goal bar.  The 12-week
        # heatmap lives on the dedicated Statistics page now.
        self.dashboard = tk.Canvas(
            self, height=scaled_px(296), bg=COLORS["bg"],
            highlightthickness=0, bd=0, takefocus=1)
        self.dashboard.pack(fill="x", padx=page, pady=(10, 0))
        self.dashboard.bind("<Configure>", lambda _e: self._draw_dashboard())
        # v3.7.0 plan strip + v3.7.1 cover chip / today start pill.
        self.dashboard.bind("<Button-1>", self._on_dashboard_click)
        # Hover feedback for the clickable strip (v3.8.3): the
        # plan card / cover chip / start pill were clickable
        # with no pointer answer at all.
        self.dashboard.bind("<Motion>", self._on_dashboard_motion)
        self.dashboard.bind("<Leave>", self._on_dashboard_leave)
        # Keyboard path (v3.8.4): one Tab stop for the strip,
        # Left/Right walk plan/cover/start, Enter/Space runs
        # the focused region.  Space here is the region's
        # button twin — it must never fall through to the
        # global Show-answer shortcut, hence "break" + the
        # repeat guard, exactly like the custom controls.
        self._dashboard_region = None
        self._dashboard_focused = False
        self.dashboard.bind("<FocusIn>",
                            self._on_dashboard_focus)
        self.dashboard.bind("<FocusOut>",
                            self._on_dashboard_blur)
        self.dashboard.bind(
            "<Left>", lambda _e:
            self._step_dashboard_region(-1)
            if plain_key_event(_e) else None)
        self.dashboard.bind(
            "<Right>", lambda _e:
            self._step_dashboard_region(1)
            if plain_key_event(_e) else None)
        self.dashboard.bind("<Return>",
                            self._activate_dashboard_region)
        self.dashboard.bind("<KP_Enter>",
                            self._activate_dashboard_region)
        self.dashboard.bind("<space>",
                            self._activate_dashboard_region)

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
            command=self._adjust_canvas.yview, width=SCROLLBAR_W,
            bg=COLORS["track"], troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, takefocus=0)
        self._adjust_hscrollbar = tk.Scrollbar(
            self.adjust_panel.inner, orient="horizontal",
            command=self._adjust_canvas.xview, width=SCROLLBAR_W,
            bg=COLORS["track"], troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, takefocus=0)
        # v3.7.7: no horizontal scrolling, ever — rows flow-wrap
        # to the panel width (see _layout_adjust_flow) and the
        # panel is exactly the canvas width.  The horizontal bar
        # widget stays unmapped for API compatibility; the
        # vertical bar appears only on real overflow.
        style_scrollbar(self._adjust_scrollbar, COLORS["panel"])
        style_scrollbar(self._adjust_hscrollbar, COLORS["panel"])
        self._adjust_canvas.configure(
            yscrollcommand=self._adjust_scrollbar.set)
        self._adjust_scrollbar.pack(side="right", fill="y")
        self._adjust_canvas.pack(side="left", fill="both",
                                 expand=True, padx=8, pady=4)
        panel = tk.Frame(self._adjust_canvas, bg=COLORS["panel"])
        self._adjust_window = self._adjust_canvas.create_window(
            (0, 0), window=panel, anchor="nw")

        def _adjust_layout(_event=None):
            if getattr(self, "_adjust_layouting", False):
                return
            width = self._adjust_canvas.winfo_width()
            height = self._adjust_canvas.winfo_height()
            if width <= 1:
                return
            self._adjust_layouting = True
            try:
                self._layout_adjust_flow(width)
                self._adjust_canvas.itemconfigure(
                    self._adjust_window, width=width)
                self.update_idletasks()
                content_h = panel.winfo_reqheight()
                self._adjust_canvas.configure(
                    scrollregion=(0, 0, width, content_h))
                # Vertical bar only when content actually
                # overflows; there is no horizontal bar.
                need_v = content_h > height + 4
                if need_v and not self._adjust_scrollbar.winfo_ismapped():
                    self._adjust_scrollbar.pack(side="right", fill="y")
                elif not need_v \
                        and self._adjust_scrollbar.winfo_ismapped():
                    self._adjust_scrollbar.pack_forget()
                if self._adjust_hscrollbar.winfo_ismapped():
                    self._adjust_hscrollbar.pack_forget()
            finally:
                self._adjust_layouting = False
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

        # Flow rows (v3.7.7): badge + label + buttons wrap to
        # the next line when the panel is narrow instead of
        # pushing the panel wider than the window (which used
        # to force horizontal scrolling at minimum size).
        self._adjust_flow_rows = []
        self._adjust_flow_signature = None

        def flow_row(frame, badge, label, buttons,
                     shrink=None, keep_together=()):
            items = [(badge, 0, None, 0), (label, 12, None, 0)]
            for index, btn in enumerate(buttons):
                gap = 14 if index == 0 else 10
                # keep_together: reserve room for the next
                # control too, so a badge never strands on the
                # line above its dropdown.
                reserve = 0
                if id(btn) in keep_together \
                        and index + 1 < len(buttons):
                    reserve = 10 + buttons[index + 1].winfo_reqwidth()
                items.append((btn, gap,
                              (shrink or {}).get(id(btn)), reserve))
            for widget, _gap, _shrink, _reserve in items:
                widget.pack_forget()
            frame.pack_propagate(False)
            self._adjust_flow_rows.append((frame, items))

        # Mode + tag on one settings row.
        mode_row = row(panel)
        self.badge_mode, self.lbl_mode, _ = row_label(
            mode_row, CONTROL_ICONS["mode_all"], "mode")
        self.seg_mode = SegmentedControl(
            mode_row, anim, [""] * len(MODES), selected=0,
            command=self._on_mode, width=548, bg=white)
        self.cmb_tag = RoundedDropdown(mode_row, self, bg=white)
        self.cmb_tag.bind("<<ComboboxSelected>>",
                          lambda _e: self._on_tag())
        self.badge_tag = IconBadge(mode_row, anim, CONTROL_ICONS["tag"],
                                   bg=white)
        # The mode segments keep their designed width and wrap
        # to their own line at minimum width (shrinking them
        # crowds glyphs into labels); the tag dropdown may
        # shrink a little before wrapping under them.
        flow_row(mode_row, self.badge_mode, self.lbl_mode,
                 [self.seg_mode, self.badge_tag, self.cmb_tag],
                 shrink={id(self.cmb_tag): 150},
                 keep_together={id(self.badge_tag)})
        divider(panel)

        # Switches, two per row: badge + label left, switch right.
        self.var_shuffle = tk.BooleanVar(value=False)
        self.var_reverse = tk.BooleanVar(value=False)
        self.var_type = tk.BooleanVar(value=False)
        self.var_reduce = tk.BooleanVar(value=self._reduce_motion)
        self._switch_labels = []
        switch_specs = [
            ("shuffle", self.var_shuffle,
             lambda: self._on_option(self._on_shuffle)),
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
        _badge_more_row, self.lbl_more, _ = row_label(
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
        flow_row(more_row, _badge_more_row, self.lbl_more,
                 list((self.btn_folder, self.btn_examples, self.btn_stats,
                    self.btn_export_csv, self.btn_export_anki,
                    self.btn_check)))
        divider(panel)
        practice_row = row(panel)
        _badge_practice_row, self.lbl_practice, _ = row_label(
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
        flow_row(practice_row, _badge_practice_row, self.lbl_practice,
                 list((self.btn_learn, self.btn_mc, self.btn_exam,
                    self.btn_match)))
        divider(panel)
        # v3.5.7: Test generator + Blocks get their own row so the
        # practice row never squeezes buttons off in either language.
        practice2_row = row(panel)
        _badge_practice2_row, self.lbl_practice2, _ = row_label(
            practice2_row, CONTROL_ICONS["test"], "practice2")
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
        flow_row(practice2_row, _badge_practice2_row, self.lbl_practice2,
                 list((self.btn_starred, self.btn_mistakes)))
        divider(panel)
        library_row = row(panel)
        _badge_library_row, self.lbl_library, _ = row_label(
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
        flow_row(library_row, _badge_library_row, self.lbl_library,
                 list((self.btn_browser, self.btn_edit_card,
                    self.btn_delete_card, self.btn_import_csv,
                    self.btn_print)))
        divider(panel)
        # Backup + daily goal get their own row: the practice row
        # gained Write/Spell (v3.5.6) and every row must fit
        # without cutting buttons off in either language.
        backup_row = row(panel)
        _badge_backup_row, self.lbl_backup, _ = row_label(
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
        flow_row(backup_row, _badge_backup_row, self.lbl_backup,
                 list((self.btn_backup_export, self.btn_backup_import,
                    self.btn_goal, self.btn_plan)))
        divider(panel)
        # v3.5.8: folders + Quizlet import get their own row so no
        # existing row squeezes in either language.
        organize_row = row(panel)
        _badge_organize_row, self.lbl_organize, _ = row_label(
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
        flow_row(organize_row, _badge_organize_row, self.lbl_organize,
                 list((self.btn_folders, self.btn_import_quizlet,
                    self.btn_share)))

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
            **inactive_selection_colors(),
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
            width=SCROLLBAR_W, takefocus=0)
        style_scrollbar(self.txt_card.vbar, COLORS["card"])
        autohide_scrollbar(self.txt_card, self.txt_card.vbar)
        # Labels stay neutral; semantics are small and desaturated.
        self._tag_colours = {
            "label": COLORS["faint"], "answer": COLORS["fg"],
            "muted": COLORS["faint"], "good": COLORS["green"],
            "bad": COLORS["red"],
        }
        self.txt_card.tag_configure(
            "label", font=self._named_font(FONT_SEMIBOLD, TYPE_SCALE["label"]),
            foreground=self._tag_colours["label"], spacing3=6)
        self.txt_card.tag_configure(
            "answer", font=self._named_font(FONT, TYPE_SCALE["card_answer"]),
            foreground=self._tag_colours["answer"], spacing2=5)
        self.txt_card.tag_configure(
            "muted", font=self._named_font(FONT_MEDIUM, TYPE_SCALE["label"]),
            foreground=self._tag_colours["muted"])
        self.txt_card.tag_configure(
            "body", font=self._named_font(FONT, 14), foreground=COLORS["muted"],
            spacing2=5)
        self.txt_card.tag_configure(
            "display_body", font=self._named_font(FONT_DISPLAY, TYPE_SCALE["card_answer"]),
            foreground=COLORS["fg"], spacing2=5)
        self.txt_card.tag_configure(
            "hint_text", font=self._named_font(FONT_MEDIUM, 13),
            foreground=COLORS["muted"], spacing2=5)
        self.txt_card.tag_configure(
            "good", font=self._named_font(FONT_SEMIBOLD, 13),
            foreground=self._tag_colours["good"])
        self.txt_card.tag_configure(
            "bad", font=self._named_font(FONT_SEMIBOLD, 13),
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
                cjk_tag, font=self._named_font(FONT_CJK, size), foreground=colour,
                spacing2=5)
        # v3.5 Markdown formatting tags (bold/italic/code/link/list).
        # Question-size and answer-size variants so emphasis never
        # shrinks the card typography.
        for prefix, size in (("mdq", TYPE_SCALE["card_question"]),
                             ("mda", TYPE_SCALE["card_answer"])):
            self.txt_card.tag_configure(
                f"{prefix}_bold", font=self._named_font(FONT_SEMIBOLD, size, "bold"))
            self.txt_card.tag_configure(
                f"{prefix}_bold_cjk",
                font=self._named_font(FONT_CJK, size, "bold"))
            self.txt_card.tag_configure(
                f"{prefix}_italic",
                font=self._named_font(FONT_DISPLAY, size, "italic"))
            self.txt_card.tag_configure(
                f"{prefix}_code",
                font=self._named_font("Consolas", max(13, size - 5)),
                background=COLORS["track"])
            self.txt_card.tag_configure(
                f"{prefix}_link", font=self._named_font(FONT_MEDIUM, size),
                foreground=COLORS["teal"], underline=True)
            self.txt_card.tag_configure(
                f"{prefix}_list", lmargin1=26, lmargin2=26)
        self.card_outer.bind("<Configure>", self._on_card_resize)
        self.card_bg.configure(takefocus=0)
        # v3.4.3: clicking the card body deliberately does nothing
        # (no reveal, no press/flip animation) — only the
        # Show-answer button (or Space) reveals the answer.
        # Fresh widgets (theme rebuild): the layout signature
        # and applied type sizes belong to the dead tree.
        self._layout_signature = None
        self._card_qsize = None
        self._card_asize = None
        self._card_padx = None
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
        self.ent_typed.bind("<Return>", lambda _e:
                            self._check_typed()
                            if plain_key_event(_e) else None)
        self.btn_check_typed = AnimatedButton(
            self.typed_frame, anim, command=self._check_typed, height=40,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["check_answer"],
            tooltip=self._t("check_answer"),
            accessible_name=self._t("check_answer"))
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
            radius=RADIUS["pill"], icon=CONTROL_ICONS["hint"],
            tooltip=self._t("hint"),
            accessible_name=self._t("hint"))
        self.btn_hint.pack(side="left", padx=(0, 10))
        self.btn_next = AnimatedButton(
            hint_row, anim, command=self._next_card, height=44,
            radius=RADIUS["pill"], icon=CONTROL_ICONS["next_card"],
            tooltip=self._t("next_card"),
            accessible_name=self._t("next_card"))
        self.btn_next.pack(side="left", padx=(0, 10))
        self.btn_speak_q = AnimatedButton(
            hint_row, anim, command=lambda: self._speak("question"),
            height=44, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["speak_question"],
            tooltip=self._t("speak_question"),
            accessible_name=self._t("speak_question"))
        self.btn_speak_q.pack(side="left", padx=(0, 10))
        self.btn_speak_a = AnimatedButton(
            hint_row, anim, command=lambda: self._speak("answer"),
            height=44, radius=RADIUS["pill"],
            icon=CONTROL_ICONS["speak_answer"],
            tooltip=self._t("speak_answer"),
            accessible_name=self._t("speak_answer"))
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
        # Uniform grid columns: all four grades exactly the same
        # width in both languages (pack-expand gave the longest
        # label a wider button than the rest, v3.7.7).
        for column in range(4):
            grade_row.grid_columnconfigure(
                column, weight=1, uniform="grade")
        for grade, tint, glyph in zip((1, 2, 3, 4), grade_tints,
                                      grade_icons):
            btn = AnimatedButton(
                grade_row, anim,
                command=lambda g=grade: self._grade(g),
                fill=COLORS["panel"], fg=COLORS["fg"], icon=glyph,
                icon_color=tint, height=50, font_size=12, bold=True,
                radius=RADIUS["pill"])
            btn.grid(row=0, column=grade - 1, sticky="ew",
                     padx=6)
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
        summary_actions.grid_columnconfigure(
            0, weight=1, uniform="summary")
        summary_actions.grid_columnconfigure(
            1, weight=1, uniform="summary")
        self.btn_summary_again.grid(row=0, column=0, sticky="ew",
                                    padx=5)
        self.btn_summary_missed = AnimatedButton(
            summary_actions, anim, command=self._summary_missed,
            height=44, radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=COLORS["panel"], icon=CONTROL_ICONS["summary_missed"])
        self.btn_summary_missed.grid(row=0, column=1, sticky="ew",
                                     padx=5)

        # Safe-area margin only — no bottom button row any more.
        self.bottom = ttk.Frame(self, height=28)
        self.bottom.pack(fill="x")
        self.bottom.pack_propagate(False)

        # Pill toast for flash messages (accent + check), floating
        # over the lower edge; click dismisses.
        self._toast = tk.Canvas(
            self, height=scaled_px(42), bg=COLORS["bg"],
            highlightthickness=0, bd=0, takefocus=0)
        self._toast.bind(
            "<ButtonPress-1>",
            lambda _e: None if pointer_chord_event(_e)
            else self._dismiss_toast())
        # Keyboard shortcuts (v3.6.2: one core mapping, ? sheet;
        # plain keys pause while typing — see _on_shortcut_key).
        self.bind_all("<KeyPress>", self._on_shortcut_key)
        # Repeat guard bookkeeping (v3.8.3): a release ends the
        # physical press; unmapping the window (minimise /
        # workspace switch) forgets held keys whose release
        # will never be delivered here.
        self.bind_all("<KeyRelease>", self._on_key_release)
        # Widget check matters: a child's Unmap reaches this
        # binding through its toplevel bindtag, and clearing
        # there would forget a held Space the moment the
        # popover it chose from unmaps (v3.8.3).
        self.bind("<Unmap>", lambda e: e.widget is self
                  and KEY_REPEAT_GUARD.clear())

    # -- card geometry / transitions ------------------------------------
    def _apply_card_type(self) -> None:
        """Apply the content-driven type sizes (v3.8.2).

        The question size is the smaller of the content step
        (long prompt -> smaller type) and the short-card cap
        (minimum window + options); the answer steps down on
        its own length.  Long content also narrows the side
        padding so lines hold more words.  Tag fonts only
        reconfigure when a size actually changes — reconfiguring
        rewraps the whole card, which is exactly the cost a
        resize drag must not pay per Configure event.
        """
        txt = getattr(self, "txt_card", None)
        if txt is None:
            return
        h = self.card_outer.winfo_height()
        qsize = min(getattr(self, "_content_qsize",
                            TYPE_SCALE["card_question"]),
                    19 if 1 < h < 160
                    else TYPE_SCALE["card_question"])
        asize = getattr(self, "_content_asize",
                        TYPE_SCALE["card_answer"])
        long_content = qsize < TYPE_SCALE["card_question"] \
            or asize < TYPE_SCALE["card_answer"]
        padx = 26 if long_content else 38
        if getattr(self, "_card_qsize", None) != qsize \
                or getattr(self, "_card_padx", None) != padx:
            self._card_qsize = qsize
            self._card_padx = padx
            txt.configure(font=(FONT_DISPLAY, qsize), padx=padx,
                          pady=4 if 1 < h < 160 else 16)
            txt.tag_configure(
                "question_cjk", font=(FONT_CJK, qsize))
            txt.tag_configure(
                "mdq_bold", font=(FONT_SEMIBOLD, qsize, "bold"))
            txt.tag_configure(
                "mdq_bold_cjk", font=(FONT_CJK, qsize, "bold"))
            txt.tag_configure(
                "mdq_italic", font=(FONT_DISPLAY, qsize, "italic"))
            txt.tag_configure(
                "mdq_code",
                font=("Consolas", max(12, qsize - 5)))
            txt.tag_configure(
                "mdq_link", font=(FONT_MEDIUM, qsize))
        if getattr(self, "_card_asize", None) != asize:
            self._card_asize = asize
            txt.tag_configure(
                "answer", font=(FONT, asize))
            txt.tag_configure(
                "answer_cjk", font=(FONT_CJK, asize))
            txt.tag_configure(
                "display_body", font=(FONT_DISPLAY, asize))
            txt.tag_configure(
                "display_body_cjk", font=(FONT_CJK, asize))
            txt.tag_configure(
                "mda_bold", font=(FONT_SEMIBOLD, asize, "bold"))
            txt.tag_configure(
                "mda_bold_cjk", font=(FONT_CJK, asize, "bold"))
            txt.tag_configure(
                "mda_italic", font=(FONT_DISPLAY, asize, "italic"))
            txt.tag_configure(
                "mda_code",
                font=("Consolas", max(12, asize - 5)))
            txt.tag_configure(
                "mda_link", font=(FONT_MEDIUM, asize))

    def _layout_card(self) -> None:
        w = self.card_outer.winfo_width()
        h = self.card_outer.winfo_height()
        if w <= 1 or h <= 1:
            return
        self._apply_card_type()
        # An unchanged frame (duplicate Configure, a window
        # move, an animation tick at rest) must not delete and
        # repaint the shadow stack or re-place (rewrap) the
        # text — that was the resize-drag jank (v3.8.2).
        signature = (
            w, h, round(self._card_dx, 2), round(self._card_dy, 2),
            round(self._card_scale, 4), round(self._card_fade, 4),
            self._card_qsize, self._card_asize, self._card_padx,
            COLORS["bg"], COLORS["card"], COLORS["hairline"],
            COLORS["specular"])
        if signature == getattr(self, "_layout_signature", None):
            return
        self._layout_signature = signature
        scale = max(0.02, self._card_scale)
        card_w = w * scale
        x = (w - card_w) / 2.0 + self._card_dx
        y = self._card_dy
        canvas = self.card_bg
        canvas.delete("all")
        # The shared soft shadow (v3.7.8), same recipe as panels.
        draw_soft_shadow(canvas, x, y, card_w, h - 10,
                         RADIUS["card"])
        face = lerp_color(COLORS["bg"], COLORS["card"],
                          0.35 + 0.65 * self._card_fade)
        hairline = lerp_color(COLORS["bg"], COLORS["hairline"],
                              self._card_fade)
        _round_rect(canvas, x, y, card_w, h - 10, RADIUS["card"],
                    fill=face, outline=hairline, width=HAIRLINE_W * UI_SCALE)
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

    def _schedule_resize_layout(self) -> None:
        """Coalesce a Configure burst into one layout a frame
        later (v3.8.2): a drag fires window + card + dashboard
        Configure events far faster than the eye, and each one
        used to repaint the shadow, rewrap the card text and
        refresh the option caps.  The trailing settle always
        runs, so the final size is exact."""
        if getattr(self, "_resize_after", None) is not None \
                or getattr(self, "_destroying", False):
            return
        try:
            self._resize_after = self._after(
                RESIZE_FRAME_MS, self._resize_settle)
        except Exception:
            self._resize_after = None

    def _resize_settle(self) -> None:
        self._resize_after = None
        if getattr(self, "_destroying", False) \
                or getattr(self, "_ui_rebuilding", False):
            return
        width = self.winfo_width()
        deco = getattr(self, "_header_deco", None)
        if deco is not None:
            if width < 900 and deco.winfo_ismapped():
                deco.pack_forget()
            elif width >= 900 and not deco.winfo_ismapped():
                # Re-pack in the original packing order (after the
                # theme pill) so the motif returns to the theme
                # pill's left; after=seg_language landed it between
                # theme and language, so its place depended on
                # whether the window had ever been narrow (v3.8.0).
                deco.pack(side="right", padx=(0, 18), pady=(8, 0),
                          after=self.btn_theme)
        # Preserve the reading position across the rewrap: a
        # narrower card rewraps every line and Tk drops the
        # scroll back to the top, losing the reader's place
        # in a long answer (v3.8.2).  The fraction is
        # approximate after rewrap, but it lands on the same
        # passage instead of the question label.
        scroll_top = 0.0
        txt = getattr(self, "txt_card", None)
        if txt is not None:
            try:
                scroll_top = txt.yview()[0]
            except Exception:
                scroll_top = 0.0
        self._relayout_chrome()
        self._layout_card()
        if txt is not None and scroll_top > 0.001:
            try:
                txt.update_idletasks()
                if txt.yview()[1] - txt.yview()[0] < 0.999:
                    txt.yview_moveto(scroll_top)
            except Exception:
                pass
        if getattr(self, "_stats_open", False):
            self._place_stats(self.stats_panel.winfo_height())
        toast = getattr(self, "_toast", None)
        if toast is not None and toast.winfo_ismapped() \
                and getattr(self, "_toast_text", ""):
            token = self._flash_token
            self.after_idle(
                lambda: token == self._flash_token
                and self._toast is not None
                and self._toast.winfo_ismapped()
                and self._show_toast(
                        self._toast_text,
                        getattr(self, "_toast_kind", None)))
        if self._adjust_open:
            self._place_adjust()
        if self._options_visible():
            # Option row caps depend on window height.
            self._refresh_mc_panel()
        # A photo fitted to the old card width is refitted
        # (debounced) once the settled width is known.
        if getattr(self, "_card_photos", None) and abs(
                self.txt_card.winfo_width() - 92
                - self._card_photo_width) > 48:
            if self._photo_resize_after is not None:
                self._cancel_after(self._photo_resize_after)
            self._photo_resize_after = self._after(
                180, self._render_current)

    def _on_window_resize(self, event) -> None:
        if event.widget is not self:
            return
        size = (event.width, event.height)
        if size == getattr(self, "_window_size", None):
            # A move, not a resize: nothing relayouts, but an
            # open sheet must not be stranded off screen when
            # the main window (or the display) moves under it.
            self._clamp_open_sheets()
            return
        self._window_size = size
        self._clamp_open_sheets()
        self._schedule_resize_layout()

    def _clamp_open_sheets(self) -> None:
        """Keep open sheets fully on screen (v3.8.3).

        Sheets are independent toplevels centred at open; a
        main-window move/resize (or a display change) could
        leave one partly or wholly off screen with its grab
        still modal — the app looks frozen.  Only position is
        corrected, never size or a position the user chose
        that is already on screen.
        """
        windows = list(self._prune_sheet_stack())
        stats = getattr(self, "_stats_page_window", None)
        if stats is not None:
            windows.append(stats)
        for window in windows:
            try:
                if not window.winfo_exists() \
                        or not window.winfo_ismapped():
                    continue
                width, height = (window.winfo_width(),
                                 window.winfo_height())
                if width <= 1 or height <= 1:
                    continue
                x, y = clamp_window_position(
                    window.winfo_rootx(), window.winfo_rooty(),
                    width, height, self.winfo_screenwidth(),
                    self.winfo_screenheight())
                if (x, y) != (window.winfo_rootx(),
                              window.winfo_rooty()):
                    window.geometry(f"+{x}+{y}")
            except Exception:
                continue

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
            height = scaled_px(1000)
        if height < scaled_px(800):
            return 0
        if height < scaled_px(940):
            return scaled_px(148)
        return scaled_px(240)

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

    def _layout_adjust_flow(self, width: int) -> None:
        """Wrap adjust rows to the panel width (v3.7.7).

        Each registered row places badge + label + buttons left
        to right, wrapping to a new line when the next control
        would overflow; shrinkable controls (mode segments, tag
        dropdown) narrow first.  The panel therefore never
        exceeds the canvas width — no horizontal scrolling at
        minimum window size, in either language.  Re-layout is
        skipped when width + requested sizes are unchanged.
        """
        rows = getattr(self, "_adjust_flow_rows", None)
        if not rows or width <= 1:
            return
        signature = (width, tuple(
            widget.winfo_reqwidth()
            for _frame, items in rows
            for widget, _gap, _shrink, _reserve in items))
        if signature == getattr(self, "_adjust_flow_signature",
                                None):
            return
        self._adjust_flow_signature = signature
        for frame, items in rows:
            x = y = line_h = 0
            for widget, gap, shrink_min, reserve in items:
                w = widget.winfo_reqwidth()
                h = widget.winfo_reqheight()
                if x > 0 and x + gap + w + reserve > width:
                    if shrink_min and width - x - gap >= shrink_min:
                        w = width - x - gap
                    else:
                        x, gap = 0, 0
                        y += line_h + 6
                        line_h = 0
                w = min(w, width)
                widget.place(x=x + gap, y=y, width=w, height=h)
                x += gap + w
                line_h = max(line_h, h)
            frame.configure(height=y + line_h)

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
        height = min(scaled_px(self.ADJUST_HEIGHT),
                     max(scaled_px(240),
                          self.winfo_height() - y - scaled_px(20)))
        self.adjust_panel.place(x=page, y=y, width=width,
                                height=height)
        tk.Misc.lift(self.adjust_panel)
        self.update_idletasks()
        layout = getattr(self, "_adjust_layout_fn", None)
        if layout is not None:
            layout()

    def _on_card_resize(self, _event) -> None:
        # Frame-coalesced with the window resize (v3.8.2); the
        # settle lays the card out, re-places the stats panel
        # and refits photos at the settled width.
        self._schedule_resize_layout()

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

    def _card_input_locked(self) -> bool:
        return card_transition_input_locked(
            getattr(self, "_card_phase", None))

    def _refresh_card_input_lock(self) -> None:
        """Re-apply button states for the current phase.

        _show_current updates the chrome before the transition
        starts, so entering flip-out / out must disable study
        input again, and the midpoint / swap must re-enable
        it once the new content is actually on screen.
        """
        if getattr(self, "btn_reveal", None) is None:
            return
        try:
            self._update_buttons()
        except Exception:
            pass
        locked = self._card_input_locked()
        options = (getattr(self, "_mc_current", None) or {}).get(
            "options") or []
        for i, btn in enumerate(
                getattr(self, "mc_buttons", []) or []):
            try:
                btn.configure(
                    state="normal" if (
                        not locked
                        and not getattr(self, "_mc_answered", False)
                        and i < len(options)) else "disabled")
            except Exception:
                pass

    def _transition_card(self, kind: Optional[str], render,
                         direction: int = 1) -> None:
        """Flip / directional slide / fade the card around a re-render.

        Interruptible (v3.7.6): channels are never cancelled or
        reset mid-flight.  A rapid next press while the old card is
        still leaving only swaps in the newest pending render — the
        motion keeps its value and velocity, and the swap renders
        the latest card exactly once.  Pressing again while the new
        card is arriving redirects from wherever dx/fade/scale
        currently are.  The token + pending render are the兜底: a
        superseded swap/midpoint can never render stale content or
        strand the card at fade 0 / scale 0.04.
        """
        self._card_token += 1
        token = self._card_token
        if kind is None or self._reduce_motion:
            for channel in ("card-dx", "card-dy", "card-fade",
                            "card-scale"):
                self.animator.cancel(channel)
            self._card_phase = None
            self._card_pending_render = None
            self._card_dx = 0.0
            self._card_dy = 0.0
            self._card_scale = 1.0
            render()
            self._set_card_fade(1.0)
            self._layout_card()
            self._refresh_card_input_lock()
            return
        self._card_pending_render = render
        if kind == "flip":
            if self._card_phase == "flip-out":
                self._refresh_card_input_lock()
                return  # already shrinking; midpoint renders latest
            self._card_phase = "flip-out"
            self._refresh_card_input_lock()

            def midpoint():
                if self._card_phase != "flip-out":
                    return  # superseded; newer transition owns render
                pending, self._card_pending_render = \
                    self._card_pending_render, None
                self._card_phase = "flip-in"
                try:
                    if pending is not None:
                        pending()
                    self.animator.animate(
                        "card-scale", self._card_scale, 1.0,
                        FLIP_HALF_MS + 30, IOS_EASE,
                        self._set_card_scale,
                        on_done=lambda:
                            self._card_phase_done("flip-in"))
                finally:
                    # Content swapped: study input unlocks even
                    # if the render raised, never stranded.
                    self._refresh_card_input_lock()
            # Continue from the live scale/dx/fade — no reset snap
            # when a flip interrupts a slide (or vice versa).
            self.animator.animate("card-dx", self._card_dx, 0.0,
                                  FLIP_HALF_MS, IOS_EASE,
                                  self._set_card_dx)
            self.animator.animate("card-fade", self._card_fade, 1.0,
                                  FLIP_HALF_MS, IOS_EASE,
                                  self._set_card_fade)
            self.animator.animate(
                "card-scale", self._card_scale, 0.04, FLIP_HALF_MS,
                EASE_IN, self._set_card_scale, on_done=midpoint)
            return
        # Directional slide: old content drifts out, new slides in
        # from the side the user is travelling toward.
        if self._card_phase == "out":
            self._refresh_card_input_lock()
            return  # already leaving; swap renders the latest card
        slide = 30.0 if kind == "slide" else 10.0
        self._card_phase = "out"
        self._refresh_card_input_lock()

        def swap():
            if self._card_phase != "out":
                return  # superseded; newer transition owns render
            pending, self._card_pending_render = \
                self._card_pending_render, None
            self._card_phase = "in"
            try:
                if pending is not None:
                    pending()
                # The content swap happens while fully faded,
                # so re-aiming dx to the entry side is
                # invisible; fade itself continues from its
                # live value.
                self._card_dx = direction * slide
                self._card_scale = 1.0
                self.animator.animate(
                    "card-dx", self._card_dx, 0.0,
                    SLIDE_MS, IOS_EASE, self._set_card_dx)
                self.animator.animate(
                    "card-fade", self._card_fade, 1.0, SLIDE_MS,
                    IOS_EASE, self._set_card_fade,
                    on_done=lambda: self._card_phase_done("in"))
            finally:
                self._refresh_card_input_lock()

        # Out from wherever the card currently is (mid-arrival
        # included): Animator interrupts with value + velocity.
        if self._card_scale != 1.0:
            self.animator.animate("card-scale", self._card_scale, 1.0,
                                  120, IOS_EASE, self._set_card_scale)
        self.animator.animate("card-dx", self._card_dx,
                              -direction * 16.0, 120, EASE_IN,
                              self._set_card_dx)
        self.animator.animate("card-fade", self._card_fade, 0.0, 120,
                              EASE_IN, self._set_card_fade,
                              on_done=swap)

    def _card_phase_done(self, phase: str) -> None:
        if self._card_phase == phase:
            self._card_phase = None

    def _morph_height(self, frame, target: int, on_done=None) -> None:
        """Smoothly grow/collapse a packed panel instead of snapping.

        Interrupting a morph continues from the live height; the
        per-frame token means only the latest morph's on_done runs
        (a close superseded by a reopen must not pack_forget the
        reopened panel when the chained callback fires).
        """
        try:
            if not frame.winfo_exists():
                return
            current = frame.winfo_height() \
                if frame.winfo_ismapped() else 0
        except Exception:
            return
        token = self._morph_tokens.get(id(frame), 0) + 1
        self._morph_tokens[id(frame)] = token

        def apply(value):
            try:
                if frame.winfo_exists():
                    frame.configure(height=max(0, int(value)))
            except Exception:
                pass

        def done():
            if self._morph_tokens.get(id(frame)) != token:
                return  # superseded morph; latest intent wins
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

    def _named_font(self, family: str, size: int,
                    style: str = "normal"):
        """Cached Tk named font for this root (v3.7.8).

        Rebuilding the card's 34 text tags from font tuples made
        Tk re-resolve every family through fontconfig on each
        theme flip (~1/3 of the rebuild); named fonts are created
        once per root and reused by every later rebuild.
        """
        cache = getattr(self, "_named_fonts", None)
        if cache is None:
            cache = self._named_fonts = {}
        key = (family, size, style)
        font = cache.get(key)
        if font is None:
            import tkinter.font as tkfont
            font = tkfont.Font(
                self, family=family, size=size,
                weight="bold" if style == "bold" else "normal",
                slant="italic" if style == "italic" else "roman")
            cache[key] = font
        return font

    def _ui_named_font(self, text: str, size: int,
                       semibold: bool = False):
        """Named-font twin of _ui_font for canvas text (v3.7.8).

        Canvas create_text with a font tuple re-resolves the
        family through fontconfig on every repaint; the dashboard
        strip paints ~16 texts per draw.
        """
        family, _size, style = self._ui_font(text, size, semibold)
        return self._named_font(family, size, style)

    def _refresh_icon_button_names(self) -> None:
        """Icon-only card actions: no visible label, but tooltip +
        accessible name always match the current language."""
        for btn, key in ((self.btn_hint, "hint"),
                         (self.btn_next, "next_card"),
                         (self.btn_speak_q, "speak_question"),
                         (self.btn_speak_a, "speak_answer"),
                         (self.btn_shortcuts, "shortcuts_title"),
                         (self.btn_undo, "undo")):
            name = self._t(key)
            btn.configure(text="", tooltip=name,
                          accessible_name=name)
        if hasattr(self, "btn_check_typed"):
            name = self._t("check_answer")
            self.btn_check_typed.configure(
                tooltip=name, accessible_name=name)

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
            icon=CONTROL_ICONS.get(f"theme_{self.theme}", "moon"))
        self.btn_more.configure(text=self._t("more"))
        self.btn_new_card.configure(text=self._t("new_card"))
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
        # v3.7.4 minimal: icon-only card actions (tooltip/name
        # follow the language, v3.7.6).
        self._refresh_icon_button_names()
        self.btn_mc.configure(text=self._t("multiple_choice"))
        self.btn_exam.configure(text=self._t("exam"))
        self.btn_learn.configure(text=self._t("learn"))
        self.btn_match.configure(text=self._t("match"))
        self.btn_plan.configure(text=self._t("plan"))
        self.btn_share.configure(text=self._t("share"))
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
        # v3.7.5: an open sheet follows the switch too (More
        # syncs in place; stateless sheets reopen translated).
        self._sync_open_sheets_language()

    # -- adjust panel / summary -------------------------------------------
    ADJUST_HEIGHT = 434  # +1 row for folders/Quizlet (v3.5.8)

    def _toggle_adjust(self) -> None:
        self._adjust_open = not self._adjust_open
        if self._adjust_open:
            self._place_adjust()
            self._adjust_canvas.yview_moveto(0)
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
        # bind_all wheel also fires over a modal sheet / stats
        # page (their own wheel bindings return None, so this ran
        # too and scrolled the adjust panel behind them, v3.7.9).
        if self._top_sheet() is not None \
                or getattr(self, "_stats_page_window", None) is not None \
                or getattr(self, "_active_popover", None) is not None:
            return None
        delta = getattr(event, "delta", 0)
        step = -1 if delta > 0 or getattr(event, "num", 0) == 4 \
            else 1
        # No horizontal axis any more (rows wrap); Shift+wheel
        # scrolls vertically like a plain wheel.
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

    def _on_shuffle(self) -> None:
        # v3.10.25: shuffle restarts the session, so it is a
        # session-ending entry like mode/tag — mid-round it
        # silently abandoned the exam/test/learn/MC round.
        # The switch already flipped the variable before this
        # command fires, so a blocked toggle flips it back
        # (the variable trace moves the thumb with it).
        if self._assessment_blocked():
            self.var_shuffle.set(not bool(self.var_shuffle.get()))
            return
        self._flush_mc_pending()
        self._start_session("fade")

    def _more_start(self) -> None:
        # v3.10.25: More > Start practice restarts the
        # session; same assessment guard as every other
        # session-ending entry.
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        self._start_session("slide", 1)

    def _on_tag(self) -> None:
        if self._assessment_blocked():
            return
        self._start_session("fade")
        self._refresh_summary()
        if self.session is not None and not self.session.cards:
            self._flash_scope_empty()

    def _refresh_summary(self) -> None:
        """One quiet line: mode · scope size · tag · options.

        The card count (v3.8.1) answers "how much is in this
        scope?" before a mode is tapped; it only shows for the
        normal session, whose queue is the scope itself.
        """
        parts = [self._t(f"mode_{self._selected_mode()}")]
        session = getattr(self, "session", None)
        if getattr(self, "practice_kind", "normal") == "normal" \
                and session is not None:
            parts.append(self._t("scope_count",
                                 count=len(session.cards)))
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
        """Main button flips light/night only (colour themes
        live in More), but flipping back returns to the
        remembered pick for that side (v3.10.414)."""
        mem = toggle_theme_choice({
            "theme": self.theme,
            "theme_light": getattr(self, "theme_light", "light"),
            "theme_dark": getattr(self, "theme_dark", "night")})
        self.theme_light = mem["theme_light"]
        self.theme_dark = mem["theme_dark"]
        self._set_theme(mem["theme"])

    def _set_theme(self, name: str) -> None:
        """Apply a picked theme instantly, persist, keep session
        state.  A save failure still completes the switch, with
        a hint.  The More sheet reopens in the new theme (its
        registered reopen), so the swatch picker previews live
        with the new selection ringed."""
        if normalize_theme(name) == self.theme:
            return
        self.theme = apply_theme(name)
        if self.theme in DARK_THEMES:
            self.theme_dark = self.theme
        else:
            self.theme_light = self.theme
        self.settings["theme"] = self.theme
        self.settings["theme_light"] = self.theme_light
        self.settings["theme_dark"] = self.theme_dark
        saved = self._save_settings_quiet(flash=False)
        try:
            self._rebuild_ui()
        finally:
            self._ui_rebuilding = False
        if not saved:
            self._warn_save_failed()

    def _rebuild_ui(self) -> None:
        """Recreate every widget so stored fills pick up new tokens.

        Session, deck, mode and option variables survive; only the
        widget tree is rebuilt.  Adjust/summary overlays close;
        the stats page and reopenable sheets come back (v3.7.5).
        """
        # Suppress dashboard repaints until the tree is whole:
        # build/apply-language/resize each asked for one, and at
        # 5000 cards the strip used to repaint three times per
        # theme flip (v3.7.8).  One forced paint at the end.
        self._ui_rebuilding = True
        keep = {}
        for name in ("var_shuffle", "var_reverse", "var_type"):
            var = getattr(self, name, None)
            keep[name] = bool(var.get()) if var is not None else False
        stats_was_open = getattr(self, "_stats_page_window",
                                 None) is not None
        # v3.7.5: open sheets that registered a reopen callable
        # (More, shortcuts, decks, folders, share) come back in
        # the new theme instead of silently vanishing; the More
        # scroll position rides along.
        sheet_reopens = [
            window._sheet_reopen
            for window in self._prune_sheet_stack()
            if getattr(window, "_sheet_reopen", None) is not None]
        more_scroll = None
        if getattr(self, "_more_dialog", None) is not None \
                and getattr(self, "_more_canvas", None) is not None:
            try:
                more_scroll = self._more_canvas.yview()[0]
            except Exception:
                more_scroll = None
        self._sheet_stack = []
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
        self._flush_mc_pending()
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
                     "_more_dialog", "_theme_dialog",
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
        self._card_phase = None
        self._card_pending_render = None
        self.configure(bg=COLORS["bg"])
        self._dashboard_h = scaled_px(240)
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
        self._ui_rebuilding = False
        self._draw_dashboard(force=True)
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
        for reopen in sheet_reopens:
            try:
                reopen()
            except Exception:
                pass
        if more_scroll and getattr(self, "_more_canvas",
                                   None) is not None:
            try:
                self.update_idletasks()
                self._more_canvas.yview_moveto(more_scroll)
            except Exception:
                pass

    def _on_language(self, index: int) -> None:
        direction = 1 if index == 1 else -1
        self.language = "zh" if index == 0 else "en"
        self.settings["language"] = self.language
        saved = self._save_settings_quiet(flash=False)
        self._apply_language("slide", direction)
        if not saved:
            self._warn_save_failed()

    def _on_mode(self, index: int) -> None:
        # v3.10.20: scope switch mid-assessment silently
        # aborted the exam via _start_session.
        if self._assessment_blocked():
            return
        direction = 1 if index > self._mode_index else -1
        self._mode_index = index
        self.badge_mode.set_icon(CONTROL_ICONS[f"mode_{MODES[index]}"])
        self.badge_mode.set_active(True)
        badge = self.badge_mode
        self._after(650, lambda: badge.winfo_exists()
                    and badge.set_active(False))
        self._start_session("slide", direction)
        self._refresh_summary()
        # Landing on an empty scope says why + how to recover
        # (v3.8.1) instead of a silent empty card.
        if self.session is not None and not self.session.cards:
            self._flash_scope_empty()

    def _on_reverse(self) -> None:
        # v3.10.16: direction is locked once a round starts —
        # flipping mid-MC/exam/learn/typed desynced prompt and
        # options/expected answer, and flipping after reveal
        # hid a seen answer.  Only normal + unrevealed flips.
        if self._assessment_active() or (
                self.session is not None
                and self.session.revealed):
            if self.session is not None:
                self.var_reverse.set(self.session.reverse)
            self._flash_summary(
                self._t("assessment_locked"), kind="warning")
            return
        if self.session is not None:
            self.session.reverse = bool(self.var_reverse.get())
            self.session.revealed = False
            self.session.hint_shown = False
            self._show_current("flip")
            self._persist_session_resume()

    def _on_reduce_motion(self) -> None:
        requested = bool(self.var_reduce.get())
        self._reduce_motion_setting = requested
        self.settings["reduce_motion"] = requested
        self._save_settings_quiet()
        self._reduce_motion = resolve_reduce_motion(
            requested, getattr(self, "_reduce_motion_env", None),
            getattr(self, "_reduce_motion_system", None))
        if self._reduce_motion != requested:
            # The OS/env still asks for reduced motion: the
            # switch snaps back instead of promising motion
            # the system forbade (the stored preference above
            # still records what the user asked for).
            self.sw_reduce.set(self._reduce_motion, animate=False)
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
            # v3.10.445: a first launch landed straight on an
            # example card with nothing saying it was only an
            # example or how to make your own cards (the phone
            # has had a first-run guide since v3.10.401).
            # Recent decks are remembered after this load, so
            # this only speaks on a truly first launch.
            if self.state.cards or self.state.deck_paths:
                self._flash_summary(
                    self._t("first_run_examples"))

    def _load(self, paths: Sequence[Path]) -> None:
        if self._assessment_blocked():
            return
        count, missing = self.state.load_paths(list(paths))
        if missing:
            self._show_notice(
                self._t("title"),
                self._t("load_missing",
                        files="\n".join(str(p) for p in missing)))
        if self.state.load_warnings:
            self._flash_summary(self._t(
                "load_warning",
                files=", ".join(Path(p).name for p in
                                self.state.load_warnings[:3])),
                kind="warning")
        migration_warnings = getattr(
            self.state, "migration_warnings", [])
        if migration_warnings:
            self._flash_summary(self._t(
                "migration_dangling",
                files=", ".join(Path(p).name for p in
                                migration_warnings[:3])),
                kind="warning")
            # Told once at startup; a later deck load in the
            # same session must not repeat it.
            self.state.migration_warnings = []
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
        if self._assessment_blocked():
            return
        chosen = filedialog.askopenfilename(
            title=self._t("photo_choose_title"),
            filetypes=self._image_filetypes())
        if chosen:
            self._open_image_queue([Path(chosen)])

    def _add_photos(self) -> None:
        if self._assessment_blocked():
            return
        chosen = filedialog.askopenfilenames(
            title=self._t("photo_choose_title"),
            filetypes=self._image_filetypes())
        paths = [Path(p) for p in chosen if is_photo_file(Path(p))]
        if paths:
            self._open_image_queue(paths)

    def _on_paste_key(self, _event=None, *,
                      _repeat_checked=False):
        """Ctrl+V: paste an image, unless typing in a text field."""
        if _event is not None:
            # v3.10.525: the <Control-V> bind_all twin exists
            # for Caps Lock, but it also matches Ctrl+Shift+V
            # (paste-plain-text, which the core mapping leaves
            # to the OS) and extra-modifier combos the core
            # rejects — those pasted a photo anyway.  Caps
            # Lock (0x2) is not Shift and still pastes.  A
            # held Ctrl+V also auto-repeats through this twin
            # without the global repeat guard ever seeing it,
            # so register the press here; the dispatch path
            # already registered it and says so.
            state = int(getattr(_event, "state", 0) or 0)
            if state & 0x1 or state & 0x88 or state & 0x40:
                return None
            if not _repeat_checked and KEY_REPEAT_GUARD.press(
                    getattr(_event, "keysym", "") or ""):
                return "break"
        focus = self.focus_get()
        if focus is not None and focus.winfo_class() in (
                "Entry", "Text", "TEntry"):
            return None  # ordinary text paste wins inside fields
        if self._photo_dialog is not None:
            return None
        # A modal sheet / stats page / popover owns the keyboard:
        # pasting an image must not stack the photo sheet over it
        # (text paste inside its fields already returned above).
        if self._top_sheet() is not None \
                or getattr(self, "_stats_page_window", None) is not None \
                or getattr(self, "_active_popover", None) is not None:
            return None
        self._paste_image()
        return "break"

    def _paste_image(self) -> None:
        if self._assessment_blocked():
            return
        path = grab_clipboard_image()
        if path is None:
            key = "image_paste_empty" if PILLOW_AVAILABLE \
                else "image_paste_needs_pillow"
            self._flash_summary(self._t(key), kind="warning")
            return
        self._open_image_queue([path])

    def _flash_summary(self, text: str,
                       kind: Optional[str] = None) -> None:
        """Transient message: summary line + accent pill toast.

        The summary line always shows the newest message at
        once; the pill queues (v3.8.3): it keeps a minimum
        dwell so a burst cannot erase a message in the frame
        it appeared, warning/error preempt (they carry the
        recovery hint, v3.8.1), duplicates coalesce, and the
        queue is capped.  A token guards the timers so a stale
        expiry can never erase fresh text.
        """
        resolved = toast_kind(text, kind)
        self.lbl_summary.configure(
            text=text, font=self._ui_font(text, 11))
        queue = getattr(self, "_toast_queue", None)
        if queue is None:
            queue = self._toast_queue = []
        showing = bool(getattr(self, "_toast_text", ""))
        if showing and (text, resolved) == (
                self._toast_text, self._toast_kind):
            return  # same pill already up: coalesce
        urgent = resolved in TOAST_URGENT
        elapsed_ms = (time.monotonic()
                      - getattr(self, "_toast_shown_at", 0.0)) * 1000
        if not showing or urgent or (
                elapsed_ms >= TOAST_MIN_MS and not queue):
            if urgent:
                # Superseded non-urgent backlog never replays
                # after the recovery hint.
                self._toast_queue = [
                    item for item in queue
                    if item[1] in TOAST_URGENT]
            self._present_toast(text, resolved)
            return
        self._toast_queue = toast_enqueue(queue, text, resolved)
        # Wake at the minimum-dwell deadline to advance, even
        # though the current pill's own expiry is later.
        self._schedule_toast_timer(
            max(1, int(TOAST_MIN_MS - elapsed_ms)))

    def _present_toast(self, text: str, kind: str,
                       queued: bool = False) -> None:
        """Show one pill now and arm its expiry/advance timer."""
        self._flash_token += 1
        self._toast_shown_at = time.monotonic()
        self._show_toast(text, kind, keep_geometry=queued)
        duration = toast_duration(kind, text, queued)
        if getattr(self, "_toast_queue", None):
            duration = min(duration, TOAST_MIN_MS)
        self._schedule_toast_timer(duration)

    def _schedule_toast_timer(self, delay_ms: int) -> None:
        self._flash_token += 1
        token = self._flash_token
        self._cancel_after(self._flash_after)

        def expire():
            if token != self._flash_token:
                return
            self._advance_toast()
        self._flash_after = self._after(
            max(1, int(delay_ms)), expire)

    def _advance_toast(self) -> None:
        """Pill dwell over: next queued pill, or hide + restore."""
        queue = getattr(self, "_toast_queue", [])
        if queue:
            text, kind = queue.pop(0)
            self._toast_queue = queue
            self.lbl_summary.configure(
                text=text, font=self._ui_font(text, 11))
            self._present_toast(text, kind, queued=True)
            return
        self._hide_toast()
        self._refresh_summary()

    def _dismiss_toast(self) -> None:
        """Click dismisses the current pill; the queue advances."""
        self._cancel_after(self._flash_after)
        self._flash_after = None
        self._advance_toast()

    def _show_toast(self, text: str,
                    kind: Optional[str] = None,
                    keep_geometry: bool = False) -> None:
        toast = getattr(self, "_toast", None)
        if toast is None:
            return
        try:
            if not toast.winfo_exists():
                return
        except Exception:
            return
        self._toast_text = text
        resolved = toast_kind(
            text, kind if kind is not None
            else getattr(self, "_toast_kind", None))
        self._toast_kind = resolved
        label = without_leading_emoji(text)
        font = self._ui_named_font(label, 12, semibold=True)
        cap = max(200, self.winfo_width() - 80)
        width = min(max(180, _text_width(self, label, font) + 56),
                    cap)
        if keep_geometry and getattr(self, "_toast_width", 0):
            # A queued pill inherits the burst's width (never
            # narrower), so the centred pill does not jump
            # sideways between messages (v3.8.3).
            width = min(cap, max(width, self._toast_width))
        self._toast_width = width
        # v3.10.449: wrap long guidance onto up to three
        # lines instead of truncating it with "…" -- the
        # cut half was usually the next step.  The pill
        # grows upward from its anchor (centre), so the
        # buttons below stay uncovered.
        lines = toast_wrap(
            label, width - 48,
            lambda s: _text_width(self, s, font))
        toast_h = scaled_px(42 + 20 * (len(lines) - 1))
        toast.configure(width=width, height=toast_h)
        toast.delete("all")
        _round_rect(toast, 1, 1, width - 2, toast_h - 2,
                    toast_h / 2,
                    fill=COLORS["accent"], outline="",
                    width=HAIRLINE_W * UI_SCALE)
        # Vector glyph in its own slot (check only for success,
        # v3.8.1); the copy carries no glyph of its own.
        draw_icon(toast, "checkmark" if resolved == "success"
                  else TOAST_ICONS[resolved], scaled_px(24),
                  toast_h / 2, 16 * UI_SCALE,
                  COLORS["accent_fg"],
                  secondary=icon_secondary(COLORS["accent_fg"],
                                           COLORS["accent"]))
        toast.create_text(width / 2 + scaled_px(12),
                          toast_h / 2,
                          text="\n".join(lines),
                          justify="center",
                          fill=COLORS["accent_fg"], font=font)
        if keep_geometry and getattr(self, "_toast_y", None) \
                is not None:
            toast_y = self._toast_y
        else:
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
            self._toast_y = toast_y
        toast.place(relx=0.5, y=toast_y, anchor="center")
        tk.Misc.lift(toast)

    def _hide_toast(self) -> None:
        self._toast_text = ""
        self._toast_width = 0
        self._toast_y = None
        toast = getattr(self, "_toast", None)
        if toast is not None:
            try:
                toast.place_forget()
            except Exception:
                pass

    def _show_notice(self, title: str, body: str) -> None:
        """Custom sheet replacing native info/warning/
        error dialogs (filedialogs stay native, per design)."""
        self._notice_title = title
        self._notice_body = body
        existing = getattr(self, "_notice_dialog", None)
        if existing is not None:
            try:
                existing.destroy()
            except Exception:
                pass
        window = tk.Toplevel(self)
        self._notice_dialog = window
        self._register_sheet(window)
        window.title(title)
        window.configure(bg=COLORS["bg"])
        self._place_sheet(window, 560, 420)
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
            **inactive_selection_colors(),
            padx=14, pady=12, highlightthickness=0, bd=0,
            takefocus=0)
        text.pack(fill="both", expand=True, pady=(0, 12))
        text.insert("1.0", body)
        text.configure(state="disabled")
        text.vbar.configure(
            bg=COLORS["track"], troughcolor=COLORS["card"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, width=SCROLLBAR_W, takefocus=0)
        style_scrollbar(text.vbar, COLORS["card"])
        autohide_scrollbar(text, text.vbar)

        def close():
            if self._notice_dialog is window:
                self._notice_dialog = None
            window.destroy()
        AnimatedButton(
            inner, self.animator, text=self._t("notice_ok"),
            command=close, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=46,
            bold=True, radius=RADIUS["pill"]).pack(fill="x")
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)

    def _write_export(self, title: str, path, text: str) -> bool:
        """Write an export file; failure is a recovery notice,
        never a crash (v3.8.1).  Returns True on success."""
        # v3.10.16: never let an export overwrite a loaded
        # deck / settings / stats file.
        # v3.10.17: fail CLOSED — a symlink loop in any
        # protected path used to raise inside resolve(),
        # get swallowed, and the export then overwrote the
        # very files this check protects.
        try:
            target = flashdrill._resolve_write_target(Path(path))
            protected = set()
            candidates = list(self.state.deck_paths)
            if getattr(self, "settings_file", None):
                candidates.append(self.settings_file)
            if getattr(self.state, "stats_file", None):
                candidates.append(self.state.stats_file)
            for candidate in candidates:
                protected.add(flashdrill._resolve_write_target(
                    Path(candidate)))
            if target in protected:
                self._show_notice(
                    title, self._t("export_failed", error=str(path)))
                return False
        except Exception as error:
            self._show_notice(
                title,
                self._t("export_failed", error=str(error)))
            return False
        try:
            # Write the resolved target checked above (no
            # check/write symlink swap window).
            atomic_write_text(target, text,
                              new_file_mode=0o644)
        except OSError as error:
            self._show_notice(
                title,
                self._t("export_failed", error=str(error)))
            return False
        return True

    def _confirm_sheet(self, title: str, body: str,
                       on_confirm) -> None:
        """Custom confirm sheet (no native yes/no dialog)."""
        window = tk.Toplevel(self)
        self._register_sheet(window)
        window.title(title)
        window.configure(bg=COLORS["bg"])
        self._place_sheet(window, 520, 340)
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
        window.bind("<Escape>", lambda _e: window.destroy() if close_key_event(_e) else None)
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
        self._register_sheet(window, title_key="photo_title")
        window.title(self._t("photo_title"))
        window.configure(bg=COLORS["bg"])
        _sheet_w, sheet_h = self._place_sheet(
            window, 596, 916 if batch else 876)
        window.minsize(480, min(700, sheet_h))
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
                       else "normal")).pack(side="left", pady=(5, 4))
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
        # Preview yields height first when the sheet clamped
        # to a minimum-size window, so Save stays on screen.
        preview_h = int(clamp(sheet_h - 600, 100, 210))
        image = load_tk_photo(image_path, 496, preview_h,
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
        # v3.10.512: meaning prefilled (editable) — local
        # making never opens on a blank required answer.
        entries["photo_answer"].insert(
            0, filename_answer(image_path))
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

        for _key in ("photo_gemini_hint", "photo_local_hint"):
            _txt = self._t(_key)
            tk.Label(body, text=_txt, bg=COLORS["panel"],
                     fg=COLORS["fg"] if _key == "photo_local"
                     else COLORS["faint"], wraplength=460,
                     justify="left",
                     font=self._ui_font(_txt, 11,
                                        semibold=_key == "photo_local")
                     ).pack(anchor="w", pady=(8, 0))
        btn_local = AnimatedButton(
            body, self.animator, text=self._t("photo_local"),
            command=self._local_photo_cards, height=44,
            radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=COLORS["panel"])
        btn_local.pack(fill="x", pady=(10, 0))
        self._photo_local_btn = btn_local
        btn_auto = AnimatedButton(
            body, self.animator, text=self._t("photo_auto"),
            command=self._auto_photo_cards, height=44,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"])
        btn_auto.pack(fill="x", pady=(10, 0))
        self._photo_auto_btn = btn_auto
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
        window.bind("<Escape>", lambda _e: self._cancel_image_queue() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", self._cancel_image_queue)
        entries["photo_question"].focus_set()
        window.grab_set()

    def _gemini_key(self) -> str:
        return load_gemini_key(gemini_key_path(self.settings_file))

    def _local_photo_cards(self) -> None:
        """v3.10.512: on-device making makes ready cards.

        OCR text becomes normal text cards; no OCR text
        makes no card and says so (v3.10.587)."""
        image_path = Path(self._photo_image_path)
        # v3.10.529 (Gemini review, mobile parity): typed
        # question/meaning capped at 1000 chars like OCR.
        question = " ".join(self._photo_entries[
            "photo_question"].get().split())[:1000]
        typed_answer = " ".join(self._photo_entries[
            "photo_answer"].get().split())[:1000]
        answer = typed_answer or filename_answer(image_path)[:1000]
        # v3.10.572: local OCR text first (tesseract when the
        # device has it) — text question/answer cards, the
        # whole photo is not stuffed into every card.  No
        # OCR engine / no text: honest toast, no image strip.
        ocr_cards = []
        exe = shutil.which("tesseract")
        if exe:
            for langs in ("chi_tra+eng", "eng"):
                try:
                    out = subprocess.run(
                        [exe, str(image_path), "stdout",
                         "--psm", "6", "-l", langs],
                        capture_output=True, text=True,
                        timeout=20)
                except Exception:
                    break
                if out.returncode == 0 and out.stdout.strip():
                    ocr_cards = flashdrill.ocr_text_cards(
                        out.stdout.splitlines(),
                        question, typed_answer)
                    break
        if ocr_cards:
            self._finish_text_cards(ocr_cards)
            return
        # v3.10.587: no OCR text -> no card, said plainly.
        # Ink-band image strips tagged #AUTO are gone; a
        # typed question+answer still makes one normal
        # text card.
        if question and typed_answer:
            self._finish_text_cards([{
                "q": question, "a": typed_answer, "hint": "",
                "tags": [], "cloze": False}])
            return
        self._show_toast(self._t("photo_local_none"))

    def _auto_photo_cards(self) -> None:
        """Gemini full-auto cards (mobile v3.10.384 parity):
        the photo goes to Gemini with the user's own key;
        meaning + occlusion come back as normal editable
        cards and the quiz starts.  No key -> More sheet key
        field (photo sheet resumes after).  Quota/auth/failure
        stops and notifies — no fake fallback cards, no
        account switch, no payment."""
        if getattr(self, "_gemini_busy", False):
            return
        if not self._gemini_key():
            self._show_toast(self._t("gemini_need_key"))
            self._gemini_resume_photo = True
            self._close_photo_dialog()
            self._open_more()
            entry = getattr(self, "_gemini_key_entry", None)
            if entry is not None:
                entry.focus_set()
            return
        image_path = Path(self._photo_image_path)
        dialog = self._photo_dialog
        btn = getattr(self, "_photo_auto_btn", None)
        self._gemini_busy = True
        if btn is not None:
            btn.configure(state="disabled",
                          text=self._t("gemini_working"))
        result: dict = {}

        def work():
            try:
                data, mime = self._gemini_image_bytes(image_path)
                result["cards"] = gemini_request_cards(
                    data, mime, self._gemini_key())
            except GeminiError as error:
                result["error"] = error.kind
            except Exception:
                result["error"] = "other"

        threading.Thread(target=work, daemon=True,
                         name="cardmark-gemini").start()

        def poll():
            if not result:
                if self._photo_dialog is dialog:
                    self.after(120, poll)
                else:
                    self._gemini_busy = False
                return
            self._gemini_busy = False
            if self._photo_dialog is not dialog:
                return  # cancelled meanwhile: write nothing
            if btn is not None:
                btn.configure(state="normal",
                              text=self._t("photo_auto"))
            if "error" in result:
                kind = result["error"]
                self._photo_hint.configure(text=self._t(
                    "gemini_quota" if kind == "quota" else
                    "gemini_auth" if kind == "auth" else
                    "gemini_busy" if kind == "busy" else
                    "gemini_timeout" if kind == "timeout" else
                    "gemini_offline" if kind == "network"
                    else "gemini_fail"))
                return
            cards = result.get("cards") or []
            if not cards:
                self._photo_hint.configure(
                    text=self._t("photo_auto_none"))
                return
            self._finish_gemini_cards(image_path, cards)

        self.after(120, poll)

    def _gemini_image_bytes(self, image_path: Path):
        """(jpeg_bytes, mime) for Gemini: EXIF-upright, white
        background, max 768 wide like mobile, so occlusion
        percentages line up with the stored asset.  Without
        Pillow only a raw JPEG/PNG can go as-is."""
        if Image is None:
            suffix = image_path.suffix.lower()
            mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                    ".png": "image/png"}.get(suffix)
            if mime is None:
                raise GeminiError("other")
            return image_path.read_bytes(), mime
        import io
        with Image.open(image_path) as im:
            if im.width * im.height > 50_000_000:
                raise GeminiError("other")
            try:
                im.draft("RGB", (768, 768))
            except Exception:
                pass
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, "white")
                bg.paste(im, mask=im.convert("RGBA").split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
            if im.width > 768:
                im = im.resize(
                    (768, max(1, round(im.height * 768
                                       / im.width))))
            buffer = io.BytesIO()
            im.save(buffer, "JPEG", quality=72)
            return buffer.getvalue(), "image/jpeg"

    def _finish_gemini_cards(self, image_path: Path,
                             cards: list) -> None:
        """Store the photo once, append every Gemini card,
        then advance the batch or start the quiz."""
        try:
            deck = self.state.photo_target_deck()
            asset = copy_photo_asset(image_path, deck)
            try:
                if Image is not None:
                    # Normalise orientation in place so the
                    # occlusion rects sit on the shown image.
                    with Image.open(asset) as im:
                        im = ImageOps.exif_transpose(im)
                        if im.mode in ("RGBA", "LA", "P") and \
                                asset.suffix.lower() in (
                                    ".jpg", ".jpeg"):
                            bg = Image.new("RGB", im.size,
                                           "white")
                            bg.paste(
                                im, mask=im.convert("RGBA")
                                .split()[-1])
                            im = bg
                        im.save(asset)
                blocks = gemini_card_blocks(cards, asset.name)
                append_blocks_to_deck(deck, blocks)
            except BaseException:
                asset.unlink(missing_ok=True)
                raise
            if deck in self.state.deck_paths:
                self.state.load_paths(self.state.deck_paths)
            else:
                self.state.load_paths([deck])
        except Exception:
            # v3.10.435: plain guidance, not a raw OS error
            # with a file path the user cannot act on.
            self._photo_hint.configure(
                text=self._t("photo_auto_save_fail"))
            return
        self._after_auto_cards(blocks)

    def _finish_text_cards(self, cards: list) -> None:
        """OCR text cards land as plain text (v3.10.572):
        no photo asset copied, quiz starts at once."""
        try:
            deck = self.state.photo_target_deck()
            blocks = [flashdrill.format_text_card(
                c.get("q") or "", c.get("a") or "",
                [t for t in (c.get("tags") or []) if str(t).lstrip("#").lower() != "auto"],
                hint=c.get("hint") or "") for c in cards]
            append_blocks_to_deck(deck, blocks)
            if deck in self.state.deck_paths:
                self.state.load_paths(self.state.deck_paths)
            else:
                self.state.load_paths([deck])
        except Exception:
            self._photo_hint.configure(
                text=self._t("photo_auto_save_fail"))
            return
        self._after_auto_cards(blocks)

    def _after_auto_cards(self, blocks: list) -> None:
        self._close_photo_dialog()
        if self._image_queue is not None:
            self._image_queue.advance()
            if not self._image_queue.done:
                self._open_photo_dialog(
                    self._image_queue.current)
                self._show_toast(
                    self._t("photo_auto_done", n=len(blocks)))
                return
        self._image_queue = None
        self._show_toast(
            self._t("photo_auto_done", n=len(blocks)))
        self.settings["recent_decks"] = [
            str(p) for p in self.state.deck_paths]
        self._save_settings_quiet()
        self._mode_index = 0
        self.seg_mode.select(0, animate=False)
        self.badge_mode.set_icon(CONTROL_ICONS["mode_all"])
        self.var_shuffle.set(False)
        self.var_reverse.set(False)
        self._refresh_tags()
        self.cmb_tag.current(0)
        self._refresh_status()
        self._start_session("slide", 1)
        if self.session is not None and self.state.cards:
            new_ids = {c.id for c in self.state.cards[-len(blocks):]}
            for index, candidate in enumerate(self.session.cards):
                if candidate.id in new_ids:
                    self.session.index = index
                    self.session.revealed = False
                    break
            self._show_current("slide", 1)
            self._persist_session_resume()
        self._refresh_summary()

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
        except OSError:
            self._photo_hint.configure(
                text=self._t("photo_save_fail"))
            return
        queue.saved.extend(cards)
        queue.deck = deck
        queue.index = queue.total
        self._close_photo_dialog()
        self._finish_image_upload()

    def _save_photo_dialog(self) -> None:
        question = self._photo_entries["photo_question"].get().strip()
        answer = self._photo_entries["photo_answer"].get().strip()
        # Local making: meaning/question may stay blank —
        # the photo itself is the card content (v3.10.384).
        tags = parse_tag_input(self._photo_entries["photo_tags"].get())
        try:
            deck, card = self.state.add_photo_card(
                self._photo_image_path, question, answer, tags,
                placement=self._placement_name())
        except OSError:
            self._photo_hint.configure(
                text=self._t("photo_save_fail"))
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
        # A loaded-but-empty deck still counts as loaded: say
        # "已載入 0 張卡" instead of claiming nothing was opened
        # (v3.7.7).  Only a truly unopened state is no_deck.
        if self.state.cards or self.state.deck_paths:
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
        # v3.10.408: every empty scope names itself and the
        # next step, like mobile; missed/leeches/due used to
        # get the generic scope message.
        self._flash_summary(self._t({
            "favorites": "starred_empty",
            "mistakes": "mistakes_empty",
            "missed": "missed_empty",
            "leeches": "leeches_empty",
            "due": "due_empty",
        }.get(mode, "scope_empty")), kind="warning")

    def _start_starred(self) -> None:
        """One-tap starred-only practice (quick entry)."""
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        count = len(self.state.practice_cards(
            "favorites", self._selected_tag()))
        if not count:
            self._flash_summary(self._t("starred_empty"), kind="warning")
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
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        count = len(self.state.practice_cards(
            "mistakes", self._selected_tag()))
        if not count:
            self._flash_summary(self._t("mistakes_empty"), kind="warning")
            return
        self._mode_index = MODES.index("mistakes")
        self.seg_mode.select(self._mode_index, animate=False)
        self.badge_mode.set_icon(CONTROL_ICONS["mode_mistakes"])
        if self._adjust_open:
            self._toggle_adjust()
        self._start_session("slide", 1)
        self._refresh_summary()
        # v3.10.444: Shuffle reshuffles the session, so
        # do not still announce weakest-first.
        shuffled = bool(getattr(self, "var_shuffle", None)
                        and self.var_shuffle.get())
        self._flash_summary(self._t(
            "mistakes_started_shuffled" if shuffled
            else "mistakes_started", count=count))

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
                type_mode=bool(self.var_type.get()),
                scheduler_algorithm=self.scheduler_algorithm,
                fsrs_retention=self.fsrs_retention,
                fsrs_scale=self.fsrs_scale)
        else:
            self.session = self.state.start_session(
                mode=self._selected_mode(),
                tag=self._selected_tag(),
                shuffle=bool(self.var_shuffle.get()),
                reverse=bool(self.var_reverse.get()),
                type_mode=bool(self.var_type.get()),
                scheduler_algorithm=self.scheduler_algorithm,
                fsrs_retention=self.fsrs_retention,
                fsrs_scale=self.fsrs_scale,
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
        # Content-driven type (v3.8.2): measure the prompt and
        # answer chunks (labels/tags/hints don't count) and
        # step the sizes down before inserting, so the first
        # paint already wraps at the final size.
        question_units = answer_units = 0
        for chunk in chunks:
            text, tag = chunk[0], chunk[1]
            if text.startswith("\0"):
                continue
            if tag in (None, "display_body"):
                question_units += card_content_units(text)
            elif tag == "answer":
                answer_units += card_content_units(text)
        (self._content_qsize,
         self._content_asize) = card_type_sizes(
             question_units, answer_units)
        self._apply_card_type()
        self.txt_card.configure(state="normal")
        for canvas, _glyph, _colour in self._card_icons:
            canvas.destroy()
        self._card_icons = []
        for widget, _image in self._card_photos:
            widget.destroy()
        self._card_photos = []
        self.txt_card.delete("1.0", "end")
        for mark in ("answer_label", "hint_label"):
            try:
                self.txt_card.mark_unset(mark)
            except Exception:
                pass
        for chunk in chunks:
            text, tag = chunk[0], chunk[1]
            md_styles = chunk[2] if len(chunk) > 2 else ()
            if text.startswith("\0mark:"):
                # Zero-width anchor (answer label) for scrolling.
                name = text[len("\0mark:"):]
                self.txt_card.mark_set(name, "end-1c")
                self.txt_card.mark_gravity(name, "left")
                continue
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
                occ = md_styles if isinstance(md_styles, tuple) \
                    and md_styles and isinstance(md_styles[0], dict) \
                    else ()
                image = load_tk_photo(
                    path, max_w, max_h, background=COLORS["card"],
                    occlusions=occ, cover=COLORS["panel"],
                    accent=COLORS["accent"])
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
                  secondary=icon_secondary(faded, COLORS["card"]))

    def _content_chunks(self, text: str, source: str,
                        tag: Optional[str],
                        occlusions=()) -> list[tuple[str, Optional[str]]]:
        """Card content as chunks, photos embedded where Markdown puts
        them; surrounding text keeps its tag, photos resolve relative
        to the deck file the card came from.  ``occlusions`` (v3.10.36)
        ride on the first photo chunk only, like the mobile overlay
        covering the first card image."""
        chunks: list[tuple] = []
        pending_occ = tuple(occlusions or ())
        # The {{occ:...:label}} syntax itself (and its label, often
        # the answer) must never render as prompt text.
        text = flashdrill.strip_occlusions(text)
        for segment in flashdrill.split_image_segments(text):
            if segment[0] == "text":
                if segment[1].strip():
                    # v3.5 Markdown formatting -> styled sub-chunks.
                    for md in flashdrill.markdown_segments(
                            segment[1].strip("\n")):
                        if md["kind"] == "image":
                            path = flashdrill.resolve_image_path(
                                source, md["src"])
                            if path:
                                chunks.append(
                                    (f"\0photo:{path}", tag, pending_occ))
                                pending_occ = ()
                            else:
                                chunks.append(
                                    (f"[{md['src']}]\n", "muted"))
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
                    chunks.append((f"\0photo:{path}", tag, pending_occ))
                    pending_occ = ()
        if not chunks:
            chunks.append(("\n", tag))
        return chunks

    def _scroll_to_answer_label(self, deferred: bool = False) -> None:
        self._scroll_to_card_mark("answer_label", deferred)

    def _scroll_to_card_mark(self, mark: str,
                             deferred: bool = False) -> None:
        """Reveal/hint scrolls to its label, not the card end.

        Short cards stay at the top (question + answer both
        visible).  Long cards scroll just enough to park the
        label ~35% down the viewport, so the tail of the
        question stays on screen above it and the new content
        starts below — never see("end"), which hid the question
        entirely behind a long answer, and never a fixed
        fraction, which left the hint off-screen behind a long
        question (v3.8.2).  The flip/fade animation rewraps
        the text as the card width changes, so one
        token-guarded re-scroll after it settles lands the
        label precisely.
        """
        txt = self.txt_card
        try:
            txt.update_idletasks()
            if mark not in txt.mark_names():
                return
            height = txt.winfo_height()
            if height <= 1:
                return
            label_y = txt.count("1.0", mark, "ypixels")[0]
            total = txt.count("1.0", "end", "ypixels")[0]
            if total <= height or label_y <= height * 0.62:
                txt.yview_moveto(0.0)
            else:
                # +32 compensates the text pady/spacing that
                # count(ypixels) and bbox measure differently.
                desired_top = label_y - height * 0.35 + 32
                top = clamp(desired_top, 0.0,
                            max(0.0, total - height))
                txt.yview_moveto(top / total if total else 0.0)
        except Exception:
            return
        if deferred:
            return
        self._answer_scroll_token = getattr(
            self, "_answer_scroll_token", 0) + 1
        token = self._answer_scroll_token
        session = self.session
        card = session.current if session is not None else None
        card_id = card.id if card is not None else None

        def settle():
            current = self.session
            if token != self._answer_scroll_token \
                    or current is None:
                return
            if mark == "answer_label" and not current.revealed:
                return
            if mark == "hint_label" and (
                    not current.hint_shown or current.revealed):
                return
            now_card = current.current
            if (now_card.id if now_card is not None else None) \
                    != card_id:
                return  # graded/next already: do not yank scroll
            self._scroll_to_card_mark(mark, deferred=True)
        try:
            self._after(380, settle)
        except Exception:
            pass

    def _render_current(self) -> None:
        session = self.session
        if not self.state.cards:
            if self.state.deck_paths:
                text = self._t(
                    "empty_deck", files=len(self.state.deck_paths))
            else:
                text = self._t("no_deck")
            self._set_card_text([(text, "body")])
            return
        if session is None:
            self._set_card_text([(self._t("no_cards"), "body")])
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
            # v3.10.36: desktop occlusion covers, hidden until
            # reveal exactly like mobile; revealed re-render passes
            # none, so the covers come off.
            chunks.extend(self._content_chunks(
                prompt_text, card.source, None,
                occlusions=() if session.revealed else
                flashdrill.parse_occlusions(prompt_text)))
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
                shown_tags = card.tags
                if not session.revealed:
                    # v3.10.14: a tag containing the expected
                    # answer (#PARIS) leaked it before reveal.
                    # Punctuation-ignoring compare (v3.10.25):
                    # "#paris" must not leak the answer "Paris.".
                    folded = flashdrill._alnum_fold(session.expected)
                    shown_tags = [
                        tg for tg in card.tags
                        if not (folded and folded in
                                flashdrill._alnum_fold(tg))]
                if shown_tags:
                    chunks.append(("\n" + "   ".join(
                        "#" + tg.upper() for tg in shown_tags)
                        + "\n", "muted"))
            if flashdrill.is_leech(self.state.stats.get(card.id)):
                chunks.append((self._t("leech_badge") + "\n", "bad"))
            if session.hint_shown and not session.revealed:
                chunks.append(("\n", None))
                chunks.append(("\0mark:hint_label", None))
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
                chunks.append(("\0mark:answer_label", None))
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
                self._scroll_to_answer_label()
            elif session.hint_shown:
                # Park the hint label in view like the answer
                # label; a fixed fraction left it off-screen
                # behind a long question (v3.8.2).
                self._scroll_to_card_mark("hint_label")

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
        # v3.10.477: chrome already describes the new card
        # while the old one is still flipping/sliding out;
        # study input stays disabled until the swap lands.
        locked = self._card_input_locked()
        self.btn_reveal.configure(
            state="normal" if active and not locked
            and not session.revealed else "disabled")
        self.btn_reveal.set_icon(
            CONTROL_ICONS["reveal_done"]
            if active and session.revealed else CONTROL_ICONS["reveal"])
        self.btn_hint.configure(
            state="normal" if active and not locked
            and not session.revealed
            and not session.hint_shown else "disabled")
        self.btn_next.configure(
            state="normal" if active and not locked else "disabled")
        grade_state = ("normal" if active and not locked
                       and session.revealed else "disabled")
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
        fav_name = self._t("favorited" if fav else "favorite")
        self.btn_favorite.configure(
            state="normal" if card is not None and not locked
            else "disabled",
            text="", tooltip=fav_name, accessible_name=fav_name)
        self.btn_favorite.set_icon(
            CONTROL_ICONS["favorited" if fav else "favorite"],
            pulse=False)
        self.btn_undo.configure(
            state="normal" if session is not None and not locked
            and session.can_undo
            and self.practice_kind == "normal"
            and self.exam is None and not self._exam_finished
            else "disabled")
        if hasattr(self, "btn_speak_q"):
            self.btn_speak_q.configure(
                state="normal" if active and not locked
                else "disabled")
            self.btn_speak_a.configure(
                state="normal" if active and not locked
                and session.revealed else "disabled")
            if self.practice_kind in ("mc", "exam", "learn") \
                    and self._mc_current is not None:
                # Options are the answer path; reveal/grades would
                # let a pick be gamed after seeing the answer.
                self.btn_reveal.configure(state="disabled")
                for btn in self.grade_buttons:
                    btn.configure(state="disabled")
            if self.practice_kind == "learn":
                # v3.10.392: Learn is flip + self-grade (like
                # mobile) — reveal/grades/speak-answer must stay
                # usable; they were disabled here, leaving only
                # keyboard Space/1-4.  Hint/skip stay off.
                self.btn_hint.configure(state="disabled")
                self.btn_next.configure(state="disabled")
            if self.practice_kind == "test":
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
                    for btn, key in (
                            (self.btn_hint, "dictation_hint_btn"),
                            (self.btn_speak_q, "dictation_replay"),
                            (self.btn_speak_a, "dictation_slow")):
                        name = self._t(key)
                        btn.configure(
                            state="normal" if active and not locked
                            else "disabled",
                            text=name, tooltip=name,
                            accessible_name=name)
                elif self.practice_kind == "spell":
                    self.btn_hint.configure(state="disabled")
                    name = self._t("spell_replay")
                    self.btn_speak_a.configure(
                        state="normal" if active and not locked
                        else "disabled",
                        text=name, tooltip=name,
                        accessible_name=name)
                else:
                    self.btn_hint.configure(state="disabled")
                    self.btn_speak_a.configure(state="disabled")
            elif hasattr(self, "btn_speak_a"):
                self._refresh_icon_button_names()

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
        if self._card_input_locked():
            return  # next question not on screen yet (v3.10.477)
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
        if self._card_input_locked():
            return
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
        if self._card_input_locked():
            return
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

    def _scroll_card_key(self, event, keysym: str):
        """Page/arrow/Home/End scroll the long card (v3.8.2).

        Only when the main window owns the keyboard: typing
        fields keep their caret keys, list-like widgets keep
        their selection keys (their own bindings run before
        bind_all anyway), and the open adjust overlay scrolls
        instead of the card behind it.  Returns "break" only
        when the surface actually overflowed, so a short card
        leaves the key for whatever else might want it.
        """
        delta = card_scroll_delta(keysym)
        if delta is None or self._typing(event):
            return None
        widget = getattr(event, "widget", None)
        if widget is not getattr(self, "txt_card", None) \
                and isinstance(widget, (tk.Listbox, ttk.Combobox)):
            return None
        if getattr(self, "_adjust_open", False):
            target = getattr(self, "_adjust_canvas", None)
        elif getattr(self, "_summary_open", False):
            return None  # summary sheet floats over the card
        else:
            target = getattr(self, "txt_card", None)
        if target is None:
            return None
        try:
            first, last = target.yview()
            if last - first >= 0.999:
                return None  # everything already fits
            mode, amount = delta
            if mode == "end":
                target.yview_moveto(amount)
            else:
                target.yview_scroll(amount, mode)
        except Exception:
            return None
        return "break"


    # -- v3.6.2 keyboard shortcuts + ? sheet ---------------------------
    def _on_key_release(self, event) -> None:
        KEY_REPEAT_GUARD.release(
            getattr(event, "keysym", "") or "")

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
            # The widget died handling this very key (a sheet's
            # own <Escape> binding runs before bind_all): mark
            # it so the close action below cannot close a
            # second sheet for the same press (v3.7.5).
            top = None
        mods = shortcut_modifiers(getattr(event, "state", 0))
        ctrl, alt, shift = mods["ctrl"], mods["alt"], mods["shift"]
        popover = getattr(self, "_active_popover", None)
        popover_open = popover is not None and not popover._closed
        keysym = getattr(event, "keysym", "") or ""
        # One physical press is one action (v3.8.3): register
        # every press — typing, sheet and popover presses too —
        # so auto-repeat landing on another surface after the
        # first closes is still a repeat.  Scroll keys are the
        # exception below: holding PageDown keeps reading.
        repeat = KEY_REPEAT_GUARD.press(keysym)
        # Keypad keys report an empty/control char, so KP_1..4
        # used to miss the grade/option mapping entirely; the
        # keypad is the same keyboard (v3.8.2).  Fullwidth
        # chars fold to ASCII twins (v3.8.3).
        key = normalize_shortcut_key(
            keysym, getattr(event, "char", "") or "")
        if key == "space":
            key = " "
        options = bool(self._mc_current is not None
                       and getattr(self, "mc_frame", None) is not None
                       and self.mc_frame.winfo_ismapped())
        action = desktop_shortcut_action(
            key, typing=self._typing(event),
            options_visible=options, **mods)
        if repeat and action is not None:
            return "break"
        if popover_open:
            # Menu open: plain keys (Space/1-4/letters) belong to
            # it; its own Up/Down/Return/Escape bindings handle
            # navigation, nothing leaks to grade/reveal below.
            # App-level combos (Ctrl+F/N/Z, Shift+T/L) dismiss the
            # menu first instead of stacking a sheet/theme rebuild
            # over a live popover (v3.7.9).
            if action == "close":
                popover.close()
                return "break"
            if action in ("search", "new_card", "undo", "shortcuts",
                          "theme", "language") and top is self:
                popover.close()
            else:
                return "break"
        if action is None:
            # U = undo lives in the core mapping since
            # v3.10.446 (it was a desktop-only legacy here
            # while the phone ignored it).
            # Long-card reading keys (v3.8.2): the card surface
            # is takefocus=0, so PageDown/Down/Home/End belong
            # to it (or to the open adjust overlay) whenever no
            # sheet/popover/typing field owns the keyboard.
            # Auto-repeat scrolls on purpose.
            if top is self and not ctrl and not alt \
                    and not mods["meta"]:
                return self._scroll_card_key(event, keysym)
            return None
        if top is None:
            return "break" if action == "close" else None
        if top is not self:
            # A sheet/dialog owns the keyboard.  Esc was already
            # handled by the top sheet's own binding (closing
            # exactly that sheet); theme/language still work and
            # the open sheet syncs/reopens (v3.7.5).  The stats
            # page (a reading surface) takes a few more keys.
            if action == "close":
                return "break"
            if top is getattr(self, "_search_dialog", None) \
                    and action == "search":
                # Ctrl+F inside search refocuses + selects the
                # query instead of doing nothing (v3.7.9).
                entry = getattr(self, "_search_entry", None)
                if entry is not None:
                    entry.focus_set()
                    try:
                        entry.entry.selection_range(0, "end")
                        entry.entry.icursor("end")
                    except Exception:
                        pass
                return "break"
            if top is getattr(self, "_new_card_dialog", None) \
                    and action == "new_card":
                entries = getattr(self, "_new_card_entries", {})
                first = entries.get("new_card_question")
                if first is not None:
                    first.focus_set()
                return "break"
            if top is getattr(self, "_shortcuts_dialog", None) \
                    and action == "shortcuts":
                return "break"  # already looking at it
            if top in self._prune_sheet_stack() \
                    and action in ("theme", "language"):
                pass
            elif top is getattr(self, "_stats_page_window", None) \
                    and action in ("stats", "theme",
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
            elif self.session is not None \
                    and self.session.revealed:
                self._speak("answer",
                            rate=flashdrill.DICTATION_SLOW_RATE)
            else:
                # v3.10.14: slow-read before reveal reads the
                # question slowly, never the hidden answer.
                self._speak("question",
                            rate=flashdrill.DICTATION_SLOW_RATE)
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
        elif action == "choice":
            self._toggle_multiple_choice()
        elif action == "exam":
            self._open_exam_dialog()
        elif action == "match":
            self._open_match()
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
        elif action == "paste_photo":
            # Ctrl+V: the <Control-v> bind_all twin; whichever
            # binding runs first returns "break" after pasting,
            # so the picture is pasted once.  Typing never
            # resolves here (core keeps text paste).
            return self._on_paste_key(event,
                                      _repeat_checked=True)
        elif action == "new_card":
            self._open_new_card()
        elif action == "palette":
            self._open_search()
        elif action == "close":
            # One Esc hierarchy (v3.8.4, esc_layer): the
            # topmost surface only.  Summary/stats overlays
            # were missing — Esc over a finished round did
            # nothing, or closed adjust behind the summary.
            layer = esc_layer(
                sheet=self._top_sheet() is not None,
                summary=bool(getattr(self, "_summary_open", False)),
                stats=bool(getattr(self, "_stats_open", False)),
                adjust=bool(getattr(self, "_adjust_open", False)),
                toast=bool(getattr(self, "_toast_text", "")))
            if layer == "sheet":
                self._close_top_sheet()
            elif getattr(self, "_shortcuts_dialog", None) is not None:
                self._close_shortcuts()
            elif getattr(self, "_stats_page_window",
                         None) is not None:
                try:
                    self._stats_page_window.destroy()
                except Exception:
                    pass
                self._stats_page_window = None
            elif layer == "summary":
                self._hide_summary()
            elif layer == "stats":
                self._toggle_stats()
            elif layer == "adjust":
                self._toggle_adjust()
            elif layer == "toast":
                self._dismiss_toast()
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
            "shortcuts_title", "640x760",
            reopen=self._open_shortcuts)
        self._shortcuts_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["shortcuts"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        window.bind("<KP_Prior>",
                    lambda _e: canvas.yview_scroll(-1, "pages"))
        window.bind("<KP_Next>",
                    lambda _e: canvas.yview_scroll(1, "pages"))
        close_btn = AnimatedButton(
            body, self.animator, text=self._t("cancel"),
            command=self._close_shortcuts, height=44, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"])
        close_btn.pack(fill="x", pady=(12, 0))
        window.bind("<Escape>", lambda _e: self._close_shortcuts() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", self._close_shortcuts)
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
    MORE_ROW_H = 52

    def _open_more(self) -> None:
        """Custom grouped sheet behind the toolbar More (⋯) pill.

        Everything that left the slim toolbar lives here, grouped
        as deck management / import & export / tools, in the same
        sheet style as the shortcuts sheet (never a native menu).
        Every row calls the exact callback its old toolbar or
        adjust-panel button called; the sheet closes first so the
        target sheet/panel never opens underneath it.

        v3.7.5: the grouped cards get an explicit height and the
        groups scroll between the fixed header and the fixed
        Cancel button.  RoundedPanel is pack_propagate(False)
        with height=0 by default, so a card packed without a
        height collapsed to 1 px and all 16 rows were invisible.
        """
        existing = getattr(self, "_more_dialog", None)
        if existing is not None:
            try:
                existing.lift()
                self._grab_top_sheet(existing)
                return
            except Exception:
                self._more_dialog = None
        window, body, header = self._sheet_dialog(
            "more", "560x720", reopen=self._open_more,
            sync_language=self._sync_more_language)
        self._more_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["more"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
                ("more_start", "start", self._more_start),
                ("adjust", "adjust", self._toggle_adjust),
                ("stats", "stats", self._open_stats_page),
                ("check", "check", self._show_check),
                ("shortcuts_title", "shortcuts",
                 self._open_shortcuts),
                ("theme_more", "theme", self._open_theme_picker),
            )),
        )
        scroll_frame = tk.Frame(body, bg=COLORS["panel"])
        scroll_frame.pack(fill="both", expand=True)
        canvas = tk.Canvas(scroll_frame, bg=COLORS["panel"],
                           highlightthickness=0, bd=0, takefocus=0)
        scrollbar = tk.Scrollbar(
            scroll_frame, orient="vertical", command=canvas.yview,
            width=SCROLLBAR_W, bg=COLORS["track"],
            troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, takefocus=0)
        style_scrollbar(scrollbar, COLORS["panel"])
        autohide_scrollbar(canvas, scrollbar)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self._more_canvas = canvas
        content = tk.Frame(canvas, bg=COLORS["panel"])
        content_id = canvas.create_window(
            (0, 0), window=content, anchor="nw")

        def _layout(_event=None):
            try:
                canvas.itemconfigure(
                    content_id, width=max(10, canvas.winfo_width()))
                canvas.configure(scrollregion=canvas.bbox("all"))
            except Exception:
                pass
        content.bind("<Configure>", _layout)
        canvas.bind("<Configure>", _layout)

        def _wheel(event):
            delta = getattr(event, "delta", 0)
            step = -1 if delta > 0 or getattr(event, "num", 0) == 4 \
                else 1
            canvas.yview_scroll(step, "units")
            return "break"
        window.bind("<MouseWheel>", _wheel)
        window.bind("<Button-4>", _wheel)
        window.bind("<Button-5>", _wheel)
        window.bind("<Prior>", lambda _e: canvas.yview_scroll(
            -1, "pages") or "break")
        window.bind("<Next>", lambda _e: canvas.yview_scroll(
            1, "pages") or "break")
        window.bind("<KP_Prior>", lambda _e: canvas.yview_scroll(
            -1, "pages") or "break")
        window.bind("<KP_Next>", lambda _e: canvas.yview_scroll(
            1, "pages") or "break")

        self._more_buttons = []
        self._more_group_labels = []
        for group_index, (group_key, items) in enumerate(groups):
            title = self._t(group_key)
            label = tk.Label(
                content, text=letterspace(title),
                bg=COLORS["panel"], fg=COLORS["muted"],
                font=(text_font_family(title, FONT_SEMIBOLD,
                                       FONT_CJK),
                      TYPE_SCALE["label"],
                      "bold" if contains_cjk(title)
                      else "normal"))
            label.pack(anchor="w",
                       pady=(10 if group_index == 0 else 18, 8))
            self._more_group_labels.append((group_key, label))
            # A real menu: one grouped rounded card, full-width
            # rows (icon + label + chevron), like iOS Settings.
            # Explicit height (v3.7.5): RoundedPanel does not
            # propagate its content size, so without this the
            # card collapses to 1 px.  Overhead is the panel
            # inset (6 top + 8 shadow + 6 bottom = 20) plus each
            # 44 px row with its 2 px vertical padding.
            card = RoundedPanel(
                content, radius=RADIUS["menu"], bg=COLORS["panel"],
                inset=6,
                height=20 + len(items) * (self.MORE_ROW_H + 4))
            card.pack(fill="x")
            for label_key, icon_key, command in items:
                def run(cmd=command):
                    # Navigating elsewhere abandons a pending
                    # photo-sheet resume (Gemini key detour).
                    self._gemini_resume_photo = False
                    self._close_more()
                    cmd()
                btn = AnimatedButton(
                    card.inner, self.animator,
                    text=self._t(label_key), command=run,
                    height=self.MORE_ROW_H,
                    # Concentric with the group card (menu radius
                    # minus its 6 px inset), not a stray literal.
                    radius=concentric_radius(RADIUS["menu"], 6),
                    align="left", chevron=True,
                    fill=COLORS["card"], bg=COLORS["panel"],
                    icon=CONTROL_ICONS.get(icon_key, icon_key),
                    chip_color=MORE_CHIP_COLORS.get(icon_key))
                btn.pack(fill="x", pady=2)
                self._more_buttons.append((label_key, btn))
            if UI_SCALE != 1.0:
                card.configure(
                    height=scaled_px(20) + len(items) * (
                        scaled_px(self.MORE_ROW_H) + scaled_px(4)))
        # Gemini key (mobile parity): password field, saved to
        # this device only as it is typed; never in settings,
        # backups or share packs.
        key_title = self._t("gemini_key")
        key_label = tk.Label(
            content, text=key_title, bg=COLORS["panel"],
            fg=COLORS["muted"], wraplength=460, justify="left",
            font=self._ui_font(key_title, 11))
        key_label.pack(anchor="w", pady=(18, 6))
        self._more_group_labels.append(("gemini_key", key_label))
        key_entry = RoundedEntry(
            content, font=(FONT_CJK, 13), height=44,
            fill=COLORS["card"], bg=COLORS["panel"],
            radius=RADIUS["input"] + 4)
        key_entry.pack(fill="x")
        key_entry.entry.configure(show="•")
        existing_key = self._gemini_key()
        if existing_key:
            key_entry.insert(0, existing_key)
        self._gemini_key_entry = key_entry

        def save_key(_event=None):
            try:
                save_gemini_key(
                    key_entry.get(),
                    gemini_key_path(self.settings_file))
            except OSError:
                pass
        key_entry.bind("<KeyRelease>", save_key)
        key_entry.bind("<FocusOut>", save_key)
        tk.Frame(content, bg=COLORS["panel"], height=6).pack(fill="x")
        # Cancel pinned to the bottom, outside the scroll area,
        # but created last so Tab walks the menu rows first and
        # reaches Cancel last, as drawn (v3.7.7).
        close_btn = AnimatedButton(
            body, self.animator, text=self._t("cancel"),
            command=self._close_more, height=44, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"])
        # Reserve the scrollbar gutter: the scrolled group cards
        # end SCROLLBAR_W short of the body edge, and Cancel now
        # ends on that same line instead of protruding (v3.8.0).
        close_btn.pack(fill="x", side="bottom", pady=(14, 0),
                       padx=(0, SCROLLBAR_W))
        self._more_close_btn = close_btn
        window.bind("<Escape>", lambda _e: self._close_more() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", self._close_more)
        window.update_idletasks()
        _layout()
        if self._more_buttons:
            self._more_buttons[0][1].focus_set()

    def _open_theme_picker(self) -> None:
        """Theme page behind one More row (v3.10.511, mobile
        parity): the 24 cards used to live inline in More,
        where a pick rebuilt the whole More window and the
        names repainted over each other.  One row opens this
        sheet; a pick rebuilds only it (registered reopen),
        ringed on the new theme."""
        existing = getattr(self, "_theme_dialog", None)
        if existing is not None:
            try:
                existing.lift()
                self._grab_top_sheet(existing)
                return
            except Exception:
                self._theme_dialog = None
        window, body, header = self._sheet_dialog(
            "theme", "560x720", reopen=self._open_theme_picker,
            sync_language=self._sync_theme_language)
        self._theme_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["theme"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        scroll_frame = tk.Frame(body, bg=COLORS["panel"])
        scroll_frame.pack(fill="both", expand=True)
        canvas = tk.Canvas(scroll_frame, bg=COLORS["panel"],
                           highlightthickness=0, bd=0, takefocus=0)
        scrollbar = tk.Scrollbar(
            scroll_frame, orient="vertical", command=canvas.yview,
            width=SCROLLBAR_W, bg=COLORS["track"],
            troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, takefocus=0)
        style_scrollbar(scrollbar, COLORS["panel"])
        autohide_scrollbar(canvas, scrollbar)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        content = tk.Frame(canvas, bg=COLORS["panel"])
        content_id = canvas.create_window(
            (0, 0), window=content, anchor="nw")

        def _layout(_event=None):
            try:
                canvas.itemconfigure(
                    content_id, width=max(10, canvas.winfo_width()))
                canvas.configure(scrollregion=canvas.bbox("all"))
            except Exception:
                pass
        content.bind("<Configure>", _layout)
        canvas.bind("<Configure>", _layout)

        def _wheel(event):
            delta = getattr(event, "delta", 0)
            step = -1 if delta > 0 or getattr(event, "num", 0) == 4 \
                else 1
            canvas.yview_scroll(step, "units")
            return "break"
        window.bind("<MouseWheel>", _wheel)
        window.bind("<Button-4>", _wheel)
        window.bind("<Button-5>", _wheel)
        # Theme picker (mobile parity): 24 themes in a roomy
        # 2-column menu, each with a real preview sample; tapping one
        # applies + persists instantly and the sheet reopens
        # in the new theme with that swatch ringed.
        pick_title = self._t("theme_pick")
        pick_label = tk.Label(
            content, text=letterspace(pick_title),
            bg=COLORS["panel"], fg=COLORS["muted"],
            font=(text_font_family(pick_title, FONT_SEMIBOLD,
                                   FONT_CJK),
                  TYPE_SCALE["label"],
                  "bold" if contains_cjk(pick_title)
                  else "normal"))
        pick_label.pack(anchor="w", pady=(18, 8))
        grid = tk.Frame(content, bg=COLORS["panel"])
        grid.pack(fill="x")
        for col in range(2):
            grid.columnconfigure(col, weight=1, uniform="theme")
        self._theme_swatches = []
        for index, swatch in enumerate(theme_swatches()):
            cell = tk.Canvas(
                grid, height=hit_height(104), bg=COLORS["panel"],
                highlightthickness=0, bd=0, takefocus=1,
                cursor="hand2")
            cell.grid(row=index // 2, column=index % 2,
                      sticky="ew", padx=6, pady=6)

            def draw(_event=None, cell=cell, swatch=swatch):
                try:
                    w, h = cell.winfo_width(), cell.winfo_height()
                    if w <= 4 or h <= 4:
                        return
                    cell.delete("all")
                    selected = self.theme == swatch["id"]
                    _round_rect(
                        cell, 1, 1, w - 2, h - 2, 16,
                        fill=COLORS["card"],
                        outline=COLORS["accent"] if selected
                        else COLORS["hairline"],
                        width=2 if selected else 1)
                    # Real preview: bg, card sample, accent button.
                    _round_rect(cell, 12, 12, w - 24, 52, 14,
                                fill=swatch["bg"],
                                outline=COLORS["hairline"], width=1)
                    _round_rect(cell, 22, 22, w - 44, 24, 10,
                                fill=swatch["panel"], outline="", width=0)
                    _round_rect(cell, 22, 50, 64, 10, 5,
                                fill=swatch["accent"], outline="", width=0)
                    label = swatch[
                        "en" if self.language == "en" else "zh"]
                    if selected:
                        # v3.10.396: filled check badge (mobile
                        # parity) so the picked theme reads at a
                        # glance, not a bare glyph after the name.
                        _round_rect(cell, w - 38, 10, 26, 26, 13,
                                    fill=COLORS["accent"],
                                    outline="", width=0)
                        cell.create_text(
                            w - 25, 23, text="✓",
                            fill=COLORS["accent_fg"],
                            font=self._ui_font("✓", 13,
                                               semibold=True))
                    cell.create_text(
                        14, h - 18, text=label, anchor="w",
                        fill=COLORS["fg"],
                        font=self._ui_font(label, 12, semibold=True))
                except Exception:
                    pass

            def pick(_event=None, theme_id=swatch["id"]):
                if _event is not None \
                        and pointer_chord_event(_event):
                    return None
                if _event is not None and getattr(
                        _event, "keysym", "") in (
                        "Return", "KP_Enter", "space") \
                        and not plain_key_event(_event):
                    return None
                self._set_theme(theme_id)
                return "break"

            cell.bind("<Configure>", draw)
            cell.bind("<ButtonRelease-1>", pick)
            cell.bind("<Return>", pick)
            cell.bind("<space>", pick)
            self._theme_swatches.append((swatch["id"], cell, draw))
        tk.Frame(content, bg=COLORS["panel"], height=6).pack(fill="x")
        close_btn = AnimatedButton(
            body, self.animator, text=self._t("cancel"),
            command=self._close_theme_picker, height=44, bold=True,
            radius=RADIUS["pill"], fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"])
        close_btn.pack(fill="x", side="bottom", pady=(14, 0),
                       padx=(0, SCROLLBAR_W))
        self._theme_close_btn = close_btn
        window.bind("<Escape>",
                    lambda _e: self._close_theme_picker()
                    if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW",
                        self._close_theme_picker)
        window.update_idletasks()
        _layout()

    def _sync_theme_language(self) -> None:
        """Redraw the open theme page in the new language."""
        if getattr(self, "_theme_dialog", None) is None:
            return
        for _theme_id, cell, draw in getattr(
                self, "_theme_swatches", []):
            try:
                if cell.winfo_exists():
                    draw()
            except Exception:
                pass
        close_btn = getattr(self, "_theme_close_btn", None)
        if close_btn is not None:
            try:
                if close_btn.winfo_exists():
                    close_btn.configure(text=self._t("cancel"))
            except Exception:
                pass

    def _close_theme_picker(self) -> None:
        window = getattr(self, "_theme_dialog", None)
        self._theme_dialog = None
        self._theme_swatches = []
        if window is not None:
            try:
                window.destroy()
            except Exception:
                pass

    def _sync_more_language(self) -> None:
        """Retitle the open More sheet in place (v3.7.5): same
        window, scroll position and focus, new language."""
        if getattr(self, "_more_dialog", None) is None:
            return
        for group_key, label in getattr(
                self, "_more_group_labels", []):
            try:
                if not label.winfo_exists():
                    continue
                title = self._t(group_key)
                label.configure(
                    text=title if group_key == "gemini_key"
                    else letterspace(title),
                    font=(text_font_family(
                        title, FONT_SEMIBOLD, FONT_CJK),
                        TYPE_SCALE["label"],
                        "bold" if contains_cjk(title)
                        else "normal"))
            except Exception:
                pass
        for label_key, btn in getattr(self, "_more_buttons", []):
            try:
                if btn.winfo_exists():
                    btn.configure(text=self._t(label_key))
            except Exception:
                pass
        close_btn = getattr(self, "_more_close_btn", None)
        if close_btn is not None:
            try:
                if close_btn.winfo_exists():
                    close_btn.configure(text=self._t("cancel"))
            except Exception:
                pass
        for _theme_id, cell, draw in getattr(
                self, "_theme_swatches", []):
            try:
                if cell.winfo_exists():
                    draw()
            except Exception:
                pass

    def _close_more(self) -> None:
        window = getattr(self, "_more_dialog", None)
        self._more_dialog = None
        self._gemini_key_entry = None
        if window is not None:
            try:
                window.destroy()
            except Exception:
                pass
        # Gemini key detour: the photo sheet that sent the
        # user here to paste a key comes back, queue intact.
        if getattr(self, "_gemini_resume_photo", False):
            self._gemini_resume_photo = False
            queue = getattr(self, "_image_queue", None)
            if queue is not None and queue.current is not None:
                self._open_photo_dialog(queue.current)

    def _check_typed(self) -> None:
        if self._card_input_locked():
            return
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
            self._flash_summary(self._t("typed_empty"), kind="warning")
            self.ent_typed.focus_set()
            return
        self.session.check_typed(self.ent_typed.get())
        self._show_current("flip")

    def _grade(self, grade: int) -> None:
        if self._card_input_locked():
            return  # answer not rendered yet (v3.10.477)
        if self.practice_kind == "learn" \
                and getattr(self, "learn", None) is not None \
                and self.session is not None \
                and self.session.revealed \
                and self.session.current is not None:
            self._commit_learn(self.session.current, grade >= 3)
            return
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
            self._warn_save_failed()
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
        elif self.exam is None and isinstance(record, dict) \
                and record.get("due"):
            # v3.10.412: next_review existed but was never shown;
            # say when this card comes back, in plain words.
            self._flash_summary(self._t(
                "next_review",
                when=flashdrill.next_review_label(
                    flashdrill.days_until_due(record), self.lang),
                due=record["due"]))
        if self.session.finished:
            if self.exam is not None:
                self._finish_exam()
            else:
                delay = 0 if self._reduce_motion else SLIDE_MS + 60
                self._after(delay, self._show_summary)

    # -- v3.4.0: TTS / multiple choice / exam / decks / backup --------
    def _speak(self, which: str, rate: float = 1.0) -> None:
        if self._card_input_locked():
            return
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
        # v3.10.14: the answer is speakable only after reveal
        # (typed spell/dictation handled above) — every caller,
        # button or shortcut, goes through this guard.
        if which == "answer" and not session.revealed:
            return
        text = session.prompt if which == "question" else session.expected
        if not flashdrill.speech_text(text):
            self._flash_summary(self._t("tts_empty"), kind="warning")
            return
        if not speak_text(text, rate=rate, on_error=lambda: self.after(
                0, lambda: self._flash_summary(
                    self._t("tts_unavailable"), kind="warning"))):
            self._flash_summary(self._t("tts_unavailable"), kind="warning")

    def _toggle_multiple_choice(self) -> None:
        if self.practice_kind == "mc":
            # Same-mode toggle is the normal exit — never
            # blocked unless an exam/test round is somehow
            # live alongside it; settle pending MC feedback
            # first so the answered card is graded, not dropped.
            if getattr(self, "exam", None) is not None \
                    or getattr(self, "test", None) is not None \
                    or getattr(self, "learn", None) is not None:
                self._assessment_blocked()
                return
            self._flush_mc_pending()
            if self.practice_kind == "mc":
                self._start_session("fade")
            return
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        # v3.10.426: ask only cards MC can actually build,
        # like mobile — probing only the first card refused
        # the whole mode when that one card was photo-only /
        # same-answer, and later unbuildable cards degraded
        # silently mid-session.
        practice = self._practice_cards()
        eligible = flashdrill.mc_buildable_cards(
            practice, self.state.cards,
            reverse=bool(self.var_reverse.get()))
        if not eligible:
            self._flash_summary(self._t("mc_unavailable"), kind="warning")
            return
        mc_skipped = len(practice) - len(eligible)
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
        self._start_session("fade", _kind="mc",
                            cards_override=eligible)
        if mc_skipped and self._mc_current is not None:
            self._flash_summary(
                self._t("mc_skipped", n=mc_skipped), kind="info")
        if self._mc_current is None and self.session is not None \
                and not self.session.finished:
            # Options vanished: fall back to a normal session
            # instead of stranding the user in a fake MC mode.
            self._flash_summary(self._t("mc_unavailable"), kind="warning")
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
            # v3.10.53: Learn is flip + self-grade, not MC.
            frame.pack_forget()
            self._mc_current = None
            self._set_option_actions(False)
            self._relayout_chrome(options=False)
            return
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
        # v3.10.456: the feedback title carries the correct
        # answer (truncated to 60 chars, with an ellipsis
        # since v3.10.482 so it never reads as the whole
        # answer); without a wrap
        # length one unbroken answer widened past a narrow
        # window instead of wrapping inside it.
        self.lbl_mc.configure(
            text=title, font=self._ui_font(title, 11),
            wraplength=max(240, self.winfo_width()
                           - 2 * SPACE["page"] - 16))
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
        if self._card_input_locked():
            return  # options arrived before the question card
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
        shown = self._mc_current["correct"]
        if len(shown) > 60:
            shown = shown[:59] + "…"
        self._mc_feedback = self._t("mc_correct") if correct else \
            self._t("mc_wrong", answer=shown)
        for i, btn in enumerate(self.mc_buttons):
            if i == self._mc_current["correct_index"]:
                btn.fill = COLORS["green"]
                btn.fg = on_solid_color(btn.fill)
            elif i == index:
                btn.fill = COLORS["red"]
                btn.fg = on_solid_color(btn.fill)
            btn.configure(state="disabled")
            btn._draw()
        self.lbl_mc.configure(
            text=self._mc_feedback,
            font=self._ui_font(self._mc_feedback, 12, semibold=True),
            wraplength=max(240, self.winfo_width()
                           - 2 * SPACE["page"] - 16))
        delay = flashdrill.mc_feedback_delay_ms(
            correct, self._reduce_motion)
        # v3.10.16: remember the pending commit so theme
        # rebuild / exam expiry / close can settle it instead
        # of silently dropping (or unlocking) the answer.
        token = self._mc_token
        kind = self.practice_kind
        exam, learn, test = self.exam, self.learn, self.test
        self._mc_pending = (card, correct, index, session,
                            token, kind, exam, learn, test)
        self._after(delay, lambda: self._commit_mc(
            card, correct, index, session=session, token=token,
            kind=kind, exam=exam, learn=learn, test=test))

    def _flush_mc_pending(self) -> None:
        pending = getattr(self, "_mc_pending", None)
        if pending is None:
            return
        self._mc_pending = None
        card, correct, index, session, token, kind, exam, \
            learn, test = pending
        self._commit_mc(card, correct, index, session=session,
                        token=token, kind=kind, exam=exam,
                        learn=learn, test=test)

    def _commit_mc(self, card, correct: bool,
                   index: int = -1, session=None, token=None,
                   kind=None, exam=None, learn=None,
                   test=None) -> None:
        if getattr(self, "_mc_pending", None) is not None and \
                self._mc_pending[0] is card:
            self._mc_pending = None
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
            self._warn_save_failed()
            self._refresh_mc_panel()
            self._update_buttons()
            return
        if self.exam is not None:
            # v3.10.481: the tap was expiry-checked in
            # _answer_mc; settle it even if the feedback pause
            # crossed the limit, like the phone (v3.10.12).
            self.exam.answer(card, correct, settle=True)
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
            # Normal exit (see MC toggle): flush first; the
            # flush may finish Learn, which already restarted
            # a normal session behind its report sheet.  A
            # live exam/test object still blocks the exit.
            if getattr(self, "exam", None) is not None \
                    or getattr(self, "test", None) is not None:
                self._assessment_blocked()
                return
            self._flush_mc_pending()
            if self.practice_kind == "learn":
                # v3.10.392: record missed unmastered cards
                # (Again) on early exit so the mistake book
                # collects them, like mobile exitLearn.
                if self.learn is not None:
                    for card in self.learn.report().get(
                            "missed_cards", []):
                        record = self.state.stats.setdefault(
                            card.id, {
                                "right": 0, "wrong": 0,
                                "ease": flashdrill.DEFAULT_EASE,
                                "interval": 0, "reps": 0,
                                "due": None,
                                "last_reviewed": None})
                        record["question"], record["answer"] = \
                            card.question, card.answer
                        flashdrill.schedule_update(
                            record, 1,
                            algorithm=self.scheduler_algorithm,
                            retention=self.fsrs_retention,
                            scale=getattr(
                                self, "fsrs_scale", 1.0))
                        flashdrill.record_review_day(
                            self.state.daily, 1)
                    self._save_stats_quiet()
                self._start_session("fade")
            return
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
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
        # v3.10.392: flip + self-grade needs no distractors —
        # a single card can start Learn, like mobile.
        if not round_cards or question is None:
            self._flash_summary(self._t("learn_unavailable"), kind="warning")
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
            daily=self.state.daily,
            scheduler_algorithm=self.scheduler_algorithm,
            fsrs_retention=self.fsrs_retention,
            fsrs_scale=getattr(self, "fsrs_scale", 1.0))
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
            flashdrill.schedule_update(
                record, event["grade"],
                algorithm=self.scheduler_algorithm,
                retention=self.fsrs_retention,
            scale=getattr(self, "fsrs_scale", 1.0))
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
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        lines = [self._t(
            "learn_done", mastered=report["mastered"],
            total=report["total"],
            accuracy=f"{report['accuracy']:.0%}",
            elapsed=flashdrill.exam_elapsed_label(
                report["elapsed_seconds"], self.language))]
        for card in report["still_learning"][:12]:
            # v3.10.483: a photo side labels as a photo here
            # too, not a blank before the arrow.
            q = flashdrill.strip_occlusions(
            flashdrill.strip_images(card.question)) \
                .replace("\n", " ").strip() or (
                    "（照片）" if flashdrill.extract_images(
                        card.question) else "")
            a = flashdrill.strip_occlusions(
            flashdrill.strip_images(card.answer)) \
                .replace("\n", " ").strip() or (
                    "（照片）" if flashdrill.extract_images(
                        card.answer) else "")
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
        if self.practice_kind == mode:
            # Normal exit for this typed mode (even if the
            # typed session object is already gone); other
            # rounds — exam/test/learn/MC/other typed — are
            # guarded below instead of silently abandoned,
            # and a live exam/test/learn object blocks even
            # this exit path.
            if getattr(self, "exam", None) is not None \
                    or getattr(self, "test", None) is not None \
                    or getattr(self, "learn", None) is not None:
                self._assessment_blocked()
                return
            self._flush_mc_pending()
            if self.practice_kind == mode:
                self._start_session("fade")
            return
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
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
                else "write_unavailable"), kind="warning")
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
            daily=self.state.daily,
            scheduler_algorithm=self.scheduler_algorithm,
            fsrs_retention=self.fsrs_retention,
            fsrs_scale=getattr(self, "fsrs_scale", 1.0))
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
        if not speak_text(text, rate=rate, on_error=lambda: self.after(
                0, lambda: self._flash_summary(self._t(
                    "dictation_no_tts"
                    if self.practice_kind == "dictation"
                    else "tts_unavailable"), kind="warning"))):
            self._flash_summary(self._t(
                "dictation_no_tts"
                if self.practice_kind == "dictation"
                else "tts_unavailable"), kind="warning")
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
            flashdrill.schedule_update(
                record, event["grade"],
                algorithm=self.scheduler_algorithm,
                retention=self.fsrs_retention,
            scale=getattr(self, "fsrs_scale", 1.0))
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
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        lines = [self._t(
            "typed_done", done=report["completed"],
            total=report["total"],
            accuracy=f"{report['accuracy']:.0%}",
            elapsed=report["elapsed_text"])]
        for card in report["missed_cards"][:12]:
            q = flashdrill.strip_occlusions(
            flashdrill.strip_images(card.question)) \
                .replace("\n", " ").strip()
            a = flashdrill.strip_occlusions(
            flashdrill.strip_images(card.answer)) \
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
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        if self._test_dialog is not None:
            self._test_dialog.lift()
            return
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        counts = flashdrill.test_kind_counts(
            self._test_source_cards(), pool=self.state.cards)
        if not any(counts.values()):
            self._flash_summary(self._t("test_unavailable"), kind="warning")
            return
        window, body, header = self._sheet_dialog(
            "test_title", "560x560")
        self._test_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["test"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)

    def _start_test(self, count: int, kinds: list) -> bool:
        paper = flashdrill.build_test_paper(
            self._test_source_cards(), count=count, kinds=kinds,
            pool=self.state.cards, rng=random.Random())
        if not paper:
            self._flash_summary(self._t("test_unavailable"), kind="warning")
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
            daily=self.state.daily,
            scheduler_algorithm=self.scheduler_algorithm,
            fsrs_retention=self.fsrs_retention,
            fsrs_scale=getattr(self, "fsrs_scale", 1.0))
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
        flashdrill.schedule_update(
                record, event["grade"],
                algorithm=self.scheduler_algorithm,
                retention=self.fsrs_retention,
            scale=getattr(self, "fsrs_scale", 1.0))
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
        shown = event["correct_answer"]
        if len(shown) > 60:
            shown = shown[:59] + "…"
        self._test_feedback = self._t("mc_correct") \
            if event["correct"] else self._t(
                "mc_wrong", answer=shown)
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
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
            **inactive_selection_colors(),
            bd=0, padx=18, pady=14, spacing2=4)
        review.pack(fill="both", expand=True, pady=(0, 12))
        review.vbar.configure(
            bg=COLORS["track"], troughcolor=COLORS["card"],
            activebackground=COLORS["faint"], highlightthickness=0,
            bd=0, width=SCROLLBAR_W, takefocus=0)
        style_scrollbar(review.vbar, COLORS["card"])
        autohide_scrollbar(review, review.vbar)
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
                    daily=self.state.daily,
            scheduler_algorithm=self.scheduler_algorithm,
            fsrs_retention=self.fsrs_retention,
            fsrs_scale=getattr(self, "fsrs_scale", 1.0))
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
        if self._assessment_blocked():
            return
        if self._blocks_dialog is not None:
            self._blocks_dialog.lift()
            return
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        game = flashdrill.BlocksGame(self._practice_cards(),
                                     rng=random.Random())
        if not game.pool:
            self._flash_summary(self._t("blocks_unavailable"), kind="warning")
            return
        self._blocks_game = game
        window, body, header = self._sheet_dialog(
            "blocks_title", "760x760")
        self._blocks_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["blocks"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        self._blocks_status = tk.Label(
            body, bg=COLORS["panel"], fg=COLORS["muted"])
        self._blocks_status.pack(pady=(14, 4))
        self._blocks_canvas = tk.Canvas(
            body, height=400, bg=COLORS["card"],
            highlightthickness=0, bd=0)
        self._blocks_canvas.pack(fill="both", expand=True,
                                 pady=(6, 4))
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
        window.bind("<Escape>", lambda _e: self._close_blocks() if close_key_event(_e) else None)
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
            self._flash_summary(self._t("blocks_unavailable"), kind="warning")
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
        return self._save_settings_quiet()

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
            # v3.10.605: lives were hearts in the status
            # line only; say how many are left in words.
            self._set_blocks_feedback(
                self._t("blocks_landed",
                        answer=event["expected"]) + " · " +
                self._t("blocks_lives_left",
                        n=max(0, game.lives)), "bad")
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
        if self._assessment_blocked():
            return
        if self._match_dialog is not None:
            self._match_dialog.lift()
            return
        if not self._practice_cards():
            self._flash_scope_empty()
            return
        game = flashdrill.MatchGame(self._practice_cards(),
                                    rng=random.Random())
        if game.pairs < 2:
            self._flash_summary(self._t("match_unavailable", pairs=game.pairs), kind="warning")
            return
        self._match_game = game
        window, body, header = self._sheet_dialog(
            "match_title", "860x780")
        self._match_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["match"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        window.bind("<Escape>", lambda _e: self._close_match() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", self._close_match)
        self._build_match_tiles()
        self._match_tick()

    def _restart_match(self) -> None:
        game = flashdrill.MatchGame(self._practice_cards(),
                                    rng=random.Random())
        if game.pairs < 2:
            self._close_match()
            self._flash_summary(self._t("match_unavailable", pairs=game.pairs), kind="warning")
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
        rows = (len(self._match_game.tiles) + 2) // 3
        for row in range(rows):
            self._match_grid.grid_rowconfigure(
                row, weight=1, uniform="match-row")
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

        def mark(tile_id, marker):
            # v3.10.474: state in a glyph too, not fill colour
            # alone (selected/matched/wrong were accent/green/
            # red only).  The original tile text is restored
            # verbatim when the marker clears.
            btn = self._match_tiles[tile_id]
            text = game._by_tile[tile_id]["text"]
            btn.configure(
                text=(marker + " " + text) if marker else text)
            return btn

        if result == "selected":
            btn = mark(tile["tile_id"], "●")
            btn.fill, btn.fg = COLORS["accent"], COLORS["accent_fg"]
            btn._draw()
        elif result == "deselected":
            btn = mark(tile["tile_id"], "")
            btn.fill, btn.fg = COLORS["card"], COLORS["fg"]
            btn._draw()
        elif result == "same_kind":
            other = mark(event["other_tile_id"], "")
            other.fill, other.fg = COLORS["card"], COLORS["fg"]
            other._draw()
            btn = mark(event["tile_id"], "●")
            btn.fill, btn.fg = COLORS["accent"], COLORS["accent_fg"]
            btn._draw()
            self._match_done_label.configure(
                text=self._t("match_same_kind"))
        elif result == "matched":
            for tile_id in (event["tile_id"], event["other_tile_id"]):
                btn = mark(tile_id, "✓")
                btn.fill = COLORS["green"]
                btn.fg = on_solid_color(btn.fill)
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
                btn = mark(tile_id, "✗")
                btn.fill = COLORS["red"]
                btn.fg = on_solid_color(btn.fill)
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
                        b.configure(text=tile["text"])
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
        if previous is not None and previous <= 0:
            previous = None  # v3.10.480: 0 = never played
        is_record = previous is None \
            or report["elapsed_seconds"] < float(previous)
        if is_record:
            self.settings[key] = report["elapsed_seconds"]
            is_record = self._save_settings_quiet()
        best = float(self.settings[key])
        minutes = int(best) // 60
        best_text = f"{minutes}:{best - minutes * 60:04.1f}"
        text = self._t("match_done", time=flashdrill.exam_elapsed_label(
                           report["elapsed_seconds"], self.language),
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
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        if self._exam_dialog is not None:
            self._exam_dialog.lift()
            return
        # v3.10.515: available is questions the exam can
        # actually ask (buildable, counted once each), like
        # the phone — it used to count every card in scope,
        # so the sheet promised more questions than the
        # exam could draw and opened even when none could
        # be asked at all.
        practice = self._practice_cards()
        available = len({
            card.id for card in flashdrill.mc_buildable_cards(
                practice, self.state.cards,
                reverse=bool(self.var_reverse.get()))})
        if not available:
            if practice:
                self._flash_summary(self._t("mc_unavailable"),
                                    kind="warning")
            else:
                self._flash_scope_empty()
            return
        window, body, header = self._sheet_dialog("exam_title", "520x460")
        self._exam_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["exam"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        entries = {}
        # Default to the whole scope when it is smaller than the
        # usual 20, so the sheet never opens pre-invalid (v3.8.1).
        for key, default in (("exam_count", str(min(20, available))),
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

        # Scope size + valid ranges up front, then one hint line
        # that turns into the inline error (v3.8.1) — invalid
        # input keeps the sheet open instead of silently
        # becoming 20 questions / 10 minutes.
        hint = tk.Label(body, bg=COLORS["panel"],
                        fg=COLORS["muted"], justify="left",
                        wraplength=440)
        available_text = self._t("exam_available", count=available)
        hint.configure(text=available_text,
                       font=self._ui_font(available_text, 12))
        hint.pack(anchor="w", pady=(14, 0))
        self._exam_entries = entries
        self._exam_hint = hint

        def close():
            self._exam_dialog = None
            window.destroy()

        def begin():
            count, minutes, error = parse_exam_config(
                entries["exam_count"].get(),
                entries["exam_minutes"].get(), available)
            if error:
                text = self._t("exam_invalid", count=available)
                hint.configure(text=text, fg=COLORS["red"],
                               font=self._ui_font(text, 12))
                field = exam_error_field(
                    entries["exam_count"].get(),
                    entries["exam_minutes"].get(), available)
                entries[field or "exam_count"].focus_set()
                return
            close()
            self._start_exam(count, minutes)

        for entry in entries.values():
            entry.bind("<Return>", lambda _e: begin()
                       if plain_key_event(_e) else None)
        actions = tk.Frame(body, bg=COLORS["panel"])
        actions.pack(fill="x", pady=(22, 0))
        start = AnimatedButton(
            actions, self.animator, text=self._t("exam_start"),
            command=begin, fill=COLORS["accent"],
            fg=COLORS["accent_fg"], bg=COLORS["panel"], height=50,
            bold=True, radius=RADIUS["pill"], icon=CONTROL_ICONS["exam"])
        start.pack(side="left", fill="x", expand=True, padx=(0, 10))
        cancel = AnimatedButton(
            actions, self.animator, text=self._t("cancel"),
            command=close, fill=COLORS["badge"], bg=COLORS["panel"],
            height=50, radius=RADIUS["pill"])
        cancel.pack(side="left", fill="x", expand=True)
        self._exam_start_btn = start
        self._exam_cancel_btn = cancel
        entries["exam_count"].focus_set()
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)

    def _start_exam(self, count: int = 20, minutes: float = 10) -> None:
        cards = self.state.select(
            self._selected_mode(), self._selected_tag(), shuffle=True)
        if not cards:
            self._flash_scope_empty()
            return
        # v3.10.14: de-dupe by id and verify EVERY card can
        # build MC options — probing only the first let later
        # ineligible cards degrade to reveal + self-grade.
        # v3.10.515: one counting pass (mc_buildable_cards,
        # like desktop MC and the phone exam) instead of
        # probing every card against the whole deck, which
        # froze the tap on large decks; duplicates still
        # count once, in the shuffled order select() gave.
        seen_ids, eligible = set(), []
        for cand in flashdrill.mc_buildable_cards(
                cards, self.state.cards,
                reverse=bool(self.var_reverse.get())):
            if cand.id in seen_ids:
                continue
            seen_ids.add(cand.id)
            eligible.append(cand)
        cards = eligible[:max(1, count)]
        if not cards:
            self._flash_summary(self._t("mc_unavailable"), kind="warning")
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
            daily=self.state.daily,
            scheduler_algorithm=self.scheduler_algorithm,
            fsrs_retention=self.fsrs_retention,
            fsrs_scale=getattr(self, "fsrs_scale", 1.0))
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
        # v3.10.515: urgency reads the real remaining time,
        # not the floored display seconds — int() truncation
        # announced "under a minute" / "last 10 seconds" up
        # to a second early (60.9s / 10.9s left), unlike the
        # phone bar.  The clock text still floors, both sides.
        remaining_exact = exam.remaining()
        remaining = int(remaining_exact)
        text = self._t(
            "exam_remaining",
            time=f"{remaining // 60}:{remaining % 60:02d}",
            current=min(exam.answered + 1, exam.total),
            total=exam.total)
        # v3.10.474: urgency in words too, not red alone
        # (the phone bar already appended these).
        warning_key = exam_time_warning_key(remaining_exact)
        if warning_key:
            text += " · ⚠ " + self._t(warning_key)
        # Quiet muted until the last minute, then red (v3.8.1):
        # a countdown that is always red teaches nobody to hurry.
        self.lbl_exam.configure(
            text=text, font=self._ui_font(text, 12),
            foreground=COLORS["red"]
            if exam_urgent(remaining_exact)
            else COLORS["muted"])
        if not self.btn_exam_exit.winfo_ismapped():
            self.btn_exam_exit.configure(text=self._t("exam_exit"))
            self.btn_exam_exit.pack(side="left", padx=(10, 0),
                                    pady=(2, 0))
        self._exam_after = self._after(250, self._exam_tick)

    def _exit_exam(self) -> None:
        """v3.10.53: an exam can always be left; unanswered
        cards are not scored, answered grades stand."""
        if getattr(self, "exam", None) is None:
            return
        self._flush_mc_pending()
        self.exam = None
        self.practice_kind = "normal"
        self._exam_finished = False
        self._mc_current = None
        self._mc_answered = False
        self._mc_token += 1
        if getattr(self, "_exam_after", None) is not None:
            try:
                self._cancel_after(self._exam_after)
            except Exception:
                pass
            self._exam_after = None
        self.lbl_exam.configure(text="")
        self.btn_exam_exit.pack_forget()
        self.mc_frame.pack_forget()
        self._set_option_actions(False)
        self._flash_summary(self._t("exam_exited"))
        self._start_session("fade")

    def _finish_exam(self, time_up: bool = False) -> None:
        self._flush_mc_pending()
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
        self.btn_exam_exit.pack_forget()
        self.mc_frame.pack_forget()
        self._set_option_actions(False)
        self._relayout_chrome(options=False)
        self._update_buttons()
        window, body, header = self._sheet_dialog(
            "exam_done_title", "640x620")
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["session_done"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        lines = []
        if time_up:
            lines.append(self._t("exam_time_up"))
        lines.append(self._t(
            "exam_score", score=report["score"],
            correct=report["correct"], total=report["total"],
            accuracy=f"{report['accuracy']:.0%}",
            elapsed=flashdrill.exam_elapsed_label(
                report["elapsed_seconds"], self.language)))
        # v3.10.424: all-correct used to show both "0 wrong
        # or unanswered" and "all correct" — say it once.
        if report["missed_cards"]:
            lines.append(self._t(
                "exam_missed",
                count=len(report["missed_cards"])))
        else:
            lines.append(self._t("exam_no_missed"))
        for card in report["missed_cards"][:12]:
            q = flashdrill.strip_occlusions(
            flashdrill.strip_images(card.question)) \
                .replace("\n", " ").strip()
            a = flashdrill.strip_occlusions(
            flashdrill.strip_images(card.answer)) \
                .replace("\n", " ").strip()
            # Ellipsis marks a cut instead of a silent chop, and
            # the overflow line says how many more are waiting
            # behind Retry missed (v3.8.1).
            q = q[:52] + "…" if len(q) > 52 else q
            a = a[:52] + "…" if len(a) > 52 else a
            lines.append(f"• {q} → {a}")
        overflow = len(report["missed_cards"]) - 12
        if overflow > 0:
            lines.append(self._t("exam_missed_more",
                                 count=overflow))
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
                    daily=self.state.daily,
            scheduler_algorithm=self.scheduler_algorithm,
            fsrs_retention=self.fsrs_retention,
            fsrs_scale=getattr(self, "fsrs_scale", 1.0))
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
                  if not (isinstance(self.state.stats.get(c.id), dict)
                          and self.state.stats[c.id].get("suspended") is True)
                  and flashdrill.is_due(self.state.stats.get(c.id)))
        return len(cards), due

    def _open_decks(self) -> None:
        if self._decks_dialog is not None:
            self._decks_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "decks_title", "700x720", reopen=self._open_decks)
        self._decks_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["decks"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        # Missing files never consume list slots, and the
        # list scrolls: the old ordered[:14] hid favourites
        # behind history/missing paths (v3.10.384).
        ordered = [(p, sec) for p, sec in ordered
                   if Path(p).exists()][:60]
        if not ordered:
            make_empty_state(
                body, self.animator, CONTROL_ICONS["decks"],
                self._t("decks_empty"), bg=COLORS["panel"]).pack(
                    fill="x")

        def close():
            self._decks_dialog = None
            window.destroy()

        scroll_frame = tk.Frame(body, bg=COLORS["panel"])
        scroll_frame.pack(fill="both", expand=True)
        canvas = tk.Canvas(scroll_frame, bg=COLORS["panel"],
                           highlightthickness=0, bd=0, takefocus=0)
        scrollbar = tk.Scrollbar(
            scroll_frame, orient="vertical", command=canvas.yview,
            width=SCROLLBAR_W, bg=COLORS["track"],
            troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, takefocus=0)
        style_scrollbar(scrollbar, COLORS["panel"])
        autohide_scrollbar(canvas, scrollbar)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        content = tk.Frame(canvas, bg=COLORS["panel"])
        content_id = canvas.create_window(
            (0, 0), window=content, anchor="nw")

        def _layout(_event=None):
            try:
                canvas.itemconfigure(
                    content_id, width=max(10, canvas.winfo_width()))
                canvas.configure(scrollregion=canvas.bbox("all"))
            except Exception:
                pass
        content.bind("<Configure>", _layout)
        canvas.bind("<Configure>", _layout)

        def _wheel(event):
            delta = getattr(event, "delta", 0)
            step = -1 if delta > 0 or getattr(event, "num", 0) == 4 \
                else 1
            canvas.yview_scroll(step, "units")
            return "break"
        window.bind("<MouseWheel>", _wheel)
        window.bind("<Button-4>", _wheel)
        window.bind("<Button-5>", _wheel)

        for path_text, section in ordered:
            path = Path(path_text)
            try:
                deck_cards = flashdrill.parse_deck(path)
            except Exception:
                deck_cards = []
            cards_n = len(deck_cards)
            due_n = sum(
                1 for c in deck_cards
                if not flashdrill.is_suspended_card(
                    self.state.stats, c)
                and flashdrill.is_due(self.state.stats.get(c.id)))
            mastery = flashdrill.mastery_summary(
                deck_cards, self.state.stats)
            block = tk.Frame(content, bg=COLORS["panel"])
            block.pack(fill="x", pady=5)
            row = tk.Frame(block, bg=COLORS["panel"])
            row.pack(fill="x")
            meta = self._deck_meta_text(cards_n, due_n)
            label = f"{path.name} · {meta} · {section}"
            cover = self._deck_cover(path_text)
            AnimatedButton(
                row, self.animator, text="",
                command=lambda p=path_text, n=path.name: (
                    close(), self._open_cover_sheet(
                        p, n, on_done=self._open_decks)),
                fill=cover["color_hex"],
                fg=on_solid_color(cover["color_hex"]),
                bg=COLORS["panel"], height=44, min_width=52,
                radius=RADIUS["pill"], icon=cover["icon"],
                icon_color=on_solid_color(cover["color_hex"]),
                tooltip=f"{self._t('cover_edit')}: {path.name}",
                accessible_name=f"{self._t('cover_edit')}: {path.name}"
                ).pack(side="left", padx=(0, 10))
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
                # v3.10.490: the clean cap is 50 — starring
                # one deck used to truncate a restored list
                # of 50 favourites to 20, silently un-starring
                # thirty decks.
                self.settings["favorite_decks"] = favs[:50]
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
            if mastery_text:
                tk.Label(block, text=mastery_text,
                         bg=COLORS["panel"],
                         fg=COLORS["muted"],
                         font=self._ui_font(
                             mastery_text, 11)).pack(
                             anchor="w", pady=(4, 3))
                self._mastery_bar(block, mastery).pack(fill="x")
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)

    def _backup_settings(self) -> dict:
        keep = ("language", "theme", "theme_light", "theme_dark",
                "reduce_motion", "daily_goal",
                "scheduler_algorithm", "fsrs_retention",
                # v3.10.384: optimizer scale rides along too
                # (phone already exported it; desktop dropped).
                "fsrs_scale",
                "deck_history", "favorite_decks", "folders",
                "study_plan", "sprint_best", "deck_covers",
                # v3.10.25: game bests ride along like
                # sprint_best; match bests are per-pair-count
                # keys (match_best_<pairs>), collected below.
                "blocks_best")
        settings = {k: self.settings[k] for k in keep
                    if k in self.settings}
        for key, value in self.settings.items():
            if str(key).startswith("match_best_"):
                settings[key] = value
        return settings

    def _export_backup(self) -> None:
        if self._assessment_blocked():
            return
        stamp = datetime.now().strftime("%Y%m%d")
        path = filedialog.asksaveasfilename(
            title=self._t("backup_title"),
            defaultextension=".json",
            initialfile=f"cardmark-backup-{stamp}.json",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if not path:
            return
        backup = self.state.make_backup(self._backup_settings())
        if not self._write_export(
                self._t("backup_title"), path,
                json.dumps(backup, indent=2, ensure_ascii=False)):
            return
        self._flash_summary(
            self._t("backup_exported", path=Path(path).name))

    def _import_backup(self) -> None:
        if self._assessment_blocked():
            return
        path = filedialog.askopenfilename(
            title=self._t("backup_title"),
            filetypes=[("JSON", "*.json"), ("All files", "*.*")])
        if not path:
            return
        try:
            backup = flashdrill.parse_backup(
                flashdrill.decode_text_bytes(Path(path).read_bytes()))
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
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        when = str(backup.get("exported_at") or "?")[:19] \
            .replace("T", " ")
        # v3.10.430: counts + dropped warning before choosing
        # (mobile parity) — overwrite was chosen blind, and a
        # partially damaged backup looked whole.
        summary = flashdrill.backup_summary(backup)
        text = self._t("backup_choose_mode", when=when,
                       decks=summary["decks"],
                       cards=summary["cards"],
                       stats=summary["stats"],
                       daily=summary["daily"])
        if summary["dropped"]:
            text += "\n\n" + self._t(
                "backup_dropped", n=summary["dropped"])
        if not summary["has_decks"]:
            text += "\n\n" + self._t("backup_no_decks")
        tk.Label(body, text=text, bg=COLORS["panel"], fg=COLORS["fg"],
                 font=self._ui_font(text, 13), justify="left",
                 wraplength=460).pack(anchor="w", pady=(20, 22))

        def apply(mode: str):
            # v3.10.544: 合併 / Merge is the same choice in
            # the settings union below, not only in merge.
            mode = flashdrill.clean_restore_mode(mode) or mode
            try:
                raw_settings = self.state.apply_backup(
                    backup, mode)
            except (OSError, ValueError) as error:
                self._show_notice(
                    self._t("backup_title"),
                    self._t("backup_bad", error=str(error)))
                return
            # v3.10.12: only keys actually in the backup — clean_
            # settings({}) defaults used to reset theme/language/
            # reduce-motion when restoring an old/mobile backup,
            # and daily_goal was exported but never restored.
            settings = clean_settings(raw_settings)
            # v3.10.509: a setting under a look-alike key
            # (Theme, DailyGoal) is present, not absent.
            raw_settings = flashdrill.canonical_settings(
                raw_settings)
            present = set(raw_settings)
            # Corrupt scheduler/FSRS/goal values must not heal
            # to defaults and overwrite the local setup; drop
            # them from adoption like mobile (v3.10.384).
            # v3.10.464: same for language/theme/reduce-motion
            # — a junk language healed to zh and a junk theme
            # to light, and an old backup with no language at
            # all flipped an English UI to Chinese because the
            # cleaned default was adopted unguarded below.
            if isinstance(raw_settings, dict):
                raw_algo = raw_settings.get("scheduler_algorithm")
                # v3.10.533: the displayed label
                # (依記憶調整 FSRS) restores as itself.
                if "scheduler_algorithm" in present and not \
                        flashdrill.scheduler_algorithm_setting_ok(
                            raw_algo):
                    present.discard("scheduler_algorithm")
                # v3.10.487: the goal adopts only a plain
                # integer spelling / finite number; the
                # float guard below let "30.5"/"1e2" in
                # and clean_daily_goal healed them to 20
                # over the local goal (phone dropped
                # every text goal instead).
                if "daily_goal" in present and not \
                        flashdrill.daily_goal_setting_ok(
                            raw_settings.get("daily_goal")):
                    present.discard("daily_goal")
                # v3.10.488: a junk study_plan (a string, a
                # list) adopted here and healed to no plan
                # over the local one; the phone drops a
                # non-object plan and keeps local.  Null
                # stays a legal clear, a dict restores.
                _plan = raw_settings.get("study_plan")
                if "study_plan" in present and \
                        _plan is not None and \
                        not isinstance(_plan, dict):
                    present.discard("study_plan")
                # v3.10.533: "95%" / "150%" restore as
                # themselves; a boolean is junk.
                for _key, _ok_fn in (
                        ("fsrs_retention",
                         flashdrill.retention_setting_ok),
                        ("fsrs_scale",
                         flashdrill.fsrs_scale_setting_ok)):
                    if _key in present and not _ok_fn(
                            raw_settings.get(_key)):
                        present.discard(_key)
                if flashdrill.clean_language(
                        raw_settings.get("language")) is None:
                    present.discard("language")
                # v3.10.510: the displayed name ("櫻吹雪粉"
                # / "dark") restores as itself, not dropped.
                if theme_id_or_none(
                        raw_settings.get("theme")) is None:
                    present.discard("theme")
                _light = theme_id_or_none(
                    raw_settings.get("theme_light"))
                if _light is None or _light in DARK_THEMES:
                    present.discard("theme_light")
                _dark = theme_id_or_none(
                    raw_settings.get("theme_dark"))
                if _dark not in DARK_THEMES:
                    present.discard("theme_dark")
                # v3.10.536: 開啟 / enabled restores like
                # the switch reads; junk still drops.
                if not flashdrill.appearance_switch_ok(
                        raw_settings.get("reduce_motion")):
                    present.discard("reduce_motion")
            # Mobile backups key folders/covers by deck id;
            # desktop keys them by file path.  Adopting them
            # replaced local folders/covers with dangling
            # references (mobile already guards the reverse).
            for key in ("language", "theme", "theme_light",
                        "theme_dark", "reduce_motion",
                        "daily_goal", "scheduler_algorithm",
                        "fsrs_retention", "fsrs_scale",
                        "deck_history",
                        "favorite_decks", "folders",
                        "study_plan", "sprint_best", "deck_covers"):
                if key in present and key in settings:
                    if mode == "merge" and key == "folders":
                        # Union by folder name; local folders
                        # are never replaced by a merge restore.
                        merged = flashdrill.clean_folders(
                            self.settings.get("folders"))
                        by_name = {flashdrill.deck_name_key(f["name"]): f
                                   for f in merged}
                        for folder in flashdrill.clean_folders(
                                settings[key]):
                            same = by_name.get(
                                    flashdrill.deck_name_key(
                                        folder["name"]))
                            if same is None:
                                merged.append(folder)
                                by_name[flashdrill.deck_name_key(
                                    folder["name"])] = folder
                            else:
                                for deck_key in folder["decks"]:
                                    if deck_key not in same["decks"]:
                                        same["decks"].append(deck_key)
                        # v3.10.485: clean the merged list like
                        # mobile mergeFoldersCovers — an
                        # incoming folder whose id collided
                        # with a local one (both folder-1)
                        # kept the duplicate id in settings.
                        self.settings[key] = \
                            flashdrill.clean_folders(merged)
                    elif mode == "merge" and key == "deck_covers":
                        # Local covers first, incoming fills
                        # the rest (mobile mergeFoldersCovers
                        # order): incoming-first meant a full
                        # incoming map ate the whole cap and
                        # the clean after restore dropped
                        # every local-only cover (v3.10.486).
                        covers = dict(
                            flashdrill.clean_deck_covers(
                                self.settings.get("deck_covers")))
                        for cover_key, cover in \
                                flashdrill.clean_deck_covers(
                                    settings[key]).items():
                            covers.setdefault(cover_key, cover)
                        self.settings[key] = \
                            flashdrill.clean_deck_covers(covers)
                    elif mode == "merge" and \
                            key == "favorite_decks":
                        merged = _clean_str_list(
                            self.settings.get("favorite_decks", []))
                        for path in _clean_str_list(settings[key]):
                            if path not in merged:
                                merged.append(path)
                        self.settings[key] = merged[:20]
                    elif key == "sprint_best":
                        # Bests never regress on restore: a
                        # phone that never played exports 0 and
                        # used to wipe the desktop best
                        # (v3.10.384; mobile already maxes).
                        self.settings[key] = max(
                            self.settings.get(key) or 0,
                            settings[key] or 0)
                    else:
                        self.settings[key] = settings[key]
            # v3.10.25: blocks/match bests exported by
            # _backup_settings restore too (clean_settings
            # already validated them above).
            for key in present:
                if (key == "blocks_best"
                        or str(key).startswith("match_best_")) \
                        and key in settings:
                    self.settings[key] = _merge_best(
                        key, self.settings.get(key),
                        settings[key])
            # v3.10.384: phone match_best object flattened by
            # clean_settings into match_best_<pairs> keys.
            if "match_best" in present:
                for key, value in settings.items():
                    if str(key).startswith("match_best_"):
                        self.settings[key] = _merge_best(
                            key, self.settings.get(key), value)
            if "daily_goal" in present:
                self.daily_goal = flashdrill.clean_daily_goal(
                    self.settings.get("daily_goal"))
                self.settings["daily_goal"] = self.daily_goal
            if "scheduler_algorithm" in present:
                self.scheduler_algorithm = \
                    flashdrill.clean_scheduler_algorithm(
                        self.settings.get("scheduler_algorithm"))
                self.settings["scheduler_algorithm"] = \
                    self.scheduler_algorithm
            if "fsrs_retention" in present:
                self.fsrs_retention = flashdrill.clean_retention(
                    self.settings.get("fsrs_retention"))
                self.settings["fsrs_retention"] = self.fsrs_retention
            if "fsrs_scale" in present:
                self.fsrs_scale = flashdrill.clean_fsrs_scale(
                    self.settings.get("fsrs_scale"))
                self.settings["fsrs_scale"] = self.fsrs_scale
            theme_changed = ("theme" in present and
                             self.settings.get("theme") != self.theme)
            if theme_changed:
                self.theme = apply_theme(self.settings.get("theme"))
                self.settings["theme"] = self.theme
            _mem = clean_theme_memory(self.settings)
            self.theme_light = _mem["theme_light"]
            self.theme_dark = _mem["theme_dark"]
            self.settings["theme_light"] = self.theme_light
            self.settings["theme_dark"] = self.theme_dark
            if "reduce_motion" in present:
                self._reduce_motion_setting = bool(
                    self.settings.get("reduce_motion"))
                self._reduce_motion = resolve_reduce_motion(
                    self._reduce_motion_setting,
                    getattr(self, "_reduce_motion_env", None),
                    getattr(self, "_reduce_motion_system", None))
                if self._reduce_motion:
                    self.animator.finish_all()
            settings_saved = self._save_settings_quiet()
            if "language" in present \
                    and settings.get("language") in STRINGS:
                self.language = settings["language"]
            self.study_plan = flashdrill.clean_study_plan(
                self.settings.get("study_plan"))
            self.deck_covers = flashdrill.clean_deck_covers(
                self.settings.get("deck_covers"))
            window.destroy()
            if theme_changed:
                try:
                    self._rebuild_ui()
                finally:
                    self._ui_rebuilding = False
            self._refresh_tags()
            self._refresh_status()
            self._apply_language()
            self._start_session("fade")
            if settings_saved:
                deck_cards = getattr(
                    self.state, "last_backup_deck_cards", 0)
                self._flash_summary(
                    self._t("backup_done_decks", mode=mode,
                            n=deck_cards) if deck_cards
                    else self._t("backup_done", mode=mode))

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
    def _draw_dashboard(self, force: bool = False) -> None:
        """Coalesced dashboard redraw (v3.7.6; debounce v3.7.8).

        Warm cache (theme/language/resize/cover): paint on idle —
        canvas only, no O(deck) pass.  Cold cache (a grade just
        invalidated the aggregates): debounce so a grading burst
        pays one recompute after it settles instead of freezing
        every slide frame, capped so the strip never lags a
        continuous session by more than the scale-aware
        max-stale from dashboard_debounce() (v3.8.5).
        """
        if getattr(self, "_ui_rebuilding", False) and not force:
            return  # one paint at the end of the rebuild
        if force:
            self._cancel_dashboard_timer()
            self._draw_dashboard_now()
            return
        try:
            fresh = self.state.dashboard_cache_fresh(self.study_plan)
        except Exception:
            fresh = False
        now = time.monotonic()
        if fresh:
            self._dashboard_cold_since = None
            if getattr(self, "_dashboard_after_kind", None) == "idle":
                return
            self._cancel_dashboard_timer()
            try:
                self._dashboard_after = self.after_idle(
                    self._draw_dashboard_idle)
                self._dashboard_after_kind = "idle"
            except Exception:
                self._dashboard_after = None
                self._dashboard_after_kind = None
                self._draw_dashboard_now()
            return
        if self._dashboard_cold_since is None:
            self._dashboard_cold_since = now
        stale_ms = (now - self._dashboard_cold_since) * 1000.0
        self._cancel_dashboard_timer()
        debounce_ms, max_stale_ms = dashboard_debounce(
            len(getattr(self.state, "cards", ()) or ()))
        delay = 0 if stale_ms >= max_stale_ms else debounce_ms
        try:
            self._dashboard_after = super().after(
                delay, self._draw_dashboard_idle)
            self._dashboard_after_kind = "debounce"
        except Exception:
            self._dashboard_after = None
            self._dashboard_after_kind = None
            self._draw_dashboard_now()

    def _cancel_dashboard_timer(self) -> None:
        after_id = getattr(self, "_dashboard_after", None)
        if after_id is not None:
            try:
                super().after_cancel(after_id)
            except Exception:
                pass
        self._dashboard_after = None
        self._dashboard_after_kind = None

    def _draw_dashboard_idle(self) -> None:
        self._dashboard_after = None
        self._dashboard_after_kind = None
        self._dashboard_cold_since = None
        self._draw_dashboard_now()

    def _draw_dashboard_now(self) -> None:
        canvas = getattr(self, "dashboard", None)
        if canvas is None:
            return
        try:
            if not canvas.winfo_exists():
                return
            w, h = canvas.winfo_width(), canvas.winfo_height()
        except Exception:
            return
        if w <= 10 or h <= 10:
            return
        # Frame memo (v3.8.5): a warm repaint at the same size
        # with the same data/language/theme/cover/goal is the
        # identical 41-item canvas; Configure repeats during a
        # resize settle and idle repaints after every grade used
        # to delete/recreate it anyway.  The signature lives on
        # the canvas, so a theme rebuild's fresh canvas (empty)
        # can never match a dead canvas's frame.  The focus ring
        # is re-derived even on a skip; the hover outline simply
        # stays, since the layout did not move.
        try:
            cover = self._deck_cover(self._current_deck_key())
            sig = (w, h, self.state._dashboard_keys(
                       self.study_plan),
                   self.language, THEME_GENERATION, UI_SCALE,
                   self.daily_goal, self._current_deck_key(),
                   tuple(sorted(cover.items())),
                   self.state.deck_display_name(),
                   self.settings.get("plan_reminded_date"),
                   getattr(self, "lbl_summary", None) is not None)
        except Exception:
            sig = None
        if sig is not None \
                and getattr(canvas, "_cm_dashboard_sig", None) == sig:
            self._draw_dashboard_focus()
            return
        canvas._cm_dashboard_sig = sig  # type: ignore[attr-defined]
        canvas.delete("all")
        # The hover outline died with the repaint; the next
        # Motion re-derives it instead of trusting stale state.
        self._dashboard_hover = None
        # The keyboard focus ring is re-derived after the
        # repaint below (rects move with the layout).
        # Shared soft shadow + hairline shell (v3.7.8), one
        # content column at DASH_PAD on both sides.
        draw_soft_shadow(canvas, 1, 1, w - 2, h - 8, RADIUS["panel"])
        _round_rect(canvas, 1, 1, w - 2, h - 8, RADIUS["panel"],
                    fill=COLORS["panel"], outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
        data, info, rec = self.state.dashboard_bundle(self.study_plan)
        metrics = [
            (self._t("dashboard_due"), str(data["due"]), "clock"),
            (self._t("dashboard_total"), str(data["total"]), "cards"),
            (self._t("dashboard_accuracy"),
             f"{data['accuracy']:.0%}", "target"),
            (self._t("dashboard_streak"),
             self._t("dashboard_days", days=data["streak_days"]),
             "flame"),
        ]
        compact = h < scaled_px(256)
        # Desktop screenshot audit (Xvfb, 1040x1000): the
        # packed canvas is 240px tall, so compact spacing
        # (48px rows, goal at 104) overlaps the 20pt value
        # glyphs with the row-2 label and goal text while
        # ~60px sits blank below the today row.  A compact
        # canvas with room (>=220px) spreads the rows;
        # truly short canvases keep the tight layout with
        # a smaller value size instead.
        roomy = compact and h >= scaled_px(220)
        pad = DASH_PAD * UI_SCALE
        # v3.10.74: desktop metrics sync with mobile 2x2 —
        # label on top, big tabular value below, two columns.
        cell = (w - 2 * pad) / 2
        icon_colour = COLORS["muted"]
        for i, (label, value, glyph) in enumerate(metrics):
            x = pad + (i % 2) * cell
            row = i // 2
            label_y = scaled_px(
                (16 if roomy else 14 if compact else 18)
                + row * (54 if roomy else 48 if compact else 56))
            value_y = scaled_px(
                (42 if roomy else 36 if compact else 44)
                + row * (54 if roomy else 48 if compact else 56))
            canvas.create_text(
                x, label_y, anchor="w", text=label,
                fill=COLORS["faint"], font=self._ui_named_font(label, 10))
            # Secondary tone anchored to the panel with a contrast
            # floor: night glyphs no longer sink into the surface.
            draw_icon(canvas, glyph, x + scaled_px(9), value_y,
                      18 * UI_SCALE, icon_colour,
                      secondary=icon_secondary(
                          icon_colour, COLORS["panel"]))
            # A value carrying CJK ("0 天") must not go through the
            # display serif: Playfair has no CJK glyphs, so Tk fell
            # back to a mismatched face at full size (v3.8.0).
            value_size = (20 if roomy else 18) if compact else 24
            canvas.create_text(
                x + scaled_px(24), value_y, anchor="w",
                text=value, fill=COLORS["fg"],
                font=self._ui_named_font(value, value_size,
                                         semibold=True)
                if contains_cjk(value)
                else self._named_font(FONT_DISPLAY, value_size))
        # Daily goal: vector glyph (target -> complete) in a fixed
        # slot so the text never jumps when the goal lands; no
        # emoji in the copy any more (v3.7.8).
        goal = flashdrill.daily_goal_progress(
            self.state.daily, self.daily_goal)
        goal_text = without_leading_emoji(self._t(
            "goal_reached" if goal["reached"] else "goal_progress",
            today=goal["today"], goal=goal["goal"]))
        goal_y = scaled_px(124 if roomy else 104 if compact else 132)
        goal_colour = COLORS["green"] if goal["reached"] \
            else COLORS["muted"]
        draw_icon(canvas,
                  "complete" if goal["reached"] else "target",
                  pad + scaled_px(8), goal_y, 16 * UI_SCALE,
                  goal_colour,
                  secondary=icon_secondary(goal_colour,
                                           COLORS["panel"]))
        canvas.create_text(
            pad + scaled_px(22), goal_y, anchor="w", text=goal_text,
            fill=goal_colour,
            font=self._ui_named_font(
                goal_text, 11, semibold=goal["reached"]))
        bar_x = pad
        bar_y = scaled_px(138 if roomy else 118 if compact else 148)
        bar_w = max(scaled_px(120), w - 2 * pad)
        _round_rect(canvas, bar_x, bar_y, bar_w, scaled_px(10),
                    scaled_px(5), fill=COLORS["track"], outline="")
        filled = bar_w * goal["ratio"]
        if filled > 0:
            _round_rect(canvas, bar_x, bar_y,
                        max(scaled_px(10), filled), scaled_px(10),
                        scaled_px(5),
                        fill=COLORS["green"] if goal["reached"]
                        else COLORS["accent"], outline="")
        if compact:
            # Short window: metrics + goal + today row only; the
            # plan card returns at full height.
            self._draw_today_row(
                canvas, w, h, row_y=scaled_px(154 if roomy else 136), rec=rec)
            self._maybe_plan_reminder(info)
            self._draw_dashboard_focus()
            return
        today_text = self._t("dashboard_today",
                             count=data["today_reviewed"])
        canvas.create_text(
            pad, scaled_px(168), anchor="w", text=today_text,
            fill=COLORS["muted"], font=self._ui_named_font(today_text, 10))
        # --- v3.7.0 today plan card: completion ring + quota ---
        # Aligned to the same content column as everything else.
        plan_y = scaled_px(180)
        _round_rect(canvas, pad, plan_y, w - 2 * pad,
                    scaled_px(48),
                    RADIUS["control"] * UI_SCALE,
                    fill=COLORS["badge"],
                    outline=COLORS["hairline"], width=HAIRLINE_W * UI_SCALE)
        ring_d = scaled_px(40)
        ring_x = w - pad - scaled_px(16) - ring_d
        ring_y = plan_y + scaled_px(4)
        canvas.create_oval(ring_x, ring_y, ring_x + ring_d,
                           ring_y + ring_d,
                           outline=COLORS["hairline"], width=5 * UI_SCALE)
        if info["active"] and info["today_ratio"] > 0:
            canvas.create_arc(
                ring_x, ring_y, ring_x + ring_d, ring_y + ring_d,
                start=90, extent=-359.9 * info["today_ratio"],
                style="arc", width=5 * UI_SCALE,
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
            font=self._named_font(FONT_DISPLAY, 11))
        if info["active"]:
            plan_text = self._t(
                "plan_today", done=info["today_done"],
                target=info["today_target"],
                new=info["new_quota"],
                review=info["review_quota"])
            status_text = without_leading_emoji(
                self._t(f"plan_status_{info['status']}"))
            reminder_text = without_leading_emoji(
                self._reminder_text(info))
            second = " · ".join(
                part for part in (status_text, reminder_text)
                if part)
        else:
            plan_text = self._t("plan")
            second = self._t("plan_none")
        # Measured fit: long reminder copy never runs under the
        # ring, whatever the language or window width.
        text_x = pad + scaled_px(18)
        avail = max(scaled_px(40), ring_x - scaled_px(14) - text_x)
        plan_font = self._ui_named_font(
            plan_text, 12, semibold=True)
        second_font = self._ui_named_font(second, 11)
        plan_text = ellipsize_to_width(
            plan_text, avail,
            lambda t: _text_width(canvas, t, plan_font))
        second = ellipsize_to_width(
            second, avail,
            lambda t: _text_width(canvas, t, second_font))
        canvas.create_text(
            text_x, plan_y + scaled_px(15), anchor="w",
            text=plan_text,
            fill=COLORS["fg"], font=plan_font)
        canvas.create_text(
            text_x, plan_y + scaled_px(35), anchor="w",
            text=second,
            fill=COLORS["muted"], font=second_font)
        self._draw_today_row(canvas, w, h, rec=rec)
        self._maybe_plan_reminder(info)
        self._draw_dashboard_focus()
    # -- v3.7.1 deck covers + today recommendation --------------------
    def _current_deck_key(self) -> str:
        if self.state.deck_paths:
            return str(self.state.deck_paths[0])
        return "cardmark-deck"

    def _deck_cover(self, deck_key: str) -> dict:
        return flashdrill.deck_cover_for(self.deck_covers, deck_key)

    def _save_deck_covers(self) -> bool:
        self.settings["deck_covers"] = self.deck_covers
        return self._save_settings_quiet()

    def _draw_today_row(self, canvas, w: float, h: float,
                        row_y: float = None, rec=None) -> None:
        """Cover chip (left, tap to customise) + today's picks mix
        + the primary one-tap start pill (right).

        Narrow widths (v3.7.8): the pill is sized first, then the
        title drops the deck name before anything ellipsizes, and
        the mix line is measured to the space actually left — text
        never paints under the pill or past the shell edge.
        """
        if rec is None:
            rec = self.state.today_recommendation(self.study_plan)
        if row_y is None:
            row_y = scaled_px(236)
        pad = DASH_PAD * UI_SCALE
        cover = self._deck_cover(self._current_deck_key())
        deck_name = self.state.deck_display_name()
        # Primary start pill first: it owns the right edge.
        label = self._t("today_start", count=rec["total"])
        label_font = self._ui_named_font(
            label, 12, semibold=True)
        pill_w = max(scaled_px(132),
                     _text_width(canvas, label, label_font)
                     + scaled_px(58))
        pill_w = min(pill_w, max(scaled_px(120),
                                 w - 2 * pad - scaled_px(120)))
        pill_x = w - pad - pill_w
        pill_y, pill_h = row_y + scaled_px(2), hit_height(36)
        # Cover chip: coloured rounded square + contrast glyph.
        chip_x = pad
        chip_d = scaled_px(36 if row_y < scaled_px(236) else 40)
        _round_rect(canvas, chip_x, row_y, chip_d, chip_d,
                    scaled_px(13),
                    fill=cover["color_hex"],
                    outline=COLORS["hairline"], width=HAIRLINE_W * UI_SCALE)
        chip_fg = on_solid_color(cover["color_hex"])
        draw_icon(canvas, cover["icon"], chip_x + chip_d / 2,
                  row_y + chip_d / 2, 20 * UI_SCALE, chip_fg,
                  secondary=icon_secondary(chip_fg,
                                           cover["color_hex"]))
        text_x = chip_x + chip_d + scaled_px(12)
        avail = max(scaled_px(30), pill_x - scaled_px(14) - text_x)
        title = self._t("today_title")
        title_font = self._ui_named_font(
            title, 12, semibold=True)
        full_title = f"{title} · {deck_name}"
        if _text_width(canvas, full_title, title_font) <= avail:
            shown_title = full_title
        elif _text_width(canvas, title, title_font) <= avail:
            # Deck name yields first; the heading itself stays whole.
            shown_title = title
        else:
            shown_title = ellipsize_to_width(
                title, avail,
                lambda t: _text_width(canvas, t, title_font))
        canvas.create_text(
            text_x, row_y + scaled_px(11), anchor="w",
            text=shown_title,
            fill=COLORS["fg"], font=title_font)
        mix = (self._t("today_mix", mistakes=rec["mistakes"],
                       due=rec["due"], new=rec["new"])
               if rec["total"]
               else without_leading_emoji(self._t(
                   "today_empty" if self.state.cards
                   else "today_no_cards")))
        mix_font = self._ui_named_font(mix, 11)
        mix = ellipsize_to_width(
            mix, avail, lambda t: _text_width(canvas, t, mix_font))
        canvas.create_text(
            text_x, row_y + scaled_px(30), anchor="w", text=mix,
            fill=COLORS["muted"], font=mix_font)
        ready = rec["total"] > 0
        pill_fill = COLORS["accent"] if ready else COLORS["badge"]
        pill_fg = COLORS["accent_fg"] if ready else COLORS["faint"]
        _round_rect(canvas, pill_x, pill_y, pill_w, pill_h,
                    pill_h / 2, fill=pill_fill,
                    outline="" if ready else COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
        draw_icon(canvas, "play", pill_x + scaled_px(22),
                  pill_y + pill_h / 2, 16 * UI_SCALE, pill_fg,
                  secondary=icon_secondary(pill_fg, pill_fill))
        shown_label = ellipsize_to_width(
            label, pill_w - scaled_px(48),
            lambda t: _text_width(canvas, t, label_font))
        canvas.create_text(
            pill_x + scaled_px(36), pill_y + pill_h / 2,
            anchor="w",
            text=shown_label, fill=pill_fg, font=label_font)
        self._today_rects = {
            "cover": (chip_x, row_y, chip_x + chip_d, row_y + chip_d),
            "start": (pill_x, pill_y, pill_x + pill_w,
                      pill_y + pill_h),
            "plan": (pad, scaled_px(180), w - pad,
                     scaled_px(228))
                    if row_y >= scaled_px(236) else (0, 0, 0, 0),
        }

    def _dashboard_hit(self, x: float, y: float):
        """Clickable dashboard region at (x, y), or None.

        One hit map for click and hover (v3.8.3) so the
        pointer can never promise a target the click misses.
        """
        rects = getattr(self, "_today_rects", {}) or {}
        for name in ("start", "cover", "plan"):
            box = rects.get(name)
            if box and box[2] > box[0] and box[3] > box[1] \
                    and box[0] <= x <= box[2] \
                    and box[1] <= y <= box[3]:
                return name
        if scaled_px(174) <= y < scaled_px(236):
            return "plan"
        return None

    def _on_dashboard_motion(self, event) -> None:
        name = self._dashboard_hit(event.x, event.y)
        canvas = self.dashboard
        try:
            canvas.configure(
                cursor="hand2" if name else "arrow")
        except Exception:
            pass
        if name == getattr(self, "_dashboard_hover", None):
            return
        self._dashboard_hover = name
        canvas.delete("dash-hover")
        if name is None:
            return
        rects = getattr(self, "_today_rects", {}) or {}
        box = rects.get(name)
        if not box or box[2] <= box[0]:
            if name == "plan":
                box = (DASH_PAD * UI_SCALE, scaled_px(180),
                       canvas.winfo_width() - DASH_PAD * UI_SCALE,
                       scaled_px(228))
            else:
                return
        # Outline-only wash: a filled overlay would cover the
        # label it is highlighting.
        radius = min(scaled_px(24), (box[3] - box[1]) / 2.0)
        item = _round_rect(
            canvas, box[0] - 2, box[1] - 2,
            box[2] - box[0] + 4, box[3] - box[1] + 4,
            radius, fill="",
            outline=lerp_color(COLORS["hairline"],
                               focus_ring_color(), 0.55),
            width=1.5)
        canvas.addtag_withtag("dash-hover", item)

    def _on_dashboard_leave(self, _event) -> None:
        self._dashboard_hover = None
        try:
            self.dashboard.delete("dash-hover")
            self.dashboard.configure(cursor="arrow")
        except Exception:
            pass

    def _on_dashboard_click(self, event) -> None:
        if pointer_chord_event(event):
            return
        self._run_dashboard_region(
            self._dashboard_hit(event.x, event.y))

    def _run_dashboard_region(self, name) -> None:
        """One action map for pointer and keyboard (v3.8.4)."""
        if name == "start":
            self._start_today()
        elif name == "cover":
            self._open_cover_sheet(
                self._current_deck_key(),
                self.state.deck_display_name())
        elif name == "plan":
            self._open_plan_dialog()

    # -- dashboard keyboard (v3.8.4) ------------------------------
    def _on_dashboard_focus(self, _event) -> None:
        self._dashboard_focused = True
        if getattr(self, "_dashboard_region", None) is None:
            self._dashboard_region = dashboard_region_step(
                None, 1, getattr(self, "_today_rects", {}))
        self._draw_dashboard_focus()

    def _on_dashboard_blur(self, _event) -> None:
        self._dashboard_focused = False
        try:
            self.dashboard.delete("dash-focus")
        except Exception:
            pass

    def _step_dashboard_region(self, delta: int):
        self._dashboard_region = dashboard_region_step(
            getattr(self, "_dashboard_region", None), delta,
            getattr(self, "_today_rects", {}))
        self._draw_dashboard_focus()
        return "break"

    def _activate_dashboard_region(self, event):
        # Holding Space/Enter activates once; repeats must not
        # land on the main window and reveal the card.
        if not plain_key_event(event):
            return None
        if KEY_REPEAT_GUARD.press(
                getattr(event, "keysym", "") or ""):
            return "break"
        region = getattr(self, "_dashboard_region", None) \
            or dashboard_region_step(
                None, 1, getattr(self, "_today_rects", {}))
        self._run_dashboard_region(region)
        return "break"

    def _draw_dashboard_focus(self) -> None:
        """Focus ring on the keyboard region (hover's twin)."""
        canvas = getattr(self, "dashboard", None)
        if canvas is None:
            return
        try:
            canvas.delete("dash-focus")
            if not getattr(self, "_dashboard_focused", False):
                return
            box = (getattr(self, "_today_rects", {}) or {}).get(
                getattr(self, "_dashboard_region", None))
            if not box or box[2] <= box[0] or box[3] <= box[1]:
                return
            radius = min(scaled_px(24), (box[3] - box[1]) / 2.0)
            item = _round_rect(
                canvas, box[0] - 2, box[1] - 2,
                box[2] - box[0] + 4, box[3] - box[1] + 4,
                radius, fill="", outline=focus_ring_color(),
                width=focus_ring_w())
            canvas.addtag_withtag("dash-focus", item)
        except Exception:
            pass

    def _start_today(self) -> None:
        """One-tap smart session: mistakes + due + new, interleaved.
        Empty stays empty (rest-day message, never whole deck)."""
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        rec = self.state.today_recommendation(self.study_plan)
        if not rec["total"]:
            self._flash_summary(self._t(
                "today_none" if self.state.cards
                else "today_no_cards"), kind="warning")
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
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
                      on_solid_color(hex_value))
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
                fill=hex_value, fg=on_solid_color(hex_value),
                bg=COLORS["panel"], height=44, min_width=52,
                radius=RADIUS["pill"], bold=True,
                tooltip=f"{self._t('cover_color')}: "
                        f"{flashdrill.deck_cover_label('color', name, self.language)}",
                accessible_name=f"{self._t('cover_color')}: "
                        f"{flashdrill.deck_cover_label('color', name, self.language)}")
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
                height=44, min_width=52, radius=RADIUS["pill"],
                icon=name,
                tooltip=f"{self._t('cover_icon')}: "
                        f"{flashdrill.deck_cover_label('icon', name, self.language)}",
                accessible_name=f"{self._t('cover_icon')}: "
                        f"{flashdrill.deck_cover_label('icon', name, self.language)}")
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
            saved = self._save_deck_covers()
            self._draw_dashboard()
            close()
            if saved:
                self._flash_summary(self._t("cover_saved"))

        def reset():
            self.deck_covers = flashdrill.set_deck_cover(
                self.deck_covers, deck_key, None, None)
            saved = self._save_deck_covers()
            self._draw_dashboard()
            close()
            if saved:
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
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)

    def _toggle_favorite(self) -> None:
        if self._card_input_locked():
            return  # would star the next card, not the visible one
        session = self.session
        card = session.current if session is not None else None
        if card is None:
            return
        self.state.toggle_favorite(card)
        self._update_buttons()
        self._draw_dashboard()

    def _undo_grade(self) -> None:
        if self._card_input_locked():
            return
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
            self._warn_save_failed()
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

    # -- v3.7.5 modal sheet stack ------------------------------------
    # Every custom sheet registers here: the top sheet grab_set()s
    # so the main window cannot be operated underneath it, Esc
    # closes only the top sheet (the grab then returns to the
    # sheet below), a language switch syncs/reopens open sheets,
    # and a theme rebuild reopens the ones that registered a
    # reopen callable (stateless sheets; stateful game/input
    # sheets keep the old close-on-rebuild behaviour rather than
    # losing their state to a reopen).
    _DIALOG_ATTRS = (
        "_match_dialog", "_decks_dialog", "_exam_dialog",
        "_browser_dialog", "_edit_dialog", "_search_dialog",
        "_new_card_dialog", "_photo_dialog", "_test_dialog",
        "_blocks_dialog", "_folders_dialog", "_folder_edit_dialog",
        "_quizlet_dialog", "_shortcuts_dialog", "_more_dialog",
        "_plan_dialog", "_share_dialog", "_sprint_dialog",
        "_notice_dialog", "_cover_dialog")

    def _sheet_size(self, width: int, height: int) -> tuple[int, int]:
        """Desired sheet size clamped to this window + screen."""
        try:
            return clamp_sheet_size(
                width, height, self.winfo_width(),
                self.winfo_height(), self.winfo_screenwidth(),
                self.winfo_screenheight())
        except Exception:
            return width, height

    def _place_sheet(self, window, width: int, height: int):
        """Centre a sheet over the main window, clamped (v3.7.7).

        At the minimum window size a 760-1120px sheet used to
        spill past the window (and often the screen); now its
        height fits inside the main window and its position
        stays on screen.  Returns the clamped (width, height).
        """
        width, height = self._sheet_size(
            scaled_px(width), scaled_px(height))
        try:
            x = self.winfo_rootx() + max(
                0, (self.winfo_width() - width) // 2)
            y = self.winfo_rooty() + max(
                0, (self.winfo_height() - height) // 2)
            x, y = clamp_window_position(
                x, y, width, height, self.winfo_screenwidth(),
                self.winfo_screenheight())
            window.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            window.geometry(f"{width}x{height}")
        return width, height

    def _register_sheet(self, window, title_key=None, reopen=None,
                        sync_language=None):
        window._sheet_title_key = title_key  # type: ignore[attr-defined]
        window._sheet_reopen = reopen  # type: ignore[attr-defined]
        window._sheet_sync_language = sync_language  # type: ignore[attr-defined]
        stack = getattr(self, "_sheet_stack", None)
        if stack is None:
            stack = self._sheet_stack = []
        if window not in stack:
            stack.append(window)
        window.bind(
            "<Destroy>",
            lambda e, w=window: self._on_sheet_destroy(e, w),
            add="+")
        # Default Esc: close the top sheet only.  Callers that
        # bind their own <Escape> (cancel-queue, close closures)
        # replace this; the grab guarantees the event can only
        # come from the top sheet, and _on_shortcut_key refuses
        # to close a second sheet for the same key press.
        window.bind("<Escape>",
                    lambda _e: self._close_top_sheet() or "break"
                    if close_key_event(_e) else None)
        try:
            window.grab_set()
        except Exception:
            pass
        # Once mapped, make sure the grab (and keyboard focus)
        # really sit on this sheet if it is still the top one —
        # a caller focusing an entry/button synchronously wins.
        try:
            window.after_idle(
                lambda w=window: self._grab_top_sheet(w))
        except Exception:
            pass
        return window

    def _prune_sheet_stack(self) -> list:
        stack = getattr(self, "_sheet_stack", [])
        alive = []
        for window in stack:
            try:
                if window.winfo_exists():
                    alive.append(window)
            except Exception:
                pass
        if len(alive) != len(stack):
            self._sheet_stack = alive
        return alive

    def _top_sheet(self):
        stack = self._prune_sheet_stack()
        return stack[-1] if stack else None

    def _grab_top_sheet(self, window=None) -> None:
        top = self._top_sheet()
        if top is None or (window is not None and top is not window):
            return
        try:
            top.grab_set()
            top.lift()
        except Exception:
            return
        try:
            focus = self.focus_get()
            focus_top = focus.winfo_toplevel() \
                if focus is not None else None
        except Exception:
            focus_top = None
        if focus_top is not top:
            # The sheet's opener may have focused an entry before
            # the sheet mapped (search/browser/new-card): that
            # focus is still pending, focus_get() reports the main
            # window, and stealing it here left the sheet with
            # window focus — typing went nowhere (v3.7.9).  Honour
            # the last-focused descendant instead.
            try:
                last = str(top.tk.call(
                    "focus", "-lastfor", str(top)))
                if last and last != str(top):
                    top.nametowidget(last).focus_set()
                    return
            except Exception:
                pass
            try:
                top.focus_set()
            except Exception:
                pass

    def _on_sheet_destroy(self, event, window) -> None:
        # <Destroy> also fires for every descendant; only the
        # sheet window itself unregisters.
        if getattr(event, "widget", None) is not window:
            return
        stack = getattr(self, "_sheet_stack", [])
        if window in stack:
            stack.remove(window)
        for attr in self._DIALOG_ATTRS:
            if getattr(self, attr, None) is window:
                setattr(self, attr, None)
        if getattr(self, "_more_dialog", None) is None:
            self._more_buttons = []
            self._more_group_labels = []
            self._more_close_btn = None
            self._more_canvas = None
        top = self._top_sheet()
        if top is not None:
            try:
                top.grab_set()
                top.lift()
            except Exception:
                pass
        else:
            try:
                self.grab_release()
            except Exception:
                pass

    def _close_top_sheet(self) -> bool:
        top = self._top_sheet()
        if top is None:
            return False
        try:
            top.destroy()
        except Exception:
            pass
        return True

    def _sync_open_sheets_language(self) -> None:
        """An open sheet follows a language switch (v3.7.5).

        Title/header always sync; sheets with a sync callable
        (More) update in place, stateless sheets with a reopen
        callable rebuild in the new language, and stateful
        sheets keep their content rather than losing input.
        """
        reopen = []
        for window in list(self._prune_sheet_stack()):
            title_key = getattr(window, "_sheet_title_key", None)
            if title_key:
                try:
                    title = self._t(title_key)
                    window.title(title)
                    label = getattr(window, "_sheet_title_label",
                                    None)
                    if label is not None and label.winfo_exists():
                        label.configure(
                            text=letterspace(title),
                            font=(text_font_family(
                                title, FONT_SEMIBOLD, FONT_CJK), 13,
                                "bold" if contains_cjk(title)
                                else "normal"))
                except Exception:
                    pass
            sync = getattr(window, "_sheet_sync_language", None)
            if sync is not None:
                try:
                    sync()
                except Exception:
                    pass
            elif getattr(window, "_sheet_reopen", None) is not None:
                reopen.append(
                    (window, window._sheet_reopen))
        for window, _fn in reversed(reopen):
            try:
                window.destroy()
            except Exception:
                pass
        for _window, fn in reopen:
            try:
                fn()
            except Exception:
                pass

    def _sheet_dialog(self, title_key: str, geometry: str,
                      reopen=None, sync_language=None):
        window = tk.Toplevel(self)
        window.title(self._t(title_key))
        window.configure(bg=COLORS["bg"])
        # Centre the sheet over the main window (v3.5.8) instead
        # of letting the window manager drop it in a corner;
        # height clamps to the main window (v3.7.7).
        try:
            width, height = (int(part) for part in
                             geometry.lower().split("x", 1))
            self._place_sheet(window, width, height)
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
        title_label = tk.Label(
            header, text=letterspace(title), bg=COLORS["panel"],
            fg=COLORS["fg"],
            font=(text_font_family(title, FONT_SEMIBOLD, FONT_CJK),
                  13, "bold" if contains_cjk(title)
                  else "normal"))
        # pady centres the 13pt title on the 32px badge (v3.7.8);
        # callers pack their badge before this label, so the badge
        # is always left of the title with SHEET_BADGE_GAP between.
        title_label.pack(side="left", pady=(5, 4))
        window._sheet_title_label = title_label  # type: ignore[attr-defined]
        self._register_sheet(window, title_key=title_key,
                             reopen=reopen,
                             sync_language=sync_language)
        return window, body, header

    def _assessment_active(self) -> bool:
        return getattr(self, "practice_kind", "normal") != "normal" \
            or getattr(self, "exam", None) is not None

    def _assessment_blocked(self) -> bool:
        """v3.10.16: one guard for every answer-bearing or
        session-ending entry point (export/print/share/
        backup/import/load/games/new card) — the lock used
        to cover only search/browse/edit/delete, so an exam
        could export its answers or be silently aborted."""
        if self._assessment_active():
            self._flash_summary(
                self._t("assessment_locked"), kind="warning")
            return True
        return False

    def _open_search(self) -> None:
        if self._assessment_active():
            self._flash_summary(
                self._t("assessment_locked"), kind="warning")
            return
        if self._search_dialog is not None:
            self._search_dialog.lift()
            return
        window, body, header = self._sheet_dialog("search_title", "640x620")
        self._search_dialog = window
        badge = IconBadge(header, self.animator, CONTROL_ICONS["search"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        scrollbar = tk.Scrollbar(results_frame, width=SCROLLBAR_W,
                                 bg=COLORS["track"],
                                 troughcolor=COLORS["panel"],
                                 activebackground=COLORS["faint"],
                                 highlightthickness=0, bd=0, takefocus=0)
        style_scrollbar(scrollbar, COLORS["panel"])
        scrollbar.pack(side="right", fill="y")
        listbox = tk.Listbox(
            results_frame, font=self._ui_font("字", 17), bg=COLORS["card"],  # >=24px rows
            fg=COLORS["fg"], **selection_colors(), relief="flat", bd=0,
            highlightthickness=1, highlightbackground=COLORS["hairline"],
            activestyle="none", yscrollcommand=scrollbar.set)
        style_listbox(listbox)
        attach_listbox_hover(listbox)
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=listbox.yview)
        empty = make_empty_state(
            results_frame, self.animator, CONTROL_ICONS["search"],
            self._t("search_empty"), bg=COLORS["panel"])
        self._search_entry = entry
        self._search_listbox = listbox
        self._search_hint_label = lbl_hint
        self._search_empty_frame = empty
        self._search_results: list = []
        self._search_rendered = 0
        self._search_query = None  # last rendered query
        self._search_after = None

        def row_text(card) -> str:
            star = "★ " if self.state.is_favorite(card) else ""
            return (star + card_list_line(card))[:110]

        def ensure_rendered(index: int) -> None:
            """Extend the rendered chunk until ``index`` exists."""
            total = len(self._search_results)
            while self._search_rendered <= index \
                    and self._search_rendered < total:
                end = min(total, self._search_rendered
                          + SEARCH_RENDER_CHUNK)
                listbox.insert("end", *[
                    row_text(card) for card in
                    self._search_results[self._search_rendered:end]])
                self._search_rendered = end

        def set_empty(shown: bool) -> None:
            if shown and not empty.winfo_ismapped():
                listbox.pack_forget()
                scrollbar.pack_forget()
                empty.pack(fill="both", expand=True)
            elif not shown and empty.winfo_ismapped():
                empty.pack_forget()
                scrollbar.pack(side="right", fill="y")
                listbox.pack(side="left", fill="both", expand=True)

        def refresh(force: bool = False) -> None:
            query = entry.get().strip()
            if not force and query == self._search_query:
                return  # modifier/arrow KeyRelease: keep selection
            self._search_query = query
            self._search_results = self.state.search(query)
            set_empty(not self._search_results)
            listbox.delete(0, "end")
            self._search_rendered = 0
            ensure_rendered(0)
            lbl_hint.configure(text=self._t(
                "search_count", count=len(self._search_results)))
            if self._search_results:
                listbox.selection_clear(0, "end")
                listbox.selection_set(0)
                listbox.activate(0)
                listbox.see(0)

        def cancel_pending() -> None:
            if self._search_after is not None:
                try:
                    window.after_cancel(self._search_after)
                except Exception:
                    pass
                self._search_after = None

        def flush_pending() -> None:
            """Enter/arrows act on the typed query, never a stale
            result list still waiting out the debounce."""
            cancel_pending()
            refresh()

        def schedule_refresh(_event=None):
            if entry.get().strip() == self._search_query \
                    and self._search_after is None:
                return None
            cancel_pending()

            def run():
                self._search_after = None
                if window.winfo_exists():
                    refresh()

            self._search_after = window.after(
                SEARCH_DEBOUNCE_MS, run)
            return None

        def move(delta: int):
            flush_pending()
            selection = listbox.curselection()
            index = listbox_move_index(
                selection[0] if selection else None, delta,
                len(self._search_results))
            if index is None:
                return "break"
            ensure_rendered(index)
            listbox.selection_clear(0, "end")
            listbox.selection_set(index)
            listbox.activate(index)
            listbox.see(index)
            return "break"

        def choose(_event=None):
            if _event is not None \
                    and pointer_chord_event(_event):
                return None
            if _event is not None and getattr(
                    _event, "keysym", "") in ("Return", "KP_Enter") \
                    and not plain_key_event(_event):
                return None
            flush_pending()
            selection = listbox.curselection()
            if not selection and self._search_results:
                selection = (0,)
            if not selection:
                return "break"
            card = self._search_results[selection[0]]
            close()
            self._jump_to_card(card)
            return "break"

        def close():
            cancel_pending()
            self._search_dialog = None
            window.destroy()

        def on_select(_event=None):
            # Clicking/scrolling near the rendered end extends it,
            # so the mouse can reach past the first chunk too.
            selection = listbox.curselection()
            if selection and selection[-1] >= \
                    self._search_rendered - 20:
                ensure_rendered(min(
                    len(self._search_results) - 1,
                    self._search_rendered + SEARCH_RENDER_CHUNK - 1))

        # v3.10.595: result navigation is the plain key
        # only — Shift/Ctrl/Alt+Arrow/Page/Home/End belong
        # to the query field (extend selection) or the OS,
        # and a bare <Down> binding matches every chord.
        # Ctrl+Home/End below stay the intentional jump.
        entry.bind("<KeyRelease>", schedule_refresh)
        entry.bind("<Return>", choose)  # + KP_Enter via RoundedEntry
        entry.bind("<Down>", lambda _e: move(1)
                   if plain_key_event(_e) else None)
        entry.bind("<Up>", lambda _e: move(-1)
                   if plain_key_event(_e) else None)
        entry.bind("<Next>", lambda _e: move(10)
                   if plain_key_event(_e) else None)
        entry.bind("<Prior>", lambda _e: move(-10)
                   if plain_key_event(_e) else None)
        entry.bind("<KP_Down>", lambda _e: move(1)
                   if plain_key_event(_e) else None)
        entry.bind("<KP_Up>", lambda _e: move(-1)
                   if plain_key_event(_e) else None)
        entry.bind("<KP_Next>", lambda _e: move(10)
                   if plain_key_event(_e) else None)
        entry.bind("<KP_Prior>", lambda _e: move(-10)
                   if plain_key_event(_e) else None)
        entry.bind("<Control-Home>",
                   lambda _e: move(-len(self._search_results)))
        entry.bind("<Control-End>",
                   lambda _e: move(len(self._search_results)))
        listbox.bind("<Double-Button-1>", choose)
        listbox.bind("<Return>", choose)
        listbox.bind("<KP_Enter>", choose)
        listbox.bind("<Down>", lambda _e: move(1)
                     if plain_key_event(_e) else None)
        listbox.bind("<Up>", lambda _e: move(-1)
                     if plain_key_event(_e) else None)
        listbox.bind("<Next>", lambda _e: move(10)
                     if plain_key_event(_e) else None)
        listbox.bind("<Prior>", lambda _e: move(-10)
                     if plain_key_event(_e) else None)
        listbox.bind("<Home>",
                     lambda _e: move(-len(self._search_results))
                     if plain_key_event(_e) else None)
        listbox.bind("<End>",
                     lambda _e: move(len(self._search_results))
                     if plain_key_event(_e) else None)
        listbox.bind("<KP_Down>", lambda _e: move(1)
                     if plain_key_event(_e) else None)
        listbox.bind("<KP_Up>", lambda _e: move(-1)
                     if plain_key_event(_e) else None)
        listbox.bind("<KP_Next>", lambda _e: move(10)
                     if plain_key_event(_e) else None)
        listbox.bind("<KP_Prior>", lambda _e: move(-10)
                     if plain_key_event(_e) else None)
        listbox.bind("<KP_Home>",
                     lambda _e: move(-len(self._search_results))
                     if plain_key_event(_e) else None)
        listbox.bind("<KP_End>",
                     lambda _e: move(len(self._search_results))
                     if plain_key_event(_e) else None)
        listbox.bind("<<ListboxSelect>>", on_select)
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)
        # Wheel/scrollbar scrolling extends the chunk too
        # (v3.8.5), not just keyboard/selection movement.
        attach_chunk_scroll(
            listbox, scrollbar,
            rendered=lambda: self._search_rendered,
            total=lambda: len(self._search_results),
            ensure_rendered=ensure_rendered)
        refresh(force=True)
        entry.focus_set()

    def _open_new_card(self) -> None:
        if self._assessment_blocked():
            return
        if self._new_card_dialog is not None:
            self._new_card_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "new_card_title", "596x560")
        self._new_card_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["new_card"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        self._new_card_dup_warned = None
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
            "<Return>", lambda _e: self._save_new_card()
            if plain_key_event(_e) else None)
        window.bind("<Escape>", lambda _e: self._close_new_card() if close_key_event(_e) else None)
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
        # v3.10.466: over-cap paste refused in plain words;
        # typed {{cloze}} carries its answer like import.
        too_long = flashdrill.card_form_too_long(question, answer)
        if too_long:
            self._new_card_hint.configure(
                text=self._t("card_too_long"))
            entries["new_card_question" if too_long == "question"
                    else "new_card_answer"].focus_set()
            return
        answer = flashdrill.card_form_answer(question, answer)
        problem = flashdrill.card_form_problem(question, answer)
        if problem:
            self._new_card_hint.configure(text=self._t(
                "new_card_required_q" if problem == "question"
                else "new_card_required_a"))
            entries["new_card_question" if problem == "question"
                    else "new_card_answer"].focus_set()
            return
        # v3.10.390: duplicate question warns once; pressing
        # Save again with the same text adds it anyway.
        target = self.state.text_target_deck()
        if getattr(self, "_new_card_dup_warned", None) != question \
                and flashdrill.find_duplicate_question(
                    [c for c in self.state.cards
                     if str(c.source) == str(target)], question):
            self._new_card_dup_warned = question
            self._new_card_hint.configure(
                text=self._t("duplicate_card_warn"))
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
        # Never taller than the card it floats over (minimum
        # window + options can leave a short card).
        target = min(252, max(160, self.card_outer.winfo_height()
                              - 36))
        # Reopening mid-hide continues from the live height
        # (Animator interrupt), never snaps back to 0 first.
        current = self.summary_panel.winfo_height() \
            if self.summary_panel.winfo_ismapped() else 0
        if not self.animator.is_running("summary-height"):
            self._place_summary(current)
        self.animator.animate(
            "summary-height", float(current), float(target),
            HEIGHT_MS, IOS_EASE, self._place_summary)

    def _hide_summary(self) -> None:
        if not self._summary_open:
            return
        self._summary_open = False
        current = self.summary_panel.winfo_height()
        self.animator.animate(
            "summary-height", float(current), 0.0, HEIGHT_MS, IOS_EASE,
            self._place_summary,
            # Token兜底: a reopen superseding this hide must not
            # be place_forgotten by the chained callback.
            on_done=lambda: not self._summary_open
            and self.summary_panel.place_forget())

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
            # v3.10.421: a long count ("12345/20000") at the
            # display size is wider than its 150px cell and
            # ran into the next metric; step down by length
            # so the whole value stays in its column.
            size = 20 if i == 2 else 24
            if len(value) > 8:
                size = min(size, 16)
            elif len(value) > 6:
                size = min(size, 19)
            canvas.create_text(
                x, 26, anchor="w", text=value, fill=COLORS["fg"],
                font=(FONT_SEMIBOLD, size) if i == 2
                else (FONT_DISPLAY, size))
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
            daily=self.state.daily,
            scheduler_algorithm=self.scheduler_algorithm,
            fsrs_retention=self.fsrs_retention,
            fsrs_scale=getattr(self, "fsrs_scale", 1.0))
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
        if card is None and self._card_input_locked():
            return  # current card is not the visible one yet
        if self._assessment_active():
            self._flash_summary(
                self._t("assessment_locked"), kind="warning")
            return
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
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        fields = {}
        # v3.10.19: snapshot for stale-form merge on save.
        base = flashdrill.Card(
            card.question, card.answer, list(card.tags),
            card.source, card.line, card.cloze, card.hint)
        # v3.10.411: raw {{occ:...}} syntax no longer sits in
        # the question box (gibberish, easy to delete by
        # accident); covers are kept aside and re-attached
        # on save, like mobile.  v3.10.466: photos too — the
        # raw ![photo](assets/...) (or a giant data URL) sat
        # in the boxes, where deleting a character silently
        # broke the photo.
        question_text, occ_syntax = flashdrill.extract_occlusions(
            card.question)
        question_text, question_images = \
            flashdrill.extract_card_images(question_text)
        answer_text, answer_images = \
            flashdrill.extract_card_images(card.answer)
        specs = (("new_card_question", question_text, 3),
                 ("new_card_answer", answer_text, 3),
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
                           **inactive_selection_colors(),
                           highlightthickness=1,
                           highlightbackground=COLORS["hairline"],
                           highlightcolor=focus_ring_color(),
                           padx=14, pady=10)
            text.insert("1.0", value)
            text.pack(fill="x")
            fields[key] = text
        hint = tk.Label(body, text="", bg=COLORS["panel"],
                        fg=COLORS["red"], font=self._ui_font("x", 11))
        hint.pack(anchor="w", pady=(8, 0))
        if occ_syntax:
            occ_note = self._t("edit_occ_kept", n=len(occ_syntax))
            tk.Label(body, text=occ_note, bg=COLORS["panel"],
                     fg=COLORS["muted"], wraplength=560,
                     justify="left",
                     font=self._ui_font(occ_note, 11)).pack(
                         anchor="w", pady=(4, 0))
        photo_count = len(question_images) + len(answer_images)
        if photo_count:
            photo_note = self._t("edit_photo_kept", n=photo_count)
            tk.Label(body, text=photo_note, bg=COLORS["panel"],
                     fg=COLORS["muted"], wraplength=560,
                     justify="left",
                     font=self._ui_font(photo_note, 11)).pack(
                         anchor="w", pady=(4, 0))
        dup_warned = [None]

        def close():
            self._edit_dialog = None
            window.destroy()

        def save():
            question_plain = fields["new_card_question"].get(
                "1.0", "end").strip()
            answer_plain = fields["new_card_answer"].get(
                "1.0", "end").strip()
            hint_text = fields["hint_field"].get(
                "1.0", "end").strip()
            tags = parse_tag_input(
                fields["photo_tags"].get("1.0", "end"))
            # v3.10.466: refuse an over-cap paste in plain
            # words, like the phone form.
            too_long = flashdrill.card_form_too_long(
                question_plain, answer_plain, hint_text)
            if too_long:
                hint.configure(text=self._t("card_too_long"))
                fields[{"question": "new_card_question",
                        "answer": "new_card_answer",
                        "hint": "hint_field"}[too_long]].focus_set()
                return
            # Re-attach covers/photos; an untouched field
            # restores the stored text verbatim, so a photo
            # in the middle of the text does not jump to the
            # front on a hint-only edit (v3.10.466).
            question = flashdrill.with_card_images(
                flashdrill.with_occlusions(
                    question_plain, occ_syntax),
                question_images)
            if question_plain == question_text:
                question = base.question
            answer = flashdrill.with_card_images(
                answer_plain, answer_images)
            if answer_plain == answer_text and answer_plain:
                answer = base.answer
            # v3.10.466: typed {{cloze}} / labelled covers
            # carry their answer like import derives it.
            if not answer_plain and not answer_images:
                answer = flashdrill.card_form_answer(
                    question, answer)
            problem = flashdrill.card_form_problem(
                question, answer)
            if problem:
                hint.configure(text=self._t(
                    "new_card_required_q"
                    if problem == "question"
                    else "new_card_required_a"))
                fields["new_card_question"
                       if problem == "question"
                       else "new_card_answer"].focus_set()
                return
            # v3.10.466: saving an edit that changed nothing
            # used to rewrite the deck file and restart the
            # session (and warn about a pre-existing
            # duplicate); it just closes now.
            if question == base.question and \
                    answer == base.answer and \
                    hint_text == (base.hint or "").strip() and \
                    sorted(tags) == sorted(base.tags):
                close()
                self._flash_summary(self._t("card_saved"))
                return
            # v3.10.390: same duplicate warning as add,
            # excluding the card being edited.
            if dup_warned[0] != question and \
                    flashdrill.find_duplicate_question(
                        [c for c in self.state.cards
                         if c.source == card.source],
                        question, exclude=card):
                dup_warned[0] = question
                hint.configure(
                    text=self._t("duplicate_card_warn"))
                return
            try:
                fresh = self.state.edit_card(
                    card, question, answer, hint_text, tags,
                    base=base)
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
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)
        fields["new_card_question"].focus_set()

    def _delete_current_card(self, card=None) -> None:
        if card is None and self._card_input_locked():
            return
        if self._assessment_active():
            self._flash_summary(
                self._t("assessment_locked"), kind="warning")
            return
        card = card or self._current_card()
        if card is None:
            return

        def confirmed():
            try:
                self.state.delete_cards([card])
            except (OSError, ValueError) as error:
                self._show_notice(
                    self._t("title"),
                    self._t("action_failed", error=str(error)))
                return
            self._after_library_change()
            self._flash_summary(self._t("card_deleted"))
        self._confirm_sheet(self._t("delete_card"),
                            self._t("delete_confirm"), confirmed)

    def _open_browser(self) -> None:
        if self._assessment_active():
            self._flash_summary(
                self._t("assessment_locked"), kind="warning")
            return
        if self._browser_dialog is not None:
            self._browser_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "browser_title", "760x700")
        self._browser_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["browser"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        self._browser_signature = None
        self._browser_rendered = 0
        self._browser_after = None
        self._browser_anchor = None
        sort_buttons = {}
        mastery_buttons = {}

        def row_text(card) -> str:
            rec = self.state.stats.get(card.id, {})
            acc = flashdrill.card_accuracy(rec)
            marks = ("★ " if flashdrill._record_favorite(rec)
                     else "") + \
                ("⚠ " if flashdrill.is_leech(rec) else "")
            # v3.10.605: English "due/new" sat in a Chinese
            # UI; the row meta reads in the UI language.
            meta = (self._t("browser_due", date=rec["due"])
                    if rec.get("due")
                    else self._t("browser_new"))
            if acc is not None:
                meta += f" · {acc:.0%}"
            tags = " ".join("#" + t for t in card.tags)
            return (f"{marks}{card_list_line(card, include_tags=False)}"
                    f"   [{meta}] {tags}")[:130]

        def ensure_rendered(index: int) -> None:
            total = len(self._browser_cards)
            while self._browser_rendered <= index \
                    and self._browser_rendered < total:
                end = min(total, self._browser_rendered
                          + SEARCH_RENDER_CHUNK)
                listbox.insert("end", *[
                    row_text(card) for card in
                    self._browser_cards[self._browser_rendered:end]])
                self._browser_rendered = end

        def set_empty(shown: bool) -> None:
            empty = self._browser_empty_frame
            if shown and not empty.winfo_ismapped():
                listbox.pack_forget()
                scrollbar.pack_forget()
                empty.pack(fill="both", expand=True)
            elif not shown and empty.winfo_ismapped():
                empty.pack_forget()
                scrollbar.pack(side="right", fill="y")
                listbox.pack(side="left", fill="both", expand=True)

        def refresh(force: bool = False) -> None:
            signature = (entry.get().strip(), self._browser_sort,
                         self._browser_mastery)
            if not force and signature == self._browser_signature:
                return
            self._browser_signature = signature
            self._browser_anchor = None
            keep_ids = [self._browser_cards[i].id
                        for i in listbox.curselection()
                        if i < len(self._browser_cards)] \
                if force else []
            self._browser_cards = self.state.browser_cards(
                signature[0], self._browser_sort,
                mastery=self._browser_mastery)
            if not self._browser_cards:
                # v3.10.389: name the cause, like mobile —
                # empty deck / mastery filter / search.
                if not self.state.cards:
                    empty_key = "browser_empty_deck"
                elif self._browser_mastery and (
                        not signature[0]
                        or self.state.search(signature[0])):
                    empty_key = "browser_empty_filter"
                else:
                    empty_key = "search_empty"
                label = self._browser_empty_frame._empty_label
                label.configure(text=self._t(empty_key))
                self._browser_empty_frame._empty_text = \
                    self._t(empty_key)
            set_empty(not self._browser_cards)
            listbox.delete(0, "end")
            self._browser_rendered = 0
            ensure_rendered(0)
            if keep_ids and self._browser_cards:
                # v3.10.16: keep selection by card id, not index
                # (bulk delete/sort slid index selection onto
                # cards the user never picked).
                wanted = set(keep_ids)
                keep = tuple(i for i, c in
                             enumerate(self._browser_cards)
                             if c.id in wanted)
                if keep:
                    ensure_rendered(keep[-1])
                    for index in keep:
                        listbox.selection_set(index)
                    listbox.see(keep[0])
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

        def cancel_pending() -> None:
            if self._browser_after is not None:
                try:
                    window.after_cancel(self._browser_after)
                except Exception:
                    pass
                self._browser_after = None

        def flush_pending() -> None:
            cancel_pending()
            refresh()

        def schedule_refresh(_event=None):
            signature = (entry.get().strip(), self._browser_sort,
                         self._browser_mastery)
            if signature == self._browser_signature \
                    and self._browser_after is None:
                return None
            cancel_pending()

            def run():
                self._browser_after = None
                if window.winfo_exists():
                    refresh()

            self._browser_after = window.after(
                SEARCH_DEBOUNCE_MS, run)
            return None

        def move(delta: int, extend: bool = False):
            flush_pending()
            selection = listbox.curselection()
            current = selection[-1] if selection else None
            index = listbox_move_index(
                current, delta, len(self._browser_cards))
            if index is None:
                return "break"
            ensure_rendered(index)
            if extend and selection:
                anchor = self._browser_anchor
                if anchor is None:
                    anchor = selection[0]
                    self._browser_anchor = anchor
                listbox.selection_clear(0, "end")
                listbox.selection_set(min(anchor, index),
                                      max(anchor, index))
            else:
                self._browser_anchor = index
                listbox.selection_clear(0, "end")
                listbox.selection_set(index)
            listbox.activate(index)
            listbox.see(index)
            return "break"

        def set_sort(key):
            self._browser_sort = key
            cancel_pending()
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
        mastery_row.pack(fill="x", pady=(8, 0))

        def set_mastery(key):
            self._browser_mastery = key
            cancel_pending()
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

        results_frame = tk.Frame(body, bg=COLORS["panel"])
        results_frame.pack(fill="both", expand=True, pady=(10, 0))
        scrollbar = tk.Scrollbar(
            results_frame, width=SCROLLBAR_W, bg=COLORS["track"],
            troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, takefocus=0)
        style_scrollbar(scrollbar, COLORS["panel"])
        scrollbar.pack(side="right", fill="y")
        listbox = tk.Listbox(
            results_frame, font=self._ui_font("字", 17), bg=COLORS["card"],  # >=24px rows
            fg=COLORS["fg"], **selection_colors(), relief="flat", bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["hairline"],
            activestyle="none", selectmode="extended",
            yscrollcommand=scrollbar.set)
        style_listbox(listbox)
        attach_listbox_hover(listbox)
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=listbox.yview)
        self._browser_empty_frame = make_empty_state(
            results_frame, self.animator, CONTROL_ICONS["browser"],
            self._t("search_empty"), bg=COLORS["panel"])
        self._browser_entry = entry
        self._browser_listbox = listbox
        self._browser_cards: list = []

        def selected():
            return [self._browser_cards[i]
                    for i in listbox.curselection()]

        tag_entry = RoundedEntry(body, font=(FONT_CJK, 13), height=42,
                                 fill=COLORS["card"],
                                 bg=COLORS["panel"],
                                 radius=RADIUS["input"] + 4)
        tag_entry.pack(fill="x", pady=(10, 0))

        def close():
            cancel_pending()
            self._browser_dialog = None
            window.destroy()

        def jump(_event=None):
            if _event is not None \
                    and pointer_chord_event(_event):
                return None
            if _event is not None and getattr(
                    _event, "keysym", "") in ("Return", "KP_Enter") \
                    and not plain_key_event(_event):
                return None
            flush_pending()
            cards = selected()
            if not cards and self._browser_cards:
                cards = [self._browser_cards[0]]
            if cards:
                close()
                self._jump_to_card(cards[0])
            return "break"

        def bulk_favorite():
            flush_pending()
            cards = selected()
            if not cards:
                # v3.10.407: was a silent no-op (looked broken);
                # mobile already said select cards first.
                self._flash_summary(self._t("select_first"))
                return
            newly = self.state.bulk_favorite(cards)
            refresh(force=True)
            self._draw_dashboard()
            self._flash_summary(
                self._t("bulk_fav_done", count=newly)
                if newly else self._t("bulk_fav_already"))

        def bulk_delete():
            flush_pending()
            cards = selected()
            if not cards:
                return

            def confirmed():
                try:
                    removed = self.state.delete_cards(cards)
                except BulkPartialError as partial:
                    refresh(force=True)
                    self._after_library_change()
                    self._show_notice(
                        self._t("title"),
                        self._t("bulk_partial", done=partial.done,
                                total=partial.total,
                                error=str(partial.error)))
                    return
                except (OSError, ValueError) as error:
                    self._show_notice(
                        self._t("title"),
                        self._t("action_failed", error=str(error)))
                    return
                refresh(force=True)
                self._after_library_change()
                self._flash_summary(
                    self._t("cards_deleted", count=removed))
            self._confirm_sheet(
                self._t("bulk_delete"),
                self._t("delete_many_confirm", count=len(cards)),
                confirmed)

        def bulk_tag():
            flush_pending()
            cards = selected()
            tags = parse_tag_input(tag_entry.get())
            if not cards:
                self._flash_summary(self._t("select_first"))
                return
            if not tags:
                self._flash_summary(self._t("tag_first"))
                return
            wanted = {t.lower() for t in tags}
            changed = sum(
                1 for c in cards
                if not wanted <= {t.lower() for t in c.tags})
            try:
                self.state.bulk_add_tags(cards, tags)
            except BulkPartialError as partial:
                refresh(force=True)
                self._refresh_tags()
                self._show_notice(
                    self._t("title"),
                    self._t("bulk_partial", done=partial.done,
                            total=partial.total,
                            error=str(partial.error)))
                return
            except (OSError, ValueError) as error:
                self._show_notice(
                    self._t("title"),
                    self._t("action_failed", error=str(error)))
                return
            tag_entry.delete(0, "end")
            refresh(force=True)
            self._refresh_tags()
            self._flash_summary(
                self._t("bulk_tag_done", count=changed)
                if changed else self._t("bulk_tag_already"))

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
        def on_select(_event=None):
            selection = listbox.curselection()
            if selection and selection[-1] >= \
                    self._browser_rendered - 20:
                ensure_rendered(min(
                    len(self._browser_cards) - 1,
                    self._browser_rendered + SEARCH_RENDER_CHUNK - 1))

        entry.bind("<KeyRelease>", schedule_refresh)
        entry.bind("<Return>", jump)  # + KP_Enter via RoundedEntry
        # v3.10.417: Enter in the tag field adds the tags,
        # like mobile; before it did nothing.
        tag_entry.bind("<Return>",
                       lambda _e: bulk_tag() or "break"
                       if plain_key_event(_e) else None)
        # v3.10.595: plain Arrow/Page moves, Shift alone
        # extends; Ctrl/Alt chords belong to the field/OS.
        entry.bind("<Down>", lambda _e: move(1)
                   if plain_key_event(_e) else None)
        entry.bind("<Up>", lambda _e: move(-1)
                   if plain_key_event(_e) else None)
        entry.bind("<Shift-Down>",
                   lambda _e: move(1, extend=True)
                   if extend_key_event(_e) else None)
        entry.bind("<Shift-Up>",
                   lambda _e: move(-1, extend=True)
                   if extend_key_event(_e) else None)
        entry.bind("<Next>", lambda _e: move(10)
                   if plain_key_event(_e) else None)
        entry.bind("<Prior>", lambda _e: move(-10)
                   if plain_key_event(_e) else None)
        entry.bind("<KP_Down>", lambda _e: move(1)
                   if plain_key_event(_e) else None)
        entry.bind("<KP_Up>", lambda _e: move(-1)
                   if plain_key_event(_e) else None)
        entry.bind("<Shift-KP_Down>",
                   lambda _e: move(1, extend=True)
                   if extend_key_event(_e) else None)
        entry.bind("<Shift-KP_Up>",
                   lambda _e: move(-1, extend=True)
                   if extend_key_event(_e) else None)
        entry.bind("<KP_Next>", lambda _e: move(10)
                   if plain_key_event(_e) else None)
        entry.bind("<KP_Prior>", lambda _e: move(-10)
                   if plain_key_event(_e) else None)
        listbox.bind("<Double-Button-1>", jump)
        listbox.bind("<Return>", jump)
        listbox.bind("<KP_Enter>", jump)
        listbox.bind("<<ListboxSelect>>", on_select)
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)
        attach_chunk_scroll(
            listbox, scrollbar,
            rendered=lambda: self._browser_rendered,
            total=lambda: len(self._browser_cards),
            ensure_rendered=ensure_rendered)
        refresh(force=True)
        entry.focus_set()


    # -- v3.5.8 folders / mastery / Quizlet import -------------------
    def _folders(self) -> list[dict]:
        """Folders from settings (deck files are never touched)."""
        return flashdrill.clean_folders(self.settings.get("folders"))

    def _save_folders(self, folders: list[dict]) -> bool:
        self.settings["folders"] = flashdrill.clean_folders(folders)
        return self._save_settings_quiet()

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

    def _deck_meta_text(self, cards: int, due: int) -> str:
        # v3.10.394: plain deck info, same as mobile — an
        # empty deck says what to do next and "review 0"
        # never shows.
        key = ("deck_meta" if due > 0 else "deck_meta_none") \
            if cards > 0 else "deck_meta_empty"
        return self._t(key, cards=cards, due=due)

    def _folder_meta_text(self, decks: int, cards: int,
                          due: int) -> str:
        key = ("folder_meta" if due > 0
               else "folder_meta_none") \
            if cards > 0 else "folder_meta_empty"
        return self._t(key, decks=decks, cards=cards, due=due)

    def _mastery_line(self, mastery: dict) -> str:
        # Empty deck: no wall of zeros under the deck name.
        if not mastery or not mastery.get("total"):
            return ""
        return self._t(
            "mastery_line", unseen=mastery.get("unseen", 0),
            learning=mastery.get("learning", 0),
            mastered=mastery.get("mastered", 0),
            percent=flashdrill._round_half_up(
                100 * mastery.get("progress", 0.0)))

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
        # v3.10.25: guard first — _load's own guard returning
        # used to fall through to merging + _start_session,
        # abandoning the round anyway.
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        paths = [Path(k) for k in folder.get("decks", [])
                 if Path(k).exists()]
        if not paths:
            self._flash_summary(self._t("folder_no_decks"),
                                kind="warning")
            return
        if not flashdrill.folder_cards(
                folder, self.state.deck_entries(paths)):
            # v3.10.448: member decks exist but hold no
            # cards — say so, not "no decks".
            self._flash_summary(self._t("folder_no_cards"),
                                kind="warning")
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
            "folders_title", "720x700", reopen=self._open_folders)
        self._folders_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["folders"], bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)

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
            name = name_entry.get().strip()
            # v3.10.402: blank used to silently create a folder
            # called 資料夾/Folders and duplicates were allowed
            # (mobile fixed the same way) — explain, keep dialog.
            problem = flashdrill.folder_name_problem(
                self._folders(), name)
            if problem:
                self._flash_summary(self._t(
                    "folder_name_duplicate"
                    if problem == "duplicate"
                    else "folder_name_too_long"
                    if problem == "too_long"
                    else "folder_name_empty"), kind="warning")
                return
            folders, folder = flashdrill.create_folder(
                self._folders(), name)
            if folder is None:
                # v3.7.6: at MAX_FOLDERS create_folder reports
                # failure instead of appending a folder that
                # clean_folders would silently drop.  Keep the
                # dialog (and the typed name) and say why.
                self._flash_summary(self._t(
                    "folder_limit", n=flashdrill.MAX_FOLDERS),
                    kind="warning")
                return
            self._save_folders(folders)
            close()
            self._open_folder_edit(folder["id"])

        # v3.10.417: Enter in the name field creates, like
        # mobile; before it did nothing.
        name_entry.bind("<Return>", lambda _e: create() or "break"
                        if plain_key_event(_e) else None)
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
            make_empty_state(
                body, self.animator, CONTROL_ICONS["folders"],
                self._t("folder_empty"), bg=COLORS["panel"],
                wraplength=560).pack(fill="x")
        summaries = self.state.folder_summaries(
            folders, self._known_deck_paths())
        for folder, summary in zip(folders, summaries):
            card = tk.Frame(body, bg=COLORS["panel"])
            card.pack(fill="x", pady=(14, 0))
            title = tk.Label(
                card, text=folder["name"],
                bg=COLORS["panel"], fg=COLORS["fg"],
                font=self._ui_font(folder["name"], 15, True))
            title.pack(anchor="w")
            meta = " · ".join(part for part in (
                self._folder_meta_text(
                    summary["deck_count"], summary["cards"],
                    summary["due"]),
                self._mastery_line(summary["mastery"])) if part)
            tk.Label(card, text=meta, bg=COLORS["panel"],
                     fg=COLORS["muted"],
                     font=self._ui_font(meta, 12)).pack(anchor="w",
                                                        pady=(2, 6))
            if summary["mastery"].get("total"):
                self._mastery_bar(
                    card, summary["mastery"]).pack(
                        fill="x", pady=(0, 8))
            actions = tk.Frame(card, bg=COLORS["panel"])
            actions.pack(fill="x")

            def practice(f=folder):
                close()
                self._practice_folder(f)

            def edit(f=folder):
                close()
                self._open_folder_edit(f["id"])

            def delete(f=folder, summary=summary):
                # v3.10.402: one tap used to delete the folder
                # with no confirmation (mobile asks first).
                def confirmed():
                    saved = self._save_folders(
                        flashdrill.delete_folder(
                            self._folders(), f["id"]))
                    if saved:
                        self._flash_summary(
                            self._t("folder_deleted"))
                    reopen()
                self._confirm_sheet(
                    self._t("folder_delete"),
                    self._t("folder_delete_confirm",
                            name=f["name"],
                            n=summary["deck_count"]),
                    confirmed)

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
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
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
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
            make_empty_state(
                body, self.animator, CONTROL_ICONS["decks"],
                self._t("folder_decks_empty"),
                bg=COLORS["panel"]).pack(fill="x")
        # v3.10.402: only the first 14 decks were shown, so a
        # member beyond that could never be removed and the
        # rest were invisible with no explanation.  The list
        # scrolls like the decks dialog (cap 60), members come
        # first (always removable), and any cap is stated.
        ordered = sorted(
            zip(paths, entries),
            key=lambda pair: str(pair[0]) not in members)
        if len(ordered) > 60:
            more = self._t("folder_decks_more",
                           n=len(ordered) - 60)
            tk.Label(body, text=more, bg=COLORS["panel"],
                     fg=COLORS["faint"],
                     font=self._ui_font(more, 11)).pack(
                         anchor="w", pady=(0, 6))
        scroll_frame = tk.Frame(body, bg=COLORS["panel"])
        scroll_frame.pack(fill="both", expand=True)
        canvas = tk.Canvas(scroll_frame, bg=COLORS["panel"],
                           highlightthickness=0, bd=0,
                           takefocus=0)
        scrollbar = tk.Scrollbar(
            scroll_frame, orient="vertical",
            command=canvas.yview, width=SCROLLBAR_W,
            bg=COLORS["track"], troughcolor=COLORS["panel"],
            activebackground=COLORS["faint"],
            highlightthickness=0, bd=0, takefocus=0)
        style_scrollbar(scrollbar, COLORS["panel"])
        autohide_scrollbar(canvas, scrollbar)
        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        content = tk.Frame(canvas, bg=COLORS["panel"])
        content_id = canvas.create_window(
            (0, 0), window=content, anchor="nw")

        def _layout(_event=None):
            try:
                canvas.itemconfigure(
                    content_id,
                    width=max(10, canvas.winfo_width()))
                canvas.configure(
                    scrollregion=canvas.bbox("all"))
            except Exception:
                pass
        content.bind("<Configure>", _layout)
        canvas.bind("<Configure>", _layout)

        def _wheel(event):
            delta = getattr(event, "delta", 0)
            step = -1 if delta > 0 or \
                getattr(event, "num", 0) == 4 else 1
            canvas.yview_scroll(step, "units")
            return "break"
        window.bind("<MouseWheel>", _wheel)
        window.bind("<Button-4>", _wheel)
        window.bind("<Button-5>", _wheel)
        for path, entry in ordered[:60]:
            key = str(path)
            mastery = flashdrill.mastery_summary(
                entry["cards"], self.state.stats)
            row = tk.Frame(content, bg=COLORS["panel"])
            row.pack(fill="x", pady=4)
            # v3.10.394: toggle reuses the same meta suffix —
            # it used to drop the card count on first tap.
            meta_suffix = " · ".join(part for part in (
                self._deck_meta_text(
                    len(entry["cards"]),
                    sum(1 for c in entry["cards"]
                        if not flashdrill.is_suspended_card(
                            self.state.stats, c)
                        and flashdrill.is_due(
                            self.state.stats.get(c.id)))),
                self._mastery_line(mastery)) if part)
            label = (f"{'✓' if key in members else '○'} "
                     f"{path.name} · {meta_suffix}")
            holder = {}

            def toggle(k=key, p=path, suffix=meta_suffix,
                       h=holder):
                if k in members:
                    members.discard(k)
                elif len(members) >= flashdrill.MAX_FOLDER_DECKS:
                    # v3.10.402: save used to silently truncate
                    # past the cap (mobile toasts while picking).
                    self._flash_summary(self._t(
                        "folder_deck_limit",
                        n=flashdrill.MAX_FOLDER_DECKS),
                        kind="warning")
                    return
                else:
                    members.add(k)
                on = k in members
                h["btn"].configure(
                    text=(f"{'✓' if on else '○'} {p.name} · "
                          + suffix)[:72],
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
            typed = name_entry.get().strip()
            if typed != folder["name"]:
                problem = flashdrill.folder_name_problem(
                    self._folders(), typed, exclude_id=folder_id)
                if problem:
                    self._flash_summary(self._t(
                        "folder_name_duplicate"
                        if problem == "duplicate"
                        else "folder_name_too_long"
                        if problem == "too_long"
                        else "folder_name_empty"),
                        kind="warning")
                    return
            folders = flashdrill.rename_folder(
                self._folders(), folder_id,
                typed or folder["name"])
            folders = flashdrill.set_folder_decks(
                folders, folder_id,
                [str(p) for p in paths if str(p) in members]
                + [k for k in folder["decks"]
                   if k in members
                   and k not in {str(p) for p in paths}])
            saved = self._save_folders(folders)
            close()
            if saved:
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
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)
        name_entry.focus_set()

    def _open_quizlet_import(self) -> None:
        """Quizlet-format sheet: paste/file, separators, preview."""
        if self._assessment_blocked():
            return
        self._flush_mc_pending()
        if self._quizlet_dialog is not None:
            self._quizlet_dialog.lift()
            return
        window, body, header = self._sheet_dialog(
            "quizlet_title", "720x760")
        self._quizlet_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["import_quizlet"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)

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
            **inactive_selection_colors(),
            insertbackground=COLORS["fg"], relief="flat", bd=0,
            highlightthickness=1,
            highlightbackground=COLORS["hairline"],
            highlightcolor=focus_ring_color(), padx=14, pady=10)
        text_box.pack(fill="x")

        def pick_file():
            chosen = filedialog.askopenfilename(
                title=self._t("quizlet_title"),
                filetypes=[("Text", "*.txt *.csv *.tsv"),
                           ("All files", "*.*")])
            if not chosen:
                return
            try:
                content = flashdrill.decode_text_bytes(
                    Path(chosen).read_bytes())
            except (OSError, ValueError) as error:
                self._show_notice(
                    self._t("quizlet_title"),
                    self._t("quizlet_failed", error=str(error)))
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
            preview_label.configure(
                text=self._t(
                    "quizlet_preview" if total
                    else "quizlet_preview_empty", count=total),
                fg=COLORS["fg"] if total else COLORS["red"])
            lines = [
                f"{flashdrill.import_preview_sample(c.question, 60)}"
                f"  →  "
                f"{flashdrill.import_preview_sample(c.answer, 60)}"
                for c in preview["cards"]]
            if preview["warnings"]:
                lines.append("⚠ " + preview["warnings"][0])
            preview_box.configure(
                text="\n".join(lines)[:900] or "—")
            # Nothing to import: the confirm pill disables
            # instead of inviting a tap that only fails (v3.8.1);
            # the red preview line above says how to recover.
            confirm_btn.configure(
                text=self._t("quizlet_confirm", count=total),
                state="normal" if total else "disabled")

        def confirm():
            term, card = separators()
            try:
                deck, imported, warnings = \
                    self.state.import_quizlet_text(
                        text_box.get("1.0", "end"), term, card,
                        title=name_entry.get().strip() or "Quizlet")
            except (OSError, ValueError) as error:
                self._show_notice(
                    self._t("quizlet_title"),
                    self._t("quizlet_failed", error=str(error)))
                return
            if not imported:
                # Import always gives feedback, even on failure.
                self._flash_summary(self._t("quizlet_none"), kind="warning")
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

        self._quizlet_confirm_btn = confirm_btn
        self._quizlet_preview_label = preview_label
        self._quizlet_text_box = text_box
        text_box.bind("<KeyRelease>", refresh)
        # Mouse paste fires no key release; refresh after the
        # paste lands so preview/confirm never lag (v3.8.1).
        text_box.bind("<<Paste>>",
                      lambda _e: window.after_idle(refresh))
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)
        refresh()
        text_box.focus_set()

    def _import_csv(self) -> None:
        if self._assessment_blocked():
            return
        chosen = filedialog.askopenfilename(
            title=self._t("import_title"),
            filetypes=[("CSV/TSV/Anki", "*.csv *.tsv *.txt *.apkg"),
                       ("All files", "*.*")])
        if not chosen:
            return
        # v3.10.17: preview (sample + encoding warning)
        # before anything lands — GBK mojibake used to import
        # silently with no chance to back out.
        try:
            preview = self.state.preview_import_file(
                Path(chosen))
        except (OSError, ValueError) as error:
            self._show_notice(
                self._t("import_title"),
                self._t("import_failed", error=str(error)))
            return
        if not preview["total"]:
            body = self._t("import_none")
            if preview["warnings"]:
                body += "\n\n" + "\n".join(preview["warnings"])
            self._show_text_dialog(self._t("import_title"), body)
            return
        lines = [self._t("quizlet_preview",
                         count=preview["total"])]
        for card in preview["cards"]:
            # v3.10.539: sample rows as a person reads them —
            # a photo side is plain words, not its markup, and
            # a long/multi-line side cannot flood the sheet.
            lines.append(
                f"{flashdrill.import_preview_sample(card.question, 60)}"
                f" → "
                f"{flashdrill.import_preview_sample(card.answer, 60)}")
        if preview.get("decode_warning") == "gbk":
            lines.append(
                "偵測為 GBK 簡體，已以 GB18030 解碼 / "
                "GBK detected, decoded as GB18030")
        elif preview.get("decode_warning"):
            lines.append(
                "Big5/GBK 無法確定，已以 Big5 解碼，"
                "請檢查上方樣本是否亂碼 / Big5-GBK "
                "ambiguous, decoded as Big5 — check sample")
        if preview["warnings"]:
            lines.extend(preview["warnings"])

        def confirm_import():
            if self._assessment_blocked():
                return
            try:
                deck, imported, warnings = \
                    self.state.import_previewed(preview)
            except (OSError, ValueError) as error:
                self._show_notice(
                    self._t("import_title"),
                    self._t("import_failed", error=str(error)))
                return
            self.settings["recent_decks"] = [
                str(p) for p in self.state.deck_paths]
            self._save_settings_quiet()
            self._after_library_change()
            message = self._t("import_done",
                              count=len(imported),
                              deck=deck.name)
            self._flash_summary(message)
            if warnings:
                self._show_text_dialog(
                    self._t("import_title"),
                    message + "\n\n" + "\n".join(warnings))

        self._confirm_sheet(self._t("import_title"),
                            "\n".join(lines), confirm_import)

    def _export_print(self) -> None:
        if self._assessment_blocked():
            return
        if not self.state.select(self._selected_mode(),
                                 self._selected_tag()):
            self._flash_scope_empty()
            return
        chosen = filedialog.asksaveasfilename(
            title=self._t("print_title"), defaultextension=".html",
            initialfile="cardmark-print.html",
            filetypes=[("HTML", "*.html"), ("All files", "*.*")])
        if not chosen:
            return
        if not self._write_export(
                self._t("print_title"), chosen,
                self.state.printable_html(
                    self.language, self._selected_mode(),
                    self._selected_tag())):
            return
        self._show_notice(
            self._t("title"),
            self._t("print_done",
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
        # v3.10.502: defer (unstamped) during an assessment
        # — the dashboard redraws behind it, and stamping
        # there spent today's reminder unseen (phone
        # mirror).  plan_reminder_due also heals the stamp
        # spelling and the switch spelling in one place.
        if self._assessment_active():
            return
        plan = self.study_plan
        code = (info.get("reminder") or {}).get("code")
        from datetime import date as _date
        today = _date.today().isoformat()
        if not flashdrill.plan_reminder_due(
                plan, code,
                self.settings.get("plan_reminded_date"),
                today):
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
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
            value=flashdrill._plan_reminder(plan)
            if plan else True)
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
            # v3.10.432: an empty quota box healed back to
            # the 10/50 defaults and over-cap values
            # clamped, closing as if saved as typed.
            for key, cap in (
                    ("plan_daily_new",
                     flashdrill.PLAN_MAX_NEW),
                    ("plan_daily_review",
                     flashdrill.PLAN_MAX_REVIEW)):
                if flashdrill.plan_quota_input_problem(
                        entries[key].get(), cap):
                    preview.configure(
                        text=self._t("plan_quota_bad"),
                        fg=COLORS["red"],
                        font=self._ui_font(
                            self._t("plan_quota_bad"), 12))
                    try:
                        entries[key].focus_set()
                    except Exception:
                        pass
                    return
            self.study_plan = draft_plan()
            if self.study_plan is None:
                self.settings.pop("study_plan", None)
            else:
                self.settings["study_plan"] = self.study_plan
            saved = self._save_settings_quiet()
            close()
            self._draw_dashboard(force=True)
            if saved:
                self._flash_summary(self._t("plan_saved"))

        def clear():
            self.study_plan = None
            self.settings.pop("study_plan", None)
            saved = self._save_settings_quiet()
            close()
            self._draw_dashboard(force=True)
            if saved:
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
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)
        entries["plan_target"].focus_set()

    def _open_share_dialog(self) -> None:
        if self._assessment_blocked():
            return
        existing = getattr(self, "_share_dialog", None)
        if existing is not None:
            try:
                existing.lift()
                return
            except Exception:
                self._share_dialog = None
        window, body, header = self._sheet_dialog(
            "share_title", "560x680",
            reopen=self._open_share_dialog)
        self._share_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["share_pack"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        # v3.10.458: say before exporting what the limits
        # cut — desktop exported a >10,000-card / over-long
        # deck silently (the phone at least showed dropped).
        if pack.get("dropped_cards"):
            current += "\n" + self._t(
                "share_dropped", n=pack["dropped_cards"])
        if pack.get("truncated_cards"):
            current += "\n" + self._t(
                "share_truncated", n=pack["truncated_cards"])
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
                self._flash_summary(self._t("share_empty"), kind="warning")
                return
            chosen = filedialog.asksaveasfilename(
                title=self._t("share_title"),
                defaultextension=".cardmark.json",
                initialfile=(
                    flashdrill.safe_export_filename(
                        pack["name"]) + ".cardmark.json"),
                filetypes=[("CardMark share pack",
                            "*.cardmark.json"),
                           ("JSON", "*.json"),
                           ("All files", "*.*")])
            if not chosen:
                return
            if not self._write_export(
                    self._t("share_title"), chosen,
                    flashdrill.share_pack_json(pack)):
                return
            close()
            self._flash_summary(self._t(
                "share_exported", path=Path(chosen).name))

        def copy_text(text, done_key):
            # v3.10.523: a clipboard failure used to raise
            # out of the dialog (or claim success); say so
            # in plain words and keep the sheet open.
            try:
                self.clipboard_clear()
                self.clipboard_append(text)
                self.update()
            except Exception:
                self._flash_summary(
                    self._t("share_copy_failed"),
                    kind="warning")
                return
            close()
            self._flash_summary(self._t(done_key))

        def copy_share_text():
            if not pack["card_count"]:
                self._flash_summary(self._t("share_empty"), kind="warning")
                return
            copy_text(flashdrill.share_text(
                pack, language=self.language),
                "share_copied_text")

        def copy_code():
            if not pack["card_count"]:
                self._flash_summary(self._t("share_empty"), kind="warning")
                return
            try:
                code = flashdrill.encode_share_code(pack)
            except ValueError:
                # v3.10.423: a huge pack raises here; it used
                # to escape the click handler with no feedback.
                self._flash_summary(
                    self._t("share_code_too_big"), kind="warning")
                return
            if len(code) > 8000:
                self._flash_summary(
                    self._t("share_code_too_big"), kind="warning")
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
                    flashdrill.decode_text_bytes(Path(chosen).read_bytes()))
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

        paste_entry.bind("<Return>", lambda _e: import_code()
                         if plain_key_event(_e) else None)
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
        window.bind("<Escape>", lambda _e: close() if close_key_event(_e) else None)
        window.protocol("WM_DELETE_WINDOW", close)

    def _open_share_preview(self, parsed: dict) -> None:
        """Custom confirm sheet: name/count/images/samples first,
        nothing is imported until the user confirms."""
        window, body, header = self._sheet_dialog(
            "share_preview_title", "560x520")
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["share_pack"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        # v3.10.423: desktop preview hid dropped/truncated
        # cards entirely (mobile showed dropped only).
        if parsed.get("dropped_cards"):
            lines.append(self._t(
                "share_dropped", n=parsed["dropped_cards"]))
        if parsed.get("truncated_cards"):
            lines.append(self._t(
                "share_truncated",
                n=parsed["truncated_cards"]))
        lines.append(self._t("share_preview_note"))
        text = "\n\n".join(lines)
        tk.Label(body, text=text, bg=COLORS["panel"],
                 fg=COLORS["fg"], font=self._ui_font(text, 13),
                 wraplength=480, justify="left").pack(
                     anchor="w", pady=(18, 18))

        def confirm():
            try:
                target, cards = self.state.import_share_pack(parsed)
            except (OSError, ValueError) as error:
                self._show_notice(
                    self._t("share_title"),
                    self._t("import_failed", error=str(error)))
                return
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
        window.bind("<Escape>", lambda _e: window.destroy() if close_key_event(_e) else None)

    def _open_sprint(self) -> None:
        if self._assessment_blocked():
            return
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
            self._flash_summary(self._t("sprint_unavailable"), kind="warning")
            return
        self._sprint_game = game
        window, body, header = self._sheet_dialog(
            "sprint_title", "700x560")
        self._sprint_dialog = window
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["sprint"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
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
        window.bind("<Escape>", lambda _e: self._close_sprint() if close_key_event(_e) else None)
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
        return self._save_settings_quiet()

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
            self._flash_summary(self._t("sprint_unavailable"), kind="warning")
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
            "daily_goal_title", "440x520")
        badge = IconBadge(header, self.animator,
                          CONTROL_ICONS["daily_goal"],
                          bg=COLORS["panel"])
        badge.pack(side="left", padx=(0, SHEET_BADGE_GAP),
                   before=window._sheet_title_label)
        entry = RoundedEntry(body, font=(FONT_CJK, 18), height=52,
                             fill=COLORS["card"], bg=COLORS["panel"],
                             radius=RADIUS["input"] + 4)
        entry.pack(fill="x", pady=(22, 0))
        entry.insert(0, str(self.daily_goal))
        # v3.10.464: snapshot for field-level save below.
        goal_snapshot = {
            "daily_goal": self.daily_goal,
            "scheduler_algorithm": self.scheduler_algorithm,
            "retention_percent": flashdrill._round_half_up(
                self.fsrs_retention * 100),
        }
        tk.Label(body, text=self._t("daily_goal_hint"),
                 bg=COLORS["panel"], fg=COLORS["muted"],
                 font=(FONT_CJK, 12), wraplength=420,
                 justify="left").pack(anchor="w", pady=(8, 0))
        tk.Label(body, text=self._t("scheduler_title"),
                 bg=COLORS["panel"], fg=COLORS["muted"],
                 font=(FONT_CJK, 12)).pack(anchor="w", pady=(18, 6))
        tk.Label(body, text=self._t("scheduler_hint"),
                 bg=COLORS["panel"], fg=COLORS["muted"],
                 font=(FONT_CJK, 12), wraplength=420,
                 justify="left").pack(anchor="w", pady=(0, 6))
        scheduler = {"value": self.scheduler_algorithm}
        fsrs_widgets = {}  # filled below; paint_algo greys them
        algo_row = tk.Frame(body, bg=COLORS["panel"])
        algo_row.pack(fill="x")
        algo_buttons = {}

        def paint_algo():
            for value, button in algo_buttons.items():
                on = scheduler["value"] == value
                button.configure(
                    fill=COLORS["accent"] if on else COLORS["badge"],
                    fg=COLORS["accent_fg"] if on else COLORS["text"])
            # v3.10.391: retention + spacing tune only affect
            # FSRS; under SM-2 they used to stay editable and
            # save silently with no effect (mobile disabled
            # them).  Grey them out the same way here.
            fsrs_on = scheduler["value"] == "fsrs"
            if "retention" in fsrs_widgets:
                fsrs_widgets["retention"].set_enabled(fsrs_on)
            if "optimize" in fsrs_widgets:
                fsrs_widgets["optimize"].configure(
                    state="normal" if fsrs_on else "disabled")

        algo_labels = (("sm2", "Classic SM-2"), ("fsrs", "Memory-based FSRS")) \
            if self.language == "en" else \
            (("sm2", "經典排程 SM-2"), ("fsrs", "依記憶調整 FSRS"))
        for value, label in algo_labels:
            button = AnimatedButton(
                algo_row, self.animator, text=label,
                command=lambda v=value: (
                    scheduler.update(value=v), paint_algo()),
                height=44, radius=RADIUS["pill"],
                fill=COLORS["badge"], bg=COLORS["panel"])
            button.pack(side="left", fill="x", expand=True,
                        padx=(0, 8) if value == "sm2" else 0)
            algo_buttons[value] = button
        paint_algo()
        tk.Label(body, text=self._t("retention_title"),
                 bg=COLORS["panel"], fg=COLORS["muted"],
                 font=(FONT_CJK, 12)).pack(anchor="w", pady=(16, 6))
        retention_entry = RoundedEntry(
            body, font=(FONT_CJK, 16), height=48,
            fill=COLORS["card"], bg=COLORS["panel"],
            radius=RADIUS["input"] + 4)
        retention_entry.pack(fill="x")
        fsrs_widgets["retention"] = retention_entry
        retention_entry.insert(
            0, str(flashdrill._round_half_up(
                self.fsrs_retention * 100)))
        optimize_status = tk.Label(
            body, text="", bg=COLORS["panel"],
            fg=COLORS["muted"], font=(FONT_CJK, 12),
            wraplength=420, justify="left")

        def optimize_fsrs():
            result = flashdrill.fsrs_optimize(self.state.stats)
            if result["samples"] < 50:
                text = self._t("fsrs_optimize_need",
                               samples=result["samples"])
            elif result["adopted"]:
                longer = result["scale"] >= self.fsrs_scale
                self.fsrs_scale = result["scale"]
                self.settings["fsrs_scale"] = self.fsrs_scale
                self._save_settings_quiet()
                text = self._t(
                    "fsrs_optimize_done",
                    samples=result["samples"],
                    dir=("longer" if longer else "shorter")
                    if self.lang == "en"
                    else ("拉長" if longer else "縮短"))
            else:
                text = self._t("fsrs_optimize_keep",
                               samples=result["samples"])
            optimize_status.configure(text=text)

        optimize_button = AnimatedButton(
            body, self.animator, text=self._t("fsrs_optimize"),
            command=optimize_fsrs, height=44,
            radius=RADIUS["pill"], fill=COLORS["badge"],
            bg=COLORS["panel"])
        optimize_button.pack(fill="x", pady=(14, 0))
        fsrs_widgets["optimize"] = optimize_button
        paint_algo()  # apply SM-2 greying on open
        optimize_status.pack(anchor="w", pady=(6, 0))

        def save():
            # v3.10.404: an empty/typo goal used to silently
            # become 20 (or clamp) and close the dialog.
            if flashdrill.daily_goal_input_problem(entry.get()):
                self._flash_summary(self._t("daily_goal_bad"))
                try:
                    entry.focus_set()
                except Exception:
                    pass
                return
            # v3.10.432: same for "how much to remember" —
            # empty healed to 90, 10/999 clamped silently.
            # Only checked with FSRS picked (greyed in SM-2).
            if scheduler["value"] == "fsrs" and \
                    flashdrill.retention_input_problem(
                        retention_entry.get()):
                self._flash_summary(self._t("retention_bad"))
                try:
                    retention_entry.focus_set()
                except Exception:
                    pass
                return
            # v3.10.464: only fields changed in this dialog
            # apply (mobile goalSheetMerge parity) — saving
            # untouched used to round a stored 90.5% retention
            # to the displayed 91% and overwrite a newer
            # settings file value with the stale form value.
            typed_goal = flashdrill.clean_daily_goal(entry.get())
            if typed_goal != goal_snapshot["daily_goal"]:
                self.daily_goal = typed_goal
                self.settings["daily_goal"] = self.daily_goal
            typed_algo = flashdrill.clean_scheduler_algorithm(
                scheduler["value"])
            if typed_algo != goal_snapshot["scheduler_algorithm"]:
                self.scheduler_algorithm = typed_algo
                self.settings["scheduler_algorithm"] = \
                    self.scheduler_algorithm
            # v3.10.533: "90%" typed in the percent box
            # applies, like the validation above accepts.
            if flashdrill.retention_setting_ok(
                    retention_entry.get()):
                typed_percent = round(
                    flashdrill.clean_retention(
                        retention_entry.get()) * 100)
            else:
                typed_percent = goal_snapshot["retention_percent"]
            if typed_percent != goal_snapshot["retention_percent"]:
                self.fsrs_retention = flashdrill.clean_retention(
                    retention_entry.get())
                self.settings["fsrs_retention"] = \
                    self.fsrs_retention
            saved = self._save_settings_quiet()
            window.destroy()
            self._draw_dashboard()
            if saved:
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
        entry.bind("<Return>", lambda _e: save()
                       if plain_key_event(_e) else None)
        # v3.10.417: Enter in the retention field saves too.
        retention_entry.bind("<Return>", lambda _e: save()
                       if plain_key_event(_e) else None)
        window.bind("<Escape>", lambda _e: window.destroy() if close_key_event(_e) else None)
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
        _sheet_w, sheet_h = self._place_sheet(window, 920, 1120)
        window.minsize(min(720, _sheet_w), min(720, sheet_h))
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
        # Coalesce resize frames onto idle (v3.8.5): a drag
        # fires Configure per pixel, and repainting 200+ canvas
        # items (plus, before, two O(deck) aggregates) per frame
        # made the page lag the window edge.
        canvas.bind("<Configure>",
                    lambda _e: self._schedule_stats_page_draw(canvas))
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
        window.bind("<Escape>", lambda _e: window.destroy() if close_key_event(_e) else None)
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
            # v3.10.528: matchBest6 / match_best_06 and a
            # best written as text ("２５") are the same
            # best the cleaner and phone read; only exact
            # match_best_ numeric keys counted before.
            folded = flashdrill._record_fold(str(key))
            if not (folded.startswith("matchbest")
                    and folded[9:].isdigit()):
                continue
            if isinstance(value, bool):
                continue
            seconds = flashdrill._safe_float(value, 0.0)
            if seconds > 0:
                best = seconds if best is None \
                    else min(best, seconds)
        return float(best) if best is not None else None

    def _schedule_stats_page_draw(self, canvas) -> None:
        if getattr(canvas, "_cm_stats_pending", None) is not None:
            return

        def run():
            canvas._cm_stats_pending = None  # type: ignore[attr-defined]
            try:
                if canvas.winfo_exists():
                    self._draw_stats_page(canvas)
            except Exception:
                pass

        try:
            canvas._cm_stats_pending = canvas.after_idle(run)  # type: ignore[attr-defined]
        except Exception:
            canvas._cm_stats_pending = None  # type: ignore[attr-defined]
            self._draw_stats_page(canvas)

    def _draw_stats_page(self, canvas) -> None:
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w <= 10 or h <= 10:
            return
        match_best = self._match_best_seconds()
        # Frame memo + cached aggregates (v3.8.5), signature on
        # the canvas like the dashboard's.
        try:
            sig = (w, h, self.state._dashboard_keys()[0],
                   self.language, THEME_GENERATION, UI_SCALE,
                   self.daily_goal, match_best)
        except Exception:
            sig = None
        if sig is not None \
                and getattr(canvas, "_cm_stats_sig", None) == sig:
            return
        canvas._cm_stats_sig = sig  # type: ignore[attr-defined]
        canvas.delete("all")
        data, badges = self.state.stats_page_bundle(
            self.daily_goal, match_best)
        pad = 24
        inner_w = w - 2 * pad
        # v3.10.388: no history yet — guidance only, not a
        # wall of zero metrics/heatmap (mobile parity).
        # v3.10.431: answers without daily entries (imported
        # progress) are history too; daily alone hid them.
        if not data["has_history"]:
            _round_rect(canvas, pad, 8, inner_w, 220,
                        RADIUS["panel"], fill=COLORS["panel"],
                        outline=COLORS["hairline"],
                        width=HAIRLINE_W * UI_SCALE)
            title = self._t("stats_empty_title")
            canvas.create_text(
                w / 2, 92, anchor="center", text=title,
                fill=COLORS["fg"], font=self._ui_font(title, 20))
            hint = self._t("stats_empty_hint"
                           if data["total_cards"]
                           else "stats_empty_no_cards")
            canvas.create_text(
                w / 2, 140, anchor="center", text=hint,
                fill=COLORS["muted"], width=max(200, inner_w - 80),
                font=self._ui_font(hint, 15))
            canvas.configure(scrollregion=(0, 0, w, 244))
            return
        # --- today + goal ring panel ---
        panel_h = 214
        _round_rect(canvas, pad, 8, inner_w, panel_h, RADIUS["panel"],
                    fill=COLORS["panel"], outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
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
        sub_text = without_leading_emoji(
            self._t("stats_goal_reached")
            if data["goal_reached"] else
            self._t("stats_goal_remaining",
                    count=data["goal_remaining"]))
        sub_colour = COLORS["green"] if data["goal_reached"] \
            else COLORS["muted"]
        draw_icon(canvas,
                  "complete" if data["goal_reached"] else "target",
                  pad + 44, 206, 16, sub_colour,
                  secondary=icon_secondary(sub_colour,
                                           COLORS["panel"]))
        canvas.create_text(
            pad + 58, 206, anchor="w", text=sub_text,
            fill=sub_colour,
            font=self._ui_named_font(sub_text, 13))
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
            # No reviews yet: an em dash, not a misleading 0%
            # (v3.8.1).
            (self._t("stats_accuracy"),
             # v3.10.431: dash when no answers (daily-only
             # history read 0%), and never a rounded 100/0
             # for mixed results (mobile parity).
             f"{data['accuracy_percent']}%"
             if data["accuracy_percent"] is not None else "—"),
            (self._t("stats_due"), f"{data['due']}"),
        ]
        gap = 14
        card_w = (inner_w - gap * 3) / 4
        for i, (label, value) in enumerate(metrics):
            x = pad + i * (card_w + gap)
            _round_rect(canvas, x, y, card_w, 104, RADIUS["panel"],
                        fill=COLORS["panel"], outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
            canvas.create_text(
                x + card_w / 2, y + 38, text=value,
                fill=COLORS["fg"],
                # CJK values (streak "0 天") take the rounded CJK
                # face, same rule as the dashboard (v3.8.1).
                font=(text_font_family(value, FONT_DISPLAY,
                                       FONT_CJK), 30))
            canvas.create_text(
                x + card_w / 2, y + 76, text=label,
                fill=COLORS["faint"], font=self._ui_font(label, 12))
        # --- achievement badges (v3.6.1) ---
        y += 104 + 18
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
            draw_icon(canvas, BADGE_ICONS.get(badge["id"], "star"),
                      x + 26, cy + 24, 24,
                      COLORS["fg"] if unlocked else COLORS["faint"])
            name = self._t(f"badge_{badge['id']}")
            name_font = self._ui_font(name, 12, semibold=unlocked)
            # Long English names/details ellipsize inside the
            # cell instead of painting over the next badge
            # (v3.8.1; narrow stats window).
            name = ellipsize_to_width(
                name, cell_w - 60,
                lambda t: _text_width(self, t, name_font))
            canvas.create_text(
                x + 48, cy + 17, anchor="w", text=name,
                fill=COLORS["fg"] if unlocked else COLORS["muted"],
                font=name_font)
            if badge["kind"] == "match":
                detail = (self._t(
                    "badge_match_best",
                    # v3.10.528: 60.04s must not read "60"
                    # beside a locked one-minute badge.
                    seconds=f"{badge['current']:.2f}".rstrip(
                        "0").rstrip("."))
                    if badge["current"] else
                    self._t("badge_match_none"))
            else:
                detail = self._t("badge_progress",
                                 current=badge["current"],
                                 target=badge["target"])
            detail_font = self._ui_font(detail, 11)
            detail = ellipsize_to_width(
                detail, cell_w - 60,
                lambda t: _text_width(self, t, detail_font))
            canvas.create_text(
                x + 48, cy + 37, anchor="w", text=detail,
                fill=COLORS["green"] if unlocked else COLORS["faint"],
                font=detail_font)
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
                    fill=COLORS["panel"], outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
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
        # legend swatches with 少/多 (Less/More) end labels, so
        # the scale reads without the sentence above (v3.8.1).
        lx = gx
        ly = gy + 7 * (cell + cgap) + 8
        less = self._t("stats_heatmap_less")
        more = self._t("stats_heatmap_more")
        canvas.create_text(
            lx - 10, ly + 7, anchor="e", text=less,
            fill=COLORS["faint"], font=self._ui_font(less, 11))
        for level in range(5):
            _round_rect(canvas, lx + level * (cell + cgap), ly,
                        cell, 14, 5, fill=shades[level], outline="")
        canvas.create_text(
            lx + 5 * (cell + cgap) + 2, ly + 7, anchor="w",
            text=more, fill=COLORS["faint"],
            font=self._ui_font(more, 11))
        # --- last 7 days bars ---
        y += heat_h + 18
        # v3.10.413: hint line under each chart title, and an
        # all-zero chart explains itself (mobile parity).
        chart_state = flashdrill.stats_chart_state(
            data["week"], data.get("forecast") or [])
        week_h = 222  # fixed; the page scrolls (v3.6.1)
        _round_rect(canvas, pad, y, inner_w, week_h, RADIUS["panel"],
                    fill=COLORS["panel"], outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
        week_label = self._t("stats_week")
        canvas.create_text(
            pad + 30, y + 30, anchor="w",
            text=letterspace(week_label), fill=COLORS["fg"],
            font=self._ui_font(week_label, 14))
        week_hint = self._t("stats_week_empty"
                            if chart_state["week_empty"]
                            else "stats_week_hint")
        canvas.create_text(
            pad + 30, y + 54, anchor="w", text=week_hint,
            fill=COLORS["muted"], width=max(200, inner_w - 60),
            font=self._ui_font(week_hint, 12))
        week = data["week"]
        peak = max(1, max(d["reviewed"] for d in week))
        chart_x, chart_w = pad + 44, inner_w - 88
        base_y = y + week_h - 44
        # Headroom for the peak bar's value label: at y+58 the
        # label sat on the panel title (v3.8.1).
        top_y = y + 100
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
            wd = (self._t("stats_today") if day["is_today"]
                  else weekdays[day["weekday"]]
                  if day["weekday"] < len(weekdays) else "")
            canvas.create_text(
                cx, base_y + 18, text=wd, fill=COLORS["faint"],
                font=self._ui_font(wd, 12))
        # --- next 14 days due forecast (v3.10.37) ---
        y += week_h + 18
        fc = data.get("forecast") or []
        _round_rect(canvas, pad, y, inner_w, week_h, RADIUS["panel"],
                    fill=COLORS["panel"], outline=COLORS["hairline"],
                    width=HAIRLINE_W * UI_SCALE)
        fc_label = self._t("stats_forecast")
        canvas.create_text(
            pad + 30, y + 30, anchor="w",
            text=letterspace(fc_label), fill=COLORS["fg"],
            font=self._ui_font(fc_label, 14))
        fc_hint = self._t("stats_forecast_empty"
                          if chart_state["forecast_empty"]
                          else "stats_forecast_hint")
        canvas.create_text(
            pad + 30, y + 54, anchor="w", text=fc_hint,
            fill=COLORS["muted"], width=max(200, inner_w - 60),
            font=self._ui_font(fc_hint, 12))
        if fc:
            fc_peak = max(1, max(d["due"] for d in fc))
            fc_base = y + week_h - 44
            fc_top = y + 100
            fc_slot = chart_w / len(fc)
            fc_bar_w = min(30, fc_slot * 0.55)
            for i, day in enumerate(fc):
                cx = chart_x + fc_slot * i + fc_slot / 2
                bar_h = (fc_base - fc_top) * day["due"] / fc_peak
                if bar_h > 0:
                    _round_rect(
                        canvas, cx - fc_bar_w / 2, fc_base - bar_h,
                        fc_bar_w, bar_h, 7,
                        fill=COLORS["accent"] if day["is_today"]
                        else lerp_color(COLORS["track"],
                                        COLORS["green"], 0.65),
                        outline="")
                else:
                    _round_rect(canvas, cx - fc_bar_w / 2,
                                fc_base - 5, fc_bar_w, 5, 2,
                                fill=COLORS["track"], outline="")
                canvas.create_text(
                    cx, fc_base - bar_h - 14, text=str(day["due"]),
                    fill=COLORS["fg"], font=(FONT_NUM, 11))
                wd = (self._t("stats_today") if day["is_today"]
                      else weekdays[day["weekday"]]
                      if day["weekday"] < len(weekdays) else "")
                canvas.create_text(
                    cx, fc_base + 18, text=wd,
                    fill=COLORS["faint"], font=self._ui_font(wd, 10))
        canvas.configure(scrollregion=(0, 0, w, y + week_h + 16))

    def _toggle_stats(self) -> None:
        if self._stats_open:
            self._stats_open = False
            current = self.stats_panel.winfo_height()
            self.animator.animate(
                "stats-height", float(current), 0.0, HEIGHT_MS, IOS_EASE,
                self._place_stats,
                on_done=lambda: not self._stats_open
                and self.stats_panel.place_forget())
            return
        self._stats_open = True
        target = min(self._fill_stats(),
                     max(120, self.card_outer.winfo_height() - 36))
        current = self.stats_panel.winfo_height() \
            if self.stats_panel.winfo_ismapped() else 0
        if not self.animator.is_running("stats-height"):
            self._place_stats(current)
        # Content slides in from the right as the sheet grows.
        # v3.10.453: pack_configure relayouts the panel, and
        # the 120Hz tick called it even when the integer
        # padding had not moved (28px over 320ms) — only
        # re-pack when the pixel actually changes.
        self._stats_slide_pad = 52
        self.lbl_stats.pack_configure(padx=(52, 24))
        self.animator.animate(
            "stats-slide", 52.0, 24.0, SLIDE_MS, IOS_EASE,
            self._slide_stats_label)
        self.animator.animate(
            "stats-height", float(current), float(target),
            HEIGHT_MS, IOS_EASE, self._place_stats)

    def _slide_stats_label(self, value: float) -> None:
        pad = int(value)
        if getattr(self, "_stats_slide_pad", None) == pad:
            return
        self._stats_slide_pad = pad
        self.lbl_stats.pack_configure(padx=(pad, 24))

    def _show_text_dialog(self, title: str, body: str) -> None:
        window = tk.Toplevel(self)
        self._register_sheet(window)
        window.title(title)
        self._place_sheet(window, 560, 480)
        window.configure(bg=COLORS["bg"])
        window.transient(self)
        window.protocol("WM_DELETE_WINDOW", window.destroy)
        sheet = RoundedPanel(window, radius=RADIUS["sheet"],
                             bg=COLORS["bg"], inset=18)
        sheet.pack(fill="both", expand=True, padx=14, pady=14)
        text = scrolledtext.ScrolledText(
            sheet.inner, wrap="word",
            font=self._ui_font(body, TYPE_SCALE["body"]),
            bg=COLORS["panel"], fg=COLORS["fg"], relief="flat",
            **inactive_selection_colors(),
            padx=14, pady=12, highlightthickness=0, bd=0)
        text.pack(fill="both", expand=True, padx=6, pady=6)
        text.vbar.configure(takefocus=0)
        style_scrollbar(text.vbar, COLORS["panel"])
        autohide_scrollbar(text, text.vbar)
        text.insert("1.0", body)
        text.configure(state="disabled")

    def _show_check(self) -> None:
        # Check output lists problem cards (answers included
        # in duplicate/missing reports) — answer-bearing
        # during a round, like search/browse (v3.10.25).
        if self._assessment_blocked():
            return
        problems = self.state.check()
        if problems:
            body = "\n".join(str(p) for p in problems)
        else:
            body = self._t("check_ok", cards=len(self.state.cards))
        self._show_text_dialog(self._t("check_title"), body)

    def _export(self, fmt: str) -> None:
        if self._assessment_blocked():
            return
        if not self.state.select(self._selected_mode(),
                                 self._selected_tag()):
            self._flash_scope_empty()
            return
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
        if not self._write_export(
                self._t("save_export_title"), chosen,
                flashdrill.export_cards(selected, fmt)):
            return
        self._show_notice(
            self._t("title"),
            self._t("export_done", cards=len(selected), path=chosen))

    def _on_close(self) -> None:
        try:
            self._flush_mc_pending()
            self.animator.finish_all()
            self._update_session_resume()
            # Flush synchronously — save_stats() alone would only
            # schedule the debounced write (v3.7.6).
            # v3.10.17: do not force dirty — closing an
            # untouched session must not overwrite external
            # stats/settings changes with stale memory.
            self._flush_pending_saves()
        except Exception:
            pass
        # v3.10.18:: a failed final save (dirty flags still
        # set) keeps the window open with the notice —
        # destroying it would discard unsaved progress.
        if getattr(self, "_stats_dirty", False) or \
                getattr(self, "_settings_dirty", False):
            try:
                self._flash_summary(self._t("save_failed"),
                                    kind="error")
            except Exception:
                pass
            return
        self.destroy()


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cardmark",
        description="CardMark desktop GUI (Markdown flashcards, SM-2).")
    parser.add_argument("decks", nargs="*", type=Path,
                        help="Deck files/folders to open at startup")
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
