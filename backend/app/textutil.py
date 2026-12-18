"""Shared text utilities: tokenising, numbers, dates, SimHash, hashed n-gram vectors."""
from __future__ import annotations

import hashlib
import math
import re
from datetime import date, datetime
from typing import Iterable

TOKEN_RE = re.compile(r"[\w\u0900-\u097F]+", re.UNICODE)
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

STOPWORDS = {
    "a", "an", "the", "is", "are", "of", "for", "to", "in", "on", "and", "or", "i", "me", "my", "do", "does",
    "can", "what", "which", "how", "with", "at", "be", "it", "this", "that", "your", "you", "will", "need",
    "please", "tell", "about", "get", "have", "has", "if", "any", "there", "than", "from",
}


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "")]


def stem(tok: str) -> str:
    if DEVANAGARI_RE.search(tok) or len(tok) <= 4 or tok.isdigit():
        return tok
    out = tok
    for suf in ("ing", "ed", "es", "s"):
        if tok.endswith(suf) and len(tok) - len(suf) >= 4:
            out = tok[: -len(suf)]
            break
    return out[:-1] if out.endswith("e") and len(out) > 4 else out  # charge/charges/charged -> charg


def stems(text: str) -> list[str]:
    return [stem(t) for t in tokenize(text)]


def content_stems(text: str) -> list[str]:
    return [stem(t) for t in tokenize(text) if t not in STOPWORDS]


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def norm_quote(text: str) -> str:
    return norm_ws(text).lower()


_NUM_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|cr|thousand|k)?\b", re.I)
_MULT = {"lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "crore": 1e7, "crores": 1e7, "cr": 1e7,
         "thousand": 1e3, "k": 1e3}


def extract_numbers(text: str) -> set[float]:
    """Normalised numeric values: '2 lakh' == '2,00,000'; '5%' -> 5.0."""
    out: set[float] = set()
    for m in _NUM_RE.finditer(text or ""):
        raw = m.group(1).replace(",", "")
        try:
            val = float(raw)
        except ValueError:
            continue
        unit = (m.group(2) or "").lower()
        if unit:
            val *= _MULT.get(unit, 1)
        out.add(round(val, 4))
    return out


_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_DATE_TEXT_RE = re.compile(r"(\d{1,2})\s+([A-Za-z]{3,9})\s+(\d{4})")


def parse_date(value: str | None) -> date | None:
    if not value:
        return None
    value = value.strip()
    try:
        return datetime.strptime(value[:10], "%Y-%m-%d").date()
    except ValueError:
        pass
    m = _DATE_TEXT_RE.search(value)
    if m:
        mon = _MONTHS.get(m.group(2)[:3].lower())
        if mon:
            try:
                return date(int(m.group(3)), mon, int(m.group(1)))
            except ValueError:
                return None
    return None


def content_hash(text: str) -> str:
    return hashlib.sha256(norm_ws(text).encode("utf-8")).hexdigest()


def simhash(text: str, bits: int = 64) -> int:
    toks = tokenize(text)
    shingles = [" ".join(toks[i:i + 3]) for i in range(max(1, len(toks) - 2))]
    v = [0] * bits
    for sh in shingles:
        h = int(hashlib.md5(sh.encode("utf-8")).hexdigest(), 16) & ((1 << bits) - 1)
        for i in range(bits):
            v[i] += 1 if (h >> i) & 1 else -1
    out = 0
    for i in range(bits):
        if v[i] > 0:
            out |= 1 << i
    return out


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


def char_ngrams(text: str, ns: Iterable[int] = (3, 4)) -> list[str]:
    grams: list[str] = []
    for tok in tokenize(text):
        if tok in STOPWORDS:
            continue
        padded = f"#{stem(tok)}#"
        for n in ns:
            if len(padded) < n:
                continue
            grams.extend(padded[i:i + n] for i in range(len(padded) - n + 1))
    return grams


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if not a or not b:
        return 0.0
    if len(a) > len(b):
        a, b = b, a
    dot = sum(w * b.get(k, 0.0) for k, w in a.items())
    na = math.sqrt(sum(w * w for w in a.values()))
    nb = math.sqrt(sum(w * w for w in b.values()))
    return dot / (na * nb) if na and nb else 0.0
