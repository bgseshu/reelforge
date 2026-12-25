# ReelForge: free AI video maker

Type a topic and get a finished video: **researched and fact-checked script, voice-over, background music, 3D-animated visuals, word-by-word captions and a thumbnail**. It supports YouTube Shorts, TikTok, Reels, square posts and long YouTube videos with chapters.

- **Desktop:** Windows and macOS (Tauri). All processing runs locally.
- **Mobile:** Android and iPhone as an installable web app (PWA) on free Cloudflare Pages, backed by a free self-hosted server (Oracle Always Free / Hugging Face).
- **Any AI model:** Gemini, Groq, OpenRouter, Cerebras, Ollama (offline), keyless Pollinations, or paid Claude/OpenAI, with automatic fallback.
- **100% free stack:** open-source models (Kokoro voice, Depth-Anything 3D), free API tiers and free hosting.

📖 **Guides for everyone:** see [`docs/`](docs/index.md) (published with MkDocs). Start with *Install* → *First-time setup* → *Make your first video*.

## Quick start (developers)

```bash
make setup         # Python venv + models + npm installs
make dev           # engine on :8756 + UI on :5173
# or just the CLI:
cd engine && .venv/bin/python -m engine make "5 facts about octopuses" --format short --style 3d-pixar
```

| Folder | What |
|---|---|
| `engine/` | Python engine: pipeline, FastAPI API, CLI ([architecture](docs/technical/architecture.md)) |
| `apps/ui/` | React UI shared by desktop and PWA |
| `apps/desktop/` | Tauri 2 shell (bundles the frozen engine) |
| `deploy/` | Docker, one-command server installer, Hugging Face Space |
| `docs/` | User, hosting and technical documentation |

License: MIT (code). Bundled models and fonts keep their own permissive licenses (see [tech stack](docs/technical/tech-stack.md)).
