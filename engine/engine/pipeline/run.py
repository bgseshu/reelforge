"""Pipeline orchestrator.

Two steps so people can review before spending time on rendering:
  1. prepare_script(): research -> script -> fact-check  (fast, editable in the UI)
  2. produce():        voice -> visuals -> captions -> music -> render -> thumbnail
`generate()` runs both. Progress is reported as (percent, message).
"""

from __future__ import annotations

import hashlib
import json
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from ..config import get_settings
from ..presets import get_format, get_style
from . import captions, music, render, script, tts
from .schema import Project
from .thumbnail import make_thumbnail
from .visuals import ai_image, motion, stock

log = logging.getLogger(__name__)
Progress = Callable[[float, str], None]


def _noop(_p: float, _m: str) -> None:
    pass


# ---------------- storage ----------------

def project_dir(pid: str) -> Path:
    d = get_settings().projects_dir / pid
    d.mkdir(parents=True, exist_ok=True)
    return d


def save(project: Project) -> None:
    (project_dir(project.id) / "project.json").write_text(project.model_dump_json(indent=2))


def load(pid: str) -> Project:
    return Project.model_validate_json((project_dir(pid) / "project.json").read_text())


def list_projects() -> list[Project]:
    out = []
    for f in sorted(get_settings().projects_dir.glob("*/project.json"),
                    key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            out.append(Project.model_validate_json(f.read_text()))
        except Exception:  # noqa: BLE001
            continue
    return out


def new_project(topic: str, fmt: str = "short", style: str = "3d-pixar",
                language: str = "en", voice: str | None = None,
                factcheck_mode: str | None = None, voice_language: str | None = None,
                description_language: str | None = None) -> Project:
    get_format(fmt)
    get_style(style)
    mode = factcheck_mode or get_settings().factcheck_mode
    if mode not in ("auto", "off", "quick", "thorough", "strict"):
        raise ValueError("factcheck must be one of: auto, off, quick, thorough, strict")
    p = Project(id=uuid.uuid4().hex[:12], topic=topic.strip(), format=fmt, style=style,
                language=language, voice=voice, factcheck_mode=mode,
                voice_language=voice_language or language,
                description_language=description_language or language)
    save(p)
    return p


# ---------------- steps ----------------

def prepare_script(project: Project, progress: Progress = _noop) -> Project:
    """Research the web -> write the script from sources -> fact-check and auto-fix."""
    from ..research import factcheck as fc

    project.status, project.error = "scripting", None
    notes = None
    progress(1, "Planning research")
    try:
        notes = fc.research(project, on_event=lambda m: progress(3, m))
    except Exception as e:  # noqa: BLE001 - research is best-effort; never block writing
        log.warning("research failed, writing without sources: %s", e)
        progress(3, "Web research unavailable, writing from the AI's knowledge")
    save(project)

    progress(5, "Writing the script" + (" from verified sources" if notes else ""))
    script.write_script(project, research_notes=notes, on_event=lambda m: progress(6, m))
    save(project)

    if fc.effective_mode(project) != "off":
        progress(7, "Fact-checking the script on the web")
        try:
            fc.factcheck(project, on_event=lambda m: progress(8, m))
        except Exception as e:  # noqa: BLE001
            log.warning("fact-check failed: %s", e)
            progress(8, f"Fact-check could not run: {e}")
    project.status = "script_ready"
    save(project)
    bad = sum(c.verdict == "contradicted" for c in project.claims)
    ok = sum(c.verdict == "supported" for c in project.claims)
    summary = f", fact-check: {ok} verified, {bad} corrected" if project.claims else ""
    progress(10, f"Script ready: {len(project.scenes)} scenes ({project.llm_used}){summary}")
    return project


def _voice(project: Project, work: Path, progress: Progress) -> None:
    voice_lang = project.voice_language or project.language

    def one(scene):
        if scene.audio_path and Path(scene.audio_path).exists() and scene.duration:
            return  # already voiced and unchanged (re-render after edits)
        text = scene.spoken_text or scene.narration
        res = tts.synthesize(text, work / f"voice_{scene.index:03d}.wav",
                             language=voice_lang, voice=project.voice)
        scene.audio_path = str(res.path)
        scene.duration = res.duration
        if scene.spoken_text:  # translated speech: time the on-screen (script-language) words
            scene.words = captions.estimate_words(scene.narration, res.duration)
        else:
            scene.words = res.words or captions.whisper_words(res.path, voice_lang) \
                or captions.estimate_words(scene.narration, res.duration)

    done = 0
    with ThreadPoolExecutor(max_workers=2) as ex:
        for _ in ex.map(one, project.scenes):
            done += 1
            progress(10 + 20 * done / len(project.scenes), f"Voiceover {done}/{len(project.scenes)}")


def _choose_source(project: Project) -> str:
    s = get_settings()
    if s.visual_source in ("stock", "ai"):
        pref = s.visual_source
    else:
        pref = get_style(project.style).get("prefer", "ai")
    return "stock" if pref == "stock" and stock.available() else "ai"


def _visuals(project: Project, work: Path, w: int, h: int, progress: Progress) -> list[Path]:
    """Fetch/generate one visual per scene, then render it to a clip of the right length."""
    style = get_style(project.style)
    seed = int(hashlib.sha256(project.id.encode()).hexdigest()[:8], 16) % 1_000_000
    source = _choose_source(project)
    used: set[str] = set()

    def fetch(scene):
        if scene.visual_path and Path(scene.visual_path).exists():
            return  # already chosen (e.g. user picked a replacement in the editor)
        order = [source, "ai" if source == "stock" else "stock"]
        for src in order:
            try:
                if src == "stock":
                    if not stock.available():
                        continue
                    res = stock.find(scene.stock_query, w, h, scene.duration, used)
                    if res:
                        scene.visual_path, scene.visual_is_video = str(res[0]), res[1]
                        scene.visual_source = "stock"
                        return
                else:
                    p = ai_image.generate(scene.visual_prompt, style, w, h, seed,
                                          on_wait=lambda m: progress(30, m))
                    scene.visual_path, scene.visual_is_video, scene.visual_source = str(p), False, "ai"
                    return
            except Exception as e:  # noqa: BLE001
                log.warning("visual %s failed for scene %d: %s", src, scene.index, e)
        scene.visual_path = None  # filled from a neighbouring scene below

    done = 0
    workers = 4 if source == "stock" else 2  # be gentle with the free image service
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for _ in ex.map(fetch, project.scenes):
            done += 1
            progress(30 + 25 * done / len(project.scenes), f"Visuals {done}/{len(project.scenes)}")

    _fill_missing_visuals(project, work, w, h)
    fps = get_settings().fps
    use_xfade = render.uses_xfade(project)
    clips: list[Path] = []
    cams = motion.CAMERAS
    for i, scene in enumerate(project.scenes):
        out = work / f"clip_{i:03d}.mp4"
        length = render.clip_length(project, i, use_xfade)
        if scene.visual_is_video:
            motion.prepare_video(Path(scene.visual_path), out, w, h, length, fps)
        else:
            scene.camera = motion.render_still(Path(scene.visual_path), out, w, h, length, fps,
                                               camera=scene.camera or cams[i % len(cams)])
        clips.append(out)
        progress(55 + 25 * (i + 1) / len(project.scenes), f"Animating scene {i + 1}/{len(project.scenes)}")
    return clips


def _fill_missing_visuals(project: Project, work: Path, w: int, h: int) -> None:
    """If every provider failed for a scene, reuse the nearest good visual (a different camera
    move makes it look intentional). Only if nothing worked at all use a gradient card."""
    good = [s for s in project.scenes if s.visual_path]
    for scene in project.scenes:
        if scene.visual_path:
            continue
        if good:
            near = min(good, key=lambda g: abs(g.index - scene.index))
            scene.visual_path, scene.visual_is_video = near.visual_path, near.visual_is_video
            scene.visual_source = near.visual_source
        else:
            ph = ai_image.placeholder(w, h, work / f"placeholder_{scene.index:03d}.png")
            scene.visual_path, scene.visual_is_video, scene.visual_source = str(ph), False, "ai"


def produce(project: Project, progress: Progress = _noop) -> Project:
    from ..research.factcheck import blocking_issues

    blockers = blocking_issues(project)
    if blockers:
        raise RuntimeError(f"Strict fact-check: {len(blockers)} incorrect claim(s) must be fixed or "
                           "removed before rendering (see the Fact-check panel).")
    fmt = get_format(project.format)
    w, h = fmt["width"], fmt["height"]
    work = project_dir(project.id)
    project.status = "producing"
    save(project)

    from . import translate
    translate.ensure_spoken(project, progress)
    save(project)
    _voice(project, work, progress)
    save(project)
    clips = _visuals(project, work, w, h, progress)
    save(project)

    progress(81, "Captions and music")
    overlay = captions.render_caption_track(project, w, h, fmt.get("captions", "word"),
                                            work / "captions.mov", get_settings().fps)
    total = sum(s.duration for s in project.scenes)
    project.music_path = str(music.get_music(project.music_mood, total, work))
    voice = render.concat_voice(project, work / "voice.wav")

    progress(85, "Rendering final video")
    out = work / f"{_slug(project.title) or 'video'}.mp4"
    render.assemble(project, clips, voice, Path(project.music_path), overlay, out, w, h, get_settings().fps)
    project.output_path = str(out)

    progress(97, "Thumbnail and metadata")
    project.thumbnail_path = str(make_thumbnail(project, work / "thumbnail.jpg", vertical=h > w))
    (work / "metadata.json").write_text(json.dumps({
        "title": project.title, "description": _description(project),
        "sources": [s.model_dump() for s in project.sources],
        "claims": [c.model_dump() for c in project.claims],
        "hashtags": project.hashtags}, indent=2, ensure_ascii=False))
    project.status = "done"
    save(project)
    progress(100, "Done")
    return project


def generate(project: Project, progress: Progress = _noop) -> Project:
    try:
        prepare_script(project, progress)
        return produce(project, progress)
    except Exception as e:
        project.status, project.error = "error", str(e)
        save(project)
        raise


def _description(p: Project) -> str:
    from ..research.factcheck import sources_text

    parts = [p.description]
    if p.disclaimer:
        parts.append(p.disclaimer)
    src = sources_text(p)
    if src:
        parts.append(src)
    parts.append(" ".join(f"#{t}" for t in p.hashtags))
    return "\n\n".join(x for x in parts if x).strip()


def _slug(s: str) -> str:
    import re
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]
