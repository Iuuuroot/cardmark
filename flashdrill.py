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
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html as _html
import io
import json
import os
import random
import re
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

__version__ = "3.6.0"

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

# Photo formats the GUI accepts for upload / rendering.
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")

GRADES = {1: ("Again", 0), 2: ("Hard", 3), 3: ("Good", 4), 4: ("Easy", 5)}
_GRADE_ALIASES = {"y": 3, "yes": 3, "n": 1, "no": 1,
                  "again": 1, "hard": 2, "good": 3, "easy": 4}

DEFAULT_EASE = 2.5
MIN_EASE = 1.3


@dataclass
class Card:
    question: str
    answer: str
    tags: list[str] = field(default_factory=list)
    source: str = ""
    line: int = 0
    cloze: bool = False
    hint: str = ""  # optional Hint: line, shown on demand

    @property
    def id(self) -> str:
        digest = hashlib.sha256(
            (self.question + "\x00" + self.answer).encode("utf-8")
        ).hexdigest()
        return digest[:16]

    def __getitem__(self, key: str):
        return {"q": self.question, "a": self.answer,
                "question": self.question, "answer": self.answer,
                "tags": self.tags, "hint": self.hint}[key]


@dataclass
class Issue:
    source: str
    line: int
    message: str

    def __str__(self) -> str:
        return f"{self.source}:{self.line}: {self.message}"


def _extract_tags(text: str) -> tuple[str, list[str]]:
    tags = [m.group(1).lower() for m in _TAG_RE.finditer(text)]
    cleaned = _TAG_RE.sub("", text)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip()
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

    q_marker = re.compile(
        r"^(?:(?:\*\*|__)\s*(?:q|question|front|題目|問題|正面)"
        r"\s*[:：]?\s*(?:\*\*|__)\s*[:：]?\s*|"
        r"(?:q|question|front|題目|問題|正面)\s*[:：]\s*)(.*)$",
        re.IGNORECASE)
    a_marker = re.compile(
        r"^(?:(?:\*\*|__)\s*(?:a|answer|back|答案|背面)"
        r"\s*[:：]?\s*(?:\*\*|__)\s*[:：]?\s*|"
        r"(?:a|answer|back|答案|背面)\s*[:：]\s*)(.*)$",
        re.IGNORECASE)
    hint_marker = re.compile(
        r"^(?:(?:\*\*|__)\s*(?:hint|提示)\s*[:：]?\s*(?:\*\*|__)"
        r"\s*[:：]?\s*|(?:hint|提示)\s*[:：]\s*)(.*)$", re.IGNORECASE)
    tags_marker = re.compile(
        r"^(?:(?:\*\*|__)\s*(?:tags?|標籤)\s*[:：]?\s*(?:\*\*|__)"
        r"\s*[:：]?\s*|(?:tags?|標籤)\s*[:：]\s*)(.*)$", re.IGNORECASE)
    heading_re = re.compile(r"^#{2,6}\s+(.+?)\s*#*\s*$")
    list_re = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+(\S.*?)\s*$")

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
        cloze_answers = _CLOZE_RE.findall(question)
        is_cloze = bool(cloze_answers)
        if is_cloze:
            question = _CLOZE_RE.sub("[...]", question)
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
                and not "\n".join(a_lines).strip()
                and not _CLOZE_RE.search("\n".join(q_lines))
                and kind in ("heading", "separator", "list"))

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
        q_lines = [cleaned] if cleaned else []
        a_lines, hint_lines, tags = [], [], list(found)

    def start_answer(first: str) -> None:
        nonlocal a_lines, state
        state = "a"
        a_lines = [first.strip()] if first.strip() else []

    def split_pair(content: str) -> tuple[str, str] | None:
        for sep in (r"\s*::\s*", r"\s+[—–]\s+", r"\s+=\s+",
                    r"\s*[:：]\s*", r"\s+-\s+"):
            match = re.search(sep, content)
            if not match:
                continue
            left = content[:match.start()].strip()
            right = content[match.end():].strip()
            if left and right and len(left) <= 100 \
                    and left.lower() not in ("http", "https"):
                return left, right
        return None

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
                tags = list(found)
                if cleaned:
                    q_lines.append(cleaned)
            else:
                q_lines.append(line_text)

    all_lines = text.split("\n")
    for lineno, raw in enumerate(all_lines, start=1):
        stripped = raw.strip()
        is_fence = bool(_FENCE_RE.match(raw))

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

        # Front --- back separator (also a card separator after an
        # answer, and YAML front matter is skipped naturally).
        if re.fullmatch(r"-{3,}|\*{3,}|_{3,}", stripped):
            if state is not None:
                if state in ("a", "hint"):
                    finalize()
                elif "\n".join(q_lines).strip() \
                        and not _CLOZE_RE.search("\n".join(q_lines)):
                    kind = "separator"
                    start_answer("")
                elif _CLOZE_RE.search("\n".join(q_lines)):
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

        heading = heading_re.match(stripped)
        if heading:
            title = heading.group(1).strip()
            if re.fullmatch(r"a|answer|back|答案|背面", title,
                            re.IGNORECASE) and state is not None:
                start_answer("")
            elif re.fullmatch(r"q|question|front|題目|問題|正面", title,
                              re.IGNORECASE):
                start_question("", "heading", lineno)
            else:
                start_question(title, "heading", lineno)
            continue
        if re.match(r"#\s+", stripped):  # deck / section title
            if discardable():
                reset()
            else:
                finalize()
            pending = []
            continue

        list_item = list_re.match(raw)
        marker_text = list_item.group(2) if list_item else stripped

        match = q_marker.match(marker_text)
        if match:
            start_question(match.group(1), "explicit", lineno)
            continue
        match = a_marker.match(marker_text)
        if match and (state is not None
                      and not "\n".join(a_lines).strip()
                      or state is None
                      and "\n".join(l for _n, l in pending).strip()):
            if state is None:  # prose front, then 答案：/Answer:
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
            # card starts list cards (see mobile parseDeck).
            next_line = next((l for l in all_lines[lineno:]
                              if l.strip()), "")
            list_qa = indent < 2 and saw_blank and (
                split_pair(content) or re.match(r"\s{2,}\S", next_line))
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
        if kind == "list" and state == "q" and re.match(r"\s{2,}\S", raw):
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
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", expected)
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


def normalize_question(text: str) -> str:
    """Canonical question key for duplicate detection.

    Images, Markdown emphasis, case, punctuation and whitespace
    differences do not make two questions different cards.
    """
    text = strip_images(text or "")
    text = re.sub(r"\{\{(.+?)\}\}", r"\1", text, flags=re.DOTALL)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_`~#>]+", " ", text)
    return normalize_answer(text)


def duplicate_questions(cards: list[Card]) -> list[list[Card]]:
    """Groups of cards sharing a normalized question (size >= 2)."""
    groups: dict[str, list[Card]] = {}
    for card in cards:
        key = normalize_question(card.question)
        if key:
            groups.setdefault(key, []).append(card)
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
            key = normalize_question(card.question)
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
    return [(m.group(1), m.group(2) or m.group(3))
            for m in _IMAGE_RE.finditer(text or "")]


def split_image_segments(text: str) -> list[tuple]:
    """Split card text into ``("text", str)`` / ``("image", alt, path)``.

    Renderers walk the segments and draw text and photos interleaved;
    empty text segments are dropped.
    """
    segments: list[tuple] = []
    pos = 0
    for match in _IMAGE_RE.finditer(text or ""):
        if match.start() > pos:
            segments.append(("text", text[pos:match.start()]))
        segments.append(("image", match.group(1),
                         match.group(2) or match.group(3)))
        pos = match.end()
    if pos < len(text or ""):
        segments.append(("text", text[pos:]))
    return segments


def strip_images(text: str) -> str:
    """Card text with Markdown images removed (for typed answers)."""
    return _IMAGE_RE.sub("", text or "")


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
    image = f"![{alt}]({image_reference})"
    if placement == "question":
        lines = [f"Q: {image}"]
        if question:
            lines.extend(question.splitlines())
        answer_lines = answer.splitlines() or [""]
        lines.append(f"A: {answer_lines[0]}")
        lines.extend(answer_lines[1:])
    else:
        question_lines = question.splitlines() or [""]
        lines = [f"Q: {question_lines[0]}"]
        lines.extend(question_lines[1:])
        lines.append(f"A: {image}")
        if answer:
            lines.extend(answer.splitlines())
    hint = (hint or "").strip()
    if hint:
        hint_lines = hint.splitlines()
        lines.append(f"Hint: {hint_lines[0]}")
        lines.extend(hint_lines[1:])
    clean_tags = sorted({t.lstrip("#").strip().lower()
                         for t in (tags or []) if t.strip("# ")})
    if clean_tags:
        lines.append("Tags: " + " ".join(clean_tags))
    return "\n".join(lines) + "\n"


def format_text_card(question: str, answer: str,
                     tags: list[str] | None = None,
                     hint: str = "") -> str:
    """Markdown block for one plain text card (GUI 新增文字卡).

    Multi-line questions/answers keep their line breaks; both fields
    are required so a half-empty card never lands in the deck.
    """
    question = (question or "").strip()
    answer = (answer or "").strip()
    if not question:
        raise ValueError("question is required")
    if not answer:
        raise ValueError("answer is required")
    question_lines = question.splitlines()
    answer_lines = answer.splitlines()
    lines = [f"Q: {question_lines[0]}"]
    lines.extend(question_lines[1:])
    lines.append(f"A: {answer_lines[0]}")
    lines.extend(answer_lines[1:])
    hint = (hint or "").strip()
    if hint:
        hint_lines = hint.splitlines()
        lines.append(f"Hint: {hint_lines[0]}")
        lines.extend(hint_lines[1:])
    clean_tags = sorted({t.lstrip("#").strip().lower()
                         for t in (tags or []) if t.strip("# ")})
    if clean_tags:
        lines.append("Tags: " + " ".join(clean_tags))
    return "\n".join(lines) + "\n"


def _safe_int(value) -> int:
    """int() that heals junk (None/str/NaN/inf) to 0 — v3.6.0.

    Corrupt stats files / hand-edited backups must never crash a
    dashboard; every numeric read of stored data goes through here
    (or _safe_float).  Defined early; the v3.5.5 copy below was
    removed so there is exactly one implementation.
    """
    try:
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return 0


def _safe_float(value, default: float = 0.0) -> float:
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
    out = dict(rec)
    for field in ("right", "wrong", "reps", "interval"):
        if field in out:
            out[field] = max(0, _safe_int(out[field]))
    if "ease" in out:
        out["ease"] = min(10.0, max(
            MIN_EASE, _safe_float(out["ease"], DEFAULT_EASE)))
    if "favorite" in out:
        if out["favorite"]:
            out["favorite"] = True
        else:
            out.pop("favorite", None)
    for field in ("due", "last_reviewed", "last"):
        if field in out and out[field] is not None:
            out[field] = str(out[field])
    return out


def _clean_stats(raw) -> dict[str, dict]:
    if not isinstance(raw, dict):
        return {}
    cleaned = {}
    for key, rec in raw.items():
        healed = _clean_record(rec)
        if healed is not None:
            cleaned[str(key)] = healed
    return cleaned


def _daily_entry(daily, day: str) -> dict:
    entry = (daily or {}).get(day) if isinstance(daily, dict) else None
    if not isinstance(entry, dict):
        return {"reviewed": 0, "correct": 0}
    return {"reviewed": max(0, _safe_int(entry.get("reviewed", 0))),
            "correct": max(0, _safe_int(entry.get("correct", 0)))}


def _blank_record(card: Card | None = None) -> dict:
    rec = {"right": 0, "wrong": 0, "ease": DEFAULT_EASE, "interval": 0,
           "reps": 0, "due": None, "last_reviewed": None}
    if card is not None:
        rec["question"] = card.question
        rec["answer"] = card.answer
    return rec


def _read_stats_payload(path: Path) -> dict:
    if not Path(path).exists():
        return {}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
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
            date.fromisoformat(str(day))
        except ValueError:
            continue
        clean[str(day)] = _daily_entry(daily, day)
    return clean


def save_stats(stats: dict[str, dict], path: Path = STATS_FILE,
               daily: dict[str, dict] | None = None) -> None:
    """Write v3 stats.  ``daily=None`` preserves any daily counts
    already in the file, so older callers never erase the streak."""
    if daily is None:
        daily = load_daily(path)
    payload = {"version": 3, "cards": stats, "daily": daily}
    Path(path).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def record_review_day(daily: dict[str, dict], grade: int,
                      today: date | None = None) -> dict:
    """Count one graded review in ``daily`` (mutates and returns it).

    Grade >= 2 (Hard/Good/Easy) counts as correct, matching the
    session accuracy rule everywhere else.
    """
    key = (today or date.today()).isoformat()
    entry = _daily_entry(daily, key)
    daily[key] = entry
    entry["reviewed"] += 1
    if _safe_int(grade) >= 2:
        entry["correct"] += 1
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


def last_n_days(daily: dict[str, dict], n: int = 7,
                today: date | None = None) -> list[dict]:
    """The last ``n`` days (oldest first) for the dashboard bars."""
    today = today or date.today()
    days = []
    for offset in range(max(0, _safe_int(n)) - 1, -1, -1):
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
    return bool(isinstance(record, dict) and record.get("favorite"))


def set_favorite(stats: dict[str, dict], card: Card,
                 favorite: bool) -> bool:
    """Persist a star on the card's stats record; returns new state."""
    record = stats.get(card.id)
    if not isinstance(record, dict):
        record = _blank_record(card)
        stats[card.id] = record
    record["question"], record["answer"] = card.question, card.answer
    if favorite:
        record["favorite"] = True
    else:
        record.pop("favorite", None)
    return bool(favorite)


# v3.5.9: starred-only practice.  The scope selector (all / due /
# missed / favorites / leeches) is the single source of truth for
# every practice mode, so "starred" is just one scope — these
# helpers name it explicitly for the quick entry + counts.
PRACTICE_SCOPES = ("all", "due", "missed", "favorites", "leeches")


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
    return filter_cards(
        list(cards or []), stats or {},
        due_only=(scope == "due"),
        missed_only=(scope == "missed"),
        favorites_only=(scope == "favorites"),
        leeches_only=(scope == "leeches"),
        today=today)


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
        haystack = " ".join([
            strip_images(card.question),
            strip_images(card.answer),
            " ".join("#" + tag for tag in card.tags),
            " ".join(card.tags),
        ]).casefold()
        if all(token in haystack for token in tokens):
            result.append(card)
    return result


def dashboard_stats(cards: list[Card], stats: dict[str, dict],
                    daily: dict[str, dict] | None = None,
                    today: date | None = None) -> dict:
    """Home-screen summary: due today, totals, accuracy, streak."""
    today = today or date.today()
    daily = daily or {}
    right = sum(max(0, _safe_int(_as_rec(stats.get(c.id)).get("right", 0)))
                for c in cards)
    wrong = sum(max(0, _safe_int(_as_rec(stats.get(c.id)).get("wrong", 0)))
                for c in cards)
    return {
        "total": len(cards),
        "due": sum(1 for c in cards if is_due(stats.get(c.id), today)),
        "reviewed_cards": sum(
            1 for c in cards
            if isinstance(stats.get(c.id), dict)
            and stats[c.id].get("last_reviewed")),
        "favorites": sum(1 for c in cards if is_favorite(stats, c)),
        "leeches": sum(1 for c in cards if is_leech(stats.get(c.id))),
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
    return rec


def is_due(rec: dict | None, today: date | None = None) -> bool:
    if not isinstance(rec, dict) or not rec or not rec.get("due"):
        return True
    try:
        return date.fromisoformat(str(rec["due"])) <= (today or date.today())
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
    days = max(1, _safe_int(weeks) or 1) * 7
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
    total_reviewed = sum(
        max(0, _safe_int(entry.get("reviewed", 0)))
        for entry in daily.values() if isinstance(entry, dict))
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
        indexed.sort(key=lambda kv: normalize_question(kv[1].question))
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
                 leeches_only: bool = False,
                 mastery: str | None = None,
                 today: date | None = None) -> list[Card]:
    wanted = {t.lstrip("#").lower() for t in (tags or [])}
    result = []
    for card in cards:
        if wanted and not (wanted & set(card.tags)):
            continue
        rec = stats.get(card.id)
        if not isinstance(rec, dict):
            rec = None
        if missed_only:
            if not rec or not (_safe_int(rec.get("wrong", 0)) > 0
                               and _safe_int(rec.get("wrong", 0))
                               >= _safe_int(rec.get("right", 0))):
                continue
        if due_only and not is_due(rec, today):
            continue
        if favorites_only and not (rec and rec.get("favorite")):
            continue
        if leeches_only and not is_leech(rec):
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


def normalize_answer(text: str) -> str:
    # A photo in the expected answer is not something to type.
    text = strip_images(text).casefold().strip()
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------------------
# v3.4.0: speech text, multiple choice, timed exam, deck summaries,
# progress backup/restore (shared by desktop + mobile formats)
# ---------------------------------------------------------------------------

BACKUP_KIND = "cardmark-backup"
BACKUP_VERSION = 1


def speech_text(text: str) -> str:
    """Plain text fit for text-to-speech: images/markdown removed."""
    text = strip_images(text or "")
    text = re.sub(r"```[a-zA-Z0-9_-]*", " ", text)
    text = text.replace("```", " ").replace("{{", "").replace("}}", "")
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[#>*_`~|]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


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
    correct_clean = speech_text(correct) or correct.strip()
    seen = {normalize_answer(correct)}
    same_tag, other = [], []
    for other_card in pool:
        if other_card.id == card.id:
            continue
        text = other_card.question if reverse else other_card.answer
        clean = speech_text(text) or text.strip()
        key = normalize_answer(text)
        if not clean or not key or key in seen:
            continue
        seen.add(key)
        bucket = same_tag if set(other_card.tags) & set(card.tags) else other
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
        self.cards = list(cards)
        self.limit_seconds = max(1.0, float(minutes) * 60)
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


def learn_queue(cards: list[Card], stats: dict[str, dict],
                limit: int = LEARN_ROUND_SIZE,
                today: date | None = None) -> list[Card]:
    """Weakest-first Learn round: unseen/learning before familiar,
    due before not-due, lower accuracy first.  Cards without usable
    question/answer text (e.g. photo-only) sit out; duplicates by
    card id keep the first copy.  Stable for equal keys."""
    today = today or date.today()
    seen: set[str] = set()
    ranked: list[tuple] = []
    for index, card in enumerate(cards):
        if card.id in seen:
            continue
        seen.add(card.id)
        if not speech_text(card.question) or not speech_text(card.answer):
            continue
        rec = (stats or {}).get(card.id)
        accuracy = card_accuracy(rec)
        ranked.append((
            mastery_level(rec),
            0 if is_due(rec, today) else 1,
            accuracy if accuracy is not None else -1.0,
            -max(0, _safe_int(_as_rec(rec).get("wrong", 0))),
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
            return None
        return {"card": card, "level": level, "reverse": reverse,
                "prompt": card.answer if reverse else card.question,
                "options": built["options"],
                "correct_index": built["correct_index"],
                "correct": built["correct"]}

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


def normalize_typed_answer(text: str) -> str:
    """Canonical form for typed answers: NFKC (full-width folds to
    half-width), case-folded, images/markdown dropped, punctuation
    becomes space, whitespace collapsed."""
    text = unicodedata.normalize("NFKC", strip_bom(text or ""))
    text = speech_text(text).casefold()
    text = text.replace("'", "").replace("\u2019", "")
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def _typed_variants(expected: str) -> list[str]:
    """Acceptable normalized forms of an expected answer: the full
    text, the text without parenthetical notes (玉山（3,952 公尺）
    accepts 玉山), and each ``/`` / ``;`` alternative on its own."""
    display = speech_text(expected)
    variants: list[str] = []

    def add(raw: str) -> None:
        key = normalize_typed_answer(raw)
        if key and key not in variants:
            variants.append(key)

    add(display)
    add(re.sub(r"[（(][^）)]*[）)]", " ", display))
    for part in re.split(r"[/;；]", display):
        add(part)
        add(re.sub(r"[（(][^）)]*[）)]", " ", part))
    return variants


def edit_distance(a: str, b: str) -> int:
    """Levenshtein distance with adjacent transposition costing 1
    (``appel`` vs ``apple`` is one slip, not two)."""
    if a == b:
        return 0
    la, lb = len(a), len(b)
    if not la:
        return lb
    if not lb:
        return la
    prev2: list[int] | None = None
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        cur = [i] + [0] * lb
        for j in range(1, lb + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1,
                         prev[j - 1] + cost)
            if (prev2 is not None and i > 1 and j > 1
                    and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]):
                cur[j] = min(cur[j], prev2[j - 2] + 1)
        prev2, prev = prev, cur
    return prev[lb]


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
    distance = min((edit_distance(guess, v) for v in variants),
                   default=None)
    nearest = min(variants, key=lambda v: edit_distance(guess, v),
                  default="")
    near = (distance is not None and distance > 0
            and distance <= _near_threshold(len(nearest)))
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
    question = speech_text(card.question)
    answer = speech_text(card.answer)
    if not question or not answer:
        return False
    if normalize_typed_answer(question) == normalize_typed_answer(answer):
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
        limit = SPELL_ROUND_SIZE if mode == "spell" else WRITE_ROUND_SIZE
    ranked = learn_queue(cards, stats, limit=len(cards), today=today)
    return [c for c in ranked if _typed_eligible(c, mode)][:max(0, limit)]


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
        self.mode = "spell" if mode == "spell" else "write"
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
                "first_try": False}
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
        return speech_text(card.answer) if card else ""

    @property
    def prompt(self) -> str:
        """What the UI shows: the question (both modes — in Spell
        it is the meaning clue while TTS reads the answer)."""
        card = self.current
        return card.question if card else ""

    def hint(self, typed: str = "") -> dict:
        """Current Spell letter mask (reveals grow with misses)."""
        if not self._queue:
            return spell_hint("", typed)
        state = self._state[self._queue[0]]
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
        checked = check_typed_answer(typed, card.answer)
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
            if state["attempts"] == 1:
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
            else:
                state["phase"] = "copying"
        if finished_card:
            if state["wrong"]:
                grade = 1       # needed the copy step: Again
            elif state["near"]:
                grade = 2       # almost, then right: Hard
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
            "replay": self.mode == "spell"
                      and result in ("near", "wrong", "copy_wrong"),
            "hint": spell_hint(card.answer, "",
                               state["wrong"] + state["near"])
                    if self.mode == "spell" else None,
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
    try:
        value = int(count)
    except (TypeError, ValueError):
        value = TEST_DEFAULT_COUNT
    return max(1, min(TEST_MAX_COUNT, value))


def _distinct_answers(card: Card, pool: list[Card]) -> list[str]:
    """Other cards' answers, de-duplicated against the correct one."""
    seen = {normalize_answer(card.answer)}
    answers: list[str] = []
    for other in pool or []:
        if other.id == card.id:
            continue
        clean = speech_text(other.answer) or other.answer.strip()
        key = normalize_answer(other.answer)
        if clean and key and key not in seen:
            seen.add(key)
            answers.append(clean)
    return answers


def _test_eligible(card: Card, kind: str, pool: list[Card]) -> bool:
    question = speech_text(card.question)
    answer = speech_text(card.answer)
    if not question or not answer:
        return False
    if normalize_typed_answer(question) == normalize_typed_answer(answer):
        return False
    if kind == "choice":
        return bool(_distinct_answers(card, pool))
    if kind == "matching":
        return (len(question) <= MATCH_MAX_TEXT
                and len(answer) <= MATCH_MAX_TEXT
                and bool(_distinct_answers(card, pool)))
    if kind == "written":
        return _typed_eligible(card, "write")
    return kind == "truefalse"  # one card still makes a true pairing


def test_kind_counts(cards: list[Card],
                     pool: list[Card] | None = None) -> dict[str, int]:
    """How many unique cards can serve each kind (setup-screen hint)."""
    pool = list(pool) if pool is not None else list(cards)
    unique, seen = [], set()
    for card in cards or []:
        if card.id not in seen:
            seen.add(card.id)
            unique.append(card)
    return {kind: sum(1 for c in unique
                      if _test_eligible(c, kind, pool))
            for kind in TEST_KINDS}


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
    for card in unique:
        if len(selected) >= clean_test_count(count):
            break
        for offset in range(len(cycle)):
            kind = cycle[(cursor + offset) % len(cycle)]
            if _test_eligible(card, kind, pool):
                selected.append((card, kind))
                cursor += offset + 1
                break
    matching_answers = [speech_text(c.answer) for c, k in selected
                        if k == "matching"]
    items: list[dict] = []
    for card, kind in selected:
        correct = speech_text(card.answer) or card.answer.strip()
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
            seen_keys = {normalize_answer(correct)}
            distractors: list[str] = []
            for answer in matching_answers:
                key = normalize_answer(answer)
                if key and key not in seen_keys:
                    seen_keys.add(key)
                    distractors.append(answer)
            rng.shuffle(distractors)
            distractors = distractors[:3]
            if len(distractors) < 3:
                extra = [a for a in _distinct_answers(card, pool)
                         if normalize_answer(a) not in seen_keys]
                rng.shuffle(extra)
                distractors += extra[:3 - len(distractors)]
            options = distractors + [correct]
            rng.shuffle(options)
            item["options"] = options
            item["correct_index"] = options.index(correct)
        elif kind == "truefalse":
            others = _distinct_answers(card, pool)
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
            correct = check_typed_answer(
                text, item["card"].answer)["result"] == "correct"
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
        checked = check_typed_answer(typed, card.answer)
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


def deck_summaries(cards: list[Card], stats: dict[str, dict],
                   today: date | None = None) -> list[dict]:
    """Per-deck card/due counts grouped by card source file."""
    today = today or date.today()
    groups: dict[str, dict] = {}
    for card in cards:
        source = card.source or ""
        entry = groups.setdefault(source, {
            "source": source,
            "name": Path(source).name if source else "—",
            "cards": 0, "due": 0, "favorites": 0, "_cards": []})
        entry["cards"] += 1
        entry["_cards"].append(card)
        if is_due(stats.get(card.id), today):
            entry["due"] += 1
        if is_favorite(stats, card):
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
        for key in entry.get("decks") or []:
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


def create_folder(folders: list[dict], name: str,
                  deck_keys=()) -> tuple[list[dict], dict]:
    """Append a folder; returns (new folders, the new folder)."""
    cleaned = clean_folders(folders)
    used = {f["id"] for f in cleaned}
    n = 1
    while f"folder-{n}" in used:
        n += 1
    folder = {"id": f"folder-{n}",
              "name": str(name or "").strip()[:60] or "Folder",
              "decks": []}
    for key in deck_keys or ():
        key = str(key or "").strip()
        if key and key not in folder["decks"]:
            folder["decks"].append(key)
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
            decks: list[str] = []
            for key in deck_keys or ():
                key = str(key or "").strip()
                if key and key not in decks:
                    decks.append(key)
            folder["decks"] = decks[:MAX_FOLDER_DECKS]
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
    for key in (folder or {}).get("decks") or []:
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
    import copy as _copy
    by_id = {c.id: c for c in (cards or [])}
    enriched = {}
    for key, rec in (stats or {}).items():
        if not isinstance(rec, dict):
            continue
        entry = _clean_record(_copy.deepcopy(rec))
        card = by_id.get(key)
        if card is not None:
            entry.setdefault("question", card.question)
            entry.setdefault("answer", card.answer)
        enriched[key] = entry
    if exported_at is None:
        from datetime import datetime, timezone
        exported_at = datetime.now(timezone.utc).isoformat()
    return {
        "app": "cardmark",
        "kind": BACKUP_KIND,
        "backup_version": BACKUP_VERSION,
        "app_version": __version__,
        "exported_at": exported_at,
        "stats": enriched,
        "daily": {str(day): _daily_entry(daily or {}, day)
                  for day in (daily or {})
                  if isinstance((daily or {}).get(day), dict)},
        "settings": _copy.deepcopy(settings or {}),
    }


def parse_backup(data) -> dict:
    """Validate a backup payload; raise ValueError with a reason."""
    if isinstance(data, (str, bytes)):
        if isinstance(data, str):
            data = strip_bom(data)
        try:
            data = json.loads(data)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(f"not a CardMark backup (bad JSON: {exc})")
    if not isinstance(data, dict) or data.get("kind") != BACKUP_KIND:
        raise ValueError("not a CardMark backup file")
    if int(data.get("backup_version", 0)) > BACKUP_VERSION:
        raise ValueError("backup was made by a newer CardMark version")
    if not isinstance(data.get("stats", {}), dict):
        raise ValueError("backup stats are damaged")
    return {
        "stats": data.get("stats") or {},
        "daily": data.get("daily") or {},
        "settings": data.get("settings") or {},
        "exported_at": data.get("exported_at", ""),
        "app_version": data.get("app_version", ""),
    }


def _record_strength(rec: dict) -> tuple:
    rec = _as_rec(rec)
    return (max(0, _safe_int(rec.get("right", 0)))
            + max(0, _safe_int(rec.get("wrong", 0))),
            str(rec.get("last_reviewed") or rec.get("last") or ""))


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
    import copy as _copy
    if mode not in ("merge", "overwrite"):
        raise ValueError(f"unknown restore mode: {mode}")
    incoming: dict[str, dict] = {}
    for key, rec in (backup.get("stats") or {}).items():
        if not isinstance(rec, dict):
            continue
        entry = _clean_record(_copy.deepcopy(rec))
        question, answer = entry.get("question"), entry.get("answer")
        if question is not None and answer is not None:
            key = Card(str(question), str(answer)).id
        incoming[key] = entry
    if mode == "overwrite":
        stats = incoming
        daily = {str(day): _daily_entry(backup.get("daily") or {}, day)
                 for day in (backup.get("daily") or {})
                 if isinstance((backup.get("daily") or {}).get(day),
                               dict)}
    else:
        stats = _clean_stats(_copy.deepcopy(current_stats or {}))
        for key, entry in incoming.items():
            old = stats.get(key)
            if old is None or _record_strength(entry) >= \
                    _record_strength(old):
                merged = entry
                if old and old.get("favorite"):
                    merged["favorite"] = True
                stats[key] = merged
            elif entry.get("favorite"):
                old["favorite"] = True
        daily = _copy.deepcopy(current_daily or {})
        for day, entry in (backup.get("daily") or {}).items():
            if not isinstance(entry, dict):
                continue
            old = _daily_entry(daily, day)
            new = _daily_entry(backup.get("daily") or {}, day)
            daily[day] = {
                "reviewed": max(old["reviewed"], new["reviewed"]),
                "correct": max(old["correct"], new["correct"]),
            }
    settings = _copy.deepcopy(backup.get("settings") or {})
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


def _clean_import_field(text: str) -> str:
    """Anki/CSV field cleanup: <br> -> newline, HTML stripped."""
    text = strip_bom(text)
    text = re.sub(r"<br\s*/?>", "\n", text or "", flags=re.IGNORECASE)
    text = re.sub(r"</(?:div|p|li)>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    return _html.unescape(text).strip()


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
    raw = strip_bom(text).replace("\r\n", "\n").replace("\r", "\n")
    separator = None
    columns: list[str] | None = None
    body_lines: list[str] = []
    for line in raw.split("\n"):
        stripped = line.strip()
        if stripped.startswith("#"):
            low = stripped.lower()
            if low.startswith("#separator:"):
                value = low.split(":", 1)[1].strip()
                separator = {"tab": "\t", "comma": ",", "semicolon": ";",
                             "pipe": "|"}.get(value, separator)
            elif low.startswith("#columns:"):
                names = re.split(r"[\t,;]", stripped.split(":", 1)[1])
                columns = [_IMPORT_HEADERS.get(n.strip().lower(), "")
                           for n in names]
            continue
        body_lines.append(line)
    fmt = (fmt or "").lower().lstrip(".")
    if separator is None:
        if fmt in ("tsv", "anki", "txt"):
            separator = "\t"
        elif fmt == "csv":
            separator = ","
        else:
            first = next((ln for ln in body_lines if ln.strip()), "")
            separator = "\t" if "\t" in first else ","
    reader = csv.reader(io.StringIO("\n".join(body_lines)),
                        delimiter=separator)
    rows = [row for row in reader
            if any(cell.strip() for cell in row)]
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
        # Inline #tags in the question work like in decks.
        question, inline_tags = _extract_tags(question)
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
    return f"# {title}\n\n" + "\n".join(blocks)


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
        question, inline_tags = _extract_tags(question)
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

    The block runs until the next ``Q:`` card or a Markdown heading
    outside a code fence; trailing blank lines are included so
    replacement/deletion keeps exactly one blank separator.
    """
    in_fence = False
    end = len(lines)
    for i in range(start + 1, len(lines)):
        stripped = lines[i].strip()
        if _FENCE_RE.match(lines[i]):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if stripped.startswith("Q:") or re.match(r"^#{1,6}\s", stripped):
            end = i
            break
    return start, end


def _locate_card_block(text: str, card: Card) -> tuple[list[str], int, int]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    parsed, _issues = parse_text(text, card.source)
    # Prefer the exact line, then the n-th card with the same id.
    target = None
    for candidate in parsed:
        if candidate.line == card.line and candidate.id == card.id:
            target = candidate
            break
    if target is None:
        same = [c for c in parsed if c.id == card.id]
        if same:
            target = same[0]
    if target is None:
        raise ValueError("card not found in deck text")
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
    parsed, _issues = parse_text(text, cards[0].source if cards else "")
    wanted_ids = [c.id for c in cards]
    spans = []
    used: set[int] = set()
    for card in cards:
        match = None
        for candidate in parsed:
            if candidate.line in used:
                continue
            if candidate.line == card.line and candidate.id == card.id:
                match = candidate
                break
        if match is None:
            for candidate in parsed:
                if candidate.line not in used and candidate.id == card.id:
                    match = candidate
                    break
        if match is None:
            raise ValueError("card not found in deck text")
        used.add(match.line)
        spans.append(_card_block_span(lines, match.line - 1))
    for start, end in sorted(spans, reverse=True):
        del lines[start:end]
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(lines))
    return cleaned.rstrip("\n") + "\n" if cleaned.strip() else ""


def delete_card_from_text(text: str, card: Card) -> str:
    return delete_cards_from_text(text, [card])


def add_tags_in_text(text: str, cards: list[Card],
                     new_tags: list[str]) -> str:
    """Bulk-add tags by rewriting each card block (bottom-up so
    line numbers of earlier cards stay valid)."""
    clean = sorted({t.lstrip("#").strip().lower()
                    for t in new_tags if t.strip("# ")})
    if not clean:
        return text
    for card in sorted(cards, key=lambda c: -c.line):
        text = replace_card_in_text(
            text, card, card.question, card.answer, card.hint,
            sorted(set(card.tags) | set(clean)))
    return text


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
    parser.add_argument("--import", dest="import_file", type=Path,
                        default=None, metavar="FILE",
                        help="Import a CSV/TSV/Anki txt file and write "
                             "a Markdown deck (to --output or stdout); "
                             "duplicate questions are skipped")
    parser.add_argument("--export", choices=["csv", "anki", "print"],
                        default=None,
                        help="Export cards as CSV, Anki TSV or printable "
                             "HTML and exit")
    parser.add_argument("--output", type=Path, default=None,
                        help="Write --export output to this file instead of stdout")
    parser.add_argument("--no-color", action="store_true",
                        help="Disable ANSI colors (also honors NO_COLOR)")
    parser.add_argument("--stats-file", type=Path, default=STATS_FILE,
                        help=f"Stats file path (default: {STATS_FILE})")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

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
    selected = filter_cards(cards, stats, tags=args.tag,
                            missed_only=args.missed_only,
                            due_only=args.due_only,
                            favorites_only=args.favorites_only,
                            leeches_only=args.leeches_only)

    if args.stats:
        print(stats_report(selected if (args.tag or args.missed_only
                                        or args.due_only
                                        or args.favorites_only or args.leeches_only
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

    if args.shuffle or args.seed is not None:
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
