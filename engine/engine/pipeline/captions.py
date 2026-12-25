"""Stage 3: word timings + animated captions (ASS subtitles burned in by ffmpeg).

Word timings come from, in order: the TTS engine (Edge gives exact timings),
faster-whisper if installed, or a duration-weighted estimate.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from .schema import Project, Word

log = logging.getLogger(__name__)


def estimate_words(text: str, duration: float, tail: float = 0.25) -> list[Word]:
    """Spread words over the audio, weighting by length and pausing at punctuation."""
    tokens = text.split()
    if not tokens:
        return []
    weights = [len(t) + 2 + (4 if re.search(r"[.!?;:,]$", t) else 0) for t in tokens]
    span = max(0.1, duration - tail - 0.05)
    total = sum(weights)
    words, t = [], 0.05
    for tok, w in zip(tokens, weights):
        d = span * w / total
        words.append(Word(text=tok, start=t, end=t + d * 0.92))
        t += d
    return words


_whisper = None


def whisper_words(audio: Path, language: str) -> list[Word] | None:
    global _whisper
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    try:
        if _whisper is None:
            _whisper = WhisperModel("base", device="cpu", compute_type="int8")
        segments, _ = _whisper.transcribe(str(audio), language=language, word_timestamps=True)
        return [Word(text=w.word.strip(), start=w.start, end=w.end)
                for seg in segments for w in (seg.words or []) if w.word.strip()]
    except Exception as e:  # noqa: BLE001
        log.warning("whisper alignment failed: %s", e)
        return None


# ---------------- caption rendering (Pillow, not libass) ----------------
#
# libass (the subtitle engine inside ffmpeg) draws Indic scripts (Telugu, Hindi, ...) with
# dotted-circle placeholders instead of the vowel signs. Pillow draws them correctly, so the
# captions are drawn as transparent images and laid over the video as a single track.

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from .. import ffmpeg, languages  # noqa: E402
from ..config import FONTS_DIR  # noqa: E402


def _ts(t: float) -> str:
    return f"{t:.3f}"


def _chunks(words: list[Word], max_words: int) -> list[list[Word]]:
    """Group words into short on-screen phrases, breaking at punctuation."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or re.search(r"[.!?;:,]$", w.text):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def _caption_events(project: Project, mode: str) -> list[tuple[float, float, list[Word], int]]:
    """(start, end, words to show, index of the highlighted word or -1) on the whole timeline."""
    events: list[tuple[float, float, list[Word], int]] = []
    offset = 0.0
    for scene in project.scenes:
        words = [Word(text=w.text, start=w.start + offset, end=w.end + offset) for w in scene.words]
        if mode == "word":
            groups = _chunks(words, 3)
            for gi, g in enumerate(groups):
                g_end = groups[gi + 1][0].start if gi + 1 < len(groups) else g[-1].end + 0.15
                for wi, w in enumerate(g):
                    end = g[wi + 1].start if wi + 1 < len(g) else g_end
                    events.append((w.start, end, g, wi))
        else:
            line: list[Word] = []
            for w in words:
                line.append(w)
                text = " ".join(x.text for x in line)
                if len(text) > 70 or re.search(r"[.!?]$", w.text):
                    events.append((line[0].start, line[-1].end + 0.2, line, -1))
                    line = []
            if line:
                events.append((line[0].start, line[-1].end + 0.2, line, -1))
        offset += scene.duration
    return events


def _fit_font(path: Path, text_fn, size: int, max_width: int) -> ImageFont.FreeTypeFont:
    """Shrink the font until the caption fits the frame width."""
    while size > 24:
        font = ImageFont.truetype(str(path), size)
        if text_fn(font) <= max_width:
            return font
        size = int(size * 0.92)
    return ImageFont.truetype(str(path), size)


def _draw_caption(words: list[Word], active: int, width: int, height: int, mode: str,
                  font_path: Path, out: Path) -> None:
    vertical = height > width
    if mode == "word":
        size = int(width * (0.095 if vertical else 0.06))
        y = int(height * (0.70 if vertical else 0.84))
    else:
        size = int(height * 0.045)
        y = int(height * 0.90)
    stroke = max(4, size // 11)
    texts = [w.text.upper() if mode == "word" else w.text for w in words]
    space = " "

    def total_width(font):
        return sum(font.getlength(t) for t in texts) + font.getlength(space) * (len(texts) - 1)

    font = _fit_font(font_path, total_width, size, int(width * 0.9))
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    x = (width - total_width(font)) / 2
    for i, t in enumerate(texts):
        fill = (255, 229, 0, 255) if i == active else (255, 255, 255, 255)
        draw.text((x, y), t, font=font, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        x += font.getlength(t) + font.getlength(space)
    img.save(out)


def render_caption_track(project: Project, width: int, height: int, mode: str, out: Path,
                         fps: int) -> Path:
    """Render all captions as a transparent video track (qtrle .mov) of the project's length."""
    work = out.parent / "captions"
    work.mkdir(parents=True, exist_ok=True)
    font_path = FONTS_DIR / languages.font_file(project.language)
    total = sum(s.duration for s in project.scenes)

    blank = work / "blank.png"
    Image.new("RGBA", (width, height), (0, 0, 0, 0)).save(blank)
    entries: list[tuple[Path, float]] = []
    cursor = 0.0
    for i, (start, end, words, active) in enumerate(_caption_events(project, mode)):
        start, end = max(0.0, start), min(total, max(end, start + 1 / fps))
        if start > cursor:
            entries.append((blank, start - cursor))
        png = work / f"cap_{i:04d}.png"
        _draw_caption(words, active, width, height, mode, font_path, png)
        entries.append((png, end - start))
        cursor = end
    if total > cursor:
        entries.append((blank, total - cursor))

    lst = work / "frames.txt"
    lines = []
    for path, dur in entries:
        lines.append(f"file '{path.as_posix()}'\nduration {dur:.4f}\n")
    lines.append(f"file '{entries[-1][0].as_posix()}'\n")  # concat demuxer needs the last file again
    lst.write_text("".join(lines))
    ffmpeg.run(["-f", "concat", "-safe", "0", "-i", str(lst), "-vf", f"fps={fps}",
                "-c:v", "qtrle", "-pix_fmt", "argb", str(out)])
    return out
