# Architecture

```
apps/ui        React + Vite + TypeScript UI (one build for desktop and PWA)
apps/desktop   Tauri 2 shell (Windows/macOS); bundles the frozen engine as a resource
engine/        Python 3.10+ engine: FastAPI API + CLI + pipeline
deploy/        Docker image, docker-compose (engine + Caddy + SearXNG), installer, HF Space
docs/          This MkDocs site
scripts/       build_sidecar.py (PyInstaller), gen_key_docs.mjs
```

## Runtime topology

| Client | Engine location | Transport |
|---|---|---|
| Desktop app (Tauri) | Child process on `127.0.0.1:8756`, started/stopped by the Rust shell (`apps/desktop/src-tauri/src/lib.rs`) | HTTP + WebSocket |
| Phone (PWA on Cloudflare Pages) | Docker on Oracle/HF, behind Caddy HTTPS | HTTPS + WSS, bearer token |
| CLI | In-process | — |

## Pipeline (`engine/engine/pipeline/run.py`)

```
prepare_script()                         produce()
 research.factcheck.research()  ──┐       tts.synthesize()      per scene (2 threads)
 script.write_script()            │       captions: word timings (Edge → whisper → estimate)
 research.factcheck.factcheck()   │       visuals: stock.find() / ai_image.generate()
   └ auto_fix()                   │       _fill_missing_visuals()
                                  │       motion.render_still() / prepare_video()
                                  │       captions.build_ass(); music.get_music()
                                  │       render.assemble()  → MP4; thumbnail; metadata.json
```

Progress is reported as `(percent, message)` callbacks; the API's `JobManager` (`engine/api/jobs.py`) runs one job at a time in a worker thread and fans updates out to WebSocket subscribers. Project state is a JSON file per project (`<data>/projects/<id>/project.json`), saved after every stage, so `render <id>` / **Try again** resumes after failures and re-renders only re-voice/re-image changed scenes.

## Key modules

| Module | Responsibility |
|---|---|
| `llm/providers.py`, `llm/router.py` | OpenAI-compatible provider registry; fallback chain; JSON-schema validation + one repair retry; keyless rate-limit gate |
| `pipeline/script.py` | Short-form single call; long-form outline → per-chapter calls |
| `research/search.py` | SearXNG / Brave / DuckDuckGo / Wikipedia search, trust ranking, trafilatura extraction, SQLite cache |
| `research/factcheck.py` | Research notes, claim extraction, per-claim verdicts, auto-fix, strict-mode blocking |
| `pipeline/tts.py` | Kokoro-ONNX (offline) and Edge TTS with retries |
| `pipeline/visuals/ai_image.py` | Image provider chain with anonymous rate-limit gate |
| `pipeline/visuals/motion.py` | Depth-Anything-V2 (ONNX) + OpenCV remap parallax; Ken Burns fallback |
| `pipeline/music.py` | Library lookup by mood or procedural loopable bed |
| `pipeline/render.py` | ffmpeg graph: xfade chain, ASS captions, sidechain ducking, loudnorm −14 LUFS |
