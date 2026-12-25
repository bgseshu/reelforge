"""Build the engine into one self-contained executable for the desktop app (Tauri sidecar).

    python scripts/build_sidecar.py          # run on each OS (Windows / macOS arm64 / macOS x64)

Output: apps/desktop/src-tauri/engine/  (a folder with reelforge-engine[.exe] + its libraries)
It is a folder build ("onedir") rather than one file: a one-file build unpacks ~400 MB on every
launch (20-40 s on macOS because each library gets security-scanned); a folder starts in seconds.
Tauri bundles the folder as a resource and the app starts it on launch.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "apps" / "desktop" / "src-tauri" / "engine"


def target_triple() -> str:
    try:
        out = subprocess.run(["rustc", "-vV"], capture_output=True, text=True, check=True).stdout
        return next(l.split(": ")[1] for l in out.splitlines() if l.startswith("host:"))
    except (OSError, subprocess.CalledProcessError, StopIteration):
        m = platform.machine().lower()
        arch = "aarch64" if m in ("arm64", "aarch64") else "x86_64"
        if sys.platform == "darwin":
            return f"{arch}-apple-darwin"
        if sys.platform == "win32":
            return f"{arch}-pc-windows-msvc"
        return f"{arch}-unknown-linux-gnu"


def main() -> None:
    triple = target_triple()
    entry = ROOT / "scripts" / "sidecar_entry.py"
    sep = ";" if sys.platform == "win32" else ":"
    pkg = ROOT / "engine" / "engine"
    args = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--clean",
        "--name", "reelforge-engine", "--distpath", str(ROOT / "build" / "dist"),
        "--workpath", str(ROOT / "build" / "work"), "--specpath", str(ROOT / "build"),
        "--add-data", f"{pkg / 'presets'}{sep}engine/presets",
        "--add-data", f"{pkg / 'llm' / 'prompts'}{sep}engine/llm/prompts",
        "--add-data", f"{pkg / 'assets'}{sep}engine/assets",
        "--collect-all", "imageio_ffmpeg", "--collect-all", "onnxruntime",
        "--collect-all", "kokoro_onnx", "--collect-all", "espeakng_loader",
        "--collect-all", "language_tags", "--collect-all", "phonemizer",
        "--collect-all", "trafilatura", "--collect-all", "justext", "--collect-all", "ddgs",
        "--collect-submodules", "engine", "--collect-submodules", "uvicorn",
        "--hidden-import", "engine.api.app",
        str(entry),
    ]
    subprocess.run(args, check=True, cwd=ROOT / "engine")
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "build" / "dist" / "reelforge-engine", OUT, symlinks=True)
    print(f"Sidecar ready for {triple}: {OUT}")


if __name__ == "__main__":
    main()
