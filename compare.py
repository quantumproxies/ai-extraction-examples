"""CSS and AI on the same URL, same fields — results, timings and costs side by side.

    python3 compare.py https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/
"""
from __future__ import annotations

import argparse
import json

from qd import ai_extract, css_extract

CSS_SCHEMA = {
    "title": "h1",
    "price": ".price_color, [itemprop=price], .price",
    "availability": ".availability, [itemprop=availability], .stock",
    "description": "#product_description ~ p, [itemprop=description]",
}

AI_PROMPT = ("Extract this product's title, its price (as a number, without the currency "
             "symbol), the currency code, whether it is in stock, and a one-sentence "
             "description. If a field is genuinely absent, use null.")

AI_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "price": {"type": ["number", "null"]},
        "currency": {"type": ["string", "null"]},
        "in_stock": {"type": ["boolean", "null"]},
        "description": {"type": ["string", "null"]},
    },
    "required": ["title"],
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()

    css, css_time, css_cost = css_extract(args.url, CSS_SCHEMA, render=args.render)
    print("=== CSS selectors ===")
    print(json.dumps(css, indent=2, ensure_ascii=False))
    print(f"{css_time:.1f}s   ${css_cost}")

    ai, ai_time, ai_cost = ai_extract(args.url, AI_PROMPT, AI_SCHEMA, render=args.render)
    print("\n=== AI extraction ===")
    print(json.dumps(ai, indent=2, ensure_ascii=False))
    print(f"{ai_time:.1f}s   ${ai_cost}")

    print("\n=== verdict ===")
    css_filled = sum(1 for v in css.values() if v)
    ai_filled = sum(1 for v in (ai or {}).values() if v not in (None, "", []))
    print(f"fields filled: CSS {css_filled}/{len(CSS_SCHEMA)}, AI {ai_filled}/{len(AI_SCHEMA['properties'])}")
    print(f"AI cost {ai_cost / css_cost:.1f}x the CSS pass" if css_cost else "")
    print("CSS is typed by you and free per page; AI is typed by the model and priced per page.")


if __name__ == "__main__":
    main()
