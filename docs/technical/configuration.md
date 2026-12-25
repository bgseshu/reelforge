# Configuration

Precedence: UI-saved `<data dir>/settings.json` > environment (`REELFORGE_*`) > `.env` in the working dir > defaults. Provider keys are also read from their conventional names without prefix (e.g. `GEMINI_API_KEY`).

| Variable | Default | Meaning |
|---|---|---|
| `REELFORGE_DATA_DIR` | `%APPDATA%\ReelForge` / `~/Library/Application Support/ReelForge` / `~/.local/share/ReelForge` | models, cache, projects, music |
| `REELFORGE_LLM_CHAIN` | `gemini,groq,openrouter,cerebras,ollama,pollinations` | fallback order; `provider:model` pins a model |
| `REELFORGE_LLM_TEMPERATURE` | `0.8` | script creativity |
| `GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `CEREBRAS_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` | — | LLM keys |
| `REELFORGE_OLLAMA_BASE_URL` | `http://localhost:11434/v1` | local Ollama |
| `REELFORGE_IMAGE_CHAIN` | `pollinations_key,cloudflare,huggingface,pollinations,horde` | image provider order |
| `POLLINATIONS_API_KEY`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `HF_TOKEN`, `HORDE_API_KEY` | — | image keys |
| `PEXELS_API_KEY`, `PIXABAY_API_KEY` | — | stock footage |
| `REELFORGE_TTS_ENGINE` | `auto` | `auto` \| `kokoro` \| `edge` |
| `REELFORGE_VOICE` / `REELFORGE_KOKORO_VOICE` | `en-US-AndrewMultilingualNeural` / `af_heart` | default voices |
| `REELFORGE_VISUAL_SOURCE` | `auto` | `auto` \| `ai` \| `stock` |
| `REELFORGE_FACTCHECK_MODE` | `auto` | `auto` \| `off` \| `quick` \| `thorough` \| `strict` |
| `REELFORGE_SEARXNG_URL` | — | self-hosted SearXNG |
| `BRAVE_API_KEY` | — | optional search |
| `REELFORGE_FPS` | `30` | output frame rate |
| `REELFORGE_API_TOKEN` | — | required bearer token (always set on servers) |
| `REELFORGE_CORS_ORIGINS` | `*` | comma-separated allowed origins |
| `REELFORGE_FFMPEG` | bundled | custom ffmpeg binary |
