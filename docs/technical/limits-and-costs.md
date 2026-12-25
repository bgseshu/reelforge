# Free limits and costs

Limits change; check each provider's page. Observed/typical values at the time of writing:

| Service | Free allowance | Without key |
|---|---|---|
| Google Gemini (Flash) | Daily request quota on the free tier, no card | — |
| Groq | Per-minute/day limits per model, no card | — |
| OpenRouter `:free` models | Small daily request limit | — |
| Cerebras | Daily token allowance | — |
| Pollinations text | Higher limits with free key | ~1 reply / 45 s per network |
| Pollinations images | Higher limits with free key | ~1 image / 45 s per network (576×1024) |
| Cloudflare Workers AI | 10,000 "neurons"/day (≈150+ FLUX-schnell images) | — |
| Hugging Face Inference | Small monthly credit | — |
| AI Horde | Unlimited, community queue (can take minutes) | anonymous allowed |
| Pexels / Pixabay | Generous hourly limits | — |
| Edge TTS | Unofficial free service; occasional throttling (retried automatically, Kokoro fallback) | — |
| DuckDuckGo (ddgs) / Wikipedia | Free; light rate limiting | — |
| Oracle Always Free | 4 OCPU + 24 GB ARM, ~200 GB block storage, 10 TB egress/month | — |
| Cloudflare Pages | Unlimited bandwidth, 500 builds/month | — |
| GitHub Actions | Free for public repos | — |

## Hosts the app contacts (for firewall allow-lists)

`generativelanguage.googleapis.com`, `api.groq.com`, `openrouter.ai`, `api.cerebras.ai`, `text.pollinations.ai`, `image.pollinations.ai`, `gen.pollinations.ai`, `api.cloudflare.com`, `router.huggingface.co`, `aihorde.net`, `api.pexels.com`, `pixabay.com`, `speech.platform.bing.com` (Edge TTS), `duckduckgo.com`, `*.wikipedia.org`, `huggingface.co` + `github.com` (one-time model downloads).

## Typical time per 45-second Short (Apple M-series laptop)

| Setup | Time |
|---|---|
| No keys | 8–15 min (rate-limit waits dominate) |
| Gemini + Pollinations keys | ~2–4 min |
| Rendering itself (voice, 3D motion, ffmpeg) | ~30–60 s |
