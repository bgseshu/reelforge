"""Free web search + page reading for research and fact-checking.

Search providers (first that returns results wins):
  searxng    self-hosted SearXNG (free, unlimited; set REELFORGE_SEARXNG_URL)
  duckduckgo DuckDuckGo via the `ddgs` library (free, no key)
  wikipedia  Wikipedia search API (free, official)
  brave      Brave Search API (optional free-tier key)
Pages are fetched and cleaned to plain text locally with trafilatura.
Everything is cached in SQLite, so repeated queries cost nothing.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import sqlite3
import threading
import time
from dataclasses import asdict, dataclass
from urllib.parse import urlparse

import httpx

from ..config import get_settings

log = logging.getLogger(__name__)
UA = {"User-Agent": "Mozilla/5.0 (compatible; ReelForge/0.1; research bot)"}

# Lower = more trustworthy; used to rank sources when choosing what to read.
TRUSTED = {
    "wikipedia.org": 0, "britannica.com": 0, "nature.com": 0, "science.org": 0, "nih.gov": 0,
    "nasa.gov": 0, "who.int": 0, "cdc.gov": 0, "noaa.gov": 0, "smithsonianmag.com": 1,
    "nationalgeographic.com": 1, "bbc.com": 1, "bbc.co.uk": 1, "reuters.com": 1, "apnews.com": 1,
    "sciencefocus.com": 1, "scientificamerican.com": 1, "newscientist.com": 1, "nytimes.com": 1,
    "theguardian.com": 1, "edu": 1, "gov": 1,
}
LOW_QUALITY = ("pinterest.", "facebook.", "instagram.", "tiktok.", "quora.", "reddit.", "youtube.")


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str

    @property
    def domain(self) -> str:
        return urlparse(self.url).netloc.lower().removeprefix("www.")


def trust_rank(url: str) -> int:
    d = urlparse(url).netloc.lower().removeprefix("www.")
    if any(b in d for b in LOW_QUALITY):
        return 9
    for k, v in TRUSTED.items():
        if d == k or d.endswith("." + k) or d.endswith("." + k.split(".")[-1]) and k in ("edu", "gov"):
            return v
    return 3


# ---------------- cache ----------------

_db_lock = threading.Lock()


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(get_settings().cache_dir / "research.sqlite", check_same_thread=False)
    con.execute("CREATE TABLE IF NOT EXISTS cache (k TEXT PRIMARY KEY, v TEXT, t REAL)")
    return con


def _cached(kind: str, key: str, ttl_days: float, compute):
    k = kind + ":" + hashlib.sha256(key.encode()).hexdigest()
    with _db_lock:
        con = _db()
        row = con.execute("SELECT v, t FROM cache WHERE k=?", (k,)).fetchone()
        con.close()
    if row and time.time() - row[1] < ttl_days * 86400:
        return json.loads(row[0])
    val = compute()
    if val:  # do not cache failures
        with _db_lock:
            con = _db()
            con.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)", (k, json.dumps(val), time.time()))
            con.commit()
            con.close()
    return val


# ---------------- search providers ----------------

def _searxng(q: str, n: int) -> list[dict]:
    base = get_settings().searxng_url
    if not base:
        return []
    r = httpx.get(base.rstrip("/") + "/search", params={"q": q, "format": "json"}, headers=UA, timeout=20)
    r.raise_for_status()
    return [{"title": x.get("title", ""), "url": x["url"], "snippet": x.get("content", "")}
            for x in r.json().get("results", [])[:n]]


def _duckduckgo(q: str, n: int) -> list[dict]:
    from ddgs import DDGS

    return [{"title": x.get("title", ""), "url": x["href"], "snippet": x.get("body", "")}
            for x in DDGS(timeout=15).text(q, max_results=n)]


def _wikipedia(q: str, n: int, lang: str = "en") -> list[dict]:
    r = httpx.get(f"https://{lang}.wikipedia.org/w/api.php", headers=UA, timeout=15, params={
        "action": "query", "list": "search", "srsearch": q, "format": "json", "srlimit": min(n, 5)})
    r.raise_for_status()
    out = []
    for x in r.json().get("query", {}).get("search", []):
        title = x["title"]
        out.append({"title": title, "url": f"https://{lang}.wikipedia.org/wiki/{title.replace(' ', '_')}",
                    "snippet": re.sub(r"<[^>]+>", "", x.get("snippet", ""))})
    return out


def _brave(q: str, n: int) -> list[dict]:
    key = get_settings().key("brave_api_key")
    if not key:
        return []
    r = httpx.get("https://api.search.brave.com/res/v1/web/search", params={"q": q, "count": n},
                  headers={"X-Subscription-Token": key, "Accept": "application/json"}, timeout=20)
    r.raise_for_status()
    return [{"title": x["title"], "url": x["url"], "snippet": x.get("description", "")}
            for x in r.json().get("web", {}).get("results", [])]


def search(query: str, n: int = 8, language: str = "en") -> list[SearchResult]:
    def compute():
        merged: dict[str, dict] = {}
        for fn in (_searxng, _brave, _duckduckgo):
            try:
                for r in fn(query, n):
                    merged.setdefault(r["url"], r)
                if len(merged) >= n:
                    break
            except Exception as e:  # noqa: BLE001 - try the next provider
                log.info("search provider %s failed: %s", fn.__name__, e)
        try:  # always mix in Wikipedia: reliable for names, dates and numbers
            for r in _wikipedia(query, 3, language):
                merged.setdefault(r["url"], r)
        except Exception as e:  # noqa: BLE001
            log.info("wikipedia search failed: %s", e)
        return list(merged.values())

    rows = _cached("search", f"{language}|{query}", 7, compute) or []
    results = [SearchResult(**r) for r in rows]
    results.sort(key=lambda r: trust_rank(r.url))
    return [r for r in results if trust_rank(r.url) < 9][:n]


# ---------------- page reading ----------------

def fetch_text(url: str, max_chars: int = 20000) -> str:
    def compute():
        if "wikipedia.org/wiki/" in url:
            return _wikipedia_extract(url)
        try:
            r = httpx.get(url, headers=UA, timeout=20, follow_redirects=True)
            if r.status_code != 200 or "html" not in r.headers.get("content-type", "html"):
                return ""
            import trafilatura

            return trafilatura.extract(r.text, include_comments=False, include_tables=True) or ""
        except Exception as e:  # noqa: BLE001
            log.info("fetch failed %s: %s", url, e)
            return ""

    return (_cached("page", url, 30, compute) or "")[:max_chars]


def _wikipedia_extract(url: str) -> str:
    m = re.match(r"https?://(\w+)\.wikipedia\.org/wiki/(.+)", url)
    if not m:
        return ""
    lang, title = m.groups()
    r = httpx.get(f"https://{lang}.wikipedia.org/w/api.php", headers=UA, timeout=20, params={
        "action": "query", "prop": "extracts", "explaintext": 1, "titles": title.replace("_", " "),
        "format": "json", "redirects": 1})
    pages = r.json().get("query", {}).get("pages", {})
    return next(iter(pages.values()), {}).get("extract", "")


def best_passages(text: str, query: str, k: int = 4, size: int = 700) -> list[str]:
    """Pick the k paragraphs of `text` that share the most words with `query`."""
    words = {w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2}
    nums = set(re.findall(r"\d[\d,.]*", query))
    paras = [p.strip() for p in re.split(r"\n\s*\n|\n", text) if len(p.strip()) > 60]
    chunks: list[str] = []
    for p in paras:  # split long paragraphs
        chunks += [p[i:i + size] for i in range(0, len(p), size)]

    def score(c: str) -> float:
        cw = set(re.findall(r"[a-z0-9]+", c.lower()))
        return len(words & cw) + 2 * sum(1 for n in nums if n in c)

    return sorted(chunks, key=score, reverse=True)[:k]


def as_dict(r: SearchResult) -> dict:
    return asdict(r)
