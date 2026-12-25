"""Data models shared by the pipeline, the API and the UI."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

MusicMood = Literal["upbeat", "calm", "epic", "mysterious", "inspiring", "dark", "playful", "emotional"]


# ---------- What the LLM must return ----------

class SceneDraft(BaseModel):
    narration: str = Field(description="Exact words the narrator says in this scene (1-3 sentences).")
    visual_prompt: str = Field(description="Detailed description of the image for this scene: subject, setting, action, composition. No text in the image.")
    stock_query: str = Field(description="2-4 word stock footage search query, e.g. 'octopus underwater'.")

    @field_validator("narration", "visual_prompt", "stock_query")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be empty")
        return v


class ScriptDraft(BaseModel):
    title: str = Field(description="Catchy video title, under 70 characters.")
    description: str = Field(description="2-3 sentence video description for the upload page.")
    hashtags: list[str] = Field(description="5-10 relevant hashtags without the # sign.")
    music_mood: MusicMood
    scenes: list[SceneDraft] = Field(min_length=2)


class ChapterPlan(BaseModel):
    title: str
    key_points: list[str] = Field(min_length=1)


class OutlineDraft(BaseModel):
    title: str
    description: str
    hashtags: list[str]
    music_mood: MusicMood
    chapters: list[ChapterPlan] = Field(min_length=2)


class ChapterScenes(BaseModel):
    scenes: list[SceneDraft] = Field(min_length=1)


# ---------- Research & fact-check (LLM outputs) ----------

Category = Literal["facts", "history", "science", "health", "finance", "legal", "news",
                   "how-to", "story", "opinion", "other"]


class ResearchPlan(BaseModel):
    category: Category
    queries: list[str] = Field(min_length=1, max_length=6, description="Web search queries")


class NoteFact(BaseModel):
    fact: str = Field(description="One precise, verifiable fact taken from the sources")
    source_ids: list[int] = Field(min_length=1)


class ResearchNotes(BaseModel):
    facts: list[NoteFact]


class ClaimDraft(BaseModel):
    scene_index: int
    claim: str = Field(description="The checkable claim, rewritten as a standalone sentence")
    search_query: str = Field(description="Best web search query to verify it")
    importance: int = Field(ge=1, le=3, description="3 = central number/date/name, 1 = minor")


class ClaimList(BaseModel):
    claims: list[ClaimDraft]


class VerdictDraft(BaseModel):
    verdict: Literal["supported", "contradicted", "unverified"]
    evidence: str = Field(description="Short exact quote from a source that decides it, or empty")
    source_id: int | None = Field(default=None, description="Which numbered source the quote is from")
    correction: str | None = Field(default=None, description="If contradicted: the correct fact")


class SceneRewrite(BaseModel):
    narration: str


# ---------- The project the engine works on ----------

class Source(BaseModel):
    id: int
    title: str
    url: str


class Claim(BaseModel):
    id: int
    scene_index: int
    claim: str
    importance: int = 2
    verdict: Literal["supported", "contradicted", "unverified", "pending"] = "pending"
    evidence: str = ""
    source_url: str | None = None
    source_title: str | None = None
    correction: str | None = None
    status: Literal["open", "fixed", "accepted", "removed", "softened"] = "open"
    original_narration: str | None = None


class Word(BaseModel):
    text: str
    start: float
    end: float


class Scene(BaseModel):
    index: int
    narration: str
    visual_prompt: str
    stock_query: str
    chapter: str | None = None
    spoken_text: str | None = None  # narration translated into the voice language, if different
    visual_source: Literal["ai", "stock"] | None = None
    visual_path: str | None = None       # image or video file
    visual_is_video: bool = False
    camera: str | None = None             # motion preset used for stills
    audio_path: str | None = None
    duration: float = 0.0
    words: list[Word] = []


class Project(BaseModel):
    id: str
    topic: str
    format: str
    style: str
    language: str = "en"             # script & captions language
    voice_language: str | None = None  # spoken language (defaults to language)
    description_language: str | None = None  # title/description/hashtags language
    voice: str | None = None
    title: str = ""
    description: str = ""
    hashtags: list[str] = []
    music_mood: str = "calm"
    music_path: str | None = None
    scenes: list[Scene] = []
    llm_used: str | None = None
    output_path: str | None = None
    thumbnail_path: str | None = None
    category: str | None = None
    factcheck_mode: str = "auto"   # auto | off | quick | thorough | strict
    sources: list[Source] = []
    claims: list[Claim] = []
    disclaimer: str | None = None
    status: str = "new"
    error: str | None = None

    @property
    def full_script(self) -> str:
        return "\n".join(s.narration for s in self.scenes)


class TranslatedNarrations(BaseModel):
    narrations: list[str] = Field(description="The translated narration lines, in the same order and count.")
