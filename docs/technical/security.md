# Security and privacy

- **Keys** are stored by the engine in `<data dir>/settings.json` (file mode 600) or server environment variables. The API never returns them, only `set` and the last 4 characters.
- **Server access** requires `REELFORGE_API_TOKEN` (32 random characters from the installer), compared in constant time. Tokens in URLs are only used for media/WebSocket requests over HTTPS.
- **Transport:** Caddy obtains Let's Encrypt certificates automatically; the engine itself only listens inside the Docker network. The desktop engine binds to `127.0.0.1` only.
- **Desktop CSP** restricts the webview to the local engine and HTTPS.
- **TLS verification stays on everywhere.** `truststore` uses the OS certificate store (works behind corporate TLS-inspecting proxies without disabling verification).
- **Data sent to third parties:** topics/scripts go to the chosen LLM provider; search queries to search providers; image prompts to image providers; narration text to Edge TTS when used. Kokoro, depth estimation, music and rendering are local.
- **SearXNG** is not exposed publicly (no port mapping); only the engine can reach it.
- **Rotating the token:** change it in `deploy/.env` and restart; all paired phones must re-pair.
