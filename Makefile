# Common tasks (macOS/Linux; Windows users: see docs/technical/dev-setup.md)
.PHONY: setup dev engine ui test docs sidecar desktop

setup:
	cd engine && python3 -m venv .venv && .venv/bin/pip install -e ".[kokoro,dev]" && .venv/bin/python -m engine models download
	cd apps/ui && npm install
	cd apps/desktop && npm install

engine:
	cd engine && .venv/bin/python -m engine serve

ui:
	cd apps/ui && npm run dev

dev:
	$(MAKE) -j2 engine ui

test:
	cd engine && .venv/bin/python -m pytest -q
	cd apps/ui && npx tsc -b && npx eslint src

docs:
	node scripts/gen_key_docs.mjs
	engine/.venv/bin/pip install -q -r docs/requirements.txt && engine/.venv/bin/mkdocs serve

sidecar:
	cd engine && .venv/bin/pip install -q pyinstaller && .venv/bin/python ../scripts/build_sidecar.py

desktop: sidecar
	cd apps/desktop && npm run build
