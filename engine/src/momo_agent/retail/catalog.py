"""Trusted retailer pages for a product outside the 150-item list (Khuy 01/12: searching only Shopee and Lazada is not
enough, the bot must also look at the trusted retail sites).

Finding the page sends no request: dataset/retail_catalog/<site>.txt.gz holds every product link of the site's product
sitemap (saved by dataset/build_retail_catalog.py), and a link is kept when its words are the same product as the query
(the rules of dataset/build_retail_map.py, which uses `candidates` and `slug_text` from here). The chat then opens at
most PAGES_PER_SITE matched pages per site through pages.read_page, so every request still goes through PoliteFetcher
(robots.txt, 2+ s per site, 6-hour page cache) and every price passes the same gates as the 150 products: the page's
own product is exactly this variant, the price is written on the page, and the offer is in stock.

A site whose saved links have no page of this product is reported as "no_page", so the card says which chains were
looked at even when none sells the product. A link only says a page existed when the list was saved; the price and the
stock are always read on the page at chat time.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import time
from functools import lru_cache
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import unquote, urlsplit

from .. import shop
from . import candidates as review_queue  # not `candidates`: that name is this module's link matcher below
from . import pages, sellers, websearch
from .config import Site, load_config
from .fetch import host_of

CATALOG_DIR = Path(os.environ.get("MOMO_DATASET", Path(__file__).resolve().parents[4] / "dataset")) / "retail_catalog"
PAGES_PER_SITE = 2  # matched pages opened per site in one chat (Claude đề xuất, chưa ai duyệt)
ID_SUFFIX = re.compile(r"(-pid\d+|--s\d+|-p\d{5,}|\.html?)$", re.I)
STOP = {"ok", "out_of_stock", "locked", "challenge", "daily_cap", "budget"}  # no point opening a second page after these
# Repairs, spare parts and phone accessories named by the link's path, not by its last part: "/thay/man-hinh-gx-lcd-
# iphone-12-mini", "/thay-pin-dien-thoai/thay-pin-iphone-12-mini-...", "/op-lung/galaxy-s24-fe-mint" were the first
# links found for "iphone 12 mini" and "samsung galaxy s24 fe" in the real link lists of 01/12. A word the query itself
# has is not a reason to drop the link ("màn hình lg 27gp850" is a monitor).
NOT_DEVICE = re.compile(r"\b(thay pin|thay|sua chua|linh kien|op lung|bao da|mieng dan|cuong luc|man hinh|pin)\b")


def slug_text(url: str) -> str:
    """The product words of a link: its last path part without the site's id suffix, dashes as spaces."""
    last = urlsplit(url).path.rstrip("/").split("/")[-1]
    last = ID_SUFFIX.sub("", ID_SUFFIX.sub("", unquote(last)))  # ".html" then "-pid355086" (Viettel Store)
    words = re.sub(r"[-_]+", " ", last)
    # MediaMart writes storage as "12-256g" ("...galaxy-s25-ultra-s938b-5g-12-256g-xanh"): 256 g would read as a weight
    return re.sub(r"\b(32|64|128|256|512)g\b", r"\1gb", re.sub(r"\b1t\b", "1tb", words))


def entry(url: str) -> tuple[str, str, frozenset, str]:
    """(link, its product words, their tokens, the words that name the page's kind) for `candidates`. The kind is the
    path's folders plus the first 3 words of the last part ("thay-pin-iphone-12-mini"), so a phone link that only
    mentions its battery further on ("...-pin-6000mah") keeps its place."""
    w = slug_text(url)
    *folders, last = (unquote(urlsplit(url).path).strip("/") or "x").split("/")
    kind = " ".join(folders + re.split(r"[-_.]+", last)[:3])
    return url, w, frozenset(shop.tokens(shop.glue_units(shop.fold(w)))), " " + shop.fold(re.sub(r"[-_]+", " ", kind)) + " "


def candidates(query: str, entries: list[tuple[str, str, frozenset, str]], limit: int = 3) -> list[str]:
    """Links whose words are the same product as `query`, best first: links carrying the query's sizes, then shorter
    links (the base page, not a bundle). Links whose path names a repair, a spare part or an accessory are left out."""
    a = shop.attrs(query)
    need = {w for w in a.model if len(w) >= 2}
    asked = " " + shop.fold(query) + " "
    out = []
    for url, words, wset, path in entries:
        if need and len(need & wset) < max(1, len(need) // 2):
            continue
        if any(f" {m.group(1)} " not in asked for m in NOT_DEVICE.finditer(path)):
            continue
        if shop.match(query, words) != "SAME":
            continue
        has_sizes = a.sizes <= shop.attrs(words).sizes
        out.append((0 if has_sizes else 1, len(words), url))
    return [u for *_, u in sorted(out)][:limit]


def catalog() -> dict[str, dict]:
    """{site_id: {"read_at", "entries"}} from the saved link lists (loaded once per process)."""
    return _load(str(CATALOG_DIR))


@lru_cache(maxsize=2)
def _load(path: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for f in sorted(Path(path).glob("*.txt.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            header = json.loads(fh.readline())
            entries = [entry(u) for u in (line.strip() for line in fh) if u]
        out[header["site"]] = {"read_at": header.get("read_at"), "entries": entries}
    return out


def rows_for(query: str, category: Optional[str], same: Callable[[str, str], bool]) -> tuple[list[dict], dict]:
    """Offer rows read now on the trusted retailer pages of a product outside the dataset, and the status of this
    source for the evidence trail: {"status", "n", "sites": {site_id: status}, "catalog_read_at", "web_search"}.

    The pages come from the saved link lists and, when the Claude web search is on (websearch.py, Khuy 01/12), from
    the result links on the same trusted sites; both go through the same `candidates` rules. A site with no saved list
    (ĐMX and TGDĐ on 01/12) is looked at only through the web search."""
    cfg = load_config()
    if not pages.enabled():
        return [], {"status": "disabled", "n": 0}
    if category in sellers.NON_TECH and websearch.enabled():
        return _open_rows(query, category, same)
    cat = catalog()
    enabled_ids = cfg.enabled_ids()
    w_links, w_status = [], None
    if websearch.enabled():
        w_links, w_status = websearch.search(query, [min(cfg.site(s).hosts, key=len) for s in enabled_ids])
    searched = bool(w_status) and w_status["status"] in ("ok", "cached", "stored")
    on = [sid for sid in enabled_ids if sid in cat or searched]
    extra = {"web_search": w_status} if w_status else {}
    if not on:
        return [], {"status": "no_data", "n": 0, **extra}
    sites: dict[str, str] = {}
    todo = []
    for sid in on:
        site = cfg.site(sid)
        entries = [entry(u) for u in w_links if site.owns(u)] + (cat[sid]["entries"] if sid in cat else [])
        found = candidates(query, entries, PAGES_PER_SITE)
        if found:
            todo.append((cfg.site(sid), found))
        else:
            sites[sid] = "no_page"
    rows = _read(todo, query, category, same, sites)
    read_at = min((cat[s]["read_at"] or "" for s in on if s in cat), default="") or None
    return rows, {"status": "ok", "n": len(rows), "sites": {s: sites[s] for s in on if s in sites},
                  "catalog_read_at": read_at, **extra}


def _read(todo: list[tuple[Site, list[str]]], query: str, category: Optional[str], same: Callable[[str, str], bool],
          sites: dict[str, str], with_rating: bool = False) -> list[dict]:
    """Read each site's pages in parallel (one thread per site, stop at the first page that settles it) within
    LIVE_TIMEOUT_S; the page status of each site goes into `sites`, the offer rows of the "ok" pages are returned."""
    def one(urls: list[str]) -> dict:
        page = {"status": "no_page"}
        for url in urls:
            page = pages.read_page(url, query, same)
            if page["status"] in STOP:
                break
        return page

    futs = [(site, pages._POOL.submit(one, urls)) for site, urls in todo]
    deadline = time.monotonic() + pages.LIVE_TIMEOUT_S
    rows = []
    for site, fut in futs:
        try:
            page = fut.result(timeout=max(0.1, deadline - time.monotonic()))
        except Exception:  # too slow, or a bug in one page: that site is reported, never breaks the chat
            page = {"status": "timeout"}
        sites[site.id] = page["status"]
        if page["status"] == "ok":
            rows.append(pages.offer_row(site, query, category, page, live=True, with_rating=with_rating))
    return rows


def _open_rows(query: str, category: str, same: Callable[[str, str], bool]) -> tuple[list[dict], dict]:
    """The open path (Khuy 01/12, A+B), for the non-tech categories: one open web search, the top result URLs kept
    only when a seller reviewed for `category` (sellers.py) owns them, at most PAGES_PER_SITE pages per seller; hosts
    nobody reviewed go to the review queue (candidates.py), never to the card. A tier A seller counts as "official"
    (brand store, listed by the brand, or audited national chain), a tier B one as a trusted seller (`reviewed_tier`,
    shop.seller_trust). Only sellers the fetcher may open count (RETAILER_SITES can switch them off): with none, no
    paid search. Status: {"status", "n", "sites", "web_search": {..., "kept": urls kept, "unknown": unreviewed
    hosts}, "mode": "open"}."""
    cfg = sellers.fetch_config()
    usable = [s for s in sellers.sites_for(category) if cfg.is_enabled(s)]
    if not usable:
        return [], {"status": "no_sellers", "n": 0, "mode": "open"}  # no paid search when nothing could be kept
    links, w_status = websearch.search_open(query)
    by_site: dict[str, tuple[Site, list[str]]] = {}
    unknown: list[str] = []
    for url in links:
        site = next((s for s in usable if s.owns(url)), None)
        if site is not None:
            urls = by_site.setdefault(site.id, (site, []))[1]
            if len(urls) < PAGES_PER_SITE:
                urls.append(url)
            continue
        host = host_of(url)
        if host and not review_queue.skipped(host) and host not in unknown:
            unknown.append(host)
    for host in unknown:
        review_queue.record(host, category, query)
    web = {**w_status, "kept": sum(len(u) for _, u in by_site.values()), "unknown": len(unknown)}
    sites: dict[str, str] = {}
    rows = _read(list(by_site.values()), query, category, same, sites, with_rating=True)
    tier = {s.id: s.tier for s, _ in by_site.values()}
    for r in rows:
        r["official"] = str(tier.get(r["source"], "")).startswith("A")
        r["reviewed_tier"] = tier.get(r["source"])
    return rows, {"status": "ok", "n": len(rows), "sites": sites, "web_search": web, "mode": "open"}
