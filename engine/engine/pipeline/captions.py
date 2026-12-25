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


# ---------------- ASS generation ----------------

def _ts(t: float) -> str:
    t = max(0.0, t)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def _esc(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


def _chunks(words: list[Word], max_words: int) -> list[list[Word]]:
    out, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or re.search(r"[.!?;:,]$", w.text):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def build_ass(project: Project, width: int, height: int, mode: str, font: str = "Anton") -> str:
    """mode='word': big centred 1-3 word groups with the spoken word highlighted (Shorts/TikTok).
    mode='line': classic two-line subtitles at the bottom (long-form)."""
    vertical = height > width
    if mode == "word":
        size = int(width * (0.095 if vertical else 0.06))
        margin_v = int(height * (0.30 if vertical else 0.12))
        style = (f"Style: Default,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,"
                 f"0,0,0,0,100,100,1,0,1,{max(4, size // 11)},3,2,60,60,{margin_v},1")
    else:
        size = int(height * 0.045)
        style = (f"Style: Default,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,"
                 f"0,0,0,0,100,100,0,0,1,3,1,2,120,120,{int(height * 0.06)},1")

    header = (
        "[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\nScaledBorderAndShadow: yes\n"
        f"PlayResX: {width}\nPlayResY: {height}\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
        "Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"{style}\n\n[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    events: list[str] = []
    offset = 0.0
    for scene in project.scenes:
        words = [Word(text=w.text, start=w.start + offset, end=w.end + offset) for w in scene.words]
        if mode == "word":
            groups = _chunks(words, 3)
            for gi, g in enumerate(groups):
                g_end = groups[gi + 1][0].start if gi + 1 < len(groups) else g[-1].end + 0.15
                for wi, w in enumerate(g):
                    start = w.start if wi else min(w.start, g[0].start)
                    end = g[wi + 1].start if wi + 1 < len(g) else g_end
                    parts = []
                    for j, other in enumerate(g):
                        t = _esc(other.text.upper())
                        if j == wi:  # active word: yellow + pop
                            parts.append(r"{\c&H00E5FF&\fscx112\fscy112}" + t + r"{\c&HFFFFFF&\fscx100\fscy100}")
                        else:
                            parts.append(t)
                    events.append(f"Dialogue: 0,{_ts(start)},{_ts(end)},Default,,0,0,0,,{' '.join(parts)}")
        else:
            line: list[Word] = []
            for w in words:
                line.append(w)
                text = " ".join(x.text for x in line)
                if len(text) > 70 or re.search(r"[.!?]$", w.text):
                    events.append(f"Dialogue: 0,{_ts(line[0].start)},{_ts(line[-1].end + 0.2)},"
                                  f"Default,,0,0,0,,{_esc(text)}")
                    line = []
            if line:
                events.append(f"Dialogue: 0,{_ts(line[0].start)},{_ts(line[-1].end + 0.2)},"
                              f"Default,,0,0,0,,{_esc(' '.join(x.text for x in line))}")
        offset += scene.duration
    return header + "\n".join(events) + "\n"
