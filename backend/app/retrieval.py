"""Hybrid retrieval: BM25 + hashed n-gram 'dense' vectors -> RRF -> rerank (pipeline step 3).

The dense component is a dependency-free stand-in for multilingual embeddings (Bedrock Titan/Cohere in the target
architecture): character n-grams give typo and morphology tolerance. Swap `_dense_vec` for real embeddings in prod.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

from . import domain
from .textutil import char_ngrams, content_stems, cosine, stems

RRF_K = 60
EDITORIAL_WEIGHT = 0.5


@dataclass
class Hit:
    chunk: dict
    bm25: float = 0.0
    dense: float = 0.0
    rrf: float = 0.0
    score: float = 0.0
    coverage: float = 0.0
    features: dict = field(default_factory=dict)

    def brief(self) -> dict:
        return {"chunk_id": self.chunk["id"], "url": self.chunk["url"], "title": self.chunk["title"],
                "heading": self.chunk["breadcrumb"][-1], "rank": self.chunk["rank"],
                "bm25": round(self.bm25, 3), "dense": round(self.dense, 3), "rrf": round(self.rrf, 4),
                "score": round(self.score, 3)}


class Retriever:
    def __init__(self, chunks: list[dict]):
        self.all_chunks = chunks
        self.by_id = {c["id"]: c for c in chunks}
        self.docs = [c for c in chunks if c["rank"] < 5]  # archived / expired content never answers
        pname = lambda c: domain.product_name(c.get("product")) or ""
        self.doc_text = [" ".join([c["title"], " ".join(c["breadcrumb"]), pname(c), c["text"]]) for c in self.docs]
        self.doc_stems = [stems(t) for t in self.doc_text]
        self.doc_set = [set(s) for s in self.doc_stems]
        self.tf = [Counter(s) for s in self.doc_stems]
        self.dl = [len(s) for s in self.doc_stems]
        self.avgdl = (sum(self.dl) / len(self.dl)) if self.dl else 1.0
        df: Counter = Counter()
        for s in self.doc_set:
            df.update(s)
        n = len(self.docs) or 1
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
        # dense vectors
        grams = [Counter(char_ngrams(t)) for t in self.doc_text]
        gdf: Counter = Counter()
        for g in grams:
            gdf.update(g.keys())
        self.gidf = {k: math.log(1 + n / v) for k, v in gdf.items()}
        self.vecs = [{k: (1 + math.log(c)) * self.gidf[k] for k, c in g.items()} for g in grams]
        self.vocab = set(df)
        self.weight = [EDITORIAL_WEIGHT if self._editorial(c) else 1.0 for c in self.docs]
        self._own: dict[tuple, list[int]] = {}
        for i, c in enumerate(self.docs):
            if c.get("product") and c["page_type"] != "generic":
                for t in {f.get("topic") for f in c["facts"]} - {None}:
                    self._own.setdefault((c["product"], t), []).append(i)

    # -- scorers ----------------------------------------------------------------------------
    def _bm25(self, query: str, k1: float = 1.5, b: float = 0.75) -> list[float]:
        q = [t for t in content_stems(query)]
        scores = [0.0] * len(self.docs)
        for t in set(q):
            idf = self.idf.get(t)
            if idf is None:
                continue
            for i, tf in enumerate(self.tf):
                f = tf.get(t, 0)
                if f:
                    scores[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * self.dl[i] / self.avgdl))
        return scores

    def _dense_vec(self, query: str) -> dict[str, float]:
        c = Counter(char_ngrams(query))
        return {k: (1 + math.log(v)) * self.gidf.get(k, 0.0) for k, v in c.items() if k in self.gidf}

    def _dense(self, query: str) -> list[float]:
        qv = self._dense_vec(query)
        return [cosine(qv, v) for v in self.vecs]

    @staticmethod
    def _ranking(scores: list[float], min_score: float, limit: int = 20) -> list[int]:
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        return [i for i in order[:limit] if scores[i] > min_score]

    @staticmethod
    def _editorial(c: dict) -> bool:
        """Blog / campaign / legal-notice pages: useful background, never the authority on rates or fees."""
        return c.get("page_type") == "generic" and c["rank"] >= 4

    # -- public -----------------------------------------------------------------------------
    def hybrid(self, original: str, normalized: str, *, k: int = 5, product: str | None = None,
               topic: str | None = None, category: str | None = None) -> list[Hit]:
        if not self.docs:
            return []
        queries = []
        for q in (original, normalized):
            if q and q.strip() and q not in queries:
                queries.append(q)
        rrf: dict[int, float] = {}
        bm: dict[int, float] = {}
        dn: dict[int, float] = {}
        for q in queries:  # both the original and normalised form run, so banking terms survive translation
            b_scores, d_scores = self._bm25(q), self._dense(q)
            b_scores = [s * w for s, w in zip(b_scores, self.weight)]  # editorial chunks must not fill the candidate pool
            d_scores = [s * w for s, w in zip(d_scores, self.weight)]
            for ranking in (self._ranking(b_scores, 0.0), self._ranking(d_scores, 0.12)):
                for r, i in enumerate(ranking):
                    rrf[i] = rrf.get(i, 0.0) + 1.0 / (RRF_K + r + 1)
            for i, s in enumerate(b_scores):
                bm[i] = max(bm.get(i, 0.0), s)
            for i, s in enumerate(d_scores):
                dn[i] = max(dn.get(i, 0.0), s)
        if not rrf:
            return []
        top = sorted(rrf, key=lambda i: -rrf[i])[:40]
        if product and topic:  # near-duplicate variant pages can fill the pool: the product's own on-topic chunks always compete
            seen = set(top)
            top += [i for i in self._own.get((product, topic), ()) if i not in seen]
        max_rrf = max(rrf.values())
        hits = [self._rerank(i, original, normalized, rrf.get(i, 0.0) / max_rrf, rrf.get(i, 0.0), bm.get(i, 0.0),
                             dn.get(i, 0.0), product, topic, category) for i in top]
        hits.sort(key=lambda h: (-h.score, h.chunk["rank"]))
        return hits[:k]

    def _rerank(self, i, original, normalized, rrf_norm, rrf, bm, dn, product, topic, category) -> Hit:
        c = self.docs[i]
        dset = self.doc_set[i]

        def cov(q: str) -> float:
            toks = set(content_stems(q))
            return (len(toks & dset) / len(toks)) if toks else 0.0

        coverage = max(cov(normalized), cov(original))
        topics = {f.get("topic") for f in c["facts"]} | {f.get("alt_topic") for f in c["facts"]}
        topic_match = 1.0 if topic and topic in topics else 0.0
        prod_match = 0.0
        if product:
            fprods = {f.get("product") for f in c["facts"]} | {c.get("product")}
            prod_match = 1.0 if product in fprods else 0.0
        cat_match = 0.0
        if category and not product:
            cats = {domain.PRODUCTS[p]["category"] for p in ({f.get("product") for f in c["facts"]} | {c.get("product")})
                    if p in domain.PRODUCTS}
            cat_match = 1.0 if category in cats else 0.0
            if not cats and topic_match:  # product-neutral page (policy, FAQ, charges) answering a topic question
                cat_match = 1.0
        authority = (5 - c["rank"]) / 4
        default_bonus = 1.0 if (not product and category and c.get("product") == domain.default_product(category)) else 0.0
        score = (0.40 * coverage + 0.20 * rrf_norm + 0.25 * topic_match + 0.25 * prod_match + 0.10 * cat_match
                 + 0.08 * authority + 0.04 * default_bonus)
        if product and not prod_match and (c.get("product") in domain.PRODUCTS or c.get("page_type") == "product"):
            score *= 0.8  # a named product should not be answered from a different product's page (or an untagged variant page)
        if self._editorial(c):
            score *= EDITORIAL_WEIGHT
        if topic == "support" and c.get("page_type") == "support":
            score += 0.1  # a how-to-complain question belongs to the support pages, not to product pages mentioning grievances
        h = Hit(c, bm, dn, rrf, score, coverage,
                {"topic_match": topic_match, "product_match": prod_match, "category_match": cat_match,
                 "authority": round(authority, 2)})
        return h


def confidence(hits: list[Hit]) -> float:
    """Evidence strength of the best hit, 0..1. Weak evidence means abstain."""
    if not hits:
        return 0.0
    h = hits[0]
    conf = min(1.0, 0.55 * h.coverage + 0.25 * h.features["topic_match"]
               + 0.20 * max(h.features["product_match"], h.features["category_match"]))
    if (Retriever._editorial(h.chunk) and not h.features["topic_match"]
            and not h.features["product_match"] and not h.features["category_match"]):
        conf *= 0.6  # a blog that merely shares words with an entity-less question (song titles, ...) is not evidence
    return conf
