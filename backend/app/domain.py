"""Domain knowledge: product registry, topics, authority hierarchy."""
from __future__ import annotations

import re
from datetime import date

from .config import CORPUS
from .textutil import parse_date

# ---- Authority hierarchy (lower number wins) -------------------------------------------------
RANK_LABELS = {
    1: "Schedule of charges / interest-rate page",
    2: "Official product page",
    3: "Official policy or regulatory document",
    4: "Official FAQ",
    4.5: "Blog (supporting source)",
    5: "Archived or outdated content",
}
PAGE_TYPE_RANK = {
    "charges_schedule": 1,
    "interest_rates": 1,
    "product": 2,
    "policy": 3,
    "support": 3,
    "faq": 4,
    "blog": 4.5,
    "archive": 5,
    "generic": 4.5,
}
# review age in days (deck: 90 days for rates and charges, 365 for FAQs and everything else)
REVIEW_AGE_DAYS = {"charges_schedule": 90, "interest_rates": 90}
DEFAULT_REVIEW_AGE = 365


def rank_for(page_type: str, expiry: str | None, today: date | None = None) -> float:
    today = today or date.today()
    exp = parse_date(expiry)
    if exp and exp < today:
        return 5
    return PAGE_TYPE_RANK.get(page_type, 4.5)


def rank_label(rank: float) -> str:
    return RANK_LABELS.get(rank, RANK_LABELS[4.5])


# ---- Products --------------------------------------------------------------------------------
REAL_PRODUCTS: dict[str, dict] = {
    "au-savings-account": {
        "name": "AU Savings Account", "category": "savings", "default": True,
        "aliases": ["savings account", "saving account", "au savings"]},
    "au-senior-citizen-savings-account": {
        "name": "AU Senior Citizen Savings Account", "category": "savings", "default": False,
        "aliases": ["senior citizen savings account", "senior citizen savings", "senior citizen account"]},
    "au-digital-savings-account": {
        "name": "AU Digital Savings Account", "category": "savings", "default": False,
        "aliases": ["digital savings", "digital savings account", "digital account"]},
    "au-salary-account": {
        "name": "AU Salary Account", "category": "savings", "default": False,
        "aliases": ["salary account", "salary savings account", "salary savings", "zero balance salary"]},
    "au-fixed-deposit": {
        "name": "AU Fixed Deposit", "category": "deposit", "default": True,
        "aliases": ["fixed deposit", "fixed deposits", "term deposit", "fd"]},
    "au-credit-cards": {
        "name": "AU Credit Cards", "category": "credit card", "default": True,
        "aliases": ["credit card", "credit cards", "au credit card"]},
    "au-personal-loan": {
        "name": "AU Personal Loan", "category": "loan", "default": True,
        "aliases": ["personal loan"]},
    "au-home-loan": {
        "name": "AU Home Loan", "category": "loan", "default": False,
        "aliases": ["home loan", "housing loan", "home purchase loan"]},
    "au-car-loan": {
        "name": "AU Car Loan", "category": "loan", "default": False,
        "aliases": ["car loan", "auto loan", "vehicle loan"]},
    "au-two-wheeler-loan": {
        "name": "AU Two-Wheeler Loan", "category": "loan", "default": False,
        "aliases": ["two wheeler loan", "two wheeler", "bike loan", "scooter loan"]},
    "au-gold-loan": {
        "name": "AU Gold Loan", "category": "loan", "default": False,
        "aliases": ["gold loan", "loan against gold"]},
    "au-nri-savings-account": {
        "name": "AU NRI Savings Account", "category": "savings", "default": False,
        "aliases": ["nri savings account", "nri savings", "nri account", "nre account", "nro account"]},
    "au-kids-savings-account": {
        "name": "AU Kids Savings Account", "category": "savings", "default": False,
        "aliases": ["kids savings account", "kids savings", "kids account", "minor savings account", "children savings account"]},
    "au-platinum-savings-account": {
        "name": "AU Platinum Savings Account", "category": "savings", "default": False,
        "aliases": ["platinum savings account", "au platinum savings", "au platinum"]},
    "au-women-savings-account": {
        "name": "AU Women Savings Account", "category": "savings", "default": False,
        "aliases": ["women savings account", "womens savings account", "women's savings account", "women savings"]},
    "au-home-top-up-loan": {
        "name": "AU Home Top Up Loan", "category": "loan", "default": False,
        "aliases": ["home top up loan", "home top-up loan", "home loan top up", "top up loan", "top-up loan"]},
    "au-home-construction-loan": {
        "name": "AU Home Construction Loan", "category": "loan", "default": False,
        "aliases": ["home construction loan", "construction loan", "house construction loan"]},
    "au-home-balance-transfer": {
        "name": "AU Home Loan Balance Transfer", "category": "loan", "default": False,
        "aliases": ["home loan balance transfer", "home balance transfer", "balance transfer", "transfer my home loan"]},
    "au-recurring-deposit": {
        "name": "AU Recurring Deposit", "category": "deposit", "default": False,
        "aliases": ["recurring deposit", "recurring deposits", "rd"]},
    "au-current-account": {
        "name": "AU Current Account", "category": "current account", "default": True,
        "aliases": ["current account", "current accounts", "business account"]},
    "au-home-improvement-loan": {
        "name": "AU Home Improvement Loan", "category": "loan", "default": False,
        "aliases": ["home improvement loan", "home renovation loan", "renovation loan", "home improvement"]},
    "au-debit-card": {
        "name": "AU Debit Card", "category": "debit card", "default": True,
        "aliases": ["debit card", "debit cards", "atm card"]},
}

SAMPLE_PRODUCTS: dict[str, dict] = {
    "au-digital-savings-account": {
        "name": "AU Digital Savings Account", "category": "savings", "default": True,
        "aliases": ["digital savings", "digital account", "digital"]},
    "au-royale-savings-account": {
        "name": "AU Royale Savings Account", "category": "savings", "default": False,
        "aliases": ["royale", "royal"]},
    "au-zero-savings-account": {
        "name": "AU Zero Savings Account", "category": "savings", "default": False,
        "aliases": ["zero savings", "zero balance", "zero account", "zero"]},
    "au-everyday-credit-card": {
        "name": "AU Everyday Credit Card", "category": "credit card", "default": True,
        "aliases": ["everyday credit", "everyday card", "everyday"]},
    "au-personal-loan": {
        "name": "AU Personal Loan", "category": "loan", "default": True,
        "aliases": ["personal loan"]},
}

PRODUCTS: dict[str, dict] = SAMPLE_PRODUCTS if CORPUS == "sample" else REAL_PRODUCTS

CATEGORY_WORDS = {
    "current account": ["current account", "current accounts"],
    "debit card": ["debit card", "debit cards", "atm card"],
    "savings": ["savings", "saving", "bachat"],
    "credit card": ["credit card", "creditcard", "credit"],
    "loan": ["loan", "loans", "karz"],
    "deposit": ["fixed deposit", "fixed deposits", "term deposit", "deposit", "deposits", "fd"],
}


def product_name(slug: str | None) -> str | None:
    return PRODUCTS[slug]["name"] if slug in PRODUCTS else None


def products_in_category(category: str) -> list[str]:
    return [s for s, p in PRODUCTS.items() if p["category"] == category]


def default_product(category: str) -> str | None:
    for s, p in PRODUCTS.items():
        if p["category"] == category and p["default"]:
            return s
    return None


def detect_products(text: str) -> list[str]:
    """Specific products named in normalised English text (aliases, full names)."""
    low = " " + re.sub(r"[^\w\s]", " ", text.lower()) + " "
    spans: dict[str, list[tuple[int, int]]] = {}
    for slug, p in PRODUCTS.items():
        for n in [p["name"].lower()] + p["aliases"]:
            for m in re.finditer(rf"\b{re.escape(n)}\b", low):
                spans.setdefault(slug, []).append(m.span())
    # a generic name inside a longer specific one ('savings account' in 'senior citizen savings account') is not a second product
    found: list[str] = []
    for slug, sp in spans.items():
        def inside_longer(s: int, e: int) -> bool:
            return any(os_ <= s and e <= oe and (oe - os_) > (e - s)
                       for other, osp in spans.items() if other != slug for os_, oe in osp)
        if not all(inside_longer(s, e) for s, e in sp):
            found.append(slug)
    return found


def detect_category(text: str) -> str | None:
    low = " " + text.lower() + " "
    for cat, words in CATEGORY_WORDS.items():
        if any(re.search(rf"\b{re.escape(w)}\b", low) for w in words):
            return cat
    if re.search(r"\baccount\b", low):
        return "savings"
    return None


# ---- Topics ----------------------------------------------------------------------------------
TOPICS = ["schedule", "documents", "min_balance", "interest", "eligibility", "fees", "support", "apply",
          "features", "faq"]

_TOPIC_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("schedule", re.compile(r"schedule of charges|schedule of fees|tariff|\bscheduled? charges\b", re.I)),
    ("documents", re.compile(r"\bdocuments?\b|\bkyc docs?\b|papers required|दस्तावेज", re.I)),
    ("fees", re.compile(r"non-?maintenance|penalt|late fee", re.I)),
    ("min_balance", re.compile(r"minimum balance|min\.? balance|average (monthly|quarterly) balance|\bamb\b|न्यूनतम बैलेंस", re.I)),
    ("interest", re.compile(r"interest|\brates?\b|\broi\b|rate of interest|p\.a\.|ब्याज", re.I)),
    ("eligibility", re.compile(r"eligib|who can|qualif|age (limit|criteria)|minimum age|income proof|what age|how old|\bage (of|to|for)\b|(maximum|minimum|max|min)\.? (loan )?tenure|पात्र", re.I)),
    ("fees", re.compile(r"\bcharges?\b|\bfees?\b|annual fee|joining fee|processing fee|शुल्क", re.I)),
    ("support", re.compile(r"grievance|complain|escalat|unable to|support channel|helpline|customer care|contact (us|number|details)|phone number|nodal|ombudsman|emergency|lost card|fraud", re.I)),
    ("apply", re.compile(r"how to (open|apply)|steps to|open (the|an) account|apply", re.I)),
    ("features", re.compile(r"feature|benefit|debit card|cheque book|tenure|loan amount", re.I)),
]


def classify_topic(*texts: str) -> str | None:
    """Return the first matching topic across the given texts in priority order (label before heading)."""
    for text in texts:
        if not text:
            continue
        for topic, pat in _TOPIC_PATTERNS:
            if pat.search(text):
                return topic
    return None


TOPIC_WORDS = {
    "documents": "documents required", "min_balance": "minimum balance", "interest": "interest rate",
    "eligibility": "eligibility", "fees": "fees charges", "apply": "how to apply open", "features": "features",
    "support": "support steps", "schedule": "schedule of charges", "faq": "",
}


def doc_item_key(text: str) -> str:
    """Normalise a document name so 'Aadhaar Card' == 'Aadhaar' == 'AADHAAR card'."""
    t = re.sub(r"[^\w\s-]", " ", text.lower())
    t = re.sub(r"\b(card|copy|of|the|a|an|latest|recent)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()
