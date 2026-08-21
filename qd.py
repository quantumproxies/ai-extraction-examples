"""One scrape call, both extraction modes."""
from __future__ import annotations

import os
import time
from typing import Any

import requests

BASE = "https://api.quanticdata.io/v1"
_s = requests.Session()


def _h() -> dict[str, str]:
    key = os.environ.get("QUANTICDATA_API_KEY")
    if not key:
        raise SystemExit("set QUANTICDATA_API_KEY — https://app.quanticdata.io/register")
    return {"Authorization": f"Bearer {key}"}


def scrape(**body: Any) -> tuple[dict, float]:
    """Returns (payload, elapsed_seconds)."""
    started = time.perf_counter()
    r = _s.post(f"{BASE}/scrape", json={k: v for k, v in body.items() if v is not None},
                headers=_h(), timeout=240)
    elapsed = time.perf_counter() - started
    data = r.json()
    if data.get("type") == "error" or not r.ok:
        raise RuntimeError(f"scrape ({r.status_code}): {data.get('message')}")
    return data.get("payload", {}), elapsed


def css_extract(url: str, schema: dict, render: bool = False) -> tuple[dict, float, float]:
    payload, elapsed = scrape(url=url, extract=schema, render=render or None)
    return payload.get("data") or {}, elapsed, (payload.get("usage") or {}).get("cost_usd", 0)


def ai_extract(url: str, prompt: str, schema: dict | None = None,
               render: bool = False) -> tuple[Any, float, float]:
    payload, elapsed = scrape(url=url, ai_prompt=prompt, ai_schema=schema,
                              format="markdown", render=render or None)
    data = (payload.get("ai") or {}).get("data")
    return data, elapsed, (payload.get("usage") or {}).get("cost_usd", 0)
