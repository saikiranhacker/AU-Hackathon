"""Add every URL of a saved au.bank.in sitemap to real_snapshot/site_directory.json.

Cloudflare blocks scripted downloads of au.bank.in, so save the files from a normal browser first:
  https://www.au.bank.in/sitemap.xml  and  https://www.au.bank.in/blog-sitemap.xml  (File > Save Page As, XML/source)
then run:  python scripts/import_sitemap.py ~/Downloads/sitemap.xml ~/Downloads/blog-sitemap.xml
Titles of new entries are made from the URL path; existing (hand-titled) entries are kept.
"""
import json
import re
import sys
from pathlib import Path

DIRECTORY = Path(__file__).resolve().parents[1] / "real_snapshot" / "site_directory.json"


def title_from_url(url: str) -> str:
    slug = re.sub(r"^https?://[^/]+", "", url).split("?")[0].strip("/").split("/")[-1]
    return re.sub(r"[-_]+", " ", slug).strip().title() or "AU Small Finance Bank"


def group_from_url(url: str) -> str:
    parts = re.sub(r"^https?://[^/]+", "", url).strip("/").split("/")
    return parts[0].replace("-", " ").title() if parts and parts[0] else "Home"


def main(paths: list[str]) -> None:
    entries = json.loads(DIRECTORY.read_text(encoding="utf-8")) if DIRECTORY.is_file() else []
    known = {e["url"].rstrip("/") for e in entries}
    added = 0
    for p in paths:
        text = Path(p).expanduser().read_text(encoding="utf-8", errors="replace")
        for url in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text):
            url = url.strip()
            if not url.startswith("https://www.au.bank.in") or url.endswith(".pdf") or url.rstrip("/") in known:
                continue
            known.add(url.rstrip("/"))
            entries.append({"title": title_from_url(url), "url": url, "group": group_from_url(url)})
            added += 1
    DIRECTORY.write_text(json.dumps(entries, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"added {added}, directory now has {len(entries)} pages")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
