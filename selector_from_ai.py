"""Use AI once to learn a page's shape, then extract at volume with CSS.

Ask the model what the repeating item looks like and which selectors address its
fields; verify the selectors on the same page with a CSS pass; then run the rest
of the site through the cheap deterministic path.

    python3 selector_from_ai.py https://books.toscrape.com/
"""
from __future__ import annotations

import argparse
import json

from qd import ai_extract, css_extract

DISCOVER_PROMPT = (
    "You are looking at an HTML listing page. Identify the repeating item (product, article, "
    "listing) and return CSS selectors that address its fields. Return selectors that work "
    "from the document root and match ALL items, not just the first. Do not invent classes "
    "that are not in the markup."
)

DISCOVER_SCHEMA = {
    "type": "object",
    "properties": {
        "item_name": {"type": "string", "description": "what one item represents"},
        "selectors": {
            "type": "object",
            "additionalProperties": {"type": "string"},
            "description": "field name -> CSS selector",
        },
    },
    "required": ["item_name", "selectors"],
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()

    print("1. asking the model what this page is made of…")
    discovered, elapsed, cost = ai_extract(args.url, DISCOVER_PROMPT, DISCOVER_SCHEMA,
                                           render=args.render)
    if not discovered or not discovered.get("selectors"):
        raise SystemExit("the model did not return usable selectors — try a listing page")

    print(f"   item: {discovered['item_name']}   ({elapsed:.1f}s, ${cost})")
    print(json.dumps(discovered["selectors"], indent=2))

    print("\n2. verifying those selectors with a deterministic CSS pass…")
    schema = {field: {"selector": selector, "all": True}
              for field, selector in discovered["selectors"].items()}
    data, elapsed, cost = css_extract(args.url, schema, render=args.render)

    counts = {field: len(values or []) for field, values in data.items()}
    print(f"   matches per field: {counts}   ({elapsed:.1f}s, ${cost})")

    working = {f: s for f, s in discovered["selectors"].items() if counts.get(f, 0) > 0}
    broken = sorted(set(discovered["selectors"]) - set(working))

    print(f"\n3. {len(working)} selectors verified"
          + (f", {len(broken)} matched nothing: {', '.join(broken)}" if broken else ""))
    print("\nreusable extract schema — paste this into your batch job:")
    print(json.dumps({f: {"selector": s, "all": True} for f, s in working.items()}, indent=2))
    print("\nFrom here on, every page costs $0.0002 with no AI in the loop.")


if __name__ == "__main__":
    main()
