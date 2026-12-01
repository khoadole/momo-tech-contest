"""Prices, stock and warranty read on the retailers' own product pages (Khuy 01/12: "vào bên trong đó so sánh như
cellphones cũng như các trang khác uy tín").

Sites: the ones switched on in retailers.json (Khuy 01/12: TGDĐ/ĐMX, FPT Shop, Viettel Store, CellphoneS, Hoàng Hà,
Phong Vũ, MediaMart; the contest app taken as non-commercial for the four whose terms ban commercial use). Nothing is
sent unless ENABLE_RETAIL_PAGES=1. Every request goes through fetch.PoliteFetcher: robots.txt read first, at least 2 s
between requests to one site (the site's Crawl-delay if larger), no cookies, honest User-Agent, a site that answers
403/429/challenge is left alone for 6 hours.

Two phases, because a product sitemap has up to 22.000 links and 391 files (ĐMX):
1. Offline, once: dataset/build_retail_map.py reads each site's product sitemap, picks the links whose words are the
   same product as a dataset query (shop.match), opens the best one and keeps it when the page's own product is that
   product with a price. Result: dataset/retail_pages.jsonl (query, site, url, the price read then).
2. In a chat: `rows_for(query)` re-reads the mapped pages of that product (in parallel per site, pages cached 6 hours)
   and returns them as offer rows. A page that cannot be read now falls back to the price of the map, with its time.
A product outside dataset/ has no map entry: its pages are found in the saved link lists instead (catalog.py, 01/12).

Two gates keep a wrong price out (a wrong confirmed price would be worse than the comparison-site price it replaces):
- the variant: an offer counts only when its name is the same product as the query AND carries the query's sizes
  (a TGDĐ page lists 4 offers at two prices, one per storage size); otherwise "variant_unclear", no price;
- the price must be written in the page's visible text (jsonld.verified_offers), and the offer must be in stock.
"""
from __future__ import annotations

import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional

from . import jsonld, store
from .config import Site, kill_switch_on, load_config
from .fetch import PoliteFetcher, strip_query

MAP_PATH = Path(os.environ.get("MOMO_DATASET", Path(__file__).resolve().parents[4] / "dataset")) / "retail_pages.jsonl"
SELLER = {  # the seller name the dataset uses for each site (shop.OFFICIAL has these)
    "dienmayxanh": "dienmayxanh.com", "thegioididong": "thegioididong.com", "fptshop": "fptshop.com.vn",
    "viettelstore": "viettelstore.vn", "cellphones": "cellphones.com.vn", "hoanghamobile": "hoanghamobile.com",
    "phongvu": "phongvu.vn", "mediamart": "mediamart.vn",
}
IN_STOCK = {None, "InStock", "LimitedAvailability", "OnlineOnly", "InStoreOnly"}
# Warranty sentences of the page. Hoàng Hà's WH-1000XM5 page (01/12) shows the product's own "Bảo hành chính hãng 12
# tháng Lỗi Đổi Liền trong 12 tháng" after six paid packages ("Bảo hành mở rộng HCare 1+1 330.000đ", "Vip Care 1 đổi 1
# - 1 năm 360.000đ") and before a related product's "Bảo hành 6 tháng": packages are skipped, "chính hãng" wins.
WARRANTY_TEXT = re.compile(r"bảo hành[^.\n|•]{0,25}?\d{1,2}\s*(?:tháng|năm)\b", re.I)
EXCHANGE_TEXT = re.compile(r"(?:1 đổi 1|đổi (?:mới|liền|trả))[^.\n|•]{0,30}?\d{1,3}\s*(?:ngày|tháng)\b", re.I)
PACKAGE_NAME = re.compile(r"mở rộng|care|gói", re.I)          # in the sentence or just before it
PACKAGE_PRICE = re.compile(r"^\W{0,3}\d{1,3}(?:\.\d{3})+\s?đ")  # a package price right after it ("... 1 năm 360.000đ")
LIVE_TIMEOUT_S = 12.0  # one chat waits at most this long for the retailer pages (Claude đề xuất, chưa ai duyệt)
# page could not be read now for a passing reason: the map's earlier price is used, with its time. A 404, a page
# without this variant or out of stock is an answer, not a passing failure: no fallback then.
TRANSIENT = {"timeout", "busy", "locked", "network", "budget", "daily_cap", "too_many_redirects"}

_FETCHER: Optional[PoliteFetcher] = None
_POOL = ThreadPoolExecutor(8, thread_name_prefix="retail")  # shared: a chat never waits for a slow site past its deadline


def enabled() -> bool:
    return kill_switch_on() and bool(load_config().enabled_ids())


def _fetcher() -> PoliteFetcher:
    """One fetcher per process: robots.txt, spacing, locks and the 6-hour page cache are shared by every chat."""
    global _FETCHER
    if _FETCHER is None:
        from . import sellers  # retailers.json plus the reviewed sellers of every category (open web search, 01/12)
        _FETCHER = PoliteFetcher(sellers.fetch_config())
    return _FETCHER


# ---------- reading one page ----------

def _first(pattern: re.Pattern, text: str) -> Optional[str]:
    """The best match that is not a paid warranty package: one saying "chính hãng" first, else the first one."""
    found = [m for m in pattern.finditer(text or "")
             if not PACKAGE_NAME.search(text[max(0, m.start() - 25):m.end()])
             and not PACKAGE_PRICE.search(text[m.end():m.end() + 20])]
    best = next((m for m in found if "chính hãng" in m.group(0).lower()), found[0] if found else None)
    return best.group(0).strip(" ,;:-") if best else None


def warranty_in_page(text: str) -> Optional[str]:
    """The product's warranty sentence on the page ("Bảo hành chính hãng 12 tháng") and its exchange sentence ("Đổi
    Liền trong 12 tháng"), never a paid extended-warranty package."""
    parts = [p for p in (_first(WARRANTY_TEXT, text), _first(EXCHANGE_TEXT, text)) if p]
    return "; ".join(p[:80] for p in parts) or None


# A product's own review count above this is a store-wide number: pharmacity.vn's Cocoon page said 136.723 (01/12).
# Claude đề xuất, chưa ai duyệt.
MAX_PRODUCT_REVIEW_COUNT = 20_000


# Outcomes that describe the page itself, saved and reused; any other status (blocked, busy, network...) says
# nothing about the product and is never saved over a good read.
SAVED_OUTCOMES = {"ok", "out_of_stock", "no_price", "variant_unclear", "no_product"}


def read_page(url: str, query: str, same: Callable[[str, str], bool], fetcher: Optional[PoliteFetcher] = None) -> dict:
    """Read one product page for `query`, through the database (store.py, Khuy 01/12): a read saved less than
    store.PAGE_TTL_S ago is returned as it was ("from_store": True) without a request; otherwise the page is read now
    and the result saved. When that new read is blocked or fails, the last saved result comes back with "stale": True
    and its own fetched_at, so the card shows its date instead of nothing. `same(query, name)`: the offer name is
    exactly the product (caller's rule; its name is part of the saved key).

    Returns {"status": "ok", "price", "name", "availability", "warranty", "url", "fetched_at"} or {"status": why}:
    "variant_unclear" (no offer named as this variant), "out_of_stock", "no_price" (no price written on the page),
    "no_product", or the fetcher's status ("blocked_robots", "locked", "challenge", "http_404", "busy", ...)."""
    rule = getattr(same, "__name__", "same")
    saved = store.get_page(url, query, rule)
    if saved and store.age_s(saved["read_at"]) < store.PAGE_TTL_S:
        return {**saved["result"], "from_store": True}
    result = _read_page_now(url, query, same, fetcher)
    if result["status"] in SAVED_OUTCOMES:
        store.put_page(url, query, rule, result)
        return result
    if saved:
        return {**saved["result"], "from_store": True, "stale": True, "stale_reason": result["status"]}
    return result


def _read_page_now(url: str, query: str, same: Callable[[str, str], bool],
                   fetcher: Optional[PoliteFetcher] = None) -> dict:
    f = fetcher or _fetcher().new_chat()
    r = f.fetch(url)
    if not r.ok:
        return {"status": r.status, "url": url}
    page = jsonld.parse_page(r.text, r.final_url or r.url)
    main = page.main
    if main is None:
        return {"status": "no_product", "url": url}
    shown, _ = jsonld.verified_offers(main, page.visible_text)
    named = [o for o in shown if same(query, o.name or main.name or "")]
    rating = main.rating
    count = rating.count if rating and rating.count and rating.count <= MAX_PRODUCT_REVIEW_COUNT else None
    base = {"url": strip_query(r.final_url or url), "fetched_at": r.fetched_at, "name": main.name,
            "warranty": warranty_in_page(page.visible_text), "rating": rating.value if rating else None,
            "review_count": count}
    if not shown:
        return {**base, "status": "no_price"}
    if not named:
        return {**base, "status": "variant_unclear"}
    stock = [o for o in named if o.availability in IN_STOCK]
    if not stock:
        return {**base, "status": "out_of_stock", "availability": named[0].availability}
    best = min(stock, key=lambda o: o.price)
    return {**base, "status": "ok", "price": best.price, "name": best.name or main.name,
            "availability": best.availability, "list_price": best.list_price}


# ---------- the map built offline ----------

def page_map() -> dict[str, list[dict]]:
    """{query: [map rows]} from dataset/retail_pages.jsonl (rows with a url only)."""
    return _load_map(str(MAP_PATH))


@lru_cache(maxsize=4)
def _load_map(path: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    p = Path(path)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            if row.get("url"):
                out.setdefault(row["query"], []).append(row)
    return out


def offer_row(site: Site, query: str, category: Optional[str], page: dict, live: bool,
              with_rating: bool = False) -> dict:
    """Same fields as the dataset offers (shop.crawl), source = the site id. with_rating: the page's own rating goes
    on the row (reviewed sellers of the open search only; the chains' rows stay as before 01/12, so the card's review
    gates judge them as they did, final review 01/12)."""
    with_rating = with_rating and live
    seller = SELLER.get(site.id, site.hosts[0])
    when = page.get("fetched_at") or page.get("checked_at")
    w = page.get("warranty") if live else None  # warranty only from a page read now, with the current sentence rules
    from . import sellers  # the seller's return / warranty policy page, from the offline review (01/12)
    policy = sellers.warranty_policy(site.id)
    return {
        "query_idx": -1, "category": category, "query": query, "source": site.id, "id": f"{site.id}:{page['url']}",
        "name": page.get("name") or query, "price": page["price"], "list_price": page.get("list_price"),
        "seller": seller, "brand": None, "rating": page.get("rating") if with_rating else None,
        "review_count": page.get("review_count") if with_rating else None, "sold": None, "official": True,
        **({"warranty_policy": policy} if policy else {}),
        "authentic": None, "url": page["url"], "fetched_at": when, "relevant": True, "price_is_reference": False,
        "price_from": "retailer_page" if live else "retailer_page_earlier", "stock": page.get("availability"),
        **({"warranty": {"text": w, "from": f"trang {site.name} ghi", "url": page["url"]}} if w else {}),
    }


def rows_for(query: str, category: Optional[str], same: Callable[[str, str], bool]) -> tuple[list[dict], dict]:
    """Offer rows from the retailer pages mapped to `query`, read now (in parallel, one thread per site), and the
    status of this source for the evidence trail: {"status", "n", "sites": {site_id: status}}."""
    cfg = load_config()
    on = set(cfg.enabled_ids()) if enabled() else set()
    mapped = [(cfg.site(m["site"]), m) for m in page_map().get(query, []) if m["site"] in on and cfg.site(m["site"])]
    if not mapped:
        return [], {"status": "no_data" if on else "disabled", "n": 0}
    rows, sites = [], {}

    def one(pair):
        site, m = pair
        return site, m, read_page(m["url"], query, same)

    futs = [(p, _POOL.submit(one, p)) for p in mapped]
    deadline = time.monotonic() + LIVE_TIMEOUT_S
    for (site, m), fut in futs:
        try:
            _, _, page = fut.result(timeout=max(0.1, deadline - time.monotonic()))
        except Exception:  # too slow, or a bug in one page: that site falls back to the map, never breaks the chat
            page = {"status": "timeout"}
        sites[site.id] = page["status"]
        if page["status"] == "ok":
            rows.append(offer_row(site, query, category, page, live=True))
        elif m.get("price") and page["status"] in TRANSIENT:
            # could not read the page now (busy, locked, network): the price the map read earlier, with its time
            rows.append(offer_row(site, query, category, m, live=False))
            sites[site.id] = f"{page['status']} (dùng giá đọc lúc {str(m.get('checked_at', ''))[:16].replace('T', ' ')})"
    return rows, {"status": "ok", "n": len(rows), "sites": sites}


def merge(data: dict, rows: list[dict], status: dict) -> dict:
    """The product's data with the retailer-page rows added; a comparison-site (websosanh) row of the same seller is
    dropped, so one seller is never counted twice and its page price wins."""
    cfg = load_config()  # TGDĐ and ĐMX are one company with one price list: a ĐMX page row replaces both sellers' rows
    # a seller whose page says out of stock now also loses its comparison-site row: the card must not send the user
    # to "check the price at X" right after X's own page said it has none
    read = [r["source"] for r in rows] + [s for s, st in (status.get("sites") or {}).items() if st == "out_of_stock"]
    sellers = {SELLER.get(s.id) for sid in read if cfg.site(sid) for s in cfg.same_entity(cfg.site(sid))} - {None}
    offers = [o for o in data["offers"] if not (o.get("source") == "websosanh" and o.get("seller") in sellers)]
    rows = [{**r, "category": data.get("category")} for r in rows]
    times = [t for t in [data.get("fetched_at"), *(r.get("fetched_at") for r in rows)] if t]
    return {**data, "offers": offers + rows, "sources": {**data.get("sources", {}), "retail": status},
            "fetched_at": max(times) if times else None}
