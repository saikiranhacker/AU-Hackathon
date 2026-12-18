"""Index versions, change detection, smoke tests, alias swap and rollback."""
from __future__ import annotations

import json
import threading
from datetime import date, datetime
from pathlib import Path
from typing import Callable

from .. import config
from ..domain import rank_for
from ..textutil import content_hash, hamming, simhash
from .chunker import build_chunks, page_flags, parse_html
from .conflicts import detect_conflicts
from .crawler import USER_AGENT, Fetcher, Robots, discover_urls

MAX_FAILURES_BEFORE_DROP = 3


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


MAX_LOG_LINES = 150


def log_event(crawl: dict, msg: str, level: str = "info") -> None:
    """Append to the crawl's live log (shown in the admin console); keeps only the newest lines."""
    lines = crawl.setdefault("log", [])
    lines.append({"at": now_iso(), "level": level, "msg": msg})
    del lines[:-MAX_LOG_LINES]


class IndexStore:
    """File-backed stand-in for S3 + DynamoDB + OpenSearch aliases."""

    def __init__(self, data_dir: Path):
        self.dir = Path(data_dir)
        (self.dir / "indexes").mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.listeners: list[Callable[[], None]] = []
        self._cache: dict[int, dict] = {}
        self.state = self._load_state()

    # -- state ------------------------------------------------------------------------------
    def _load_state(self) -> dict:
        p = self.dir / "state.json"
        if p.exists():
            return json.loads(p.read_text("utf-8"))
        return {"active": None, "previous": None, "registry": {}, "history": [], "versions": [],
                "crawl": {"state": "idle"}, "config": {}}

    def save_state(self) -> None:
        with self.lock:
            tmp = self.dir / "state.json.tmp"
            tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=1), "utf-8")
            tmp.replace(self.dir / "state.json")

    def add_listener(self, fn: Callable[[], None]) -> None:
        self.listeners.append(fn)

    def _notify(self) -> None:
        for fn in self.listeners:
            fn()

    # -- versions ---------------------------------------------------------------------------
    def _path(self, v: int) -> Path:
        return self.dir / "indexes" / f"v{v}.json"

    def load_index(self, v: int) -> dict | None:
        if v in self._cache:
            return self._cache[v]
        p = self._path(v)
        if not p.exists():
            return None
        idx = json.loads(p.read_text("utf-8"))
        self._cache[v] = idx
        return idx

    def write_index(self, v: int, idx: dict) -> None:
        self._path(v).write_text(json.dumps(idx, ensure_ascii=False), "utf-8")
        self._cache[v] = idx

    def active_index(self) -> dict | None:
        v = self.state.get("active")
        return self.load_index(v) if v else None

    def next_version(self) -> int:
        vs = [x["version"] for x in self.state["versions"]]
        return (max(vs) if vs else 0) + 1

    def activate(self, v: int) -> None:
        with self.lock:
            if self.state["active"] != v:
                self.state["previous"] = self.state["active"]
            self.state["active"] = v
            self.save_state()
        self._notify()

    def rollback(self) -> int | None:
        with self.lock:
            prev = self.state.get("previous")
            if not prev or not self._path(prev).exists():
                return None
            cur = self.state["active"]
            self.state["active"], self.state["previous"] = prev, cur
            self.state["history"].append({"at": now_iso(), "event": "rollback", "from": cur, "to": prev})
            self.save_state()
        self._notify()
        return prev


# ---- smoke tests ---------------------------------------------------------------------------
def smoke_test(idx: dict, previous: dict | None, force: bool) -> list[str]:
    """Return a list of failures (empty = pass). Runs before the alias swap."""
    from ..domain import PRODUCTS
    from ..guard import looks_like_injection
    from ..retrieval import Retriever

    problems: list[str] = []
    chunks = idx["chunks"]
    if not chunks:
        return ["index is empty"]
    if previous and not force and len(chunks) < 0.5 * len(previous["chunks"]):
        problems.append(f"chunk count dropped from {len(previous['chunks'])} to {len(chunks)}")
    if any(looks_like_injection(c["text"]) for c in chunks):
        problems.append("injection text found in a chunk")
    retr = Retriever(chunks)
    indexed_products = {c["product"] for c in chunks if c["product"] and c["page_type"] == "product" and c["rank"] < 5}
    for slug in sorted(indexed_products):
        name = PRODUCTS.get(slug, {}).get("name")
        if not name:
            continue
        # product= mirrors the live pipeline (understand.py resolves the product first); k=10 because big corpora
        # have near-duplicate pages ("personal car loan") and hundreds of blog chunks that mention the product name
        hits = retr.hybrid(f"{name} features", f"{name} features", k=10, product=slug)
        if not any(h.chunk["product"] == slug for h in hits):
            problems.append(f"product page not retrievable: {name}")
    return problems


# ---- crawl run -----------------------------------------------------------------------------
def run_crawl(store: IndexStore, seeds: list[str], *, fetcher: Fetcher | None = None, force: bool = False,
              trigger: str = "manual", today: date | None = None, deny_patterns: list[str] | None = None) -> dict:
    today = today or date.today()
    fetcher = fetcher or Fetcher(delay=config.CRAWL_DELAY_SECONDS)
    robots = Robots(fetcher, deny_patterns)
    started = now_iso()
    crawl = {"state": "running", "trigger": trigger, "started_at": started, "finished_at": None,
             "pages_total": 0, "processed": 0, "phase": "discovering", "changed": 0, "unchanged": 0, "failed": 0,
             "excluded": 0, "aliases": 0, "message": "discovering URLs", "log": []}
    log_event(crawl, f"Crawl started ({trigger}{', forced' if force else ''})")
    with store.lock:
        store.state["crawl"] = crawl
        store.save_state()

    try:
        report = _crawl(store, seeds, fetcher, robots, force, today, crawl)
    except Exception as e:  # never leave the status as 'running'
        crawl.update(state="failed", finished_at=now_iso(), message=f"{type(e).__name__}: {e}")
        log_event(crawl, crawl["message"], "error")
        report = crawl
    report["phase"] = "done"
    with store.lock:  # persisted so the schedule and 'last successful crawl' survive a restart
        store.state["last_run_at"] = report.get("finished_at") or now_iso()
        if report.get("state") == "completed":
            store.state["last_success_at"] = report["finished_at"]
        store.save_state()
    return report


def _crawl(store: IndexStore, seeds, fetcher: Fetcher, robots: Robots, force: bool, today: date, crawl: dict) -> dict:
    registry: dict = store.state["registry"]
    prev_idx = store.active_index()
    prev_pages = set(prev_idx.get("pages", {})) if prev_idx else set()
    prev_by_url: dict[str, list[dict]] = {}
    if prev_idx:
        for c in prev_idx["chunks"]:
            prev_by_url.setdefault(c["url"], []).append(c)

    urls, sitemap_errors = discover_urls(fetcher, seeds)
    if not urls and sitemap_errors:
        first = sitemap_errors[0]
        hint = (" The site is refusing automated access; ask the site owner to allow the crawler user agent "
                f"'{USER_AGENT}'.") if "403" in str(first["error"]) else ""
        crawl.update(state="failed", finished_at=now_iso(), failed=len(sitemap_errors),
                     message=f"no sitemap could be read ({first['url']}: {first['error']}).{hint} Live index kept.")
        log_event(crawl, crawl["message"], "error")
        store.state["failed_urls"] = [{"url": e["url"], "error": e["error"], "kind": "sitemap"} for e in sitemap_errors]
        store.save_state()
        return crawl
    crawl["pages_total"] = len(urls)
    crawl["message"] = "fetching pages"
    crawl["phase"] = "fetching"
    log_event(crawl, f"Discovered {len(urls)} URLs from {len(seeds)} sitemap seed(s)")
    for e in sitemap_errors:
        log_event(crawl, f"Sitemap unreadable: {e['url']} ({e['error']})", "warn")
    failed: list[dict] = [{"url": e["url"], "error": e["error"], "kind": "sitemap"} for e in sitemap_errors]
    excluded: list[dict] = []
    aliases: dict[str, str] = {}
    parsed: dict[str, tuple[list[dict], dict, str]] = {}  # canonical url -> (chunks, info, fetched_url)
    reg_new: dict = {}

    changed_urls: list[str] = []
    blocked_run = 0
    for i, url in enumerate(urls, 1):
        crawl["processed"] = i - 1
        if blocked_run >= 25:  # the site refuses us: stop instead of hammering thousands of URLs
            crawl["message"] = (f"stopped: 25 consecutive HTTP 403/401 responses. The site is refusing automated access; "
                                f"ask the site owner to allow the crawler user agent '{USER_AGENT}'. Live index kept.")
            log_event(crawl, crawl["message"], "error")
            crawl.update(state="failed", finished_at=now_iso(), failed=len(failed))
            store.state["failed_urls"] = failed
            store.save_state()
            return crawl
        ok, reason = robots.check(url)
        if not ok:
            excluded.append({"url": url, "reason": reason})
            crawl["excluded"] = len(excluded)
            continue
        reg = registry.get(url, {})
        cond_etag = None if force else reg.get("etag")
        cond_lm = None if force else reg.get("last_modified")
        have_old = url in prev_by_url or reg.get("canonical") in prev_by_url or reg.get("canonical") in prev_pages
        res = fetcher.get(url, cond_etag if have_old else None, cond_lm if have_old else None)
        blocked_run = blocked_run + 1 if res.status in (401, 403) else 0

        if res.status == 304 and have_old:
            canon = reg.get("canonical", url)
            chunks = prev_by_url.get(canon, [])
            info = dict(reg.get("info", {}))
            parsed.setdefault(canon, (chunks, info, url))
            reg_new[url] = {**reg, "last_checked": now_iso(), "status": 200}
            crawl["unchanged"] += 1
            continue
        if res.status != 200 or res.body is None:
            n_fail = reg.get("fail_count", 0) + 1
            failed.append({"url": url, "status": res.status, "error": res.error, "fail_count": n_fail})
            if len(failed) <= 40:
                log_event(crawl, f"Failed: {url} ({res.error or 'HTTP ' + str(res.status)})", "warn")
            reg_new[url] = {**reg, "status": res.status, "fail_count": n_fail, "last_checked": now_iso(),
                            "error": res.error}
            # keep old chunks for transient failures; drop on 404/410 or repeated failures
            if res.status in (404, 410) or n_fail >= MAX_FAILURES_BEFORE_DROP:
                reg_new[url]["flags"] = ["removed"]
            elif reg.get("canonical") in prev_by_url:
                canon = reg["canonical"]
                parsed.setdefault(canon, (prev_by_url[canon], dict(reg.get("info", {})), url))
            crawl["failed"] = len(failed)
            continue

        page = parse_html(res.body)
        h = content_hash(page.text + json_meta(page.meta))
        canon_guess = reg.get("canonical", url)
        if not force and reg.get("hash") == h and (canon_guess in prev_by_url or canon_guess in prev_pages):
            parsed.setdefault(canon_guess, (prev_by_url.get(canon_guess, []), dict(reg.get("info", {})), url))
            reg_new[url] = {**reg, "etag": res.headers.get("etag"), "last_modified": res.headers.get("last-modified"),
                            "last_checked": now_iso(), "status": 200, "fail_count": 0}
            crawl["unchanged"] += 1
            continue

        chunks, info = build_chunks(res.final_url, page, last_crawled=now_iso(), today=today)
        canon = info["url"]
        info["simhash"] = simhash(page.text)
        info["flags"] = page_flags(info, today)
        reg_new[url] = {"etag": res.headers.get("etag"), "last_modified": res.headers.get("last-modified"),
                        "hash": h, "status": 200, "fail_count": 0, "canonical": canon, "info": info,
                        "last_crawled": now_iso(), "last_checked": now_iso(), "flags": info["flags"]}
        crawl["changed"] += 1
        changed_urls.append(canon)
        if crawl["changed"] <= 40:
            log_event(crawl, f"Updated: {url}")
        if canon != url:
            aliases[url] = canon
        if canon in parsed and url != canon:
            continue  # canonical copy already present
        parsed[canon] = (chunks, info, url)

    crawl["processed"] = len(urls)
    crawl["phase"] = "building"
    crawl["message"] = "building and testing the new index"
    log_event(crawl, f"Fetched {len(urls)} URLs: {crawl['changed']} changed, {crawl['unchanged']} unchanged, "
                     f"{len(failed)} failed, {len(excluded)} excluded")
    # near-duplicate detection (SimHash) across different canonical pages of the same type
    kept: dict[str, tuple[list[dict], dict, str]] = {}
    seen: list[tuple[int, str, str]] = []
    for canon, (chunks, info, fetched) in sorted(parsed.items(), key=lambda kv: kv[0]):
        sh = info.get("simhash")
        dup_of = None
        if sh is not None:
            for sh2, canon2, ptype in seen:
                if ptype == info.get("page_type") and hamming(sh, sh2) <= 2 and info.get("product") == kept[canon2][1].get("product"):
                    dup_of = canon2
                    break
        if dup_of:
            aliases[canon] = dup_of
            continue
        kept[canon] = (chunks, info, fetched)
        if sh is not None:
            seen.append((sh, canon, info.get("page_type")))
    crawl["aliases"] = len(aliases)

    all_chunks: list[dict] = []
    pages: dict[str, dict] = {}
    for canon, (chunks, info, _) in kept.items():
        info = dict(info)
        info["rank"] = rank_for(info.get("page_type", "generic"), info.get("expiry"), today)
        info["flags"] = page_flags(info, today) if info.get("page_type") else info.get("flags", [])
        pages[canon] = info
        for c in chunks:
            c = dict(c)  # copy: reused chunks belong to the previous (rollback-able) version
            c["rank"] = info["rank"]
            c["flags"] = list(info["flags"])
            all_chunks.append(c)
    crawl["failed"] = len(failed)

    conflicts = detect_conflicts(all_chunks)
    for p in pages.values():
        if "undated" in p.get("flags", []):
            conflicts.append({"id": f"undated:{p['url']}", "type": "undated", "status": "needs_review",
                              "product": p.get("product"), "topic": "schedule", "winner_url": None,
                              "sources": [{"url": p["url"], "title": p["title"], "rank": p["rank"],
                                           "rank_label": "", "effective_from": None, "values": []}]})

    version = store.next_version()
    idx = {"version": version, "built_at": now_iso(), "pages": pages, "chunks": all_chunks, "conflicts": conflicts,
           "aliases": aliases, "excluded": excluded,
           "stats": {"pages": len(pages), "chunks": len(all_chunks), "facts": sum(len(c["facts"]) for c in all_chunks)}}
    problems = smoke_test(idx, prev_idx, force)

    with store.lock:
        store.state["registry"] = {**registry, **reg_new}
        store.state["failed_urls"] = failed
        store.state["excluded_urls"] = excluded
        store.state["conflicts"] = conflicts
        store.state["stale_pages"] = [{"url": p["url"], "title": p["title"], "flags": p["flags"]}
                                      for p in pages.values() if p.get("flags")]
    if problems:
        crawl.update(state="failed", finished_at=now_iso(), message="smoke tests failed: " + "; ".join(problems))
        log_event(crawl, crawl["message"], "error")
        store.state["history"].append({"at": now_iso(), "event": "smoke_failed", "problems": problems})
        store.save_state()
        return crawl

    unchanged_all = (prev_idx is not None and not force and crawl["changed"] == 0
                     and not _pages_changed(prev_idx, pages) and len(all_chunks) == len(prev_idx["chunks"]))
    if unchanged_all:
        crawl.update(state="completed", finished_at=now_iso(), message="no changes; index version kept",
                     version=store.state["active"])
        log_event(crawl, "Smoke tests passed. No changes; index version kept")
        store.save_state()
        return crawl

    store.write_index(version, idx)
    with store.lock:
        store.state["versions"].append({"version": version, "built_at": idx["built_at"], **idx["stats"]})
        store.state["versions"] = store.state["versions"][-10:]
        added = sorted(set(pages) - prev_pages)
        removed = sorted(prev_pages - set(pages))
        updated = sorted(u for u in set(changed_urls) if u in pages and u in prev_pages)
        store.state["history"].append({"at": now_iso(), "event": "swap", "version": version,
                                       "changed": crawl["changed"], "failed": len(failed),
                                       "diff": {"added": added[:30], "removed": removed[:30], "updated": updated[:30],
                                                "n_added": len(added), "n_removed": len(removed),
                                                "n_updated": len(updated)}})
        store.state["history"] = store.state["history"][-50:]
    store.activate(version)
    crawl.update(state="completed", finished_at=now_iso(), version=version,
                 message=f"index v{version} live ({len(all_chunks)} chunks)")
    log_event(crawl, "Smoke tests passed")
    log_event(crawl, crawl["message"])
    store.save_state()
    return crawl


def json_meta(meta: dict) -> str:
    return "|".join(f"{k}={v}" for k, v in sorted(meta.items()))


def _pages_changed(prev_idx: dict, pages: dict) -> bool:
    old = prev_idx["pages"]
    if set(old) != set(pages):
        return True
    return any(old[u].get("flags") != pages[u].get("flags") for u in pages)
