"""Locate and run ffmpeg.

Order: $REELFORGE_FFMPEG -> ffmpeg on PATH -> the static binary shipped with the
`imageio-ffmpeg` package (so end users never have to install ffmpeg themselves).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path


class FFmpegError(RuntimeError):
    pass


@lru_cache
def ffmpeg_exe() -> str:
    env = os.environ.get("REELFORGE_FFMPEG")
    if env and Path(env).exists():
        return env
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def run(args: list[str], *, input_bytes: bytes | None = None) -> str:
    """Run ffmpeg with the given args; raise FFmpegError with the stderr tail on failure."""
    cmd = [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", *args]
    proc = subprocess.run(cmd, input=input_bytes, capture_output=True)
    if proc.returncode != 0:
        tail = proc.stderr.decode(errors="replace")[-2000:]
        raise FFmpegError(f"ffmpeg failed ({proc.returncode}): {tail}")
    return proc.stderr.decode(errors="replace")


def open_writer(out: Path, width: int, height: int, fps: int) -> subprocess.Popen:
    """Start an ffmpeg process that encodes raw RGB24 frames written to its stdin."""
    cmd = [
        ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out),
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)


_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")


def probe_duration(path: Path) -> float:
    """Media duration in seconds (parses `ffmpeg -i`, so no ffprobe is needed)."""
    proc = subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-i", str(path)], capture_output=True, text=True
    )
    m = _DURATION_RE.search(proc.stderr)
    if not m:
        raise FFmpegError(f"Could not read duration of {path}")
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)


def has_video_stream(path: Path) -> bool:
    proc = subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-i", str(path)], capture_output=True, text=True
    )
    return "Video:" in proc.stderr


def escape_filter_path(p: Path) -> str:
    """Escape a path for use inside an ffmpeg filter argument (e.g. subtitles=...)."""
    s = str(p).replace("\\", "/")
    return s.replace(":", r"\:").replace("'", r"\'").replace(",", r"\,")
