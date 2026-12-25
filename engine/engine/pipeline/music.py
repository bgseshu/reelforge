"""Stage 5: background music.

1. Library: royalty-free tracks in the bundled `assets/music` folder or the user's
   music folder (<data dir>/music). Name files with a mood word, e.g.
   `calm_morning.mp3`, `epic-rise.mp3`, or put them in a mood sub-folder (`epic/x.mp3`).
2. Fallback: an original ambient bed synthesised on the fly (no copyright, offline).
"""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import soundfile as sf

from ..config import BUNDLED_MUSIC_DIR, get_settings

AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".flac"}
SR = 44100

# mood -> (bpm, chord roots in semitones from A3, minor?, pulse?)
MOODS = {
    "upbeat":     (112, [0, 7, 9, 5], False, True),
    "playful":    (118, [0, 5, 7, 5], False, True),
    "inspiring":  (90,  [0, 7, 9, 5], False, True),
    "epic":       (80,  [0, 8, 3, 10], True, True),
    "calm":       (70,  [0, 5, 9, 7], False, False),
    "emotional":  (68,  [0, 8, 3, 10], True, False),
    "mysterious": (64,  [0, 1, 8, 7], True, False),
    "dark":       (60,  [0, 1, 5, 3], True, True),
}


def find_track(mood: str) -> Path | None:
    candidates: list[Path] = []
    for root in (get_settings().user_music_dir, BUNDLED_MUSIC_DIR):
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if p.suffix.lower() in AUDIO_EXT and mood.lower() in str(p.relative_to(root)).lower():
                candidates.append(p)
    return random.choice(candidates) if candidates else None


def get_music(mood: str, duration: float, out_dir: Path) -> Path:
    track = find_track(mood)
    if track:
        return track
    out = out_dir / f"music_{mood}.wav"
    synthesize_bed(mood, duration + 2, out)
    return out


def synthesize_bed(mood: str, duration: float, out: Path, seed: int | None = None) -> Path:
    """Generate a soft chord-pad bed (+ gentle pulse for energetic moods).

    One chord cycle is synthesised, wrapped so it loops seamlessly, tiled to the
    needed length, then low-passed and faded by ffmpeg (fast even for long videos)."""
    from .. import ffmpeg

    rng = np.random.default_rng(seed)
    bpm, roots, minor, pulse = MOODS.get(mood, MOODS["calm"])
    beat = 60 / bpm
    bar = beat * 4
    third = 3 if minor else 4
    cycle_n = int(len(roots) * bar * SR)
    release = int(0.6 * SR)
    buf = np.zeros(cycle_n + release, np.float32)

    for b, root in enumerate(roots):
        start, end = int(b * bar * SR), int((b + 1) * bar * SR) + release
        seg_t = np.arange(end - start) / SR
        length = (end - start) / SR
        env = np.minimum(1, seg_t / 0.8) * np.clip(length - seg_t, 0, 0.6) / 0.6
        chord = np.zeros(end - start, np.float32)
        for interval, amp in ((0, 1.0), (third, 0.7), (7, 0.7), (12, 0.3), (-12, 0.5)):
            f = 220.0 * 2 ** ((root + interval) / 12)
            for detune in (-0.1, 0.1):  # chorus-like width
                ff = f * 2 ** (detune / 12)
                chord += amp * (np.sin(2 * np.pi * ff * seg_t) + 0.4 * np.sin(4 * np.pi * ff * seg_t)).astype(np.float32)
        buf[start:end] += chord * env.astype(np.float32) * 0.05

    if pulse:
        for k in range(int(round(len(roots) * 4))):
            s0 = int(k * beat * SR)
            L = int(0.25 * SR)
            kt = np.arange(L) / SR
            kick = np.sin(2 * np.pi * (50 + 60 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 9)
            buf[s0:s0 + L] += 0.3 * kick.astype(np.float32)
            hs = s0 + int(beat * SR / 2)
            hat = rng.standard_normal(2000).astype(np.float32) * np.exp(-np.arange(2000) / 300)
            buf[hs:hs + 2000] += 0.03 * np.diff(hat, prepend=0)

    cycle = buf[:cycle_n].copy()
    cycle[:release] += buf[cycle_n:]  # wrap the release tail -> seamless loop
    n = int(duration * SR)
    mix = np.tile(cycle, n // cycle_n + 1)[:n]
    mix /= max(1e-6, np.abs(mix).max()) / 0.8
    stereo = np.stack([mix, np.roll(mix, int(0.012 * SR))], axis=1)  # tiny Haas widening
    raw = out.with_suffix(".raw.wav")
    sf.write(raw, stereo, SR)
    fade = min(2.0, duration / 4)
    ffmpeg.run(["-i", str(raw), "-af",
                f"lowpass=f={1600 if pulse else 1000},afade=t=in:d={fade:.2f},"
                f"afade=t=out:st={max(0, duration - fade):.2f}:d={fade:.2f}", str(out)])
    raw.unlink(missing_ok=True)
    return out
