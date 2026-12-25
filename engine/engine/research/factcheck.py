"""Web research before writing + fact-checking after writing.

research(): topic -> category + search queries -> read the most trustworthy pages
            -> numbered research notes the script must be based on.
factcheck(): script -> checkable claims -> search + read evidence per claim
            -> Supported / Contradicted / Unverified with quote + source
            -> auto-fix contradicted claims, soften/remove unverified ones (strict).

Honest limit: this sharply reduces wrong content, but the judge is still an AI and
websites can be wrong, so it can't guarantee 100% accuracy.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from ..llm import chat_json
from ..pipeline.schema import (Claim, ClaimList, Project, ResearchNotes, ResearchPlan, SceneRewrite,
                               Source, VerdictDraft)
from . import search

log = logging.getLogger(__name__)

FACTUAL = {"facts", "history", "science", "health", "finance", "legal", "news", "how-to", "other"}
DISCLAIMER = {
    "health": "This video is for information only and is not medical advice. Talk to a qualified professional.",
    "finance": "This video is for information only and is not financial advice.",
    "legal": "This video is for information only and is not legal advice.",
}


def effective_mode(project: Project) -> str:
    """Resolve 'auto': thorough for factual topics, off for stories/opinion.
    With only the rate-limited keyless AI, 'auto' uses 'quick' (top 5 claims) to stay fast."""
    from ..llm.router import only_slow_providers

    mode = project.factcheck_mode
    if mode != "auto":
        return mode
    if (project.category or "facts") not in FACTUAL:
        return "off"
    return "quick" if only_slow_providers() else "thorough"


# ---------------- research ----------------

def research(project: Project, on_event=None) -> str | None:
    plan, _ = chat_json(
        "You plan web research for a video script. Classify the topic and write 3-5 diverse, "
        "specific search queries that would find authoritative facts about it.",
        f"Topic: {project.topic}\nLanguage: {project.language}", ResearchPlan, temperature=0.2)
    project.category = plan.category
    project.disclaimer = DISCLAIMER.get(plan.category)
    if effective_mode(project) == "off":
        return None

    if on_event:
        on_event(f"Researching the web ({len(plan.queries)} searches)")
    seen: dict[str, search.SearchResult] = {}
    with ThreadPoolExecutor(max_workers=3) as ex:
        for results in ex.map(lambda q: search.search(q, 6, project.language), plan.queries):
            for r in results[:4]:
                seen.setdefault(r.url, r)
    ranked = sorted(seen.values(), key=lambda r: search.trust_rank(r.url))[:8]

    with ThreadPoolExecutor(max_workers=4) as ex:
        texts = list(ex.map(search.fetch_text, [r.url for r in ranked]))
    blocks, sources = [], []
    for r, text in zip(ranked, texts):
        if len(text) < 300:
            continue
        sid = len(sources) + 1
        sources.append(Source(id=sid, title=r.title or r.domain, url=r.url))
        passages = search.best_passages(text, project.topic + " " + " ".join(plan.queries), k=4)
        blocks.append(f"[{sid}] {r.title} ({r.domain})\n" + "\n".join(passages))
        if len(sources) >= 6:
            break
    if not sources:
        log.warning("research found no readable sources")
        return None

    if on_event:
        on_event(f"Reading {len(sources)} sources")
    notes, _ = chat_json(
        "Extract the most interesting, precise and verifiable facts about the topic from the numbered "
        "sources. Only include facts that are clearly stated in the sources; cite source numbers. "
        "Prefer surprising facts with concrete numbers, dates and names. 10-25 facts.",
        f"Topic: {project.topic}\n\nSources:\n\n" + "\n\n".join(blocks), ResearchNotes, temperature=0.1)
    project.sources = sources
    valid = {s.id for s in sources}
    lines = [f"- {f.fact} [{', '.join(str(i) for i in f.source_ids if i in valid)}]"
             for f in notes.facts if any(i in valid for i in f.source_ids)]
    return "\n".join(lines) or None


# ---------------- fact-check ----------------

def _check_claim(claim: Claim, query: str, language: str, two_sources: bool) -> Claim:
    results = search.search(query, 6, language)[:4]
    blocks, srcs = [], {}
    for r in results:
        text = search.fetch_text(r.url) or r.snippet
        if not text:
            continue
        sid = len(srcs) + 1
        srcs[sid] = r
        blocks.append(f"[{sid}] {r.title} ({r.domain})\n" + "\n".join(search.best_passages(text, claim.claim, k=3)))
        if len(srcs) >= (3 if two_sources else 2):
            break
    if not blocks:
        claim.verdict = "unverified"
        return claim
    v, _ = chat_json(
        "You are a meticulous fact-checker. Decide whether the CLAIM is supported by the numbered "
        "SOURCES. 'supported' = a source clearly states it (allow rounding and paraphrase). "
        "'contradicted' = a reliable source clearly states something incompatible; give the correct "
        "fact in `correction`. 'unverified' = the sources don't settle it. Quote the deciding sentence "
        "exactly in `evidence`. Judge only from the sources, not from memory.",
        f"CLAIM: {claim.claim}\n\nSOURCES:\n\n" + "\n\n".join(blocks), VerdictDraft, temperature=0.0)
    claim.verdict, claim.evidence, claim.correction = v.verdict, v.evidence[:500], v.correction
    src = srcs.get(v.source_id or 0) or (next(iter(srcs.values())) if srcs else None)
    if src:
        claim.source_url, claim.source_title = src.url, src.title
    return claim


def factcheck(project: Project, on_event=None) -> None:
    mode = effective_mode(project)
    if mode == "off" or not project.scenes:
        project.claims = []
        return
    script = "\n".join(f"[{s.index}] {s.narration}" for s in project.scenes)
    found, _ = chat_json(
        "List every checkable factual claim in this narration: numbers, dates, names, records "
        "('largest', 'first'), scientific/health statements, cause and effect. Skip opinions, "
        "jokes and calls to action. Rewrite each as a standalone sentence.",
        f"Topic: {project.topic}\n\nNarration by scene:\n{script}", ClaimList, temperature=0.0)
    drafts = [c for c in found.claims if 0 <= c.scene_index < len(project.scenes)]
    if mode == "quick":
        drafts = sorted(drafts, key=lambda c: -c.importance)[:5]
    drafts = drafts[:25]

    claims = [Claim(id=i, scene_index=c.scene_index, claim=c.claim, importance=c.importance)
              for i, c in enumerate(drafts)]
    two = mode in ("thorough", "strict") or project.category in ("health", "finance", "legal")
    done = 0

    def run(pair):
        claim, d = pair
        try:
            return _check_claim(claim, d.search_query, project.language, two)
        except Exception as e:  # noqa: BLE001
            log.warning("fact-check failed for %r: %s", claim.claim, e)
            claim.verdict = "unverified"
            return claim

    with ThreadPoolExecutor(max_workers=3) as ex:  # LLM calls are serialised for keyless providers
        for _ in ex.map(run, zip(claims, drafts)):
            done += 1
            if on_event:
                on_event(f"Fact-checking claim {done}/{len(claims)}")
    project.claims = claims
    auto_fix(project, strict=(mode == "strict"), on_event=on_event)


def auto_fix(project: Project, strict: bool = False, on_event=None) -> None:
    """Rewrite scenes with contradicted claims; in strict mode also soften unverified ones."""
    for claim in project.claims:
        if claim.status != "open":
            continue
        fix_needed = claim.verdict == "contradicted" and claim.correction
        soften = strict and claim.verdict == "unverified" and claim.importance >= 2
        if not (fix_needed or soften):
            continue
        scene = project.scenes[claim.scene_index]
        if fix_needed:
            instr = (f"This sentence contains a factual error: '{claim.claim}'. The correct fact is: "
                     f"'{claim.correction}'. Rewrite the narration so it states the correct fact.")
        else:
            instr = (f"This claim could not be verified: '{claim.claim}'. Rewrite the narration so it "
                     "no longer states it as fact (remove it, or hedge with 'reportedly' / 'some say').")
        try:
            out, _ = chat_json(
                "You minimally edit voice-over narration. Keep the length, tone and everything else; "
                "change only what is needed. Return the full new narration for this scene.",
                f"{instr}\n\nCurrent narration:\n{scene.narration}", SceneRewrite, temperature=0.2)
        except Exception as e:  # noqa: BLE001
            log.warning("auto-fix failed: %s", e)
            continue
        claim.original_narration = scene.narration
        scene.narration = out.narration.strip()
        scene.audio_path, scene.duration, scene.words = None, 0.0, []
        claim.status = "fixed" if fix_needed else "softened"
        if on_event:
            on_event(f"Fixed scene {scene.index + 1}: {claim.claim[:50]}")


def blocking_issues(project: Project) -> list[Claim]:
    """Claims that must be resolved before rendering (strict mode only)."""
    if effective_mode(project) != "strict":
        return []
    return [c for c in project.claims if c.status == "open" and c.verdict == "contradicted"]


def sources_text(project: Project) -> str:
    urls: list[str] = []
    for c in project.claims:
        if c.verdict == "supported" and c.source_url and c.source_url not in urls:
            urls.append(c.source_url)
    for s in project.sources:
        if s.url not in urls:
            urls.append(s.url)
    return "Sources:\n" + "\n".join(f"- {u}" for u in urls[:10]) if urls else ""
