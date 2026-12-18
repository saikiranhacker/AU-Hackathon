"""Answer verification engine (pipeline step 5): claims, citations, numbers, dates, contradictions."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Callable

from . import domain
from .generate import Draft
from .retrieval import Retriever
from .textutil import extract_numbers, norm_quote, parse_date, stems

CHECK_LABELS = {
    "citation_exists": "Source found", "source_matched": "Source matched", "numbers_match": "Numbers match",
    "date_ok": "Date valid", "link_valid": "Link valid", "account_named": "Account named",
    "no_conflict": "No conflict",
}


@dataclass
class VerifyReport:
    results: dict[str, dict] = field(default_factory=dict)  # claim id -> {status, checks, problems}
    gaps: list[str] = field(default_factory=list)
    conflicts: list[dict] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(r["status"] != "unsupported" for r in self.results.values()) and bool(self.results)

    def supported_ids(self) -> set[str]:
        return {cid for cid, r in self.results.items() if r["status"] != "unsupported"}

    def failed_chunks(self, draft: Draft) -> set[str]:
        by_id = {c["id"]: c for c in draft.claims}
        return {by_id[cid]["chunk_id"] for cid, r in self.results.items() if r["status"] == "unsupported"}


def verify_claim(claim: dict, retriever: Retriever, *, today: date, link_ok: Callable[[str], bool]) -> dict:
    checks: dict[str, bool] = {}
    problems: list[str] = []
    chunk = retriever.by_id.get(claim["chunk_id"])
    checks["citation_exists"] = chunk is not None
    if chunk is None:
        problems.append("cited source does not exist in the current index")
        return {"status": "unsupported", "checks": checks, "problems": problems}

    quote_in_chunk = norm_quote(claim["quote"]) in norm_quote(chunk["text"])
    tokens_ok = set(stems(claim["text"])) <= set(stems(claim["quote"]))
    checks["source_matched"] = quote_in_chunk and tokens_ok
    if not quote_in_chunk:
        problems.append("quoted line is not on the cited page")
    elif not tokens_ok:
        problems.append("claim wording is not supported by the quoted line")

    claim_nums, quote_nums = extract_numbers(claim["text"]), extract_numbers(claim["quote"])
    checks["numbers_match"] = claim_nums <= quote_nums
    if not checks["numbers_match"]:
        problems.append("a number in the answer does not match the source")

    date_ok = chunk["rank"] < 5
    if not date_ok:
        problems.append("source is expired or archived")
    eff = parse_date(chunk.get("effective_from"))
    if eff and eff > today:
        date_ok = False
        problems.append("source is not effective yet")
    if chunk["page_type"] in ("charges_schedule", "interest_rates") and not (chunk.get("effective_from") or chunk.get("published")):
        date_ok = False
        problems.append("rate/charge page has no published date")
    if claim.get("topic") == "schedule" and "effective" in claim["label"].lower():
        stated = parse_date(claim["value"])
        if stated is None or stated != parse_date(chunk.get("effective_from")):
            date_ok = False
            problems.append("effective date does not match the page metadata")
    checks["date_ok"] = date_ok

    checks["link_valid"] = bool(link_ok(chunk["url"]))
    if not checks["link_valid"]:
        problems.append("source link failed the last crawl")

    status = "verified" if all(checks.values()) else "unsupported"
    return {"status": status, "checks": checks, "problems": problems}


def verify(draft: Draft, retriever: Retriever, conflicts: dict[str, dict], *, today: date,
           link_ok: Callable[[str], bool], answer_text: str = "") -> VerifyReport:
    rep = VerifyReport()
    for claim in draft.claims:
        rep.results[claim["id"]] = verify_claim(claim, retriever, today=today, link_ok=link_ok)

    # contradictions between sources of different (or equal) authority
    seen: set[str] = set()
    for claim in draft.claims:
        res = rep.results[claim["id"]]
        res["checks"]["no_conflict"] = True
        key = f"{claim.get('product')}:{claim.get('topic')}"
        entry = conflicts.get(key)
        if not entry:
            continue
        chunk = retriever.by_id.get(claim["chunk_id"])
        if not chunk or chunk["url"] not in {s["url"] for s in entry["sources"]}:
            continue
        if entry["type"] == "same_rank":
            res["checks"]["no_conflict"] = False
            if res["status"] == "verified":
                res["status"] = "conflict"
        elif entry["winner_url"] != chunk["url"]:
            res["checks"]["no_conflict"] = False
            res["problems"].append("a higher-ranked source disagrees")
            res["status"] = "unsupported"
        if key not in seen:
            seen.add(key)
            rep.conflicts.append(entry)

    # account must be named in the answer when the answer is about a specific product
    if answer_text:
        for p in draft.products:
            name = domain.product_name(p)
            if name and name not in answer_text:
                for claim in draft.claims:
                    if claim.get("product") == p and not (claim.get("kind") == "row" and claim["label"].lower().startswith("au ")):
                        rep.results[claim["id"]]["checks"]["account_named"] = False
                        rep.results[claim["id"]]["problems"].append("answer does not name the account")
                        rep.results[claim["id"]]["status"] = "unsupported"
    for claim in draft.claims:
        res = rep.results[claim["id"]]
        res["checks"].setdefault("account_named", True)
        if res["status"] == "unsupported":
            rep.gaps.append(f"{claim['label']} ({'; '.join(res['problems']) or 'unverified'})")
    return rep
