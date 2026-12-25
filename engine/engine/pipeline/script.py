"""Stage 1: write the script and plan visuals with an LLM."""

from __future__ import annotations

from ..llm import chat_json, load_prompt
from ..presets import get_format, get_style, words_per_second
from .schema import ChapterScenes, OutlineDraft, Project, Scene, ScriptDraft

LANGS = {"en": "English", "es": "Spanish", "hi": "Hindi", "fr": "French", "de": "German",
         "pt": "Portuguese", "it": "Italian", "ja": "Japanese", "zh": "Chinese", "ar": "Arabic"}


def _research_block(notes: str | None) -> str:
    if not notes:
        return ""
    return ("\n\nResearch notes (verified sources; base every fact on these and do not add "
            f"facts that are not supported by them):\n{notes}\n")


def _common(project: Project, fmt: dict, style: dict) -> str:
    lang = LANGS.get(project.language, project.language)
    return (f"Language of the narration: {lang}.\n"
            f"Visual style for every scene: {style['label']} ({style['suffix']}).\n"
            f"Format: {fmt['label']}. {fmt['guidance']}\n")


def write_script(project: Project, research_notes: str | None = None, on_event=None) -> Project:
    fmt = get_format(project.format)
    style = get_style(project.style)
    if fmt.get("long_form"):
        return _write_long(project, fmt, style, research_notes, on_event)

    wps = words_per_second()
    lo, hi = fmt["scenes"]
    words_lo, words_hi = int(fmt["min_seconds"] * wps), int(fmt["max_seconds"] * wps)
    user = (f"Topic: {project.topic}\n\n{_common(project, fmt, style)}"
            f"Length: {words_lo}-{words_hi} words of narration in total, split into {lo}-{hi} scenes."
            f"{_research_block(research_notes)}")
    draft, used = chat_json(load_prompt("script_system.md"), user, ScriptDraft, on_event=on_event)
    _apply(project, draft.title, draft.description, draft.hashtags, draft.music_mood, used)
    project.scenes = [Scene(index=i, **s.model_dump()) for i, s in enumerate(draft.scenes)]
    return project


def _write_long(project: Project, fmt: dict, style: dict, notes: str | None, on_event) -> Project:
    """Long videos: outline first, then each chapter separately (keeps free models on track)."""
    wps = words_per_second()
    target_words = int((fmt["min_seconds"] + fmt["max_seconds"]) / 2 * wps)
    system = load_prompt("script_system.md")
    outline_user = (f"Topic: {project.topic}\n\n{_common(project, fmt, style)}"
                    f"Plan a video of about {target_words} spoken words as 5-8 chapters. The first "
                    "chapter is the hook/intro and the last is the recap/outro. Give 2-5 key points "
                    f"per chapter.{_research_block(notes)}")
    outline, used = chat_json(system, outline_user, OutlineDraft, on_event=on_event)
    _apply(project, outline.title, outline.description, outline.hashtags, outline.music_mood, used)

    per_chapter = max(80, target_words // len(outline.chapters))
    toc = "\n".join(f"{i+1}. {c.title}" for i, c in enumerate(outline.chapters))
    scenes: list[Scene] = []
    for ci, ch in enumerate(outline.chapters):
        if on_event:
            on_event(f"Writing chapter {ci+1}/{len(outline.chapters)}: {ch.title}")
        user = (f"Video: {outline.title}\nAll chapters:\n{toc}\n\n{_common(project, fmt, style)}"
                f"Write ONLY chapter {ci+1}: '{ch.title}'. Cover: {'; '.join(ch.key_points)}.\n"
                f"About {per_chapter} words, as {max(3, per_chapter // 30)}-{max(4, per_chapter // 18)} "
                "scenes. Continue naturally from the previous chapter; do not re-introduce the video "
                f"unless this is chapter 1.{_research_block(notes)}")
        part, _ = chat_json(system, user, ChapterScenes, on_event=on_event)
        for s in part.scenes:
            scenes.append(Scene(index=len(scenes), chapter=ch.title, **s.model_dump()))
    project.scenes = scenes
    return project


def _apply(project: Project, title, description, hashtags, mood, used) -> None:
    project.title = title.strip()
    project.description = description.strip()
    project.hashtags = [h.lstrip("#").strip() for h in hashtags if h.strip()]
    project.music_mood = mood
    project.llm_used = used
