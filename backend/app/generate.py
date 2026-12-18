"""Citation-forced draft generation (pipeline step 4).

Every claim in a draft is an exact fact lifted from one chunk and carries (chunk_id, quote). The prototype uses a
deterministic extractive generator, so it can never invent a value. An LLM generator can be dropped in behind the same
`Draft` contract (claims with chunk_id + quote) and the verifier in verify.py will check it identically.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import domain
from .retrieval import Hit, Retriever
from .textutil import content_stems

LIST_ALL_TOPICS = {"min_balance", "interest"}  # one line per product when the user names only a category
GENERIC_OK = {"fees", "schedule", "support", "faq"}  # topics that are not tied to a single product
COMPARE_TOPICS = ["min_balance", "interest", "documents", "eligibility"]
WIDGET_JUNK = {"try saying something", "try saying something..."}
CHARGE_RE = re.compile(r"(?:\bINR|\bRs\.?|₹)\s*[\d,]+", re.I)


@dataclass
class Draft:
    topic: str | None
    product: str | None
    claims: list[dict] = field(default_factory=list)
    products: list[str] = field(default_factory=list)  # every product named in the answer
    layout: str = "lines"  # numbered | bullets | lines
    caveats: list[str] = field(default_factory=list)
    table: dict | None = None
    note: str | None = None


def _claim(n: int, f: dict, chunk: dict) -> dict:
    is_product_label = f["kind"] == "row" and bool(domain.detect_products(f["label"])) and f.get("topic") in ("interest",)
    display = f["value"] if (f["kind"] != "row" or is_product_label) else f"{f['label']}: {f['value']}"
    return {"id": f"c{n}", "label": f["label"], "value": f["value"], "text": display, "quote": f["quote"],
            "chunk_id": chunk["id"], "fact_id": f["id"], "product": f.get("product"), "topic": f.get("topic"),
            "kind": f["kind"], "ordered": f.get("ordered", False), "headers": f.get("headers")}


def _candidates(hits: list[Hit], topic: str, product: str | None, exclude: set[str], allow_generic: bool,
                category: str | None = None):
    out = []
    for h in hits:
        c = h.chunk
        if c["id"] in exclude:
            continue
        for f in c["facts"]:
            if f.get("topic") != topic:
                continue
            value = str(f.get("value") or "")
            if value.strip().lower() in WIDGET_JUNK:  # voice-search placeholder text captured with the page
                continue
            if topic == "documents" and f["kind"] == "row" and CHARGE_RE.search(value):  # 'Duplicate document: INR 1,000' is a fee
                continue
            fp = f.get("product")
            if product and fp != product and not (allow_generic and fp is None):
                own_row = f["kind"] == "row" and c.get("product") == product  # a table row on the product's own page
                own_help = (topic == "apply" and fp is None and c["page_type"] == "support"
                            and product in domain.detect_products(c["title"]))  # 'How do I apply for Car Loan?' help page
                if not (own_row or own_help):
                    continue
            if not product and category and fp and domain.PRODUCTS.get(fp, {}).get("category") != category:
                continue
            out.append((f, c, h))
    return out


def _best_url_group(cands, category: str | None = None):
    """Pick the source page that wins on authority (rank), then retrieval score, then the category default."""
    if not cands:
        return []
    groups: dict[str, list] = {}
    for item in cands:
        groups.setdefault(item[1]["url"], []).append(item)

    def key(url):
        g = groups[url]
        rank = min(c["rank"] for _, c, _ in g)
        score = max(h.score for _, _, h in g)
        dflt = 0 if (category and any(c.get("product") == domain.default_product(category) for _, c, _ in g)) else 1
        return (rank, dflt, -score)

    best = min(groups, key=key)
    g = groups[best]

    def doc_order(item):
        f, c, _ = item
        return (int(c["id"].rsplit("#s", 1)[-1]), c["facts"].index(f))

    seen, out = set(), []
    for item in sorted(g, key=doc_order):
        if item[0]["id"] not in seen:  # the same fact can arrive through several hits
            seen.add(item[0]["id"])
            out.append(item)
    return out


def _best_section(group, qset: set[str]):
    """A rates page holds several tables (retail, senior citizen, ...): answer from the one whose heading matches the
    question, falling back to the first table in page order."""
    tables = {c["id"] for f, c, _ in group if f["kind"] == "row" and "headers" in f}
    if not tables:
        return group
    heads: dict[str, set[str]] = {}
    order: list[str] = []
    for _, c, _ in group:
        if c["id"] in tables and c["id"] not in heads:
            heads[c["id"]] = set(content_stems(c["breadcrumb"][-1] if c.get("breadcrumb") else ""))
            order.append(c["id"])
    best = max(order, key=lambda cid: (len(heads[cid] & qset), -order.index(cid)))
    return [item for item in group if item[1]["id"] == best]


def _layout(topic: str, claims: list[dict]) -> str:
    if topic == "documents":
        return "numbered"
    if claims and all(c["kind"] == "item" for c in claims):
        return "numbered" if claims[0]["ordered"] else "bullets"
    return "lines"


def generate(hits: list[Hit], *, topic: str | None, product: str | None, category: str | None,
             query_original: str, query_normalized: str, exclude: set[str] | None = None) -> Draft:
    exclude = exclude or set()
    d = Draft(topic=topic, product=product)
    if not hits:
        return d
    n = 0

    qset = set(content_stems(query_normalized)) | set(content_stems(query_original))

    def faq_match(min_cover: float = 0.0):
        best = None
        for h in hits:
            if h.chunk["id"] in exclude or (product and h.chunk.get("product") != product):
                continue
            for f in h.chunk["facts"]:
                if f["kind"] != "qa":
                    continue
                label = set(content_stems(f["label"]))
                if not label:
                    continue
                overlap = len(label & qset) / len(label)
                cover = len(label & qset) / max(1, len(qset))
                s = overlap * 0.7 + cover * 0.3 - 0.02 * h.chunk["rank"]
                if overlap >= 0.6 and cover >= min_cover and (best is None or s > best[0]):
                    best = (s, f, h.chunk)
        return best

    def as_faq(best) -> Draft:
        d.topic = "faq"
        d.claims.append(_claim(1, best[1], best[2]))
        d.layout = "lines"
        d.note = best[1]["label"]
        return d

    # --- definitions / glossary (FAQ) ---
    if topic == "faq":
        best = faq_match()
        return as_faq(best) if best else d

    # --- overview when no topic was recognised ---
    if topic is None:
        best = faq_match(0.6)  # a question that restates a published FAQ is answered by that FAQ
        if best:
            return as_faq(best)
        pool = [h for h in hits if h.chunk["id"] not in exclude and (not product or h.chunk.get("product") == product)]
        top = next((h for h in pool if any(f["kind"] != "sentence" for f in h.chunk["facts"])), None) or (pool[0] if pool else None)
        if top is None:
            return d
        c = top.chunk
        for f in [x for x in c["facts"] if x["kind"] != "sentence"][:6] or c["facts"][:6]:
            n += 1
            d.claims.append(_claim(n, f, c))
        d.product = d.product or c.get("product")
        d.products = [d.product] if d.product else []
        d.layout = _layout("overview", d.claims)
        _caveats(d, [c])
        return d

    allow_generic = topic in GENERIC_OK
    cands = _candidates(hits, topic, product, exclude, allow_generic, category)
    if topic == "interest":  # marketing lines ("attractive rates") are not a published rate: a number is required
        cands = [x for x in cands if any(ch.isdigit() for ch in str(x[0].get("value") or ""))]
    if not cands and topic != "interest":  # a rate question needs a published number, not a general FAQ answer
        best = faq_match(0.6)
        if best:
            return as_faq(best)
    if topic == "schedule":  # only the effective date is answered here; the document itself is the link
        cands = [x for x in cands if x[0]["label"].lower().startswith("effective")]
    if topic == "fees" and (product or category):  # product-specific charges beat the generic schedule rows
        specific = [x for x in cands if x[0].get("product")]
        cands = specific or cands
    if topic == "support":  # published steps and channels, not the page's introduction sentence
        cands = [x for x in cands if x[0]["kind"] != "sentence"] or cands
    if product is None and category and topic in LIST_ALL_TOPICS:
        # the category's overview table (one row per account type) answers a category-level question as a whole
        dflt_prod = domain.default_product(category)
        overview = [x for x in cands if x[1].get("product") == dflt_prod and x[0]["kind"] == "row"]
        per_prod: dict[str, list] = {}
        for item in cands:
            p = item[0].get("product")
            if p:
                per_prod.setdefault(p, []).append(item)
        if len({x[0]["id"] for x in overview}) >= 2:
            group = _best_url_group(overview)
        else:
            group = []
            for p in sorted(per_prod):
                group.extend(_best_url_group(per_prod[p])[:1])
    else:
        group = _best_url_group(cands, category)
    if topic == "interest" and len({c["id"] for _, c, _ in group}) > 1:
        group = _best_section(group, set(content_stems(query_normalized)) | set(content_stems(query_original)))
    for f, c, _ in group:
        n += 1
        d.claims.append(_claim(n, f, c))
    if not d.claims:
        return d
    d.products = sorted({c["product"] for c in d.claims if c["product"]})
    if product:
        d.product = product
    elif len(d.products) == 1:
        d.product = d.products[0]
    d.layout = "lines" if len(d.products) > 1 else _layout(topic, d.claims)
    _caveats(d, [c for _, c, _ in group])
    return d


def _caveats(d: Draft, chunks: list[dict]) -> None:
    if chunks and all(c["page_type"] == "blog" for c in chunks):
        d.caveats.append("blog")
    if any("stale_review" in c.get("flags", []) for c in chunks):
        d.caveats.append("stale")


def generate_compare(retriever: Retriever, products: list[str], topics: list[str] | None,
                     exclude: set[str] | None = None) -> Draft:
    """One sub-query per product and topic; each table cell keeps its own citation(s)."""
    exclude = exclude or set()
    topics = topics or COMPARE_TOPICS
    d = Draft(topic="compare", product=None, products=list(products), layout="table")
    cells: dict[tuple[str, str], list[str]] = {}
    n = 0
    for p in products:
        for t in topics:
            q = f"{domain.product_name(p)} {domain.TOPIC_WORDS.get(t, t)}"
            hits = retriever.hybrid(q, q, k=6, product=p, topic=t)
            cands = _candidates(hits, t, p, exclude, allow_generic=False)
            group = _best_url_group(cands)
            if t != "documents" and t != "eligibility":
                if t == "interest":  # the first figure, not the table's caption line
                    group = [x for x in group if "%" in x[0]["quote"]] or group
                group = group[:1]
            ids = []
            for f, c, _ in group:
                n += 1
                cl = _claim(n, f, c)
                d.claims.append(cl)
                ids.append(cl["id"])
            if ids:
                cells[(p, t)] = ids
    shown = [t for t in topics if any(cells.get((p, t)) for p in products)] or topics
    d.table = {
        "columns": [{"slug": p, "name": domain.product_name(p)} for p in products],
        "rows": [{"topic": t, "cells": [cells.get((p, t)) for p in products]} for t in shown],
    }
    return d
