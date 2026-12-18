#!/usr/bin/env python3
"""Fetch au.bank.in pages from the Internet Archive (Wayback Machine) instead of the live site.

Why: the live site sits behind a Cloudflare check, so capture through a browser is slow. The Wayback
Machine keeps public copies of many pages and does not need a browser. Pages not archived are skipped
(capture those with browser_capture.js). Archived copies can be older than the live page, so the
output records the snapshot timestamp.

Usage:
  python scripts/archive_capture.py urls.txt /tmp/au-pages-archive [workers]
  python scripts/import_captured.py /tmp/au-pages-archive

Output matches browser_capture.js: <slug>.md files plus index.json (resumable).
Polite by design: few workers, backs off on HTTP 429/5xx.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

SKIP = {"script", "style", "noscript", "nav", "header", "footer", "svg", "iframe", "form", "button", "head"}
STOP = re.compile(r"^(Was this helpful|Couldn.t find what you.re looking for)", re.I)
VOID = {"br", "img", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "wbr"}


class Extractor(HTMLParser):
    """HTML -> the Markdown-ish text that scripts/import_page.py understands."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.out: list[str] = []
        self.skip_depth = 0
        self.in_title = False
        self.stopped = False
        self.sink: list[str] | None = None  # text collector for the current block
        self.kind = ""  # h1..h6 / p / li / cell
        self.row: list[str] | None = None
        self.table_depth = 0
        self.li_depth = 0
        self.in_main = 0
        self.has_main = False

    def clean(self, parts: list[str]) -> str:
        return re.sub(r"\s+", " ", "".join(parts)).strip()

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in VOID:
            if tag == "br" and self.sink is not None:
                self.sink.append(" ")
            return
        if tag == "title":
            self.in_title = True
        if tag == "main":
            self.has_main = True
        if tag in SKIP and tag != "head":
            self.skip_depth += 1
            return
        if tag == "head":
            self.skip_depth += 1
            return
        if self.skip_depth or self.stopped:
            return
        if re.fullmatch(r"h[1-6]", tag):
            self.start_block(tag)
        elif tag == "li":
            self.li_depth += 1
            if self.sink is None:
                self.start_block("li")
        elif tag == "p":
            if self.sink is None:
                self.start_block("p")
        elif tag == "table":
            self.table_depth += 1
        elif tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.start_block("cell")

    def start_block(self, kind: str) -> None:
        self.kind = kind
        self.sink = []

    def end_block(self) -> None:
        text = self.clean(self.sink or [])
        kind = self.kind
        self.sink, self.kind = None, ""
        if kind == "cell":
            if self.row is not None:
                self.row.append(text.replace("|", "/"))
            return
        if not text:
            return
        if kind.startswith("h"):
            if STOP.match(text):
                self.stopped = True
                return
            self.out.append("#" * min(int(kind[1]), 4) + " " + text)
        elif kind == "li":
            self.out.append("- " + text)
        else:
            self.out.extend([text, ""])

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag in SKIP:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth or self.stopped:
            return
        if re.fullmatch(r"h[1-6]", tag) and self.kind == tag:
            self.end_block()
        elif tag == "li":
            self.li_depth = max(0, self.li_depth - 1)
            if self.kind == "li" and self.li_depth == 0:
                self.end_block()
        elif tag == "p" and self.kind == "p":
            self.end_block()
        elif tag in ("td", "th") and self.kind == "cell":
            self.end_block()
        elif tag == "tr" and self.row is not None:
            if any(self.row):
                self.out.append("| " + " | ".join(self.row) + " |")
            self.row = None
        elif tag == "table":
            self.table_depth = max(0, self.table_depth - 1)
            self.out.append("")

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data
        elif not self.skip_depth and not self.stopped and self.sink is not None:
            self.sink.append(data)


def extract(html: str) -> tuple[str, str]:
    p = Extractor()
    p.feed(html)
    seen: set[str] = set()
    lines: list[str] = []
    for line in p.out:  # drop repeated non-table lines (carousels, duplicated mobile/desktop blocks)
        if line and not line.startswith("|") and line in seen:
            continue
        seen.add(line)
        lines.append(line)
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return re.sub(r"\s+", " ", p.title).strip(), text


def slug_of(url: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"^https?://[^/]+/", "", url), flags=re.I).strip("-").lower() or "home"


PAUSE_UNTIL = 0.0


def fetch(url: str):
    """Return (snapshot_timestamp, html), None if not archived (404), or "error" if the archive refused us."""
    global PAUSE_UNTIL
    api = f"https://web.archive.org/web/2026id_/{url}"
    for attempt in range(4):
        time.sleep(max(0.0, PAUSE_UNTIL - time.time()))
        try:
            req = urllib.request.Request(api, headers={"User-Agent": "AU-Sahayak-hackathon/1.0 (archive fetch)", "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.decompress(raw)
                m = re.search(r"/web/(\d{14})", r.geturl())
                return (m.group(1) if m else ""), raw.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            PAUSE_UNTIL = time.time() + 30 * (attempt + 1)  # 429 / 5xx: everyone backs off
        except Exception:
            PAUSE_UNTIL = time.time() + 30 * (attempt + 1)  # refused / timed out: everyone backs off
    return "error"


def main() -> None:
    list_file, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    out_dir.mkdir(parents=True, exist_ok=True)
    index_path = out_dir / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else []
    tried = {e["url"] for e in index}
    if (out_dir / "tried.json").exists():
        tried |= set(json.loads((out_dir / "tried.json").read_text()))
    urls = [u.strip() for u in list_file.read_text().splitlines() if u.strip().startswith("https://www.au.bank.in") and u.strip() not in tried]
    print(f"{len(urls)} URLs to try ({len(tried)} already done)", flush=True)
    lock = threading.Lock()
    counts = {"ok": 0, "missing": 0, "short": 0, "error": 0}
    tried_list = set(tried)

    def work(url: str) -> None:
        got = fetch(url)
        status = "missing"
        if got == "error":
            with lock:
                counts["error"] += 1  # not marked as tried: next run retries it
            return
        if got:
            ts, html = got
            title, text = extract(html)
            if len(text) >= 80:
                slug = slug_of(url)
                (out_dir / f"{slug}.md").write_text(text + "\n", encoding="utf-8")
                with lock:
                    index.append({"url": url, "slug": slug, "title": title, "chars": len(text), "snapshot": ts})
                status = "ok"
            else:
                status = "short"
        with lock:
            counts[status] += 1
            tried_list.add(url)
            n = sum(counts.values())
            if n % 20 == 0:
                index_path.write_text(json.dumps(index, indent=1))
                (out_dir / "tried.json").write_text(json.dumps(sorted(tried_list)))
                print(f"{n}/{len(urls)} {counts}", flush=True)
        time.sleep(0.4)

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(work, urls))
    index_path.write_text(json.dumps(index, indent=1))
    (out_dir / "tried.json").write_text(json.dumps(sorted(tried_list)))
    print("done", counts, flush=True)


if __name__ == "__main__":
    main()
