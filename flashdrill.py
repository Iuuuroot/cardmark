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
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

__version__ = "3.5.3"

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
    text = text.replace("\r\n", "\n").replace("\r", "\n")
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
        return data["cards"]

    by_question = {c.question: c for c in (cards or [])}
    migrated: dict[str, dict] = {}
    for question, old in data.items():
        if not isinstance(old, dict):
            continue
        card = by_question.get(question)
        rec = _blank_record(card)
        rec["right"] = int(old.get("right", 0))
        rec["wrong"] = int(old.get("wrong", 0))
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
        clean[str(day)] = {
            "reviewed": max(0, int(entry.get("reviewed", 0))),
            "correct": max(0, int(entry.get("correct", 0))),
        }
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
    entry = daily.setdefault(key, {"reviewed": 0, "correct": 0})
    entry["reviewed"] = int(entry.get("reviewed", 0)) + 1
    if grade >= 2:
        entry["correct"] = int(entry.get("correct", 0)) + 1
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
        return int(daily.get(day.isoformat(), {}).get("reviewed", 0)) > 0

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
    for offset in range(n - 1, -1, -1):
        day = today - timedelta(days=offset)
        entry = daily.get(day.isoformat(), {})
        days.append({
            "date": day.isoformat(),
            "weekday": day.weekday(),  # Monday = 0
            "reviewed": int(entry.get("reviewed", 0)),
            "correct": int(entry.get("correct", 0)),
            "is_today": offset == 0,
        })
    return days


def is_favorite(stats: dict[str, dict], card: Card) -> bool:
    return bool(stats.get(card.id, {}).get("favorite"))


def set_favorite(stats: dict[str, dict], card: Card,
                 favorite: bool) -> bool:
    """Persist a star on the card's stats record; returns new state."""
    record = stats.setdefault(card.id, _blank_record(card))
    record["question"], record["answer"] = card.question, card.answer
    if favorite:
        record["favorite"] = True
    else:
        record.pop("favorite", None)
    return bool(favorite)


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
    right = sum(int(stats.get(c.id, {}).get("right", 0)) for c in cards)
    wrong = sum(int(stats.get(c.id, {}).get("wrong", 0)) for c in cards)
    return {
        "total": len(cards),
        "due": sum(1 for c in cards if is_due(stats.get(c.id), today)),
        "reviewed_cards": sum(
            1 for c in cards if stats.get(c.id, {}).get("last_reviewed")),
        "favorites": sum(1 for c in cards if is_favorite(stats, c)),
        "leeches": sum(1 for c in cards if is_leech(stats.get(c.id))),
        "right": right,
        "wrong": wrong,
        "accuracy": (right / (right + wrong)) if (right + wrong) else 0.0,
        "today_reviewed": int(
            daily.get(today.isoformat(), {}).get("reviewed", 0)),
        "streak_days": study_streak_days(daily, today),
        "week": last_n_days(daily, 7, today),
    }


def sm2_update(rec: dict, grade: int, today: date | None = None) -> dict:
    """Apply one SM-2 review. Grade: 1 Again, 2 Hard, 3 Good, 4 Easy."""
    today = today or date.today()
    _, quality = GRADES[grade]
    ease = float(rec.get("ease", DEFAULT_EASE))
    ease = max(MIN_EASE, ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)))
    rec["ease"] = round(ease, 3)

    if quality < 3:
        rec["reps"] = 0
        rec["interval"] = 1
        rec["wrong"] = int(rec.get("wrong", 0)) + 1
    else:
        rec["reps"] = int(rec.get("reps", 0)) + 1
        if rec["reps"] == 1:
            rec["interval"] = 1
        elif rec["reps"] == 2:
            rec["interval"] = 6
        else:
            rec["interval"] = max(1, round(int(rec.get("interval", 6)) * ease))
        rec["right"] = int(rec.get("right", 0)) + 1

    rec["due"] = (today + timedelta(days=rec["interval"])).isoformat()
    rec["last_reviewed"] = today.isoformat()
    return rec


def is_due(rec: dict | None, today: date | None = None) -> bool:
    if not rec or not rec.get("due"):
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
    if not rec:
        return False
    if int(rec.get("wrong", 0)) >= LEECH_WRONG_THRESHOLD:
        return True
    reviews = int(rec.get("right", 0)) + int(rec.get("wrong", 0))
    try:
        ease = float(rec.get("ease", DEFAULT_EASE))
    except (TypeError, ValueError):
        ease = DEFAULT_EASE
    return reviews >= 3 and ease <= LEECH_EASE_THRESHOLD


def leech_cards(cards: list[Card], stats: dict[str, dict]) -> list[Card]:
    return [c for c in cards if is_leech(stats.get(c.id))]


def clean_daily_goal(value) -> int:
    try:
        goal = int(value)
    except (TypeError, ValueError):
        return DEFAULT_DAILY_GOAL
    return max(1, min(500, goal))


def daily_goal_progress(daily: dict[str, dict], goal=DEFAULT_DAILY_GOAL,
                        today: date | None = None) -> dict:
    goal = clean_daily_goal(goal)
    done = int((daily or {}).get(
        (today or date.today()).isoformat(), {}).get("reviewed", 0))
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
    days = max(1, int(weeks)) * 7
    out = []
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        entry = (daily or {}).get(day.isoformat(), {})
        reviewed = int(entry.get("reviewed", 0))
        level = (0 if reviewed == 0 else 1 if reviewed < 5 else
                 2 if reviewed < 10 else 3 if reviewed < 20 else 4)
        out.append({"date": day.isoformat(), "weekday": day.weekday(),
                    "reviewed": reviewed,
                    "correct": int(entry.get("correct", 0)),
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
    total_reviewed = sum(int(entry.get("reviewed", 0))
                         for entry in daily.values()
                         if isinstance(entry, dict))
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
    if not rec:
        return None
    right, wrong = int(rec.get("right", 0)), int(rec.get("wrong", 0))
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
            rec = stats.get(kv[1].id) or {}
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
                 today: date | None = None) -> list[Card]:
    wanted = {t.lstrip("#").lower() for t in (tags or [])}
    result = []
    for card in cards:
        if wanted and not (wanted & set(card.tags)):
            continue
        rec = stats.get(card.id)
        if missed_only:
            if not rec or not (rec.get("wrong", 0) > 0
                               and rec.get("wrong", 0) >= rec.get("right", 0)):
                continue
        if due_only and not is_due(rec, today):
            continue
        if favorites_only and not (rec and rec.get("favorite")):
            continue
        if leeches_only and not is_leech(rec):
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
    reviewed = sum(1 for c in cards if stats.get(c.id, {}).get("last_reviewed"))
    right = sum(int(stats.get(c.id, {}).get("right", 0)) for c in cards)
    wrong = sum(int(stats.get(c.id, {}).get("wrong", 0)) for c in cards)
    due = sum(1 for c in cards if is_due(stats.get(c.id), today))
    mastered = sum(1 for c in cards
                   if int(stats.get(c.id, {}).get("interval", 0)) >= 21)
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
            "cards": 0, "due": 0, "favorites": 0})
        entry["cards"] += 1
        if is_due(stats.get(card.id), today):
            entry["due"] += 1
        if is_favorite(stats, card):
            entry["favorites"] += 1
    return sorted(groups.values(), key=lambda e: e["name"].lower())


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
        entry = _copy.deepcopy(rec)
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
        "daily": _copy.deepcopy(daily or {}),
        "settings": _copy.deepcopy(settings or {}),
    }


def parse_backup(data) -> dict:
    """Validate a backup payload; raise ValueError with a reason."""
    if isinstance(data, (str, bytes)):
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
    return (int(rec.get("right", 0)) + int(rec.get("wrong", 0)),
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
        entry = _copy.deepcopy(rec)
        question, answer = entry.get("question"), entry.get("answer")
        if question is not None and answer is not None:
            key = Card(str(question), str(answer)).id
        incoming[key] = entry
    if mode == "overwrite":
        stats = incoming
        daily = _copy.deepcopy(backup.get("daily") or {})
    else:
        stats = _copy.deepcopy(current_stats or {})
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
            old = daily.get(day, {})
            daily[day] = {
                "reviewed": max(int(old.get("reviewed", 0)),
                                int(entry.get("reviewed", 0))),
                "correct": max(int(old.get("correct", 0)),
                               int(entry.get("correct", 0))),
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
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n")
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
    filled = int(width * done / total) if total else width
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
