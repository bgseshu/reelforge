"""Stage 6: assemble the final video with ffmpeg.

- Scene clips joined with crossfades (hard cuts for very long videos: faster).
- Voiceover + background music; music is automatically ducked under the voice.
- Captions burned in from an ASS file; loudness normalised to -14 LUFS
  (YouTube/TikTok/Instagram target).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from .. import ffmpeg
from ..config import FONTS_DIR
from .schema import Project

TRANSITION = 0.35  # seconds of crossfade between scenes
MAX_XFADE_SCENES = 24  # above this, use hard cuts (keeps the ffmpeg graph small)
TRANSITIONS = ["fade", "smoothleft", "smoothright", "circleopen", "fadeblack", "slideup", "dissolve"]


def concat_voice(project: Project, out: Path) -> Path:
    parts, sr = [], None
    for s in project.scenes:
        data, sr_i = sf.read(s.audio_path, dtype="float32")
        sr = sr or sr_i
        parts.append(data if data.ndim == 1 else data.mean(axis=1))
    sf.write(out, np.concatenate(parts), sr)
    return out


def clip_length(project: Project, i: int, use_xfade: bool) -> float:
    """Each clip runs a little longer than its scene so the crossfade overlaps it."""
    last = i == len(project.scenes) - 1
    return project.scenes[i].duration + (0 if last or not use_xfade else TRANSITION)


def uses_xfade(project: Project) -> bool:
    return 1 < len(project.scenes) <= MAX_XFADE_SCENES


def assemble(project: Project, clips: list[Path], voice: Path, music: Path | None,
             captions: Path | None, out: Path, width: int, height: int, fps: int,
             music_volume: float = 0.22) -> Path:
    total = sum(s.duration for s in project.scenes)
    work = out.parent
    args: list[str] = []
    filters: list[str] = []
    use_xfade = uses_xfade(project)

    if use_xfade:
        for c in clips:
            args += ["-i", str(c)]
        prev, offset = "[0:v]", 0.0
        for i in range(1, len(clips)):
            offset += project.scenes[i - 1].duration
            kind = TRANSITIONS[i % len(TRANSITIONS)]
            label = f"[x{i}]"
            filters.append(f"{prev}[{i}:v]xfade=transition={kind}:duration={TRANSITION}:"
                           f"offset={offset:.3f}{label}")
            prev = label
        vlabel = prev
        n_video_inputs = len(clips)
    else:
        lst = work / "clips.txt"
        lst.write_text("".join(f"file '{Path(c).as_posix()}'\n" for c in clips))
        args += ["-f", "concat", "-safe", "0", "-i", str(lst)]
        vlabel = "[0:v]"
        n_video_inputs = 1

    filters.append(f"{vlabel}format=yuv420p[base]")
    vout = "[base]"
    idx = n_video_inputs
    if captions:
        args += ["-i", str(captions)]
        filters.append(f"[base][{idx}:v]overlay=0:0:format=auto[vout]")
        vout = "[vout]"
        idx += 1
    else:
        filters.append("[base]null[vout]")

    args += ["-i", str(voice)]
    if music:
        args += ["-stream_loop", "-1", "-i", str(music)]
        filters.append(f"[{idx}:a]aformat=channel_layouts=stereo,asplit=2[voice][sc]")
        filters.append(f"[{idx + 1}:a]aformat=channel_layouts=stereo,atrim=0:{total:.3f},"
                       f"volume={music_volume},afade=t=out:st={max(0, total - 2):.3f}:d=2[bgm]")
        filters.append("[bgm][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[ducked]")
        filters.append("[voice][ducked]amix=inputs=2:duration=first:normalize=0,"
                       "loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    else:
        filters.append(f"[{idx}:a]aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11[aout]")

    args += [
        "-filter_complex", ";".join(filters),
        "-map", vout, "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-r", str(fps),
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-t", f"{total:.3f}", "-movflags", "+faststart", str(out),
    ]
    ffmpeg.run(args)
    return out
