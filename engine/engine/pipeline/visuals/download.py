"""Cached HTTP downloads shared by the visual providers."""

from __future__ import annotations

import hashlib
from pathlib import Path

import httpx

from ...config import get_settings

UA = {"User-Agent": "ReelForge/0.1 (+https://github.com/reelforge)"}


def cache_path(key: str, suffix: str) -> Path:
    d = get_settings().cache_dir / "media"
    d.mkdir(parents=True, exist_ok=True)
    return d / (hashlib.sha256(key.encode()).hexdigest()[:24] + suffix)


def download(url: str, suffix: str, *, key: str | None = None, timeout: float = 120,
             min_bytes: int = 1024) -> Path:
    path = cache_path(key or url, suffix)
    if path.exists() and path.stat().st_size >= min_bytes:
        return path
    tmp = path.with_suffix(path.suffix + ".part")
    with httpx.stream("GET", url, headers=UA, timeout=timeout, follow_redirects=True) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_bytes(1 << 16):
                f.write(chunk)
    if tmp.stat().st_size < min_bytes:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"Download too small from {url}")
    tmp.replace(path)
    return path
