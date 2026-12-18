"""AU Sahayak pipeline: Guard -> Understand -> Retrieve -> Generate -> Verify, with abstention and routing."""
from __future__ import annotations

import copy
import re
import time
from dataclasses import dataclass
from datetime import date

from . import domain, llm
from .config import CORPUS, SNAPSHOT_DIR
from .directory import Directory
from .generate import COMPARE_TOPICS, Draft, _claim, generate, generate_compare
from .guard import guard
from .i18n import CHIPS, t
from .ingest.indexer import IndexStore
from .retrieval import Hit, Retriever, confidence
from .runtime import DEFAULT_CONFIG, AnswerCache, CircuitBreaker, Metrics, Session
from .textutil import content_stems
from .understand import Normalizer, understand
from .verify import CHECK_LABELS, VerifyReport, verify, verify_claim

CONFIDENCE_THRESHOLD = 0.45
CATEGORY_LABEL = {"savings": "AU savings accounts", "credit card": "AU credit cards", "loan": "AU loans",
                  "deposit": "AU fixed deposits", "current account": "AU current accounts", "debit card": "AU debit cards"}
CATEGORY_CHIPS = {
    "savings": ["documents", "min_balance", "interest", "eligibility", "compare"],
    "credit card": ["fees", "eligibility", "documents", "interest"],
    "loan": ["eligibility", "interest", "documents", "fees"],
    "deposit": ["interest", "eligibility", "documents", "fees"],
    "current account": ["min_balance", "eligibility", "documents", "fees"],
    "debit card": ["features", "fees", "apply"],
}
TOPIC_LABELS = {
    "min_balance": {"en": "Minimum balance", "hi": "न्यूनतम बैलेंस", "hinglish": "Minimum balance"},
    "interest": {"en": "Interest rate", "hi": "ब्याज दर", "hinglish": "Interest rate"},
    "documents": {"en": "Documents", "hi": "दस्तावेज़", "hinglish": "Documents"},
    "eligibility": {"en": "Eligibility", "hi": "पात्रता", "hinglish": "Eligibility"},
}
MISSING = {"en": "Not found on official pages", "hi": "आधिकारिक पेजों पर नहीं मिला",
           "hinglish": "Official pages par nahi mila"}
CLARIFY = [
    {"q": {"en": "Do you want an account with no minimum balance?", "hi": "क्या आप बिना न्यूनतम बैलेंस वाला खाता चाहते हैं?",
           "hinglish": "Kya aapko minimum balance ke bina wala account chahiye?"},
     "options": [{"en": "Yes, zero balance", "hi": "हां, ज़ीरो बैलेंस", "hinglish": "Haan, zero balance"},
                 {"en": "No, I can maintain a balance", "hi": "नहीं, बैलेंस रख सकता हूं", "hinglish": "Nahi, balance rakh sakta hoon"}]},
    {"q": {"en": "Do you want to open it fully online?", "hi": "क्या आप इसे पूरी तरह ऑनलाइन खोलना चाहते हैं?",
           "hinglish": "Kya aap ise poori tarah online kholna chahte hain?"},
     "options": [{"en": "Online only", "hi": "सिर्फ ऑनलाइन", "hinglish": "Sirf online"},
                 {"en": "Branch is fine", "hi": "शाखा ठीक है", "hinglish": "Branch theek hai"}]},
    {"q": {"en": "Which matters more to you?", "hi": "आपके लिए क्या ज्यादा जरूरी है?",
           "hinglish": "Aapke liye kya zyada zaroori hai?"},
     "options": [{"en": "Higher interest", "hi": "ज्यादा ब्याज", "hinglish": "Zyada interest"},
                 {"en": "Lower requirements", "hi": "कम शर्तें", "hinglish": "Kam conditions"}]},
]
JOURNEYS = [
    {"id": "open_savings", "label": {"en": "Open a savings account", "hi": "बचत खाता खोलें", "hinglish": "Savings account kholein"},
     "query": {"en": "What documents are needed to open a savings account?", "hi": "बचत खाता खोलने के लिए कौन से दस्तावेज़ चाहिए?",
               "hinglish": "savings account kholne ke liye kya documents chahiye?"}},
    {"id": "credit_card", "label": {"en": "Apply for a credit card", "hi": "क्रेडिट कार्ड के लिए आवेदन", "hinglish": "Credit card ke liye apply karein"},
     "query": {"en": "Credit card eligibility", "hi": "क्रेडिट कार्ड की पात्रता", "hinglish": "credit card ki eligibility kya hai"}},
    {"id": "loan_eligibility", "label": {"en": "Check loan eligibility", "hi": "लोन की पात्रता देखें", "hinglish": "Loan eligibility dekhein"},
     "query": {"en": "Personal loan eligibility", "hi": "पर्सनल लोन की पात्रता", "hinglish": "personal loan ki eligibility"}},
    {"id": "fees", "label": {"en": "Fees and charges", "hi": "शुल्क और चार्ज", "hinglish": "Fees aur charges"},
     "query": {"en": "Latest schedule of charges", "hi": "नवीनतम शुल्क अनुसूची", "hinglish": "latest schedule of charges"}},
    {"id": "problem", "label": {"en": "Report a banking problem", "hi": "बैंकिंग समस्या बताएं", "hinglish": "Banking problem report karein"},
     "query": {"en": "I am unable to complete my account opening", "hi": "मेरा खाता खुल नहीं पा रहा",
               "hinglish": "mera account opening complete nahi ho raha"}},
]
if CORPUS in ("real", "live"):  # wording that the au.bank.in pages can answer
    for _j in JOURNEYS:
        if _j["id"] == "fees":
            _j["label"] = {"en": "Loan fees and charges", "hi": "लोन शुल्क और चार्ज", "hinglish": "Loan fees aur charges"}
            _j["query"] = {"en": "Personal loan processing fee", "hi": "पर्सनल लोन की प्रोसेसिंग फीस",
                           "hinglish": "personal loan ki processing fee"}
        elif _j["id"] == "problem":
            _j["label"] = {"en": "Raise a complaint", "hi": "शिकायत दर्ज करें", "hinglish": "Complaint register karein"}
            _j["query"] = {"en": "How to raise a complaint", "hi": "शिकायत कैसे दर्ज करें",
                           "hinglish": "complaint kaise register karein"}
    JOURNEYS += [  # the full site is indexed: starters can span deposits, home loans and NRI banking too
        {"id": "fd_rates", "label": {"en": "FD interest rates", "hi": "FD ब्याज दरें", "hinglish": "FD interest rates"},
         "query": {"en": "What is the FD interest rate?", "hi": "एफडी पर ब्याज दर क्या है", "hinglish": "FD ka interest rate kitna hai"}},
        {"id": "home_loan", "label": {"en": "Home loan eligibility", "hi": "होम लोन पात्रता", "hinglish": "Home loan eligibility"},
         "query": {"en": "Home loan eligibility", "hi": "होम लोन की पात्रता", "hinglish": "home loan ki eligibility kya hai"}},
        {"id": "nri", "label": {"en": "NRI banking", "hi": "NRI बैंकिंग", "hinglish": "NRI banking"},
         "query": {"en": "NRI savings account eligibility", "hi": "NRI बचत खाते की पात्रता",
                   "hinglish": "NRI savings account ki eligibility"}},
    ]
OUT_OF_CATALOG = re.compile(
    r"\b(home|housing|car|auto|gold|education|business|vehicle|two[- ]wheeler|mortgage)\s+loans?\b|"
    r"\b(fixed|recurring)\s+deposits?\b|\binsurance\b|\bmutual funds?\b|\bdemat\b|\bforex\b|\bcurrent account\b", re.I)  # Devanagari forms reach this via the lexicon (होम -> home, ...)


@dataclass
class EngineState:
    idx: dict
    retriever: Retriever
    normalizer: Normalizer
    conflicts: dict
    failed: set
    version: int


class Pipeline:
    def __init__(self, store: IndexStore, cache: AnswerCache | None = None, metrics: Metrics | None = None,
                 breaker: CircuitBreaker | None = None):
        self.store = store
        self.cache = cache or AnswerCache()
        self.metrics = metrics or Metrics()
        self.breaker = breaker or CircuitBreaker()
        self.st: EngineState | None = None
        self.directory = Directory.load(SNAPSHOT_DIR / "site_directory.json") if CORPUS in ("real", "live") else None
        self.reload()
        store.add_listener(self.reload)

    # ---- index lifecycle -------------------------------------------------------------------
    def reload(self) -> None:
        idx = self.store.active_index()
        if not idx:
            self.st = None
            return
        retr = Retriever(idx["chunks"])
        self.st = EngineState(
            idx=idx, retriever=retr, normalizer=Normalizer(retr.vocab),
            conflicts={c["id"]: c for c in idx.get("conflicts", []) if c.get("type") in ("same_rank", "outranked")},
            failed={f["url"] for f in self.store.state.get("failed_urls", [])}, version=idx["version"])
        self.cache.clear()

    def config(self) -> dict:
        return {**DEFAULT_CONFIG, **self.store.state.get("config", {})}

    @staticmethod
    def today() -> date:
        return date.today()

    # ---- public entry -----------------------------------------------------------------------
    def answer(self, sess: Session, text: str, lang_pref: str | None = None) -> dict:
        t0 = time.perf_counter()
        self.breaker.enter()
        try:
            resp = self._answer(sess, text, lang_pref)
        except Exception as e:  # never leak internals to the widget
            resp = self._base(sess, "en")
            resp.update(status="error", answer="Something went wrong on our side. Please try again.",
                        trace={"error": type(e).__name__})
        finally:
            self.breaker.leave()
        resp["latency_ms"] = int((time.perf_counter() - t0) * 1000)
        resp["session_id"] = sess.id
        self.metrics.record(resp["status"], resp["language"], resp["latency_ms"], resp.get("cached", False),
                            tokens=resp.get("_tokens", 0))
        resp.pop("_tokens", None)
        sess.turns += 1
        return resp

    # ---- helpers ------------------------------------------------------------------------------
    @staticmethod
    def _base(sess: Session, lang: str) -> dict:
        return {"session_id": sess.id, "language": lang, "status": "verified", "answer": "", "blocks": [], "table": None,
                "citations": [], "gaps": [], "conflicts": [], "caveats": [], "routing": None, "clarify": None,
                "closest_page": None, "suggestions": [], "pii_masked": [], "cached": False, "trace": {},
                "index_version": None}

    def _chips(self, lang: str, category: str | None, exclude_topic: str | None) -> list[dict]:
        keys = [k for k in CATEGORY_CHIPS.get(category or "savings", CATEGORY_CHIPS["savings"]) if k != exclude_topic]
        out = []
        for k in keys[:3]:
            label = CHIPS[k].get(lang) or CHIPS[k]["en"]
            out.append({"label": label, "query": label})
        return out

    def _add_related(self, resp: dict, query_n: str, lang: str) -> None:
        """Link other real au.bank.in pages that match the question (title and URL words only; never a source of facts)."""
        if not self.directory or resp["status"] not in ("verified", "partial", "abstained"):
            return
        shown = {c["url"] for c in resp.get("citations", [])}
        if resp.get("closest_page"):
            shown.add(resp["closest_page"]["url"])
        related = self.directory.search(query_n, k=4)
        if resp["status"] == "abstained" and related and not (shown & {r["url"] for r in related}):
            # a title-matched official page is a better pointer than an unrelated nearest chunk
            best = related.pop(0)
            lines = resp["answer"].split("\n")
            parts = [lines[0], t("closest_page", lang, title=best["title"]), lines[-1]]
            resp["closest_page"] = best
            resp["answer"] = "\n".join(parts)
            resp["blocks"] = [{"t": "text", "text": p} for p in parts]
        related = [r for r in related if r["url"] not in shown and r["url"] != (resp.get("closest_page") or {}).get("url")]
        prod = resp.get("_ctx_product")
        seen_titles: set[str] = set()
        keep = []
        for r in related:
            key = re.sub(r"s\b", "", re.sub(r"[^a-z ]", "", r["title"].lower())).strip()
            named = domain.detect_products(r["title"])
            if key in seen_titles or (prod and named and prod not in named):  # near-duplicate or another product's page
                continue
            seen_titles.add(key)
            keep.append(r)
        related = keep[:3]
        if related:
            resp["related_pages"] = related

    def _closest(self, hits) -> dict | None:
        for h in hits:
            if h.chunk["rank"] < 5:
                return {"title": h.chunk["title"], "url": h.chunk["url"]}
        return None

    def _update_ctx(self, sess: Session, u, draft_product: str | None, topic: str | None) -> None:
        c = sess.ctx
        prod = draft_product or (u.products[0] if u.products else None)
        if prod:
            c.last_product = prod
            c.last_category = domain.PRODUCTS[prod]["category"]
        elif u.category:
            c.last_category = u.category
            if not u.followup:
                c.last_product = None
        if topic and topic != "faq":
            c.last_topic = topic
        c.last_lang = u.lang

    # ---- main flow -----------------------------------------------------------------------------
    def _answer(self, sess: Session, text: str, lang_pref: str | None) -> dict:
        st = self.st
        text = (text or "").strip()[:1000]
        resp = self._base(sess, lang_pref or "en")
        if st is None:
            resp.update(status="error", answer="The knowledge index is not ready yet. Please try again shortly.")
            return resp
        resp["index_version"] = st.version
        if not text:
            resp.update(status="info", answer=t("empty", resp["language"]))
            return resp

        # 1. Guard
        g = guard(text)
        resp["pii_masked"] = g.pii
        resp["trace"]["guard"] = {"pii": g.pii, "injection": g.injection, "route": g.route, "intent": g.intent}
        from .understand import detect_language
        lang = lang_pref if lang_pref in ("en", "hi", "hinglish") else detect_language(g.masked_text)
        resp["language"] = lang
        if g.injection:
            resp.update(status="refused", answer=t("refusal", lang))
            return resp
        if g.route == "fraud":
            page = self._page_by_hint(st, "report-fraud", "safe-banking")
            resp.update(status="routed", answer=t("route_fraud", lang), routing={"type": "fraud", "page": page})
            return resp
        if g.route == "account":
            resp.update(status="routed", answer=t("route_account", lang), routing={"type": "account", "page": None})
            return resp
        if g.route == "scope":
            resp.update(status="info", answer=t("route_scope", lang))
            return resp
        if g.route == "branch":  # timings and addresses differ per branch: the official locator is the source
            page = self._page_by_hint(st, "/branch-locator") or {"title": "Branch Locator", "url": "https://www.au.bank.in/branch-locator"}
            resp.update(status="routed", answer=t("route_branch", lang), routing={"type": "branch", "page": page})
            return resp
        if g.route == "offtopic":
            resp.update(status="info", answer=t("route_offtopic", lang))
            resp["suggestions"] = [{"label": j["label"][lang], "query": j["query"][lang]} for j in JOURNEYS[:3]]
            return resp
        if g.route == "greeting":
            resp.update(status="info", answer=t("greeting", lang))
            resp["suggestions"] = [{"label": j["label"][lang], "query": j["query"][lang]} for j in JOURNEYS[:3]]
            return resp
        if g.pii:
            resp["caveats"].append(t("pii_notice", lang))

        # 2. Understand
        u = understand(g.masked_text, sess.ctx, st.normalizer, lang_pref)
        lang = u.lang
        resp["language"] = lang
        resp["trace"]["understand"] = {
            "language": lang, "corrected": u.corrected, "normalized": u.normalized, "rewritten": u.rewritten,
            "products": u.products, "category": u.category, "topic": u.topic, "compare": u.compare,
            "definition": u.definition, "suitability": u.suitability, "followup": u.followup,
            "inherited": u.inherited}
        product = u.products[0] if len(u.products) == 1 else None
        query_n = u.rewritten or u.normalized

        # circuit breaker: search-only fallback
        cfg = self.config()
        if cfg["search_only"] or self.breaker.in_flight > cfg["max_in_flight"]:
            hits = st.retriever.hybrid(u.original, query_n, k=3, product=product, topic=u.topic, category=u.category)
            resp.update(status="search_only", answer=t("search_only", lang))
            self._cards(st, resp, [h.chunk for h in hits])
            return resp

        # suitability: ask questions, never pick
        if u.suitability and not u.compare:
            resp.update(status="clarify", answer=t("clarify", lang),
                        clarify={"questions": [{"q": q["q"][lang], "options": [o[lang] for o in q["options"]]}
                                               for q in CLARIFY]})
            label = CHIPS["compare"][lang]
            resp["suggestions"] = [{"label": label, "query": label}]
            self._update_ctx(sess, u, None, None)
            return resp

        # cache
        key = (st.version, lang, query_n, tuple(u.products), u.category, u.topic, u.compare)
        cached = self.cache.get(key)
        if cached is not None:
            out = copy.deepcopy(cached)
            out.update(session_id=sess.id, cached=True, pii_masked=g.pii)
            out["caveats"] = list(out["caveats"]) + ([t("pii_notice", lang)] if g.pii else [])
            self._update_ctx(sess, u, out.pop("_ctx_product", None), u.topic)
            out.pop("_ctx_product", None)
            return out

        if u.compare:
            self._compare_flow(st, sess, u, resp, lang)
        else:
            self._facts_flow(st, sess, u, resp, lang, product, query_n)
        resp["_tokens"] = resp.get("_tokens", 0) or int(len(text) / 4 + 700)
        self._add_related(resp, f"{query_n} {u.original}", lang)
        if resp["status"] in ("verified", "partial", "abstained"):
            stash = copy.deepcopy(resp)
            stash["_ctx_product"] = resp.get("_ctx_product")
            self.cache.put(key, stash)
        resp.pop("_ctx_product", None)
        return resp

    def _page_by_hint(self, st: EngineState, *hints: str) -> dict | None:
        for hint in hints:
            for url, p in st.idx["pages"].items():
                if hint in url:
                    return {"title": p["title"], "url": url}
        return None

    # ---- facts flow ------------------------------------------------------------------------------
    def _facts_flow(self, st, sess, u, resp, lang, product, query_n) -> None:
        retr = st.retriever
        if u.topic == "support":  # generic wording ("account not opening") must still reach the support page
            query_n = f"{query_n} {domain.TOPIC_WORDS['support']} unable complete process grievance"
        hits = retr.hybrid(u.original, query_n, k=6, product=product, topic=u.topic, category=u.category)
        conf = confidence(hits)
        if u.topic == "support" and hits:  # a support answer needs the steps and the channels from the same page
            have = {h.chunk["id"] for h in hits}
            by_url: dict[str, int] = {}
            for c in retr.docs:  # the support page with the most published steps and channels answers
                if c["page_type"] == "support":
                    by_url[c["url"]] = by_url.get(c["url"], 0) + sum(
                        1 for f in c["facts"] if f.get("topic") == "support" and f["kind"] != "sentence")
            top_url = max(by_url, key=by_url.get) if by_url else min(hits, key=lambda h: h.chunk["rank"]).chunk["url"]
            hits = hits + [Hit(c) for c in retr.docs if c["url"] == top_url and c["id"] not in have]
        resp["trace"]["retrieval"] = {"confidence": round(conf, 3), "hits": [h.brief() for h in hits[:5]]}
        if u.topic == "interest" and hits:  # a rate table is numbers, so it ranks low lexically: pull in the whole table page
            have = {h.chunk["id"] for h in hits}
            rate_urls = {h.chunk["url"] for h in hits if h.chunk["page_type"] == "interest_rates"}
            if product:  # with thousands of FAQ/blog chunks about "interest", the product's own rate page must still be consulted
                rate_urls |= {c["url"] for c in retr.docs if c["page_type"] == "interest_rates" and c.get("product") == product}
            hits = hits + [Hit(c) for c in retr.docs if c["url"] in rate_urls and c["id"] not in have]

        m = OUT_OF_CATALOG.search(u.original + " " + u.normalized)
        out_of_scope = bool(m) and any(s not in retr.vocab for s in content_stems(m.group(0)))
        if out_of_scope or conf < CONFIDENCE_THRESHOLD or not hits:
            return self._abstain(resp, lang, hits, "not_found")

        today = self.today()
        link_ok = lambda url: url in st.idx["pages"] and url not in st.failed
        attempts: list[tuple[Draft, VerifyReport]] = []
        exclude: set[str] = set()
        for attempt in range(2):
            draft = generate(hits, topic=u.topic, product=product, category=u.category,
                             query_original=u.original, query_normalized=query_n, exclude=exclude)
            if not draft.claims:
                break
            text_all = self._text(draft, {c["id"] for c in draft.claims}, lang, {}, [])
            rep = verify(draft, retr, st.conflicts, today=today, link_ok=link_ok, answer_text=text_all)
            attempts.append((draft, rep))
            if rep.ok:
                break
            exclude |= rep.failed_chunks(draft)
        resp["trace"]["generate"] = {"attempts": len(attempts)}
        if not attempts:
            return self._abstain(resp, lang, hits, "not_covered" if u.topic == "faq" else "not_found")
        draft, rep = max(attempts, key=lambda a: (a[1].ok, len(a[1].supported_ids())))
        if not rep.supported_ids():
            return self._abstain(resp, lang, hits, "not_found", gaps=rep.gaps)
        resp["trace"]["verify"] = {cid: {"status": r["status"], "checks": r["checks"], "problems": r["problems"]}
                                   for cid, r in rep.results.items()}
        self._finish_facts(st, sess, u, resp, lang, draft, rep, hits, today, link_ok)

    def _finish_facts(self, st, sess, u, resp, lang, draft, rep, hits, today, link_ok) -> None:
        ok_ids = {cid for cid, r in rep.results.items() if r["status"] == "verified"}
        conflict_ids = {cid for cid, r in rep.results.items() if r["status"] == "conflict"}
        extra: list[dict] = []
        results = dict(rep.results)
        conflict_blocks: list[dict] = []
        for key in {f"{c.get('product')}:{c.get('topic')}" for c in draft.claims if c["id"] in conflict_ids}:
            entry = st.conflicts[key]
            conflict_blocks.append(entry)
            for s in entry["sources"]:
                chunk = st.retriever.by_id.get(s["chunk_id"])
                if not chunk:
                    continue
                for f in chunk["facts"]:
                    if f["id"] in s["fact_ids"]:
                        cl = _claim(900 + len(extra), f, chunk)
                        cl["id"] = f"x{len(extra) + 1}"
                        cl["conflict_source"] = s["url"]
                        extra.append(cl)
                        results[cl["id"]] = verify_claim(cl, st.retriever, today=today, link_ok=link_ok)
        used = [c for c in draft.claims if c["id"] in ok_ids] + extra
        cites = self._cite_map(used)
        blocks, answer = self._layout(draft, ok_ids, lang, cites, conflict_blocks, extra)
        if not conflict_blocks and not extra and not any(b["t"] == "grid" for b in blocks):  # conflicts and rate grids keep the literal layout
            facts = [b["text"] for b in blocks if b["t"] in ("h", "li", "n", "text")]
            names = [domain.product_name(p) for p in draft.products]
            written, info = llm.compose(u.original, lang, facts, names)
            resp["trace"]["llm"] = info
            resp["_tokens"] = info.get("tokens", 0)
            if written:
                resp["trace"]["extractive_answer"] = answer
                written[0]["cite"] = sorted(set(cites.values()))
                blocks = written
                answer = "\n".join(b["text"] for b in written)
        gaps = rep.gaps
        if gaps:
            blocks.append({"t": "note", "text": t("gaps_intro", lang, gaps="; ".join(gaps))})
            answer += "\n" + blocks[-1]["text"]
        # caveats
        for cv in draft.caveats:
            resp["caveats"].append(t(f"{cv}_caveat", lang))
        if (not u.products and draft.product and u.category and draft.topic not in ("fees", "schedule", "support", "faq")
                and len(domain.products_in_category(u.category)) > 1 and len(draft.products) == 1):
            resp["caveats"].append(t("ambiguous_product", lang, product=domain.product_name(draft.product)))
        if draft.topic == "support":
            blocks.append({"t": "note", "text": t("support_channel", lang)})
            answer += "\n" + t("support_channel", lang)
        resp.update(status="verified" if not gaps else "partial", answer=answer, blocks=blocks, gaps=gaps)
        resp["conflicts"] = [self._public_conflict(e) for e in conflict_blocks]
        outranked = [self._public_conflict(e) for e in rep.conflicts if e["type"] == "outranked"]
        resp["conflicts"] += [c for c in outranked if c not in resp["conflicts"]]
        resp["citations"] = self._proof_cards(st, used, results, cites, today)
        resp["suggestions"] = self._chips(lang, domain.PRODUCTS[draft.product]["category"] if draft.product else u.category,
                                          u.topic)
        resp["_ctx_product"] = draft.product
        self._update_ctx(sess, u, draft.product, u.topic)

    def _public_conflict(self, e: dict) -> dict:
        return {"id": e["id"], "type": e["type"], "status": e.get("status"), "product": e.get("product"),
                "topic": e.get("topic"), "winner_url": e.get("winner_url"),
                "sources": [{k: s[k] for k in ("url", "title", "rank_label", "effective_from", "values")} for s in e["sources"]]}

    def _abstain(self, resp: dict, lang: str, hits, key: str, gaps: list[str] | None = None) -> None:
        closest = self._closest(hits)
        resp["status"] = "abstained"
        parts = [t(key, lang)]
        if closest:
            parts.append(t("closest_page", lang, title=closest["title"]))
            resp["closest_page"] = closest
        parts.append(t("support_channel", lang))
        resp["answer"] = "\n".join(parts)
        resp["blocks"] = [{"t": "text", "text": p} for p in parts]
        resp["gaps"] = gaps or []

    # ---- compare flow ---------------------------------------------------------------------------------
    def _compare_flow(self, st, sess, u, resp, lang) -> None:
        retr = st.retriever
        indexed = {c["product"] for c in retr.docs if c.get("product")}
        products = [p for p in u.products if p in indexed]
        if len(products) < 2:
            cat = u.category or (domain.PRODUCTS[u.products[0]]["category"] if u.products else None)
            if cat is None:
                resp.update(status="info", answer=t("no_context", lang))
                return
            products = [p for p in domain.products_in_category(cat) if p in indexed]
        if len(products) < 2:
            return self._abstain(resp, lang, [], "not_found")
        topics = [u.topic] if u.topic in COMPARE_TOPICS else None
        today = self.today()
        link_ok = lambda url: url in st.idx["pages"] and url not in st.failed
        exclude: set[str] = set()
        attempts = []
        for _ in range(2):
            draft = generate_compare(retr, products, topics, exclude)
            if not draft.claims:
                break
            rep = verify(draft, retr, st.conflicts, today=today, link_ok=link_ok,
                         answer_text=" ".join(domain.product_name(p) for p in products))
            attempts.append((draft, rep))
            if rep.ok:
                break
            exclude |= rep.failed_chunks(draft)
        if not attempts:
            return self._abstain(resp, lang, [], "not_found")
        draft, rep = max(attempts, key=lambda a: (a[1].ok, len(a[1].supported_ids())))
        if not rep.supported_ids():
            return self._abstain(resp, lang, [], "not_found", gaps=rep.gaps)
        resp["trace"]["verify"] = {cid: {"status": r["status"], "problems": r["problems"]} for cid, r in rep.results.items()}
        results = dict(rep.results)
        by_id = {c["id"]: c for c in draft.claims}
        shown = [c for c in draft.claims if rep.results[c["id"]]["status"] in ("verified", "conflict")]
        # conflicting cells: also cite the alternative sources
        alt: dict[str, list[dict]] = {}
        for c in shown:
            if rep.results[c["id"]]["status"] == "conflict":
                entry = st.conflicts[f"{c['product']}:{c['topic']}"]
                lst = []
                for s in entry["sources"]:
                    chunk = retr.by_id[s["chunk_id"]]
                    for f in chunk["facts"]:
                        if f["id"] in s["fact_ids"]:
                            cl = _claim(900 + len(lst), f, chunk)
                            cl["id"] = f"{c['id']}x{len(lst) + 1}"
                            results[cl["id"]] = verify_claim(cl, retr, today=today, link_ok=link_ok)
                            cl["_date"] = s["effective_from"]
                            lst.append(cl)
                alt[c["id"]] = lst
                resp["conflicts"].append(self._public_conflict(entry))
        used = shown[:]
        for lst in alt.values():
            used += lst
        cites = self._cite_map(used)
        rows = []
        for row in draft.table["rows"]:
            cells = []
            for ids in row["cells"]:
                ids = [i for i in (ids or []) if i in by_id and rep.results[i]["status"] in ("verified", "conflict")]
                if not ids:
                    cells.append({"text": MISSING[lang], "cites": [], "status": "missing"})
                    continue
                if rep.results[ids[0]]["status"] == "conflict":
                    alts = alt.get(ids[0], [])
                    txt = " / ".join(f"{a['value']} ({a['_date'] or 'undated'})" for a in alts)
                    cells.append({"text": txt, "cites": sorted({cites[a["chunk_id"]] for a in alts}), "status": "conflict"})
                else:
                    cells.append({"text": ", ".join(by_id[i]["value"] for i in ids),
                                  "cites": sorted({cites[by_id[i]["chunk_id"]] for i in ids}), "status": "ok"})
            label = TOPIC_LABELS.get(row["topic"], {"en": row["topic"]})
            rows.append({"topic": row["topic"], "label": label.get(lang) or label["en"], "cells": cells})
        resp["table"] = {"columns": [c["name"] for c in draft.table["columns"]], "rows": rows}
        resp["conflicts"] = [c for i, c in enumerate(resp["conflicts"]) if c not in resp["conflicts"][:i]]
        lines = [t("compare_intro", lang)]
        for r in rows:
            lines.append(f"{r['label']}: " + " | ".join(f"{n}: {c['text']}" for n, c in zip(resp["table"]["columns"], r["cells"])))
        lines.append(t("compare_no_pick", lang))
        resp["answer"] = "\n".join(lines)
        resp["blocks"] = [{"t": "text", "text": t("compare_intro", lang)}, {"t": "text", "text": t("compare_no_pick", lang)}]
        resp["gaps"] = rep.gaps
        resp["status"] = "verified" if not rep.gaps else "partial"
        if any(c["status"] == "conflict" for r in rows for c in r["cells"]):
            resp["caveats"].append(t("conflict_intro", lang))
        resp["citations"] = self._proof_cards(st, used, results, cites, today)
        resp["suggestions"] = self._chips(lang, domain.PRODUCTS[products[0]]["category"], "compare")
        self._update_ctx(sess, u, None, None)
        sess.ctx.last_category = domain.PRODUCTS[products[0]]["category"]

    # ---- composition -------------------------------------------------------------------------------------
    @staticmethod
    def _cite_map(claims: list[dict]) -> dict[str, int]:
        cites: dict[str, int] = {}
        for c in claims:
            cites.setdefault(c["chunk_id"], len(cites) + 1)
        return cites

    def _header(self, d: Draft, lang: str) -> str:
        if d.topic is None or d.topic == "overview":
            return t("h_generic", lang)
        key = f"h_{d.topic}"
        if d.product and len(d.products) <= 1:
            label = domain.product_name(d.product)
        elif d.products:
            cats = {domain.PRODUCTS[p]["category"] for p in d.products if p in domain.PRODUCTS}
            label = CATEGORY_LABEL.get(next(iter(cats))) if len(cats) == 1 else "AU"
        else:
            label = "AU"
        from .i18n import T
        return t(key if key in T else "h_generic", lang, product=label)

    def _text(self, d: Draft, ids: set[str], lang: str, cites: dict, conflict_blocks: list) -> str:
        return self._layout(d, ids, lang, cites or {c["chunk_id"]: 0 for c in d.claims}, conflict_blocks, [])[1]

    def _layout(self, d: Draft, ids: set[str], lang: str, cites: dict, conflict_blocks: list, extra: list):
        claims = [c for c in d.claims if c["id"] in ids]
        blocks: list[dict] = []
        lines: list[str] = []
        if d.topic == "faq" and claims:
            c = claims[0]
            blocks.append({"t": "text", "text": c["value"], "cite": [cites[c["chunk_id"]]]})
            return blocks, c["value"]
        if d.topic == "schedule" and claims:
            c = claims[0]
            title = self._title_of(c)
            head = t("h_schedule", lang, title=title)
            blocks.append({"t": "text", "text": head})
            blocks.append({"t": "li", "text": c["text"], "cite": [cites[c["chunk_id"]]]})
            return blocks, head + "\n" + c["text"]
        if claims or conflict_blocks:
            head = self._header(d, lang)
            blocks.append({"t": "h", "text": head})
            lines.append(head)
            grid = self._grid(claims, cites) if not conflict_blocks else None
            if grid:  # a rate table with several value columns (general / senior citizen ...) keeps its column names
                blocks.append(grid)
                lines += [f"- {c['text']}" for c in claims]
                return blocks, "\n".join(lines)
            multi = len(d.products) > 1
            for i, c in enumerate(claims, 1):
                txt = c["text"]
                if multi and c.get("product") and not (c["kind"] == "row" and c["label"].lower().startswith("au ")):
                    txt = f"{domain.product_name(c['product'])}: {txt}"
                kind = "n" if d.layout == "numbered" else "li"
                blocks.append({"t": kind, "n": i, "text": txt, "cite": [cites[c["chunk_id"]]]})
                lines.append(f"{i}. {txt}" if kind == "n" else f"- {txt}")
        if conflict_blocks:
            blocks.append({"t": "note", "text": t("conflict_intro", lang)})
            lines.append(t("conflict_intro", lang))
            for e in conflict_blocks:
                for s in e["sources"]:
                    txt = f"{domain.product_name(e.get('product')) or ''} {', '.join(s['values'])} - {s['title']} ({s['effective_from'] or 'undated'})".strip()
                    cite = [cites[s["chunk_id"]]] if s["chunk_id"] in cites else []
                    blocks.append({"t": "li", "text": txt, "cite": cite})
                    lines.append(f"- {txt}")
        return blocks, "\n".join(lines)

    @staticmethod
    def _grid(claims: list[dict], cites: dict) -> dict | None:
        heads = claims[0].get("headers") if claims else None
        if not heads or len(heads) < 3 or len(claims) < 2:
            return None
        rows = []
        for c in claims:
            cells = [x.strip() for x in str(c["value"]).split("|")]
            if c.get("kind") != "row" or c.get("headers") != heads or len(cells) != len(heads) - 1:
                return None
            rows.append({"label": c["label"], "cells": cells, "cite": [cites[c["chunk_id"]]]})
        return {"t": "grid", "columns": heads, "rows": rows}

    def _title_of(self, claim: dict) -> str:
        chunk = self.st.retriever.by_id.get(claim["chunk_id"]) if self.st else None
        return chunk["title"] if chunk else ""

    def _proof_cards(self, st, claims: list[dict], results: dict, cites: dict, today: date) -> list[dict]:
        cards: dict[str, dict] = {}
        for c in claims:
            chunk = st.retriever.by_id.get(c["chunk_id"])
            if not chunk:
                continue
            n = cites[c["chunk_id"]]
            card = cards.setdefault(c["chunk_id"], {
                "n": n, "title": chunk["title"], "url": chunk["url"], "breadcrumb": " > ".join(chunk["breadcrumb"]),
                "page_type": chunk["page_type"], "rank": chunk["rank"], "rank_label": domain.rank_label(chunk["rank"]),
                "quotes": [], "published": chunk.get("published"), "effective_from": chunk.get("effective_from"),
                "last_crawled": chunk.get("last_crawled"), "verified_on": today.isoformat(),
                "flags": chunk.get("flags", []), "checks": {}})
            if c["quote"] not in card["quotes"]:
                card["quotes"].append(c["quote"])
            for k, v in results.get(c["id"], {}).get("checks", {}).items():
                card["checks"][k] = card["checks"].get(k, True) and v
        out = sorted(cards.values(), key=lambda x: x["n"])
        for card in out:
            card["check_labels"] = [{"id": k, "label": CHECK_LABELS.get(k, k), "ok": v} for k, v in card["checks"].items()]
        return out

    def _cards(self, st, resp: dict, chunks: list[dict]) -> None:
        seen = set()
        for ch in chunks:
            if ch["url"] in seen:
                continue
            seen.add(ch["url"])
            resp["citations"].append({"n": len(seen), "title": ch["title"], "url": ch["url"],
                                      "breadcrumb": " > ".join(ch["breadcrumb"]), "rank_label": domain.rank_label(ch["rank"]),
                                      "quotes": [], "published": ch.get("published"),
                                      "effective_from": ch.get("effective_from"), "last_crawled": ch.get("last_crawled"),
                                      "check_labels": []})
        resp["blocks"] = [{"t": "text", "text": resp["answer"]}]
