"""Stage 2: voiceover.

Engines (all free):
- kokoro: Kokoro-82M via ONNX, offline, very natural (needs `engine models download`).
- edge:   Microsoft Edge online voices, no key, 300+ voices / 70+ languages,
          and it returns exact word timings for captions.
"auto" uses Kokoro for English when its model files exist, otherwise Edge, and
falls back to the other engine if the first one fails.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .. import ffmpeg
from ..config import get_settings
from .schema import Word

log = logging.getLogger(__name__)

TAIL_PAUSE = 0.25  # seconds of silence after each scene so cuts breathe
SAMPLE_RATE = 24000

KOKORO_FILES = {
    "kokoro-v1.0.int8.onnx":
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx",
    "voices-v1.0.bin":
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}

# A few good default Edge voices per language (users can pick any Edge voice).
EDGE_DEFAULT_VOICES = {
    "en": "en-US-AndrewMultilingualNeural", "es": "es-MX-JorgeNeural", "hi": "hi-IN-MadhurNeural",
    "fr": "fr-FR-HenriNeural", "de": "de-DE-ConradNeural", "pt": "pt-BR-AntonioNeural",
    "it": "it-IT-DiegoNeural", "ja": "ja-JP-KeitaNeural", "zh": "zh-CN-YunxiNeural",
    "ar": "ar-SA-HamedNeural",
}


@dataclass
class SpeechResult:
    path: Path
    duration: float
    words: list[Word] | None  # exact timings when the engine provides them


def kokoro_available() -> bool:
    d = get_settings().models_dir / "kokoro"
    try:
        import kokoro_onnx  # noqa: F401
    except ImportError:
        return False
    return all((d / f).exists() for f in KOKORO_FILES)


def synthesize(text: str, out_wav: Path, *, language: str = "en", voice: str | None = None,
               engine: str | None = None, speed: float = 1.0) -> SpeechResult:
    s = get_settings()
    engine = engine or s.tts_engine
    if engine == "auto":
        order = ["kokoro", "edge"] if (language == "en" and kokoro_available()) else ["edge", "kokoro"]
    else:
        order = [engine] + [e for e in ("edge", "kokoro") if e != engine]

    errors = []
    for eng in order:
        if eng == "kokoro" and not kokoro_available():
            errors.append("kokoro: model not downloaded")
            continue
        try:
            if eng == "edge":
                edge_voice = voice if voice and "Neural" in voice else EDGE_DEFAULT_VOICES.get(language, s.voice)
                return _retry(lambda: _edge(text, out_wav, edge_voice, speed))
            return _kokoro(text, out_wav, voice if voice and "Neural" not in voice else s.kokoro_voice,
                           language, speed)
        except Exception as e:  # noqa: BLE001 - try the next engine
            log.warning("TTS engine %s failed: %s", eng, e)
            errors.append(f"{eng}: {e}")
    raise RuntimeError("Voiceover failed. " + " | ".join(errors))


def _retry(fn, attempts: int = 3):
    """The free Edge service sometimes drops connections under load: back off and retry."""
    for i in range(attempts):
        try:
            return fn()
        except Exception:
            if i == attempts - 1:
                raise
            time.sleep(2 + 3 * i)


def _finalize(src: Path, out_wav: Path) -> float:
    """Convert to mono 24 kHz WAV with a short tail pause; return duration."""
    ffmpeg.run(["-i", str(src), "-af", f"apad=pad_dur={TAIL_PAUSE}", "-ac", "1",
                "-ar", str(SAMPLE_RATE), str(out_wav)])
    return ffmpeg.probe_duration(out_wav)


def _edge(text: str, out_wav: Path, voice: str, speed: float) -> SpeechResult:
    import edge_tts

    rate = f"{round((speed - 1) * 100):+d}%"
    mp3 = out_wav.with_suffix(".edge.mp3")
    words: list[Word] = []

    async def go():
        comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
        with open(mp3, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    start = chunk["offset"] / 1e7
                    words.append(Word(text=chunk["text"], start=start,
                                      end=start + chunk["duration"] / 1e7))

    asyncio.run(go())
    if mp3.stat().st_size == 0:
        raise RuntimeError("Edge TTS returned no audio")
    duration = _finalize(mp3, out_wav)
    mp3.unlink(missing_ok=True)
    return SpeechResult(out_wav, duration, words or None)


_kokoro_model = None
_kokoro_lock = threading.Lock()


def _kokoro(text: str, out_wav: Path, voice: str, language: str, speed: float) -> SpeechResult:
    global _kokoro_model
    import soundfile as sf
    from kokoro_onnx import Kokoro

    with _kokoro_lock:
        if _kokoro_model is None:
            d = get_settings().models_dir / "kokoro"
            _kokoro_model = Kokoro(str(d / "kokoro-v1.0.int8.onnx"), str(d / "voices-v1.0.bin"))
    lang = {"en": "en-us", "es": "es", "fr": "fr-fr", "hi": "hi", "it": "it",
            "pt": "pt-br", "ja": "ja", "zh": "cmn"}.get(language, "en-us")
    samples, sr = _kokoro_model.create(text, voice=voice, speed=speed, lang=lang)
    raw = out_wav.with_suffix(".kokoro.wav")
    sf.write(raw, samples, sr)
    duration = _finalize(raw, out_wav)
    raw.unlink(missing_ok=True)
    return SpeechResult(out_wav, duration, None)
