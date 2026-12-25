---
title: ReelForge Engine
emoji: 🎬
colorFrom: purple
colorTo: pink
sdk: docker
app_port: 7860
pinned: false
---

# ReelForge engine on Hugging Face Spaces (free CPU)

Runs the ReelForge video engine so the ReelForge phone app can make videos.

**Setup:** Settings → Variables and secrets → add a secret `REELFORGE_API_TOKEN` (any long random
text) plus your free keys (e.g. `GEMINI_API_KEY`, `GROQ_API_KEY`, `POLLINATIONS_API_KEY`).
In the app: Settings → Connection → `https://<user>-<space-name>.hf.space` + your token.

Free Spaces sleep after ~48 h without visits and wake on the next request (about 1 minute).
Files are not kept when the Space restarts, so download finished videos.
