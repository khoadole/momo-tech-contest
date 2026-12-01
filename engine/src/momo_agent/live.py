"""Live Shopee and Lazada offers through momo-price-service (repo h-khuy/momo-price-service, docs/USAGE.md there).

Off by default. On when all three env vars are set: ENABLE_LIVE_PRICES=1, PRICE_SERVICE_URL (e.g. http://127.0.0.1:8300
on the machine that runs the service) and PRICE_SERVICE_TOKEN. When on, a product question also asks the service:
- a product in dataset/: its Shopee and Lazada rows are replaced by the live answer (Tiki, Nguyễn Kim, websosanh stay);
- a product outside dataset/: the live answer alone is used, so the bot is no longer limited to the 150 crawled items;
- a pasted Shopee or Lazada link: the service reads that page, so the user's own listing gets compared.
Rows use the same fields as scripts/to_khoadole_dataset.py of the service repo, so the evidence checks treat a live row
and a dataset row alike. Any failure (timeout, 401, service down, blocked site) becomes a per-site status the evidence
trail shows ("lỗi khi đọc", "bị chặn bằng captcha"...): this module never raises into the chat.

Written 01/12 against USAGE.md sections 3-5; run against the real service on 01/12 (9 questions through web 3201 on
machine 84, Khuy's new service over Tailscale). What that run found is fixed and covered by tests/test_retest_0112.py.
"""
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timedelta

from .constants import PRICE_MAX_AGE_H

SITES = ("shopee", "lazada")
TIMEOUT_S = 45     # USAGE.md section 6: Shopee 10-17 s, Lazada 6-10 s, set ~45 s on the caller's side
DEADLINE_S = 40    # the service's own default deadline
LINK = re.compile(r"https://(?:[\w-]+\.)*(?:shopee\.vn|lazada\.vn)/\S+")


def enabled() -> bool:
    return (os.environ.get("ENABLE_LIVE_PRICES", "").strip() == "1" and bool(os.environ.get("PRICE_SERVICE_URL"))
            and bool(os.environ.get("PRICE_SERVICE_TOKEN")))


def marketplace_link(text: str) -> str | None:
    """A Shopee or Lazada product link in the message (the service only reads those two sites)."""
    m = LINK.search(text or "")
    return m.group(0).rstrip(").,") if m else None


def _failed(note: str) -> dict:
    """A service answer in the normal shape that says both sites could not be read, and why."""
    return {"query": None, "category": None, "offers": [], "reviews": [], "fetched_at": None,
            "sources": {s: {"status": "error", "n": 0, "note": note} for s in SITES}}


def fetch(text: str) -> dict:
    """Ask the service for `text` (a product name, or a Shopee/Lazada link). Always returns the service's shape."""
    url = marketplace_link(text)
    body = {"url": url} if url else {"query": text, "deadline_s": DEADLINE_S}
    req = urllib.request.Request(
        os.environ["PRICE_SERVICE_URL"].rstrip("/") + "/v1/crawl", data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {os.environ['PRICE_SERVICE_TOKEN']}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            resp = json.load(r)
    except urllib.error.HTTPError as e:  # 401 wrong token, 422 bad body, 503 token not set on the service
        return _failed(f"dịch vụ lấy giá trả lỗi HTTP {e.code}")
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        return _failed(f"không gọi được dịch vụ lấy giá ({type(e).__name__})")
    resp.setdefault("sources", {})
    for s in SITES:  # a site the service did not run (e.g. a Lazada link) is simply absent, not an error
        resp["sources"].setdefault(s, {"status": "disabled", "n": 0})
    return resp


def _int(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return None


def offer_row(o: dict, query: str, category: str | None) -> dict:
    """Same fields as offer_row() in momo-price-service/scripts/to_khoadole_dataset.py."""
    return {
        "query_idx": -1, "category": category, "query": query, "source": o["source"], "id": str(o.get("id") or ""),
        "name": o.get("name"), "price": o.get("price"), "list_price": o.get("list_price"),
        "seller": o.get("seller"), "brand": o.get("brand"), "rating": o.get("rating"),
        "review_count": _int(o.get("review_count")), "sold": o.get("sold_text"),
        "official": bool(o.get("official")), "authentic": o.get("authentic"), "url": o.get("url"),
        "fetched_at": o.get("fetched_at"), "relevant": o.get("match_hint") is None, "price_is_reference": False,
        "match_hint": o.get("match_hint"), "price_from": o.get("price_from"), "opened": bool(o.get("opened")),
        "seller_rating_count": o.get("seller_rating_count"), "seller_response_rate": o.get("seller_response_rate"),
        "seller_joined": o.get("seller_joined"), "seller_rating_text": o.get("seller_rating_text"),
    }


def review_row(r: dict, k: int) -> dict:
    """Same fields as review_row() in to_khoadole_dataset.py (no reviewer name or id: the service never reads them)."""
    return {"source": r["source"], "product_id": str(r.get("product_id") or ""),
            "review_id": r.get("review_id") or f"{r['source']}-{r.get('product_id')}-{k}", "rating": r.get("rating"),
            "content": r.get("content"), "created_at": r.get("created_at"), "variant": r.get("variant")}


def _sources(resp: dict) -> dict:
    return {s: {k: v for k, v in (resp.get("sources", {}).get(s) or {"status": "disabled", "n": 0}).items()
                if k in ("status", "n", "stale_from", "note", "cached", "unpriced")} for s in SITES}


def merge(data: dict, resp: dict) -> dict:
    """The dataset answer for one product with its Shopee/Lazada rows replaced by the live answer."""
    q, cat = data["query"], data.get("category")
    offers = [o for o in data["offers"] if o["source"] not in SITES]
    offers += [offer_row(o, q, cat) for o in resp.get("offers", []) if o.get("source") in SITES and o.get("price")]
    reviews = [r for r in data["reviews"] if r.get("source", "tiki") not in SITES]
    reviews += [review_row(r, k) for k, r in enumerate(resp.get("reviews", [])) if r.get("source") in SITES]
    times = [t for t in [data.get("fetched_at"), *(o.get("fetched_at") for o in offers)] if t]
    sources = _sources(resp)
    for s in SITES:  # count what the card can use: a page read with no price is not an offer (real retest 01/12)
        priced = sum(1 for o in offers if o["source"] == s)
        if (sources[s].get("n") or 0) > priced:
            sources[s]["unpriced"] = sources[s]["n"] - priced
        sources[s]["n"] = priced
    dataset = {k: dict(v) for k, v in data["sources"].items() if k not in SITES}
    limit = (datetime.now() - timedelta(hours=PRICE_MAX_AGE_H)).isoformat()
    if any((o.get("fetched_at") or "") > limit for o in offers if o["source"] in SITES):  # fresh live rows brought
        for k, v in dataset.items():
            newest = max((o["fetched_at"] for o in offers if o["source"] == k and o.get("fetched_at")), default=None)
            if v.get("status") == "ok" and newest and newest < limit:
                v.update(status="stale", stale_from=newest)
    return {**data, "offers": offers, "reviews": reviews,
            "sources": dataset | sources,
            "fetched_at": max(times) if times else None}


def only(query: str, resp: dict) -> dict:
    """A product outside dataset/: the live answer is all the data there is (no Tiki, Nguyễn Kim, websosanh rows)."""
    return merge({"query": query, "category": None, "offers": [], "reviews": [], "sources": {}, "fetched_at": None},
                 resp)


def has_offers(data: dict) -> bool:
    return any(o["source"] in SITES and o.get("price") for o in data["offers"])
