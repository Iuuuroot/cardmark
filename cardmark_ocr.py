"""Offline image recognition used by CardMark's photo-to-card flow.

The module deliberately has no network code.  It uses the small Tesseract
``chi_tra``/``eng`` models when the ``tesseract`` executable is installed,
and keeps image preparation and card splitting independent of Tkinter so the
same behaviour can be tested and reused by a batch importer.

The public functions return plain dataclasses/dicts and accept a cancellation
event plus a progress callback.  A GUI can therefore keep its event loop
responsive and stop a long batch without leaving half-written cards.
"""

from __future__ import annotations

import base64
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event
from typing import Callable, Iterable, Optional, Sequence

try:
    from PIL import Image, ImageOps
except Exception:  # pragma: no cover - optional on small installs
    Image = ImageOps = None


Progress = Callable[[int, str], None]


@dataclass(frozen=True)
class OCRBox:
    text: str
    x: int
    y: int
    width: int
    height: int
    confidence: float
    block: int = 0
    line: int = 0

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height


@dataclass(frozen=True)
class VisualRegion:
    """A detected non-text region that may be used as an icon crop."""

    kind: str
    x: int
    y: int
    width: int
    height: int
    confidence: float

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height


@dataclass
class CardProposal:
    question: str
    answer: str
    confidence: float
    source_lines: tuple[str, ...] = ()
    icon_path: Optional[str] = None
    low_confidence: bool = False

    def as_dict(self) -> dict:
        return {
            "q": self.question,
            "a": self.answer,
            "confidence": round(float(self.confidence), 3),
            "low_confidence": bool(self.low_confidence),
            "source_lines": list(self.source_lines),
            "icon_path": self.icon_path,
        }


@dataclass
class OCRResult:
    source: str
    width: int
    height: int
    boxes: list[OCRBox] = field(default_factory=list)
    regions: list[VisualRegion] = field(default_factory=list)
    cards: list[CardProposal] = field(default_factory=list)
    engine: str = "tesseract"
    language: str = "chi_tra+eng"
    warnings: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(box.text for box in self.boxes if box.text)

    @property
    def confidence(self) -> float:
        values = [box.confidence for box in self.boxes if box.text]
        return sum(values) / len(values) if values else 0.0

    def as_dict(self) -> dict:
        return {
            "source": self.source,
            "width": self.width,
            "height": self.height,
            "engine": self.engine,
            "language": self.language,
            "confidence": round(self.confidence, 3),
            "boxes": [box.__dict__ for box in self.boxes],
            "regions": [region.__dict__ for region in self.regions],
            "cards": [card.as_dict() for card in self.cards],
            "warnings": list(self.warnings),
        }


class OCRCancelled(Exception):
    """Raised when the caller cancels recognition."""


def _cancelled(cancel: Optional[Event]) -> bool:
    return bool(cancel is not None and cancel.is_set())


def _report(progress: Optional[Progress], percent: int, message: str) -> None:
    if progress:
        progress(max(0, min(100, int(percent))), message)


TESSERACT_DOWNLOAD_URL = "https://github.com/UB-Mannheim/tesseract/wiki"


def _bundled_dirs() -> list[Path]:
    dirs = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        dirs.append(Path(meipass) / "tesseract")
    try:
        dirs.append(Path(sys.executable).resolve().parent / "tesseract")
    except Exception:
        pass
    dirs.append(Path(__file__).resolve().parent / "vendor" / "tesseract")
    return dirs


def available_engine() -> Optional[str]:
    """Bundled engine first (v3.10.643 EXE/Setup), then PATH."""

    override = os.environ.get("CARDMARK_TESSERACT")
    if override and Path(override).is_file():
        return override
    for folder in _bundled_dirs():
        for name in ("tesseract.exe", "tesseract"):
            candidate = folder / name
            if candidate.is_file():
                return str(candidate)
    return shutil.which("tesseract")


def tessdata_dir(executable: Optional[str] = None) -> Optional[str]:
    override = os.environ.get("CARDMARK_TESSDATA")
    if override and Path(override).is_dir():
        return override
    folders = list(_bundled_dirs())
    if executable:
        folders.append(Path(executable).resolve().parent)
    for folder in folders:
        for sub in (folder / "tessdata", folder):
            if (sub / "chi_tra.traineddata").is_file() or \
                    (sub / "eng.traineddata").is_file():
                return str(sub)
    return None


def available_languages(executable: Optional[str] = None) -> set[str]:
    executable = executable or available_engine()
    if not executable:
        return set()
    try:
        result = subprocess.run(
            [executable, "--list-langs"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    return {
        line.strip()
        for line in result.stdout.splitlines()
        if line.strip() and not line.lower().startswith("list of available")
    }


def choose_language(executable: Optional[str] = None) -> str:
    langs = available_languages(executable)
    if {"chi_tra", "eng"} <= langs:
        return "chi_tra+eng"
    if "chi_tra" in langs:
        return "chi_tra"
    if "eng" in langs:
        return "eng"
    return "eng"


def _image_size(path: Path) -> tuple[int, int]:
    if Image is None:
        return 0, 0
    try:
        with Image.open(path) as image:
            image = ImageOps.exif_transpose(image)
            return tuple(map(int, image.size))
    except Exception:
        return 0, 0


def preprocess_image(
    source: Path | str,
    destination: Optional[Path | str] = None,
    *,
    max_side: int = 2200,
    upscale: float = 1.6,
    cancel: Optional[Event] = None,
) -> tuple[Path, tuple[int, int]]:
    """Create a resized, contrast-enhanced local OCR image.

    No deskew and no OpenCV: EXIF orientation, resize and
    PIL autocontrast only, so the wording stays true.

    The output is a PNG beside a temporary file by default.  The caller owns
    the returned temporary path and should remove it when recognition ends.
    """

    source = Path(source)
    if _cancelled(cancel):
        raise OCRCancelled
    if Image is None:
        raise RuntimeError("Pillow is required for local image recognition")
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
    image = ImageOps.autocontrast(image)
    width, height = image.size
    if not width or not height:
        raise ValueError("image has no pixels")
    scale = min(1.0, max_side / max(width, height))
    scale = min(2.0, max(scale, upscale if min(width, height) < 900 else 1.0))
    if scale != 1.0:
        image = image.resize(
            (max(1, round(width * scale)), max(1, round(height * scale))),
            Image.Resampling.LANCZOS,
        )
    if destination is None:
        fd, name = tempfile.mkstemp(prefix="cardmark-ocr-", suffix=".png")
        os.close(fd)
        destination = Path(name)
    else:
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, "PNG", optimize=True)
    return destination, tuple(map(int, image.size))


def _parse_tsv(text: str) -> list[OCRBox]:
    boxes: list[OCRBox] = []
    lines = text.splitlines()
    if not lines:
        return boxes
    header = lines[0].split("\t")
    indexes = {name: header.index(name) for name in (
        "level", "block_num", "par_num", "line_num", "left", "top",
        "width", "height", "conf", "text"
    ) if name in header}
    for raw in lines[1:]:
        fields = raw.split("\t")
        if len(fields) <= max(indexes.values(), default=0):
            continue
        text_value = fields[indexes.get("text", -1)].strip()
        try:
            confidence = float(fields[indexes["conf"]])
            x = int(fields[indexes["left"]])
            y = int(fields[indexes["top"]])
            width = int(fields[indexes["width"]])
            height = int(fields[indexes["height"]])
            block = int(fields[indexes.get("block_num", -1)] or 0)
            line = int(fields[indexes.get("line_num", -1)] or 0)
        except (KeyError, TypeError, ValueError, IndexError):
            continue
        if not text_value or confidence < 0:
            continue
        boxes.append(OCRBox(text_value, x, y, width, height,
                            max(0.0, min(100.0, confidence)),
                            block, line))
    return boxes


def _boxes_to_lines(boxes: Sequence[OCRBox]) -> list[tuple[str, float, tuple[OCRBox, ...]]]:
    grouped: dict[tuple[int, int], list[OCRBox]] = {}
    for box in boxes:
        grouped.setdefault((box.block, box.line), []).append(box)
    result = []
    for key, line_boxes in grouped.items():
        ordered = tuple(sorted(line_boxes, key=lambda box: box.x))
        text = " ".join(box.text for box in ordered).strip()
        if text:
            result.append((text, sum(b.confidence for b in ordered) / len(ordered), ordered))
    result.sort(key=lambda row: (row[2][0].y, row[2][0].x))
    return result


def _normalize(value: str) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def split_text_cards(
    boxes: Sequence[OCRBox],
    *,
    typed_question: str = "",
    typed_answer: str = "",
    limit: int = 20,
    confidence_floor: float = 35.0,
) -> list[CardProposal]:
    """Turn OCR lines into editable Q/A proposals with confidence labels."""

    lines = _boxes_to_lines(boxes)
    rows: list[tuple[str, float, tuple[OCRBox, ...]]] = []
    seen: set[str] = set()
    for text, confidence, line_boxes in lines:
        clean = _normalize(re.sub(r"^\s*(?:[-*•·]|\d+[.)、])\s*", "", text))
        if clean and clean not in seen:
            seen.add(clean)
            rows.append((clean, confidence, line_boxes))

    def pair(q: str, a: str, confidence: float,
             source: Iterable[str]) -> Optional[CardProposal]:
        q, a = _normalize(q), _normalize(a)
        if not q or not a or q == a:
            return None
        return CardProposal(
            q, a, max(0.0, min(100.0, confidence)),
            tuple(source), low_confidence=confidence < confidence_floor)

    proposals: list[CardProposal] = []
    pending: Optional[tuple[str, float]] = None
    i = 0
    while i < len(rows) and len(proposals) < limit:
        line, confidence, _ = rows[i]
        qm = re.match(r"^(?:Q|問|題目)\s*[:：]\s*(.+)$", line, re.I)
        am = re.match(r"^(?:A|答|答案|意思)\s*[:：]\s*(.+)$", line, re.I)
        if qm:
            pending = (qm.group(1), confidence)
            i += 1
            continue
        if am and pending:
            proposal = pair(pending[0], am.group(1),
                            min(pending[1], confidence), (pending[0], line))
            if proposal:
                proposals.append(proposal)
            pending = None
            i += 1
            continue
        if pending:
            proposal = pair(pending[0], line,
                            min(pending[1], confidence), (pending[0], line))
            if proposal:
                proposals.append(proposal)
            pending = None
            i += 1
            continue

        match = re.match(r"^(.{1,80}?)\s*(?:[:：=]|—|–|\s-\s|\t)\s*(.+)$", line)
        if match and re.search(r"[^\W\d_]", match.group(1), re.UNICODE):
            proposal = pair(match.group(1), match.group(2), confidence, (line,))
            if proposal:
                proposals.append(proposal)
            i += 1
            continue
        match = re.match(r"^(.+?)\s*(?:means|意思是|是|為)\s*(.+)$", line, re.I)
        if match:
            proposal = pair(match.group(1), match.group(2), confidence, (line,))
            if proposal:
                proposals.append(proposal)
            i += 1
            continue
        if i + 1 < len(rows):
            next_line, next_conf, _ = rows[i + 1]
            short = len(line) <= 32 and len(line.split()) <= 4
            cjk = lambda value: any("\u3400" <= c <= "\u9fff" for c in value)
            if line.endswith(("?", "？")) or (
                short and (cjk(line) != cjk(next_line)
                           or len(next_line) > len(line) + 8)
            ):
                proposal = pair(line, next_line,
                                min(confidence, next_conf), (line, next_line))
                if proposal:
                    proposals.append(proposal)
                i += 2
                continue
        words = re.findall(r"[A-Za-z]{4,}", line)
        if words:
            word = max(words, key=len)
            proposal = pair(line.replace(word, "____", 1), word,
                            confidence, (line,))
        else:
            proposal = pair("____", line, confidence, (line,))
        if proposal:
            proposals.append(proposal)
        i += 1
    if pending and len(proposals) < limit:
        proposal = pair("____", pending[0], pending[1], (pending[0],))
        if proposal:
            proposals.append(proposal)
    if proposals and typed_question:
        first = proposals[0]
        proposals[0] = CardProposal(
            _normalize(typed_question) if first.question == "____"
            else _normalize(typed_question) + "\n" + first.question,
            first.answer, first.confidence, first.source_lines,
            first.icon_path, first.low_confidence)
    if proposals and typed_answer:
        first = proposals[0]
        proposals[0] = CardProposal(
            first.question, _normalize(typed_answer), first.confidence,
            first.source_lines, first.icon_path, first.low_confidence)
    return proposals[:limit]


def _detect_visual_regions(path: Path, boxes: Sequence[OCRBox]) -> list[VisualRegion]:
    """Find icon-like non-text regions with Pillow only.

    v3.10.646 wires this up for real (it returned [] in
    v643): downscale, threshold ink against the page,
    connected components on a coarse grid, then keep
    compact blobs that do not mostly overlap OCR text
    boxes.  No OpenCV, no network.  A blank or text-only
    page returns [] honestly instead of inventing icons.
    """
    if Image is None:
        return []
    try:
        with Image.open(path) as opened:
            image = ImageOps.exif_transpose(opened).convert("L")
    except Exception:
        return []
    width, height = image.size
    if width < 48 or height < 48:
        return []
    scale = min(1.0, 400 / width)
    small = image.resize(
        (max(1, round(width * scale)), max(1, round(height * scale))))
    pixels = list(small.getdata())
    mean = sum(pixels) / max(1, len(pixels))
    dark_page = mean < 128
    sw, sh = small.size
    cell = 4
    gw, gh = (sw + cell - 1) // cell, (sh + cell - 1) // cell
    ink = [[False] * gw for _ in range(gh)]
    for y in range(sh):
        row = y * sw
        for x in range(sw):
            value = pixels[row + x]
            if (value > 160) if dark_page else (value < 160):
                ink[y // cell][x // cell] = True
    seen = [[False] * gw for _ in range(gh)]
    regions = []
    for gy in range(gh):
        for gx in range(gw):
            if not ink[gy][gx] or seen[gy][gx]:
                continue
            stack = [(gx, gy)]; seen[gy][gx] = True
            cells = []
            while stack:
                cx, cy = stack.pop(); cells.append((cx, cy))
                for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < gw and 0 <= ny < gh and \
                            ink[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True; stack.append((nx, ny))
            xs = [c[0] for c in cells]; ys = [c[1] for c in cells]
            x0, x1 = min(xs) * cell, (max(xs) + 1) * cell
            y0, y1 = min(ys) * cell, (max(ys) + 1) * cell
            # Back to original coordinates, small padding.
            pad = 6
            rx = max(0, round(x0 / scale) - pad)
            ry = max(0, round(y0 / scale) - pad)
            rw = min(width - rx, round((x1 - x0) / scale) + 2 * pad)
            rh = min(height - ry, round((y1 - y0) / scale) + 2 * pad)
            fill = len(cells) / max(1, (max(xs)-min(xs)+1) * (max(ys)-min(ys)+1))
            if rw < 28 or rh < 28:
                continue
            if rw > width * 0.5 or rh > height * 0.5:
                continue
            if fill < 0.08:
                continue
            overlap = 0
            for box in boxes:
                ox = max(0, min(rx + rw, box.right) - max(rx, box.x))
                oy = max(0, min(ry + rh, box.bottom) - max(ry, box.y))
                overlap += ox * oy
            if overlap > 0.35 * rw * rh:
                continue  # mostly text, not an icon
            regions.append(VisualRegion(
                "icon", rx, ry, rw, rh, round(min(0.95, 0.5 + fill / 2), 3)))
    regions.sort(key=lambda r: (r.y, r.x))
    return regions[:12]


def crop_region(source: Path | str, region: VisualRegion,
                destination_dir: Path | str) -> Path:
    if Image is None:
        raise RuntimeError("Pillow is required for icon crops")
    source = Path(source)
    destination_dir = Path(destination_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha1(
        f"{source.resolve()}:{region.x}:{region.y}:{region.width}:{region.height}"
        .encode("utf-8")).hexdigest()[:12]
    target = destination_dir / f"icon-{digest}.png"
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
        left = max(0, region.x)
        top = max(0, region.y)
        right = min(image.width, region.right)
        bottom = min(image.height, region.bottom)
        crop = image.crop((left, top, right, bottom))
        crop.thumbnail((512, 512))
        crop.save(target, "PNG", optimize=True)
    return target


def recognize_image(
    source: Path | str,
    *,
    output_dir: Optional[Path | str] = None,
    language: Optional[str] = None,
    typed_question: str = "",
    typed_answer: str = "",
    progress: Optional[Progress] = None,
    cancel: Optional[Event] = None,
    timeout: float = 45.0,
) -> OCRResult:
    """Recognize one image without network access."""

    if _cancelled(cancel):
        raise OCRCancelled
    source = Path(source)
    executable = available_engine()
    if not executable:
        raise RuntimeError(
            "這台電腦沒有本機讀字引擎（Tesseract），所以本機做卡"
            "現在讀不了照片，也不會上傳。安裝官方 Tesseract 後"
            f"再試：{TESSERACT_DOWNLOAD_URL}")
    language = language or choose_language(executable)
    _report(progress, 2, "準備圖片")
    prepared, size = preprocess_image(source, cancel=cancel)
    try:
        if _cancelled(cancel):
            raise OCRCancelled
        _report(progress, 20, "本機 OCR 辨識中")
        command = [executable, str(prepared), "stdout",
                   "--psm", "6", "-l", language]
        data_dir = tessdata_dir(executable)
        if data_dir:
            command += ["--tessdata-dir", data_dir]
        command.append("tsv")
        proc = subprocess.Popen(
            command, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
            encoding="utf-8", errors="replace")
        deadline = time.monotonic() + timeout
        while proc.poll() is None:
            if _cancelled(cancel):
                proc.kill()
                proc.wait()
                raise OCRCancelled
            if time.monotonic() > deadline:
                proc.kill()
                proc.wait()
                raise TimeoutError("本機 OCR 逾時")
            time.sleep(0.05)
        stdout, stderr = proc.communicate()
        if _cancelled(cancel):
            raise OCRCancelled
        if proc.returncode != 0:
            raise RuntimeError(stderr.strip() or "本機 OCR 失敗")
        boxes = _parse_tsv(stdout)
        _report(progress, 70, "整理文字區塊")
        regions = _detect_visual_regions(prepared, boxes)
        cards = split_text_cards(
            boxes, typed_question=typed_question,
            typed_answer=typed_answer)
        if output_dir:
            for index, region in enumerate(regions):
                crop = crop_region(prepared, region, output_dir)
                if cards and index < len(cards):
                    cards[index].icon_path = str(crop)
        result = OCRResult(
            str(source), size[0], size[1], boxes, regions, cards,
            "tesseract", language,
            [] if boxes else ["照片中沒有辨識到文字"],
        )
        _report(progress, 100, "本機辨識完成")
        return result
    finally:
        try:
            prepared.unlink()
        except OSError:
            pass


def recognize_many(
    sources: Sequence[Path | str],
    *,
    output_dir: Optional[Path | str] = None,
    progress: Optional[Callable[[int, str, int, int], None]] = None,
    cancel: Optional[Event] = None,
) -> list[OCRResult]:
    """Recognize a batch, preserving completed results and honoring cancel."""

    results: list[OCRResult] = []
    total = len(sources)
    for index, source in enumerate(sources):
        if _cancelled(cancel):
            break

        def report(percent: int, message: str) -> None:
            if progress:
                overall = round((index + percent / 100) / max(total, 1) * 100)
                progress(overall, message, index + 1, total)

        results.append(recognize_image(
            source, output_dir=output_dir, progress=report, cancel=cancel))
    return results


def card_dicts(result: OCRResult, *, include_confidence_hint: bool = True) -> list[dict]:
    """Convert proposals to CardMark's normal editable card records."""

    cards = []
    for proposal in result.cards:
        hint = ""
        if include_confidence_hint:
            hint = f"本機 OCR 信心 {proposal.confidence:.0f}%"
            if proposal.low_confidence:
                hint += "；信心偏低，請預覽微調"
        cards.append({
            "q": proposal.question,
            "a": proposal.answer,
            "hint": hint,
            "tags": ["ocr-local"],
            "cloze": False,
            "confidence": proposal.confidence,
            "low_confidence": proposal.low_confidence,
            "icon_path": proposal.icon_path,
            "icon_data": _icon_data_uri(proposal.icon_path),
        })
    return cards


def _icon_data_uri(icon_path: Optional[str]) -> str:
    """Small PNG crop as a data URI for the card question
    side; empty when there is no crop.  Capped so a card
    never balloons local storage."""
    if not icon_path:
        return ""
    try:
        data = Path(icon_path).read_bytes()
    except OSError:
        return ""
    if not data or len(data) > 300_000:
        return ""
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


__all__ = [
    "CardProposal", "OCRBox", "OCRCancelled", "OCRResult", "Progress",
    "VisualRegion", "available_engine", "available_languages",
    "card_dicts", "choose_language", "crop_region", "preprocess_image",
    "recognize_image", "recognize_many", "split_text_cards",
    "tessdata_dir", "TESSERACT_DOWNLOAD_URL",
]
