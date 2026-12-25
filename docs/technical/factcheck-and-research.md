# Research and fact-checking

Code: `engine/engine/research/`.

## Research (before writing)

1. LLM → `ResearchPlan {category, queries[3–5]}`. Category drives the mode (`auto` → thorough for facts/history/science/health/finance/legal/news/how-to; off for story/opinion) and disclaimers.
2. Search all queries (SearXNG → Brave → DuckDuckGo, always merged with Wikipedia), rank by a domain trust table, drop social/UGC sites.
3. Fetch up to 8 pages (Wikipedia via its API; others via trafilatura), keep 6 readable sources, select the most relevant passages per source (keyword/number overlap).
4. LLM → `ResearchNotes` (10–25 facts with source IDs, temperature 0.1). Only facts citing valid sources are passed to the script prompt, which instructs the writer not to add unsupported facts.

## Fact-check (after writing)

1. LLM → `ClaimList` (standalone claims, scene index, search query, importance 1–3). Quick mode keeps the top 5; max 25.
2. Per claim (3 threads): search, read 2–3 pages, LLM judge (temperature 0) → `supported | contradicted | unverified`, exact evidence quote, source id, correction.
3. `auto_fix`: contradicted + correction → minimal rewrite of that scene; strict mode also hedges/removes unverified importance ≥2 claims. Changed scenes are flagged for re-voicing.
4. `blocking_issues`: in strict mode, open contradicted claims block `produce()`.
5. Sources (supported-claim URLs first) + disclaimer are appended to the description and `metadata.json`.

## Caching

`<data>/cache/research.sqlite`: search results 7 days, pages 30 days. Failures are not cached.

## Free-only operation

Works without keys (DuckDuckGo + Wikipedia + keyless LLM), but the keyless LLM limit (~1 req/45 s) makes a thorough check slow; `auto` downgrades to `quick` when only keyless LLMs are available.

## Limits

Verdicts are LLM judgements over retrieved text: they can miss nuance, and sources can be wrong or outdated. The UI states this and exposes evidence and links for human review.
