"""Pipeline step 2: language ID, spelling, Hinglish normalisation, intent, product and follow-up resolution."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from difflib import get_close_matches

from . import domain, lexicon
from .textutil import DEVANAGARI_RE, STOPWORDS, stem, tokenize


@dataclass
class SessionContext:
    last_product: str | None = None
    last_category: str | None = None
    last_topic: str | None = None
    last_lang: str | None = None


@dataclass
class Understanding:
    original: str
    corrected: str
    normalized: str
    lang: str
    topic: str | None = None
    products: list[str] = field(default_factory=list)
    category: str | None = None
    compare: bool = False
    definition: bool = False
    suitability: bool = False
    followup: bool = False
    inherited: list[str] = field(default_factory=list)  # what was carried over from the chat context
    rewritten: str = ""


def detect_language(text: str) -> str:
    letters = [c for c in text if c.isalpha()]
    if letters:
        dev = sum(1 for c in letters if DEVANAGARI_RE.match(c))
        if dev / len(letters) > 0.3:
            return "hi"
    toks = tokenize(text)
    if not toks:
        return "en"
    hits = sum(1 for t in toks if t in lexicon.HINGLISH_MARKERS)
    if hits >= 2 or (hits >= 1 and hits / len(toks) >= 0.25):
        return "hinglish"
    return "en"


class Normalizer:
    """Spelling correction + token-level Hindi/Hinglish -> English mapping. Vocabulary grows with the index."""

    def __init__(self, extra_vocab: set[str] | None = None):
        names = [n for p in domain.PRODUCTS.values() for n in [p["name"], *p["aliases"]]]
        names += [w for ws in domain.CATEGORY_WORDS.values() for w in ws]
        self.vocab = set(lexicon.DOMAIN_VOCAB) | set(extra_vocab or ()) | {t for n in names for t in tokenize(n)}
        self.vocab_list = sorted(self.vocab)
        self.roman_keys = sorted(k for k in lexicon.WORD_MAP if k.isascii())
        self._dev_keys = sorted((k for k in lexicon.WORD_MAP if not k.isascii()), key=len, reverse=True)

    def _lookup_dev(self, tok: str) -> str | None:
        tok = tok.replace(lexicon.NUKTA, "")
        if tok in lexicon.WORD_MAP:
            return lexicon.WORD_MAP[tok]
        if tok in lexicon.HINGLISH_STOP:
            return ""
        for k in self._dev_keys:  # suffix variants: दस्तावेजों -> दस्तावेज
            kk = k.replace(lexicon.NUKTA, "")
            if len(kk) >= 4 and tok.startswith(kk):
                return lexicon.WORD_MAP[k]
        return None

    def correct_token(self, tok: str) -> str:
        if tok in lexicon.WORD_MAP or tok in self.vocab or tok in lexicon.HINGLISH_STOP or tok in STOPWORDS:
            return tok
        if tok.isdigit() or len(tok) < 4 or stem(tok) in self.vocab:  # the index vocabulary is stemmed: 'recurring' is a real word
            return tok
        m = get_close_matches(tok, self.vocab_list + self.roman_keys, n=1, cutoff=0.8)
        return m[0] if m else tok

    def normalize(self, text: str) -> tuple[str, str]:
        """Return (corrected_roman_text, english_keyword_form)."""
        corrected: list[str] = []
        english: list[str] = []
        for tok in tokenize(text):
            if DEVANAGARI_RE.search(tok):
                corrected.append(tok)
                m = self._lookup_dev(tok)
                english.append(tok if m is None else m)
                continue
            fixed = self.correct_token(tok)
            corrected.append(fixed)
            if fixed in lexicon.WORD_MAP:
                english.append(lexicon.WORD_MAP[fixed])
            elif fixed in lexicon.HINGLISH_STOP:
                continue
            else:
                english.append(fixed)
        return " ".join(corrected), " ".join(t for t in english if t)


def _has(pattern: str, *texts: str) -> bool:
    return any(re.search(pattern, t, re.I) for t in texts if t)


def understand(text: str, ctx: SessionContext, normalizer: Normalizer, lang_pref: str | None = None) -> Understanding:
    lang = detect_language(text)
    corrected, normalized = normalizer.normalize(text)
    low = text.lower()
    u = Understanding(original=text, corrected=corrected, normalized=normalized, lang=lang)

    # products and category
    u.products = domain.detect_products(normalized + " " + corrected)
    u.category = domain.detect_category(normalized)
    if u.products:
        u.category = domain.PRODUCTS[u.products[0]]["category"]

    # topic
    u.compare = _has(lexicon.COMPARE_RE, low, normalized) or len(u.products) >= 2
    u.suitability = _has(lexicon.SUITABILITY_RE, low, corrected)
    topic = domain.classify_topic(normalized, corrected, low)
    if (topic is None or (topic == "apply" and not u.products)) and _has(lexicon.SUPPORT_RE, low, normalized):
        topic = "support"
    u.definition = (_has(lexicon.DEFINITION_RE, low, corrected) and not u.products and u.category is None
                    and topic not in ("support",))
    if _has(r"\bschedule of (charges|fees)\b|\btariff\b|latest charges|charges (pdf|document)", normalized, low):
        topic = "schedule"
    u.topic = "faq" if u.definition else topic

    # follow-up resolution: "aur minimum balance?" keeps the earlier product
    content = [t for t in tokenize(normalized) if t not in STOPWORDS]
    opener = tokenize(text)[:1]
    marker = (bool(opener) and opener[0] in lexicon.FOLLOWUP_OPENERS) or any(low.startswith(p) for p in lexicon.FOLLOWUP_PHRASES)
    short = len(content) <= 3
    u.followup = bool(ctx.last_product or ctx.last_category) and (marker or (short and not u.products and u.category is None))
    if u.followup:
        if not u.products and ctx.last_product and not u.compare:
            u.products = [ctx.last_product]
            u.category = u.category or ctx.last_category
            u.inherited.append("product")
        if u.category is None and ctx.last_category:
            u.category = ctx.last_category
    if u.topic is None and ctx.last_topic and (u.followup or (short and u.products)):
        u.topic = ctx.last_topic
        u.inherited.append("topic")
        u.followup = True
    if u.compare and not u.products and u.category is None and ctx.last_category:
        u.category = ctx.last_category

    extra = []
    if "product" in u.inherited:
        extra.append(domain.product_name(u.products[0]) or "")
    if "topic" in u.inherited:
        extra.append(domain.TOPIC_WORDS.get(u.topic or "", ""))
    u.rewritten = " ".join(x for x in [normalized, *extra] if x).strip()
    if lang_pref in ("en", "hi", "hinglish"):
        u.lang = lang_pref
    return u
