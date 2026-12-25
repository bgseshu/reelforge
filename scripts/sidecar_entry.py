"""Entry point for the bundled desktop engine (frozen by PyInstaller)."""
import multiprocessing
import sys

if __name__ == "__main__":
    multiprocessing.freeze_support()
    from engine.__main__ import main

    # `serve` needs the app object directly: uvicorn's "module:app" string import also works frozen,
    # because engine.api.app is collected as a hidden import.
    sys.exit(main(sys.argv[1:] or ["serve"]))
