"""Offline unit tests (no network, no API keys)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image


@pytest.fixture(autouse=True)
def tmp_data(tmp_path, monkeypatch):
    monkeypatch.setenv("REELFORGE_DATA_DIR", str(tmp_path / "data"))
    from engine.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_extract_json_handles_fences_and_chatter():
    from engine.llm.router import extract_json

    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('Sure! Here it is: {"a": {"b": 2}} hope it helps') == {"a": {"b": 2}}
    # free models sometimes append a second object or trailing text ("Extra data")
    assert extract_json('{"a": 1}\n{"a": 2}') == {"a": 1}
    assert extract_json('{"a": 1} {"note": "done"} trailing') == {"a": 1}


def test_parse_chain_and_unknown_provider():
    from engine.llm.providers import parse_chain

    t = parse_chain("groq, gemini:gemini-2.5-pro ,pollinations")
    assert [str(x) for x in t] == ["groq:llama-3.3-70b-versatile", "gemini:gemini-2.5-pro",
                                   "pollinations:openai"]
    with pytest.raises(ValueError):
        parse_chain("nope")


def test_script_schema_rejects_blank_scenes():
    from pydantic import ValidationError

    from engine.pipeline.schema import ScriptDraft

    good = {"title": "T", "description": "D", "hashtags": ["a"], "music_mood": "calm",
            "scenes": [{"narration": "One.", "visual_prompt": "p", "stock_query": "q"}] * 2}
    assert len(ScriptDraft.model_validate(good).scenes) == 2
    bad = json.loads(json.dumps(good))
    bad["scenes"][0]["narration"] = "  "
    with pytest.raises(ValidationError):
        ScriptDraft.model_validate(bad)


def test_estimate_words_is_ordered_and_within_duration():
    from engine.pipeline.captions import estimate_words

    words = estimate_words("Octopuses have three hearts, and blue blood.", 4.0)
    assert [w.text for w in words][0] == "Octopuses"
    assert all(a.end <= b.start + 1e-6 for a, b in zip(words, words[1:]))
    assert words[-1].end <= 4.0


def _project(n=3, dur=2.0):
    from engine.pipeline.captions import estimate_words
    from engine.pipeline.schema import Project, Scene

    scenes = []
    for i in range(n):
        text = f"Scene number {i} says hello world."
        scenes.append(Scene(index=i, narration=text, visual_prompt="p", stock_query="q",
                            duration=dur, words=estimate_words(text, dur)))
    return Project(id="t", topic="t", format="short", style="3d-pixar", scenes=scenes)


def test_caption_track_word_and_line_modes(tmp_path):
    from engine import ffmpeg
    from engine.pipeline.captions import render_caption_track

    p = _project()
    word = render_caption_track(p, 360, 640, "word", tmp_path / "w.mov", 30)
    line = render_caption_track(p, 640, 360, "line", tmp_path / "l.mov", 30)
    assert abs(ffmpeg.probe_duration(word) - sum(s.duration for s in p.scenes)) < 0.2
    assert ffmpeg.has_video_stream(line)


def test_telugu_captions_render_with_bundled_font(tmp_path):
    """Telugu captions must draw real glyphs (regression: libass drew dotted circles)."""
    from PIL import Image

    from engine.languages import font_file
    from engine.pipeline.captions import _draw_caption
    from engine.pipeline.schema import Word
    from engine.config import FONTS_DIR

    out = tmp_path / "te.png"
    words = [Word(text="ఆక్టోపస్", start=0, end=1), Word(text="మూడు", start=1, end=2)]
    _draw_caption(words, 0, 540, 960, "word", FONTS_DIR / font_file("te"), out)
    img = Image.open(out).convert("RGBA")
    assert img.getbbox() is not None  # something drawn
    assert (FONTS_DIR / font_file("te")).exists()


def test_trust_rank_prefers_reference_sites():
    from engine.research.search import trust_rank

    assert trust_rank("https://en.wikipedia.org/wiki/Octopus") == 0
    assert trust_rank("https://www.nasa.gov/x") == 0
    assert trust_rank("https://random-blog.example/post") == 3
    assert trust_rank("https://www.pinterest.com/pin/1") == 9


def test_best_passages_picks_relevant_text():
    from engine.research.search import best_passages

    text = ("Cats are mammals that purr and sleep a lot during the day.\n\n"
            "The Eiffel Tower was completed in 1889 for the World's Fair in Paris, France.\n\n"
            "Bananas are berries, botanically speaking, which surprises many people.")
    assert "1889" in best_passages(text, "When was the Eiffel Tower completed?", k=1)[0]


def test_music_bed_has_requested_length(tmp_path):
    from engine import ffmpeg
    from engine.pipeline.music import synthesize_bed

    out = synthesize_bed("upbeat", 6.0, tmp_path / "bed.wav", seed=1)
    assert abs(ffmpeg.probe_duration(out) - 6.0) < 0.1


def test_motion_renders_exact_duration(tmp_path):
    from engine import ffmpeg
    from engine.pipeline.visuals import motion

    img = (np.random.default_rng(0).random((320, 180, 3)) * 255).astype("uint8")
    Image.fromarray(img).save(tmp_path / "i.png")
    cam = motion.render_still(tmp_path / "i.png", tmp_path / "c.mp4", 180, 320, 1.0, 30, "orbit")
    assert cam.startswith("orbit")
    assert abs(ffmpeg.probe_duration(tmp_path / "c.mp4") - 1.0) < 0.1


def test_assemble_full_video(tmp_path):
    """Clips + voice + music + captions -> one MP4 of the summed scene length."""
    import soundfile as sf

    from engine import ffmpeg
    from engine.pipeline import render
    from engine.pipeline.captions import render_caption_track
    from engine.pipeline.music import synthesize_bed
    from engine.pipeline.visuals import motion

    p = _project(3, 1.5)
    clips = []
    for i, s in enumerate(p.scenes):
        wav = tmp_path / f"v{i}.wav"
        sf.write(wav, np.sin(np.linspace(0, 440 * 2 * np.pi * s.duration, int(24000 * s.duration))) * 0.3, 24000)
        s.audio_path = str(wav)
        Image.fromarray(np.full((320, 180, 3), 60 * i, "uint8")).save(tmp_path / f"i{i}.png")
        out = tmp_path / f"c{i}.mp4"
        motion.render_still(tmp_path / f"i{i}.png", out, 180, 320,
                            render.clip_length(p, i, render.uses_xfade(p)), 30, "float", use_depth=False)
        clips.append(out)
    overlay = render_caption_track(p, 180, 320, "word", tmp_path / "caps.mov", 30)
    voice = render.concat_voice(p, tmp_path / "voice.wav")
    music = synthesize_bed("calm", 5.0, tmp_path / "m.wav")
    out = render.assemble(p, clips, voice, music, overlay, tmp_path / "final.mp4", 180, 320, 30)
    assert abs(ffmpeg.probe_duration(out) - 4.5) < 0.15
    assert ffmpeg.has_video_stream(out)


def test_factcheck_autofix_and_strict_blocking(monkeypatch):
    """Planted error gets corrected; strict mode blocks rendering while a wrong claim is open."""
    from engine.pipeline.schema import (ClaimDraft, ClaimList, Project, Scene, SceneRewrite,
                                        VerdictDraft)
    from engine.research import factcheck as fc
    from engine.research.search import SearchResult

    p = Project(id="t", topic="Paris", format="short", style="cinematic", category="facts",
                factcheck_mode="thorough",
                scenes=[Scene(index=0, narration="The Eiffel Tower was completed in 1925.",
                              visual_prompt="x", stock_query="x"),
                        Scene(index=1, narration="Paris is the capital of France.",
                              visual_prompt="x", stock_query="x")])

    def fake_chat(system, user, schema, **kw):
        if schema is ClaimList:
            return ClaimList(claims=[
                ClaimDraft(scene_index=0, claim="The Eiffel Tower was completed in 1925.", search_query="eiffel", importance=3),
                ClaimDraft(scene_index=1, claim="Paris is the capital of France.", search_query="paris", importance=2)]), "fake"
        if schema is VerdictDraft:
            if "1925" in user:
                return VerdictDraft(verdict="contradicted", evidence="completed in 1889", source_id=1,
                                    correction="It was completed in 1889."), "fake"
            return VerdictDraft(verdict="supported", evidence="Paris is the capital", source_id=1), "fake"
        if schema is SceneRewrite:
            return SceneRewrite(narration="The Eiffel Tower was completed in 1889."), "fake"
        raise AssertionError(schema)

    monkeypatch.setattr(fc, "chat_json", fake_chat)
    monkeypatch.setattr(fc.search, "search", lambda q, n=8, language="en": [
        SearchResult("Eiffel Tower", "https://en.wikipedia.org/wiki/Eiffel_Tower", "completed in 1889")])
    monkeypatch.setattr(fc.search, "fetch_text", lambda url, max_chars=20000: "The tower was completed in 1889. Paris is the capital of France.")

    fc.factcheck(p)
    verdicts = {c.scene_index: (c.verdict, c.status) for c in p.claims}
    assert verdicts == {0: ("contradicted", "fixed"), 1: ("supported", "open")}
    assert "1889" in p.scenes[0].narration and p.scenes[0].audio_path is None
    assert "wikipedia.org" in fc.sources_text(p)

    # strict mode: an unresolved wrong claim blocks rendering
    p.factcheck_mode = "strict"
    p.claims[0].status = "open"
    assert len(fc.blocking_issues(p)) == 1
    p.claims[0].status = "removed"
    assert fc.blocking_issues(p) == []


def test_auto_mode_downgrades_without_fast_keys(monkeypatch):
    from engine.pipeline.schema import Project
    from engine.research import factcheck as fc

    p = Project(id="t", topic="x", format="short", style="anime", category="science")
    monkeypatch.setattr("engine.llm.router.only_slow_providers", lambda s=None: True)
    assert fc.effective_mode(p) == "quick"
    monkeypatch.setattr("engine.llm.router.only_slow_providers", lambda s=None: False)
    assert fc.effective_mode(p) == "thorough"
    p.category = "story"
    assert fc.effective_mode(p) == "off"
