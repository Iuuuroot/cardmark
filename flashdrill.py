#!/usr/bin/env python3
"""CardMark (formerly md-flashdrill) — turn Markdown Q:/A: notes into terminal flashcard drills.

Zero dependencies: Python 3.9+ standard library only.

Features
--------
* Multi-line questions and answers, including fenced code blocks
* Inline ``#tags`` and ``Tags:`` lines, with tag filtering
* Optional ``Hint:`` lines shown on demand before revealing
* Cloze deletions: ``The capital of France is {{Paris}}.``
* SM-2 spaced repetition (Again / Hard / Good / Easy)
* Reverse mode, typed-answer mode, due-only and missed-only review
* Image cards: Markdown images ``![image](assets/x.jpg)`` in a
  question or answer (the GUI renders them; the CLI stays text)
* Deck checking, statistics reports, CSV and Anki (TSV) export
* Study dashboard data: daily review counts, study streaks, search
  across questions/answers/tags, and star favourites
* v3.4: speech text/language detection, multiple-choice generation,
  timed exams, per-deck summaries, portable progress backup/restore
* v3.5: card edit/delete in deck text, CSV/TSV/Anki import, study
  heatmap + daily goal, leech cards, card browser sorting/bulk ops,
  Markdown formatting, duplicate-question detection, printable HTML
* v3.5.3: import never fails silently on mobile; the parser also
  accepts Question:/Answer:, 題目：/答案：, bold Q/A markers,
  ## heading cards, --- front/back blocks and bullet-list Q&A
* v3.5.4: mobile typography/spacing pass (lighter weights,
  taller line-height, roomier card and button rows)
* v3.5.5: adaptive Learn mode (weakest cards first, correct
  answers level a card up to a reversed question, wrong answers
  drop it back and re-queue it soon; SM-2 is recorded once, when
  a card is mastered) + timed Match pairing game (best time kept
  locally, no SM-2 side effects)
* v3.5.6: Write mode (see the question, type the answer with
  tolerant checking — case/punctuation/whitespace normalized,
  near-miss spelling flagged, a wrong answer must be retyped
  correctly once) + Spell mode (TTS reads the answer, type its
  spelling; a miss replays the audio and reveals one more
  letter).  SM-2/daily are recorded once per finished card.
  UTF-8 BOMs at the start of decks/CSV imports are stripped.
* v3.5.7: Test generator (custom question count + mixed
  multiple-choice / true-false / matching / written paper, full
  report card with per-question review and one-tap missed-card
  review; the untimed sibling of the timed exam, SM-2 once per
  answered item) + Blocks falling-word game (type the answer
  before the question block lands; speed rises with level,
  lives, score, best score kept locally, no SM-2 side effects)
* v3.5.8: local folders (group decks, folder overview, one-tap
  merged practice across decks — membership lives in settings,
  deck files untouched), per-deck mastery overview (unseen /
  learning / mastered + progress, browser filter by mastery),
  Quizlet-style import (tab/comma/custom term separator, newline/
  custom card separator, preview before confirming)
* v3.6.0: final polish — README mode overview (EN/繁中）, full
  regression sweep (corrupt stats/daily records heal instead of
  crashing, SM-2 numbers clamped), mobile render/save hot spots
  trimmed, custom delete-confirm sheet (no native dialogs)
* v3.5.9: starred-only practice everywhere (the favourites scope
  now drives Learn/Match/Write/Spell/Test/Blocks/exam too, with
  a one-tap starred entry), PWA offline/update polish, mode-sheet
  tidy-up, and a boundary bug sweep (scope buttons no longer
  reset the filter, empty scopes never fall back to the whole
  deck, stale "again" handlers, junk stats no longer crash)
* v3.5.1: dedicated statistics page data (today's date, daily-goal
  percent, streak, totals, accuracy, due, 12-week heatmap, 7-day
  bars) — the home dashboard keeps only concise numbers
* v3.6.1: mistake book (錯題本 — recent wrong answers auto-collect
  into a weakest-first scope beside starred-only; two consecutive
  correct answers graduate a card out, one correct demotes it) +
  achievement badges on the statistics page (answers / streak /
  mastered / Match best time), plus a boundary sweep (bounded
  edit distance so a huge paste cannot freeze Write/Spell,
  duplicate cards no longer double-count dashboard totals, junk
  backup versions rejected cleanly)
* v3.6.2: Dictation mode (聽寫 — TTS reads the answer, or the
  full cloze sentence / a long card's question, and you type what
  you hear: tolerant bounded checking, replay + slow replay,
  first-character hint, graceful no-TTS fallback) + complete
  keyboard shortcuts with a ``?`` sheet and accessibility polish
  (aria labels/roles, visible focus, reduced motion), plus a
  v3.6.1 regression sweep (legacy mistake-book cards now demote
  before graduating, junk daily keys cannot unlock badges)
* v3.7.2: deck covers （牌組封面色/圖示自訂，additive settings),
  smart today recommendation （今日推薦：due + mistake book + new
  quota, stable smart shuffle, one-tap start) and a closing
  quality sweep (5000-card hot spots cached, corrupt-data heals)
* v3.7.0: study plan scheduling （學習計畫 — target date + daily
  new/review quotas, SM-2 due-distribution forecast, today plan
  card with completion ring, ahead/behind projection, streak
  reminder copy), share packs （分享包 — one .cardmark.json file
  with image-reference notes, preview-then-import, share text +
  copyable CM1. share code, zero dependencies, no QR/CDN) and
  the typing sprint （打字競速 — timed typed answers, combo
  scoring, pure game), plus a v3.6.2 regression sweep
"""

from __future__ import annotations

import argparse
import base64
import bisect
import contextlib
import copy
import csv
import errno
import hashlib
import heapq
import html as _html
import io
import json
import math
import os
import random
import re
import sys
import sqlite3
import tempfile
import zipfile
import time
import unicodedata
import zlib
from dataclasses import dataclass, field
from fractions import Fraction
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import unquote as _url_unquote

__version__ = "3.10.703"

STATS_FILE = Path(".flashdrill_stats.json")

# Inline #tags: Unicode letters/digits (Chinese tags like #生物
# work), ``-``/``_``/``/`` inside.  A purely numeric hashtag
# (#123, an issue number) is not a tag — _extract_tags filters
# those out and leaves the text untouched (v3.7.7).
# v3.10.472: a full-width ＃ (the IME left in full-width mode)
# harvests like #, combining marks stay with their letter
# (#cafe + U+0301 used to leave the accent orphaned in the
# question), and the inner dot / pluses the tag field always
# kept (node.js, c++) harvest whole instead of leaving
# ".js" / "++" behind in the question.  A sentence dot is
# safe: the dot only joins when a word character follows.
_TAG_MARK = r"[\u0300-\u036f\u1ab0-\u1aff\u1dc0-\u1dff" \
            r"\u20d0-\u20ff\ufe20-\ufe2f]"
_TAG_BODY = rf"(?:[^\W_]|{_TAG_MARK})(?:[\w\-/]|{_TAG_MARK})*"
_TAG_RE = re.compile(
    rf"(?<!\S)[#＃]({_TAG_BODY}"
    rf"(?:[.+]{_TAG_BODY}|\+\+?(?![\w+]))*)", re.UNICODE)
_CLOZE_RE = re.compile(r"\{\{(.+?)\}\}", re.DOTALL)
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
# Markdown image: ![alt](path) or ![alt](path "title").  Paths with
# spaces must be <angle-bracketed> in Markdown; the GUI writes plain
# relative paths under assets/, so the simple form is all we need.
_IMAGE_RE = re.compile(
    r"!\[([^\]]*)\]\(\s*(?:<([^>]+)>|([^\s)]+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
# v3.10.475 perf: a bare destination is scanned by jumping
# between the only characters that can end or nest it
# (whitespace / parentheses), never char by char in Python —
# an embedded photo is a megabyte-long data: path, and the
# old loop cost ~330ms per photo card in search / speech /
# duplicate scans.  str.find jumps (memchr-speed) beat even
# a regex scan here (~25ms over 2MB); re \s and
# str.isspace() agree on every code point, so the grammar
# is unchanged.
_IMAGE_DEST_SPECIAL_RE = re.compile(r"[()\s]")
_WHITESPACE_RE = re.compile(r"\s")
_NON_SPACE_RE = re.compile(r"\S")
_ASCII_SPACE = " \t\n\v\f\r\x1c\x1d\x1e\x1f"


def _earliest_space(text: str, start: int, limit: int) -> int:
    """First whitespace index in text[start:limit], or -1."""
    if limit - start <= 64:
        found = _WHITESPACE_RE.search(text, start, limit)
        return found.start() if found else -1
    best = -1
    for char in _ASCII_SPACE:
        pos = text.find(char, start, limit)
        if pos >= 0 and (best < 0 or pos < best):
            best = pos
    seg_end = best if best >= 0 else limit
    if not text[start:seg_end].isascii():
        # A non-ASCII whitespace may sit before the ASCII one.
        found = _WHITESPACE_RE.search(text, start, seg_end)
        if found:
            return found.start()
    return best


def _scan_bare_dest(text: str, i: int) -> tuple[int, int]:
    """(end, depth) of a bare link/image destination at i.

    Ends at whitespace, the first unmatched ``)``, or EOF;
    balanced parentheses belong to the path.  Find-jumps for
    the common long-path case; after 64 paren events the
    regex jump takes over so a paren flood stays linear
    (each find would otherwise rescan for its mate)."""
    n = len(text)
    j, depth, events = i, 0, 0
    while events <= 64:
        close = text.find(")", j)
        open_ = text.find("(", j)
        if open_ >= 0 and (close < 0 or open_ < close):
            paren, is_open = open_, True
        elif close >= 0:
            paren, is_open = close, False
        else:
            paren, is_open = -1, False
        limit = paren if paren >= 0 else n
        space = _earliest_space(text, j, limit)
        if space >= 0:
            return space, depth
        if paren < 0:
            return n, depth
        if is_open:
            depth += 1
        elif depth == 0:
            return paren, depth
        else:
            depth -= 1
        j = paren + 1
        events += 1
    while True:
        found = _IMAGE_DEST_SPECIAL_RE.search(text, j)
        if found is None:
            return n, depth
        pos = found.start()
        char = text[pos]
        if char == "(":
            depth += 1
            j = pos + 1
        elif char == ")":
            if depth == 0:
                return pos, depth
            depth -= 1
            j = pos + 1
        else:
            return pos, depth

# Card markers, shared by the deck parser, the card-block span
# simulator and the deck-text writer's escaping (v3.7.2 QA: the
# span logic used to recognise only ``Q:`` and swallowed the next
# card in every other format).
# v3.10.492: full-width Ｑ／Ａ／Ｔａｇｓ markers (IME left in
# full-width mode, like Ｈｉｎｔ in v3.10.491) are the same
# markers — pasted Ｑ：/Ａ： used to become two fake cards
# (Ｑ -> apple, Ａ -> 蘋果) in paste-split and no card at
# all in a deck file.  Mobile mirrors this.
_Q_WORDS = r"q|ｑ|question|ｑｕｅｓｔｉｏｎ|front|ｆｒｏｎｔ|題目|問題|正面"
_A_WORDS = r"a|ａ|answer|ａｎｓｗｅｒ|back|ｂａｃｋ|答案|背面"
_Q_MARKER_RE = re.compile(
    r"^(?:(?:\*\*|__)\s*(?:" + _Q_WORDS + r")"
    r"\s*[:：]?\s*(?:\*\*|__)\s*[:：]?\s*|"
    r"(?:" + _Q_WORDS + r")\s*[:：]\s*)(.*)$",
    re.IGNORECASE)
_A_MARKER_RE = re.compile(
    r"^(?:(?:\*\*|__)\s*(?:" + _A_WORDS + r")"
    r"\s*[:：]?\s*(?:\*\*|__)\s*[:：]?\s*|"
    r"(?:" + _A_WORDS + r")\s*[:：]\s*)(.*)$",
    re.IGNORECASE)
# v3.10.491: a full-width Ｈｉｎｔ： marker (IME left in
# full-width mode) is the same marker — it used to fall
# through as answer text, polluting the answer and losing
# the hint.  Mobile mirrors this.
# v3.10.522: the hint marker written the way the field
# reads — 提示欄 (the field's own name), 例句 / example /
# sentence (the spellings the hint key and the CSV header
# already accept) — is the same marker.  Only hint/提示
# were read, so an 例句： line fell through as answer
# text, polluting the answer and losing the hint, while
# the same word in a backup key or CSV header counted.
_HINT_WORDS = (r"hint|ｈｉｎｔ|提示欄|提示|例句|"
               r"example|ｅｘａｍｐｌｅ|sentence|ｓｅｎｔｅｎｃｅ")
_HINT_MARKER_RE = re.compile(
    r"^(?:(?:\*\*|__)\s*(?:" + _HINT_WORDS + r")\s*[:：]?\s*(?:\*\*|__)"
    r"\s*[:：]?\s*|(?:" + _HINT_WORDS + r")\s*[:：]\s*)(.*)$",
    re.IGNORECASE)
_TAGS_MARKER_RE = re.compile(
    r"^(?:(?:\*\*|__)\s*(?:tags?|ｔａｇｓ?|標籤)\s*[:：]?\s*(?:\*\*|__)"
    r"\s*[:：]?\s*|(?:tags?|ｔａｇｓ?|標籤)\s*[:：]\s*)(.*)$",
    re.IGNORECASE)
_HEADING_RE = re.compile(r"^#{2,6}\s+(.+?)\s*#*\s*$")
_TITLE_RE = re.compile(r"^#\s+")
_LIST_RE = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(\S.*?)\s*$")
_SEPARATOR_RE = re.compile(r"-{3,}|\*{3,}|_{3,}")
_SURROGATE_RE = re.compile(r"[\ud800-\udfff]")
_CARD_ID_RE = re.compile(r"[0-9a-f]{16}\Z")


def _heal_surrogates(text: str) -> str:
    """Lone surrogates -> U+FFFD (v3.8.3).

    A JSON escape like ``"\\ud800"`` in a share pack / backup /
    hand-edited stats file parses to a lone surrogate, which is
    not encodable UTF-8: ``Card.id`` hashing, share-code
    encoding and the stats save all raised UnicodeEncodeError
    far from the import that let it in.  Healing at the text
    boundaries keeps one damaged character from bricking the
    deck; valid astral characters (already combined by the
    JSON parser) are untouched."""
    if text.isascii() or not _SURROGATE_RE.search(text):
        return text
    return _SURROGATE_RE.sub("\ufffd", text)


def _cloze_spans(text: str) -> list[tuple[int, int, str]]:
    """``{{...}}`` spans as ``(start, end, content)``, linear time.

    The old ``\\{\\{(.+?)\\}\\}`` regex was quadratic on input like
    ``"{{" * 20000`` (every opener rescanned to end-of-text looking
    for a closer that never comes).  This scanner keeps the exact
    regex semantics for ordinary text — first opener, first closer
    at least one character later, content may span lines and even
    contain ``{{`` — but a missing closer ends the scan at once:
    with no ``}}`` left there can be no further match.
    """
    spans: list[tuple[int, int, str]] = []
    pos = 0
    while True:
        start = text.find("{{", pos)
        if start < 0:
            return spans
        close = text.find("}}", start + 3)
        if close < 0:
            return spans
        spans.append((start, close + 2, text[start + 2:close]))
        pos = close + 2


def _mask_cloze_preserving_occ(text: str) -> str:
    """Mask cloze spans to [...] but keep {{occ:...}} image
    occlusion rectangles intact (mobile maskCloze parity)."""
    spans = _cloze_spans(text)
    if not spans:
        return text
    out, pos = [], 0
    for start, end, content in spans:
        out.append(text[pos:start])
        out.append(text[start:end]
                   if content.strip().lower().startswith("occ:")
                   else "[...]")
        pos = end
    out.append(text[pos:])
    return "".join(out)



# --- Image occlusion (v3.10.35) ------------------------------------
# {{occ:x,y,w,h}} or {{occ:x,y,w,h:label}} in a question with an
# image: percent coordinates of a rectangle hidden until reveal
# (Anki-style image occlusion).  The syntax stays in the stored
# question, so decks/backups/share packs round-trip unchanged;
# parsers exclude it from cloze, renderers cover the rectangle.
_OCCLUSION_RE = re.compile(
    r"\{\{occ:\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)"
    r"\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)"
    r"(?:\s*:\s*([^{}]*?))?\s*\}\}")


def parse_occlusions(text: str) -> list[dict]:
    """Occlusion rectangles in ``text``, clamped to the image."""
    out = []
    # v3.10.500 perf: no "{{" can mean no cover; the regex
    # used to scan a photo card's whole data URI per render.
    if "{{" not in (text or ""):
        return out
    for m in _OCCLUSION_RE.finditer(text or ""):
        x, y, w, h = (float(m.group(i)) for i in range(1, 5))
        x = min(99.0, max(0.0, x)); y = min(99.0, max(0.0, y))
        w = min(100.0 - x, max(1.0, w)); h = min(100.0 - y, max(1.0, h))
        out.append({"x": x, "y": y, "w": w, "h": h,
                    "label": (m.group(5) or "").strip()})
    return out


def occlusion_syntax(x, y, w, h, label="") -> str:
    """One {{occ:...}} cover (mobile occlusionSyntax parity).

    The label rides inside the syntax, so braces are dropped
    and whitespace (a multi-line answer used as the label)
    collapses to one line (v3.10.467).
    """
    def r(v):
        return round(min(100.0, max(0.0, float(v))) * 10) / 10
    clean = re.sub(r"\s+", " ",
                   str(label or "").replace("{", "")
                   .replace("}", "")).strip()
    body = f"{r(x):g},{r(y):g},{r(w):g},{r(h):g}"
    return "{{occ:" + body + (f":{clean}" if clean else "") + "}}"


def crop_occlusion_syntax(syntax: str, crop) -> str:
    """Cover syntax remapped into cropped-photo coordinates.

    The cover is intersected with the crop: a box crossing
    the crop's right/bottom edge used to keep its full width
    and overflow past 100% (v3.10.467).  Boxes outside the
    crop, or left as a sub-1% sliver, drop out.
    """
    try:
        cx, cy = float(crop["x"]), float(crop["y"])
        cw, ch = float(crop["w"]), float(crop["h"])
    except (KeyError, TypeError, ValueError):
        return ""
    if cw <= 0 or ch <= 0:
        return ""
    out = []
    for occ in parse_occlusions(syntax):
        x = (occ["x"] - cx) / cw * 100
        y = (occ["y"] - cy) / ch * 100
        w = occ["w"] / cw * 100
        h = occ["h"] / ch * 100
        left, top = max(0.0, x), max(0.0, y)
        width = min(100.0, x + w) - left
        height = min(100.0, y + h) - top
        if width < 1 or height < 1:
            continue
        out.append(occlusion_syntax(left, top, width, height,
                                    occ["label"]))
    return " ".join(out)


def strip_occlusions(text: str) -> str:
    """Question text with occlusion syntax removed (display)."""
    raw = text or ""
    # v3.10.500 perf: see parse_occlusions.
    if "{{" not in raw:
        return raw.strip()
    return _PIN_RE.sub("", _OCCLUSION_RE.sub("", raw)).strip()


def extract_occlusions(text: str) -> tuple[str, list[str]]:
    """(text without occlusion syntax, syntax list) (v3.10.411).

    Editors show the plain text only — the raw {{occ:...}}
    syntax used to sit in the question box where it read as
    gibberish and could be deleted by accident.  The syntax
    list is kept aside and re-attached on save.
    """
    syntax = ([m.group(0)
               for m in _OCCLUSION_RE.finditer(text or "")] +
              [m.group(0)
               for m in _PIN_RE.finditer(text or "")]
              if "{{" in (text or "") else [])
    plain = re.sub(r"[ \t]{2,}", " ", strip_occlusions(text))
    return plain.strip(), syntax


def with_occlusions(text: str, syntax) -> str:
    """Text with occlusion syntax re-attached (no duplicates)."""
    out = (text or "").strip()
    for item in syntax or ():
        if item and item not in out:
            out = (out + " " + item).strip()
    return out


def _is_occlusion_content(content: str) -> bool:
    return content.strip().lower().startswith(("occ:", "pin:"))


# --- Diagram labels (v3.10.659) --------------------------------
# {{pin:x,y:label}} a point on the image; quiz shows "?"
# there and the label on reveal (mobile parsePins parity).
_PIN_RE = re.compile(
    r"\{\{pin:\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)"
    r"(?:\s*:\s*([^{}]*?))?\s*\}\}")


def parse_pins(text: str) -> list[dict]:
    out = []
    if "{{" not in (text or ""):
        return out
    for m in _PIN_RE.finditer(text or ""):
        out.append({"x": min(100.0, max(0.0, float(m.group(1)))),
                    "y": min(100.0, max(0.0, float(m.group(2)))),
                    "label": (m.group(3) or "").strip()})
    return out


def pin_syntax(x, y, label="") -> str:
    def r(v):
        return round(min(100.0, max(0.0, float(v))) * 10) / 10
    clean = re.sub(r"\s+", " ",
                   str(label or "").replace("{", "")
                   .replace("}", "")).strip()
    return ("{{pin:" + f"{r(x):g},{r(y):g}" +
            (f":{clean}" if clean else "") + "}}")

def _has_cloze(text: str) -> bool:
    return bool(_cloze_spans(text or ""))


def _sub_cloze(text: str, replacement) -> str:
    """Replace cloze spans; ``replacement`` is a str or content->str."""
    spans = _cloze_spans(text or "")
    if not spans:
        return text or ""
    out: list[str] = []
    pos = 0
    for start, end, content in spans:
        out.append(text[pos:start])
        out.append(replacement(content)
                   if callable(replacement) else replacement)
        pos = end
    out.append(text[pos:])
    return "".join(out)


def _image_spans(text: str) -> list[tuple[int, int, str, str]]:
    """Markdown images as ``(start, end, alt, path)``, linear-ish.

    Same grammar as ``_IMAGE_RE`` (``![alt](path)``,
    ``![alt](<path with spaces> "title")``) but hand-scanned: the
    regex was quadratic on ``"![" * 20000`` because every opener
    rescanned for a ``]`` that never comes.  Here a missing ``]``
    ends the scan, and a ``]`` that is not followed by a valid
    ``(...)`` also disqualifies every nested ``![`` sharing that
    same ``]`` (their alt text would end at the same bracket with
    the same suffix), so the scan jumps past it.  A work budget
    bounds pathological suffix rescans; ordinary card text never
    comes close to it.
    """
    spans: list[tuple[int, int, str, str]] = []
    n = len(text or "")
    budget = 4 * n + 65536
    pos = 0
    while pos < n:
        start = text.find("![", pos)
        if start < 0:
            break
        bracket = text.find("]", start + 2)
        if bracket < 0:
            break  # no ] anywhere: no image can complete
        budget -= bracket - start
        if budget < 0:
            break
        if bracket + 1 >= n or text[bracket + 1] != "(":
            pos = bracket + 1
            continue
        i = bracket + 2
        found = _NON_SPACE_RE.search(text, i)
        i = found.start() if found else n
        path = None
        if i < n and text[i] == "<":
            close = text.find(">", i + 1)
            budget -= (n if close < 0 else close) - bracket
            if budget < 0:
                break
            if close > i + 1:
                path = text[i + 1:close]
                i = close + 1
        else:
            # Bare path: balanced parentheses belong to the path
            # (assets/photo(1).jpg), the first unmatched ``)``
            # closes the image (v3.7.7).
            j, depth = _scan_bare_dest(text, i)
            # Charge the path scan to the budget too:
            # "![a](" repeated rescanned to end-of-text per
            # opener (quadratic) when only bracket distance
            # was charged.
            budget -= j - bracket
            if budget < 0:
                break
            if j > i and depth == 0:
                path = text[i:j]
                i = j
        if path is None:
            pos = bracket + 1
            continue
        # Optional title, then the closing paren.
        found = _NON_SPACE_RE.search(text, i)
        k = found.start() if found else n
        if k > i and k < n and text[k] in "\"'":
            quote = text.find(text[k], k + 1)
            budget -= (n if quote < 0 else quote) - k
            if budget < 0:
                break
            if quote >= 0:
                found = _NON_SPACE_RE.search(text, quote + 1)
                k = found.start() if found else n
        budget -= k - bracket
        if budget < 0:
            break
        if k < n and text[k] == ")":
            spans.append((start, k + 1, text[start + 2:bracket], path))
            pos = k + 1
        else:
            pos = bracket + 1
    return spans


def _sub_md_links(text: str) -> str:
    """``[label](url)`` -> ``label``, linear time.

    The old ``\\[([^\\]]+)\\]\\([^)]*\\)`` regex was quadratic on
    ``"[" * 50000`` (no ``]``) and on ``"[a](" * 50000`` (no ``)``).
    A missing ``]`` or ``)`` ends the scan — no later link can
    complete either — and a ``]`` not followed by ``(`` also
    disqualifies nested ``[`` sharing that bracket.
    """
    if "[" not in (text or ""):
        return text or ""
    out: list[str] = []
    pos = 0
    n = len(text)
    while pos < n:
        start = text.find("[", pos)
        if start < 0:
            break
        bracket = text.find("]", start + 1)
        if bracket < 0:
            break
        if bracket == start + 1 or bracket + 1 >= n \
                or text[bracket + 1] != "(":
            # Empty label, or not a link: nested openers share this
            # bracket/suffix and fail the same way (empty-label
            # case: the next opener is after the bracket anyway).
            out.append(text[pos:bracket + 1])
            pos = bracket + 1
            continue
        close = text.find(")", bracket + 2)
        if close < 0:
            break
        out.append(text[pos:start])
        out.append(text[start + 1:bracket])
        pos = close + 1
    out.append(text[pos:])
    return "".join(out)

# Photo formats the GUI accepts for upload / rendering.
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")

GRADES = {1: ("Again", 0), 2: ("Hard", 3), 3: ("Good", 4), 4: ("Easy", 5)}
_GRADE_ALIASES = {"y": 3, "yes": 3, "n": 1, "no": 1,
                  "again": 1, "hard": 2, "good": 3, "easy": 4}


def _bilingual(english: str, chinese: str) -> str:
    """One error/warning shape everywhere (v3.8.1): a stable
    English lead (tests and log greps key on it) followed by a
    Chinese explanation in full-width parentheses — the shape
    import warnings (v3.7.9) and CLI errors already used, now
    applied to every user-facing error the core raises or
    reports, so no audience gets a message it cannot act on."""
    return f"{english}（{chinese}）"


def _clean_language(language) -> str:
    """UI language as "zh" or "en" (v3.8.4).

    Locale spellings a host actually passes — "zh-Hant",
    "zh_TW", "EN-us", " zh " — used to fall through every
    ``language == "zh"`` check, so a Traditional-Chinese user
    got English labels and an English ``lang`` attribute on
    the printable page (screen readers then read Chinese text
    with an English voice).  Only the primary subtag decides;
    anything not Chinese keeps the historical English labels.
    """
    # v3.10.535: the words the switch itself shows count
    # too — "中文" read as English here while the stored
    # setting beside it read Chinese, and "英文" / "en-US"
    # fell through label checks that only knew "en".
    return clean_language(language) or "en"


# Display-unsafe characters (v3.8.4): C0/C1 controls (NUL, ESC
# terminal sequences, ...) and bidi embedding/override marks
# have no place in rendered or shared text — a card or deck
# name carrying them could spoof what a screen reader / the
# printed page / a chat preview shows (U+202E reverses the
# visible order), and raw controls are parse errors in HTML.
# Tab/newline survive (real card formatting); the legitimate
# bidi marks/isolates (U+200E/F, U+2066-2069) survive too.
_DISPLAY_UNSAFE_RE = re.compile(
    "[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f"
    "\u202a-\u202e\ufeff]")


def _display_safe(text: str) -> str:
    """Text with display-unsafe controls replaced by U+FFFD."""
    if not _DISPLAY_UNSAFE_RE.search(text):
        return text
    return _DISPLAY_UNSAFE_RE.sub("\ufffd", text)


_SINGLE_LINE_DIRTY_RE = re.compile(
    r"\s|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f"
    r"\u202a-\u202e\ufeff\ud800-\udfff]")


def _single_line(text) -> str:
    """A name/label as one display-safe line (v3.8.4).

    Deck/pack names ride inside line-structured messages
    (share text, stats report); a name containing newlines
    could inject fake instruction lines ahead of the real
    ones, so all whitespace runs collapse to single spaces.
    """
    # Fast path (v3.8.5): an already-clean single token (the
    # ordinary tag/name) needs no scalar/display/split passes;
    # printable/stats run this per tag over a whole deck.
    if type(text) is str and text and not _SINGLE_LINE_DIRTY_RE.search(
            text):
        return text
    return " ".join(_display_safe(_scalar_text(text)).split())


def _validate_grade(grade) -> int:
    """A real SM-2 grade (int 1-4) or raise — never silently Good.

    Junk grades (99, "junk", None, True, 3.5) used to heal to Good
    in sm2_update, quietly inflating a card's schedule for a
    review that never happened.  Every internal caller passes a
    genuine grade, so a junk value is a programming error and is
    reported as one, before anything is mutated (v3.7.6).
    """
    if type(grade) is not int or grade not in GRADES:
        raise ValueError(_bilingual(
            f"invalid grade: {grade!r} (expected int 1-4: "
            "1 Again, 2 Hard, 3 Good, 4 Easy)",
            "評分不正確，請用 1–4：1 重來、2 困難、3 良好、4 簡單"))
    return grade

DEFAULT_EASE = 2.5
MIN_EASE = 1.3

# v3.6.1 mistake book: each stats record keeps its last few graded
# answers (``recent_results``, 1 = correct / 0 = wrong, oldest
# first) so recently-missed cards can auto-collect into a practice
# scope.  Older records without the field still work (see
# mistake_score's legacy inference); the field is additive, so
# stats/backup formats stay backward compatible.
RECENT_RESULTS_MAX = 10


@dataclass
class Card:
    question: str
    answer: str
    tags: list[str] = field(default_factory=list)
    source: str = ""
    line: int = 0
    cloze: bool = False
    hint: str = ""  # optional Hint: line, shown on demand
    # v3.7.2 perf: id/search caches.  A 5000-card dashboard used to
    # re-hash every card on every access (950k SHA-256 per render
    # sweep); the cache key carries the source text so mutating
    # question/answer/tags can never serve a stale value.
    _id_cache: tuple | None = field(
        default=None, compare=False, repr=False)
    _search_cache: tuple | None = field(
        default=None, compare=False, repr=False)
    # Derived-text caches (speech / normalized forms), keyed by
    # (question, answer) exactly like _id_cache: a 20,000-card
    # deck used to re-run speech+normalize for every card on
    # every test/MC/typed eligibility sweep.
    _derived_cache: tuple | None = field(
        default=None, compare=False, repr=False)

    def __post_init__(self) -> None:
        # Junk fields heal at construction (v3.8.1): a card built
        # from corrupt stored data (None/int question, a bare
        # string for tags, text line) used to crash later, far
        # from the cause, in ``id`` / search / export.  Normal
        # cards pass through untouched (identity for str fields).
        # ``_scalar_text``/``_safe_int`` resolve at call time.
        # _scalar_text is identity for clean text and heals
        # junk types + lone surrogates (v3.8.3) otherwise.
        # Fast path (v3.8.5): a clean str field is already healed
        # unless it carries a lone surrogate; startup parsing
        # builds 20,000 cards and paid four _scalar_text calls
        # (plus their isinstance chains) for every one.
        # (Written out per field, not a getattr/setattr loop:
        # that loop cost more than it saved at 20,000 cards.)
        if type(self.question) is not str:
            self.question = _scalar_text(self.question)
        elif not self.question.isascii() and _SURROGATE_RE.search(
                self.question):
            self.question = _SURROGATE_RE.sub(
                "\ufffd", self.question)
        if type(self.answer) is not str:
            self.answer = _scalar_text(self.answer)
        elif not self.answer.isascii() and _SURROGATE_RE.search(
                self.answer):
            self.answer = _SURROGATE_RE.sub("\ufffd", self.answer)
        if type(self.hint) is not str:
            # v3.10.522: a hint stored as lines / {text: ...}
            # is the same hint (see _hint_text).
            self.hint = _hint_text(self.hint)
        elif not self.hint.isascii() and _SURROGATE_RE.search(
                self.hint):
            self.hint = _SURROGATE_RE.sub("\ufffd", self.hint)
        if type(self.source) is not str:
            self.source = _scalar_text(self.source)
        elif not self.source.isascii() and _SURROGATE_RE.search(
                self.source):
            self.source = _SURROGATE_RE.sub("\ufffd", self.source)
        if isinstance(self.tags, str):
            healed = _heal_surrogates(self.tags)
            self.tags = [healed] if healed.strip() else []
        elif type(self.tags) is list:
            # One scan decides clean / surrogate / junk tags
            # (was an all() plus an any() generator pass).
            _junk = _surrogate = False
            for _tag in self.tags:
                if type(_tag) is not str:
                    _junk = True
                    break
                if not _tag.isascii() and _SURROGATE_RE.search(_tag):
                    _surrogate = True
            if _junk:
                self.tags = [_scalar_text(tag) for tag in self.tags
                             if _scalar_text(tag)]
            elif _surrogate:
                self.tags = [_heal_surrogates(tag)
                             for tag in self.tags]
            # else the normal path: untouched, no copy
        elif isinstance(self.tags, (list, tuple, set)):
            self.tags = [_scalar_text(tag) for tag in self.tags
                         if _scalar_text(tag)]
        else:
            # None included (v3.8.2): tags=None used to survive
            # construction and crash printable/stats/MC far from
            # the cause, unlike every other junk shape above.
            self.tags = []
        if type(self.line) is not int:
            self.line = _safe_int(self.line)
        if not isinstance(self.cloze, bool):
            self.cloze = _clean_bool(self.cloze)

    @property
    def id(self) -> str:
        # Fast path first (v3.8.3): dashboards/summaries read
        # .id several times per card per render, and the cache
        # key already proves the fields are the clean strings
        # the digest was computed from.  A mutated field (junk
        # type or new text) misses the key and heals below.
        cached = self._id_cache
        if cached is not None and cached[0] == self.question \
                and cached[1] == self.answer:
            return cached[2]
        # Defensive even after post-construction mutation.
        question = self.question if isinstance(
            self.question, str) else _scalar_text(self.question)
        answer = self.answer if isinstance(
            self.answer, str) else _scalar_text(self.answer)
        # surrogatepass: a post-construction lone surrogate
        # still hashes (distinctly) instead of crashing .id.
        digest = hashlib.sha256(
            (question + "\x00" + answer).encode(
                "utf-8", "surrogatepass")
        ).hexdigest()[:16]
        self._id_cache = (question, answer, digest)
        return digest

    def __getitem__(self, key: str):
        return {"q": self.question, "a": self.answer,
                "question": self.question, "answer": self.answer,
                "tags": self.tags, "hint": self.hint}[key]


def _card_cache(card: Card) -> dict:
    """Per-card derived-text cache, invalidated by any edit to
    question/answer (the cache key carries both source texts)."""
    cached = card._derived_cache
    if cached is not None and cached[0] == card.question \
            and cached[1] == card.answer:
        return cached[2]
    cache: dict = {}
    card._derived_cache = (card.question, card.answer, cache)
    return cache


def _card_speech(card: Card, answer: bool = True) -> str:
    cache = _card_cache(card)
    key = "speech_a" if answer else "speech_q"
    if key not in cache:
        cache[key] = speech_text(card.answer if answer
                                 else card.question)
    return cache[key]


def _card_normalized(card: Card, answer: bool = True) -> str:
    cache = _card_cache(card)
    key = "norm_a" if answer else "norm_q"
    if key not in cache:
        cache[key] = normalize_answer(card.answer if answer
                                      else card.question)
    return cache[key]


def _card_speech_norm(card: Card,
                      answer: bool = True) -> tuple[str, str]:
    """(speech_text, normalize_answer) with one cache lookup —
    the pair every pool scan (MC / answer index) needs."""
    cache = _card_cache(card)
    speech_key = "speech_a" if answer else "speech_q"
    norm_key = "norm_a" if answer else "norm_q"
    if speech_key not in cache:
        cache[speech_key] = speech_text(
            card.answer if answer else card.question)
    if norm_key not in cache:
        cache[norm_key] = normalize_answer(
            card.answer if answer else card.question)
    return cache[speech_key], cache[norm_key]


def _card_mc_equiv(card: Card,
                   answer: bool = True) -> str | None:
    """mc_equiv_key of the card's speech side, cached
    (v3.10.548): MC re-keyed every sampled candidate on
    every question — the numeric/date parse (BigInt-free
    here, but a dozen regexes) ran although the speech
    text it keys was already cached per card."""
    cache = _card_cache(card)
    key = "mc_equiv_a" if answer else "mc_equiv_q"
    if key not in cache:
        cache[key] = mc_equiv_key(_card_speech(card, answer))
    return cache[key]


def _card_typed_norm(card: Card, answer: bool = True) -> str:
    """normalize_typed_answer of the card's raw text (the exact
    form the typed/test eligibility checks compare).  Raw, not
    speech text: speech strips C#/a>b/2*3 as Markdown, which
    would make a question and answer differing only by a math
    symbol look identical (v3.7.6)."""
    cache = _card_cache(card)
    key = "typed_a" if answer else "typed_q"
    if key not in cache:
        cache[key] = normalize_typed_answer(
            card.answer if answer else card.question)
    return cache[key]


def _card_speech_key(card: Card, answer: bool = True) -> str:
    """normalize_answer(speech_text(side)), cached (v3.8.5).

    Match-board ambiguity keys are exactly this; computing them
    uncached re-ran speech + normalize for every card on every
    board, although the speech half was already cached.  This is
    deliberately not _card_normalized (normalize of the raw
    side): a link's URL words count there, not here."""
    cache = _card_cache(card)
    key = "speech_key_a" if answer else "speech_key_q"
    if key not in cache:
        cache[key] = normalize_answer(_card_speech(card, answer))
    return cache[key]


def _card_norm_question(card: Card) -> str:
    cache = _card_cache(card)
    if "norm_question" not in cache:
        cache["norm_question"] = normalize_question(card.question)
    return cache["norm_question"]


@dataclass
class Issue:
    source: str
    line: int
    message: str

    def __post_init__(self) -> None:
        # Junk fields heal (v3.8.1) so sorting/printing a mixed
        # issue list can never TypeError on a text line number.
        if not isinstance(self.source, str):
            self.source = _scalar_text(self.source)
        if type(self.line) is not int:
            self.line = _safe_int(self.line)
        if not isinstance(self.message, str):
            self.message = _scalar_text(self.message)

    def __str__(self) -> str:
        return f"{self.source}:{self.line}: {self.message}"


_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_SEPARATOR_FULL_RE = re.compile(r"-{3,}|\*{3,}|_{3,}")
_TITLE_LINE_RE = re.compile(r"#\s+")
_INDENTED_RE = re.compile(r"\s{2,}\S")
_HEADING_Q_RE = re.compile(
    r"q|ｑ|question|ｑｕｅｓｔｉｏｎ|front|ｆｒｏｎｔ|題目|問題|正面",
    re.IGNORECASE)
_HEADING_A_RE = re.compile(
    r"a|ａ|answer|ａｎｓｗｅｒ|back|ｂａｃｋ|答案|背面",
    re.IGNORECASE)
# Already-canonical tag: lower-case ASCII/digits and the
# punctuation that survives cleaning, never starting or
# ending with the stripped "-/".
_PLAIN_TAG_RE = re.compile(
    r"[a-z0-9._+](?:[a-z0-9._+\-/]*[a-z0-9._+])?\Z")


def _clean_tag_name(tag) -> str:
    """One tag in its canonical spelling (v3.10.472).

    Tags that look the same are the same tag — the deck-name
    rule (v3.10.465) applied to tags: a composed vs
    decomposed accent (café either way), an invisible
    zero-width character copied from a web page, full-width
    letters from an IME left in full-width mode (ＭＡＴＨ),
    and case (straße / STRASSE) used to make two
    indistinguishable tags: the tag list showed both, counts
    split between them, and the filter for one missed cards
    carrying the other.  Real punctuation still
    distinguishes (node.js, c++); a trailing ``-``/``/``
    typed after a tag is not part of it.  Mobile
    cleanTagName mirrors this."""
    # v3.10.592 perf: an already-canonical plain tag is
    # itself — export asked this of every tag of every
    # card (10,000 cards, five joins/regex/NFC/casefold
    # passes each) although "math" / "node.js" / "c++"
    # cannot change under any rule below.
    if type(tag) is str and _PLAIN_TAG_RE.match(tag):
        return tag
    text = _scalar_text(tag).strip().lstrip("#＃").strip()
    text = "".join(ch for ch in text
                   if ch not in "\u200b\u200c\u200d\ufeff")
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in text)
    # v3.10.520: whitespace inside a tag collapses to one
    # space — a newline in a stored tag must not inject
    # report lines, and look-alike spacing is one tag.
    text = re.sub(r"\s+", " ", text).strip()
    return unicodedata.normalize("NFC", text).casefold() \
        .strip("-/")


def _is_tag_name(name: str) -> bool:
    """True when ``name`` can be a tag: it needs a letter (or
    ``_``) somewhere, so a purely numeric hashtag (#123, #123-4)
    stays question text — it is an issue/room number, not a tag.
    #123abc and #2026考試 carry letters and are tags (v3.7.7)."""
    return any(char.isalpha() or char == "_" for char in name)


def _extract_tags(text: str) -> tuple[str, list[str]]:
    if "#" not in text and "＃" not in text:
        # No tag and no multi-space run: the regex sub is a
        # no-op, so only the strip remains (v3.8.5 startup).
        if "  " not in text and "\t" not in text:
            return text.strip(), []
        return _MULTI_SPACE_RE.sub(" ", text).strip(), []
    matches = [m for m in _TAG_RE.finditer(text)
               if _is_tag_name(m.group(1))]
    if not matches:
        return _MULTI_SPACE_RE.sub(" ", text).strip(), []
    tags = list(dict.fromkeys(
        tag for m in matches
        if (tag := _clean_tag_name(m.group(1)))))
    # Rebuild without the tags from the match spans instead of
    # a second regex pass over the line.
    parts: list[str] = []
    pos = 0
    for match in matches:
        parts.append(text[pos:match.start()])
        pos = match.end()
    parts.append(text[pos:])
    cleaned = _MULTI_SPACE_RE.sub(" ", "".join(parts)).strip()
    return cleaned, tags


# v3.10.443: a tag field / Tags: line splits on the
# separators people actually type — full-width ，、；｜
# included.  Before, "數學，英文" stayed one glued tag:
# search #數學 found it by substring, but the tag filter
# for 數學 matched nothing.  Sentence punctuation typed
# after a tag ("#數學。") is trimmed too; inner dots and
# pluses (node.js, c++) stay.
_TAGS_SPLIT_RE = re.compile(r"[,;|\s，、；｜]+")
_TAG_EDGE_RE = re.compile(
    r"^[#＃\[\(（【「『\"']+|[\]\\)）】」』\"'.。．!！?？:：]+$")


def parse_tag_input(text) -> list[str]:
    """Tag field text -> clean sorted tags (``#cat, cute``,
    ``數學，英文`` and ``#數學。`` all read as typed)."""
    tags = set()
    for part in _TAGS_SPLIT_RE.split(_scalar_text(text)):
        tag = _TAG_EDGE_RE.sub("", part.strip())
        # Stripping may expose another edge ("(#數學)。").
        tag = _clean_tag_name(_TAG_EDGE_RE.sub("", tag))
        if tag:
            tags.add(tag)
    return sorted(tags)


def _parse_tags_line(text: str) -> list[str]:
    return parse_tag_input(text)


# One stored list item is one tag (a multi-word tag stays
# whole, Gemini's "Math 101" slug included); only the
# separators that cannot live inside a tag split it.
_TAG_ITEM_SPLIT_RE = re.compile(r"[,;|，、；｜]+")


def _parse_tag_item(text) -> list[str]:
    tags = []
    for part in _TAG_ITEM_SPLIT_RE.split(_scalar_text(text)):
        tag = _TAG_EDGE_RE.sub("", part.strip())
        tag = _clean_tag_name(_TAG_EDGE_RE.sub("", tag))
        if tag and tag not in tags:
            tags.append(tag)
    return tags


# v3.10.520: tags written any way are the same tags.  Only
# a list under the exact "tags" spelling was read, so a
# hand-edited backup/share pack (or a Gemini row) carrying
# tags as one string ("food bar"), a {food: true} map, or
# under tag/標籤/labels restored with every tag silently
# gone, and the desktop backup cleaner kept Food/food/
# ＦＯＯＤ as three tags beside the phone's one.  Any
# spelling/shape counts now, phone and desktop: the
# canonical spelling wins, a blank/junk one falls through
# to a look-alike, look-alike tags dedupe to the one
# canonical tag, and counts count a card once per tag.
# Mobile tagList/cardTagList mirror this.
_TAG_KEYS = ("tags", "tag", "標籤", "labels", "label")


def _tag_list(value, limit: int | None = None) -> list[str]:
    """Canonical tags from any stored shape, order kept."""
    out: list[str] = []
    seen: set[str] = set()

    def add(tags) -> bool:
        for tag in tags:
            if tag and tag not in seen:
                seen.add(tag)
                out.append(tag)
                if limit is not None and len(out) > limit:
                    return False
        return True

    def walk(item, depth: int) -> bool:
        if depth > 4 or item is None:
            return True
        if isinstance(item, dict):
            # A member object names its tag; otherwise the
            # map names its truthy keys ({food: true}).
            _found, named = _backup_field(
                item, ("name", "tag", "label", "標籤"),
                lambda v: bool(_scalar_text(v).strip()))
            if _found:
                return walk(named, depth + 1)
            for key, val in item.items():
                if _clean_bool(val) or isinstance(
                        val, (dict, list, tuple, set)):
                    if not walk(key, depth + 1):
                        return False
            return True
        if isinstance(item, (list, tuple, set, frozenset)):
            for sub in item:
                if not walk(sub, depth + 1):
                    return False
            return True
        text = _display_safe(_scalar_text(item))
        if not text.strip():
            return True
        # A bare string field reads like the tag field
        # (spaces split); a stored list item is one tag.
        return add(parse_tag_input(text) if depth == 0
                   else _parse_tag_item(text))

    walk(value, 0)
    return out


def _card_tags(rec, limit: int | None = None) -> list[str]:
    """A card record's tags, any key spelling/shape."""
    if not isinstance(rec, dict):
        return []
    _found, value = _backup_field(
        rec, _TAG_KEYS, lambda v: bool(_tag_list(v, 0)))
    return _tag_list(value, limit) if _found else []


def strip_bom(text: str) -> str:
    """Drop leading UTF-8 BOM(s) (``\\ufeff``).

    Windows editors and Excel love writing one; left in place it
    glued itself to the first line, so ``\\ufeffQ:`` never matched
    a marker and a ``## heading`` first card vanished entirely.
    Only the very start is touched — a BOM mid-text is content.
    """
    if isinstance(text, (bytes, bytearray)):
        text = bytes(text).decode("utf-8", "replace")
    if not isinstance(text, str):
        return ""
    return text.lstrip("\ufeff")


_DECODE_WARNING: list = [None]


def decode_text_bytes_with_info(raw: bytes):
    """(text, warning) — warning is "gbk" when GB18030 was
    used, "ambiguous-big5-gbk" when both Big5 and GBK fit
    (cp950 kept), else None (v3.10.17)."""
    _DECODE_WARNING[0] = None
    text = decode_text_bytes(raw)
    return text, _DECODE_WARNING[0]


def decode_text_bytes(raw: bytes) -> str:
    """Decode an import/backup/share file (v3.10.16).

    BOM decides UTF-32/16/8; otherwise UTF-8 strict, then
    cp950 strict (Taiwan Excel Big5 CSVs).  Raises
    UnicodeDecodeError when nothing fits — callers report it
    instead of importing mojibake."""
    raw = bytes(raw or b"")
    for bom, enc in ((b"\xff\xfe\x00\x00", "utf-32"),
                     (b"\x00\x00\xfe\xff", "utf-32"),
                     (b"\xff\xfe", "utf-16"),
                     (b"\xfe\xff", "utf-16"),
                     (b"\xef\xbb\xbf", "utf-8-sig")):
        if raw.startswith(bom):
            return raw.decode(enc)
    # v3.10.16: BOM-less UTF-16/32 — NUL bytes are valid
    # UTF-8, so ASCII UTF-16LE used to "decode" into NUL
    # mojibake and import zero cards.  NUL distribution
    # decides endianness; stray NULs are damaged input.
    if b"\x00" in raw:
        sample = raw[:4096]
        even_nul = sample[0::2].count(0)
        odd_nul = sample[1::2].count(0)
        pairs = max(1, len(sample) // 2)
        if odd_nul > pairs * 0.3 and even_nul < pairs * 0.05:
            return raw.decode("utf-16-le")
        if even_nul > pairs * 0.3 and odd_nul < pairs * 0.05:
            return raw.decode("utf-16-be")
        # CJK-heavy BOM-less UTF-16/32 has few NULs (only
        # ASCII punctuation/newlines carry them), so the
        # distribution test misses it.  Score strict decodings
        # by text-likeness and take a clear winner
        # (v3.10.384).
        def _score(text: str) -> float:
            if not text:
                return 0.0
            good = sum(
                1 for ch in text
                if ch in "\n\r\t"
                or 0x20 <= ord(ch) <= 0x24f
                or 0x370 <= ord(ch) <= 0x4ff
                or 0x3000 <= ord(ch) <= 0x30ff
                or 0x3400 <= ord(ch) <= 0x9fff
                or 0xac00 <= ord(ch) <= 0xd7af
                or 0xff00 <= ord(ch) <= 0xff65)
            return good / len(text)
        candidates = []
        for enc, unit in (("utf-32-le", 4), ("utf-32-be", 4),
                          ("utf-16-le", 2), ("utf-16-be", 2)):
            if len(raw) % unit:
                continue
            try:
                decoded = raw.decode(enc)
            except UnicodeDecodeError:
                continue
            if "\x00" in decoded:
                continue
            candidates.append((_score(decoded), enc, decoded))
        candidates.sort(key=lambda item: item[0], reverse=True)
        if candidates and candidates[0][0] >= 0.95 and (
                len(candidates) == 1
                or candidates[0][0] > candidates[1][0] + 0.05
                or candidates[0][2] == candidates[1][2]):
            return candidates[0][2]
        raise UnicodeDecodeError(
            "utf-8", raw, raw.index(b"\x00"),
            raw.index(b"\x00") + 1,
            "NUL bytes: not plain UTF-8/Big5 text")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass
    # v3.10.17: GBK (simplified) bytes usually also decode
    # as cp950 — silently, into mojibake.  Try both: only
    # GB18030 fits -> use it; both fit differently -> keep
    # cp950 (Taiwan default) but warn so previews can say
    # "check the sample" instead of landing garbage cards.
    cp_text = gb_text = None
    try:
        cp_text = raw.decode("cp950")
    except UnicodeDecodeError:
        pass
    try:
        gb_text = raw.decode("gb18030")
    except UnicodeDecodeError:
        pass
    if cp_text is not None and gb_text is not None \
            and cp_text != gb_text:
        # Simplified/traditional marker scoring: a real GBK
        # file reads as clear simplified under GB18030 and
        # marker-free mojibake under cp950 (and vice versa
        # for Big5), so only genuinely unclear files warn.
        simp = ("学习汉语问题答案这国时个们为来对开关系现实"
                "发进过还远运达选适逻郑邓邮邻钟钱铁银铜铝"
                "钢镜长门问间阅队阳阴阵阶阻际陆陈险随隐难"
                "雾静韩页顶项顺须顾顿颁预领题颜风飞饭饮馆"
                "马鸟鱼龙龟")
        trad = ("學習漢語問題答案這國時個們為來對開關係現實"
                "發進過還遠運達選適邏鄭鄧郵鄰鐘錢鐵銀銅鋁"
                "鋼鏡長門問間閱隊陽陰陣階阻際陸陳險隨隱難"
                "霧靜韓頁頂項順須顧頓頒預領題顏風飛飯飲館"
                "馬鳥魚龍龜")
        def score(text, marks, other):
            return sum(c in marks for c in text) \
                - sum(c in other for c in text)
        gb_score = score(gb_text, simp, trad)
        cp_score = score(cp_text, trad, simp)
        if gb_score >= 3 and gb_score > cp_score + 2:
            _DECODE_WARNING[0] = "gbk"
            return gb_text
        if cp_score >= 3 and cp_score > gb_score + 2:
            return cp_text
        _DECODE_WARNING[0] = "ambiguous-big5-gbk"
        return cp_text
    if cp_text is not None:
        return cp_text
    if gb_text is not None:
        _DECODE_WARNING[0] = "gbk"
        return gb_text
    return raw.decode("cp950")  # raises with a clear codec


def safe_stem_bytes(name: str, max_bytes: int = 180) -> str:
    """Filename stem truncated by UTF-8 bytes (v3.10.16).

    120 CJK chars is 360 bytes — past the 255-byte filename
    limit.  Truncate without splitting a character."""
    text = str(name or "").strip() or "Imported"
    encoded = text.encode("utf-8", "ignore")[:max_bytes]
    return encoded.decode("utf-8", "ignore").strip() or "Imported"


_LIST_PAIR_RES = tuple(re.compile(sep) for sep in (
    r"\s*::\s*", r"\s+[—–]\s+", r"\s+=\s+", r"\s*[:：]\s*",
    r"\s+-\s+"))


def _split_list_pair(content: str) -> tuple[str, str] | None:
    """``- front: back`` split (also ``::`` / ``—`` / ``=`` / ``-``)."""
    if not any(sep in content for sep in ":：—–=-"):
        return None
    for sep_re in _LIST_PAIR_RES:
        match = sep_re.search(content)
        if not match:
            continue
        left = content[:match.start()].strip()
        right = content[match.end():].strip()
        if left and right and len(left) <= 100 \
                and left.lower() not in ("http", "https"):
            return left, right
    return None


def _is_special_deck_line(line: str) -> bool:
    """True when the deck parser would treat ``line`` as structure
    (card marker, heading, title, ``---`` rule, code fence, or a
    list item carrying a marker) rather than card content."""
    stripped = (line or "").strip()
    if not stripped:
        return False
    if _FENCE_RE.match(line) or _SEPARATOR_RE.fullmatch(stripped) \
            or _HEADING_RE.match(stripped) or _TITLE_RE.match(stripped):
        return True
    list_item = _LIST_RE.match(line)
    marker_text = list_item.group(2) if list_item else stripped
    return bool(_Q_MARKER_RE.match(marker_text)
                or _A_MARKER_RE.match(marker_text)
                or _HINT_MARKER_RE.match(marker_text)
                or _TAGS_MARKER_RE.match(marker_text))


def _escaped_deck_content(line: str) -> str | None:
    """Content of a backslash-escaped deck line, or ``None``.

    The deck writer escapes content lines that would otherwise be
    read as structure (``\\Q: ...``, ``\\---``, ``\\## ...``), a
    blank content line as a lone ``\\``, and a literal leading
    backslash by doubling it.  Only those forms unescape; a
    backslash before ordinary text stays literal, as before.
    """
    if not line.startswith("\\"):
        return None
    rest = line[1:]
    if rest == "" or rest.startswith("\\") \
            or _is_special_deck_line(rest):
        return rest
    return None


def _escape_deck_line(line: str) -> str:
    """One content line, escaped so re-parsing keeps it content."""
    if line == "":
        return "\\"
    if line.startswith("\\") or _is_special_deck_line(line):
        return "\\" + line
    return line


_ESCAPE_HASH_RE = re.compile(r"(?<!\S)#(?=[^\W_])", re.UNICODE)


def _escape_question_first_line(line: str) -> str:
    """Escape inline ``#tags`` on a written question's first line
    so they stay question text instead of becoming tags."""
    if "#" not in line:
        return line
    return _ESCAPE_HASH_RE.sub(r"\\#", line)


def parse_text(text: str, source: str = "<text>") -> tuple[list[Card], list[Issue]]:
    """Parse Markdown deck text into cards plus diagnostics.

    Supported card formats (mirrored by mobile ``parseDeck``):

    * ``Q:`` / ``A:``, ``Question:`` / ``Answer:`` and
      ``題目：`` / ``答案：`` marker pairs (also ``Front:`` /
      ``Back:`` and ``正面：`` / ``背面：``)
    * Bold markers: ``**Q**`` / ``**A**`` (colon optional)
    * ``## Heading question`` with the following content as answer
    * Front / back blocks separated by a ``---`` rule
    * Bullet lists: ``- question`` with an indented ``- answer``
      (or indented plain answer), and ``- front: back`` pairs

    ``Hint:`` / ``提示：`` and ``Tags:`` / ``標籤：`` lines, inline
    ``#tags``, ``{{cloze}}`` deletions, multi-line questions and
    answers and fenced code blocks work with every format.  A blank
    line ends an explicit/list answer; heading and ``---`` answers
    run until the next heading, rule or card marker.  Deck titles
    (``# ...``) and prose outside cards are ignored unless a
    ``---`` rule turns the prose into a card front.
    """
    text = strip_bom(text).replace("\r\n", "\n").replace("\r", "\n")
    cards: list[Card] = []
    issues: list[Issue] = []

    q_lines: list[str] = []
    a_lines: list[str] = []
    hint_lines: list[str] = []
    tags: list[str] = []
    state: str | None = None      # q / a / hint / tags
    kind: str | None = None       # explicit / heading / separator / list
    card_line = 0
    in_fence = False
    fence_line = 0
    pending: list[tuple[int, str]] = []  # prose that may become a front
    saw_blank = False  # blank line inside the current card

    q_marker, a_marker = _Q_MARKER_RE, _A_MARKER_RE
    hint_marker, tags_marker = _HINT_MARKER_RE, _TAGS_MARKER_RE
    heading_re, list_re = _HEADING_RE, _LIST_RE
    # Tags lines repeat across a deck (same tag set on many
    # cards); parse each distinct line once (v3.8.5).
    tags_line_cache: dict[str, list[str]] = {}

    def parse_tags_cached(text: str) -> list[str]:
        cached = tags_line_cache.get(text)
        if cached is None:
            cached = _parse_tags_line(text)
            if len(tags_line_cache) < 4096:
                tags_line_cache[text] = cached
        return cached

    def reset() -> None:
        nonlocal q_lines, a_lines, hint_lines, tags, state, kind, saw_blank
        q_lines, a_lines, hint_lines, tags = [], [], [], []
        state, kind = None, None
        saw_blank = False

    def finalize() -> None:
        if state is None:
            return
        question = (q_lines[0] if len(q_lines) == 1
                    else "\n".join(q_lines)).strip()
        answer = (a_lines[0] if len(a_lines) == 1
                  else "\n".join(a_lines)).strip()
        # v3.10.466: {{c1::Paris::city}} derives Paris, not
        # the raw Anki syntax as the stored answer.
        cloze_answers = [_cloze_answer_word(c)
                         for _s, _e, c in _cloze_spans(question)
                         if not _is_occlusion_content(c)] \
            if "{{" in question else []
        cloze_answers = [word for word in cloze_answers if word]
        is_cloze = bool(cloze_answers)
        if is_cloze:
            question = _sub_cloze(
                question,
                lambda c: "{{" + c + "}}"
                if _is_occlusion_content(c) else "[...]")
            if not answer:
                answer = "; ".join(a.strip() for a in cloze_answers)
        if not answer:
            labels = [o["label"] for o in parse_occlusions(question)
                      if o["label"]]
            if labels:
                answer = "; ".join(labels)
        if not question:
            issues.append(Issue(source, card_line, _bilingual(
                "card with an empty question",
                "這張卡的題目是空的，補上題目或刪掉這張卡")))
        elif not answer:
            issues.append(Issue(
                source, card_line, _bilingual(
                    "missing answer for question: "
                    f"{question.splitlines()[0][:60]!r}",
                    "這張卡缺答案，補上 A: 答案那一行")))
        else:
            # v3.10.4: Markdown decks clean like imported
            # fields (mobile parseDeck parity).
            clean_tags = [_display_safe(t) for t in tags]
            cards.append(Card(
                question=_display_safe(question),
                answer=_display_safe(answer),
                tags=(sorted(set(clean_tags))
                      if len(clean_tags) > 1 else clean_tags),
                hint=_display_safe(
                    (hint_lines[0] if len(hint_lines) == 1
                     else "\n".join(hint_lines)).strip()),
                              source=source,
                              line=card_line, cloze=is_cloze))
        reset()

    def discardable() -> bool:
        # A heading / separator front / list item with no answer yet
        # is a section label, not a broken card, when a real card
        # marker follows it.
        return (state is not None
                and kind in ("heading", "separator", "list")
                and not "\n".join(a_lines).strip()
                and not _has_cloze("\n".join(q_lines)))

    def start_question(first: str, card_kind: str, lineno: int) -> None:
        nonlocal q_lines, a_lines, hint_lines, tags, state, kind
        nonlocal card_line, pending
        if discardable():
            reset()
        else:
            finalize()
        pending = []
        state, kind, card_line = "q", card_kind, lineno
        cleaned, found = _extract_tags(first.strip())
        cleaned = cleaned.replace("\\#", "#")
        q_lines = [cleaned] if cleaned else []
        a_lines, hint_lines, tags = [], [], list(found)

    def start_answer(first: str) -> None:
        nonlocal a_lines, state
        state = "a"
        first = first.strip()
        a_lines = [first] if first else []

    def split_pair(content: str) -> tuple[str, str] | None:
        return _split_list_pair(content)

    def start_list_item(content: str, lineno: int) -> None:
        pair = split_pair(content)
        if pair:
            start_question(pair[0], "list", lineno)
            start_answer(pair[1])
        else:
            start_question(content, "list", lineno)

    def adopt_pending_front(card_kind: str) -> None:
        """Turn buffered prose into the current card's question."""
        nonlocal q_lines, a_lines, hint_lines, tags, state, kind
        nonlocal card_line, pending
        front = [(n, l) for n, l in pending if l.strip()]
        pending = []
        state, kind = "q", card_kind
        card_line = front[0][0] if front else card_line
        q_lines, a_lines, hint_lines, tags = [], [], [], []
        for i, (_n, line_text) in enumerate(front):
            if i == 0:
                cleaned, found = _extract_tags(line_text.strip())
                cleaned = cleaned.replace("\\#", "#")
                tags = list(found)
                if cleaned:
                    q_lines.append(cleaned)
            else:
                q_lines.append(line_text)

    all_lines = text.split("\n")
    for lineno, raw in enumerate(all_lines, start=1):
        stripped = raw.strip()
        # _FENCE_RE is ^\s*(```|~~~): the stripped line decides.
        is_fence = stripped.startswith(("```", "~~~"))

        if in_fence:
            if state is not None:
                target = {"q": q_lines, "tags": q_lines,
                          "hint": hint_lines}.get(
                    state, a_lines)
                target.append(raw.rstrip())
            if is_fence:
                in_fence = False
            continue
        if is_fence:
            in_fence = True
            fence_line = lineno
            if state is not None:
                target = {"q": q_lines, "tags": q_lines,
                          "hint": hint_lines}.get(
                    state, a_lines)
                target.append(raw.rstrip())
            else:
                pending = []
            continue

        # Backslash-escaped content line (written by the deck
        # writer for marker-like / blank content lines): content,
        # never structure.
        escaped = _escaped_deck_content(raw) \
            if raw[:1] == "\\" else None
        if escaped is not None:
            saw_blank = False
            if state is None:
                pending.append((lineno, escaped.rstrip()))
            elif kind == "heading" and state in ("q", "tags") \
                    and "\n".join(q_lines).strip():
                start_answer(escaped)
            elif state == "tags":
                # Content after a Tags: line continues the
                # question; it used to be dropped (v3.7.7).
                state = "q"
                q_lines.append(escaped.rstrip())
            else:
                target = {"q": q_lines, "tags": q_lines,
                          "hint": hint_lines}.get(
                    state, a_lines)
                target.append(escaped.rstrip())
            continue

        # Front --- back separator (also a card separator after an
        # answer, and YAML front matter is skipped naturally).
        if stripped[:1] in ("-", "*", "_") \
                and _SEPARATOR_FULL_RE.fullmatch(stripped):
            if state is not None:
                if state in ("a", "hint"):
                    finalize()
                elif "\n".join(q_lines).strip() \
                        and not _has_cloze("\n".join(q_lines)):
                    kind = "separator"
                    start_answer("")
                elif _has_cloze("\n".join(q_lines)):
                    finalize()
                else:
                    kind = "separator"  # empty front: keep collecting
            elif "\n".join(l for _n, l in pending).strip():
                adopt_pending_front("separator")
                start_answer("")
            else:
                pending = []
                state, kind, card_line = "q", "separator", lineno
                q_lines, a_lines, hint_lines, tags = [], [], [], []
            continue

        heading = heading_re.match(stripped) \
            if stripped.startswith("##") else None
        if heading:
            title = heading.group(1).strip()
            if _HEADING_A_RE.fullmatch(title) \
                    and state is not None:
                start_answer("")
            elif _HEADING_Q_RE.fullmatch(title):
                start_question("", "heading", lineno)
            else:
                start_question(title, "heading", lineno)
            continue
        if stripped.startswith("#") \
                and _TITLE_LINE_RE.match(stripped):
            # deck / section title
            if discardable():
                reset()
            else:
                finalize()
            pending = []
            continue

        list_item = list_re.match(raw) if stripped and (
            stripped[0] in "-*+" or stripped[0].isdigit()) else None
        marker_text = list_item.group(2) if list_item else stripped

        # Marker dispatch by first character: the marker words
        # (q/question/front/題目/問題/正面, a/answer/back/答案/
        # 背面, hint/提示, tag(s)/標籤) have disjoint initials, so
        # only the one regex that could match runs per line.
        # Bold markers (**Q** / __A__) try all four, in order.
        first = marker_text[:1] or " "
        if first in "qQｑＱfFｆＦ題問正":
            match = q_marker.match(marker_text)
            if match:
                start_question(match.group(1), "explicit", lineno)
                if match.group(1).strip().startswith(("```", "~~~")):
                    in_fence = True; fence_line = lineno
                continue
        elif first in "aAａＡbBｂＢ答背":
            match = a_marker.match(marker_text)
            if match and (state is not None
                          and not "\n".join(a_lines).strip()
                          or state is None
                          and "\n".join(
                              l for _n, l in pending).strip()):
                if state is None:  # prose front, then 答案：
                    adopt_pending_front("explicit")
                start_answer(match.group(1))
                if match.group(1).strip().startswith(("```", "~~~")):
                    in_fence = True; fence_line = lineno
                continue
        elif first in "hHｈＨ提例eEｅＥsSｓＳ":
            match = hint_marker.match(marker_text)
            if match and state is not None:
                state = "hint"
                if match.group(1).strip():
                    hint_lines.append(match.group(1).strip())
                continue
        elif first in "tTｔＴ標":
            match = tags_marker.match(marker_text)
            if match and state is not None:
                tags.extend(parse_tags_cached(match.group(1)))
                if state == "q":
                    state = "tags"
                continue
        elif first in "*_":
            match = q_marker.match(marker_text)
            if match:
                start_question(match.group(1), "explicit", lineno)
                if match.group(1).strip().startswith(("```", "~~~")):
                    in_fence = True; fence_line = lineno
                continue
            match = a_marker.match(marker_text)
            if match and (state is not None
                          and not "\n".join(a_lines).strip()
                          or state is None
                          and "\n".join(
                              l for _n, l in pending).strip()):
                if state is None:
                    adopt_pending_front("explicit")
                start_answer(match.group(1))
                if match.group(1).strip().startswith(("```", "~~~")):
                    in_fence = True; fence_line = lineno
                continue
            match = hint_marker.match(marker_text)
            if match and state is not None:
                state = "hint"
                if match.group(1).strip():
                    hint_lines.append(match.group(1).strip())
                continue
            match = tags_marker.match(marker_text)
            if match and state is not None:
                tags.extend(parse_tags_cached(match.group(1)))
                if state == "q":
                    state = "tags"
                continue

        if not stripped:
            if state is not None:
                saw_blank = True
            if state in ("a", "hint"):
                if kind in ("heading", "separator"):
                    (hint_lines if state == "hint" else a_lines).append("")
                else:
                    finalize()
            elif state is None and pending:
                pending.append((lineno, ""))
            continue

        if state == "tags":
            # A content line after Tags: continues the card
            # exactly as if the Tags: line were not there —
            # question continuation (or the heading/list answer).
            # It used to be silently dropped (v3.7.7).
            state = "q"
        if list_item:
            indent = len(list_item.group(1).replace("\t", "  "))
            content = list_item.group(2)
            # Bullet Q&A after a blank line under a heading/separator
            # card starts list cards (see mobile parseDeck).  Only
            # computed where it can apply, and scanned by index:
            # slicing all_lines[lineno:] per bullet was quadratic
            # on a 20,000-card bullet deck.
            list_qa = False
            if indent < 2 and saw_blank and (
                    (kind == "heading" and state == "q")
                    or (kind in ("heading", "separator")
                        and state == "a")):
                next_line = ""
                for later in range(lineno, len(all_lines)):
                    if all_lines[later].strip():
                        next_line = all_lines[later]
                        break
                list_qa = bool(split_pair(content)
                               or _INDENTED_RE.match(next_line))
            if list_qa and kind == "heading" and state == "q":
                reset()
                start_list_item(content, lineno)
                continue
            if list_qa and kind in ("heading", "separator") \
                    and state == "a":
                finalize()
                start_list_item(content, lineno)
                continue
            saw_blank = False
            if state is None:
                start_list_item(content, lineno)
            elif kind == "list" and state == "q":
                if indent >= 2:
                    start_answer(content)
                else:
                    start_list_item(content, lineno)
            elif kind == "list" and state == "a":
                if indent >= 2:
                    a_lines.append("- " + content)
                else:
                    finalize()
                    start_list_item(content, lineno)
            elif kind == "heading" and state == "q" \
                    and "\n".join(q_lines).strip():
                start_answer(stripped)
            elif state == "hint":
                hint_lines.append(raw.rstrip())
            elif state == "a":
                a_lines.append(raw.rstrip())
            else:
                q_lines.append(raw.rstrip())
            continue

        saw_blank = False
        if kind == "list" and state == "q" \
                and _INDENTED_RE.match(raw):
            start_answer(stripped)  # indented plain answer
        elif state == "hint":
            hint_lines.append(raw.rstrip())
        elif state == "a":
            a_lines.append(raw.rstrip())
        elif kind == "heading" and state == "q" \
                and "\n".join(q_lines).strip():
            start_answer(stripped)  # first content under ## is answer
        elif state == "q":
            q_lines.append(raw.rstrip())
        elif state is None:
            pending.append((lineno, raw.rstrip()))

    if in_fence:
        issues.append(Issue(source, fence_line, _bilingual(
            "unclosed code fence",
            "程式碼區塊沒有關閉，補上結尾的 ```")))
    finalize()
    return cards, issues


def _read_deck_text(path: Path) -> str:
    """Deck file text, with a friendly error for non-UTF-8 decks.

    A deck saved as Big5/ANSI (common for older Taiwan files) used
    to crash every loader with a raw ``UnicodeDecodeError`` codec
    message; callers now get one clear sentence they can show.
    """
    try:
        return Path(path).read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ValueError(_bilingual(
            f"deck is not valid UTF-8 text: {path} "
            "(re-save it as UTF-8 — Big5/ANSI decks cannot be read)",
            "這個牌組不是 UTF-8 文字，請另存為 UTF-8 後再開啟"
        )) from None


def parse_deck(path: Path) -> list[Card]:
    cards, _ = parse_text(_read_deck_text(Path(path)), str(path))
    return cards


def _alnum_fold(text) -> str:
    """Case-folded letters/digits only (v3.10.25): tag/hint
    answer-hiding compares this form so punctuation cannot
    smuggle the answer past the check — "#paris" leaked the
    answer "Paris." because "paris." is not in "paris".

    v3.10.491: look-alike spellings fold the same way — a
    hint spelling the answer full-width (Ｐａｒｉｓ) or with
    a decomposed accent (cafe + combining acute for café)
    printed verbatim before reveal, because the fold kept
    those code points distinct.  NFC composes, full-width
    ASCII folds half-width, then casefold (ß/ligatures
    already expand there).  Mobile tagLeaksAnswer mirrors
    this."""
    # v3.10.522: look-alike letters/digits fold too — a
    # hint spelling the answer with a Cyrillic а (Pаris),
    # a superscript (x² for x2) or another script's digit
    # (٢ for 2) printed verbatim before reveal, though
    # MC options already read those as the same option
    # (v3.10.514 _NORM_LOOKALIKE, resolved at call time).
    folded = unicodedata.normalize(
        "NFC", _scalar_text(text)).translate(_FULLWIDTH) \
        .translate(_NORM_LOOKALIKE)
    return "".join(ch for ch in folded.casefold()
                   if ch.isalnum())


def _hint_leaks(text, expected) -> bool:
    """True when a hint/tag spells the expected answer.

    v3.10.632: the alnum fold alone missed symbol answers
    — a hint "It is !=" for the not-equal sign, "pi" for
    pi or "->" for the arrow printed verbatim before
    reveal, because the symbol folded to nothing.  Typed
    and symbol spellings now fold to the same words (the
    v627/v630 tables, resolved at call time) and the
    expected words must sit in the hint as whole tokens,
    so pine/info do not block a pi/infinity hint.
    Mobile tagLeaksAnswer mirrors this."""
    folded_answer = _alnum_fold(strip_images(
        _scalar_text(expected)))
    if folded_answer and folded_answer in _alnum_fold(text):
        return True
    def tokens(value):
        value = _QUESTION_ARROW_RE.sub(
            lambda m: _MC_ARROW_WORDS[m.group(0)],
            _scalar_text(value))
        value = _QUESTION_SYMBOL_RE.sub(
            lambda m: _QUESTION_SYMBOLS[
                m.group(0).casefold()], value)
        return re.findall(r"[^\W_]+", value.casefold())
    want = tokens(strip_images(_scalar_text(expected)))
    if not want:
        return False
    got = tokens(text)
    return any(got[i:i + len(want)] == want
               for i in range(len(got) - len(want) + 1))


def hint_for(card: Card, language: str = "zh",
             reverse: bool = False) -> str:
    """Hint text for a card: the deck's ``Hint:`` if present, else an
    auto hint (first character + length + tags) that never contains
    the full answer.  In reverse mode the expected text is the
    question, so the auto hint describes that instead.
    """
    zh = _clean_language(language) == "zh"
    if not isinstance(card, Card):
        # Junk card heals to the generic hint (v3.8.1) instead
        # of AttributeError past every UI handler.
        return "想想看，再看一次題目。" if zh \
            else "Think about the prompt once more."
    # v3.10.491: a whitespace/invisible-only hint is no hint
    # — it used to print verbatim as a blank hint bubble
    # instead of the auto hint (print already skipped it,
    # v3.10.471).  Mobile hintFor mirrors this.
    if card.hint.translate(
            {0x200B: None, 0x200C: None, 0x200D: None,
             0xFEFF: None}).strip() and not reverse:
        # A deck hint that contains the answer (ignoring
        # punctuation/case) must not print verbatim — the hint
        # button is live in MC/exam, so "It is Paris!" gave
        # away "Paris." (v3.10.25).  Fall through to the auto
        # hint, which never carries the full answer.
        if not _hint_leaks(card.hint, card.answer):
            return card.hint
    expected = card.question if reverse else card.answer
    # Strip markdown images / code fences so the hint describes the
    # words, not the markup.
    text = strip_images(expected)
    text = re.sub(r"^(```|~~~).*$", "", text, flags=re.MULTILINE)
    text = " ".join(text.split())
    parts: list[str] = []
    compact = text.replace(" ", "")
    if len(compact) >= 3:
        first = compact[0]
        parts.append(f"開頭是「{first}」" if zh
                     else f"Starts with \u201c{first}\u201d")
    if compact:
        # v3.10.578: one character reads as one.
        parts.append(f"共 {len(compact)} 字" if zh
                     else f"{len(compact)} character"
                     + ("" if len(compact) == 1 else "s"))
    words = text.split()
    if len(words) >= 3:
        parts.append(f"{len(words)} 個詞" if zh
                     else f"{len(words)} words")
    clean_tags = [_single_line(t) for t in _tag_items(card.tags)]
    # A tag that is (or contains) the expected text would print
    # the full answer in the hint (v3.8.6): "#Paris" under
    # "capital of France?" gave it away before Show answer.
    clean_tags = [t for t in clean_tags if t
                  and not _hint_leaks(t, compact)]
    if clean_tags:
        parts.append(" ".join("#" + t for t in clean_tags))
    if not parts:
        return "想想看，再看一次題目。" if zh \
            else "Think about the prompt once more."
    # Tag leakage is filtered above; a blanket replace of the
    # answer in the hint mangled template text when the answer
    # was "a"/"字"/"characters" (mobile never did this).
    return " · ".join(parts)


def collect_deck_files(paths: list[Path]) -> tuple[list[Path], list[Path]]:
    """Deck files under ``paths``, de-duplicated (v3.7.6).

    The same deck reached twice — listed explicitly and via its
    folder, through overlapping folders, a ``./`` spelling, or a
    symlink — used to load twice, doubling every card.  Identity
    is the resolved path; first occurrence (and its spelling and
    order) wins.  Missing paths de-duplicate the same way.
    """
    if isinstance(paths, (str, bytes, Path)):
        paths = [paths]
    elif not isinstance(paths, (list, tuple, set)):
        paths = []
    files: list[Path] = []
    missing: list[Path] = []
    seen_files: set[Path] = set()
    seen_missing: set[Path] = set()
    seen_spellings: set[Path] = set()

    seen_inodes: set = set()

    def add_file(path: Path) -> None:
        # Same spelling twice needs no resolve() syscall
        # round-trip (v3.8.5 startup with many decks listed
        # both explicitly and via their folder).
        if path in seen_spellings:
            return
        seen_spellings.add(path)
        # v3.10.17: a symlink loop raised RuntimeError out of
        # resolve() and sank the whole load; hardlink aliases
        # loaded the same deck twice, doubling every card.
        try:
            key = path.resolve()
        except (OSError, RuntimeError):
            key = Path(os.path.abspath(path))
        try:
            info = path.stat()
            inode = (info.st_dev, info.st_ino)
        except OSError:
            inode = None
        if key not in seen_files and \
                (inode is None or inode not in seen_inodes):
            seen_files.add(key)
            if inode is not None:
                seen_inodes.add(inode)
            files.append(path)

    for path in paths:
        if not isinstance(path, (str, bytes, Path)):
            continue  # junk entry: not a deck path (v3.8.1)
        path = Path(path)
        if not path.exists():
            try:
                key = path.resolve()
            except (OSError, RuntimeError):
                key = Path(os.path.abspath(path))
            if key not in seen_missing:
                seen_missing.add(key)
                missing.append(path)
        elif path.is_dir():
            for found in sorted(path.rglob("*.md")):
                add_file(found)
        else:
            add_file(path)
    return files, missing


def load_decks(files: list[Path]) -> tuple[list[Card], list[Issue]]:
    """Load every deck; one bad file never sinks the rest.

    A non-UTF-8 (or unreadable) deck becomes a friendly ``Issue``
    naming the file and the fix, and the remaining decks still
    load — instead of a raw codec traceback losing everything.
    """
    cards: list[Card] = []
    issues: list[Issue] = []
    if isinstance(files, (str, bytes, Path)):
        files = [files]
    elif not isinstance(files, (list, tuple, set)):
        files = []
    for path in files:
        if not isinstance(path, (str, bytes, Path)):
            continue
        path = Path(path)
        try:
            text = _read_deck_text(path)
        except ValueError as exc:
            issues.append(Issue(str(path), 0, str(exc)))
            continue
        except OSError as exc:
            issues.append(Issue(
                str(path), 0, _bilingual(
                    f"deck could not be read: {path} "
                    f"({exc.strerror or exc})",
                    "無法讀取這個牌組，請確認檔案還在且有讀取權限")))
            continue
        deck_cards, deck_issues = parse_text(text, str(path))
        cards.extend(deck_cards)
        issues.extend(deck_issues)
    return cards, issues


_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_MD_MARK_RE = re.compile(r"[*_`~#>]+")
_MD_MARK_CHARS = frozenset("*_`~#>")


# v3.10.623: a typed arrow and the arrow symbol are the
# same question for duplicate detection (apple -> 蘋果
# duplicates apple → 蘋果), like paste split (v621) and
# search (v622) already read both spellings.  Mobile
# mirrors in normalizeQuestion.
_QUESTION_ARROW_RE = re.compile(
    r"!<->|!<=>|!->|!<-|!=>|<->|<=>|->|<-|=>"
    r"|[↔⇔→←⇒↮⇎↛↚]")
_QUESTION_ARROWS = {
    "<->": " <-> ", "↔": " <-> ", "<=>": " <=> ",
    "⇔": " <=> ", "->": " -> ", "→": " -> ",
    "<-": " <- ", "←": " <- ", "=>": " => ",
    "⇒": " => ", "!<->": " negarrowlr ",
    "↮": " negarrowlr ", "!<=>": " negdblarrowlr ",
    "⇎": " negdblarrowlr ", "!->": " negarrowr ",
    "↛": " negarrowr ", "!<-": " negarrowl ",
    "↚": " negarrowl "}

# v3.10.627: a typed comparison / root / pi /
# infinity and its symbol are the same question for
# duplicate detection (a != b duplicates a ≠ b,
# sqrt9 duplicates √9), like typed-answer grading
# (v624/v625) and search already read both
# spellings; only arrows (v623) folded here before,
# so the same card could be added twice.  Word
# boundaries keep pine/info and a bare sqrt
# unchanged; a negated comparison stays distinct
# from the plain one.  Mobile mirrors in
# normalizeQuestion.
_QUESTION_SYMBOL_RE = re.compile(
    r"!<=|!>=|!=|!<|!>|<=|>=|\+-|~="
    r"|[≠≰≱≮≯≤≥±≈π∞√]"
    r"|(?<![A-Za-z])(?:infinity|inf|pi)(?![A-Za-z])"
    r"|(?<![A-Za-z])sqrt"
    r"(?=\s*\(|\s+[0-9A-Za-z(]|[0-9A-Za-z])",
    re.IGNORECASE)
_QUESTION_SYMBOLS = {
    "!=": " notequal ", "≠": " notequal ",
    "!<=": " notlessequal ", "≰": " notlessequal ",
    "!>=": " notgreaterequal ",
    "≱": " notgreaterequal ",
    "!<": " notless ", "≮": " notless ",
    "!>": " notgreater ", "≯": " notgreater ",
    "<=": " lessequal ", "≤": " lessequal ",
    ">=": " greaterequal ", "≥": " greaterequal ",
    "+-": " plusminus ", "±": " plusminus ",
    "~=": " approx ", "≈": " approx ",
    "π": " pi ", "pi": " pi ",
    "∞": " infinity ", "inf": " infinity ",
    "infinity": " infinity ",
    "√": " sqrt ", "sqrt": " sqrt "}


def normalize_question(text: str) -> str:
    """Canonical question key for duplicate detection.

    Images, Markdown emphasis, case, punctuation and whitespace
    differences do not make two questions different cards.
    """
    text = strip_occlusions(strip_images(text))
    if "-" in text or "=" in text or any(
            arrow in text for arrow in "↔⇔→←⇒↮⇎↛↚"):
        text = _QUESTION_ARROW_RE.sub(
            lambda m: _QUESTION_ARROWS[m.group(0)], text)
    # v3.10.627: typed/symbol comparisons, root, pi
    # and infinity share one question key (above).
    # Runs before the Markdown-mark pass so ~= keeps
    # its tilde.  Mobile mirrors.
    if _QUESTION_SYMBOL_RE.search(text):
        text = _QUESTION_SYMBOL_RE.sub(
            lambda m: _QUESTION_SYMBOLS[
                m.group(0).casefold()], text)
    # v3.7.2 perf: compiled patterns + skip markdown passes on
    # plain questions (duplicate check over 5000 cards).
    if "{{" in text:
        text = _sub_cloze(text, lambda content: content)
    if "[" in text:
        text = _sub_md_links(text)
    if _MD_MARK_RE.search(text):
        text = _MD_MARK_RE.sub(" ", text)
    return normalize_answer(text)


def duplicate_questions(cards: list[Card]) -> list[list[Card]]:
    """Groups of cards sharing a normalized question (size >= 2)."""
    groups: dict[str, list[Card]] = {}
    for card in _only_cards(cards):
        key = _card_norm_question(card)
        if key:
            group = groups.get(key)
            if group is None:
                groups[key] = [card]
            else:
                group.append(card)
    return [g for g in groups.values() if len(g) > 1]


def card_form_problem(question: str, answer: str) -> str | None:
    """Which required field of the add/edit form is blank.

    Returns "question", "answer", or None (v3.10.390) so the
    form can name the empty field in plain words and focus it,
    instead of a generic "fill in both".  A typed cloze or a
    labelled cover already carries its answer (v3.10.466):
    import derives it, so the form no longer makes the user
    type the same word again in the answer box.
    """
    if not str(question or "").strip():
        return "question"
    # An unlabelled cover still answers by revealing the
    # photo, like the phone form always allowed.
    if not card_form_answer(question, answer) and \
            not parse_occlusions(str(question or "")):
        return "answer"
    return None


def _cloze_answer_word(content: str) -> str:
    """One cloze span's answer word: {{c1::Paris::city}} is
    Paris, not the raw syntax (v3.10.466)."""
    word = re.sub(r"^c\d+\s*::", "", str(content or "").strip(),
                  flags=re.IGNORECASE)
    return word.split("::", 1)[0].strip()


def cloze_form_answer(question: str) -> str:
    """Answer carried by typed {{cloze}} spans, or ""."""
    words = [_cloze_answer_word(content)
             for _s, _e, content in _cloze_spans(str(question or ""))
             if not _is_occlusion_content(content)]
    return "; ".join(word for word in words if word)


def card_form_answer(question: str, answer: str) -> str:
    """The answer a form save stores: the typed answer, else
    the cloze words, else the cover labels — exactly what
    import derives from the same text (v3.10.466)."""
    typed = str(answer or "").strip()
    if typed:
        return typed
    derived = cloze_form_answer(question)
    if derived:
        return derived
    labels = [o["label"] for o in parse_occlusions(str(question or ""))
              if o["label"]]
    return "; ".join(labels)


CARD_FIELD_MAX = 100_000


def card_form_too_long(question: str, answer: str,
                       hint: str = "") -> str | None:
    """Which form field is over the import cap (v3.10.466).

    Pasting a whole article into one box used to save on the
    phone and then fail every later save on storage quota;
    refuse it up front in plain words instead.  Import caps
    fields at the same length, so no real card is refused.
    """
    for name, value in (("question", question),
                        ("answer", answer), ("hint", hint)):
        if len(str(value or "")) > CARD_FIELD_MAX:
            return name
    return None


def extract_card_images(text: str) -> tuple[str, list[str]]:
    """(plain text, image markdown list) for the edit form.

    A photo card's ``![photo](assets/...)`` (or a giant data
    URL) used to sit raw in the desktop edit boxes, where
    deleting a character silently broke the photo
    (v3.10.466).  Editors keep images aside like covers and
    re-attach them on save; an untouched field is restored
    verbatim by the caller, so nothing moves.
    """
    text = str(text or "")
    spans = _image_spans(text)
    if not spans:
        return text, []
    out: list[str] = []
    images: list[str] = []
    pos = 0
    for start, end, _alt, _path in spans:
        out.append(text[pos:start])
        images.append(text[start:end])
        pos = end
    out.append(text[pos:])
    plain = re.sub(r"[ \t]{2,}", " ", "".join(out))
    plain = re.sub(r"\n{3,}", "\n\n", plain)
    return plain.strip(), images


def with_card_images(text: str, images) -> str:
    """Text with kept-aside images re-attached in front."""
    parts = [str(image) for image in images or () if image]
    body = str(text or "").strip()
    if body:
        parts.append(body)
    return "\n".join(parts)


def find_duplicate_question(cards, question: str,
                            exclude=None):
    """First existing card with the same normalized question.

    ``exclude`` is the card being edited (matched by identity
    or source+line) so saving an unchanged card never warns
    about itself (v3.10.390).
    """
    key = normalize_question(str(question or ""))
    if not key:
        return None
    for card in _only_cards(list(cards or [])):
        if exclude is not None and (
                card is exclude or (
                    getattr(card, "source", None)
                    == getattr(exclude, "source", None)
                    and getattr(card, "line", None)
                    == getattr(exclude, "line", None)
                    and getattr(exclude, "line", None))):
            continue
        if _card_norm_question(card) == key:
            return card
    return None


def check_cards(cards: list[Card], issues: list[Issue]) -> list[Issue]:
    seen: dict[str, Card] = {}
    seen_q: dict[str, Card] = {}
    # Junk issues/cards heal (v3.8.1): only real Issue rows and
    # real cards take part; a corrupt caller list must not crash
    # the deck check it was trying to run.
    result = [issue for issue in _as_cards(issues)
              if isinstance(issue, Issue)]
    for card in _only_cards(cards):
        card_id = card.id
        first = seen.get(card_id)
        if first is not None:
            result.append(Issue(
                card.source, card.line, _bilingual(
                    "duplicate card (first seen at "
                    f"{first.source}:{first.line}): "
                    f"{card.question.splitlines()[0][:60]!r}",
                    "這張卡和前面那張完全重複，刪掉一張即可")))
        else:
            seen[card_id] = card
            key = _card_norm_question(card)
            qfirst = seen_q.get(key) if key else None
            if qfirst is not None:
                result.append(Issue(
                    card.source, card.line, _bilingual(
                        "duplicate question (first seen at "
                        f"{qfirst.source}:{qfirst.line}): "
                        f"{card.question.splitlines()[0][:60]!r}",
                        "題目和前面那張重複，保留一張或改一下題目")))
            elif key:
                seen_q[key] = card
    return sorted(result, key=lambda i: (i.source, i.line))


# ---------------------------------------------------------------------------
# Photo cards (Markdown images)
#
# A photo card is an ordinary card whose question (or answer) contains
# a Markdown image, e.g. ``Q: ![photo](assets/cat-20261225-154500.jpg)``.
# Parsing never treats the image specially, so the CLI, SM-2, export
# and checking all keep working; only renderers (the GUI) resolve the
# path — relative to the deck file the card came from — and draw it.
# ---------------------------------------------------------------------------

def extract_images(text: str) -> list[tuple[str, str]]:
    """All ``(alt, path)`` Markdown images in ``text``, in order."""
    return [(alt, path) for _s, _e, alt, path
            in _image_spans(_scalar_text(text))]


def split_image_segments(text: str) -> list[tuple]:
    """Split card text into ``("text", str)`` / ``("image", alt, path)``.

    Renderers walk the segments and draw text and photos interleaved;
    empty text segments are dropped.
    """
    text = _scalar_text(text)
    segments: list[tuple] = []
    pos = 0
    for start, end, alt, path in _image_spans(text):
        if start > pos:
            segments.append(("text", text[pos:start]))
        segments.append(("image", alt, path))
        pos = end
    if pos < len(text):
        segments.append(("text", text[pos:]))
    return segments


def strip_images(text: str) -> str:
    """Card text with Markdown images removed (for typed answers)."""
    text = _scalar_text(text)
    # v3.7.2 perf fast path: most cards carry no image markup.
    if "![" not in text:
        return text
    spans = _image_spans(text)
    if not spans:
        return text
    out: list[str] = []
    pos = 0
    for start, end, _alt, _path in spans:
        out.append(text[pos:start])
        pos = end
    out.append(text[pos:])
    return "".join(out)


def resolve_image_path(source: str, reference: str) -> Path | None:
    """Resolve an image reference against its deck file's folder.

    Returns ``None`` for any scheme reference (``https:``,
    ``data:``, ``file:`` … — never fetched, and a shared deck
    must not point the GUI at arbitrary local files via
    ``file:///etc/…``) and for protocol-relative ``//host/…``.
    Percent-escapes are decoded (``my%20photo%20(1).jpg`` is the
    file ``my photo (1).jpg``), and an ``<angle-bracketed>``
    reference is unwrapped.  A Windows drive path (``C:\\…`` /
    ``C:/…``) is a local path, not a scheme (v3.7.7).
    """
    reference = _scalar_text(reference).strip()
    source = _scalar_text(source)
    if len(reference) >= 2 and reference.startswith("<") \
            and reference.endswith(">"):
        reference = reference[1:-1].strip()
    if not reference:
        return None
    decoded = _url_unquote(reference)
    if re.match(r"^(?:[a-z][a-z0-9+.-]*:)?//", decoded,
                re.IGNORECASE):
        return None
    scheme = re.match(r"^([a-z][a-z0-9+.-]*):", decoded,
                      re.IGNORECASE)
    if scheme and not (len(scheme.group(1)) == 1
                       and decoded[2:3] in ("\\", "/")):
        return None
    if decoded.startswith("\\\\"):
        return None  # UNC network path
    path = Path(decoded)
    base = Path(source).parent if source else Path(".")
    if path.is_absolute():
        try:
            path.resolve().relative_to(base.resolve())
        except (ValueError, OSError):
            return None
        return path
    resolved = (base / path).resolve()
    try:
        resolved.relative_to(base.resolve())
    except (ValueError, OSError):
        return None
    return resolved


def image_warnings(cards: list[Card]) -> list[Issue]:
    """Warnings (never errors) for card images missing on disk.

    ``--check`` prints these but still exits 0 when the deck itself
    is sound: a moved photo should not fail a deck check.
    """
    warnings: list[Issue] = []
    for card in _only_cards(cards):
        for _alt, reference in extract_images(
                card.question + "\n" + card.answer):
            path = resolve_image_path(card.source, reference)
            if path is not None and not path.is_file():
                warnings.append(Issue(
                    card.source, card.line, _bilingual(
                        f"warning: image not found: {reference}",
                        "找不到這張圖片，請確認圖片檔案還在")))
    return warnings


def _tag_items(tags) -> list:
    """Raw tag items from any stored shape (v3.8.2).

    A bare string is one tag, not an iterable of characters:
    ``tags="solo"`` (post-construction mutation, hand-built
    calls) used to write/export/print as ``s``, ``o``, ``l``.
    Non-iterable junk (None/int) is no tags, like Card healing.
    """
    if isinstance(tags, str):
        return [tags] if tags.strip() else []
    if isinstance(tags, (list, tuple, set)):
        return list(tags)
    return []


_WRITE_TAG_SPACE_RE = re.compile(r"[\s,]+")
# Anything _clean_write_tags would change besides case:
# whitespace/commas (become "-"), a leading "#" or "-" (the
# strip("-") ends), or a lone surrogate (scalar heal).
_WRITE_TAG_DIRTY_RE = re.compile(
    r"[\s,\ud800-\udfff]|^[#-]|-$")


def _clean_write_tags(tags) -> list[str]:
    clean = set()
    for tag in _tag_items(tags):
        # Fast path (v3.8.5): an already-clean tag (the deck
        # writer's own output, re-written on every bulk edit /
        # export of 20,000 cards) skips scalar/strip/regex.
        if type(tag) is str and tag and tag.isascii() \
                and tag == tag.lower() \
                and not _WRITE_TAG_DIRTY_RE.search(tag):
            clean.add(tag)
            continue
        # v3.10.472: canonical spelling on write, so a stored
        # look-alike (decomposed accent, zero-width, ＭＡＴＨ)
        # is written as the one tag it looks like.
        tag = _clean_tag_name(_WRITE_TAG_SPACE_RE.sub(
            "-", _scalar_text(tag).strip()))
        if tag:
            clean.add(tag)
    return sorted(clean)


def _field_lines(marker: str, text: str, *,
                 escape_hash: bool = False) -> list[str]:
    """``Marker: first`` + escaped continuation lines.

    Continuation lines that look like deck structure (``Q:`` /
    ``A:`` / ``Tags:`` / ``---`` / ``## ...`` / fences) or blank
    paragraph breaks are backslash-escaped so a written card
    re-parses as exactly the same card (v3.7.2 QA).
    """
    lines = (text or "").splitlines() or [""]
    first = lines[0]
    if escape_hash:
        first = _escape_question_first_line(first)
    if first.strip().startswith(("```", "~~~")):
        if not any(line.strip().startswith(("```", "~~~"))
                   for line in lines[1:]):
            lines = lines + ["```"]
        return [f"{marker} {first}"] + lines[1:]
    return [f"{marker} {first}"] + [
        _escape_deck_line(line) for line in lines[1:]]


def _image_reference_for_write(reference: str) -> str:
    """Markdown image destination that re-parses to ``reference``.

    A plain destination cannot carry whitespace or parentheses
    (``assets/my photo (1).jpg`` used to write a card whose image
    no longer parsed at all), so those references ride in the
    ``<angle-bracketed>`` form; literal ``<``/``>`` inside are
    percent-encoded, which resolve_image_path decodes back.
    Ordinary references stay byte-identical to before (v3.7.7).
    """
    reference = re.sub(r"[\r\n]", "", _scalar_text(reference)).strip()
    if len(reference) >= 2 and reference.startswith("<") \
            and reference.endswith(">"):
        reference = reference[1:-1].strip()
    if not any(char.isspace() or char in "()<>\"'"
               for char in reference):
        return reference
    encoded = reference.replace("<", "%3C").replace(">", "%3E")
    return f"<{encoded}>"


def content_bands(row_dark, max_bands: int = 12) -> list[dict]:
    """Ink bands from per-row dark fractions (mobile parity)."""
    rows = list(row_dark or [])
    if rows and sum(rows) / len(rows) > 0.6:
        rows = [1 - v for v in rows]  # dark background
    bands, start, gap = [], -1, 0
    min_gap = max(4, round(len(rows) * 0.012))
    for y, v in enumerate(rows):
        if v > 0.004:
            if start < 0: start = y
            gap = 0
        elif start >= 0:
            gap += 1
            if gap > min_gap:
                bands.append((start, y - gap)); start, gap = -1, 0
    if start >= 0: bands.append((start, len(rows) - 1))
    min_h = max(6, len(rows) * 0.015)
    return [{"y": a / len(rows) * 100, "h": (b - a) / len(rows) * 100}
            for a, b in bands if b - a >= min_h][:max_bands] if rows else []

def _ocr_line_pair(line: str):
    """Term/meaning split of one OCR line (mobile parity)."""
    m = re.search(r"\{\{([^{}]+)\}\}", line)
    if m:
        return (line[:m.start()] + "____" + line[m.end():],
                m.group(1).strip())
    m = re.match(r"^(.{1,80}?)\s*(?:[:：=]|—|–|\s-\s|\t)\s*(.+)$", line)
    if m and any(c.isalpha() for c in m.group(1)) \
            and not m.group(1).strip().isdigit():
        return m.group(1).strip(), m.group(2).strip()
    m = re.match(r"^(.+?)\s*(?:means|意思是|是|為)\s*(.+)$", line, re.I)
    if m and len(m.group(1)) <= 40:
        return m.group(1).strip(), m.group(2).strip()
    m = re.match(r"^([A-Za-z][A-Za-z'’ .-]{0,60}?)\s+"
                 r"([㐀-鿿].*)$", line)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    m = re.match(r"^([㐀-鿿][㐀-鿿·]{0,20}?)\s+([A-Za-z].*)$", line)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    m = re.match(r"^(.{1,60}?)\s*[（(]([^()（）]+)[)）]\s*$", line)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return None


def ocr_text_cards(lines, typed_q: str = "",
                   typed_a: str = "") -> list[dict]:
    """OCR lines -> text question/answer cards (v3.10.572).

    Mobile ocrTextCards parity: term/meaning lines split,
    a question line pairs with the next line, the rest
    become context cloze from neighbouring lines.  No
    photo is stuffed into these cards.
    """
    def clean(v):
        # v3.10.665: drop zero-width junk, full-width
        # letters/digits OCR leaves become normal ones.
        raw = re.sub(r"[\u200b-\u200d\ufeff]", "",
                     str(v or ""))
        raw = "".join(chr(ord(c) - 0xFEE0)
                      if "Ａ" <= c <= "Ｚ" or "ａ" <= c <= "ｚ"
                      or "０" <= c <= "９" else c
                      for c in raw)
        # v3.10.661: join CJK chars OCR split with spaces.
        s = re.sub(r"([㐀-鿿]) (?=[㐀-鿿])", r"\1",
                   " ".join(raw.split()))
        # v3.10.662: drop spaces OCR leaves by CJK punctuation.
        s = re.sub(r" ([，。！？；：、）】」』])", r"\1", s)
        s = re.sub(r"([（【「『]) ", r"\1", s)
        return re.sub(r"([，。！？；：、）】」』]) (?=[㐀-鿿])",
                      r"\1", s)[:1000]
    rows, seen = [], set()
    for raw in lines or []:
        line = clean(re.sub(r"^\s*(?:[-*•·]|\d+[.)、])\s*", "",
                            str(raw or "")))
        if line and line not in seen:
            seen.add(line); rows.append(line)
    cards, card_seen = [], set()

    def push(q, a):
        q, a = clean(q), clean(a)
        if q and a and q != a and (q, a) not in card_seen:
            card_seen.add((q, a))
            cards.append({"q": q, "a": a, "hint": "",
                          "tags": [], "cloze": False})
    pending = ""
    i = 0
    while i < len(rows) and len(cards) < 20:
        line = rows[i]
        qm = re.match(r"^(?:Q|問|題目)\s*[:：]\s*(.+)$", line, re.I)
        am = re.match(r"^(?:A|答|答案|意思)\s*[:：]\s*(.+)$", line, re.I)
        if qm:
            pending = qm.group(1); i += 1; continue
        if am and pending:
            push(pending, am.group(1)); pending = ""; i += 1; continue
        if pending:
            push(pending, line); pending = ""; i += 1; continue
        pair = _ocr_line_pair(line)
        if pair:
            push(*pair); i += 1; continue
        nxt = rows[i + 1] if i + 1 < len(rows) else None
        next_loose = nxt and not _ocr_line_pair(nxt) and not re.match(
            r"^(?:Q|A|問|答|題目|答案|意思)\s*[:：]", nxt, re.I)
        short = len(line) <= 32 and len(line.split()) <= 4
        cjk = lambda t: any("㐀" <= c <= "鿿" for c in t)
        if next_loose and (line.endswith(("?", "？")) or (
                short and (cjk(nxt) != cjk(line)
                           or len(nxt) > len(line) + 8))):
            push(line, nxt); i += 2; continue
        ctx = "\n".join(x for x in (
            rows[i - 1] if i else "", "____",
            rows[i + 1] if i + 1 < len(rows) else "") if x)
        if ctx != "____":
            push(ctx, line)
        else:
            words = re.findall(r"[A-Za-z]{4,}", line)
            if words:
                word = max(words, key=len)
                push(line.replace(word, "____", 1), word)
            else:
                push("____", line)
        i += 1
    if pending and len(cards) < 20:
        push("____", pending)
    q0, a0 = clean(typed_q), clean(typed_a)
    if cards and q0:
        cards[0]["q"] = q0 if cards[0]["q"] == "____" \
            else (q0 + "\n" + cards[0]["q"])[:1000]
    if cards and a0:
        cards[0]["a"] = a0
    return cards[:20]



def local_preview_needs_check(cards) -> bool:
    """v3.10.644: plain confidence check for on-device OCR
    preview.  No engine score exists, so flag placeholder,
    very short, or mostly-symbol sides for a human check
    instead of inventing a percentage."""
    for card in cards or []:
        for side in (card.get("q") or "", card.get("a") or ""):
            value = str(side).strip()
            if not value or value == "____":
                return True
            letters = sum(ch.isalnum() for ch in value)
            if letters < 2 or letters / len(value) < 0.4:
                return True
    return False

def format_photo_card(image_reference: str, question: str, answer: str,
                      tags: list[str] | None = None,
                      alt: str = "photo",
                      placement: str = "question",
                      hint: str = "") -> str:
    """Markdown block for one image card, in the plain Q:/A: format.

    ``placement="question"`` (default) puts the image in the question
    with optional question text under it; ``placement="answer"``
    puts it in the answer with optional answer text under it, so the
    question text carries the prompt.
    """
    if placement not in ("question", "answer"):
        raise ValueError(_bilingual(
            f"unknown image placement: {placement!r}",
            "圖片位置不正確，只能放在題目或答案"))
    question = _scalar_text(question).strip()
    answer = _scalar_text(answer).strip()
    alt = re.sub(r"[\]\r\n]", " ", _scalar_text(alt) or "photo")
    reference = _image_reference_for_write(image_reference)
    image = f"![{alt}]({reference})"
    if placement == "question":
        lines = [f"Q: {image}"]
        if question:
            lines.extend(_escape_deck_line(line)
                         for line in question.splitlines())
        lines.extend(_field_lines("A:", answer))
    else:
        lines = _field_lines("Q:", question, escape_hash=True)
        lines.append(f"A: {image}")
        if answer:
            lines.extend(_escape_deck_line(line)
                         for line in answer.splitlines())
    hint = _hint_text(hint).strip()
    if hint:
        lines.extend(_field_lines("Hint:", hint))
    clean_tags = _clean_write_tags(tags)
    if clean_tags:
        lines.append("Tags: " + " ".join(clean_tags))
    return "\n".join(lines) + "\n"


def format_text_card(question: str, answer: str,
                     tags: list[str] | None = None,
                     hint: str = "") -> str:
    """Markdown block for one plain text card (GUI 新增文字卡).

    Multi-line questions/answers keep their line breaks; both fields
    are required so a half-empty card never lands in the deck.
    Marker-like continuation lines are escaped (see _field_lines).
    """
    question = _scalar_text(question).strip()
    answer = _scalar_text(answer).strip()
    if not question:
        raise ValueError(_bilingual(
            "question is required", "題目不能是空的"))
    if not answer:
        raise ValueError(_bilingual(
            "answer is required", "答案不能是空的"))
    lines = _field_lines("Q:", question, escape_hash=True)
    lines.extend(_field_lines("A:", answer))
    hint = _hint_text(hint).strip()
    if hint:
        lines.extend(_field_lines("Hint:", hint))
    clean_tags = _clean_write_tags(tags)
    if clean_tags:
        lines.append("Tags: " + " ".join(clean_tags))
    return "\n".join(lines) + "\n"


MAX_SAFE_COUNT = 1_000_000_000  # counts clamp here (v3.7.2 QA)


def _safe_int(value) -> int:
    """int() that heals junk (None/str/NaN/inf) to 0 — v3.6.0.

    Corrupt stats files / hand-edited backups must never crash a
    dashboard; every numeric read of stored data goes through here
    (or _safe_float).  Values clamp to +-MAX_SAFE_COUNT so a
    corrupt huge count (10**400 in a hand-edited daily map) can
    never OverflowError a later float division / percent.
    """
    if type(value) is int:  # the overwhelmingly common case
        if value > MAX_SAFE_COUNT:
            return MAX_SAFE_COUNT
        if value < -MAX_SAFE_COUNT:
            return -MAX_SAFE_COUNT
        return value
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return max(-MAX_SAFE_COUNT, min(MAX_SAFE_COUNT, number))


def _clean_count(value, default: int, lo: int = 0,
                 hi: int = MAX_SAFE_COUNT) -> int:
    """A count parameter healed like clean_test_count (v3.8.0).

    Mode knobs (Match pairs, Learn target, Blocks lives, queue
    limits, preview limits) used to crash on junk from a corrupt
    settings value (``"junk"`` / None / NaN / 2.5) while the
    sibling knobs (test count, sprint seconds, exam minutes,
    MC options) already healed to their default.  Bool is junk,
    not 1; floats truncate; the result clamps to [lo, hi].

    v3.10.594: one plain integer spelling on both ends
    (_plain_int_value, like the test count in v3.10.579).
    int() here read "٣" / "1_0" as 3 / 10 while the phone
    knobs read junk as an empty Learn queue, a NaN target
    and 1 pair, and "＋３" was junk here beside the 3 it
    plainly says.  Mobile cleanCount mirrors this."""
    number = _plain_int_value(value, MAX_SAFE_COUNT, r"(?!)")
    if number is None:
        return default
    return max(lo, min(hi, number))


def _clean_bool(value) -> bool:
    """Stored boolean heal: the string "false" is not True.

    v3.10.490: look-alike spellings are the same boolean —
    full-width "ｔｒｕｅ" / "１" (an IME left in full-width
    mode, like the goal/plan numbers) and a zero-width
    character copied from a web page used to heal to False,
    silently un-starring a card whose star was written that
    way.  Mobile cleanBool mirrors this."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value == value and value not in (0, float("inf"),
                                                float("-inf"))
    if isinstance(value, str):
        text = "".join(
            chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
            else str(unicodedata.digit(ch))
            if unicodedata.category(ch) == "Nd" else ch
            for ch in value
            if ch not in "\u200b\u200c\u200d\ufeff")
        return text.strip().lower() in (
            "true", "1", "yes", "y", "on")
    return False


# v3.10.490: the star under a look-alike key is the same
# star.  A hand-edited backup (or another app's export)
# writing favourite/starred/star — or Favorite, or the
# full-width key — used to keep the flag as an unknown
# extra field while every starred surface read only
# "favorite", so the card showed unstarred and sat out
# starred practice; un-starring then deleted only
# "favorite" and the alias resurrected the star on the
# next clean.  Any spelling counts (OR, like the merge
# flags), cleaning canonicalises to favorite: True-or-
# absent, and set_favorite removes every spelling.
# v3.10.521: the star written the way it reads is the
# same star — 收藏 (the word on the button), favorited,
# and is_favorite / isFavorite used to sit as unknown
# extras beside favorite/starred/star, so the card (or
# deck) showed unstarred; a star value written "★" or
# 收藏 healed to False the same way.  "☆" / 未收藏 stay
# unstarred.  Mobile recordFavorite mirrors this.
_FAVORITE_KEYS = frozenset(
    ("favorite", "favourite", "starred", "star",
     "favorited", "favourited", "isfavorite",
     "isfavourite", "收藏"))


def _is_favorite_key(key) -> bool:
    if type(key) is not str:
        return False
    if key in _FAVORITE_KEYS:
        return True
    # v3.10.562 perf: a plain ASCII word folds only by
    # lower-casing ("interval" was rebuilt character by
    # character on every whole-deck sweep).
    if key.isascii() and key.isalpha():
        return key.lower() in _FAVORITE_KEYS
    # v3.10.500 perf: this runs over every key of every
    # stats record in aggregate scans (20,000 records,
    # ~188ms a scan).  Folding only strips, drops
    # zero-width and folds full-width/lowercase, so a key
    # starting with an ASCII letter other than f/s can
    # never fold to favorite/star.  Mirrors mobile.
    if key and key[0].isascii() and key[0].isalpha() \
            and key[0] not in "fFsSiI":
        return False
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in key.strip()
        if ch not in "\u200b\u200c\u200d\ufeff")
    return "".join(text.lower().split()).replace(
        "_", "").replace("-", "") in _FAVORITE_KEYS


_STAR_VALUES = frozenset(
    ("★", "收藏", "starred", "favorite", "favourite",
     "favorited", "favourited"))


def _star_value(value) -> bool:
    """A star flag value, any spelling (v3.10.521)."""
    if _clean_bool(value):
        return True
    if not isinstance(value, str):
        return False
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in value
        if ch not in "\u200b\u200c\u200d\ufeff")
    return text.strip().lower() in _STAR_VALUES


def _record_favorite(rec) -> bool:
    """The star on a stats record / deck, any spelling."""
    if not isinstance(rec, dict):
        return False
    # v3.10.562 perf: canonical progress fields are never
    # star spellings; skip them without a fold.  Exact and
    # look-alike star keys still take the full check.
    return any(_star_value(value) for key, value in rec.items()
               if key not in _RECORD_KEY_SET
               and _is_favorite_key(key))


def _pop_favorite_keys(rec: dict) -> None:
    for key in [k for k in rec if _is_favorite_key(k)]:
        rec.pop(key, None)


# v3.10.491: the hint under a look-alike key is the same
# hint.  Question/answer already read their long spellings
# (question/answer beside q/a) in share packs and backups,
# but the hint read only "hint" — a hand-edited backup or
# another app's export writing 提示 / Hint / example /
# sentence / 例句 (the spellings the CSV header importer
# already maps to hint) or the full-width key lost the
# hint silently on restore/import.  The canonical key
# wins when it carries text; a blank canonical hint falls
# through to the first alias that does.  Mobile cardHint
# mirrors this.
_HINT_KEYS = ("hint", "提示", "example", "sentence", "例句")


def _is_hint_key(key) -> str | None:
    """The canonical hint key ``key`` spells, or None."""
    if type(key) is not str:
        return None
    if key in _HINT_KEYS:
        return key
    # v3.10.562 perf: plain ASCII word, see _is_favorite_key.
    if key.isascii() and key.isalpha():
        lowered = key.lower()
        return lowered if lowered in _HINT_KEYS else None
    # v3.10.500 perf: first-letter prefilter like
    # _is_favorite_key — only h/e/s (hint/example/
    # sentence) or a non-ASCII first character can fold
    # to a hint key.  Mirrors mobile isHintKey.
    if key and key[0].isascii() and key[0].isalpha() \
            and key[0] not in "hHeEsS":
        return None
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in key.strip()
        if ch not in "\u200b\u200c\u200d\ufeff")
    text = text.lower()
    return text if text in _HINT_KEYS else None


def _hint_text(value, _depth: int = 0) -> str:
    """A stored hint value as text, any shape (v3.10.522).

    Only a plain string was read, so a hand-edited backup
    or another app's export carrying the hint as lines
    (["think red", "it grows on a tree"]) or as
    {"text": "..."} restored with the hint silently gone
    — tags already read every shape (v3.10.520).  Lines
    join with newlines; a named dict reads its text/hint/
    example/sentence/提示/例句 field.  Junk stays junk.
    Mobile hintText mirrors this."""
    if _depth > 4:
        return ""
    if isinstance(value, (list, tuple)):
        lines = [_hint_text(item, _depth + 1)
                 for item in value]
        return "\n".join(line for line in lines
                          if line.strip())
    if isinstance(value, dict):
        for key, item in value.items():
            if _is_hint_key(key) or (
                    type(key) is str and key.strip().lower()
                    in ("text", "value", "content")):
                text = _hint_text(item, _depth + 1)
                if text.strip():
                    return text
        return ""
    return _scalar_text(value)


def _card_hint(rec) -> str:
    """The hint on a stored card dict, any spelling."""
    if not isinstance(rec, dict):
        return ""
    found: dict[str, str] = {}
    for key, value in rec.items():
        canon = _is_hint_key(key)
        if canon is None or canon in found:
            continue
        text = _hint_text(value)
        if text.strip():
            found[canon] = text
    for canon in _HINT_KEYS:
        if canon in found:
            return found[canon]
    return ""


# v3.10.537: the question/answer written the way the
# edit form reads is the same side.  Only q/question and
# a/answer were read, so a hand-edited backup or another
# app's export carrying 題目/答案 (the words on the form),
# 問題, or front/back / 正面/背面 (the deck markers)
# restored with the whole card gone, and a side stored
# as lines (["line1", "line2"]) or {"text": ...} — the
# shapes hint/tags already read — dropped the same way.
# A blank or junk canonical side falls through to a
# usable twin; junk still counts as junk.  Mobile
# cardQuestion / cardAnswer mirror this.
_QUESTION_KEYS = ("q", "question", "front",
                  "題目", "問題", "正面")
_ANSWER_KEYS = ("a", "answer", "back", "答案", "背面")


def _side_text(value, keys, _depth: int = 0) -> str:
    """A stored question/answer value as text, any shape."""
    if _depth > 4:
        return ""
    if isinstance(value, (list, tuple)):
        lines = [_side_text(item, keys, _depth + 1)
                 for item in value]
        return "\n".join(line for line in lines
                          if line.strip())
    if isinstance(value, dict):
        wanted = {_backup_fold(key) for key in keys}
        for key, item in value.items():
            if type(key) is str and (
                    _backup_fold(key) in wanted or
                    key.strip().lower()
                    in ("text", "value", "content")):
                text = _side_text(item, keys, _depth + 1)
                if text.strip():
                    return text
        return ""
    return _scalar_text(value)


def _card_side(rec, keys) -> str:
    if not isinstance(rec, dict):
        return ""
    _found, value = _backup_field(
        rec, keys,
        lambda v: bool(_side_text(v, keys).strip()))
    return _side_text(value, keys)


def _card_question(rec) -> str:
    return _card_side(rec, _QUESTION_KEYS)


def _card_answer(rec) -> str:
    return _card_side(rec, _ANSWER_KEYS)


# v3.10.538: the deck written the way the deck form
# reads is the same deck.  Only name/cards/id were
# read, so a hand-edited backup or another app's
# export carrying 牌組名稱 / 卡片 (the words on the
# form), title / items, or deck_id restored with the
# whole deck gone (backup) or as an empty deck called
# "Deck" (phone), a name stored as lines or
# {text: ...} healed to "Deck", and cards stored as
# a {key: card} map or one bare card object dropped
# the same way.  A blank or junk canonical field
# falls through to a usable twin; junk still counts
# as junk.  Mobile cleanDeck / parseSharePack mirror
# this.
_DECK_NAME_KEYS = ("name", "title", "deck_name",
                   "牌組名稱", "牌組名", "名稱", "名字")
_DECK_CARDS_KEYS = ("cards", "items", "notes",
                    "卡片", "字卡")
_DECK_ID_KEYS = ("id", "deck_id", "編號")


def _deck_name(rec) -> str:
    if not isinstance(rec, dict):
        return ""
    _found, value = _backup_field(
        rec, _DECK_NAME_KEYS,
        lambda v: bool(_side_text(
            v, _DECK_NAME_KEYS).strip()))
    return _single_line(
        _side_text(value, _DECK_NAME_KEYS))


def _deck_cards_list(value):
    """Stored deck cards as a list, or None for junk."""
    if isinstance(value, (list, tuple)):
        return list(value)
    if isinstance(value, dict):
        if _card_question(value).strip() \
                or _card_answer(value).strip():
            return [value]
        return [item for item in value.values()
                if isinstance(item, (dict, Card))]
    return None


def _deck_cards(rec):
    if not isinstance(rec, dict):
        return None
    _found, value = _backup_field(
        rec, _DECK_CARDS_KEYS,
        lambda v: _deck_cards_list(v) is not None)
    return _deck_cards_list(value)


def _deck_id(rec) -> str:
    if not isinstance(rec, dict):
        return ""
    _found, value = _backup_field(
        rec, _DECK_ID_KEYS,
        lambda v: bool(_scalar_text(v).strip()))
    return _scalar_text(value).strip()


def _recent_entry(item) -> int | None:
    """One recent_results entry as 1/0, or None for junk.

    v3.10.470: string spellings heal like every other stored
    field — counters read "3" via _safe_int and boolean
    settings read "false"/"off" via _clean_bool, but a
    hand-edited backup's recent_results ["0"] was dropped
    wholesale, so a just-missed card silently left the
    mistake book (legacy counters then decided instead).
    Integer strings ("0"/"1", full-width digits, "+1") and
    true/false words heal; anything else stays junk.
    v3.10.517: the words and marks the book itself shows
    heal too — "wrong"/"correct", "✗"/"✓", "錯"/"對",
    full-width "ｆａｌｓｅ" and "1.0" were dropped, so a
    hand-edited window written the way it reads silently
    emptied and the card left the book (or legacy counters
    decided instead).  Mobile recentEntry mirrors this."""
    if isinstance(item, bool):
        return 1 if item else 0
    if isinstance(item, (int, float)):
        if item != item or abs(item) == float("inf"):
            return None
        return 1 if item else 0
    if isinstance(item, str):
        text = "".join(
            chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
            else str(unicodedata.digit(ch))
            if unicodedata.category(ch) == "Nd" else ch
            for ch in item
            if ch not in "\u200b\u200c\u200d\ufeff"
        ).strip().lower()
        if text in ("true", "yes", "y", "on", "correct",
                    "right", "pass", "passed", "✓", "✔",
                    "對", "答對", "正確"):
            return 1
        if text in ("false", "no", "n", "off", "wrong",
                    "missed", "miss", "fail", "failed",
                    "✗", "✘", "×", "錯", "答錯", "錯誤"):
            return 0
        try:
            return 1 if int(text) else 0
        except ValueError:
            pass
        try:
            value = float(text)
        except ValueError:
            return None
        if value != value or abs(value) == float("inf"):
            return None
        return 1 if value else 0
    return None


def _recent_entries(value) -> list[int]:
    """A recent_results value as a clean 0/1 window.

    v3.10.517: the window written as one string — "0,1,0",
    "0 1 0", "010", "✗✓✗" (how a person hand-edits it, or
    another app exports it) — was not a list, so it dropped
    wholesale and the card left the mistake book.  Tokens
    split on separators; a separator-free run of marks
    reads one mark at a time.  Mobile recentEntries
    mirrors this."""
    if isinstance(value, (list, tuple)):
        return [entry for entry in
                (_recent_entry(item) for item in value)
                if entry is not None][-RECENT_RESULTS_MAX:]
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []
        tokens = [tok for tok in
                  re.split(r"[,;|/\s]+", text) if tok]
        if len(tokens) == 1 and len(tokens[0]) > 1 and all(
                _recent_entry(ch) is not None
                for ch in tokens[0]):
            tokens = list(tokens[0])
        return [entry for entry in
                (_recent_entry(tok) for tok in tokens)
                if entry is not None][-RECENT_RESULTS_MAX:]
    return []


def _is_suspended(rec) -> bool:
    """Suspended = will not appear (v3.10.384): excluded from
    every practice scope, due/forecast count and plan pool,
    like mobile filterCards since v3.10.58.  Lifetime totals
    and the card browser still see the card."""
    if not isinstance(rec, dict):
        return False
    if _clean_bool(rec.get("suspended")):
        return True
    # v3.10.607 perf: a record carrying only canonical
    # fields has no look-alike flag to find; the subset
    # test is one C-level pass instead of a Python scan
    # of every key on every whole-deck sweep.
    if rec.keys() <= _RECORD_KEY_SET:
        return False
    # v3.10.517: suspended under a look-alike key
    # (Suspended / full-width) is the same flag — cleaning
    # canonicalises it (OR), but raw sweeps read only the
    # exact key, so the card stayed in the mistake book
    # and every other scope.  First-letter prefilter keeps
    # whole-deck sweeps cheap (v3.10.500).
    for key, value in rec.items():
        # v3.10.562 perf: a canonical field other than
        # "suspended" itself cannot alias to it.
        if key in _RECORD_KEY_SET or type(key) is not str:
            continue
        head = key.strip()[:1]
        if head in ("s", "S", "ｓ", "Ｓ") and \
                _canonical_record_key(key) == "suspended" \
                and _clean_bool(value):
            return True
    return False


def _scalar_text(value, default: str = "") -> str:
    """A stored scalar as text; containers/huge numbers heal."""
    if isinstance(value, str):
        return _heal_surrogates(value)
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return str(max(-MAX_SAFE_COUNT,
                       min(MAX_SAFE_COUNT, value)))
    if isinstance(value, float) and value == value \
            and value not in (float("inf"), float("-inf")):
        return str(value)
    return default


def _heal_json_value(value, depth: int = 0):
    """JSON-safe healed copy: depth-capped, huge ints clamped,
    non-finite floats and junk objects dropped to safe values.
    Deeply nested corrupt data heals instead of RecursionError
    in deepcopy / json.dumps downstream."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        return _heal_surrogates(value)
    if isinstance(value, int):
        return max(-9_999_999_999_999,
                   min(9_999_999_999_999, value))
    if isinstance(value, float):
        return value if value == value and value not in (
            float("inf"), float("-inf")) else 0.0
    if depth >= 20:
        return None
    if isinstance(value, dict):
        # Iterate, do not list() the whole mapping first: a
        # 20,000-record stats map paid a full items copy (and
        # _scalar_text twice per key) on every load/save heal
        # (v3.8.5).  The 10,000-entry cap is unchanged.
        healed: dict = {}
        for index, (key, item) in enumerate(value.items()):
            if index >= 10000:
                break
            key_text = _scalar_text(key)
            if key_text:
                healed[key_text[:512]] = _heal_json_value(
                    item, depth + 1)
        return healed
    if isinstance(value, (list, tuple)):
        return [_heal_json_value(v, depth + 1)
                for v in value[:10000]]
    return _scalar_text(value)


def _json_parse_int(text: str) -> int:
    """json parse_int that clamps absurd digit counts instead of
    raising ValueError past the int-max-str-digits limit."""
    digits = text.lstrip("-").lstrip("0") or "0"
    if len(digits) > 13:
        # 13 digits covers ms timestamps (suspendedUntil);
        # beyond that is absurd and clamps (v3.10.384).
        return -9_999_999_999_999 if text.startswith("-") \
            else 9_999_999_999_999
    return int(text)


def _loads_json_healed(data):
    """json.loads with big-int clamping; raises ValueError /
    RecursionError / TypeError for the caller to heal."""
    return json.loads(data, parse_int=_json_parse_int)


def _safe_float(value, default: float = 0.0) -> float:
    if type(value) is float:
        return value if value == value and value not in (
            float("inf"), float("-inf")) else default
    try:
        out = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return out if out == out and out not in (float("inf"),
                                              float("-inf")) \
        else default


def _as_rec(rec) -> dict:
    """A stats record as a dict; junk records read as empty."""
    return rec if isinstance(rec, dict) else {}


# v3.10.513: progress under a look-alike field is the same
# progress.  Only exact spellings were read, so a hand-edited
# backup / stats file (or one written with the IME left in
# full-width mode) carrying Right/Wrong/Reps/Due — or camelCase
# recentResults/lastReviewed — cleaned "successfully" with the
# counters kept as unknown extras: Learn read a mastered card
# as unseen and due, queued it first, and grading then started
# its counters again from zero beside the stale alias.  The
# stats key itself had the same hole (an upper-case or
# full-width card id never matched the card).  Known record
# fields canonicalise on clean (counts keep the stronger
# spelling, like twin daily counts; other fields keep the
# canonical spelling when it carries a usable value), twins
# are dropped so they cannot resurrect, unknown fields survive,
# and a 16-hex stats key folds to the id the card actually has.
# Mobile cleanRecord/cleanStats mirror this.
_RECORD_KEYS = (
    "right", "wrong", "reps", "interval", "ease", "due",
    "last_reviewed", "last", "last_wrong", "lapse_day",
    "recent_results", "fsrs_log", "fsrs_stability",
    "fsrs_difficulty", "question", "answer", "suspended",
    "suspendedUntil")
_RECORD_KEY_SET = frozenset(_RECORD_KEYS)


def _record_fold(key) -> str:
    if type(key) is not str:
        return ""
    # v3.10.562 perf: already-folded keys (the common
    # stored spelling) are themselves; rebuilding them
    # character by character dominated whole-deck sweeps
    # through _canonical_stats_key / _canonical_record_key.
    if key.isascii() and key.isalnum() and key.islower():
        return key
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in key.strip()
        if ch not in "\u200b\u200c\u200d\ufeff")
    return "".join(ch for ch in text.casefold()
                   if ch not in " \t\r\n_-")


_RECORD_KEY_BY_FOLD = {_record_fold(name): name
                       for name in _RECORD_KEYS}
# v3.10.602: a progress record naming its card the way a
# card itself is written (q/a, front/back, 題目/答案) is
# the same face — only question/answer re-keyed on
# restore, so progress under q/a stayed under its old key
# beside the card it plainly names, split in two.
for _alias in _QUESTION_KEYS:
    _RECORD_KEY_BY_FOLD.setdefault(
        _record_fold(_alias), "question")
for _alias in _ANSWER_KEYS:
    _RECORD_KEY_BY_FOLD.setdefault(
        _record_fold(_alias), "answer")


def _canonical_record_key(key) -> str | None:
    if type(key) is not str:
        return None
    if key in _RECORD_KEY_SET:
        return key
    return _RECORD_KEY_BY_FOLD.get(_record_fold(key))


def _alias_key_maybe(key, initials: str) -> bool:
    """Could ``key`` fold to a field starting with one of
    ``initials``?  (v3.10.592 perf)

    A zero counter (wrong=0 on a card never missed) and a
    missing day used to fold every unknown field name on
    every whole-deck sweep — "favorite" was rebuilt
    character by character although no fold of it can
    spell right/wrong/reps/due/last.  Folding only strips,
    drops zero-width/space/_/- and folds full-width/case,
    so a key starting with a plain ASCII letter other
    than the wanted initial can never alias to it (the
    _is_favorite_key prefilter, v3.10.500).  Anything else
    — padded, full-width, zero-width, non-ASCII — takes
    the full fold, so look-alike spellings read exactly
    as before.  Mobile aliasKeyMaybe mirrors this."""
    if type(key) is not str or not key:
        return False
    head = key[0]
    if head.isascii() and head.isalpha():
        return head.lower() in initials
    return True


def _record_count(rec: dict, name: str) -> int:
    """One counter, any spelling; exact positive wins fast,
    otherwise the stronger look-alike spelling counts."""
    exact = rec.get(name, 0)
    value = (exact if type(exact) is int
             and 0 <= exact <= MAX_SAFE_COUNT
             else max(0, _safe_int(exact)))
    if value:
        return value
    for key, raw in rec.items():
        # v3.10.562 perf: canonical fields cannot alias to
        # another counter; only look-alike keys need folding.
        # v3.10.592 perf: and only ones that can start the
        # counter's name (a zero wrong folded "favorite"
        # on every sweep).
        if key not in _RECORD_KEY_SET \
                and _alias_key_maybe(key, name[:1]) \
                and _canonical_record_key(key) == name:
            value = max(value, _safe_int(raw))
    return max(0, value)


def _canonical_stats_key(key) -> str:
    """A stats-map key folded to the card id it spells.

    Card ids are 16 lower-case hex; the same id written
    upper-case, full-width, padded or with a zero-width
    character glued in is the same card.  Anything that does
    not fold to that shape keeps its exact spelling."""
    # v3.10.562 perf: the stored id already in canonical
    # shape is itself -- _alias_stats_index asks this of
    # every stats key on every dashboard/forecast/Learn
    # sweep (10,000 ids, ~43ms a sweep before).
    if type(key) is str and _CARD_ID_RE.match(key):
        return key
    text = key if type(key) is str and (
        key.isascii() or not _SURROGATE_RE.search(key)) \
        else _scalar_text(key)
    folded = _record_fold(text)
    if _CARD_ID_RE.match(folded):
        return folded
    return text


def _alias_stats_index(stats: dict) -> dict | None:
    """Look-alike stats keys indexed by the card id they spell.

    v3.10.528: Learn indexed these spellings since v3.10.513,
    but the badge and dashboard sweeps read only the exact
    key, so progress stored under an upper-case / full-width
    card id ranked as mastered in Learn yet counted zero
    answers and zero mastered on the stats page beside it.
    Only built when a look-alike key exists; the exact
    spelling still wins at lookup."""
    alias = None
    for key in stats:
        folded = _canonical_stats_key(key)
        if folded != key:
            if alias is None:
                alias = {}
            alias.setdefault(folded, stats[key])
    return alias


# v3.10.592 perf: "no index passed" vs "index passed and
# there are no look-alike keys" (None) — a caller sweeping
# the deck twice (statistics page: dashboard + forecast)
# builds the alias index once and hands it to both.
_ALIAS_UNSET = object()


def _stats_record(stats: dict, alias: dict | None, card_id: str):
    rec = stats.get(card_id)
    if rec is None and alias is not None:
        rec = alias.get(card_id)
    return rec


def _record_day(rec, *names):
    """A stored day under any look-alike spelling (v3.10.530).

    The forecast bars read only the exact "due" key and the
    reviewed count only "last_reviewed", so progress stored
    as Due / LastReviewed / last counted as due and answered
    beside the chart yet the bars stayed empty and the card
    read as new.  Exact spelling wins when usable, then the
    first usable alias, like _canonicalize_record."""
    if not isinstance(rec, dict):
        return None
    for name in names:
        parsed = _parse_day(rec.get(name))
        if parsed is not None:
            return parsed
    initials = "".join(name[:1] for name in names)
    for key, value in rec.items():
        if key not in _RECORD_KEY_SET and \
                _alias_key_maybe(key, initials) and \
                _canonical_record_key(key) in names:
            parsed = _parse_day(value)
            if parsed is not None:
                return parsed
    return None


def _record_counts(rec: dict) -> tuple[int, int, int]:
    """(right, wrong, reps) clamped >= 0, read once (v3.8.5).

    Whole-deck sweeps read these three counters per card;
    the common clean-int case skips _safe_int's call and
    max()'s, junk shapes heal exactly as _safe_int did."""
    return (_record_count(rec, "right"),
            _record_count(rec, "wrong"),
            _record_count(rec, "reps"))


def _raw_counts(rec: dict) -> tuple[int, int]:
    """(right, wrong) as _safe_int reads them (sign kept,
    magnitude clamped) for leech/report raw-counter rules."""
    def raw(name):
        exact = rec.get(name, 0)
        value = (exact if type(exact) is int
                 and -MAX_SAFE_COUNT <= exact <= MAX_SAFE_COUNT
                 else _safe_int(exact))
        if value:
            return value
        for key, item in rec.items():
            if key not in _RECORD_KEY_SET \
                    and _alias_key_maybe(key, name[:1]) \
                    and _canonical_record_key(key) == name:
                value = _safe_int(item)
                if value:
                    return value
        return value
    return raw("right"), raw("wrong")


def _as_stats(stats) -> dict:
    """A stats map as a dict; None/junk reads as no progress.

    ``_as_stats(stats)`` healed None but a truthy junk value (a corrupt
    settings blob, a list) crashed every dashboard/queue read
    with ``'str' object has no attribute 'get'`` (v3.8.0)."""
    return stats if isinstance(stats, dict) else {}


def _as_cards(cards) -> list:
    """A card sequence as a list; None/junk reads as empty deck."""
    if isinstance(cards, (str, bytes, bytearray, dict)):
        return []
    try:
        return list(cards or [])
    except TypeError:
        return []


def _only_cards(cards) -> list[Card]:
    """Real cards only (v3.8.1 residual boundary scan).

    ``_as_cards`` heals the container but kept junk *items*
    (``"junk"`` / None / dicts from a corrupt caller list), and
    every queue/summary/export then crashed on ``card.id`` /
    ``card.question``.  Entry points that read card fields go
    through here; junk items sit out, real cards keep order.
    (``_as_cards`` stays for non-card sequences, e.g. test
    items.)"""
    return [card for card in _as_cards(cards)
            if isinstance(card, Card)]


# id(record) -> (snapshot, cleaned template) for the fast
# path below.  save_stats re-cleans the same 20,000 record
# objects on every grade although only one changed; a
# C-level dict equality check against the snapshot proves
# a record is unchanged far cheaper than re-validating
# every field in Python.  Only fast-path records (scalar
# fields + recent_results) are cached, with snapshot and
# template copies independent of both the caller's record
# and the returned dict, so mutation on either side is
# either detected by the equality check or cannot leak.
_CLEAN_RECORD_CACHE: dict[int, tuple[dict, dict]] = {}
_RECORD_FIELD_KIND = {
    "right": 1, "wrong": 1, "reps": 1, "interval": 1,
    "ease": 2, "recent_results": 3,
    "due": 4, "last_reviewed": 4,
    "last": 5, "last_wrong": 5, "question": 5, "answer": 5,
    "fsrs_log": 6, "fsrs_stability": 7, "fsrs_difficulty": 7,
    "suspendedUntil": 8,
}


def _canonicalize_record(rec: dict) -> dict:
    """Known progress fields under their canonical spelling.

    Counts keep the stronger spelling (a stale canonical 0
    must not hide Right: 20); ease/FSRS numbers and dates/text
    keep the canonical spelling when it carries a usable
    value, else the first usable alias; result/log lists keep
    the longest; suspended is OR like the star.  Twins drop,
    unknown fields survive for forward compatibility."""
    grouped: dict[str, list] = {}
    out: dict = {}
    for key, value in rec.items():
        canon = _canonical_record_key(key)
        if canon is None:
            out[key] = value
        else:
            grouped.setdefault(canon, []).append((key, value))
    for canon, items in grouped.items():
        exact = [v for k, v in items if k == canon]
        aliases = [v for k, v in items if k != canon]
        if canon in ("right", "wrong", "reps", "interval"):
            out[canon] = max(
                [0] + [_safe_int(v) for _k, v in items])
        elif canon in ("ease", "fsrs_stability",
                       "fsrs_difficulty"):
            chosen = None
            for value in exact + aliases:
                if _safe_float(value, 0.0) > 0:
                    chosen = value
                    break
            out[canon] = chosen if chosen is not None else (
                exact[0] if exact else aliases[0])
        elif canon == "recent_results":
            # v3.10.517: a window written as one string
            # ("0,1,0") competes by parsed length, so a
            # stale short alias list cannot hide it.
            cands = [v for _k, v in items
                     if isinstance(v, (list, str))]
            out[canon] = (
                max(cands, key=lambda v: len(
                    _recent_entries(v))) if cands else
                exact[0] if exact else aliases[0])
        elif canon == "fsrs_log":
            lists = [v for _k, v in items
                     if isinstance(v, list)]
            out[canon] = (max(lists, key=len) if lists else
                          exact[0] if exact else aliases[0])
        elif canon == "suspended":
            if any(_clean_bool(v) for _k, v in items):
                out[canon] = True
        elif canon == "suspendedUntil":
            chosen = None
            for value in exact + aliases:
                if not isinstance(value, bool) and isinstance(
                        value, (int, float)) and \
                        0 < value <= 4_102_444_800_000:
                    chosen = value
                    break
            if chosen is not None:
                out[canon] = chosen
        elif canon in ("question", "answer"):
            # v3.10.602: lines / {text: ...} sides read
            # like a card side; a junk canonical side
            # falls through to a usable q/a twin.
            keys = _QUESTION_KEYS if canon == "question" \
                else _ANSWER_KEYS
            chosen = ""
            for value in exact + aliases:
                chosen = _side_text(value, keys)
                if chosen.strip():
                    break
            out[canon] = chosen
        else:  # dates / plain text
            chosen = None
            for value in exact + aliases:
                if _scalar_text(value, "").strip():
                    chosen = value
                    break
            out[canon] = chosen if chosen is not None else (
                exact[0] if exact else aliases[0])
    return out


def _clean_record(rec) -> dict | None:
    """Heal one stored stats record; None when it is not a record.

    Numeric fields become sane numbers, the star becomes a bool,
    unknown extra fields (question/answer/last/...) are kept so
    backups stay forward-compatible.
    """
    if not isinstance(rec, dict):
        return None
    cached = _CLEAN_RECORD_CACHE.get(id(rec))
    if cached is not None and cached[0] == rec:
        out = dict(cached[1])
        if "recent_results" in out:
            out["recent_results"] = list(out["recent_results"])
        if "fsrs_log" in out:
            out["fsrs_log"] = [list(e) for e in out["fsrs_log"]]
        return out
    # Fast path (v3.8.5): a record already in healed shape —
    # what save_stats writes and load_stats reads back, so
    # every grading save/load of 20,000 records — copies
    # shallowly (recent_results list copied) instead of the
    # recursive heal plus per-field re-validation.  Anything
    # the heal would change, in type or value, falls through
    # to the exact slow path below.
    if len(rec) <= 10000:
        clean = True
        fixes: dict = {}
        drop = object()  # fix sentinel: remove the key
        fav_seen = fav_value = False
        for key, value in rec.items():
            if type(key) is not str or not key or len(key) > 512 \
                    or (not key.isascii()
                        and _SURROGATE_RE.search(key)):
                clean = False
                break
            if _is_favorite_key(key):
                # The star heals to True-or-absent whatever
                # shape it arrived in (desktop/mobile write
                # favorite:false explicitly; v3.10.490: an
                # alias key canonicalises to "favorite", any
                # spelling true wins); that one field must
                # not send the whole record down the
                # recursive heal (v3.8.5).
                fav_seen = True
                fav_value = fav_value or _clean_bool(value)
                if key != "favorite":
                    fixes[key] = drop
                continue
            if key not in _RECORD_KEY_SET and \
                    _canonical_record_key(key) is not None:
                # v3.10.513: a look-alike progress field
                # (Right/Due/recentResults) canonicalises in
                # the slow path, never rides along as an
                # unknown extra Learn cannot read.
                clean = False
                break
            if key == "suspended":
                if value is not True:
                    fixes[key] = True if _clean_bool(value) \
                        else drop
                continue
            if value == "" and key in ("due", "last_reviewed"):
                fixes[key] = None
                continue
            if key == "recent_results" and value == []:
                fixes[key] = drop
                continue
            # Field kind: 0 extra, 1 numeric, 2 ease,
            # 3 recent_results, 4 date text, 5 plain text.
            kind = _RECORD_FIELD_KIND.get(key, 0)
            if value is None:
                if kind in (1, 2, 3):
                    clean = False
                    break
                continue
            value_type = type(value)
            if value_type is bool:
                if kind:
                    clean = False
                    break
                continue
            if value_type is int:
                if kind == 8:
                    if not 0 < value <= 4_102_444_800_000:
                        clean = False
                        break
                elif kind == 7:
                    if not 0 < value <= 36500:
                        clean = False
                        break
                elif kind == 1:
                    if not 0 <= value <= MAX_SAFE_COUNT:
                        clean = False
                        break
                elif kind or not -MAX_SAFE_COUNT <= value \
                        <= MAX_SAFE_COUNT:
                    clean = False
                    break
                continue
            if value_type is float:
                if kind == 2:
                    if not MIN_EASE <= value <= 10.0:
                        clean = False
                        break
                elif kind == 7:
                    if not 0.0 < value <= 36500.0:
                        clean = False
                        break
                elif kind or value != value \
                        or value in (float("inf"), float("-inf")):
                    clean = False
                    break
                continue
            if value_type is str:
                if kind in (1, 2, 3) \
                        or (not value.isascii()
                            and _SURROGATE_RE.search(value)):
                    clean = False
                    break
                continue
            if kind == 3 and value_type is list \
                    and 0 < len(value) <= RECENT_RESULTS_MAX \
                    and all(type(item) is int and item in (0, 1)
                            for item in value):
                continue
            if kind == 6 and value_type is list \
                    and len(value) <= 200 and all(
                        type(e) is list and len(e) == 3
                        and type(e[0]) in (int, float)
                        and type(e[1]) is int and 1 <= e[1] <= 4
                        and type(e[2]) in (int, float)
                        and e[0] == e[0] and e[2] == e[2]
                        and abs(e[0]) != float("inf")
                        and abs(e[2]) != float("inf")
                        for e in value):
                continue
            clean = False
            break
        if clean:
            if fav_seen:
                fixes["favorite"] = True if fav_value else drop
            out = dict(rec)
            for key, value in fixes.items():
                if value is drop:
                    out.pop(key, None)
                else:
                    out[key] = value
            if "recent_results" in out:
                out["recent_results"] = list(
                    out["recent_results"])
            if "fsrs_log" in out:
                out["fsrs_log"] = [list(e)
                                   for e in out["fsrs_log"]]
            if len(_CLEAN_RECORD_CACHE) >= 30000:
                _CLEAN_RECORD_CACHE.clear()
            snapshot = dict(rec)
            if type(snapshot.get("recent_results")) is list:
                snapshot["recent_results"] = list(
                    snapshot["recent_results"])
            if type(snapshot.get("fsrs_log")) is list:
                snapshot["fsrs_log"] = [
                    list(e) for e in snapshot["fsrs_log"]]
            template = dict(out)
            if "recent_results" in template:
                template["recent_results"] = list(
                    template["recent_results"])
            if "fsrs_log" in template:
                template["fsrs_log"] = [
                    list(e) for e in template["fsrs_log"]]
            _CLEAN_RECORD_CACHE[id(rec)] = (snapshot, template)
            return out
    out = _heal_json_value(rec)
    if not isinstance(out, dict):  # pragma: no cover - dict in
        return None
    out = _canonicalize_record(out)
    for field in ("right", "wrong", "reps", "interval"):
        if field in out:
            out[field] = max(0, _safe_int(out[field]))
    if "ease" in out:
        out["ease"] = min(10.0, max(
            MIN_EASE, _safe_float(out["ease"], DEFAULT_EASE)))
    # v3.10.490: any star spelling canonicalises.
    _fav = _record_favorite(out)
    _pop_favorite_keys(out)
    if _fav:
        out["favorite"] = True
    if "suspended" in out:
        if _clean_bool(out["suspended"]):
            out["suspended"] = True
        else:
            out.pop("suspended", None)
    if "suspendedUntil" in out:
        until = out["suspendedUntil"]
        if not out.get("suspended") or isinstance(until, bool) \
                or not isinstance(until, (int, float)) \
                or not 0 < until <= 4_102_444_800_000:
            out.pop("suspendedUntil", None)
        else:
            out["suspendedUntil"] = int(until)
    for field in ("due", "last_reviewed", "last", "last_wrong",
                  "question", "answer"):
        if field in out and out[field] is not None:
            healed = _scalar_text(out[field], "")
            out[field] = healed if healed else None \
                if field in ("due", "last_reviewed") else healed
    if "recent_results" in out:
        # v3.6.1 mistake book: last answers, 1 = correct, 0 = wrong.
        # v3.10.517: a string window ("0,1,0") heals too.
        cleaned = _recent_entries(out["recent_results"])
        if cleaned:
            out["recent_results"] = cleaned
        else:
            out.pop("recent_results", None)
    return out


def _clean_stats(raw) -> dict[str, dict]:
    if not isinstance(raw, dict):
        return {}
    cleaned = {}
    for key, rec in raw.items():
        healed = _clean_record(rec)
        if healed is None:
            continue
        # v3.10.513: an upper-case / full-width card id is
        # the same card (see _canonical_stats_key).
        key_text = _canonical_stats_key(key)
        if not key_text:
            continue
        if key_text not in cleaned:
            cleaned[key_text] = healed
        else:
            # Keys can collide after healing (1 and "1"); the
            # stronger record wins, never just the later one.
            _keep_stronger(cleaned, key_text, healed)
    return cleaned


_PARSE_DAY_CACHE: dict[str, date | None] = {}


def _parse_day(value) -> date | None:
    """A stored day value as a ``date``, or None when junk.

    Accepts a date, a datetime (its calendar day as written —
    the writer's local day is what due/streak semantics mean,
    so no timezone conversion), and ISO strings in the shapes
    other CardMark ends / hand edits produce: "2026-12-27",
    "20261227", week dates, and datetimes with a "T"/space
    separator and optional offset ("2026-12-28T00:30+08:00"
    used to fail the date parse and read as due *now*, a day
    early).  Surrounding whitespace is ignored.
    """
    if isinstance(value, date):  # datetime is a date subclass
        return date(value.year, value.month, value.day)
    if not isinstance(value, str):
        return None
    # Due dates repeat heavily across a deck (every card graded
    # the same day shares one), and whole-deck sweeps parse the
    # same strings 20,000 times; cache the pure result, bounded
    # so junk-date spam cannot grow it without limit (v3.8.5).
    cached = _PARSE_DAY_CACHE.get(value, False)
    if cached is not False:
        return cached
    # v3.10.508: a day typed with the IME left in
    # full-width mode (２０２６-１２-３１), glued with a
    # zero-width character, or separated from its time by
    # a look-alike space is the same day; it used to parse
    # as junk, so the day's counts vanished from stats
    # (and a due date read as due now).  Mobile
    # _parseDayValue mirrors this fold.
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else " " if ch in "\u00a0\u2000\u2001\u2002\u2003"
        "\u2004\u2005\u2006\u2007\u2008\u2009\u200a"
        "\u202f\u205f\u3000" else ch
        for ch in value
        if ch not in "\u200b\u200c\u200d\ufeff").strip()
    result: date | None = None
    if text:
        try:
            result = date.fromisoformat(text)
        except ValueError:
            # Datetime shape: keep the calendar day as written.
            if len(text) > 10 and text[10] in "Tt ":
                try:
                    result = date.fromisoformat(text[:10])
                except ValueError:
                    result = None
    if len(_PARSE_DAY_CACHE) >= 4096:
        _PARSE_DAY_CACHE.clear()
    _PARSE_DAY_CACHE[value] = result
    return result


def _clean_today(value) -> date:
    """A ``today`` argument healed to a real date (v3.8.4).

    Callers pass date objects, but a datetime used to leak
    through ``today or date.today()`` and get written into
    ``last_reviewed`` as "2026-12-27T23:00:00", which then
    never matched the next same-day review's "2026-12-27" —
    silently defeating the same-day SM-2 freeze — and a junk
    string crashed with AttributeError.  Anything unparseable
    means the real today.
    """
    return _parse_day(value) or date.today()


def _shift_day(day: date, days: int) -> date:
    """``day + days`` clamped to the representable range.

    A system clock at 9999-12-31 (or a due interval pushing
    past it) and a clock at 0001-01-01 looking back for a
    streak/heatmap used to OverflowError out of sm2_update /
    study_streak_days / last_n_days / heatmap_data /
    study_plan_forecast (v3.8.3).  Clamping keeps the answer
    at the edge of the calendar instead of crashing the
    dashboard or losing the grade being recorded."""
    ordinal = day.toordinal() + days
    if ordinal < 1:
        return date.min
    if ordinal > date.max.toordinal():
        return date.max
    return date.fromordinal(ordinal)


# v3.10.602: a daily count under the words it reads as
# (total / 複習, right / 答對) is the same count — only
# reviewed/correct spellings read, so a hand-edited
# backup's day restored as 0/0 beside its counts.
_DAILY_COUNT_ALIASES = {
    "reviewed": ("reviewed", "reviews", "total",
                 "複習", "總複習", "複習數", "已複習",
                 "複習張數"),
    "correct": ("correct", "right", "答對", "正確",
                "答對數", "答對張數"),
}


def _daily_count(entry: dict, name: str) -> int:
    """One daily count under any look-alike spelling.

    v3.10.508: a hand-edited backup (or one written with
    the IME left in full-width mode) carrying Reviewed /
    ｒｅｖｉｅｗｅｄ / Correct read as zero everywhere,
    so the day looked unstudied while its counts sat in
    the file.  Spellings of one count keep the stronger
    number, like twin day keys in _clean_daily.  Mobile
    dailyCount mirrors this.
    """
    aliases = _DAILY_COUNT_ALIASES.get(name, (name,))
    folded_aliases = {_backup_fold(a) for a in aliases}
    best = 0
    for key, value in entry.items():
        if type(key) is not str:
            continue
        if key in aliases:
            best = max(best, _safe_int(value))
            continue
        if _backup_fold(key) in folded_aliases:
            best = max(best, _safe_int(value))
    return max(0, best)


def _daily_entry(daily, day: str) -> dict:
    entry = (daily or {}).get(day) if isinstance(daily, dict) else None
    if not isinstance(entry, dict):
        return {"reviewed": 0, "correct": 0}
    reviewed = _daily_count(entry, "reviewed")
    # v3.10.463: correct can never exceed reviewed.  The
    # clamp used to live only in backup merge, so a stored /
    # hand-edited entry (reviewed 2, correct 99) flowed into
    # the week bars and heatmap as an impossible count.
    return {"reviewed": reviewed,
            "correct": min(reviewed,
                           _daily_count(entry, "correct"))}


def _clean_daily(raw) -> dict[str, dict]:
    """Daily map with only real ISO dates and healed counts.

    v3.6.1: backup merge used to keep junk keys ("bad", numbers)
    forever, polluting streak/heatmap inputs; load_daily already
    filtered them, now every entry point does.
    """
    clean: dict[str, dict] = {}
    if not isinstance(raw, dict):
        return clean
    for day, entry in raw.items():
        if not isinstance(entry, dict):
            continue
        parsed = _parse_day(_scalar_text(day))
        if parsed is None:
            continue
        # Normalise the key (v3.8.4): "20261227" / a week date
        # passed the old fromisoformat check but was stored
        # verbatim, so every later lookup by "2026-12-27"
        # missed and the day's counts silently vanished.
        # Two spellings of one day keep the stronger counts.
        key = parsed.isoformat()
        healed = _daily_entry(raw, day)
        previous = clean.get(key)
        if previous is None:
            clean[key] = healed
        else:
            # v3.10.463: two spellings of one day keep the
            # stronger count per field (like backup merge).
            # Picking by reviewed alone dropped the correct
            # count when the other spelling had one more
            # review but no correct answers recorded.
            reviewed = max(previous["reviewed"],
                           healed["reviewed"])
            clean[key] = {
                "reviewed": reviewed,
                "correct": min(reviewed, max(
                    previous["correct"], healed["correct"]))}
    return clean


def _blank_record(card: Card | None = None) -> dict:
    rec = {"right": 0, "wrong": 0, "ease": DEFAULT_EASE, "interval": 0,
           "reps": 0, "due": None, "last_reviewed": None}
    if card is not None:
        rec["question"] = card.question
        rec["answer"] = card.answer
    return rec


def _backup_corrupt_stats(path: Path, raw: bytes) -> bool:
    """Preserve an unreadable / future-version stats file beside
    the original as ``<name>.corrupt-<timestamp>`` (v3.7.5).

    Healing used to be silent data loss: a corrupt file loaded as
    ``{}`` and the next save overwrote the only copy.  An identical
    backup already on disk is reused, so load_stats + load_daily
    (or repeated launches before a rebuild) never litter copies.
    v3.10.13: the backup lands exclusively and atomically —
    write+fsync a temp file, then hard-link it to the candidate
    name; a taken name (including a dangling symlink, which
    exists() misses) retries with a suffix instead of being
    followed or truncated, and a crash never leaves a truncated
    backup.  Returns True when the bytes are preserved (or an
    identical backup already exists); load paths ignore False
    and heal as before, save paths must not overwrite the
    original when this returns False."""
    path = Path(path)
    try:
        prefix = path.name + ".corrupt-"
        for existing in path.parent.iterdir():
            if not existing.name.startswith(prefix) \
                    or existing.is_symlink():
                continue
            try:
                if existing.is_file() \
                        and existing.read_bytes() == raw:
                    return True
            except OSError:
                continue
        fd, tmp_name = tempfile.mkstemp(
            prefix=prefix + ".tmp-", dir=str(path.parent))
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(raw)
                out.flush()
                os.fsync(out.fileno())
            stamp = time.strftime("%Y%m%d%H%M%S")
            suffix = 0
            while True:
                name = f"{prefix}{stamp}" + \
                    (f"-{suffix}" if suffix else "")
                try:
                    os.link(tmp_name, path.with_name(name))
                    return True
                except FileExistsError:
                    suffix += 1
                except OSError:
                    # No hardlinks on this filesystem: claim the
                    # candidate exclusively, then fill only the
                    # file we created.
                    try:
                        claim = os.open(
                            path.with_name(name),
                            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                            0o600)
                    except FileExistsError:
                        suffix += 1
                        continue
                    with os.fdopen(claim, "wb") as out:
                        out.write(raw)
                        out.flush()
                        os.fsync(out.fileno())
                    return True
        finally:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
    except OSError:
        return False


# One-entry stats payload cache (v3.8.5): startup reads the same
# file through load_stats + load_daily, and every grading save
# re-read it only to check for corruption — at 20,000 records
# each read is a full multi-MB JSON parse.  Keyed by the exact
# file bytes' hash, so any external edit (even same size, same
# mtime) misses and re-parses.  Callers must not mutate the
# returned payload: load_stats/load_daily heal into fresh dicts
# and save_stats only checks it, which is what makes sharing
# one parsed copy safe.  Corrupt payloads are never cached, so
# the corrupt-backup side effect runs on every corrupt read.
_STATS_PAYLOAD_CACHE: dict = {}


def _read_stats_payload(path: Path, *,
                        strict_backup: bool = False) -> dict:
    """Stats file payload; any corruption heals to ``{}``.

    Bad UTF-8, a >4300-digit integer, or pathological nesting
    used to raise UnicodeDecodeError / ValueError /
    RecursionError past every caller (v3.7.2 QA).  v3.7.5: a
    payload that cannot be understood — unparseable, not an
    object, or a versioned format this build does not know
    (e.g. written by a newer CardMark) — is first backed up to
    ``<name>.corrupt-<timestamp>`` so rebuilding never silently
    destroys the original.  Known formats (v1 question-keyed,
    v2/v3 wrapped) load exactly as before, with no backup."""
    path = Path(path)
    try:
        # Read directly: Path.exists() returns False on a
        # permission error, which used to look like a first run
        # and let the next save wipe real progress.
        raw = path.read_bytes()
    except FileNotFoundError:
        return {}
    except OSError:
        raise
    cache_key = (str(path), hashlib.sha256(raw).digest())
    if _STATS_PAYLOAD_CACHE.get("key") == cache_key:
        return _STATS_PAYLOAD_CACHE["payload"]
    try:
        data = _loads_json_healed(raw.decode("utf-8-sig"))
    except (ValueError, RecursionError, TypeError):
        if not _backup_corrupt_stats(path, raw) and strict_backup:
            raise OSError(
                "corrupt stats backup failed; original kept")
        return {}
    if not isinstance(data, dict):
        if not _backup_corrupt_stats(path, raw) and strict_backup:
            raise OSError(
                "corrupt stats backup failed; original kept")
        return {}
    if "version" in data and ("cards" in data or "daily" in data):
        version = data["version"]
        known = type(version) in (int, float) \
            and version in (2, 3) \
            and isinstance(data.get("cards"), dict)
        if not known:
            if not _backup_corrupt_stats(path, raw) \
                    and strict_backup:
                raise OSError(
                    "corrupt stats backup failed; original kept")
            return {}
    _STATS_PAYLOAD_CACHE.clear()
    _STATS_PAYLOAD_CACHE.update(key=cache_key, payload=data)
    return data


def load_stats(path: Path = STATS_FILE,
               cards: list[Card] | None = None) -> dict[str, dict]:
    """Load per-card stats, migrating older formats.

    v1 was keyed by question text; v2 wrapped cards in
    ``{"version": 2, "cards": {...}}``; v3 adds a top-level
    ``"daily"`` map of per-day review counts (see
    :func:`load_daily`).  All three load here unchanged.
    """
    data = _read_stats_payload(path)
    if not data:
        return {}
    if data.get("version") in (2, 3) and isinstance(data.get("cards"), dict):
        # v3.6.0: heal corrupt records at the boundary so no
        # dashboard/mode can crash on hand-edited stats.
        return _clean_stats(data["cards"])

    by_question = {c.question: c for c in (cards or [])}
    migrated: dict[str, dict] = {}
    for question, old in data.items():
        if not isinstance(old, dict):
            continue
        card = by_question.get(question)
        rec = _blank_record(card)
        rec["right"] = max(0, _safe_int(old.get("right", 0)))
        rec["wrong"] = max(0, _safe_int(old.get("wrong", 0)))
        rec["question"] = question
        if card is not None:
            migrated[card.id] = rec
        else:
            digest = hashlib.sha256(
                (question + "\x00").encode(
                    "utf-8", "surrogatepass")).hexdigest()[:16]
            migrated[digest] = rec
    return migrated


def load_daily(path: Path = STATS_FILE) -> dict[str, dict]:
    """Per-day review counts ``{"2026-12-25": {"reviewed": n,
    "correct": m}}`` from a v3 stats file; ``{}`` for older files."""
    return _clean_daily(_read_stats_payload(path).get("daily"))


def _resolve_write_target(path: Path) -> Path:
    """Final file an atomic write should replace.

    A non-link path is returned unchanged.  A symlink chain
    is walked by hand (v3.10.3): relying on stat()/realpath()
    to raise ELOOP works on POSIX but not on Windows, where
    stat() of a self/mutual loop did not raise and the link
    was silently replaced with a regular file.  A cycle — or
    a chain longer than any sane link count — raises
    OSError(ELOOP) here on every platform, so callers keep
    every link untouched.  A dangling link resolves to its
    (not yet existing) target, which the write then creates;
    a normal link resolves through to its real file, with
    parent-folder links resolved by realpath as before.
    """
    path = Path(path)
    if not path.is_symlink():
        return path
    current = Path(os.path.abspath(path))
    seen: set[str] = set()
    for _ in range(40):
        key = os.path.normcase(str(current))
        if key in seen:
            raise OSError(errno.ELOOP,
                          "Too many levels of symbolic links",
                          str(path))
        seen.add(key)
        if not current.is_symlink():
            return Path(os.path.realpath(current))
        raw = Path(os.readlink(current))
        if not raw.is_absolute():
            raw = current.parent / raw
        current = Path(os.path.abspath(raw))
    raise OSError(errno.ELOOP,
                  "Too many levels of symbolic links",
                  str(path))


def _atomic_write_text(path: Path, text: str, *,
                       new_file_mode: int | None = None) -> None:
    """Write via a temp file in the same folder + os.replace, so
    a crash / full disk never leaves a half-written file behind
    (mirrors the desktop layer's atomic_write_text; the core
    cannot import the app).  The temp file lives beside the
    target — same filesystem, so os.replace is atomic on POSIX
    and Windows alike — and is removed on any failure, which
    then propagates unchanged to the caller.  A missing parent
    folder still raises, exactly as Path.write_text did.

    An existing file keeps its permission bits (mkstemp's 0o600
    used to silently tighten a 0o644 deck/stats file on every
    save), and a symlink is followed: the link stays a link and
    its target — in whatever folder — is replaced, instead of
    the link itself being swapped for a regular file and the
    real file left stale (v3.7.8).  A dangling symlink creates
    its target.  A brand-new file keeps mkstemp's private mode.
    """
    path = Path(path)
    # v3.10.3: loop detection walks the chain itself (see
    # _resolve_write_target) — Windows stat() does not raise
    # ELOOP for a loop.  Dangling (ENOENT below) still
    # creates its target.
    target = _resolve_write_target(path)
    try:
        mode: int | None = os.stat(target).st_mode & 0o777
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise
        mode = None   # new/dangling: mkstemp below still raises
                      # for a genuinely missing parent folder
    if mode is not None and not mode & 0o222:
        raise PermissionError(
            f"{target} is read-only; refusing to replace it")
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent),
        prefix=safe_stem_bytes(target.name, 64) + ".",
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


def merge_stats_external(local_stats, local_daily,
                         file_stats, file_daily,
                         base_stats, base_daily):
    """Three-way stats merge vs an externally changed file
    (v3.10.17): untouched locally -> file wins; untouched
    in file -> local wins; both changed -> the schedule
    follows more answers but right/wrong, recent results
    and daily counts merge by delta against base, like
    the phone (v3.10.495/v3.10.545 — more-answers-wins
    here silently dropped one side's grades).  Returns
    (stats, daily) cleaned copies."""
    def answers(rec):
        if not isinstance(rec, dict):
            return 0
        total = 0
        for key in ("right", "wrong"):
            value = rec.get(key)
            if isinstance(value, (int, float)) \
                    and not isinstance(value, bool):
                total += value
        return total
    local_stats = _clean_stats(local_stats or {})
    file_stats = _clean_stats(file_stats or {})
    base_stats = _clean_stats(base_stats or {})
    stats = dict(file_stats)
    # v3.10.25: a record deleted locally (in base, gone from
    # local) stays deleted when the file still holds exactly
    # the base copy — starting from dict(file_stats) used to
    # resurrect it.  A file-side change vs base still wins.
    for card_id, base_rec in base_stats.items():
        if card_id not in local_stats \
                and file_stats.get(card_id) == base_rec:
            stats.pop(card_id, None)
    for card_id, rec in local_stats.items():
        base = base_stats.get(card_id)
        current = stats.get(card_id)
        if rec == base:
            continue
        # v3.10.545: both sides changed since base (a record
        # created independently on both sides counts too) —
        # counts merge by delta below, schedule by answers.
        both_changed = current is not None \
            and current != base
        if current is None or current == base:
            winner = rec
        elif answers(rec) > answers(current):
            winner = rec
        else:
            winner = current
        # favourite/suspended are per-field three-way: the side
        # that changed the flag vs base wins it, whichever record
        # won on answers (a star added in the file used to vanish
        # when local had one more review, and vice versa).
        merged = dict(winner)
        if both_changed:
            def count(rec_, key):
                value = (rec_ or {}).get(key)
                return value if isinstance(value, (int, float)) \
                    and not isinstance(value, bool) else 0
            for key in ("right", "wrong"):
                merged[key] = max(0, count(current, key)
                                  + count(rec, key)
                                  - count(base, key))
            base_recent = (base or {}).get("recent_results")
            base_recent = base_recent \
                if isinstance(base_recent, list) else []
            def extends(rec_):
                recent = (rec_ or {}).get("recent_results")
                return recent if isinstance(recent, list) \
                    and len(recent) >= len(base_recent) \
                    and recent[:len(base_recent)] == base_recent \
                    else None
            local_recent = extends(rec)
            file_recent = extends(current)
            if local_recent is not None \
                    and file_recent is not None:
                merged["recent_results"] = (
                    base_recent
                    + file_recent[len(base_recent):]
                    + local_recent[len(base_recent):]
                )[-RECENT_RESULTS_MAX:]
        _pop_favorite_keys(merged)
        for flag in ("favorite", "suspended"):
            def flag_value(rec):
                return _record_favorite(rec) \
                    if flag == "favorite" else _clean_bool(
                        (rec or {}).get(flag))
            base_flag = flag_value(base)
            local_flag = flag_value(rec)
            file_flag = flag_value(current) \
                if current is not None else base_flag
            chosen = local_flag if local_flag != base_flag \
                else file_flag
            if chosen:
                merged[flag] = True
            else:
                merged.pop(flag, None)
        if _clean_bool(merged.get("suspended")):
            def until_value(rec):
                value = (rec or {}).get("suspendedUntil")
                if isinstance(value, bool):
                    return 0
                try:
                    number = int(value)
                except (TypeError, ValueError, OverflowError):
                    return 0
                return number if 0 < number <= 4_102_444_800_000 else 0
            base_until = until_value(base)
            local_until = until_value(rec)
            file_until = until_value(current)
            if local_until != base_until:
                chosen_until = local_until
            elif file_until != base_until:
                chosen_until = file_until
            else:
                chosen_until = base_until
            if chosen_until > 0:
                merged["suspendedUntil"] = chosen_until
            else:
                merged.pop("suspendedUntil", None)
        else:
            merged.pop("suspendedUntil", None)
        stats[card_id] = merged
    local_daily = _clean_daily(local_daily or {})
    file_daily = _clean_daily(file_daily or {})
    base_daily = _clean_daily(base_daily or {})
    daily = dict(file_daily)
    healed_daily = dict(daily)

    def merge_daily_delta(day, entry):
        # v3.10.545: like the phone — both sides practised
        # the same day, larger-reviewed-wins dropped one
        # side's grades; a local undo subtracts only base.
        current = healed_daily.get(day) or {}
        base_entry = base_daily.get(day) or {}
        reviewed = max(0, current.get("reviewed", 0)
                       + (entry or {}).get("reviewed", 0)
                       - base_entry.get("reviewed", 0))
        if not reviewed:
            daily.pop(day, None)
            return
        daily[day] = {
            "reviewed": reviewed,
            "correct": min(reviewed, max(
                0, current.get("correct", 0)
                + (entry or {}).get("correct", 0)
                - base_entry.get("correct", 0)))}

    for day, base_entry in base_daily.items():
        local_entry = local_daily.get(day)
        if local_entry == base_entry:
            continue
        if healed_daily.get(day) == base_entry:
            if local_entry:
                daily[day] = local_entry
            else:
                daily.pop(day, None)
        elif not local_entry and healed_daily.get(day):
            merge_daily_delta(day, None)
    for day, entry in local_daily.items():
        base_entry = base_daily.get(day)
        if base_entry and entry == base_entry:
            continue
        if base_entry and healed_daily.get(day) \
                and healed_daily[day] == base_entry:
            daily[day] = entry
            continue
        if healed_daily.get(day):
            merge_daily_delta(day, entry)
            continue
        daily[day] = entry
    return stats, daily


def _reorder_by_local(items, local_ids, base_ids,
                      existing_ids, id_of):
    """v3.10.603: order is a change too (phone mirror,
    v3.10.574) — when this side reordered the shared ids
    and the file did not, the pending order wins;
    additions the file made keep their relative place
    after the shared ids."""
    def seq(ids, keep):
        return [i for i in ids if i in keep]
    base_set = set(base_ids)
    if seq(local_ids, base_set) == \
            seq(base_ids, set(local_ids)):
        return items
    if seq(existing_ids, base_set) != \
            seq(base_ids, set(existing_ids)):
        return items
    positions = {}
    for i, item_id in enumerate(local_ids):
        positions.setdefault(item_id, []).append(i)
    seen = {}
    keyed = []
    for i, item in enumerate(items):
        item_id = id_of(item)
        rank = seen.get(item_id, 0)
        seen[item_id] = rank + 1
        ranks = positions.get(item_id) or []
        at = ranks[rank] if rank < len(ranks) else None
        keyed.append((at if at is not None
                      else len(local_ids) + i, i, item))
    keyed.sort(key=lambda entry: (entry[0], entry[1]))
    return [entry[2] for entry in keyed]


def _merge_folders_external(local, existing, base):
    """Per-folder three-way merge (v3.10.559, phone mirror):
    folder ids are the next free folder-N, so two instances
    creating a folder mint the same id for different
    folders — a different name keeps both under a fresh
    id, the same name is one folder and unions members."""
    local_list = clean_folders(local)
    existing_list = clean_folders(existing)
    base_list = clean_folders(base)
    base_by = {f["id"]: f for f in base_list}
    local_by0 = {f["id"]: f for f in local_list}
    used = {f["id"] for f in
            local_list + existing_list + base_list}
    remap = {}
    for folder in existing_list:
        loc = local_by0.get(folder["id"])
        if loc is None or folder["id"] in base_by \
                or loc == folder \
                or deck_name_key(loc["name"]) == \
                deck_name_key(folder["name"]):
            continue
        n = 1
        while f"folder-{n}" in used:
            n += 1
        fresh = f"folder-{n}"
        used.add(fresh)
        remap[folder["id"]] = fresh
    if remap:
        local_list = [
            {**f, "id": remap[f["id"]]} if f["id"] in remap
            else f for f in local_list]
    local_by = {f["id"]: f for f in local_list}
    folders = []
    for folder in existing_list:
        loc = local_by.get(folder["id"])
        bas = base_by.get(folder["id"])
        if loc is None and bas is not None and folder == bas:
            continue  # deleted locally, untouched in file
        if loc is not None and bas is None and loc != folder \
                and deck_name_key(loc["name"]) == \
                deck_name_key(folder["name"]):
            decks = list(folder["decks"])
            for deck_id in loc["decks"]:
                if deck_id not in decks:
                    decks.append(deck_id)
            folders.append({**folder,
                            "decks": decks[:MAX_FOLDER_DECKS]})
            continue
        if loc is None or bas is None or loc == bas:
            folders.append(folder)
            continue
        base_set = set(bas["decks"])
        local_set = set(loc["decks"])
        decks = [d for d in folder["decks"]
                 if d not in base_set or d in local_set]
        for deck_id in loc["decks"]:
            if deck_id not in base_set and deck_id not in decks:
                decks.append(deck_id)
        folders.append({
            **folder,
            "name": loc["name"] if loc["name"] != bas["name"]
                    else folder["name"],
            # v3.10.603: membership order is a change too
            # (phone mirror) — reordering a folder's decks
            # here lost to the file merely renaming it.
            "decks": _reorder_by_local(
                decks, loc["decks"], bas["decks"],
                folder["decks"],
                lambda deck_id: deck_id)[:MAX_FOLDER_DECKS]})
    for folder in local_list:
        if any(f["id"] == folder["id"] for f in folders):
            continue
        bas = base_by.get(folder["id"])
        if bas is not None and folder == bas:
            continue  # deleted in file, untouched locally
        folders.append(folder)
    # v3.10.603: the folder list's own order is a change
    # too — the phone kept a pending reorder since
    # v3.10.574, here it lost to any file-side folder edit.
    folders = _reorder_by_local(
        folders, [f["id"] for f in local_list],
        [f["id"] for f in base_list],
        [f["id"] for f in existing_list],
        lambda folder: folder["id"])
    return folders[:MAX_FOLDERS]


def _merge_covers_external(local, existing, base):
    local_map = clean_deck_covers(local)
    base_map = clean_deck_covers(base)
    covers = dict(clean_deck_covers(existing))
    for deck_id, cover in local_map.items():
        bas = base_map.get(deck_id)
        cur = covers.get(deck_id)
        if bas is None:
            if cur is None:
                covers[deck_id] = cover
            else:
                # v3.10.574: a cover made in both instances
                # kept only the file's half (phone mirror) —
                # a half differing from the derived default
                # is the half that side chose.
                fallback = _cover_default(deck_id)
                covers[deck_id] = {
                    field: cover[field]
                    if cover[field] != fallback[field]
                    else cur[field]
                    for field in ("color", "icon")}
            continue
        if cover == bas:
            continue
        if cur is None:
            covers[deck_id] = cover
            continue
        covers[deck_id] = {
            field: cover[field] if cover[field] != bas[field]
                   else cur[field]
            for field in ("color", "icon")}
    for deck_id, bas in base_map.items():
        if deck_id not in local_map \
                and covers.get(deck_id) == bas:
            covers.pop(deck_id, None)
    return covers


def _merge_plan_external(local, existing, base):
    local_plan = clean_study_plan(local)
    existing_plan = clean_study_plan(existing)
    base_plan = clean_study_plan(base)
    if local_plan is None:
        # Deleted here, edited in the file: the edit stays.
        return existing_plan if existing_plan != base_plan \
            else None
    if existing_plan is None:
        return local_plan
    if base_plan is None:
        # v3.10.574: a plan made in both instances landed
        # whole from this one (phone mirror) — a field
        # still at its default is the field this side did
        # not choose, so the file's value fills it.
        return {
            **existing_plan,
            "target_date": local_plan["target_date"]
                           or existing_plan["target_date"],
            "daily_new": local_plan["daily_new"]
                if local_plan["daily_new"] != PLAN_DEFAULT_NEW
                else existing_plan["daily_new"],
            "daily_review": local_plan["daily_review"]
                if local_plan["daily_review"]
                   != PLAN_DEFAULT_REVIEW
                else existing_plan["daily_review"],
            "reminder": False
                if local_plan["reminder"] is False
                else existing_plan["reminder"],
        }
    merged = dict(existing_plan)
    for field in ("target_date", "daily_new",
                  "daily_review", "reminder"):
        if local_plan[field] != base_plan[field]:
            merged[field] = local_plan[field]
    return merged


def _merge_str_list_external(local, existing, base):
    def clean(value):
        out = []
        for item in value if isinstance(value, list) else []:
            if isinstance(item, str) and item.strip() \
                    and item not in out:
                out.append(item)
        return out
    local_list = clean(local)
    existing_list = clean(existing)
    base_set = set(clean(base))
    existing_set = set(existing_list)
    merged = [item for item in local_list
              if item not in base_set or item in existing_set]
    for item in existing_list:
        if item not in base_set and item not in merged:
            merged.append(item)
    return merged[:50]


def _merge_best_external(key, local, existing):
    def value(raw):
        if isinstance(raw, bool) or raw is None:
            return None
        number = _safe_float(raw, float("nan"))
        return number if number == number and number >= 0 \
            else None
    local_value = value(local)
    existing_value = value(existing)
    if str(key).startswith("match_best"):
        positives = [v for v in (local_value, existing_value)
                     if v is not None and v > 0]
        best = min(positives) if positives else None
    else:
        present = [v for v in (local_value, existing_value)
                   if v is not None]
        best = max(present) if present else None
    if best is None:
        return None
    return int(best) if float(best).is_integer() else best


def merge_settings_external(local, existing, base):
    """Key-level three-way settings merge (v3.10.17):
    external unknown keys survive; only keys this process
    changed since ``base`` overwrite the file.

    v3.10.559: a structured key both sides changed used
    to land whole from this process — a folder, cover,
    plan field, favourite/recent deck or best the other
    instance just made vanished.  Those merge per item
    and per field, like the phone; scalars keep the
    pending local intent."""
    merged = dict(existing) if isinstance(existing, dict) else {}
    local = local if isinstance(local, dict) else {}
    base = base if isinstance(base, dict) else {}
    for key in set(local) | set(base):
        if local.get(key) == base.get(key) \
                and (key in local) == (key in base):
            continue
        existing_changed = merged.get(key) != base.get(key) \
            or (key in merged) != (key in base)
        if existing_changed and key == "folders":
            merged[key] = _merge_folders_external(
                local.get(key), merged.get(key), base.get(key))
        elif existing_changed and key == "deck_covers":
            merged[key] = _merge_covers_external(
                local.get(key), merged.get(key), base.get(key))
        elif existing_changed and key == "study_plan":
            plan = _merge_plan_external(
                local.get(key), merged.get(key), base.get(key))
            if plan is None:
                merged.pop(key, None)
            else:
                merged[key] = plan
        elif existing_changed and key in (
                "favorite_decks", "recent_decks",
                "deck_history"):
            merged[key] = _merge_str_list_external(
                local.get(key), merged.get(key), base.get(key))
        elif existing_changed and (
                key in ("sprint_best", "blocks_best")
                or str(key).startswith("match_best")):
            best = _merge_best_external(
                key, local.get(key), merged.get(key))
            if best is None:
                merged.pop(key, None)
            else:
                merged[key] = best
        elif existing_changed \
                and isinstance(local.get(key), dict) \
                and isinstance(merged.get(key), dict):
            # v3.10.589: a structured unknown setting both
            # sides changed landed whole from this process
            # (phone mirror) — the file's field vanished.
            # Per field three-way; made on both sides,
            # fields union with this side winning a clash.
            # v3.10.603: per field all the way down
            # (phone mirror) — a nested structured field
            # both sides changed landed whole from this
            # process, losing the file's subfield.
            def merge_extra(loc, hea, bas, depth=0):
                out = dict(hea)
                for field in set(bas) | set(loc) | set(hea):
                    if loc.get(field) == bas.get(field) \
                            and (field in loc) \
                            == (field in bas):
                        continue
                    if field not in loc:
                        out.pop(field, None)
                    elif depth < 32 \
                            and isinstance(loc[field], dict) \
                            and isinstance(hea.get(field),
                                           dict):
                        out[field] = merge_extra(
                            loc[field], hea[field],
                            bas[field]
                            if isinstance(bas.get(field), dict)
                            else {}, depth + 1)
                    else:
                        out[field] = loc[field]
                return out
            merged[key] = merge_extra(
                local[key], merged[key],
                base[key] if isinstance(base.get(key), dict)
                else {})
        elif key in local:
            merged[key] = local[key]
        else:
            merged.pop(key, None)
    return merged


# CLI writes every few grades so a crash or a second process
# does not lose a whole session.  Desktop already debounces.
STATS_SAVE_EVERY = 5


@contextlib.contextmanager
def stats_file_lock(path: Path):
    """Exclusive cross-process lock beside the stats file.

    POSIX uses ``fcntl.flock``; Windows uses ``msvcrt.locking``.
    The lock file is separate so an atomic replace of the stats
    file cannot drop the lock.
    """
    path = Path(path)
    # Do not create a missing parent: save_stats historically
    # raised FileNotFoundError and left the tree untouched.
    lock_path = path.with_name(path.name + ".lock")
    fd = os.open(str(lock_path), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if os.name == "nt":
            import msvcrt
            try:
                if os.fstat(fd).st_size < 1:
                    os.write(fd, b"\0")
            except OSError:
                pass
            while True:
                try:
                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
                    break
                except OSError:
                    time.sleep(0.05)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(fd, fcntl.LOCK_UN)
        except OSError:
            pass
        os.close(fd)


def stats_records_from_payload(payload: dict, path: Path,
                               cards: list[Card] | None = None
                               ) -> dict[str, dict]:
    """Per-card records from an already-parsed stats payload."""
    if not payload:
        return {}
    if payload.get("version") in (2, 3) \
            and isinstance(payload.get("cards"), dict):
        return _clean_stats(payload["cards"])
    return load_stats(path, cards)


def persist_stats_merged(local_stats, local_daily, path: Path, *,
                         base_stats, base_daily,
                         cards: list[Card] | None = None):
    """Lock, three-way merge with the on-disk file, then save.

    Returns ``(stats, daily)`` cleaned copies.  A read error
    other than a missing file aborts the write.
    """
    path = Path(path)
    with stats_file_lock(path):
        payload = _read_stats_payload(path, strict_backup=True)
        file_stats = stats_records_from_payload(
            payload, path, cards)
        file_daily = _clean_daily(payload.get("daily"))
        stats = local_stats
        daily = local_daily if local_daily is not None else {}
        if file_stats != (base_stats or {}) \
                or file_daily != (base_daily or {}):
            stats, daily = merge_stats_external(
                local_stats, daily,
                file_stats, file_daily,
                base_stats or {}, base_daily or {})
        _save_stats_unlocked(stats, path, daily=daily)
        # Always return fresh top-level dicts: callers clear()
        # their live maps and update from the return value.
        return dict(stats), dict(daily or {})


def migrate_stats_after_edit(stats: dict, old_id: str, new_id: str,
                             *, still_referenced: bool) -> None:
    """Move progress to a new card id, or copy if the old id lives.

    Card.id hashes question+answer, so two identical cards share
    one record.  Editing one of them must not strip the other.
    """
    if old_id == new_id or old_id not in stats:
        return
    if still_referenced:
        old_rec = copy.deepcopy(stats[old_id])
    else:
        old_rec = stats.pop(old_id)
    new_rec = stats.get(new_id)
    if new_rec is None:
        stats[new_id] = old_rec
        return
    if _record_favorite(old_rec):
        _pop_favorite_keys(new_rec)
        new_rec["favorite"] = True
    if _clean_bool(old_rec.get("suspended")):
        new_rec["suspended"] = True
    if _record_strength(old_rec) > _record_strength(new_rec):
        keep_fav = _record_favorite(new_rec) or _record_favorite(
            old_rec)
        keep_susp = _clean_bool(new_rec.get("suspended"))
        stats[new_id] = old_rec
        _pop_favorite_keys(old_rec)
        if keep_fav:
            old_rec["favorite"] = True
        if keep_susp:
            old_rec["suspended"] = True


def save_stats(stats: dict[str, dict], path: Path = STATS_FILE,
               daily: dict[str, dict] | None = None) -> None:
    """Write v3 stats atomically.  ``daily=None`` preserves any
    daily counts already in the file, so older callers never
    erase the streak."""
    path = Path(path)
    with stats_file_lock(path):
        _save_stats_unlocked(stats, path, daily=daily)


def _save_stats_unlocked(stats: dict[str, dict], path: Path,
                         daily: dict[str, dict] | None = None
                         ) -> None:
    """Write stats; caller holds ``stats_file_lock``."""
    # Rebuilding over a corrupt / future-version file backs
    # the original up first, even if this process never
    # loaded it (v3.7.5); a known-format file is untouched.
    # v3.10.439: daily=None took the non-strict load_daily
    # path, so when preserving that corrupt original failed
    # the save overwrote the only copy anyway.
    payload = _read_stats_payload(path, strict_backup=True)
    if daily is None:
        daily = _clean_daily(payload.get("daily"))
    # Heal on the way out too: a corrupt in-memory record (huge
    # int, deep nesting) must not make the save itself crash.
    # Serialise before touching disk: a failure here leaves the
    # previous stats file exactly as it was.
    payload = {"version": 3, "cards": _clean_stats(stats),
               "daily": _clean_daily(daily)}
    # Compact separators (v3.8.5): this file is rewritten on
    # every grade, and indent=2 made a 20,000-record file ~1/3
    # larger to serialise, write, fsync and re-parse.  It is
    # machine state (backups/share packs stay pretty-printed);
    # every reader parses JSON, never the layout.
    text = json.dumps(payload, ensure_ascii=False,
                      separators=(",", ":"))
    _atomic_write_text(Path(path), text)
    # Seed the payload cache with exactly what landed on disk,
    # so the next save's corrupt-check / load_daily does not
    # re-parse the file this process just wrote.  ``payload``
    # holds healed copies, independent of the caller's dicts.
    _STATS_PAYLOAD_CACHE.clear()
    _STATS_PAYLOAD_CACHE.update(
        key=(str(Path(path)),
             hashlib.sha256(text.encode("utf-8")).digest()),
        payload=payload)


def record_review_day(daily: dict[str, dict], grade: int,
                      today: date | None = None) -> dict:
    """Count one graded review in ``daily`` (mutates and returns it).

    Grade >= 2 (Hard/Good/Easy) counts as correct, matching the
    session accuracy rule everywhere else.  A junk grade raises
    (see _validate_grade) instead of counting as a review.
    """
    grade = _validate_grade(grade)
    if not isinstance(daily, dict):
        daily = {}  # junk container heals; caller keeps return
    key = _clean_today(today).isoformat()
    # v3.10.508: today may already be recorded under a
    # look-alike spelling ("20261231", a datetime key).
    # Starting a fresh ISO entry beside it split the
    # day, and the cleaned map then kept only the
    # stronger spelling — the new review vanished from
    # every total.  Fold the twins into the ISO entry.
    entry = _clean_daily(daily).get(
        key, {"reviewed": 0, "correct": 0})
    for raw_key in list(daily):
        if raw_key != key and _parse_day(
                _scalar_text(raw_key)) is not None \
                and _parse_day(
                    _scalar_text(raw_key)).isoformat() == key:
            del daily[raw_key]
    daily[key] = entry
    entry["reviewed"] = min(MAX_SAFE_COUNT, entry["reviewed"] + 1)
    if grade >= 2:
        entry["correct"] = min(MAX_SAFE_COUNT, entry["correct"] + 1)
    return entry


def study_streak_days(daily: dict[str, dict],
                      today: date | None = None) -> int:
    """Consecutive study days ending today (or yesterday).

    A streak is not broken just because today has no review yet:
    counting back from yesterday keeps yesterday's streak alive
    until the day actually ends.
    """
    today = _clean_today(today)
    # v3.10.489: look-alike day spellings ("20261231",
    # a datetime key) are the same day — the isoformat
    # lookup below missed them, so a streak recorded
    # under those keys read as broken.
    daily = _clean_daily(daily)

    def studied(day: date) -> bool:
        return _daily_entry(daily, day.isoformat())["reviewed"] > 0

    if studied(today):
        cursor = today
    elif today == date.min:
        return 0  # no yesterday exists to keep a streak alive
    else:
        cursor = _shift_day(today, -1)
    streak = 0
    while studied(cursor):
        streak += 1
        if cursor == date.min:
            break
        cursor = _shift_day(cursor, -1)
    return streak


def longest_streak_days(daily: dict[str, dict],
                        today: date | None = None) -> int:
    """Longest run of consecutive study days ever recorded.

    Achievement badges key off this (not the current streak) so an
    unlocked streak badge never re-locks when a streak breaks.
    Junk dates/entries are ignored.  With ``today`` given,
    future-dated entries do not count yet (v3.10.463: a backup
    from another timezone / a skewed clock unlocked streak
    badges for days that have not happened, while the stats
    page total already excluded them since v3.10.431).
    """
    limit = _clean_today(today).toordinal() \
        if today is not None else None
    days = set()
    for day in (daily or {}):
        if _daily_entry(daily, day)["reviewed"] <= 0:
            continue
        parsed = _parse_day(day if isinstance(day, str)
                             else _scalar_text(day))
        if parsed is None:
            continue
        ordinal = parsed.toordinal()
        if limit is not None and ordinal > limit:
            continue
        days.add(ordinal)
    best = run = 0
    previous = None
    for ordinal in sorted(days):
        run = run + 1 if previous is not None \
            and ordinal == previous + 1 else 1
        best = max(best, run)
        previous = ordinal
    return best


def last_n_days(daily: dict[str, dict], n: int = 7,
                today: date | None = None) -> list[dict]:
    """The last ``n`` days (oldest first) for the dashboard bars."""
    today = _clean_today(today)
    # v3.10.508: count the cleaned daily map — a compact
    # or datetime day key missed the ISO lookup, so the
    # week bars read zero for a studied day while the
    # lifetime total beside them counted it (v3.10.489
    # fixed streak/total/badges, not the bars).
    daily = _clean_daily(daily)
    days = []
    for offset in range(min(3660, max(0, _safe_int(n))) - 1, -1, -1):
        day = _shift_day(today, -offset)
        entry = _daily_entry(daily, day.isoformat())
        days.append({
            "date": day.isoformat(),
            "weekday": day.weekday(),  # Monday = 0
            "reviewed": entry["reviewed"],
            "correct": entry["correct"],
            "is_today": offset == 0,
        })
    return days


def is_favorite(stats: dict[str, dict], card: Card) -> bool:
    if not isinstance(card, Card):
        return False
    record = (_as_stats(stats)).get(card.id)
    return _record_favorite(record)


def set_favorite(stats: dict[str, dict], card: Card,
                 favorite: bool) -> bool:
    """Persist a star on the card's stats record; returns new state.

    A junk card / non-dict stats map cannot persist anything:
    report the requested state without crashing (v3.8.1)."""
    if not isinstance(card, Card) or not isinstance(stats, dict):
        return _clean_bool(favorite)
    record = stats.get(card.id)
    if not isinstance(record, dict):
        record = _blank_record(card)
        stats[card.id] = record
    record["question"], record["answer"] = card.question, card.answer
    # v3.10.490: remove every spelling, or an alias left
    # behind resurrects the star on the next clean.
    _pop_favorite_keys(record)
    if _clean_bool(favorite):
        record["favorite"] = True
    return _clean_bool(favorite)


SUSPEND_DAYS = 7


def is_suspended_card(stats: dict[str, dict], card: Card) -> bool:
    if not isinstance(card, Card):
        return False
    return _is_suspended((_as_stats(stats)).get(card.id))


def set_suspended(stats: dict[str, dict], card: Card,
                  suspended: bool, now_ms: int | None = None) -> bool:
    """Park/unpark a card (desktop parity with mobile):
    suspended cards leave every practice scope until the
    user restores them manually — no expiry (v3.10.384).
    Legacy suspendedUntil values are ignored."""
    if not isinstance(card, Card) or not isinstance(stats, dict):
        return _clean_bool(suspended)
    record = stats.get(card.id)
    if not isinstance(record, dict):
        record = _blank_record(card)
        stats[card.id] = record
    record["question"], record["answer"] = card.question, card.answer
    if _clean_bool(suspended):
        record["suspended"] = True
        record.pop("suspendedUntil", None)
    else:
        record.pop("suspended", None)
        record.pop("suspendedUntil", None)
    return _clean_bool(suspended)


def restore_suspended(stats: dict[str, dict]) -> int:
    """Unpark every suspended card; returns how many."""
    count = 0
    if not isinstance(stats, dict):
        return 0
    for record in stats.values():
        if isinstance(record, dict) and _is_suspended(record):
            record.pop("suspended", None)
            record.pop("suspendedUntil", None)
            count += 1
    return count


def auto_restore_suspended(stats: dict[str, dict],
                           now_ms: int | None = None) -> int:
    """Deprecated no-op (v3.10.384): suspension has no expiry,
    so nothing ever auto-restores; legacy suspendedUntil is
    ignored. Kept for call-site compatibility."""
    return 0


# v3.5.9: starred-only practice.  The scope selector (all / due /
# missed / favorites / leeches) is the single source of truth for
# every practice mode, so "starred" is just one scope — these
# helpers name it explicitly for the quick entry + counts.
# v3.6.1 adds "mistakes" （錯題本）: recently-missed cards, weakest
# first, beside the starred scope with its own one-tap entry.
PRACTICE_SCOPES = ("all", "due", "missed", "favorites", "leeches",
                   "mistakes")

# v3.10.521: the starred scope written the way it reads
# — favorite / favourite(s) / starred / 收藏 / 收藏專練
# (the words on the chip and the quick entry) — used to
# heal to "all", so a hand-edited state or backup
# silently practised the whole deck instead of the
# starred cards.  Mobile cleanScope mirrors this.
_SCOPE_ALIASES = {
    "favorite": "favorites", "favourite": "favorites",
    "favourites": "favorites", "starred": "favorites",
    "收藏": "favorites", "收藏專練": "favorites",
}


def clean_scope(scope) -> str:
    """A practice scope, any spelling; junk means "all"."""
    if not isinstance(scope, str):
        return "all"
    folded = _backup_fold(scope)
    if folded in PRACTICE_SCOPES:
        return folded
    return _SCOPE_ALIASES.get(folded, "all")


def starred_cards(cards: list[Card],
                  stats: dict[str, dict]) -> list[Card]:
    """Starred cards only, deck order, each card once."""
    stats = _as_stats(stats)
    seen: set[str] = set()
    result = []
    for card in _only_cards(cards):
        card_id = card.id
        if card_id in seen:
            continue
        seen.add(card_id)
        rec = stats.get(card_id)
        if _record_favorite(rec):
            result.append(card)
    return result


def starred_summary(cards: list[Card],
                    stats: dict[str, dict]) -> dict:
    """{total, starred, fraction} with duplicate ids counted once."""
    unique = {card.id: card for card in _only_cards(cards)}
    stats = _as_stats(stats)
    starred = sum(1 for card in unique.values()
                  if is_favorite(stats, card))
    total = len(unique)
    return {"total": total, "starred": starred,
            "fraction": (starred / total) if total else 0.0}


def practice_scope_cards(cards: list[Card],
                         stats: dict[str, dict],
                         scope: str | None = "all",
                         today: date | None = None) -> list[Card]:
    """Cards for one practice scope; unknown scopes mean "all".

    An empty scope stays empty — callers must say so instead of
    silently practising the whole deck (v3.5.9 bug fix).
    """
    scope = clean_scope(scope)
    if scope == "all":
        stats = _as_stats(stats)
        return [c for c in _only_cards(cards)
                if not _clean_bool(
                    (stats.get(c.id) or {}).get("suspended"))]
    if scope == "mistakes":
        # Weakest first, not deck order — the book is a drill queue.
        return mistake_cards(_only_cards(cards), _as_stats(stats),
                             today=today)
    return filter_cards(
        list(cards or []), _as_stats(stats),
        due_only=(scope == "due"),
        missed_only=(scope == "missed"),
        favorites_only=(scope == "favorites"),
        leeches_only=(scope == "leeches"),
        today=today)


# ---------------------------------------------------------------------------
# v3.6.1: mistake book （錯題本） — an auto-collecting scope.
#
# A card enters when it is answered wrong.  One correct answer
# demotes it (score halves-ish via the decay below); two correct
# answers in a row graduate it out of the book entirely.  Ordering
# is weakest first so a one-tap session drills the worst cards
# before the nearly-fixed ones.  Records from before v3.6.1 have no
# recent_results: those fall back to the lifetime counters (wrong
# at least as often as right, or reps reset to 0 by a last Again),
# so existing users open the book and find their misses already in
# it — then real recent_results take over as they study.
# ---------------------------------------------------------------------------

MISTAKE_GRADUATE_STREAK = 2  # consecutive correct answers to leave


def _recent_results(rec) -> list[int]:
    rec = _as_rec(rec)
    best = _recent_entries(rec.get("recent_results"))
    if rec.keys() <= _RECORD_KEY_SET:
        return best
    # v3.10.517: the window under a look-alike key
    # (recentResults / full-width) is the same window —
    # cleaning canonicalises it, but raw sweeps (mistake
    # book, today picks, grading a raw record) read only
    # the exact key and the card sat out the book.  The
    # longest parsed window wins, like canonicalise.
    for key, value in rec.items():
        # v3.10.607 perf: canonical fields (right/reps
        # above all) cannot alias to the window; folding
        # them on every mistake/today sweep was the cost
        # counters and days already skip (v562/v592).
        if key not in _RECORD_KEY_SET and \
                _alias_key_maybe(key, "r") and \
                _canonical_record_key(key) == "recent_results":
            parsed = _recent_entries(value)
            if len(parsed) > len(best):
                best = parsed
    return best


def _last_wrong_text(rec) -> str:
    """last_wrong under any spelling (v3.10.517).

    Ranking read only the exact key, so a miss stamped
    LastWrong / full-width sorted as junk (last) on a
    score tie while cleaning would have kept the date.
    The exact usable date wins, else the first usable
    look-alike.  Mobile lastWrongKey mirrors this."""
    rec = _as_rec(rec)
    raw = rec.get("last_wrong")
    text = raw if type(raw) is str else \
        "" if raw is None else _scalar_text(raw)
    if text and _parse_day(text) is not None:
        return text
    if rec.keys() <= _RECORD_KEY_SET:
        return text
    for key, value in rec.items():
        # v3.10.607 perf: see _recent_results -- canonical
        # fields (last_reviewed/last above all) cannot
        # alias to last_wrong.
        if key not in _RECORD_KEY_SET and \
                _alias_key_maybe(key, "l") and \
                _canonical_record_key(key) == "last_wrong":
            cand = value if type(value) is str \
                else _scalar_text(value)
            if cand and _parse_day(cand) is not None:
                return cand
    return text


def mistake_score(rec: dict | None) -> float:
    """How strongly a card belongs in the mistake book (0 = out).

    Recent wrongs weigh most (newest = 1.0, decaying by age); each
    correct answer since the last wrong cuts the score, and
    MISTAKE_GRADUATE_STREAK correct in a row returns 0 (graduated).
    Legacy records without recent_results score from lifetime
    counters at a lower weight, so freshly-missed cards always
    outrank historical ones.
    """
    rec = _as_rec(rec)
    if not rec:
        return 0.0
    raw_recent = rec.get("recent_results")
    # Clean 0/1 window (the stored shape) reads in place
    # (v3.8.5: _recent_results rebuilt and re-filtered the
    # list for every card of every mistake sweep; set
    # membership is a C-level check and 0/1/bool/float
    # spellings all score identically below).
    if type(raw_recent) is list \
            and len(raw_recent) <= RECENT_RESULTS_MAX \
            and all(item in (0, 1) for item in raw_recent) \
            and (rec.keys() <= _RECORD_KEY_SET or not any(
                key not in _RECORD_KEY_SET
                and _alias_key_maybe(key, "r")
                and _canonical_record_key(key)
                == "recent_results"
                for key in rec)):
        # v3.10.607: the set() membership crashed on an
        # unhashable junk entry ([[0]]) instead of reading
        # the window, and the fast path ignored a longer
        # look-alike window _recent_results (and the
        # phone) plainly read -- a just-missed card scored
        # 0 beside its recentResults misses.  The alias
        # scan skips canonical fields, so a normal record
        # still reads in place.
        recent = raw_recent
    else:
        recent = _recent_results(rec)
    if recent:
        if 0 not in recent:
            return 0.0
        trailing_correct = 0
        for item in reversed(recent):
            if item:
                trailing_correct += 1
            else:
                break
        if trailing_correct >= MISTAKE_GRADUATE_STREAK:
            return 0.0
        score = 0.0
        for age, item in enumerate(reversed(recent)):
            if not item:
                score += 0.75 ** age
        # One correct answer demotes but does not graduate.
        return score * (0.5 ** trailing_correct)
    # v3.10.517: legacy counters under look-alike keys
    # (Right/Wrong/Reps) count too — raw sweeps read only
    # the exact keys, so a legacy miss written that way
    # never entered the book until a clean canonicalised.
    right, wrong, reps = _record_counts(rec)
    if not wrong:
        return 0.0
    if wrong >= right or reps == 0:
        return 0.4 + 0.1 * min(wrong, 6)
    return 0.0


def in_mistake_book(rec: dict | None) -> bool:
    return mistake_score(rec) > 0


def _mistake_ranked(cards: list[Card], stats: dict[str, dict],
                    limit: int | None = None,
                    today: date | None = None,
                    ) -> tuple[list[Card], int]:
    """(weakest-first mistake cards, total in book).

    ``limit`` keeps only the weakest ``limit`` via a bounded
    heap instead of sorting the whole book: today's session
    needs at most TODAY_MAX_SESSION of what can be thousands
    of mistake cards at 20,000-card scale, but still reports
    the full available count (v3.8.5).  Order is exactly
    mistake_cards' order either way."""
    stats = _as_stats(stats)
    seen: set[str] = set()
    ranked: list[tuple] = []
    for index, card in enumerate(_only_cards(cards)):
        card_id = card.id
        if card_id in seen:
            continue
        seen.add(card_id)
        rec = stats.get(card_id)
        if _is_suspended(rec):
            continue
        score = mistake_score(rec)
        if score <= 0:
            continue
        last_wrong = _last_wrong_text(rec)
        ranked.append((-score,
                       _neg_date_key(last_wrong, today),
                       index, card))
    total = len(ranked)
    if limit is not None and 0 <= limit < total:
        ranked = heapq.nsmallest(
            limit, ranked, key=lambda item: item[:3])
    else:
        ranked.sort(key=lambda item: item[:3])
    return [item[3] for item in ranked], total


def mistake_cards(cards: list[Card],
                  stats: dict[str, dict],
                  today: date | None = None) -> list[Card]:
    """Mistake-book cards, weakest first, each card once.

    Ties break by most recent miss, then deck order (stable).
    """
    return _mistake_ranked(cards, stats, today=today)[0]


def _neg_date_key(day: str, today: date | None = None) -> tuple:
    """Sort key putting newer ISO dates first; junk dates last.

    v3.10.470: a future last_wrong (clock skew, a backup from
    another timezone) used to sort ahead of every real miss —
    a card stamped 2999-01-01 jumped the whole queue on a
    score tie.  Future days do not count yet (v3.10.463), so
    the stamp caps at today: as new as a real miss today,
    never newer.  Mobile lastWrongKey mirrors this."""
    parsed = _parse_day(day)
    if parsed is None:
        return (1, 0)
    cap = _clean_today(today)
    if parsed > cap:
        parsed = cap
    return (0, -parsed.toordinal())


def mistake_summary(cards: list[Card],
                    stats: dict[str, dict]) -> dict:
    """{total, mistakes, fraction} with duplicate ids counted once."""
    unique = {card.id: card for card in _only_cards(cards)}
    stats = _as_stats(stats)
    mistakes = sum(1 for card in unique.values()
                   if in_mistake_book(stats.get(card.id))
                   and not _is_suspended(stats.get(card.id)))
    total = len(unique)
    return {"total": total, "mistakes": mistakes,
            "fraction": (mistakes / total) if total else 0.0}


_FULLWIDTH = {cp: cp - 0xFEE0 for cp in range(0xFF01, 0xFF5F)}
_FULLWIDTH[0x3000] = 0x20

# v3.10.460: letters with no decomposition that people type
# without the special letter (æ -> ae), katakana folded to
# hiragana (カタカナ found by かたかな), and joining marks
# dropped so don't / don’t / dont and well-known / wellknown
# are one word to search.  Zero-width characters copied from
# a web page are dropped too.  Mobile searchFold mirrors this.
# v3.10.507: half-width katakana (ｶﾀｶﾅ, ｶﾞ) is the same
# word as カタカナ / かたかな, a Hebrew final letter is its
# ordinary letter, and look-alike apostrophes / hyphens, a
# small ＃ and the Arabic tatweel stretcher join or read the
# same way.
_SEARCH_FOLD_EXTRA = {
    ord("æ"): "ae", ord("œ"): "oe", ord("ø"): "o",
    ord("đ"): "d", ord("ł"): "l", ord("þ"): "th",
    ord("ð"): "d",
    0x30F7: "わ", 0x30F8: "ゐ", 0x30F9: "ゑ", 0x30FA: "を",
    0x05DA: "כ", 0x05DD: "מ", 0x05DF: "נ", 0x05E3: "פ",
    0x05E5: "צ", 0x0671: "ا", 0xFE5F: "#",
}
_SEARCH_FOLD_EXTRA.update(
    {cp: cp - 0x60 for cp in range(0x30A1, 0x30F7)})
for _cp in range(0xFF61, 0xFFA0):
    # Half-width kana/punctuation only (not general NFKC):
    # ｶ -> か directly, ﾞ/ﾟ stay combining marks so the
    # final NFC in _search_fold composes ｶﾞ -> が.
    _SEARCH_FOLD_EXTRA[_cp] = "".join(
        chr(ord(_ch) - 0x60)
        if 0x30A1 <= ord(_ch) <= 0x30F6 else _ch
        for _ch in unicodedata.normalize("NFKC", chr(_cp)))
for _cp in (0x27, 0x2018, 0x2019, 0x02BC, 0x2D, 0x2010,
            0x2011, 0x2012, 0x2013, 0x2014, 0x2015, 0x2212,
            0x5F, 0x00AD, 0x200B, 0x200C, 0x200D, 0xFEFF,
            0x60, 0xB4, 0x2032, 0x02BB, 0x02B9, 0x02C8,
            0xFE58, 0xFE63, 0x2043, 0x0640):
    _SEARCH_FOLD_EXTRA[_cp] = None
del _cp
# v3.10.552: invisible format marks copied with the word
# (word joiner, bidi controls/isolates, Arabic letter mark,
# variation selectors, interlinear annotation anchors, the
# keycap combiner) and an emoji's skin-tone modifier are
# not part of the word a person typed: ❤️ found nothing on
# a ❤ card, 👋🏽 nothing on a 👋 card, and apple<2060>pie
# was not applepie.  Greek koronis/psili standalones join
# like the apostrophes they look like.  Mobile mirrors.
for _cp in (0x061C, 0x180E, 0x20E3, 0x02BE, 0x1FBD, 0x1FBF,
            0x1FCD, 0x1FCE, 0x1FDD, 0x1FDE, 0x1FED, 0x1FEE,
            0x1FFD):
    _SEARCH_FOLD_EXTRA[_cp] = None
for _lo, _hi in ((0x202A, 0x202F), (0x2060, 0x2065),
                 (0x2066, 0x206A), (0xFE00, 0xFE10),
                 (0xFFF9, 0xFFFC), (0x1F3FB, 0x1F400),
                 (0xE0100, 0xE01F0)):
    for _cp in range(_lo, _hi):
        _SEARCH_FOLD_EXTRA[_cp] = None
del _cp, _lo, _hi
# v3.10.552: a digit is the same digit in any script
# (١٢٣ / १२३ / ๑๒๓ read as 123) and raised or lowered
# (x², H₂O read as x2, H2O); circled ① and ㎡ still do
# not read as 1 / m2 (no general NFKC).  Zero points of
# the decimal-digit blocks; mobile mirrors the list.
_SEARCH_DIGIT_ZEROS = (
    0x0660, 0x06F0, 0x07C0, 0x0966, 0x09E6, 0x0A66, 0x0AE6,
    0x0B66, 0x0BE6, 0x0C66, 0x0CE6, 0x0D66, 0x0DE6, 0x0E50,
    0x0ED0, 0x0F20, 0x1040, 0x1090, 0x17E0, 0x1810, 0x1946,
    0x19D0, 0x1A80, 0x1A90, 0x1B50, 0x1BB0, 0x1C40, 0x1C50,
    0xA620, 0xA8D0, 0xA900, 0xA9D0, 0xA9F0, 0xAA50, 0xABF0,
    0x104A0, 0x10D30, 0x11066, 0x110F0, 0x11136, 0x111D0,
    0x112F0, 0x11450, 0x114D0, 0x11650, 0x116C0, 0x11730,
    0x118E0, 0x11950, 0x11C50, 0x11D50, 0x11DA0, 0x11F50,
    0x16A60, 0x16AC0, 0x16B50, 0x1D7CE, 0x1D7D8, 0x1D7E2,
    0x1D7EC, 0x1D7F6, 0x1E140, 0x1E2F0)
for _zero in _SEARCH_DIGIT_ZEROS:
    for _digit in range(10):
        _SEARCH_FOLD_EXTRA[_zero + _digit] = str(_digit)
for _digit, _cp in enumerate(
        (0x2070, 0x00B9, 0x00B2, 0x00B3, 0x2074, 0x2075,
         0x2076, 0x2077, 0x2078, 0x2079)):
    _SEARCH_FOLD_EXTRA[_cp] = str(_digit)
    _SEARCH_FOLD_EXTRA[0x2080 + _digit] = str(_digit)
del _zero, _digit, _cp
# v3.10.552: a thousands comma and a date's / or . are
# the same number/date however they are punctuated
# (1,000 is 1000, 2026/12/31 is 2026-12-31 — the hyphen
# already joins); a plain pair comma (10,20) and a
# decimal point (3.14) stay literal.  Mobile mirrors.
_SEARCH_THOUSANDS_RE = re.compile(
    r"(?<=\d),(?=\d{3}(?:,\d{3})*(?:\D|$))")
_SEARCH_DATE_YMD_RE = re.compile(
    r"(?<!\d)(\d{4})[/.](\d{1,2})[/.](\d{1,2})(?!\d)")
_SEARCH_DATE_DMY_RE = re.compile(
    r"(?<!\d)(\d{1,2})[/.](\d{1,2})[/.](\d{4})(?!\d)")
# v3.10.566: a vulgar fraction reads as the fraction typed
# (\u00bd is 1/2, \u215c is 3/8) and a spaced slash between
# digits is the same fraction (1 / 2 is 1/2); a dot between
# letters joins like a hyphen (node.js is nodejs, U.S.A. is
# usa) while a decimal point stays (3.14 is not 314).
# Mobile mirrors.
_SEARCH_FRACTIONS = {
    0xBC: "1/4", 0xBD: "1/2", 0xBE: "3/4", 0x2150: "1/7",
    0x2151: "1/9", 0x2152: "1/10", 0x2153: "1/3",
    0x2154: "2/3", 0x2155: "1/5", 0x2156: "2/5",
    0x2157: "3/5", 0x2158: "4/5", 0x2159: "1/6",
    0x215A: "5/6", 0x215B: "1/8", 0x215C: "3/8",
    0x215D: "5/8", 0x215E: "7/8", 0x215F: "1/",
    0x2189: "0/3"}
_SEARCH_FOLD_EXTRA.update(_SEARCH_FRACTIONS)
# v3.10.581: a math symbol reads as the keys a person
# types for it (3×4 is 3x4, 12÷3 is 12/3, ≤ is <=,
# √9 is sqrt9, π is pi), so the card written with
# the symbol is found from a plain keyboard and the
# other way round.  Mobile mirrors.
_SEARCH_FOLD_EXTRA.update({
    0xD7: "x", 0x2715: "x", 0x2716: "x", 0x2217: "x",
    0xF7: "/", 0x2215: "/", 0x2044: "/",
    0x2264: "<=", 0x2265: ">=", 0x2260: "!=",
    0x2248: "~=", 0x221A: "sqrt",
    0x221E: "infinity"})
# v3.10.596: a Greek letter reads as the name typed
# for it (alpha finds the alpha card, theta the angle
# card), like pi already did; plus-minus and the
# degree sign read as typed too (+-5, 25 deg C).
# Mobile mirrors.
_SEARCH_FOLD_EXTRA.update({
    0x03B1: "alpha",
    0x03B2: "beta",
    0x03B3: "gamma",
    0x03B4: "delta",
    0x03B5: "epsilon",
    0x03B6: "zeta",
    0x03B7: "eta",
    0x03B8: "theta",
    0x03B9: "iota",
    0x03BA: "kappa",
    0x03BB: "lambda",
    0x03BC: "mu",
    0x03BD: "nu",
    0x03BE: "xi",
    0x03BF: "omicron",
    0x03C0: "pi",
    0x03C1: "rho",
    0x03C3: "sigma",
    0x03C4: "tau",
    0x03C5: "upsilon",
    0x03C6: "phi",
    0x03C7: "chi",
    0x03C8: "psi",
    0x03C9: "omega",
    0xB1: "+-", 0x2213: "-+", 0xB0: "deg",
    0x2103: "degc", 0x2109: "degf"})
# v3.10.622: an arrow reads as the keys typed for it
# (apple -> 蘋果 finds the apple → 蘋果 card, a => b
# the a ⇒ b card), like paste split already reads both
# spellings; the typed hyphen arrows are protected in
# _search_fold so the joining-hyphen drop cannot eat
# them (a->b folded to a>b and found nothing).
# Mobile mirrors.
_SEARCH_FOLD_EXTRA.update({
    0x2192: "->", 0x2190: "<-", 0x2194: "<->",
    0x21D2: "=>", 0x21D4: "<=>"})
# v3.10.581: a typed star / middle dot between plain
# letters or digits is the multiplication sign too
# (3*4, 3·4, a*b); a dot between CJK names is not.
_SEARCH_MATH_STAR_RE = re.compile(
    r"(?<=[0-9a-z])[*\u00b7\u2219\u2022](?=[0-9a-z])")
_SEARCH_LETTER_DOT_RE = re.compile(
    r"(?<=[^\W\d_])\.(?=[^\W\d_])")
_SEARCH_SPACED_SLASH_RE = re.compile(r"(?<=\d)\s*/\s*(?=\d)")
# Combining diacritics (U+0300–U+036F) plus the optional
# vowel/cantillation marks people leave out when typing
# Hebrew, Arabic and Syriac: café is found by cafe and
# שָׁלוֹם by שלום, but Indic vowel signs and other
# scripts' essential marks are never stripped (v3.10.507).
_SEARCH_DIACRITIC_RE = re.compile(
    "[\u0300-\u036f\u0591-\u05bd\u05bf\u05c1-\u05c2"
    "\u05c4-\u05c7\u064b-\u065f\u0670\u06d6-\u06dc"
    "\u06df-\u06e4\u06e7-\u06e8\u06ea-\u06ed"
    "\u0730-\u074a]")


# v3.10.612: a negated math symbol keeps its negation.
# The slash in \u2260 / \u226e / \u2209 is a combining mark
# (U+0338) once decomposed, so the accent strip below used
# to eat it: a \u2260 b folded to "a = b" (searching a=b
# found the not-equal card) and a!=b found nothing, the
# exact opposite of the v3.10.581 typed form.  Each negated
# symbol now reads as ! plus its plain symbol before the
# strip, and a decomposed base + slash reads the same;
# \u00f8 still folds to o (its slash is part of the letter,
# and o is not a negation base).  Mobile mirrors.
_SEARCH_NEGATED = {
    0x219A: "!←", 0x219B: "!→", 0x21AE: "!↔", 0x21CD: "!⇐",
    0x21CE: "!⇔", 0x21CF: "!⇒", 0x2204: "!∃", 0x2209: "!∈",
    0x220C: "!∋", 0x2224: "!∣", 0x2226: "!∥", 0x2241: "!∼",
    0x2244: "!≃", 0x2247: "!≅", 0x2249: "!≈", 0x2260: "!=",
    0x2262: "!≡", 0x226D: "!≍", 0x226E: "!<", 0x226F: "!>",
    0x2270: "!≤", 0x2271: "!≥", 0x2274: "!≲", 0x2275: "!≳",
    0x2278: "!≶", 0x2279: "!≷", 0x2280: "!≺", 0x2281: "!≻",
    0x2284: "!⊂", 0x2285: "!⊃", 0x2288: "!⊆", 0x2289: "!⊇",
    0x22AC: "!⊢", 0x22AD: "!⊨", 0x22AE: "!⊩", 0x22AF: "!⊫",
    0x22E0: "!≼", 0x22E1: "!≽", 0x22E2: "!⊑", 0x22E3: "!⊒",
    0x22EA: "!⊲", 0x22EB: "!⊳", 0x22EC: "!⊴", 0x22ED: "!⊵",
    0x2ADC: "!⫝",
}
_SEARCH_NEGATION_RE = re.compile(
    "([←→↔⇐⇔⇒∃∈∋∣∥∼≃≅≈=≡≍<>≤≥≲≳≶≷≺≻⊂⊃⊆⊇⊢⊨⊩⊫≼≽⊑⊒⊲⊳⊴⊵⫝])\u0338")


# v3.10.577: plain text (ASCII without the joining /
# number punctuation, CJK, hiragana, Hangul) folds by
# case alone — none of the script rules below can touch
# it — so it skips every normalize/translate/regex pass.
# First search over a 10,000-card deck folded every card
# through all of them (~290ms locally; the phone paid
# ~260ms in its forty-odd replaces).  Anything else
# takes the full fold, with identical results.  Mobile
# searchFold mirrors this fast path.
# v3.10.626: inf and sqrt(9) typed the plain way find
# the symbol card (inf is \u221e, sqrt(9) / sqrt 9 is
# \u221a9), like typed-answer grading already reads
# them; info and a bare sqrt are unchanged.  The plain
# fast path must not skip these spellings.
# Mobile mirrors.
_SEARCH_INF_RE = re.compile(
    r"(?<![a-z])inf(?![a-z])")
_SEARCH_SQRT_RE = re.compile(
    r"(?<![a-z])sqrt(?:\s*\(\s*|\s+)(?=[0-9a-z(])")
_SEARCH_FOLD_PLAIN_RE = re.compile(
    r"\A[\x00-\x26\x28-\x29\x2b\x30-\x5e\x61-\x7f"
    r"\u3001\u3002\u3008-\u3011\u3014-\u301f"
    r"\u3041-\u3096\u309d-\u309f\u30fb"
    r"\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7a3"
    r"\U00020000-\U0002a6df\U0002a700-\U0002b73f"
    r"\U0002b740-\U0002b81f\U0002b820-\U0002ceaf"
    r"\U0002ceb0-\U0002ebef\U00030000-\U0003134f]*\Z")


def _search_fold(text: str) -> str:
    """Fold text for search matching (v3.10.384, v3.10.460).

    NFC composes decomposed accents and full-width ASCII
    folds to half-width (an IME left in full-width mode typed
    ａｐｐｌｅ and found nothing), then casefold.  Accents are
    then dropped (cafe finds café — nobody types the accent
    on a phone keyboard), katakana folds to hiragana, and
    apostrophes / hyphens / underscores join instead of
    splitting (don't, don’t and dont match; e-mail matches
    email).  Deliberately not NFKC: searching "1" must not
    match ① and "m2" must not match ㎡.  Mobile searchFold
    mirrors this plus the casefold expansions JS toLowerCase
    lacks (ß, final sigma, ligatures).

    v3.10.507: half-width katakana reads as katakana then
    hiragana (ｶﾞ composes to が in the final NFC), Hebrew
    final letters read as their ordinary letter, optional
    Hebrew/Arabic/Syriac vowel marks drop like accents, and
    look-alike apostrophes, hyphens, a small ＃ and the
    Arabic tatweel read the same as the plain spelling.

    v3.10.552: invisible format marks, variation selectors
    and emoji skin tones drop (❤️ is ❤, 👋🏽 is 👋), a
    digit reads the same in any script or raised/lowered
    (١٢٣ is 123, H₂O is H2O), and a thousands comma or a
    date's / or . reads as the plain number/date (1,000
    is 1000, 2026/12/31 is 2026-12-31).

    v3.10.566: a vulgar fraction is the fraction typed
    (½ is 1/2), a spaced slash between digits joins
    (1 / 2 is 1/2), and a dot between letters joins like
    a hyphen (node.js is nodejs, U.S.A. is usa) while a
    decimal point stays literal.

    v3.10.581: a math symbol reads as the keys typed
    for it (3×4 is 3x4 and 3*4, 12÷3 is 12/3, ≤ is <=,
    √9 is sqrt9, π is pi).

    v3.10.596: Greek letters read as their typed
    names (alpha, theta, omega), ± as +-, and °
    as deg (25 deg C finds the 25°C card).

    v3.10.612: a negated symbol keeps its negation
    (≠ is !=, ≮ is !<, ∉ is !∈) instead of folding
    to the plain symbol it negates.

    v3.10.622: an arrow reads as typed (-> is →,
    => is ⇒, <-> is ↔), so a plain keyboard finds
    the arrow card and the other way round.

    v3.10.626: inf is infinity and sqrt(9) / sqrt 9
    is sqrt9, so the plain spelling finds the
    symbol card and the other way round.
    """
    if _SEARCH_FOLD_PLAIN_RE.match(text) and not (
            _SEARCH_INF_RE.search(text.casefold())
            or _SEARCH_SQRT_RE.search(text.casefold())):
        return text.casefold()
    text = unicodedata.normalize("NFC", text) \
        .translate(_FULLWIDTH).casefold()
    # v3.10.596: typed +- is the plus-minus sign, not a
    # joining hyphen to drop (+-5 finds the ±5 card).
    text = text.replace("+-", "±").replace("-+", "∓")
    # v3.10.622: typed hyphen arrows are arrows, not a
    # joining hyphen to drop (a->b is a→b, not a>b);
    # _SEARCH_FOLD_EXTRA folds the symbol back to the
    # typed spelling, so both read the same.
    text = (text.replace("<->", "↔")
            .replace("->", "→").replace("<-", "←"))
    text = text.translate(_SEARCH_NEGATED)
    text = unicodedata.normalize("NFD", text)
    text = _SEARCH_NEGATION_RE.sub(r"!\1", text)
    text = _SEARCH_DIACRITIC_RE.sub("", text)
    text = unicodedata.normalize(
        "NFC",
        unicodedata.normalize("NFC", text)
        .translate(_SEARCH_FOLD_EXTRA))
    # v3.10.626: inf / sqrt(9) read as the symbol's
    # typed form (infinity / sqrt9).  Mobile mirrors.
    text = _SEARCH_SQRT_RE.sub(
        "sqrt", _SEARCH_INF_RE.sub("infinity", text))
    text = _SEARCH_THOUSANDS_RE.sub("", text)
    text = _SEARCH_DATE_YMD_RE.sub(r"\1\2\3", text)
    text = _SEARCH_DATE_DMY_RE.sub(r"\1\2\3", text)
    text = _SEARCH_LETTER_DOT_RE.sub("", text)
    text = _SEARCH_MATH_STAR_RE.sub("x", text)
    return _SEARCH_SPACED_SLASH_RE.sub("/", text)


# Punctuation people wrap a word in when they copy it from a
# sentence ("apple,", "「蘋果」", "#body,") — trimmed from the
# edges of each search token (v3.10.428) so the word itself
# still finds its card.  Internal punctuation stays ("3.14",
# "don't", "12:30"), and "#" / "+" stay so #tag and C++ keep
# their meaning.  Mobile searchTokens mirrors this set.
_SEARCH_TOKEN_TRIM = (
    ",.;:!?，。；：！？、·…\"'“”‘’「」『』《》〈〉"
    "()[]{}<>|/\\-–—_~`*")


def _search_tokens(query: str) -> list[str]:
    """Folded query tokens with edge punctuation trimmed.

    v3.10.507: keywords separated the Chinese way
    (apple，banana, 蘋果、香蕉, #food；apple) are separate
    keywords, not one glued token that matches nothing.
    An ASCII comma stays literal, so 10,20 is still one
    token, and **apple** copied with its emphasis marks
    trims to apple.
    """
    tokens = []
    for raw in re.sub(r"[，、；]", " ", query).split():
        folded = _search_fold(raw)
        # v3.10.622: an arrow alone is a keyword, not
        # edge punctuation to trim away (-> / =>).
        # v3.10.629: a comparison / plus-minus / approx
        # alone is a keyword too — trimming != / <= / ~=
        # to "=" (and +- to "+") matched every card with
        # an equals sign, and !< / !> trimmed to nothing.
        token = folded if folded in (
            "->", "<-", "<->", "=>", "<=>",
            "!=", "<=", ">=", "+-", "~=",
            "!<", "!>") else \
            folded.strip(_SEARCH_TOKEN_TRIM)
        if token:
            tokens.append(token)
    return tokens


def _search_text(text) -> str:
    """Card text as a person sees it, for searching (v3.10.428).

    Invisible syntax used to be searchable: "occ" or the
    rectangle coordinates found every photo-cover card, "c1"
    found every cloze card, and a link's URL matched even
    though only its label shows.  Now the cover keeps only
    its label, a cloze keeps its answer and hint words, and
    a link keeps only its label — the words on the card are
    what search matches.  Mobile searchText mirrors this.

    v3.10.507: a photo's description (its alt text, what a
    screen reader reads) is a word on the card too — it was
    stripped with the picture, so "red" never found the
    red-apple photo while a cover label did match; the
    picture's file path still never matches.  And syntax
    inside code is the lesson itself, literal text a person
    reads (a card teaching ``{{c1::Paris}}`` or
    ``![cat](...)``), so code spans and fenced blocks stay
    literal instead of having their invisible parts removed
    as if they were live markup.
    """
    text = _scalar_text(text)
    if "{{" not in text and "![" not in text \
            and "](" not in text and "`" not in text \
            and "~~~" not in text:
        return text
    prose_lines: list[str] = []
    code_lines: list[str] = []
    in_fence = False
    for line in text.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")) \
                and stripped[:3] not in stripped[3:]:
            in_fence = not in_fence
            continue
        (code_lines if in_fence else prose_lines).append(line)
    prose = "\n".join(prose_lines)

    def keep_code(match: re.Match) -> str:
        code_lines.append(match.group(1))
        return " "

    prose = re.sub(r"`([^`\n]+)`", keep_code, prose)
    spans = _image_spans(prose)
    if spans:
        out: list[str] = []
        pos = 0
        for start, end, alt, _path in spans:
            out.append(prose[pos:start])
            out.append(f" {alt} ")
            pos = end
        out.append(prose[pos:])
        prose = "".join(out)
    prose = _OCCLUSION_RE.sub(
        lambda m: f" {m.group(5) or ''} ", prose)

    def cloze_words(content: str) -> str:
        content = content.strip()
        if content.lower().startswith("occ:"):
            return " "  # malformed cover syntax, not words
        content = re.sub(r"^c\d+\s*::", "", content,
                         flags=re.IGNORECASE)
        return " " + content.replace("::", " ") + " "

    prose = _sub_cloze(prose, cloze_words)
    prose = _sub_md_links(prose)
    if code_lines:
        prose += "\n" + "\n".join(code_lines)
    return prose


def search_cards(cards: list[Card], query: str) -> list[Card]:
    """Cards whose question, answer, hint or tags match every token.

    Case-insensitive substring search; ``#tag`` tokens match
    that exact tag only (v3.10.460: #body used to also match
    a #bodybuilding tag and #數 a #數學 tag, by substring),
    a lone ``#`` matches cards that have any tag, and only
    the words a person sees are searched — image,
    cover and cloze syntax and link URLs never match, while a
    cover label and cloze answer still do (v3.10.428).  Edge
    punctuation on a token ("apple,", "「蘋果」") is trimmed.
    An empty query returns every card (browse mode); a query
    of pure punctuation (other than a lone ``#``) matches
    nothing.  ``cards=None``
    and a non-text query heal like the other filters (v3.7.9):
    no cards in, no cards out; junk query text is no query.
    The hint is searched too, matching the mobile browser —
    core used to miss cards the phone found by their hint.

    Perf (v3.7.9, 20,000 cards): tokens are de-duplicated and
    tried longest-first (the rare token usually fails fastest),
    the single-token case skips the ``all()`` generator, and the
    cache key keeps a *list* copy of the tags so validation is
    one C-level list compare instead of building a fresh tuple
    per card per keystroke.  Warm search ~18 ms -> ~6 ms.
    """
    cards = _only_cards(cards)
    if not isinstance(query, str):
        query = _scalar_text(query)
    tokens = list(dict.fromkeys(_search_tokens(query)))
    if not tokens:
        return cards if not query.strip() else []
    result: list[Card] = []
    append = result.append

    def matches(haystack, tagset) -> bool:
        # v3.10.566: "#math 101" as shown on the card is
        # the multi-word tag, so a # token may consume the
        # plain words after it when they join into a tag
        # the card carries; otherwise each token must
        # match on its own (#math alone is not #math101,
        # and "#food apple" still means tag + keyword
        # when no "food apple" tag exists).
        # v3.10.581: reachable positions, not recursion —
        # a pasted query of thousands of matching words
        # used to blow the recursion limit and crash the
        # search instead of answering it.  Joins stop at
        # the longest tag, so a long query stays linear.
        longest = max((len(tag) for tag in tagset),
                      default=0)
        reachable = [False] * (len(tokens) + 1)
        reachable[0] = True
        for at, token in enumerate(tokens):
            if not reachable[at]:
                continue
            if token == "#":
                if tagset:
                    reachable[at + 1] = True
            elif token.startswith("#"):
                if token in tagset:
                    reachable[at + 1] = True
                joined = token
                for nxt in range(at + 1, len(tokens)):
                    if tokens[nxt].startswith("#"):
                        break
                    joined += tokens[nxt]
                    if len(joined) > longest:
                        break
                    if joined in tagset:
                        reachable[nxt + 1] = True
            elif token in haystack:
                reachable[at + 1] = True
        return reachable[len(tokens)]

    for card in cards:
        cached = card._search_cache
        if cached is not None and len(cached) > 5 \
                and cached[0] == card.question \
                and cached[1] == card.answer \
                and cached[2] == card.hint \
                and cached[3] == card.tags:
            haystack, tagset = cached[4], cached[5]
        else:
            question = _search_text(card.question)
            answer = _search_text(card.answer)
            hint = _search_text(card.hint or "")
            tags = card.tags or []
            try:
                haystack = (f"{question} {answer} {hint} "
                            f"{' '.join('#' + tag for tag in tags)} "
                            f"{' '.join(tags)}") \
                    if tags else \
                    f"{question} {answer} {hint}"
            except TypeError:  # junk non-text tag in a hand-built card
                tags = [_scalar_text(tag) for tag in tags]
                haystack = (f"{question} {answer} {hint} "
                            f"{' '.join('#' + tag for tag in tags)} "
                            f"{' '.join(tags)}")
            haystack = _search_fold(haystack)
            # v3.10.460: a space-free copy too, so the joined
            # token from well-known finds "well known" (and
            # applepie finds "apple pie").
            haystack += " " + "".join(haystack.split())
            # v3.10.566: a multi-word tag ("Math 101", shown
            # as #MATH 101) also reads joined (#math101 /
            # #math-101), and "#math 101" typed as shown
            # consumes the following words in the matcher
            # below; #math alone still is not that tag.
            tagset = frozenset(
                form for tag in tags
                if (folded := _search_fold(
                    _scalar_text(tag)).lstrip("#"))
                for form in ("#" + folded,
                             "#" + "".join(folded.split())))
            card._search_cache = (card.question, card.answer,
                                  card.hint, list(card.tags or []),
                                  haystack, tagset)
        if matches(haystack, tagset):
            append(card)
    return result


def dashboard_stats(cards: list[Card], stats: dict[str, dict],
                    daily: dict[str, dict] | None = None,
                    today: date | None = None,
                    _alias_stats=_ALIAS_UNSET) -> dict:
    """Home-screen summary: due today, totals, accuracy, streak."""
    today = _clean_today(today)
    daily = daily or {}
    stats = _as_stats(stats)
    # v3.6.1: duplicate ids count once.  v3.7.2: one pass over the
    # unique cards (was six generator passes re-hashing/re-parsing
    # per metric — the 5000-card dashboard hot spot).
    seen: set[str] = set()
    total = due = reviewed_cards = favorites = leeches = 0
    right = wrong = 0
    today_iso = today.isoformat()
    # v3.10.528: a look-alike stats key is the same card
    # here too, like Learn (v3.10.513) and the badges.
    alias_stats = _alias_stats_index(stats) \
        if _alias_stats is _ALIAS_UNSET else _alias_stats
    for card in _only_cards(cards):
        cid = card.id
        if cid in seen:
            continue
        seen.add(cid)
        total += 1
        rec = _stats_record(stats, alias_stats, cid)
        record = rec if isinstance(rec, dict) else {}
        raw_right, raw_wrong = _raw_counts(record)
        right += raw_right if raw_right > 0 else 0
        wrong += raw_wrong if raw_wrong > 0 else 0
        if _is_due(rec, today, today_iso) \
                and not _is_suspended(rec):
            due += 1
        if record:
            if _record_day(rec, "last_reviewed", "last"):
                reviewed_cards += 1
            if _record_favorite(rec):
                favorites += 1
            # is_leech(rec), reusing the counters above
            # (clamped >= 0, exactly as is_leech reads them).
            ease = rec.get("ease", DEFAULT_EASE)
            if raw_wrong >= LEECH_WRONG_THRESHOLD \
                    or (max(0, raw_right) + max(0, raw_wrong) >= 3
                        and (ease if type(ease) is float
                             and ease == ease
                             else _safe_float(ease, DEFAULT_EASE))
                        <= LEECH_EASE_THRESHOLD):
                leeches += 1
    return {
        "total": total,
        "due": due,
        "reviewed_cards": reviewed_cards,
        "favorites": favorites,
        "leeches": leeches,
        "right": right,
        "wrong": wrong,
        "accuracy": (right / (right + wrong)) if (right + wrong) else 0.0,
        # v3.10.508: cleaned map, like last_n_days — a
        # look-alike spelling of today read as zero here.
        "today_reviewed": _daily_entry(
            _clean_daily(daily), today.isoformat())["reviewed"],
        "streak_days": study_streak_days(daily, today),
        "week": last_n_days(daily, 7, today),
    }


def _early_due(rec: dict, today: date) -> date | None:
    """The due day when a review lands before it (v3.10.484).

    Practising ahead (all / missed / favourite scopes show
    not-yet-due cards) used to move the schedule on every
    passing grade: SM-2 multiplied the interval daily
    (6 -> 15 -> 38 -> 95 days in four early Goods), so a
    week of early practice vanished the card for months —
    the same cramming the same-day freeze exists to stop,
    stretched across days.  FSRS pushed the due day out
    daily too, so a card practised ahead never came due.
    A passing grade before the due day now counts as
    practice only; the schedule waits for the due day.
    A missing/junk due heals from last review + interval.
    """
    due = _parse_day(rec.get("due"))
    if due is None:
        last = _parse_day(rec.get("last_reviewed")) or \
            _parse_day(rec.get("last"))
        interval = min(36500, max(
            0, _safe_int(rec.get("interval", 0))))
        if last is not None and interval > 0:
            due = _shift_day(last, interval)
    return due if due is not None and due > today else None


def days_until_due(rec, today: date | None = None) -> int:
    """Days until the card actually comes back (v3.10.484).

    The interval field is the gap the schedule set, which
    is not the wait left when a card was practised ahead
    (interval 6, due tomorrow): grade previews and the
    after-grade note read this, so they never promise
    "6 天後" for a card returning tomorrow.
    """
    today = _clean_today(today)
    due = _parse_day(rec.get("due")) \
        if isinstance(rec, dict) else None
    if due is not None and due > today:
        return (due - today).days
    interval = _safe_int(rec.get("interval", 0)) \
        if isinstance(rec, dict) else 0
    return max(1, interval)


def sm2_update(rec: dict, grade: int, today: date | None = None) -> dict:
    """Apply one SM-2 review. Grade: 1 Again, 2 Hard, 3 Good, 4 Easy.

    A junk grade raises ValueError and leaves ``rec`` untouched —
    it never silently becomes Good (v3.7.6).

    Same-day repeats do not inflate the schedule (v3.7.6): only
    the first review of a day moves reps/interval/ease.  Cramming
    Good/Easy ten times in one sitting used to walk the interval
    1 -> 6 -> 15 -> 38... days, so the card vanished for a month
    on one afternoon's practice.  A same-day repeat still counts
    as practice (right/wrong, recent_results for the mistake
    book), and a same-day Again still resets the schedule — a
    miss is real evidence — but repeated Again presses do not
    keep tanking the ease either.
    """
    grade = _validate_grade(grade)
    if not isinstance(rec, dict):
        rec = {}  # junk record heals to a fresh one (v3.8.1)
    today = _clean_today(today)
    _, quality = GRADES[grade]
    # v3.6.2 regression fix: a legacy record (no recent_results)
    # that legacy inference puts in the mistake book must demote
    # on its first correct answer, not graduate instantly — seed
    # the window with the historical miss it represents.  Capture
    # this before the counters below move.
    _legacy_in_book = (not _recent_results(rec)
                       and mistake_score(rec) > 0)
    today_iso = today.isoformat()
    same_day = today in (_parse_day(rec.get("last_reviewed")),
                         _parse_day(rec.get("last")))
    old_reps = max(0, _safe_int(rec.get("reps", 0)))
    old_interval = max(0, _safe_int(rec.get("interval", 0)))
    ease = _safe_float(rec.get("ease", DEFAULT_EASE), DEFAULT_EASE)
    ease = min(10.0, max(MIN_EASE, ease))
    # Ease moves on the day's first review; a same-day Again that
    # resets a progressed schedule also moves it (once — after the
    # reset reps/interval are 0/1, so further presses do not).
    lapse_today = _parse_day(rec.get("lapse_day")) == today
    # v3.10.484: a passing grade before the due day is
    # practice only — ease/reps/interval/due wait (Again
    # still resets: a miss is real evidence whenever).
    early_due = _early_due(rec, today) \
        if quality >= 3 and not same_day \
        and (old_reps > 0 or old_interval > 0) else None
    if early_due is None and (
            not same_day or (quality < 3 and not lapse_today
                             and (old_reps > 0
                                  or old_interval > 1))):
        ease = min(10.0, max(MIN_EASE, ease + (
            0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))))
    rec["ease"] = round(ease, 3)

    if quality < 3:
        rec["lapse_day"] = today_iso
        rec["reps"] = 0
        rec["interval"] = 1
        rec["wrong"] = max(0, _safe_int(rec.get("wrong", 0))) + 1
        rec["due"] = _shift_day(today, 1).isoformat()
    elif same_day:
        # Freeze the schedule: keep reps/interval/due as the day's
        # first review set them.  A record with no progression yet
        # (reps 0, e.g. after an Again earlier today) takes the
        # first step only, never more.
        rec["reps"] = old_reps if old_reps > 0 else 1
        rec["interval"] = min(36500, max(1, old_interval))
        parsed_due = _parse_day(rec.get("due"))
        keep_due = parsed_due is not None and parsed_due > today
        if not keep_due:
            rec["due"] = _shift_day(
                today, rec["interval"]).isoformat()
        rec["right"] = max(0, _safe_int(rec.get("right", 0))) + 1
    elif early_due is not None:
        # Practised ahead (v3.10.484): count the practice,
        # keep the schedule — and keep last_reviewed as the
        # schedule anchor, so the due-day review still sees
        # the full elapsed gap.
        rec["reps"] = old_reps
        rec["interval"] = min(36500, max(1, old_interval))
        rec["due"] = early_due.isoformat()
        rec["right"] = max(0, _safe_int(rec.get("right", 0))) + 1
    else:
        rec["reps"] = old_reps + 1
        if rec["reps"] == 1:
            rec["interval"] = 1
        elif rec["reps"] == 2:
            rec["interval"] = 6
        else:
            # Cap at ~100 years: a corrupt huge interval must not
            # overflow timedelta when computing the due date.
            rec["interval"] = min(36500, max(1, _round_half_up(
                max(0, _safe_int(rec.get("interval", 6))) * ease)))
        rec["right"] = max(0, _safe_int(rec.get("right", 0))) + 1
        rec["due"] = _shift_day(
            today, rec["interval"]).isoformat()
    if early_due is None:
        rec["last_reviewed"] = today.isoformat()
    # v3.6.1: feed the mistake book.  Every graded review lands
    # here exactly once (all modes record through sm2_update), so
    # this one append keeps recent_results honest everywhere.
    recent = _recent_results(rec)
    if not recent and _legacy_in_book:
        recent = [0]
    recent.append(0 if quality < 3 else 1)
    rec["recent_results"] = recent[-RECENT_RESULTS_MAX:]
    if quality < 3:
        rec["last_wrong"] = today.isoformat()
    return rec


# --- FSRS scheduler (v3.10.35) -------------------------------------
# FSRS-4.5 (Free Spaced Repetition Scheduler, open-spaced-
# repetition) with the published default weights.  Additive: a
# record gains fsrs_stability / fsrs_difficulty, while interval /
# ease / reps / due keep being maintained exactly as SM-2 wrote
# them, so switching algorithms back and forth never loses
# progress and old backups stay readable.
FSRS_WEIGHTS = (0.4872, 1.4003, 3.7145, 13.8206, 5.1618,
                1.2298, 0.8975, 0.031, 1.6474, 0.1367, 1.0461,
                2.1072, 0.0793, 0.3246, 1.587, 0.2272, 2.8755)
FSRS_DECAY = -0.5
FSRS_FACTOR = 19 / 81
DEFAULT_RETENTION = 0.90
MIN_RETENTION = 0.80
MAX_RETENTION = 0.97
SCHEDULER_ALGORITHMS = ("sm2", "fsrs")


def _scheduler_markers(value):
    """(fsrs?, sm2?) markers in a scheduler spelling.

    v3.10.533: the choice written the way the sheet shows
    it — 依記憶調整 FSRS / Memory-based FSRS / 經典排程
    SM-2 / Classic SM-2 — used to heal back to SM-2 (or
    drop on restore), silently un-choosing FSRS beside
    the label the user picked."""
    if not isinstance(value, str):
        return False, False
    folded = _backup_fold(value)
    fsrs = "fsrs" in folded or "依記憶" in value \
        or folded in ("memory", "memorybased")
    sm2 = "sm2" in folded or "經典" in value \
        or folded in ("classic", "sm")
    return fsrs, sm2


def scheduler_algorithm_setting_ok(value) -> bool:
    """A scheduler spelling worth adopting on restore:
    exactly one side named, junk keeps the local pick."""
    fsrs, sm2 = _scheduler_markers(value)
    return fsrs != sm2


def clean_scheduler_algorithm(value) -> str:
    """"fsrs" only when explicitly chosen; anything else is SM-2,
    so old settings/backups keep the historical behaviour.

    v3.10.509: a look-alike spelling is the same choice —
    "ＦＳＲＳ" (IME left in full-width mode) used to heal
    back to SM-2, silently un-choosing FSRS on restore.
    v3.10.533: the displayed label is the same choice."""
    fsrs, sm2 = _scheduler_markers(value)
    return "fsrs" if fsrs and not sm2 else "sm2"


def _fsrs_number(value):
    """(number, was_percent) for an FSRS setting, or None.

    v3.10.533: "95%" / "９５％" / "95 percent" used to
    heal to the 90% default (and drop on restore) though
    the box itself is labelled in percent, and a boolean
    healed to 97% / 80% (float(True) is 1) instead of
    counting as junk.  A scale written "150%" / "x1.5"
    is the same scale too."""
    if isinstance(value, bool) or value is None \
            or isinstance(value, (list, dict)):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return (number, False) if number == number \
            and abs(number) != float("inf") else None
    if not isinstance(value, str):
        return None
    # v3.10.534: a full-width dot is the decimal point it
    # reads as — "０．９５" healed to the default beside
    # the 0.95 it plainly says.
    text = _fold_nd_digits(value.strip()).replace("％", "%") \
        .replace("．", ".")
    text = text.replace("＋", "+").replace("－", "-") \
        .replace("−", "-")
    percent = False
    if text.endswith("%"):
        percent, text = True, text[:-1].strip()
    elif text.casefold().endswith("percent"):
        percent, text = True, text[:-7].strip()
    if text[:1] in ("x", "X", "×"):
        text = text[1:].strip()
    elif text[-1:] in ("x", "X", "×"):
        text = text[:-1].strip()
    try:
        number = float(text)
    except ValueError:
        return None
    return (number, percent) if number == number \
        and abs(number) != float("inf") else None


def retention_setting_ok(value) -> bool:
    """A retention spelling worth adopting on restore."""
    return _fsrs_number(value) is not None


def fsrs_scale_setting_ok(value) -> bool:
    """A scale spelling worth adopting on restore."""
    return _fsrs_number(value) is not None


def clean_language(value):
    """Stored language as "en"/"zh", or None when junk.

    v3.10.509: "EN" / full-width "ｅｎ" / "zh-TW" used to
    read as junk and heal to Chinese, flipping an English
    UI on restore; look-alike spellings are the same
    language now (mobile cleanLanguage mirrors this)."""
    if not isinstance(value, str):
        return None
    folded = _backup_fold(value)
    text = value.strip()
    # v3.10.535: a language written the way it reads is
    # the same language — "en-US" / "eng" / "英文" and
    # "zh-Hans" / "zh-CN" / "cht" / "簡體中文" healed to
    # Chinese (or dropped) beside the choice they plainly
    # say, flipping an English UI on restore.
    if folded in ("en", "eng") \
            or re.fullmatch(r"en[a-z]{2,6}", folded) \
            or re.fullmatch(r"english(us|uk|gb|au|ca|nz|in|sg|hk|tw|language)?", re.sub(r"[^a-z]", "", folded)) \
            or text.startswith(("英文", "英語", "英语")):
        return "en"
    if folded in ("zh", "zho", "chi", "cht", "chs") \
            or re.fullmatch(r"zh[a-z]{2,8}", folded) \
            or re.fullmatch(r"chinese(traditional|simplified|language|taiwan|hongkong)?", re.sub(r"[^a-z]", "", folded)) \
            or any(word in text for word in (
                "中文", "漢語", "汉语", "華語", "华语",
                "國語", "国语", "繁體", "繁体",
                "簡體", "简体", "正體")):
        return "zh"
    return None


def clean_retention(value) -> float:
    """Desired retention clamped to 0.80-0.97 (default 0.90).
    Values above 1 read as percents (90 -> 0.90); "95%"
    and full-width spellings are the same percent, a
    boolean is junk (v3.10.533)."""
    parsed = _fsrs_number(value)
    if parsed is None:
        return DEFAULT_RETENTION
    number, percent = parsed
    if percent or number > 1:
        number /= 100.0
    return min(MAX_RETENTION, max(MIN_RETENTION, number))


def _fold_nd_digits(text: str) -> str:
    """Unicode decimal digits (full-width etc.) as ASCII."""
    return "".join(
        str(unicodedata.digit(ch))
        if unicodedata.category(ch) == "Nd" else ch
        for ch in text)


def _typed_int_problem(value, low: int, high: int) -> str | None:
    """v3.10.432: what the user typed in a settings box.

    Healing (clean_*) is for stored/imported data.  Typed
    input must not silently become a default or a clamped
    value: the dialog stays open and says so instead.
    Returns None when the typed value is usable as-is.
    """
    if isinstance(value, bool):
        return "invalid"
    # v3.10.487: full-width digits look like the number
    # they are; typing ３０ in the goal box was refused
    # although int() reads it as 30.
    text = _fold_nd_digits(
        str(value).strip()) if value is not None else ""
    if not text:
        return "empty"
    try:
        number = int(text, 10)
    except ValueError:
        return "invalid"
    if str(number) != text.lstrip("+"):
        return "invalid"
    return None if low <= number <= high else "range"


def retention_input_problem(value) -> str | None:
    """Typed \"how much to remember\" percent (80-97).

    v3.10.432: clearing the box used to heal to 90 and
    typing 10 or 999 silently clamped to 80/97 while the
    dialog closed as if saved exactly as typed.
    """
    # v3.10.533: the box is labelled 80-97%, so "90%"
    # typed in it is the percent it reads as, not invalid.
    if isinstance(value, str):
        value = value.strip().replace("＋", "+") \
            .replace("－", "-").replace("−", "-")
        if value.endswith(("%", "％")):
            value = value[:-1].strip()
    return _typed_int_problem(
        value, round(MIN_RETENTION * 100),
        round(MAX_RETENTION * 100))


def _fsrs_clamp_difficulty(value: float) -> float:
    return min(10.0, max(1.0, value))


def _fsrs_init_stability(grade: int) -> float:
    return FSRS_WEIGHTS[grade - 1]


def _fsrs_init_difficulty(grade: int) -> float:
    # FSRS-4.5: D0(G) = w4 - (G-3)*w5, so a first "Good"
    # lands on w4 (5.1618).  v3.10.384: this read (grade-1)
    # until now, putting every new card 2*w5 (2.46) too easy
    # and stretching intervals ~2.5x by the fifth Good review
    # (measured 4/20/83/302/971d vs the correct
    # 4/15/49/146/393d).  Stored difficulties are left as-is:
    # they cannot be told apart from ease-seeded migrations.
    return _fsrs_clamp_difficulty(
        FSRS_WEIGHTS[4] - (grade - 3) * FSRS_WEIGHTS[5])


def fsrs_retrievability(elapsed_days: float, stability: float) -> float:
    stability = max(0.01, _safe_float(stability, 1.0))
    elapsed = max(0.0, _safe_float(elapsed_days, 0.0))
    return (1 + FSRS_FACTOR * elapsed / stability) ** FSRS_DECAY


def _round_half_up(value: float) -> int:
    """Math.round for positive values (v3.10.384).

    Python round() is banker's rounding: interval 1 x ease
    2.5 gave 2 days on desktop and 3 on mobile (47/2000
    differential-fuzz mismatches, all exact .5 products), so
    the same synced deck landed different due dates per end.
    """
    return math.floor(value + 0.5)


def fsrs_interval(stability: float, retention=DEFAULT_RETENTION) -> int:
    """Whole days until retrievability falls to the target."""
    stability = max(0.01, _safe_float(stability, 1.0))
    target = clean_retention(retention)
    days = stability / FSRS_FACTOR * \
        (target ** (1 / FSRS_DECAY) - 1)
    return min(36500, max(1, _round_half_up(days)))


def _fsrs_next_difficulty(difficulty: float, grade: int) -> float:
    w = FSRS_WEIGHTS
    moved = difficulty - w[6] * (grade - 3)
    # FSRS-4.5 mean reversion targets D0(3) = w4 (v3.10.384;
    # D0(4) is the FSRS-5 target and does not pair with these
    # 4.5 weights).
    reverted = w[7] * _fsrs_init_difficulty(3) + (1 - w[7]) * moved
    return _fsrs_clamp_difficulty(reverted)


def _fsrs_recall_stability(difficulty, stability, retrievability,
                           grade) -> float:
    w = FSRS_WEIGHTS
    hard_penalty = w[15] if grade == 2 else 1.0
    easy_bonus = w[16] if grade == 4 else 1.0
    return stability * (math.exp(w[8]) * (11 - difficulty)
                        * stability ** (-w[9])
                        * (math.exp(w[10] * (1 - retrievability)) - 1)
                        * hard_penalty * easy_bonus + 1)


def _fsrs_forget_stability(difficulty, stability, retrievability) -> float:
    w = FSRS_WEIGHTS
    forgotten = (w[11] * difficulty ** (-w[12])
                 * ((stability + 1) ** w[13] - 1)
                 * math.exp(w[14] * (1 - retrievability)))
    return min(forgotten, stability)


def _fsrs_seed(rec: dict, grade: int):
    """(stability, difficulty) for a record: stored FSRS state,
    else estimated from the SM-2 interval/ease so migrated cards
    keep roughly their current schedule, else initial values."""
    stability = _safe_float(rec.get("fsrs_stability"), 0.0)
    difficulty = _safe_float(rec.get("fsrs_difficulty"), 0.0)
    if stability > 0 and 1 <= difficulty <= 10:
        return min(36500.0, stability), difficulty
    interval = max(0, _safe_int(rec.get("interval", 0)))
    reps = max(0, _safe_int(rec.get("reps", 0)))
    if interval > 0 or reps > 0:
        ease = min(10.0, max(MIN_EASE, _safe_float(
            rec.get("ease", DEFAULT_EASE), DEFAULT_EASE)))
        seeded_difficulty = _fsrs_clamp_difficulty((3.2 - ease) / 0.18)
        return max(0.1, float(interval or 1)), seeded_difficulty
    return _fsrs_init_stability(grade), _fsrs_init_difficulty(grade)


def _fsrs_ease_mirror(difficulty: float) -> float:
    """Keep the SM-2 ease field meaningful under FSRS (leech
    detection and switching back both read it)."""
    return round(min(10.0, max(MIN_EASE, 3.2 - 0.18 * difficulty)), 3)


def clean_fsrs_scale(value) -> float:
    """Personalised stability scale from the optimizer,
    clamped to 0.5-2.0 (1.0 = published default weights).
    "150%" / "x1.5" are the same scale; a boolean is
    junk, not the 0.5 floor (v3.10.533)."""
    parsed = _fsrs_number(value)
    if parsed is None:
        return 1.0
    number, percent = parsed
    if percent:
        number /= 100.0
    return min(2.0, max(0.5, number))


def fsrs_update(rec: dict, grade: int, today: date | None = None,
                retention=DEFAULT_RETENTION, scale=1.0) -> dict:
    """Apply one FSRS review; bookkeeping mirrors sm2_update
    (same-day freeze, mistake book, right/wrong counters)."""
    grade = _validate_grade(grade)
    if not isinstance(rec, dict):
        rec = {}
    today = _clean_today(today)
    target = clean_retention(retention)
    _legacy_in_book = (not _recent_results(rec)
                       and mistake_score(rec) > 0)
    today_iso = today.isoformat()
    last = _parse_day(rec.get("last_reviewed")) or \
        _parse_day(rec.get("last"))
    same_day = last == today
    old_reps = max(0, _safe_int(rec.get("reps", 0)))
    old_interval = max(0, _safe_int(rec.get("interval", 0)))
    stability, difficulty = _fsrs_seed(rec, grade)
    is_new = not (old_reps or old_interval
                  or _safe_float(rec.get("fsrs_stability"), 0.0) > 0)
    elapsed = max(0, (today - last).days) if last else 0
    # v3.10.484: practised ahead — a passing grade before
    # the due day counts as practice only (mirrors SM-2);
    # no optimizer sample either, the due-day review logs
    # the full elapsed gap once.
    early_due = _early_due(rec, today) \
        if grade > 1 and not same_day and not is_new else None
    if not is_new and elapsed > 0 and early_due is None:
        # Optimizer training sample: days since last review,
        # grade, stability before this review. Capped so stats
        # files stay small; old backups simply lack the field.
        log = rec.get("fsrs_log")
        if not isinstance(log, list):
            log = []
        log.append([elapsed, grade, round(stability, 4)])
        rec["fsrs_log"] = log[-200:]
    if grade == 1:
        # Same-day repeated Again: forget/difficulty move once
        # (mirrors SM-2 ease guard); later presses only count.
        if not is_new and _parse_day(rec.get("lapse_day")) != today \
                and (not same_day or old_reps > 0
                     or old_interval > 1):
            retrievability = fsrs_retrievability(elapsed, stability)
            difficulty = _fsrs_next_difficulty(difficulty, grade)
            stability = _fsrs_forget_stability(
                difficulty, stability, retrievability)
        rec["lapse_day"] = today_iso
        rec["reps"] = 0
        rec["interval"] = 1
        rec["wrong"] = max(0, _safe_int(rec.get("wrong", 0))) + 1
        rec["due"] = _shift_day(today, 1).isoformat()
    elif same_day and not is_new:
        rec["reps"] = old_reps if old_reps > 0 else 1
        rec["interval"] = min(36500, max(1, old_interval))
        parsed_due = _parse_day(rec.get("due"))
        if not (parsed_due is not None and parsed_due > today):
            rec["due"] = _shift_day(today, rec["interval"]).isoformat()
        rec["right"] = max(0, _safe_int(rec.get("right", 0))) + 1
    elif early_due is not None:
        rec["reps"] = old_reps
        rec["interval"] = min(36500, max(1, old_interval))
        rec["due"] = early_due.isoformat()
        rec["right"] = max(0, _safe_int(rec.get("right", 0))) + 1
    else:
        if not is_new:
            retrievability = fsrs_retrievability(elapsed, stability)
            difficulty = _fsrs_next_difficulty(difficulty, grade)
            stability = _fsrs_recall_stability(
                difficulty, stability, retrievability, grade)
        stability = min(36500.0, max(0.01, stability))
        rec["reps"] = old_reps + 1
        rec["interval"] = fsrs_interval(
            stability * clean_fsrs_scale(scale), target)
        rec["right"] = max(0, _safe_int(rec.get("right", 0))) + 1
        rec["due"] = _shift_day(today, rec["interval"]).isoformat()
    rec["fsrs_stability"] = round(min(36500.0, max(0.01, stability)), 4)
    rec["fsrs_difficulty"] = round(
        _fsrs_clamp_difficulty(difficulty), 4)
    rec["ease"] = _fsrs_ease_mirror(rec["fsrs_difficulty"])
    if early_due is None:
        rec["last_reviewed"] = today_iso
    recent = _recent_results(rec)
    if not recent and _legacy_in_book:
        recent = [0]
    recent.append(0 if grade == 1 else 1)
    rec["recent_results"] = recent[-RECENT_RESULTS_MAX:]
    if grade == 1:
        rec["last_wrong"] = today_iso
    return rec


def schedule_update(rec: dict, grade: int, today: date | None = None,
                    algorithm="sm2", retention=DEFAULT_RETENTION,
                    scale=1.0) -> dict:
    """Grade one review with the chosen scheduler (default SM-2)."""
    if clean_scheduler_algorithm(algorithm) == "fsrs":
        return fsrs_update(rec, grade, today, retention, scale)
    return sm2_update(rec, grade, today)


def next_review_label(days, lang="zh") -> str:
    """Plain words for when a card comes back (v3.10.412).

    Intervals can run to years under FSRS; "36500 天後" tells
    nobody anything, so long gaps read as months/years.
    """
    n = max(1, _safe_int(days))
    en = _clean_language(lang) == "en"  # v3.10.535
    if n == 1:
        return "tomorrow" if en else "明天"
    if n < 30:
        return f"in {n} days" if en else f"{n} 天後"
    if n < 365:
        m = max(1, _round_half_up(n / 30))
        return (f"in about {m} month" + ("s" if m > 1 else "")
                if en else f"約 {m} 個月後")
    y = max(1, _round_half_up(n / 365))
    return (f"in about {y} year" + ("s" if y > 1 else "")
            if en else f"約 {y} 年後")


def preview_interval(rec, grade: int, today: date | None = None,
                     algorithm="sm2", retention=DEFAULT_RETENTION,
                     scale=1.0) -> int:
    """Interval (days) this grade would give, without touching
    the real record (v3.10.412 grade-button preview)."""
    import copy
    probe = copy.deepcopy(rec) if isinstance(rec, dict) else {}
    schedule_update(probe, grade, today, algorithm, retention,
                    scale)
    # Days until it returns, not the interval field: a card
    # practised ahead keeps its due day (v3.10.484).
    return days_until_due(probe, today)


FSRS_OPTIMIZE_MIN_SAMPLES = 50


def _fsrs_log_loss(samples, scale: float) -> float:
    total = 0.0
    for elapsed, grade, stability in samples:
        r = fsrs_retrievability(elapsed, stability * scale)
        r = min(0.999, max(0.001, r))
        total += -math.log(r) if grade > 1 else -math.log(1 - r)
    return total / len(samples)


def fsrs_optimize(records) -> dict:
    """Fit a personal stability scale to the review log.

    Grid search over scale 0.50-2.00 minimising recall log
    loss. Needs >=50 logged reviews; adopts the scale only
    when it beats the default (1.0) by a real margin, so a
    noisy history never makes scheduling worse.
    """
    samples = []
    total_samples = 0
    stride = 1
    if isinstance(records, dict):
        records = records.values()
    for rec in records or []:
        if not isinstance(rec, dict):
            continue
        log = rec.get("fsrs_log")
        if not isinstance(log, list):
            continue
        for entry in log:
            try:
                elapsed, grade, stability = entry
                elapsed = float(elapsed); grade = int(grade)
                stability = float(stability)
            except (TypeError, ValueError):
                continue
            if elapsed > 0 and 1 <= grade <= 4 and stability > 0:
                total_samples += 1
                if total_samples % stride:
                    continue
                samples.append((elapsed, grade, stability))
                if len(samples) > 20000:
                    # Halve in place and double stride: memory
                    # stays bounded during collection too.
                    samples = samples[::2]
                    stride *= 2
    result = {"samples": len(samples), "scale": 1.0,
              "adopted": False, "log_loss": None,
              "baseline": None,
              "total_samples": total_samples}
    if total_samples < FSRS_OPTIMIZE_MIN_SAMPLES:
        result["samples"] = total_samples
        return result
    baseline = _fsrs_log_loss(samples, 1.0)
    best_scale, best_loss = 1.0, baseline
    step = 0.50
    while step <= 2.001:
        loss = _fsrs_log_loss(samples, step)
        if loss < best_loss:
            best_scale, best_loss = round(step, 2), loss
        step += 0.05
    result.update({"baseline": round(baseline, 4),
                   "log_loss": round(best_loss, 4)})
    if baseline - best_loss > 0.001:
        result.update({"scale": best_scale, "adopted": True})
    return result


_ISO_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ISO_DAY_VALID: dict[str, bool] = {}
# due string -> (today_iso, is_due): due dates repeat across
# the deck and every sweep asks about the same today.
_IS_DUE_CACHE: dict[str, tuple[str, bool]] = {}


def is_due(rec: dict | None, today: date | None = None) -> bool:
    today = _clean_today(today)
    return _is_due(rec, today, today.isoformat())


def _is_due(rec: dict | None, today: date, today_iso: str) -> bool:
    """is_due with today's ISO string precomputed (hot loops
    over a whole deck used to re-format it per card)."""
    if not isinstance(rec, dict) or not rec:
        return True
    raw_due = rec.get("due")
    if not raw_due:
        # v3.10.513: Due / full-width due is the same day.
        for key, value in rec.items():
            # v3.10.607 perf: a missing due folded every
            # field name on every dashboard/forecast
            # sweep; canonical fields cannot alias to due
            # and only a d-initial look-alike can be Due
            # (mobile dueDayKey, v592).
            if key not in _RECORD_KEY_SET and value and \
                    _alias_key_maybe(key, "d") and \
                    _canonical_record_key(key) == "due":
                raw_due = value
                break
    if not raw_due:
        return True
    due = raw_due if type(raw_due) is str else _scalar_text(raw_due)
    cached = _IS_DUE_CACHE.get(due)
    if cached is not None and cached[0] == today_iso:
        return cached[1]
    result = _is_due_uncached(due, today, today_iso)
    if len(_IS_DUE_CACHE) >= 4096:
        _IS_DUE_CACHE.clear()
    _IS_DUE_CACHE[due] = (today_iso, result)
    return result


def _is_due_uncached(due: str, today: date, today_iso: str) -> bool:
    # v3.7.2 perf: ISO days compare correctly as strings; only
    # non-ISO junk needs the (failing) date parse.  A shaped but
    # impossible day (2027-04-31, 2027-02-30) heals to due —
    # v3.7.2: month-length / leap-year check, since a plain
    # 1..31 range let future impossible days read as not-due.
    if _ISO_DAY_RE.match(due):
        # Validity of a shaped day is a pure function of the
        # string and due dates repeat across the deck; the
        # month-length/leap check below used to rebuild its
        # table for every card of every sweep (v3.8.5).
        valid = _ISO_DAY_VALID.get(due)
        if valid is None:
            year = int(due[:4])
            month = int(due[5:7])
            day = int(due[8:10])
            if month == 2:
                month_days = 29 if year % 4 == 0 and (
                    year % 100 != 0 or year % 400 == 0) else 28
            elif 1 <= month <= 12:
                month_days = (31, 28, 31, 30, 31, 30,
                              31, 31, 30, 31, 30, 31)[month - 1]
            else:
                month_days = 0
            valid = year >= 1 and 1 <= day <= month_days
            if len(_ISO_DAY_VALID) >= 4096:
                _ISO_DAY_VALID.clear()
            _ISO_DAY_VALID[due] = valid
        return due <= today_iso if valid else True
    parsed = _parse_day(due)
    return parsed is None or parsed <= today


LEECH_WRONG_THRESHOLD = 4
LEECH_EASE_THRESHOLD = 1.6
DEFAULT_DAILY_GOAL = 20


def is_leech(rec: dict | None) -> bool:
    """A 'leech' card (Anki term): missed again and again.

    Wrong at least 4 times, or ease has sunk to <= 1.6 after real
    reviews — either way it needs special attention, not just the
    normal schedule.
    """
    if not isinstance(rec, dict) or not rec:
        return False
    # Counts clamp at 0 like mobile safeNum: a corrupt
    # right=-1 must not subtract from the review total
    # (wrong=3, ease=1.6 is a leech on the phone).
    if max(0, _safe_int(rec.get("wrong", 0))) \
            >= LEECH_WRONG_THRESHOLD:
        return True
    reviews = (max(0, _safe_int(rec.get("right", 0)))
               + max(0, _safe_int(rec.get("wrong", 0))))
    ease = _safe_float(rec.get("ease", DEFAULT_EASE), DEFAULT_EASE)
    return reviews >= 3 and ease <= LEECH_EASE_THRESHOLD


def leech_cards(cards: list[Card], stats: dict[str, dict]) -> list[Card]:
    stats = _as_stats(stats)
    return [c for c in _only_cards(cards)
            if is_leech(stats.get(c.id))
            and not _is_suspended(stats.get(c.id))]


def _daily_goal_value(value, sentinel: int = 999,
                      shapes: bool = False) -> int | None:
    """One stored goal spelling, healed (v3.10.487).

    Numbers truncate; text must be a plain integer
    spelling (full-width digits and 3_0 included).
    Before, int()/parseInt split the platforms: "３０"
    read 30 on desktop and 20 on the phone, "30abc"
    read 20 on desktop and 30 on the phone.
    """
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if value != value or abs(value) == float("inf"):
            return None
        return int(value)
    # v3.10.531: a goal written the way the box reads
    # ("30張" / "30 cards", full-width sign) or in the
    # shape another app exports ({cards: 30}, [30]) is
    # the same goal — it used to restore as junk and
    # heal to 20 over the local goal.
    # Containers only for the goal itself (shapes=True):
    # a plan quota written [30] stays junk (v3.10.488).
    if shapes and isinstance(value, (list, tuple)):
        return (_daily_goal_value(value[0], sentinel, True)
                if len(value) == 1 else None)
    if shapes and isinstance(value, dict):
        for key, item in value.items():
            if type(key) is str and _backup_fold(key) in (
                    "cards", "card", "goal", "target",
                    "value", "amount", "count", "張數",
                    "每日目標"):
                return _daily_goal_value(item, sentinel, True)
        return None
    if isinstance(value, str):
        text = _fold_nd_digits(value.strip())
        text = text.replace("＋", "+").replace(
            "－", "-").replace("−", "-")
        text = re.sub(
            r"\s*(?:張|題|個|cards?|questions?)\s*$",
            "", text, flags=re.IGNORECASE)
        if not re.fullmatch(r"[+-]?\d(?:_?\d)*", text):
            return None
        digits = text.lstrip("+-").replace("_", "").lstrip("0")
        if len(digits) > len(str(sentinel)):
            return -sentinel if text.startswith("-") else sentinel
        return int(text.replace("_", ""))
    return None


def _plain_int_value(value, sentinel: int,
                     unit_pattern: str) -> int | None:
    """One count/seconds spelling, healed (v3.10.579).

    Numbers truncate; text must be a plain integer
    spelling (full-width / other-script digits, a
    full-width sign and 3_0 included), optionally
    written with its unit ("30題" / "90秒").  Before,
    int()/parseInt split the platforms for the test
    count and sprint seconds exactly as they once did
    for the daily goal: "３０" read 30 on desktop and
    the 20 default on the phone, "30abc" / "30.5" read
    the default on desktop and 30 on the phone.
    Mobile plainIntValue mirrors this.
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return max(-sentinel, min(sentinel, value))
    if isinstance(value, float):
        if value != value or abs(value) == float("inf"):
            return None
        return max(-sentinel, min(sentinel, int(value)))
    if isinstance(value, str):
        text = _fold_nd_digits(value.strip())
        text = text.replace("＋", "+").replace(
            "－", "-").replace("−", "-")
        text = re.sub(unit_pattern, "", text,
                      flags=re.IGNORECASE)
        if not re.fullmatch(r"[+-]?\d(?:_?\d)*", text):
            return None
        digits = text.lstrip("+-").replace(
            "_", "").lstrip("0")
        if len(digits) > len(str(sentinel)):
            return -sentinel if text.startswith("-") \
                else sentinel
        return int(text.replace("_", ""))
    return None


def clean_daily_goal(value) -> int:
    goal = _daily_goal_value(value, shapes=True)
    if goal is None:
        return DEFAULT_DAILY_GOAL
    return max(1, min(500, goal))


def daily_goal_setting_ok(value) -> bool:
    """A backup goal worth adopting over the local one.

    A plain integer spelling (full-width included) or a
    finite number restores; "30.5"/"1e2"/junk used to be
    adopted on desktop and healed to 20 over the local
    goal, while the phone dropped every text goal.
    """
    if isinstance(value, bool):
        return False
    return _daily_goal_value(value, shapes=True) is not None


def daily_goal_input_problem(value) -> str | None:
    """v3.10.404: what the user typed in the goal box.

    Healing (clean_daily_goal) is for stored/imported data.
    Typed input must not silently become 20 (empty box) or
    500 (typed 9999): the dialog stays open and says so.
    Returns None when the typed goal is usable as-is.
    """
    # v3.10.531: the box is labelled 每日目標（張）, so
    # typing "30張" / "30 cards" / "＋３０" is the goal
    # it reads as, not an invalid entry.
    if isinstance(value, str):
        value = re.sub(
            r"\s*(?:張|題|個|cards?|questions?)\s*$", "",
            value.strip().replace("＋", "+").replace(
                "－", "-").replace("−", "-"),
            flags=re.IGNORECASE)
    return _typed_int_problem(value, 1, 500)


def daily_goal_progress(daily: dict[str, dict], goal=DEFAULT_DAILY_GOAL,
                        today: date | None = None) -> dict:
    goal = clean_daily_goal(goal)
    # v3.10.508: cleaned map — today under a look-alike
    # spelling counted toward the lifetime total but
    # not toward today's goal.
    done = _daily_entry(
        _clean_daily(daily),
        _clean_today(today).isoformat())["reviewed"]
    return {"goal": goal, "today": done,
            "remaining": max(0, goal - done),
            "ratio": min(1.0, done / goal) if goal else 1.0,
            "reached": done >= goal}


def heatmap_data(daily: dict[str, dict], weeks: int = 12,
                 today: date | None = None) -> list[dict]:
    """Last ``weeks`` x 7 days (oldest first) with intensity levels.

    Level 0 = no study, then 1-4 by reviewed count
    (1-4 / 5-9 / 10-19 / 20+), GitHub-contribution style.
    """
    today = _clean_today(today)
    # v3.10.508: cleaned map, like last_n_days — look-alike
    # day spellings were blank cells in the heatmap.
    daily = _clean_daily(daily)
    # Cap at a year of weeks: a junk/huge ``weeks`` must not build
    # an unbounded list (the page asks for 12).
    days = min(53, max(1, _safe_int(weeks) or 1)) * 7
    out = []
    for offset in range(days - 1, -1, -1):
        day = _shift_day(today, -offset)
        entry = _daily_entry(daily, day.isoformat())
        reviewed = entry["reviewed"]
        level = (0 if reviewed == 0 else 1 if reviewed < 5 else
                 2 if reviewed < 10 else 3 if reviewed < 20 else 4)
        out.append({"date": day.isoformat(), "weekday": day.weekday(),
                    "reviewed": reviewed,
                    "correct": entry["correct"],
                    "level": level, "is_today": offset == 0})
    return out


def due_forecast(cards: list[Card], stats: dict[str, dict],
                 days: int = 14, today: date | None = None,
                 _alias_stats=_ALIAS_UNSET) -> list[dict]:
    """Cards coming due over the next ``days`` days (v3.10.37).

    Day 0 folds in everything overdue (it is all due today);
    new/unreviewed cards have no due date and are excluded, as
    are junk due values.  Duplicate card ids count once.
    Scheduler-agnostic: SM-2 and FSRS both maintain ``due``.
    """
    today = _clean_today(today)
    days = max(1, min(60, _safe_int(days) or 14))
    stats = _as_stats(stats)
    counts = [0] * days
    seen: set[str] = set()
    # v3.10.530: look-alike id / Due spelling is the same
    # card and day the dashboard beside the bars reads.
    alias_stats = _alias_stats_index(stats) \
        if _alias_stats is _ALIAS_UNSET else _alias_stats
    for card in _only_cards(cards):
        if card.id in seen:
            continue
        seen.add(card.id)
        rec = _stats_record(stats, alias_stats, card.id)
        if not isinstance(rec, dict) or _is_suspended(rec):
            continue
        due = _record_day(rec, "due")
        if due is None:
            continue
        offset = (due - today).days
        if offset < 0:
            offset = 0
        if offset < days:
            counts[offset] += 1
    return [{"date": _shift_day(today, i).isoformat(),
             "weekday": _shift_day(today, i).weekday(),
             "due": counts[i], "is_today": i == 0}
            for i in range(days)]


def stats_chart_state(week, forecast) -> dict:
    """Plain empty-state facts for the stats charts (v3.10.413).

    A chart of all zeros used to render with no explanation:
    a quiet week and a fortnight with nothing scheduled both
    looked broken.  Totals let both UIs say what the bars
    mean and what happens next.  Junk rows count as zero.
    """
    def total(rows, key):
        n = 0
        for row in rows or []:
            if isinstance(row, dict):
                n += max(0, _safe_int(row.get(key)))
        return n
    week_total = total(week, "reviewed")
    forecast_total = total(forecast, "due")
    return {"week_total": week_total,
            "forecast_total": forecast_total,
            "week_empty": week_total == 0,
            "forecast_empty": forecast_total == 0}


def accuracy_percent(right, wrong) -> int | None:
    """Whole-percent accuracy that never lies at the edges.

    v3.10.431: plain rounding read 199/200 as 100% (not all
    correct) and 1/200 as 1% is fine but 1/1000 as 0% (not
    none correct).  Mixed results clamp to 1-99; only a clean
    sweep shows 100 and only no correct answers show 0.
    No answers at all is None (show a dash, not 0%).
    """
    right = max(0, _safe_int(right))
    wrong = max(0, _safe_int(wrong))
    if not (right + wrong):
        return None
    if not wrong:
        return 100
    if not right:
        return 0
    return max(1, min(99, _round_half_up(
        100 * right / (right + wrong))))


def statistics_page_data(cards: list[Card], stats: dict[str, dict],
                         daily: dict[str, dict] | None = None,
                         goal=DEFAULT_DAILY_GOAL,
                         today: date | None = None) -> dict:
    """Everything the dedicated Statistics page shows (v3.5.1).

    One dict for both UIs' worth of numbers: today's date, the
    daily-goal completion percent (today reviewed / goal, capped
    display ratio but uncapped percent), streak, lifetime totals,
    accuracy, due count, the 12-week heatmap and 7-day bars.
    """
    today = _clean_today(today)
    daily = daily or {}
    # v3.10.592 perf: dashboard and forecast each indexed
    # every stats key for look-alike spellings; one index
    # serves both sweeps of the same map.
    alias_stats = _alias_stats_index(_as_stats(stats))
    dash = dashboard_stats(cards, stats, daily, today,
                           _alias_stats=alias_stats)
    goal_info = daily_goal_progress(daily, goal, today)
    # v3.7.0 regression: junk daily keys (2026-13-99) used to
    # inflate the lifetime total even after badges stopped
    # counting them; only real ISO days count, healed.
    # v3.10.431: future-dated daily entries (clock skew, a
    # backup from another timezone) have not happened yet;
    # they used to inflate the lifetime total and hide the
    # empty state before any real review.
    # v3.10.489: count the cleaned daily map — a compact
    # ("20261231") or datetime day key sorted after the
    # ISO today string and dropped out of the total,
    # while badges counted it (twice when both spellings
    # of one day were stored).
    total_reviewed = sum(
        entry["reviewed"]
        for day, entry in _clean_daily(daily).items()
        if day <= today.isoformat())
    # Half-up percents/scores like mobile Math.round
    # (v3.10.384): bankers rounding read exam 1/8 as 12
    # on desktop and 13 on the phone.
    percent = (_round_half_up(100 * goal_info["today"] / goal_info["goal"])
               if goal_info["goal"] else 100)
    return {
        "date": today.isoformat(),
        "year": today.year, "month": today.month, "day": today.day,
        "weekday": today.weekday(),  # Monday = 0
        "today_reviewed": goal_info["today"],
        "daily_goal": goal_info["goal"],
        "goal_remaining": goal_info["remaining"],
        "goal_ratio": goal_info["ratio"],
        "goal_percent": percent,
        "goal_reached": goal_info["reached"],
        "streak_days": dash["streak_days"],
        "total_reviewed": total_reviewed,
        "total_cards": dash["total"],
        "accuracy": dash["accuracy"],
        "accuracy_percent": accuracy_percent(
            dash["right"], dash["wrong"]),
        # v3.10.431: history is daily reviews OR recorded
        # answers.  Imported/restored progress can carry
        # right/wrong with no daily entries; keying the
        # empty state on daily alone hid real accuracy
        # behind "no study history yet".
        "has_history": bool(total_reviewed
                            or dash["right"] + dash["wrong"]),
        "right": dash["right"], "wrong": dash["wrong"],
        "due": dash["due"],
        "favorites": dash["favorites"], "leeches": dash["leeches"],
        "heatmap": heatmap_data(daily, weeks=12, today=today),
        "week": last_n_days(daily, 7, today),
        "forecast": due_forecast(cards, stats, 14, today,
                                 _alias_stats=alias_stats),
    }


def card_accuracy(rec: dict | None) -> float | None:
    if not isinstance(rec, dict) or not rec:
        return None
    right, wrong, _reps = _record_counts(rec)
    return right / (right + wrong) if (right + wrong) else None


def sort_cards(cards: list[Card], stats: dict[str, dict],
               sort: str = "added", today: date | None = None) -> list[Card]:
    """Card-browser orderings: due / accuracy / added / question.

    ``added`` is newest first (reverse deck order); ``accuracy``
    puts the weakest reviewed cards first, unreviewed last;
    ``due`` puts the most overdue first, new cards at the front.
    """
    stats = _as_stats(stats)
    if sort not in ("question", "accuracy", "due"):
        # "added" is reverse deck order: a reversed copy, not
        # a 20,000-card sort by negated index (v3.8.5).
        return _only_cards(cards)[::-1]
    today = _clean_today(today)
    only = _only_cards(cards)
    if sort == "question":
        indexed = list(enumerate(only))
        indexed.sort(key=lambda kv: _card_norm_question(kv[1]))
        return [c for _i, c in indexed]
    # v3.10.398: accuracy/due decorate once and sort the
    # tuples directly (the index tie-break means cards are
    # never compared).  A key function re-entered Python
    # per card, _record_counts also read the unused reps
    # counter, and due re-parsed the same shared day string
    # through _parse_day for every card: at 20,000 cards
    # accuracy ~32ms -> ~27ms, due ~22ms -> ~15ms locally.
    # Order and junk healing are unchanged.
    get = stats.get
    decorated: list[tuple] = []
    append = decorated.append
    if sort == "accuracy":
        for index, card in enumerate(only):
            rec = get(card.id)
            if not isinstance(rec, dict) or not rec:
                append((1, 0.0, index, card))
                continue
            right = rec.get("right", 0)
            wrong = rec.get("wrong", 0)
            if type(right) is not int \
                    or not 0 <= right <= MAX_SAFE_COUNT:
                right = max(0, _safe_int(right))
            if type(wrong) is not int \
                    or not 0 <= wrong <= MAX_SAFE_COUNT:
                wrong = max(0, _safe_int(wrong))
            total = right + wrong
            append((0, right / total, index, card) if total
                   else (1, 0.0, index, card))
    else:  # due
        ordinal_cache: dict[str, int] = {}
        for index, card in enumerate(only):
            rec = get(card.id)
            raw = rec.get("due") if isinstance(rec, dict) \
                else None
            # Parsed day, not the raw string (v3.8.4): a due
            # stored as "20261228" / a datetime sorted by its
            # spelling, not its date.  New/junk-due first.
            # Due strings repeat heavily (one grading day =
            # one string for thousands of cards), so the
            # ordinal is cached per distinct string here.
            if type(raw) is str:
                ordinal = ordinal_cache.get(raw)
                if ordinal is None and raw not in ordinal_cache:
                    parsed = _parse_day(raw)
                    ordinal = parsed.toordinal() if parsed else 0
                    ordinal_cache[raw] = ordinal
            else:
                parsed = _parse_day(raw)
                ordinal = parsed.toordinal() if parsed else 0
            append((bool(ordinal), ordinal, index, card))
    decorated.sort()
    return [card for _a, _b, _i, card in decorated]


def filter_cards(cards: list[Card], stats: dict[str, dict],
                 tags: list[str] | None = None, missed_only: bool = False,
                 due_only: bool = False, favorites_only: bool = False,
                 leeches_only: bool = False, mistakes_only: bool = False,
                 mastery: str | None = None,
                 today: date | None = None,
                 exclude_suspended: bool = False) -> list[Card]:
    # Tag matching is case-insensitive on BOTH sides: wanted
    # tags were lowercased but a card's own tags were compared
    # raw, so a hand-built/imported "Math" tag never matched a
    # "math" filter (v3.7.7).  "#Math " and "math" are one tag.
    if isinstance(tags, str):
        tags = [tags]
    # v3.10.472: canonical on both sides, so a card stored
    # with the decomposed / zero-width / full-width spelling
    # still matches the filter for the tag as typed.
    wanted = {_clean_tag_name(t) for t in (tags or [])}
    wanted.discard("")
    stats = _as_stats(stats)
    if due_only:
        today = _clean_today(today)
        today_iso = today.isoformat()
    # Same junk tolerance as search_cards / filter_by_mastery
    # (v3.7.9): cards=None is an empty deck, an unknown mastery
    # bucket is no mastery filter.  Tag-only filtering never
    # touches stats, so it also skips the per-card id lookup.
    needs_rec = bool(missed_only or due_only or favorites_only
                     or leeches_only or mistakes_only
                     or exclude_suspended
                     or mastery in MASTERY_BUCKETS)
    result = []
    for card in _only_cards(cards):
        if wanted:
            # Fast path first: a tag already in normalized form
            # (the common case) hits the set directly; only a
            # miss pays for strip/lstrip/casefold normalization.
            for tag in (card.tags or []):
                if (isinstance(tag, str) and tag in wanted) \
                        or _clean_tag_name(tag) in wanted:
                    break
            else:
                continue
        if not needs_rec:
            result.append(card)
            continue
        rec = stats.get(card.id)
        if not isinstance(rec, dict):
            rec = None
        if _is_suspended(rec):
            continue
        if missed_only:
            wrong = _safe_int(rec.get("wrong", 0)) if rec else 0
            if not rec or not (wrong > 0 and wrong
                               >= _safe_int(rec.get("right", 0))):
                continue
        if due_only and not _is_due(rec, today, today_iso):
            continue
        if favorites_only and not _record_favorite(rec):
            continue
        if leeches_only and not is_leech(rec):
            continue
        if mistakes_only and not in_mistake_book(rec):
            continue
        if mastery in MASTERY_BUCKETS and \
                mastery_bucket(rec) != mastery:
            continue
        result.append(card)
    return result


_PLAIN_NUMBER_RE = re.compile(
    r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?%?$")
_CSV_LINE_SEP_RE = re.compile(
    r"\r\n?|[\v\f\x1c-\x1e\x85\u2028\u2029]")

# v3.10.503: whitespace a spreadsheet may trim before it
# decides a cell is a formula is not only space/tab/newline:
# a web-copied NBSP / ideographic space / BOM / zero-width
# space in front of "=SUM(...)" exported bare, while the
# plain-space twin was escaped.  Look-alike spaces are the
# same space here (and on import, so it round-trips).
_FORMULA_LEAD_WS = (" \t\r\n\v\f\u00a0\u1680"
                    "\u2000\u2001\u2002\u2003\u2004\u2005"
                    "\u2006\u2007\u2008\u2009\u200a\u202f"
                    "\u205f\u3000\ufeff\u200b")


def _is_formula_cell(text: str) -> bool:
    """True when a spreadsheet would run this cell as a formula.

    Cells starting (after whitespace a spreadsheet trims) with
    ``=``, ``+``, ``-`` or ``@`` are formula injection when a
    shared deck is opened in Excel/Sheets — except a plain signed
    number (``-5``, ``+3.14``), which is just a number and must
    stay readable as one.
    """
    stripped = (text or "").lstrip(_FORMULA_LEAD_WS)
    if not stripped or stripped[0] not in "=+-@":
        return False
    return not _PLAIN_NUMBER_RE.match(stripped)


def _csv_escape_cell(text) -> str:
    """One CSV cell, formula-escaped with a leading apostrophe.

    The apostrophe is the spreadsheet text marker: Excel/Sheets
    display the cell verbatim without evaluating it, and
    CardMark's own import strips it back off (see
    _csv_unescape_cell), so export -> import round-trips exactly.
    """
    text = text if isinstance(text, str) else _scalar_text(text)
    # v3.10.568: every line separator import splits on
    # (NEL / LS / PS copied from a web page, VT / FF and
    # the file/group/record separators) is a line break
    # inside the cell, like the Anki field (v3.10.554).
    # Left raw, the csv writer did not quote U+0085 /
    # U+2028 / U+2029, so import split the row there and
    # the text before the separator (and the hint after
    # it) was lost; VT / FF / FS-GS-RS came back as
    # replacement characters.  As \n the writer quotes
    # the cell and it round-trips as a line break.
    # v3.10.592 perf: the substitution ran (and re-looked
    # up its pattern) on every cell although almost none
    # carry a separator; one compiled search decides.
    if _CSV_LINE_SEP_RE.search(text):
        text = _CSV_LINE_SEP_RE.sub("\n", text)
    # Fast path (v3.8.5): only a leading run of apostrophes
    # then whitespace can hide a formula marker; an ordinary
    # cell (100,000 of them in a 20,000-card CSV export)
    # decides on its first significant character.
    if text and text[0] not in "'=+-@" \
            and text[0] not in _FORMULA_LEAD_WS:
        return text
    probe = text.lstrip("'").lstrip(_FORMULA_LEAD_WS)
    if not probe or probe[0] not in "=+-@":
        return text
    # A cell already starting "'=..." (any run of apostrophes
    # before a formula) gets one more, so import unescaping one
    # level restores it exactly instead of eating a genuine
    # quote.  The old one/two-quote special cases disagreed:
    # "''=x" exported bare and re-imported as "'=x" (v3.8.3).
    if _is_formula_cell(text.lstrip("'")):
        return "'" + text
    return text


def _csv_unescape_cell(text: str) -> str:
    """Undo _csv_escape_cell on import (only its exact shape):
    one apostrophe comes off iff what remains is apostrophes
    (possibly none) before a formula cell."""
    if text.startswith("'") \
            and _is_formula_cell(text[1:].lstrip("'")):
        return text[1:]
    return text


_EXPORT_TAG_SPACE_RE = re.compile(r'[\s;,，、；｜"\']+')
# Anything _export_tags would change: separators/whitespace/
# quotes (become "_"), a leading "#" or ";" "," "_" (stripped
# ends), or a lone surrogate (scalar heal).
_EXPORT_TAG_DIRTY_RE = re.compile(
    r'[\s;,，、；｜"\'\ud800-\udfff]|^[#＃;,_]|[_;,]$')


def _export_tags(tags) -> list[str]:
    """Tags in export shape: no whitespace or separators inside.

    Anki tags are space-separated and cannot contain spaces, and
    the CSV tags cell is ``;``-joined while import also splits on
    whitespace/commas — a tag like ``"my tag"`` used to export as
    two tags and come back split.  Whitespace and ``;,`` runs
    become ``_`` (the Anki convention), a leading ``#`` is
    dropped, and duplicates/empties are removed, so the exported
    form re-imports as exactly itself (v3.7.8).
    """
    # v3.10.540: tags stored the way restore reads them —
    # one string ("food bar"), a {food: true} map, member
    # objects or nested lists (v3.10.520) — exported as
    # one glued tag or no tags at all beside the tags
    # restore plainly reads.  A stored list keeps its
    # first-spelling export shape below.
    if isinstance(tags, (str, dict)) or (
            isinstance(tags, (list, tuple, set, frozenset))
            and any(isinstance(tag, (dict, list, tuple,
                                     set, frozenset))
                    for tag in tags)):
        tags = _tag_list(tags)
    clean: list[str] = []
    seen: set[str] = set()
    for tag in _tag_items(tags):
        # Fast path + set dedupe (v3.8.5: ``text not in clean``
        # was O(tags^2) on a many-tag card, and every tag of
        # every card paid five strip passes plus a regex sub
        # even when already in export shape).
        if type(tag) is str and tag and \
                not _EXPORT_TAG_DIRTY_RE.search(tag):
            text = tag
        else:
            text = _scalar_text(tag).strip().strip(";,").strip() \
                .lstrip("#＃").strip().strip(";,").strip()
            text = _EXPORT_TAG_SPACE_RE.sub("_", text).strip("_")
        # v3.10.503: look-alike tags are one tag on export
        # too (v3.10.472 everywhere else, v3.10.501 print):
        # Food / food / Ｆｏｏｄ exported three times and
        # re-imported as one, and Anki received three tags.
        # Full-width separators typed inside a tag (a，b)
        # also split it in two on re-import; they become
        # "_" like the half-width ones.  First spelling wins.
        key = _clean_tag_name(text) or text
        if text and key not in seen:
            seen.add(key)
            clean.append(text)
    return clean


_ANKI_SPECIAL_RE = re.compile(
    r'[&<>"\t\r\n\v\f\x1c-\x1e\x85\u2028\u2029]')


def _anki_field(text, line_start: bool = False) -> str:
    """One Anki field: HTML-escaped, newlines as ``<br>``.

    Anki fields are HTML, so card text is escaped first —
    ``a<b>c & <b>x</b>`` stays literal text in Anki and
    re-imports exactly, instead of being read as markup and
    stripped on the way back (v3.7.8).  Tabs cannot survive a
    TSV field and become spaces.
    """
    text = text if isinstance(text, str) else _scalar_text(text)
    # v3.10.568: a question that itself reads like Anki's
    # #columns: directive was eaten as that directive on
    # re-import (the whole card vanished), although the
    # other directives (#separator:, #html:) beside a tab
    # read as card text.  The leading # is entity-escaped
    # (&#35; / &#65283; for the full-width ＃): Anki renders
    # it as #, and import unescapes HTML only after the
    # directive check, so the card survives exactly.
    _directive = re.match(
        r"(\s*)([#\uff03])(\s*columns\s*:)", text,
        re.IGNORECASE)
    # v3.10.583: Anki ignores every line starting with #
    # (a comment, or a #key:value header at the top), so
    # a question starting "#fruit" or "#separator:comma"
    # vanished in Anki although CardMark re-import read
    # it back.  The question field starts its line, so
    # its leading # / ＃ is entity-escaped like the
    # #columns: case above; Anki renders it as # and
    # import unescapes it back exactly.  An answer field
    # never starts a line and stays literal.
    if line_start and not _directive and \
            text[:1] in ("#", "\uff03"):
        _directive = re.match(r"()([#\uff03])()", text)
    # Fast path (v3.8.5): no HTML/tab/newline/quote character
    # and no formula-escape lead means every transform below
    # is the identity (the ordinary Anki field).
    if not _directive and not _ANKI_SPECIAL_RE.search(text):
        if text[:1] not in ("'", " "):
            return text
        lead = text.lstrip(" ")
        if not (lead.startswith("'")
                and _is_formula_cell(lead.lstrip("'"))):
            return text
    # v3.10.554: every line separator import splits on
    # (NEL / LS / PS copied from a web page, VT / FF and
    # the file/group/record separators Python splitlines
    # reads) is a line break inside the field, not the
    # end of the Anki note: it becomes <br> like \n, so
    # one card stays one TSV row on re-import.
    text = re.sub(r"\r\n?|[\v\f\x1c-\x1e\x85"
                  r"\u2028\u2029]", "\n", text) \
        .replace("\t", " ")
    # A field starting with '"' re-imported through the csv reader
    # as a quoted field: '"dq"' came back as 'dq', and an unclosed
    # quote swallowed every following card into one field
    # (v3.8.0).  &quot; renders as " in Anki and unescapes back
    # exactly on import; a literal &quot; in the card is already
    # &amp;quot; by then, so the two never collide.
    escaped = _html.escape(text, quote=False) \
        .replace('"', "&quot;").replace("\n", "<br>")
    if _directive:
        # After HTML escaping, so the entity itself is not
        # re-escaped to &amp;#35; (a literal &#35; in the
        # card is already &amp;#35; by then).
        at = _directive.start(2)
        escaped = (escaped[:at]
                   + ("&#35;" if _directive.group(2) == "#"
                      else "&#65283;")
                   + escaped[at + 1:])
    # A leading apostrophe before a formula ("'=x") is the CSV
    # formula-escape shape, and import strips one level of it
    # from TSV fields too — so an Anki field that genuinely
    # starts that way lost its quote on re-import (v3.8.3).
    # &#39; renders as ' in Anki; import unescapes HTML only
    # after the CSV unescape has had its chance, so the quote
    # survives exactly.  A literal &#39; in the card is already
    # &amp;#39; by then, so the two never collide.
    lead = text.lstrip(" ")
    if lead.startswith("'") \
            and _is_formula_cell(lead.lstrip("'")):
        at = escaped.index("'")
        escaped = escaped[:at] + "&#39;" + escaped[at + 1:]
    return escaped


_RESERVED_FILE_RE = re.compile(
    r"^(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(\.|$)",
    re.IGNORECASE)


def safe_export_filename(name, fallback: str = "cardmark") -> str:
    """A deck name as a save-dialog filename (v3.10.503).

    Desktop share export suggested ``{pack name}.cardmark.json``
    raw, so a deck named ``a/b:c`` (or CON, or 80 emoji) gave
    the dialog a path, a reserved device name, or a name over
    the 255-byte filename limit that loses its extension when
    truncated.  Mirrors mobile safeFileName: path-hostile and
    control characters become "-", leading/trailing dots and
    spaces go, at most 80 characters and 180 UTF-8 bytes (room
    for the extension), reserved names get a "_" prefix.
    """
    cleaned = _display_safe(_scalar_text(name))
    cleaned = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "-", cleaned)
    cleaned = cleaned.strip().strip(". ").strip()
    out, size = [], 0
    for ch in cleaned[:80]:
        width = len(ch.encode("utf-8", "replace"))
        if size + width > 180:
            break
        out.append(ch)
        size += width
    cleaned = "".join(out).rstrip(". ")
    if _RESERVED_FILE_RE.match(cleaned):
        cleaned = "_" + cleaned
    return cleaned or fallback or "cardmark"


def _export_card_list(cards) -> list[Card]:
    """Cards as export rows, any stored shape (v3.10.540).

    Restore already reads a card written 題目/答案, with a
    side stored as lines or {text: ...}, tags as one string
    or a {food: true} map, and a hint as lines (v3.10.520 /
    522 / 537) — but export filtered to Card objects only,
    so the same card exported as a header-only CSV, an
    empty Anki file, a share pack with card_count 0 and a
    print sheet with no rows, silently.  Dict cards read
    exactly like restore reads them now; junk items still
    sit out, and a real Card whose fields were mutated
    into those shapes heals the same way.
    """
    # v3.10.541: the deck itself prints/exports too —
    # a deck object (牌組名稱 / 卡片, title / items),
    # a {key: card} map or one bare card, the shapes
    # restore reads (v3.10.538), used to export as an
    # empty sheet beside the cards it plainly holds.
    if isinstance(cards, dict):
        inner = _deck_cards(cards)
        cards = inner if inner is not None \
            else _deck_cards_list(cards)
    rows: list[Card] = []
    for card in _as_cards(cards):
        if isinstance(card, Card):
            if type(card.cloze) is bool and all(
                    type(getattr(card, name)) is str
                    for name in ("question", "answer",
                                 "source", "hint")):
                rows.append(card)
            else:
                rows.append(Card(
                    _side_text(card.question, _QUESTION_KEYS),
                    _side_text(card.answer, _ANSWER_KEYS),
                    card.tags if isinstance(card.tags, list)
                    and all(not isinstance(
                        tag, (dict, list, tuple, set,
                              frozenset))
                        for tag in card.tags)
                    else _tag_list(card.tags),
                    _scalar_text(card.source),
                    card.line, _share_cloze(card),
                    _hint_text(card.hint)))
        elif isinstance(card, dict):
            _found, source = _backup_field(
                card, ("source", "來源", "出處"),
                lambda v: bool(_scalar_text(v).strip()))
            rows.append(Card(
                _card_question(card), _card_answer(card),
                _card_tags(card), _scalar_text(source), 0,
                _share_cloze(card),
                _card_hint(card)))
    return rows



def _export_format(fmt) -> str:
    """Export format named the way it reads (v3.10.554).

    The buttons/files say CSV / Anki .txt / 列印 HTML /
    分享包 .json / Markdown 牌組, and a browser or file
    dialog names the same formats text/csv,
    text/tab-separated-values, text/html,
    application/json and text/markdown (often with a
    charset parameter).  Those spellings -- plus
    csv檔案, Anki匯出, 列印版, 分享包.json and a format
    stored as ["csv"] / {格式: csv} -- raised "unknown
    export format" beside the button that plainly says
    it.  Any spelling counts; pdf and other real formats
    stay unknown.
    """
    if not isinstance(fmt, str):
        fmt = _side_text(fmt, ("format", "fmt", "type",
                               "格式", "類型"))
    fmt = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in _scalar_text(fmt)
        if ch not in "\u200b\u200c\u200d\ufeff")
    fmt = fmt.split(";", 1)[0].strip().lower()
    fmt = re.sub(r"[\s_-]+", " ", fmt)
    fmt = fmt.strip(" .()[]{}")
    # "匯出 csv" / "csv file" / "anki export" name the
    # same format as the bare word.
    for word in ("export", "file", "format", "匯出",
                 "檔案", "格式"):
        if fmt.startswith(word + " "):
            fmt = fmt[len(word) + 1:].strip(" .")
        if word == "匯出" and fmt.startswith(word) \
                and len(fmt) > len(word):
            fmt = fmt[len(word):].strip(" .")
        if fmt.endswith(" " + word):
            fmt = fmt[:-(len(word) + 1)].strip(" .")
        if fmt.endswith(word) and len(fmt) > len(word):
            fmt = fmt[:-len(word)].strip(" .")
    return {
        "csv": "csv", "text/csv": "csv",
        "comma separated": "csv",
        "comma separated values": "csv",
        "試算表": "csv", "excel": "csv",
        "spreadsheet": "csv",
        "anki": "anki", "tsv": "anki", "txt": "anki",
        "anki txt": "anki", "anki tsv": "anki",
        "text": "anki", "text/plain": "anki",
        "text/tab separated values": "anki",
        "tab separated": "anki",
        "tab separated values": "anki",
        "print": "print", "html": "print",
        "text/html": "print", "printable": "print",
        "print html": "print", "列印": "print",
        "列印 html": "print", "列印版": "print",
        "share": "share", "json": "share",
        "application/json": "share",
        "share pack": "share", "分享包": "share",
        "分享": "share", "分享包 json": "share",
        "分享包.json": "share",
        "md": "md", "markdown": "md",
        "text/markdown": "md", "牌組": "md",
        "markdown 牌組": "md", "markdown牌組": "md",
        "markdown deck": "md",
    }.get(fmt, fmt)


def export_cards(cards: list[Card], fmt: str) -> str:
    """Export ``cards`` as CSV, Anki TSV, printable HTML or a
    share pack.

    Round-trip fidelity (export -> :func:`parse_import_text`),
    documented rather than implied (v3.7.8):

    * Both formats carry question/answer/tags; CSV also carries
      hint.  Neither carries ``source`` back in (the CSV column
      is informational; import stamps its own source), and Anki
      has no hint/source columns at all.
    * A question ending in a ``#tag`` (``apple #fruit``) stays
      question text: both exports include a tags column, and
      import only harvests inline ``#tags`` when there is no
      tags column.  Without a tags column (a hand-written
      two-column file, Quizlet text) trailing ``#tags`` still
      harvest, as before.
    * Tags are normalised on export (see :func:`_export_tags`)
      and lower-cased on import, so ``"My Tag"`` round-trips as
      ``"my_tag"`` — stable from the first export on.
    * Anki fields are HTML-escaped (see :func:`_anki_field`);
      Markdown is *not* converted, so ``**bold**`` shows
      literally in Anki.  Tabs in Anki fields become spaces.
    * Import trims leading/trailing whitespace from every field
      and reads HTML entities/markup in CSV fields too, so a
      CSV card whose text is literally ``<b>x</b>`` or
      ``&amp;`` does not come back byte-identical (the Anki
      export of the same card does).
    """
    # v3.10.554: a deck object keeps its own name in
    # the formats that carry one -- converting to rows
    # first dropped it, so the Markdown deck was titled
    # "Imported", the print sheet "CardMark" and the
    # share pack "CardMark deck" beside the deck name
    # restore plainly reads (v3.10.538 / 541 / 542).
    deck_name = _deck_name(cards) \
        if isinstance(cards, dict) else ""
    cards = _export_card_list(cards)
    fmt = _export_format(fmt)
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        # hint last (v3.7.6): older readers/importers that only
        # know question/answer/tags/source keep working, and the
        # header importer maps hint by name on the way back in.
        writer.writerow(["question", "answer", "tags", "source",
                         "hint"])
        for card in cards:
            # v3.10.598: a cloze card is stored as [...] +
            # answer; written verbatim it re-imported as a
            # plain card with a literal [...] question.
            # Restore {{...}} like Markdown/share export;
            # a plain card's literal [...] stays (flag only).
            question = _restore_cloze(card.question,
                                      card.answer) \
                if _share_cloze(card) else card.question
            writer.writerow([_csv_escape_cell(question),
                             _csv_escape_cell(card.answer),
                             _csv_escape_cell(
                                 ";".join(_export_tags(card.tags))),
                             _csv_escape_cell(card.source),
                             _csv_escape_cell(card.hint)])
        # v3.10.16: UTF-8 BOM so Taiwan Windows Excel opens
        # the export as UTF-8 instead of ANSI/Big5 mojibake;
        # our own import strips it (stripBom/utf-8-sig).
        return "\ufeff" + buf.getvalue()
    if fmt == "md":
        return cards_to_deck_text(
            cards, title=deck_name or "Imported")
    if fmt == "print":
        return printable_html(
            cards, title=deck_name or "CardMark")
    if fmt == "share":
        return share_pack_json(
            make_share_pack(cards, deck_name))
    if fmt == "anki":
        lines = []
        for card in cards:
            # v3.10.598: cloze [...] + answer restores to
            # {{...}} like CSV/Markdown/share, or the card
            # re-imports plain (see CSV above).
            question = _restore_cloze(card.question,
                                      card.answer) \
                if _share_cloze(card) else card.question
            lines.append("\t".join([
                _anki_field(question, line_start=True),
                _anki_field(card.answer),
                " ".join(_export_tags(card.tags))]))
        if not lines:
            return ""
        # v3.10.583: say how to read the file.  Without
        # the headers Anki guessed the separator and,
        # with Allow HTML off, showed <br> and entities
        # literally instead of the line breaks and
        # characters they stand for.  CardMark import
        # already reads both headers.
        return ("#separator:tab\n#html:true\n"
                + "\n".join(lines) + "\n")
    raise ValueError(_bilingual(
        f"unknown export format: {fmt}",
        "不支援的匯出格式，請選 CSV、Anki、列印或分享包"))


def stats_report(cards: list[Card], stats: dict[str, dict],
                 today: date | None = None,
                 daily: dict[str, dict] | None = None) -> str:
    today = _clean_today(today)
    today_iso = today.isoformat()
    stats = _as_stats(stats)
    # One pass (v3.8.5): this report used to sweep the deck
    # eight times (reviewed/right/wrong/due/mastered/tags/
    # favourites/leeches), re-reading every record and, via
    # is_due, re-cleaning ``today`` per card.  Every number
    # below is the same definition as before, read once.
    # Mastered keeps the shared mastery definition (reps >= 3
    # and accuracy >= 80%, v3.7.7), leeches the is_leech rule
    # on the raw (unclamped) counters exactly as is_leech
    # reads them.
    seen: set[str] = set()
    alias_stats = _alias_stats_index(stats)
    total = reviewed = right = wrong = due = mastered = 0
    favourites = leeches = 0
    tag_counts: dict[str, int] = {}
    clean_tag_cache: dict = {}
    for card in _only_cards(cards):
        card_id = card.id
        if card_id in seen:
            continue
        seen.add(card_id)
        total += 1
        rec = _stats_record(stats, alias_stats, card_id)
        record = rec if isinstance(rec, dict) else {}
        raw_right, raw_wrong = _raw_counts(record)
        right += raw_right if raw_right > 0 else 0
        wrong += raw_wrong if raw_wrong > 0 else 0
        if _record_day(record, "last_reviewed", "last"):
            reviewed += 1
        if not _is_suspended(record) \
                and _is_due(rec, today, today_iso):
            due += 1
        if _mastery_level_from_counts(
                max(0, raw_right), max(0, raw_wrong),
                _record_count(record, "reps")) >= 3:
            mastered += 1
        if _record_favorite(record):
            favourites += 1
        ease = record.get("ease", DEFAULT_EASE)
        if record and (raw_wrong >= LEECH_WRONG_THRESHOLD
                       or (max(0, raw_right)
                           + max(0, raw_wrong) >= 3
                           and (ease if type(ease) is float
                                and ease == ease
                                else _safe_float(
                                    ease, DEFAULT_EASE))
                           <= LEECH_EASE_THRESHOLD)):
            leeches += 1
        # v3.10.520: canonical tags, once per card —
        # Food/food/ＦＯＯＤ counted as three tags (and a
        # card carrying two spellings counted twice) while
        # the filter and the phone read one.  Tags repeat
        # across the deck; clean each spelling once.
        card_tags: set[str] = set()
        if isinstance(card.tags, (str, dict)):
            card_tags.update(_tag_list(card.tags))
            raw_tags = []
        else:
            raw_tags = _tag_items(card.tags)
        for tag in raw_tags:
            clean_tags = clean_tag_cache.get(tag) \
                if type(tag) is str else None
            if clean_tags is None:
                clean_tags = tuple(_tag_list([tag]))
                if type(tag) is str \
                        and len(clean_tag_cache) < 4096:
                    clean_tag_cache[tag] = clean_tags
            card_tags.update(clean_tags)
        for clean_tag in card_tags:
            tag_counts[clean_tag] = \
                tag_counts.get(clean_tag, 0) + 1
    accuracy = (right / (right + wrong) * 100) if (right + wrong) else 0.0

    # Bilingual copy (v3.8.6): English lead + Chinese gloss,
    # the same shape as the CLI errors; the old title also
    # still said Flashdrill instead of CardMark.
    lines = [
        "CardMark statistics / CardMark 統計",
        "=====================",
        f"Cards:          {total}（卡片）",
        f"Reviewed:       {reviewed}（已複習）",
        f"New:            {total - reviewed}（新卡）",
        f"Due today:      {due}（今日到期）",
        f"Mastered:       {mastered} "
        "(right at least 3 times and at least 80% right)"
        "（已精熟）",
        f"Total answers:  {right + wrong} ({right} right, {wrong} wrong)"
        "（總作答：答對／答錯）",
        # No answers yet reads as a dash, not 0.0% — the
        # stats page rule since v3.8.1/v3.10.431; the CLI
        # report still claimed 0% accuracy for a new deck.
        f"Accuracy:       "
        + (f"{accuracy:.1f}%" if (right + wrong) else "—")
        + "（正確率）",
        f"Favourites:     {favourites}（收藏）",
        f"Hard cards:     {leeches} "
        "(wrong at least 4 times, or very hard to "
        "remember)（困難卡）",
    ]
    if daily:
        week = last_n_days(daily, 7, today)
        streak = study_streak_days(daily, today)
        lines.append(
            f"Study streak:   {streak} "
            f"{_count_noun(streak, 'day')}"
            "（連續學習天數）")
        # Date-labelled, oldest first (v3.8.4): seven bare
        # numbers gave a screen-reader user no way to tell
        # which day each count belonged to.
        lines.append(
            "Last 7 days:    "
            + ", ".join(f'{d["date"]}={d["reviewed"]}'
                        for d in week)
            + " reviews (oldest first)（最近 7 天，舊到新）")
    if tag_counts:
        lines.append("")
        lines.append("Tags: / 標籤：")
        for tag, count in sorted(tag_counts.items()):
            lines.append(f"  #{tag}: {count}")
    return "\n".join(lines)


_NON_WORD_RE = re.compile(r"[^\w\s+\-*/#%=<>]", flags=re.UNICODE)
_PLAIN_NORM_RE = re.compile(r"(?:[^\W_]|\s)*")
_SPACE_RE = re.compile(r"\s+")
# Full-width ASCII, ideographic space and invisible joiners
# copied from a web page (v3.10.482): options that look the
# same are the same option — a decomposed café used to
# normalise to "cafe" (the combining mark was stripped as
# punctuation) while the composed spelling stayed "café",
# so both could appear as MC options, and Ｐａｒｉｓ sat
# next to Paris.  Accents themselves still distinguish
# (café is not cafe), like the deck/tag name rule.
_NORM_FOLD_NEEDED_RE = re.compile(
    "[\uff01-\uff5e\u3000\u00ad\u200b-\u200d\ufeff"
    "\u0391\u0392\u0395\u0396\u0397\u0399\u039a\u039c"
    "\u039d\u039f\u03a1\u03a4\u03a7\u03ba\u03bd\u03bf"
    "\u03c1\u03c7\u03f0\u03f1\u0410\u0412\u0415\u041a"
    "\u041c\u041d\u041e\u0420\u0421\u0422\u0425\u0430"
    "\u0435\u043e\u0440\u0441\u0445\u0443\u0455\u0456"
    "\u0458\u2070\u00b9\u00b2\u00b3\u2074-\u2079\u207a"
    "\u207b\u2080-\u208a\u208b"
    "\u0660-\u0669\u06f0-\u06f9\u07c0-\u07c9"
    "\u0966-\u096f\u09e6-\u09ef\u0a66-\u0a6f"
    "\u0ae6-\u0aef\u0b66-\u0b6f\u0be6-\u0bef"
    "\u0c66-\u0c6f\u0ce6-\u0cef\u0d66-\u0d6f"
    "\u0de6-\u0def\u0e50-\u0e59\u0ed0-\u0ed9"
    "\u0f20-\u0f29\u1040-\u1049\u1090-\u1099"
    "\u17e0-\u17e9\u1810-\u1819\u1946-\u194f"
    "\u19d0-\u19d9\u1a80-\u1a89\u1a90-\u1a99"
    "\u1b50-\u1b59\u1bb0-\u1bb9\u1c40-\u1c49"
    "\u1c50-\u1c59\ua620-\ua629\ua8d0-\ua8d9"
    "\ua900-\ua909\ua9d0-\ua9d9\ua9f0-\ua9f9"
    "\uaa50-\uaa59\uaab0-\uaab9\uabf0-\uabf9]")
_NORM_INVISIBLE = {0x00AD: None, 0x200B: None, 0x200C: None,
                   0x200D: None, 0xFEFF: None,
                   0x2212: "-", 0x2044: "/"}
# v3.10.514: letters that look exactly like Latin ones
# (Cyrillic а/е/о/р/с/х/у, Greek capitals, ο/ρ/χ/ν/κ)
# used to sit next to their twin as MC options — two
# options that look identical, both right.  Superscript
# and subscript digits did the same ("x²" next to "x2",
# "H₂O" next to "H2O"), and a digit written in another
# script ("٢" for 2) was a different option on the phone
# while the desktop keyed it as the same number.  All of
# these fold to the plain spelling; genuinely different
# letters (д, ж, λ, π) still distinguish.  Mirrors
# mobile LOOKALIKE_FOLD.
_NORM_LOOKALIKE = {}
for _src, _dst in (
        ("аеорсхуѕіј", "aeopcxy sij".replace(" ", "")),
        ("АВЕКМНОРСТХ", "ABEKMHOPCTX"),
        ("ΑΒΕΗΙΚΜΝΟΡΤΧΖ", "ABEHIKMNOPTXZ"),
        ("κνορχϰϱ", "kvo pxkp".replace(" ", "")),
        ("⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻", "0123456789+-"),
        ("₀₁₂₃₄₅₆₇₈₉₊₋", "0123456789+-")):
    for _ch, _rep in zip(_src, _dst):
        _NORM_LOOKALIKE[ord(_ch)] = _rep
for _base in (0x0660, 0x06F0, 0x07C0, 0x0966, 0x09E6,
              0x0A66, 0x0AE6, 0x0B66, 0x0BE6, 0x0C66,
              0x0CE6, 0x0D66, 0x0DE6, 0x0E50, 0x0ED0,
              0x0F20, 0x1040, 0x1090, 0x17E0, 0x1810,
              0x1946, 0x19D0, 0x1A80, 0x1A90, 0x1B50,
              0x1BB0, 0x1C40, 0x1C50, 0xA620, 0xA8D0,
              0xA900, 0xA9D0, 0xA9F0, 0xAA50, 0xAAB0,
              0xABF0):
    for _digit in range(10):
        _NORM_LOOKALIKE[_base + _digit] = str(_digit)
del _src, _dst, _ch, _rep, _base, _digit


def normalize_answer(text: str) -> str:
    # Plain alnum/whitespace (v3.8.5, same proof as the
    # typed fast path): case-fold + collapse is the whole
    # canonical form; the folded form must stay plain.
    # v3.10.482: the fast path only serves text already in
    # canonical spelling — NFC-composed, no full-width or
    # invisible characters to fold first.
    if type(text) is str and _PLAIN_NORM_RE.fullmatch(text) \
            and not _NORM_FOLD_NEEDED_RE.search(text) \
            and unicodedata.is_normalized("NFC", text):
        folded = text.casefold()
        if _PLAIN_NORM_RE.fullmatch(folded):
            return " ".join(folded.split())
    # A photo in the expected answer is not something to type.
    # split()/join() collapses exactly the whitespace re \s
    # matches (both are Py_UNICODE_ISSPACE), without a second
    # regex pass over every card in a 20,000-card sweep.
    text = strip_images(text)
    if not text.isascii():
        text = unicodedata.normalize(
            "NFC", text.translate(_FULLWIDTH)
            .translate(_NORM_INVISIBLE)
            .translate(_NORM_LOOKALIKE))
    text = text.casefold()
    if _NON_WORD_RE.search(text):
        text = _NON_WORD_RE.sub(" ", text)
    return " ".join(text.split())


# ---------------------------------------------------------------------------
# v3.4.0: speech text, multiple choice, timed exam, deck summaries,
# progress backup/restore (shared by desktop + mobile formats)
# ---------------------------------------------------------------------------

BACKUP_KIND = "cardmark-backup"
BACKUP_VERSION = 1


_SPEECH_FENCE_RE = re.compile(r"```[a-zA-Z0-9_-]*")
_SPEECH_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_SPEECH_MARK_RE = re.compile(r"[#>*_`~|]+")
_SPEECH_SPACE_RE = re.compile(r"\s+")
_SPEECH_CHARS = frozenset("#>*_`~|[]{}")
_SPEECH_CHAR_RE = re.compile(r"[#>*_`~|\[\]{}]")


def speech_text(text: str) -> str:
    """Plain text fit for text-to-speech: images/markdown removed."""
    # Controls / bidi overrides are not speakable (v3.8.4);
    # they become spaces so a control-only card stays empty
    # instead of reading as a replacement character.
    text = _DISPLAY_UNSAFE_RE.sub(" ", strip_images(strip_occlusions(_scalar_text(text))))
    # Plain cards (the overwhelming majority) skip every markdown
    # regex; whitespace still collapses.  A compiled search scans
    # in C — frozenset.intersection(text) iterated every char in
    # Python and dominated 20,000-card eligibility sweeps.
    if not _SPEECH_CHAR_RE.search(text):
        return " ".join(text.split())
    text = _SPEECH_FENCE_RE.sub(" ", text)
    text = text.replace("```", " ").replace("{{", "").replace("}}", "")
    text = _sub_md_links(text)
    # v3.10.633: ">" is Markdown quote markup only at a
    # quote position; in a typed arrow/comparison it is
    # the answer itself.  Stripping every ">" turned
    # "->" into "-", "=>" into "=", "a >= b" into
    # "a = b" and a lone ">" into nothing, so multiple
    # choice / Match showed a different (or no) option
    # than the card holds.  Shield math ">" through the
    # markup pass; a leading "> quote" still strips.
    # Mobile speechText mirrors this.
    # v3.10.635: the "~" of a typed approx (~=) is the
    # answer itself, not strikethrough markup; stripping
    # it turned "~=" into "=" and "a ~= b" into "a = b"
    # in multiple choice / Match, like ">" above.
    # "~~struck~~" still strips.  Mobile mirrors.
    if "~=" in text:
        text = text.replace("~=", "\ue108=")
    if ">" in text:
        chars = list(text)
        for i, ch in enumerate(chars):
            if ch != ">":
                continue
            prev = text[i - 1] if i else ""
            nxt = text[i + 1] if i + 1 < len(text) else ""
            prev_ns = text[:i].rstrip()
            prev_ns = prev_ns[-1] if prev_ns else ""
            rest = text[i + 1:].lstrip()
            next_ns = rest[0] if rest else ""
            if ((prev and prev in "-=<!") or nxt == "="
                    or (prev_ns.isalnum() and next_ns.isalnum())
                    # v3.10.641: a trailing ">" after a word
                    # is the answer too ("a >", "5 >", "<x>");
                    # stripping it made "a >" show as "a" in
                    # multiple choice / Match, colliding with
                    # plain "a", while "a <" and "a >=" kept
                    # theirs.  Mobile speechText mirrors.
                    or (prev_ns.isalnum() and not next_ns)
                    or (not prev_ns and nxt.isdigit())
                    or text.strip() == ">"):
                chars[i] = "\ue107"
        text = "".join(chars)
    # v3.10.636: "*", "#", "_" and "|" inside a real
    # answer are not Markdown either: "2*3" showed as
    # "2 3", "C#" as "C", "a_b" as "a b" and "|x|" as
    # "x" in multiple choice / Match, so the option on
    # screen was a different answer than the card
    # holds (and "C#" collided with plain "C").
    # Shield them when they sit inside / beside word
    # characters or stand alone; "**bold**", "_ital_",
    # "# heading" and table pipes still strip.
    # Mobile speechText mirrors this.
    # v3.10.638: a single "~" meaning about / a range is
    # the answer itself too: "~5" showed as "5", "3~5"
    # as "3 5" and a lone "~" vanished in multiple
    # choice / Match.  Shield it in about/range
    # positions; "~~struck~~" and "~x~" still strip.
    # Mobile speechText mirrors this.
    if any(c in text for c in "*#_|~"):
        shield = {"*": "\ue109", "#": "\ue10a",
                  "_": "\ue10b", "|": "\ue10c",
                  "~": "\ue108"}
        chars = list(text)
        lone = text.strip()
        for i, ch in enumerate(chars):
            if ch not in shield:
                continue
            prev = text[i - 1] if i else ""
            nxt = text[i + 1] if i + 1 < len(text) else ""
            before = text[:i].rstrip()
            prev_ns = before[-1] if before else ""
            rest = text[i + 1:].lstrip()
            next_ns = rest[0] if rest else ""
            keep = lone == ch
            if ch == "*":
                keep = keep or (prev_ns.isalnum()
                                and next_ns.isalnum()
                                and prev != "*" and nxt != "*")
            elif ch == "#":
                keep = keep or prev.isalnum() or (
                    not prev_ns and nxt.isdigit())
            elif ch == "_":
                keep = keep or (prev.isalnum()
                                and nxt.isalnum())
            elif ch == "|":
                keep = keep or (prev.isalnum()
                                or nxt.isalnum()) and (
                    prev != "|" and nxt != "|")
            elif ch == "~":
                keep = keep or (
                    prev != "~" and nxt != "~" and (
                        (prev_ns.isalnum()
                         and next_ns.isalnum())
                        or (not prev_ns and next_ns.isdigit())
                        or (prev.isdigit() and not next_ns)))
            if keep:
                chars[i] = shield[ch]
        text = "".join(chars)
    text = _SPEECH_MARK_RE.sub(" ", text)
    return " ".join(text.split()).replace(
        "\ue107", ">").replace("\ue108", "~").replace(
        "\ue109", "*").replace("\ue10a", "#").replace(
        "\ue10b", "_").replace("\ue10c", "|")


# v3.10.478: script -> BCP-47 for read-aloud.  Only Han /
# kana / Hangul syllables used to be recognised, so Bopomofo,
# halfwidth kana, Hangul jamo, extension Han and every other
# script (Cyrillic, Greek, Hebrew, Arabic, Thai, Devanagari…)
# fell through to en-US: the English voice garbled it and the
# "no voice for this language" note never fired, because an
# English voice exists.  Mirrors mobile SPEECH_SCRIPT_RANGES.
_SPEECH_SCRIPT_RANGES = (
    # Bopomofo + Han (incl. extensions / compatibility)
    ((0x3100, 0x312F), (0x31A0, 0x31BF), (0x3400, 0x4DBF),
     (0x4E00, 0x9FFF), (0xF900, 0xFAFF), (0x20000, 0x2FA1F),
     "zh-TW"),
    # Kana, incl. halfwidth and small extensions
    ((0x3040, 0x30FF), (0x31F0, 0x31FF), (0xFF66, 0xFF9D),
     "ja-JP"),
    # Hangul syllables + jamo (conjoining / compatibility)
    ((0x1100, 0x11FF), (0x3130, 0x318F), (0xA960, 0xA97F),
     (0xAC00, 0xD7A3), (0xD7B0, 0xD7FF), "ko-KR"),
    ((0x0400, 0x04FF), (0x0500, 0x052F), "ru-RU"),
    ((0x0370, 0x03FF), (0x1F00, 0x1FFF), "el-GR"),
    ((0x0590, 0x05FF), "he-IL"),
    ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF),
     (0xFB50, 0xFDFF), (0xFE70, 0xFEFF), "ar-SA"),
    ((0x0900, 0x097F), "hi-IN"),
    ((0x0980, 0x09FF), "bn-IN"),
    ((0x0A00, 0x0A7F), "pa-IN"),
    ((0x0A80, 0x0AFF), "gu-IN"),
    ((0x0B00, 0x0B7F), "or-IN"),
    ((0x0B80, 0x0BFF), "ta-IN"),
    ((0x0C00, 0x0C7F), "te-IN"),
    ((0x0C80, 0x0CFF), "kn-IN"),
    ((0x0D00, 0x0D7F), "ml-IN"),
    ((0x0D80, 0x0DFF), "si-LK"),
    ((0x0E00, 0x0E7F), "th-TH"),
    ((0x0E80, 0x0EFF), "lo-LA"),
    ((0x1000, 0x109F), "my-MM"),
    ((0x10A0, 0x10FF), "ka-GE"),
    ((0x1200, 0x137F), "am-ET"),
    ((0x1780, 0x17FF), "km-KH"),
    ((0x1800, 0x18AF), "mn-MN"),
    ((0x0530, 0x058F), "hy-AM"),
)
# Letters only one language in the script uses: Ukrainian
# і/ї/є/ґ inside Cyrillic, Persian پ/چ/گ/ژ inside Arabic.
_SPEECH_SCRIPT_MARKERS = (
    ("ru-RU", "uk-UA", frozenset("іїєґІЇЄҐ")),
    # v3.10.534: letters only one Cyrillic language uses —
    # Macedonian ѓ/ќ, Serbian ђ/ћ/џ and Kazakh ә/ғ/қ/ң/ұ/һ
    # used to read as Russian.  Urdu/Pashto letters did
    # the same inside Arabic script: an Urdu card carrying
    # ٹ/ڈ/ڑ read as Persian (پ is an Urdu letter too), so
    # the Urdu/Pashto markers are checked first.
    ("ru-RU", "mk-MK", frozenset("ѓќЃЌ")),
    ("ru-RU", "sr-RS", frozenset("ђћџЂЋЏ")),
    ("ru-RU", "kk-KZ", frozenset("әғқңұһӘҒҚҢҰҺ")),
    ("ar-SA", "ps-AF", frozenset("ښږڅځډړڼېۍ")),
    ("ar-SA", "ur-PK", frozenset("ٹڈڑےھ")),
    ("ar-SA", "fa-IR", frozenset("پچگژ")),
)
# Latin-script languages with letters/punctuation English
# never uses (é alone stays English — café is an English
# card too often to flip on it).
_SPEECH_LATIN_MARKERS = (
    ("es-ES", frozenset("ñÑ¡¿")),
    ("de-DE", frozenset("ßẞ")),
    ("tr-TR", frozenset("ğĞışİ")),
    ("pl-PL", frozenset("ąćęłńśźżĄĆĘŁŃŚŹŻ")),
    ("hu-HU", frozenset("őűŐŰ")),
    # v3.10.534: č/ď/ň/š/ť/ž are Czech/Slovak letters
    # English never uses — "čau" used to read as English.
    ("cs-CZ", frozenset("řůěčďňšťžŘŮĚČĎŇŠŤŽ")),
    ("is-IS", frozenset("þðÞÐ")),
    ("mt-MT", frozenset("ħĦ")),
    ("lv-LV", frozenset("ģķļņĢĶĻŅ")),
    ("lt-LT", frozenset("ėįųĖĮŲ")),
    ("cy-GB", frozenset("ŵŷŴŶ")),
    ("eo", frozenset("ĉĝĥĵŝŭĈĜĤĴŜŬ")),
    ("ro-RO", frozenset("ășțĂȘȚ")),
    ("pt-PT", frozenset("ãõÃÕ")),
    ("vi-VN", frozenset("đơưĐƠƯ")),
    ("fr-FR", frozenset("œŒ")),
)


def detect_speech_language(text: str) -> str:
    """BCP-47 tag for TTS from the text's script.

    A non-Latin script wins over Latin letters (an English
    voice skips Han/Cyrillic entirely, while a Chinese or
    Russian voice still reads the English words), kana with
    kanji is Japanese, and plain Latin is English unless a
    marker letter says otherwise.  Mirrors mobile
    detectSpeechLanguage.
    """
    clean = speech_text(text)
    counts: dict[str, int] = {}
    for ch in clean:
        code = ord(ch)
        if code < 0x300:
            continue
        for entry in _SPEECH_SCRIPT_RANGES:
            if any(lo <= code <= hi for lo, hi in entry[:-1]):
                tag = entry[-1]
                counts[tag] = counts.get(tag, 0) + 1
                break
    kana = counts.get("ja-JP", 0)
    han = counts.get("zh-TW", 0)
    if kana and kana >= han // 4:
        return "ja-JP"
    if counts:
        # Most letters of one script wins; ties keep the old
        # order (Han before Hangul before the rest, in table
        # order) so mixed cards do not flip on a coin toss.
        best = max(
            _SPEECH_SCRIPT_RANGES,
            key=lambda entry: counts.get(entry[-1], 0))[-1]
        for base, marked, letters in _SPEECH_SCRIPT_MARKERS:
            if best == base and any(ch in letters for ch in clean):
                return marked
        return best
    best_tag, best_n = "en-US", 0
    for tag, letters in _SPEECH_LATIN_MARKERS:
        n = sum(1 for ch in clean if ch in letters)
        if n > best_n:
            best_tag, best_n = tag, n
    return best_tag


# v3.10.534: a read-aloud language written the way it
# reads is the same language.  Only the exact BCP-47
# spelling detect_speech_language emits was understood
# downstream: "zh_TW" / "ZH-tw" / "zh-Hant" / "中文" /
# "english" found no macOS voice at all (honest
# unavailable beside a voice that fits), a junk or
# missing language crashed the desktop command builder
# or rode into the engine as-is, and on the phone a
# voice tagged "zh-Hant" lost to a zh-CN voice listed
# first.  Canonicalise here; junk reads as None so the
# caller falls back to detecting from the text.
# Mirrors mobile cleanSpeechLanguage.
_SPEECH_LANGUAGE_DEFAULTS = {
    "zh": "zh-TW", "en": "en-US", "ja": "ja-JP",
    "ko": "ko-KR", "ru": "ru-RU", "uk": "uk-UA",
    "el": "el-GR", "he": "he-IL", "ar": "ar-SA",
    "fa": "fa-IR", "ur": "ur-PK", "ps": "ps-AF",
    "th": "th-TH", "hi": "hi-IN", "bn": "bn-IN",
    "pa": "pa-IN", "gu": "gu-IN", "or": "or-IN",
    "ta": "ta-IN", "te": "te-IN", "kn": "kn-IN",
    "ml": "ml-IN", "si": "si-LK", "lo": "lo-LA",
    "my": "my-MM", "ka": "ka-GE", "am": "am-ET",
    "km": "km-KH", "mn": "mn-MN", "hy": "hy-AM",
    "es": "es-ES", "de": "de-DE", "tr": "tr-TR",
    "pl": "pl-PL", "hu": "hu-HU", "cs": "cs-CZ",
    "ro": "ro-RO", "pt": "pt-PT", "vi": "vi-VN",
    "fr": "fr-FR", "mk": "mk-MK", "sr": "sr-RS",
    "kk": "kk-KZ", "is": "is-IS", "mt": "mt-MT",
    "lv": "lv-LV", "lt": "lt-LT", "et": "et-EE",
    "cy": "cy-GB", "eo": "eo", "it": "it-IT",
    "nl": "nl-NL", "sv": "sv-SE", "da": "da-DK",
    "nb": "nb-NO", "fi": "fi-FI", "id": "id-ID",
    "bg": "bg-BG", "sk": "sk-SK", "ca": "ca-ES",
}
_SPEECH_LANGUAGE_NAMES = {
    "中文": "zh-TW", "繁體中文": "zh-TW",
    "繁体中文": "zh-TW", "简体中文": "zh-CN",
    "簡體中文": "zh-CN", "英文": "en-US",
    "日文": "ja-JP", "韓文": "ko-KR", "俄文": "ru-RU",
    "烏克蘭文": "uk-UA", "希臘文": "el-GR",
    "希伯來文": "he-IL", "阿拉伯文": "ar-SA",
    "波斯文": "fa-IR", "烏爾都文": "ur-PK",
    "普什圖文": "ps-AF", "泰文": "th-TH",
    "印地文": "hi-IN", "孟加拉文": "bn-IN",
    "旁遮普文": "pa-IN", "古吉拉特文": "gu-IN",
    "奧里亞文": "or-IN", "泰米爾文": "ta-IN",
    "泰盧固文": "te-IN", "卡納達文": "kn-IN",
    "馬拉雅拉姆文": "ml-IN", "僧伽羅文": "si-LK",
    "寮文": "lo-LA", "緬甸文": "my-MM",
    "喬治亞文": "ka-GE", "阿姆哈拉文": "am-ET",
    "高棉文": "km-KH", "蒙古文": "mn-MN",
    "亞美尼亞文": "hy-AM", "西班牙文": "es-ES",
    "德文": "de-DE", "土耳其文": "tr-TR",
    "波蘭文": "pl-PL", "匈牙利文": "hu-HU",
    "捷克文": "cs-CZ", "羅馬尼亞文": "ro-RO",
    "葡萄牙文": "pt-PT", "越南文": "vi-VN",
    "法文": "fr-FR",
}


def clean_speech_language(value):
    """A read-aloud language tag as BCP-47, or None.

    "zh_TW" / "ZH-tw" / "zh-Hant" / "zh" / "中文" /
    "english" are the same language; junk is None."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text in _SPEECH_LANGUAGE_NAMES:
        return _SPEECH_LANGUAGE_NAMES[text]
    folded = _backup_fold(text)
    for primary, tag in _SPEECH_LANGUAGE_DEFAULTS.items():
        if folded in (primary + "language",):
            return tag
    names = {
        "chinese": "zh-TW", "english": "en-US",
        "japanese": "ja-JP", "korean": "ko-KR",
        "russian": "ru-RU", "ukrainian": "uk-UA",
        "greek": "el-GR", "hebrew": "he-IL",
        "arabic": "ar-SA", "persian": "fa-IR",
        "urdu": "ur-PK", "pashto": "ps-AF",
        "thai": "th-TH", "hindi": "hi-IN",
        "bengali": "bn-IN", "punjabi": "pa-IN",
        "gujarati": "gu-IN", "odia": "or-IN",
        "tamil": "ta-IN", "telugu": "te-IN",
        "kannada": "kn-IN", "malayalam": "ml-IN",
        "sinhala": "si-LK", "lao": "lo-LA",
        "burmese": "my-MM", "georgian": "ka-GE",
        "amharic": "am-ET", "khmer": "km-KH",
        "mongolian": "mn-MN", "armenian": "hy-AM",
        "spanish": "es-ES", "german": "de-DE",
        "turkish": "tr-TR", "polish": "pl-PL",
        "hungarian": "hu-HU", "czech": "cs-CZ",
        "romanian": "ro-RO", "portuguese": "pt-PT",
        "vietnamese": "vi-VN", "french": "fr-FR",
        "macedonian": "mk-MK", "serbian": "sr-RS",
        "kazakh": "kk-KZ", "icelandic": "is-IS",
        "maltese": "mt-MT", "latvian": "lv-LV",
        "lithuanian": "lt-LT", "estonian": "et-EE",
        "welsh": "cy-GB", "esperanto": "eo",
        "italian": "it-IT", "dutch": "nl-NL",
        "swedish": "sv-SE", "danish": "da-DK",
        "norwegian": "nb-NO", "finnish": "fi-FI",
        "indonesian": "id-ID", "bulgarian": "bg-BG",
        "slovak": "sk-SK", "catalan": "ca-ES",
    }
    if folded in names:
        return names[folded]
    parts = [p for p in re.split(
        r"[-_\s－−]+", text) if p]
    if not parts or not re.fullmatch(
            r"[A-Za-z]{2,3}", parts[0]):
        return None
    primary = parts[0].lower()
    rest = parts[1:]
    # Script subtags name the variant the voice must
    # match: Traditional Chinese is zh-TW here, not a
    # zh-CN voice that happens to be listed first.
    script = next((p.lower() for p in rest
                   if len(p) == 4 and p.isalpha()), None)
    if primary == "zh" and script in ("hant", "hans"):
        return "zh-TW" if script == "hant" else "zh-CN"
    region = next((p.upper() for p in rest
                   if re.fullmatch(r"[A-Za-z]{2}|\d{3}", p)),
                  None)
    if region:
        return f"{primary}-{region}"
    if script:
        return f"{primary}-{script.title()}"
    return _SPEECH_LANGUAGE_DEFAULTS.get(primary, primary)


_MC_NUM_RE = re.compile(
    r"^([+-]?)(\d[\d,]*(?:\.\d*)?|\.\d+)(%?)$")
_MC_FRAC_RE = re.compile(r"^([+-]?\d+)/(\d+)(%?)$")
# v3.10.482: mixed numbers and vulgar fractions are the
# same value as their plain fraction — "1 1/2" used to
# lose its space and key as 11/2 (so 3/2 could distract
# for it, and 11/2 could not), and "½" / "1½" / "1⁄2"
# keyed as nothing at all next to "1/2".
_MC_MIXED_RE = re.compile(
    r"^([+-]?)(\d+)\s+(\d+)/(\d+)(%?)$")
_MC_VULGAR = {
    "¼": (1, 4), "½": (1, 2), "¾": (3, 4), "⅐": (1, 7),
    "⅑": (1, 9), "⅒": (1, 10), "⅓": (1, 3), "⅔": (2, 3),
    "⅕": (1, 5), "⅖": (2, 5), "⅗": (3, 5), "⅘": (4, 5),
    "⅙": (1, 6), "⅚": (5, 6), "⅛": (1, 8), "⅜": (3, 8),
    "⅝": (5, 8), "⅞": (7, 8), "↉": (0, 3),
}
_MC_VULGAR_RE = re.compile(
    r"^([+-]?)(\d*)\s*([" + "".join(_MC_VULGAR) + r"])(%?)$")



# v3.10.630: a symbol typed the plain way is the same
# multiple-choice option as the symbol itself (!= next
# to the not-equal sign made two options correct, like
# "2.0" next to "2" before v3.10.426).  Arrow words keep
# direction apart (right is not left); the rest folds
# through normalize_question, which already reads both
# spellings (v3.10.623/v3.10.627).  Mobile mirrors in
# mcEquivKey.
_MC_ARROW_WORDS = {
    "<->": " arrowlr ", "↔": " arrowlr ",
    "<=>": " dblarrowlr ", "⇔": " dblarrowlr ",
    "->": " arrowr ", "→": " arrowr ",
    "<-": " arrowl ", "←": " arrowl ",
    "=>": " dblarrowr ", "⇒": " dblarrowr ",
    "!<->": " negarrowlr ", "↮": " negarrowlr ",
    "!<=>": " negdblarrowlr ", "⇎": " negdblarrowlr ",
    "!->": " negarrowr ", "↛": " negarrowr ",
    "!<-": " negarrowl ", "↚": " negarrowl "}


def _mc_symbol_key(raw: str) -> str | None:
    if not (_QUESTION_ARROW_RE.search(raw)
            or _QUESTION_SYMBOL_RE.search(raw)):
        return None
    folded = _QUESTION_ARROW_RE.sub(
        lambda m: _MC_ARROW_WORDS[m.group(0)], raw)
    key = normalize_question(folded)
    return f"sym:{key}" if key else None

def mc_equiv_key(text) -> str | None:
    """Canonical key for plain numeric options (v3.10.427).

    "2", "2.0", "2.00" and "4/2" are the same answer, and
    "1,000" is "1000" — using one as a distractor for the
    other made two options correct.  Percent keeps its own
    lane ("50%" is not filed as "0.5": the question may be
    asking for a percent).  Non-numeric text returns None.
    Mirrors mobile mcEquivKey.
    """
    # v3.10.514: the same value written another way is the
    # same option — "1e3" sat next to "1000", "50 percent"
    # next to "50%", "1'000" next to "1000", a full-width
    # percent sign broke the mixed-fraction key ("1 1/2％"
    # keyed as 11/2), digits in another script keyed on
    # desktop but not on the phone, and "2026/12/31" sat
    # next to "2026-12-31".  Fold the spellings first, then
    # key scientific notation, the percent word and a
    # plain calendar date like their plain forms.
    raw = _scalar_text(text).strip() \
        .replace("\u2212", "-").replace("\u2044", "/")
    if not raw.isascii():
        raw = raw.translate(_FULLWIDTH)
        raw = "".join(
            str(unicodedata.digit(ch))
            if unicodedata.category(ch) == "Nd" else ch
            for ch in raw)
    pct_word = re.match(
        r"^(.*?)\s*(?:percent|per\s+cent)$", raw,
        flags=re.IGNORECASE)
    if pct_word and pct_word.group(1):
        raw = pct_word.group(1).strip() + "%"
    match = _MC_MIXED_RE.match(raw)
    if match:
        sign, whole, num, denom, pct = match.groups()
        if not int(denom):
            return None
        value = Fraction(int(whole) * int(denom) + int(num),
                         int(denom))
        if sign == "-":
            value = -value
        return f"num:{value.numerator}/{value.denominator}:{pct}"
    match = _MC_VULGAR_RE.match(raw)
    if match:
        sign, whole, glyph, pct = match.groups()
        num, denom = _MC_VULGAR[glyph]
        value = Fraction(int(whole or "0") * denom + num, denom)
        if sign == "-":
            value = -value
        return f"num:{value.numerator}/{value.denominator}:{pct}"
    clean = unicodedata.normalize(
        "NFKC", raw).strip().replace(" ", "") \
        .replace("\u2044", "/")
    clean = re.sub(r"(?<=\d)['\u2019](?=\d)", "", clean)
    match = re.match(
        r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$", clean)
    if match:
        year, month, day = (int(part)
                            for part in match.groups())
        try:
            date(year, month, day)
        except ValueError:
            return None
        return f"date:{year}-{month}-{day}"
    match = re.match(
        r"^([+-]?)(\d[\d,]*(?:\.\d*)?|\.\d+)"
        r"[eE]([+-]?\d+)(%?)$", clean)
    if match:
        sign, digits, exp, pct = match.groups()
        exp = int(exp)
        if abs(exp) > 400:
            return None
        digits = digits.replace(",", "")
        whole, _, frac = digits.partition(".")
        value = Fraction(
            int(whole or "0") * 10 ** len(frac)
            + int(frac or "0"), 10 ** len(frac))
        value *= Fraction(10) ** exp
        if sign == "-":
            value = -value
        return f"num:{value.numerator}/{value.denominator}" \
            f":{pct}"
    match = _MC_FRAC_RE.match(clean)
    if match:
        denom = int(match.group(2))
        if not denom:
            return None
        value = Fraction(int(match.group(1)), denom)
        return f"num:{value.numerator}/{value.denominator}" \
            f":{match.group(3)}"
    match = _MC_NUM_RE.match(clean)
    if not match:
        # v3.10.630: not numeric — a typed/symbol option
        # still keys as its symbol (above).
        return _mc_symbol_key(raw)
    sign, digits, pct = match.groups()
    digits = digits.replace(",", "")
    if "." in digits:
        whole, _, frac = digits.partition(".")
    else:
        whole, frac = digits, ""
    value = Fraction(int(whole or "0") * 10 ** len(frac)
                     + int(frac or "0"), 10 ** len(frac))
    if sign == "-":
        value = -value
    return f"num:{value.numerator}/{value.denominator}:{pct}"


def _mc_contains_answer(correct_norm: str,
                        candidate_norm: str) -> bool:
    """True when one option's words sit inside the other's
    (v3.10.427): "Paris" vs "Paris, France" are both right
    for a capital question, so the longer must not be a
    distractor for the shorter (or the reverse).  Token
    containment for spaced text ("apple" is not inside
    "pineapple"); substring for CJK, which has no spaces.
    Mirrors mobile mcContainsAnswer.
    """
    if not correct_norm or not candidate_norm \
            or correct_norm == candidate_norm:
        return False
    short, long = sorted((correct_norm, candidate_norm),
                         key=len)
    if len(short.replace(" ", "")) < 2:
        return False
    short_tokens = short.split()
    long_tokens = long.split()
    if len(short_tokens) < len(long_tokens):
        span = len(short_tokens)
        return any(long_tokens[i:i + span] == short_tokens
                   for i in range(len(long_tokens) - span + 1))
    if " " not in short and " " not in long and any(
            "\u4e00" <= ch <= "\u9fff" for ch in short):
        return short in long
    return False


def make_multiple_choice(card: Card, pool: list[Card], *,
                         reverse: bool = False,
                         rng: random.Random | None = None,
                         options: int = 4) -> dict | None:
    """Build a multiple-choice question for ``card`` from ``pool``.

    Distractors are other cards' answers (questions in reverse mode),
    de-duplicated by normalized text and preferring cards that share
    a tag, then answers of similar length — plausible, not random.
    Returns ``{"options": [...], "correct_index": int}`` or ``None``
    when the deck has no usable distractor (graceful degradation:
    callers fall back to reveal/grade).  Fewer than ``options``
    choices are returned for small decks.

    ``options`` counts the correct answer too, and its edges are
    defined (v3.7.9): fewer than 2 is not a choice at all, so it
    returns ``None`` immediately — the same fallback as having
    no distractor — instead of a one-option question whose
    answer gives itself away (and instead of scanning the pool
    to build it).  Junk (bool / non-numeric) heals to the
    default 4, floats truncate, and the count caps at 10 so a
    stray huge value cannot turn one question into a pool-wide
    ranking exercise.
    """
    if isinstance(options, bool):
        options = 4
    else:
        try:
            options = int(options)
        except (TypeError, ValueError, OverflowError):
            options = 4
    if options < 2:
        return None
    options = min(options, 10)
    if not isinstance(card, Card):
        return None
    rng = rng or random
    # v3.10.427: the correct option must be plain text.  A
    # photo-only / occlusion-only / empty side used to fall
    # back to the raw markup, so the option button showed
    # "![cat](data:...)" or "{{occ:...}}" (or a blank) —
    # unanswerable and, for a data URL, enormous.  No plain
    # text means no MC question for this card; callers skip
    # it and say so (mc_buildable_cards / mcNo).
    correct_clean = _card_speech(card, not reverse)
    if not correct_clean:
        return None
    correct_norm = _card_normalized(card, not reverse)
    seen = {correct_norm}
    correct_equiv = _card_mc_equiv(card, not reverse)
    if correct_equiv:
        seen.add(correct_equiv)
    card_tags = set(card.tags)
    same_tag, other = [], []
    want = max(0, options - 1)

    # Another card with the same prompt side is also a
    # correct answer (reverse: same answer, two questions)
    # — never use it as a distractor.  Hoisted (v3.10.438):
    # this was recomputed for every candidate scanned.
    prompt_key = _card_normalized(card, reverse)

    def collect(candidates) -> None:
        for other_card in candidates:
            if other_card.id == card.id:
                continue
            if prompt_key and _card_normalized(
                    other_card, reverse) == prompt_key:
                continue
            # Speech/normalized forms are cached per card.
            clean, key = _card_speech_norm(other_card, not reverse)
            # No plain text (photo-only side) or no key: the
            # raw markup is never an option (v3.10.427).
            if not clean or not key or key in seen:
                continue
            equiv = _card_mc_equiv(other_card, not reverse)
            if equiv and equiv in seen:
                continue
            # v3.10.548: the cached speech key, not a fresh
            # normalize of the clean text per candidate.
            if _mc_contains_answer(
                    correct_norm,
                    _card_speech_key(other_card, not reverse)):
                continue
            seen.add(key)
            if equiv:
                seen.add(equiv)
            bucket = same_tag if card_tags \
                and not card_tags.isdisjoint(other_card.tags) \
                else other
            bucket.append(clean)

    # v3.7.5: sample a small batch first.  Scanning (and then
    # shuffling/sorting) a 20,000-card pool for every question
    # cost ~35 ms a question — 3.5 s for a 100-question paper —
    # although only a handful of distractors are ever used.  A
    # batch a few dozen times the slots needed still gives the
    # same-tag / similar-length ranking plenty to choose from.
    # Only when the batch cannot fill the slots (small decks,
    # mostly-duplicate answers) does the rest of the pool get
    # scanned, so "no distractor" and small-deck behaviour stay
    # exact.
    pool = _only_cards(pool)
    batch_size = min(len(pool), max(64, want * 16))
    sample = getattr(rng, "sample", None)
    if batch_size < len(pool) and sample is not None:
        batch = sample(pool, batch_size)
        collect(batch)
        if len(same_tag) + len(other) < max(want, 1):
            done = {id(c) for c in batch}
            collect(c for c in pool if id(c) not in done)
    else:
        collect(pool)
    if not same_tag and not other:
        return None
    # Similar length first (harder to eliminate), shuffled within
    # length bands so repeated sessions do not repeat the same set.
    def ranked(items: list[str]) -> list[str]:
        items = list(items)
        rng.shuffle(items)
        items.sort(key=lambda s: abs(len(s) - len(correct_clean)))
        return items
    # Same-tag distractors fill the slots first; ranking the
    # other bucket when it cannot be reached only burns
    # shuffle/sort time per question.
    if len(same_tag) >= want:
        distractors = ranked(same_tag)[:want]
    else:
        distractors = (ranked(same_tag) + ranked(other))[:want]
    choices = distractors + [correct_clean]
    rng.shuffle(choices)
    return {"options": choices,
            "correct_index": choices.index(correct_clean),
            "correct": correct_clean}


def mc_buildable_cards(cards, pool=None, *,
                       reverse: bool = False) -> list:
    """Cards MC can actually ask (v3.10.427, mirrors mobile
    mcBuildableCards): the asked side has plain text and a
    distractor exists — a pool entry with a different id,
    different prompt and different answer key.  One counting
    pass (inclusion-exclusion) instead of probing every card
    against the whole pool.  Numeric-equivalent / containing
    distractors are filtered at build time; a card whose
    only candidates are those still counts here and the
    render path explains instead of showing a blank panel.
    """
    entries = _only_cards(pool) if pool is not None \
        else _only_cards(cards)
    # v3.10.438 witness fast path (mirrors mobile): four
    # valid entries pairwise differing in id and answer key
    # (and prompt key, empty aside) prove every askable
    # card buildable — a card blocks at most one witness
    # per field, so one always remains as its distractor.
    # A typical deck finds them in its first few cards,
    # skipping the seven 20,000-entry counters below;
    # constrained pools fall through to exact counting.
    witnesses = []
    for cand in entries:
        clean, key = _card_speech_norm(cand, not reverse)
        if not clean or not key:
            continue
        q_key = _card_normalized(cand, reverse)
        if all(w[0] != cand.id and w[1] != key and
               (not w[2] or not q_key or w[2] != q_key)
               for w in witnesses):
            witnesses.append((cand.id, key, q_key))
            if len(witnesses) == 4:
                break
    if len(witnesses) == 4:
        return [card for card in _only_cards(cards)
                if _card_speech(card, not reverse)]
    # v3.10.438: one pass fills every counter (mirrors
    # mobile) — this used to build a 20,000-tuple valid
    # list, then re-walk it seven times building Counters,
    # on the tap that enters MC.
    from collections import Counter
    by_id, by_a, by_q = Counter(), Counter(), Counter()
    by_id_a, by_id_q = Counter(), Counter()
    by_a_q, by_all = Counter(), Counter()
    total = 0
    for cand in entries:
        clean, key = _card_speech_norm(cand, not reverse)
        if not clean or not key:
            continue
        q_key = _card_normalized(cand, reverse)
        total += 1
        by_id[cand.id] += 1
        by_a[key] += 1
        by_id_a[(cand.id, key)] += 1
        if q_key:
            by_q[q_key] += 1
            by_id_q[(cand.id, q_key)] += 1
            by_a_q[(key, q_key)] += 1
            by_all[(cand.id, key, q_key)] += 1
    out = []
    for card in _only_cards(cards):
        if not _card_speech(card, not reverse):
            continue
        a_key = _card_normalized(card, not reverse)
        q_key = _card_normalized(card, reverse)
        remain = total - by_id[card.id] - by_a[a_key] \
            + by_id_a[(card.id, a_key)]
        if q_key:
            remain += -by_q[q_key] + by_id_q[(card.id, q_key)] \
                + by_a_q[(a_key, q_key)] \
                - by_all[(card.id, a_key, q_key)]
        if remain > 0:
            out.append(card)
    return out


def exam_elapsed_label(seconds, lang="zh") -> str:
    """Plain-words exam time used (v3.10.424): "2 分 5 秒"
    / "2 min 5 sec" instead of the report's compact "2m 05s",
    which read like a code on the score sheet.  Junk heals
    to zero; hours appear only when needed."""
    total = int(max(0.0, _safe_float(seconds, 0.0)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if _clean_language(lang) == "en":  # v3.10.535
        parts = []
        if hours:
            parts.append(f"{hours} hr")
        if minutes or hours:
            parts.append(f"{minutes} min")
        parts.append(f"{secs} sec")
        return " ".join(parts)
    parts = []
    if hours:
        parts.append(f"{hours} 小時")
    if minutes or hours:
        parts.append(f"{minutes} 分")
    parts.append(f"{secs} 秒")
    return " ".join(parts)


class ExamSession:
    """Timed exam over a fixed set of cards (pure, clock-injected).

    Answers are recorded with :meth:`answer`; when the clock runs
    out the exam is expired and unanswered cards count as missed in
    :meth:`report`.  ``score`` is 0–100.
    """

    def __init__(self, cards: list[Card], *, minutes: float = 10,
                 clock=None) -> None:
        # Duplicate ids count once: results are keyed by card id,
        # so a repeated card could never be answered twice and
        # the exam could never finish (v3.7.2 QA).
        unique: dict[str, Card] = {}
        for card in _only_cards(cards):
            unique.setdefault(card.id, card)
        self.cards = list(unique.values())
        self._card_ids = set(unique)
        # v3.7.2: junk minutes (text/NaN/inf) heal to the 10-minute
        # default instead of crashing or expiring instantly.
        healed = _safe_float(minutes, 10.0)
        if healed <= 0:
            healed = 10.0
        self.limit_seconds = max(1.0, min(healed, 24 * 60.0) * 60)
        self._clock = clock or time.monotonic
        # v3.10.516: a junk/endless clock reading heals to 0
        # instead of crashing report() on int(inf).
        self._started = _safe_float(self._clock(), 0.0)
        self._finished_at: float | None = None
        self.results: dict[str, bool] = {}  # card id -> correct?

    @property
    def total(self) -> int:
        return len(self.cards)

    @property
    def answered(self) -> int:
        return len(self.results)

    @property
    def correct(self) -> int:
        return sum(1 for ok in self.results.values() if ok)

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else _safe_float(self._clock(), self._started)
        return max(0.0, end - self._started)

    def remaining(self) -> float:
        return max(0.0, self.limit_seconds - self.elapsed())

    @property
    def expired(self) -> bool:
        # v3.10.481: finishing after the limit (a delayed tick,
        # a slept laptop) used to clear this flag, so the
        # report claimed the exam never expired and counted
        # the whole overshoot as time used.  Expiry is about
        # when the exam ended, not whether finish() ran.
        return self.elapsed() >= self.limit_seconds

    @property
    def done(self) -> bool:
        return self._finished_at is not None or self.expired \
            or self.answered >= self.total

    def answer(self, card: Card, correct: bool,
               settle: bool = False) -> bool:
        """Record one answer; False when time is up / already done.

        v3.7.5: a card that is not part of this exam, and any
        answer after finish(), are rejected too — a foreign card
        used to inflate answered/correct past the exam total.

        v3.10.481: ``settle`` records an answer that was tapped
        before time ran out but only commits after the feedback
        pause crossed the limit (the phone already counted it;
        desktop graded the card's progress yet dropped it from
        the exam score).  Callers must check expiry at tap time
        themselves, as the desktop option handler does."""
        card_id = getattr(card, "id", None)
        if self._finished_at is not None \
                or (self.expired and not settle) \
                or not isinstance(card_id, str) \
                or card_id not in self._card_ids \
                or card_id in self.results:
            return False
        self.results[card_id] = bool(correct)
        if self.answered >= self.total:
            self.finish()
        return True

    def finish(self) -> dict:
        if self._finished_at is None:
            self._finished_at = self._clock()
        return self.report()

    def missed_cards(self) -> list[Card]:
        return [c for c in self.cards if not self.results.get(c.id)]

    def report(self) -> dict:
        elapsed = min(self.elapsed(), self.limit_seconds) \
            if self.expired else self.elapsed()
        minutes, seconds = divmod(int(elapsed), 60)
        return {
            "total": self.total,
            "answered": self.answered,
            "correct": self.correct,
            "accuracy": (self.correct / self.total) if self.total else 0.0,
            "score": _round_half_up(100 * self.correct / self.total)
                     if self.total else 0,
            "elapsed_seconds": elapsed,
            "elapsed_text": f"{minutes}m {seconds:02d}s",
            "remaining_seconds": self.remaining(),
            "expired": self.expired,
            "missed_cards": self.missed_cards(),
        }



# ---------------------------------------------------------------------------
# v3.5.5: adaptive Learn mode + timed Match game (pure, mirrored by
# mobile/app.js).  Learn borrows the *idea* of adaptive study rounds
# (weak cards first, difficulty follows performance) with original
# rules: a card needs LEARN_TARGET correct answers to be mastered,
# the last one reversed (answer -> question); a wrong answer drops
# it back to level 0 and re-queues it soon, a correct-but-not-yet-
# mastered card returns later.  SM-2 is recorded once per card, when
# it is mastered (Good if never missed this round, Hard otherwise),
# so a round never inflates intervals with repeated same-day grades.
# Match is a pure game: pair each question tile with its answer tile
# against the clock; it never touches SM-2 stats or daily counts.
# ---------------------------------------------------------------------------

LEARN_TARGET = 2        # correct answers to master (last one reversed)
LEARN_ROUND_SIZE = 20   # weakest cards per Learn round
MATCH_PAIRS = 6         # question/answer pairs per Match board
# v3.10.393: MC feedback dwell, same on mobile + desktop
# (real-device rhythm: correct 900ms, wrong 1200ms so the
# correct answer can be read before the next question).
MC_FEEDBACK_OK_MS = 900
MC_FEEDBACK_WRONG_MS = 1200


def mc_feedback_delay_ms(correct, reduce_motion=False):
    """How long MC feedback stays before advancing (ms)."""
    if reduce_motion:
        return 250
    return MC_FEEDBACK_OK_MS if correct else MC_FEEDBACK_WRONG_MS
MATCH_MAX_TEXT = 80     # tiles stay readable: longer text sits out


def _mastery_level_from_counts(right: int, wrong: int,
                               reps: int) -> int:
    """The one mastery definition (v3.7.7): every caller —
    mastery_level/bucket/summary, Learn queue ordering, the
    study-plan counts and the CLI stats report — derives from
    these thresholds, so no two screens can disagree on
    whether a card is mastered.  Counters arrive pre-clamped
    to >= 0 by the caller."""
    if right + wrong == 0:
        return 0
    accuracy = right / (right + wrong)
    if reps >= 3 and accuracy >= 0.8:
        return 3
    if reps >= 1 and accuracy >= 0.6:
        return 2
    return 1


def mastery_level(rec: dict | None) -> int:
    """0 unseen · 1 learning · 2 familiar · 3 mastered (from SM-2 rec)."""
    if not isinstance(rec, dict) or not rec:
        return 0
    return _mastery_level_from_counts(*_record_counts(rec))


# v3.5.8 mastery overview: three friendly buckets over the
# four SM-2 mastery levels (0 unseen · 1-2 learning · 3 mastered).
MASTERY_BUCKETS = ("unseen", "learning", "mastered")


def mastery_bucket(rec: dict | None) -> str:
    level = mastery_level(rec)
    if level <= 0:
        return "unseen"
    if level >= 3:
        return "mastered"
    return "learning"


def mastery_summary(cards: list[Card],
                    stats: dict[str, dict]) -> dict:
    """Per-deck 還沒學/學習中/已學會 counts + progress fractions.

    ``progress`` weights a learning card as half a mastered one so
    the bar moves before anything is fully mastered; ``mastered``
    fraction is reported separately.  Empty decks are all zeros.
    Duplicate card ids count once (same card in two decks of a
    folder must not double-count)."""
    counts = {bucket: 0 for bucket in MASTERY_BUCKETS}
    stats = _as_stats(stats)
    alias_stats = _alias_stats_index(stats)
    seen: set[str] = set()
    for card in _only_cards(cards):
        card_id = card.id
        if card_id in seen:
            continue
        seen.add(card_id)
        counts[_mastery_bucket_of(
            _stats_record(stats, alias_stats, card_id))] += 1
    return _mastery_dict(counts)


def _mastery_dict(counts: dict) -> dict:
    """mastery_summary's result shape from bucket counts, so
    deck/folder summaries that already counted buckets in
    their own single pass do not re-sweep the cards."""
    total = sum(counts.values())
    fractions = {bucket: (counts[bucket] / total if total else 0.0)
                 for bucket in MASTERY_BUCKETS}
    return {
        "total": total,
        "unseen": counts["unseen"],
        "learning": counts["learning"],
        "mastered": counts["mastered"],
        "fractions": fractions,
        "mastered_fraction": fractions["mastered"],
        "progress": ((counts["mastered"] + 0.5 * counts["learning"])
                     / total if total else 0.0),
    }


def _mastery_bucket_of(rec) -> str:
    if not isinstance(rec, dict) or not rec:
        return "unseen"
    level = _mastery_level_from_counts(*_record_counts(rec))
    return ("mastered" if level >= 3 else
            "unseen" if level <= 0 else "learning")


def filter_by_mastery(cards: list[Card], stats: dict[str, dict],
                      bucket: str | None) -> list[Card]:
    """Cards in one mastery bucket; unknown/None keeps everything."""
    if bucket not in MASTERY_BUCKETS:
        return _only_cards(cards)
    stats = _as_stats(stats)
    return [c for c in _only_cards(cards)
            if mastery_bucket(stats.get(c.id)) == bucket]


# ---------------------------------------------------------------------------
# v3.6.1: achievement badges （成就徽章） for the statistics page.
#
# Pure derivation from data the app already keeps — no new stored
# state, so badges can never disagree with the numbers beside
# them and old backups unlock retroactively.  Streak badges use
# the longest streak ever (never re-lock); Match badges use the
# best (fastest) finished game the UI passes in, lower is better.
# Names live in the UIs (bilingual); core returns id/icon/kind plus
# current/target/progress so both ends render identically.
# ---------------------------------------------------------------------------

def _is_iso_day(day) -> bool:
    return _parse_day(day if isinstance(day, str)
                      else _scalar_text(day)) is not None


# (id, icon, kind, target) — kind: answers | streak | mastered | match
ACHIEVEMENT_BADGES = (
    ("first_steps", "🌱", "answers", 10),
    ("answers_100", "📚", "answers", 100),
    ("answers_500", "🎯", "answers", 500),
    ("answers_1000", "🏆", "answers", 1000),
    ("streak_3", "🔥", "streak", 3),
    ("streak_7", "⭐", "streak", 7),
    ("streak_30", "👑", "streak", 30),
    ("mastered_10", "🧠", "mastered", 10),
    ("mastered_50", "💎", "mastered", 50),
    ("mastered_100", "🎓", "mastered", 100),
    ("match_60", "⚡", "match", 60),
    ("match_30", "🚀", "match", 30),
)


def achievement_badges(cards: list[Card],
                       stats: dict[str, dict],
                       daily: dict[str, dict] | None = None,
                       match_best_seconds=None,
                       today: date | None = None) -> list[dict]:
    """Every badge with {id, icon, kind, target, current, unlocked,
    progress}.  ``current`` for match badges is the best time in
    seconds (0 = no finished game yet); progress is 0..1.
    Duplicate card ids count once; junk numbers heal via _safe_*.
    """
    stats = _as_stats(stats)
    daily = daily or {}
    # One pass for answers + mastered (v3.8.5: two sweeps,
    # each re-reading every record, plus a unique-card dict
    # built only to iterate its keys).
    seen: set[str] = set()
    card_answers = 0
    mastered = 0
    # v3.10.528: progress under a look-alike card id is the
    # same progress (Learn read it since v3.10.513; the
    # badges beside the stats numbers read zero).
    alias_stats = _alias_stats_index(stats)
    for card in _only_cards(cards):
        card_id = card.id
        if card_id in seen:
            continue
        seen.add(card_id)
        rec = _as_rec(_stats_record(stats, alias_stats, card_id))
        right, wrong, reps = _record_counts(rec)
        card_answers += right + wrong
        if rec and _mastery_level_from_counts(
                right, wrong, reps) >= 3:
            mastered += 1
    # v3.6.2: only real ISO dates count — a junk daily key with a
    # huge count must not unlock answer badges retroactively.
    # v3.10.463: future-dated daily entries have not
    # happened yet — they inflated the badge answer count
    # (1000 future reviews unlocked every answer badge)
    # while total_reviewed excluded them since v3.10.431.
    today = _clean_today(today)
    # v3.10.489: two spellings of one day are one day —
    # summing raw keys counted "2026-12-31" plus
    # "20261231" twice (600 reviews unlocked the
    # 1,000-answer badge) while the cleaned total
    # beside it read 600.  Count the cleaned map,
    # like _clean_daily / total_reviewed.
    cleaned_daily = _clean_daily(daily)
    daily_answers = sum(
        entry["reviewed"]
        for day, entry in cleaned_daily.items()
        if day <= today.isoformat())
    # Daily history survives card deletion; card counters survive a
    # stats file that lost its daily map.  Either proves the work.
    answers = max(card_answers, daily_answers)
    streak = max(longest_streak_days(cleaned_daily, today),
                 study_streak_days(cleaned_daily, today))
    best = 0.0 if isinstance(match_best_seconds, bool) else \
        _safe_float(match_best_seconds, 0.0)
    best = best if best > 0 else 0.0
    current_by_kind = {"answers": answers, "streak": streak,
                       "mastered": mastered,
                       # v3.10.528: hundredths, so a 60.04s
                       # best does not read "60" beside a
                       # locked one-minute badge.
                       "match": round(best, 2) if best else 0}
    badges = []
    for badge_id, icon, kind, target in ACHIEVEMENT_BADGES:
        current = current_by_kind[kind]
        if kind == "match":
            unlocked = bool(best) and best <= target
            progress = min(1.0, target / best) if best else 0.0
        else:
            unlocked = current >= target
            progress = min(1.0, current / target) if target else 1.0
        badges.append({
            "id": badge_id, "icon": icon, "kind": kind,
            "target": target, "current": current,
            "unlocked": unlocked, "progress": progress,
        })
    return badges


def achievement_summary(badges: list[dict]) -> dict:
    """{total, unlocked, fraction} for a badge list header."""
    rows = [b for b in _as_cards(badges) if isinstance(b, dict)]
    total = len(rows)
    # v3.10.528: "false" / 未解鎖 written the way it reads
    # is not unlocked; 已解鎖 / ✓ is.
    unlocked = sum(
        1 for b in rows
        if _clean_bool(b.get("unlocked"))
        or (isinstance(b.get("unlocked"), str)
            and b["unlocked"].strip() in ("已解鎖", "✓", "✔")))
    return {"total": total, "unlocked": unlocked,
            "fraction": (unlocked / total) if total else 0.0}


_USABLE_TEXT_RE = re.compile(
    r"[^\s#>*_`~|\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f"
    r"\u202a-\u202e\ufeff]")


def _has_usable_text(text: str) -> bool:
    """True when a Learn side has something to show (cheap).

    Words count when speech_text(text) would be non-empty:
    a control-only side ("\\x00\\x01") used to read as usable
    although speech_text empties it, so Learn queued a card
    with nothing to show (v3.8.5); display-unsafe characters
    no longer count.  A photo counts too (v3.10.483): Learn
    is flip + self-grade, so a photo question with a written
    meaning (or the reverse) is perfectly learnable, yet the
    speech-only check sat every photo card out and the empty
    note told the user to add the meaning they had already
    written.  An occlusion cover with no photo under it still
    sits out — the prompt would be blank.  A junk-typed side
    heals like everywhere else instead of crashing the scan."""
    if type(text) is not str:
        text = _scalar_text(text)
    if text and text[0].isalnum():
        return True  # first character survives speech verbatim
    if "![" in text and _image_spans(text):
        return True  # a photo to look at, words or not
    if "![" in text or "{{" in text:
        return bool(speech_text(text))
    return _USABLE_TEXT_RE.search(text) is not None


def _learn_side_label(text: str) -> str:
    """Plain label for a Learn side: its words, or a photo
    placeholder — never the raw image markup (a data URL
    would flood any report that prints it)."""
    label = speech_text(text)
    if label:
        return label
    if isinstance(text, str) and "![" in text \
            and _image_spans(text):
        return "（照片 / photo）"
    return _scalar_text(text).strip()


def learn_queue(cards: list[Card], stats: dict[str, dict],
                limit: int = LEARN_ROUND_SIZE,
                today: date | None = None) -> list[Card]:
    """Weakest-first Learn round: unseen/learning before familiar,
    due before not-due, lower accuracy first.  A side needs words
    or a photo to show (v3.10.483); a blank or cover-only side
    sits out.  Duplicates by card id keep the first copy.
    Stable for equal keys."""
    limit = _clean_count(limit, LEARN_ROUND_SIZE, 0)
    if limit <= 0:
        return []
    ranked = _learn_ranked(cards, stats, today)
    # Bounded heap for a round-sized limit (v3.8.5): sorting
    # all 20,000 ranked cards to keep 20 was the queue-build
    # cost; nsmallest keeps the exact weakest-first order.
    if limit < len(ranked):
        ranked = heapq.nsmallest(
            limit, ranked, key=lambda item: item[:5])
    else:
        ranked.sort(key=lambda item: item[:5])
    return [item[5] for item in ranked]


def _learn_ranked(cards, stats, today) -> list[tuple]:
    """Learn ranking tuples for every usable unique card,
    unsorted; callers take the top-k they actually need."""
    today = _clean_today(today)
    today_iso = today.isoformat()
    stats = _as_stats(stats)
    # v3.10.513: a stats key written upper-case/full-width
    # is the same card; index those spellings once (only
    # when one exists) so a raw, uncleaned stats map still
    # ranks a mastered card as mastered, not unseen.
    alias_stats = _alias_stats_index(stats)
    seen: set[str] = set()
    ranked: list[tuple] = []
    for index, card in enumerate(_only_cards(cards)):
        cid = card.id
        if cid in seen:
            continue
        seen.add(cid)
        # Usable-side check without full speech rendering per
        # card; blank/cover-only sides sit out, photo sides
        # learn like word sides (v3.10.483).  The common
        # alnum-first side decides inline (v3.8.5).
        question = card.question
        answer = card.answer
        if not (type(question) is str and question
                and question[0].isalnum()
                or _has_usable_text(question)) \
                or not (type(answer) is str and answer
                        and answer[0].isalnum()
                        or _has_usable_text(answer)):
            continue
        rec = _stats_record(stats, alias_stats, cid)
        record = rec if isinstance(rec, dict) else {}
        right, wrong, reps = _record_counts(record)
        accuracy = right / (right + wrong) if (right + wrong) else None
        # The shared mastery definition, from counters read.
        level = _mastery_level_from_counts(right, wrong, reps)
        ranked.append((
            level,
            0 if _is_due(rec, today, today_iso) else 1,
            accuracy if accuracy is not None else -1.0,
            -wrong,
            index, card))
    return ranked


class LearnSession:
    """One adaptive Learn round over ``cards`` (weakest first).

    ``pool`` supplies multiple-choice distractors (defaults to the
    round cards; pass the whole deck for richer options).  Drive it
    with :meth:`question` / :meth:`answer`; ``answer`` returns an
    event whose ``grade`` is the SM-2 grade to record exactly once
    when a card is mastered (``None`` otherwise)."""

    def __init__(self, cards: list[Card], *, pool: list[Card] | None = None,
                 target: int = LEARN_TARGET, clock=None) -> None:
        self.target = _clean_count(target, LEARN_TARGET, 1, 100)
        cards = _only_cards(cards)
        self.pool = _only_cards(pool) if pool is not None else list(cards)
        self._clock = clock or time.monotonic
        # v3.10.516: a junk/endless clock reading heals to 0
        # instead of crashing report() on int(inf).
        self._started = _safe_float(self._clock(), 0.0)
        self._finished_at: float | None = None
        self._state: dict[str, dict] = {}
        self._queue: list[str] = []
        for card in cards:
            if card.id in self._state:
                continue
            self._state[card.id] = {"card": card, "level": 0,
                                    "correct": 0, "wrong": 0,
                                    "mastered": False}
            self._queue.append(card.id)
        self.attempts = 0
        self.correct_attempts = 0

    @property
    def total(self) -> int:
        return len(self._state)

    @property
    def mastered_count(self) -> int:
        return sum(1 for s in self._state.values() if s["mastered"])

    @property
    def done(self) -> bool:
        return not self._queue

    @property
    def progress(self) -> float:
        # v3.10.427: a card answered right once (level 1 of 2)
        # is halfway learned — the bar used to sit at 0 until
        # the first card was fully mastered, so correct answers
        # looked like no progress at all.
        if not self.total:
            return 1.0
        earned = sum(min(s["level"], self.target) / self.target
                     for s in self._state.values())
        return earned / self.total

    @property
    def current(self) -> Card | None:
        return self._state[self._queue[0]]["card"] if self._queue else None

    def level_of(self, card: Card) -> int:
        state = self._state.get(card.id)
        return state["level"] if state else 0

    def question(self, rng: random.Random | None = None) -> dict | None:
        """Next question: level 0 asks Q->A, higher levels reverse."""
        card = self.current
        if card is None:
            return None
        level = self.level_of(card)
        reverse = level >= 1
        built = make_multiple_choice(card, self.pool, reverse=reverse,
                                     rng=rng)
        if built is None and reverse:  # duplicate questions: ask forward
            reverse = False
            built = make_multiple_choice(card, self.pool, rng=rng)
        if built is None:
            # No distractor exists (single card / every answer the
            # same): a one-option self-check question keeps the
            # round answerable instead of question()=None while
            # done=False wedged the UI (v3.7.2 QA).
            reverse = level >= 1
            correct_text = card.question if reverse else card.answer
            # Plain text only (v3.10.427): a photo-only side
            # must not surface as raw markup here either; it
            # labels as a photo instead of an empty option
            # (v3.10.483, photo cards learn now).
            correct = _learn_side_label(correct_text)
            return {"card": card, "level": level, "reverse": reverse,
                    "prompt": card.answer if reverse else card.question,
                    "options": [correct], "correct_index": 0,
                    "correct": correct, "self_grade": True}
        return {"card": card, "level": level, "reverse": reverse,
                "prompt": card.answer if reverse else card.question,
                "options": built["options"],
                "correct_index": built["correct_index"],
                "correct": built["correct"], "self_grade": False}

    def answer(self, correct: bool) -> dict | None:
        """Record one answer and adapt the queue.  Correct: level up,
        return later (or mastered).  Wrong: back to level 0, return
        soon.  Returns the event dict, or None when already done.

        The mastery ``grade`` is Good for a clean run, Hard after
        one wrong answer, and Again after two or more — needing
        that many retries is a lapse, not a near-miss (v3.7.8).
        ``expected`` (the correct side for the prompt just
        answered) is revealed only on the mastering event; while
        the card is still in the round it stays ``""`` so a UI
        rendering the event cannot leak the next attempt's answer.
        """
        if not self._queue:
            return None
        card_id = self._queue.pop(0)
        state = self._state[card_id]
        level_before = state["level"]
        self.attempts += 1
        mastered_now = False
        grade = None
        if correct:
            self.correct_attempts += 1
            state["correct"] += 1
            state["level"] += 1
            if state["level"] >= self.target:
                state["mastered"] = True
                mastered_now = True
                grade = (1 if state["wrong"] >= 2
                         else 2 if state["wrong"] == 1 else 3)
            else:  # not yet mastered: revisit after a few others
                self._queue.insert(min(len(self._queue), 4), card_id)
        else:
            state["wrong"] += 1
            state["level"] = 0
            self._queue.insert(min(len(self._queue), 2), card_id)
        if self.done and self._finished_at is None:
            self._finished_at = self._clock()
        card = state["card"]
        expected = ""
        if mastered_now:
            correct_text = (card.question if level_before >= 1
                            else card.answer)
            expected = _learn_side_label(correct_text)
        return {"card": card, "correct": bool(correct),
                "level": state["level"], "mastered_now": mastered_now,
                "grade": grade, "done": self.done,
                "expected": expected,
                "mastered": self.mastered_count, "total": self.total}

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else _safe_float(self._clock(), self._started)
        return max(0.0, end - self._started)

    def report(self) -> dict:
        elapsed = self.elapsed()
        minutes, seconds = divmod(int(elapsed), 60)
        return {
            "total": self.total,
            "mastered": self.mastered_count,
            "attempts": self.attempts,
            "correct_attempts": self.correct_attempts,
            "accuracy": (self.correct_attempts / self.attempts
                         if self.attempts else 0.0),
            "elapsed_seconds": elapsed,
            "elapsed_text": f"{minutes}m {seconds:02d}s",
            "done": self.done,
            "mastered_cards": [s["card"] for s in self._state.values()
                               if s["mastered"]],
            "still_learning": [s["card"] for s in self._state.values()
                               if not s["mastered"]],
            # v3.10.392: unmastered cards answered wrong this
            # round — exiting early records them (Again) so the
            # mistake book collects them instead of losing them.
            "missed_cards": [s["card"] for s in self._state.values()
                             if not s["mastered"] and s["wrong"] > 0],
        }


def _match_select(eligible, pairs):
    """Up to ``pairs`` eligible edges with no shared tile text.

    v3.10.480: the old board kept the first card for every
    question/answer text in deck order, so one early card could
    block two later cards that pair cleanly with each other
    (x/y first, then y/p and r/x: the board said one pair and
    refused to start, although y/p + r/x is a clean board).
    Greedy in the caller's (shuffled) order, then alternating
    augmenting paths flip a blocking pair out of the way; a
    small eligible set also gets an exact branch-and-bound so
    a short board on a small deck is honestly short.
    Eligible items are (card, question, answer, q_key, a_key).
    """
    selected: set[int] = set()
    used: set[str] = set()
    for index, (_c, _q, _a, q_key, a_key) in enumerate(eligible):
        if len(selected) >= pairs:
            break
        if q_key not in used and a_key not in used:
            selected.add(index)
            used.add(q_key)
            used.add(a_key)
    if len(selected) >= pairs or not eligible:
        return [eligible[i] for i in sorted(selected)]
    adjacency: dict[str, list[int]] = {}
    for index, (_c, _q, _a, q_key, a_key) in enumerate(eligible):
        adjacency.setdefault(q_key, []).append(index)
        adjacency.setdefault(a_key, []).append(index)

    def other(index, key):
        _c, _q, _a, q_key, a_key = eligible[index]
        return a_key if q_key == key else q_key

    def augment_once() -> bool:
        matched_by_key = {}
        for index in selected:
            _c, _q, _a, q_key, a_key = eligible[index]
            matched_by_key[q_key] = index
            matched_by_key[a_key] = index
        dist: dict[str, int] = {}
        parent: dict[str, tuple[str, int]] = {}
        root: dict[str, str] = {}
        queue = []
        for key in adjacency:
            if key not in matched_by_key:
                dist[key] = 0
                root[key] = key
                queue.append(key)
        head = 0

        def path_to(key):
            edges, vertices = [], [key]
            while key in parent:
                prev, index = parent[key]
                edges.append(index)
                vertices.append(prev)
                key = prev
            return edges, vertices

        def try_flip(u, v, index):
            edges_u, vertices_u = path_to(u)
            edges_v, vertices_v = path_to(v)
            if set(vertices_u) & set(vertices_v):
                return False
            for edge in edges_u + [index] + edges_v:
                if edge in selected:
                    selected.discard(edge)
                else:
                    selected.add(edge)
            return True

        while head < len(queue):
            key = queue[head]
            head += 1
            if dist[key] % 2:
                index = matched_by_key.get(key)
                if index is None:
                    continue
                nxt = other(index, key)
                if nxt not in dist:
                    dist[nxt] = dist[key] + 1
                    parent[nxt] = (key, index)
                    root[nxt] = root[key]
                    queue.append(nxt)
                elif root[nxt] != root[key] \
                        and dist[nxt] % 2:
                    return try_flip(key, nxt, index)
            else:
                for index in adjacency[key]:
                    if index in selected:
                        continue
                    nxt = other(index, key)
                    if nxt not in dist:
                        dist[nxt] = dist[key] + 1
                        parent[nxt] = (key, index)
                        root[nxt] = root[key]
                        queue.append(nxt)
                    elif root[nxt] != root[key] \
                            and not dist[nxt] % 2:
                        if try_flip(key, nxt, index):
                            return True
        return False

    attempts = 0
    while len(selected) < pairs and attempts < 64 \
            and augment_once():
        attempts += 1
    if len(selected) < pairs and len(eligible) <= 40:
        # Exact check for small decks: a short board must mean
        # no larger clean board exists, not that greedy (or an
        # odd cycle) missed it.  Bounded; the best found wins.
        best = set(selected)
        all_keys = set(adjacency)
        budget = [200000]

        def search(pos, chosen, used_keys):
            if budget[0] <= 0 or len(best) >= pairs:
                return
            budget[0] -= 1
            if len(chosen) > len(best):
                best.clear()
                best.update(chosen)
            if pos >= len(eligible):
                return
            room = min(len(eligible) - pos,
                       (len(all_keys - used_keys)) // 2)
            if len(chosen) + room <= len(best):
                return
            _c, _q, _a, q_key, a_key = eligible[pos]
            if q_key not in used_keys and a_key not in used_keys:
                chosen.add(pos)
                used_keys.add(q_key)
                used_keys.add(a_key)
                search(pos + 1, chosen, used_keys)
                chosen.discard(pos)
                used_keys.discard(q_key)
                used_keys.discard(a_key)
            search(pos + 1, chosen, used_keys)

        search(0, set(), set())
        selected = best
    return [eligible[i] for i in sorted(selected)][:pairs]


def _match_tile_text(raw, answer: bool) -> str:
    """Tile text for one side (v3.10.516).

    A raw cloze span that reached a card without parsing
    (hand-edited backup/share) used to print its syntax on
    the tile — "Paris is in c1::France" beside the France
    tile, answer and gibberish in one.  The question tile
    masks the span like a parsed cloze card ([...]); the
    answer tile reads as its answer word.  Occlusion syntax
    stays stripped by speech_text.  Mirrors mobile
    matchTileText.
    """
    text = _scalar_text(raw)
    if "{{" not in text:
        return speech_text(text)
    out, pos = [], 0
    for start, end, content in _cloze_spans(text):
        out.append(text[pos:start])
        if _is_occlusion_content(content):
            out.append(" ")
        elif answer:
            out.append(_cloze_answer_word(content))
        else:
            out.append("[...]")
        pos = end
    out.append(text[pos:])
    return speech_text("".join(out))


def _match_tile_key(text: str) -> str:
    """Ambiguity key for a tile (v3.10.516).

    The same value written another way is the same tile:
    "2" beside "2.0", "1e3" beside "1000", "50%" beside
    "50 percent" and "2026/12/31" beside "2026-12-31" all
    shared a board, so either answer tile looked right for
    either question (MC learned this in v3.10.514; Match
    never did).  A card asking "2" with answer "2.0" also
    paired with itself.  Numeric/date tiles key by value;
    everything else by normalised text.  Mirrors mobile
    matchTileKey.
    """
    # v3.10.631: the numeric first-character gate kept
    # symbol tiles out — a not-equal or infinity tile
    # normalised to nothing and sat out, a root tile
    # keyed as its radicand, and pi / typed spellings
    # shared a board as two different tiles.  Every tile
    # keys through mc_equiv_key first (plain words return
    # None there and fall through unchanged).
    equiv = mc_equiv_key(text) if text else None
    if equiv:
        return equiv
    return normalize_answer(text)


def match_board(cards: list[Card], pairs: int = MATCH_PAIRS,
                rng: random.Random | None = None) -> dict:
    """A shuffled Match board: up to ``pairs`` question/answer tile
    pairs.  Long or duplicate question/answer text sits out so every
    tile has exactly one partner."""
    rng = rng or random
    pairs = _clean_count(pairs, MATCH_PAIRS, 0, 1000)
    pool = _only_cards(cards)

    def collect(source):
        # Every eligible card, not just the first per text:
        # _match_select decides which combination is clean
        # (duplicate/cross-ambiguous text can never share a
        # board, v3.7.2 QA, but an early card no longer blocks
        # a better combination, v3.10.480).  Duplicate card
        # ids count once, like every other mode.
        seen_ids: set[str] = set()
        eligible = []
        for card in source:
            if card.id in seen_ids:
                continue
            seen_ids.add(card.id)
            # Cached speech + ambiguity keys (v3.8.5: both were
            # recomputed for every card on every board).
            question = _match_tile_text(card.question, False)
            answer = _match_tile_text(card.answer, True)
            if not question or not answer:
                continue
            if len(question) > MATCH_MAX_TEXT \
                    or len(answer) > MATCH_MAX_TEXT:
                continue
            q_key = _match_tile_key(question)
            a_key = _match_tile_key(answer)
            if not q_key or not a_key or q_key == a_key:
                continue
            eligible.append((card, question, answer,
                             q_key, a_key))
        return eligible

    # Sample-first at scale (v3.8.5, same shape as
    # make_multiple_choice): scanning and shuffling all
    # 20,000 candidates to deal 6 pairs was the board-build
    # freeze.  A batch many times the pairs needed fills the
    # board from an unambiguous candidate set; only when the
    # batch cannot fill it (small decks, mostly long/duplicate
    # text) does the exact full scan run, so small-deck and
    # short-board behaviour stay exact.
    sample = getattr(rng, "sample", None)
    batch_size = min(len(pool), max(128, pairs * 16))
    chosen = None
    if pairs and batch_size < len(pool) and sample is not None:
        batch_chosen = _match_select(
            collect(sample(pool, batch_size)), pairs)
        if len(batch_chosen) >= pairs:
            chosen = batch_chosen
    if chosen is None:
        eligible = collect(pool)
        rng.shuffle(eligible)
        chosen = _match_select(eligible, pairs)
    tiles: list[dict] = []
    for card, question, answer, _qk, _ak in chosen:
        tiles.append({"tile_id": card.id + ":q", "card_id": card.id,
                      "kind": "q", "text": question})
        tiles.append({"tile_id": card.id + ":a", "card_id": card.id,
                      "kind": "a", "text": answer})
    rng.shuffle(tiles)
    return {"pairs": len(chosen), "tiles": tiles,
            "cards": [card for card, _q, _a, _qk, _ak in chosen]}

class MatchGame:
    """Timed pairing game over a :func:`match_board` (pure)."""

    def __init__(self, cards: list[Card], *, pairs: int = MATCH_PAIRS,
                 rng: random.Random | None = None, clock=None) -> None:
        board = match_board(cards, pairs=pairs, rng=rng)
        self.tiles = board["tiles"]
        self.cards = board["cards"]
        self.pairs = board["pairs"]
        self._by_tile = {t["tile_id"]: t for t in self.tiles}
        self._clock = clock or time.monotonic
        # v3.10.516: a junk/endless clock reading heals to 0
        # instead of crashing report() on int(inf).
        self._started = _safe_float(self._clock(), 0.0)
        self._finished_at: float | None = None
        self.matched: set[str] = set()   # card ids
        self.selected: str | None = None  # tile id
        self.mistakes = 0
        self.attempts = 0

    @property
    def done(self) -> bool:
        return self.pairs > 0 and len(self.matched) >= self.pairs

    def pick(self, tile_id: str) -> dict:
        """Tap a tile.  Result: selected / deselected / matched /
        wrong / ignored (unknown, already matched, or game over)."""
        tile = self._by_tile.get(tile_id) \
            if isinstance(tile_id, str) else None
        if tile is None or self.done or tile["card_id"] in self.matched:
            return {"result": "ignored", "tile_id": tile_id}
        if self.selected is None:
            self.selected = tile_id
            return {"result": "selected", "tile_id": tile_id}
        if self.selected == tile_id:
            self.selected = None
            return {"result": "deselected", "tile_id": tile_id}
        first = self._by_tile[self.selected]
        if first["kind"] == tile["kind"]:
            # v3.10.425: tiles carry no question/answer label, so
            # tapping two questions (or two answers) is not a
            # mistake the player could have avoided — move the
            # selection instead of counting it wrong.
            self.selected = tile_id
            return {"result": "same_kind", "tile_id": tile_id,
                    "other_tile_id": first["tile_id"]}
        self.selected = None
        self.attempts += 1
        if first["card_id"] == tile["card_id"] \
                and first["kind"] != tile["kind"]:
            self.matched.add(tile["card_id"])
            if self.done:
                self._finished_at = _safe_float(
                    self._clock(), self._started)
            return {"result": "matched", "tile_id": tile_id,
                    "other_tile_id": first["tile_id"],
                    "card_id": tile["card_id"], "done": self.done}
        self.mistakes += 1
        return {"result": "wrong", "tile_id": tile_id,
                "other_tile_id": first["tile_id"]}

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else _safe_float(self._clock(), self._started)
        return max(0.0, end - self._started)

    def report(self) -> dict:
        elapsed = self.elapsed()
        minutes = int(elapsed) // 60
        seconds = elapsed - minutes * 60
        return {
            "pairs": self.pairs,
            "matched": len(self.matched),
            "mistakes": self.mistakes,
            "attempts": self.attempts,
            "accuracy": (len(self.matched) / self.attempts
                         if self.attempts else 0.0),
            "elapsed_seconds": elapsed,
            "elapsed_text": f"{minutes}:{seconds:04.1f}",
            "done": self.done,
            "score": max(0, self.pairs * 100 - self.mistakes * 15
                         - int(elapsed)),
        }


# ---------------------------------------------------------------------------
# v3.5.6: Write + Spell typed-answer modes (pure, mirrored by
# mobile/app.js).  Write shows the question and asks for the answer
# typed out; Spell reads the answer aloud (TTS in the UIs) and asks
# for its spelling, with the question as the meaning clue.  Checking
# is tolerant: case, punctuation, whitespace and full/half width are
# normalized away, a near-miss spelling is flagged as "almost"
# (retry, answer not shown), and a plain wrong answer is shown and
# must be retyped correctly once before the card counts as done.
# SM-2/daily are recorded exactly once per finished card, like
# Learn: clean first try = Good, near-miss only = Hard, needed the
# copy step = Again — retries never inflate the stats.
# ---------------------------------------------------------------------------

WRITE_ROUND_SIZE = 20   # weakest cards per Write round
SPELL_ROUND_SIZE = 20   # weakest cards per Spell round
WRITE_MAX_ANSWER = 100  # longer answers are not fair to type verbatim
SPELL_MAX_ANSWER = 60   # spelling a whole sentence is not the game
# v3.6.2 Dictation （聽寫）: hear it, type what you heard.  Sentences
# are the point, so the cap is roomier than Spell's; the first
# wrong try replays + reveals the first character, the second
# shows the text for one correct copy (like Write).
DICTATION_ROUND_SIZE = 20
DICTATION_MAX_TEXT = 160
DICTATION_NORMAL_RATE = 0.95
DICTATION_SLOW_RATE = 0.65
TYPED_MODES = ("write", "spell", "dictation")


def clean_speech_rate(rate) -> float:
    """TTS rate multiplier healed into [0.5, 1.5] (1.0 = normal).

    v3.10.534: the rate written the way it reads is the
    same rate — "65%" / "６５％" / "０．６５" / "x0.65" /
    "0.65倍" / the displayed 慢速 label used to heal to
    normal speed beside the slow rate they plainly say,
    and a negative rate clamped to the 0.5 floor here
    while the phone healed it to normal.  Junk, zero and
    negative all read as normal now, phone and desktop;
    a bare number still clamps like before.  Mirrors
    mobile cleanSpeechRate."""
    if isinstance(rate, str):
        label = rate.strip()
        if label in ("慢速", "慢速重播") or \
                label.casefold() in ("slow", "slow replay"):
            return DICTATION_SLOW_RATE
        if label in ("正常", "正常速度") or \
                label.casefold() == "normal":
            return 1.0
        if label.endswith("倍"):
            rate = label[:-1].strip()
    parsed = _fsrs_number(rate)
    if parsed is None:
        return 1.0
    number, percent = parsed
    if percent:
        number /= 100.0
    if number <= 0:
        return 1.0
    return min(1.5, max(0.6, number))


def dictation_plan(card: Card) -> dict | None:
    """What Dictation speaks / expects / shows for ``card``.

    Card-type aware (v3.6.2):
    * cloze cards: TTS reads the *full* sentence (blanks filled
      with the cloze answers), you type the missing part, the
      blanked sentence stays on screen as the clue;
    * normal cards: TTS reads the answer, you type it, the
      question is the meaning clue;
    * long-answer cards whose question is a fair sentence: TTS
      reads the question, you type it, the answer is the clue.
    Photo-only / over-long / question==answer cards sit out
    (``None``) instead of producing an unfair round.
    """
    if not isinstance(card, Card):
        return None
    question = _card_speech(card, False)
    answer = _card_speech(card, True)
    if not question or not answer:
        return None
    if _card_typed_norm(card, False) == _card_typed_norm(card, True):
        return None
    if getattr(card, "cloze", False) \
            or _has_cloze(card.question):
        parts = [part.strip() for part in
                 re.split(r"[;；]", answer) if part.strip()]
        blanks = card.question.count("[...]")
        cloze_contents = [c.strip() for _s, _e, c
                          in _cloze_spans(card.question)]
        if cloze_contents and len(cloze_contents) != len(parts):
            # Raw {{...}} card: the contents are the blanks, so
            # they (not a mismatched answer field) are expected.
            parts = cloze_contents
            answer = "; ".join(parts)
            blanks = len(parts)
        # Speak/expected must agree: only a cloze plan when the
        # blank count equals the answer-part count.  A mismatch
        # falls through to the answer plan below, where what is
        # spoken is exactly what is expected (v3.7.2 QA).
        if blanks and blanks == len(parts):
            spoken = _sub_cloze(card.question,
                                lambda content: content.strip())
            _parts = iter(parts)
            spoken = re.sub(
                r"\[\.\.\.\]",
                lambda _m: next(_parts, "[...]"), spoken)
            spoken = speech_text(spoken)
            if (spoken and len(answer) <= DICTATION_MAX_TEXT
                    and any(ch.isalnum() for ch in answer)):
                return {"kind": "cloze", "speak_text": spoken,
                        "expected": answer, "prompt": card.question,
                        "language": detect_speech_language(spoken)}
    if (len(answer) <= DICTATION_MAX_TEXT
            and any(ch.isalnum() for ch in answer)):
        return {"kind": "answer", "speak_text": answer,
                "expected": answer, "prompt": card.question,
                "language": detect_speech_language(answer)}
    if (len(question) <= DICTATION_MAX_TEXT
            and any(ch.isalnum() for ch in question)):
        return {"kind": "question", "speak_text": question,
                "expected": question, "prompt": card.answer,
                "language": detect_speech_language(question)}
    return None


def dictation_hint(expected: str) -> dict:
    """First-character hint for Dictation: the first letter/digit
    plus size, never the whole text."""
    display = _typed_source_text(expected) or _scalar_text(expected).strip()
    first = next((ch for ch in display if ch.isalnum()), "")
    return {"first": first,
            "characters": len(normalize_typed_answer(display)
                              .replace(" ", "")),
            "words": len([w for w in display.split() if w])}


# v3.7.6: typed answers keep their math/code symbols.  The old
# normalizer turned every punctuation mark into a space, so "-5"
# matched "5", "C++" matched "c", "3.14" matched "3 14" and
# "1/2" matched "1 2" — wrong answers graded correct.  Symbols
# that carry meaning now survive canonicalization (spacing around
# them does not matter: "a + b" == "a+b"), while ordinary English
# tolerance is unchanged: case, apostrophes (don't == dont),
# hyphens between words (well-known == well known), sentence
# punctuation and markdown are still forgiven.
_TYPED_KEEP_SYMBOLS = frozenset("+/ %^=<>*#~|$€£¥°≤≥≠±√∞&@[]′"
                                .replace(" ", ""))
_SUPERSCRIPT_MAP = str.maketrans(
    "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿⁱˣ", "0123456789+-nix")
_SUPERSCRIPT_RUN_RE = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻ⁿⁱˣ]+")
_TYPED_PLAIN_RE = re.compile(r"[A-Za-z0-9\s]*")
# Unicode letters/digits + whitespace only (no underscore):
# the ordinary Chinese/Japanese/Korean card.  [^\W_] is
# exactly str.isalnum's set, which the scanner below keeps
# verbatim; everything else in the pipeline is a no-op on
# such text once NFKC stability is proven.
_TYPED_PLAIN_UNI_RE = re.compile(r"(?:[^\W_]|\s)*")
_TYPED_SYMBOL_SPACE_RE = re.compile(
    r"\s*([+/%^=<>*#~|$€£¥°≤≥≠±√∞&@\[\]′.:!\ue110-\ue121-])\s*")
_TYPED_LEADING_DOT_RE = re.compile(r"(^|[^0-9])\.(\d)")
# Placeholders shielding math uses of Markdown characters from
# speech_text (which strips # > * ~ | as markup): C#, a>b, 2*3.
_TYPED_SHIELD = {"#": "\ue100", ">": "\ue101", "*": "\ue102",
                 "~": "\ue103", "|": "\ue104", "[": "\ue105",
                 "]": "\ue106"}
_TYPED_UNSHIELD = str.maketrans(
    {v: k for k, v in _TYPED_SHIELD.items()})
# v3.10.634: negated comparisons too (!< is \u226e,
# !<= is \u2270); before, !< graded as plain < and
# the symbol answer folded to nothing.
# v3.10.625: a symbol typed the plain way is the symbol
# for typed-answer grading (-> is \u2192, != is \u2260,
# +- is \u00b1), like paste split, search and duplicate
# check already read both spellings.  Each pair shares a
# placeholder through source stripping and the scanner,
# then restores as the symbol.  Mobile mirrors in
# normalizeTypedAnswer.
_TYPED_SYMBOL_PAIRS = (
    ("!<->", "\u21ae"), ("!<=>", "\u21ce"),
    ("!->", "\u219b"), ("!<-", "\u219a"),
    ("<->", "\u2194"), ("<=>", "\u21d4"),
    ("->", "\u2192"), ("<-", "\u2190"),
    ("=>", "\u21d2"), ("!=", "\u2260"),
    ("<=", "\u2264"), (">=", "\u2265"),
    ("+-", "\u00b1"), ("~=", "\u2248"),
    ("!<=", "\u2270"), ("!>=", "\u2271"),
    ("!<", "\u226e"), ("!>", "\u226f"))
_TYPED_SYMBOL_MAP = {}
_TYPED_SYMBOL_RESTORE = {}
for _i, (_typed, _symbol) in enumerate(_TYPED_SYMBOL_PAIRS):
    _ph = chr(0xE110 + _i)
    _TYPED_SYMBOL_MAP[_typed] = _ph
    _TYPED_SYMBOL_MAP[_symbol] = _ph
    _TYPED_SYMBOL_RESTORE[_ph] = _symbol
_TYPED_SYMBOL_RE = re.compile(
    "|".join(re.escape(k) for k in sorted(
        _TYPED_SYMBOL_MAP, key=len, reverse=True)))
# v3.10.625: approx/root/pi/infinity typed the plain
# way (~=, sqrt9, pi, inf) share the symbol's form,
# like search already reads sqrt9 and pi.  Word
# boundaries keep pine/info/bare sqrt unchanged.
# Mobile mirrors in normalizeTypedAnswer.
_TYPED_SQRT_RE = re.compile(
    r"(?<![A-Za-z])sqrt\s*\(?\s*(?=[0-9A-Za-z(])",
    re.IGNORECASE)
_TYPED_PI_RE = re.compile(
    r"(?<![A-Za-z])pi(?![A-Za-z])", re.IGNORECASE)
_TYPED_INF_RE = re.compile(
    r"(?<![A-Za-z])(?:infinity|inf)(?![A-Za-z])",
    re.IGNORECASE)
_INTERVAL_BRACKET_RE = re.compile(
    r"\[[\d\s,.+\-/%^=<>]{1,64}\]")
_TYPED_MARKUP_RE = re.compile(r"[#>*~|\[\]]")


def _typed_source_text(text: str) -> str:
    """speech_text that keeps math symbols Markdown would eat.

    ``C#`` / ``a>b`` / ``2*3`` / ``~5`` / ``|x|`` / ``[1,2]``
    survive; headings, quotes, emphasis, strikethrough and table
    pipes are still stripped as markup.  A ``*``/``>``/``~`` only
    counts as math with math on both sides (or a digit after
    ``~``), ``**`` between operands is a power, and ``#`` only
    when attached to a word/digit (C#, #1) — never a heading.
    """
    text = _scalar_text(text)
    if not _TYPED_MARKUP_RE.search(text):
        return speech_text(text)
    shielded = list(text)
    interval_spans = [m.span() for m in
                      _INTERVAL_BRACKET_RE.finditer(text)]
    interval_at = set()
    for _s, _e in interval_spans:
        interval_at.add(_s); interval_at.add(_e - 1)

    def neighbour(index: int, step: int) -> str:
        pos = index + step
        while 0 <= pos < len(text) and text[pos].isspace():
            pos += step
        return text[pos] if 0 <= pos < len(text) else ""

    for i, ch in enumerate(text):
        if ch in "[]" and i in interval_at:
            shielded[i] = _TYPED_SHIELD[ch]
            continue
        if ch not in "#>*~|":
            continue
        prev = text[i - 1] if i else ""
        nxt = text[i + 1] if i + 1 < len(text) else ""
        prev_ns = neighbour(i, -1)
        next_ns = neighbour(i, 1)
        math = False
        if ch == "#":
            math = prev.isalnum() or nxt.isdigit()
        elif ch == ">":
            math = bool(prev_ns) and \
                (prev_ns.isalnum() or prev_ns in "=<>") and \
                (next_ns.isalnum() or next_ns == "=")
        elif ch == "*":
            if prev == "*":
                continue  # second star: decided with the first
            if nxt == "*":
                # ** glued between operands is a power (2**3 ==
                # 2^3); spaced **bold** in a sentence is markup.
                after = text[i + 2] if i + 2 < len(text) else ""
                if prev.isalnum() and after.isalnum():
                    shielded[i] = "^"
                    shielded[i + 1] = ""
                continue
            math = (prev_ns.isalnum() or prev_ns == ")") and \
                (next_ns.isalnum() or next_ns == "(")
        elif ch == "~":
            math = prev != "~" and nxt != "~" and (
                (next_ns.isdigit()
                 and prev_ns in ("", "=", "(", "<", ">"))
                or (prev_ns.isalnum() and next_ns.isalnum()))
        elif ch == "|":
            math = prev.isalnum() or nxt.isalnum()
        if math:
            shielded[i] = _TYPED_SHIELD[ch]
    return speech_text("".join(shielded)).translate(
        _TYPED_UNSHIELD)


def normalize_typed_answer(text: str) -> str:
    """Canonical form for typed answers (v3.7.6).

    NFKC (full-width folds to half-width), case-folded, images/
    markdown dropped, whitespace collapsed — and math/code
    symbols kept: ``-5`` != ``5``, ``C++`` != ``c``, ``3.14``
    != ``314``/``3 14``, ``1/2`` != ``12``/``1 2``, ``10%`` !=
    ``10``, ``x^2`` == ``x²``.  English tolerance stays:
    ``don't`` == ``dont``, ``well-known`` == ``well known``,
    ``Paris.`` == ``paris``, ``3,952`` == ``3952``.
    """
    text = strip_bom(_scalar_text(text))
    text = _TYPED_SQRT_RE.sub("\u221a", text)
    text = _TYPED_INF_RE.sub("\u221e", text)
    text = _TYPED_PI_RE.sub("\u03c0", text)
    if _TYPED_PLAIN_RE.fullmatch(text):
        # Plain ASCII words/numbers (the overwhelming majority
        # in eligibility sweeps): no markdown, symbols or NFKC
        # folding can apply, so case-fold + whitespace collapse
        # is the whole canonical form (v3.8.3).  The per-char
        # scanner below cost ~0.3 s per 20,000-card sweep.
        return " ".join(text.casefold().split())
    if _TYPED_PLAIN_UNI_RE.fullmatch(text) and \
            unicodedata.is_normalized("NFKC", text):
        # Plain CJK words (v3.8.5): the ASCII fast path above
        # never matched a Chinese card, so every eligibility
        # sweep over a zh deck paid NFKC + speech + the
        # per-char scanner for text with no symbols at all.
        # NFKC-stable alnum/whitespace text passes the whole
        # pipeline unchanged apart from case-fold + whitespace
        # collapse (superscripts/full-width/ligatures are not
        # NFKC-stable and still take the full path).  The
        # folded form must stay plain too: "İ".casefold()
        # grows a combining dot the scanner would drop.
        folded = text.casefold()
        if _TYPED_PLAIN_UNI_RE.fullmatch(folded):
            return " ".join(folded.split())
    if not text.isascii():
        # Superscripts become powers before NFKC flattens them
        # (x² -> x^2, not x2); subscripts flatten as before
        # (H₂O -> H2O).  ½ NFKC-folds to 1⁄2, then ⁄ -> /.
        text = _SUPERSCRIPT_RUN_RE.sub(
            lambda m: "^" + m.group().translate(_SUPERSCRIPT_MAP),
            text)
        text = unicodedata.normalize("NFKC", text)
        text = (text.replace("\u2212", "-").replace("×", "*")
                .replace("÷", "/").replace("⁄", "/")
                .replace("∕", "/"))
    if _TYPED_SYMBOL_RE.search(text):
        text = _TYPED_SYMBOL_RE.sub(
            lambda m: _TYPED_SYMBOL_MAP[m.group(0)], text)
    text = _typed_source_text(text).casefold()
    if "'" in text or "\u2019" in text:
        text = text.replace("'", "").replace("\u2019", "")

    def neighbour(index: int, step: int) -> str:
        pos = index + step
        while 0 <= pos < len(text) and text[pos].isspace():
            pos += step
        return text[pos] if 0 <= pos < len(text) else ""

    def token_len(index: int, step: int) -> int:
        pos = index + step
        while 0 <= pos < len(text) and text[pos].isspace():
            pos += step
        length = 0
        while 0 <= pos < len(text) and text[pos].isalpha():
            length += 1
            pos += step
        return length

    out: list[str] = []
    for i, ch in enumerate(text):
        if ch.isalnum():
            out.append(ch)
        elif ch in _TYPED_KEEP_SYMBOLS or \
                ch in _TYPED_SYMBOL_RESTORE:
            out.append(ch)
        elif ch in "-–—":
            prev, nxt = neighbour(i, -1), neighbour(i, 1)
            # Minus, not hyphen: -5, 3-5, x-1, a-b, -x.  A hyphen
            # inside a word (well-known, covid-19, e-mail) is a
            # space, as before.
            if (nxt.isdigit() and (not prev or prev.isdigit()
                                   or prev in "=<>+-*/^(["
                                   or token_len(i, -1) == 1
                                   # "temperature -5": a spaced
                                   # minus before a digit is a sign.
                                   or (i and text[i - 1].isspace()))) or \
                    (token_len(i, 1) == 1
                     and (not prev or prev.isdigit()
                          or prev in "=<>+-*/^(["
                          or token_len(i, -1) == 1)):
                out.append("-")
            else:
                out.append(" ")
        elif ch == ".":
            # Decimal point / version dot only before a digit and
            # not glued to a word ("end. 5" is a sentence, ".5"
            # and "3.14" are numbers); other periods are spaces.
            prev = neighbour(i, -1)
            out.append("." if neighbour(i, 1).isdigit() and (
                not prev or prev.isdigit()
                or prev in "=<>+-*/^([{"
                or (i and text[i - 1].isspace())) else " ")
        elif ch == ":":
            prev, nxt = neighbour(i, -1), neighbour(i, 1)
            adjacent = (text[i - 1] if i else "") == ":" or \
                (text[i + 1] if i + 1 < len(text) else "") == ":"
            out.append(":" if (prev.isdigit() and nxt.isdigit())
                       or adjacent else " ")
        elif ch == "!":
            # Factorial (5!, (3+2)!, n!) and != keep; a sentence
            # exclamation ("answer0!", "wow!") does not.  The
            # operand scan stops at a letter glued to digits, so
            # an English word ending in a digit stays English.
            pos = i - 1
            while pos >= 0 and i - pos <= 64 and (
                    text[pos].isdigit()
                    or text[pos] in ".+-*/^()"):
                pos -= 1
            factorial = neighbour(i, -1).isdigit() and (
                pos < 0 or text[pos].isspace()
                or text[pos] in "=<>"
                or i - pos > 64)  # long numeric operand (capped)
            factorial = factorial or (
                token_len(i, -1) == 1
                and (i < 2 or text[i - 2].isspace()
                     or text[i - 2] in "=<>+-*/^(["))
            out.append("!" if factorial
                       or neighbour(i, 1) == "=" else " ")
        elif ch == ",":
            # Thousands separator vanishes (3,952 == 3952); a list
            # comma ([1,2], "apples, oranges") is a space.  Only
            # the exact ,NNN group shape counts as thousands.
            prev = text[i - 1] if i else ""
            group = text[i + 1:i + 4]
            after = text[i + 4] if i + 4 < len(text) else ""
            out.append("" if prev.isdigit() and group.isdigit()
                       and len(group) == 3
                       and not after.isdigit() else " ")
        elif ch == "·":
            out.append("*" if neighbour(i, -1).isdigit()
                       and neighbour(i, 1).isdigit() else " ")
        else:
            out.append(" ")
    result = " ".join("".join(out).split())
    # Spacing around kept symbols is not meaning: a + b == a+b,
    # C ++ == c++, 1 / 2 == 1/2, $ 5 == $5, 10 % == 10%.
    result = _TYPED_SYMBOL_SPACE_RE.sub(r"\1", result)
    if any(ph in result for ph in _TYPED_SYMBOL_RESTORE):
        result = result.translate(
            str.maketrans(_TYPED_SYMBOL_RESTORE))
    # .5 and 0.5 are the same number typed two ways.
    result = _TYPED_LEADING_DOT_RE.sub(r"\g<1>0.\2", result)
    return result


def _strip_parentheticals(text: str) -> str:
    """Remove ``(...)`` / ``（...）`` notes, linear time (the old
    regex was quadratic on a run of unmatched openers)."""
    if "(" not in text and "（" not in text:
        return text
    out: list[str] = []
    pos = 0
    while pos < len(text):
        starts = [i for i in (text.find("(", pos),
                              text.find("（", pos)) if i >= 0]
        if not starts:
            break
        start = min(starts)
        ends = [i for i in (text.find(")", start + 1),
                            text.find("）", start + 1)) if i >= 0]
        if not ends:
            break
        out.append(text[pos:start])
        out.append(" ")
        pos = min(ends) + 1
    out.append(text[pos:])
    return "".join(out)


def _slash_alternatives(part: str) -> list[str] | None:
    """``/`` alternatives, only when they really are alternatives.

    A slash is an alternative separator only when every segment
    is a pure text phrase (letters/spaces/hyphens/apostrophes,
    at least two letters) — ``colour/color`` and
    ``apple / 蘋果`` qualify; fractions (``1/2``), dates
    (``2026/12/27``), units (``km/h``) and the conjunction idiom
    ``and/or`` do not, so typing one segment of those is not
    "correct" (v3.7.2 QA).  ``None`` means: not alternatives.
    """
    if "/" not in part:
        return None
    segments = [seg.strip() for seg in part.split("/")]
    if len(segments) < 2:
        return None
    for seg in segments:
        letters = [ch for ch in seg if ch.isalpha()]
        if len(letters) < 2:
            return None
        if any(not (ch.isalpha() or ch.isspace()
                    or ch in "-'’") for ch in seg):
            return None
        if seg.casefold() in ("and", "or"):
            return None
    return segments


def _typed_variants(expected: str) -> list[str]:
    """Acceptable normalized forms of an expected answer: the full
    text, the text without parenthetical notes (玉山（3,952 公尺）
    accepts 玉山), each ``;`` alternative, and each ``/``
    alternative when the slash really separates alternatives
    (see _slash_alternatives)."""
    display = _typed_source_text(expected)
    variants: list[str] = []

    def add(raw: str) -> None:
        key = normalize_typed_answer(raw)
        if key and key not in variants:
            variants.append(key)

    add(display)
    # v3.10.625: the raw spelling too — source text eats
    # the > of a typed arrow (a -> b reads a - b), so an
    # answer written -> must still accept the symbol.
    add(expected)
    add(_strip_parentheticals(display))
    for part in re.split(r"[;；]", display):
        add(part)
    for part in re.split(r"[;；]", _scalar_text(expected)):
        add(part)
        add(_strip_parentheticals(part))
        for alt in _slash_alternatives(part) or []:
            add(alt)
            add(_strip_parentheticals(alt))
    return variants


def edit_distance(a: str, b: str, limit: int | None = None) -> int:
    """Levenshtein distance with adjacent transposition costing 1
    (``appel`` vs ``apple`` is one slip, not two).

    With ``limit`` set the DP stays inside a diagonal band and
    returns ``limit + 1`` as soon as the true distance is known to
    exceed it (v3.6.1): checking a 100k-character paste against a
    short answer used to run the full quadratic table and freeze
    Write/Spell for seconds.  Callers that only care about
    "close or not" pass their near threshold.

    A common prefix/suffix is trimmed first (v3.8.2): exact
    for this distance (brute-force verified over small
    alphabets), and it turns the long near-identical case —
    a 5,000-character answer with one slip — from a quadratic
    table into a scan plus a tiny DP.
    """
    a, b = _scalar_text(a), _scalar_text(b)
    if a == b:
        return 0
    prefix = 0
    shortest = min(len(a), len(b))
    while prefix < shortest and a[prefix] == b[prefix]:
        prefix += 1
    if prefix:
        a, b = a[prefix:], b[prefix:]
    suffix = 0
    shortest = min(len(a), len(b))
    while suffix < shortest \
            and a[-1 - suffix] == b[-1 - suffix]:
        suffix += 1
    if suffix:
        a, b = a[:-suffix], b[:-suffix]
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if limit is not None:
        limit = max(0, _safe_int(limit))
        if abs(la - lb) > limit:
            return limit + 1
    if not la:
        return lb if limit is None else min(lb, limit + 1)
    if not lb:
        return la if limit is None else min(la, limit + 1)
    # Shorter string across the row; distance is symmetric.
    # Without a limit the band must cover the whole table: the
    # old band=lb cut off the optimal path whenever la >> lb
    # (edit_distance("a"*10, "aa") returned a huge sentinel
    # instead of 8, and disagreed with the swapped call).
    if lb > la:
        a, b = b, a
        la, lb = lb, la
    band = la if limit is None else limit
    inf = la + lb + 1
    prev2: list[int] | None = None
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [inf] * (lb + 1)
        cur[0] = i
        lo = max(1, i - band)
        hi = min(lb, i + band)
        row_min = cur[0] if lo == 1 else inf
        for j in range(lo, hi + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1,
                         prev[j - 1] + cost)
            if (prev2 is not None and i > 1 and j > 1
                    and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]):
                cur[j] = min(cur[j], prev2[j - 2] + 1)
            row_min = min(row_min, cur[j])
        if limit is not None and row_min > limit:
            return limit + 1
        prev2, prev = prev, cur
    result = prev[lb]
    return result if limit is None else min(result, limit + 1)


def _near_threshold(length: int) -> int:
    """How many slips still count as "almost" for this length."""
    if length < 3:
        return 0
    if length < 8:
        return 1
    if length < 16:
        return 2
    return 3


def check_typed_answer(typed: str, expected: str) -> dict:
    """Grade one typed attempt against ``expected``.

    Returns ``{"result": "correct"|"near"|"wrong"|"empty",
    "correct": bool, "near": bool, "distance": int|None,
    "expected": display text}``.  ``near`` means the spelling is
    close (small edit distance) but not right — the UIs say
    "almost, try again" without showing the answer.
    """
    display = _typed_source_text(expected) or _scalar_text(expected).strip()
    guess = normalize_typed_answer(typed)
    if not guess:
        return {"result": "empty", "correct": False, "near": False,
                "distance": None, "expected": display}
    variants = _typed_variants(expected)
    if guess in variants:
        return {"result": "correct", "correct": True, "near": False,
                "distance": 0, "expected": display}
    # One bounded pass per variant (was two full quadratic passes):
    # anything beyond the near threshold is simply "wrong", and
    # the reported distance caps at threshold + 1 in that case.
    distance = None
    near_distance = None
    for variant in variants:
        threshold = _near_threshold(len(variant))
        found = edit_distance(guess, variant, limit=threshold)
        if distance is None or found < distance:
            distance = found
        # A short variant's capped distance (threshold+1 = 1)
        # must not outrank a long variant genuinely within
        # its threshold: near is per-variant (v3.10.384).
        if 0 < found <= threshold and (
                near_distance is None or found < near_distance):
            near_distance = found
    near = near_distance is not None
    if near:
        distance = near_distance
    return {"result": "near" if near else "wrong",
            "correct": False, "near": near,
            "distance": distance, "expected": display}


def check_typed_for_card(typed: str, expected: str,
                         cloze: bool = False) -> dict:
    """Typed check that knows about multi-blank cloze cards.

    v3.7.0 regression: a two-blank cloze answer ("France;
    Germany") went through the alternatives splitter, so typing
    just "France" counted as correct in Write/Dictation.  Cloze
    parts are all required, in order, any separator; near still
    means the whole thing is a small slip away.
    """
    if not cloze:
        return check_typed_answer(typed, expected)
    parts = [normalize_typed_answer(part) for part in
             re.split(r"[;；]", _typed_source_text(expected) or "")
             if normalize_typed_answer(part)]
    if len(parts) < 2:
        return check_typed_answer(typed, expected)
    display = _typed_source_text(expected) or _scalar_text(expected).strip()
    guess = normalize_typed_answer(typed)
    if not guess:
        return {"result": "empty", "correct": False, "near": False,
                "distance": None, "expected": display}
    joined = " ".join(parts)
    typed_parts = [normalize_typed_answer(part) for part in
                   re.split(r"[;；,，、\n]+", _scalar_text(typed))
                   if normalize_typed_answer(part)]
    if guess == joined or typed_parts == parts:
        return {"result": "correct", "correct": True,
                "near": False, "distance": 0, "expected": display}
    threshold = _near_threshold(len(joined))
    distance = edit_distance(guess, joined, limit=threshold)
    near = 0 < distance <= threshold
    return {"result": "near" if near else "wrong",
            "correct": False, "near": near,
            "distance": distance, "expected": display}


def spell_hint(expected: str, typed: str = "",
               reveals: int = 0) -> dict:
    """Letter-by-letter Spell hint: the answer masked with ``_``,
    the first ``reveals`` letters shown, spaces/punctuation kept.

    ``first_diff`` is the index (in the masked string) where the
    typed attempt first diverges from the answer, or None.
    """
    display = _typed_source_text(expected) or _scalar_text(expected).strip()
    reveals = _clean_count(reveals, 0, 0)
    masked_chars: list[str] = []
    shown = 0
    letters = 0
    for ch in display:
        if ch.isalnum():
            letters += 1
            if shown < max(0, reveals):
                masked_chars.append(ch)
                shown += 1
            else:
                masked_chars.append("_")
        else:
            masked_chars.append(ch)
    first_diff = None
    guess = normalize_typed_answer(typed)
    target = normalize_typed_answer(display)
    if guess and guess != target:
        for i, (g, t) in enumerate(zip(guess, target)):
            if g != t:
                first_diff = i
                break
        else:
            first_diff = min(len(guess), len(target))
    return {"masked": "".join(masked_chars), "letters": letters,
            "reveals": max(0, min(reveals, letters)),
            "first_diff": first_diff}


def _typed_eligible(card: Card, mode: str) -> bool:
    if mode == "dictation":
        return dictation_plan(card) is not None
    question = _card_speech(card, False)
    answer = _card_speech(card, True)
    if not question or not answer:
        return False
    if _card_typed_norm(card, False) == _card_typed_norm(card, True):
        return False
    limit = SPELL_MAX_ANSWER if mode == "spell" else WRITE_MAX_ANSWER
    if len(answer) > limit:
        return False
    return any(ch.isalnum() for ch in answer)


def typed_queue(cards: list[Card], stats: dict[str, dict],
                mode: str = "write", limit: int | None = None,
                today: date | None = None) -> list[Card]:
    """Weakest-first Write/Spell round (same ranking as Learn),
    keeping only cards fair to type/spell in ``mode``."""
    cards = _only_cards(cards)
    if limit is None:
        limit = {"spell": SPELL_ROUND_SIZE,
                 "dictation": DICTATION_ROUND_SIZE}.get(
                     mode, WRITE_ROUND_SIZE)
    limit = _clean_count(limit, WRITE_ROUND_SIZE, 0)
    want = max(0, limit)
    if want <= 0:
        return []
    ranked = _learn_ranked(cards, stats, today)
    # Stop once the round is full: eligibility (speech + typed
    # normalization per card) over all 20,000 ranked cards to
    # keep 20 was the Write/Spell freeze.  Take the weakest
    # slice with a bounded heap and widen it only while
    # ineligible cards leave the round short (v3.8.5: this
    # used to fully sort the deck first).  Same cards, same
    # order — ineligible cards are still scanned past, and
    # the widening re-heaps the same ranked list, never
    # re-scans the deck.
    queue: list[Card] = []
    checked = 0
    take = min(len(ranked), max(want * 8, 64))
    while True:
        if take < len(ranked):
            weakest = heapq.nsmallest(
                take, ranked, key=lambda item: item[:5])
        else:
            weakest = sorted(ranked, key=lambda item: item[:5])
        for item in weakest[checked:]:
            if _typed_eligible(item[5], mode):
                queue.append(item[5])
                if len(queue) >= want:
                    return queue
        checked = take
        if take >= len(ranked):
            return queue
        take = min(len(ranked), take * 4)


class TypedSession:
    """One Write or Spell round over ``cards`` (weakest first).

    Drive it with :meth:`answer`; each call returns an event whose
    ``grade`` is the SM-2 grade to record exactly once when a card
    finishes (``None`` while the card is still being retried or
    copied).  ``replay`` tells Spell UIs to read the answer again
    after a miss; ``hint`` carries the letter mask for Spell.
    """

    def __init__(self, cards: list[Card], *, mode: str = "write",
                 clock=None) -> None:
        self.mode = mode if mode in TYPED_MODES else "write"
        self._clock = clock or time.monotonic
        # v3.10.516: a junk/endless clock reading heals to 0
        # instead of crashing report() on int(inf).
        self._started = _safe_float(self._clock(), 0.0)
        self._finished_at: float | None = None
        self._state: dict[str, dict] = {}
        self._queue: list[str] = []
        for card in _only_cards(cards):
            if card.id in self._state or not _typed_eligible(card, self.mode):
                continue
            self._state[card.id] = {
                "card": card, "attempts": 0, "wrong": 0, "near": 0,
                "phase": "answering", "done": False, "grade": None,
                "first_try": False, "hint_used": False,
                "plan": dictation_plan(card)
                        if self.mode == "dictation" else None}
            self._queue.append(card.id)
        self.attempts = 0
        self.first_try_correct = 0

    @property
    def total(self) -> int:
        return len(self._state)

    @property
    def completed(self) -> int:
        return sum(1 for s in self._state.values() if s["done"])

    @property
    def done(self) -> bool:
        return not self._queue

    @property
    def progress(self) -> float:
        return self.completed / self.total if self.total else 1.0

    @property
    def current(self) -> Card | None:
        return self._state[self._queue[0]]["card"] if self._queue else None

    @property
    def phase(self) -> str:
        """``answering`` or ``copying`` (retype the shown answer)."""
        if not self._queue:
            return "done"
        return self._state[self._queue[0]]["phase"]

    @property
    def expected(self) -> str:
        card = self.current
        if card is None:
            return ""
        plan = self._state[card.id].get("plan")
        if plan:
            return plan["expected"]
        return speech_text(card.answer)

    @property
    def prompt(self) -> str:
        """What the UI shows: the question (Write/Spell — in Spell
        it is the meaning clue while TTS reads the answer; in
        Dictation the plan's clue side)."""
        card = self.current
        if card is None:
            return ""
        plan = self._state[card.id].get("plan")
        return plan["prompt"] if plan else card.question

    @property
    def plan(self) -> dict | None:
        """Current Dictation plan (speak_text/expected/prompt)."""
        card = self.current
        if card is None:
            return None
        return self._state[card.id].get("plan")

    @property
    def speak_text(self) -> str:
        """Text the UI should read aloud for the current card."""
        plan = self.plan
        return plan["speak_text"] if plan else self.expected

    def request_hint(self) -> dict:
        """Dictation first-character hint (marks the card helped,
        so a clean finish grades Hard instead of Good)."""
        if not self._queue:
            return dictation_hint("")
        state = self._state[self._queue[0]]
        state["hint_used"] = True
        return dictation_hint(self.expected)

    def hint(self, typed: str = "") -> dict:
        """Current Spell letter mask (reveals grow with misses)."""
        if not self._queue:
            return spell_hint("", typed)
        state = self._state[self._queue[0]]
        if self.mode == "dictation":
            # First character only, once helped or after a miss.
            helped = state["hint_used"] or state["wrong"] > 0
            return spell_hint(self.expected, typed,
                              1 if helped else 0)
        reveals = state["wrong"] + state["near"]
        return spell_hint(state["card"].answer, typed, reveals)

    def answer(self, typed: str) -> dict | None:
        """Submit one typed attempt for the current card.

        Results: ``correct`` (finished), ``near`` (almost — retry,
        answer stays hidden unless the Spell reveal reaches the
        last letter, which turns the card into the copy step),
        ``wrong`` (answer shown, now copying), ``copy_correct``
        (finished after copying), ``copy_wrong`` (still copying),
        ``empty`` (ignored).  ``grade`` is set exactly once, on
        the finishing event; finishing via the copy step grades
        Again however the card got there (v3.7.8).
        """
        if not self._queue:
            return None
        card_id = self._queue[0]
        state = self._state[card_id]
        card = state["card"]
        checked = check_typed_for_card(
            typed, state["plan"]["expected"]
            if state.get("plan") else card.answer,
            cloze=bool(getattr(card, "cloze", False)
                       or "[...]" in card.question))
        result = checked["result"]
        grade = None
        finished_card = False
        if result == "empty":
            return self._event(state, "empty", checked, grade, False)
        state["attempts"] += 1
        self.attempts += 1
        if state["phase"] == "copying":
            if result == "correct":
                result = "copy_correct"
                finished_card = True
            else:
                # Near while copying is still not typed correctly.
                result = "copy_wrong"
                state["wrong"] += 1
        elif result == "correct":
            finished_card = True
            if state["attempts"] == 1 and not state["hint_used"]:
                state["first_try"] = True
                self.first_try_correct += 1
        elif result == "near":
            state["near"] += 1
            if self.mode == "spell":
                # A near miss reveals a letter too: once every
                # letter is showing there is nothing left to
                # spell from memory, so — exactly like the wrong
                # path below — it becomes the copy step instead
                # of retrying forever against a fully revealed
                # hint (v3.7.8).
                letters = spell_hint(card.answer)["letters"]
                if state["wrong"] + state["near"] >= letters:
                    state["phase"] = "copying"
        else:  # wrong
            state["wrong"] += 1
            if self.mode == "spell":
                # Spell: replay + reveal one more letter per miss;
                # only once every letter is showing does it become
                # the copy step.  Write shows the answer at once.
                letters = spell_hint(card.answer)["letters"]
                if state["wrong"] + state["near"] >= letters:
                    state["phase"] = "copying"
            elif self.mode == "dictation":
                # Dictation: first miss replays + first-character
                # hint and retries; second miss shows the text
                # for one correct copy.
                state["hint_used"] = True
                if state["wrong"] >= 2:
                    state["phase"] = "copying"
            else:
                state["phase"] = "copying"
        if finished_card:
            if state["phase"] == "copying" \
                    or (state["wrong"] and self.mode != "dictation") \
                    or state["wrong"] >= 2:
                # Needed the copy step (by wrong answers, or by
                # Spell near misses revealing every letter), or
                # missed outright outside Dictation's one free
                # retry: Again.
                grade = 1
            elif state["near"] or state["hint_used"] \
                    or state["wrong"]:
                grade = 2       # almost / hinted, then right: Hard
            else:
                grade = 3       # clean: Good
            state["done"] = True
            state["grade"] = grade
            self._queue.pop(0)
            if self.done and self._finished_at is None:
                self._finished_at = self._clock()
        return self._event(state, result, checked, grade, finished_card)

    def _event(self, state: dict, result: str, checked: dict,
               grade: int | None, finished_card: bool) -> dict:
        card = state["card"]
        show_answer = result in ("copy_wrong", "copy_correct",
                                 "correct") or (
            result in ("wrong", "near")
            and state["phase"] == "copying")
        return {
            "card": card, "mode": self.mode, "result": result,
            "correct": result in ("correct", "copy_correct"),
            "near": result == "near",
            "phase": "done" if finished_card else state["phase"],
            "expected": checked["expected"] if show_answer else "",
            "distance": checked["distance"],
            "grade": grade, "finished_card": finished_card,
            "done": self.done, "completed": self.completed,
            "total": self.total,
            "attempts": state["attempts"],
            "replay": self.mode in ("spell", "dictation")
                      and result in ("near", "wrong", "copy_wrong"),
            "hint": spell_hint(card.answer, "",
                               state["wrong"] + state["near"])
                    if self.mode == "spell" else
                    spell_hint(state["plan"]["expected"], "",
                               1 if state["hint_used"] else 0)
                    if self.mode == "dictation"
                    and state.get("plan") else None,
            "first_hint": dictation_hint(
                state["plan"]["expected"])
                if self.mode == "dictation"
                and state.get("plan") else None,
            "speak_text": state["plan"]["speak_text"]
                if state.get("plan") else "",
        }

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else _safe_float(self._clock(), self._started)
        return max(0.0, end - self._started)

    def report(self) -> dict:
        elapsed = self.elapsed()
        minutes, seconds = divmod(int(elapsed), 60)
        return {
            "mode": self.mode, "total": self.total,
            "completed": self.completed,
            "first_try_correct": self.first_try_correct,
            "attempts": self.attempts,
            "accuracy": (self.first_try_correct / self.total
                         if self.total else 0.0),
            "elapsed_seconds": elapsed,
            "elapsed_text": f"{minutes}m {seconds:02d}s",
            "done": self.done,
            "missed_cards": [s["card"] for s in self._state.values()
                             if s["done"] and not s["first_try"]],
            "still_learning": [s["card"] for s in self._state.values()
                               if not s["done"]],
        }


# ---------------------------------------------------------------------------
# v3.6.2: keyboard shortcuts (pure, mirrored by mobile/app.js).
# One mapping drives desktop + mobile (external keyboard): the
# ``?`` sheet in both UIs renders KEYBOARD_SHORTCUTS, and every
# key press is resolved through shortcut_action so the two ends
# can never drift.  Plain-letter shortcuts never fire while
# typing in an input (dictation answers may contain any letter);
# Ctrl/Cmd combos and Escape still work there.
# ---------------------------------------------------------------------------

# (action, display keys) — labels live in the UIs (bilingual).
KEYBOARD_SHORTCUTS = (
    ("shortcuts", "?"),
    ("reveal", "Space"),
    ("grade", "1–4"),
    ("option", "A–D"),
    ("next", "N / →"),
    ("hint", "H"),
    ("favorite", "F"),
    ("read_aloud", "R"),
    ("read_slow", "Shift+R"),
    ("scope_prev", "["),
    ("scope_next", "]"),
    ("mistakes", "K"),
    ("starred", "*"),
    ("learn", "L"),
    ("choice", "C"),
    ("exam", "X"),
    ("match", "G"),
    ("today", "Y"),
    ("stats", "I"),
    ("search", "/ / Ctrl+F"),
    ("theme", "Shift+T"),
    ("language", "Shift+L"),
    ("undo", "Ctrl+Z / U"),
    ("paste_photo", "Ctrl+V"),
    ("new_card", "Ctrl+N"),
    ("palette", "Ctrl+K"),
    ("close", "Esc"),
)

_SHORTCUT_PLAIN = {
    "?": "shortcuts", " ": "reveal", "space": "reveal",
    "spacebar": "reveal",  # legacy key name (v3.7.0 regression)
    "n": "next", "arrowright": "next", "right": "next",
    "h": "hint", "f": "favorite", "r": "read_aloud",
    "[": "scope_prev", "]": "scope_next",
    "k": "mistakes", "*": "starred",
    "l": "learn", "c": "choice", "x": "exam", "g": "match",
    "y": "today", "u": "undo",
    "i": "stats", "/": "search",
    "escape": "close", "esc": "close",
}
_SHORTCUT_SHIFT = {"r": "read_slow", "t": "theme", "l": "language"}
_SHORTCUT_CTRL = {"z": "undo", "f": "search", "n": "new_card",
                  "k": "palette", "v": "paste_photo",
                  "/": "shortcuts", "?": "shortcuts"}


def shortcut_action(key, *, ctrl: bool = False, meta: bool = False,
                    shift: bool = False, alt: bool = False,
                    typing: bool = False,
                    options_visible: bool = False,
                    composing: bool = False,
                    repeat: bool = False) -> str | None:
    """Resolve one key press to a shortcut action (or None).

    ``grade_1``..``grade_4`` / ``option_0``..``option_3`` carry
    their index; everything else is a KEYBOARD_SHORTCUTS action.
    While options are showing, 1–4 and A–D pick an option (the
    grade row is disabled then anyway).

    One rulebook on every end (v3.8.3, aligning core with the
    v3.8.2 mobile rules): an IME composition owns every key
    (Esc cancels the composition, it must not close a sheet),
    one physical press is one action (a held key never grades /
    skips / toggles repeatedly), fullwidth keys (１-４, ａ-ｄ,
    ／, fullwidth space) resolve like their ASCII twins,
    Ctrl+Shift+Z/N/F belong to the browser/OS rather than
    undo / new-card / search (Ctrl+? still opens the ? sheet:
    a real keyboard reports Ctrl+Shift+/ as "?", v3.10.473),
    and Shift+letter is not the plain
    shortcut the ``?`` sheet lists (Shift+N must not skip a
    card; Caps Lock still works, since it reports shift=False;
    Shift symbols that ARE the listed keys — ``?`` and ``*`` —
    still resolve).  U undoes the last grade on every end
    (v3.10.446: it was desktop-only while the README and
    the undo row implied it everywhere), Ctrl+F is listed
    beside / for search, and Ctrl+V pastes a photo card
    outside text fields (the phone gained the paste
    handler to match desktop).
    """
    if composing or repeat:
        return None
    if alt:
        return None
    raw = "".join(
        " " if char == "\u3000"
        else chr(ord(char) - 0xFEE0)
        if "\uff01" <= char <= "\uff5e" else char
        for char in _scalar_text(key))
    # v3.10.525: a key that looks like the listed key is the
    # listed key — an Arabic-layout digit row sends ١-٤, a
    # French keyboard has a ² key beside 1, and Cyrillic с/х
    # look exactly like C/X; those presses used to do
    # nothing while fullwidth twins already worked.  The
    # same fold MC options use (v3.10.514); genuinely
    # different letters (д, λ) still resolve to nothing.
    if len(raw) == 1:
        raw = _NORM_LOOKALIKE.get(ord(raw), raw)
    lowered = raw.lower()
    if (ctrl or meta) and typing and lowered in ("z", "v"):
        # v3.10.12: text undo while typing; v3.10.446: text
        # paste while typing (Ctrl+V pastes a photo only
        # outside text fields, like desktop always did).
        return None
    if ctrl or meta:
        # v3.10.473: Ctrl+Shift+/ is reported as key "?" by a
        # real keyboard, not "/" — both spellings open the
        # ? sheet; other Ctrl+Shift combos stay the OS's.
        if shift and lowered not in ("/", "?"):
            return None
        return _SHORTCUT_CTRL.get(lowered)
    if lowered in ("escape", "esc"):
        return "close"
    if typing:
        return None
    if shift and lowered in _SHORTCUT_SHIFT:
        return _SHORTCUT_SHIFT[lowered]
    if shift and len(lowered) == 1 and "a" <= lowered <= "z":
        return None
    # v3.10.525: Shift+Space is scroll-up and Shift+→ is
    # extend-selection, not the plain Space/→ the ? sheet
    # lists — they used to reveal the answer / skip the
    # card, the named-key twin of the Shift+letter rule
    # above.  Shift+digit still grades (AZERTY digits need
    # Shift and report the digit itself), Shift+?/* are
    # the listed symbols, and Shift+Esc still closes.
    if shift and lowered in (" ", "space", "spacebar",
                             "arrowright", "right"):
        return None
    if options_visible and lowered in ("a", "b", "c", "d"):
        return f"option_{ord(lowered) - ord('a')}"
    if lowered in ("1", "2", "3", "4"):
        return (f"option_{int(lowered) - 1}" if options_visible
                else f"grade_{lowered}")
    if raw == "?" or lowered == "?":
        return "shortcuts"
    return _SHORTCUT_PLAIN.get(lowered)


# ---------------------------------------------------------------------------
# v3.5.7: Test generator + Blocks falling-word game (pure, mirrored
# by mobile/app.js).  Test builds one mixed paper from the kinds the
# user picked — multiple choice, true/false, matching (pick the
# answer that belongs to the question, options drawn from the
# paper's own matching set) and written (typed, tolerant checking) —
# reusing make_multiple_choice / check_typed_answer instead of new
# grading logic.  It is the untimed sibling of the timed exam: same
# once-per-card SM-2 policy in the UIs (Good/Again), plus a full
# report card (score, per-kind breakdown, every question reviewed,
# missed cards ready to re-study).  Blocks is a pure game like
# Match: a question block falls, type its answer before it lands;
# speed rises with level, landing costs a life, and it never
# touches SM-2 stats or daily counts.
# ---------------------------------------------------------------------------

TEST_KINDS = ("choice", "truefalse", "matching", "written")
TEST_DEFAULT_COUNT = 20
TEST_MAX_COUNT = 100
BLOCKS_LIVES = 3
BLOCKS_MAX_ANSWER = 40    # typing a sentence under time pressure
BLOCKS_MAX_QUESTION = 90  # is not the game; the block must fit


def clean_test_kinds(kinds) -> list[str]:
    """Canonical kind list from user picks (unknown/dupes dropped,
    canonical order kept); empty stays empty so UIs can prompt."""
    if kinds is None:
        return list(TEST_KINDS)
    if isinstance(kinds, str):
        kinds = [kinds]
    try:
        kinds = list(kinds or [])
    except TypeError:
        return []   # junk kinds: nothing picked, UI prompts
    picked = {_scalar_text(k).strip().lower() for k in kinds}
    return [k for k in TEST_KINDS if k in picked]


def clean_test_count(count) -> int:
    # v3.10.579: plain integer spelling, like the daily
    # goal (see _plain_int_value) — "３０" / "30題" is
    # 30 on both ends, "30abc" / "30.5" is junk on both.
    value = _plain_int_value(
        count, 999,
        r"\s*(?:張|題|個|cards?|questions?)\s*$")
    if value is None:
        value = TEST_DEFAULT_COUNT
    return max(1, min(TEST_MAX_COUNT, value))


def _distinct_answers(card: Card, pool: list[Card]) -> list[str]:
    """Other cards' answers, de-duplicated against the correct one."""
    seen = {_card_normalized(card, True)}
    card_id = card.id
    answers: list[str] = []
    for other in pool or []:
        if other.id == card_id:
            continue
        clean, key = _card_speech_norm(other, True)
        if not clean:
            clean = other.answer.strip()
        if clean and key and key not in seen:
            seen.add(key)
            answers.append(clean)
    return answers


def _answer_pool_index(pool: list[Card]) -> dict:
    """Distinct pool answers, precomputed once (v3.7.2 QA).

    test_kind_counts / build_test_paper used to rescan the whole
    pool (speech + normalize per card) for every card x kind —
    quadratic, ~seconds at 2000 cards.  The index keeps, per
    normalized answer key, up to two owner ids with a clean
    display text, so "is there a distinct answer from another
    card?" is O(1) and listing distinct answers is O(distinct).
    """
    # owners: key -> first owner id; multi: keys with a second
    # distinct owner.  (setdefault(key, set()) built a throwaway
    # set + list for every one of 20,000 pool cards.)
    owners: dict[str, str] = {}
    multi: set[str] = set()
    entries: dict[str, list[tuple[str, str]]] = {}
    for other in pool or []:
        clean, key = _card_speech_norm(other, True)
        if not clean:
            clean = other.answer.strip()
        if not clean or not key:
            continue
        existing = entries.get(key)
        if existing is None:
            owner_id = other.id
            entries[key] = [(owner_id, clean)]
            owners[key] = owner_id
        elif len(existing) < 2 and existing[0][0] != other.id:
            existing.append((other.id, clean))
            multi.add(key)
    sole: dict[str, int] = {}
    for key, owner in owners.items():
        if key not in multi:
            sole[owner] = sole.get(owner, 0) + 1
    return {"owners": owners, "multi": multi,
            "entries": list(entries.items()),
            "sole": sole, "total": len(owners)}


def _answer_index_for(pool: list[Card], rng=None) -> dict:
    """Answer index, sampled at scale (v3.8.5).

    Building the index speech-normalizes every pool card;
    at 20,000 cards that was the test-paper / kind-count
    cost although eligibility only asks "is there a
    distinct answer from another card?".  A 512-card sample
    with at least two distinct answers proves that for
    every card (a card owns one answer key, so the other
    sampled key's owner is another card), and its entries
    are real pool answers for distractors/statements.  A
    sample with fewer than two distinct answers proves
    nothing, so the exact full index is built — small and
    duplicate-heavy pools keep exact behaviour."""
    if len(pool) <= 1024:
        return _answer_pool_index(pool)
    sample = getattr(rng, "sample", None) if rng is not None \
        else None
    sampled = sample(pool, 512) if sample is not None \
        else pool[:512]
    index = _answer_pool_index(sampled)
    if index["total"] >= 2:
        return index
    return _answer_pool_index(pool)


def _has_distinct_answer(card: Card, index: dict) -> bool:
    key = _card_normalized(card, True)
    card_id = card.id
    unavailable = 1 if key in index["owners"] else 0
    unavailable += index["sole"].get(card_id, 0) - (
        1 if index["owners"].get(key) == card_id
        and key not in index["multi"] else 0)
    return index["total"] - unavailable > 0


def _distinct_answers_from_index(card: Card, index: dict) -> list[str]:
    correct_key = _card_normalized(card, True)
    card_id = card.id
    answers: list[str] = []
    for key, entries in index["entries"]:
        if key == correct_key:
            continue
        for owner_id, clean in entries:
            if owner_id != card_id:
                answers.append(clean)
                break
    return answers


def _sample_distinct_answers(card: Card, index: dict, rng,
                             want: int, exclude_keys,
                             clean_key) -> tuple[list[str], bool]:
    """Up to ``want`` distinct other answers, sampled at scale.

    Returns ``(answers, exact)``: ``exact`` means ``answers``
    is the full distinct list (small pool, or the sample
    could not fill ``want`` and the exact scan ran), so the
    caller shuffles/chooses as before; a sampled list is
    already in random order.  Building and shuffling a
    20,000-answer list per matching/true-false item to keep
    3 (or 1) was the paper-build cost (v3.8.5)."""
    entries = index["entries"]
    sample = getattr(rng, "sample", None)
    if want <= 0 or sample is None or len(entries) <= 256:
        return [a for a in _distinct_answers_from_index(card, index)
                if clean_key(a) not in exclude_keys], True
    correct_key = _card_normalized(card, True)
    card_id = card.id
    batch = sample(entries, min(len(entries), max(64, want * 16)))
    answers: list[str] = []
    seen = set(exclude_keys)
    for key, owners in batch:
        if key == correct_key:
            continue
        for owner_id, clean in owners:
            if owner_id == card_id:
                continue
            clean_k = clean_key(clean)
            if clean_k and clean_k not in seen:
                seen.add(clean_k)
                answers.append(clean)
            break
        if len(answers) >= want:
            return answers, False
    return [a for a in _distinct_answers_from_index(card, index)
            if clean_key(a) not in exclude_keys], True


def _test_eligible(card: Card, kind: str, pool: list[Card],
                   index: dict | None = None) -> bool:
    question = _card_speech(card, False)
    answer = _card_speech(card, True)
    if not question or not answer:
        return False
    if _card_typed_norm(card, False) == _card_typed_norm(card, True):
        return False
    if kind == "choice":
        return (_has_distinct_answer(card, index) if index is not None
                else bool(_distinct_answers(card, pool)))
    if kind == "matching":
        return (len(question) <= MATCH_MAX_TEXT
                and len(answer) <= MATCH_MAX_TEXT
                and (_has_distinct_answer(card, index)
                     if index is not None
                     else bool(_distinct_answers(card, pool))))
    if kind == "written":
        return _typed_eligible(card, "write")
    # One card can still serve true/false, degraded: selection
    # treats it as a last resort and the false side negates the
    # answer (see build_test_paper, v3.7.9).
    return kind == "truefalse"


def test_kind_counts(cards: list[Card],
                     pool: list[Card] | None = None) -> dict[str, int]:
    """How many unique cards can serve each kind (setup-screen hint)."""
    cards = _only_cards(cards)
    pool = _only_cards(pool) if pool is not None else cards
    index = _answer_index_for(pool)
    # One pass for all four kinds: _test_eligible per kind used
    # to redo speech + typed normalization 4x per card (~3.9 s
    # at 20,000 cards).  The flags below are exactly
    # _test_eligible's branches sharing the base checks;
    # "written" is _typed_eligible(card, "write") expressed on
    # the speech texts already computed.
    counts = {kind: 0 for kind in TEST_KINDS}
    seen: set[str] = set()
    for card in cards:
        card_id = card.id
        if card_id in seen:
            continue
        seen.add(card_id)
        question = _card_speech(card, False)
        answer = _card_speech(card, True)
        if not question or not answer:
            continue
        if _card_typed_norm(card, False) \
                == _card_typed_norm(card, True):
            continue
        counts["truefalse"] += 1
        if _has_distinct_answer(card, index):
            counts["choice"] += 1
            if len(question) <= MATCH_MAX_TEXT \
                    and len(answer) <= MATCH_MAX_TEXT:
                counts["matching"] += 1
        if len(answer) <= WRITE_MAX_ANSWER and (
                answer[0].isalnum()
                or any(ch.isalnum() for ch in answer)):
            counts["written"] += 1
    return counts


def _false_statement_negated(stripped: str) -> str:
    if stripped.lower().startswith("not "):
        rest = stripped[4:].strip()
        return rest if any(c.isalnum() for c in rest) else "yes"
    rest = stripped[2:].strip()
    return rest if any(c.isalnum() for c in rest) else "是"


def _false_statement(correct: str) -> str:
    """A false version of ``correct`` for a degraded true/false.

    A number in the answer is bumped by one (``1945`` -> ``1946``,
    the classic near-miss); anything else is negated in its own
    language (``not Paris`` / ``不是巴黎``).  Either way the
    normalized statement differs from the correct answer, so
    the pairing is genuinely false.  The bump is string
    arithmetic: int() on a 5000-digit answer exceeds Python's
    conversion limit and crashed paper building."""
    _stripped = correct.strip()
    if _stripped.lower().startswith("not ") or \
            _stripped.startswith("不是"):
        return _false_statement_negated(_stripped)
    match = re.search(r"\d+(?:\.\d+)?", correct)
    if match and match.group(0).isascii():
        number = match.group(0)
        whole, dot, frac = number.partition(".")
        digits = list(whole)
        carry = 1
        for i in range(len(digits) - 1, -1, -1):
            total = int(digits[i]) + carry
            digits[i] = str(total % 10)
            carry = total // 10
            if not carry:
                break
        if carry:
            digits.insert(0, "1")
        bumped = "".join(digits) + (dot + frac if dot else "")
        return correct[:match.start()] + bumped + correct[match.end():]
    antonyms = {"true": "false", "false": "true",
                "yes": "no", "no": "yes",
                "是": "否", "否": "是", "不是": "是", "對": "錯", "错": "对",
                "對的": "錯的", "錯的": "對的"}
    stripped = correct.strip()
    if stripped.lower() in antonyms:
        return antonyms[stripped.lower()]
    if stripped in antonyms:
        return antonyms[stripped]
    if stripped.lower().startswith("not "):
        return stripped[4:].strip() or stripped
    if stripped.startswith("不是"):
        return stripped[2:].strip() or stripped
    if re.search(r"[\u4e00-\u9fff]", correct):
        return f"不是{correct}"
    return f"not {correct}"

def build_test_paper(cards: list[Card], count: int = TEST_DEFAULT_COUNT,
                     kinds=None, pool: list[Card] | None = None,
                     rng: random.Random | None = None) -> list[dict]:
    """One mixed test paper: up to ``count`` unique cards, kinds
    cycled in shuffled order so the mix is even, each card falling
    back to another picked kind it can serve (a photo-only or very
    long card simply sits the paper out).  ``pool`` supplies
    distractors (defaults to ``cards``; pass the whole deck when the
    paper comes from a filtered mode).  Items are dicts with
    kind/card/prompt/correct/options/correct_index/statement/is_true.
    """
    rng = rng or random
    picked = clean_test_kinds(kinds)
    if not picked:
        return []
    cards = _only_cards(cards)
    pool = _only_cards(pool) if pool is not None else cards
    index = _answer_index_for(pool, rng)
    unique, seen = [], set()
    for card in cards:
        card_id = card.id
        if card_id not in seen:
            seen.add(card_id)
            unique.append(card)
    cycle = list(picked)
    rng.shuffle(cycle)
    selected: list[tuple[Card, str]] = []
    cursor = 0
    want = clean_test_count(count)

    def select_from(source) -> None:
        nonlocal cursor
        for card in source:
            if len(selected) >= want:
                return
            select_one(card)

    def select_one(card) -> None:
        nonlocal cursor
        # A true/false with no distinct answer to pair against
        # is degraded (v3.7.9): its statement can only be the
        # correct answer (or a synthetic negation), so it is
        # the last resort for a card — any other picked kind
        # the card can serve wins first, whatever the cycle
        # order.  A one-card deck therefore tests as written,
        # not as a coin that always lands True.  It still
        # serves when it is the only kind picked/eligible, so
        # test_kind_counts keeps counting it.
        degraded_tf = not _has_distinct_answer(card, index)
        for last_resort in (False, True):
            for offset in range(len(cycle)):
                kind = cycle[(cursor + offset) % len(cycle)]
                if degraded_tf and kind == "truefalse" \
                        and not last_resort:
                    continue
                if _test_eligible(card, kind, pool, index):
                    selected.append((card, kind))
                    cursor += offset + 1
                    break
            else:
                continue
            break
    # Sample-first selection at scale (v3.8.5): shuffling
    # all 20,000 unique cards to pick a 20-question paper;
    # a batch many times the paper size almost always fills
    # it, and only a short batch pays the full shuffle of
    # the remainder (exact eligibility either way).
    sample = getattr(rng, "sample", None)
    batch_size = min(len(unique), max(128, want * 16))
    if batch_size < len(unique) and sample is not None:
        batch = sample(unique, batch_size)
        select_from(batch)
        if len(selected) < want:
            batch_ids = {id(c) for c in batch}
            rest = [c for c in unique if id(c) not in batch_ids]
            rng.shuffle(rest)
            select_from(rest)
    else:
        rng.shuffle(unique)
        select_from(unique)
    matching_answers = [_card_speech(c, True) for c, k in selected
                        if k == "matching"]
    # normalize_answer of clean display texts, shared across
    # matching items (the top-up scan touches every distinct
    # answer in the pool).
    clean_keys: dict[str, str] = {}

    def clean_key(text: str) -> str:
        if text not in clean_keys:
            clean_keys[text] = normalize_answer(text)
        return clean_keys[text]

    items: list[dict] = []
    for card, kind in selected:
        correct = _card_speech(card, True) or card.answer.strip()
        item = {"kind": kind, "card": card, "prompt": card.question,
                "correct": correct, "options": [],
                "correct_index": None, "statement": "", "is_true": None}
        if kind == "choice":
            built = make_multiple_choice(card, pool, rng=rng)
            if built is None:  # pragma: no cover - eligibility checked
                continue
            item["options"] = built["options"]
            item["correct_index"] = built["correct_index"]
            item["correct"] = built["correct"]
        elif kind == "matching":
            # Options come from the paper's own matching set first
            # (that is what makes it matching, not plain choice),
            # topped up from the deck when the set is small.
            seen_keys = {clean_key(correct)}
            distractors: list[str] = []
            for answer in matching_answers:
                key = clean_key(answer)
                if key and key not in seen_keys:
                    seen_keys.add(key)
                    distractors.append(answer)
            rng.shuffle(distractors)
            distractors = distractors[:3]
            if len(distractors) < 3:
                extra, exact = _sample_distinct_answers(
                    card, index, rng, 3 - len(distractors),
                    seen_keys, clean_key)
                if exact:
                    rng.shuffle(extra)
                distractors += extra[:3 - len(distractors)]
            options = distractors + [correct]
            rng.shuffle(options)
            item["options"] = options
            item["correct_index"] = options.index(correct)
        elif kind == "truefalse":
            others, exact = _sample_distinct_answers(
                card, index, rng, 1, {clean_key(correct)},
                clean_key)
            # ``others`` now holds at most the one sampled
            # statement candidate (or the exact full list on
            # a small pool); existence is what matters below.
            # No distinct answer to pair against (one-card deck,
            # or every answer identical): the statement used to
            # always be the correct answer, so True always won
            # (v3.7.9).  Flip the coin anyway and negate the
            # answer for the false side — judging "not Paris"
            # still requires recalling that Paris is right.
            is_true = rng.random() < 0.5
            item["is_true"] = is_true
            if is_true:
                item["statement"] = correct
            elif others:
                item["statement"] = (rng.choice(others) if exact
                                     else others[0])
            else:
                item["statement"] = _false_statement(correct)
            item["options"] = [True, False]
            item["correct_index"] = 0 if is_true else 1
        items.append(item)
    return items


class TestSession:
    """One generated test paper, answered item by item (pure).

    ``answer`` takes an option index (choice/matching), a bool
    (true/false) or typed text (written; empty text is ignored and
    does not advance).  Every answered item yields an event whose
    ``grade`` (Good/Again) the UIs record exactly once, mirroring
    the timed exam.  ``report`` is the report card: score, per-kind
    breakdown, the full per-question review and missed cards.
    """

    def __init__(self, items: list[dict], *, clock=None) -> None:
        # Only well-formed paper items survive; a junk item used
        # to crash answer()/report() on the missing keys.
        self.items = [item for item in _as_cards(items)
                      if isinstance(item, dict)
                      and "kind" in item and "card" in item
                      and "prompt" in item and "correct" in item]
        self._clock = clock or time.monotonic
        # v3.10.516: a junk/endless clock reading heals to 0
        # instead of crashing report() on int(inf).
        self._started = _safe_float(self._clock(), 0.0)
        self._finished_at: float | None = None
        self.index = 0
        self.records: list[dict] = []

    @property
    def total(self) -> int:
        return len(self.items)

    @property
    def answered(self) -> int:
        return len(self.records)

    @property
    def correct_count(self) -> int:
        return sum(1 for r in self.records if r["correct"])

    @property
    def done(self) -> bool:
        return self.index >= self.total

    @property
    def progress(self) -> float:
        return self.answered / self.total if self.total else 1.0

    @property
    def current(self) -> dict | None:
        return self.items[self.index] if not self.done else None

    def answer(self, value) -> dict | None:
        item = self.current
        if item is None:
            return None
        kind = item["kind"]
        given: object = value
        if kind == "written":
            text = _scalar_text(value).strip()
            if not text:
                return {"result": "empty", "correct": False,
                        "kind": kind, "card": item["card"],
                        "grade": None, "done": False,
                        "answered": self.answered, "total": self.total}
            # Multi-blank cloze: every part is required, not
            # just one alternative (v3.7.2 QA).
            correct = check_typed_for_card(
                text, item["card"].answer,
                cloze=bool(getattr(item["card"], "cloze", False)
                           or "[...]" in item["card"].question)
            )["result"] == "correct"
            given = text
        elif kind == "truefalse":
            picked = value if isinstance(value, bool) else value == 0
            correct = bool(picked) == bool(item["is_true"])
            given = bool(picked)
        else:  # choice / matching: option index
            index = value if isinstance(value, int) \
                and not isinstance(value, bool) else -1
            correct = index == item["correct_index"]
            given = (item["options"][index]
                     if 0 <= index < len(item["options"]) else "")
        record = {
            "number": self.index + 1, "kind": kind,
            "card": item["card"], "prompt": item["prompt"],
            "statement": item.get("statement", ""),
            "given": given, "correct_answer": item["correct"],
            "correct": bool(correct),
        }
        self.records.append(record)
        self.index += 1
        if self.done and self._finished_at is None:
            self._finished_at = self._clock()
        return {**record,
                "result": "correct" if correct else "wrong",
                "grade": 3 if correct else 1,
                "done": self.done, "answered": self.answered,
                "total": self.total,
                "correct_count": self.correct_count}

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else _safe_float(self._clock(), self._started)
        return max(0.0, end - self._started)

    def report(self) -> dict:
        elapsed = self.elapsed()
        minutes, seconds = divmod(int(elapsed), 60)
        by_kind: dict[str, dict] = {}
        for item in self.items:
            by_kind.setdefault(item["kind"],
                               {"total": 0, "correct": 0})["total"] += 1
        for record in self.records:
            if record["correct"]:
                by_kind[record["kind"]]["correct"] += 1
        missed, seen = [], set()
        for record in self.records:
            if not record["correct"] and record["card"].id not in seen:
                seen.add(record["card"].id)
                missed.append(record["card"])
        return {
            "total": self.total, "answered": self.answered,
            "correct": self.correct_count,
            "accuracy": (self.correct_count / self.total
                         if self.total else 0.0),
            "score": _round_half_up(100 * self.correct_count / self.total)
                     if self.total else 0,
            "elapsed_seconds": elapsed,
            "elapsed_text": f"{minutes}m {seconds:02d}s",
            "done": self.done, "by_kind": by_kind,
            "items": list(self.records), "missed_cards": missed,
        }


def blocks_eligible(card: Card) -> bool:
    if not isinstance(card, Card):
        return False
    # Cached derived forms (v3.8.5): this re-ran speech +
    # typed normalization for every card on every Blocks/
    # Sprint pool build, although _typed_eligible already
    # read the same values through the per-card cache — at
    # 20,000 cards the pool build was the game-start freeze.
    question = _card_speech(card, False)
    answer = _card_speech(card, True)
    if not question or not answer:
        return False
    if len(question) > BLOCKS_MAX_QUESTION \
            or len(answer) > BLOCKS_MAX_ANSWER:
        return False
    if _card_typed_norm(card, False) == _card_typed_norm(card, True):
        return False
    return any(ch.isalnum() for ch in answer)


def blocks_pool(cards: list[Card]) -> list[Card]:
    """Unique cards fair for Blocks (short, typeable answers)."""
    pool, seen = [], set()
    for card in _only_cards(cards):
        if card.id not in seen and blocks_eligible(card):
            seen.add(card.id)
            pool.append(card)
    return pool


def _game_queue(pool: list[Card], rng, last_id) -> list[Card]:
    """Next spawn queue for Blocks/Sprint (v3.8.5).

    Small pools shuffle whole, exactly as before.  A
    20,000-card pool shuffled whole at game start (and at
    every refill) although a game only ever spawns a
    session's worth; large pools deal a 256-card sampled
    batch instead — still without replacement inside the
    batch, still never the same card twice in a row across
    the refill boundary (the pop end is swapped away from
    ``last_id``)."""
    sample = getattr(rng, "sample", None)
    if len(pool) > 256 and sample is not None:
        queue = sample(pool, 256)
    else:
        queue = list(pool)
        rng.shuffle(queue)
    if len(queue) > 1 and queue[-1].id == last_id:
        queue[-1], queue[0] = queue[0], queue[-1]
    return queue


class BlocksGame:
    """Falling-block typing game (pure, clock-injected).

    A question block falls from y=0 to y=1 at ``speed`` per second;
    type its answer (tolerant checking) to clear it for points —
    clearing higher and on a streak pays more.  Landing costs one
    of ``lives``; every 5 clears raise the level and the speed.
    The pool reshuffles endlessly (never the same card twice in a
    row when the pool allows) until lives run out.  Pure game:
    no SM-2, no daily count — UIs keep only the best score.
    """

    BASE_SPEED = 0.055   # ~18 s to land at level 1
    SPEED_STEP = 0.009   # per level
    MAX_SPEED = 0.24     # ~4 s to land at the cap

    def __init__(self, cards: list[Card], *,
                 rng: random.Random | None = None, clock=None,
                 lives: int = BLOCKS_LIVES) -> None:
        self._rng = rng or random
        self.pool = blocks_pool(cards)
        self._clock = clock or time.monotonic
        # v3.10.516: a junk/endless clock reading heals to 0
        # instead of crashing report() on int(inf).
        self._started = _safe_float(self._clock(), 0.0)
        self._finished_at: float | None = None
        self.lives = _clean_count(lives, BLOCKS_LIVES, 1, 99)
        self.score = 0
        self.cleared = 0
        self.missed = 0
        self.attempts = 0
        self.streak = 0
        self.best_streak = 0
        self.y = 0.0
        self.current: Card | None = None
        self._queue: list[Card] = []
        self._last_id: str | None = None
        self._spawn()

    @property
    def level(self) -> int:
        return 1 + self.cleared // 5

    @property
    def speed(self) -> float:
        return min(self.MAX_SPEED,
                   self.BASE_SPEED
                   + (self.level - 1) * self.SPEED_STEP
                   + self.cleared * 0.0012)

    @property
    def done(self) -> bool:
        return not self.pool or self.lives <= 0

    @property
    def prompt(self) -> str:
        return self.current.question if self.current else ""

    def _spawn(self) -> None:
        if self.done:
            self.current = None
            return
        if not self._queue:
            self._queue = _game_queue(
                self.pool, self._rng, self._last_id)
        self.current = self._queue.pop()
        self._last_id = self.current.id
        self.y = 0.0

    def _event(self, result: str, card: Card | None,
               points: int = 0, *, reveal: bool = False) -> dict:
        # ``expected`` is revealed only once the block is settled
        # (cleared / landed / game over); while it is still
        # falling — falling / empty / near / wrong — it stays ""
        # so rendering an event can never leak the answer the
        # player is still typing (v3.7.8).
        return {"result": result, "card": card, "points": points,
                "score": self.score, "lives": self.lives,
                "level": self.level, "speed": self.speed,
                "y": self.y, "cleared": self.cleared,
                "missed": self.missed, "streak": self.streak,
                "done": self.done,
                "expected": speech_text(card.answer)
                if card and reveal else ""}

    def tick(self, dt: float) -> dict:
        """Advance the fall by ``dt`` seconds; landing costs a life."""
        if self.done or self.current is None:
            return self._event("done", None)
        # Junk dt (None/"junk"/NaN) is a no-op frame, not a crash
        # or a NaN y that never lands; +inf still lands the block.
        try:
            step = float(dt)
        except (TypeError, ValueError, OverflowError):
            step = 0.0
        if step != step:
            step = 0.0
        self.y += self.speed * max(0.0, step)
        if self.y < 1.0:
            return self._event("falling", self.current)
        card = self.current
        self.missed += 1
        self.streak = 0
        self.lives -= 1
        if self.done:
            self.current = None
            self.y = 1.0
            if self._finished_at is None:
                self._finished_at = self._clock()
            return self._event("game_over", card, reveal=True)
        self._spawn()
        return self._event("landed", card, reveal=True)

    def submit(self, typed: str) -> dict:
        """Type an answer for the falling block.  Correct clears it;
        near keeps the streak (block keeps falling), wrong breaks
        the streak, empty is ignored.  No life is lost for typing."""
        if self.done or self.current is None:
            return self._event("done", None)
        card = self.current
        checked = check_typed_for_card(
            typed, card.answer,
            cloze=bool(getattr(card, "cloze", False)
                       or "[...]" in card.question))
        if checked["result"] == "empty":
            return self._event("empty", card)
        self.attempts += 1
        if checked["result"] == "correct":
            points = 100 + _round_half_up((1.0 - min(self.y, 1.0)) * 50) \
                + min(self.streak, 10) * 5
            self.score += points
            self.cleared += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            self._spawn()
            return self._event("cleared", card, points, reveal=True)
        if checked["result"] == "wrong":
            self.streak = 0
        return self._event(checked["result"], card)

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else _safe_float(self._clock(), self._started)
        return max(0.0, end - self._started)

    def report(self) -> dict:
        elapsed = self.elapsed()
        minutes, seconds = divmod(int(elapsed), 60)
        settled = self.cleared + self.missed
        return {
            "score": self.score, "cleared": self.cleared,
            "missed": self.missed, "attempts": self.attempts,
            "lives": self.lives, "level": self.level,
            "best_streak": self.best_streak,
            "accuracy": self.cleared / settled if settled else 0.0,
            "elapsed_seconds": elapsed,
            "elapsed_text": f"{minutes}m {seconds:02d}s",
            "done": self.done, "pool": len(self.pool),
        }


# ---------------------------------------------------------------------------
# v3.7.0: study plan scheduling （學習計畫排程）, share packs
# （分享匯出包） and the typing sprint （打字競速）.  Pure logic,
# mirrored by mobile/app.js; both UIs only render these dicts.
#
# Study plan: the user picks a target date (e.g. exam day) plus a
# daily new-card / review budget.  The forecast spreads the unseen
# cards and the SM-2 due distribution over the remaining study
# days, derives today's quota (the larger of the user's budget and
# what finishing on time requires), projects a finish date at the
# user's pace, and calls the plan ahead / on track / behind.  The
# plan lives in settings only (additive, old backups ignore it);
# deck/stats formats are untouched.
#
# Share pack: one ``.cardmark.json`` file carrying a deck's cards
# (question/answer/tags/hint/cloze) plus an explicit list of the
# image references inside the card text — the pack explains that
# image files themselves are not embedded, so a receiver knows why
# a photo card may show a placeholder.  A compact share code
# (``CM1.`` + base64url(UTF-8 json), zero dependencies) lets the
# same pack travel as copied text when it is small enough; no QR
# encoder / CDN / package is involved.
#
# Typing sprint: a timed game like Match/Blocks — type answers
# against the clock for points and combo.  Pure game: it never
# touches SM-2 stats or daily counts, UIs keep only the best score.
# ---------------------------------------------------------------------------

PLAN_DEFAULT_NEW = 10
PLAN_DEFAULT_REVIEW = 50
PLAN_MAX_NEW = 500
PLAN_MAX_REVIEW = 1000
PLAN_FORECAST_DAYS = 60


def _plan_int(value, default: int, cap: int) -> int:
    # v3.10.488: one stored spelling, healed like the
    # daily goal (v3.10.487).  int()/parseInt split the
    # platforms: a quota written "３０" read 30 here and
    # the 10/50 default on the phone, "30abc" read the
    # default here and 30 on the phone, "1e2" read 1.
    if isinstance(value, bool):
        return default
    number = _daily_goal_value(value, sentinel=9999)
    if number is None:
        return default
    return max(0, min(cap, number))


# v3.10.532: a quota under the words the dialog shows
# （每日新卡 / 每日複習） or as new_quota / new_cards /
# DailyNew / daily-new / full-width used to be no plan at
# all — clean_study_plan returned None beside the quotas
# it could not see, exactly like the daily goal under
# 每日目標 did before v3.10.531.  Keys compare folded
# (_backup_fold: case, full-width, spaces, "_" and "-"
# dropped); canonical spelling first, then aliases in
# order, first usable value wins.  Mobile PLAN_*_KEYS /
# planField / planTarget mirror this.
_PLAN_NEW_KEYS = ("dailynew", "每日新卡", "每日新卡張數",
                  "每日新卡配額", "新卡配額", "newquota",
                  "newcardquota", "newcards",
                  "dailynewcards", "newperday",
                  "newcardsperday")
_PLAN_REVIEW_KEYS = ("dailyreview", "每日複習",
                     "每日複習張數", "每日複習配額",
                     "複習配額", "reviewquota",
                     "reviewcardquota", "reviewcards",
                     "dailyreviewcards", "reviewperday",
                     "reviewcardsperday")
_PLAN_TARGET_KEYS = ("targetdate", "目標日期", "考試日期",
                     "examdate", "deadline", "targetday",
                     "target")


def _plan_entries(raw: dict, keys) -> list:
    """(priority, value) for raw keys folding to ``keys``."""
    found = []
    for key, value in raw.items():
        if type(key) is not str:
            continue
        folded = _backup_fold(key)
        if folded in keys:
            found.append((keys.index(folded), value))
    found.sort(key=lambda item: item[0])
    return [value for _prio, value in found]


def _plan_field(raw: dict, keys):
    """A quota under any spelling (v3.10.488/v3.10.532).

    The first usable spelling wins; a junk canonical
    value no longer blocks a good alias one (or the
    reverse), and an explicit 0 stays 0.
    """
    values = _plan_entries(raw, keys)
    for value in values:
        if value is not None and \
                not isinstance(value, bool) and \
                _daily_goal_value(value, sentinel=9999) \
                is not None:
            return value
    return values[0] if values else None


def _plan_target(raw: dict):
    """Target day under any spelling (v3.10.488/v3.10.532).

    Full-width digits in the date heal like the quotas;
    a junk target_date no longer blocks a good alias,
    and containers/bools are not dates (the phone
    stringified ["2027-01-01"] into a real one).
    """
    for value in _plan_entries(raw, _PLAN_TARGET_KEYS):
        if isinstance(value, date):
            return value
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            value = str(value)
        if isinstance(value, str):
            parsed = _parse_day(_fold_nd_digits(value))
            if parsed is not None:
                return parsed
    return None


def plan_quota_input_problem(value, cap: int) -> str | None:
    """Typed daily new/review quota (0-cap).

    v3.10.432: clearing a quota box used to heal back to
    the 10/50 defaults and typing past the cap silently
    clamped, while the dialog closed as if saved exactly
    as typed (0 stays valid: no new cards is a real plan).
    v3.10.532: the boxes are labelled 每日新卡（張）/
    每日複習（張）, so typing "30張" / "30 cards" /
    "＋３０" is the quota it reads as — stored "30張"
    already healed to 30, only the typed check refused
    it, like the daily-goal box before v3.10.531.
    """
    if isinstance(value, str):
        value = re.sub(
            r"\s*(?:張|題|個|cards?|questions?)\s*$", "",
            value.strip().replace("＋", "+").replace(
                "－", "-").replace("−", "-"),
            flags=re.IGNORECASE)
    return _typed_int_problem(value, 0, cap)


# v3.10.502: the reminder switch under a look-alike key is
# the same switch.  Quotas/target already read either
# spelling (v3.10.488), but the reminder read only
# "reminder" — a plan written Reminder / ｒｅｍｉｎｄｅｒ /
# remind / notify / 提醒 with the switch off healed to the
# missing-key default (on), so turning reminders off in a
# hand-edited backup or another app's export silently
# turned them back on.  Canonical spelling wins, then the
# aliases in order; within one spelling an explicit off
# wins over a look-alike twin.  Mobile planReminderValue
# mirrors this.
# v3.10.527: the switch under the other words for it is
# the same switch — reminders / notification(s) /
# daily_reminder / reminder_enabled / 提醒開關 / 每日提醒
# with the switch off used to heal to the missing-key
# default (on), exactly like the v3.10.502 spellings did.
# Keys compare folded (case, full-width, spaces, "_" and
# "-" dropped), so dailyReminder is daily_reminder.
_REMINDER_KEYS = ("reminder", "remind", "notify", "提醒",
                  "reminders", "notification",
                  "notifications", "dailyreminder",
                  "remindersenabled", "reminderenabled",
                  "提醒開關", "每日提醒")


def _is_reminder_key(key) -> str | None:
    """The canonical reminder key ``key`` spells, or None."""
    if type(key) is not str:
        return None
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in key.strip()
        if ch not in "\u200b\u200c\u200d\ufeff")
    text = "".join(ch for ch in text.lower()
                   if ch not in " _-\t")
    return text if text in _REMINDER_KEYS else None


# v3.10.527: a switch value written the way it reads is
# the same switch — "開啟" / "enabled" / "✓" used to heal
# OFF through _clean_bool (only true/1/yes/y/on counted),
# so a hand-edited backup or another app's export that
# plainly said reminders are on turned them off.  The
# off words stay off; junk still heals off, like every
# explicit non-true boolean.
_REMINDER_ON_WORDS = frozenset(
    ("開啟", "開", "啟用", "是", "✓", "✔", "☑",
     "enabled", "enable"))
_REMINDER_OFF_WORDS = frozenset(
    ("關閉", "關", "停用", "否", "✗", "✘", "☒",
     "disabled", "disable"))


def _reminder_switch_value(value) -> bool:
    """One reminder switch value, read the way it reads."""
    if isinstance(value, str):
        text = "".join(
            chr(ord(ch) - 0xFEE0)
            if "\uff01" <= ch <= "\uff5e" else ch
            for ch in value
            if ch not in "\u200b\u200c\u200d\ufeff")
        text = text.strip().lower()
        if text in _REMINDER_ON_WORDS:
            return True
        if text in _REMINDER_OFF_WORDS:
            return False
    return _clean_bool(value)


def _plan_reminder(raw: dict) -> bool:
    """The plan's reminder switch, any spelling (default on)."""
    found: dict[str, bool] = {}
    for key, value in raw.items():
        canon = _is_reminder_key(key)
        if canon is None:
            continue
        on = _reminder_switch_value(value)
        # An explicit off under a look-alike twin of the
        # same spelling stays off.
        found[canon] = found.get(canon, True) and on
    for canon in _REMINDER_KEYS:
        if canon in found:
            return found[canon]
    return True


def clean_reminded_day(value) -> str:
    """The last-reminded day as ISO, or "" when junk.

    v3.10.502: the once-a-day stamp compared exact strings,
    so the same day written compact (20261231), with a
    time, in full-width digits, or as a number never
    matched today and the reminder fired again the same
    day after a restore/hand edit.  Look-alike day
    spellings are the same day (v3.10.489).  Mobile
    cleanRemindedDay mirrors this.
    """
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        value = str(value)
    if isinstance(value, str):
        text = "".join(
            chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
            else ch for ch in value
            if ch not in "\u200b\u200c\u200d\ufeff")
        value = _fold_nd_digits(text.strip())
    parsed = _parse_day(value)
    return parsed.isoformat() if parsed else ""


# Reminder codes that toast/notify once a day; the rest
# (past / today_done / plan_done / start_new / rest) only
# show on the plan card (v3.10.440).
PLAN_REMINDER_TOAST_CODES = ("streak_risk", "behind",
                             "due_today")


def plan_reminder_due(plan, code, reminded, today) -> bool:
    """Whether today's once-a-day reminder should fire now.

    ``today`` is a date or ISO day.  A look-alike stamp of
    today means it already fired today.
    """
    if not isinstance(plan, dict):
        return False
    if not _plan_reminder(plan):
        return False
    if code not in PLAN_REMINDER_TOAST_CODES:
        return False
    today_day = _parse_day(today) or date.today()
    stamp = clean_reminded_day(reminded)
    if not stamp:
        return True
    stamp_day = date.fromisoformat(stamp)
    # v3.10.527: a stamp of tomorrow means the clock went
    # back (or a timezone crossing repeated the day) after
    # today's reminder already fired — firing again breaks
    # once-a-day.  A stamp further out is junk, not a
    # promise: fire and let the caller restamp today.
    return not (today_day <= stamp_day
                <= today_day + timedelta(days=1))


def clean_study_plan(raw) -> dict | None:
    """Normalize a stored study plan; ``None`` when there is none.

    A plan is active when it carries a target date or explicit
    daily quotas.  Junk dates heal to "" (quota-only plan), junk
    numbers to the defaults, everything is clamped.
    """
    if not isinstance(raw, dict):
        return None
    parsed_target = _plan_target(raw)
    target = parsed_target.isoformat() if parsed_target else ""
    has_quota = bool(
        _plan_entries(raw, _PLAN_NEW_KEYS)
        or _plan_entries(raw, _PLAN_REVIEW_KEYS))
    if not target and not has_quota:
        return None
    return {
        "target_date": target,
        "daily_new": _plan_int(
            _plan_field(raw, _PLAN_NEW_KEYS),
            PLAN_DEFAULT_NEW, PLAN_MAX_NEW),
        "daily_review": _plan_int(
            _plan_field(raw, _PLAN_REVIEW_KEYS),
            PLAN_DEFAULT_REVIEW, PLAN_MAX_REVIEW),
        # v3.10.469: a stored "false"/"off" reminder is off,
        # like every other boolean setting (_clean_bool);
        # bool("false") turned the reminder back on.  Missing
        # still defaults on, explicit 0/null/"" stays off.
        # v3.10.502: any spelling of the switch counts.
        "reminder": _plan_reminder(raw),
    }


def _ceil_div(total: int, per: int) -> int:
    return -(-max(0, total) // per) if per > 0 else 0


def _review_finish_offset(buckets: list[tuple[int, int]],
                          per_day: int) -> int:
    """Last day offset on which review work happens, simulating
    day by day: a review cannot be done before its due date,
    each day clears at most ``per_day`` of the arrived backlog,
    and an uncleared backlog carries into the following days
    (idle days with no backlog are jumped, not iterated, so a
    due date years out stays O(buckets)).  ``buckets`` is
    sorted ``(day_offset >= 0, count)``; -1 when no work."""
    day = 0
    backlog = 0
    last = -1
    for offset, count in buckets:
        if offset > day:
            if backlog:
                clear_days = _ceil_div(backlog, per_day)
                if day + clear_days <= offset:
                    last = day + clear_days - 1
                    backlog = 0
                else:
                    backlog -= (offset - day) * per_day
            day = offset
        backlog += count
    if backlog:
        last = day + _ceil_div(backlog, per_day) - 1
    return last


def study_plan_forecast(cards: list[Card], stats: dict[str, dict],
                        daily: dict[str, dict] | None = None,
                        plan=None,
                        today: date | None = None) -> dict:
    """Today's plan card + forecast for the dashboard.

    ``status``: none | done | past | ahead | on_track | behind.
    ``forecast`` buckets the existing SM-2 due dates per day
    (overdue counts as today) and adds the planned new cards plus
    their first SM-2 returns (+1 / +7 days) so the load curve is
    honest about tomorrow, not just today.  Duplicate card ids
    count once; junk records/dates heal like everywhere else.
    """
    today = _clean_today(today)
    daily = daily or {}
    stats = _as_stats(stats)
    cleaned = clean_study_plan(plan)
    unique = {c.id: c for c in _only_cards(cards)}
    unseen = learning = mastered = 0
    due_today = overdue = 0
    due_buckets: dict[date, int] = {}
    # Target-relative due counts tallied in the main loop
    # (v3.8.5: a 20,000-entry date list plus two extra sum
    # sweeps over it, for two numbers).
    target_day = None
    if cleaned is not None and cleaned["target_date"]:
        target_day = date.fromisoformat(cleaned["target_date"])
    due_before_target = 0
    beyond_target = 0
    suspended = 0
    for cid in unique:
        rec = _as_rec(stats.get(cid))
        if _is_suspended(rec):
            suspended += 1
            continue
        right, wrong, reps = _record_counts(rec)
        if right + wrong == 0:
            unseen += 1
            continue
        # The shared mastery definition, from counters read.
        if _mastery_level_from_counts(
                right, wrong, reps) >= 3:
            mastered += 1
        else:
            learning += 1
        due_day = _parse_day(rec.get("due")) or today
        # junk/missing due reads as due now
        if target_day is not None:
            if due_day <= target_day:
                due_before_target += 1
            else:
                beyond_target += 1
        if due_day <= today:
            due_today += 1
            if due_day < today:
                overdue += 1
            due_buckets[today] = due_buckets.get(today, 0) + 1
        else:
            due_buckets[due_day] = due_buckets.get(due_day, 0) + 1
    total = len(unique) - suspended
    streak = study_streak_days(daily, today)
    today_done = _daily_entry(daily, today.isoformat())["reviewed"]
    base = {
        "active": cleaned is not None,
        "plan": cleaned,
        "target_date": cleaned["target_date"] if cleaned else "",
        "days_left": None, "study_days": None,
        "total": total, "unseen": unseen, "learning": learning,
        "mastered": mastered, "due_today": due_today,
        "overdue": overdue, "due_before_target": due_today,
        "beyond_target": 0,
        "daily_new": cleaned["daily_new"] if cleaned else 0,
        "daily_review": cleaned["daily_review"] if cleaned else 0,
        "required_new": 0, "required_review": 0,
        "new_quota": 0, "review_quota": 0,
        "today_target": 0, "today_done": today_done,
        "today_remaining": 0, "today_ratio": 0.0,
        "today_percent": 0,
        "projected_finish": "", "slack_days": None,
        "status": "none", "forecast": [],
        "streak": streak,
    }
    if cleaned is None:
        base["reminder"] = _study_reminder(base)
        return base
    target = target_day
    if target is not None:
        base["days_left"] = (target - today).days
        base["study_days"] = max(0, (target - today).days + 1) \
            if target >= today else 0
        base["due_before_target"] = due_before_target
        base["beyond_target"] = beyond_target
    study_days = base["study_days"]
    if study_days:
        required_new = _ceil_div(unseen, study_days)
        required_review = _ceil_div(base["due_before_target"],
                                    study_days)
    elif target is not None:  # target already passed
        required_new, required_review = unseen, due_today
    else:  # quota-only plan: the budget is the requirement
        required_new = min(unseen, cleaned["daily_new"])
        required_review = min(due_today, cleaned["daily_review"])
    base["required_new"] = required_new
    base["required_review"] = required_review
    # Today's quota never asks for less than finishing on time
    # needs, and never more than actually exists today.  An
    # explicit zero budget is a cap/disable, though: required
    # pace must not resurrect work the user switched off
    # (status stays behind, required_* stays informational).
    base["new_quota"] = 0 if cleaned["daily_new"] <= 0 else min(
        unseen, max(cleaned["daily_new"], required_new))
    base["review_quota"] = 0 \
        if cleaned["daily_review"] <= 0 else min(
            due_today,
            max(cleaned["daily_review"], required_review))
    base["today_target"] = base["new_quota"] + base["review_quota"]
    base["today_remaining"] = max(
        0, base["today_target"] - today_done)
    if base["today_target"]:
        base["today_ratio"] = min(
            1.0, today_done / base["today_target"])
        # Half-up like mobile Math.round (v3.10.384): Python
        # round() is banker's, so 112.5% read 112 on desktop
        # and 113 on the phone for the same plan.
        base["today_percent"] = _round_half_up(
            100 * today_done / base["today_target"])
    else:
        base["today_ratio"] = 1.0
        base["today_percent"] = 100
    # Projected finish at the user's own pace (not the required
    # pace), simulated day by day (v3.7.7): new cards are taken
    # in at daily_new per day from today, and existing reviews
    # are cleared at daily_review per day but never before
    # their due date — a backlog carries over, an idle stretch
    # before the next due date pushes the finish out.  The old
    # ceil(total / quota) arithmetic claimed reviews due next
    # month could all be cleared this week.  Review scope is
    # unchanged: due on/before the target, or due today for a
    # quota-only plan; SM-2 returns of cards not yet learned do
    # not extend the finish (the plan finishes when everything
    # is learned and in-scope reviews are cleared).  A zero
    # budget with work left never finishes.
    review_load = base["due_before_target"] \
        if target is not None else due_today
    never = bool((unseen and cleaned["daily_new"] <= 0)
                 or (review_load and cleaned["daily_review"] <= 0))
    finish = None
    if not never:
        last_offset = -1
        if unseen:
            last_offset = max(last_offset, _ceil_div(
                unseen, cleaned["daily_new"]) - 1)
        if review_load:
            horizon_day = target if target is not None else today
            buckets = sorted(
                ((day - today).days, count)
                for day, count in due_buckets.items()
                if day <= horizon_day)
            last_offset = max(last_offset, _review_finish_offset(
                buckets, cleaned["daily_review"]))
        finish = _shift_day(today, max(0, last_offset))
        base["projected_finish"] = finish.isoformat()
    # "Done" means nothing left to learn and nothing coming due
    # within the plan horizon.  All-learned-but-not-yet-due is
    # NOT done when a review falls before the target (or there
    # is no target): the plan is resting, not finished
    # (v3.7.2 QA).  Reviews due only after the target do finish
    # the plan, as before.
    if unseen == 0 and due_today == 0 and (
            total == 0
            or (target is not None and target >= today
                and base["due_before_target"] == 0)):
        base["status"] = "done"
    elif target is not None and target < today:
        base["status"] = "past"
    elif target is None:
        base["status"] = "on_track"
    elif never or (finish is not None and finish > target):
        base["status"] = "behind"
    else:
        slack = (target - finish).days if finish else 0
        base["slack_days"] = slack
        base["status"] = "ahead" if slack >= max(
            3, (study_days or 0) // 5) else "on_track"
    if target is not None and finish is not None \
            and base["slack_days"] is None:
        base["slack_days"] = (target - finish).days
    # Per-day load forecast (capped horizon; counts stay exact in
    # the summary fields above even when the list is trimmed).
    horizon = min(PLAN_FORECAST_DAYS,
                  study_days if study_days else 14)
    planned_per_day = 0 if cleaned["daily_new"] <= 0 else max(
        cleaned["daily_new"], required_new)
    remaining_new = unseen
    new_by_day: list[int] = []
    for _ in range(horizon):
        take = min(remaining_new, planned_per_day)
        new_by_day.append(take)
        remaining_new -= take
    forecast = []
    for offset in range(horizon):
        day = _shift_day(today, offset)
        existing = due_buckets.get(day, 0)
        returns = 0
        if offset >= 1:
            returns += new_by_day[offset - 1]      # SM-2 +1 day
        if offset >= 7:
            returns += new_by_day[offset - 7]      # then +6 more
        review_load_day = existing + returns
        forecast.append({
            "date": day.isoformat(), "due": existing,
            "new": new_by_day[offset],
            "review_load": review_load_day,
            "total": new_by_day[offset] + review_load_day,
        })
    base["forecast"] = forecast
    base["reminder"] = _study_reminder(base)
    return base


def _study_reminder(info: dict) -> dict:
    """Local reminder copy selector (no push permission involved).

    UIs translate ``code``; the numbers ride along so the sentence
    can be specific ("streak of 6 at risk, 12 cards left today").
    """
    code = "rest"
    if info.get("active"):
        if info["status"] == "done":
            code = "plan_done"
        elif info["today_target"] and \
                info["today_done"] >= info["today_target"]:
            code = "today_done"
        elif info["streak"] > 0 and info["today_done"] == 0:
            code = "streak_risk"
        elif info["status"] == "past":
            # v3.10.440: a passed target date used to reuse the
            # behind copy with negative days ("-3 days left")
            # and toast daily; it gets its own gentle line and
            # is not in the toast list.
            code = "past"
        elif info["status"] == "behind" \
                and info["today_remaining"] > 0:
            # Zero remaining (quotas switched off) must not
            # read "0 cards left in today's plan" or nag.
            code = "behind"
        elif info["due_today"] and info["daily_review"] > 0:
            code = "due_today"
        elif info["unseen"] and info["daily_new"] > 0:
            code = "start_new"
    elif info["streak"] > 0 and info["today_done"] == 0:
        code = "streak_risk"
    elif info["due_today"]:
        code = "due_today"
    return {"code": code, "streak": info["streak"],
            "remaining": info["today_remaining"],
            "due_today": info["due_today"],
            "days_left": info["days_left"]}


# --- share packs -----------------------------------------------------------

SHARE_KIND = "cardmark-share"
SHARE_VERSION = 1
SHARE_MAX_CARDS = 10000
SHARE_MAX_FIELD = 100000
SHARE_CODE_PREFIX = "CM1."
SHARE_CODE_MAX_CHARS = 200000
SHARE_IMAGE_NOTE = (
    "Image files are not embedded in this pack; card text keeps "
    "its Markdown image references (listed under \"images\"), so "
    "photo cards show a placeholder until the image files are "
    "placed next to the deck. / 圖片檔案未內嵌於分享包；卡片文字"
    "保留 Markdown 圖片引用（見 images 清單），照片卡在圖片檔案"
    "放到牌組旁邊之前會顯示預留位置。")


# v3.10.542: the share pack written the way it reads is
# the same pack.  Only the exact kind/share_version keys
# and value, a list-of-dicts images field, and the exact
# cloze spelling were read, so a hand-edited pack (or
# another app's export) carrying 類型: 分享包 / 版本: v1,
# images as one note or a map, an image under src / 圖片
# on the 答案 side, or 填空: 開啟 was rejected as not a
# pack / damaged, lost its image notes, or un-clozed the
# card beside the words that plainly say otherwise; the
# maker and the share message likewise read a deck
# object / {key: card} map / bare card and a lines or
# {text: ...} name as an empty pack called "CardMark
# deck", and a code re-encoded as standard base64 (+/ and
# padding) or copied as CM1：… reported damaged.  Any
# spelling counts now, phone and desktop; junk still
# counts as junk and a good canonical pack still wins.
# Mobile shareOn / shareImagesList mirror this.
_SHARE_ON_WORDS = frozenset((
    "enabled", "enable", "開啟", "開", "啟用", "是",
    "✓", "✔", "☑", "填空", "cloze"))


def _share_on(value) -> bool:
    return _clean_bool(value) or (
        isinstance(value, str)
        and _backup_fold(value) in _SHARE_ON_WORDS)


def _share_cloze(card) -> bool:
    if not isinstance(card, dict):
        return _share_on(getattr(card, "cloze", False))
    for key, value in card.items():
        if type(key) is str and _backup_fold(key) in (
                "cloze", "iscloze", "clozecard", "填空",
                "填空卡") and _share_on(value):
            return True
    return False


_SHARE_IMAGE_REF_KEYS = (
    "reference", "src", "url", "path", "file",
    "圖片", "路徑", "檔案", "連結")
_SHARE_IMAGE_SIDES = {
    "question": "question", "q": "question",
    "front": "question", "題目": "question",
    "問題": "question", "正面": "question",
    "answer": "answer", "a": "answer",
    "back": "answer", "答案": "answer",
    "背面": "answer",
    # v3.10.556: 答案面 / 題目面 / 提示面 and the hint
    # side itself are the sides they plainly name.
    "題目面": "question", "問題面": "question",
    "正面面": "question", "答案面": "answer",
    "背面面": "answer", "hint": "hint",
    "提示": "hint", "提示面": "hint"}


def _share_images_list(value) -> list:
    """Stored image notes as a list, any shape."""
    if isinstance(value, (list, tuple)):
        return list(value)
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, dict):
        _found, ref = _backup_field(
            value, _SHARE_IMAGE_REF_KEYS,
            lambda v: bool(_side_text(
                v, _SHARE_IMAGE_REF_KEYS).strip()))
        if _found:
            return [value]
        return [item for item in value.values()
                if isinstance(item, (dict, str))]
    return []


def _share_image_note_ref(entry):
    """(reference, card_index) of one image note, healed."""
    if isinstance(entry, str):
        entry = {"reference": entry}
    if not isinstance(entry, dict):
        return "", 0
    reference = _display_safe(_share_field_text(_side_text(
        _backup_field(entry, _SHARE_IMAGE_REF_KEYS)[1],
        _SHARE_IMAGE_REF_KEYS)))
    # v3.10.571: a web-copy separator or zero-width mark
    # inside a reference is not part of the file name.
    reference = "".join(
        ch for ch in reference
        if ch not in "\n\u200b\u200c\u200d\ufeff\u00ad"
    ).strip()
    return reference, _share_card_index(_backup_field(
        entry, ("card_index", "index", "編號"))[1])


def _share_image_note(index, side, alt, reference):
    """One image note at the pack caps (v3.10.600): alt one
    line / 500 chars, reference 2000 — make and the derived
    list used to ship both whole although the listed-note
    reader already capped them, so a pack this app made
    came back shortened with no word in the pack itself."""
    clean_alt = _single_line(_side_text(alt, ("alt",)))
    clean_ref = _display_safe(
        _share_field_text(reference)).strip()
    return ({
        "card_index": index, "side": side,
        "alt": clean_alt[:500],
        "reference": clean_ref[:2000],
    }, len(clean_alt) > 500 or len(clean_ref) > 2000)


def _share_image_count(pack) -> int:
    # v3.10.556: count only notes the importer keeps (a
    # usable reference) — junk entries inflated the
    # share message's image count.
    # v3.10.571: a note pointing at a card the pack does
    # not carry (or at an embedded data: photo, which
    # travels in the card text) is not a missing file,
    # and a pack with no usable notes still warns about
    # the photos its card text references, exactly as
    # parse derives them — the message used to stay
    # silent there and count ghosts elsewhere.
    raw_cards = _deck_cards(pack) \
        if isinstance(pack, dict) else None
    fields = []
    if raw_cards is not None:
        for entry in raw_cards:
            if len(fields) >= SHARE_MAX_CARDS:
                break
            if not isinstance(entry, dict):
                continue
            card = _share_card_fields(entry)
            if card["question"].strip() \
                    and card["answer"].strip():
                fields.append(card)
    _found, value = _backup_field(pack, ("images", "圖片"))
    count = 0
    if _found:
        for entry in _share_images_list(value):
            reference, index = _share_image_note_ref(entry)
            if reference and not reference.lower() \
                    .startswith("data:") and (
                    raw_cards is None
                    or 0 <= index < len(fields)):
                count += 1
                if count >= 2 * SHARE_MAX_CARDS:
                    return count
    if count or raw_cards is None:
        return count
    for card in fields:
        for side in ("question", "answer", "hint"):
            for _alt, reference in extract_images(card[side]):
                if not reference.lower().startswith("data:"):
                    count += 1
                    if count >= 2 * SHARE_MAX_CARDS:
                        return count
    return count


_SHARE_BREAK_RE = re.compile(
    r"\r\n?|[\v\f\x1c-\x1e\x85\u2028\u2029]")


def _share_field_text(value) -> str:
    """Card text as it may travel in a pack (v3.10.556).

    Web-copy line separators (NEL / LS / PS, VT / FF,
    FS / GS / RS) stayed raw in share fields although
    import/export/print read them as breaks, so the
    receiving end showed � or one glued line; desktop
    also skipped the display-safe pass the phone
    already did, so bidi/control marks rode along.
    Separators break lines, unsafe marks heal."""
    return _display_safe(
        _SHARE_BREAK_RE.sub("\n", _scalar_text(value)))


def _share_card_index(value) -> int:
    """Image note card index (v3.10.556): 第2張 is the
    second card (index 1), not card 0."""
    if isinstance(value, str):
        digits = "".join(
            str(unicodedata.digit(ch))
            if unicodedata.category(ch) == "Nd" else ch
            for ch in value).strip()
        match = re.fullmatch(r"第\s*([0-9]+)\s*張?", digits)
        if match:
            return max(0, int(match.group(1), 10) - 1)
    return _safe_int(value)


def _share_card_fields(card) -> dict:
    return _share_card_fields_checked(card)[0]


def _share_card_fields_checked(card) -> tuple[dict, bool]:
    """(fields, truncated): truncated when a field/tag list had
    to be cut to the pack limits, so make/parse can report it
    instead of silently shipping a shortened card (v3.7.7)."""
    if isinstance(card, dict):
        # v3.10.506: Question/Answer/Tags/Cloze spellings are
        # the same card (backup v3.10.505 rule) — they used to
        # drop as "no usable cards".  A blank canonical side
        # falls through to a usable twin, like backups.
        question = _card_question(card)
        answer = _card_answer(card)
        # v3.10.520: tag/標籤/labels, one string or a map
        # are the same tags (see _card_tags).
        tags = _card_tags(card, 33)
        hint = _card_hint(card)
        cloze = _share_cloze(card)
    else:
        question = getattr(card, "question", "")
        answer = getattr(card, "answer", "")
        tags = _tag_list(getattr(card, "tags", []), 33)
        hint = getattr(card, "hint", "") or ""
        cloze = _share_cloze(card)
    # Scalar guard: a deeply nested / container field heals to
    # empty instead of RecursionError in str() (v3.7.2 QA).
    question = _share_field_text(question)
    answer = _share_field_text(answer)
    hint = _share_field_text(_hint_text(hint))
    clean_tags = []
    seen_tags: set[str] = set()
    truncated = False
    for tag in tags if isinstance(tags, (list, tuple)) else []:
        tag = _clean_tag_name(tag)
        # Set dedupe + stop past the cap (v3.8.5: ``not in
        # clean_tags`` was O(tags^2) on a many-tag card, and
        # tags past the 32 kept cannot change the output —
        # truncated is already true once a 33rd unique tag
        # or an over-long kept tag is seen).
        if tag and tag not in seen_tags:
            seen_tags.add(tag)
            truncated = truncated or len(tag) > 64
            clean_tags.append(tag[:64])
            if len(clean_tags) > 32:
                truncated = True
                break
    truncated = truncated or len(clean_tags) > 32 or max(
        len(question), len(answer), len(hint)) > SHARE_MAX_FIELD
    return {
        "question": question[:SHARE_MAX_FIELD],
        "answer": answer[:SHARE_MAX_FIELD],
        "tags": clean_tags[:32],
        "hint": hint[:SHARE_MAX_FIELD],
        "cloze": cloze,
    }, truncated


def make_share_pack(cards, name: str = "",
                    exported_at: str | None = None) -> dict:
    """A deck as one portable ``.cardmark.json`` share pack.

    Cards keep question/answer/tags/hint/cloze in deck order.
    Make and parse apply the SAME usability rule (v3.7.7): a
    card needs both a question and an answer — blank and
    single-sided cards drop out here, exactly as parse would
    drop them, so ``card_count`` never promises cards the
    importer then discards.  Anything cut by the pack limits
    (card cap, field/tag truncation) is reported, not silent:
    ``truncated`` plus ``dropped_cards`` / ``truncated_cards``
    counts ride in the pack and survive parse/preview.  Every
    Markdown image reference in the card text is listed under
    ``images`` with the note above — the pack never pretends
    the photo files travelled with it.
    """
    # v3.10.542: a deck object / {key: card} map / bare
    # card makes the same pack (v3.10.541 print/export
    # rule), keeping the deck's own name when none given.
    if isinstance(cards, dict):
        if not _side_text(name, _DECK_NAME_KEYS).strip():
            name = _deck_name(cards)
        inner = _deck_cards(cards)
        cards = inner if inner is not None \
            else _deck_cards_list(cards)
    entries = []
    images = []
    dropped_cards = 0
    overflow_cards = 0
    truncated_cards = 0
    images_truncated = False
    for card in _as_cards(cards):
        if len(entries) >= SHARE_MAX_CARDS:
            # Past the cap only blank-vs-overflow still counts
            # (v3.8.5: full field/tag truncation healing ran
            # for every overflow card of a 20,000-card deck
            # although nothing of it is kept).
            if isinstance(card, dict):
                raw_q = _card_question(card)
                raw_a = _card_answer(card)
            else:
                raw_q = getattr(card, "question", "")
                raw_a = getattr(card, "answer", "")
            dropped_cards += 1
            if _scalar_text(raw_q).strip() \
                    and _scalar_text(raw_a).strip():
                overflow_cards += 1
            continue
        fields, truncated = _share_card_fields_checked(card)
        if not fields["question"].strip() \
                or not fields["answer"].strip():
            dropped_cards += 1
            continue
        if truncated:
            truncated_cards += 1
        index = len(entries)
        entries.append(fields)
        for side in ("question", "answer", "hint"):
            for alt, reference in extract_images(fields[side]):
                if reference.lower().startswith("data:"):
                    continue  # embedded, not a missing file
                # v3.10.600: the list caps like parse
                # (2 * SHARE_MAX_CARDS) and says so — make
                # shipped 30,000 notes with truncated
                # false and parse silently kept 20,000.
                if len(images) >= 2 * SHARE_MAX_CARDS:
                    images_truncated = True
                    continue
                note, cut = _share_image_note(
                    index, side, alt, reference)
                images_truncated = images_truncated or cut
                images.append(note)
    if exported_at is None:
        from datetime import datetime, timezone
        exported_at = datetime.now(timezone.utc).isoformat()
    # One display-safe line (v3.8.4): a name with newlines /
    # controls could inject fake instruction lines into the
    # share message built from this pack.
    raw_name = _single_line(
        _side_text(name, _DECK_NAME_KEYS))
    clean_name = raw_name[:120] or "CardMark deck"
    return {
        "app": "cardmark", "kind": SHARE_KIND,
        "share_version": SHARE_VERSION, "app_version": __version__,
        "name": clean_name,
        "exported_at": _scalar_text(exported_at),
        "card_count": len(entries), "cards": entries,
        "images": images, "image_note": SHARE_IMAGE_NOTE,
        "truncated": bool(overflow_cards or truncated_cards
                          or images_truncated
                          or len(raw_name) > 120),
        "dropped_cards": dropped_cards,
        "truncated_cards": truncated_cards,
    }


def parse_share_pack(data) -> dict:
    """Validate a share pack; raise ValueError with a reason.

    Returns {name, cards: [Card], images, card_count,
    exported_at, app_version, truncated, dropped_cards,
    truncated_cards}.  The usability rule matches
    make_share_pack (both sides required); cards cut by the
    cap or shortened by field limits are counted in the
    report fields instead of vanishing silently, and a
    ``truncated`` flag written by the maker is preserved.
    Junk fails the same clean way backups do, so UIs only
    handle ValueError (v3.7.7).
    """
    if isinstance(data, (str, bytes)):
        if isinstance(data, str):
            data = strip_bom(data)
        try:
            data = _loads_json_healed(data)
        except (ValueError, RecursionError, TypeError) as exc:
            raise ValueError(_bilingual(
                f"not a CardMark share pack (bad JSON: {exc})",
                "這不是 CardMark 分享包，檔案內容無法解析"))
    if not isinstance(data, dict):
        raise ValueError(_bilingual(
            "not a CardMark share pack file",
            "這不是 CardMark 分享包檔案，請確認選對檔案"))
    # v3.10.506: top-level fields under look-alike keys
    # (Cards, Name, shareVersion, full-width spellings) are
    # the same fields — Cards was rejected as damaged, Name
    # silently became "CardMark deck", a newer
    # shareVersion: 2 read as version 0 and was accepted,
    # and a full-width kind was rejected as not a pack.
    # The canonical spelling wins over a look-alike twin.
    data = dict(data)
    for canon in ("kind", "share_version", "app_version",
                  "exported_at", "name", "cards", "images",
                  "image_note", "truncated", "dropped_cards",
                  "truncated_cards", "card_count",
                  "original_card_count", "app"):
        if canon not in data:
            found, value = _backup_field(data, (canon,))
            if found:
                data[canon] = value
    # v3.10.542: 類型 / type and 版本 / version are the
    # same fields, and a junk canonical kind/version no
    # longer blocks a good twin beside it.
    _kind_ok = lambda v: _backup_fold(v) in (  # noqa: E731
        _backup_fold(SHARE_KIND), "share", "分享包",
        "cardmark分享包")
    if not _kind_ok(data.get("kind")):
        _found, _value = _backup_field(
            data, ("kind", "type", "類型", "種類"), _kind_ok)
        if _found:
            data["kind"] = _value
    if not _kind_ok(data.get("kind")):
        raise ValueError(_bilingual(
            "not a CardMark share pack file",
            "這不是 CardMark 分享包檔案，請確認選對檔案"))
    # One version reading, phone and desktop: a whole number
    # from 1 up, plain or full-width digits ("１" = "1" = 1);
    # True / -5 / absent used to pass here while the phone
    # called the same pack damaged, and "1_0" read as a
    # newer version here and damaged there.
    def _share_version_of(value):
        if isinstance(value, bool):
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, float) and value.is_integer():
            return int(value)
        if isinstance(value, str):
            digits = "".join(
                str(unicodedata.digit(ch))
                if unicodedata.category(ch) == "Nd" else ch
                for ch in value
                if ch not in "\u200b\u200c\u200d\ufeff").strip()
            # v3.10.542: "v1" / "1.0" / 第1版 read as 1.
            match = re.fullmatch(
                r"(?:[vV]|第)?([+-]?[0-9]+)(?:\.0+)?版?",
                digits)
            if match:
                return int(match.group(1), 10)
        return None

    version = _share_version_of(data.get("share_version"))
    if version is None:
        _found, _value = _backup_field(
            data, ("share_version", "version", "版本"),
            lambda v: _share_version_of(v) is not None)
        if _found:
            version = _share_version_of(_value)
    if version is None or version < 1:
        raise ValueError(_bilingual(
            "share pack is damaged (bad version)",
            "分享包已損壞，請重新取得一份完整的分享包"))
    if version > SHARE_VERSION:
        raise ValueError(_bilingual(
            "share pack was made by a newer CardMark version",
            "這個分享包是較新版 CardMark 做的，請先更新 App"))
    # v3.10.538: 卡片 / items and a map or bare-card
    # shape are the same cards (see _deck_cards).
    raw_cards = _deck_cards(data)
    if raw_cards is None:
        raise ValueError(_bilingual(
            "share pack cards are damaged",
            "分享包裡的卡片已損壞，請重新取得一份"))
    cards: list[Card] = []
    dropped_cards = 0
    overflow_cards = 0
    truncated_cards = 0
    for entry in raw_cards:
        if not isinstance(entry, dict):
            dropped_cards += 1
            continue
        if len(cards) >= SHARE_MAX_CARDS:
            dropped_cards += 1
            if _card_question(entry).strip() \
                    and _card_answer(entry).strip():
                overflow_cards += 1
            continue
        fields, truncated = _share_card_fields_checked(entry)
        if not fields["question"].strip() \
                or not fields["answer"].strip():
            dropped_cards += 1
            continue
        if truncated:
            truncated_cards += 1
        cards.append(Card(fields["question"], fields["answer"],
                          tags=fields["tags"], hint=fields["hint"],
                          cloze=fields["cloze"]))
    if not cards:
        raise ValueError(_bilingual(
            "share pack contains no usable cards",
            "分享包裡沒有可用的卡片"))
    images = []
    images_truncated = False
    # v3.10.542: one note, a {key: note} map or a bare
    # reference string are the same images; a junk
    # canonical field falls through to a 圖片 twin.
    _found, raw_images = _backup_field(
        data, ("images", "圖片"),
        lambda v: bool(_share_images_list(v)))
    for entry in _share_images_list(raw_images) \
            if _found else []:
        # v3.10.506: Reference/Side/Alt/CardIndex spellings
        # are the same image note; v3.10.542 adds src /
        # 圖片, the 答案 side and lines/{text} alt text.
        # v3.10.571: a note for a card the pack does not
        # carry, or for an embedded data: photo, is not
        # a missing file — it inflated the preview count
        # and warned about a placeholder that never
        # appears; with no usable notes left, the photos
        # in the card text are derived below as before.
        # Alt text is one display-safe line, capped.
        reference, index = _share_image_note_ref(entry)
        if reference and not reference.lower() \
                .startswith("data:") \
                and 0 <= index < len(cards):
            if len(images) >= 2 * SHARE_MAX_CARDS:
                images_truncated = True
                break
            alt = _single_line(_side_text(_backup_field(
                entry, ("alt", "說明", "替代文字"))[1],
                ("alt", "說明", "替代文字"))) \
                if isinstance(entry, dict) else ""
            images_truncated = images_truncated \
                or len(reference) > 2000 or len(alt) > 500
            _side = _backup_fold(_backup_field(
                entry, ("side", "面", "位置"))[1]) \
                if isinstance(entry, dict) else ""
            images.append({
                "card_index": index,
                "side": _SHARE_IMAGE_SIDES.get(
                    _side, "question"),
                "alt": alt[:500],
                "reference": reference[:2000],
            })
    if not images:  # older/hand-made packs: derive from card text
        # v3.10.585: derived notes cap like listed ones
        # (2 * SHARE_MAX_CARDS, as the phone already did)
        # and say so — a pack whose card text referenced
        # 24,000 photos previewed all 24,000 with no
        # truncated flag, past every other share cap.
        for index, card in enumerate(cards):
            if images_truncated:
                break
            for side, text in (("question", card.question),
                               ("answer", card.answer),
                               ("hint", card.hint)):
                for alt, reference in extract_images(text):
                    if reference.lower().startswith("data:"):
                        continue
                    if len(images) >= 2 * SHARE_MAX_CARDS:
                        images_truncated = True
                        break
                    # v3.10.600: derived notes cap alt /
                    # reference like listed ones and say
                    # so (a 5,000-char alt previewed whole
                    # with truncated false).
                    note, cut = _share_image_note(
                        index, side, alt, reference)
                    images_truncated = \
                        images_truncated or cut
                    images.append(note)
                if images_truncated:
                    break
    raw_name = _deck_name(data)
    return {
        "name": (raw_name or "CardMark deck")[:120],
        "cards": cards, "images": images,
        "card_count": len(cards),
        # v3.10.4: backup metadata cleans like card text;
        # v3.10.542: lines/{text: ...} metadata too.
        # v3.10.571: metadata is one line — a newline in
        # exported_at broke the preview sheet's rows.
        # v3.10.600: metadata caps like every other pack
        # field — a 100,000-char exported_at / app_version
        # / image_note rode into the preview whole.
        "exported_at": _single_line(_side_text(
            data.get("exported_at"), ("exported_at",)))[:120],
        "app_version": _single_line(_side_text(
            data.get("app_version"), ("app_version",)))[:120],
        "image_note": (_side_text(
            data.get("image_note"), ("image_note",))
            or SHARE_IMAGE_NOTE)[:2000],
        "truncated": bool(overflow_cards or truncated_cards
                          or images_truncated
                          or len(raw_name) > 120
                          or _safe_int(data.get(
                              "truncated_cards")) > 0
                          or _share_on(data.get("truncated"))),
        "dropped_cards": dropped_cards
        + max(0, _safe_int(data.get("dropped_cards", 0))),
        "truncated_cards": truncated_cards
        + max(0, _safe_int(data.get("truncated_cards", 0))),
    }


def import_preview_sample(text, limit: int = 80) -> str:
    """One preview sample as a person reads it (v3.10.539).

    A photo-only question used to preview as its raw
    ``![photo](data:...)`` syntax — the confirm sheet showed
    markup and base64 instead of saying there is a photo —
    and a multi-line side broke the one-row-per-card sample
    list.  Plain speech text, one line, clipped; a side that
    is only a photo/cover says so in plain words."""
    raw = _scalar_text(text)
    plain = speech_text(raw)
    if not plain:
        if extract_images(raw) or "{{occ:" in raw:
            plain = "（照片）"
        else:
            plain = _single_line(raw)
    cap = _clean_count(limit, 80, 0)
    return plain[:cap] + ("…" if len(plain) > cap else "")


def share_pack_preview(data) -> dict:
    """What the import-confirm sheet shows before anything lands."""
    parsed = parse_share_pack(data)
    tags = sorted({tag for card in parsed["cards"]
                   for tag in card.tags})
    samples = [import_preview_sample(card.question)
               for card in parsed["cards"][:3]]
    return {"name": parsed["name"],
            "card_count": parsed["card_count"],
            "image_count": len(parsed["images"]),
            "tags": tags[:12], "tag_count": len(tags),
            "samples": samples,
            "exported_at": parsed["exported_at"],
            "app_version": parsed["app_version"],
            "truncated": parsed["truncated"],
            "dropped_cards": parsed["dropped_cards"],
            "truncated_cards": parsed["truncated_cards"]}


def _dumps_healed(value, **kwargs) -> str:
    """json.dumps that heals corrupt values instead of crashing
    with RecursionError / huge-int ValueError."""
    try:
        return json.dumps(value, ensure_ascii=False, **kwargs)
    except (RecursionError, ValueError, TypeError):
        return json.dumps(_heal_json_value(value),
                          ensure_ascii=False, **kwargs)


def _share_pack_out(pack):
    """Pack as it may leave the device (v3.10.506): a Gemini
    key under any spelling never rides in a share pack /
    share code (backup v3.10.505 rule).  v3.10.556: the
    strip is deep — a key nested inside a card or image
    note rode along although the top level was clean."""
    if isinstance(pack, dict):
        return {k: _share_pack_out(v)
                for k, v in pack.items()
                if not _backup_secret_key(k)}
    if isinstance(pack, (list, tuple)):
        return [_share_pack_out(v) for v in pack]
    return pack


def share_pack_json(pack: dict) -> str:
    return _dumps_healed(_share_pack_out(pack), indent=2)


def encode_share_code(pack: dict) -> str:
    """``CM1.`` + base64url(UTF-8 json) — copyable pack text.

    Encode/decode are symmetric (v3.7.2 QA): a pack too large
    for a code is refused here with a clear error instead of
    producing a code decode_share_code would reject — big decks
    travel as the .cardmark.json file.
    """
    raw = _heal_surrogates(
        _dumps_healed(_share_pack_out(pack),
                      separators=(",", ":"))).encode("utf-8")
    # Plain base64url UTF-8 JSON (not zlib): mobile has no zlib,
    # and the code must mean the same thing on both ends.
    token = base64.urlsafe_b64encode(raw).decode("ascii") \
        .rstrip("=")
    if len(token) > SHARE_CODE_MAX_CHARS:
        raise ValueError(_bilingual(
            "share pack is too large for a share code; "
            "send the .cardmark.json file instead",
            "牌組太大，無法做成分享碼，請改傳 .cardmark.json 檔案"))
    return SHARE_CODE_PREFIX + token


def _share_token_fold(token: str) -> str:
    """Full-width token characters are the same token."""
    return "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in token)


_SHARE_TOKEN_CHARS = (
    r"A-Za-z0-9_\-\uff21-\uff3a\uff41-\uff5a"
    r"\uff10-\uff19\uff3f\uff0d"
    # v3.10.542: a code re-encoded as standard base64
    # (+/ and = padding, full-width spellings too) is
    # the same code.
    r"+/=\uff0b\uff0f\uff1d")
# v3.10.571: a chat app may split a copied code with
# zero-width marks / a soft hyphen instead of spaces;
# they are wrap marks, not part of the code.
_SHARE_WRAP = r"[\s\u200b-\u200d\ufeff\u00ad]"
_SHARE_PREFIX_RE = re.compile(
    r"[Cc\uff23\uff43][Mm\uff2d\uff4d][1\uff11]"
    + _SHARE_WRAP + r"*[.\uff0e\u3002:\uff1a\-]"
    + _SHARE_WRAP + r"*([" + _SHARE_TOKEN_CHARS
    + r"]+)")


def _try_share_token(token: str) -> dict:
    if len(token) > SHARE_CODE_MAX_CHARS:
        raise ValueError(_bilingual(
            "share code is too large",
            "分享碼太大了，請改用 .cardmark.json 檔案匯入"))
    token = token.rstrip("=")
    padded = token + "=" * (-len(token) % 4)
    try:
        payload = base64.urlsafe_b64decode(
            padded.encode("ascii"))
        if payload[:1] == b"{":
            raw = payload
        else:  # tolerate a zlib payload from a dev build
            raw = zlib.decompressobj().decompress(
                payload, SHARE_MAX_FIELD * 64)
        if len(raw) >= SHARE_MAX_FIELD * 64:
            raise ValueError(_bilingual(
                "share code is too large",
                "分享碼太大了，請改用 .cardmark.json 檔案匯入"))
        return parse_share_pack(
            raw.decode("utf-8", errors="strict") if raw else "")
    except UnicodeDecodeError:
        # A truncated / appended-to paste decodes to bytes
        # that are not UTF-8.  UnicodeDecodeError is a
        # ValueError subclass, so it used to slip past the
        # bilingual damaged-code message below and surface
        # raw English codec prose (v3.8.3).
        raise ValueError(_bilingual(
            "share code is damaged (not valid UTF-8)",
            "分享碼已損壞，請確認有完整複製"))
    except ValueError as exc:
        # Our own bilingual ValueErrors (too large, not a
        # share pack) pass through; library subclasses —
        # binascii.Error from a bad-length token is one —
        # get the bilingual damaged-code message instead of
        # leaking raw English (v3.8.3).
        raise exc if type(exc) is ValueError else ValueError(
            _bilingual(
                f"share code is damaged ({exc})",
                "分享碼已損壞，請確認有完整複製"))
    except Exception as exc:  # zlib damage
        raise ValueError(_bilingual(
            f"share code is damaged ({exc})",
            "分享碼已損壞，請確認有完整複製"))


def decode_share_code(text: str) -> dict:
    """Parse a share code pasted anywhere inside ``text``.

    Returns the same dict as :func:`parse_share_pack`.  Every
    ``CM1.`` candidate is tried in order, so a stray/fake code
    earlier in the paste does not hide the real one.  Size is
    capped before and after decompression so a hostile paste
    cannot balloon in memory.

    v3.10.506: a code copied through a chat app arrives
    wrapped across lines (or with the IME left in full-width
    mode: ＣＭ１．…, or lower-cased cm1.…); only the exact
    one-line ``CM1.`` spelling used to decode, the rest
    reported damaged / not found.  Look-alike prefixes and
    token characters are the same code, and a code split by
    whitespace is rejoined segment by segment — joins are
    tried shortest-first after the full join, so prose after
    an unwrapped code is never glued onto it, and a second
    code later in the paste is never swallowed.
    """
    text = _scalar_text(text) if not isinstance(text, str) \
        else text
    last_error: ValueError | None = None
    found = False
    for match in _SHARE_PREFIX_RE.finditer(text):
        found = True
        segments = [_share_token_fold(match.group(1))]
        pos = match.end()
        total = len(segments[0])
        while total <= SHARE_CODE_MAX_CHARS:
            cont = re.match(
                _SHARE_WRAP + r"+([" + _SHARE_TOKEN_CHARS
                + r"]+)", text[pos:])
            if not cont:
                break
            seg = _share_token_fold(cont.group(1))
            after = text[pos + cont.end():pos + cont.end() + 1]
            if seg.upper() == "CM1" and after in ".\uff0e\u3002:\uff1a-":
                break  # the next code, not a continuation
            segments.append(seg)
            total += len(seg)
            pos += cont.end()
        joins = ["".join(segments)]
        if len(segments) > 1:
            joined = ""
            for seg in segments[:-1]:
                joined += seg
                joins.append(joined)
        for token in joins:
            try:
                return _try_share_token(token)
            except ValueError as exc:
                last_error = exc
    if not found:
        raise ValueError(_bilingual(
            "no CardMark share code found in text",
            "找不到 CardMark 分享碼，請確認貼上的內容"))
    raise last_error or ValueError(_bilingual(
        "share code is damaged",
        "分享碼已損壞，請確認有完整複製"))

def share_text(pack: dict, language: str = "zh",
               include_code: bool = True) -> str:
    """Human share message: what it is + how to import it.

    The share code rides along only when it stays paste-friendly;
    big decks point at the ``.cardmark.json`` file instead.
    """
    pack = pack if isinstance(pack, dict) else {}
    # v3.10.506: Name/Cards/Images spellings are the same
    # pack in the share message too.
    _f = lambda name: _backup_field(pack, (name,))[1]  # noqa: E731
    # v3.10.542: 牌組名稱 / title, a lines/{text: ...}
    # name, 卡片 / a {key: card} map / one bare card and
    # one image note read the same in the message too.
    # v3.10.571: the message caps the name like parse.
    parsed_name = (_deck_name(pack) or "CardMark deck")[:120]
    raw_cards = _deck_cards(pack)
    # The actual card list outranks a hand-written card_count
    # (v3.8.4): a lying/negative count used to print "-5 cards"
    # or promise cards the pack does not carry.
    if raw_cards is not None:
        # v3.10.556: count only cards the importer keeps
        # (both sides, up to the cap) — blank/single-sided
        # entries promised cards that never land.
        count = min(SHARE_MAX_CARDS, sum(
            1 for entry in raw_cards
            if isinstance(entry, dict)
            and _card_question(entry).strip()
            and _card_answer(entry).strip()))
    else:
        count = max(0, _safe_int(_f("card_count")))
    image_count = _share_image_count(pack)
    code = ""
    if include_code:
        try:
            code = encode_share_code(pack)
        except ValueError:
            code = ""  # too large for a code: file instead
    if len(code) > 8000:
        code = ""
    # v3.10.619: the message counts what the importer
    # keeps, so it must also say what the importer will
    # drop or shorten in this very pack — a hand-made
    # pack with a blank card or an over-long card and no
    # truncated flag printed a clean message, then the
    # import preview reported the loss.  Actual loss
    # here plus the maker's recorded loss, exactly as
    # parse_share_pack reports it.
    actual_dropped = actual_shortened = kept = 0
    if raw_cards is not None:
        for entry in raw_cards:
            if not isinstance(entry, dict):
                actual_dropped += 1
                continue
            if kept >= SHARE_MAX_CARDS:
                actual_dropped += 1
                continue
            fields, was_truncated = \
                _share_card_fields_checked(entry)
            if not fields["question"].strip() \
                    or not fields["answer"].strip():
                actual_dropped += 1
                continue
            kept += 1
            if was_truncated:
                actual_shortened += 1
    dropped = actual_dropped + max(
        0, _safe_int(_f("dropped_cards")))
    shortened = actual_shortened + max(
        0, _safe_int(_f("truncated_cards")))
    truncated = _share_on(_f("truncated")) \
        or dropped > 0 or shortened > 0
    if _clean_language(language) == "en":
        lines = [
            f"📚 CardMark deck: {parsed_name} "
            f"({count} {'card' if count == 1 else 'cards'})",
            "Import: open CardMark, tap More (on desktop, "
            "the Share pack button), then Share pack → "
            "Import pack file and pick the .cardmark.json "
            "file"
            + (", or paste the share code below and tap "
               "Import from code." if code else "."),
        ]
        if image_count:
            lines.append(
                f"Note: {image_count} image "
                f"{'reference is' if image_count == 1 else 'references are'} "
                "listed in the pack; image files are not "
                "embedded.")
        if truncated:
            # v3.10.458: say which limit bit — "0 cards left
            # out" when only a long card was shortened reads
            # as a contradiction.
            if dropped and shortened:
                detail = (
                    f"{dropped} "
                    f"{'card' if dropped == 1 else 'cards'} "
                    f"left out, {shortened} shortened")
            elif dropped:
                detail = (
                    f"{dropped} "
                    f"{'card' if dropped == 1 else 'cards'} "
                    "left out")
            elif shortened:
                detail = (
                    f"{shortened} long "
                    f"{'card' if shortened == 1 else 'cards'} "
                    "shortened")
            else:
                detail = "some content was cut"
            lines.append(
                "Note: this pack was truncated at the share "
                f"limits ({detail}).")
    else:
        lines = [
            f"📚 CardMark 牌組：{parsed_name}（{count} 張卡）",
            "匯入方式：開啟 CardMark，點「更多」（桌面版點"
            "「分享包」按鈕）→「分享包」→「匯入分享包"
            "檔案」，選擇 .cardmark.json 檔案"
            + ("；或貼上下方的分享碼，再點「用分享碼匯入」。"
               if code else "。"),
        ]
        if image_count:
            lines.append(
                f"注意：分享包內列出 {image_count} 個圖片引用；"
                "圖片檔案本身未內嵌。")
        if truncated:
            if dropped and shortened:
                detail = (f"{dropped} 張卡未包含，"
                          f"{shortened} 張被截短")
            elif dropped:
                detail = f"{dropped} 張卡未包含"
            elif shortened:
                detail = f"{shortened} 張太長的卡被截短"
            else:
                detail = "部分內容被截短"
            lines.append(
                f"注意：此分享包已達上限截斷（{detail}）。")
    if code:
        # Label the code (v3.8.4): a bare CM1.… line gives a
        # screen-reader user no idea what the long token is or
        # where it starts; the label line also keeps the code
        # itself on its own copyable line.
        lines.append("Share code:" if _clean_language(language)
                     == "en" else "分享碼：")
        lines.append(code)
    return "\n".join(lines)


# --- typing sprint ---------------------------------------------------------

SPRINT_DEFAULT_SECONDS = 60
SPRINT_MIN_SECONDS = 15
SPRINT_MAX_SECONDS = 300


def clean_sprint_seconds(value) -> int:
    # v3.10.579: plain integer spelling (see
    # _plain_int_value) — "９０" / "90秒" is 90 on both
    # ends, "90abc" / "90.5" is junk on both.
    seconds = _plain_int_value(
        value, 9999,
        r"\s*(?:秒|seconds?|secs?|s)\s*$")
    if seconds is None:
        return SPRINT_DEFAULT_SECONDS
    return max(SPRINT_MIN_SECONDS,
               min(SPRINT_MAX_SECONDS, seconds))


def sprint_pool(cards: list[Card]) -> list[Card]:
    """Cards fair for a sprint: short typeable answers (the same
    fairness bar as Blocks), duplicates counted once."""
    return blocks_pool(cards)


class SprintGame:
    """Timed typing sprint (pure, clock-injected).

    See a question, type the answer, move on — correct pays
    100 + answer-length + combo bonus, near pays a quarter and
    keeps half the combo, wrong pays nothing and breaks it.
    Skipping is free but breaks the combo.  The pool reshuffles
    endlessly until the clock runs out; answers after time-up
    are rejected.  Pure game: no SM-2, no daily count.
    """

    def __init__(self, cards: list[Card], *,
                 seconds: int = SPRINT_DEFAULT_SECONDS,
                 rng: random.Random | None = None,
                 clock=None) -> None:
        self._rng = rng or random
        self.pool = sprint_pool(cards)
        self.seconds = clean_sprint_seconds(seconds)
        self._clock = clock or time.monotonic
        # v3.10.516: a junk/endless clock reading heals to 0
        # instead of crashing report() on int(inf).
        self._started = _safe_float(self._clock(), 0.0)
        self._finished_at: float | None = None
        self.score = 0
        self.correct = 0
        self.near = 0
        self.wrong = 0
        self.skipped = 0
        self.attempts = 0
        self.combo = 0
        self.best_combo = 0
        self.current: Card | None = None
        self._queue: list[Card] = []
        self._last_id: str | None = None
        self._spawn()

    @property
    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else _safe_float(self._clock(), self._started)
        return max(0.0, end - self._started)

    @property
    def remaining(self) -> float:
        return max(0.0, self.seconds - self.elapsed)

    @property
    def done(self) -> bool:
        if not self.pool:
            return True
        if self.remaining <= 0:
            if self._finished_at is None:
                self._finished_at = self._started + self.seconds
            return True
        return False

    @property
    def prompt(self) -> str:
        return self.current.question if self.current else ""

    def _spawn(self) -> None:
        if not self.pool:
            self.current = None
            return
        if not self._queue:
            self._queue = _game_queue(
                self.pool, self._rng, self._last_id)
        self.current = self._queue.pop()
        self._last_id = self.current.id

    def _event(self, result: str, card: Card | None,
               points: int = 0, *, reveal: bool = False) -> dict:
        # ``expected`` is revealed only once the card is settled
        # (correct / near / wrong / skipped — the feedback UIs
        # show); an empty attempt keeps the same card in play, so
        # its event carries "" instead of the answer (v3.7.8).
        return {"result": result, "card": card, "points": points,
                "score": self.score, "combo": self.combo,
                "best_combo": self.best_combo,
                "correct": self.correct, "near": self.near,
                "wrong": self.wrong, "skipped": self.skipped,
                "attempts": self.attempts,
                "remaining": round(self.remaining, 1),
                "done": self.done,
                "expected": speech_text(card.answer)
                if card and reveal else ""}

    def submit(self, typed: str) -> dict:
        if self.done or self.current is None:
            return self._event("done", None)
        card = self.current
        checked = check_typed_for_card(
            typed, card.answer,
            cloze=bool(getattr(card, "cloze", False)
                       or "[...]" in card.question))
        if checked["result"] == "empty":
            return self._event("empty", card)
        self.attempts += 1
        answer_len = len(normalize_typed_answer(card.answer)
                         .replace(" ", ""))
        if checked["result"] == "correct":
            points = 100 + min(50, answer_len * 2) \
                + min(self.combo, 20) * 5
            self.score += points
            self.correct += 1
            self.combo += 1
            self.best_combo = max(self.best_combo, self.combo)
            result = "correct"
        elif checked["result"] == "near":
            points = 25 + min(self.combo, 20) * 2
            self.score += points
            self.near += 1
            self.combo = self.combo // 2
            result = "near"
        else:
            points = 0
            self.wrong += 1
            self.combo = 0
            result = "wrong"
        self._spawn()
        return self._event(result, card, points, reveal=True)

    def skip(self) -> dict:
        if self.done or self.current is None:
            return self._event("done", None)
        card = self.current
        self.skipped += 1
        self.combo = 0
        self._spawn()
        return self._event("skipped", card, reveal=True)

    def report(self) -> dict:
        settled = self.correct + self.near + self.wrong
        return {
            "score": self.score, "correct": self.correct,
            "near": self.near, "wrong": self.wrong,
            "skipped": self.skipped, "attempts": self.attempts,
            "best_combo": self.best_combo,
            "accuracy": self.correct / settled if settled else 0.0,
            "seconds": self.seconds,
            "elapsed_seconds": round(self.elapsed, 1),
            "done": self.done, "pool": len(self.pool),
        }



# ---------------------------------------------------------------------------
# v3.7.2: deck covers + smart today recommendation.
#
# Covers are local cosmetics only: {deck_key: {"color": id,
# "icon": id}} in settings/state (additive — old settings/backups
# without "deck_covers" simply mean every deck uses its derived
# default cover).  A deck key is whatever the host uses (desktop:
# file path; mobile: deck id), mirroring folders.  Deck files,
# stats and share packs are untouched.
#
# Today's recommendation composes one session from the mistake
# book + due reviews + new cards under the study-plan quotas
# (sensible defaults without a plan), smart-shuffled: buckets
# interleave (mistake/due/due/new) and the order inside a bucket
# is a stable per-day hash shuffle, so the dashboard count, the
# one-tap session and a reopened app all agree for the day.
# ---------------------------------------------------------------------------

DECK_COVER_COLORS = (
    ("ink", "#1C1C1E"), ("coral", "#FF6B5E"), ("amber", "#F5A623"),
    ("mint", "#2FBF8F"), ("sky", "#3B82F6"), ("violet", "#8B5CF6"),
    ("rose", "#EC4899"), ("teal", "#14B8A6"),
)
DECK_COVER_ICONS = ("book", "star", "flame", "globe",
                    "target", "cards", "bulb", "moon")
DECK_COVER_MAX = 200
_COVER_HEX = dict(DECK_COVER_COLORS)
# v3.10.437: cover choices are icon/colour-only buttons, so
# their accessible names are the whole label a screen reader
# gets.  The stored ids ("ink", "book") are English code
# names; speak them in the UI language instead.
DECK_COVER_COLOR_LABELS = {
    "ink": ("墨黑", "Ink black"), "coral": ("珊瑚紅", "Coral"),
    "amber": ("琥珀黃", "Amber"), "mint": ("薄荷綠", "Mint"),
    "sky": ("天空藍", "Sky blue"), "violet": ("紫羅蘭", "Violet"),
    "rose": ("玫瑰粉", "Rose"), "teal": ("藍綠色", "Teal"),
}
DECK_COVER_ICON_LABELS = {
    "book": ("書本", "Book"), "star": ("星星", "Star"),
    "flame": ("火焰", "Flame"), "globe": ("地球", "Globe"),
    "target": ("靶心", "Target"), "cards": ("字卡", "Cards"),
    "bulb": ("燈泡", "Light bulb"), "moon": ("月亮", "Moon"),
}


def _cover_key(value) -> str:
    """Stored cover key, one spelling everywhere (v3.10.486).

    Cleaning trimmed and capped keys, but lookup did not, so
    a cover stored under the cleaned key was invisible to a
    lookup carrying surrounding spaces or a longer path.
    """
    return _scalar_text(value).strip()[:512]


def _cover_id(value) -> str:
    """Stored colour/icon id, healed like other ids.

    A hand-edited or IME-typed ``" Sky "`` / ``"ＳＴＡＲ"``
    used to drop the whole custom cover back to the derived
    default; look-alike spellings of a known id are that id.
    """
    text = _scalar_text(value).strip()
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in text)
    return text.casefold()


# v3.10.519: a cover written the way it reads is the same
# cover.  Only the exact color/icon field spellings and
# the exact id values were read, so a hand-edited settings
# file or backup (or one written with the IME left in
# full-width mode) carrying Color/Icon, colour/glyph or
# 顏色/圖示, or the names the picker itself shows
# （天空藍 / Sky blue, 星星 / Star, the hex, the emoji),
# restored with the custom cover silently back at the
# derived default.  A cover with only one half chosen —
# or the other half junk — also dropped wholesale instead
# of keeping the chosen half, and setting one half alone
# cleared the cover.  Any spelling counts now, phone and
# desktop: the canonical spelling wins, a blank or junk
# one falls through to a look-alike, the chosen half
# sticks (the other half is the current/default one), and
# "sky/star" or ["sky", "star"] reads as the pair it
# names.  Mobile coverColorId / coverIconId / coverPair
# mirror this.
_COVER_COLOR_KEYS = ("color", "colour", "cover_color",
                     "cover_colour", "顏色", "色彩")
_COVER_ICON_KEYS = ("icon", "glyph", "cover_icon",
                    "圖示", "圖標", "圖案")
_COVER_ICON_EMOJI = {
    "📚": "book", "📖": "book", "⭐": "star",
    "🌟": "star", "🔥": "flame", "🌍": "globe",
    "🌎": "globe", "🌏": "globe", "🎯": "target",
    "🃏": "cards", "💡": "bulb", "🌙": "moon",
}


def _cover_color_id(value) -> str:
    """Cover colour id from any spelling, or "" for junk.

    The id itself, the label the picker shows (either
    language), or the hex the cover paints."""
    text = _cover_id(value)
    if text in _COVER_HEX:
        return text
    folded = _backup_fold(value)
    for name, pair in DECK_COVER_COLOR_LABELS.items():
        if folded in (_backup_fold(pair[0]),
                      _backup_fold(pair[1])):
            return name
    hexed = text.lstrip("#")
    for name, hex_value in DECK_COVER_COLORS:
        if hexed == hex_value.lstrip("#").casefold():
            return name
    return ""


def _cover_icon_id(value) -> str:
    """Cover icon id from any spelling, or "" for junk."""
    text = _cover_id(value)
    if text in DECK_COVER_ICONS:
        return text
    emoji = _scalar_text(value).strip().rstrip("\ufe0f")
    if emoji in _COVER_ICON_EMOJI:
        return _COVER_ICON_EMOJI[emoji]
    folded = _backup_fold(value)
    for name, pair in DECK_COVER_ICON_LABELS.items():
        if folded in (_backup_fold(pair[0]),
                      _backup_fold(pair[1])):
            return name
    return ""


def _cover_pair(raw) -> tuple[str, str]:
    """(colour, icon) a stored cover names; "" = unnamed.

    A dict under any field spelling, a "sky/star" string
    or a ["sky", "star"] pair all read the same; junk
    names nothing."""
    if isinstance(raw, dict):
        _found, color = _backup_field(
            raw, _COVER_COLOR_KEYS,
            lambda v: bool(_cover_color_id(v)))
        _found, icon = _backup_field(
            raw, _COVER_ICON_KEYS,
            lambda v: bool(_cover_icon_id(v)))
        return _cover_color_id(color), _cover_icon_id(icon)
    if isinstance(raw, (list, tuple)):
        tokens = list(raw)
    elif isinstance(raw, str):
        if _cover_color_id(raw) or _cover_icon_id(raw):
            tokens = [raw]
        else:
            tokens = [t for t in re.split(
                r"[/:,|]", raw) if t.strip()]
            if len(tokens) < 2:
                tokens = raw.split()
    else:
        return "", ""
    color = icon = ""
    for token in tokens:
        if not color:
            color = _cover_color_id(token)
            if color:
                continue
        if not icon:
            icon = _cover_icon_id(token)
    return color, icon


def deck_cover_glyph_color(color) -> str:
    """Readable icon ink on one cover colour (v3.10.486).

    The phone drew every cover glyph white: on amber/mint/
    teal/coral that is 2.0-2.8:1, washed out next to the
    desktop, which already picks ink on light fills.  Ink
    wins on every cover colour except ink itself.
    """
    return "#ffffff" if _cover_color_id(color) == "ink" \
        else "#111111"


def deck_cover_label(kind, name, language="zh") -> str:
    """Spoken label for one cover colour/icon choice.

    Unknown names heal to the name itself (never blank), and
    any non-English language reads the Chinese label, like
    the rest of the UI strings.
    """
    table = (DECK_COVER_COLOR_LABELS if kind == "color"
             else DECK_COVER_ICON_LABELS)
    resolved = (_cover_color_id(name) if kind == "color"
                else _cover_icon_id(name))
    pair = table.get(resolved or _cover_id(name))
    if pair is None:
        return _scalar_text(name)
    return pair[1] if _clean_language(language) == "en" \
        else pair[0]  # v3.10.535


def _cover_default(deck_key: str) -> dict:
    """Deterministic cover for an uncustomised deck (stable colour
    per deck, so the library reads at a glance before any setup)."""
    digest = hashlib.sha256(
        _scalar_text(deck_key).encode(
            "utf-8", "surrogatepass")).digest()
    color = DECK_COVER_COLORS[digest[0] % len(DECK_COVER_COLORS)][0]
    icon = DECK_COVER_ICONS[digest[1] % len(DECK_COVER_ICONS)]
    return {"color": color, "icon": icon,
            "color_hex": _COVER_HEX[color],
            "glyph_color": deck_cover_glyph_color(color),
            "custom": False}


def clean_deck_cover(raw, deck_key: str = "") -> dict:
    """Resolve one stored cover; junk heals to the derived default.

    One chosen half sticks (v3.10.519): a colour-only or
    icon-only cover keeps that half and takes the other
    from the derived default, instead of dropping the
    whole custom cover."""
    color, icon = _cover_pair(raw)
    if color or icon:
        default = _cover_default(_cover_key(deck_key))
        color = color or default["color"]
        icon = icon or default["icon"]
        return {"color": color, "icon": icon,
                "color_hex": _COVER_HEX[color],
                "glyph_color": deck_cover_glyph_color(color),
                "custom": True}
    return _cover_default(_cover_key(deck_key))


def clean_deck_covers(raw) -> dict[str, dict]:
    """Normalize the stored cover map; junk in, safe map out.

    Only valid colour/icon pairs survive (a half-junk entry drops
    back to the derived default instead of storing a broken
    cover); keys are capped so a corrupt settings file cannot
    balloon local storage."""
    covers: dict[str, dict] = {}
    if not isinstance(raw, dict):
        return covers
    for key, value in raw.items():
        deck_key = _cover_key(key)
        if not deck_key:
            continue
        color, icon = _cover_pair(value)
        if not color and not icon:
            continue
        if not color or not icon:
            default = _cover_default(deck_key)
            color = color or default["color"]
            icon = icon or default["icon"]
        # A repeat of an already-kept key (spelled with
        # different surrounding spaces) updates it instead
        # of eating a second slot at the cap; only a new
        # key past the cap is refused, and later repeats
        # of kept keys still land (v3.10.486 — the old
        # break at the cap froze every later update).
        if deck_key not in covers \
                and len(covers) >= DECK_COVER_MAX:
            continue
        covers.pop(deck_key, None)
        covers[deck_key] = {"color": color, "icon": icon}
    return covers


def deck_cover_for(covers, deck_key: str) -> dict:
    """The cover to display for one deck (custom or derived)."""
    key = _cover_key(deck_key)
    cleaned = clean_deck_covers(covers)
    return clean_deck_cover(cleaned.get(key), key)


def set_deck_cover(covers, deck_key: str, color=None,
                   icon=None) -> dict[str, dict]:
    """Set/clear one deck's cover; returns the new stored map.

    ``color=None`` (or an invalid pair) clears back to the derived
    default.  The input map is not mutated."""
    cleaned = clean_deck_covers(covers)
    key = _cover_key(deck_key)
    if not key:
        return cleaned
    color = _cover_color_id(color)
    icon = _cover_icon_id(icon)
    if color or icon:
        # Setting one half alone keeps the other half of
        # the cover already showing (v3.10.519 — it used
        # to clear the whole cover); clearing is both
        # halves empty, like the reset button sends.
        now = deck_cover_for(cleaned, key)
        color = color or now["color"]
        icon = icon or now["icon"]
        # At the cap the newest choice must stick: setting
        # a 201st cover used to store 201 entries that the
        # next clean cut back to the first 200, silently
        # losing the cover just picked (desktop at once,
        # phone on reload).  Evict the oldest entry —
        # often an orphan from a deleted deck — and mark
        # the picked one most-recent (v3.10.486).
        cleaned.pop(key, None)
        while len(cleaned) >= DECK_COVER_MAX:
            cleaned.pop(next(iter(cleaned)))
        cleaned[key] = {"color": color, "icon": icon}
    else:
        cleaned.pop(key, None)
    return cleaned


TODAY_DEFAULT_REVIEW = 40   # due + mistake cards without a plan
TODAY_DEFAULT_NEW = 10      # new cards without a plan
TODAY_MAX_SESSION = 200     # one sitting stays one sitting


def smart_shuffle(cards: list[Card], seed: str = "") -> list[Card]:
    """Stable shuffle: same seed + same cards = same order, on
    every open that day; a new day reshuffles.  Hash-ordering
    keeps it O(n log n) with no RNG state to persist."""
    # digest() bytes order exactly like their hexdigest strings.
    prefix = f"{_scalar_text(seed)}\x00".encode(
        "utf-8", "surrogatepass")

    def key(card: Card) -> bytes:
        return hashlib.sha256(
            prefix + card.id.encode("utf-8")).digest()
    return sorted(_only_cards(cards), key=key)


def _smart_shuffle_top(cards: list[Card], seed: str,
                       limit: int) -> list[Card]:
    """First ``limit`` of smart_shuffle's order, bounded heap.

    Hashing every card is inherent to a stable hash order,
    but sorting 10,000 due cards to keep a session-sized
    slice is not (v3.8.5).  Same order, same picks."""
    if limit <= 0:
        return []
    pool = _only_cards(cards)
    if limit >= len(pool):
        return smart_shuffle(pool, seed)
    prefix = f"{_scalar_text(seed)}\x00".encode(
        "utf-8", "surrogatepass")
    return heapq.nsmallest(
        limit, pool,
        key=lambda card: hashlib.sha256(
            prefix + card.id.encode("utf-8")).digest())


def today_recommendation(cards: list[Card],
                         stats: dict[str, dict],
                         daily: dict[str, dict] | None = None,
                         plan=None,
                         today: date | None = None) -> dict:
    """Compose today's one-tap session.

    Buckets by precedence: mistake book first (weakest first,
    capped at half the review quota so due cards still flow),
    then due reviews, then new cards under the new-card quota.
    With a study plan the quotas are the plan's today quotas;
    without one they are TODAY_DEFAULT_REVIEW / TODAY_DEFAULT_NEW.
    Unfilled quota backfills from leftover mistake/due cards
    (new cards never exceed their quota).  Duplicate ids count once; junk records
    heal like everywhere else.  ``status``: ready | empty (nothing
    due/missed/new — a rest day, never a silent whole-deck drill).
    """
    today = _clean_today(today)
    stats = _as_stats(stats)
    # No active plan: the forecast's whole-deck scan only fed
    # quotas this branch never reads (v3.8.5).
    if clean_study_plan(plan) is None:
        info = {"active": False, "review_quota": 0,
                "new_quota": 0, "daily_review": 0}
    else:
        info = study_plan_forecast(
            cards, stats, daily, plan, today=today)
    unique: dict[str, Card] = {}
    for card in _only_cards(cards):
        unique.setdefault(card.id, card)
    # One classification pass (v3.8.5: mistake_cards swept
    # and sorted the whole book, then this swept again for
    # due/new, then both pools were fully hash-sorted to
    # keep a session-sized slice).  Mistake ranking tuples
    # are exactly mistake_cards'; only the weakest
    # TODAY_MAX_SESSION can ever be picked (quota cap), but
    # every mistake id still excludes its card from due/new
    # and the available count stays exact.
    ranked: list[tuple] = []
    due: list[Card] = []
    new: list[Card] = []
    today_iso = today.isoformat()
    for index, card in enumerate(unique.values()):
        raw_rec = stats.get(card.id)
        if _is_suspended(raw_rec):
            continue
        score = mistake_score(raw_rec)
        if score > 0:
            last_wrong = _last_wrong_text(raw_rec)
            ranked.append((-score,
                           _neg_date_key(last_wrong, today),
                           index, card))
            continue
        rec = _as_rec(raw_rec)
        right, wrong, _reps = _record_counts(rec)
        seen = right + wrong > 0
        if not seen:
            new.append(card)
        elif _is_due(raw_rec, today, today_iso):
            due.append(card)
    available_mistakes = len(ranked)
    available_due = len(due)
    available_new = len(new)
    if info["active"]:
        review_quota = info["review_quota"]
        new_quota = info["new_quota"]
        # The mistake book is review work: a plan whose due-today
        # quota is small (or zero, because the missed cards are
        # not due yet) must not exclude it.  Mistakes may fill
        # the plan's daily review budget (v3.7.2 QA); an explicit
        # daily_review of 0 still means no reviews today.
        if available_mistakes:
            review_quota = max(
                review_quota,
                min(available_mistakes,
                    max(info["daily_review"], review_quota)))
    else:
        review_quota = TODAY_DEFAULT_REVIEW
        new_quota = TODAY_DEFAULT_NEW
    review_quota = max(0, min(TODAY_MAX_SESSION, review_quota))
    new_quota = max(0, min(TODAY_MAX_SESSION - review_quota,
                           new_quota))
    target = review_quota + new_quota
    if target < len(ranked):
        mistakes = [item[3] for item in heapq.nsmallest(
            target, ranked, key=lambda item: item[:3])]
    else:
        ranked.sort(key=lambda item: item[:3])
        mistakes = [item[3] for item in ranked]
    seed = today.isoformat()
    # Mistakes keep weakest-first (that order is the point of the
    # book); due/new get the stable smart shuffle.  Due may
    # backfill up to the whole target; new never past quota.
    due = _smart_shuffle_top(due, seed + ":due", target)
    new = _smart_shuffle_top(new, seed + ":new", new_quota)
    mistake_cap = max(1, (review_quota + 1) // 2) if review_quota else 0
    picked_m = mistakes[:mistake_cap]
    picked_d = due[:max(0, review_quota - len(picked_m))]
    picked_n = new[:new_quota]
    picked = picked_m + picked_d + picked_n
    if len(picked) < target:  # backfill in precedence order
        chosen = {c.id for c in picked}
        # New cards never backfill past their quota: learning 50
        # new cards because nothing is due defeats the quota.
        for pool in (mistakes, due):
            for card in pool:
                if len(picked) >= target:
                    break
                if card.id not in chosen:
                    chosen.add(card.id)
                    picked.append(card)
                    if pool is mistakes:
                        picked_m.append(card)
                    elif pool is due:
                        picked_d.append(card)
                    else:
                        picked_n.append(card)
    # Interleave mistake/due/due/new so the session mixes instead
    # of front-loading every miss; leftovers append in order.
    queues = [list(picked_m), list(picked_d), list(picked_n)]
    session: list[Card] = []
    pattern = (0, 1, 1, 2)
    while any(queues):
        progressed = False
        for slot in pattern:
            if queues[slot]:
                session.append(queues[slot].pop(0))
                progressed = True
        if not progressed:  # pragma: no cover - any() guard above
            break
    return {
        "cards": session,
        "total": len(session),
        "mistakes": len(picked_m),
        "due": len(picked_d),
        "new": len(picked_n),
        "available_mistakes": available_mistakes,
        "available_due": available_due,
        "available_new": available_new,
        "review_quota": review_quota,
        "new_quota": new_quota,
        "plan_active": info["active"],
        "date": seed,
        "status": "ready" if session else "empty",
    }



def deck_summaries(cards: list[Card], stats: dict[str, dict],
                   today: date | None = None) -> list[dict]:
    """Per-deck card/due counts grouped by card source file."""
    today = _clean_today(today)
    today_iso = today.isoformat()
    stats = _as_stats(stats)
    groups: dict[str, dict] = {}
    for card in _only_cards(cards):
        # A post-construction junk source crashed Path() here
        # (v3.8.5); heal like every other text field.
        source = card.source if type(card.source) is str \
            else _scalar_text(card.source)
        entry = groups.get(source)
        if entry is None:
            # Path(source).name per card (via setdefault's eager
            # default dict) was half this function's cost at
            # 20,000 cards; a deck name is computed once.
            entry = groups[source] = {
                "source": source,
                "name": Path(source).name if source else "—",
                "cards": 0, "due": 0, "favorites": 0,
                "_seen": set(),
                "_counts": {bucket: 0
                            for bucket in MASTERY_BUCKETS}}
        entry["cards"] += 1
        card_id = card.id
        rec = stats.get(card_id)
        # v3.10.384: suspended never counts as due here either
        # (dashboard already excluded it; the deck list showed
        # a due count that could never be cleared).
        if _is_due(rec, today, today_iso) \
                and not _is_suspended(rec):
            entry["due"] += 1
        if _record_favorite(rec):
            entry["favorites"] += 1
        # Per-deck mastery counted in this same pass (v3.8.5:
        # mastery_summary re-swept every deck's cards).
        # Duplicate ids count once per deck, as before; the
        # cards/due/favorites counts above keep counting
        # every occurrence, also as before.
        if card_id not in entry["_seen"]:
            entry["_seen"].add(card_id)
            entry["_counts"][_mastery_bucket_of(rec)] += 1
    for entry in groups.values():
        entry["mastery"] = _mastery_dict(entry.pop("_counts"))
        del entry["_seen"]
    return sorted(groups.values(), key=lambda e: e["name"].lower())


# ---------------------------------------------------------------------------
# v3.5.8: local folders — group decks without touching deck files.
# Membership lives in settings/state only:
#   [{"id": "folder-1", "name": "英文", "decks": ["<deck key>", ...]}]
# A deck key is whatever the host uses to identify a deck (desktop:
# file path; mobile: deck id).  Old settings/backups without a
# "folders" field simply mean no folders yet.
# ---------------------------------------------------------------------------

MAX_FOLDERS = 50
MAX_FOLDER_DECKS = 100


def deck_name_key(name) -> str:
    """Identity key for a deck/folder name (v3.10.465).

    Names that look the same are the same name: case, a
    composed vs decomposed accent (café either way),
    invisible zero-width characters copied from a web page,
    and full-width letters from an IME left in full-width
    mode (ＭＡＴＨ, v3.10.485 — tags folded these since
    v3.10.472, deck/folder names did not) must not create
    a second, indistinguishable deck or folder — manual
    rename already refused case variants, while imports
    and backup merge compared exact strings and happily
    made the twin.  Whitespace collapses like
    _single_line; real punctuation still distinguishes.
    """
    text = _single_line(name)
    text = "".join(ch for ch in text
                   if ch not in "\u200b\u200c\u200d\ufeff")
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else ch for ch in text)
    return unicodedata.normalize("NFC", text).casefold()


# v3.10.518: a folder under a look-alike key is the same
# folder.  Only the exact id/name/decks spellings were
# read, so a hand-edited settings file or backup (or one
# written with the IME left in full-width mode) carrying
# Name/Decks or the full-width keys restored as an empty
# folder literally called "Folder", its decks gone; two
# folders whose names look the same (ＥＮＧＬＩＳＨ beside
# english) also survived cleaning as indistinguishable
# twins even though creating/renaming refuses duplicates
# and backup merge folds them into one.  Any spelling
# counts now (the canonical spelling wins, a blank one
# falls through), same-named folders merge with their
# decks unioned, and a membership written as one deck
# key, a {deck: true} map or member objects reads as
# the decks it names.  Mobile cleanFolders mirrors this.
_FOLDER_ID_KEYS = ("id", "folder_id", "folderId")
_FOLDER_NAME_KEYS = ("name", "title", "名稱", "名字")
_FOLDER_DECK_KEYS = ("decks", "deck_keys", "deckKeys",
                     "members", "member_decks", "牌組")


def _folder_deck_keys(raw) -> list[str]:
    """Deck keys from a stored membership, any shape.

    A bare string is ONE deck key, never split into
    characters (v3.7.2); a map names its truthy keys;
    member objects name their id/key."""
    if raw is None:
        return []
    if isinstance(raw, dict):
        items = [key for key, value in raw.items()
                 if _clean_bool(value)
                 or isinstance(value, (dict, list, tuple, set))]
    elif isinstance(raw, (list, tuple, set, frozenset)):
        items = list(raw)
    else:
        items = [raw]
    keys: list[str] = []
    for item in items:
        if isinstance(item, dict):
            _found, item = _backup_field(
                item, ("id", "key", "deck_id", "deckId"),
                lambda v: bool(_scalar_text(v).strip()))
        key = _scalar_text(item).strip()
        if key and key not in keys:
            keys.append(key)
    return keys


def _folder_raw_decks(folder) -> list[str]:
    """A raw folder's deck keys, any field spelling."""
    if not isinstance(folder, dict):
        return []
    _found, raw = _backup_field(
        folder, _FOLDER_DECK_KEYS,
        lambda v: bool(_folder_deck_keys(v)))
    return _folder_deck_keys(raw)


def clean_folders(raw) -> list[dict]:
    """Normalize stored folders; junk in, safe list out."""
    folders: list[dict] = []
    used_ids: set[str] = set()
    by_name: dict[str, dict] = {}
    for entry in raw if isinstance(raw, list) else []:
        if not isinstance(entry, dict):
            continue
        _found, raw_name = _backup_field(
            entry, _FOLDER_NAME_KEYS,
            lambda v: bool(_single_line(v)))
        name = _single_line(raw_name)[:60] or "Folder"
        decks = _folder_raw_decks(entry)[:MAX_FOLDER_DECKS]
        twin = by_name.get(deck_name_key(name))
        if twin is not None:
            for key in decks:
                if key not in twin["decks"] and \
                        len(twin["decks"]) < MAX_FOLDER_DECKS:
                    twin["decks"].append(key)
            continue
        if len(folders) >= MAX_FOLDERS:
            continue
        _found, raw_id = _backup_field(
            entry, _FOLDER_ID_KEYS,
            lambda v: bool(_scalar_text(v).strip()))
        folder_id = _scalar_text(raw_id).strip()[:64]
        if not folder_id or _backup_fold(folder_id) in used_ids:
            n = 1
            while _backup_fold(f"folder-{n}") in used_ids:
                n += 1
            folder_id = f"folder-{n}"
        used_ids.add(_backup_fold(folder_id))
        folder = {"id": folder_id, "name": name, "decks": decks}
        folders.append(folder)
        by_name[deck_name_key(name)] = folder
    return folders


def _folder_id_matches(folder: dict, folder_id) -> bool:
    """A folder id written look-alike is the same folder."""
    return bool(_scalar_text(folder_id).strip()) and \
        _backup_fold(folder.get("id")) == \
        _backup_fold(_scalar_text(folder_id).strip())


def find_folder(folders: list[dict], folder_id: str) -> dict | None:
    for folder in clean_folders(folders):
        if _folder_id_matches(folder, folder_id):
            return folder
    return None


def _deck_key_list(deck_keys) -> list[str]:
    """Deck keys from a caller: a bare string is ONE deck key,
    never split into characters (v3.7.2 QA)."""
    return _folder_deck_keys(deck_keys)


def create_folder(folders: list[dict], name: str,
                  deck_keys=()) -> tuple[list[dict], dict | None]:
    """Append a folder; returns (new folders, the new folder).

    At the limit (MAX_FOLDERS folders, or more than
    MAX_FOLDER_DECKS decks for the new one) this reports failure
    as ``(folders, None)`` with the list unchanged (v3.7.6).  It
    used to append folder #51 / truncate the deck list anyway,
    and the overflow then silently vanished on the next
    clean_folders — the user saw a folder created, then gone.
    Callers must check for None and tell the user.
    """
    cleaned = clean_folders(folders)
    decks = _deck_key_list(deck_keys)
    # v3.10.518: a duplicate name is refused here too, not
    # only by the caller's folder_name_problem check — a
    # second same-named folder is indistinguishable and
    # the next clean would merge it away.
    if len(cleaned) >= MAX_FOLDERS or len(decks) > MAX_FOLDER_DECKS \
            or folder_name_problem(cleaned, name) == "duplicate":
        return cleaned, None
    used = {_backup_fold(f["id"]) for f in cleaned}
    n = 1
    while _backup_fold(f"folder-{n}") in used:
        n += 1
    folder = {"id": f"folder-{n}",
              "name": _single_line(name)[:60] or "Folder",
              "decks": decks}
    return cleaned + [folder], folder


def folder_name_problem(folders: list[dict], name: str,
                        exclude_id: str | None = None) -> str | None:
    """Why a folder name cannot be used.

    "blank"/"duplicate"/"too_long" (v3.10.434: a name over
    60 characters used to be silently cut to 60 on save, so
    the folder appeared under a name never typed — refuse
    it and say so; healing stored folders still truncates).

    v3.10.402: creating a folder with no name silently made one
    called 資料夾/Folder, and duplicate names were allowed on
    both platforms — two same-named folders are indistinguishable
    in the list and backup-merge folds same-named folders into
    one.  Same rules as deck names (blank/duplicate refused,
    case-insensitive); callers explain in plain words.
    """
    cleaned_name = _single_line(name)
    if not cleaned_name:
        return "blank"
    if len(cleaned_name) > 60:
        return "too_long"
    for folder in clean_folders(folders):
        if not _folder_id_matches(folder, exclude_id) and \
                deck_name_key(folder["name"]) == deck_name_key(cleaned_name):
            return "duplicate"
    return None


def rename_folder(folders: list[dict], folder_id: str,
                  name: str) -> list[dict]:
    cleaned = clean_folders(folders)
    # v3.10.518: renaming onto another folder's name used
    # to succeed here (only the caller checked), leaving
    # twins the next clean merged into one.
    if folder_name_problem(cleaned, name, folder_id) == "duplicate":
        return cleaned
    for folder in cleaned:
        if _folder_id_matches(folder, folder_id):
            folder["name"] = _single_line(name)[:60] or folder["name"]
    return cleaned


def delete_folder(folders: list[dict], folder_id: str) -> list[dict]:
    """Remove the folder only — decks and progress are untouched."""
    return [f for f in clean_folders(folders)
            if not _folder_id_matches(f, folder_id)]


def set_folder_decks(folders: list[dict], folder_id: str,
                     deck_keys) -> list[dict]:
    cleaned = clean_folders(folders)
    for folder in cleaned:
        if _folder_id_matches(folder, folder_id):
            folder["decks"] = _deck_key_list(
                deck_keys)[:MAX_FOLDER_DECKS]
    return cleaned


def toggle_deck_in_folder(folders: list[dict], folder_id: str,
                          deck_key: str) -> tuple[list[dict], bool]:
    """Add/remove one deck; returns (folders, now_member).

    Adding to a folder already at MAX_FOLDER_DECKS reports
    failure as ``now_member == False`` with the folder unchanged
    (v3.7.6) — it used to append deck #101, claim success, and
    let the next clean_folders silently drop it.  Removing a
    deck always works, limit or not.
    """
    cleaned = clean_folders(folders)
    key = _scalar_text(deck_key).strip()
    member = False
    for folder in cleaned:
        if _folder_id_matches(folder, folder_id) and key:
            if key in folder["decks"]:
                folder["decks"].remove(key)
            elif len(folder["decks"]) < MAX_FOLDER_DECKS:
                folder["decks"].append(key)
                member = True
    return cleaned, member


def _deck_index(decks) -> dict[str, dict]:
    index: dict[str, dict] = {}
    for deck in decks or []:
        if isinstance(deck, dict) and deck.get("key") is not None:
            index.setdefault(_scalar_text(deck["key"]), deck)
    return index


def folder_cards(folder: dict, decks) -> list[Card]:
    """Merged cards of a folder's decks, in folder order.

    The same card (same id) in two decks appears once, so merged
    practice records its SM-2 progress exactly once and that
    progress is shared by every deck containing the card."""
    return _folder_cards_indexed(folder, _deck_index(decks))


def _folder_cards_indexed(folder: dict, index: dict) -> list[Card]:
    merged: list[Card] = []
    seen: set[str] = set()
    for key in _folder_raw_decks(folder):
        deck = index.get(key)
        for card in _only_cards((deck or {}).get("cards")):
            if card.id not in seen:
                seen.add(card.id)
                merged.append(card)
    return merged


def folder_summary(folder: dict, decks, stats: dict[str, dict],
                   today: date | None = None) -> dict:
    """Folder overview: deck/card counts, due, mastery progress."""
    today = _clean_today(today)
    return _folder_summary_indexed(
        folder, _deck_index(decks), _as_stats(stats), today)


def _folder_summary_indexed(folder, index, stats, today) -> dict:
    # One merged pass for due + mastery (v3.8.5: folder_cards
    # rebuilt the deck index, then due and mastery each
    # re-swept the merged cards, is_due re-cleaning ``today``
    # per card; folder_summaries also rebuilt the index per
    # folder).  Merged cards are already id-unique, which is
    # exactly mastery_summary's dedupe.
    # v3.10.518: one deduped membership list (any field
    # spelling/shape) feeds deck_count, missing and the
    # card pass — a duplicated key used to count as two
    # decks present and two missing.
    keys = _folder_raw_decks(folder)
    present = [k for k in keys if k in index]
    today_iso = today.isoformat()
    due = 0
    total = 0
    counts = {bucket: 0 for bucket in MASTERY_BUCKETS}
    # Merge and count in one pass (v3.8.5): no merged list
    # is built just to be re-swept for due/mastery.
    seen: set[str] = set()
    for key in keys:
        deck = index.get(key)
        for card in _only_cards((deck or {}).get("cards")):
            card_id = card.id
            if card_id in seen:
                continue
            seen.add(card_id)
            total += 1
            rec = stats.get(card_id)
            if _is_due(rec, today, today_iso) \
                    and not _is_suspended(rec):
                due += 1
            counts[_mastery_bucket_of(rec)] += 1
    _found, raw_id = _backup_field(
        folder if isinstance(folder, dict) else {},
        _FOLDER_ID_KEYS,
        lambda v: bool(_scalar_text(v).strip()))
    _found, raw_name = _backup_field(
        folder if isinstance(folder, dict) else {},
        _FOLDER_NAME_KEYS,
        lambda v: bool(_single_line(v)))
    return {
        "id": _scalar_text(raw_id),
        "name": _single_line(raw_name) or "Folder",
        "deck_count": len(present),
        "missing": len(keys) - len(present),
        "cards": total,
        "due": due,
        "mastery": _mastery_dict(counts),
    }


def folder_summaries(folders: list[dict], decks,
                     stats: dict[str, dict],
                     today: date | None = None) -> list[dict]:
    today = _clean_today(today)
    index = _deck_index(decks)
    stats = _as_stats(stats)
    return [_folder_summary_indexed(folder, index, stats, today)
            for folder in clean_folders(folders)]


# v3.10.505: a backup field under a look-alike key is the
# same field.  Only the exact spellings were read, so a
# hand-edited backup (or one written with the IME left in
# full-width mode) carrying Stats / Ｄｅｃｋｓ / backupVersion
# restored "successfully" with the progress and decks
# silently left behind, a newer backupVersion: 2 was read
# as version 0 and accepted, kind written
# ｃａｒｄｍａｒｋ－ｂａｃｋｕｐ was rejected as not a backup
# at all, and a deck written Name/Cards (cards Q/A) was
# rejected as damaged.  Folding drops invisibles, folds
# full-width and case, and ignores the separators between
# words (backup_version = backupVersion = backup-version);
# the canonical spelling wins over a look-alike twin.
# Mobile backupFold / aliasField mirror this.
def _backup_fold(text) -> str:
    text = _scalar_text(text)
    out = []
    for ch in text:
        if ch in "\u200b\u200c\u200d\ufeff":
            continue
        if "\uff01" <= ch <= "\uff5e":
            ch = chr(ord(ch) - 0xFEE0)
        elif ch in ("\u00a0\u1680\u2000\u2001\u2002\u2003"
                    "\u2004\u2005\u2006\u2007\u2008\u2009"
                    "\u200a\u202f\u205f\u3000"):
            ch = " "
        out.append(ch)
    folded = unicodedata.normalize(
        "NFC", "".join(out)).casefold()
    return "".join(ch for ch in folded
                   if ch not in " \t\r\n_-")


def _backup_field(rec, names, usable=None):
    """(found, value) for a backup field, any spelling.

    Exact spellings in ``names`` order win; a look-alike
    key is read only when no exact spelling carries a
    usable value (``usable`` decides, e.g. a list for
    cards, non-blank text for a name)."""
    if not isinstance(rec, dict):
        return False, None
    for name in names:
        if name in rec and (usable is None
                            or usable(rec[name])):
            return True, rec[name]
    wanted = {_backup_fold(name) for name in names}
    for key, value in rec.items():
        if type(key) is str \
                and _backup_fold(key) in wanted \
                and (usable is None or usable(value)):
            return True, value
    return False, None


# v3.10.509: a setting under a look-alike key is the same
# setting.  Only exact spellings were read, so a hand-edited
# settings file / backup (or one written with the IME left
# in full-width mode) carrying Theme / Language / DailyGoal
# / SchedulerAlgorithm restored "successfully" with every
# choice silently reset to its default — night theme back
# to light, English back to Chinese, FSRS back to SM-2.
# Canonicalise known keys (the canonical spelling wins over
# a look-alike twin, twins are dropped so a stale copy
# cannot resurrect on the next heal); unknown keys survive
# for forward compatibility.  Mobile canonicalSettings
# mirrors this.
# v3.10.536: the appearance written the way it reads is
# the same appearance.  The theme sat under 主題 / 外觀 /
# appearance / color_theme as an unknown key while the UI
# flipped back to light beside it, the choice written
# "dark mode" / 深色模式 / 櫻吹雪粉主題 healed to light or
# dropped on restore, and a junk canonical theme blocked
# a good 主題 twin.  Core owns the word table so backup
# canonicalisation can tell junk from a real pick;
# desktop theme_id_or_none and mobile themeIdOrNull
# mirror it.
_THEME_SETTING_WORDS = {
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
_THEME_SETTING_ALIASES = {}
for _tid, _labels in _THEME_SETTING_WORDS.items():
    _THEME_SETTING_ALIASES[_backup_fold(_tid)] = _tid
    for _label in _labels:
        _THEME_SETTING_ALIASES[_backup_fold(_label)] = _tid
for _word in ("dark", "darkmode", "深色", "深色模式",
              "夜晚模式", "夜間模式", "黑色", "黑色模式",
              "黑夜", "暗色", "暗色模式"):
    _THEME_SETTING_ALIASES[_backup_fold(_word)] = "night"
for _word in ("lightmode", "淺色模式", "白色", "白色模式",
              "白天", "亮色", "亮色模式"):
    _THEME_SETTING_ALIASES[_backup_fold(_word)] = "light"


def clean_theme_setting(value):
    """The theme a spelling names, or None when junk."""
    if isinstance(value, dict):
        _found, value = _backup_field(
            value, ("id", "name", "theme", "主題"),
            lambda v: isinstance(v, str) and bool(v.strip()))
        if not _found:
            return None
    if not isinstance(value, str):
        return None
    folded = _backup_fold(value)
    hit = _THEME_SETTING_ALIASES.get(folded)
    if hit is not None:
        return hit
    # 櫻吹雪粉主題 / "Sakura Pink theme" / theme-sakura
    for prefix in ("theme", "主題"):
        if folded.startswith(prefix) and len(folded) > len(prefix):
            hit = _THEME_SETTING_ALIASES.get(folded[len(prefix):])
            if hit is not None:
                return hit
    for suffix in ("theme", "主題", "模式", "mode"):
        if folded.endswith(suffix) and len(folded) > len(suffix):
            hit = _THEME_SETTING_ALIASES.get(folded[:-len(suffix)])
            if hit is not None:
                return hit
    return None


def appearance_switch_ok(value) -> bool:
    """A recognisable on/off spelling for an appearance
    switch — 開啟 / enabled count, junk does not."""
    if isinstance(value, bool):
        return True
    if isinstance(value, (int, float)):
        return value == value and abs(value) != float("inf")
    if isinstance(value, str):
        return _backup_fold(value) in (
            "true", "false", "1", "0", "yes", "no", "y", "n",
            "on", "off", "enabled", "enable", "disabled",
            "disable", "開啟", "開", "啟用", "是", "✓", "✔",
            "☑", "關閉", "關", "停用", "否", "✗", "✘", "☒")
    return False


_SETTING_KEYS = (
    "language", "theme", "theme_light", "theme_dark",
    "reduce_motion", "mode", "shuffle", "haptics",
    "daily_goal", "scheduler_algorithm", "fsrs_retention",
    "fsrs_scale", "folders", "study_plan", "deck_covers",
    "sprint_best", "blocks_best", "match_best",
    "recent_decks", "deck_history", "favorite_decks",
    "plan_reminded_date", "plan_notify", "session_resume")
_SETTING_KEY_ALIASES = {
    "lang": "language",
    # v3.10.535: the language under the words the switch
    # shows (語言) or as locale / ui_language survived as
    # an unknown key while the UI flipped back to Chinese
    # beside it.
    "locale": "language",
    "uilanguage": "language",
    "interfacelanguage": "language",
    "displaylanguage": "language",
    "preferredlanguage": "language",
    "語言": "language",
    "语言": "language",
    "介面語言": "language",
    "界面語言": "language",
    "語言設定": "language",
    "顯示語言": "language",
    # v3.10.521: starred decks under the words the UI
    # shows (收藏牌組) or the British/starred spelling
    # used to survive as unknown keys while the deck
    # list read only favorite_decks.
    "favouritedecks": "favorite_decks",
    "starreddecks": "favorite_decks",
    "收藏牌組": "favorite_decks",
    # v3.10.602: recent decks under 最近使用 / 最近牌組
    # survived as unknown keys while the recent list
    # restored empty beside them.
    "最近使用": "recent_decks",
    "最近牌組": "recent_decks",
    "recentdeckslist": "recent_decks",
    # v3.10.527: the once-a-day stamp under its other
    # names is the same stamp — reminded_date /
    # last_reminded / 提醒日期 survived as unknown keys
    # while the reminder read only plan_reminded_date and
    # fired again the same day after a restore.
    "remindeddate": "plan_reminded_date",
    "lastreminded": "plan_reminded_date",
    "lastremindeddate": "plan_reminded_date",
    "提醒日期": "plan_reminded_date",
    "上次提醒": "plan_reminded_date",
    # v3.10.601: the phone's notify switch under its
    # camelCase / plain-words names is the same switch —
    # it never rode in a phone backup at all, so restore
    # silently turned notifications back off (and the
    # once-a-day stamp beside it was dropped too, so the
    # reminder fired again the same day).
    "plannotify": "plan_notify",
    "通知提醒": "plan_notify",
    "開啟app時通知提醒": "plan_notify",
    # v3.10.531: the goal under the words the UI shows
    # (每日目標) or as daily_target / goal / target used
    # to survive as an unknown key while the goal reset
    # to the default beside it.
    "dailytarget": "daily_goal",
    "goal": "daily_goal",
    "target": "daily_goal",
    "每日目標": "daily_goal",
    "每日目標張數": "daily_goal",
    "今日目標": "daily_goal",
    # v3.10.532: the plan under the words the UI shows
    # （學習計畫） used to survive as an unknown key
    # while no plan was active beside it.
    "學習計畫": "study_plan",
    "學習計劃": "study_plan",
    # v3.10.533: the FSRS setup under the words the sheet
    # shows (排程 / 想記住多少) or as scheduler /
    # retention used to survive as unknown keys while
    # FSRS un-chose itself and retention reset to 90%
    # beside them.
    "scheduler": "scheduler_algorithm",
    "algorithm": "scheduler_algorithm",
    "schedulertype": "scheduler_algorithm",
    "排程": "scheduler_algorithm",
    "複習排程": "scheduler_algorithm",
    "排程方式": "scheduler_algorithm",
    "retention": "fsrs_retention",
    "desiredretention": "fsrs_retention",
    "targetretention": "fsrs_retention",
    "retentionrate": "fsrs_retention",
    "保留率": "fsrs_retention",
    "想記住多少": "fsrs_retention",
    "記住多少": "fsrs_retention",
    "scale": "fsrs_scale",
    "stabilityscale": "fsrs_scale",
    "personalscale": "fsrs_scale",
    "間隔調整": "fsrs_scale",
    "複習間隔調整": "fsrs_scale",
    # v3.10.536: the appearance under the words the UI
    # shows (主題 / 更多主題 / 外觀) or as appearance /
    # color_theme survived as unknown keys while the UI
    # flipped back to light beside them; the remembered
    # per-side picks and the motion/haptics switches
    # under 淺色主題 / 夜晚主題 / 減少動畫 / 震動 did too.
    "主題": "theme",
    "更多主題": "theme",
    "主題設定": "theme",
    "外觀": "theme",
    "外觀主題": "theme",
    "appearance": "theme",
    "colortheme": "theme",
    "colourtheme": "theme",
    "lighttheme": "theme_light",
    "淺色主題": "theme_light",
    "亮色主題": "theme_light",
    "darktheme": "theme_dark",
    "nighttheme": "theme_dark",
    "夜晚主題": "theme_dark",
    "深色主題": "theme_dark",
    "暗色主題": "theme_dark",
    "減少動畫": "reduce_motion",
    "減少動態": "reduce_motion",
    "動畫減少": "reduce_motion",
    "reduceanimations": "reduce_motion",
    "motionreduction": "reduce_motion",
    "震動": "haptics",
    "觸覺回饋": "haptics",
    "haptic": "haptics",
    "vibration": "haptics",
    "vibrate": "haptics",
}


def canonical_settings(settings) -> dict:
    if not isinstance(settings, dict):
        return {}
    by_fold = {_backup_fold(name): name
               for name in _SETTING_KEYS}
    out = {}
    # Canonical spellings first, whatever the key order.
    for name in _SETTING_KEYS:
        if name in settings:
            out[name] = settings[name]
    for key, value in settings.items():
        if key in out:
            continue
        folded = _backup_fold(key) if type(key) is str else ""
        canon = by_fold.get(folded) \
            or _SETTING_KEY_ALIASES.get(folded)
        if canon is None and folded.startswith("matchbest") \
                and folded[9:].isdigit():
            # v3.10.516: match_best_06 is the 6-pair best —
            # it used to survive beside match_best_6, count
            # for badges, yet be ignored when a finish was
            # compared with the record it should have beaten.
            canon = f"match_best_{int(folded[9:])}"
        if canon is not None:
            if canon.startswith("match_best_") \
                    and canon in out:
                # Twin bests merge to the faster time, like
                # backup restore; 0/junk is never played.
                times = [_safe_float(v, 0.0)
                         for v in (out[canon], value)
                         if not isinstance(v, bool)
                         and _safe_float(v, 0.0) > 0]
                if times:
                    out[canon] = min(times)
            elif canon in ("theme", "theme_light",
                           "theme_dark") and canon in out:
                # v3.10.536: a junk canonical theme must
                # not block a good 主題 / 淺色主題 twin.
                if clean_theme_setting(out[canon]) is None \
                        and clean_theme_setting(value) is not None:
                    out[canon] = value
            elif canon in ("reduce_motion", "haptics", "plan_notify") \
                    and canon in out:
                # v3.10.536: a junk canonical switch must
                # not block a good 減少動畫 / 震動 twin.
                if not appearance_switch_ok(out[canon]) \
                        and appearance_switch_ok(value):
                    out[canon] = value
            elif canon == "language" and canon in out:
                # v3.10.535: a junk canonical language must
                # not block a good 語言 twin beside it.
                if clean_language(out[canon]) is None \
                        and clean_language(value) is not None:
                    out[canon] = value
            elif canon == "daily_goal" and canon in out:
                # v3.10.531: a junk canonical goal must not
                # block a good alias twin beside it.
                if not daily_goal_setting_ok(out[canon]) \
                        and daily_goal_setting_ok(value):
                    out[canon] = value
            elif canon == "study_plan" and canon in out:
                # v3.10.532: a junk canonical plan must not
                # block a good 學習計畫 twin beside it; an
                # explicit null is a legal clear and wins.
                if out[canon] is not None and \
                        clean_study_plan(out[canon]) is None \
                        and clean_study_plan(value) is not None:
                    out[canon] = value
            elif canon in ("scheduler_algorithm",
                           "fsrs_retention", "fsrs_scale") \
                    and canon in out:
                # v3.10.533: a junk canonical FSRS setting
                # must not block a good 排程 / 想記住多少
                # twin beside it.
                _ok = {
                    "scheduler_algorithm":
                        scheduler_algorithm_setting_ok,
                    "fsrs_retention": retention_setting_ok,
                    "fsrs_scale": fsrs_scale_setting_ok,
                }[canon]
                if not _ok(out[canon]) and _ok(value):
                    out[canon] = value
            elif canon == "plan_reminded_date" \
                    and canon in out:
                # v3.10.527: stamp twins keep the latest
                # valid day — a junk or older canonical
                # stamp must not resurrect a reminder that
                # already fired today under another name.
                stamps = [clean_reminded_day(v) for v in
                          (out[canon], value)]
                stamps = [t for t in stamps if t]
                if stamps:
                    out[canon] = max(stamps)
            else:
                # A look-alike twin never replaces the
                # canonical spelling, and never survives
                # beside it.
                out.setdefault(canon, value)
        else:
            out[key] = value
    # v3.10.521: favorite_decks as one deck name or a
    # {deck: true} map used to drop wholesale in the
    # desktop list cleaner (list-only), un-starring
    # every deck on restore.
    # v3.10.527: a valid stamp heals to ISO here too, so a
    # backup carrying 20261231 under any name restores as
    # the same day everywhere, not only where the heal
    # boundary happens to run.
    stamp = clean_reminded_day(out.get("plan_reminded_date"))
    if stamp:
        out["plan_reminded_date"] = stamp
    favs = out.get("favorite_decks")
    if isinstance(favs, str):
        out["favorite_decks"] = [favs] if favs.strip() else []
    elif isinstance(favs, dict):
        out["favorite_decks"] = [
            key for key, value in favs.items()
            if isinstance(key, str) and key.strip()
            and _clean_bool(value)]
    # v3.10.602: recent/history as a
    # {deck: true} map heal to the list like favourites
    # (v3.10.521) — the string/map rode through restore
    # and the list cleaner dropped it wholesale.
    for _key in ("recent_decks", "deck_history"):
        _value = out.get(_key)
        if isinstance(_value, dict):
            out[_key] = [
                key for key, value in _value.items()
                if isinstance(key, str) and key.strip()
                and _clean_bool(value)]
    return out


def _clean_backup_decks(raw, *, complete: bool = False) -> list[dict]:
    """Decks carried inside a backup (mobile shape), cleaned.

    Restoring an untrusted backup stays capped (the confirm
    sheet reports what cleaning dropped).  Exporting the
    user's own decks must be complete (v3.10.439): the shared
    caps silently cut a desktop backup at 200 decks / 10,000
    cards per deck, so a 20,000-card deck exported "successfully"
    with half its cards missing.  Desktop backups include
    decks too, so a backup actually moves cards between phone
    and desktop (v3.10.384)."""
    decks: list[dict] = []
    if not isinstance(raw, list):
        return decks
    seen_ids: set[str] = set()
    for deck in raw if complete else raw[:200]:
        if not isinstance(deck, dict):
            continue
        # v3.10.505: Name/Cards/Q/A spellings are the same
        # deck (see _backup_fold) — they used to reject the
        # whole backup as damaged decks.
        # v3.10.538: 牌組名稱 / 卡片 / deck_id and a
        # lines/{text} name or map/bare-card cards are
        # the same deck (see _deck_name / _deck_cards).
        name = _display_safe(_deck_name(deck))
        if not complete:
            name = name[:200]
        cards = []
        raw_cards = _deck_cards(deck)
        if raw_cards is None:
            continue
        for entry in raw_cards if complete \
                else raw_cards[:IMPORT_MAX_CARDS]:
            if isinstance(entry, Card):
                q, a = entry.question, entry.answer
                tags, hint = entry.tags, entry.hint
                cloze = entry.cloze
            elif isinstance(entry, dict):
                q = _card_question(entry)
                a = _card_answer(entry)
                # v3.10.520: any tag spelling/shape (see
                # _card_tags); canonical, deduped below.
                tags = _card_tags(
                    entry, None if complete else 32)
                hint = _card_hint(entry)
                cloze = _share_cloze(entry)
            else:
                continue
            if not complete:
                q = q[:4_000_000]
                a = a[:4_000_000]
            # v3.10.557: web-copy separators in a backup
            # deck break lines and unsafe marks heal, like
            # share fields (v3.10.556) — desktop kept them
            # raw, the phone healed them to � / glued.
            q = _share_field_text(q)
            a = _share_field_text(a)
            hint = _share_field_text(_hint_text(hint))
            if not q.strip() and not a.strip():
                continue
            # v3.10.520: canonical deduped tags, like the
            # phone — Food/food/ＦＯＯＤ used to restore as
            # three tags here and one there.  Complete
            # export keeps every tag; restore caps 32/64.
            clean_tags = []
            for tag in _tag_list(
                    tags, None if complete else 32):
                text = tag if complete else tag[:64]
                if text and text not in clean_tags:
                    clean_tags.append(text)
            if not complete:
                # v3.10.550: _tag_list's limit returns one
                # extra tag for truncation detection, so a
                # restore kept 33 tags where the phone and
                # share packs keep 32.
                clean_tags = clean_tags[:32]
            cards.append({"q": q, "a": a, "tags": clean_tags,
                          "hint": hint if complete
                          else hint[:100_000],
                          "cloze": bool(cloze)})
        # Empty decks, favourite flag and deck id travel too:
        # dropping them broke folders/covers keyed by id and
        # silently deleted empty decks on restore.
        deck_id = _display_safe(_deck_id(deck)).strip()
        if not complete:
            deck_id = deck_id[:512]
        entry = {"name": name or "Deck",
                 "favorite": _record_favorite(deck),
                 "cards": cards}
        # v3.10.462: duplicate deck ids on restore — the
        # phone already dedupes (first deck keeps the id),
        # but desktop kept both, so folder/cover remapping
        # keyed by id landed on the LAST deck with that id.
        # Export (complete) keeps ids as-is: they are unique
        # file paths there.
        if deck_id and (complete or deck_id not in seen_ids):
            entry["id"] = deck_id
            seen_ids.add(deck_id)
        decks.append(entry)
    return decks


# v3.10.505: folded spellings — Gemini_Api_Key, the
# full-width key, gemini-api-key and " api_key " all rode
# through the exact-spelling strip and into the next
# export.  A look-alike key is the same secret.
_BACKUP_SECRET_SETTING_KEYS = frozenset({
    "geminiapikey", "geminikey", "apikey"})


def _backup_secret_key(key) -> bool:
    """A key field under any spelling (v3.10.571).

    Only the exact folded names were stripped, so
    x-api-key / google_api_key / my_api_key /
    api_key_value / gemini_token / access_token rode
    through make/parse/share into the next file beside
    the clean top level.  A field naming an API key, a
    password, or ending in token/secret is the same
    secret; token_count and secretary are not."""
    folded = _backup_fold(key)
    return (folded in _BACKUP_SECRET_SETTING_KEYS
            or "apikey" in folded
            or "geminikey" in folded
            or "password" in folded
            or folded.endswith(("token", "secret")))


def _strip_backup_secrets_deep(value, _depth=0):
    """Value with every Gemini-key field removed, any depth.

    v3.10.557: the strip was settings-top-level only, so a
    key nested in a stats record, a settings sub-object
    (gemini: {api_key: ...}, study_plan, an unknown extra)
    or a daily entry rode through parse/make/merge into
    the next backup although the top level was clean
    (share packs went deep in v3.10.556)."""
    if _depth > 64:
        return {} if isinstance(value, dict) else []
    if isinstance(value, dict):
        return {k: _strip_backup_secrets_deep(v, _depth + 1)
                for k, v in value.items()
                if not _backup_secret_key(k)}
    if isinstance(value, (list, tuple)):
        return [_strip_backup_secrets_deep(v, _depth + 1)
                for v in value]
    return value


def _backup_record_out(rec):
    """Stats record as it may travel in a backup (v3.10.557):
    deep secret strip, and question/answer separators break
    lines / unsafe marks heal like deck cards."""
    if not isinstance(rec, dict):
        return rec
    out = _strip_backup_secrets_deep(rec)
    for field in ("question", "answer"):
        if isinstance(out.get(field), (str, int, float)) \
                and not isinstance(out.get(field), bool):
            out[field] = _share_field_text(out[field])
    return out


def _strip_backup_secret_settings(settings) -> dict:
    """Settings as they may travel in a backup (v3.10.462).

    The Gemini key is device-local only and must never ride
    in a backup — desktop clean_settings already stripped
    smuggled copies on restore, but the core make/parse/merge
    path passed them through untouched, so a hand-edited
    backup (or settings dict) could carry a key into the
    next export.  Strip at every backup boundary."""
    # v3.10.543: settings as a list of entries is the
    # same settings (see _backup_settings_map).
    healed = _heal_json_value(
        _backup_settings_map(settings))
    if not isinstance(healed, dict):
        return {}
    return _strip_backup_secrets_deep(healed)


# v3.10.543: the backup written the way it reads is the
# same backup.  Only the exact top-level keys and kind
# value, a list-of-decks decks field, and map-shaped
# stats/daily/settings were read, so a hand-edited backup
# (or another app's export) carrying 類型: 備份 / 版本: v1,
# 牌組 / 學習進度 / 每日紀錄 / 設定, decks as a {key: deck}
# map or one bare deck, stats/daily as a list of entries
# or settings as a list was rejected as not a backup /
# damaged or restored with its settings gone, beside the
# words that plainly say otherwise; a junk canonical field
# also blocked a good twin beside it.  Any spelling counts
# now, phone and desktop; junk still counts as junk, a
# share pack is still not a backup, and a good canonical
# backup still wins.  Mobile backupFieldAliases /
# backupDecksList / backupStatsMap / backupDailyMap /
# backupSettingsMap mirror this.
_BACKUP_FIELD_ALIASES = {
    "kind": ("kind", "type", "類型", "種類"),
    "backup_version": ("backup_version", "version",
                       "版本", "備份版本"),
    "app_version": ("app_version", "程式版本",
                    "應用程式版本"),
    "exported_at": ("exported_at", "exported",
                    "created_at", "匯出時間", "備份時間",
                    "建立時間"),
    "stats": ("stats", "progress", "records",
              "學習進度", "進度"),
    "daily": ("daily", "daily_history", "每日紀錄",
              "每日"),
    "decks": ("decks", "deck_list", "牌組", "牌組清單"),
    "settings": ("settings", "設定", "偏好"),
    "active_deck": ("active_deck", "current_deck",
                    "目前牌組"),
    "app": ("app", "應用程式", "程式"),
}


def _backup_kind_ok(value) -> bool:
    return _backup_fold(value) in (
        _backup_fold(BACKUP_KIND), "backup", "備份",
        "cardmark備份")


def _backup_version_of(value):
    """A backup version spelling as a whole number/None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        digits = "".join(
            str(unicodedata.digit(ch))
            if unicodedata.category(ch) == "Nd" else ch
            for ch in value
            if ch not in "\u200b\u200c\u200d\ufeff").strip()
        # "v1" / "1.0" / 第1版 read as 1 (v3.10.542 share
        # rule); "1_0" still does not.
        match = re.fullmatch(
            r"(?:[vV]|第)?([+-]?[0-9]+)(?:\.0+)?版?",
            digits)
        if match:
            return int(match.group(1), 10)
    return None


def _backup_decks_list(raw):
    """Stored backup decks as a list, or None for junk."""
    if isinstance(raw, (list, tuple)):
        return list(raw)
    if isinstance(raw, dict):
        if _deck_cards(raw) is not None \
                or _deck_name(raw).strip():
            return [raw]
        decks = []
        for key, deck in raw.items():
            # v3.10.586: {"食物": [cards]} is a deck named
            # 食物 — the list value was skipped whole, so
            # the backup restored with that deck gone; and
            # {"食物": {cards}} kept the key only as id, so
            # it restored as a deck literally named "Deck".
            if isinstance(deck, (list, tuple)):
                decks.append({"name": key,
                              "cards": list(deck)})
            elif isinstance(deck, dict):
                if _scalar_text(key).strip():
                    deck = {**deck}
                    if not _deck_id(deck):
                        deck["id"] = key
                    if not _deck_name(deck).strip():
                        deck["name"] = key
                decks.append(deck)
        return decks
    return None


def _backup_stats_map(raw):
    """Stored progress as a map, or None for junk."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, (list, tuple)):
        out = {}
        for rec in raw:
            if not isinstance(rec, dict):
                continue
            _found, key = _backup_field(
                rec, ("id", "card_id", "key", "編號",
                      "卡片編號"),
                lambda v: bool(_scalar_text(v).strip()))
            if not _found:
                key = _card_question(rec)
            key = _scalar_text(key).strip()
            if key:
                # v3.10.571: the same card listed twice
                # kept the later record even when weaker,
                # so a list-shaped backup restored less
                # progress than it plainly carries.
                _keep_stronger(
                    out, _canonical_stats_key(key) or key,
                    _clean_record(rec) or dict(rec))
        return out or None
    return None


def _backup_daily_map(raw):
    """Stored daily history as a map, or None for junk."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, (list, tuple)):
        out = {}
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            _found, day = _backup_field(
                entry, ("date", "day", "日期", "日子"),
                lambda v: bool(_scalar_text(v).strip()))
            if _found:
                day_text = _scalar_text(day).strip()
                parsed_day = _parse_day(day_text)
                if parsed_day is not None:
                    day_text = parsed_day.isoformat()
                if day_text in out:
                    # v3.10.571: same day listed twice
                    # kept the later counts even when
                    # smaller (see stats list above).
                    merged = _clean_daily(
                        {day_text: out[day_text]})
                    for canon, counts in _clean_daily(
                            {day_text: entry}).items():
                        old = merged.get(canon)
                        if old is None:
                            merged[canon] = counts
                        else:
                            reviewed = max(
                                old["reviewed"],
                                counts["reviewed"])
                            merged[canon] = {
                                "reviewed": reviewed,
                                "correct": min(
                                    reviewed,
                                    max(old["correct"],
                                        counts["correct"]))}
                    if merged:
                        out.pop(day_text, None)
                        out.update(merged)
                    else:
                        out[day_text] = entry
                else:
                    out[day_text] = entry
        return out or None
    return None


def _backup_settings_map(raw):
    """Stored settings as a map ({} for junk: recoverable)."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, (list, tuple)):
        out = {}
        for entry in raw:
            # v3.10.586: [{"key": "theme", "value":
            # "dark"}] and [["theme", "dark"]] are the
            # same settings — they restored as settings
            # literally named key/value, or not at all.
            if isinstance(entry, (list, tuple)) \
                    and len(entry) == 2 \
                    and _scalar_text(entry[0]).strip():
                out[_scalar_text(entry[0]).strip()] = entry[1]
            elif isinstance(entry, dict):
                found_k, name = _backup_field(
                    entry, ("key", "name", "名稱", "設定"),
                    lambda v: bool(_scalar_text(v).strip()))
                found_v, value = _backup_field(
                    entry, ("value", "值", "設定值"))
                if found_k and found_v:
                    out[_scalar_text(name).strip()] = value
                    for k, v in entry.items():
                        if _backup_fold(k) not in (
                                "key", "name", "名稱", "設定",
                                "value", "值", "設定值"):
                            out[k] = v
                else:
                    out.update(entry)
        return out
    return {}


def _backup_active_deck(value, deck_count, decks=None):
    """Active-deck index as written, clamped, or None junk.

    v3.10.557: "1" / 第2副 read as no active deck at all
    (desktop dropped the field, the phone clamped a string
    to deck 0), so a hand-edited backup restored on the
    wrong deck beside the words that plainly say which.
    v3.10.588: the deck named by its name or id (or an
    {id}/{name} object) is that deck too — it restored
    onto deck 0 beside the name that plainly says which."""
    count = _safe_int(deck_count)
    if isinstance(value, bool):
        return None
    if isinstance(value, dict):
        _found, value = _backup_field(
            value, ("id", "deck_id", "name", "title",
                    "編號", "名稱", "牌組"),
            lambda v: bool(_scalar_text(v).strip()))
        if not _found:
            return None
    if isinstance(value, str) and decks:
        wanted = value.strip()
        for index, deck in enumerate(decks):
            if not isinstance(deck, dict):
                continue
            if wanted and wanted == _deck_id(deck):
                return index
        wanted_key = deck_name_key(wanted)
        if wanted_key:
            for index, deck in enumerate(decks):
                if isinstance(deck, dict) and \
                        deck_name_key(_deck_name(deck)) \
                        == wanted_key:
                    return index
    if isinstance(value, str):
        digits = "".join(
            str(unicodedata.digit(ch))
            if unicodedata.category(ch) == "Nd" else ch
            for ch in value).strip()
        match = re.fullmatch(r"第\s*([0-9]+)\s*[副個張]?", digits)
        if match:
            value = int(match.group(1), 10) - 1
        elif re.fullmatch(r"[+-]?[0-9]+", digits):
            value = int(digits, 10)
        else:
            return None
    if not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and not value.is_integer():
        value = int(value)
    if count <= 0:
        return 0
    return min(count - 1, max(0, int(value)))


def _normalize_backup_data(data: dict) -> dict:
    """Canonical top-level backup fields, any spelling.

    A usable spelling wins in alias order (canonical
    first); a junk/blank canonical field falls through to
    a good twin, and when nothing usable exists the exact
    canonical value stays so damage still rejects."""
    _found_decks, _decks_value = _backup_field(
        data, _BACKUP_FIELD_ALIASES["decks"],
        lambda v: bool(_backup_decks_list(v)))
    _active_decks = _backup_decks_list(_decks_value) \
        if _found_decks else None
    usable = {
        "kind": _backup_kind_ok,
        "backup_version":
            lambda v: _backup_version_of(v) is not None,
        "stats": lambda v: bool(_backup_stats_map(v)),
        "daily": lambda v: bool(_backup_daily_map(v)),
        "decks": lambda v: bool(_backup_decks_list(v)),
        "settings": lambda v: bool(_backup_settings_map(v)),
        "app_version":
            lambda v: bool(_scalar_text(v).strip()),
        "exported_at":
            lambda v: bool(_scalar_text(v).strip()),
        "active_deck":
            lambda v: _backup_active_deck(
                v, 10 ** 9, _active_decks) is not None,
        "app": lambda v: bool(_scalar_text(v).strip()),
    }
    out = dict(data)
    for canon, names in _BACKUP_FIELD_ALIASES.items():
        found, value = _backup_field(
            data, names, usable.get(canon))
        if found:
            out[canon] = value
    decks = _backup_decks_list(out.get("decks"))
    if decks is not None:
        out["decks"] = decks
    stats = _backup_stats_map(out.get("stats"))
    if stats is not None:
        out["stats"] = stats
    daily = _backup_daily_map(out.get("daily"))
    if daily is not None:
        out["daily"] = daily
    if "settings" in out:
        out["settings"] = _backup_settings_map(
            out.get("settings"))
    return out


def make_backup(stats: dict[str, dict], daily: dict | None = None,
                settings: dict | None = None, *,
                cards: list[Card] | None = None,
                decks: list | None = None,
                exported_at: str | None = None) -> dict:
    """Portable progress backup shared by desktop and mobile.

    Every stats record carries its question/answer so the receiving
    side can re-key it with its own card-id function (desktop and
    mobile hash differently) — that is what makes the file
    interchangeable.  Favourites live inside the records.
    """
    by_id = {c.id: c for c in _only_cards(cards)}
    enriched = {}
    # v3.10.543: progress/daily/decks in the shapes
    # restore reads make the same backup, not an empty one.
    raw_stats = _backup_stats_map(stats) or {}
    for key, rec in raw_stats.items():
        if not isinstance(rec, dict):
            continue
        entry = _backup_record_out(_clean_record(rec) or {})
        card = by_id.get(_canonical_stats_key(key))
        if card is not None:
            # v3.10.20: always the CURRENT q/a — a stale pair
            # left by an earlier restore re-keyed progress
            # back onto the pre-edit card.
            entry["question"] = card.question
            entry["answer"] = card.answer
        key_text = _canonical_stats_key(key)
        if key_text:
            _keep_stronger(enriched, key_text, entry)
    if exported_at is None:
        from datetime import datetime, timezone
        exported_at = datetime.now(timezone.utc).isoformat()
    return {
        "app": "cardmark",
        "kind": BACKUP_KIND,
        "backup_version": BACKUP_VERSION,
        "app_version": __version__,
        "exported_at": _scalar_text(exported_at),
        "stats": enriched,
        "daily": _clean_daily(_backup_daily_map(daily)),
        "settings": canonical_settings(
            _strip_backup_secret_settings(settings)),
        "decks": _clean_backup_decks(
            _backup_decks_list(decks), complete=True),
    }


def _parsed_backup_settings(data) -> dict:
    settings = canonical_settings(
        _strip_backup_secret_settings(data.get("settings")))
    if "folders" in settings:
        settings["folders"] = clean_folders(
            _folders_list(settings.get("folders")))
    if "deck_covers" in settings:
        settings["deck_covers"] = clean_deck_covers(
            _covers_map(settings.get("deck_covers")))
    return settings


def parse_backup(data) -> dict:
    """Validate a backup payload; raise ValueError with a reason."""
    if isinstance(data, (str, bytes)):
        if isinstance(data, str):
            data = strip_bom(data)
        try:
            data = _loads_json_healed(data)
        except (ValueError, RecursionError, TypeError) as exc:
            raise ValueError(_bilingual(
                f"not a CardMark backup (bad JSON: {exc})",
                "這不是 CardMark 備份，檔案內容無法解析"))
    if not isinstance(data, dict):
        raise ValueError(_bilingual(
            "not a CardMark backup file",
            "這不是 CardMark 備份檔案，請確認選對檔案"))
    # v3.10.505: top-level fields under look-alike keys
    # (Stats, Ｄｅｃｋｓ, backupVersion) are the same fields
    # — they used to restore "successfully" with progress
    # and decks silently left behind, and a newer
    # backupVersion: 2 read as version 0.  The canonical
    # spelling wins over a look-alike twin.
    # v3.10.543: 類型 / 牌組 / 學習進度 and the map/bare/
    # list shapes are the same backup too (see
    # _normalize_backup_data); a junk canonical field no
    # longer blocks a good twin beside it.
    data = _normalize_backup_data(data)
    if not _backup_kind_ok(data.get("kind")):
        raise ValueError(_bilingual(
            "not a CardMark backup file",
            "這不是 CardMark 備份檔案，請確認選對檔案"))
    # v3.6.1: a junk backup_version (list/None/text) used to raise
    # TypeError past the UIs' ValueError handling and crash the
    # restore flow; every damaged backup now fails the same way.
    # v3.10.462: the version must be a whole number — True,
    # 1.9 and -3 used to pass here (int() truncates/coerces)
    # while the phone rejected or misread the same file as
    # "newer version", so one backup restored on desktop and
    # failed on the phone with a misleading reason.  Absent
    # still means 0 (oldest backups); an integer-valued
    # string stays legal.
    # v3.10.505: full-width / other-script digits are the
    # same number; "1_0" still is not.  v3.10.543: "v1" /
    # "1.0" / 第1版 read as 1 (see _backup_version_of).
    version = _backup_version_of(
        data.get("backup_version", 0))
    if version is None or version < 0:
        raise ValueError(_bilingual(
            "backup file is damaged (bad version)",
            "備份檔已損壞，請改用其他備份"))
    if version > BACKUP_VERSION:
        raise ValueError(_bilingual(
            "backup was made by a newer CardMark version",
            "這個備份是較新版 CardMark 做的，請先更新 App"))
    if not isinstance(data.get("stats", {}), dict):
        raise ValueError(_bilingual(
            "backup stats are damaged",
            "備份裡的學習進度已損壞，請改用其他備份"))
    # v3.9.1: present-but-damaged daily rejects the backup
    # (mobile parity) — healing it to {} and choosing
    # overwrite silently erased the daily history.  An absent
    # daily (older backups) still defaults to {}.
    if "daily" in data and not isinstance(data.get("daily"), dict):
        raise ValueError(_bilingual(
            "backup daily history is damaged",
            "備份裡的每日紀錄已損壞，請改用其他備份"))
    # v3.10.399: total-loss rejection (mobile parity since
    # v3.9.4) — stats/daily present and non-empty but cleaning
    # away to nothing is a damaged backup; overwrite restore
    # used to erase all progress/daily history with it.  The
    # same for decks: present-but-damaged decks were silently
    # dropped, so restore reported success while the cards
    # never arrived.  An empty decks list is legal (a backup
    # made with no decks open) and keeps local decks.
    raw_stats = data.get("stats")
    if isinstance(raw_stats, dict) and raw_stats \
            and not _clean_stats(raw_stats):
        raise ValueError(_bilingual(
            "backup stats are damaged",
            "備份裡的學習進度已損壞，請改用其他備份"))
    raw_daily = data.get("daily")
    if isinstance(raw_daily, dict) and raw_daily \
            and not _clean_daily(raw_daily):
        raise ValueError(_bilingual(
            "backup daily history is damaged",
            "備份裡的每日紀錄已損壞，請改用其他備份"))
    cleaned_decks = _clean_backup_decks(data.get("decks"))

    def raw_card_count(raw_decks) -> int:
        # v3.10.505: Cards spelled look-alike still counts,
        # so the dropped tally stays honest.
        if not isinstance(raw_decks, list):
            return 0
        total = 0
        for deck in raw_decks:
            # v3.10.543: cards as a map / bare card count
            # too, so the dropped tally stays honest.
            cards = _deck_cards(deck)
            if cards is not None:
                total += len(cards)
        return total

    if "decks" in data and data.get("decks") is not None:
        raw_decks = data.get("decks")
        raw_cards = raw_card_count(raw_decks)
        if not isinstance(raw_decks, list) or (
                raw_decks and not cleaned_decks) or (
                raw_cards and not any(
                    deck["cards"] for deck in cleaned_decks)):
            raise ValueError(_bilingual(
                "backup decks are damaged",
                "備份裡的牌組已損壞，請改用其他備份"))
    # v3.10.430: partial damage is reported, not hidden
    # (mobile parity since v3.10.13) — the desktop confirm
    # sheet used to show only the date, so entries cleaning
    # dropped were invisible and overwrite could be chosen
    # believing the backup was whole.
    # v3.10.509: settings keys under look-alike spellings
    # (Theme, DailyGoal) are the same settings — they used
    # to restore with every choice reset to its default.
    raw_settings = canonical_settings(data.get("settings"))
    # v3.10.557: folders as a map / bare folder and covers
    # as a list counted as none here (summary said 0, the
    # phone dropped them) although merge read them since
    # v3.10.544; parse reads the same shapes.
    raw_folders = _folders_list(raw_settings.get("folders")) \
        if "folders" in raw_settings else None
    raw_covers = _covers_map(raw_settings.get("deck_covers")) \
        if "deck_covers" in raw_settings else None
    dropped = {
        "decks": (len(raw_decks) - len(cleaned_decks))
            if isinstance(data.get("decks"), list) else 0,
        "cards": max(0, raw_card_count(data.get("decks"))
            - sum(len(deck["cards"])
                  for deck in cleaned_decks)),
        "stats": (len(raw_stats) - len(_clean_stats(raw_stats)))
            if isinstance(raw_stats, dict) else 0,
        "daily": (len(raw_daily) - len(_clean_daily(raw_daily)))
            if isinstance(raw_daily, dict) else 0,
        "folders": (len(raw_folders)
                    - len(clean_folders(raw_folders)))
            if isinstance(raw_folders, list) else 0,
        "covers": (len(raw_covers)
                   - len(clean_deck_covers(raw_covers)))
            if isinstance(raw_covers, dict) else 0,
    }
    return {
        "dropped": dropped,
        # v3.10.25: remember which halves the backup actually
        # carries — an absent stats/daily (older/partial
        # backup) must not read as "present but empty" when
        # overwrite restore decides what to replace.
        "stats_present": "stats" in data,
        "daily_present": "daily" in data,
        # A backup carrying decks is a mobile backup: its
        # folders/deck_covers key off mobile deck ids, not
        # desktop file paths, so desktop restore must not
        # adopt them over local folders/covers.
        "decks_present": isinstance(data.get("decks"), list),
        "decks": cleaned_decks,
        "active_deck": _backup_active_deck(
            data.get("active_deck"), len(cleaned_decks),
            cleaned_decks) or 0,
        "stats": {k: _backup_record_out(v)
                  for k, v in (data.get("stats") or {}).items()}
        if isinstance(data.get("stats"), dict) else {},
        # v3.7.2: junk settings heal to {} — a string settings
        # used to reach the UIs and crash key lookups on restore.
        # (Junk daily rejects above since v3.9.1.)
        "daily": _strip_backup_secrets_deep(data.get("daily"))
        if isinstance(data.get("daily"), dict) else {},
        "settings": _parsed_backup_settings(data),
        # v3.10.4: backup metadata cleans like card text.
        "exported_at": _display_safe(
            _scalar_text(data.get("exported_at"))),
        "app_version": _display_safe(
            _scalar_text(data.get("app_version"))),
    }


def backup_summary(backup) -> dict:
    """Counts for the restore confirm sheet (v3.10.430,
    mirrors mobile backupSummary) so overwrite is never
    chosen blind on desktop either."""
    b = backup if isinstance(backup, dict) else {}
    # v3.10.573: counts read as what lands — junk decks /
    # cards counted raw and decks in the map / bare shapes
    # restore reads counted as none (mobile backupSummary
    # mirrors this).
    raw_decks = _backup_decks_list(b.get("decks")) or []
    decks = _clean_backup_decks(raw_decks)
    settings = canonical_settings(b.get("settings"))
    dropped = b.get("dropped") \
        if isinstance(b.get("dropped"), dict) else {}
    raw_stats = _backup_stats_map(b.get("stats")) or {}
    raw_daily = _backup_daily_map(b.get("daily")) or {}
    raw_folders = _folders_list(settings.get("folders"))
    raw_covers = _covers_map(settings.get("deck_covers"))
    cards = sum(len(deck["cards"]) for deck in decks)
    stats = len(_clean_stats(raw_stats))
    daily = len(_clean_daily(raw_daily))
    folders = len(clean_folders(raw_folders))
    covers = len(clean_deck_covers(raw_covers))
    # v3.10.620: the dropped warning counts the loss in
    # this very backup, not only the recorded tally — a
    # hand-made backup with junk cards/stats and no
    # dropped field summarised clean, then parse reported
    # entries left out.  Max, not sum: a parsed backup
    # carries the recorded tally beside still-raw stats,
    # so adding would count the same loss twice.
    actual = (
        max(0, len(raw_decks) - len(decks))
        + max(0, sum(len(_deck_cards(deck) or [])
                     for deck in raw_decks) - cards)
        + max(0, len(raw_stats) - stats)
        + max(0, len(raw_daily) - daily)
        + max(0, len(raw_folders) - folders)
        + max(0, len(raw_covers) - covers))
    recorded = sum(
        max(0, _safe_int(dropped.get(key, 0)))
        for key in ("decks", "cards", "stats",
                    "daily", "folders", "covers"))
    return {
        "decks": len(decks),
        "cards": cards,
        "stats": stats,
        "daily": daily,
        "folders": folders,
        "covers": covers,
        "dropped": max(actual, recorded),
        "has_decks": bool(decks),
    }


def _record_strength(rec: dict) -> tuple:
    """How much study a record represents, for merge conflicts.

    More reviews wins, then more recent; interval/reps/right/ease
    break remaining ties so two records with the same count and
    day still keep the more progressed schedule (v3.7.6).
    """
    rec = _as_rec(rec)
    return (max(0, _safe_int(rec.get("right", 0)))
            + max(0, _safe_int(rec.get("wrong", 0))),
            (_parse_day(rec.get("last_reviewed"))
             or _parse_day(rec.get("last"))
             or date.min).isoformat(),
            max(0, _safe_int(rec.get("interval", 0))),
            max(0, _safe_int(rec.get("reps", 0))),
            max(0, _safe_int(rec.get("right", 0))),
            _safe_float(rec.get("ease", DEFAULT_EASE), DEFAULT_EASE))


def _keep_stronger(store: dict, key: str, entry: dict) -> None:
    """Store ``entry`` under ``key`` unless a stronger record is
    already there; the favourite star is ORed either way.  Used
    wherever two records can land on the same key (backup
    re-keying collisions, healed key collisions) so the weaker
    duplicate never silently overwrites the stronger (v3.7.6).

    Exact strength ties keep the existing record and only fill
    fields it lacks: an older backup with the same counters
    used to replace the current record wholesale, dropping
    FSRS state and pulling the due date earlier.  A surviving
    legacy suspendedUntil is preserved but ignored."""
    old = store.get(key)
    if old is None:
        store[key] = entry
        return

    def merge_flags(dst: dict, src: dict) -> None:
        if _record_favorite(src):
            _pop_favorite_keys(dst)
            dst["favorite"] = True
        if _clean_bool(src.get("suspended")):
            dst["suspended"] = True
        if _clean_bool(dst.get("suspended")):
            def until_value(rec):
                value = rec.get("suspendedUntil")
                if isinstance(value, bool):
                    return 0
                try:
                    number = int(value)
                except (TypeError, ValueError, OverflowError):
                    return 0
                return number if 0 < number <= 4_102_444_800_000 else 0
            until = max(until_value(dst), until_value(src))
            if until > 0:
                dst["suspendedUntil"] = until

    entry_strength = _record_strength(entry)
    old_strength = _record_strength(old)
    if entry_strength > old_strength:
        merge_flags(entry, old)
        store[key] = entry
    elif entry_strength == old_strength:
        for field, value in entry.items():
            if field not in old or old[field] in (
                    None, "", [], {}):
                old[field] = value
        merge_flags(old, entry)
    else:
        merge_flags(old, entry)


def _clamp_daily(daily: dict) -> dict:
    """Daily counts with correct <= reviewed, always.

    Taking per-field maxima of two daily maps (or trusting a
    hand-edited backup) could produce correct > reviewed, which
    then reads as >100% accuracy everywhere (v3.7.6).
    """
    return {day: {"reviewed": entry["reviewed"],
                  "correct": min(entry["correct"],
                                 entry["reviewed"])}
            for day, entry in daily.items()}


def clean_restore_mode(mode):
    """Restore mode written the way the buttons read.

    合併 / 覆蓋 are the words on the restore sheet, and
    Merge / Overwrite with capitals, full-width letters or
    stray spaces is the same choice; only the exact
    ``merge`` / ``overwrite`` used to count, so the choice
    written as it reads raised "unknown restore mode"
    beside the button that plainly says it (v3.10.544).
    Junk still returns None.  Mobile cleanRestoreMode
    mirrors this."""
    if isinstance(mode, dict):
        _found, mode = _backup_field(
            mode, ("mode", "restore_mode", "還原方式", "方式"))
    elif isinstance(mode, (list, tuple)):
        mode = mode[0] if mode else None
    folded = _backup_fold(mode)
    # v3.10.558: the choice named in plain words --
    # restore merge, Merge（合併）, keep both / 保留兩邊,
    # replace / 取代 -- is the same choice; it raised
    # "unknown restore mode" beside the buttons.
    if folded in ("merge", "mergerestore", "restoremerge",
                  "restorebymerging", "merge(合併)",
                  "合併(merge)", "keepboth", "合併",
                  "合併還原", "還原合併", "保留兩邊",
                  "兩邊都保留"):
        return "merge"
    if folded in ("overwrite", "overwriterestore",
                  "restoreoverwrite",
                  "restorebyoverwriting",
                  "overwrite(覆蓋)", "覆蓋(overwrite)",
                  "replace", "replacerestore", "覆蓋",
                  "覆蓋還原", "還原覆蓋", "取代",
                  "全部取代"):
        return "overwrite"
    return None


def _folders_list(raw):
    """Stored folders as a list, any shape restore reads.

    A {key: folder} map or one bare folder used to merge
    as no folders at all beside the folders it plainly
    holds (v3.10.544)."""
    if isinstance(raw, (list, tuple)):
        return list(raw)
    if isinstance(raw, dict):
        _found, decks = _backup_field(
            raw, ("decks", "members", "牌組", "成員"))
        _found_name, name = _backup_field(
            raw, ("name", "title", "名稱", "資料夾"))
        if _found or (_found_name
                      and _scalar_text(name).strip()):
            return [raw]
        folders = []
        for key, folder in raw.items():
            if isinstance(folder, dict):
                if not _scalar_text(
                        folder.get("id")).strip() \
                        and _scalar_text(key).strip():
                    folder = {**folder, "id": key}
                folders.append(folder)
        return folders
    return []


def _covers_map(raw):
    """Stored deck covers as a map, any shape restore reads.

    A list of {id, color, icon} entries (another app's
    export) used to merge as no covers beside the covers
    it plainly holds (v3.10.544)."""
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, (list, tuple)):
        out = {}
        for entry in raw:
            if not isinstance(entry, dict):
                continue
            _found, key = _backup_field(
                entry, ("id", "deck_id", "deck", "key",
                        "編號", "牌組編號"),
                lambda v: bool(_scalar_text(v).strip()))
            if not _found:
                continue
            _found_cover, cover = _backup_field(
                entry, ("cover", "封面"))
            out[_scalar_text(key).strip()] = \
                cover if _found_cover else entry
        return out
    return {}


def _rekey_stats_by_face(stats: dict) -> dict:
    """Current stats keyed by the card they name (v3.10.558).

    Incoming records re-key from question/answer, current
    records did not: a current record under a legacy key
    beside the same card incoming merged as two records
    for one card, progress split in two.  Mobile
    rekeyStatsByFace mirrors this."""
    out: dict[str, dict] = {}
    for key, entry in stats.items():
        question, answer = entry.get("question"), entry.get("answer")
        if question and answer:
            key = Card(question, answer).id
        if key:
            _keep_stronger(out, key, entry)
    return out


def merge_backup(current_stats: dict, current_daily: dict,
                 backup: dict, *, mode: str = "merge",
                 cards: list[Card] | None = None) -> tuple[dict, dict, dict]:
    """Apply a parsed backup. Returns (stats, daily, settings).

    ``overwrite`` replaces progress wholesale; ``merge`` keeps, per
    card, the record with more reviews (ties: more recent), ORs the
    favourite star, and takes the max daily counts — so restoring
    an older backup never erases newer study.  Records are re-keyed
    from their question/answer when present; when two incoming
    records re-key to the same card the stronger one wins (never
    just the later one), and daily ``correct`` is clamped to
    ``reviewed`` in both modes (v3.7.6).
    """
    # v3.10.544: the mode written the way the buttons
    # read (合併 / 覆蓋 / Merge) is the same choice, and
    # a backup in the alias fields / list / map shapes
    # parse_backup reads merges as the same backup —
    # direct merge used to reject the mode and silently
    # leave the progress, daily, settings and decks
    # behind beside the words that plainly say them.
    cleaned_mode = clean_restore_mode(mode)
    if cleaned_mode is None:
        raise ValueError(_bilingual(
            f"unknown restore mode: {mode}",
            "不支援的還原方式，請選合併或覆蓋"))
    mode = cleaned_mode
    backup = _normalize_backup_data(backup) \
        if isinstance(backup, dict) else {}
    current_stats = _backup_stats_map(current_stats) or {}
    current_daily = _backup_daily_map(current_daily) or {}
    incoming: dict[str, dict] = {}
    raw_incoming = backup.get("stats")
    for key, rec in (raw_incoming.items()
                     if isinstance(raw_incoming, dict) else []):
        if not isinstance(rec, dict):
            continue
        entry = _backup_record_out(_clean_record(rec) or {})
        question, answer = entry.get("question"), entry.get("answer")
        if question and answer:
            key = Card(question, answer).id
        else:
            key = _canonical_stats_key(key)
        if key:
            _keep_stronger(incoming, key, entry)
    if mode == "overwrite":
        # v3.10.16: an empty-shell backup (truncated/hand-made)
        # must not erase existing progress via overwrite.
        if not incoming and not _clean_daily(backup.get("daily")) \
                and not backup.get("decks") \
                and (_clean_stats(current_stats)
                     or _clean_daily(current_daily)):
            raise ValueError(_bilingual(
                "backup is empty; overwrite would erase progress",
                "這個備份是空的，覆蓋還原會清除現有進度，已擋下"))
        # v3.10.25: overwrite replaces only the halves the
        # backup carries; a missing stats/daily keeps the
        # current half instead of erasing it.  Presence comes
        # from parse_backup's flags, or the raw keys for a
        # hand-built backup dict.
        stats_present = backup.get(
            "stats_present", "stats" in backup) or bool(incoming)
        daily_present = backup.get(
            "daily_present", "daily" in backup) or bool(
                _clean_daily(backup.get("daily")))
        stats = incoming if stats_present \
            else _rekey_stats_by_face(
                _clean_stats(current_stats))
        daily = _clamp_daily(_clean_daily(backup.get("daily"))) \
            if daily_present \
            else _clamp_daily(_clean_daily(current_daily))
    else:
        stats = _rekey_stats_by_face(
            _clean_stats(current_stats))
        for key, entry in incoming.items():
            _keep_stronger(stats, key, entry)
        daily = _clean_daily(current_daily)
        for day, new in _clean_daily(backup.get("daily")).items():
            old = _daily_entry(daily, day)
            daily[day] = {
                "reviewed": max(old["reviewed"], new["reviewed"]),
                "correct": max(old["correct"], new["correct"]),
            }
        daily = _clamp_daily(daily)
    settings = canonical_settings(
        _strip_backup_secret_settings(
            backup.get("settings")))
    # v3.10.544: folders as a map / bare folder and
    # covers as a list ride along in the shapes the
    # restore union reads, not dropped beside them.
    if "folders" in settings:
        settings["folders"] = clean_folders(
            _folders_list(settings.get("folders")))
    if "deck_covers" in settings:
        settings["deck_covers"] = clean_deck_covers(
            _covers_map(settings.get("deck_covers")))
    return stats, daily, settings


# ---------------------------------------------------------------------------
# v3.5.0: import CSV/TSV/Anki, deck-text edit/delete, Markdown
# formatting, printable HTML (shared desktop + mobile rules)
# ---------------------------------------------------------------------------

def _import_fold(text) -> str:
    """Look-alike spelling folded for import syntax (v3.10.504).

    An IME left in full-width mode writes the Anki directives,
    the header row and the format name full-width
    (``＃separator：tab``, ``Ｑｕｅｓｔｉｏｎ``, ``ＣＳＶ``), and
    a web copy can glue a zero-width character or a look-alike
    space into them.  None of that was recognised: the header
    row became a fake card, the directive was skipped or
    became data, and a full-width format fell back to sniffing
    (which picks the tab inside an answer over the comma).
    Folding full-width to ASCII, look-alike spaces to a plain
    space and dropping invisibles makes them the same syntax;
    card text itself is never folded.  Mobile importFold
    mirrors this."""
    text = _scalar_text(text)
    text = "".join(ch for ch in text
                   if ch not in "\u200b\u200c\u200d\ufeff")
    text = "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e"
        else " " if ch in ("\u00a0\u1680\u2000\u2001\u2002"
                           "\u2003\u2004\u2005\u2006\u2007"
                           "\u2008\u2009\u200a\u202f\u205f"
                           "\u3000")
        else ch for ch in text)
    return unicodedata.normalize("NFC", text).casefold()


def _import_header_key(cell) -> str:
    """One header cell as its lookup key (v3.10.504).

    v3.10.553: a header written the way a person labels a
    column -- ``1. Question:``, ``question_text``,
    ``Question (front)`` -- is the same header.  Enumeration,
    underscores/hyphens and trailing punctuation are column
    furniture, not part of the name; without this the header
    row became a fake card beside the real ones.
    """
    text = _import_fold(cell).replace("_", " ").replace("-", " ")
    text = " ".join(text.split()).strip(" :：.。")
    text = re.sub(r"^(?:\(\d+\)|\d+[.)、])\s*", "", text)
    return text.strip(" :：.。")


def _import_header_column(cell) -> str:
    """Mapped column for one header cell, or "" (v3.10.553).

    ``Q / 題目`` names the same column twice and
    ``Question (front)`` qualifies it; either spelling alone
    already mapped, together they mapped to nothing and the
    header row imported as a card.  Try the whole cell, the
    part outside parentheses, each parenthetical and each
    slash alternative, in that order.
    """
    key = _import_header_key(cell)
    candidates = [key]
    outside = re.sub(r"\([^)]*\)", " ", key)
    candidates.append(" ".join(outside.split()))
    candidates.extend(_import_header_key(part)
                      for part in re.findall(r"\(([^)]*)\)", key))
    for part in list(candidates):
        candidates.extend(_import_header_key(piece)
                          for piece in part.split("/"))
    for candidate in candidates:
        if candidate in _IMPORT_HEADERS:
            return _IMPORT_HEADERS[candidate]
    return ""


# v3.10.553: the format named the way a browser, a file
# picker or a person names it -- a MIME type
# (text/csv, text/tab-separated-values), "comma-separated"
# or 試算表 -- is the same format.  It used to fall through
# to sniffing, which picks a tab inside an answer over the
# comma the format plainly declared (and vice versa).
_IMPORT_FORMATS = {
    "csv": "csv", "text/csv": "csv",
    "application/csv": "csv",
    "application/vnd.ms-excel": "csv",
    "comma separated": "csv", "comma-separated": "csv",
    "comma separated values": "csv",
    "comma-separated values": "csv",
    "逗號分隔": "csv", "試算表": "csv", "csv file": "csv",
    "tsv": "tsv", "text/tab-separated-values": "tsv",
    "tab separated": "tsv", "tab-separated": "tsv",
    "tab separated values": "tsv",
    "tab-separated values": "tsv",
    "定位鍵分隔": "tsv", "tab 分隔": "tsv", "tsv file": "tsv",
    "anki": "anki", "anki text": "anki",
    "anki plain text": "anki", "txt": "txt",
    "text": "txt", "plain text": "txt", "純文字": "txt",
}


def _import_format_kind(fmt) -> str:
    """Declared import format as csv/tsv/anki/txt or ""."""
    text = _import_fold(fmt).strip().split(";", 1)[0].strip()
    text = text.strip(".").strip()
    if text.endswith(" file"):
        text = text[:-5].strip()
    return _IMPORT_FORMATS.get(text, "")


# v3.10.553: separator / html directive values written the
# way they read -- #separator:\\t, #separator:分號,
# #html:yes / 開啟 -- are the same directive.  They used
# to fail the exact-token check, so the directive line
# itself became a card and the file imported nothing.
_IMPORT_SEPARATOR_VALUES = {
    "tab": "\t", "tab key": "\t", "\\t": "\t",
    "tab鍵": "\t", "定位鍵": "\t", "製表符": "\t",
    "制表符": "\t",
    "comma": ",", ",": ",", "逗號": ",",
    "semicolon": ";", ";": ";", "分號": ";",
    "pipe": "|", "|": "|", "直線": "|", "豎線": "|",
    "space": " ", "空格": " ", "空白": " ",
    "colon": ":", ":": ":", "冒號": ":",
}
_IMPORT_HTML_VALUES = {
    "true": True, "yes": True, "on": True, "1": True,
    "開啟": True, "是": True,
    "false": False, "no": False, "off": False, "0": False,
    "關閉": False, "否": False,
}


_IMPORT_HEADERS = {
    "question": "q", "front": "q", "q": "q", "text": "q", "題目": "q", "問題": "q",
    "word": "q", "term": "q", "vocabulary": "q", "單字": "q", "詞彙": "q",
    "正面": "q", "英文": "q", "english": "q", "單詞": "q", "生字": "q",
    "answer": "a", "back": "a", "a": "a", "back extra": "a", "答案": "a",
    "meaning": "a", "definition": "a", "translation": "a",
    "意思": "a", "解釋": "a", "翻譯": "a", "定義": "a",
    "解答": "a", "背面": "a", "中文": "a", "chinese": "a", "釋義": "a",
    "tags": "tags", "tag": "tags", "標籤": "tags",
    "hint": "hint", "提示": "hint", "example": "hint",
    "sentence": "hint", "例句": "hint",
    # v3.10.553: the other plain names for the same columns
    # (a Prompt/Response or Cue/Target sheet, labels/notes).
    "prompt": "q", "cue": "q", "front side": "q",
    "card front": "q", "question text": "q",
    "response": "a", "target": "a", "back side": "a",
    "card back": "a", "answer text": "a",
    "labels": "tags", "label": "tags", "tag list": "tags",
    "keywords": "tags", "關鍵字": "tags",
    "hints": "hint", "note": "hint", "notes": "hint",
    "備註": "hint", "說明": "hint", "提示欄": "hint",
    # v3.10.567: bookkeeping columns are not card text.
    # Extra columns now land in the hint instead of
    # vanishing (below), so the columns that really are
    # metadata -- our own CSV source column, Anki's
    # guid/deck/notetype and browser-export stats -- are
    # named here and skipped on purpose.
    "source": "ignore", "來源": "ignore", "guid": "ignore",
    "deck": "ignore", "牌組": "ignore", "notetype": "ignore",
    "note type": "ignore", "card type": "ignore",
    "id": "ignore", "uuid": "ignore", "created": "ignore",
    "modified": "ignore", "due": "ignore",
    "interval": "ignore", "ease": "ignore",
    "reviews": "ignore", "lapses": "ignore",
    # v3.10.613: the other columns a vocabulary sheet
    # plainly labels -- pronunciation, part of speech,
    # chapter/page/unit -- are card context, kept as the
    # hint like any extra column, and naming one beside
    # question/answer is header evidence (below).
    "pronunciation": "hint", "phonetic": "hint",
    "音標": "hint", "發音": "hint",
    "part of speech": "hint", "pos": "hint", "詞性": "hint",
    "chapter": "hint", "章節": "hint", "page": "hint",
    "頁碼": "hint", "unit": "hint", "單元": "hint",
    "lesson": "hint", "level": "hint",
}


def _fill_custom_columns(columns: list[str]) -> list[str]:
    """Custom Anki note types name fields freely (Word/Meaning/
    Example, or anything).  When #columns maps neither side,
    field order is the note order: first field asks, second
    answers, third is a hint/example.  When exactly one side
    mapped, the first unknown field is the other side.  Known
    Front/Back plus unknown metadata columns stay untouched
    (v3.10.384)."""
    columns = list(columns)
    unknown = [i for i, key in enumerate(columns) if not key]
    if "q" not in columns and "a" not in columns:
        for key in ("q", "a", "hint"):
            if unknown and key not in columns:
                columns[unknown.pop(0)] = key
    elif "q" not in columns and unknown:
        columns[unknown[0]] = "q"
    elif "a" not in columns and unknown:
        columns[unknown[0]] = "a"
    return columns


_IMPORT_VOID_TAGS = frozenset(
    "br img hr meta link input col wbr source".split())
_IMPORT_KNOWN_TAGS = frozenset(
    "a abbr b blockquote body br code div em font h1 h2 h3 h4 h5 "
    "h6 head html i img li ol p pre s small span strong sub sup "
    "table tbody td th thead tr u ul hr meta link input col wbr "
    "source ruby rt rp".split())
_IMPORT_TAG_NAME_RE = re.compile(r"</?([A-Za-z][A-Za-z0-9-]*)")


def _strip_import_html(text: str) -> str:
    """Strip HTML tags from an import field, linear time.

    The old ``<[^>]+>`` regex was quadratic on ``"<" * 100000``
    and ate inequalities: ``a<b>c`` became ``ac``.  A bare
    opening tag flanked by alphanumerics on both sides with no
    closing counterpart is math, not markup, and stays literal;
    real Anki markup (``<b>A</b>``, ``<div>``, ``<br>``,
    attributed/self-closing tags) is stripped as before.
    """
    if "<" not in text or ">" not in text:
        return text
    candidates: list[tuple] = []  # start,end,name,closing,attrs,selfclose
    pos = 0
    next_gt = text.find(">", pos)
    while True:
        start = text.find("<", pos)
        if start < 0 or next_gt < 0:
            break
        if start > next_gt:
            next_gt = text.find(">", start)
            if next_gt < 0:
                break
        if text.startswith("<!--", start):
            end = text.find("-->", start + 4)
            if end < 0:
                break
            candidates.append((start, end + 3, "", False, True, True))
            pos = end + 3
            continue
        if text.startswith("<!", start) or text.startswith("<?", start):
            candidates.append((start, next_gt + 1, "", False,
                               True, True))
            pos = next_gt + 1
            continue
        match = _IMPORT_TAG_NAME_RE.match(text, start)
        if not match:
            pos = start + 1
            continue
        after_name = match.end()
        if after_name < len(text) and not (
                text[after_name].isspace()
                or text[after_name] in "/>"):
            pos = start + 1
            continue
        inner_lt = text.find("<", after_name, next_gt)
        if inner_lt >= 0:
            # Not a tag: resume at the inner '<', which may be.
            pos = inner_lt
            continue
        attrs = text[after_name:next_gt].strip()
        candidates.append((
            start, next_gt + 1, match.group(1).lower(),
            text[start + 1:start + 2] == "/",
            bool(attrs.strip("/")), attrs.endswith("/")))
        pos = next_gt + 1
    if not candidates:
        return text
    opening = {name for _s, _e, name, closing, _a, _sc
               in candidates if name and not closing}
    closing_names = {name for _s, _e, name, closing, _a, _sc
                     in candidates if name and closing}
    out: list[str] = []
    pos = 0
    for start, end, name, closing, has_attrs, self_closing \
            in candidates:
        out.append(text[pos:start])
        replacement = None  # None = keep literal
        if not name:
            replacement = ""
        elif name == "br" and not closing:
            replacement = "\n"
        elif closing and name in ("div", "p", "li"):
            replacement = "\n"
        elif closing:
            if name in _IMPORT_KNOWN_TAGS or name in opening:
                replacement = ""
        elif self_closing or has_attrs \
                or name in _IMPORT_VOID_TAGS \
                or name in closing_names:
            replacement = ""
        else:
            before = text[start - 1] if start > 0 else ""
            after = text[end] if end < len(text) else ""
            if not (before.isalnum() and after.isalnum()):
                replacement = ""
        out.append(text[start:end] if replacement is None
                   else replacement)
        pos = end
    out.append(text[pos:])
    return "".join(out)


def _clean_import_field(text: str, html: bool = True) -> str:
    """Anki/CSV field cleanup: <br> -> newline, HTML stripped.

    Also undoes the CSV formula-escape apostrophe our own export
    adds (``'=SUM(...)`` -> ``=SUM(...)``) so a round-trip keeps
    the card text exact; a genuine leading apostrophe before
    anything else is untouched.
    """
    # v3.10.2: imported fields never carry display-unsafe
    # controls / bidi overrides into rendered cards.
    text = _display_safe(strip_bom(text or ""))
    if not html:
        # #html:false — literal text, entities included.
        return _csv_unescape_cell(text.strip()).strip()
    # v3.10.567: Anki media syntax is not card text.  A
    # [sound:...] reference stayed literal in the question
    # (the audio itself is not imported, like .apkg media),
    # and an <img alt="cat"> lost its alt text with the tag,
    # so the row was skipped as an empty question although
    # the field plainly said what the picture shows.
    if "[sound:" in text.lower():
        text = re.sub(r"\[sound:[^\]\n]*\]", "", text,
                      flags=re.IGNORECASE)
    if "<img" in text.lower():
        def _img_alt(match):
            alt = re.search(
                r"alt\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))",
                match.group(0), re.IGNORECASE)
            if not alt:
                return ""
            return next(g for g in alt.groups()
                        if g is not None)
        text = re.sub(r"<img\b[^>]*>", _img_alt, text,
                      flags=re.IGNORECASE)
    if "&" not in text and "<" not in text:
        # Plain field (v3.8.5): no HTML to strip, no entity
        # to unescape; only trim + formula-unescape remain.
        return _csv_unescape_cell(text.strip()).strip()
    # CSV-unescape before HTML-unescape (v3.8.3): the Anki
    # exporter writes a genuine leading "'=..." quote as
    # &#39;, which must only become an apostrophe after the
    # formula-escape strip has passed, or it would be eaten
    # as if it were the escape itself.
    cleaned = _strip_import_html(text).strip()
    cleaned = _csv_unescape_cell(cleaned)
    return _html.unescape(cleaned).strip()


_IMPORT_TRAILING_TAG_RE = re.compile(
    r"\s#([^\W_][\w\-/]*)\s*$", re.UNICODE)


def _import_question(question: str) -> tuple[str, list[str]]:
    """Trailing inline #tags from the question's first line.

    Only trailing tags are harvested (``apple #fruit``), so a
    question that starts with ``#`` (``#tag question``) or a
    ``#hashtag`` line inside a multi-line field round-trips
    exactly instead of being eaten as a tag/comment.  A
    question that is only a hashtag stays a question instead
    of becoming an empty card (v3.7.2 QA).
    """
    lines = question.split("\n")
    first = lines[0].rstrip()
    tags: list[str] = []
    while True:
        # Same tag rule as the deck parser (v3.7.7): Chinese
        # tags harvest, a purely numeric #123 stays text.
        match = _IMPORT_TRAILING_TAG_RE.search(first)
        if not match or not _is_tag_name(match.group(1)) \
                or not first[:match.start()].strip():
            break
        tags.append(match.group(1).lower())
        first = first[:match.start()].rstrip()
    cleaned = "\n".join([first] + lines[1:]).strip()
    if not cleaned:
        return question.strip(), []
    return cleaned, list(reversed(tags))


def _parse_import_tags(text: str) -> list[str]:
    # v3.10.504: full-width separators split like plain ones
    # (parse_tag_input already did; the import tags column
    # glued "fruit，food；red" into one tag nobody could
    # filter by, while the phone split it).
    parts = re.split(r"[;,\s，、；｜]+",
                     _csv_unescape_cell((text or "").strip()))
    return sorted({tag for p in parts
                   if (tag := _clean_tag_name(p))})


# Import caps (v3.7.7): one import lands at most this many
# cards — the same ceiling share packs use — and reports the
# cut in warnings instead of silently swallowing a giant paste
# (or building an unbounded warnings list from it).
IMPORT_MAX_CARDS = SHARE_MAX_CARDS
_IMPORT_MAX_WARNINGS = 100


def _count_noun(count, singular: str, plural: str = "") -> str:
    # v3.10.563: direct count copy reads the count it shows
    # ("1 warning", not "1 warning(s)").
    return singular if count == 1 else (plural or singular + "s")


def _cap_import_warnings(warnings: list[str]) -> list[str]:
    if len(warnings) <= _IMPORT_MAX_WARNINGS:
        return warnings
    suppressed = len(warnings) - _IMPORT_MAX_WARNINGS
    return warnings[:_IMPORT_MAX_WARNINGS] + [
        f"... and {suppressed} more {_count_noun(suppressed, 'warning')} suppressed"
        f"（另有 {suppressed} 則警告未顯示）"]

# Warning kinds import_summary recognises, keyed on the stable
# English lead every import warning starts with (v3.7.9 shape).
_IMPORT_WARNING_KINDS = (
    ("duplicate", "duplicate question skipped"),
    ("empty", "skipped (empty"),
    ("no_separator", "skipped (no term separator)"),
    ("truncated", "import truncated at"),
    ("failed", "import failed"),
    ("failed", "separator must not be empty"),
    ("failed", "separators must differ"),
)


def _warning_texts(warnings) -> list[str]:
    """Warning rows as text; junk containers heal (v3.8.1).

    A bare string is one warning (not its characters), Issue
    rows contribute their message, other scalars their text;
    containers/None contribute nothing."""
    if isinstance(warnings, str):
        return [warnings] if warnings.strip() else []
    texts = []
    for warning in _as_cards(warnings):
        if isinstance(warning, Issue):
            texts.append(warning.message)
        elif isinstance(warning, str):
            texts.append(warning)
        elif _scalar_text(warning):
            texts.append(_scalar_text(warning))
    return texts


def import_summary(cards, warnings) -> dict:
    """Structured result of one import, for UI feedback (v3.8.1).

    Takes exactly what :func:`parse_import_text` /
    :func:`parse_quizlet_text` return and answers the questions
    an import sheet/toast actually asks, without re-parsing
    warning prose in every UI:

    * counts — ``imported``, ``skipped`` (``duplicates`` +
      ``empty`` + ``no_separator``), ``not_imported`` (rows left
      behind by the ``IMPORT_MAX_CARDS`` cap), ``warning_count``
      and ``suppressed_warnings`` (warnings past the display
      cap, whose kinds are therefore not in the breakdown);
    * shape — ``tags`` (sorted, de-duplicated), ``tag_count``,
      ``with_hint``, ``cloze`` among the imported cards;
    * verdict — ``ok`` (something landed), ``clean`` (landed
      with no warnings at all), ``failed`` (the import itself
      failed: unparseable file / bad separators), ``truncated``;
    * copy — ``headline_en`` / ``headline_zh`` and the combined
      bilingual ``message`` (English lead + Chinese, the same
      shape as the warnings themselves), plus a ``detail_en`` /
      ``detail_zh`` breakdown line ("" when there is nothing to
      break down).

    Junk ``cards``/``warnings`` heal like everywhere else: only
    real cards count, a bare warning string is one warning.
    """
    imported_cards = _only_cards(cards)
    texts = _warning_texts(warnings)
    counts = {"duplicate": 0, "empty": 0, "no_separator": 0,
              "other": 0, "other_skipped": 0}
    not_imported = 0
    suppressed = 0
    truncated = False
    failed = False
    for text in texts:
        # v3.10.539: the .apkg parser and the already-in-decks
        # dedup report skips in bulk ("5 duplicate note(s)
        # skipped"), and the cap / unreadable-collection
        # warnings have their own leads.  None of those matched
        # the per-row kinds, so the preview summary said
        # skipped=0 / not truncated / not failed beside
        # warnings plainly saying otherwise.  Anchored at the
        # lead, like the per-row kinds, so a skipped question
        # that merely reads like one cannot reclassify.
        bulk = re.match(
            r"(\d+) (duplicate notes? skipped|"
            r"cards? already in your decks skipped|"
            r"notes? with empty question/answer skipped|"
            r"image-only cards? skipped|"
            r"image-occlusion notes? skipped|"
            r"duplicate note\(s\) skipped|"
            r"card\(s\) already in your decks skipped|"
            r"note\(s\) with empty question/answer skipped|"
            r"image-only card\(s\) skipped|"
            r"image-occlusion note\(s\) skipped)\b", text)
        if bulk:
            amount = int(bulk.group(1))
            lead = bulk.group(2)
            if lead.startswith(("duplicate", "card")):
                counts["duplicate"] += amount
            elif lead.startswith("note") and "with empty" in lead:
                counts["empty"] += amount
            else:
                counts["other_skipped"] += amount
            continue
        if re.match(r"\.\.\. ?and \d+ more warnings?\b", text):
            kind = "suppressed"
        elif text.startswith(("import capped at ",
                              "only first ")):
            kind = "truncated"
        elif text.startswith(("cannot read .apkg collection",
                              "apkg collection too large")):
            kind = "failed"
        else:
            kind = next(
                (name for name, lead in _IMPORT_WARNING_KINDS
                 if text.startswith(lead) or f": {lead}" in text),
                "other")
        if kind in counts:
            counts[kind] += 1
        elif kind == "truncated":
            truncated = True
            match = re.search(r";\s*(\d+) more", text)
            if match:
                not_imported += int(match.group(1))
        elif kind == "suppressed":
            match = re.search(r"and (\d+) more warning", text)
            if match:
                suppressed += int(match.group(1))
        elif kind == "failed":
            failed = True
    imported = len(imported_cards)
    skipped = (counts["duplicate"] + counts["empty"]
               + counts["no_separator"]
               + counts["other_skipped"])
    tags = sorted({tag for card in imported_cards
                   for tag in card.tags if isinstance(tag, str)})
    if failed:
        headline_en = "Import failed — nothing was imported"
        headline_zh = "匯入失敗，沒有匯入任何卡片"
    elif imported and not texts:
        headline_en = f"Imported {imported} {_count_noun(imported, 'card')}"
        headline_zh = f"已匯入 {imported} 張卡"
    elif imported:
        headline_en = f"Imported {imported} {_count_noun(imported, 'card')}"
        headline_zh = f"已匯入 {imported} 張卡"
        if skipped:
            headline_en += f"; {skipped} skipped"
            headline_zh += f"，略過 {skipped} 列"
        if truncated and not_imported:
            headline_en += f"; {not_imported} not imported (cap)"
            headline_zh += f"，還有 {not_imported} 列未匯入（已達上限）"
        elif truncated:
            # Cap hit with no count of what is left (the .apkg
            # cap): say the cap, never "0 not imported".
            headline_en += "; import cap reached"
            headline_zh += "，已達匯入上限"
    elif skipped or truncated:
        headline_en = "No cards imported"
        headline_zh = "沒有匯入任何卡片"
        if skipped:
            headline_en += f"; {skipped} skipped"
            headline_zh += f"，略過 {skipped} 列"
    else:
        headline_en = "No cards found to import"
        headline_zh = "找不到可匯入的卡片"
    detail_parts_en: list[str] = []
    detail_parts_zh: list[str] = []
    if counts["duplicate"]:
        detail_parts_en.append(
            f"{counts['duplicate']} {_count_noun(counts['duplicate'], 'duplicate')}")
        detail_parts_zh.append(f"重複 {counts['duplicate']} 列")
    if counts["empty"]:
        detail_parts_en.append(f"{counts['empty']} empty")
        detail_parts_zh.append(f"題目或答案是空的 {counts['empty']} 列")
    if counts["no_separator"]:
        detail_parts_en.append(
            f"{counts['no_separator']} without a separator")
        detail_parts_zh.append(
            f"找不到分隔符號 {counts['no_separator']} 列")
    if counts["other_skipped"]:
        detail_parts_en.append(
            f"{counts['other_skipped']} photo/cover-only")
        detail_parts_zh.append(
            f"純照片／遮擋 {counts['other_skipped']} 列")
    if counts["other"]:
        detail_parts_en.append(
            f"{counts['other']} other {_count_noun(counts['other'], 'warning')}")
        detail_parts_zh.append(f"其他警告 {counts['other']} 則")
    if suppressed:
        detail_parts_en.append(
            f"{suppressed} more {_count_noun(suppressed, 'warning')} not shown")
        detail_parts_zh.append(f"另有 {suppressed} 則警告未顯示")
    return {
        "imported": imported,
        "skipped": skipped,
        "duplicates": counts["duplicate"],
        "empty": counts["empty"],
        "no_separator": counts["no_separator"],
        "other_skipped": counts["other_skipped"],
        "other_warnings": counts["other"],
        "not_imported": not_imported,
        "warning_count": len(texts),
        "suppressed_warnings": suppressed,
        "truncated": truncated,
        "failed": failed,
        "ok": imported > 0 and not failed,
        "clean": imported > 0 and not texts,
        "tags": tags,
        "tag_count": len(tags),
        "with_hint": sum(1 for c in imported_cards if c.hint),
        "cloze": sum(1 for c in imported_cards if c.cloze),
        "headline_en": headline_en,
        "headline_zh": headline_zh,
        "message": _bilingual(headline_en, headline_zh),
        "detail_en": ", ".join(detail_parts_en),
        "detail_zh": "、".join(detail_parts_zh),
    }


def _anki_cloze_convert(text: str) -> str:
    """{{c1::x::hint}} -> {{x}}, linear scan (the regex was
    quadratic on unclosed-marker floods)."""
    if "{{c" not in text:
        return text
    out, pos = [], 0
    while True:
        start = text.find("{{c", pos)
        if start < 0:
            out.append(text[pos:])
            break
        i = start + 3
        while i < len(text) and text[i].isdigit():
            i += 1
        if i == start + 3 or not text.startswith("::", i):
            out.append(text[pos:start + 3])
            pos = start + 3
            continue
        end = text.find("}}", i + 2)
        if end < 0:
            out.append(text[pos:])
            break
        inner = text[i + 2:end]
        content = inner.split("::", 1)[0]
        out.append(text[pos:start])
        out.append("{{" + content + "}}")
        pos = end + 2
    return "".join(out)


def parse_apkg(path) -> tuple[list[Card], list[str]]:
    """Parse an Anki .apkg package into cards (stdlib only).

    Reads collection.anki21/anki2 (SQLite) from the zip,
    takes each note's first two fields as Q/A and its tags;
    Anki cloze {{c1::x}} becomes CardMark {{x}}. Media files
    are not extracted (noted in warnings). Never executes
    anything from the package.
    """
    warnings: list[str] = []
    cards: list[Card] = []
    try:
        archive = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile):
        return [], ["not a valid .apkg file "
                    "（不是有效的 .apkg 檔）"]
    names = archive.namelist()
    db_name = next((n for n in ("collection.anki21",
                                "collection.anki2")
                    if n in names), None)
    if "collection.anki21b" in names and \
            db_name != "collection.anki21":
        # Modern Anki: anki21b is zstd (no stdlib decoder on
        # supported Pythons) and collection.anki2 beside it is
        # a dummy "please update" deck.  Refuse clearly instead
        # of importing the placeholder as a real card.
        archive.close()
        return [], ["modern .apkg (collection.anki21b) is not "
                    "readable here; re-export from Anki with "
                    "'Support older Anki versions' enabled "
                    "（新版 .apkg 需在 Anki 匯出時勾選支援舊版）"]
    if db_name is None:
        return [], ["no Anki collection inside .apkg "
                    "（.apkg 內找不到 Anki 資料庫）"]
    media = [n for n in names if n not in (db_name, "media")
             and not n.endswith("/")]
    tmp = None
    try:
        info = archive.getinfo(db_name)
        if info.file_size > 512 * 1024 * 1024:
            return [], ["apkg collection too large "
                        "（.apkg 資料庫過大）"]
        with tempfile.NamedTemporaryFile(
                suffix=".anki2", delete=False) as handle:
            with archive.open(db_name) as src:
                remaining = 512 * 1024 * 1024
                while True:
                    chunk = src.read(1024 * 1024)
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise OSError("apkg collection too large")
                    handle.write(chunk)
            tmp = handle.name
        conn = sqlite3.connect(f"file:{tmp}?mode=ro", uri=True)
        try:
            total_notes = conn.execute(
                "SELECT COUNT(*) FROM notes").fetchone()[0]
            rows = conn.execute(
                "SELECT flds, tags FROM notes ORDER BY rowid "
                "LIMIT ?",
                (IMPORT_MAX_CARDS * 20,)).fetchall()
            if total_notes > len(rows):
                # Duplicates/empties early in a huge package
                # used to silently starve valid later notes
                # (v3.10.384): scan wider and disclose.
                warnings.append(
                    f"only first {len(rows)} of {total_notes} "
                    "notes scanned "
                    "（筆記過多，僅掃描前段）")
        finally:
            conn.close()
    except (OSError, sqlite3.Error, KeyError) as exc:
        return [], [f"cannot read .apkg collection: {exc} "
                    "（讀不到 .apkg 資料庫）"]
    finally:
        archive.close()
        if tmp:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    seen: set[str] = set()
    skipped = {"empty": 0, "duplicate": 0, "image": 0,
               "occlusion": 0}
    for flds, tags in rows:
        fields = str(flds or "").split("\x1f")
        raw_q = fields[0] if fields else ""
        raw_a = fields[1] if len(fields) > 1 else ""
        if "image-occlusion:" in raw_q.lower():
            # Anki Image Occlusion notes reference media we do
            # not extract; importing the rect spec as a cloze
            # answer is garbage.  Skip and count (v3.10.384).
            skipped["occlusion"] += 1
            continue
        question = _clean_import_field(raw_q)
        answer = _clean_import_field(raw_a)
        if (not question and "<img" in raw_q.lower()) or \
                (not answer and "<img" in raw_a.lower()):
            skipped["image"] += 1
            continue
        question = _anki_cloze_convert(question)
        answer = _anki_cloze_convert(answer)
        extra = [_clean_import_field(f) for f in fields[2:]]
        hint = "\n".join(e for e in extra if e)
        contents = [content.strip()
                    for _start, _end, content
                    in _cloze_spans(question)
                    if not content.strip().lower()
                    .startswith("occ:")]
        cloze_card = bool(contents)
        if cloze_card:
            # v3.10.598: an answer that is exactly the
            # cloze contents joined ("Paris; Lyon") is
            # the answer, not a Back Extra hint.
            if answer and "{{" not in answer \
                    and answer not in question \
                    and [part.strip() for part in
                         answer.split(";")] != contents:
                hint = (hint + "\n" + answer).strip() \
                    if hint else answer
            answer = "; ".join(contents)
            question = _mask_cloze_preserving_occ(question)
        if not question or not answer:
            skipped["empty"] += 1
            continue
        key = normalize_question(question)
        if key and key in seen:
            skipped["duplicate"] += 1
            continue
        if key:
            seen.add(key)
        tag_list = [tag for tag in str(tags or "").split()
                    if tag]
        cards.append(Card(question=question, answer=answer,
                          tags=tag_list, hint=hint,
                          cloze=cloze_card))
        if len(cards) >= IMPORT_MAX_CARDS:
            warnings.append(
                f"import capped at {IMPORT_MAX_CARDS} cards "
                "（匯入已達上限）")
            break
    if media:
        warnings.append(
            f"{len(media)} media {_count_noun(len(media), 'file')} in .apkg not imported "
            "（.apkg 內的媒體檔未匯入）")
    _skip_labels = {
        "occlusion": ("image-occlusion note",
                      "（圖片遮擋筆記已略過）"),
        "image": ("image-only card", "（純圖片卡已略過）"),
        "empty": ("note with empty question/answer",
                  "（題目或答案為空的筆記已略過）"),
        "duplicate": ("duplicate note", "（重複筆記已略過）"),
    }
    for kind in ("occlusion", "image", "empty", "duplicate"):
        if skipped[kind]:
            noun, zh = _skip_labels[kind]
            if kind == "empty":
                noun = ("note" if skipped[kind] == 1 else "notes") \
                    + " with empty question/answer"
            else:
                noun = _count_noun(skipped[kind], noun)
            warnings.append(
                f"{skipped[kind]} {noun} skipped {zh}")
    return cards, warnings


def _sniff_import_separator(body_lines, default: str) -> str:
    """Separator actually used in the file (v3.10.429).

    A .csv saved by Excel in many locales is semicolon-
    separated, some tools export pipe-separated text, and
    a comma-separated .txt / tab-separated .csv simply
    has the wrong extension.  The extension alone forced
    comma/tab, so such a file imported zero cards and
    every row was misreported as "empty answer".  When
    the expected separator never appears in the first
    data lines but another separator leads them (first
    line, and at least half the sample), that is the
    separator; a broken later row then warns on its own
    instead of sinking the whole file.  A file that
    really uses the expected separator is untouched, even
    if answers contain semicolons."""
    # v3.10.582: a separator inside a quoted field is card
    # text, not the file's separator.  A semicolon file
    # whose quoted questions contain commas (or a comma
    # file whose quoted questions contain tabs) read as
    # "the expected separator is present", sniffing never
    # ran, and every row was skipped as an empty answer.
    # Judge separators only outside double quotes ("" is
    # an escaped quote; an unclosed quote runs to line end).
    def outside_quotes(line: str) -> str:
        out, i = [], 0
        while i < len(line):
            if line[i] == '"':
                i += 1
                while i < len(line):
                    if line[i] == '"':
                        if line[i + 1:i + 2] == '"':
                            i += 2
                            continue
                        i += 1
                        break
                    i += 1
            else:
                out.append(line[i])
                i += 1
        return "".join(out)
    sample = [outside_quotes(ln)
              for ln in body_lines if ln.strip()][:5]
    if not sample or any(default in ln for ln in sample):
        return default
    # v3.10.461: the extension can simply be wrong about
    # comma vs tab too — a comma-separated .txt (Quizlet
    # comma export) or a tab-separated .csv used to import
    # zero cards misreported as empty answers, exactly
    # like the semicolon/pipe files above.  Among the
    # separators that lead the sample, the one appearing
    # first in the first line wins: the real separator
    # sits between question and answer, while punctuation
    # inside an answer ("apple,蘋果;好吃" /
    # "apple;蘋果,好吃") comes after it.
    eligible = []
    # v3.10.504: a separator typed full-width (apple，蘋果 /
    # apple；蘋果) is the same separator; it imported zero
    # cards misreported as empty answers.
    for candidate in ("\t", ",", ";", "|", "，", "；", "｜"):
        if candidate == default:
            continue
        hits = sum(candidate in ln for ln in sample)
        if candidate in sample[0] and hits * 2 >= len(sample):
            eligible.append(
                (sample[0].index(candidate), candidate))
    if eligible:
        return min(eligible)[1]
    return default


def parse_import_text(text: str, fmt: str | None = None,
                      source: str = "<import>",
                      existing: list[Card] | None = None,
                      ) -> tuple[list[Card], list[str]]:
    """Parse CSV / TSV / Anki plain-text export into cards.

    * ``#`` comment lines are skipped; Anki ``#separator:tab`` /
      ``#columns:Front\\tBack\\tTags`` headers are honoured.
    * A header row (question/answer/tags/hint, Front/Back, 題目/答案…)
      maps columns by name; otherwise columns are positional
      Q, A, Tags, Hint.
    * Quoted fields (embedded commas/newlines) work via csv.
    * Trailing inline ``#tags`` in the question harvest only
      when the file has no tags column; with one (our own CSV /
      Anki exports included) the question is literal, so
      ``apple #fruit`` round-trips as question text (v3.7.8).
    * Rows with an empty question or answer are skipped with a
      warning; duplicate questions (normalized, also against
      ``existing``) are skipped with a warning — first one wins.
    * At most ``IMPORT_MAX_CARDS`` cards land; hitting the cap
      stops the import with a warning naming the rows left
      behind (v3.7.7).
    Returns ``(cards, warnings)``.  Warnings are bilingual
    (v3.7.9): a stable English lead naming the row and reason,
    then a Chinese explanation with what to fix — UIs show them
    verbatim, so both audiences can act on them.
    """
    # v3.10.553: NEL / line / paragraph separators copied
    # from a web page are line breaks too; they glued two
    # rows into one card with the second question as a tag.
    raw = strip_bom(text or "").replace("\r\n", "\n") \
        .replace("\r", "\n").replace("\u0085", "\n") \
        .replace("\u2028", "\n").replace("\u2029", "\n")
    separator = None
    columns: list[str] | None = None
    columns_explicit = False   # #columns directive or header row
    directive_seen = False     # an Anki #directive was read
    special_columns: dict[int, str] = {}
    html_fields = True
    global_tags: list[str] = []
    # Only leading Anki directive lines are headers.  The old
    # scan dropped every '#' line anywhere, losing #-initial
    # cards and '#' lines inside quoted multi-line fields.
    all_lines = raw.split("\n")
    body_start = 0
    directive_re = re.compile(
        r"#\s*(separator|html|columns|tags|tags column|notetype column|"
        r"deck column|guid column|deck|notetype)\s*:(.*)$",
        re.IGNORECASE)
    while body_start < len(all_lines):
        stripped = all_lines[body_start].strip()
        if not stripped:
            body_start += 1
            continue
        # v3.10.504: directives match on the folded spelling,
        # so ＃separator：ｔａｂ / #ｃｏｌｕｍｎｓ：… / a
        # zero-width glued into the name are the same header;
        # the values read from the fold too (column names,
        # global tags and tokens all fold the same way).
        folded = _import_fold(stripped)
        # v3.10.567: Excel writes its separator as a first
        # "sep=;" line.  It was read as a data row (skipped
        # with an empty-answer warning) and the separator
        # was sniffed instead, which picks a comma inside
        # an answer over the declared semicolon and splits
        # every card in the wrong place.  The declared
        # separator wins; a "sep=banana" card stays data.
        # v3.10.582: the same declaration quoted or spelled
        # out -- sep=";" / sep=';' / sep=tab / sep=comma --
        # is the same line; it used to become a fake card
        # (sep=") or a skipped row and sniffing took over.
        sep_declared = re.fullmatch(
            r"\s*(?:sep|ｓｅｐ)\s*[=＝]\s*[\"']?"
            r"(\\t|\t|[,;|，；｜]|tab|comma|semicolon|pipe)"
            r"[\"']?\s*",
            all_lines[body_start], re.IGNORECASE)
        if sep_declared and separator is None:
            value = sep_declared.group(1).lower()
            separator = {"\\t": "\t", "\t": "\t",
                         "tab": "\t", "comma": ",",
                         "semicolon": ";", "pipe": "|",
                         }.get(value, value)
            body_start += 1
            continue
        directive = directive_re.match(folded)
        if not directive:
            # v3.10.384: a leading # comment (no delimiter) is
            # skipped, not data — it used to stop the scan and
            # poison separator detection ("# comment" + TSV
            # rows imported zero cards).  A # line carrying a
            # tab/comma is a #-initial card and stays data.
            if folded.startswith("#") and "\t" not in folded \
                    and "," not in folded:
                body_start += 1
                continue
            break
        name, value = directive.group(1).lower(), directive.group(2)
        # A card whose question merely starts like a directive
        # ("#separator:tab\tanswer") is data, not a header:
        # real directive values are exact tokens / column lists.
        value_stripped = value.strip()
        # v3.10.597: a directive value written quoted --
        # #separator:"tab" / #html:'false' / #tags:"fruit" /
        # #columns:"Front,Back" / #tags column:"3" -- is the
        # same directive (the sep= line learned this in
        # v3.10.582).  It used to fail the exact-token check,
        # so the directive became a card and the file
        # imported nothing, or the tags kept their quotes.
        # Only one matching pair around the whole value is
        # stripped, so a directive-looking card whose value
        # runs on into the answer stays data.
        if len(value_stripped) >= 2 and \
                value_stripped[0] in "\"'" and \
                value_stripped[-1] == value_stripped[0]:
            value = value_stripped[1:-1]
            value_stripped = value.strip()
        if name == "separator" and \
                value_stripped not in _IMPORT_SEPARATOR_VALUES:
            break
        if name == "html" and \
                value_stripped not in _IMPORT_HTML_VALUES:
            break
        if name.endswith("column") and name != "columns" \
                and not value_stripped.isdigit():
            break
        if name in ("deck", "notetype", "tags") and "\t" in value:
            break
        if name == "separator":
            separator = _IMPORT_SEPARATOR_VALUES.get(
                value_stripped, separator)
        elif name == "html":
            html_fields = _IMPORT_HTML_VALUES[value_stripped]
        elif name == "tags":
            global_tags = _parse_import_tags(value_stripped)
        elif name.endswith("column") and name != "columns":
            index = int(value_stripped[:6]) - 1 \
                if len(value_stripped) <= 6 else -1
            if 0 <= index < 64:
                special_columns[index] = \
                    "tags" if name == "tags column" else "ignore"
        elif name == "columns":
            # v3.10.553: #columns:Front|Back|Tags names the
            # same columns; pipe was not a split point, so
            # the whole list read as one unknown column.
            # v3.10.597: #columns:Front\tBack names the same
            # columns (the separator value already read \t);
            # the whole list read as one unknown column and
            # the file imported nothing.
            names = re.split(r"\\t|[\t,;|]", value)
            columns = _fill_custom_columns(
                [_import_header_column(n) for n in names])
            columns_explicit = True
        directive_seen = True
        body_start += 1
    body_lines = all_lines[body_start:]
    # v3.10.504: a format typed full-width (ＣＳＶ, ．ｃｓｖ)
    # or with a trailing dot is the same format (the export
    # side learned this in v3.10.503); sniffing alone picked
    # the tab inside an answer over the real comma.
    fmt = _import_format_kind(fmt)
    if separator is None:
        if fmt in ("tsv", "anki", "txt"):
            separator = "\t"
        elif fmt == "csv":
            separator = ","
        else:
            first = next((ln for ln in body_lines if ln.strip()), "")
            separator = "\t" if "\t" in first else ","
        # v3.10.429: semicolon/pipe files (Excel locales)
        # sniff past the extension's assumed separator.
        separator = _sniff_import_separator(body_lines, separator)
    # v3.7.2: a field past csv's 128 KiB default used to raise
    # _csv.Error past every UI handler and crash the import.
    # Raise the cap for this parse, then restore it; a still-huge
    # field degrades to a warning + no cards, never a crash.
    old_limit = csv.field_size_limit()
    try:
        csv.field_size_limit(max(old_limit, 16 * 1024 * 1024))
        reader = csv.reader(io.StringIO("\n".join(body_lines)),
                            delimiter=separator)
        rows = [row for row in reader
                if any(cell.strip() for cell in row)]
    except csv.Error as exc:
        return [], [f"import failed: {exc}"
                    "（匯入失敗：檔案內容無法解析，"
                    "請確認它是 CSV/TSV 文字檔）"]
    finally:
        csv.field_size_limit(old_limit)
    warnings: list[str] = []
    # v3.10.614: a file that opened with Anki directives
    # (#separator / #html / #tags column ...) normally has
    # no header row -- the directives are the header, and
    # the first row is a note.  Header detection still ate
    # it when the note read header-ish: our own Anki export
    # of a q / a card tagged a/b (or source, hint, tags)
    # mapped to q/a/a (the slash alternative) or
    # q/a/ignore and vanished on re-import, tags of the
    # next card too.  With directives, only a full-name
    # header with distinct roles (Front/Back/Tags) still
    # counts; a q/a row is a card.
    if rows and columns is None:
        header = [_import_header_column(c) for c in rows[0]]
        if directive_seen:
            mapped = [h for h in header if h]
            if len(set(mapped)) != len(mapped) or any(
                    _import_header_key(c) in ("q", "a")
                    for c in rows[0]):
                header = []
        # v3.10.16: a 2-column question,answer first row is
        # indistinguishable from a vocabulary card — treat it
        # as data.  Headers need >=3 columns (our export has 5).
        # v3.10.20: require >=3 mapped header cells — a first
        # card literally q/a (Anki rows are always 3 cells)
        # was silently eaten as a header.
        # v3.10.613: a named metadata column (source/id/
        # guid/deck...) beside question/answer is header
        # evidence too -- it was not counted, so a
        # question,answer,source sheet imported its header
        # as a fake card and turned every source value
        # into a tag.
        if "q" in header and "a" in header and \
                sum(1 for h in header
                    if h in ("q", "a", "tags", "hint",
                             "ignore")) >= 3:
            columns = header
            columns_explicit = True
            rows = rows[1:]
    if special_columns:
        width = max([len(columns or []),
                     max(special_columns) + 1]
                    + [len(row) for row in rows])
        if columns is None:
            # Anki regular fields in order; special columns
            # (notetype/deck/guid/tags) are not note fields.
            columns = [""] * width
            regular = iter(["q", "a", "hint"])
            for index in range(width):
                if index in special_columns:
                    columns[index] = special_columns[index]
                else:
                    columns[index] = next(regular, "")
        else:
            columns = list(columns) + [""] * (
                width - len(columns))
            for index, key in special_columns.items():
                columns[index] = key
        columns_explicit = True
    if columns is None:
        columns = ["q", "a", "tags", "hint"]
    seen = {_card_norm_question(c) if isinstance(c, Card)
            else normalize_question(c.question)
            for c in _as_cards(existing)
            if isinstance(getattr(c, "question", None), str)}
    seen.discard("")
    tags_column = columns.index("tags") if "tags" in columns else -1
    cards: list[Card] = []
    for number, row in enumerate(rows, start=1):
        if len(row) == 1 and \
                _import_fold(row[0].strip()).startswith("#"):
            continue  # comment / stray directive line, not a card
        fields = {"q": "", "a": "", "tags": "", "hint": ""}
        # v3.10.567: a column past the mapped ones (a fifth
        # positional column, a Page/Chapter header, a second
        # Question/Answer column) used to vanish silently,
        # although the .apkg reader keeps extra fields as
        # the hint.  Extra text lands in the hint too; only
        # named metadata columns ("ignore") are skipped.
        extra: list[str] = []
        for index, cell in enumerate(row):
            key = columns[index] if index < len(columns) else ""
            if key == "ignore":
                continue
            if key in fields and not fields[key]:
                fields[key] = cell
            elif cell.strip():
                if key == "tags":
                    fields[key] += ";" + cell
                else:
                    extra.append(cell)
        question = _anki_cloze_convert(
            _clean_import_field(fields["q"], html_fields))
        answer = _anki_cloze_convert(
            _clean_import_field(fields["a"], html_fields))
        contents = [content.strip()
                    for _start, _end, content
                    in _cloze_spans(question)
                    if not content.strip().lower()
                    .startswith("occ:")]
        cloze_card = bool(contents)
        if cloze_card:
            # Cloze contents are always the answer; a Back
            # Extra that merely appears in the question (e.g.
            # "Paris" in "Paris is in {{France}}") is not the
            # answer and not a hint either (mobile parity).
            # Mixed cloze + {{occ:...}} keeps the occlusion.
            if answer and answer != question \
                    and "{{" not in answer \
                    and answer not in question \
                    and [part.strip() for part in
                         answer.split(";")] != contents:
                if not fields["hint"]:
                    fields["hint"] = answer
                else:
                    extra.append(answer)
            answer = "; ".join(contents)
            question = _mask_cloze_preserving_occ(question)
        if not question or not answer:
            warnings.append(
                f"row {number}: skipped (empty "
                f"{'question' if not question else 'answer'})"
                f"（第 {number} 列已略過："
                f"{'題目' if not question else '答案'}是空的，"
                "補上後再匯入即可）")
            continue
        # Inline #tags in the question work like in decks
        # (first line only; #-only questions stay questions) —
        # but only when there is no tags column to carry them.
        # With a tags column (declared by header/#columns, or a
        # positional third cell, even an empty one as our Anki
        # export writes) the question is literal text, so a
        # trailing "#fruit" survives the round-trip (v3.7.8).
        has_tags_column = tags_column >= 0 and (
            columns_explicit or len(row) > tags_column)
        if has_tags_column:
            inline_tags = []
        else:
            question, inline_tags = _import_question(question)
        if not question:
            warnings.append(
                f"row {number}: skipped (empty question)"
                f"（第 {number} 列已略過：題目是空的，"
                "補上後再匯入即可）")
            continue
        tags = sorted(set(inline_tags) | set(global_tags)
                      | set(_parse_import_tags(fields["tags"])))
        key = normalize_question(question)
        if key and key in seen:
            warnings.append(
                f"row {number}: duplicate question skipped: "
                f"{question.splitlines()[0][:60]!r}"
                f"（第 {number} 列已略過：題目重複，"
                "保留先出現的那張）")
            continue
        if key:
            seen.add(key)
        hint_parts = [_clean_import_field(fields["hint"],
                                          html_fields)]
        hint_parts += [_clean_import_field(cell, html_fields)
                       for cell in extra]
        cards.append(Card(question=question, answer=answer, tags=tags,
                          hint="\n".join(
                              part for part in hint_parts if part),
                          source=source, line=number,
                          cloze=cloze_card))
        if len(cards) >= IMPORT_MAX_CARDS:
            remaining = len(rows) - number
            if remaining > 0:
                warnings.append(
                    f"import truncated at {IMPORT_MAX_CARDS} "
                    f"cards; {remaining} more {_count_noun(remaining, 'row')} not imported"
                    f"（一次最多匯入 {IMPORT_MAX_CARDS} 張，"
                    f"還有 {remaining} 列未匯入，"
                    "可以分批匯入）")
            break
    return cards, _cap_import_warnings(warnings)


def import_preview(text: str, fmt: str | None = None,
                   source: str = "<import>",
                   existing: list[Card] | None = None,
                   limit: int = 5) -> dict:
    """First ``limit`` cards + totals + summary (v3.8.1).

    The CSV/TSV/Anki sibling of :func:`quizlet_preview` and
    :func:`share_pack_preview`: what an import-confirm sheet
    shows before anything lands — sample cards, the full
    ``total`` that would import, the warnings, and the
    :func:`import_summary` verdict over all of it."""
    cards, warnings = parse_import_text(
        text, fmt=fmt, source=source, existing=existing)
    return {"cards": cards[:_clean_count(limit, 5, 0)],
            "total": len(cards),
            "warnings": warnings,
            "summary": import_summary(cards, warnings)}


def cards_to_deck_text(cards: list[Card], title: str = "Imported") -> str:
    """Cards as a Markdown deck (the import target format)."""
    # Blank junk cards sit out instead of raising out of the
    # import-target writer; every other export keeps them as a
    # row the importer then skips with a warning.
    blocks = []
    # v3.10.554: the deck object titles its own Markdown
    # deck when no real title was given.
    if isinstance(cards, dict) and \
            _single_line(_side_text(
                title, _DECK_NAME_KEYS)) in ("", "Imported"):
        title = _deck_name(cards) or title
    # v3.10.540: dict-shaped cards export like restore
    # reads them (see _export_card_list), not as nothing.
    for c in _export_card_list(cards):
        if not (_scalar_text(getattr(c, "question", "")).strip()
                and _scalar_text(getattr(c, "answer", "")).strip()):
            continue
        question = c.question
        if _share_cloze(c):
            # v3.10.25: parsed cloze cards carry "[...]" +
            # answer; writing that pair verbatim downgraded
            # them to plain Q/A on share-pack import.  Restore
            # the {{...}} form first (ambiguous counts are
            # left exactly as given by _restore_cloze).
            question = _restore_cloze(question, c.answer)
        blocks.append(format_text_card(
            question, c.answer, c.tags, c.hint))
    clean_title = _single_line(
        _side_text(title, _DECK_NAME_KEYS)) or "Imported"
    return f"# {clean_title}\n\n" + "\n".join(blocks)


# ---------------------------------------------------------------------------
# v3.5.8: Quizlet-style import.  The common export is one card per
# line, term and definition split by a tab; the export dialog also
# offers comma / custom separators for both levels.  Parsing is
# separator-explicit (the UI previews with the chosen separators
# before confirming) — no trademark or copy is reproduced, only
# the plain-text interchange shape is understood.
# ---------------------------------------------------------------------------

QUIZLET_TERM_SEPARATORS = {"tab": "\t", "comma": ","}
QUIZLET_CARD_SEPARATORS = {"newline": "\n"}


def decode_separator(value, kind: str = "term") -> str:
    """Named separator ("tab"/"comma"/"newline") or a custom string.

    Custom strings may spell escapes (``\\t`` ``\\n`` ``\\r``
    ``\\\\``) so a sheet input can express tab/newline too."""
    named = QUIZLET_TERM_SEPARATORS if kind == "term" \
        else QUIZLET_CARD_SEPARATORS
    text = _scalar_text(value)
    if text in named:
        return named[text]
    if text in ("tab", "comma", "newline"):
        return {"tab": "\t", "comma": ",", "newline": "\n"}[text]
    # v3.10.504: the name / escape typed full-width (ｔａｂ,
    # ＼ｔ) is the same separator; a custom separator that
    # merely contains full-width characters (；) stays
    # literal, because the data may use it as typed.
    folded = _import_fold(text).strip()
    if folded in ("tab", "comma", "newline"):
        return {"tab": "\t", "comma": ",", "newline": "\n"}[folded]
    # v3.10.553: the separator named in plain words --
    # tab鍵 / 逗號 / 換行, "tab key" / "line break" -- is
    # the same separator; it used to stay a literal string
    # nobody's file contains, so every card was skipped.
    plain = {
        "tab key": "\t", "tab鍵": "\t", "定位鍵": "\t",
        "製表符": "\t", "制表符": "\t",
        "逗號": ",", "semicolon": ";", "分號": ";",
        "pipe": "|", "直線": "|", "豎線": "|",
        "colon": ":", "冒號": ":", "space": " ",
        "空格": " ", "空白": " ",
        "line break": "\n", "換行": "\n", "分行": "\n",
        "新行": "\n",
    }
    if folded in plain:
        return plain[folded]
    if re.fullmatch(r"(\\[tnr\\])+", folded):
        text = folded
    return (text.replace("\\\\", "\x00")
                .replace("\\t", "\t").replace("\\n", "\n")
                .replace("\\r", "\r").replace("\x00", "\\"))


def parse_quizlet_text(text: str, term_sep: str = "tab",
                       card_sep: str = "newline",
                       existing: list[Card] | None = None,
                       source: str = "<quizlet>",
                       ) -> tuple[list[Card], list[str]]:
    """Parse term/definition pairs split by the chosen separators.

    Only the *first* term separator in a card splits it, so a
    definition may itself contain commas/tabs.  Rows without a
    separator, empty sides and duplicate questions (also against
    ``existing``) are skipped with warnings — first one wins,
    matching :func:`parse_import_text`, including the
    ``IMPORT_MAX_CARDS`` cap with its truncation warning."""
    raw = strip_bom(text or "").replace("\r\n", "\n") \
        .replace("\r", "\n").replace("\u0085", "\n") \
        .replace("\u2028", "\n").replace("\u2029", "\n")
    term = decode_separator(term_sep, "term")
    card = decode_separator(card_sep, "card")
    # v3.10.582: a named separator also splits on its
    # full-width twin in the data.  Picking "colon" /
    # "comma" while the pasted cards were typed with a
    # Chinese IME (apple：蘋果 / apple，蘋果) skipped
    # every card as "no term separator".  A custom
    # separator stays literal exactly as typed.
    _named = _import_fold(term_sep).strip()
    term_twins = [term]
    if _named in ("comma", "逗號", "semicolon", "分號",
                  "pipe", "直線", "豎線", "colon", "冒號"):
        twin = {",": "，", ";": "；", "|": "｜",
                ":": "："}.get(term)
        if twin:
            term_twins.append(twin)
    if not term or not card:
        return [], ["separator must not be empty"
                    "（分隔符號不能是空的，請選一個分隔方式）"]
    if term == card:
        return [], ["term and card separators must differ"
                    "（題目與答案的分隔符號、卡片之間的"
                    "分隔符號不能相同，請改選不同的）"]
    seen = {_card_norm_question(c) if isinstance(c, Card)
            else normalize_question(c.question)
            for c in _as_cards(existing)
            if isinstance(getattr(c, "question", None), str)}
    seen.discard("")
    cards: list[Card] = []
    warnings: list[str] = []
    chunks = raw.split(card)
    for number, chunk in enumerate(chunks, start=1):
        chunk = chunk.strip()
        if not chunk:
            continue
        hits = [(chunk.find(t), t) for t in term_twins]
        hits = [(at, t) for at, t in hits if at >= 0]
        if not hits:
            warnings.append(
                f"card {number}: skipped (no term separator)"
                f"（第 {number} 張已略過：找不到分隔符號，"
                "請確認題目和答案之間有分隔）")
            continue
        at, used = min(hits)
        raw_q, raw_a = chunk[:at], chunk[at + len(used):]
        question = _clean_import_field(raw_q)
        answer = _clean_import_field(raw_a)
        if not question or not answer:
            warnings.append(
                f"card {number}: skipped (empty "
                f"{'term' if not question else 'definition'})"
                f"（第 {number} 張已略過："
                f"{'題目' if not question else '答案'}是空的，"
                "補上後再匯入即可）")
            continue
        question, inline_tags = _import_question(question)
        if not question:
            warnings.append(
                f"card {number}: skipped (empty term)"
                f"（第 {number} 張已略過：題目是空的，"
                "補上後再匯入即可）")
            continue
        key = normalize_question(question)
        if key and key in seen:
            warnings.append(
                f"card {number}: duplicate question skipped: "
                f"{question.splitlines()[0][:60]!r}"
                f"（第 {number} 張已略過：題目重複，"
                "保留先出現的那張）")
            continue
        if key:
            seen.add(key)
        cards.append(Card(question=question, answer=answer,
                          tags=sorted(set(inline_tags)),
                          source=source, line=number))
        if len(cards) >= IMPORT_MAX_CARDS:
            remaining = sum(1 for later in
                            range(number, len(chunks))
                            if chunks[later].strip())
            if remaining > 0:
                warnings.append(
                    f"import truncated at {IMPORT_MAX_CARDS} "
                    f"cards; {remaining} more {_count_noun(remaining, 'card')} not "
                    "imported"
                    f"（一次最多匯入 {IMPORT_MAX_CARDS} 張，"
                    f"還有 {remaining} 張未匯入，"
                    "可以分批匯入）")
            break
    return cards, _cap_import_warnings(warnings)


def quizlet_preview(text: str, term_sep: str = "tab",
                    card_sep: str = "newline",
                    existing: list[Card] | None = None,
                    limit: int = 5) -> dict:
    """First ``limit`` cards + totals, for the import sheet."""
    cards, warnings = parse_quizlet_text(
        text, term_sep, card_sep, existing=existing)
    return {"cards": cards[:_clean_count(limit, 5, 0)],
            "total": len(cards),
            "warnings": warnings,
            "summary": import_summary(cards, warnings)}


def detect_quizlet_separators(text: str) -> dict:
    """Best-guess separators for the sheet's initial selection."""
    raw = strip_bom(text or "").replace("\r\n", "\n") \
        .replace("\r", "\n").replace("\u0085", "\n") \
        .replace("\u2028", "\n").replace("\u2029", "\n")
    lines = [ln for ln in raw.split("\n") if ln.strip()]
    if len(lines) == 1 and ";" in lines[0]:
        # Quizlet semicolon card separator exports as ONE
        # line: apple\t蘋果;banana\t香蕉.  The tabbed-line
        # check below claimed it as newline first, merging
        # every card into one (v3.10.384).
        segments = [seg for seg in lines[0].split(";")
                    if seg.strip()]
        if len(segments) >= 2 and all(
                "\t" in seg for seg in segments):
            return {"term": "tab", "card": ";"}
        if len(segments) >= 2 and all(
                "," in seg for seg in segments):
            return {"term": "comma", "card": ";"}
    if lines:
        tabbed = sum(1 for ln in lines if "\t" in ln)
        if tabbed >= max(1, len(lines) // 2):
            return {"term": "tab", "card": "newline"}
        commaed = sum(1 for ln in lines if "," in ln)
        if commaed >= max(1, len(lines) // 2):
            return {"term": "comma", "card": "newline"}
    if ";" in raw and "\t" in raw:
        return {"term": "tab", "card": ";"}
    return {"term": "tab", "card": "newline"}


def _card_block_span(lines: list[str], start: int) -> tuple[int, int]:
    """(start, end) line span of the card block beginning at start.

    Simulates the deck parser's state for this one card, so every
    card format is recognised — ``Q:`` / ``Question:`` / ``題目：``
    / bold markers, ``## heading``, ``---`` front/back and bullet
    lists — and the span ends where the parser ends the card:
    at the next card (any format), a section title, the blank
    line that ends an explicit/list answer, or a ``---`` rule
    after an answer (included, as the card's terminator).
    Prose after that boundary is never swallowed (v3.7.2 QA:
    the old span only recognised ``Q:``/headings and deleted
    the following Question:/題目：/list/--- card with it).
    Heading/``---`` answers run over blank lines exactly as the
    parser reads them (multi-paragraph answers stay whole).
    """
    if start < 0 or start >= len(lines):
        return start, start
    raw0 = lines[start].removeprefix("\ufeff")
    stripped0 = raw0.strip()
    heading0 = _HEADING_RE.match(stripped0)
    list0 = _LIST_RE.match(raw0)
    marker0 = list0.group(2) if list0 else stripped0
    kind = "explicit"
    state = "q"
    question_nonempty = bool(stripped0)
    answer_nonempty = False
    if heading0:
        kind = "heading"
        title = heading0.group(1).strip()
        if re.fullmatch(r"a|answer|back|答案|背面", title,
                        re.IGNORECASE):
            state = "a"
            question_nonempty = False
        elif re.fullmatch(r"q|question|front|題目|問題|正面", title,
                          re.IGNORECASE):
            question_nonempty = False
    elif _Q_MARKER_RE.match(marker0):
        kind = "explicit"
        question_nonempty = bool(
            _Q_MARKER_RE.match(marker0).group(1).strip())
    elif list0:
        kind = "list"
        if _split_list_pair(list0.group(2)):
            state = "a"
            answer_nonempty = True
    elif _SEPARATOR_RE.fullmatch(stripped0):
        kind = "separator"
        question_nonempty = False
    elif _A_MARKER_RE.match(marker0):
        kind = "explicit"
        state = "a"
        question_nonempty = False
        answer_nonempty = bool(
            _A_MARKER_RE.match(marker0).group(1).strip())
    else:
        # Plain prose front: a following --- makes it a separator
        # card, a following Answer:/答案： an explicit one.  The
        # distinction decides whether blank lines end the answer.
        kind = "explicit"
        scan_fence = False
        # By index, not lines[start + 1:]: the slice copied
        # the rest of an 80,000-line deck for one card span
        # (v3.8.5, same fix parse_text already had).
        for ahead_index in range(start + 1, len(lines)):
            ahead = lines[ahead_index]
            ahead_stripped = ahead.strip()
            if _FENCE_RE.match(ahead):
                scan_fence = not scan_fence
                continue
            if scan_fence or _escaped_deck_content(ahead) is not None:
                continue
            if _SEPARATOR_RE.fullmatch(ahead_stripped):
                kind = "separator"
                break
            ahead_list = _LIST_RE.match(ahead)
            ahead_marker = ahead_list.group(2) if ahead_list \
                else ahead_stripped
            if _A_MARKER_RE.match(ahead_marker):
                break
            if _Q_MARKER_RE.match(ahead_marker) \
                    or _HEADING_RE.match(ahead_stripped) \
                    or _TITLE_RE.match(ahead_stripped):
                break
    cloze_question = _has_cloze(raw0)
    saw_blank = False
    in_fence = bool(_FENCE_RE.match(raw0))
    for i in range(start + 1, len(lines)):
        raw = lines[i]
        stripped = raw.strip()
        if _FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        escaped = _escaped_deck_content(raw) \
            if raw[:1] == "\\" else None
        if escaped is not None:
            saw_blank = False
            if kind == "heading" and state in ("q", "tags") \
                    and question_nonempty:
                state = "a"
                answer_nonempty = answer_nonempty \
                    or bool(escaped.strip())
            elif state in ("q", "tags"):
                state = "q"
                question_nonempty = question_nonempty \
                    or bool(escaped.strip())
                cloze_question = cloze_question \
                    or _has_cloze(escaped)
            elif state == "a":
                answer_nonempty = answer_nonempty \
                    or bool(escaped.strip())
            continue
        if _SEPARATOR_RE.fullmatch(stripped):
            if state in ("a", "hint"):
                return start, i + 1  # terminator rule is the card's
            if question_nonempty and not cloze_question:
                kind = "separator"
                state = "a"
                answer_nonempty = False
                continue
            if cloze_question:
                return start, i + 1
            kind = "separator"  # empty front: keep collecting
            continue
        heading = _HEADING_RE.match(stripped)
        if heading:
            title = heading.group(1).strip()
            if re.fullmatch(r"a|answer|back|答案|背面", title,
                            re.IGNORECASE):
                state = "a"
                continue
            return start, i
        if _TITLE_RE.match(stripped):
            return start, i
        list_item = _LIST_RE.match(raw)
        marker_text = list_item.group(2) if list_item else stripped
        if _Q_MARKER_RE.match(marker_text):
            return start, i
        a_match = _A_MARKER_RE.match(marker_text)
        if a_match and a_match.group(1).strip().startswith(
                ("```", "~~~")):
            in_fence = True
        if a_match:
            if not answer_nonempty and state in (
                    "q", "a", "hint", "tags"):
                state = "a"
                answer_nonempty = bool(a_match.group(1).strip())
            else:
                # A second Answer: line is answer content, as the
                # parser reads it.
                saw_blank = False
                if state == "a":
                    answer_nonempty = True
            continue
        if _HINT_MARKER_RE.match(marker_text):
            state = "hint"
            continue
        if _TAGS_MARKER_RE.match(marker_text):
            if state == "q":
                state = "tags"
            continue
        if not stripped:
            saw_blank = True
            if state in ("a", "hint") \
                    and kind not in ("heading", "separator"):
                return start, i + 1
            continue
        if state == "tags":
            state = "q"  # content after Tags: (parser, v3.7.7)
        if list_item:
            indent = len(list_item.group(1).replace("\t", "  "))
            content = list_item.group(2)
            next_line = ""
            for later in range(i + 1, len(lines)):
                if lines[later].strip():
                    next_line = lines[later]
                    break
            list_qa = indent < 2 and saw_blank and (
                _split_list_pair(content)
                or re.match(r"\s{2,}\S", next_line))
            if list_qa and kind in ("heading", "separator") \
                    and state in ("q", "a", "tags"):
                return start, i
            saw_blank = False
            if kind == "list" and state == "q":
                if indent >= 2:
                    state = "a"
                    answer_nonempty = True
                else:
                    return start, i
            elif kind == "list" and state == "a":
                if indent < 2:
                    return start, i
                answer_nonempty = True
            elif kind == "heading" and state == "q" \
                    and question_nonempty:
                state = "a"
                answer_nonempty = True
            elif state == "a":
                answer_nonempty = True
            elif state == "q":
                question_nonempty = True
                cloze_question = cloze_question or _has_cloze(raw)
            continue
        saw_blank = False
        if kind == "list" and state == "q" \
                and re.match(r"\s{2,}\S", raw):
            state = "a"
            answer_nonempty = True
        elif kind == "heading" and state == "q" \
                and question_nonempty:
            state = "a"
            answer_nonempty = True
        elif state == "q":
            question_nonempty = True
            cloze_question = cloze_question or _has_cloze(raw)
        elif state == "a":
            answer_nonempty = True
    return start, len(lines)


def _match_parsed_cards(parsed: list[Card],
                        cards: list[Card]) -> list[Card]:
    """Parsed occurrences for ``cards`` (exact line+id first,
    then the next unused card with the same id).

    Linear in ``len(parsed) + len(cards)`` (v3.7.8): the old
    rescan-per-card was quadratic, so bulk-tagging or deleting
    many cards from a large deck froze.  Two queues per key —
    exact ``(line, id)`` and bare ``id``, each in parsed order —
    reproduce the old scan's choices exactly, including a used
    line never matching again.  Queues are stored reversed so
    popping the next candidate is O(1); candidates whose line
    is already used are discarded as they surface, which keeps
    the total work linear.
    """
    exact: dict[tuple[int, str], list[Card]] = {}
    by_id: dict[str, list[Card]] = {}
    for candidate in _only_cards(parsed):
        exact.setdefault((candidate.line, candidate.id),
                         []).append(candidate)
        by_id.setdefault(candidate.id, []).append(candidate)
    for queue in (*exact.values(), *by_id.values()):
        queue.reverse()
    used: set[int] = set()
    matched: list[Card] = []
    for card in _as_cards(cards):
        if not isinstance(card, Card):
            raise ValueError(_bilingual(
                "card not found in deck text",
                "在牌組檔案裡找不到這張卡，可能已被修改或刪除"))
        match = None
        for queue in (exact.get((card.line, card.id)),
                      by_id.get(card.id)):
            if not queue:
                continue
            while queue and queue[-1].line in used:
                queue.pop()
            if queue:
                match = queue.pop()
                break
        if match is None:
            raise ValueError(_bilingual(
                "card not found in deck text",
                "在牌組檔案裡找不到這張卡，可能已被修改或刪除"))
        used.add(match.line)
        matched.append(match)
    return matched


def _fast_match_blocks(lines: list[str], cards: list[Card],
                       ) -> list[tuple[Card, int, int]] | None:
    """Exact line+id matches without parsing the whole deck.

    Editing one card in a 20,000-card deck used to parse all
    20,000 cards first (v3.8.5).  When every requested card's
    line points at a block that parses — on its own — to
    exactly that card id, that is precisely the exact-match
    case _match_parsed_cards would pick, and the span is the
    same _card_block_span over the same lines.  Anything
    else (stale line, duplicate request, block that only
    parses in context) returns None and the caller runs the
    full parse + match, so semantics never narrow."""
    matched: list[tuple[Card, int, int]] = []
    seen_lines: set[int] = set()
    for card in cards:
        line = card.line
        if type(line) is not int or line < 1 \
                or line > len(lines) or line in seen_lines:
            return None
        seen_lines.add(line)
        start, end = _card_block_span(lines, line - 1)
        if end <= start:
            return None
        parsed, _issues = parse_text(
            "\n".join(lines[start:end]), card.source)
        if len(parsed) != 1 or parsed[0].id != card.id:
            return None
        target = parsed[0]
        target.line = line
        matched.append((target, start, end))
    return matched


def _locate_card_block(text: str, card: Card) \
        -> tuple[list[str], int, int, Card]:
    text = _scalar_text(text)
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if isinstance(card, Card):
        fast = _fast_match_blocks(lines, [card])
        if fast is not None:
            target, start, end = fast[0]
            return lines, start, end, target
    parsed, _issues = parse_text(
        text, card.source if isinstance(card, Card) else "")
    target = _match_parsed_cards(parsed, [card])[0]
    start, end = _card_block_span(lines, target.line - 1)
    return lines, start, end, target


def _restore_cloze(question: str, answer: str,
                   known_parts: list[str] | None = None) -> str:
    """``[...]`` placeholders back to ``{{...}}`` (v3.7.5).

    Parsing turns ``The capital of {{France}} is {{Paris}}.``
    into question ``... [...] ... [...]`` + answer
    ``France; Paris``; rewriting that pair verbatim (edit /
    bulk-tag) silently downgraded the card to a plain Q/A card.
    One placeholder takes the whole answer; several take the
    ``; ``-joined parts in order.  Anything ambiguous (part
    count mismatch, a part that would break the braces) is left
    exactly as given."""
    count = (question or "").count("[...]")
    if not count or _has_cloze(question):
        return question
    exact = known_parts is not None \
        and len(known_parts) == count \
        and "; ".join(p.strip() for p in known_parts) \
        == (answer or "").strip()
    if exact:
        # Exact contents from the original block: also covers a
        # cloze part that itself contains ";".
        parts = list(known_parts)
    elif count == 1:
        parts = [(answer or "").strip()]
    else:
        parts = [part.strip()
                 for part in (answer or "").split(";")]
    if len(parts) != count or any(
            not part.strip()
            or (not exact and ("{{" in part or "}}" in part))
            for part in parts):
        return question
    out = []
    rest = question
    for part in parts:
        head, _sep, rest = rest.partition("[...]")
        out.append(head)
        out.append("{{" + part + "}}")
    out.append(rest)
    return "".join(out)


def replace_card_in_text(text: str, card: Card, question: str,
                         answer: str, hint: str = "",
                         tags: list[str] | None = None) -> str:
    """Rewrite one card's block in deck text (photo syntax in the
    question/answer is preserved verbatim by the caller)."""
    lines, start, end, target = _locate_card_block(text, card)
    if target.cloze or getattr(card, "cloze", False):
        known = [content for _s, _e, content
                 in _cloze_spans("\n".join(lines[start:end]))]
        question = _restore_cloze(question, answer, known)
    block = format_text_card(question, answer, list(tags or []), hint)
    new_lines = lines[:start] + block.rstrip("\n").split("\n") \
        + [""] + lines[end:]
    return "\n".join(new_lines).rstrip("\n") + "\n"


def delete_cards_from_text(text: str, cards: list[Card]) -> str:
    """Remove card blocks from deck text (any order, duplicates ok).

    Junk entries in ``cards`` sit out (bulk semantics, v3.8.1);
    a junk ``text`` reads as an empty deck."""
    text = _scalar_text(text)
    cards = _only_cards(cards)
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    fast = _fast_match_blocks(lines, cards) if cards else []
    if fast is not None:
        spans = sorted((start, end) for _t, start, end in fast)
    else:
        parsed, _issues = parse_text(
            text, cards[0].source if cards else "")
        spans = sorted(
            _card_block_span(lines, match.line - 1)
            for match in _match_parsed_cards(parsed, cards))
    merged: list[list[int]] = []
    for start, end in spans:
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    # Unlink spans from a doubly-linked line list instead of
    # ``del lines[start:end]`` per span (v3.8.5): each list
    # deletion shifted the whole tail, so bulk-deleting k
    # cards from an 80,000-line deck was O(k * lines).  The
    # junction blank-collapse below is the exact v3.7.5 rule,
    # applied bottom-up as before: collapse only the blank
    # run at this deletion junction (never intentional blank
    # lines inside other cards' fenced code); one blank line
    # remains between surviving neighbours, a junction at
    # either end of the file keeps none.
    count = len(lines)
    prev_node = [i - 1 for i in range(count)]
    next_node = [i + 1 for i in range(count)]
    if count:
        next_node[count - 1] = -1
    head = 0 if count else -1
    for start, end in reversed(merged):
        if end <= start:
            left = prev_node[start] if start < count else count - 1
            right = start if start < count else -1
        else:
            left = prev_node[start]
            right = next_node[end - 1]
        if left >= 0:
            next_node[left] = right
        else:
            head = right
        if right >= 0:
            prev_node[right] = left
        blanks: list[int] = []
        node = left
        while node >= 0 and not lines[node].strip():
            blanks.append(node)
            node = prev_node[node]
        before_node = node
        node = right
        while node >= 0 and not lines[node].strip():
            blanks.append(node)
            node = next_node[node]
        after_node = node
        keep = blanks[:1] if (before_node >= 0
                              and after_node >= 0) else []
        chain = ([before_node] if before_node >= 0 else []) \
            + keep + ([after_node] if after_node >= 0 else [])
        for first, second in zip(chain, chain[1:]):
            next_node[first] = second
            prev_node[second] = first
        if before_node < 0:
            head = chain[0] if chain else -1
    kept_lines: list[str] = []
    node = head
    while node >= 0:
        kept_lines.append(lines[node])
        node = next_node[node]
    cleaned = "\n".join(kept_lines)
    return cleaned.rstrip("\n") + "\n" if cleaned.strip() else ""


def delete_card_from_text(text: str, card: Card) -> str:
    return delete_cards_from_text(text, [card])


def add_tags_in_text(text: str, cards: list[Card],
                     new_tags: list[str]) -> str:
    """Bulk-add tags by rewriting each card block (prose and
    other cards between blocks are preserved)."""
    clean = _clean_write_tags(new_tags)
    text = _scalar_text(text)
    cards = _only_cards(cards)
    if not clean or not cards:
        return text
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    fast = _fast_match_blocks(lines, cards)
    if fast is not None:
        matched_blocks = fast
    else:
        parsed, _issues = parse_text(text, cards[0].source)
        matched_blocks = [
            (match, *_card_block_span(lines, match.line - 1))
            for match in _match_parsed_cards(parsed, cards)]
    # One top-down rebuild (v3.8.5): splicing each block into
    # the line list bottom-up shifted the whole tail per
    # card, O(k * lines) on a bulk tag of a large deck.
    # Blocks are disjoint (matched cards are distinct parsed
    # occurrences); the overlap guard keeps the old bottom-up
    # splice for any pathological span shape.
    blocks = []
    for match, start, end in sorted(
            matched_blocks, key=lambda item: item[0].line):
        question = match.question
        if match.cloze:
            known = [content for _s, _e, content
                     in _cloze_spans("\n".join(lines[start:end]))]
            question = _restore_cloze(
                question, match.answer, known)
        block = format_text_card(
            question, match.answer,
            sorted(set(match.tags) | set(clean)), match.hint)
        blocks.append((start, end,
                       block.rstrip("\n").split("\n") + [""]))
    if any(blocks[i][0] < blocks[i - 1][1]
           for i in range(1, len(blocks))):
        for start, end, block_lines in reversed(blocks):
            lines[start:end] = block_lines
        return "\n".join(lines).rstrip("\n") + "\n"
    rebuilt: list[str] = []
    cursor = 0
    for start, end, block_lines in blocks:
        rebuilt.extend(lines[cursor:start])
        rebuilt.extend(block_lines)
        cursor = end
    rebuilt.extend(lines[cursor:])
    return "\n".join(rebuilt).rstrip("\n") + "\n"


# -- Markdown formatting ------------------------------------------------
# A tiny, safe subset: **bold**, *italic* / _italic_, `code`,
# [link](https://…), - / 1. lists, ``` fenced code, ![img](src).
# Segments are dicts: {"kind": "text"|"image", "text": str,
# "styles": [...], "href": str, "alt": str, "src": str}.

_MD_SPECIAL_RE = re.compile(r"[!*_`\[]")
# Lines markdown_segments would treat as structure even
# without an inline-markdown character: bullet/numbered
# items and ~~~ fences (``` carries a backtick, already in
# _MD_SPECIAL_RE).  Anchored per line, like the segmenter.
# [^\S\n] is "whitespace within the line": a plain \s*
# here matches across newlines, so searching 100,000 blank
# lines backtracked quadratically (caught by test_v382).
_MD_PLAIN_DIRTY_RE = re.compile(
    r"(?m)^[^\S\n]*(?:[-*+][^\S\n]|\d+[.)][^\S\n]|~~~)"
    r"|[\ud800-\udfff]")
_MD_DEST_SPECIAL_RE = re.compile(r"[()\s]")


def _md_word_char(char: str) -> bool:
    """ASCII word char for intraword-underscore checks.

    Only ASCII counts: ``snake_case`` must stay literal, while
    ``中文_重點_中文`` (no spaces around the emphasis, the usual
    CJK way to write it) still emphasises."""
    return char == "_" or (char.isascii() and char.isalnum())


def _md_inline(text: str, base_styles: list[str],
               _depth: int = 0,
               _budget: list[int] | None = None,
               _in_link: bool = False) -> list[dict]:
    """Inline Markdown segments, linear-time scan (v3.7.5).

    The old single-regex version was quadratic on input like
    ``"[" * 50000`` (21.8 s): every opener rescanned to
    end-of-text for a ``]`` that never comes.  This scanner keeps
    the same grammar and precedence (image, **bold**, __bold__,
    `code`, [link](href), *italic*, _italic_) but finds every
    closing delimiter by bisecting precomputed occurrence lists,
    so a failed opener costs O(log n), never a rescan.  A work
    budget (shared with the bold/italic recursion, depth-capped)
    bounds pathological nesting/href shapes; ordinary card text
    never comes close, and past the budget the rest simply
    renders as literal text.

    v3.8.2 boundary alignment: link/image destinations accept
    the same shapes the image grammar always did (angle-bracket
    destinations with spaces/parentheses — the form
    ``format_photo_card`` itself writes — plus an optional
    quoted title), intraword underscores (``snake_case``) no
    longer emphasise, and a spaced ``*`` (``2 * 3 * 4``) is
    multiplication, not italic.  Occurrence lists are built
    lazily per delimiter actually present."""
    n = len(text)
    if not n:
        return []
    if _depth >= 32 or not _MD_SPECIAL_RE.search(text):
        return [{"kind": "text", "text": text,
                 "styles": list(base_styles), "href": ""}]
    if _budget is None:
        _budget = [16 * n + 65536]

    _occ_cache: dict[str, list[int]] = {}

    def occurrences(needle: str) -> list[int]:
        cached = _occ_cache.get(needle)
        if cached is None:
            cached = []
            index = text.find(needle)
            while index >= 0:
                cached.append(index)
                index = text.find(needle, index + 1)
            _occ_cache[needle] = cached
        return cached

    def next_at(positions: list[int], start: int) -> int:
        index = bisect.bisect_left(positions, start)
        return positions[index] if index < len(positions) else -1

    def parse_link(i: int, image: bool):
        """(end, segment) for ![alt](src) / [text](href) at i.

        Destination grammar matches ``_image_spans`` (v3.8.2):
        bare destinations keep balanced parentheses, an
        angle-bracket destination may carry spaces/parentheses
        (``![photo](<assets/my photo (1).jpg>)`` — the exact
        form format_photo_card writes, which used to render as
        literal text / a src still wearing its ``<>``), and an
        optional quoted title may follow either form."""
        if image:
            bracket = next_at(occurrences("]"), i + 2)
        else:
            # v3.10.584: a link label may itself carry a
            # photo / bold / code — [![cat](src)](href),
            # [**docs**](href), [`a]b`](href) printed as
            # literal syntax on the desktop sheet while
            # the phone rendered them, and the linked-
            # image warning counted a photo that never
            # printed.  The label ends at its matching
            # bracket (nested brackets count, a bracket
            # inside a code span is code), charged to the
            # shared budget so bracket floods stay linear.
            bracket = -1
            depth = 1
            pos = i + 1
            while pos < n:
                char = text[pos]
                if char == "`":
                    closer = text.find("`", pos + 1)
                    if closer > pos:
                        pos = closer + 1
                        continue
                elif char == "[":
                    depth += 1
                elif char == "]":
                    depth -= 1
                    if depth == 0:
                        bracket = pos
                        break
                pos += 1
            _budget[0] -= (bracket if bracket >= 0 else n) - i
        if bracket < 0 or (not image and bracket == i + 1) \
                or bracket + 1 >= n or text[bracket + 1] != "(":
            return None
        j = bracket + 2
        while j < n and text[j].isspace():
            j += 1
        _budget[0] -= j - bracket
        href = None
        k = j
        if j < n and text[j] == "<":
            # Bisect first: a missing ">" must fail fast, not
            # rescan to EOF per opener ("![a](<x" * 50000).
            close = next_at(occurrences(">"), j + 1)
            if close > j + 1:
                _budget[0] -= close - j
                candidate = text[j + 1:close]
                if "<" not in candidate \
                        and "\n" not in candidate:
                    href = candidate
                    k = close + 1
        elif next_at(occurrences(")"), j) < 0:
            # No closing paren anywhere ahead: fail in O(log n)
            # instead of scanning the destination to EOF for
            # every opener in "[a](x" * 50000.
            return None
        else:
            depth = 0
            events = 0
            while True:
                found = _MD_DEST_SPECIAL_RE.search(text, k)
                if found is None:
                    k = n
                    break
                pos = found.start()
                char = text[pos]
                if char == "(":
                    depth += 1
                    k = pos + 1
                    events += 1
                elif char == ")" and depth > 0:
                    depth -= 1
                    k = pos + 1
                    events += 1
                else:
                    k = pos
                    break
            # Charge per paren event as well as per character:
            # each event is a Python-level regex step, and a
            # destination full of them must not be rescanned
            # opener after opener.  16/event stays inside the
            # 16-per-character budget for ordinary links.
            _budget[0] -= (k - j) + 16 * events
            if k > j and depth == 0:
                href = text[j:k]
        if href is None:
            return None
        while k < n and text[k].isspace():
            k += 1
        if k < n and text[k] in "\"'":
            quote = text.find(text[k], k + 1)
            if quote < 0:
                return None
            _budget[0] -= quote - k
            k = quote + 1
            while k < n and text[k].isspace():
                k += 1
        if k >= n or text[k] != ")":
            return None
        if image:
            return k + 1, [{"kind": "image", "text": "",
                            "alt": text[i + 2:bracket],
                            "src": href,
                            "styles": list(base_styles),
                            "href": ""}]
        # v3.10.584: parse the label itself (photo, bold,
        # italic, code) like the phone does; a nested
        # link stays literal text inside this one.
        label = text[i + 1:bracket]
        _budget[0] -= len(label)
        segments = _md_inline(
            label, base_styles + ["link"], _depth + 1,
            _budget, _in_link=True)
        if not segments:
            segments = [{"kind": "text", "text": label,
                         "styles": base_styles + ["link"],
                         "href": href}]
        for segment in segments:
            if not segment.get("href"):
                segment["href"] = href
        return k + 1, segments

    def parse_wrapped(i: int, pairs: list[int],
                      singles: list[int]):
        """(end, segments) for **bold** / *italic* style spans.

        Bold (``**``/``__``) is tried first, content up to the
        first closing pair; italic content cannot contain the
        delimiter, so its closer is the first single after i.
        Either way the inner text is parsed recursively.

        v3.8.2: an underscore closer glued to a word character
        (``_a_b``) does not close — the next candidate is tried,
        budget-charged — and italic content may not start or end
        with whitespace, so ``2 * 3 * 4`` stays multiplication.
        Bold stays lenient about inner whitespace (``** b **``
        is how people actually type it)."""
        delim = text[i]
        # At most 64 word-glued closers are skipped per opener:
        # real emphasis contains a handful of snake_case names,
        # while "_a_b_" * 50000 would otherwise scan every
        # closer in the text (and then emphasise all of it).
        skipped = 0
        if text[i + 1:i + 2] == delim:
            start = i + 3
            while True:
                closer = next_at(pairs, start)
                if closer < 0:
                    return None
                if delim == "_" and closer + 2 < n \
                        and _md_word_char(text[closer + 2]):
                    skipped += 1
                    if skipped > 64:
                        return None
                    _budget[0] -= max(16, closer - start + 2)
                    start = closer + 1
                    continue
                inner = text[i + 2:closer]
                _budget[0] -= len(inner)
                return closer + 2, _md_inline(
                    inner, base_styles + ["bold"],
                    _depth + 1, _budget, _in_link)
        if i + 1 >= n or text[i + 1].isspace():
            return None
        start = i + 2
        while True:
            closer = next_at(singles, start)
            if closer < 0:
                return None
            inner = text[i + 1:closer]
            if inner[-1].isspace():
                return None
            if delim == "_" and closer + 1 < n \
                    and _md_word_char(text[closer + 1]):
                skipped += 1
                if skipped > 64:
                    return None
                _budget[0] -= max(16, closer - start + 1)
                start = closer + 1
                continue
            _budget[0] -= len(inner)
            return closer + 1, _md_inline(
                inner, base_styles + ["italic"],
                _depth + 1, _budget, _in_link)

    segments: list[dict] = []
    pos = 0
    literal_start = 0
    while pos < n and _budget[0] >= 0:
        found = _MD_SPECIAL_RE.search(text, pos)
        if found is None:
            break
        i = found.start()
        char = text[i]
        match = None
        if char == "!" and text[i + 1:i + 2] == "[":
            parsed = parse_link(i, image=True)
            if parsed is not None:
                match = parsed
        elif char == "*":
            match = parse_wrapped(i, occurrences("**"),
                                  occurrences("*"))
        elif char == "_":
            # Intraword underscore is literal (snake_case_name);
            # skipping here also keeps identifier-heavy long
            # text from paying a parse attempt per underscore.
            if i == 0 or not _md_word_char(text[i - 1]):
                match = parse_wrapped(i, occurrences("__"),
                                      occurrences("_"))
        elif char == "`":
            closer = next_at(occurrences("`"), i + 1)
            if closer > i + 1:
                match = closer + 1, [{
                    "kind": "text", "text": text[i + 1:closer],
                    "styles": base_styles + ["code"], "href": ""}]
        elif char == "[" and not _in_link:
            parsed = parse_link(i, image=False)
            if parsed is not None:
                match = parsed
        if match is None:
            pos = i + 1
            continue
        end, produced = match
        if i > literal_start:
            segments.append({"kind": "text",
                             "text": text[literal_start:i],
                             "styles": list(base_styles),
                             "href": ""})
        segments.extend(produced)
        pos = literal_start = end
    if literal_start < n:
        segments.append({"kind": "text",
                         "text": text[literal_start:],
                         "styles": list(base_styles), "href": ""})
    return [s for s in segments if s["kind"] == "image" or s["text"]]

_MD_BULLET_RE = re.compile(r"^\s*[-*+]\s+(.*)$")
_MD_NUMBERED_RE = re.compile(r"^\s*(\d+)[.)]\s+(.*)$")


def markdown_segments(text: str) -> list[dict]:
    """Parse the safe Markdown subset into styled segments.

    List markers become a bullet/number prefix with a ``list``
    style (and ``"marker": True``, so renderers can tell the
    prefix from list content that merely looks like one, e.g.
    ``- 1. first``); fenced code keeps its lines with a
    ``code`` style.  Raw HTML in the source stays literal
    text — renderers escape.

    v3.8.2: CRLF/CR line endings normalise before splitting
    (a pasted Windows answer used to keep a stray ``\\r`` on
    every rendered line), a one-line ```` ```a``` ```` is inline
    text rather than a fence that swallows the whole line, and
    blank/plain lines take a fast path — long pasted content
    (50k lines) used to pay three regex matches plus an inline
    scan per line even when nothing could match."""
    segments: list[dict] = []
    raw = _scalar_text(text)
    if "\r" in raw:
        raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    lines = raw.split("\n")
    last = len(lines) - 1
    in_fence = False
    for index, line in enumerate(lines):
        suffix = "\n" if index < last else ""
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            marker = stripped[:3]
            # A closing marker on the same line (```a```) is
            # inline code-ish text, not a fence opener/closer.
            if marker not in stripped[3:]:
                in_fence = not in_fence
                continue
        if in_fence:
            segments.append({"kind": "text", "text": line + suffix,
                             "styles": ["code"], "href": ""})
            continue
        first = stripped[:1]
        bullet = _MD_BULLET_RE.match(line) \
            if first in "-*+" else None
        numbered = _MD_NUMBERED_RE.match(line) \
            if first.isdigit() else None
        if bullet:
            segments.append({"kind": "text", "text": "• ",
                             "styles": ["list"], "href": "",
                             "marker": True})
            segments.extend(_md_inline(bullet.group(1), ["list"]))
        elif numbered:
            segments.append({"kind": "text",
                             "text": f"{numbered.group(1)}. ",
                             "styles": ["list"], "href": "",
                             "marker": True})
            segments.extend(_md_inline(numbered.group(2), ["list"]))
        elif line:
            segments.extend(_md_inline(line, []))
        if suffix:
            segments.append({"kind": "text", "text": suffix,
                             "styles": [], "href": ""})
    return segments


_SAFE_HREF_RE = re.compile(r"^(?:https?://|mailto:)", re.IGNORECASE)


_SAFE_SRC_RE = re.compile(r"^(?:https?://|data:image/)",
                          re.IGNORECASE)


def _safe_image_src(src: str) -> bool:
    """An image source the sheet/screen may render.

    v3.10.569: scheme case is not meaning — HTTPS:// and
    DATA:IMAGE/ printed as no question on desktop while
    the phone rendered them, and the linked-image count
    missed the web photo.  A percent-encoded parent
    segment (assets/%2e%2e/cat.png, %5c for the slash)
    is still a parent segment once the browser reads
    the URL, so it is not a relative photo either; the
    phone already decoded before deciding, the desktop
    rendered and counted it.
    """
    if _SAFE_SRC_RE.match(src):
        return True
    if _SCHEME_RE.match(src) or src.startswith(("/", "\\")):
        return False
    decoded = _url_unquote(src)
    return ".." not in decoded.replace("\\", "/").split("/")
_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)


def _print_destination(href: str, label: str = "") -> str:
    """A non-web link destination worth showing on paper.

    v3.10.599: only http/https/mailto become anchors, so
    [call](tel:+886…), [map](geo:…), an ftp or relative
    file link and a #anchor printed as the bare label —
    the number / place / file the card pointed at was
    lost on the sheet, the same loss v3.10.501 fixed for
    web addresses.  Contact / place / file destinations
    now print in plain parentheses after the label
    (tel/sms/geo without the scheme word, like mailto);
    a label that already is the destination is not
    repeated, and a dangerous scheme (javascript:/data:/
    file:/…) still never shows.
    """
    href = (href or "").strip()
    if not href or _SAFE_HREF_RE.match(href):
        return ""
    match = _SCHEME_RE.match(href)
    scheme = match.group(0)[:-1].lower() if match else ""
    if scheme and scheme not in ("tel", "sms", "geo",
                                  "ftp", "ftps"):
        return ""
    shown = href[len(scheme) + 1:] \
        if scheme in ("tel", "sms", "geo") else href
    if not shown.strip():
        return ""

    def fold(value: str) -> str:
        value = _url_unquote(value).strip()
        return value.rstrip("/").casefold() \
            if value != "/" else value

    if fold(label) in (fold(href), fold(shown)):
        return ""
    if scheme in ("tel", "sms"):
        def phone(value: str) -> str:
            return re.sub(r"[^0-9+]", "",
                          value.split("?")[0].split(";")[0])

        if any(ch.isdigit() for ch in label) \
                and phone(label) == phone(shown):
            return ""
    return shown


def _strip_occlusions_prose(raw: str) -> str:
    """Occlusion syntax removed from prose, kept in code.

    v3.10.556: the strip ran over the whole text, so a
    card teaching the cover syntax itself — in an inline
    code span or a fenced block — printed (and showed)
    empty backticks / an empty cell, although code is
    the lesson and print already keeps cloze syntax
    there literal.  Only prose covers are syntax.
    """
    out: list[str] = []
    in_fence = False
    for line in raw.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")) \
                and stripped[:3] not in stripped[3:]:
            in_fence = not in_fence
            out.append(line)
        elif in_fence:
            out.append(line)
        else:
            parts = re.split(r"(`[^`]+`)", line)
            out.append("".join(
                part if index % 2
                else _OCCLUSION_RE.sub("", part)
                for index, part in enumerate(parts)))
    return "\n".join(out).strip()


def markdown_to_html(text: str, for_print: bool = False) -> str:
    """Safe HTML for card text: everything escaped first, only the
    Markdown subset above becomes markup, link hrefs restricted to
    http/https/mailto (anything else renders as plain text; on the
    print sheet a contact/place/file destination still shows in
    parentheses, v3.10.599).

    The list state machine (v3.8.2) emits valid nesting for
    every shape: the old one produced ``</li></li>`` after a
    list followed by a blank line or plain text, and mistook
    list content that looks like a marker (``- 1. first``) for
    a new item.  Blank lines between items keep one loose
    ``<ul>``; the first real non-list content closes it."""
    # Plain-text fast path (v3.8.5): no inline-markdown
    # character, no fence/bullet/numbered line, and no CR
    # means markdown_segments yields the text itself (plus
    # newline separators), so the HTML is one escape pass.
    # Printable export runs this per side over 20,000 cards.
    raw = text if type(text) is str else _scalar_text(text)
    if "{{occ:" in raw.lower():
        raw = _strip_occlusions_prose(raw)
    if "\r" not in raw and not _MD_SPECIAL_RE.search(raw) \
            and not _MD_PLAIN_DIRTY_RE.search(raw):
        return _html.escape(_display_safe(raw)).replace(
            "\n", "<br>")
    out: list[str] = []
    in_list = False
    li_open = False

    def close_list() -> None:
        nonlocal in_list, li_open
        if li_open:
            out.append("</li>")
            li_open = False
        if in_list:
            out.append("</ul>")
            in_list = False

    segments = markdown_segments(raw)
    # v3.10.599: one link label can be several segments
    # (bold words, a photo, plain words) — its printed
    # destination goes once, after the last piece, and
    # the whole label decides whether it already says it.
    print_dest: dict[int, str] = {}
    if for_print:
        index = 0
        while index < len(segments):
            seg = segments[index]
            href = _display_safe(seg.get("href") or "")
            if "link" not in (seg.get("styles") or []) \
                    or not href:
                index += 1
                continue
            end = index
            label = ""
            while end < len(segments) \
                    and "link" in (segments[end].get("styles")
                                   or []) \
                    and _display_safe(
                        segments[end].get("href") or "") == href:
                label += segments[end].get("alt", "") \
                    if segments[end]["kind"] == "image" \
                    else segments[end].get("text", "")
                end += 1
            shown = _print_destination(href, label)
            if shown:
                print_dest[end - 1] = shown
            index = end
    for seg_index, segment in enumerate(segments):
        styles = segment.get("styles") or []
        is_list = "list" in styles
        if segment.get("marker"):
            if not in_list:
                out.append("<ul>")
                in_list = True
            if li_open:
                out.append("</li>")
            out.append("<li>")
            li_open = True
        elif is_list:
            if not in_list:
                # Defensive: list-styled content without a
                # marker still belongs inside a list item.
                out.append("<ul><li>")
                in_list = li_open = True
        elif segment["kind"] == "text" \
                and not segment["text"].strip():
            # Blank separator: closes the item, not the list.
            # Outside a list it is ordinary line breaks.
            if in_list:
                if li_open:
                    out.append("</li>")
                    li_open = False
                continue
        else:
            close_list()
        if segment["kind"] == "image":
            src = _display_safe(segment.get("src", ""))
            # A card image is content, never decoration
            # (v3.8.4): an empty alt used to make it
            # invisible to screen readers, so it gets a
            # bilingual placeholder name instead.
            alt = _display_safe(
                segment.get("alt", "")).strip()
            href = _display_safe(segment.get("href") or "")
            linked = "link" in styles \
                and _SAFE_HREF_RE.match(href)
            if _safe_image_src(src):
                chunk = (
                    f'<img alt="{_html.escape(alt or "圖片 / Image", quote=True)}" '
                    f'src="{_html.escape(src, quote=True).replace(" ", "%20")}">')
                if linked:
                    # v3.10.584: [![cat](src)](href) — the
                    # photo is the link, like the phone.
                    chunk = (
                        f'<a href="{_html.escape(href, quote=True).replace(" ", "%20")}" '
                        f'rel="noopener noreferrer">{chunk}</a>')
                out.append(chunk)
            else:
                # v3.10.569: a photo that may not render
                # (file:/javascript:/absolute/parent path)
                # vanished with its alt text — the sheet
                # said no question, the phone printed
                # "!cat diagram".  The alt is the content
                # that remains, in plain words.
                chunk = _html.escape(
                    f"（圖片：{alt} / image: {alt}）" if alt
                    else "（圖片 / image）")
                if "bold" in styles:
                    chunk = f"<strong>{chunk}</strong>"
                if "italic" in styles:
                    chunk = f"<em>{chunk}</em>"
                if linked:
                    chunk = (
                        f'<a href="{_html.escape(href, quote=True).replace(" ", "%20")}" '
                        f'rel="noopener noreferrer">{chunk}</a>')
                out.append(chunk)
            if seg_index in print_dest:
                out.append(
                    ' <span class="link-url">('
                    + _html.escape(print_dest[seg_index])
                    + ")</span>")
            continue
        chunk = _html.escape(
            _display_safe(segment["text"])).replace("\n", "<br>")
        if "code" in styles:
            chunk = f"<code>{chunk}</code>"
        if "bold" in styles:
            chunk = f"<strong>{chunk}</strong>"
        if "italic" in styles:
            chunk = f"<em>{chunk}</em>"
        href = _display_safe(segment.get("href") or "")
        if "link" in styles and _SAFE_HREF_RE.match(href):
            chunk = (f'<a href="{_html.escape(href, quote=True).replace(" ", "%20")}" '
                     f'rel="noopener noreferrer">{chunk}</a>')
        if seg_index in print_dest:
            chunk += (' <span class="link-url">('
                      + _html.escape(print_dest[seg_index])
                      + ")</span>")
        out.append(chunk)
    close_list()
    return "".join(out)


_PRINT_BREAK_RE = re.compile(
    r"\r\n?|[\v\f\x1c-\x1e\x85\u2028\u2029]")


def _print_text(text) -> str:
    """Card text as a person reads it on the print sheet.

    v3.10.442: cloze syntax printed verbatim
    (``{{c1::Paris::city}}`` in the question cell, answer
    cell blank) and an occlusion's label vanished with its
    syntax, so the sheet read as gibberish / lost the word
    the cover hid.  The sheet shows questions and answers
    side by side, so a cloze prints its answer word (hint
    in plain words) and a cover prints what it hid.

    v3.10.471: syntax inside a code span or fenced block is
    the lesson itself (a card teaching ``{{c1::Paris}}``
    syntax), so code stays literal — only prose cloze and
    covers become words.
    """
    raw = text if type(text) is str else _scalar_text(text)
    # v3.10.556: line separators copied from a web page
    # (NEL / LS / PS, VT / FF, FS / GS / RS) are line
    # breaks on the sheet too — they printed as � or
    # glued list items / fence lines into one line,
    # although import (v3.10.553) and export (v3.10.554)
    # already read them as breaks.
    raw = _PRINT_BREAK_RE.sub("\n", raw)
    if "{{" not in raw:
        return raw

    def words(chunk: str) -> str:
        chunk = _OCCLUSION_RE.sub(
            lambda m: (f"（遮住的是：{(m.group(5) or '').strip()} / "
                       f"covered: {(m.group(5) or '').strip()}）"
                       if (m.group(5) or "").strip()
                       else "（照片遮蓋 / photo cover）"), chunk)

        def cloze_words(content: str) -> str:
            content = content.strip()
            if _is_occlusion_content(content):
                return "（照片遮蓋 / photo cover）"
            content = re.sub(r"^c\d+\s*::", "", content,
                             flags=re.IGNORECASE)
            answer, _, hint = content.partition("::")
            answer = answer.strip() or "[...]"
            hint = hint.replace("::", " ").strip()
            return (f"{answer}（提示 / hint: {hint}）"
                    if hint else answer)

        return _sub_cloze(chunk, cloze_words)

    def prose(line: str) -> str:
        # Inline code spans stay literal, like the renderer.
        parts = re.split(r"(`[^`]+`)", line)
        return "".join(part if index % 2 else words(part)
                       for index, part in enumerate(parts))

    out: list[str] = []
    in_fence = False
    for line in raw.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")) \
                and stripped[:3] not in stripped[3:]:
            in_fence = not in_fence
            out.append(line)
        elif in_fence:
            out.append(line)
        else:
            out.append(prose(line))
    return "\n".join(out)



def _print_prose(text) -> str:
    """Card text with code spans / fenced blocks removed.

    v3.10.501: an image written inside code is the lesson
    itself (`` `![alt](assets/pic.png)` `` teaching the
    syntax), not a picture on the sheet — but the linked-
    image count scanned the raw text and warned that a
    photo was missing from the file when no photo was
    ever going to print.  Only prose can render an image.
    """
    raw = _PRINT_BREAK_RE.sub(
        "\n", text if type(text) is str else _scalar_text(text))
    out: list[str] = []
    in_fence = False
    for line in raw.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")) \
                and stripped[:3] not in stripped[3:]:
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        out.append(re.sub(r"`[^`]+`", "", line))
    return "\n".join(out)


_PRINT_LINK_RE = re.compile(
    r'<a href="([^"]+)"([^>]*)>(.*?)</a>', re.DOTALL)


def _print_link_urls(html: str) -> str:
    """Show a link's address on the print sheet (v3.10.501).

    On screen ``[docs](https://…)`` is clickable; on paper
    only the word "docs" printed and the address was lost.
    The sheet now prints the address in plain parentheses
    after the link, unless the label already is the
    address (or the e-mail address of a mailto link).
    """
    if "<a href=" not in html:
        return html

    # v3.10.584: one link whose label carries a photo /
    # bold / italic renders as adjacent anchors with the
    # same address — the sheet printed the address after
    # every piece.  Adjacent same-address anchors are
    # one link on paper, address shown once at the end.
    merged: list[str] = []
    pos = 0
    group: list[re.Match] = []

    def flush() -> None:
        if not group:
            return
        first = group[0]
        inner = "".join(m.group(3) for m in group)
        merged.append(
            f'<a href="{first.group(1)}"{first.group(2)}>'
            f"{inner}</a>")
        group.clear()

    for match in _PRINT_LINK_RE.finditer(html):
        if group and match.start() == group[-1].end() \
                and match.group(1) == group[0].group(1) \
                and match.group(2) == group[0].group(2):
            group.append(match)
            pos = match.end()
            continue
        flush()
        merged.append(html[pos:match.start()])
        group.append(match)
        pos = match.end()
    flush()
    merged.append(html[pos:])
    html = "".join(merged)

    def show(match: re.Match) -> str:
        href = _html.unescape(match.group(1))
        label = _html.unescape(
            re.sub(r"<[^>]+>", "", match.group(3))).strip()
        shown = href[7:] if href.lower().startswith("mailto:") \
            else href
        # v3.10.556: the label already is the address
        # spelled the plain way — example.com for
        # https://example.com, a trailing slash, host
        # case, a percent-encoded space, ME@e.com for
        # mailto:me@e.com — and the sheet repeated the
        # whole address after it.  A label naming a
        # different scheme (http: for https:) or a
        # mailto subject still shows, it says more.
        def fold(value: str) -> str:
            value = _url_unquote(value).strip()
            return value.rstrip("/").casefold() \
                if value != "/" else value

        plain = shown
        if not _SCHEME_RE.match(label):
            plain = re.sub(r"^https?://", "", shown,
                           flags=re.IGNORECASE)
        if fold(label) in (fold(href), fold(shown),
                           fold(plain)):
            return match.group(0)
        return (match.group(0) + ' <span class="link-url">('
                + _html.escape(shown) + ")</span>")

    return _PRINT_LINK_RE.sub(show, html)


def _print_side_visible(html: str) -> bool:
    """True when a rendered card side shows anything."""
    if "<img " in html:
        return True
    return bool(re.sub(r"<[^>]+>", "", html).strip())


def _print_linked_images(cards) -> int:
    """Images the standalone sheet does not carry inside it.

    v3.10.471: a relative ``assets/...`` photo (or a web
    photo) printed as a bare ``<img src>`` in a downloaded
    file, so moving the file — or printing offline — left
    a broken picture with no explanation.  Embedded
    ``data:`` photos travel with the sheet; everything
    else that actually renders is counted so the sheet
    can say so in plain words.
    """
    count = 0
    # v3.10.541: alias/container cards count their
    # linked photos too, like the rows they print as.
    for card in _export_card_list(cards):
        for text in (card.question, card.answer, card.hint):
            # v3.10.501: code is the lesson, not a picture.
            prose = _print_prose(text)
            if "![" not in prose:
                continue
            for _start, _end, _alt, path in _image_spans(prose):
                src = _display_safe(path)
                if src.lower().startswith("data:image/"):
                    continue
                # v3.10.569: count exactly what renders
                # (see _safe_image_src).
                if _safe_image_src(src):
                    count += 1
    return count


def printable_html(cards: list[Card], title: str = "CardMark",
                   language: str = "zh") -> str:
    """Standalone printable HTML: Q/A table, bilingual headings.

    Open in any browser and print / save as PDF.  All card text is
    escaped (Markdown subset rendered safely, images included).

    Long content (v3.8.2): the table is fixed-layout with
    ``overflow-wrap:anywhere``, so one unbroken URL / code
    token / identifier wraps inside its column instead of
    blowing the printed page wide; list markers render once
    (the segment prefix, no extra browser bullet); the header
    row repeats on every printed page.

    Accessibility (v3.8.4): the page language follows the
    caller's locale spelling ("zh-Hant" is Chinese, not
    English), the table carries a caption and scoped column /
    row headers so a screen reader announces "card 3, answer"
    instead of bare cells, hints and tags are labelled in
    words (never icon/colour alone), every text colour meets
    WCAG AA contrast on the pure-white page (the old #888
    number/tag grey was 3.5:1), links get a visible focus
    ring, and reduced-motion / forced-colors preferences are
    honoured even though the sheet itself is static.
    """
    # v3.10.541: the language/title written the way
    # they read are the same language/title — a title
    # stored as lines or {text: ...} printed as the
    # bare "CardMark" (phone: "[object Object]"), a
    # deck object printed without its own name, and
    # 簡體中文 / cht read as English on the phone.
    zh = _clean_language(_side_text(
        language, ("language", "lang", "語言"))) == "zh"
    # Fixed bilingual pairs (v3.8.6): the language-dependent
    # label plus a fixed English suffix printed
    # "Question / Question" in English mode.
    # v3.10.540: dict-shaped cards print like restore
    # reads them (see _export_card_list).
    deck_title = _deck_name(cards) \
        if isinstance(cards, dict) else ""
    cards = _export_card_list(cards)
    # One display-safe line, capped: a deck title is a heading,
    # not a document, and must not inject controls/bidi marks
    # into the <title> a screen reader announces first.
    title = _single_line(_side_text(
        title, _DECK_NAME_KEYS))[:200]
    if (not title or title == "CardMark") and deck_title:
        title = deck_title[:200]
    title = title or "CardMark"
    rows = []
    for i, card in enumerate(cards, start=1):
        # v3.10.501: look-alike tags are one tag (v3.10.472)
        # — the sheet printed #Food #food #Ｆｏｏｄ three
        # times for one tag.
        seen_tags: set[str] = set()
        tag_names = []
        for tag in _tag_items(card.tags):
            # v3.10.569: a tag stored with its hash
            # (#Food, ＃food) printed ##Food / #＃food,
            # and a hash-only tag printed ### — the
            # sheet adds the one hash itself.
            # v3.10.584: "# #food" / "＃ ＃food" printed
            # ##food — hash, space, hash is still one tag.
            text = re.sub(r"^(?:[#＃]\s*)+", "",
                          _single_line(tag)).strip()
            key = _clean_tag_name(text)
            if text and key and key not in seen_tags:
                seen_tags.add(key)
                tag_names.append(text)
        tags = " ".join("#" + text for text in tag_names)
        # v3.10.471: a whitespace-only hint (or one whose
        # only content renders to nothing) printed an empty
        # "提示 / Hint:" line.  v3.10.599: markup around
        # nothing ("** **", "` `") is still nothing — the
        # hint line follows the same visible test as a
        # card side, not whether the HTML string is empty.
        hint_html = _print_link_urls(
            markdown_to_html(_print_text(card.hint),
                             for_print=True)) \
            if (card.hint or "").strip() else ""
        hint = (f'<div class="hint">提示 / Hint: {hint_html}</div>'
                ) if _print_side_visible(hint_html) else ""
        tag_html = (f'<div class="tags">'
                    f'<span class="sr-only">標籤 / Tags: </span>'
                    f'{_html.escape(tags)}</div>') if tags else ""
        question_html = _print_link_urls(
            markdown_to_html(_print_text(card.question),
                             for_print=True))
        answer_html = _print_link_urls(
            markdown_to_html(_print_text(card.answer),
                             for_print=True))
        # v3.10.501: a blank cell read as a printing mistake.
        # An empty side (or one whose only picture cannot
        # print) says so in plain words; a cloze card's
        # answer is already in the question cell.
        if not _print_side_visible(question_html):
            question_html = ('<span class="empty">'
                             '（沒有題目 / no question）</span>')
        if not _print_side_visible(answer_html):
            cloze = card.cloze or any(
                not _is_occlusion_content(content)
                for _s, _e, content
                in _cloze_spans(card.question or ""))
            answer_html = ('<span class="empty">'
                           '（答案在題目裡 / answer is in the '
                           'question）</span>' if cloze else
                           '<span class="empty">'
                           '（沒有答案 / no answer）</span>')
        # A row taller than a page cannot honour
        # break-inside:avoid — browsers clip it or leave a
        # blank page.  Long rows may break across pages.
        # v3.10.556: hint lines and pictures make a row
        # tall too — a 40-line hint or ten photos (each
        # up to 240px) kept break-inside:avoid and could
        # clip / leave a blank page, because only the
        # question/answer lines were counted.
        images = sum(
            len(_image_spans(_print_prose(text)))
            for text in (card.question, card.answer,
                         card.hint))
        long_row = (len(card.question or "")
                    + len(card.answer or "")
                    + len(card.hint or "") > 1200
                    or _PRINT_BREAK_RE.sub(
                        "\n", card.question or "").count("\n")
                    + _PRINT_BREAK_RE.sub(
                        "\n", card.answer or "").count("\n")
                    + _PRINT_BREAK_RE.sub(
                        "\n", card.hint or "").count("\n") > 24
                    or images >= 4)
        rows.append(
            f'<tr{" class=\"long\"" if long_row else ""}>'
            f'<th scope="row" class="num" '
            f'aria-label="第 {i} 張 / Card {i}">{i}</th>'
            f'<td dir="auto">{question_html}'
            f"{hint}{tag_html}</td>"
            f'<td dir="auto">{answer_html}</td>'
            f"</tr>")
    if not rows:
        rows.append(
            '<tr><td colspan="3">尚無字卡 / No flashcards yet.'
            "</td></tr>")
    linked = _print_linked_images(cards)
    linked_note = (
        f'<p class="linked">有 {linked} 張圖片連到原檔案或網路，'
        f'沒有包在這個檔案裡 — 把列印檔搬走、或沒網路時，'
        f'那些圖片可能看不到。 / {linked} '
        f'{"image links" if linked == 1 else "images link"} to '
        f'the original file or the web and are not inside '
        f'this file — they may not show if the file is moved '
        f'or there is no network.</p>') if linked else ""
    return f"""<!DOCTYPE html>
<html lang="{'zh-Hant' if zh else 'en'}" dir="ltr">
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="description" content="CardMark 字卡列印版 / Printable flashcards">
<title>{_html.escape(title)} — CardMark 字卡 / Flashcards</title>
<style>
:root{{color-scheme:light}}
body{{font-family:"jf open huninn","PingFang TC","Microsoft JhengHei",sans-serif;
margin:32px;color:#111111;background:#ffffff}}
h1{{font-family:Georgia,serif;letter-spacing:.04em;break-after:avoid}}
table{{border-collapse:collapse;width:100%;table-layout:fixed}}
th,td{{border:1px solid #ddd;padding:10px 12px;vertical-align:top;
text-align:left;line-height:1.5;overflow-wrap:anywhere}}
th{{background:#f7f7f8}}
thead{{display:table-header-group}}
.num{{background:#fff;color:#595959;width:2.5em;text-align:center;font-weight:400}}
.tags{{color:#595959;font-size:12px;margin-top:6px}}
.hint{{color:#444444;font-size:13px;margin-top:6px}}
.linked{{color:#444444;font-size:13px}}
.link-url{{color:#444444;font-size:13px;overflow-wrap:anywhere}}
.empty{{color:#595959}}
.sr-only{{position:absolute;width:1px;height:1px;padding:0;margin:-1px;
overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}}
ul{{list-style:none;margin:4px 0;padding-left:2px}}
li{{margin:2px 0;overflow-wrap:anywhere}}
code{{background:#f0f0f2;padding:1px 5px;border-radius:5px;
overflow-wrap:anywhere}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;margin:4px 0}}
a{{color:#0645ad;overflow-wrap:anywhere}}
a:visited{{color:#5a3696}}
a:focus-visible{{outline:3px solid #0645ad;outline-offset:2px}}
img{{max-width:100%;max-height:240px;border-radius:12px;
break-inside:avoid}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{
animation:none!important;transition:none!important;
scroll-behavior:auto!important}}}}
@media (forced-colors:active){{th,td{{border-color:CanvasText}}
a:focus-visible{{outline-color:Highlight}}}}
@media print{{@page{{margin:12mm}} body{{margin:0}}
tr{{break-inside:avoid}} tr.long{{break-inside:auto}}}}
</style></head>
<body>
<main>
<h1>CARDMARK · {_html.escape(title)}</h1>
<p>字卡列印版 / Printable flashcards · {len(cards)} 張 / {'card' if len(cards) == 1 else 'cards'}</p>
{linked_note}
<table><caption class="sr-only">字卡清單：題目與答案 / Flashcard list: questions and answers</caption>
<colgroup><col class="num"><col><col></colgroup>
<thead><tr><th scope="col" aria-label="編號 / Number">#</th>
<th scope="col">題目 / Question</th>
<th scope="col">答案 / Answer</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
</main>
</body></html>
"""

class Palette:
    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.enabled else text

    def bold(self, text: str) -> str:
        return self._wrap("1", text)

    def green(self, text: str) -> str:
        return self._wrap("32", text)

    def red(self, text: str) -> str:
        return self._wrap("31", text)

    def cyan(self, text: str) -> str:
        return self._wrap("36", text)

    def dim(self, text: str) -> str:
        return self._wrap("2", text)


def progress_bar(done: int, total: int, width: int = 20) -> str:
    # Width capped (v3.8.4): _safe_int alone let width=10**7
    # build a ten-megabyte string.  Counts clamp at zero so a
    # junk negative never prints as "-5/-1".
    width = max(0, min(200, _safe_int(width)))
    done = max(0, _safe_int(done))
    total = max(0, _safe_int(total))
    filled = int(width * done / total) if total > 0 else width
    filled = max(0, min(width, filled))  # never overflow the bar
    return "[" + "█" * filled + "░" * (width - filled) + f"] {done}/{total}"



# --- Paste-text auto-split (v3.10.35) ------------------------------
# Local, deterministic card generation from pasted notes (no API):
# Q:/A: blocks via parse_text, "term - definition" / tab / colon
# lines, and **bold** spans becoming cloze cards.
_SPLIT_SEPARATORS = ("\t", " — ", " – ", " - ", "：", ": ", "＝", " = ",
                     # v3.10.523: look-alike separators copied
                     # from notes / IME full-width mode.
                     " － ", " − ", " → ", "→", " ⇒ ", "⇒",
                     # v3.10.621: the same arrows typed in
                     # plain ASCII, and a pipe between term
                     # and meaning, are the same separator.
                     " => ", "=>", " -> ", "->", " | ", "|", " ｜ ", "｜")
# v3.10.492: full-width ＊＊bold＊＊ pasted with the IME in
# full-width mode is the same cloze bold.
_SPLIT_BOLD_RE = re.compile(
    r"(?:\*\*([^*]{1,80})\*\*|＊＊([^＊]{1,80})＊＊)")
# v3.10.492: notes copied from a web page carry look-alike
# spaces (NBSP, thin space, ideographic space) around the
# separator and invisible BOM / zero-width space glued to
# terms — "apple\u00a0-\u00a0蘋果" matched no separator and
# the whole line was skipped.  They are the same spaces.
_PASTE_SPACE_RE = re.compile(
    "[\u00a0\u2000-\u200a\u202f\u205f\u3000]")
_PASTE_INVISIBLE_RE = re.compile(
    "[\u200b\ufeff\u2060\u00ad\u180e]")
# v3.10.523: CR-only / Unicode line separators pasted from
# other apps are the same line breaks (the phone split on
# \n only and glued the whole paste into one line).
_PASTE_BREAK_RE = re.compile(r"\r\n?|[\u2028\u2029\u0085\x0b\x0c]")
# Bullet / enumeration prefixes copied with the notes
# (• term, 1、term, (1) term, ① term) are list furniture,
# not part of the question.  v3.10.523: blockquote and
# checkbox furniture too ("> term", "- [ ] term").
_SPLIT_PREFIX_RE = re.compile(
    r"^(?:>\s*|[-*+]\s+\[[ xX]\]\s+|[-*+]\s+|[•・·▪◦]\s*"
    r"|\d+[.)]\s+|\d+、\s*|\(\d+\)\s*|[①-⑳]\s*)")
_SPLIT_HEADING_RE = re.compile(r"^#{1,6}\s+")
_SPLIT_TABLE_SEP_RE = re.compile(r"^:?-{3,}:?$")


def _paste_unwrap(side: str) -> str:
    """A side wholly wrapped in bold/code/link furniture
    reads as the word inside (v3.10.523): a bold term
    before a separator is a term, not a cloze blank."""
    side = side.strip()
    for _ in range(3):
        m = _SPLIT_BOLD_RE.fullmatch(side)
        if m:
            side = (m.group(1) or m.group(2)).strip()
            continue
        m = re.fullmatch(r"`([^`]+)`", side)
        if m:
            side = m.group(1).strip()
            continue
        m = re.fullmatch(r"\[([^\]]+)\]\([^)]*\)", side)
        if m:
            side = m.group(1).strip()
            continue
        break
    return side


def text_to_cards(text: str) -> tuple[list[Card], int]:
    """(cards, skipped_lines) from pasted plain text."""
    cards: list[Card] = []
    seen: set[str] = set()
    skipped = 0
    # v3.10.659 study-guide notes (mirrors mobile): a
    # "# section" heading tags cards under it, and
    # definition sentences split on their own.
    section = ""

    def section_tags():
        return [section] if section else []

    def add(question: str, answer: str, tags=None,
            hint: str = "", cloze: bool = False) -> bool:
        question, answer = question.strip(), answer.strip()
        if not question or not answer or len(question) > 500:
            return False
        key = normalize_question(question)
        if not key or key in seen:
            return False
        seen.add(key)
        cards.append(Card(question=question, answer=answer,
                          tags=list(tags or []),
                          hint=(hint or "").strip(),
                          cloze=bool(cloze)))
        return True

    q_marker = re.compile(
        r"(?i)^(?:" + _Q_WORDS + r")\s*[:：]")
    field_marker = re.compile(
        r"(?i)^(?:" + _A_WORDS + r"|" + _HINT_WORDS + r"|"
        r"tags?|ｔａｇｓ?|標籤)\s*[:：]")
    answer_marker = re.compile(
        r"(?i)^(?:" + _A_WORDS + r")\s*[:：]")

    def looks_like_plain_card(line: str) -> bool:
        stripped = _SPLIT_PREFIX_RE.sub("", line)
        return bool(_SPLIT_BOLD_RE.search(stripped)) or any(
            sep in stripped for sep in _SPLIT_SEPARATORS)

    text = _PASTE_BREAK_RE.sub("\n", _PASTE_INVISIBLE_RE.sub(
        "", _PASTE_SPACE_RE.sub(" ", text or "")))
    blocks = re.split(r"\n\s*\n", text)
    for block in blocks:
        lines = [line.strip() for line in block.splitlines()
                 if line.strip()]
        if not lines:
            continue
        # v3.10.523: Q:/A: lines copied inside a list
        # ("- Q: apple / - A: 蘋果") are the same markers;
        # they used to become two fake cards (Q -> apple).
        if any(q_marker.match(_SPLIT_PREFIX_RE.sub("", line))
               for line in lines):
            # Q:/A: segment(s) plus plain lines around them.
            # Hint/Tags lines and non-card continuation lines
            # belong to the segment: dropping them lost hints
            # and turned "Tags: geo" into a fake card.
            segment: list[str] = []
            plain: list[str] = []

            def flush_segment() -> None:
                nonlocal skipped
                if segment:
                    parsed, _issues = parse_text(
                        "\n".join(segment))
                    for card in parsed:
                        if not add(card.question, card.answer,
                                   list(card.tags) + section_tags(),
                                   card.hint, card.cloze):
                            skipped += 1
                    segment.clear()

            for line in lines:
                bare = _SPLIT_PREFIX_RE.sub("", line)
                if q_marker.match(bare):
                    flush_segment()
                    segment.append(bare)
                elif segment and field_marker.match(bare):
                    segment.append(bare)
                elif segment and not (
                        any(answer_marker.match(item)
                            for item in segment)
                        and looks_like_plain_card(line)):
                    segment.append(line)
                elif segment:
                    flush_segment()
                    plain.append(line)
                else:
                    plain.append(line)
            flush_segment()
            lines = plain
            if not lines:
                continue
        def split_line(line: str):
            # v3.10.523: the earliest separator is the split
            # — priority order split "apple: 蘋果 - fruit"
            # at the hyphen inside the answer.
            best = None
            for sep in _SPLIT_SEPARATORS:
                at = line.find(sep)
                if at >= 0 and (best is None or at < best[0]
                                or (at == best[0]
                                    and len(sep) > len(best[1]))):
                    best = (at, sep)
            if best is None:
                return None
            at, sep = best
            return line[:at], line[at + len(sep):]

        def table_cells(line: str):
            if not line.startswith("|"):
                return None
            cells = [c.strip() for c in line.strip("|").split("|")]
            return cells if len(cells) >= 2 else None

        for index, raw_line in enumerate(lines):
            line = _SPLIT_PREFIX_RE.sub("", raw_line)
            # v3.10.523: a pasted Markdown table row is a
            # card; its header and --- separator row are
            # furniture, not skipped lines.
            cells = table_cells(line)
            if cells is not None:
                if all(_SPLIT_TABLE_SEP_RE.match(c or "---")
                       for c in cells):
                    continue
                nxt = (table_cells(_SPLIT_PREFIX_RE.sub(
                    "", lines[index + 1]))
                    if index + 1 < len(lines) else None)
                if nxt and all(
                        _SPLIT_TABLE_SEP_RE.match(c or "---")
                        for c in nxt):
                    continue
                if not add(_paste_unwrap(cells[0]),
                           " | ".join(_paste_unwrap(c)
                                      for c in cells[1:]),
                           section_tags()):
                    skipped += 1
                continue
            heading = bool(_SPLIT_HEADING_RE.match(line))
            if heading:
                line = _SPLIT_HEADING_RE.sub("", line)
            parts = split_line(line)
            if parts is not None:
                left, right = parts
                # A bold/code/link term or answer beside a
                # separator is a plain card, not a cloze.
                if (_paste_unwrap(left) != left.strip()
                        or _paste_unwrap(right) != right.strip()
                        or not _SPLIT_BOLD_RE.search(line)):
                    if not add(_paste_unwrap(left),
                               _paste_unwrap(right),
                               section_tags()):
                        skipped += 1
                    continue
            bold = [a or b for a, b in
                    _SPLIT_BOLD_RE.findall(line)]
            if bold:
                question = _SPLIT_BOLD_RE.sub("[...]", line)
                if not add(question, "; ".join(
                        b.strip() for b in bold),
                        section_tags(), cloze=True):
                    skipped += 1
                continue
            definition = None if heading else (
                re.match(r"^(.{1,40}?)(?:是指|定義為|意思是|指的是)"
                         r"\s*(.+)$", line) or
                re.match(r"(?i)^(.{1,40}?)\s+"
                         r"(?:is defined as|means)\s+(.+)$", line))
            if definition:
                if not add(_paste_unwrap(definition.group(1)),
                           definition.group(2).strip(),
                           section_tags()):
                    skipped += 1
                continue
            if heading:
                section = _paste_unwrap(line)[:40]
                continue  # heading tags the cards below it
            skipped += 1
    return cards, skipped

def parse_grade(text: str) -> int | None:
    text = _scalar_text(text).strip().lower()
    if text in ("1", "2", "3", "4"):
        return int(text)
    return _GRADE_ALIASES.get(text)


def run_drill(cards: list[Card], stats: dict[str, dict], *,
              reverse: bool = False, type_mode: bool = False,
              palette: Palette | None = None,
              daily: dict[str, dict] | None = None,
              algorithm: str = "sm2",
              retention: float = DEFAULT_RETENTION,
              input_fn=input, print_fn=print,
              on_grade=None) -> dict:
    palette = palette or Palette(False)
    total = len(cards)
    reviewed = correct = streak = best_streak = 0
    grade_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    started = time.monotonic()

    try:
        for i, card in enumerate(cards, start=1):
            prompt, expected = ((card.answer, card.question) if reverse
                                else (card.question, card.answer))
            print_fn("")
            print_fn(palette.dim(progress_bar(i - 1, total)))
            label = "A" if reverse else "Q"
            print_fn(palette.bold(f"[{i}/{total}] {label}: {prompt}"))
            if card.tags:
                # v3.10.25: tags print before reveal, so a tag
                # containing the expected answer (punctuation
                # ignored, "#paris" vs "Paris.") stays hidden.
                shown_tags = [
                    t for t in card.tags
                    if not _hint_leaks(t, expected)]
                if shown_tags:
                    print_fn(palette.dim(
                        "Tags: / 標籤："
                        + " ".join("#" + t for t in shown_tags)))

            if type_mode:
                typed = input_fn("Your answer ('q' to quit)（你的答案，輸入 q 結束）: ")
                if typed.strip().lower() == "q":
                    break
                ok = normalize_answer(typed) == normalize_answer(expected)
                grade = 3 if ok else 1
                print_fn(palette.green("Correct!（答對了！）") if ok
                         else palette.red("Not quite.（還差一點）"))
                print_fn(f"{'Q' if reverse else 'A'}: {expected}")
            else:
                action = input_fn("Press Enter to reveal answer ('q' to quit)"
                                "（按 Enter 顯示答案，輸入 q 結束）: ")
                if action.strip().lower() == "q":
                    break
                print_fn(palette.cyan(f"{'Q' if reverse else 'A'}: {expected}"))
                grade = None
                while grade is None:
                    raw = input_fn("Grade: 1 Again / 2 Hard / 3 Good / 4 Easy "
                                   "(y/n also works, 'q' to quit)"
                                   "（評分：1 重來／2 困難／3 良好／4 簡單，"
                                   "也可輸入 y/n，q 結束）: ")
                    if raw.strip().lower() == "q":
                        grade = 0
                        break
                    grade = parse_grade(raw)
                    if grade is None:
                        print_fn("Please enter 1, 2, 3, 4, y or n."
                                 "（請輸入 1、2、3、4、y 或 n）")
                if grade == 0:
                    break

            rec = stats.setdefault(card.id, _blank_record(card))
            rec["question"], rec["answer"] = card.question, card.answer
            schedule_update(rec, grade, algorithm=algorithm,
                            retention=retention)
            if daily is not None:
                record_review_day(daily, grade)
            grade_counts[grade] += 1
            reviewed += 1
            if on_grade is not None:
                on_grade(reviewed)
            if grade >= 2:
                correct += 1
                streak += 1
                best_streak = max(best_streak, streak)
                if streak >= 3:
                    print_fn(palette.green(f"🔥 Streak: {streak}（連對）"))
            else:
                streak = 0
            print_fn(palette.dim(
                f"Next review in {rec['interval']} "
                f"{_count_noun(rec['interval'], 'day')} "
                f"(due {rec['due']}, ease {rec['ease']})"
                "（下次複習間隔／到期日／難度係數）"))
    except (KeyboardInterrupt, EOFError):
        print_fn("\nSession interrupted.（已中斷本次練習）")

    elapsed = time.monotonic() - started
    return {"reviewed": reviewed, "correct": correct,
            "best_streak": best_streak, "elapsed": elapsed, "total": total,
            "grade_counts": grade_counts}


def _cli_error(message: str, code: int = 2) -> int:
    """One CLI error shape (v3.7.9): ``Error: ...`` on stderr,
    English lead + Chinese explanation, and the exit code —
    2 for usage/file problems, 1 for data problems (no cards,
    check failures, an import that landed nothing).  Returns
    the code so callers read ``return _cli_error(...)``."""
    print(f"Error: {message}", file=sys.stderr)
    return code


def _cli_warning(message) -> None:
    """``Warning: ...`` on stderr; stdout stays machine-clean."""
    print(f"Warning: {message}", file=sys.stderr)


def _cli_read_text(path: Path) -> str | None:
    """Read a CLI input file; a permission/encoding failure is
    a friendly error + exit 2, not a traceback (v3.7.9)."""
    try:
        return decode_text_bytes(path.read_bytes())
    except (OSError, UnicodeDecodeError) as exc:
        _cli_error(f"cannot read {path}: {exc}"
                   "（無法讀取這個檔案，請確認它存在、"
                   "是 UTF-8 文字檔且有讀取權限）")
        return None


def _cli_write_text(path: Path, text: str) -> bool:
    """Write a CLI output file, same error shape as reading."""
    try:
        _atomic_write_text(path, text, new_file_mode=0o644)
    except OSError as exc:
        _cli_error(f"cannot write {path}: {exc}"
                   "（無法寫入這個檔案，請確認資料夾存在"
                   "且有寫入權限）")
        return False
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cardmark",
        description="Turn Markdown Q:/A: notes into terminal flashcard "
                    "drills with SM-2 spaced repetition."
                    "（把 Markdown Q:/A: 筆記變成終端機字卡練習，"
                    "支援 SM-2 間隔重複）")
    parser.add_argument("decks", nargs="*", type=Path,
                        help="Markdown deck files or folders "
                             "(directories are searched recursively)"
                             "（Markdown 牌組檔案或資料夾，資料夾會遞迴搜尋）")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    parser.add_argument("--shuffle", action="store_true", help="Shuffle cards（隨機洗牌）")
    parser.add_argument("--seed", type=int, default=None,
                        help="Seed for reproducible shuffling (implies --shuffle)（洗牌種子，可重現）")
    parser.add_argument("--limit", type=int, default=None,
                        help="Drill at most N cards（最多練 N 張）")
    parser.add_argument("--tag", action="append", default=[],
                        help="Only cards with this tag (repeatable)（只練此標籤，可重複）")
    parser.add_argument("--list-tags", action="store_true",
                        help="List all tags with card counts and exit（列出標籤與張數）")
    parser.add_argument("--missed-only", action="store_true",
                        help="Drill only cards you previously missed（只練答錯過的卡）")
    parser.add_argument("--due-only", action="store_true",
                        help="Drill only cards due for review (incl. new cards)（只練到期卡，含新卡）")
    parser.add_argument("--favorites-only", action="store_true",
                        help="Drill only star-favourited cards（只練收藏卡）")
    parser.add_argument("--search", default=None, metavar="TEXT",
                        help="Only cards whose question, answer, hint "
                             "or tags match TEXT（只練符合搜尋文字的卡）")
    parser.add_argument("--reverse", action="store_true",
                        help="Show the answer first and recall the question（反向：先看答案想題目）")
    parser.add_argument("--type", dest="type_mode", action="store_true",
                        help="Type your answer; it is checked automatically（打字作答，自動批改）")
    parser.add_argument("--stats", action="store_true",
                        help="Print a statistics report and exit（印出統計報告）")
    parser.add_argument("--check", action="store_true",
                        help="Check decks for missing answers, duplicates and "
                             "unclosed code fences; exit 1 on problems"
                             "（檢查牌組：缺答案／重複／未關閉程式碼區塊）")
    parser.add_argument("--leeches-only", action="store_true",
                        help="Drill only hard cards (wrong at "
                             "least 4 times, or very hard to "
                             "remember)（只練困難卡）")
    parser.add_argument("--mistakes-only", action="store_true",
                        help="Drill the mistake book: recently missed "
                             "cards, weakest first (two correct in a "
                             "row graduates a card out)"
                             "（練錯題本：最弱優先，連對兩次畢業）")
    parser.add_argument("--import", dest="import_file", type=Path,
                        default=None, metavar="FILE",
                        help="Import a CSV/TSV/Anki txt file and write "
                             "a Markdown deck (to --output or stdout); "
                             "duplicate questions are skipped"
                             "（匯入 CSV/TSV/Anki 檔，寫成 Markdown 牌組）")
    parser.add_argument("--export",
                        choices=["csv", "anki", "print", "share",
                                 "md"],
                        default=None,
                        help="Export cards as CSV, Anki TSV, printable "
                             "HTML, a share pack or a Markdown deck "
                             "and exit"
                             "（匯出 CSV／Anki／列印 HTML／分享包／"
                             "Markdown 牌組）")
    parser.add_argument("--output", type=Path, default=None,
                        help="Write --export output to this file instead of stdout（輸出寫入檔案）")
    parser.add_argument("--split-text", type=Path, default=None,
                        metavar="FILE",
                        help="Split a text file into cards and write"
                             " a deck (貼上文字自動切卡）")
    parser.add_argument("--scheduler", choices=("sm2", "fsrs"),
                        default="sm2",
                        help="Scheduling algorithm（排程演算法）")
    parser.add_argument("--retention", type=float,
                        default=DEFAULT_RETENTION,
                        help="FSRS desired retention 0.80-0.97"
                             "（FSRS 目標保留率）")
    parser.add_argument("--no-color", action="store_true",
                        help="Disable ANSI colors (also honors NO_COLOR)（關閉顏色）")
    parser.add_argument("--import-share", type=Path, default=None,
                        metavar="FILE",
                        help="Import a .cardmark.json share pack "
                             "(or a file containing a CM1. share "
                             "code) and write a Markdown deck "
                             "(to --output or stdout)"
                             "（匯入分享包或分享碼，寫成 Markdown 牌組）")
    parser.add_argument("--study-plan", type=str, default=None,
                        metavar="YYYY-MM-DD",
                        help="Print the study-plan forecast for "
                             "this target date and exit（印出學習計畫預測）")
    parser.add_argument("--daily-new", type=int,
                        default=PLAN_DEFAULT_NEW,
                        help="Daily new-card quota for --study-plan（每日新卡配額）")
    parser.add_argument("--today", action="store_true",
                        help="Drill today's recommended session "
                             "(mistake book + due + new cards "
                             "under the --daily-new/--daily-review "
                             "quotas, smart-shuffled)"
                             "（練今日推薦：錯題＋到期＋新卡）")
    parser.add_argument("--daily-review", type=int,
                        default=PLAN_DEFAULT_REVIEW,
                        help="Daily review quota for --study-plan（每日複習配額）")
    parser.add_argument("--stats-file", type=Path, default=STATS_FILE,
                        help=f"Stats file path (default: {STATS_FILE})（統計檔路徑）")
    return parser


def _same_file_path(first: Path, second: Path) -> bool:
    """Same file via spelling, symlink, or hard link."""
    try:
        if Path(first).resolve() == Path(second).resolve():
            return True
    except (OSError, RuntimeError):
        pass
    try:
        return Path(first).exists() and Path(second).exists() \
            and os.path.samefile(first, second)
    except OSError:
        return False


def _output_overwrites_input(output: Path | None,
                             inputs) -> bool:
    """True (with an error printed) when ``--output`` would
    overwrite one of the input files (v3.7.5): exporting or
    importing onto the source deck destroyed it."""
    if output is None:
        return False
    for source in inputs:
        if source is not None and _same_file_path(output, source):
            _cli_error(f"--output {output} would overwrite "
                       f"input file {source}; refusing."
                       "（輸出檔會覆蓋輸入檔，已取消，"
                       "請換一個輸出路徑）")
            return True
    return False


def main(argv: list[str] | None = None) -> int:
    """CLI entry.  Exit codes: 0 ok · 1 data problem (no
    cards, --check problems, empty import) · 2 usage or file
    problem.  Errors/warnings go to stderr as ``Error:`` /
    ``Warning:`` with a Chinese explanation (v3.7.9)."""
    # Windows consoles default to cp1252/cp950; bilingual output
    # must not crash with UnicodeEncodeError (CI v3.8.6).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError, OSError):
            pass
    args = build_parser().parse_args(argv)

    if args.import_share is not None:
        if not args.import_share.is_file():
            return _cli_error(
                f"file not found -> {args.import_share}"
                "（找不到檔案，請確認路徑是否正確）")
        if _output_overwrites_input(
                args.output,
                [args.import_share, args.stats_file, *args.decks]):
            return 2
        text = _cli_read_text(args.import_share)
        if text is None:
            return 2
        try:
            parsed = parse_share_pack(text)
        except ValueError:
            try:
                parsed = decode_share_code(text)
            except ValueError as exc:
                return _cli_error(str(exc))
        deck_text = cards_to_deck_text(
            parsed["cards"], title=parsed["name"])
        if args.output:
            if not _cli_write_text(args.output, deck_text):
                return 2
            print(f"Imported {parsed['card_count']} "
                  f"{_count_noun(parsed['card_count'], 'card')} "
                  f"from share pack '{parsed['name']}' "
                  f"to {args.output}.（已從分享包匯入）")
        else:
            sys.stdout.write(deck_text)
        return 0

    if args.split_text is not None:
        if not args.split_text.is_file():
            return _cli_error(
                f"file not found -> {args.split_text}"
                "（找不到檔案，請確認路徑是否正確）")
        if _output_overwrites_input(
                args.output, [args.split_text, args.stats_file]):
            return 2
        split_source = _cli_read_text(args.split_text)
        if split_source is None:
            return 2
        split_cards, split_skipped = text_to_cards(split_source)
        if not split_cards:
            return _cli_error(
                "no cards could be split from that text; try "
                "one \"term - definition\" per line, or Q:/A: "
                "blocks（切不出卡片：試試一行「詞彙 - 定義」，"
                "或 Q: 題目／A: 答案）", 1)
        deck_text = cards_to_deck_text(
            split_cards, title=args.split_text.stem or "Split")
        if args.output:
            if not _cli_write_text(args.output, deck_text):
                return 2
            print(f"Split {len(split_cards)} {_count_noun(len(split_cards), 'card')} to "
                  f"{args.output} ({split_skipped} {_count_noun(split_skipped, 'line')} "
                  "skipped).（切卡完成）")
        else:
            sys.stdout.write(deck_text)
        return 0

    if args.import_file is not None:
        if not args.import_file.is_file():
            return _cli_error(
                f"file not found -> {args.import_file}"
                "（找不到檔案，請確認路徑是否正確）")
        existing: list[Card] = []
        deck_files: list[Path] = []
        if args.decks:
            deck_files, _missing = collect_deck_files(args.decks)
            existing, _issues = load_decks(deck_files)
        if _output_overwrites_input(
                args.output,
                [args.import_file, args.stats_file,
                 *args.decks, *deck_files]):
            return 2
        if args.import_file.suffix.lower() == ".apkg":
            imported, warnings = parse_apkg(args.import_file)
            known = {normalize_question(card.question)
                      for card in existing}
            imported = [card for card in imported
                        if normalize_question(card.question)
                        not in known]
        else:
            import_text = _cli_read_text(args.import_file)
            if import_text is None:
                return 2
            imported, warnings = parse_import_text(
                import_text,
                fmt=args.import_file.suffix,
                source=str(args.import_file),
                existing=existing)
        for warning in warnings:
            _cli_warning(warning)
        if not imported:
            # v3.10.14: an empty import must not overwrite the
            # output file with a title-only deck.
            return 1
        deck_text = cards_to_deck_text(
            imported, title=args.import_file.stem or "Imported")
        if args.output:
            if not _cli_write_text(args.output, deck_text):
                return 2
            print(f"Imported {len(imported)} "
                  f"{_count_noun(len(imported), 'card')} to {args.output} "
                  f"({len(warnings)} "
                  f"{_count_noun(len(warnings), 'warning')}).（匯入完成）")
            summary = import_summary(imported, warnings)
            if summary["detail_en"]:
                print(f"  {summary['detail_en']}"
                      f"（{summary['detail_zh']}）")
        else:
            sys.stdout.write(deck_text)
        return 0 if imported else 1

    if not args.decks:
        return _cli_error(
            "please provide at least one deck file or directory."
            "（請至少提供一個牌組檔案或資料夾）")

    files, missing = collect_deck_files(args.decks)
    if missing:
        for path in missing:
            _cli_error(f"file not found -> {path}"
                       "（找不到檔案，請確認路徑是否正確）")
        return 2
    if not files:
        return _cli_error(
            "no Markdown deck files found."
            "（找不到 Markdown 牌組檔，請確認路徑裡有 .md 檔案）")
    if _output_overwrites_input(
            args.output, [*files, *args.decks, args.stats_file]):
        return 2

    cards, issues = load_decks(files)
    try:
        stats = load_stats(args.stats_file, cards)
        daily = load_daily(args.stats_file)
    except OSError as exc:
        return _cli_error(
            f"cannot read stats file {args.stats_file}: {exc}"
            "（無法讀取進度檔，已停止，以免覆蓋既有進度）")
    stats_base = copy.deepcopy(stats)
    daily_base = copy.deepcopy(daily)

    if args.check:
        problems = check_cards(cards, issues)
        # Missing photo files warn but never fail the check.
        for warning in image_warnings(cards):
            print(f"Warning: {warning.source}:{warning.line}: "
                  f"{warning.message.removeprefix('warning: ')}")
        if problems:
            for problem in problems:
                print(str(problem))
            print(f"\n{len(problems)} {_count_noun(len(problems), 'problem')} found in {len(cards)} {_count_noun(len(cards), 'card')}."
                  "（檢查發現問題）")
            return 1
        print(f"OK: {len(cards)} {_count_noun(len(cards), 'card')}, no problems found.（檢查通過）")
        return 0

    # A deck that could not be read (e.g. not UTF-8) is skipped
    # by load_decks; say so instead of silently studying less.
    for issue in issues:
        _cli_warning(issue)

    if not cards:
        return _cli_error(
            "no cards found. Supported formats: Q:/A:, "
            "Question:/Answer:, 題目：/答案：, **Q**/**A**, "
            "## heading + content, --- front/back, - bullet Q&A. "
            "Check README.md for the deck format."
            "（找不到任何卡片，請確認牌組格式）", code=1)

    if args.list_tags:
        counts: dict[str, int] = {}
        for card in cards:
            for tag in card.tags:
                counts[tag] = counts.get(tag, 0) + 1
        if not counts:
            print("No tags found.（找不到標籤）")
        for tag, count in sorted(counts.items()):
            print(f"#{tag}: {count}")
        return 0

    if args.search:
        cards = search_cards(cards, args.search)
    if args.mistakes_only and not (args.tag or args.missed_only
                                   or args.due_only
                                   or args.favorites_only
                                   or args.leeches_only):
        # Weakest-first order is the point of the book.
        selected = mistake_cards(cards, stats)
    else:
        selected = filter_cards(cards, stats, tags=args.tag, exclude_suspended=True,
                                missed_only=args.missed_only,
                                due_only=args.due_only,
                                favorites_only=args.favorites_only,
                                leeches_only=args.leeches_only,
                                mistakes_only=args.mistakes_only)

    if args.today:
        # Quota-only plan from the same flags --study-plan uses.
        # Filters/search scope the recommendation too, and the
        # banner goes to stderr when stdout carries an export
        # so CSV/Anki output stays machine-readable (v3.10.384).
        scoped = selected if (args.tag or args.missed_only
                              or args.due_only
                              or args.favorites_only
                              or args.leeches_only
                              or args.mistakes_only
                              or args.search) else cards
        rec = today_recommendation(
            scoped, stats, daily, {
                "daily_new": args.daily_new,
                "daily_review": args.daily_review})
        print(f"Today's recommendation: {rec['total']} {_count_noun(rec['total'], 'card')} "
              f"(mistakes {rec['mistakes']} · due {rec['due']} · "
              f"new {rec['new']})（今日推薦：錯題／到期／新卡）",
              file=sys.stderr if (args.export
                                  and not args.output)
              else sys.stdout)
        selected = rec["cards"]
        if not selected:
            # v3.10.448: an empty deck / empty filter is
            # not a rest day; name the real next step.
            if not cards:
                print("This deck has no cards yet — add or "
                      "import cards first.（這個牌組還沒有卡，"
                      "先新增或匯入卡片）")
            elif not scoped:
                print("No cards match the current filter — "
                      "clear the filter to see everything."
                      "（沒有符合篩選的卡，清掉篩選看全部）")
            else:
                print("Nothing due, missed or new — rest day!"
                      "（今天休息）")
            return 0
    elif args.study_plan:
        info = study_plan_forecast(
            cards, stats, daily, {
                "target_date": args.study_plan,
                "daily_new": args.daily_new,
                "daily_review": args.daily_review})
        print(f"Study plan -> {info['target_date']} "
              f"({info['days_left']} "
              f"{_count_noun(info['days_left'], 'day')} left, "
              f"status: {info['status']})")
        print(f"Unseen {info['unseen']} · due today "
              f"{info['due_today']} · today quota "
              f"{info['today_target']} "
              f"(new {info['new_quota']} + "
              f"review {info['review_quota']}), "
              f"done {info['today_done']} "
              f"({info['today_percent']}%)"
              "（學習計畫：未學／今日到期／今日配額／完成率）")
        print(f"Projected finish: "
              f"{info['projected_finish'] or 'never at this pace'}"
              "（預計完成日期）")
        for day in info["forecast"][:7]:
            print(f"  {day['date']}: new {day['new']} + "
                  f"review {day['review_load']} "
                  f"= {day['total']}")
        return 0

    if args.stats:
        print(stats_report(selected if (args.today or args.tag or args.missed_only
                                        or args.due_only
                                        or args.favorites_only or args.leeches_only
                                        or args.mistakes_only
                                        or args.search) else cards,
                           stats, daily=daily))
        return 0

    if args.export:
        if not selected:
            # v3.10.25: an empty export refuses instead of
            # overwriting the output file with a header-only
            # shell (same rule as the empty import above).
            return _cli_error(
                "no cards match your filters; nothing exported."
                "（沒有符合篩選的卡片，未匯出，輸出檔未更動）",
                code=1)
        output = export_cards(selected, args.export)
        if args.output:
            if not _cli_write_text(args.output, output):
                return 2
            print(f"Exported {len(selected)} {_count_noun(len(selected), 'card')} to {args.output}.（匯出完成）")
        else:
            sys.stdout.write(output)
        return 0

    if not selected:
        print("No cards match your filters. Nothing to review right now!"
              "（沒有符合篩選的卡片）")
        return 0

    if (args.shuffle or args.seed is not None) and not args.today:
        random.Random(args.seed).shuffle(selected)
    if args.limit is not None:
        selected = selected[:max(0, args.limit)]
    if not selected:
        print("No cards selected.（沒有選到卡片）")
        return 0

    color_enabled = (sys.stdout.isatty() and not args.no_color
                     and "NO_COLOR" not in os.environ)

    def _cli_persist_stats() -> None:
        nonlocal stats_base, daily_base
        merged_stats, merged_daily = persist_stats_merged(
            stats, daily, args.stats_file,
            base_stats=stats_base, base_daily=daily_base,
            cards=cards)
        stats.clear()
        stats.update(merged_stats)
        daily.clear()
        daily.update(merged_daily)
        stats_base = copy.deepcopy(stats)
        daily_base = copy.deepcopy(daily)

    def _cli_on_grade(reviewed: int) -> None:
        if reviewed % STATS_SAVE_EVERY != 0:
            return
        try:
            _cli_persist_stats()
        except OSError as exc:
            _cli_warning(
                f"could not save progress: {exc}"
                "（這次進度還沒寫入，稍後會再試）")

    result = run_drill(selected, stats, reverse=args.reverse,
                       type_mode=args.type_mode,
                       palette=Palette(color_enabled), daily=daily,
                       algorithm=args.scheduler,
                       retention=args.retention,
                       on_grade=_cli_on_grade)
    # Only a session that actually reviewed something may rewrite
    # the stats file (v3.7.5): quitting at the first card used to
    # overwrite a corrupt / future-version file with the healed
    # empty payload, silently clearing it.
    if result["reviewed"] > 0:
        try:
            _cli_persist_stats()
        except OSError as exc:
            return _cli_error(
                f"cannot write stats file {args.stats_file}: {exc}"
                "（無法寫入進度檔，既有進度未覆蓋）")

    if result["reviewed"]:
        accuracy = result["correct"] / result["reviewed"] * 100
        print(f"\nDone! Reviewed {result['reviewed']} {_count_noun(result['reviewed'], 'card')}: "
              f"{result['correct']} right, "
              f"{result['reviewed'] - result['correct']} missed "
              f"({accuracy:.0f}% accuracy).（完成！正確率）")
        print(f"Best streak: {result['best_streak']} · "
              f"Time: {result['elapsed']:.0f}s（最佳連對／用時）")
        print(f"Progress saved to {args.stats_file}.（進度已儲存）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
