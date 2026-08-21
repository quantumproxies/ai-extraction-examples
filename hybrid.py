"""CSS first, AI only when it fails — the pattern that survives a redesign.

Runs the cheap deterministic extraction, checks the fields you declared required,
and escalates to an AI pass only for the pages that came back incomplete. Reports
the escalation rate, which is the number to alert on: when it jumps, the site
changed.

    python3 hybrid.py urls.txt --out rows.csv
"""
from __future__ import annotations

import argparse
import csv
import pathlib

from qd import ai_extract, css_extract

CSS_SCHEMA = {
    "title": "h1, [itemprop=name]",
    "price": ".price, .price_color, [itemprop=price]",
    "availability": ".availability, .stock, [itemprop=availability]",
}
REQUIRED = ("title", "price")

AI_PROMPT = ("Extract the product's title, its price exactly as displayed (including the "
             "currency symbol), and its availability text. Use null if absent.")
AI_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": ["string", "null"]},
        "price": {"type": ["string", "null"]},
        "availability": {"type": ["string", "null"]},
    },
}


def complete(row: dict) -> bool:
    return all(row.get(field) for field in REQUIRED)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("file", type=pathlib.Path)
    ap.add_argument("--out", default="rows.csv")
    args = ap.parse_args()

    urls = [ln.strip() for ln in args.file.read_text(encoding="utf-8").splitlines() if ln.strip()]

    rows, escalated, failed = [], 0, 0
    for url in urls:
        try:
            data, _, _ = css_extract(url, CSS_SCHEMA)
        except RuntimeError as exc:
            failed += 1
            rows.append({"url": url, "method": "error", "error": str(exc)})
            continue

        if complete(data):
            rows.append({"url": url, "method": "css", "error": "", **data})
            continue

        escalated += 1
        try:
            ai, _, _ = ai_extract(url, AI_PROMPT, AI_SCHEMA)
        except RuntimeError as exc:
            failed += 1
            rows.append({"url": url, "method": "error", "error": str(exc), **data})
            continue
        rows.append({"url": url, "method": "ai", "error": "", **(ai or {})})

    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["url", "method", *CSS_SCHEMA, "error"],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    rate = 100 * escalated / max(len(urls), 1)
    print(f"{len(urls)} URLs → {args.out}")
    print(f"  css      {len(urls) - escalated - failed}")
    print(f"  ai       {escalated}   ({rate:.1f}% escalation rate)")
    print(f"  failed   {failed}")
    if rate > 20:
        print("\n  escalation above 20% usually means the selectors need updating, "
              "not that the pages are unusual.")


if __name__ == "__main__":
    main()
