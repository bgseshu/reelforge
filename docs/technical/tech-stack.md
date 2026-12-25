# Tech stack and licenses

Everything shipped is open-source with permissive licenses; external services are used through their free tiers.

| Component | Version | License | Why |
|---|---|---|---|
| Python | 3.10–3.13 | PSF | Best AI/media ecosystem |
| FastAPI + Uvicorn | ≥0.115 / ≥0.30 | MIT / BSD | Async API, WebSockets, OpenAPI docs |
| Pydantic | 2.x | MIT | Schema validation of LLM output |
| openai (SDK) | ≥1.40 | Apache-2.0 | One client for every OpenAI-compatible provider (chosen over LiteLLM: far smaller bundle, fewer dependencies) |
| ffmpeg (via imageio-ffmpeg) | 7.x static | LGPL/GPL build | Video assembly; bundled, no install needed |
| OpenCV (headless) | ≥4.9 | Apache-2.0 | Sub-pixel frame warping |
| ONNX Runtime | ≥1.18 | MIT | Runs Depth-Anything and Kokoro without PyTorch |
| Depth-Anything-V2-Small | ONNX | Apache-2.0 | Depth for 3D parallax |
| Kokoro-82M (kokoro-onnx) | v1.0 | Apache-2.0 | Offline TTS |
| edge-tts | 7.x | LGPL-3.0 (library use) | Free online voices + word timings |
| ddgs, trafilatura | latest | MIT / Apache-2.0 | Free search, article extraction |
| truststore | ≥0.9 | MIT | Uses the OS certificate store (corporate proxies) |
| Anton font | — | SIL OFL 1.1 | Captions/thumbnails |
| React 19, Vite 6, Tailwind 3 | — | MIT | UI |
| vite-plugin-pwa | 0.21 | MIT | Service worker + manifest |
| Tauri 2 | 2.x | MIT/Apache-2.0 | Small native desktop shell |
| PyInstaller | 6.x | GPL w/ bootloader exception | Freezes the engine for desktop |
| Caddy, SearXNG | 2.8 / rolling | Apache-2.0 / AGPL-3.0 (separate service) | HTTPS, private meta-search |

Not used: **Remotion** (license requires payment for larger companies).
