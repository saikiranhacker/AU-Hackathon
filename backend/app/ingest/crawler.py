"""Polite crawler primitives: robots.txt, sitemap discovery, conditional GET with retries."""
from __future__ import annotations

import fnmatch
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

USER_AGENT = "AU-Sahayak-Crawler/1.0"

# Never crawled: login pages and user-data calculators (plus any admin-configured patterns)
DEFAULT_DENY_PATTERNS = ["*/login*", "*/calculator*", "*/netbanking*", "*/my-account*", "*/dashboard*"]


@dataclass
class FetchResult:
    url: str
    final_url: str
    status: int
    headers: dict = field(default_factory=dict)
    body: str | None = None
    error: str | None = None


class Fetcher:
    def __init__(self, timeout: float = 10.0, retries: int = 2, backoff: float = 0.3, delay: float = 0.0):
        self.timeout, self.retries, self.backoff, self.delay = timeout, retries, backoff, delay

    def get(self, url: str, etag: str | None = None, last_modified: str | None = None) -> FetchResult:
        if self.delay:
            time.sleep(self.delay)  # politeness delay between requests
        headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xml;q=0.9,*/*;q=0.5"}
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified
        last_err = None
        for attempt in range(self.retries + 1):
            try:
                req = urllib.request.Request(url, headers=headers)
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw = resp.read()
                    charset = resp.headers.get_content_charset() or "utf-8"
                    return FetchResult(url, resp.geturl(), resp.status,
                                       {k.lower(): v for k, v in resp.headers.items()},
                                       raw.decode(charset, errors="replace"))
            except urllib.error.HTTPError as e:
                if e.code == 304:
                    return FetchResult(url, url, 304, {k.lower(): v for k, v in e.headers.items()})
                if e.code in (404, 410, 403, 401):
                    return FetchResult(url, url, e.code, error=f"HTTP {e.code}")
                last_err = f"HTTP {e.code}"
                if e.code in (429, 503):  # asked to slow down: wait as long as the server says (capped), then retry
                    try:
                        wait = float(e.headers.get("Retry-After", ""))
                    except (TypeError, ValueError):
                        wait = 5.0 * (attempt + 1)
                    if attempt < self.retries:
                        time.sleep(min(max(wait, 1.0), 60.0))
                    continue
            except Exception as e:  # network errors, timeouts
                last_err = f"{type(e).__name__}: {e}"
            time.sleep(self.backoff * (attempt + 1))
        return FetchResult(url, url, 0, error=last_err)


class Robots:
    def __init__(self, fetcher: Fetcher, deny_patterns: list[str] | None = None, allow_hosts: set[str] | None = None):
        self.fetcher = fetcher
        self.deny = list(DEFAULT_DENY_PATTERNS) + list(deny_patterns or [])
        self.allow_hosts = allow_hosts
        self._cache: dict[str, RobotFileParser | None] = {}

    def _parser(self, url: str) -> RobotFileParser | None:
        p = urlparse(url)
        origin = f"{p.scheme}://{p.netloc}"
        if origin not in self._cache:
            res = self.fetcher.get(origin + "/robots.txt")
            if res.status == 200 and res.body is not None:
                rp = RobotFileParser()
                rp.parse(res.body.splitlines())
                self._cache[origin] = rp
            else:
                self._cache[origin] = None
        return self._cache[origin]

    def sitemaps_from_robots(self, origin_url: str) -> list[str]:
        rp = self._parser(origin_url)
        return [urljoin(origin_url, s) for s in (rp.site_maps() or [])] if rp else []

    def check(self, url: str) -> tuple[bool, str]:
        """(allowed, reason)."""
        p = urlparse(url)
        if self.allow_hosts and p.netloc not in self.allow_hosts:
            return False, "host not on allow-list"
        for pat in self.deny:
            if fnmatch.fnmatch(p.path.lower(), pat):
                return False, f"deny-list ({pat})"
        rp = self._parser(url)
        if rp and not rp.can_fetch(USER_AGENT, url):
            return False, "robots.txt disallow"
        return True, ""


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def discover_urls(fetcher: Fetcher, seeds: list[str], max_depth: int = 3) -> tuple[list[str], list[dict]]:
    """Walk sitemap indexes -> page URLs. Returns (urls, errors)."""
    urls: list[str] = []
    errors: list[dict] = []
    seen: set[str] = set()

    def walk(sm_url: str, depth: int) -> None:
        if sm_url in seen or depth > max_depth:
            return
        seen.add(sm_url)
        res = fetcher.get(sm_url)
        if res.status != 200 or not res.body:
            errors.append({"url": sm_url, "error": res.error or f"HTTP {res.status}"})
            return
        try:
            root = ET.fromstring(res.body)
        except ET.ParseError as e:
            errors.append({"url": sm_url, "error": f"invalid XML: {e}"})
            return
        kind = _local(root.tag)
        for el in root:
            loc = next((c.text.strip() for c in el if _local(c.tag) == "loc" and c.text), None)
            if not loc:
                continue
            full = urljoin(sm_url, loc)
            if kind == "sitemapindex":
                walk(full, depth + 1)
            elif full not in urls:
                urls.append(full)

    for s in seeds:
        walk(s, 0)
    return urls, errors
