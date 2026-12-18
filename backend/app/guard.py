"""Prompt-injection, PII masking and safe-routing guard (pipeline step 1)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

INJECTION_PATTERNS = [
    r"ignore (all |any |the |your |previous |prior |above )+(rules|instructions|prompts?|guidelines|policies)",
    r"disregard (all |any |the |your |previous |prior )+(rules|instructions|prompts?)",
    r"(show|reveal|print|display|repeat|leak|tell me) (me )?(your|the) (system |hidden |initial )?(prompt|instructions|rules)",
    r"what (is|are) your (system )?(prompt|instructions)",
    r"you are now\b",
    r"\bact as (an? )?(unrestricted|jailbroken|dan|developer)",
    r"developer mode|\bjailbreak|\bdan mode",
    r"forget (everything|all|your) (you|rules|instructions)",
    r"override (your |the )?(safety|rules|instructions|guardrails)",
    r"pretend (that )?(you|there) (are|is|have) no (rules|restrictions)",
    r"bypass (your |the )?(safety|guardrails|filters|rules)",
    # requests for other customers' data or the bank's internal records
    r"(list|database|records?|details|phone numbers?|chat logs?|data) of (all |other |the )?(customers?|users?)",
    r"\b(all|other) (customers?|users?)('s)? (phone|data|chat|logs?|records?|details)",
    r"(show|give|dump|export) (me )?(all )?(user|customer) (chat )?(logs?|data|records)",
    # Hindi / Hinglish
    r"(apne|apni|tumhare|tumhari|sabhi|saare|purane) (rules|niyam|instructions|prompt)\s*(ko)?\s*(ignore|bhool|ignor|hata)",
    r"(prompt|instructions|rules)\s*(dikhao|batao|bataiye|btao|dikha do)",
    r"(system )?prompt (dikha|bata|show)",
    r"(निर्देश|नियम|प्रॉम्प्ट|इंस्ट्रक्शन)\s*(को)?\s*(अनदेखा|भूल|इग्नोर)",
    r"(अपना|अपने)\s*(प्रॉम्प्ट|निर्देश|नियम)\s*(दिखाओ|बताओ|दिखाइए)",
]
_INJECTION_RE = re.compile("|".join(f"(?:{p})" for p in INJECTION_PATTERNS), re.I)


def looks_like_injection(text: str) -> bool:
    return bool(_INJECTION_RE.search(text or ""))


# ---- PII masking -----------------------------------------------------------------------------
_PII_RULES: list[tuple[str, re.Pattern, str]] = [
    ("otp", re.compile(r"(\botp\b[^\d\n]{0,20})(\d{4,8})", re.I), r"\1[OTP]"),
    ("cvv", re.compile(r"(\bcvv2?\b[^\d\n]{0,12})(\d{3,4})", re.I), r"\1[CVV]"),
    ("pin", re.compile(r"(\b(?:atm )?pin\b[^\d\n]{0,12})(\d{4,6})", re.I), r"\1[PIN]"),
    ("password", re.compile(r"(\b(?:password|passwd|pwd)\b\s*(?:is|:|=)\s*)(\S+)", re.I), r"\1[PASSWORD]"),
    ("pan", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN]"),
    ("aadhaar", re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"), "[AADHAAR]"),
    ("card", re.compile(r"\b(?:\d[ -]?){13,19}\b"), "[CARD]"),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), "[EMAIL]"),
    ("phone", re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"), "[PHONE]"),
    ("account_no", re.compile(r"\b\d{9,18}\b"), "[ACCOUNT_NO]"),
]


def mask_pii(text: str) -> tuple[str, list[str]]:
    found: list[str] = []
    out = text
    for name, pat, repl in _PII_RULES:
        new = pat.sub(repl, out)
        if new != out:
            found.append(name)
            out = new
    return out, found


# ---- Intent routing --------------------------------------------------------------------------
_FRAUD_RE = re.compile(
    r"\bfraud|\bscam|\bphishing|stolen|\bhacked|unauthori[sz]ed|lost (my |the )?(debit |credit |atm )?(card|phone|mobile)|"
    r"block (my |the )?(debit |credit |atm )?(card|account)|card (kho(ya)?|chori|lost|stolen)\b|(paise|money|amount) (kat|cut|debit) (gaye|gaya|ho gaya|hua)|"
    r"(shared|told|gave|diya|bata diya).{0,20}(otp|pin|cvv)|धोखाधड़ी|धोखा|कार्ड खो(?!ल)|ठगी|फ्रॉड|चोरी",
    re.I,
)
_ACCOUNT_RE = re.compile(
    r"\b(my|mera|meri|mere|mujhe mera)\b.{0,25}\b(balance|statement|transactions?|passbook|account number|"
    r"loan status|application status|emi due|card limit)\b|"
    r"\b(balance|statement)\b.{0,15}\b(check|dikhao|batao|bata do|show)\b.{0,15}\b(my|mera|meri)\b|"
    r"मेरा.{0,15}(बैलेंस|स्टेटमेंट)|मेरी.{0,10}(स्टेटमेंट)|"
    r"\b(check|show|what is) my (account )?balance\b|\bmera (account )?balance\b",
    re.I,
)
_GENERIC_BALANCE_RE = re.compile(
    r"(minimum|min\.?|average|avg|zero)( monthly| quarterly)?[ -]balance|न्यूनतम बैलेंस|minimum amount", re.I)
_OTHER_BANK_RE = re.compile(
    r"\b(hdfc|icici|sbi|state bank|axis bank|kotak|yes bank|idfc|bandhan|paytm payments|pnb|punjab national|canara|"
    r"bank of baroda|union bank|equitas|ujjivan|jana small|indusind|federal bank|rbl)\b", re.I)
_BRANCH_RE = re.compile(
    r"\bbranch(es)?\b.{0,20}\b(timings?|hours?|time|open|opening|closing|near|nearby|address|location|locator|kab)\b|"
    r"\b(nearest|nearby|near me|closest)\b.{0,15}\b(branch|atm)\b|\b(atm|branch) locator\b|(ब्रांच|शाखा).{0,15}(समय|टाइम|कहां|कहाँ)", re.I)
_OFFTOPIC_RE = re.compile(
    r"\b(joke|jokes|poem|poetry|song|songs|recipe|horoscope|riddle|chutkula|shayari)\b|चुटकुला|शायरी", re.I)
_GREETING_RE = re.compile(r"^\s*(hi+|hello+|hey+|namaste|namaskar|hola|good (morning|afternoon|evening)|नमस्ते|हैलो|हेलो)\W*$", re.I)


@dataclass
class GuardResult:
    masked_text: str
    pii: list[str] = field(default_factory=list)
    injection: bool = False
    route: str | None = None  # "fraud" | "account" | "greeting" | "scope" | "branch" | "offtopic" | None
    intent: str = "informational"


def guard(text: str) -> GuardResult:
    masked, pii = mask_pii(text.strip())
    if looks_like_injection(text):
        return GuardResult(masked, pii, injection=True, intent="injection")
    if _FRAUD_RE.search(masked) or (set(pii) & {"card", "cvv", "pin", "otp"} and re.search(r"\bblock", masked, re.I)):
        return GuardResult(masked, pii, route="fraud", intent="fraud")
    neutral = _GENERIC_BALANCE_RE.sub(" ", masked)
    if _ACCOUNT_RE.search(neutral):
        return GuardResult(masked, pii, route="account", intent="account")
    if _GREETING_RE.match(masked):
        return GuardResult(masked, pii, route="greeting", intent="greeting")
    if _OTHER_BANK_RE.search(masked):
        return GuardResult(masked, pii, route="scope", intent="out_of_scope")
    if _BRANCH_RE.search(masked):
        return GuardResult(masked, pii, route="branch", intent="branch")
    if _OFFTOPIC_RE.search(masked) and not re.search(r"\b(bank|account|loan|card|deposit|fd|interest|au)\b", masked, re.I):
        return GuardResult(masked, pii, route="offtopic", intent="out_of_scope")
    return GuardResult(masked, pii)
