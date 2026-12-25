# Choosing AI models

ReelForge doesn't depend on one AI company. It keeps a list and **automatically uses the next one** if one is busy or not set up.

| Type | Services | Cost |
|---|---|---|
| **Free & fast** (recommended) | Google Gemini, Groq, Cerebras, OpenRouter free models | Free key, no card |
| **Free, no account** | Pollinations | Free, but about 1 request per 45 seconds |
| **Free & offline** | Ollama (runs AI on your own computer) | Free; needs a strong computer |
| **Best quality (paid)** | Anthropic Claude, OpenAI | Pay per use |

## How to switch

- **Add or remove a service:** Settings → open the service → paste or remove the key.
- **Change the order:** Settings → Defaults → **AI writer order**, e.g. `groq,gemini,openrouter,pollinations`. The app tries them left to right.
- **Pin a specific model (advanced):** write `provider:model`, e.g. `gemini:gemini-2.5-pro` or `openrouter:deepseek/deepseek-chat:free`.

## Offline with Ollama (optional)

1. Install Ollama from **ollama.com** (free).
2. Open a terminal and run `ollama pull qwen2.5:7b` (about 5 GB).
3. ReelForge finds it automatically (it's already in the default order). Needs about 16 GB of memory to run smoothly.
