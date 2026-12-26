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
import csv
import hashlib
import html as _html
import io
import json
import os
import random
import re
import sys
import tempfile
import time
import unicodedata
import zlib
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

__version__ = "3.7.3"

STATS_FILE = Path(".flashdrill_stats.json")

_TAG_RE = re.compile(r"(?<!\S)#([A-Za-z0-9][A-Za-z0-9_\-/]*)")
_CLOZE_RE = re.compile(r"\{\{(.+?)\}\}", re.DOTALL)
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
# Markdown image: ![alt](path) or ![alt](path "title").  Paths with
# spaces must be <angle-bracketed> in Markdown; the GUI writes plain
# relative paths under assets/, so the simple form is all we need.
_IMAGE_RE = re.compile(
    r"!\[([^\]]*)\]\(\s*(?:<([^>]+)>|([^\s)]+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")

# Card markers, shared by the deck parser, the card-block span
# simulator and the deck-text writer's escaping (v3.7.2 QA: the
# span logic used to recognise only ``Q:`` and swallowed the next
# card in every other format).
_Q_MARKER_RE = re.compile(
    r"^(?:(?:\*\*|__)\s*(?:q|question|front|題目|問題|正面)"
    r"\s*[:：]?\s*(?:\*\*|__)\s*[:：]?\s*|"
    r"(?:q|question|front|題目|問題|正面)\s*[:：]\s*)(.*)$",
    re.IGNORECASE)
_A_MARKER_RE = re.compile(
    r"^(?:(?:\*\*|__)\s*(?:a|answer|back|答案|背面)"
    r"\s*[:：]?\s*(?:\*\*|__)\s*[:：]?\s*|"
    r"(?:a|answer|back|答案|背面)\s*[:：]\s*)(.*)$",
    re.IGNORECASE)
_HINT_MARKER_RE = re.compile(
    r"^(?:(?:\*\*|__)\s*(?:hint|提示)\s*[:：]?\s*(?:\*\*|__)"
    r"\s*[:：]?\s*|(?:hint|提示)\s*[:：]\s*)(.*)$", re.IGNORECASE)
_TAGS_MARKER_RE = re.compile(
    r"^(?:(?:\*\*|__)\s*(?:tags?|標籤)\s*[:：]?\s*(?:\*\*|__)"
    r"\s*[:：]?\s*|(?:tags?|標籤)\s*[:：]\s*)(.*)$", re.IGNORECASE)
_HEADING_RE = re.compile(r"^#{2,6}\s+(.+?)\s*#*\s*$")
_TITLE_RE = re.compile(r"^#\s+")
_LIST_RE = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(\S.*?)\s*$")
_SEPARATOR_RE = re.compile(r"-{3,}|\*{3,}|_{3,}")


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
        while i < n and text[i].isspace():
            i += 1
        path = None
        if i < n and text[i] == "<":
            close = text.find(">", i + 1)
            if close > i + 1:
                path = text[i + 1:close]
                i = close + 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] != ")":
                j += 1
            if j > i:
                path = text[i:j]
                i = j
        if path is None:
            pos = bracket + 1
            continue
        # Optional title, then the closing paren.
        k = i
        while k < n and text[k].isspace():
            k += 1
        if k > i and k < n and text[k] in "\"'":
            quote = text.find(text[k], k + 1)
            if quote >= 0:
                k = quote + 1
                while k < n and text[k].isspace():
                    k += 1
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

    @property
    def id(self) -> str:
        cached = self._id_cache
        if cached is not None and cached[0] == self.question \
                and cached[1] == self.answer:
            return cached[2]
        digest = hashlib.sha256(
            (self.question + "\x00" + self.answer).encode("utf-8")
        ).hexdigest()[:16]
        self._id_cache = (self.question, self.answer, digest)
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


def _card_typed_norm(card: Card, answer: bool = True) -> str:
    """normalize_typed_answer of the card's speech text (the
    exact form the typed/test eligibility checks compare)."""
    cache = _card_cache(card)
    key = "typed_a" if answer else "typed_q"
    if key not in cache:
        cache[key] = normalize_typed_answer(
            _card_speech(card, answer))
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

    def __str__(self) -> str:
        return f"{self.source}:{self.line}: {self.message}"


_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_SEPARATOR_FULL_RE = re.compile(r"-{3,}|\*{3,}|_{3,}")
_TITLE_LINE_RE = re.compile(r"#\s+")
_INDENTED_RE = re.compile(r"\s{2,}\S")
_HEADING_Q_RE = re.compile(
    r"q|question|front|題目|問題|正面", re.IGNORECASE)
_HEADING_A_RE = re.compile(
    r"a|answer|back|答案|背面", re.IGNORECASE)


def _extract_tags(text: str) -> tuple[str, list[str]]:
    if "#" not in text:
        return _MULTI_SPACE_RE.sub(" ", text).strip(), []
    matches = list(_TAG_RE.finditer(text))
    if not matches:
        return _MULTI_SPACE_RE.sub(" ", text).strip(), []
    tags = [m.group(1).lower() for m in matches]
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


def _parse_tags_line(text: str) -> list[str]:
    parts = re.split(r"[,\s]+", text.strip())
    return [p.lstrip("#").lower() for p in parts if p.strip("#")]


def strip_bom(text: str) -> str:
    """Drop leading UTF-8 BOM(s) (``\\ufeff``).

    Windows editors and Excel love writing one; left in place it
    glued itself to the first line, so ``\\ufeffQ:`` never matched
    a marker and a ``## heading`` first card vanished entirely.
    Only the very start is touched — a BOM mid-text is content.
    """
    return (text or "").lstrip("\ufeff")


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


def _escape_question_first_line(line: str) -> str:
    """Escape inline ``#tags`` on a written question's first line
    so they stay question text instead of becoming tags."""
    return re.sub(r"(?<!\S)#(?=[A-Za-z0-9])", r"\\#", line)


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

    def reset() -> None:
        nonlocal q_lines, a_lines, hint_lines, tags, state, kind, saw_blank
        q_lines, a_lines, hint_lines, tags = [], [], [], []
        state, kind = None, None
        saw_blank = False

    def finalize() -> None:
        if state is None:
            return
        question = "\n".join(q_lines).strip()
        answer = "\n".join(a_lines).strip()
        cloze_answers = [c for _s, _e, c in _cloze_spans(question)] \
            if "{{" in question else []
        is_cloze = bool(cloze_answers)
        if is_cloze:
            question = _sub_cloze(question, "[...]")
            if not answer:
                answer = "; ".join(a.strip() for a in cloze_answers)
        if not question:
            issues.append(Issue(source, card_line,
                                "card with an empty question"))
        elif not answer:
            issues.append(Issue(
                source, card_line,
                f"missing answer for question: {question.splitlines()[0][:60]!r}"))
        else:
            cards.append(Card(question=question, answer=answer,
                              tags=sorted(set(tags)),
                              hint="\n".join(hint_lines).strip(),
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
                target = {"q": q_lines, "hint": hint_lines}.get(
                    state, a_lines)
                target.append(raw.rstrip())
            if is_fence:
                in_fence = False
            continue
        if is_fence:
            in_fence = True
            fence_line = lineno
            if state is not None:
                target = {"q": q_lines, "hint": hint_lines}.get(
                    state, a_lines)
                target.append(raw.rstrip())
            else:
                pending = []
            continue

        # Backslash-escaped content line (written by the deck
        # writer for marker-like / blank content lines): content,
        # never structure.
        escaped = _escaped_deck_content(raw)
        if escaped is not None:
            saw_blank = False
            if state is None:
                pending.append((lineno, escaped.rstrip()))
            elif state == "tags":
                pass  # stray lines after Tags: are ignored, as before
            elif kind == "heading" and state == "q" \
                    and "\n".join(q_lines).strip():
                start_answer(escaped)
            else:
                target = {"q": q_lines, "hint": hint_lines}.get(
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
        if first in "qQfF題問正":
            match = q_marker.match(marker_text)
            if match:
                start_question(match.group(1), "explicit", lineno)
                continue
        elif first in "aAbB答背":
            match = a_marker.match(marker_text)
            if match and (state is not None
                          and not "\n".join(a_lines).strip()
                          or state is None
                          and "\n".join(
                              l for _n, l in pending).strip()):
                if state is None:  # prose front, then 答案：
                    adopt_pending_front("explicit")
                start_answer(match.group(1))
                continue
        elif first in "hH提":
            match = hint_marker.match(marker_text)
            if match and state is not None:
                state = "hint"
                if match.group(1).strip():
                    hint_lines.append(match.group(1).strip())
                continue
        elif first in "tT標":
            match = tags_marker.match(marker_text)
            if match and state is not None:
                tags.extend(_parse_tags_line(match.group(1)))
                if state == "q":
                    state = "tags"
                continue
        elif first in "*_":
            match = q_marker.match(marker_text)
            if match:
                start_question(match.group(1), "explicit", lineno)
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
                continue
            match = hint_marker.match(marker_text)
            if match and state is not None:
                state = "hint"
                if match.group(1).strip():
                    hint_lines.append(match.group(1).strip())
                continue
            match = tags_marker.match(marker_text)
            if match and state is not None:
                tags.extend(_parse_tags_line(match.group(1)))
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
            elif state != "tags":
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
        # state == "tags": stray lines are ignored, as before

    if in_fence:
        issues.append(Issue(source, fence_line, "unclosed code fence"))
    finalize()
    return cards, issues


def parse_deck(path: Path) -> list[Card]:
    cards, _ = parse_text(Path(path).read_text(encoding="utf-8"), str(path))
    return cards


def hint_for(card: Card, language: str = "zh",
             reverse: bool = False) -> str:
    """Hint text for a card: the deck's ``Hint:`` if present, else an
    auto hint (first character + length + tags) that never contains
    the full answer.  In reverse mode the expected text is the
    question, so the auto hint describes that instead.
    """
    if card.hint and not reverse:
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
        parts.append(f"開頭是「{first}」" if language == "zh"
                     else f"Starts with \u201c{first}\u201d")
    if compact:
        parts.append(f"共 {len(compact)} 字" if language == "zh"
                     else f"{len(compact)} characters")
    words = text.split()
    if len(words) >= 3:
        parts.append(f"{len(words)} 個詞" if language == "zh"
                     else f"{len(words)} words")
    if card.tags:
        parts.append(" ".join("#" + t for t in card.tags))
    if not parts:
        return "想想看，答案就在題目附近。" if language == "zh" \
            else "Think about the prompt once more."
    hint = " · ".join(parts)
    # Paranoia: a very short answer must never appear verbatim.
    if compact and len(compact) <= 2 and compact in hint:
        hint = hint.replace(compact, "…")
    return hint


def collect_deck_files(paths: list[Path]) -> tuple[list[Path], list[Path]]:
    files: list[Path] = []
    missing: list[Path] = []
    for path in paths:
        if not path.exists():
            missing.append(path)
        elif path.is_dir():
            files.extend(sorted(path.rglob("*.md")))
        else:
            files.append(path)
    return files, missing


def load_decks(files: list[Path]) -> tuple[list[Card], list[Issue]]:
    cards: list[Card] = []
    issues: list[Issue] = []
    for path in files:
        deck_cards, deck_issues = parse_text(
            path.read_text(encoding="utf-8"), str(path))
        cards.extend(deck_cards)
        issues.extend(deck_issues)
    return cards, issues


_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_MD_MARK_RE = re.compile(r"[*_`~#>]+")
_MD_MARK_CHARS = frozenset("*_`~#>")


def normalize_question(text: str) -> str:
    """Canonical question key for duplicate detection.

    Images, Markdown emphasis, case, punctuation and whitespace
    differences do not make two questions different cards.
    """
    text = strip_images(text or "")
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
    for card in cards:
        key = _card_norm_question(card)
        if key:
            group = groups.get(key)
            if group is None:
                groups[key] = [card]
            else:
                group.append(card)
    return [g for g in groups.values() if len(g) > 1]


def check_cards(cards: list[Card], issues: list[Issue]) -> list[Issue]:
    seen: dict[str, Card] = {}
    seen_q: dict[str, Card] = {}
    result = list(issues)
    for card in cards:
        first = seen.get(card.id)
        if first is not None:
            result.append(Issue(
                card.source, card.line,
                f"duplicate card (first seen at {first.source}:{first.line}): "
                f"{card.question.splitlines()[0][:60]!r}"))
        else:
            seen[card.id] = card
            key = _card_norm_question(card)
            qfirst = seen_q.get(key) if key else None
            if qfirst is not None:
                result.append(Issue(
                    card.source, card.line,
                    "duplicate question (first seen at "
                    f"{qfirst.source}:{qfirst.line}): "
                    f"{card.question.splitlines()[0][:60]!r}"))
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
    return [(alt, path)
            for _s, _e, alt, path in _image_spans(text or "")]


def split_image_segments(text: str) -> list[tuple]:
    """Split card text into ``("text", str)`` / ``("image", alt, path)``.

    Renderers walk the segments and draw text and photos interleaved;
    empty text segments are dropped.
    """
    segments: list[tuple] = []
    pos = 0
    for start, end, alt, path in _image_spans(text or ""):
        if start > pos:
            segments.append(("text", text[pos:start]))
        segments.append(("image", alt, path))
        pos = end
    if pos < len(text or ""):
        segments.append(("text", text[pos:]))
    return segments


def strip_images(text: str) -> str:
    """Card text with Markdown images removed (for typed answers)."""
    text = text or ""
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

    Returns ``None`` for remote/data references (never fetched).
    """
    reference = (reference or "").strip()
    if not reference or re.match(r"^(?:[a-z][a-z0-9+.-]*:)?//",
                                  reference, re.IGNORECASE) \
            or reference.lower().startswith(("data:", "mailto:")):
        return None
    path = Path(reference)
    if path.is_absolute():
        return path
    base = Path(source).parent if source else Path(".")
    return base / path


def image_warnings(cards: list[Card]) -> list[Issue]:
    """Warnings (never errors) for card images missing on disk.

    ``--check`` prints these but still exits 0 when the deck itself
    is sound: a moved photo should not fail a deck check.
    """
    warnings: list[Issue] = []
    for card in cards:
        for _alt, reference in extract_images(
                card.question + "\n" + card.answer):
            path = resolve_image_path(card.source, reference)
            if path is not None and not path.is_file():
                warnings.append(Issue(
                    card.source, card.line,
                    f"warning: image not found: {reference}"))
    return warnings


def _clean_write_tags(tags) -> list[str]:
    clean = set()
    for tag in tags or []:
        tag = re.sub(r"[\s,]+", "-", str(tag).strip().lstrip("#")
                     .lower()).strip("-")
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
    return [f"{marker} {first}"] + [
        _escape_deck_line(line) for line in lines[1:]]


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
        raise ValueError(f"unknown image placement: {placement!r}")
    question = (question or "").strip()
    answer = (answer or "").strip()
    alt = re.sub(r"[\]\r\n]", " ", str(alt or "photo"))
    reference = re.sub(r"[\r\n]", "", str(image_reference or ""))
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
    hint = (hint or "").strip()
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
    question = (question or "").strip()
    answer = (answer or "").strip()
    if not question:
        raise ValueError("question is required")
    if not answer:
        raise ValueError("answer is required")
    lines = _field_lines("Q:", question, escape_hash=True)
    lines.extend(_field_lines("A:", answer))
    hint = (hint or "").strip()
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


def _clean_bool(value) -> bool:
    """Stored boolean heal: the string "false" is not True."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value == value and value not in (0, float("inf"),
                                                float("-inf"))
    if isinstance(value, str):
        return value.strip().lower() in (
            "true", "1", "yes", "y", "on")
    return False


def _scalar_text(value, default: str = "") -> str:
    """A stored scalar as text; containers/huge numbers heal."""
    if isinstance(value, str):
        return value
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
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, int):
        return max(-MAX_SAFE_COUNT, min(MAX_SAFE_COUNT, value))
    if isinstance(value, float):
        return value if value == value and value not in (
            float("inf"), float("-inf")) else 0.0
    if depth >= 20:
        return None
    if isinstance(value, dict):
        return {_scalar_text(k)[:512]: _heal_json_value(v, depth + 1)
                for k, v in list(value.items())[:10000]
                if _scalar_text(k)}
    if isinstance(value, (list, tuple)):
        return [_heal_json_value(v, depth + 1)
                for v in list(value)[:10000]]
    return _scalar_text(value)


def _json_parse_int(text: str) -> int:
    """json parse_int that clamps absurd digit counts instead of
    raising ValueError past the int-max-str-digits limit."""
    digits = text.lstrip("-").lstrip("0") or "0"
    if len(digits) > 10:
        return -MAX_SAFE_COUNT if text.startswith("-") \
            else MAX_SAFE_COUNT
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


def _clean_record(rec) -> dict | None:
    """Heal one stored stats record; None when it is not a record.

    Numeric fields become sane numbers, the star becomes a bool,
    unknown extra fields (question/answer/last/...) are kept so
    backups stay forward-compatible.
    """
    if not isinstance(rec, dict):
        return None
    out = _heal_json_value(rec)
    if not isinstance(out, dict):  # pragma: no cover - dict in
        return None
    for field in ("right", "wrong", "reps", "interval"):
        if field in out:
            out[field] = max(0, _safe_int(out[field]))
    if "ease" in out:
        out["ease"] = min(10.0, max(
            MIN_EASE, _safe_float(out["ease"], DEFAULT_EASE)))
    if "favorite" in out:
        if _clean_bool(out["favorite"]):
            out["favorite"] = True
        else:
            out.pop("favorite", None)
    for field in ("due", "last_reviewed", "last", "last_wrong",
                  "question", "answer"):
        if field in out and out[field] is not None:
            healed = _scalar_text(out[field], "")
            out[field] = healed if healed else None \
                if field in ("due", "last_reviewed") else healed
    if "recent_results" in out:
        # v3.6.1 mistake book: last answers, 1 = correct, 0 = wrong.
        recent = out["recent_results"]
        if isinstance(recent, list):
            out["recent_results"] = [
                1 if item else 0 for item in recent
                if isinstance(item, (int, float, bool))
                and item == item and abs(item) != float("inf")
            ][-RECENT_RESULTS_MAX:]
            if not out["recent_results"]:
                out.pop("recent_results", None)
        else:
            out.pop("recent_results", None)
    return out


def _clean_stats(raw) -> dict[str, dict]:
    if not isinstance(raw, dict):
        return {}
    cleaned = {}
    for key, rec in raw.items():
        healed = _clean_record(rec)
        key_text = _scalar_text(key)
        if healed is not None and key_text:
            cleaned[key_text] = healed
    return cleaned


def _daily_entry(daily, day: str) -> dict:
    entry = (daily or {}).get(day) if isinstance(daily, dict) else None
    if not isinstance(entry, dict):
        return {"reviewed": 0, "correct": 0}
    return {"reviewed": max(0, _safe_int(entry.get("reviewed", 0))),
            "correct": max(0, _safe_int(entry.get("correct", 0)))}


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
        try:
            date.fromisoformat(_scalar_text(day))
        except ValueError:
            continue
        clean[_scalar_text(day)] = _daily_entry(raw, day)
    return clean


def _blank_record(card: Card | None = None) -> dict:
    rec = {"right": 0, "wrong": 0, "ease": DEFAULT_EASE, "interval": 0,
           "reps": 0, "due": None, "last_reviewed": None}
    if card is not None:
        rec["question"] = card.question
        rec["answer"] = card.answer
    return rec


def _read_stats_payload(path: Path) -> dict:
    """Stats file payload; any corruption heals to ``{}``.

    Bad UTF-8, a >4300-digit integer, or pathological nesting
    used to raise UnicodeDecodeError / ValueError /
    RecursionError past every caller (v3.7.2 QA)."""
    try:
        if not Path(path).exists():
            return {}
        data = _loads_json_healed(
            Path(path).read_text(encoding="utf-8"))
    except (ValueError, RecursionError, OSError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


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
                (question + "\x00").encode("utf-8")).hexdigest()[:16]
            migrated[digest] = rec
    return migrated


def load_daily(path: Path = STATS_FILE) -> dict[str, dict]:
    """Per-day review counts ``{"2026-12-25": {"reviewed": n,
    "correct": m}}`` from a v3 stats file; ``{}`` for older files."""
    daily = _read_stats_payload(path).get("daily")
    if not isinstance(daily, dict):
        return {}
    clean: dict[str, dict] = {}
    for day, entry in daily.items():
        if not isinstance(entry, dict):
            continue
        try:
            date.fromisoformat(_scalar_text(day))
        except ValueError:
            continue
        clean[_scalar_text(day)] = _daily_entry(daily, day)
    return clean


def _atomic_write_text(path: Path, text: str) -> None:
    """Write via a temp file in the same folder + os.replace, so
    a crash / full disk never leaves a half-written file behind
    (mirrors the desktop layer's atomic_write_text; the core
    cannot import the app).  The temp file lives beside the
    target — same filesystem, so os.replace is atomic on POSIX
    and Windows alike — and is removed on any failure, which
    then propagates unchanged to the caller.  A missing parent
    folder still raises, exactly as Path.write_text did."""
    path = Path(path)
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


def save_stats(stats: dict[str, dict], path: Path = STATS_FILE,
               daily: dict[str, dict] | None = None) -> None:
    """Write v3 stats atomically.  ``daily=None`` preserves any
    daily counts already in the file, so older callers never
    erase the streak."""
    if daily is None:
        daily = load_daily(path)
    # Heal on the way out too: a corrupt in-memory record (huge
    # int, deep nesting) must not make the save itself crash.
    # Serialise before touching disk: a failure here leaves the
    # previous stats file exactly as it was.
    payload = {"version": 3, "cards": _clean_stats(stats),
               "daily": _clean_daily(daily)}
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    _atomic_write_text(Path(path), text)


def record_review_day(daily: dict[str, dict], grade: int,
                      today: date | None = None) -> dict:
    """Count one graded review in ``daily`` (mutates and returns it).

    Grade >= 2 (Hard/Good/Easy) counts as correct, matching the
    session accuracy rule everywhere else.
    """
    key = (today or date.today()).isoformat()
    entry = _daily_entry(daily, key)
    daily[key] = entry
    entry["reviewed"] = min(MAX_SAFE_COUNT, entry["reviewed"] + 1)
    if _safe_int(grade) >= 2:
        entry["correct"] = min(MAX_SAFE_COUNT, entry["correct"] + 1)
    return entry


def study_streak_days(daily: dict[str, dict],
                      today: date | None = None) -> int:
    """Consecutive study days ending today (or yesterday).

    A streak is not broken just because today has no review yet:
    counting back from yesterday keeps yesterday's streak alive
    until the day actually ends.
    """
    today = today or date.today()

    def studied(day: date) -> bool:
        return _daily_entry(daily, day.isoformat())["reviewed"] > 0

    cursor = today if studied(today) else today - timedelta(days=1)
    streak = 0
    while studied(cursor):
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def longest_streak_days(daily: dict[str, dict]) -> int:
    """Longest run of consecutive study days ever recorded.

    Achievement badges key off this (not the current streak) so an
    unlocked streak badge never re-locks when a streak breaks.
    Junk dates/entries are ignored.
    """
    days = set()
    for day in (daily or {}):
        if _daily_entry(daily, day)["reviewed"] <= 0:
            continue
        try:
            days.add(date.fromisoformat(str(day)).toordinal())
        except ValueError:
            continue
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
    today = today or date.today()
    days = []
    for offset in range(min(3660, max(0, _safe_int(n))) - 1, -1, -1):
        day = today - timedelta(days=offset)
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
    record = (stats or {}).get(card.id)
    return bool(isinstance(record, dict)
                and _clean_bool(record.get("favorite")))


def set_favorite(stats: dict[str, dict], card: Card,
                 favorite: bool) -> bool:
    """Persist a star on the card's stats record; returns new state."""
    record = stats.get(card.id)
    if not isinstance(record, dict):
        record = _blank_record(card)
        stats[card.id] = record
    record["question"], record["answer"] = card.question, card.answer
    if _clean_bool(favorite):
        record["favorite"] = True
    else:
        record.pop("favorite", None)
    return _clean_bool(favorite)


# v3.5.9: starred-only practice.  The scope selector (all / due /
# missed / favorites / leeches) is the single source of truth for
# every practice mode, so "starred" is just one scope — these
# helpers name it explicitly for the quick entry + counts.
# v3.6.1 adds "mistakes" （錯題本）: recently-missed cards, weakest
# first, beside the starred scope with its own one-tap entry.
PRACTICE_SCOPES = ("all", "due", "missed", "favorites", "leeches",
                   "mistakes")


def starred_cards(cards: list[Card],
                  stats: dict[str, dict]) -> list[Card]:
    """Starred cards only, deck order, each card once."""
    seen: set[str] = set()
    result = []
    for card in cards or []:
        if card.id in seen or not is_favorite(stats or {}, card):
            continue
        seen.add(card.id)
        result.append(card)
    return result


def starred_summary(cards: list[Card],
                    stats: dict[str, dict]) -> dict:
    """{total, starred, fraction} with duplicate ids counted once."""
    unique = {card.id: card for card in cards or []}
    starred = sum(1 for card in unique.values()
                  if is_favorite(stats or {}, card))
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
    if scope not in PRACTICE_SCOPES or scope == "all":
        return list(cards or [])
    if scope == "mistakes":
        # Weakest first, not deck order — the book is a drill queue.
        return mistake_cards(list(cards or []), stats or {})
    return filter_cards(
        list(cards or []), stats or {},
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
    recent = _as_rec(rec).get("recent_results")
    if not isinstance(recent, list):
        return []
    return [1 if item else 0 for item in recent
            if isinstance(item, (int, float, bool))
            and item == item and abs(item) != float("inf")
            ][-RECENT_RESULTS_MAX:]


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
    right = max(0, _safe_int(rec.get("right", 0)))
    wrong = max(0, _safe_int(rec.get("wrong", 0)))
    if not wrong:
        return 0.0
    reps = max(0, _safe_int(rec.get("reps", 0)))
    if wrong >= right or reps == 0:
        return 0.4 + 0.1 * min(wrong, 6)
    return 0.0


def in_mistake_book(rec: dict | None) -> bool:
    return mistake_score(rec) > 0


def mistake_cards(cards: list[Card],
                  stats: dict[str, dict]) -> list[Card]:
    """Mistake-book cards, weakest first, each card once.

    Ties break by most recent miss, then deck order (stable).
    """
    seen: set[str] = set()
    ranked: list[tuple] = []
    for index, card in enumerate(cards or []):
        if card.id in seen:
            continue
        seen.add(card.id)
        rec = (stats or {}).get(card.id)
        score = mistake_score(rec)
        if score <= 0:
            continue
        last_wrong = str(_as_rec(rec).get("last_wrong") or "")
        ranked.append((-score, _neg_date_key(last_wrong), index, card))
    ranked.sort(key=lambda item: item[:3])
    return [item[3] for item in ranked]


def _neg_date_key(day: str) -> tuple:
    """Sort key putting newer ISO dates first; junk dates last."""
    try:
        parsed = date.fromisoformat(day)
    except (TypeError, ValueError):
        return (1, 0)
    return (0, -parsed.toordinal())


def mistake_summary(cards: list[Card],
                    stats: dict[str, dict]) -> dict:
    """{total, mistakes, fraction} with duplicate ids counted once."""
    unique = {card.id: card for card in cards or []}
    mistakes = sum(1 for card in unique.values()
                   if in_mistake_book((stats or {}).get(card.id)))
    total = len(unique)
    return {"total": total, "mistakes": mistakes,
            "fraction": (mistakes / total) if total else 0.0}


def search_cards(cards: list[Card], query: str) -> list[Card]:
    """Cards whose question, answer or tags match every query token.

    Case-insensitive substring search; ``#tag`` tokens match tags,
    image syntax is ignored so photo cards match their text.  An
    empty query returns every card (browse mode).
    """
    tokens = [t.casefold() for t in (query or "").split() if t.strip()]
    if not tokens:
        return list(cards)
    result = []
    for card in cards:
        cached = card._search_cache
        if cached is not None and cached[0] == card.question \
                and cached[1] == card.answer \
                and cached[2] == tuple(card.tags):
            haystack = cached[3]
        else:
            haystack = " ".join([
                strip_images(card.question),
                strip_images(card.answer),
                " ".join("#" + tag for tag in card.tags),
                " ".join(card.tags),
            ]).casefold()
            card._search_cache = (card.question, card.answer,
                                  tuple(card.tags), haystack)
        if all(token in haystack for token in tokens):
            result.append(card)
    return result


def dashboard_stats(cards: list[Card], stats: dict[str, dict],
                    daily: dict[str, dict] | None = None,
                    today: date | None = None) -> dict:
    """Home-screen summary: due today, totals, accuracy, streak."""
    today = today or date.today()
    daily = daily or {}
    stats = stats or {}
    # v3.6.1: duplicate ids count once.  v3.7.2: one pass over the
    # unique cards (was six generator passes re-hashing/re-parsing
    # per metric — the 5000-card dashboard hot spot).
    seen: set[str] = set()
    total = due = reviewed_cards = favorites = leeches = 0
    right = wrong = 0
    today_iso = today.isoformat()
    for card in cards or []:
        cid = card.id
        if cid in seen:
            continue
        seen.add(cid)
        total += 1
        rec = stats.get(cid)
        record = _as_rec(rec)
        raw_right = _safe_int(record.get("right", 0))
        raw_wrong = _safe_int(record.get("wrong", 0))
        right += raw_right if raw_right > 0 else 0
        wrong += raw_wrong if raw_wrong > 0 else 0
        if _is_due(rec, today, today_iso):
            due += 1
        if isinstance(rec, dict):
            if rec.get("last_reviewed"):
                reviewed_cards += 1
            if _clean_bool(rec.get("favorite")):
                favorites += 1
            # is_leech(rec), reusing the counters above (raw,
            # unclamped, exactly as is_leech reads them).
            if rec and (raw_wrong >= LEECH_WRONG_THRESHOLD
                        or (raw_right + raw_wrong >= 3
                            and _safe_float(
                                rec.get("ease", DEFAULT_EASE),
                                DEFAULT_EASE)
                            <= LEECH_EASE_THRESHOLD)):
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
        "today_reviewed": _daily_entry(
            daily, today.isoformat())["reviewed"],
        "streak_days": study_streak_days(daily, today),
        "week": last_n_days(daily, 7, today),
    }

def sm2_update(rec: dict, grade: int, today: date | None = None) -> dict:
    """Apply one SM-2 review. Grade: 1 Again, 2 Hard, 3 Good, 4 Easy."""
    today = today or date.today()
    # Unknown grades heal to Good; junk numbers heal via _safe_*.
    _, quality = GRADES.get(_safe_int(grade), GRADES[3])
    # v3.6.2 regression fix: a legacy record (no recent_results)
    # that legacy inference puts in the mistake book must demote
    # on its first correct answer, not graduate instantly — seed
    # the window with the historical miss it represents.  Capture
    # this before the counters below move.
    _legacy_in_book = (not _recent_results(rec)
                       and mistake_score(rec) > 0)
    ease = _safe_float(rec.get("ease", DEFAULT_EASE), DEFAULT_EASE)
    ease = min(10.0, max(MIN_EASE, ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))))
    rec["ease"] = round(ease, 3)

    if quality < 3:
        rec["reps"] = 0
        rec["interval"] = 1
        rec["wrong"] = max(0, _safe_int(rec.get("wrong", 0))) + 1
    else:
        rec["reps"] = max(0, _safe_int(rec.get("reps", 0))) + 1
        if rec["reps"] == 1:
            rec["interval"] = 1
        elif rec["reps"] == 2:
            rec["interval"] = 6
        else:
            # Cap at ~100 years: a corrupt huge interval must not
            # overflow timedelta when computing the due date.
            rec["interval"] = min(36500, max(1, round(
                max(0, _safe_int(rec.get("interval", 6))) * ease)))
        rec["right"] = max(0, _safe_int(rec.get("right", 0))) + 1

    rec["due"] = (today + timedelta(days=rec["interval"])).isoformat()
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


_ISO_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def is_due(rec: dict | None, today: date | None = None) -> bool:
    today = today or date.today()
    return _is_due(rec, today, today.isoformat())


def _is_due(rec: dict | None, today: date, today_iso: str) -> bool:
    """is_due with today's ISO string precomputed (hot loops
    over a whole deck used to re-format it per card)."""
    if not isinstance(rec, dict) or not rec or not rec.get("due"):
        return True
    due = _scalar_text(rec["due"])
    # v3.7.2 perf: ISO days compare correctly as strings; only
    # non-ISO junk needs the (failing) date parse.  A shaped but
    # impossible day (2027-04-31, 2027-02-30) heals to due —
    # v3.7.2: month-length / leap-year check, since a plain
    # 1..31 range let future impossible days read as not-due.
    if _ISO_DAY_RE.match(due):
        year, month, day = int(due[:4]), int(due[5:7]), int(due[8:10])
        month_days = (31, 29 if year % 4 == 0 and (
            year % 100 != 0 or year % 400 == 0) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
        if year >= 1 and 1 <= month <= 12 \
                and 1 <= day <= month_days[month - 1]:
            return due <= today_iso
        return True
    try:
        return date.fromisoformat(due) <= today
    except ValueError:
        return True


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
    if _safe_int(rec.get("wrong", 0)) >= LEECH_WRONG_THRESHOLD:
        return True
    reviews = (_safe_int(rec.get("right", 0))
               + _safe_int(rec.get("wrong", 0)))
    ease = _safe_float(rec.get("ease", DEFAULT_EASE), DEFAULT_EASE)
    return reviews >= 3 and ease <= LEECH_EASE_THRESHOLD


def leech_cards(cards: list[Card], stats: dict[str, dict]) -> list[Card]:
    return [c for c in cards if is_leech(stats.get(c.id))]


def clean_daily_goal(value) -> int:
    try:
        goal = int(value)
    except (TypeError, ValueError, OverflowError):
        return DEFAULT_DAILY_GOAL
    return max(1, min(500, goal))


def daily_goal_progress(daily: dict[str, dict], goal=DEFAULT_DAILY_GOAL,
                        today: date | None = None) -> dict:
    goal = clean_daily_goal(goal)
    done = _daily_entry(
        daily, (today or date.today()).isoformat())["reviewed"]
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
    today = today or date.today()
    # Cap at a year of weeks: a junk/huge ``weeks`` must not build
    # an unbounded list (the page asks for 12).
    days = min(53, max(1, _safe_int(weeks) or 1)) * 7
    out = []
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        entry = _daily_entry(daily, day.isoformat())
        reviewed = entry["reviewed"]
        level = (0 if reviewed == 0 else 1 if reviewed < 5 else
                 2 if reviewed < 10 else 3 if reviewed < 20 else 4)
        out.append({"date": day.isoformat(), "weekday": day.weekday(),
                    "reviewed": reviewed,
                    "correct": entry["correct"],
                    "level": level, "is_today": offset == 0})
    return out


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
    today = today or date.today()
    daily = daily or {}
    dash = dashboard_stats(cards, stats, daily, today)
    goal_info = daily_goal_progress(daily, goal, today)
    # v3.7.0 regression: junk daily keys (2026-13-99) used to
    # inflate the lifetime total even after badges stopped
    # counting them; only real ISO days count, healed.
    total_reviewed = sum(
        _daily_entry(daily, day)["reviewed"] for day in daily
        if _is_iso_day(day))
    percent = (round(100 * goal_info["today"] / goal_info["goal"])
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
        "right": dash["right"], "wrong": dash["wrong"],
        "due": dash["due"],
        "favorites": dash["favorites"], "leeches": dash["leeches"],
        "heatmap": heatmap_data(daily, weeks=12, today=today),
        "week": last_n_days(daily, 7, today),
    }


def card_accuracy(rec: dict | None) -> float | None:
    if not isinstance(rec, dict) or not rec:
        return None
    right = max(0, _safe_int(rec.get("right", 0)))
    wrong = max(0, _safe_int(rec.get("wrong", 0)))
    return right / (right + wrong) if (right + wrong) else None


def sort_cards(cards: list[Card], stats: dict[str, dict],
               sort: str = "added", today: date | None = None) -> list[Card]:
    """Card-browser orderings: due / accuracy / added / question.

    ``added`` is newest first (reverse deck order); ``accuracy``
    puts the weakest reviewed cards first, unreviewed last;
    ``due`` puts the most overdue first, new cards at the front.
    """
    today = today or date.today()
    indexed = list(enumerate(cards))
    if sort == "question":
        indexed.sort(key=lambda kv: _card_norm_question(kv[1]))
    elif sort == "accuracy":
        def acc_key(kv):
            acc = card_accuracy(stats.get(kv[1].id))
            return (acc is None, acc if acc is not None else 0.0, kv[0])
        indexed.sort(key=acc_key)
    elif sort == "due":
        def due_key(kv):
            rec = _as_rec(stats.get(kv[1].id))
            due = str(rec.get("due") or "")
            return (due != "", due, kv[0])
        indexed.sort(key=due_key)
    else:  # added (newest first) is the default browser order
        indexed.sort(key=lambda kv: -kv[0])
    return [c for _i, c in indexed]


def filter_cards(cards: list[Card], stats: dict[str, dict],
                 tags: list[str] | None = None, missed_only: bool = False,
                 due_only: bool = False, favorites_only: bool = False,
                 leeches_only: bool = False, mistakes_only: bool = False,
                 mastery: str | None = None,
                 today: date | None = None) -> list[Card]:
    wanted = {t.lstrip("#").lower() for t in (tags or [])}
    stats = stats or {}
    if due_only:
        today = today or date.today()
        today_iso = today.isoformat()
    result = []
    for card in cards:
        if wanted and wanted.isdisjoint(card.tags):
            continue
        rec = stats.get(card.id)
        if not isinstance(rec, dict):
            rec = None
        if missed_only:
            wrong = _safe_int(rec.get("wrong", 0)) if rec else 0
            if not rec or not (wrong > 0 and wrong
                               >= _safe_int(rec.get("right", 0))):
                continue
        if due_only and not _is_due(rec, today, today_iso):
            continue
        if favorites_only and not (rec and _clean_bool(rec.get("favorite"))):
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


def export_cards(cards: list[Card], fmt: str) -> str:
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["question", "answer", "tags", "source"])
        for card in cards:
            writer.writerow([card.question, card.answer,
                             ";".join(card.tags), card.source])
        return buf.getvalue()
    if fmt == "print":
        return printable_html(cards)
    if fmt == "share":
        return share_pack_json(make_share_pack(cards))
    if fmt == "anki":
        lines = []
        for card in cards:
            q = card.question.replace("\t", " ").replace("\n", "<br>")
            a = card.answer.replace("\t", " ").replace("\n", "<br>")
            lines.append("\t".join([q, a, " ".join(card.tags)]))
        return "\n".join(lines) + ("\n" if lines else "")
    raise ValueError(f"unknown export format: {fmt}")


def stats_report(cards: list[Card], stats: dict[str, dict],
                 today: date | None = None,
                 daily: dict[str, dict] | None = None) -> str:
    today = today or date.today()
    cards = list({c.id: c for c in cards or []}.values())  # dedupe
    stats = stats or {}
    total = len(cards)
    reviewed = sum(1 for c in cards
                if isinstance(stats.get(c.id), dict)
                and stats[c.id].get("last_reviewed"))
    right = sum(max(0, _safe_int(_as_rec(stats.get(c.id)).get("right", 0)))
                for c in cards)
    wrong = sum(max(0, _safe_int(_as_rec(stats.get(c.id)).get("wrong", 0)))
                for c in cards)
    due = sum(1 for c in cards if is_due(stats.get(c.id), today))
    mastered = sum(1 for c in cards
                   if _safe_int(_as_rec(stats.get(c.id)).get("interval", 0)) >= 21)
    accuracy = (right / (right + wrong) * 100) if (right + wrong) else 0.0
    tag_counts: dict[str, int] = {}
    for card in cards:
        for tag in card.tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    lines = [
        "Flashdrill statistics",
        "=====================",
        f"Cards:          {total}",
        f"Reviewed:       {reviewed}",
        f"New:            {total - reviewed}",
        f"Due today:      {due}",
        f"Mastered:       {mastered} (interval >= 21 days)",
        f"Total answers:  {right + wrong} ({right} right, {wrong} wrong)",
        f"Accuracy:       {accuracy:.1f}%",
        f"Favourites:     {sum(1 for c in cards if is_favorite(stats, c))}",
        f"Leeches:        {len(leech_cards(cards, stats))} "
        "(wrong >= 4 or ease <= 1.6)",
    ]
    if daily:
        week = last_n_days(daily, 7, today)
        lines.append(
            f"Study streak:   {study_streak_days(daily, today)} day(s)")
        lines.append(
            "Last 7 days:    "
            + " ".join(str(d["reviewed"]) for d in week)
            + " reviews")
    if tag_counts:
        lines.append("")
        lines.append("Tags:")
        for tag, count in sorted(tag_counts.items()):
            lines.append(f"  #{tag}: {count}")
    return "\n".join(lines)


_NON_WORD_RE = re.compile(r"[^\w\s]", flags=re.UNICODE)
_SPACE_RE = re.compile(r"\s+")


def normalize_answer(text: str) -> str:
    # A photo in the expected answer is not something to type.
    # split()/join() collapses exactly the whitespace re \s
    # matches (both are Py_UNICODE_ISSPACE), without a second
    # regex pass over every card in a 20,000-card sweep.
    text = strip_images(text).casefold()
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
    text = strip_images(text or "")
    # Plain cards (the overwhelming majority) skip every markdown
    # regex; whitespace still collapses.  A compiled search scans
    # in C — frozenset.intersection(text) iterated every char in
    # Python and dominated 20,000-card eligibility sweeps.
    if not _SPEECH_CHAR_RE.search(text):
        return " ".join(text.split())
    text = _SPEECH_FENCE_RE.sub(" ", text)
    text = text.replace("```", " ").replace("{{", "").replace("}}", "")
    text = _sub_md_links(text)
    text = _SPEECH_MARK_RE.sub(" ", text)
    return " ".join(text.split())


def detect_speech_language(text: str) -> str:
    """BCP-47 tag for TTS: zh-TW for Han, ja-JP for kana, else en-US."""
    clean = speech_text(text)
    kana = sum(1 for ch in clean if "\u3040" <= ch <= "\u30ff")
    han = sum(1 for ch in clean if "\u4e00" <= ch <= "\u9fff")
    hangul = sum(1 for ch in clean if "\uac00" <= ch <= "\ud7a3")
    if kana and kana >= han // 4:
        return "ja-JP"
    if hangul > han and hangul > 0:
        return "ko-KR"
    if han:
        return "zh-TW"
    return "en-US"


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
    """
    rng = rng or random
    correct = card.question if reverse else card.answer
    correct_clean = _card_speech(card, not reverse) \
        or correct.strip()
    seen = {_card_normalized(card, not reverse)}
    card_tags = set(card.tags)
    same_tag, other = [], []
    for other_card in pool:
        if other_card.id == card.id:
            continue
        # Speech/normalized forms are cached per card: building
        # options for a whole exam/test paper rescans the pool
        # per question, and recomputing them was ~180 ms a scan
        # at 20,000 cards.
        clean, key = _card_speech_norm(other_card, not reverse)
        if not clean:
            clean = (other_card.question if reverse
                     else other_card.answer).strip()
        if not clean or not key or key in seen:
            continue
        seen.add(key)
        bucket = same_tag if card_tags and not card_tags.isdisjoint(
            other_card.tags) else other
        bucket.append(clean)
    if not same_tag and not other:
        return None
    want = max(0, options - 1)
    # Similar length first (harder to eliminate), shuffled within
    # length bands so repeated sessions do not repeat the same set.
    def ranked(items: list[str]) -> list[str]:
        items = list(items)
        rng.shuffle(items)
        items.sort(key=lambda s: abs(len(s) - len(correct_clean)))
        return items
    # Same-tag distractors fill the slots first; ranking the
    # (possibly 20,000-long) other bucket when it cannot be
    # reached only burned shuffle/sort time per question.
    if len(same_tag) >= want:
        distractors = ranked(same_tag)[:want]
    else:
        distractors = (ranked(same_tag) + ranked(other))[:want]
    choices = distractors + [correct_clean]
    rng.shuffle(choices)
    return {"options": choices,
            "correct_index": choices.index(correct_clean),
            "correct": correct_clean}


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
        for card in cards or []:
            unique.setdefault(card.id, card)
        self.cards = list(unique.values())
        # v3.7.2: junk minutes (text/NaN/inf) heal to the 10-minute
        # default instead of crashing or expiring instantly.
        healed = _safe_float(minutes, 10.0)
        if healed <= 0:
            healed = 10.0
        self.limit_seconds = max(1.0, min(healed, 24 * 60.0) * 60)
        self._clock = clock or time.monotonic
        self._started = self._clock()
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
            else self._clock()
        return max(0.0, end - self._started)

    def remaining(self) -> float:
        return max(0.0, self.limit_seconds - self.elapsed())

    @property
    def expired(self) -> bool:
        return self._finished_at is None and self.remaining() <= 0

    @property
    def done(self) -> bool:
        return self._finished_at is not None or self.expired \
            or self.answered >= self.total

    def answer(self, card: Card, correct: bool) -> bool:
        """Record one answer; False when time is up / already done."""
        if self.expired or card.id in self.results:
            return False
        self.results[card.id] = bool(correct)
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
            "score": round(100 * self.correct / self.total)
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
MATCH_MAX_TEXT = 80     # tiles stay readable: longer text sits out


def mastery_level(rec: dict | None) -> int:
    """0 unseen · 1 learning · 2 familiar · 3 mastered (from SM-2 rec)."""
    if not isinstance(rec, dict) or not rec:
        return 0
    right = max(0, _safe_int(rec.get("right", 0)))
    wrong = max(0, _safe_int(rec.get("wrong", 0)))
    if right + wrong == 0:
        return 0
    accuracy = right / (right + wrong)
    reps = max(0, _safe_int(rec.get("reps", 0)))
    if reps >= 3 and accuracy >= 0.8:
        return 3
    if reps >= 1 and accuracy >= 0.6:
        return 2
    return 1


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
    """Per-deck 未學/學習中/已掌握 counts + progress fractions.

    ``progress`` weights a learning card as half a mastered one so
    the bar moves before anything is fully mastered; ``mastered``
    fraction is reported separately.  Empty decks are all zeros.
    Duplicate card ids count once (same card in two decks of a
    folder must not double-count)."""
    counts = {bucket: 0 for bucket in MASTERY_BUCKETS}
    seen: set[str] = set()
    for card in cards or []:
        if card.id in seen:
            continue
        seen.add(card.id)
        counts[mastery_bucket((stats or {}).get(card.id))] += 1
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


def filter_by_mastery(cards: list[Card], stats: dict[str, dict],
                      bucket: str | None) -> list[Card]:
    """Cards in one mastery bucket; unknown/None keeps everything."""
    if bucket not in MASTERY_BUCKETS:
        return list(cards or [])
    return [c for c in (cards or [])
            if mastery_bucket((stats or {}).get(c.id)) == bucket]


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
    try:
        date.fromisoformat(str(day))
    except (TypeError, ValueError):
        return False
    return True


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
    stats = stats or {}
    daily = daily or {}
    unique = {card.id: card for card in cards or []}
    card_answers = sum(
        max(0, _safe_int(_as_rec(stats.get(cid)).get("right", 0)))
        + max(0, _safe_int(_as_rec(stats.get(cid)).get("wrong", 0)))
        for cid in unique)
    # v3.6.2: only real ISO dates count — a junk daily key with a
    # huge count must not unlock answer badges retroactively.
    daily_answers = sum(
        _daily_entry(daily, day)["reviewed"] for day in daily
        if _is_iso_day(day))
    # Daily history survives card deletion; card counters survive a
    # stats file that lost its daily map.  Either proves the work.
    answers = max(card_answers, daily_answers)
    streak = max(longest_streak_days(daily),
                 study_streak_days(daily, today))
    mastered = sum(1 for cid in unique
                   if mastery_bucket(stats.get(cid)) == "mastered")
    best = 0.0 if isinstance(match_best_seconds, bool) else \
        _safe_float(match_best_seconds, 0.0)
    best = best if best > 0 else 0.0
    current_by_kind = {"answers": answers, "streak": streak,
                       "mastered": mastered,
                       "match": round(best, 1) if best else 0}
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
    total = len(badges or [])
    unlocked = sum(1 for b in badges or [] if b.get("unlocked"))
    return {"total": total, "unlocked": unlocked,
            "fraction": (unlocked / total) if total else 0.0}


def _has_usable_text(text: str) -> bool:
    """True when speech_text(text) would be non-empty (cheap)."""
    text = text or ""
    if "![" in text or "{{" in text:
        return bool(speech_text(text))
    return any(not ch.isspace() and ch not in "#>*_`~|"
               for ch in text)


def learn_queue(cards: list[Card], stats: dict[str, dict],
                limit: int = LEARN_ROUND_SIZE,
                today: date | None = None) -> list[Card]:
    """Weakest-first Learn round: unseen/learning before familiar,
    due before not-due, lower accuracy first.  Cards without usable
    question/answer text (e.g. photo-only) sit out; duplicates by
    card id keep the first copy.  Stable for equal keys."""
    today = today or date.today()
    today_iso = today.isoformat()
    stats = stats or {}
    seen: set[str] = set()
    ranked: list[tuple] = []
    for index, card in enumerate(cards):
        cid = card.id
        if cid in seen:
            continue
        seen.add(cid)
        # Usable-text check without full speech rendering per
        # card; photo-only/markup-only cards (the ones
        # speech_text would empty) still sit out.
        if not _has_usable_text(card.question) \
                or not _has_usable_text(card.answer):
            continue
        rec = stats.get(cid)
        record = _as_rec(rec)
        right = max(0, _safe_int(record.get("right", 0)))
        wrong = max(0, _safe_int(record.get("wrong", 0)))
        accuracy = right / (right + wrong) if (right + wrong) else None
        # mastery_level(rec) from the counters already read
        # (it clamped right/wrong the same way).
        if accuracy is None:
            level = 0
        else:
            reps = max(0, _safe_int(record.get("reps", 0)))
            if reps >= 3 and accuracy >= 0.8:
                level = 3
            elif reps >= 1 and accuracy >= 0.6:
                level = 2
            else:
                level = 1
        ranked.append((
            level,
            0 if _is_due(rec, today, today_iso) else 1,
            accuracy if accuracy is not None else -1.0,
            -wrong,
            index, card))
    ranked.sort(key=lambda item: item[:5])
    return [item[5] for item in ranked[:max(0, limit)]]


class LearnSession:
    """One adaptive Learn round over ``cards`` (weakest first).

    ``pool`` supplies multiple-choice distractors (defaults to the
    round cards; pass the whole deck for richer options).  Drive it
    with :meth:`question` / :meth:`answer`; ``answer`` returns an
    event whose ``grade`` is the SM-2 grade to record exactly once
    when a card is mastered (``None`` otherwise)."""

    def __init__(self, cards: list[Card], *, pool: list[Card] | None = None,
                 target: int = LEARN_TARGET, clock=None) -> None:
        self.target = max(1, int(target))
        self.pool = list(pool) if pool is not None else list(cards)
        self._clock = clock or time.monotonic
        self._started = self._clock()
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
        return self.mastered_count / self.total if self.total else 1.0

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
            correct = speech_text(correct_text) \
                or correct_text.strip()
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
        soon.  Returns the event dict, or None when already done."""
        if not self._queue:
            return None
        card_id = self._queue.pop(0)
        state = self._state[card_id]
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
                grade = 3 if state["wrong"] == 0 else 2
            else:  # not yet mastered: revisit after a few others
                self._queue.insert(min(len(self._queue), 4), card_id)
        else:
            state["wrong"] += 1
            state["level"] = 0
            self._queue.insert(min(len(self._queue), 2), card_id)
        if self.done and self._finished_at is None:
            self._finished_at = self._clock()
        return {"card": state["card"], "correct": bool(correct),
                "level": state["level"], "mastered_now": mastered_now,
                "grade": grade, "done": self.done,
                "mastered": self.mastered_count, "total": self.total}

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else self._clock()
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
        }


def match_board(cards: list[Card], pairs: int = MATCH_PAIRS,
                rng: random.Random | None = None) -> dict:
    """A shuffled Match board: up to ``pairs`` question/answer tile
    pairs.  Long or duplicate question/answer text sits out so every
    tile has exactly one partner."""
    rng = rng or random
    seen_q: set[str] = set()
    seen_a: set[str] = set()
    candidates: list[tuple[Card, str, str]] = []
    for card in cards:
        question = speech_text(card.question)
        answer = speech_text(card.answer)
        if not question or not answer:
            continue
        if len(question) > MATCH_MAX_TEXT or len(answer) > MATCH_MAX_TEXT:
            continue
        q_key, a_key = normalize_answer(question), normalize_answer(answer)
        if not q_key or not a_key or q_key == a_key:
            continue
        if q_key in seen_q or a_key in seen_a:
            continue
        # Cross ambiguity: this question equals an earlier card's
        # answer (or vice versa) — two tiles would carry the same
        # text with different partners (v3.7.2 QA).
        if q_key in seen_a or a_key in seen_q:
            continue
        seen_q.add(q_key)
        seen_a.add(a_key)
        candidates.append((card, question, answer))
    rng.shuffle(candidates)
    chosen = candidates[:max(0, pairs)]
    tiles: list[dict] = []
    for card, question, answer in chosen:
        tiles.append({"tile_id": card.id + ":q", "card_id": card.id,
                      "kind": "q", "text": question})
        tiles.append({"tile_id": card.id + ":a", "card_id": card.id,
                      "kind": "a", "text": answer})
    rng.shuffle(tiles)
    return {"pairs": len(chosen), "tiles": tiles,
            "cards": [card for card, _q, _a in chosen]}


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
        self._started = self._clock()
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
        tile = self._by_tile.get(tile_id)
        if tile is None or self.done or tile["card_id"] in self.matched:
            return {"result": "ignored", "tile_id": tile_id}
        if self.selected is None:
            self.selected = tile_id
            return {"result": "selected", "tile_id": tile_id}
        if self.selected == tile_id:
            self.selected = None
            return {"result": "deselected", "tile_id": tile_id}
        first = self._by_tile[self.selected]
        self.selected = None
        self.attempts += 1
        if first["card_id"] == tile["card_id"] \
                and first["kind"] != tile["kind"]:
            self.matched.add(tile["card_id"])
            if self.done:
                self._finished_at = self._clock()
            return {"result": "matched", "tile_id": tile_id,
                    "other_tile_id": first["tile_id"],
                    "card_id": tile["card_id"], "done": self.done}
        self.mistakes += 1
        return {"result": "wrong", "tile_id": tile_id,
                "other_tile_id": first["tile_id"]}

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else self._clock()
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
    """TTS rate multiplier healed into [0.5, 1.5] (1.0 = normal)."""
    if isinstance(rate, bool):
        return 1.0
    return min(1.5, max(0.5, _safe_float(rate, 1.0) or 1.0))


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
    question = _card_speech(card, False)
    answer = _card_speech(card, True)
    if not question or not answer:
        return None
    if _card_typed_norm(card, False) == _card_typed_norm(card, True):
        return None
    if getattr(card, "cloze", False) or "[...]" in card.question \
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
            for part in parts:
                spoken = spoken.replace("[...]", part, 1)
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
    display = speech_text(expected) or (expected or "").strip()
    first = next((ch for ch in display if ch.isalnum()), "")
    return {"first": first,
            "characters": len(normalize_typed_answer(display)
                              .replace(" ", "")),
            "words": len([w for w in display.split() if w])}


def normalize_typed_answer(text: str) -> str:
    """Canonical form for typed answers: NFKC (full-width folds to
    half-width), case-folded, images/markdown dropped, punctuation
    becomes space, whitespace collapsed."""
    text = strip_bom(text or "")
    if not text.isascii():  # NFKC is the identity on ASCII
        text = unicodedata.normalize("NFKC", text)
    text = speech_text(text).casefold()
    if "'" in text or "\u2019" in text:
        text = text.replace("'", "").replace("\u2019", "")
    if _NON_WORD_RE.search(text):
        text = _NON_WORD_RE.sub(" ", text)
    return " ".join(text.split())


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
    display = speech_text(expected)
    variants: list[str] = []

    def add(raw: str) -> None:
        key = normalize_typed_answer(raw)
        if key and key not in variants:
            variants.append(key)

    add(display)
    add(_strip_parentheticals(display))
    for part in re.split(r"[;；]", display):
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
    """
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
    display = speech_text(expected) or (expected or "").strip()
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
    nearest = ""
    for variant in variants:
        threshold = _near_threshold(len(variant))
        found = edit_distance(guess, variant, limit=threshold)
        if distance is None or found < distance:
            distance, nearest = found, variant
    near = (distance is not None and distance > 0
            and distance <= _near_threshold(len(nearest)))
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
             re.split(r"[;；]", speech_text(expected) or "")
             if normalize_typed_answer(part)]
    if len(parts) < 2:
        return check_typed_answer(typed, expected)
    display = speech_text(expected) or (expected or "").strip()
    guess = normalize_typed_answer(typed)
    if not guess:
        return {"result": "empty", "correct": False, "near": False,
                "distance": None, "expected": display}
    joined = " ".join(parts)
    typed_parts = [normalize_typed_answer(part) for part in
                   re.split(r"[;；,，、\n]+", typed or "")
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
    display = speech_text(expected) or (expected or "").strip()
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
    if limit is None:
        limit = {"spell": SPELL_ROUND_SIZE,
                 "dictation": DICTATION_ROUND_SIZE}.get(
                     mode, WRITE_ROUND_SIZE)
    ranked = learn_queue(cards, stats, limit=len(cards), today=today)
    # Stop once the round is full: eligibility (speech + typed
    # normalization per card) over all 20,000 ranked cards to
    # keep 20 was the Write/Spell freeze.  Same cards, same
    # order — ineligible cards are still scanned past.
    want = max(0, limit)
    queue: list[Card] = []
    for card in ranked:
        if len(queue) >= want:
            break
        if _typed_eligible(card, mode):
            queue.append(card)
    return queue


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
        self._started = self._clock()
        self._finished_at: float | None = None
        self._state: dict[str, dict] = {}
        self._queue: list[str] = []
        for card in cards:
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
        answer stays hidden), ``wrong`` (answer shown, now copying),
        ``copy_correct`` (finished after copying), ``copy_wrong``
        (still copying), ``empty`` (ignored).  ``grade`` is set
        exactly once, on the finishing event.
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
            if state["wrong"] and (self.mode != "dictation"
                                    or state["wrong"] >= 2
                                    or state["phase"] == "copying"):
                grade = 1       # needed the copy step: Again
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
            result == "wrong" and state["phase"] == "copying")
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
            else self._clock()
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
    ("write", "W"),
    ("spell", "S"),
    ("dictation", "D"),
    ("choice", "C"),
    ("test", "T"),
    ("exam", "X"),
    ("match", "G"),
    ("blocks", "B"),
    ("sprint", "V"),
    ("today", "Y"),
    ("stats", "I"),
    ("search", "/"),
    ("theme", "Shift+T"),
    ("language", "Shift+L"),
    ("undo", "Ctrl+Z"),
    ("new_card", "Ctrl+N"),
    ("close", "Esc"),
)

_SHORTCUT_PLAIN = {
    "?": "shortcuts", " ": "reveal", "space": "reveal",
    "spacebar": "reveal",  # legacy key name (v3.7.0 regression)
    "n": "next", "arrowright": "next", "right": "next",
    "h": "hint", "f": "favorite", "r": "read_aloud",
    "[": "scope_prev", "]": "scope_next",
    "k": "mistakes", "*": "starred",
    "l": "learn", "w": "write", "s": "spell", "d": "dictation",
    "c": "choice", "t": "test", "x": "exam", "g": "match",
    "b": "blocks", "v": "sprint", "y": "today",
    "i": "stats", "/": "search",
    "escape": "close", "esc": "close",
}
_SHORTCUT_SHIFT = {"r": "read_slow", "t": "theme", "l": "language"}
_SHORTCUT_CTRL = {"z": "undo", "f": "search", "n": "new_card",
                  "/": "shortcuts"}


def shortcut_action(key, *, ctrl: bool = False, meta: bool = False,
                    shift: bool = False, alt: bool = False,
                    typing: bool = False,
                    options_visible: bool = False) -> str | None:
    """Resolve one key press to a shortcut action (or None).

    ``grade_1``..``grade_4`` / ``option_0``..``option_3`` carry
    their index; everything else is a KEYBOARD_SHORTCUTS action.
    While options are showing, 1–4 and A–D pick an option (the
    grade row is disabled then anyway).
    """
    if alt:
        return None
    raw = str(key or "")
    lowered = raw.lower()
    if ctrl or meta:
        return _SHORTCUT_CTRL.get(lowered)
    if lowered in ("escape", "esc"):
        return "close"
    if typing:
        return None
    if shift and lowered in _SHORTCUT_SHIFT:
        return _SHORTCUT_SHIFT[lowered]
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
    picked = {str(k).strip().lower() for k in kinds or []}
    return [k for k in TEST_KINDS if k in picked]


def clean_test_count(count) -> int:
    if isinstance(count, bool):
        return TEST_DEFAULT_COUNT
    try:
        value = int(count)
    except (TypeError, ValueError, OverflowError):
        value = TEST_DEFAULT_COUNT
    return max(1, min(TEST_MAX_COUNT, value))


def _distinct_answers(card: Card, pool: list[Card]) -> list[str]:
    """Other cards' answers, de-duplicated against the correct one."""
    seen = {_card_normalized(card, True)}
    answers: list[str] = []
    for other in pool or []:
        if other.id == card.id:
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
            entries[key] = [(other.id, clean)]
            owners[key] = other.id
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


def _has_distinct_answer(card: Card, index: dict) -> bool:
    key = _card_normalized(card, True)
    unavailable = 1 if key in index["owners"] else 0
    unavailable += index["sole"].get(card.id, 0) - (
        1 if index["owners"].get(key) == card.id
        and key not in index["multi"] else 0)
    return index["total"] - unavailable > 0


def _distinct_answers_from_index(card: Card, index: dict) -> list[str]:
    correct_key = _card_normalized(card, True)
    answers: list[str] = []
    for key, entries in index["entries"]:
        if key == correct_key:
            continue
        for owner_id, clean in entries:
            if owner_id != card.id:
                answers.append(clean)
                break
    return answers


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
    return kind == "truefalse"  # one card still makes a true pairing


def test_kind_counts(cards: list[Card],
                     pool: list[Card] | None = None) -> dict[str, int]:
    """How many unique cards can serve each kind (setup-screen hint)."""
    pool = list(pool) if pool is not None else list(cards or [])
    index = _answer_pool_index(pool)
    # One pass for all four kinds: _test_eligible per kind used
    # to redo speech + typed normalization 4x per card (~3.9 s
    # at 20,000 cards).  The flags below are exactly
    # _test_eligible's branches sharing the base checks;
    # "written" is _typed_eligible(card, "write") expressed on
    # the speech texts already computed.
    counts = {kind: 0 for kind in TEST_KINDS}
    seen: set[str] = set()
    for card in cards or []:
        if card.id in seen:
            continue
        seen.add(card.id)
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
        if len(answer) <= WRITE_MAX_ANSWER and any(
                ch.isalnum() for ch in answer):
            counts["written"] += 1
    return counts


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
    pool = list(pool) if pool is not None else list(cards or [])
    index = _answer_pool_index(pool)
    unique, seen = [], set()
    for card in cards or []:
        if card.id not in seen:
            seen.add(card.id)
            unique.append(card)
    rng.shuffle(unique)
    cycle = list(picked)
    rng.shuffle(cycle)
    selected: list[tuple[Card, str]] = []
    cursor = 0
    want = clean_test_count(count)
    for card in unique:
        if len(selected) >= want:
            break
        for offset in range(len(cycle)):
            kind = cycle[(cursor + offset) % len(cycle)]
            if _test_eligible(card, kind, pool, index):
                selected.append((card, kind))
                cursor += offset + 1
                break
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
                extra = [a for a in
                         _distinct_answers_from_index(card, index)
                         if clean_key(a) not in seen_keys]
                rng.shuffle(extra)
                distractors += extra[:3 - len(distractors)]
            options = distractors + [correct]
            rng.shuffle(options)
            item["options"] = options
            item["correct_index"] = options.index(correct)
        elif kind == "truefalse":
            others = _distinct_answers_from_index(card, index)
            is_true = not others or rng.random() < 0.5
            item["is_true"] = is_true
            item["statement"] = correct if is_true else rng.choice(others)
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
        self.items = list(items or [])
        self._clock = clock or time.monotonic
        self._started = self._clock()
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
            text = str(value or "").strip()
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
            else self._clock()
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
            "score": round(100 * self.correct_count / self.total)
                     if self.total else 0,
            "elapsed_seconds": elapsed,
            "elapsed_text": f"{minutes}m {seconds:02d}s",
            "done": self.done, "by_kind": by_kind,
            "items": list(self.records), "missed_cards": missed,
        }


def blocks_eligible(card: Card) -> bool:
    question = speech_text(card.question)
    answer = speech_text(card.answer)
    if not question or not answer:
        return False
    if len(question) > BLOCKS_MAX_QUESTION \
            or len(answer) > BLOCKS_MAX_ANSWER:
        return False
    if normalize_typed_answer(question) == normalize_typed_answer(answer):
        return False
    return any(ch.isalnum() for ch in answer)


def blocks_pool(cards: list[Card]) -> list[Card]:
    """Unique cards fair for Blocks (short, typeable answers)."""
    pool, seen = [], set()
    for card in cards or []:
        if card.id not in seen and blocks_eligible(card):
            seen.add(card.id)
            pool.append(card)
    return pool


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
        self._started = self._clock()
        self._finished_at: float | None = None
        self.lives = max(1, int(lives))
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
            self._queue = list(self.pool)
            self._rng.shuffle(self._queue)
            if len(self._queue) > 1 \
                    and self._queue[-1].id == self._last_id:
                self._queue[-1], self._queue[0] = \
                    self._queue[0], self._queue[-1]
        self.current = self._queue.pop()
        self._last_id = self.current.id
        self.y = 0.0

    def _event(self, result: str, card: Card | None,
               points: int = 0) -> dict:
        return {"result": result, "card": card, "points": points,
                "score": self.score, "lives": self.lives,
                "level": self.level, "speed": self.speed,
                "y": self.y, "cleared": self.cleared,
                "missed": self.missed, "streak": self.streak,
                "done": self.done,
                "expected": speech_text(card.answer) if card else ""}

    def tick(self, dt: float) -> dict:
        """Advance the fall by ``dt`` seconds; landing costs a life."""
        if self.done or self.current is None:
            return self._event("done", None)
        self.y += self.speed * max(0.0, float(dt))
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
            return self._event("game_over", card)
        self._spawn()
        return self._event("landed", card)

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
            points = 100 + round((1.0 - min(self.y, 1.0)) * 50) \
                + min(self.streak, 10) * 5
            self.score += points
            self.cleared += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            self._spawn()
            return self._event("cleared", card, points)
        if checked["result"] == "wrong":
            self.streak = 0
        return self._event(checked["result"], card)

    def elapsed(self) -> float:
        end = self._finished_at if self._finished_at is not None \
            else self._clock()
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
    if isinstance(value, bool):
        return default
    try:
        number = int(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return max(0, min(cap, number))


def clean_study_plan(raw) -> dict | None:
    """Normalize a stored study plan; ``None`` when there is none.

    A plan is active when it carries a target date or explicit
    daily quotas.  Junk dates heal to "" (quota-only plan), junk
    numbers to the defaults, everything is clamped.
    """
    if not isinstance(raw, dict):
        return None
    target = str(raw.get("target_date") or "").strip()
    if target:
        try:
            target = date.fromisoformat(target).isoformat()
        except ValueError:
            target = ""
    has_quota = ("daily_new" in raw or "daily_review" in raw)
    if not target and not has_quota:
        return None
    return {
        "target_date": target,
        "daily_new": _plan_int(raw.get("daily_new"),
                               PLAN_DEFAULT_NEW, PLAN_MAX_NEW),
        "daily_review": _plan_int(raw.get("daily_review"),
                                  PLAN_DEFAULT_REVIEW,
                                  PLAN_MAX_REVIEW),
        "reminder": bool(raw.get("reminder", True)),
    }


def _ceil_div(total: int, per: int) -> int:
    return -(-max(0, total) // per) if per > 0 else 0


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
    today = today or date.today()
    daily = daily or {}
    stats = stats or {}
    cleaned = clean_study_plan(plan)
    unique = {c.id: c for c in cards or []}
    unseen = learning = mastered = 0
    due_today = overdue = 0
    due_buckets: dict[date, int] = {}
    seen_due_dates: list[date] = []
    for cid in unique:
        rec = _as_rec(stats.get(cid))
        right = max(0, _safe_int(rec.get("right", 0)))
        wrong = max(0, _safe_int(rec.get("wrong", 0)))
        if right + wrong == 0:
            unseen += 1
            continue
        # mastery_bucket(rec) == "mastered" from counters read.
        if max(0, _safe_int(rec.get("reps", 0))) >= 3 \
                and right / (right + wrong) >= 0.8:
            mastered += 1
        else:
            learning += 1
        due_raw = str(rec.get("due") or "")
        try:
            due_day = date.fromisoformat(due_raw)
        except ValueError:
            due_day = today  # junk/missing due reads as due now
        seen_due_dates.append(due_day)
        if due_day <= today:
            due_today += 1
            if due_day < today:
                overdue += 1
            due_buckets[today] = due_buckets.get(today, 0) + 1
        else:
            due_buckets[due_day] = due_buckets.get(due_day, 0) + 1
    total = len(unique)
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
    target = None
    if cleaned["target_date"]:
        target = date.fromisoformat(cleaned["target_date"])
        base["days_left"] = (target - today).days
        base["study_days"] = max(0, (target - today).days + 1) \
            if target >= today else 0
        base["due_before_target"] = sum(
            1 for d in seen_due_dates if d <= target)
        base["beyond_target"] = sum(
            1 for d in seen_due_dates if d > target)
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
    # needs, and never more than actually exists today.
    base["new_quota"] = min(
        unseen, max(cleaned["daily_new"], required_new))
    base["review_quota"] = min(
        due_today, max(cleaned["daily_review"], required_review))
    base["today_target"] = base["new_quota"] + base["review_quota"]
    base["today_remaining"] = max(
        0, base["today_target"] - today_done)
    if base["today_target"]:
        base["today_ratio"] = min(
            1.0, today_done / base["today_target"])
        base["today_percent"] = round(
            100 * today_done / base["today_target"])
    else:
        base["today_ratio"] = 1.0
        base["today_percent"] = 100
    # Projected finish at the user's own pace (not the required
    # pace): whichever of new-card intake / review clearing takes
    # longer decides.  A zero budget with work left never finishes.
    pace_days = 0
    never = False
    if unseen:
        if cleaned["daily_new"] > 0:
            pace_days = max(pace_days, _ceil_div(
                unseen, cleaned["daily_new"]))
        else:
            never = True
    review_load = base["due_before_target"] \
        if target is not None else due_today
    if review_load:
        if cleaned["daily_review"] > 0:
            pace_days = max(pace_days, _ceil_div(
                review_load, cleaned["daily_review"]))
        else:
            never = True
    finish = None
    if not never:
        finish = today + timedelta(days=max(0, pace_days - 1)) \
            if pace_days else today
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
    planned_per_day = max(cleaned["daily_new"], required_new)
    remaining_new = unseen
    new_by_day: list[int] = []
    for _ in range(horizon):
        take = min(remaining_new, planned_per_day)
        new_by_day.append(take)
        remaining_new -= take
    forecast = []
    for offset in range(horizon):
        day = today + timedelta(days=offset)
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
        elif info["status"] in ("behind", "past"):
            code = "behind"
        elif info["due_today"]:
            code = "due_today"
        elif info["unseen"]:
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


def _share_card_fields(card) -> dict:
    if isinstance(card, dict):
        question = card.get("question", card.get("q", ""))
        answer = card.get("answer", card.get("a", ""))
        tags = card.get("tags") or []
        hint = card.get("hint") or ""
        cloze = _clean_bool(card.get("cloze"))
    else:
        question = getattr(card, "question", "")
        answer = getattr(card, "answer", "")
        tags = getattr(card, "tags", []) or []
        hint = getattr(card, "hint", "") or ""
        cloze = _clean_bool(getattr(card, "cloze", False))
    # Scalar guard: a deeply nested / container field heals to
    # empty instead of RecursionError in str() (v3.7.2 QA).
    question = _scalar_text(question)
    answer = _scalar_text(answer)
    hint = _scalar_text(hint)
    cloze = cloze or "[...]" in question
    clean_tags = []
    for tag in tags if isinstance(tags, (list, tuple)) else []:
        tag = _scalar_text(tag).strip().lstrip("#").lower()
        if tag and tag not in clean_tags:
            clean_tags.append(tag[:64])
    return {
        "question": question[:SHARE_MAX_FIELD],
        "answer": answer[:SHARE_MAX_FIELD],
        "tags": clean_tags[:32],
        "hint": hint[:SHARE_MAX_FIELD],
        "cloze": cloze,
    }


def make_share_pack(cards, name: str = "",
                    exported_at: str | None = None) -> dict:
    """A deck as one portable ``.cardmark.json`` share pack.

    Cards keep question/answer/tags/hint/cloze in deck order;
    blank cards drop out.  Every Markdown image reference in the
    card text is listed under ``images`` with the note above —
    the pack never pretends the photo files travelled with it.
    """
    entries = []
    images = []
    for card in cards or []:
        fields = _share_card_fields(card)
        if not fields["question"].strip() \
                and not fields["answer"].strip():
            continue
        if len(entries) >= SHARE_MAX_CARDS:
            break
        index = len(entries)
        entries.append(fields)
        for side in ("question", "answer"):
            for alt, reference in extract_images(fields[side]):
                images.append({"card_index": index, "side": side,
                               "alt": alt, "reference": reference})
    if exported_at is None:
        from datetime import datetime, timezone
        exported_at = datetime.now(timezone.utc).isoformat()
    clean_name = _scalar_text(name).strip()[:120] or "CardMark deck"
    return {
        "app": "cardmark", "kind": SHARE_KIND,
        "share_version": SHARE_VERSION, "app_version": __version__,
        "name": clean_name,
        "exported_at": _scalar_text(exported_at),
        "card_count": len(entries), "cards": entries,
        "images": images, "image_note": SHARE_IMAGE_NOTE,
    }


def parse_share_pack(data) -> dict:
    """Validate a share pack; raise ValueError with a reason.

    Returns {name, cards: [Card], images, card_count,
    exported_at, app_version}.  Junk fails the same clean way
    backups do, so UIs only handle ValueError.
    """
    if isinstance(data, (str, bytes)):
        if isinstance(data, str):
            data = strip_bom(data)
        try:
            data = _loads_json_healed(data)
        except (ValueError, RecursionError, TypeError) as exc:
            raise ValueError(
                f"not a CardMark share pack (bad JSON: {exc})")
    if not isinstance(data, dict) or data.get("kind") != SHARE_KIND:
        raise ValueError("not a CardMark share pack file")
    raw_version = data.get("share_version", 0)
    try:
        version = int(raw_version)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("share pack is damaged (bad version)")
    if version > SHARE_VERSION:
        raise ValueError(
            "share pack was made by a newer CardMark version")
    raw_cards = data.get("cards")
    if not isinstance(raw_cards, list):
        raise ValueError("share pack cards are damaged")
    cards: list[Card] = []
    for entry in raw_cards[:SHARE_MAX_CARDS]:
        if not isinstance(entry, dict):
            continue
        fields = _share_card_fields(entry)
        if not fields["question"].strip() \
                or not fields["answer"].strip():
            continue
        cards.append(Card(fields["question"], fields["answer"],
                          tags=fields["tags"], hint=fields["hint"],
                          cloze=fields["cloze"]))
    if not cards:
        raise ValueError("share pack contains no usable cards")
    images = []
    raw_images = data.get("images")
    for entry in raw_images if isinstance(raw_images, list) else []:
        if isinstance(entry, dict) and _scalar_text(
                entry.get("reference")):
            images.append({
                "card_index": _safe_int(entry.get("card_index", 0)),
                "side": _scalar_text(entry.get("side")) or "question",
                "alt": _scalar_text(entry.get("alt")),
                "reference": _scalar_text(entry["reference"])[:2000],
            })
    if not images:  # older/hand-made packs: derive from card text
        for index, card in enumerate(cards):
            for side, text in (("question", card.question),
                               ("answer", card.answer)):
                for alt, reference in extract_images(text):
                    images.append({"card_index": index,
                                   "side": side, "alt": alt,
                                   "reference": reference})
    return {
        "name": (_scalar_text(data.get("name"))
                 or "CardMark deck")[:120],
        "cards": cards, "images": images,
        "card_count": len(cards),
        "exported_at": _scalar_text(data.get("exported_at")),
        "app_version": _scalar_text(data.get("app_version")),
        "image_note": _scalar_text(data.get("image_note"))
        or SHARE_IMAGE_NOTE,
    }


def share_pack_preview(data) -> dict:
    """What the import-confirm sheet shows before anything lands."""
    parsed = parse_share_pack(data)
    tags = sorted({tag for card in parsed["cards"]
                   for tag in card.tags})
    samples = []
    for card in parsed["cards"][:3]:
        text = speech_text(card.question) or card.question.strip()
        samples.append(text[:80] + ("…" if len(text) > 80 else ""))
    return {"name": parsed["name"],
            "card_count": parsed["card_count"],
            "image_count": len(parsed["images"]),
            "tags": tags[:12], "samples": samples,
            "exported_at": parsed["exported_at"],
            "app_version": parsed["app_version"]}


def _dumps_healed(value, **kwargs) -> str:
    """json.dumps that heals corrupt values instead of crashing
    with RecursionError / huge-int ValueError."""
    try:
        return json.dumps(value, ensure_ascii=False, **kwargs)
    except (RecursionError, ValueError, TypeError):
        return json.dumps(_heal_json_value(value),
                          ensure_ascii=False, **kwargs)


def share_pack_json(pack: dict) -> str:
    return _dumps_healed(pack, indent=2)


def encode_share_code(pack: dict) -> str:
    """``CM1.`` + base64url(UTF-8 json) — copyable pack text.

    Encode/decode are symmetric (v3.7.2 QA): a pack too large
    for a code is refused here with a clear error instead of
    producing a code decode_share_code would reject — big decks
    travel as the .cardmark.json file.
    """
    raw = _dumps_healed(pack, separators=(",", ":")).encode("utf-8")
    # Plain base64url UTF-8 JSON (not zlib): mobile has no zlib,
    # and the code must mean the same thing on both ends.
    token = base64.urlsafe_b64encode(raw).decode("ascii") \
        .rstrip("=")
    if len(token) > SHARE_CODE_MAX_CHARS:
        raise ValueError(
            "share pack is too large for a share code; "
            "send the .cardmark.json file instead")
    return SHARE_CODE_PREFIX + token


def decode_share_code(text: str) -> dict:
    """Parse a share code pasted anywhere inside ``text``.

    Returns the same dict as :func:`parse_share_pack`.  Every
    ``CM1.`` candidate is tried in order, so a stray/fake code
    earlier in the paste does not hide the real one.  Size is
    capped before and after decompression so a hostile paste
    cannot balloon in memory.
    """
    candidates = re.finditer(
        re.escape(SHARE_CODE_PREFIX) + r"[A-Za-z0-9_\-]+",
        _scalar_text(text) if not isinstance(text, str)
        else text)
    last_error: ValueError | None = None
    found = False
    for match in candidates:
        found = True
        token = match.group(0)[len(SHARE_CODE_PREFIX):]
        if len(token) > SHARE_CODE_MAX_CHARS:
            last_error = ValueError("share code is too large")
            continue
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
                raise ValueError("share code is too large")
            return parse_share_pack(
                raw.decode("utf-8", errors="strict") if raw else "")
        except ValueError as exc:
            last_error = exc
            continue
        except Exception as exc:  # binascii / zlib damage
            last_error = ValueError(f"share code is damaged ({exc})")
            continue
    if not found:
        raise ValueError("no CardMark share code found in text")
    raise last_error or ValueError("share code is damaged")


def share_text(pack: dict, language: str = "zh",
               include_code: bool = True) -> str:
    """Human share message: what it is + how to import it.

    The share code rides along only when it stays paste-friendly;
    big decks point at the ``.cardmark.json`` file instead.
    """
    pack = pack if isinstance(pack, dict) else {}
    parsed_name = _scalar_text(pack.get("name")) or "CardMark deck"
    raw_cards = pack.get("cards")
    count = _safe_int(pack.get("card_count", 0)) or \
        (len(raw_cards) if isinstance(raw_cards, (list, tuple))
         else 0)
    raw_images = pack.get("images")
    image_count = len(raw_images) \
        if isinstance(raw_images, (list, tuple)) else 0
    code = ""
    if include_code:
        try:
            code = encode_share_code(pack)
        except ValueError:
            code = ""  # too large for a code: file instead
    if len(code) > 8000:
        code = ""
    if language == "en":
        lines = [
            f"📚 CardMark deck: {parsed_name} ({count} cards)",
            "Import: open CardMark → Share pack → Import, then "
            "pick the .cardmark.json file"
            + (" or paste the share code below." if code
               else "."),
        ]
        if image_count:
            lines.append(
                f"Note: {image_count} image reference(s) are "
                "listed in the pack; image files are not "
                "embedded.")
    else:
        lines = [
            f"📚 CardMark 牌組：{parsed_name}（{count} 張卡）",
            "匯入方式：開啟 CardMark → 分享包 → 匯入，選擇 "
            ".cardmark.json 檔案"
            + ("，或貼上下方的分享碼。" if code else "。"),
        ]
        if image_count:
            lines.append(
                f"注意：分享包內列出 {image_count} 個圖片引用；"
                "圖片檔案本身未內嵌。")
    if code:
        lines.append(code)
    return "\n".join(lines)


# --- typing sprint ---------------------------------------------------------

SPRINT_DEFAULT_SECONDS = 60
SPRINT_MIN_SECONDS = 15
SPRINT_MAX_SECONDS = 300


def clean_sprint_seconds(value) -> int:
    if isinstance(value, bool):
        return SPRINT_DEFAULT_SECONDS
    try:
        seconds = int(value)
    except (TypeError, ValueError, OverflowError):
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
        self._started = self._clock()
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
            else self._clock()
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
            self._queue = list(self.pool)
            self._rng.shuffle(self._queue)
            if len(self._queue) > 1 \
                    and self._queue[-1].id == self._last_id:
                self._queue[-1], self._queue[0] = \
                    self._queue[0], self._queue[-1]
        self.current = self._queue.pop()
        self._last_id = self.current.id

    def _event(self, result: str, card: Card | None,
               points: int = 0) -> dict:
        return {"result": result, "card": card, "points": points,
                "score": self.score, "combo": self.combo,
                "best_combo": self.best_combo,
                "correct": self.correct, "near": self.near,
                "wrong": self.wrong, "skipped": self.skipped,
                "attempts": self.attempts,
                "remaining": round(self.remaining, 1),
                "done": self.done,
                "expected": speech_text(card.answer) if card
                else ""}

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
        return self._event(result, card, points)

    def skip(self) -> dict:
        if self.done or self.current is None:
            return self._event("done", None)
        card = self.current
        self.skipped += 1
        self.combo = 0
        self._spawn()
        return self._event("skipped", card)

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


def _cover_default(deck_key: str) -> dict:
    """Deterministic cover for an uncustomised deck (stable colour
    per deck, so the library reads at a glance before any setup)."""
    digest = hashlib.sha256(
        str(deck_key or "").encode("utf-8")).digest()
    color = DECK_COVER_COLORS[digest[0] % len(DECK_COVER_COLORS)][0]
    icon = DECK_COVER_ICONS[digest[1] % len(DECK_COVER_ICONS)]
    return {"color": color, "icon": icon,
            "color_hex": _COVER_HEX[color], "custom": False}


def clean_deck_cover(raw, deck_key: str = "") -> dict:
    """Resolve one stored cover; junk heals to the derived default."""
    if isinstance(raw, dict):
        color = str(raw.get("color") or "")
        icon = str(raw.get("icon") or "")
        if color in _COVER_HEX and icon in DECK_COVER_ICONS:
            return {"color": color, "icon": icon,
                    "color_hex": _COVER_HEX[color], "custom": True}
    return _cover_default(deck_key)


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
        if len(covers) >= DECK_COVER_MAX:
            break
        deck_key = str(key or "").strip()[:512]
        if not deck_key or not isinstance(value, dict):
            continue
        color = str(value.get("color") or "")
        icon = str(value.get("icon") or "")
        if color in _COVER_HEX and icon in DECK_COVER_ICONS:
            covers[deck_key] = {"color": color, "icon": icon}
    return covers


def deck_cover_for(covers, deck_key: str) -> dict:
    """The cover to display for one deck (custom or derived)."""
    cleaned = clean_deck_covers(covers)
    return clean_deck_cover(cleaned.get(str(deck_key or "")),
                            str(deck_key or ""))


def set_deck_cover(covers, deck_key: str, color=None,
                   icon=None) -> dict[str, dict]:
    """Set/clear one deck's cover; returns the new stored map.

    ``color=None`` (or an invalid pair) clears back to the derived
    default.  The input map is not mutated."""
    cleaned = clean_deck_covers(covers)
    key = str(deck_key or "").strip()[:512]
    if not key:
        return cleaned
    if color in _COVER_HEX and icon in DECK_COVER_ICONS:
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
    prefix = f"{seed}\x00".encode("utf-8")

    def key(card: Card) -> bytes:
        return hashlib.sha256(
            prefix + card.id.encode("utf-8")).digest()
    return sorted(cards or [], key=key)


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
    today = today or date.today()
    stats = stats or {}
    info = study_plan_forecast(cards, stats, daily, plan, today=today)
    unique: dict[str, Card] = {}
    for card in cards or []:
        unique.setdefault(card.id, card)
    mistakes = mistake_cards(list(unique.values()), stats)
    if info["active"]:
        review_quota = info["review_quota"]
        new_quota = info["new_quota"]
        # The mistake book is review work: a plan whose due-today
        # quota is small (or zero, because the missed cards are
        # not due yet) must not exclude it.  Mistakes may fill
        # the plan's daily review budget (v3.7.2 QA); an explicit
        # daily_review of 0 still means no reviews today.
        if mistakes:
            review_quota = max(
                review_quota,
                min(len(mistakes),
                    max(info["daily_review"], review_quota)))
    else:
        review_quota = TODAY_DEFAULT_REVIEW
        new_quota = TODAY_DEFAULT_NEW
    review_quota = max(0, min(TODAY_MAX_SESSION, review_quota))
    new_quota = max(0, min(TODAY_MAX_SESSION - review_quota,
                           new_quota))
    mistake_ids = {c.id for c in mistakes}
    due: list[Card] = []
    new: list[Card] = []
    today_iso = today.isoformat()
    for card in unique.values():
        if card.id in mistake_ids:
            continue
        raw_rec = stats.get(card.id)
        rec = _as_rec(raw_rec)
        seen = (max(0, _safe_int(rec.get("right", 0)))
                + max(0, _safe_int(rec.get("wrong", 0)))) > 0
        if not seen:
            new.append(card)
        elif _is_due(raw_rec, today, today_iso):
            due.append(card)
    seed = today.isoformat()
    # Mistakes keep weakest-first (that order is the point of the
    # book); due/new get the stable smart shuffle.
    due = smart_shuffle(due, seed + ":due")
    new = smart_shuffle(new, seed + ":new")
    mistake_cap = max(1, (review_quota + 1) // 2) if review_quota else 0
    picked_m = mistakes[:mistake_cap]
    picked_d = due[:max(0, review_quota - len(picked_m))]
    picked_n = new[:new_quota]
    picked = picked_m + picked_d + picked_n
    target = review_quota + new_quota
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
        "available_mistakes": len(mistakes),
        "available_due": len(due),
        "available_new": len(new),
        "review_quota": review_quota,
        "new_quota": new_quota,
        "plan_active": info["active"],
        "date": seed,
        "status": "ready" if session else "empty",
    }



def deck_summaries(cards: list[Card], stats: dict[str, dict],
                   today: date | None = None) -> list[dict]:
    """Per-deck card/due counts grouped by card source file."""
    today = today or date.today()
    today_iso = today.isoformat()
    stats = stats or {}
    groups: dict[str, dict] = {}
    for card in cards:
        source = card.source or ""
        entry = groups.get(source)
        if entry is None:
            # Path(source).name per card (via setdefault's eager
            # default dict) was half this function's cost at
            # 20,000 cards; a deck name is computed once.
            entry = groups[source] = {
                "source": source,
                "name": Path(source).name if source else "—",
                "cards": 0, "due": 0, "favorites": 0, "_cards": []}
        entry["cards"] += 1
        entry["_cards"].append(card)
        rec = stats.get(card.id)
        if _is_due(rec, today, today_iso):
            entry["due"] += 1
        if isinstance(rec, dict) and _clean_bool(
                rec.get("favorite")):
            entry["favorites"] += 1
    for entry in groups.values():
        # v3.5.8: per-deck mastery overview (additive fields).
        entry["mastery"] = mastery_summary(
            entry.pop("_cards"), stats)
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


def clean_folders(raw) -> list[dict]:
    """Normalize stored folders; junk in, safe list out."""
    folders: list[dict] = []
    used_ids: set[str] = set()
    for entry in raw if isinstance(raw, list) else []:
        if not isinstance(entry, dict) or len(folders) >= MAX_FOLDERS:
            continue
        name = str(entry.get("name") or "").strip()[:60] or "Folder"
        folder_id = str(entry.get("id") or "").strip()[:64]
        if not folder_id or folder_id in used_ids:
            n = 1
            while f"folder-{n}" in used_ids:
                n += 1
            folder_id = f"folder-{n}"
        used_ids.add(folder_id)
        decks: list[str] = []
        raw_decks = entry.get("decks")
        # v3.7.2: a junk string must not split into one-letter deck
        # keys ("abc" -> a/b/c) that could match real decks.
        for key in raw_decks if isinstance(raw_decks, (list, tuple)) \
                else []:
            key = str(key or "").strip()
            if key and key not in decks:
                decks.append(key)
            if len(decks) >= MAX_FOLDER_DECKS:
                break
        folders.append({"id": folder_id, "name": name, "decks": decks})
    return folders


def find_folder(folders: list[dict], folder_id: str) -> dict | None:
    for folder in clean_folders(folders):
        if folder["id"] == folder_id:
            return folder
    return None


def _deck_key_list(deck_keys) -> list[str]:
    """Deck keys from a caller: a bare string is ONE deck key,
    never split into characters (v3.7.2 QA)."""
    if deck_keys is None:
        return []
    if isinstance(deck_keys, str):
        deck_keys = [deck_keys]
    elif not isinstance(deck_keys, (list, tuple, set, frozenset)):
        deck_keys = [deck_keys]
    keys: list[str] = []
    for key in deck_keys:
        key = _scalar_text(key).strip()
        if key and key not in keys:
            keys.append(key)
    return keys


def create_folder(folders: list[dict], name: str,
                  deck_keys=()) -> tuple[list[dict], dict]:
    """Append a folder; returns (new folders, the new folder)."""
    cleaned = clean_folders(folders)
    used = {f["id"] for f in cleaned}
    n = 1
    while f"folder-{n}" in used:
        n += 1
    folder = {"id": f"folder-{n}",
              "name": _scalar_text(name).strip()[:60] or "Folder",
              "decks": _deck_key_list(deck_keys)[:MAX_FOLDER_DECKS]}
    return cleaned + [folder], folder


def rename_folder(folders: list[dict], folder_id: str,
                  name: str) -> list[dict]:
    cleaned = clean_folders(folders)
    for folder in cleaned:
        if folder["id"] == folder_id:
            folder["name"] = str(name or "").strip()[:60] or folder["name"]
    return cleaned


def delete_folder(folders: list[dict], folder_id: str) -> list[dict]:
    """Remove the folder only — decks and progress are untouched."""
    return [f for f in clean_folders(folders) if f["id"] != folder_id]


def set_folder_decks(folders: list[dict], folder_id: str,
                     deck_keys) -> list[dict]:
    cleaned = clean_folders(folders)
    for folder in cleaned:
        if folder["id"] == folder_id:
            folder["decks"] = _deck_key_list(
                deck_keys)[:MAX_FOLDER_DECKS]
    return cleaned


def toggle_deck_in_folder(folders: list[dict], folder_id: str,
                          deck_key: str) -> tuple[list[dict], bool]:
    """Add/remove one deck; returns (folders, now_member)."""
    cleaned = clean_folders(folders)
    key = str(deck_key or "").strip()
    member = False
    for folder in cleaned:
        if folder["id"] == folder_id and key:
            if key in folder["decks"]:
                folder["decks"].remove(key)
            else:
                folder["decks"].append(key)
                member = True
    return cleaned, member


def _deck_index(decks) -> dict[str, dict]:
    index: dict[str, dict] = {}
    for deck in decks or []:
        if isinstance(deck, dict) and deck.get("key") is not None:
            index.setdefault(str(deck["key"]), deck)
    return index


def folder_cards(folder: dict, decks) -> list[Card]:
    """Merged cards of a folder's decks, in folder order.

    The same card (same id) in two decks appears once, so merged
    practice records its SM-2 progress exactly once and that
    progress is shared by every deck containing the card."""
    index = _deck_index(decks)
    merged: list[Card] = []
    seen: set[str] = set()
    raw_keys = (folder or {}).get("decks")
    for key in raw_keys if isinstance(raw_keys, (list, tuple)) else []:
        deck = index.get(str(key))
        for card in (deck or {}).get("cards") or []:
            if card.id not in seen:
                seen.add(card.id)
                merged.append(card)
    return merged


def folder_summary(folder: dict, decks, stats: dict[str, dict],
                   today: date | None = None) -> dict:
    """Folder overview: deck/card counts, due, mastery progress."""
    today = today or date.today()
    index = _deck_index(decks)
    keys = [str(k) for k in (folder or {}).get("decks") or []]
    present = [k for k in keys if k in index]
    cards = folder_cards(folder, decks)
    return {
        "id": (folder or {}).get("id", ""),
        "name": (folder or {}).get("name", "Folder"),
        "deck_count": len(present),
        "missing": len(keys) - len(present),
        "cards": len(cards),
        "due": sum(1 for c in cards
                   if is_due((stats or {}).get(c.id), today)),
        "mastery": mastery_summary(cards, stats),
    }


def folder_summaries(folders: list[dict], decks,
                     stats: dict[str, dict],
                     today: date | None = None) -> list[dict]:
    return [folder_summary(folder, decks, stats, today)
            for folder in clean_folders(folders)]


def make_backup(stats: dict[str, dict], daily: dict | None = None,
                settings: dict | None = None, *,
                cards: list[Card] | None = None,
                exported_at: str | None = None) -> dict:
    """Portable progress backup shared by desktop and mobile.

    Every stats record carries its question/answer so the receiving
    side can re-key it with its own card-id function (desktop and
    mobile hash differently) — that is what makes the file
    interchangeable.  Favourites live inside the records.
    """
    by_id = {c.id: c for c in (cards or [])}
    enriched = {}
    raw_stats = stats if isinstance(stats, dict) else {}
    for key, rec in raw_stats.items():
        if not isinstance(rec, dict):
            continue
        entry = _clean_record(rec)
        card = by_id.get(key)
        if card is not None:
            entry.setdefault("question", card.question)
            entry.setdefault("answer", card.answer)
        key_text = _scalar_text(key)
        if key_text:
            enriched[key_text] = entry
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
        "daily": _clean_daily(daily),
        "settings": _heal_json_value(settings)
        if isinstance(settings, dict) else {},
    }


def parse_backup(data) -> dict:
    """Validate a backup payload; raise ValueError with a reason."""
    if isinstance(data, (str, bytes)):
        if isinstance(data, str):
            data = strip_bom(data)
        try:
            data = _loads_json_healed(data)
        except (ValueError, RecursionError, TypeError) as exc:
            raise ValueError(f"not a CardMark backup (bad JSON: {exc})")
    if not isinstance(data, dict) or data.get("kind") != BACKUP_KIND:
        raise ValueError("not a CardMark backup file")
    # v3.6.1: a junk backup_version (list/None/text) used to raise
    # TypeError past the UIs' ValueError handling and crash the
    # restore flow; every damaged backup now fails the same way.
    raw_version = data.get("backup_version", 0)
    try:
        version = int(raw_version)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("backup file is damaged (bad version)")
    if version > BACKUP_VERSION:
        raise ValueError("backup was made by a newer CardMark version")
    if not isinstance(data.get("stats", {}), dict):
        raise ValueError("backup stats are damaged")
    return {
        "stats": data.get("stats") or {},
        # v3.7.2: junk daily/settings heal to {} — a string settings
        # used to reach the UIs and crash key lookups on restore.
        "daily": data.get("daily")
        if isinstance(data.get("daily"), dict) else {},
        "settings": data.get("settings")
        if isinstance(data.get("settings"), dict) else {},
        "exported_at": _scalar_text(data.get("exported_at")),
        "app_version": _scalar_text(data.get("app_version")),
    }


def _record_strength(rec: dict) -> tuple:
    rec = _as_rec(rec)
    return (max(0, _safe_int(rec.get("right", 0)))
            + max(0, _safe_int(rec.get("wrong", 0))),
            _scalar_text(rec.get("last_reviewed"))
            or _scalar_text(rec.get("last")))


def merge_backup(current_stats: dict, current_daily: dict,
                 backup: dict, *, mode: str = "merge",
                 cards: list[Card] | None = None) -> tuple[dict, dict, dict]:
    """Apply a parsed backup. Returns (stats, daily, settings).

    ``overwrite`` replaces progress wholesale; ``merge`` keeps, per
    card, the record with more reviews (ties: more recent), ORs the
    favourite star, and takes the max daily counts — so restoring
    an older backup never erases newer study.  Records are re-keyed
    from their question/answer when present.
    """
    if mode not in ("merge", "overwrite"):
        raise ValueError(f"unknown restore mode: {mode}")
    backup = backup if isinstance(backup, dict) else {}
    incoming: dict[str, dict] = {}
    raw_incoming = backup.get("stats")
    for key, rec in (raw_incoming.items()
                     if isinstance(raw_incoming, dict) else []):
        if not isinstance(rec, dict):
            continue
        entry = _clean_record(rec)
        question, answer = entry.get("question"), entry.get("answer")
        if question and answer:
            key = Card(question, answer).id
        else:
            key = _scalar_text(key)
        if key:
            incoming[key] = entry
    if mode == "overwrite":
        stats = incoming
        daily = _clean_daily(backup.get("daily"))
    else:
        stats = _clean_stats(current_stats)
        for key, entry in incoming.items():
            old = stats.get(key)
            if old is None or _record_strength(entry) >= \
                    _record_strength(old):
                merged = entry
                if old and _clean_bool(old.get("favorite")):
                    merged["favorite"] = True
                stats[key] = merged
            elif _clean_bool(entry.get("favorite")):
                old["favorite"] = True
        daily = _clean_daily(current_daily)
        for day, new in _clean_daily(backup.get("daily")).items():
            old = _daily_entry(daily, day)
            daily[day] = {
                "reviewed": max(old["reviewed"], new["reviewed"]),
                "correct": max(old["correct"], new["correct"]),
            }
    raw_settings = backup.get("settings")
    settings = _heal_json_value(raw_settings) \
        if isinstance(raw_settings, dict) else {}
    return stats, daily, settings


# ---------------------------------------------------------------------------
# v3.5.0: import CSV/TSV/Anki, deck-text edit/delete, Markdown
# formatting, printable HTML (shared desktop + mobile rules)
# ---------------------------------------------------------------------------

_IMPORT_HEADERS = {
    "question": "q", "front": "q", "q": "q", "題目": "q", "問題": "q",
    "answer": "a", "back": "a", "a": "a", "答案": "a",
    "tags": "tags", "tag": "tags", "標籤": "tags",
    "hint": "hint", "提示": "hint",
}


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


def _clean_import_field(text: str) -> str:
    """Anki/CSV field cleanup: <br> -> newline, HTML stripped."""
    text = strip_bom(text or "")
    return _html.unescape(_strip_import_html(text)).strip()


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
        match = re.search(
            r"\s#([A-Za-z0-9][A-Za-z0-9_\-/]*)\s*$", first)
        if not match or not first[:match.start()].strip():
            break
        tags.append(match.group(1).lower())
        first = first[:match.start()].rstrip()
    cleaned = "\n".join([first] + lines[1:]).strip()
    if not cleaned:
        return question.strip(), []
    return cleaned, list(reversed(tags))


def _parse_import_tags(text: str) -> list[str]:
    parts = re.split(r"[;,\s]+", (text or "").strip())
    return sorted({p.lstrip("#").lower() for p in parts if p.strip("#")})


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
    * Rows with an empty question or answer are skipped with a
      warning; duplicate questions (normalized, also against
      ``existing``) are skipped with a warning — first one wins.
    Returns ``(cards, warnings)``.
    """
    raw = strip_bom(text or "").replace("\r\n", "\n") \
        .replace("\r", "\n")
    separator = None
    columns: list[str] | None = None
    # Only leading Anki directive lines are headers.  The old
    # scan dropped every '#' line anywhere, losing #-initial
    # cards and '#' lines inside quoted multi-line fields.
    all_lines = raw.split("\n")
    body_start = 0
    directive_re = re.compile(
        r"#(separator|html|columns|tags column|notetype column|"
        r"deck column|guid column|deck|notetype)\s*:(.*)$",
        re.IGNORECASE)
    while body_start < len(all_lines):
        stripped = all_lines[body_start].strip()
        if not stripped:
            body_start += 1
            continue
        directive = directive_re.match(stripped)
        if not directive:
            break
        name, value = directive.group(1).lower(), directive.group(2)
        # A card whose question merely starts like a directive
        # ("#separator:tab\tanswer") is data, not a header:
        # real directive values are exact tokens / column lists.
        value_stripped = value.strip()
        if name == "separator" and value_stripped.lower() not in (
                "tab", "comma", "semicolon", "pipe"):
            break
        if name == "html" and value_stripped.lower() not in (
                "true", "false"):
            break
        if name.endswith("column") and name != "columns" \
                and not value_stripped.isdigit():
            break
        if name in ("deck", "notetype") and "\t" in value:
            break
        if name == "separator":
            separator = {"tab": "\t", "comma": ",", "semicolon": ";",
                         "pipe": "|"}.get(value.strip().lower(),
                                          separator)
        elif name == "columns":
            names = re.split(r"[\t,;]", value)
            columns = [_IMPORT_HEADERS.get(n.strip().lower(), "")
                       for n in names]
        body_start += 1
    body_lines = all_lines[body_start:]
    fmt = (fmt or "").lower().lstrip(".")
    if separator is None:
        if fmt in ("tsv", "anki", "txt"):
            separator = "\t"
        elif fmt == "csv":
            separator = ","
        else:
            first = next((ln for ln in body_lines if ln.strip()), "")
            separator = "\t" if "\t" in first else ","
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
        return [], [f"import failed: {exc}"]
    finally:
        csv.field_size_limit(old_limit)
    warnings: list[str] = []
    if rows and columns is None:
        header = [_IMPORT_HEADERS.get(c.strip().lower(), "")
                  for c in rows[0]]
        if "q" in header and "a" in header:
            columns = header
            rows = rows[1:]
    if columns is None:
        columns = ["q", "a", "tags", "hint"]
    seen = {normalize_question(c.question) for c in (existing or [])}
    seen.discard("")
    cards: list[Card] = []
    for number, row in enumerate(rows, start=1):
        if len(row) == 1 and row[0].strip().startswith("#"):
            continue  # comment / stray directive line, not a card
        fields = {"q": "", "a": "", "tags": "", "hint": ""}
        for index, cell in enumerate(row):
            key = columns[index] if index < len(columns) else ""
            if key in fields and not fields[key]:
                fields[key] = cell
        question = _clean_import_field(fields["q"])
        answer = _clean_import_field(fields["a"])
        if not question or not answer:
            warnings.append(
                f"row {number}: skipped (empty "
                f"{'question' if not question else 'answer'})")
            continue
        # Inline #tags in the question work like in decks
        # (first line only; #-only questions stay questions).
        question, inline_tags = _import_question(question)
        if not question:
            warnings.append(
                f"row {number}: skipped (empty question)")
            continue
        tags = sorted(set(inline_tags)
                      | set(_parse_import_tags(fields["tags"])))
        key = normalize_question(question)
        if key and key in seen:
            warnings.append(
                f"row {number}: duplicate question skipped: "
                f"{question.splitlines()[0][:60]!r}")
            continue
        if key:
            seen.add(key)
        cards.append(Card(question=question, answer=answer, tags=tags,
                          hint=_clean_import_field(fields["hint"]),
                          source=source, line=number))
    return cards, warnings


def cards_to_deck_text(cards: list[Card], title: str = "Imported") -> str:
    """Cards as a Markdown deck (the import target format)."""
    blocks = [format_text_card(c.question, c.answer, c.tags, c.hint)
              for c in cards]
    clean_title = re.sub(r"\s+", " ", _scalar_text(title)).strip() \
        or "Imported"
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
    text = str(value or "")
    if text in named:
        return named[text]
    if text in ("tab", "comma", "newline"):
        return {"tab": "\t", "comma": ",", "newline": "\n"}[text]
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
    matching :func:`parse_import_text`."""
    raw = strip_bom(text or "").replace("\r\n", "\n").replace("\r", "\n")
    term = decode_separator(term_sep, "term")
    card = decode_separator(card_sep, "card")
    if not term or not card:
        return [], ["separator must not be empty"]
    if term == card:
        return [], ["term and card separators must differ"]
    seen = {normalize_question(c.question) for c in (existing or [])}
    seen.discard("")
    cards: list[Card] = []
    warnings: list[str] = []
    for number, chunk in enumerate(raw.split(card), start=1):
        chunk = chunk.strip()
        if not chunk:
            continue
        if term not in chunk:
            warnings.append(
                f"card {number}: skipped (no term separator)")
            continue
        raw_q, raw_a = chunk.split(term, 1)
        question = _clean_import_field(raw_q)
        answer = _clean_import_field(raw_a)
        if not question or not answer:
            warnings.append(
                f"card {number}: skipped (empty "
                f"{'term' if not question else 'definition'})")
            continue
        question, inline_tags = _import_question(question)
        if not question:
            warnings.append(
                f"card {number}: skipped (empty term)")
            continue
        key = normalize_question(question)
        if key and key in seen:
            warnings.append(
                f"card {number}: duplicate question skipped: "
                f"{question.splitlines()[0][:60]!r}")
            continue
        if key:
            seen.add(key)
        cards.append(Card(question=question, answer=answer,
                          tags=sorted(set(inline_tags)),
                          source=source, line=number))
    return cards, warnings


def quizlet_preview(text: str, term_sep: str = "tab",
                    card_sep: str = "newline",
                    existing: list[Card] | None = None,
                    limit: int = 5) -> dict:
    """First ``limit`` cards + totals, for the import sheet."""
    cards, warnings = parse_quizlet_text(
        text, term_sep, card_sep, existing=existing)
    return {"cards": cards[:max(0, limit)], "total": len(cards),
            "warnings": warnings}


def detect_quizlet_separators(text: str) -> dict:
    """Best-guess separators for the sheet's initial selection."""
    raw = strip_bom(text or "").replace("\r\n", "\n")
    lines = [ln for ln in raw.split("\n") if ln.strip()]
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
        for ahead in lines[start + 1:]:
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
    in_fence = False
    for i in range(start + 1, len(lines)):
        raw = lines[i]
        stripped = raw.strip()
        if _FENCE_RE.match(raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        escaped = _escaped_deck_content(raw)
        if escaped is not None:
            saw_blank = False
            if kind == "heading" and state == "q" \
                    and question_nonempty:
                state = "a"
                answer_nonempty = answer_nonempty \
                    or bool(escaped.strip())
            elif state == "q":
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
        if list_item:
            indent = len(list_item.group(1).replace("\t", "  "))
            content = list_item.group(2)
            next_line = next((l for l in lines[i + 1:]
                              if l.strip()), "")
            list_qa = indent < 2 and saw_blank and (
                _split_list_pair(content)
                or re.match(r"\s{2,}\S", next_line))
            if list_qa and kind in ("heading", "separator") \
                    and state in ("q", "a"):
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
    then the next unused card with the same id)."""
    used: set[int] = set()
    matched: list[Card] = []
    for card in cards:
        match = None
        for candidate in parsed:
            if candidate.line in used:
                continue
            if candidate.line == card.line \
                    and candidate.id == card.id:
                match = candidate
                break
        if match is None:
            for candidate in parsed:
                if candidate.line not in used \
                        and candidate.id == card.id:
                    match = candidate
                    break
        if match is None:
            raise ValueError("card not found in deck text")
        used.add(match.line)
        matched.append(match)
    return matched


def _locate_card_block(text: str, card: Card) -> tuple[list[str], int, int]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    parsed, _issues = parse_text(text, card.source)
    target = _match_parsed_cards(parsed, [card])[0]
    start, end = _card_block_span(lines, target.line - 1)
    return lines, start, end


def replace_card_in_text(text: str, card: Card, question: str,
                         answer: str, hint: str = "",
                         tags: list[str] | None = None) -> str:
    """Rewrite one card's block in deck text (photo syntax in the
    question/answer is preserved verbatim by the caller)."""
    block = format_text_card(question, answer, list(tags or []), hint)
    lines, start, end = _locate_card_block(text, card)
    new_lines = lines[:start] + block.rstrip("\n").split("\n") \
        + [""] + lines[end:]
    return "\n".join(new_lines).rstrip("\n") + "\n"


def delete_cards_from_text(text: str, cards: list[Card]) -> str:
    """Remove card blocks from deck text (any order, duplicates ok)."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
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
    for start, end in reversed(merged):
        del lines[start:end]
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return cleaned.rstrip("\n") + "\n" if cleaned.strip() else ""


def delete_card_from_text(text: str, card: Card) -> str:
    return delete_cards_from_text(text, [card])


def add_tags_in_text(text: str, cards: list[Card],
                     new_tags: list[str]) -> str:
    """Bulk-add tags by rewriting each card block (bottom-up so
    line numbers of earlier cards stay valid; prose and other
    cards between blocks are preserved)."""
    clean = _clean_write_tags(new_tags)
    if not clean or not cards:
        return text
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    parsed, _issues = parse_text(text, cards[0].source)
    matched = _match_parsed_cards(parsed, cards)
    for match in sorted(matched, key=lambda c: -c.line):
        start, end = _card_block_span(lines, match.line - 1)
        block = format_text_card(
            match.question, match.answer,
            sorted(set(match.tags) | set(clean)), match.hint)
        lines[start:end] = block.rstrip("\n").split("\n") + [""]
    return "\n".join(lines).rstrip("\n") + "\n"


# -- Markdown formatting ------------------------------------------------
# A tiny, safe subset: **bold**, *italic* / _italic_, `code`,
# [link](https://…), - / 1. lists, ``` fenced code, ![img](src).
# Segments are dicts: {"kind": "text"|"image", "text": str,
# "styles": [...], "href": str, "alt": str, "src": str}.

def _md_inline(text: str, base_styles: list[str]) -> list[dict]:
    segments: list[dict] = []
    pos = 0
    pattern = re.compile(
        r"(!\[(?P<alt>[^\]]*)\]\((?P<src>(?:[^()\s]|\([^)]*\))+)\))"
        r"|(\*\*(?P<bold>.+?)\*\*)"
        r"|(__(?P<bold2>.+?)__)"
        r"|(`(?P<code>[^`]+)`)"
        r"|(\[(?P<ltext>[^\]]+)\]\((?P<href>(?:[^()\s]|\([^)]*\))+)\))"
        r"|(\*(?P<italic>[^*]+)\*)"
        r"|(_(?P<italic2>[^_]+)_)", re.DOTALL)
    for match in pattern.finditer(text):
        if match.start() > pos:
            segments.append({"kind": "text",
                             "text": text[pos:match.start()],
                             "styles": list(base_styles), "href": ""})
        groups = match.groupdict()
        if groups.get("src") is not None:
            segments.append({"kind": "image", "text": "",
                             "alt": groups.get("alt") or "",
                             "src": groups["src"],
                             "styles": list(base_styles), "href": ""})
        elif groups.get("bold") is not None or groups.get("bold2"):
            inner = groups.get("bold") or groups.get("bold2")
            segments.extend(_md_inline(inner, base_styles + ["bold"]))
        elif groups.get("code") is not None:
            segments.append({"kind": "text", "text": groups["code"],
                             "styles": base_styles + ["code"],
                             "href": ""})
        elif groups.get("ltext") is not None:
            segments.append({"kind": "text", "text": groups["ltext"],
                             "styles": base_styles + ["link"],
                             "href": groups["href"]})
        else:
            inner = groups.get("italic") or groups.get("italic2") or ""
            segments.extend(_md_inline(inner, base_styles + ["italic"]))
        pos = match.end()
    if pos < len(text):
        segments.append({"kind": "text", "text": text[pos:],
                         "styles": list(base_styles), "href": ""})
    return [s for s in segments if s["kind"] == "image" or s["text"]]


def markdown_segments(text: str) -> list[dict]:
    """Parse the safe Markdown subset into styled segments.

    List markers become a bullet/number prefix with a ``list``
    style; fenced code keeps its lines with a ``code`` style.
    Raw HTML in the source stays literal text — renderers escape.
    """
    segments: list[dict] = []
    lines = (text or "").split("\n")
    in_fence = False
    for index, line in enumerate(lines):
        suffix = "\n" if index < len(lines) - 1 else ""
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            segments.append({"kind": "text", "text": line + suffix,
                             "styles": ["code"], "href": ""})
            continue
        bullet = re.match(r"^\s*[-*+]\s+(.*)$", line)
        numbered = re.match(r"^\s*(\d+)[.)]\s+(.*)$", line)
        if bullet:
            segments.append({"kind": "text", "text": "• ",
                             "styles": ["list"], "href": ""})
            segments.extend(_md_inline(bullet.group(1), ["list"]))
        elif numbered:
            segments.append({"kind": "text",
                             "text": f"{numbered.group(1)}. ",
                             "styles": ["list"], "href": ""})
            segments.extend(_md_inline(numbered.group(2), ["list"]))
        else:
            segments.extend(_md_inline(line, []))
        if suffix:
            segments.append({"kind": "text", "text": suffix,
                             "styles": [], "href": ""})
    return segments


_SAFE_HREF_RE = re.compile(r"^(?:https?://|mailto:)", re.IGNORECASE)


def markdown_to_html(text: str) -> str:
    """Safe HTML for card text: everything escaped first, only the
    Markdown subset above becomes markup, link hrefs restricted to
    http/https/mailto (anything else renders as plain text)."""
    out: list[str] = []
    in_list = False
    li_open = False
    for segment in markdown_segments(text):
        styles = segment.get("styles") or []
        is_list = "list" in styles
        if is_list and not in_list:
            out.append("<ul>")
            in_list = True
        elif not is_list and in_list and segment["text"].strip():
            if li_open:
                out.append("</li>")
                li_open = False
            out.append("</ul>")
            in_list = False
        if segment["kind"] == "image":
            src = segment.get("src", "")
            if re.match(r"^(?:https?://|data:image/)", src) \
                    or not re.match(r"^[a-z][a-z0-9+.-]*:", src,
                                    re.IGNORECASE):
                out.append(
                    f'<img alt="{_html.escape(segment.get("alt", ""), quote=True)}" '
                    f'src="{_html.escape(src, quote=True)}">')
            continue
        chunk = _html.escape(segment["text"]).replace("\n", "<br>")
        if "code" in styles:
            chunk = f"<code>{chunk}</code>"
        if "bold" in styles:
            chunk = f"<strong>{chunk}</strong>"
        if "italic" in styles:
            chunk = f"<em>{chunk}</em>"
        href = segment.get("href") or ""
        if "link" in styles and _SAFE_HREF_RE.match(href):
            chunk = (f'<a href="{_html.escape(href, quote=True)}" '
                     f'rel="noopener noreferrer">{chunk}</a>')
        if is_list and (segment["text"].startswith("• ")
                        or re.match(r"^\d+\. $", segment["text"])):
            chunk = "<li>" + chunk
            li_open = True
        if in_list and segment["kind"] == "text" \
                and segment["text"] == "\n":
            chunk = "</li>"
            li_open = False
        out.append(chunk)
    if in_list:
        if li_open:
            out.append("</li>")
        out.append("</ul>")
    return "".join(out)


def printable_html(cards: list[Card], title: str = "CardMark",
                   language: str = "zh") -> str:
    """Standalone printable HTML: Q/A table, bilingual headings.

    Open in any browser and print / save as PDF.  All card text is
    escaped (Markdown subset rendered safely, images included).
    """
    q_label = "題目" if language == "zh" else "Question"
    a_label = "答案" if language == "zh" else "Answer"
    rows = []
    for i, card in enumerate(cards, start=1):
        tags = " ".join("#" + t for t in card.tags)
        hint = (f'<div class="hint">💡 '
                f'{markdown_to_html(card.hint)}</div>') if card.hint else ""
        rows.append(
            f"<tr><td class='num'>{i}</td>"
            f"<td>{markdown_to_html(card.question)}"
            f"{hint}<div class='tags'>{_html.escape(tags)}</div></td>"
            f"<td>{markdown_to_html(card.answer)}</td></tr>")
    return f"""<!DOCTYPE html>
<html lang="{'zh-Hant' if language == 'zh' else 'en'}">
<head><meta charset="utf-8">
<title>{_html.escape(title)} — CardMark 字卡 / Flashcards</title>
<style>
body{{font-family:"jf open huninn","PingFang TC","Microsoft JhengHei",sans-serif;
margin:32px;color:#111}}
h1{{font-family:Georgia,serif;letter-spacing:.04em}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ddd;padding:10px 12px;vertical-align:top;
text-align:left;line-height:1.5}}
th{{background:#f7f7f8}}
.num{{color:#888;width:2.5em;text-align:center}}
.tags{{color:#888;font-size:12px;margin-top:6px}}
.hint{{color:#666;font-size:13px;margin-top:6px}}
code{{background:#f0f0f2;padding:1px 5px;border-radius:5px}}
img{{max-width:100%;max-height:240px;border-radius:12px}}
@media print{{body{{margin:12mm}} tr{{break-inside:avoid}}}}
</style></head>
<body>
<h1>CARDMARK · {_html.escape(title)}</h1>
<p>字卡列印版 / Printable flashcards · {len(cards)} 張 / cards</p>
<table><thead><tr><th>#</th><th>{q_label} / Question</th>
<th>{a_label} / Answer</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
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
    width = max(0, _safe_int(width))
    done, total = _safe_int(done), _safe_int(total)
    filled = int(width * done / total) if total > 0 else width
    filled = max(0, min(width, filled))  # never overflow the bar
    return "[" + "█" * filled + "░" * (width - filled) + f"] {done}/{total}"


def parse_grade(text: str) -> int | None:
    text = text.strip().lower()
    if text in ("1", "2", "3", "4"):
        return int(text)
    return _GRADE_ALIASES.get(text)


def run_drill(cards: list[Card], stats: dict[str, dict], *,
              reverse: bool = False, type_mode: bool = False,
              palette: Palette | None = None,
              daily: dict[str, dict] | None = None,
              input_fn=input, print_fn=print) -> dict:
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
                print_fn(palette.dim("Tags: " + " ".join("#" + t for t in card.tags)))

            if type_mode:
                typed = input_fn("Your answer ('q' to quit): ")
                if typed.strip().lower() == "q":
                    break
                ok = normalize_answer(typed) == normalize_answer(expected)
                grade = 3 if ok else 1
                print_fn(palette.green("Correct!") if ok
                         else palette.red("Not quite."))
                print_fn(f"{'Q' if reverse else 'A'}: {expected}")
            else:
                action = input_fn("Press Enter to reveal answer ('q' to quit): ")
                if action.strip().lower() == "q":
                    break
                print_fn(palette.cyan(f"{'Q' if reverse else 'A'}: {expected}"))
                grade = None
                while grade is None:
                    raw = input_fn("Grade: 1 Again / 2 Hard / 3 Good / 4 Easy "
                                   "(y/n also works, 'q' to quit): ")
                    if raw.strip().lower() == "q":
                        grade = 0
                        break
                    grade = parse_grade(raw)
                    if grade is None:
                        print_fn("Please enter 1, 2, 3, 4, y or n.")
                if grade == 0:
                    break

            rec = stats.setdefault(card.id, _blank_record(card))
            rec["question"], rec["answer"] = card.question, card.answer
            sm2_update(rec, grade)
            if daily is not None:
                record_review_day(daily, grade)
            grade_counts[grade] += 1
            reviewed += 1
            if grade >= 2:
                correct += 1
                streak += 1
                best_streak = max(best_streak, streak)
                if streak >= 3:
                    print_fn(palette.green(f"🔥 Streak: {streak}"))
            else:
                streak = 0
            print_fn(palette.dim(
                f"Next review in {rec['interval']} day(s) "
                f"(due {rec['due']}, ease {rec['ease']})"))
    except (KeyboardInterrupt, EOFError):
        print_fn("\nSession interrupted.")

    elapsed = time.monotonic() - started
    return {"reviewed": reviewed, "correct": correct,
            "best_streak": best_streak, "elapsed": elapsed, "total": total,
            "grade_counts": grade_counts}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cardmark",
        description="Turn Markdown Q:/A: notes into terminal flashcard "
                    "drills with SM-2 spaced repetition.")
    parser.add_argument("decks", nargs="*", type=Path,
                        help="Markdown deck file(s) or directorie(s) "
                             "(directories are searched recursively)")
    parser.add_argument("--version", action="version",
                        version=f"%(prog)s {__version__}")
    parser.add_argument("--shuffle", action="store_true", help="Shuffle cards")
    parser.add_argument("--seed", type=int, default=None,
                        help="Seed for reproducible shuffling (implies --shuffle)")
    parser.add_argument("--limit", type=int, default=None,
                        help="Drill at most N cards")
    parser.add_argument("--tag", action="append", default=[],
                        help="Only cards with this tag (repeatable)")
    parser.add_argument("--list-tags", action="store_true",
                        help="List all tags with card counts and exit")
    parser.add_argument("--missed-only", action="store_true",
                        help="Drill only cards you previously missed")
    parser.add_argument("--due-only", action="store_true",
                        help="Drill only cards due for review (incl. new cards)")
    parser.add_argument("--favorites-only", action="store_true",
                        help="Drill only star-favourited cards")
    parser.add_argument("--search", default=None, metavar="TEXT",
                        help="Only cards whose question, answer or tags "
                             "match TEXT")
    parser.add_argument("--reverse", action="store_true",
                        help="Show the answer first and recall the question")
    parser.add_argument("--type", dest="type_mode", action="store_true",
                        help="Type your answer; it is checked automatically")
    parser.add_argument("--stats", action="store_true",
                        help="Print a statistics report and exit")
    parser.add_argument("--check", action="store_true",
                        help="Check decks for missing answers, duplicates and "
                             "unclosed code fences; exit 1 on problems")
    parser.add_argument("--leeches-only", action="store_true",
                        help="Drill only leech cards (wrong >= 4 or "
                             "ease <= 1.6)")
    parser.add_argument("--mistakes-only", action="store_true",
                        help="Drill the mistake book: recently missed "
                             "cards, weakest first (two correct in a "
                             "row graduates a card out)")
    parser.add_argument("--import", dest="import_file", type=Path,
                        default=None, metavar="FILE",
                        help="Import a CSV/TSV/Anki txt file and write "
                             "a Markdown deck (to --output or stdout); "
                             "duplicate questions are skipped")
    parser.add_argument("--export",
                        choices=["csv", "anki", "print", "share"],
                        default=None,
                        help="Export cards as CSV, Anki TSV or printable "
                             "HTML and exit")
    parser.add_argument("--output", type=Path, default=None,
                        help="Write --export output to this file instead of stdout")
    parser.add_argument("--no-color", action="store_true",
                        help="Disable ANSI colors (also honors NO_COLOR)")
    parser.add_argument("--import-share", type=Path, default=None,
                        metavar="FILE",
                        help="Import a .cardmark.json share pack "
                             "(or a file containing a CM1. share "
                             "code) and write a Markdown deck "
                             "(to --output or stdout)")
    parser.add_argument("--study-plan", type=str, default=None,
                        metavar="YYYY-MM-DD",
                        help="Print the study-plan forecast for "
                             "this target date and exit")
    parser.add_argument("--daily-new", type=int,
                        default=PLAN_DEFAULT_NEW,
                        help="Daily new-card quota for --study-plan")
    parser.add_argument("--today", action="store_true",
                        help="Drill today's recommended session "
                             "(mistake book + due + new cards "
                             "under the --daily-new/--daily-review "
                             "quotas, smart-shuffled)")
    parser.add_argument("--daily-review", type=int,
                        default=PLAN_DEFAULT_REVIEW,
                        help="Daily review quota for --study-plan")
    parser.add_argument("--stats-file", type=Path, default=STATS_FILE,
                        help=f"Stats file path (default: {STATS_FILE})")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.import_share is not None:
        if not args.import_share.is_file():
            print(f"Error: file not found -> {args.import_share}",
                  file=sys.stderr)
            return 2
        text = args.import_share.read_text(encoding="utf-8-sig")
        try:
            parsed = parse_share_pack(text)
        except ValueError:
            try:
                parsed = decode_share_code(text)
            except ValueError as exc:
                print(f"Error: {exc}", file=sys.stderr)
                return 2
        deck_text = cards_to_deck_text(
            parsed["cards"], title=parsed["name"])
        if args.output:
            args.output.write_text(deck_text, encoding="utf-8")
            print(f"Imported {parsed['card_count']} card(s) "
                  f"from share pack '{parsed['name']}' "
                  f"to {args.output}.")
        else:
            sys.stdout.write(deck_text)
        return 0

    if args.import_file is not None:
        if not args.import_file.is_file():
            print(f"Error: file not found -> {args.import_file}",
                  file=sys.stderr)
            return 2
        existing: list[Card] = []
        if args.decks:
            deck_files, _missing = collect_deck_files(args.decks)
            existing, _issues = load_decks(deck_files)
        imported, warnings = parse_import_text(
            args.import_file.read_text(encoding="utf-8-sig"),
            fmt=args.import_file.suffix, source=str(args.import_file),
            existing=existing)
        for warning in warnings:
            print(f"Warning: {warning}", file=sys.stderr)
        deck_text = cards_to_deck_text(
            imported, title=args.import_file.stem or "Imported")
        if args.output:
            args.output.write_text(deck_text, encoding="utf-8")
            print(f"Imported {len(imported)} card(s) to {args.output} "
                  f"({len(warnings)} warning(s)).")
        else:
            sys.stdout.write(deck_text)
        return 0 if imported else 1

    if not args.decks:
        print("Error: please provide at least one deck file or directory.",
              file=sys.stderr)
        return 2

    files, missing = collect_deck_files(args.decks)
    if missing:
        for path in missing:
            print(f"Error: file not found -> {path}", file=sys.stderr)
        return 2
    if not files:
        print("Error: no Markdown deck files found.", file=sys.stderr)
        return 2

    cards, issues = load_decks(files)
    stats = load_stats(args.stats_file, cards)
    daily = load_daily(args.stats_file)

    if args.check:
        problems = check_cards(cards, issues)
        # Missing photo files warn but never fail the check.
        for warning in image_warnings(cards):
            print(str(warning))
        if problems:
            for problem in problems:
                print(str(problem))
            print(f"\n{len(problems)} problem(s) found in {len(cards)} card(s).")
            return 1
        print(f"OK: {len(cards)} card(s), no problems found.")
        return 0

    if not cards:
        print("No cards found. Supported formats: Q:/A:, "
              "Question:/Answer:, 題目：/答案：, **Q**/**A**, "
              "## heading + content, --- front/back, - bullet Q&A. "
              "Check README.md for the deck format.",
              file=sys.stderr)
        return 1

    if args.list_tags:
        counts: dict[str, int] = {}
        for card in cards:
            for tag in card.tags:
                counts[tag] = counts.get(tag, 0) + 1
        if not counts:
            print("No tags found.")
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
        selected = filter_cards(cards, stats, tags=args.tag,
                                missed_only=args.missed_only,
                                due_only=args.due_only,
                                favorites_only=args.favorites_only,
                                leeches_only=args.leeches_only,
                                mistakes_only=args.mistakes_only)

    if args.today:
        # Quota-only plan from the same flags --study-plan uses.
        rec = today_recommendation(
            cards, stats, daily, {
                "daily_new": args.daily_new,
                "daily_review": args.daily_review})
        print(f"Today's recommendation: {rec['total']} card(s) "
              f"(mistakes {rec['mistakes']} · due {rec['due']} · "
              f"new {rec['new']})")
        selected = rec["cards"]
        if not selected:
            print("Nothing due, missed or new — rest day!")
            return 0
    elif args.study_plan:
        info = study_plan_forecast(
            cards, stats, daily, {
                "target_date": args.study_plan,
                "daily_new": args.daily_new,
                "daily_review": args.daily_review})
        print(f"Study plan -> {info['target_date']} "
              f"({info['days_left']} days left, "
              f"status: {info['status']})")
        print(f"Unseen {info['unseen']} · due today "
              f"{info['due_today']} · today quota "
              f"{info['today_target']} "
              f"(new {info['new_quota']} + "
              f"review {info['review_quota']}), "
              f"done {info['today_done']} "
              f"({info['today_percent']}%)")
        print(f"Projected finish: "
              f"{info['projected_finish'] or 'never at this pace'}")
        for day in info["forecast"][:7]:
            print(f"  {day['date']}: new {day['new']} + "
                  f"review {day['review_load']} "
                  f"= {day['total']}")
        return 0

    if args.stats:
        print(stats_report(selected if (args.tag or args.missed_only
                                        or args.due_only
                                        or args.favorites_only or args.leeches_only
                                        or args.mistakes_only
                                        or args.search) else cards,
                           stats, daily=daily))
        return 0

    if args.export:
        output = export_cards(selected, args.export)
        if args.output:
            args.output.write_text(output, encoding="utf-8")
            print(f"Exported {len(selected)} card(s) to {args.output}.")
        else:
            sys.stdout.write(output)
        return 0

    if not selected:
        print("No cards match your filters. Nothing to review right now!")
        return 0

    if (args.shuffle or args.seed is not None) and not args.today:
        random.Random(args.seed).shuffle(selected)
    if args.limit is not None:
        selected = selected[:max(0, args.limit)]
    if not selected:
        print("No cards selected.")
        return 0

    color_enabled = (sys.stdout.isatty() and not args.no_color
                     and "NO_COLOR" not in os.environ)
    try:
        result = run_drill(selected, stats, reverse=args.reverse,
                           type_mode=args.type_mode,
                           palette=Palette(color_enabled), daily=daily)
    finally:
        save_stats(stats, args.stats_file, daily=daily)

    if result["reviewed"]:
        accuracy = result["correct"] / result["reviewed"] * 100
        print(f"\nDone! Reviewed {result['reviewed']} card(s): "
              f"{result['correct']} right, "
              f"{result['reviewed'] - result['correct']} missed "
              f"({accuracy:.0f}% accuracy).")
        print(f"Best streak: {result['best_streak']} · "
              f"Time: {result['elapsed']:.0f}s")
        print(f"Progress saved to {args.stats_file}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
