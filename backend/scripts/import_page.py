"""Add one captured au.bank.in page (Markdown or plain text) to backend/real_snapshot/.

    python scripts/import_page.py <canonical-url> <file.md> --type product --product au-personal-loan [--title "..."]

The text must come from a source you are allowed to use (a browser save, an approved export, or the bank's content
team). The script writes real_snapshot/<slug>.html in the same shape as the existing pages, adds it to manifest.json and
sitemap.xml, and keeps the real canonical URL so every answer links to the live page. Re-run the crawl afterwards.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

SNAP = Path(__file__).resolve().parent.parent / "real_snapshot"
PAGE_TYPES = {"product", "faq", "interest_rates", "charges_schedule", "support", "generic"}


def _inline(s: str) -> str:
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)           # images
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)       # links -> text
    s = re.sub(r"[*_`]{1,3}", "", s)
    return html.escape(" ".join(s.split()))


def to_html_body(text: str) -> str:
    out: list[str] = []
    in_list = False
    rows: list[list[str]] = []

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    def flush_table() -> None:
        nonlocal rows
        if rows:
            out.append("<table>")
            for i, r in enumerate(rows):
                tag = "th" if i == 0 else "td"
                out.append("<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in r) + "</tr>")
            out.append("</table>")
            rows = []

    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("|"):
            close_list()
            cells = [_inline(c) for c in line.strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c.strip()) for c in cells if c.strip()):
                rows.append(cells)
            continue
        flush_table()
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            close_list()
            out.append(f"<h{len(m.group(1))}>{_inline(m.group(2))}</h{len(m.group(1))}>")
        elif re.match(r"^([-*\u2022])\s+", line):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>" + _inline(re.sub(r"^([-*\u2022])\s+", "", line)) + "</li>")
        elif line and line != "...":
            close_list()
            body = _inline(line)
            if body:
                out.append(f"<p>{body}</p>")
        else:
            close_list()
    close_list()
    flush_table()
    return "\n".join(out)


_MONTHS = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}
_EFF_RE = re.compile(r"(?:w\.?\s?e\.?\s?f\.?|with effect from|effective(?:\s+(?:from|date))?\s*:?)\s*:?\s*"
                     r"(\d{1,2})(?:st|nd|rd|th)?[\s\-./,]+([A-Za-z]{3,9}|\d{1,2})[\s\-./,]+(\d{2,4})", re.I)
# loan rate disclosures: "Rates offered to customer during the period Jan'2025 to Mar'2025"
_PERIOD_RE = re.compile(r"during the period\s+([A-Za-z]{3,9})\W{0,2}\s*(\d{4})\s+to\b", re.I)


def effective_date(text: str, today: date | None = None) -> str | None:
    """The latest 'w.e.f. <date>' (or start of a disclosed rate period) on the page that is not in the future."""
    today = today or date.today()
    found: list[date] = []
    for mon, y in _PERIOD_RE.findall(text):
        if _MONTHS.get(mon[:3].lower()):
            found.append(date(int(y), _MONTHS[mon[:3].lower()], 1))
    for d, mon, y in _EFF_RE.findall(text):
        month = int(mon) if mon.isdigit() else _MONTHS.get(mon[:3].lower())
        year = int(y) + (2000 if len(y) == 2 else 0)
        try:
            found.append(date(year, month, int(d)))
        except (TypeError, ValueError):
            continue
    past = [x for x in found if x <= today]
    return max(past).isoformat() if past else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("file")
    ap.add_argument("--type", default="product", choices=sorted(PAGE_TYPES))
    ap.add_argument("--product", default="")
    ap.add_argument("--title", default="")
    ap.add_argument("--snapshot-dir", default=str(SNAP))
    a = ap.parse_args()

    u = urlparse(a.url)
    if u.scheme != "https" or u.netloc != "www.au.bank.in":
        print("url must be a https://www.au.bank.in page", file=sys.stderr)
        return 2
    snap = Path(a.snapshot_dir)
    text = Path(a.file).read_text(encoding="utf-8")
    title = a.title or next((m.group(1).strip() for m in re.finditer(r"^#\s+(.+)$", text, re.M)), u.path.rsplit("/", 1)[-1])
    slug = re.sub(r"[^a-z0-9]+", "-", u.path.strip("/").lower()).strip("-") or "home"
    today = date.today().isoformat()
    meta = f'<meta name="au:page-type" content="{a.type}">\n'
    if a.product:
        meta += f'<meta name="au:product" content="{html.escape(a.product)}">\n'
    eff = effective_date(text) if a.type in ("interest_rates", "charges_schedule") else None
    if eff:
        meta += f'<meta name="au:effective-from" content="{eff}">\n'
    page = (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8">\n<title>{html.escape(title)}</title>\n{meta}'
            f'<meta name="au:reviewed" content="{today}">\n<link rel="canonical" href="{html.escape(a.url)}">\n</head><body>\n'
            f"<div>Snapshot of {html.escape(a.url)} captured {today} for the AU Sahayak prototype. Always check the official "
            f"page for current terms.</div>\n<main>\n{to_html_body(text)}\n</main>\n</body></html>\n")
    (snap / f"{slug}.html").write_text(page, encoding="utf-8")

    mpath = snap / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    manifest = [e for e in manifest if e["url"] != a.url]
    manifest.append({"file": f"{slug}.html", "url": a.url, "page_type": a.type, "product": a.product, "title": title})
    mpath.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    spath = snap / "sitemap.xml"
    sm = spath.read_text(encoding="utf-8")
    loc = f"<loc>/snapshot/{slug}.html</loc>"
    if loc not in sm:
        spath.write_text(sm.replace("</urlset>", f"  <url>{loc}</url>\n</urlset>"), encoding="utf-8")
    print(f"added {slug}.html ({len(manifest)} pages in manifest)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
