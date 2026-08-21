"""One JSON Schema, many different sites, one CSV out.

This is the case CSS cannot cover: forty competitor sites, forty layouts, and you
want the same six columns from all of them.

    python3 schema_extract.py urls.txt --out products.csv
"""
from __future__ import annotations

import argparse
import csv
import pathlib
from concurrent.futures import ThreadPoolExecutor

from qd import ai_extract

PROMPT = ("Extract the main product on this page: its name, brand, price as a number, the "
          "ISO currency code, whether it is in stock, and its star rating out of 5. "
          "Use null for anything the page does not state. Do not guess.")

SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": ["string", "null"]},
        "brand": {"type": ["string", "null"]},
        "price": {"type": ["number", "null"]},
        "currency": {"type": ["string", "null"]},
        "in_stock": {"type": ["boolean", "null"]},
        "rating": {"type": ["number", "null"]},
    },
}
COLUMNS = ["url", *SCHEMA["properties"], "error"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("file", type=pathlib.Path)
    ap.add_argument("--render", action="store_true", help="for shops that price client-side")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default="products.csv")
    args = ap.parse_args()

    urls = [ln.strip() for ln in args.file.read_text(encoding="utf-8").splitlines() if ln.strip()]

    def one(url: str) -> dict:
        try:
            data, _, _ = ai_extract(url, PROMPT, SCHEMA, render=args.render)
        except RuntimeError as exc:
            return {"url": url, "error": str(exc)}
        return {"url": url, "error": "", **{k: (data or {}).get(k) for k in SCHEMA["properties"]}}

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(one, urls))

    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    ok = [r for r in rows if not r["error"] and r.get("name")]
    priced = [r for r in ok if r.get("price") is not None]
    print(f"{len(ok)}/{len(rows)} pages yielded a product, {len(priced)} with a price → {args.out}\n")
    for row in ok[:15]:
        print(f"  {str(row.get('price') or '-'):>10} {row.get('currency') or '':<4} "
              f"{(row.get('name') or '')[:50]}")

    for row in rows:
        if row["error"]:
            print(f"  !! {row['url']}: {row['error'][:70]}")


if __name__ == "__main__":
    main()
