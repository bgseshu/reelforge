"""Speak in a different language than the script: translate narration to the voice language.

Captions stay in the script language. Their timing is estimated across each scene's
spoken audio, because the translated speech has different words.
"""

from __future__ import annotations

from .. import languages
from ..llm import chat_json
from .schema import Project, TranslatedNarrations

CHUNK = 12  # scenes per translation request (keeps free models accurate)


def needs_translation(project: Project) -> bool:
    return (project.voice_language or project.language) != project.language


def ensure_spoken(project: Project, progress=None) -> None:
    """Make scene.spoken_text match the voice language (or clear it when no translation is needed)."""
    if not needs_translation(project):
        for s in project.scenes:
            if s.spoken_text is not None:
                s.spoken_text, s.audio_path, s.duration, s.words = None, None, 0.0, []
        return

    target = languages.name(project.voice_language)
    todo = [s for s in project.scenes if s.spoken_text is None]
    for start in range(0, len(todo), CHUNK):
        batch = todo[start:start + CHUNK]
        if progress:
            progress(9, f"Translating the narration to {target}")
        numbered = "\n".join(f"{i + 1}. {s.narration}" for i, s in enumerate(batch))
        out, _ = chat_json(
            "You translate video narration. Translate each numbered line into the target language "
            "naturally, as it would be spoken aloud. Keep the meaning, every fact and number, and the "
            "tone. Return exactly one translated line per input line, in the same order.",
            f"Target language: {target}\n\n{numbered}",
            TranslatedNarrations, temperature=0.2)
        if len(out.narrations) != len(batch):
            raise RuntimeError("The translation returned a different number of lines. Please try again.")
        for scene, text in zip(batch, out.narrations):
            text = text.strip()
            if scene.spoken_text != text:
                scene.spoken_text, scene.audio_path, scene.duration, scene.words = text, None, 0.0, []
