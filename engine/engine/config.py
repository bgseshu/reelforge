"""Engine settings.

Values come from (highest priority first): environment variables, a `.env` file
in the working directory, then the defaults below. Every API key is optional:
with no keys at all the engine still works using keyless free services
(Pollinations for text + images, Edge-TTS for voice).
"""

from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PACKAGE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = PACKAGE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
BUNDLED_MUSIC_DIR = ASSETS_DIR / "music"


def _default_data_dir() -> Path:
    """Per-user app data folder (where models, cache and videos are stored)."""
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "ReelForge"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="REELFORGE_", env_file=".env", extra="ignore"
    )

    data_dir: Path = _default_data_dir()

    # ---- LLM ----
    # Ordered fallback chain of "provider:model" (or "provider" for its default model).
    # The first one that is configured and answers wins.
    llm_chain: str = "gemini,groq,openrouter,cerebras,ollama,pollinations"
    llm_temperature: float = 0.8

    # ---- Provider keys (all optional; read without the REELFORGE_ prefix too) ----
    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    openrouter_api_key: str | None = None
    cerebras_api_key: str | None = None
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    ollama_base_url: str = "http://localhost:11434/v1"

    pexels_api_key: str | None = None
    pixabay_api_key: str | None = None

    # ---- AI image providers (all optional; see visuals/ai_image.py) ----
    image_chain: str | None = None
    pollinations_api_key: str | None = None
    cloudflare_account_id: str | None = None
    cloudflare_api_token: str | None = None
    hf_token: str | None = None
    horde_api_key: str | None = None

    # ---- Research / fact-checking ----
    factcheck_mode: str = "auto"  # auto | off | quick | thorough | strict
    searxng_url: str | None = None  # e.g. http://localhost:8888 (self-hosted, free)
    brave_api_key: str | None = None

    # ---- Media defaults ----
    tts_engine: str = "auto"  # auto | kokoro | edge
    voice: str = "en-US-AndrewMultilingualNeural"  # Edge voice; Kokoro uses kokoro_voice
    kokoro_voice: str = "af_heart"
    visual_source: str = "auto"  # auto | stock | ai
    fps: int = 30

    # ---- Server ----
    api_token: str | None = None  # required for the cloud server, optional locally
    cors_origins: str = "*"

    @property
    def models_dir(self) -> Path:
        return self.data_dir / "models"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def projects_dir(self) -> Path:
        return self.data_dir / "projects"

    @property
    def user_music_dir(self) -> Path:
        return self.data_dir / "music"

    def key(self, name: str) -> str | None:
        """Look up a key from settings, falling back to the conventional env var name
        (e.g. GEMINI_API_KEY) so keys people already have exported just work."""
        val = getattr(self, name, None)
        return val or os.environ.get(name.upper()) or None


# Settings the app's Settings screen may change (saved to <data dir>/settings.json).
EDITABLE = {
    "llm_chain", "llm_temperature", "gemini_api_key", "groq_api_key", "openrouter_api_key",
    "cerebras_api_key", "anthropic_api_key", "openai_api_key", "ollama_base_url",
    "pexels_api_key", "pixabay_api_key", "image_chain", "pollinations_api_key",
    "cloudflare_account_id", "cloudflare_api_token", "hf_token", "horde_api_key",
    "tts_engine", "voice", "kokoro_voice", "visual_source",
    "factcheck_mode", "searxng_url", "brave_api_key",
}
SECRET_SUFFIXES = ("_key", "_token")


def _settings_file(data_dir: Path) -> Path:
    return data_dir / "settings.json"


def save_user_settings(changes: dict) -> Settings:
    """Persist edits from the Settings screen (file is readable by the user only)."""
    import json

    s = get_settings()
    f = _settings_file(s.data_dir)
    current = json.loads(f.read_text()) if f.exists() else {}
    for k, v in changes.items():
        if k not in EDITABLE:
            raise ValueError(f"Setting '{k}' cannot be changed")
        if v in ("", None):
            current.pop(k, None)
        else:
            current[k] = v
    f.write_text(json.dumps(current, indent=2))
    try:
        f.chmod(0o600)
    except OSError:
        pass
    get_settings.cache_clear()
    return get_settings()


def public_settings(s: Settings) -> dict:
    """Settings for the UI with secrets masked (never send keys back out)."""
    out = {}
    for k in sorted(EDITABLE):
        v = getattr(s, k)
        if k.endswith(SECRET_SUFFIXES) and k != "ollama_base_url":
            out[k] = {"set": bool(s.key(k)), "hint": (v[-4:] if v else None)}
        else:
            out[k] = v
    return out


@lru_cache
def get_settings() -> Settings:
    import json

    s = Settings()
    f = _settings_file(s.data_dir)
    if f.exists():
        try:
            overrides = {k: v for k, v in json.loads(f.read_text()).items() if k in EDITABLE}
            s = s.model_copy(update=overrides)
        except (ValueError, OSError):
            pass
    for d in (s.data_dir, s.models_dir, s.cache_dir, s.projects_dir, s.user_music_dir):
        d.mkdir(parents=True, exist_ok=True)
    return s
