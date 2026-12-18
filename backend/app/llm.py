"""LLM answer writer (optional, after verification).

The evidence pipeline stays in charge: retrieval picks the sources and verify.py checks every claim. The LLM only
rewrites the *already verified* facts into a clear reply in the user's language. Its output is rejected, and the
extractive answer is used instead, when it adds a number, a link or leaves out the account name.
"""
from __future__ import annotations

import re

import httpx

from . import config
from .textutil import extract_numbers

LANG_NAME = {"en": "English", "hi": "Hindi (Devanagari script)", "hinglish": "Hinglish (Hindi written in Roman letters)"}

SYSTEM = """You write replies for AU Sahayak, the assistant on the AU Small Finance Bank website.
You receive a customer question and a list of VERIFIED FACTS taken from official AU pages.

Rules:
- Use only the facts given. Never add, guess or change any number, rate, date, fee, name or condition.
- Copy every number, amount and percentage exactly as written in the facts.
- Answer the question directly in the first sentence, then give the details.
- Be complete: include every fact that is relevant to the question (every condition, amount, tenure, rate, document or
  step). Leave out only facts that clearly do not apply to what was asked (e.g. another customer type's column).
- Use the exact account/product names from the facts (keep them in English) and name every account that appears.
- Write in {language}. Keep it short, plain and friendly; no marketing language.
- For several items use lines starting with "- " (or "1. ", "2. " for ordered steps/documents). No other markdown.
- If the facts only partly answer the question, answer that part and say nothing about the rest.
- Do not mention "facts", sources, links or URLs; the app shows sources separately."""

_BULLET = re.compile(r"^\s*[-*•]\s+(.*)$")
_NUMBERED = re.compile(r"^\s*\d+[.)]\s+(.*)$")
_client: httpx.Client | None = None


def enabled() -> bool:
    return bool(config.LLM_API_KEY) and config.LLM_ENABLED


def _http() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(timeout=config.LLM_TIMEOUT_S)
    return _client


_bedrock_ok = 0  # index in config.BEDROCK_MODELS of the model that last worked


def _bedrock(system: str, user: str, info: dict) -> str:
    """Amazon Bedrock Converse API with a Bedrock API key (bearer token). Falls back to the next configured model
    when one is not enabled for the account."""
    global _bedrock_ok
    body = {"system": [{"text": system}], "messages": [{"role": "user", "content": [{"text": user}]}],
            "inferenceConfig": {"maxTokens": 800, "temperature": 0.2}}
    last: httpx.HTTPStatusError | None = None
    for i in list(range(_bedrock_ok, len(config.BEDROCK_MODELS))) + list(range(_bedrock_ok)):
        model = config.BEDROCK_MODELS[i]
        r = _http().post(f"https://bedrock-runtime.{config.BEDROCK_REGION}.amazonaws.com/model/{model}/converse",
                         headers={"Authorization": f"Bearer {config.LLM_API_KEY}"}, json=body)
        if r.status_code in (403, 404) and len(config.BEDROCK_MODELS) > 1:
            last = httpx.HTTPStatusError("model not available", request=r.request, response=r)
            continue
        r.raise_for_status()
        data = r.json()
        _bedrock_ok = i
        info["model"] = model
        info["tokens"] = int((data.get("usage") or {}).get("totalTokens", 0))
        parts = data["output"]["message"]["content"]
        return "".join(p.get("text", "") for p in parts)
    assert last is not None
    raise last


def _parse(text: str) -> list[dict]:
    blocks: list[dict] = []
    for line in text.strip().splitlines():
        if not line.strip():
            continue
        if m := _BULLET.match(line):
            blocks.append({"t": "li", "text": m.group(1).strip()})
        elif m := _NUMBERED.match(line):
            blocks.append({"t": "n", "text": m.group(1).strip()})
        else:
            blocks.append({"t": "text", "text": line.strip()})
    n = 0
    for b in blocks:
        if b["t"] == "n":
            n += 1
            b["n"] = n
    return blocks


def _acceptable(blocks: list[dict], facts: list[str], question: str, names: list[str]) -> str | None:
    """None when the reply is safe to show, else the reason it was rejected."""
    if not blocks:
        return "empty"
    joined = "\n".join(b["text"] for b in blocks)
    if len(joined) > 1500:
        return "too_long"
    if re.search(r"https?://|www\.", joined, re.I):
        return "contains_link"
    allowed = extract_numbers(" ".join(facts)) | extract_numbers(question)
    extra = extract_numbers(joined) - allowed
    if extra:
        return f"new_numbers:{sorted(extra)[:3]}"
    if names:  # the reply must name an account: the verified one, or any "AU ..." product the facts themselves name
        low = joined.lower()
        named = {m.group(0).lower() for m in re.finditer(r"\bAU [A-Z]\w*(?: [A-Z]\w*)*", " ".join(facts))}
        if not any(n and n.lower() in low for n in names) and not any(n in low for n in named if n != "au"):
            return "account_not_named"
    return None


def compose(question: str, lang: str, facts: list[str], names: list[str]) -> tuple[list[dict] | None, dict]:
    """(blocks, info). blocks is None when the LLM is off, fails or its reply is rejected; info goes into the trace."""
    info: dict = {"provider": config.LLM_PROVIDER, "model": config.LLM_MODEL, "used": False}
    if not enabled() or not facts:
        info["reason"] = "disabled"
        return None, info
    user = f"Question: {question}\n\nVERIFIED FACTS:\n" + "\n".join(f"- {f}" for f in facts)
    system = SYSTEM.format(language=LANG_NAME.get(lang, "English"))
    body = {"model": config.LLM_MODEL, "temperature": 0.2, "max_tokens": 800,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if config.LLM_PROVIDER == "gemini":
        body["reasoning_effort"] = "none"  # no hidden thinking: faster, and the token budget goes to the reply
    try:
        if config.LLM_PROVIDER == "bedrock":
            text = _bedrock(system, user, info)
        else:
            r = _http().post(f"{config.LLM_BASE_URL}/chat/completions",
                             headers={"Authorization": f"Bearer {config.LLM_API_KEY}"}, json=body)
            r.raise_for_status()
            data = r.json()
            text = data["choices"][0]["message"]["content"] or ""
            info["tokens"] = int((data.get("usage") or {}).get("total_tokens", 0))
    except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
        info["reason"] = f"call_failed:{type(e).__name__}"
        return None, info
    blocks = _parse(text)
    why = _acceptable(blocks, facts, question, names)
    if why:
        info["reason"] = f"rejected:{why}"
        return None, info
    info["used"] = True
    return blocks, info
