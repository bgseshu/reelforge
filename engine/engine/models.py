"""Download the free local models (one time)."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

import httpx

from .config import get_settings
from .pipeline.tts import KOKORO_FILES
from .pipeline.visuals.motion import DEPTH_FILE, DEPTH_URL


def catalog() -> list[dict]:
    m = get_settings().models_dir
    items = [{"id": "depth", "label": "3D depth model (Depth-Anything-V2-Small)", "size_mb": 99,
              "files": {DEPTH_FILE: DEPTH_URL}, "dir": m, "required": True}]
    items.append({"id": "kokoro", "label": "Offline voice (Kokoro-82M)", "size_mb": 115,
                  "files": KOKORO_FILES, "dir": m / "kokoro", "required": False})
    for it in items:
        it["installed"] = all((it["dir"] / f).exists() for f in it["files"])
    return items


def download_file(url: str, dest: Path, on_progress: Callable[[int, int], None] | None = None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with httpx.stream("GET", url, follow_redirects=True, timeout=300) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_bytes(1 << 20):
                f.write(chunk)
                done += len(chunk)
                if on_progress:
                    on_progress(done, total)
    tmp.replace(dest)


def download(ids: list[str] | None = None, on_progress=None) -> None:
    for it in catalog():
        if ids and it["id"] not in ids:
            continue
        for name, url in it["files"].items():
            dest = it["dir"] / name
            if dest.exists():
                continue
            download_file(url, dest, (lambda d, t, n=name: on_progress(n, d, t)) if on_progress else None)
