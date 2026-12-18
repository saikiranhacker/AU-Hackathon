"""Conflict detection: same fact (product + topic), different value across pages."""
from __future__ import annotations

from ..domain import doc_item_key, rank_label
from ..textutil import extract_numbers, norm_quote

CHECKED_TOPICS = ("documents", "min_balance", "interest", "eligibility", "fees")


def fact_signature(topic: str, facts: list[dict]) -> frozenset:
    """Comparable, normalised value set for a group of facts."""
    if topic in ("documents", "eligibility"):
        return frozenset(doc_item_key(f["value"]) if topic == "documents" else norm_quote(f["value"]) for f in facts)
    nums: set[float] = set()
    for f in facts:
        nums |= extract_numbers(f["value"])
    if nums:
        return frozenset(nums)
    return frozenset(norm_quote(f["value"]) for f in facts)


def group_current_facts(chunks: list[dict]) -> dict[tuple, dict[str, list]]:
    """(product, topic) -> chunk_id -> facts, for current (not archived) chunks only."""
    groups: dict[tuple, dict[str, list]] = {}
    for ch in chunks:
        if ch["rank"] >= 5:
            continue
        for f in ch["facts"]:
            if f.get("product") and f.get("topic") in CHECKED_TOPICS:
                groups.setdefault((f["product"], f["topic"]), {}).setdefault(ch["id"], []).append(f)
    return groups


def detect_conflicts(chunks: list[dict]) -> list[dict]:
    by_id = {c["id"]: c for c in chunks}
    out: list[dict] = []
    for (product, topic), per_chunk in sorted(group_current_facts(chunks).items()):
        # one signature per source *page*, using the best chunk of that page
        per_page: dict[str, tuple[dict, frozenset, list]] = {}
        for cid, facts in per_chunk.items():
            ch = by_id[cid]
            sig = fact_signature(topic, facts)
            prev = per_page.get(ch["url"])
            if prev is None or len(facts) > len(prev[2]):
                per_page[ch["url"]] = (ch, sig, facts)
        if len({v[1] for v in per_page.values()}) < 2:
            continue
        ordered = sorted(per_page.values(), key=lambda v: (v[0]["rank"], v[0]["url"]))
        best_ch, best_sig, _ = ordered[0]
        differing = [v for v in ordered[1:] if v[1] != best_sig]
        if not differing:
            continue
        same_rank = any(v[0]["rank"] == best_ch["rank"] for v in differing)
        out.append({
            "id": f"{product}:{topic}",
            "product": product, "topic": topic,
            "type": "same_rank" if same_rank else "outranked",
            "status": "needs_review",
            "winner_url": None if same_rank else best_ch["url"],
            "sources": [{
                "url": ch["url"], "title": ch["title"], "rank": ch["rank"], "rank_label": rank_label(ch["rank"]),
                "effective_from": ch["effective_from"] or ch["published"], "chunk_id": ch["id"],
                "fact_ids": [f["id"] for f in facts],
                "values": [f["value"] for f in facts],
            } for ch, _, facts in ordered],
        })
    return out
