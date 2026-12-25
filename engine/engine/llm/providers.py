"""LLM provider registry.

Every provider here speaks the OpenAI chat-completions protocol, so a single
client handles them all and adding a provider is one entry in PROVIDERS.

Model IDs on free tiers change often: override any default with
`provider:model` in REELFORGE_LLM_CHAIN (e.g. "groq:openai/gpt-oss-120b").
"""

from __future__ import annotations

from dataclasses import dataclass

from ..config import Settings


@dataclass(frozen=True)
class Provider:
    name: str
    label: str
    base_url: str
    default_model: str
    key_setting: str | None  # Settings attribute holding the API key; None = keyless
    free: bool
    json_mode: bool = True  # supports response_format={"type": "json_object"}
    signup_url: str = ""


PROVIDERS: dict[str, Provider] = {
    p.name: p
    for p in [
        Provider("gemini", "Google Gemini (free tier)",
                 "https://generativelanguage.googleapis.com/v1beta/openai/",
                 "gemini-2.5-flash", "gemini_api_key", True,
                 signup_url="https://aistudio.google.com/apikey"),
        Provider("groq", "Groq (free tier, very fast)", "https://api.groq.com/openai/v1",
                 "llama-3.3-70b-versatile", "groq_api_key", True,
                 signup_url="https://console.groq.com/keys"),
        Provider("openrouter", "OpenRouter (free models)", "https://openrouter.ai/api/v1",
                 "meta-llama/llama-3.3-70b-instruct:free", "openrouter_api_key", True,
                 json_mode=False, signup_url="https://openrouter.ai/keys"),
        Provider("cerebras", "Cerebras (free tier)", "https://api.cerebras.ai/v1",
                 "gpt-oss-120b", "cerebras_api_key", True,
                 signup_url="https://cloud.cerebras.ai"),
        Provider("ollama", "Ollama (offline, on this computer)", "",  # base from settings
                 "qwen2.5:7b", None, True),
        Provider("pollinations", "Pollinations (free, no key)",
                 "https://text.pollinations.ai/openai", "openai", None, True,
                 json_mode=False),
        Provider("anthropic", "Anthropic Claude (paid)", "https://api.anthropic.com/v1/",
                 "claude-sonnet-5-5", "anthropic_api_key", False, json_mode=False,
                 signup_url="https://console.anthropic.com"),
        Provider("openai", "OpenAI (paid)", "https://api.openai.com/v1",
                 "gpt-5-mini", "openai_api_key", False,
                 signup_url="https://platform.openai.com/api-keys"),
    ]
}


@dataclass(frozen=True)
class Target:
    provider: Provider
    model: str

    def __str__(self) -> str:
        return f"{self.provider.name}:{self.model}"


def parse_chain(chain: str) -> list[Target]:
    targets: list[Target] = []
    for item in (c.strip() for c in chain.split(",")):
        if not item:
            continue
        name, _, model = item.partition(":")
        if name not in PROVIDERS:
            raise ValueError(f"Unknown LLM provider '{name}'. Known: {', '.join(PROVIDERS)}")
        p = PROVIDERS[name]
        targets.append(Target(p, model or p.default_model))
    return targets


def is_configured(p: Provider, s: Settings) -> bool:
    if p.key_setting is None:
        return True
    return bool(s.key(p.key_setting))


def base_url_for(p: Provider, s: Settings) -> str:
    return s.ollama_base_url if p.name == "ollama" else p.base_url


def api_key_for(p: Provider, s: Settings) -> str:
    if p.key_setting is None:
        return "not-needed"
    return s.key(p.key_setting) or ""
