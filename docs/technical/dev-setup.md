# Developer setup

## Prerequisites

| Tool | Windows | macOS |
|---|---|---|
| Python 3.10+ | python.org installer | `brew install python` or python.org |
| Node 20+ | nodejs.org | `brew install node` |
| Rust (desktop app only) | rustup.rs + "Desktop development with C++" (VS Build Tools) | `curl https://sh.rustup.rs -sSf \| sh` + Xcode CLT |
| ffmpeg | not needed (bundled) | not needed (bundled) |

## Engine

```bash
cd engine
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[kokoro,dev]"                           # add ,whisper for exact Kokoro caption timing
python -m engine models download                         # depth + Kokoro (~215 MB, one time)
python -m engine providers                               # which AI providers are ready
python -m engine make "5 facts about octopuses" --format short --style 3d-pixar
python -m engine serve                                   # API on http://127.0.0.1:8756 (docs at /docs)
pytest -q                                                # offline tests
```

Keys can be exported (`GEMINI_API_KEY=…`), put in `engine/.env` with the `REELFORGE_` prefix, or saved from the UI.

## UI

```bash
cd apps/ui && npm install
npm run dev          # http://localhost:5173 (talks to the engine on 127.0.0.1:8756)
npm run build        # production build incl. PWA service worker → dist/
```

## Desktop

```bash
python scripts/build_sidecar.py      # freezes the engine into apps/desktop/src-tauri/engine/
cd apps/desktop && npm install
npm run dev                          # needs Rust; run the engine yourself in dev, or build the sidecar first
npm run build                        # installers in src-tauri/target/release/bundle/
```

## Regenerate docs

```bash
node scripts/gen_key_docs.mjs        # key guides: apps/ui/src/keys.ts → docs/user-guide/first-time-setup.md
pip install -r docs/requirements.txt && mkdocs serve
```
