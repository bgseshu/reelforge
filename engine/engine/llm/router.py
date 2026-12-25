"""Call LLMs with automatic fallback and validated JSON output.

`chat_json()` walks the provider chain: skips providers without a key, moves on
when one is rate-limited or down, and gives each model one chance to repair
JSON that fails schema validation. Free models stay reliable this way.
"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from importlib import resources
from typing import TypeVar

import openai
from pydantic import BaseModel, ValidationError

from ..config import Settings, get_settings
from .providers import Target, api_key_for, base_url_for, is_configured, parse_chain

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    pass


def load_prompt(name: str) -> str:
    return resources.files("engine.llm.prompts").joinpath(name).read_text(encoding="utf-8")


def extract_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply.

    Handles ```json fences, chatter before/after, and models (notably free ones) that
    append a second object or extra text after the first one."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    decoder = json.JSONDecoder()
    start = text.find("{")
    while start != -1:
        try:
            obj, _ = decoder.raw_decode(text, start)
            if isinstance(obj, dict):
                return obj
        except json.JSONDecodeError:
            pass
        start = text.find("{", start + 1)
    raise json.JSONDecodeError("No JSON object found in the reply", text, 0)


def _client(t: Target, s: Settings) -> openai.OpenAI:
    return openai.OpenAI(
        base_url=base_url_for(t.provider, s),
        api_key=api_key_for(t.provider, s),
        timeout=120,
        max_retries=1,
    )


def available_targets(s: Settings | None = None, chain: str | None = None) -> list[Target]:
    s = s or get_settings()
    return [t for t in parse_chain(chain or s.llm_chain) if is_configured(t.provider, s)]


# Keyless providers allow ~1 request per 45 s per network: queue requests instead of failing.
_gate_lock = threading.Lock()
_gate_next: dict[str, float] = {}
GATED = {"pollinations": 46.0}


def _retry_after(err: Exception) -> float | None:
    m = re.search(r"[Rr]etry after (\d+)\s*s", str(err))
    return float(m.group(1)) + 1 if m else None


def _complete(client: openai.OpenAI, t: Target, messages: list[dict], temperature: float, on_event=None) -> str:
    kwargs: dict = {"model": t.model, "messages": messages, "temperature": temperature}
    if t.provider.json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    interval = GATED.get(t.provider.name)
    if not interval:
        return _content(client.chat.completions.create(**kwargs))

    with _gate_lock:  # one request at a time, spaced by the free limit
        for _ in range(4):
            wait = _gate_next.get(t.provider.name, 0) - time.time()
            if wait > 0:
                if on_event:
                    on_event(f"Free AI limit: waiting {int(wait)}s (add a free Gemini/Groq key to skip waits)")
                time.sleep(wait)
            try:
                resp = client.chat.completions.create(**kwargs)
                _gate_next[t.provider.name] = time.time() + interval
                return _content(resp)
            except (openai.RateLimitError, openai.APIStatusError) as e:
                if getattr(e, "status_code", None) not in (402, 429):
                    raise
                _gate_next[t.provider.name] = time.time() + (_retry_after(e) or interval)
        raise LLMError(f"{t} kept rate-limiting")


def _content(resp) -> str:
    content = resp.choices[0].message.content
    if not content:
        raise LLMError("empty response")
    return content


def only_slow_providers(s: Settings | None = None) -> bool:
    """True when every usable LLM is a rate-limited keyless one (or local Ollama that may be absent)."""
    targets = available_targets(s)
    return all(t.provider.name in GATED or t.provider.name == "ollama" for t in targets)


def chat_json(
    system: str,
    user: str,
    schema: type[T],
    *,
    chain: str | None = None,
    temperature: float | None = None,
    on_event=None,
) -> tuple[T, str]:
    """Return (validated object, "provider:model" that produced it)."""
    s = get_settings()
    temp = s.llm_temperature if temperature is None else temperature
    targets = available_targets(s, chain)
    if not targets:
        raise LLMError("No LLM provider is configured. Add a free API key in Settings.")

    schema_hint = json.dumps(schema.model_json_schema(), indent=None)
    sys_msg = f"{system}\n\nReply with ONE JSON object only, matching this JSON schema:\n{schema_hint}"
    errors: list[str] = []

    for t in targets:
        client = _client(t, s)
        messages = [{"role": "system", "content": sys_msg}, {"role": "user", "content": user}]
        for attempt in range(2):  # first try + one repair
            raw = ""
            try:
                raw = _complete(client, t, messages, temp, on_event)
                obj = schema.model_validate(extract_json(raw))
                if on_event:
                    on_event(f"LLM: {t}")
                return obj, str(t)
            except (ValidationError, json.JSONDecodeError, ValueError) as e:
                if attempt == 0:
                    log.info("%s returned invalid JSON, asking it to repair: %s", t, e)
                    messages += [
                        {"role": "assistant", "content": raw},
                        {"role": "user", "content": f"That JSON was invalid: {str(e)[:800]}\n"
                                                    "Reply again with the corrected JSON object only."},
                    ]
                    continue
                errors.append(f"{t}: invalid JSON ({str(e)[:200]})")
            except (openai.RateLimitError, openai.APIConnectionError, openai.APITimeoutError,
                    openai.AuthenticationError, openai.NotFoundError, openai.BadRequestError,
                    openai.InternalServerError, openai.PermissionDeniedError, openai.APIStatusError,
                    LLMError) as e:
                errors.append(f"{t}: {type(e).__name__}: {str(e)[:200]}")
                log.warning("LLM %s failed, trying next provider: %s", t, e)
            break
        if on_event:
            on_event(f"LLM {t} unavailable, falling back")

    raise LLMError("All LLM providers failed:\n" + "\n".join(errors))
