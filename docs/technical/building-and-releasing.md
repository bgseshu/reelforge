# Building and releasing

## Workflows (`.github/workflows/`)

| Workflow | Trigger | Output |
|---|---|---|
| `engine.yml` | push to `main` (engine/deploy) | pytest; multi-arch (amd64+arm64) image `ghcr.io/<owner>/reelforge-engine:latest` |
| `desktop.yml` | tag `v*` | Draft GitHub Release with Windows `.exe`/`.msi`, macOS Apple-Silicon and Intel `.dmg` |
| `docs.yml` | push to `main` (docs) | This site on GitHub Pages |
| `pwa.yml` | push to `main` (apps/ui), if `CLOUDFLARE_PAGES_PROJECT` variable set | Cloudflare Pages deploy (optional; Git integration does the same) |

## Release steps

1. Bump `version` in `engine/pyproject.toml`, `apps/desktop/src-tauri/tauri.conf.json`, `apps/desktop/src-tauri/Cargo.toml`.
2. `git tag v0.2.0 && git push --tags`.
3. Wait for **Desktop installers**, review the draft release, click **Publish**.

## Desktop bundle layout

The engine is frozen with PyInstaller in **onedir** mode and bundled as the Tauri resource `engine/`.
A one-file build was rejected: it unpacks ~400 MB on every launch (measured 18–39 s on macOS due to per-library scanning) versus ~0.9 s warm start for onedir.
The Rust shell spawns `engine/reelforge-engine serve --port 8756` and kills it on exit; logs go to the app log dir (`engine.log`).

## Signing (optional, paid)

Unsigned builds work (SmartScreen "Run anyway" / macOS "Open"). To sign: Windows code-signing certificate (`TAURI_SIGNING_*`/`signtool`), Apple Developer Program ($99/yr) for notarization (`APPLE_ID`, `APPLE_PASSWORD`, `APPLE_TEAM_ID` secrets for tauri-action).
