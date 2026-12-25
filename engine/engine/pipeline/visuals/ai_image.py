"""Free AI image generation with an automatic provider chain.

Providers (first configured one that works wins):
  pollinations_key  Pollinations with a free key (enter.pollinations.ai): fast, FLUX-class
  cloudflare        Cloudflare Workers AI free daily allowance (FLUX.1-schnell)
  huggingface       Hugging Face Inference free monthly credits (FLUX.1-schnell)
  pollinations      Pollinations, no account: limited to ~1 image / 45 s per network,
                    so requests are automatically spaced out
  horde             AI Horde, a free community GPU network (slow queue, no limits)

Every scene uses the same style suffix and seed so the video has one look.
"""

from __future__ import annotations

import base64
import logging
import threading
import time
import urllib.parse
from pathlib import Path

import httpx
from PIL import Image

from ...config import get_settings
from .download import UA, cache_path

log = logging.getLogger(__name__)

DEFAULT_CHAIN = "pollinations_key,cloudflare,huggingface,pollinations,horde"


class ImageError(RuntimeError):
    pass


def _full_prompt(prompt: str, style: dict, width: int, height: int) -> str:
    framing = "vertical composition, subject centered" if height > width else "wide composition"
    return f"{prompt}, {style['suffix']}, {framing}".replace("\n", " ").strip()


def _save(data: bytes, path: Path) -> Path:
    if len(data) < 5000:
        raise ImageError("image response too small")
    tmp = path.with_suffix(".part")
    tmp.write_bytes(data)
    with Image.open(tmp) as im:
        im.verify()
    tmp.replace(path)
    return path


# ---------------- providers ----------------

def _pollinations_key(prompt, neg, w, h, seed, s):
    key = s.key("pollinations_api_key")
    if not key:
        return None
    url = "https://gen.pollinations.ai/image/" + urllib.parse.quote(prompt[:1500])
    r = httpx.get(url, params={"width": w, "height": h, "seed": seed, "model": "flux",
                               "nologo": "true", "negative_prompt": neg},
                  headers={**UA, "Authorization": f"Bearer {key}"}, timeout=180, follow_redirects=True)
    r.raise_for_status()
    return r.content


def _cloudflare(prompt, neg, w, h, seed, s):
    acct, token = s.key("cloudflare_account_id"), s.key("cloudflare_api_token")
    if not (acct and token):
        return None
    r = httpx.post(f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/"
                   "@cf/black-forest-labs/flux-1-schnell",
                   headers={"Authorization": f"Bearer {token}"},
                   json={"prompt": prompt[:2000], "steps": 6, "seed": seed}, timeout=180)
    r.raise_for_status()
    return base64.b64decode(r.json()["result"]["image"])


def _huggingface(prompt, neg, w, h, seed, s):
    token = s.key("hf_token")
    if not token:
        return None
    r = httpx.post("https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell",
                   headers={"Authorization": f"Bearer {token}"},
                   json={"inputs": prompt, "parameters": {"width": w, "height": h, "seed": seed,
                                                          "num_inference_steps": 4}}, timeout=180)
    r.raise_for_status()
    return r.content


_anon_lock = threading.Lock()
_anon_next = 0.0  # earliest time the next anonymous request may be sent
ANON_INTERVAL = 46.0


def _pollinations_anon(prompt, neg, w, h, seed, s, on_wait=None):
    global _anon_next
    url = "https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt[:1500])
    with _anon_lock:  # one request at a time, spaced by the free limit
        for _ in range(4):
            wait = _anon_next - time.time()
            if wait > 0:
                if on_wait:
                    on_wait(f"Free image service limit: waiting {int(wait)}s (add a free key for faster renders)")
                time.sleep(wait)
            r = httpx.get(url, params={"width": w, "height": h, "seed": seed, "nologo": "true",
                                       "negative": neg}, headers=UA, timeout=180, follow_redirects=True)
            _anon_next = time.time() + ANON_INTERVAL
            if r.status_code in (402, 429, 500, 502, 503, 504):
                continue  # limit hit or temporary outage -> wait and retry
            r.raise_for_status()
            return r.content
    raise ImageError("anonymous Pollinations kept rate-limiting")


def _horde(prompt, neg, w, h, seed, s, timeout=420):
    key = s.key("horde_api_key") or "0000000000"  # anonymous key is allowed
    hdr = {"apikey": key, "Client-Agent": "ReelForge:0.1:github"}
    # Horde workers prefer <=1024 and multiples of 64
    hw, hh = max(64, (w * 768 // max(w, h)) // 64 * 64), max(64, (h * 768 // max(w, h)) // 64 * 64)
    r = httpx.post("https://aihorde.net/api/v2/generate/async", headers=hdr, timeout=60, json={
        "prompt": f"{prompt} ### {neg}" if neg else prompt,
        "params": {"width": hw, "height": hh, "steps": 25, "seed": str(seed), "n": 1},
        "nsfw": False, "censor_nsfw": True, "r2": True, "models": ["AlbedoBase XL (SDXL)", "stable_diffusion"],
    })
    r.raise_for_status()
    jid = r.json()["id"]
    end = time.time() + timeout
    while time.time() < end:
        time.sleep(6)
        chk = httpx.get(f"https://aihorde.net/api/v2/generate/check/{jid}", headers=hdr, timeout=30).json()
        if chk.get("done"):
            st = httpx.get(f"https://aihorde.net/api/v2/generate/status/{jid}", headers=hdr, timeout=30).json()
            gen = st["generations"][0]["img"]
            return httpx.get(gen, timeout=120).content if gen.startswith("http") else base64.b64decode(gen)
        if chk.get("faulted") or not chk.get("is_possible", True):
            break
    httpx.delete(f"https://aihorde.net/api/v2/generate/status/{jid}", headers=hdr, timeout=30)
    raise ImageError("AI Horde timed out")


PROVIDERS = {
    "pollinations_key": _pollinations_key,
    "cloudflare": _cloudflare,
    "huggingface": _huggingface,
    "pollinations": _pollinations_anon,
    "horde": _horde,
}


def configured_providers() -> list[str]:
    s = get_settings()
    chain = [c.strip() for c in (s.image_chain or DEFAULT_CHAIN).split(",") if c.strip()]
    ok = []
    for name in chain:
        if name == "pollinations_key" and not s.key("pollinations_api_key"):
            continue
        if name == "cloudflare" and not (s.key("cloudflare_account_id") and s.key("cloudflare_api_token")):
            continue
        if name == "huggingface" and not s.key("hf_token"):
            continue
        ok.append(name)
    return ok


def is_slow() -> bool:
    """True when only rate-limited/queued free providers are available."""
    return all(p in ("pollinations", "horde") for p in configured_providers())


def generate(prompt: str, style: dict, width: int, height: int, seed: int, on_wait=None) -> Path:
    s = get_settings()
    full = _full_prompt(prompt, style, width, height)
    neg = style.get("negative", "")
    scale = min(1.0, 1024 / max(width, height))  # generate ~1K; the motion renderer upscales smoothly
    gw, gh = int(width * scale) // 16 * 16, int(height * scale) // 16 * 16
    out = cache_path(f"img-{full}-{gw}x{gh}-{seed}", ".jpg")
    if out.exists():
        return out

    errors = []
    for name in configured_providers():
        try:
            fn = PROVIDERS[name]
            data = fn(full, neg, gw, gh, seed, s, on_wait) if name == "pollinations" else fn(full, neg, gw, gh, seed, s)
            if data:
                log.info("image via %s", name)
                return _save(data, out)
        except Exception as e:  # noqa: BLE001 - try the next provider
            log.warning("image provider %s failed: %s", name, e)
            errors.append(f"{name}: {str(e)[:150]}")
    raise ImageError("All image providers failed: " + " | ".join(errors))


def placeholder(width: int, height: int, out: Path) -> Path:
    """Last-resort gradient card so a render never fails because one image did."""
    import numpy as np

    y = np.linspace(0, 1, height)[:, None, None]
    top, bottom = np.array([40, 20, 90]), np.array([10, 120, 160])
    img = (top * (1 - y) + bottom * y).repeat(width, axis=1).astype("uint8")
    Image.fromarray(img).save(out)
    return out
