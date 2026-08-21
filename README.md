# AI extraction vs CSS selectors — when to let a model read the page

`POST /v1/scrape` can extract structured data two ways, and they fail in opposite directions:

| | `extract` (CSS) | `ai_prompt` / `ai_schema` (LLM) |
|---|---|---|
| You must know | the selectors | nothing about the markup |
| Cost | included in $0.0002 | page + token cost |
| Speed | fast | slower |
| Breaks when | the site redesigns | the page is ambiguous |
| Same input → | same output, always | usually the same output |
| Good for | one site, many pages | many sites, one shape |

This repo runs both against the same pages so you can see the trade-off instead of arguing
about it, and shows the hybrid that most production pipelines end up with.

Part of the [AI web scraping](https://quanticdata.io/ai-web-scraping-service/) surface of the
[QuanticData](https://quanticdata.io) API.

```bash
pip install requests
export QUANTICDATA_API_KEY=qd_live_your_key_here

python3 compare.py https://example.com/product        # both methods, side by side
python3 schema_extract.py urls.txt --out products.csv # ai_schema, one shape across sites
python3 selector_from_ai.py https://example.com/list  # let AI find the pattern, then reuse CSS
```

## Files

| File | What it does |
|---|---|
| [`qd.py`](qd.py) | the scrape call, with both extraction modes wrapped |
| [`compare.py`](compare.py) | CSS vs AI on one URL: same fields, both results, both costs |
| [`schema_extract.py`](schema_extract.py) | `ai_schema` across a heterogeneous URL list → one CSV |
| [`selector_from_ai.py`](selector_from_ai.py) | use AI once to learn the shape, then extract with CSS at volume |
| [`hybrid.py`](hybrid.py) | try CSS first, fall back to AI only when a required field is missing |

## The two modes

```jsonc
// CSS — deterministic, free, brittle
{ "url": "…", "extract": {
    "title": "h1",
    "price": { "selector": "[itemprop=price]", "attr": "content" },
    "bullets": { "selector": ".features li", "all": true } } }
// -> payload.data

// AI — no selectors, works on any layout
{ "url": "…",
  "ai_prompt": "Extract every product with its name, price in EUR and availability.",
  "ai_schema": { "type": "object", "properties": {
      "products": { "type": "array", "items": { "type": "object", "properties": {
        "name": { "type": "string" },
        "price_eur": { "type": "number" },
        "in_stock": { "type": "boolean" } } } } } } }
// -> payload.ai.data
```

Passing `ai_schema` as well as `ai_prompt` is what makes the output a shape you can insert into
a table rather than prose that happens to contain the answer. Use both.

## The rule of thumb

**One site, thousands of pages → CSS.** You pay the selector-writing cost once and nothing per
page. Set up a monitor for when it breaks.

**Thousands of sites, one shape → AI.** You cannot write selectors for a long tail you have not
seen, and that is exactly the case AI extraction exists for.

**Both → hybrid.** `hybrid.py` runs CSS, checks whether the required fields came back, and only
then spends on an AI pass. On a stable site the AI path fires on 1–2% of pages, and the day the
site redesigns it quietly carries the whole load while you fix the selectors.

## Related

- [AI web scraping service](https://quanticdata.io/ai-web-scraping-service/) · [Web Scraping API](https://quanticdata.io/web-scraping-api/) · [Documentation](https://quanticdata.io/docs/)
- [How to build an AI web scraper](https://quanticdata.io/blog/how-to-build-an-ai-web-scraper/) · [Is AI web scraping legal?](https://quanticdata.io/blog/is-ai-web-scraping-legal/)
- [What is AI automation?](https://quanticdata.io/blog/what-is-ai-automation/) · [Collectors](https://quanticdata.io/collectors/) — when someone already wrote the extractor

MIT licensed.
