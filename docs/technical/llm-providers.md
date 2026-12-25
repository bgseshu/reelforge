# AI providers

All providers speak the OpenAI chat-completions protocol, so one client (`openai` SDK) serves them all (`engine/engine/llm/providers.py`).

| Provider | Base URL | Default model | JSON mode |
|---|---|---|---|
| gemini | `generativelanguage.googleapis.com/v1beta/openai/` | gemini-2.5-flash | yes |
| groq | `api.groq.com/openai/v1` | llama-3.3-70b-versatile | yes |
| openrouter | `openrouter.ai/api/v1` | meta-llama/llama-3.3-70b-instruct:free | prompt-only |
| cerebras | `api.cerebras.ai/v1` | gpt-oss-120b | yes |
| ollama | `localhost:11434/v1` | qwen2.5:7b | yes |
| pollinations | `text.pollinations.ai/openai` (keyless, ~1 req/45 s) | openai | prompt-only |
| anthropic | `api.anthropic.com/v1/` | claude-sonnet-5-5 | prompt-only |
| openai | `api.openai.com/v1` | gpt-5-mini | yes |

Free-tier model IDs change often; override with `provider:model` in the chain.

## Reliability on free models (`router.chat_json`)

1. The JSON schema of the expected Pydantic model is put in the system prompt; `response_format=json_object` where supported.
2. The reply is parsed tolerantly (code fences, chatter) and validated.
3. On validation failure the model gets the error and one repair attempt.
4. On rate-limit/auth/network errors the next provider in the chain is tried.
5. Keyless providers go through a process-wide gate that spaces requests and honours "Retry after N s".

Prompts: `engine/engine/llm/prompts/`. Long-form scripts are generated outline-first, then one call per chapter.

## Adding a provider

Add a `Provider(...)` entry to `PROVIDERS`, a key field in `config.Settings` + `EDITABLE`, and a guide in `apps/ui/src/keys.ts` (then run `node scripts/gen_key_docs.mjs`).
