"""ReelForge command line.

  python -m engine make "5 facts about octopuses" --format short --style 3d-pixar
  python -m engine serve                # start the API for the desktop/mobile app
  python -m engine models download      # one-time free model download
  python -m engine providers            # which AI providers are ready
"""

from __future__ import annotations

import argparse
import logging
import sys


_last = {"msg": None}


def _bar(pct: float, msg: str) -> None:
    if msg != _last["msg"]:
        _last["msg"] = msg
        print(f"[{pct:5.1f}%] {msg}", flush=True)


def cmd_make(a) -> int:
    from .config import get_settings
    from .pipeline import run

    if a.llm:
        get_settings().llm_chain = a.llm
    if a.visuals:
        get_settings().visual_source = a.visuals
    p = run.new_project(a.topic, a.format, a.style, a.language, a.voice, a.factcheck,
                        voice_language=a.voice_language, description_language=a.description_language)
    print(f"Project {p.id}  ({a.format}, {a.style})")
    try:
        run.generate(p, _bar)
    except Exception as e:  # noqa: BLE001
        print(f"\nFAILED: {e}")
        return 1
    print(f"\nTitle:     {p.title}\nVideo:     {p.output_path}\nThumbnail: {p.thumbnail_path}"
          f"\nLLM used:  {p.llm_used}")
    _print_claims(p)
    return 0


def _print_claims(p) -> None:
    if not p.claims:
        return
    icon = {"supported": "OK  ", "contradicted": "FIX ", "unverified": "??  ", "pending": "..  "}
    print(f"\nFact-check ({p.category}, mode {p.factcheck_mode}):")
    for c in p.claims:
        line = f"  {icon[c.verdict]} {c.claim[:90]}"
        if c.status != "open":
            line += f"  -> {c.status}"
        print(line)
        if c.source_url:
            print(f"        {c.source_url}")


def cmd_render(a) -> int:
    from .pipeline import run

    p = run.load(a.project_id)
    try:
        run.produce(p, _bar) if p.scenes else run.generate(p, _bar)
    except Exception as e:  # noqa: BLE001
        p.status, p.error = "error", str(e)
        run.save(p)
        print(f"\nFAILED: {e}")
        return 1
    print(f"\nVideo: {p.output_path}\nThumbnail: {p.thumbnail_path}")
    return 0


def cmd_serve(a) -> int:
    import uvicorn

    uvicorn.run("engine.api.app:app", host=a.host, port=a.port, log_level="info")
    return 0


def cmd_models(a) -> int:
    from . import models

    if a.action == "list":
        for it in models.catalog():
            mark = "installed" if it["installed"] else "not installed"
            print(f"{it['id']:8} {it['label']:45} ~{it['size_mb']} MB  [{mark}]")
        return 0

    def prog(name, done, total):
        pct = done / total * 100 if total else 0
        sys.stdout.write(f"\r{name}: {done / 1e6:6.1f} MB {pct:5.1f}%")
        sys.stdout.flush()

    models.download(a.ids or None, prog)
    print("\nAll models ready.")
    return 0


def cmd_providers(_a) -> int:
    from .config import get_settings
    from .llm.providers import PROVIDERS, is_configured

    s = get_settings()
    print(f"Fallback chain: {s.llm_chain}\n")
    for p in PROVIDERS.values():
        ok = "ready" if is_configured(p, s) else f"needs key ({p.signup_url})"
        print(f"{p.name:12} {'FREE' if p.free else 'PAID'}  {p.default_model:42} {ok}")
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(prog="reelforge")
    sub = ap.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("make", help="Generate a video from a topic")
    m.add_argument("topic")
    m.add_argument("--format", default="short", help="short | tiktok | reels | square | long")
    m.add_argument("--style", default="3d-pixar",
                   help="3d-pixar | anime | cartoon | clay | cinematic | realistic")
    m.add_argument("--language", default="en", help="script & captions language, e.g. en, te, hi")
    m.add_argument("--voice-language", default=None, help="spoken language (translates the script if different)")
    m.add_argument("--description-language", default=None, help="language of title, description, hashtags")
    m.add_argument("--voice", default=None, help="Edge voice name or Kokoro voice id")
    m.add_argument("--llm", default=None, help="Override the LLM chain, e.g. 'groq' or 'gemini:gemini-2.5-pro'")
    m.add_argument("--visuals", choices=["auto", "stock", "ai"], default=None)
    m.add_argument("--factcheck", choices=["auto", "off", "quick", "thorough", "strict"], default=None,
                   help="Web fact-checking (auto = thorough for factual topics, off for stories)")
    m.set_defaults(fn=cmd_make)

    r = sub.add_parser("render", help="(Re)render an existing project, e.g. after a failure or edits")
    r.add_argument("project_id")
    r.set_defaults(fn=cmd_render)

    s = sub.add_parser("serve", help="Run the engine API")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8756)
    s.set_defaults(fn=cmd_serve)

    md = sub.add_parser("models", help="Manage free local models")
    md.add_argument("action", choices=["list", "download"])
    md.add_argument("ids", nargs="*")
    md.set_defaults(fn=cmd_models)

    pv = sub.add_parser("providers", help="Show AI providers and whether they are ready")
    pv.set_defaults(fn=cmd_providers)

    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
