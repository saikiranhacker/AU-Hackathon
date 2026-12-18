"""Directory of real au.bank.in pages (title + URL) used to link customers to the right official page.

Most pages are not captured as answer sources (see real_snapshot/), but every one of them is a real, linkable page.
The directory is matched on title and URL words only; it never supplies facts for an answer.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from .textutil import content_stems

_SLUG_NOISE = {"personal", "banking", "au", "bank", "in", "www", "premium", "business", "page", "s"}
# Product, rate and support pages answer a customer's question; blog posts and campaigns only inform. Ranked in that order.
_SECTION_WEIGHT = {"blogs": 0.6, "campaign": 0.75, "offer": 0.85, "research": 0.6, "investors": 0.6, "about-us": 0.8}
_WANTS_BLOG = re.compile(r"\b(blogs?|articles?|tips)\b", re.I)


class Directory:
    def __init__(self, entries: list[dict]):
        self.entries = []
        for e in entries:
            stems = set(content_stems(e["title"])) | set(content_stems(self._slug_words(e["url"])))
            if stems:
                self.entries.append({**e, "stems": stems})
        n = max(1, len(self.entries))
        df: dict[str, int] = {}
        for e in self.entries:
            for s in e["stems"]:
                df[s] = df.get(s, 0) + 1
        self.idf = {s: math.log(1 + n / c) for s, c in df.items()}

    @staticmethod
    def _slug_words(url: str) -> str:
        path = re.sub(r"^https?://[^/]+", "", url).split("?")[0]
        words = re.split(r"[/\-_.]+", path)
        return " ".join(w for w in words[-6:] if w and w not in _SLUG_NOISE)

    @staticmethod
    def _section(url: str) -> str:
        return re.sub(r"^https?://[^/]+/", "", url).split("/")[0]

    @classmethod
    def load(cls, path: Path) -> "Directory | None":
        if not path.is_file():
            return None
        return cls(json.loads(path.read_text(encoding="utf-8")))

    def search(self, query: str, k: int = 3, exclude: set[str] | None = None) -> list[dict]:
        """Best-matching official pages. A page must cover most of the query's distinctive words to be offered."""
        exclude = {u.rstrip("/") for u in (exclude or set())}
        q = {s for s in content_stems(query) if s in self.idf}
        if not q:
            return []
        qweight = sum(self.idf[s] for s in q)
        raw = query.lower()
        scored = []
        for e in self.entries:
            if e["url"].rstrip("/") in exclude:
                continue
            hit = q & e["stems"]
            if not hit:
                continue
            cover = sum(self.idf[s] for s in hit) / qweight  # how much of the question the page title explains
            tight = sum(self.idf[s] for s in hit) / sum(self.idf[s] for s in e["stems"])  # how much of the title is the question
            score = 0.7 * cover + 0.3 * tight
            if cover >= 0.5:
                w = _SECTION_WEIGHT.get(self._section(e["url"]), 1.0)
                if w < 1.0 and (_WANTS_BLOG.search(raw) and self._section(e["url"]) == "blogs"):
                    w = 1.0
                scored.append((score * w, e))
        scored.sort(key=lambda x: -x[0])
        return [{"title": e["title"], "url": e["url"]} for _, e in scored[:k]]
