"""Import every page captured by scripts/browser_capture.js into backend/real_snapshot/.

    python scripts/import_captured.py /tmp/au-batch1

Reads <dir>/index.json (url, slug, title) and <dir>/<slug>.md, guesses the page type and product from the
URL, and calls import_page.py for each page. Existing pages with the same URL are replaced.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

_PB = "personal-banking/"
EXACT_PRODUCTS = {  # url path -> product id. Only the core page of each product carries a tag: sub-variants,
    # calculators, FAQs and support articles stay untagged so they cannot create false same-rank conflicts.
    _PB + "savings-account": "au-savings-account", "interest-rates/savings-account-interest-rates": "au-savings-account",
    _PB + "savings-account/au-platinum": "au-platinum-savings-account",
    _PB + "savings-account/digital-savings-account": "au-digital-savings-account",
    _PB + "savings-account/kids-savings-account": "au-kids-savings-account",
    _PB + "savings-account/nri-savings-account": "au-nri-savings-account",
    _PB + "savings-account/salary-account": "au-salary-account",
    _PB + "savings-account/senior-citizen-savings-account": "au-senior-citizen-savings-account",
    _PB + "savings-account/women-savings-account": "au-women-savings-account",
    _PB + "current-account": "au-current-account", _PB + "debit-cards": "au-debit-card", _PB + "credit-cards": "au-credit-cards",
    _PB + "vehicle-loan/two-wheeler-loan": "au-two-wheeler-loan", _PB + "vehicle-loan/car-loan": "au-car-loan",
    _PB + "gold-loan": "au-gold-loan", _PB + "personal-loan": "au-personal-loan",
    _PB + "home-loan": "au-home-loan", _PB + "home-loan/home-purchase-loan": "au-home-loan",
    _PB + "home-loan/home-balance-transfer": "au-home-balance-transfer",
    _PB + "home-loan/home-construction-loan": "au-home-construction-loan",
    _PB + "home-loan/home-improvement-loan": "au-home-improvement-loan",
    _PB + "home-loan/home-top-up-loan": "au-home-top-up-loan",
    _PB + "term-deposits/recurring-deposits": "au-recurring-deposit", "interest-rates/recurring-deposits-interest-rates": "au-recurring-deposit",
    _PB + "term-deposits": "au-fixed-deposit", _PB + "term-deposits/fixed-deposits": "au-fixed-deposit",
    "interest-rates/fixed-deposit-interest-rates": "au-fixed-deposit",
    "interest-rate/lag": "au-gold-loan", "interest-rate/ahl": "au-home-loan",  # loan rate disclosures
}


def classify(url: str) -> tuple[str, str]:
    path = url.split("au.bank.in", 1)[-1].strip("/").lower()
    if path.startswith(("blogs", "campaign", "campaigns", "investors", "research", "careers", "sustainability",
                        "reports", "tnc")):
        return "generic", ""  # editorial/legal/campaign pages: never compete with product/rate pages
    if path.startswith(("interest-rate", "interest-rates")):
        page_type = "interest_rates"
    elif path.startswith("schedule-of") or "schedule-of-charges" in path or "service-fee" in path:
        page_type = "charges_schedule"
    elif path.startswith("support") or "faq" in path:
        page_type = "faq" if "faq" in path else "support"
    else:
        page_type = "product"
    product = EXACT_PRODUCTS.get(path.split("?")[0].rstrip("/"), "")
    return page_type, product


def main(folder: str) -> int:
    d = Path(folder)
    index = json.loads((d / "index.json").read_text(encoding="utf-8"))
    ok = 0
    for e in index:
        page_type, product = classify(e["url"])
        cmd = [sys.executable, str(HERE / "import_page.py"), e["url"], str(d / f"{e['slug']}.md"), "--type", page_type]
        if product:
            cmd += ["--product", product]
        if e.get("title"):
            cmd += ["--title", e["title"]]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            print("FAIL", e["url"], r.stderr.strip()[:200])
        else:
            ok += 1
    print(f"imported {ok}/{len(index)} pages")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    raise SystemExit(main(sys.argv[1]))
