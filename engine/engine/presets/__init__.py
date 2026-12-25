"""Load format and style presets from the bundled YAML files."""

from __future__ import annotations

from functools import lru_cache
from importlib import resources

import yaml


@lru_cache
def _load(name: str) -> dict:
    text = resources.files("engine.presets").joinpath(name).read_text(encoding="utf-8")
    return yaml.safe_load(text)


def formats() -> dict:
    return {k: v for k, v in _load("formats.yaml").items() if isinstance(v, dict)}


def words_per_second() -> float:
    return float(_load("formats.yaml").get("words_per_second", 2.5))


def styles() -> dict:
    return _load("styles.yaml")


def get_format(name: str) -> dict:
    f = formats()
    if name not in f:
        raise ValueError(f"Unknown format '{name}'. Choose one of: {', '.join(f)}")
    return f[name]


def get_style(name: str) -> dict:
    s = styles()
    if name not in s:
        raise ValueError(f"Unknown style '{name}'. Choose one of: {', '.join(s)}")
    return s[name]
