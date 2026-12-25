"""Free stock footage: Pexels and Pixabay (free API keys, commercial use allowed)."""

from __future__ import annotations

import logging
from pathlib import Path

import httpx

from ...config import get_settings
from .download import UA, download

log = logging.getLogger(__name__)


def available() -> bool:
    s = get_settings()
    return bool(s.key("pexels_api_key") or s.key("pixabay_api_key"))


def find(query: str, width: int, height: int, min_seconds: float, used: set[str]) -> tuple[Path, bool] | None:
    """Return (file, is_video) for the best matching clip/photo, or None."""
    s = get_settings()
    for fn in (_pexels_video, _pixabay_video, _pexels_photo):
        try:
            res = fn(query, width, height, min_seconds, used, s)
            if res:
                return res
        except Exception as e:  # noqa: BLE001 - try next provider
            log.warning("stock provider %s failed for %r: %s", fn.__name__, query, e)
    return None


def _orientation(w: int, h: int) -> str:
    return "portrait" if h > w else ("landscape" if w > h else "square")


def _pexels_video(q, w, h, min_s, used, s):
    key = s.key("pexels_api_key")
    if not key:
        return None
    r = httpx.get("https://api.pexels.com/videos/search", headers={**UA, "Authorization": key},
                  params={"query": q, "orientation": _orientation(w, h), "per_page": 15,
                          "size": "medium"}, timeout=30)
    r.raise_for_status()
    for v in r.json().get("videos", []):
        if str(v["id"]) in used or v.get("duration", 0) < min(min_s, 4):
            continue
        files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("width")]
        # smallest file that still covers the output resolution (fast download, sharp result)
        good = sorted([f for f in files if min(f["width"], f["height"]) >= min(w, h) * 0.95],
                      key=lambda f: f["width"] * f["height"]) or sorted(
                          files, key=lambda f: -f["width"] * f["height"])
        if good:
            used.add(str(v["id"]))
            return download(good[0]["link"], ".mp4", key=f"pexels-v-{v['id']}-{good[0]['id']}"), True
    return None


def _pixabay_video(q, w, h, min_s, used, s):
    key = s.key("pixabay_api_key")
    if not key:
        return None
    r = httpx.get("https://pixabay.com/api/videos/", params={"key": key, "q": q[:100],
                  "per_page": 20, "safesearch": "true"}, timeout=30)
    r.raise_for_status()
    for v in r.json().get("hits", []):
        vid = f"pb{v['id']}"
        if vid in used or v.get("duration", 0) < min(min_s, 4):
            continue
        vids = v.get("videos", {})
        for size in ("large", "medium", "small"):
            f = vids.get(size)
            if f and f.get("url"):
                used.add(vid)
                return download(f["url"], ".mp4", key=f"pixabay-v-{v['id']}-{size}"), True
    return None


def _pexels_photo(q, w, h, min_s, used, s):
    key = s.key("pexels_api_key")
    if not key:
        return None
    r = httpx.get("https://api.pexels.com/v1/search", headers={**UA, "Authorization": key},
                  params={"query": q, "orientation": _orientation(w, h), "per_page": 15}, timeout=30)
    r.raise_for_status()
    for p in r.json().get("photos", []):
        pid = f"pp{p['id']}"
        if pid not in used:
            used.add(pid)
            return download(p["src"]["large2x"], ".jpg", key=f"pexels-p-{p['id']}"), False
    return None
