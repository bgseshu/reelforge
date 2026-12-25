"""ReelForge engine HTTP API (used by the desktop app, the mobile PWA and scripts).

Run:  python -m engine serve   ->  http://127.0.0.1:8756/docs  (interactive API docs)

Auth: when REELFORGE_API_TOKEN is set (always on the cloud server) every request
needs `Authorization: Bearer <token>` or `?token=<token>` (for <video> tags / WebSockets).
"""

from __future__ import annotations

import asyncio
import hmac
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .. import __version__, models
from ..config import get_settings, public_settings, save_user_settings
from ..llm.providers import PROVIDERS, is_configured
from ..pipeline import run
from ..pipeline.schema import Project, Scene
from ..pipeline.tts import EDGE_DEFAULT_VOICES, kokoro_available
from ..pipeline.visuals import ai_image, motion, stock
from .. import languages
from ..presets import formats, styles
from .jobs import jobs


@asynccontextmanager
async def lifespan(_app: FastAPI):
    jobs.loop = asyncio.get_running_loop()
    # First start: fetch the free local models (3D depth + offline voice) in the background,
    # so nobody has to find a "download" button before making their first video.
    if any(not m["installed"] for m in models.catalog()):
        jobs.submit("models", None, lambda prog: _download_all(prog))
    yield


def _download_all(prog) -> None:
    cat = [m for m in models.catalog() if not m["installed"]]
    for i, m in enumerate(cat):
        try:
            models.download([m["id"]], lambda n, d, t, i=i, m=m: prog(
                (i + (d / t if t else 0)) / len(cat) * 100, f"Downloading {m['label']}"))
        except Exception as e:  # noqa: BLE001 - offline? The engine still works without them.
            prog((i + 1) / len(cat) * 100, f"Could not download {m['label']}: {e}")


app = FastAPI(title="ReelForge Engine", version=__version__, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in get_settings().cors_origins.split(",")],
    allow_methods=["*"], allow_headers=["*"],
)


def _token_ok(given: str | None) -> bool:
    expected = get_settings().api_token
    return not expected or (given is not None and hmac.compare_digest(given, expected))


def auth(request: Request, token: str | None = Query(default=None)) -> None:
    header = request.headers.get("authorization", "")
    given = header[7:] if header.lower().startswith("bearer ") else token
    if not _token_ok(given):
        raise HTTPException(401, "Missing or wrong access token. Re-pair the app with the server.")


A = [Depends(auth)]


# ---------------- info ----------------

@app.get("/api/health")
def health():
    return {"ok": True, "version": __version__, "auth_required": bool(get_settings().api_token)}


@app.get("/api/presets", dependencies=A)
def presets():
    return {
        "formats": {k: {"label": v["label"], "width": v["width"], "height": v["height"],
                        "min_seconds": v["min_seconds"], "max_seconds": v["max_seconds"]}
                    for k, v in formats().items()},
        "styles": {k: {"label": v["label"], "prefer": v.get("prefer", "ai")} for k, v in styles().items()},
        "languages": languages.choices(),
        "default_voices": EDGE_DEFAULT_VOICES,
        "cameras": motion.CAMERAS,
    }


@app.get("/api/status", dependencies=A)
def status():
    s = get_settings()
    return {
        "llm": [{"name": p.name, "label": p.label, "model": p.default_model, "free": p.free,
                 "ready": is_configured(p, s), "signup_url": p.signup_url} for p in PROVIDERS.values()],
        "llm_chain": s.llm_chain,
        "images": {"providers": ai_image.configured_providers(), "slow": ai_image.is_slow()},
        "stock": stock.available(),
        "models": [{k: v for k, v in m.items() if k not in ("files", "dir")} for m in models.catalog()],
        "kokoro": kokoro_available(),
        "depth": motion.depth_available(),
    }


@app.get("/api/voices", dependencies=A)
async def voices(language: str | None = None):
    import edge_tts

    try:
        vs = await edge_tts.list_voices()
    except Exception as e:  # noqa: BLE001
        raise HTTPException(503, f"Could not load voices: {e}") from e
    out = [{"id": v["ShortName"], "gender": v["Gender"], "locale": v["Locale"],
            "name": v.get("FriendlyName", v["ShortName"])} for v in vs]
    if language:
        out = [v for v in out if v["locale"].lower().startswith(language.lower())]
    return out


# ---------------- settings ----------------

@app.get("/api/settings", dependencies=A)
def get_settings_api():
    return public_settings(get_settings())


@app.put("/api/settings", dependencies=A)
def put_settings(changes: dict):
    try:
        return public_settings(save_user_settings(changes))
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


# ---------------- projects ----------------

class NewProject(BaseModel):
    topic: str
    format: str = "short"
    style: str = "3d-pixar"
    language: str = "en"  # script & captions
    voice_language: str | None = None
    description_language: str | None = None
    voice: str | None = None
    factcheck: str | None = None  # auto | off | quick | thorough | strict
    auto: bool = True  # True: script + render in one go; False: stop after the script for review


class ProjectEdit(BaseModel):
    title: str | None = None
    description: str | None = None
    hashtags: list[str] | None = None
    music_mood: str | None = None
    voice: str | None = None
    voice_language: str | None = None
    description_language: str | None = None
    factcheck_mode: str | None = None
    scenes: list[Scene] | None = None


def _load(pid: str) -> Project:
    try:
        return run.load(pid)
    except FileNotFoundError as e:
        raise HTTPException(404, "Project not found") from e


def _busy(pid: str) -> None:
    if jobs.active_for(pid):
        raise HTTPException(409, "This project is already being processed")


@app.get("/api/projects", dependencies=A)
def list_projects():
    return [p.model_dump(exclude={"scenes"}) | {"scene_count": len(p.scenes)} for p in run.list_projects()]


@app.post("/api/projects", dependencies=A)
def create_project(body: NewProject):
    if not body.topic.strip():
        raise HTTPException(400, "Please enter a topic")
    try:
        p = run.new_project(body.topic, body.format, body.style, body.language, body.voice, body.factcheck,
                            voice_language=body.voice_language, description_language=body.description_language)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e
    if body.auto:
        job = jobs.submit("generate", p.id, lambda prog: run.generate(run.load(p.id), prog))
    else:
        job = jobs.submit("script", p.id, lambda prog: _script(p.id, prog))
    return {"project": p, "job": job.public()}


def _script(pid: str, prog) -> None:
    p = run.load(pid)
    try:
        run.prepare_script(p, prog)
    except Exception as e:
        p.status, p.error = "error", str(e)
        run.save(p)
        raise


def _produce(pid: str, prog) -> None:
    p = run.load(pid)
    try:
        run.produce(p, prog)
    except Exception as e:
        p.status, p.error = "error", str(e)
        run.save(p)
        raise


@app.get("/api/projects/{pid}", dependencies=A)
def get_project(pid: str):
    p = _load(pid)
    job = jobs.active_for(pid)
    return {"project": p, "job": job.public() if job else None}


@app.put("/api/projects/{pid}", dependencies=A)
def edit_project(pid: str, body: ProjectEdit):
    _busy(pid)
    p = _load(pid)
    changes = body.model_dump(exclude_none=True)
    if "voice_language" in changes and changes["voice_language"] != p.voice_language:
        for s in p.scenes:  # the spoken language changed: re-translate and re-voice everything
            s.audio_path, s.duration, s.words, s.spoken_text = None, 0.0, [], None
    if "scenes" in changes:
        old = {s.index: s for s in p.scenes}
        new_scenes = []
        for i, s in enumerate(body.scenes or []):
            prev = old.get(s.index)
            s.index = i
            # Changed narration -> new voice needed; changed prompt -> new image needed.
            if prev is None or prev.narration != s.narration:
                s.audio_path, s.duration, s.words, s.spoken_text = None, 0.0, [], None
            if prev is None or (prev.visual_prompt != s.visual_prompt and s.visual_path == prev.visual_path):
                s.visual_path = None
            new_scenes.append(s)
        p.scenes = new_scenes
        changes.pop("scenes")
    for k, v in changes.items():
        setattr(p, k, v)
    p.output_path = None if p.status == "done" else p.output_path
    run.save(p)
    return {"project": p}


@app.post("/api/projects/{pid}/script", dependencies=A)
def rewrite_script(pid: str):
    _busy(pid)
    _load(pid)
    return {"job": jobs.submit("script", pid, lambda prog: _script(pid, prog)).public()}


@app.post("/api/projects/{pid}/render", dependencies=A)
def render_project(pid: str):
    _busy(pid)
    if not _load(pid).scenes:
        raise HTTPException(400, "Write the script first")
    return {"job": jobs.submit("render", pid, lambda prog: _produce(pid, prog)).public()}


class ClaimAction(BaseModel):
    action: str  # accept (keep as is) | remove (cut the sentence) | apply_fix | recheck


@app.post("/api/projects/{pid}/claims/{cid}", dependencies=A)
def claim_action(pid: str, cid: int, body: ClaimAction):
    """Resolve one fact-check finding from the Fact-check panel."""
    from ..llm import chat_json
    from ..pipeline.schema import SceneRewrite
    from ..research import factcheck as fc

    _busy(pid)
    p = _load(pid)
    claim = next((c for c in p.claims if c.id == cid), None)
    if not claim:
        raise HTTPException(404, "Claim not found")
    scene = p.scenes[claim.scene_index]
    if body.action == "accept":
        claim.status = "accepted"
    elif body.action in ("remove", "apply_fix"):
        if body.action == "apply_fix" and not claim.correction:
            raise HTTPException(400, "This claim has no suggested correction")
        instr = (f"Remove this statement completely: '{claim.claim}'." if body.action == "remove" else
                 f"Correct this statement: '{claim.claim}'. The correct fact is: '{claim.correction}'.")
        try:
            out, _ = chat_json("You minimally edit voice-over narration. Change only what is needed and "
                               "keep the rest word for word. Return the full narration for the scene.",
                               f"{instr}\n\nCurrent narration:\n{scene.narration}", SceneRewrite, temperature=0.2)
        except Exception as e:  # noqa: BLE001
            raise HTTPException(503, f"AI edit failed: {e}") from e
        claim.original_narration = claim.original_narration or scene.narration
        scene.narration = out.narration.strip()
        scene.audio_path, scene.duration, scene.words = None, 0.0, []
        claim.status = "removed" if body.action == "remove" else "fixed"
    elif body.action == "recheck":
        claim.status, claim.verdict = "open", "pending"
        fc._check_claim(claim, claim.claim, p.language, True)
    else:
        raise HTTPException(400, "action must be accept, remove, apply_fix or recheck")
    p.output_path = None
    run.save(p)
    return {"project": p}


@app.delete("/api/projects/{pid}", dependencies=A)
def delete_project(pid: str):
    import shutil

    _busy(pid)
    shutil.rmtree(run.project_dir(pid), ignore_errors=True)
    return {"ok": True}


def _file(path: str | None, media: str) -> FileResponse:
    if not path or not Path(path).exists():
        raise HTTPException(404, "File not ready yet")
    return FileResponse(path, media_type=media, filename=Path(path).name)


@app.get("/api/projects/{pid}/video", dependencies=A)
def video(pid: str):
    return _file(_load(pid).output_path, "video/mp4")


@app.get("/api/projects/{pid}/thumbnail", dependencies=A)
def thumbnail(pid: str):
    return _file(_load(pid).thumbnail_path, "image/jpeg")


@app.get("/api/projects/{pid}/scenes/{idx}/visual", dependencies=A)
def scene_visual(pid: str, idx: int):
    p = _load(pid)
    if idx >= len(p.scenes):
        raise HTTPException(404, "No such scene")
    s = p.scenes[idx]
    return _file(s.visual_path, "video/mp4" if s.visual_is_video else "image/jpeg")


# ---------------- jobs & models ----------------

@app.get("/api/jobs/{job_id}", dependencies=A)
def get_job(job_id: str):
    if job_id not in jobs.jobs:
        raise HTTPException(404, "Job not found")
    return jobs.jobs[job_id].public()


@app.websocket("/api/ws/jobs/{job_id}")
async def job_ws(ws: WebSocket, job_id: str, token: str | None = None):
    if not _token_ok(token):
        await ws.close(code=4401)
        return
    await ws.accept()
    job = jobs.jobs.get(job_id)
    if not job:
        await ws.send_json({"error": "Job not found"})
        await ws.close()
        return
    q = jobs.subscribe(job_id)
    try:
        await ws.send_json(job.public())
        while job.status not in ("done", "error"):
            try:
                await ws.send_json(await asyncio.wait_for(q.get(), timeout=15))
            except asyncio.TimeoutError:
                await ws.send_json(job.public())  # keep-alive
        await ws.send_json(job.public())
    except WebSocketDisconnect:
        pass
    finally:
        jobs.unsubscribe(job_id, q)


@app.post("/api/models/download", dependencies=A)
def download_models(ids: list[str] | None = None):
    running = next((j for j in jobs.jobs.values() if j.kind == "models" and j.status in ("queued", "running")), None)
    return {"job": (running or jobs.submit("models", None, _download_all)).public()}


# ---------------- key testing (Settings screen "Test" buttons) ----------------

@app.post("/api/test/{name}", dependencies=A)
def test_key(name: str):
    """Make one tiny real request with the saved key so people know it works."""
    import httpx

    from ..llm.providers import Target
    from ..llm.router import _client, _complete

    s = get_settings()
    try:
        if name in PROVIDERS:
            p = PROVIDERS[name]
            if not is_configured(p, s):
                return {"ok": False, "message": "No key saved yet."}
            t = Target(p, p.default_model)
            reply = _complete(_client(t, s), t, [{"role": "user", "content": 'Reply with JSON {"ok": true}'}], 0)
            return {"ok": True, "message": f"Working ({t.model}). Reply: {reply[:60]}"}
        needs = {"pexels": ["pexels_api_key"], "pixabay": ["pixabay_api_key"], "huggingface": ["hf_token"],
                 "cloudflare": ["cloudflare_account_id", "cloudflare_api_token"],
                 "pollinations": ["pollinations_api_key"], "brave": ["brave_api_key"]}.get(name, [])
        if any(not s.key(k) for k in needs) or (name == "searxng" and not s.searxng_url):
            return {"ok": False, "message": "Nothing saved yet. Paste the key and press Save."}
        if name == "pexels":
            r = httpx.get("https://api.pexels.com/v1/search", params={"query": "ocean", "per_page": 1},
                          headers={"Authorization": s.key("pexels_api_key") or ""}, timeout=20)
        elif name == "pixabay":
            r = httpx.get("https://pixabay.com/api/", params={"key": s.key("pixabay_api_key") or "", "q": "ocean"}, timeout=20)
        elif name == "cloudflare":
            r = httpx.get(f"https://api.cloudflare.com/client/v4/accounts/{s.key('cloudflare_account_id')}/ai/models/search",
                          params={"per_page": 1}, headers={"Authorization": f"Bearer {s.key('cloudflare_api_token')}"}, timeout=20)
        elif name == "huggingface":
            r = httpx.get("https://huggingface.co/api/whoami-v2", headers={"Authorization": f"Bearer {s.key('hf_token')}"}, timeout=20)
        elif name == "pollinations":
            r = httpx.get("https://gen.pollinations.ai/text/hi", headers={"Authorization": f"Bearer {s.key('pollinations_api_key')}"}, timeout=60)
        elif name == "brave":
            r = httpx.get("https://api.search.brave.com/res/v1/web/search", params={"q": "test", "count": 1},
                          headers={"X-Subscription-Token": s.key("brave_api_key") or ""}, timeout=20)
        elif name == "searxng":
            r = httpx.get((s.searxng_url or "").rstrip("/") + "/search", params={"q": "test", "format": "json"}, timeout=20)
        else:
            raise HTTPException(404, "Unknown service")
        if r.status_code == 200:
            return {"ok": True, "message": "Working."}
        hint = {401: "The key was rejected. Copy it again (no spaces).", 403: "The key lacks permission. Check the steps.",
                429: "Key works but you hit the free limit right now."}.get(r.status_code, r.text[:150])
        return {"ok": r.status_code == 429, "message": f"HTTP {r.status_code}: {hint}"}
    except HTTPException:
        raise
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "message": str(e)[:200]}
