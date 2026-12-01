"""Build dataset/retail_pages.jsonl: for each of the 150 dataset products, its product page on each retailer site
switched on in engine/src/momo_agent/retail/retailers.json, with the price read on that page now.

How (offline, once; the chat only re-reads the pages found here, see retail/pages.py):
1. Read the site's product sitemap (the sitemap files its robots.txt or retailers.json names; product links only).
2. For each product, keep the links whose words are the same product (shop.match on the link's words), best first:
   links that carry the product's sizes, then shorter links (the base page, not a bundle).
3. Open the best link (then the next one if that page is not the product) and keep it only when the page's own
   product, read from its JSON-LD, is exactly this variant with a price written on the page (shop.page_is_product).
Every request goes through PoliteFetcher (robots.txt first, 2+ s between requests per site, its Crawl-delay if
larger, stop on 403/429/challenge). Sites run in parallel (different hosts), requests to one site never do.
TGDĐ is skipped by default: same company and price list as ĐMX (retailers.json entity_id), and its Crawl-delay of 5 s
on 268 sitemap files would add 22 minutes; the ĐMX row replaces both sellers' comparison-site rows.

Run from engine/:  ENABLE_RETAIL_PAGES=1 uv run python ../dataset/build_retail_map.py [site ...]
Written 01/12/2026 at Khuy's request (read prices on CellphoneS and the other trusted retailers).
"""
import json
import os
import re
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.stdout.reconfigure(encoding="utf-8")
from momo_agent import shop  # noqa: E402
from momo_agent.retail import fetch as fetch_mod  # noqa: E402
from momo_agent.retail import pages  # noqa: E402
from momo_agent.retail.config import load_config  # noqa: E402
from momo_agent.retail.fetch import ChatBudget, PoliteFetcher, strip_query  # noqa: E402

OUT = Path(os.environ.get("MAP_OUT") or Path(__file__).resolve().parent / "retail_pages.jsonl")
SKIP_DEFAULT = {"thegioididong"}
# One run reads up to 391 sitemap files (ĐMX) plus about 150 pages for one site; the fetcher's own cap of 500
# requests per site per day (feasibility note 29/11, section 3.5) is raised to 700 for this one-off run only, still
# at most one request every 2 s. Claude đề xuất (chưa ai duyệt).
fetch_mod.DAILY_CAP_PER_SITE = 700
LOC = re.compile(r"<loc>\s*(.*?)\s*</loc>", re.I | re.S)
ID_SUFFIX = re.compile(r"(-pid\d+|--s\d+|-p\d{5,}|\.html?)$", re.I)
lock = threading.Lock()


def log(*a):
    with lock:
        print(datetime.now().strftime("%H:%M:%S"), *a, flush=True)


def locs(fetcher, url):
    r = fetcher.fetch(url, kind="sitemap")
    if not r.ok:
        return None, [], r.status
    head = r.text[:4000].lower()
    if "<!doctype" in head or "<!entity" in r.text[:200_000].lower():
        return None, [], "sitemap_invalid"
    kind = "index" if "<sitemapindex" in head else "urlset" if "<urlset" in head else None
    return kind, [u.replace("&amp;", "&") for u in LOC.findall(r.text)], "ok"


def product_urls(site, fetcher):
    rules, why = fetcher.robots_for(site)
    if rules is None:
        return [], why
    roots = list(site.sitemaps) + [s for s in rules.sitemaps if site.sitemap_robots_pattern
                                   and site.sitemap_robots_pattern in s]
    urls, todo, seen = [], [r for r in dict.fromkeys(roots) if site.owns(r)], set()
    hint = site.sitemap_child_hint.lower()
    while todo:
        u = todo.pop(0)
        if u in seen:
            continue
        seen.add(u)
        kind, found, st = locs(fetcher, u)
        if st != "ok":
            log(site.id, "sitemap", st, u[:90])
            if st in ("locked", "challenge", "daily_cap"):
                break
            continue
        if kind == "index":
            children = [c for c in found if site.owns(c)]
            if hint and any(hint in c.lower() for c in children):
                children = [c for c in children if hint in c.lower()]
            children = [c for c in children if not c.endswith(".rss") and "/news/" not in c]
            todo += children
        elif kind == "urlset":
            urls += found
    out = list(dict.fromkeys(strip_query(u) for u in urls if site.owns(u) and site.is_product_url(strip_query(u))))
    return out, f"ok ({len(seen)} sitemap files)"


def slug_text(url):
    last = urlsplit(url).path.rstrip("/").split("/")[-1]
    last = ID_SUFFIX.sub("", ID_SUFFIX.sub("", unquote(last)))  # ".html" then "-pid355086" (Viettel Store)
    words = re.sub(r"[-_]+", " ", last)
    # MediaMart writes storage as "12-256g" ("...galaxy-s25-ultra-s938b-5g-12-256g-xanh"): 256 g would read as a weight
    return re.sub(r"\b(32|64|128|256|512)g\b", r"\1gb", re.sub(r"\b1t\b", "1tb", words))


def candidates(query, urls_with_words):
    a = shop.attrs(query)
    need = {w for w in a.model if len(w) >= 2}
    out = []
    for url, words, wset in urls_with_words:
        if need and len(need & wset) < max(1, len(need) // 2):
            continue
        if shop.match(query, words) != "SAME":
            continue
        has_sizes = a.sizes <= shop.attrs(words).sizes
        out.append((0 if has_sizes else 1, len(words), url))
    return [u for *_, u in sorted(out)][:3]


def run_site(site_id, queries):
    cfg = load_config()
    site = cfg.site(site_id)
    fetcher = PoliteFetcher(cfg, budget=ChatBudget(per_site=10_000, wait_per_site=1e9))  # spacing still applies
    t0 = time.time()
    urls, why = product_urls(site, fetcher)
    log(site_id, f"{len(urls)} product links, {why}, {time.time() - t0:.0f}s")
    if not urls:  # robots.txt or the sitemap could not be read: write nothing, so the next run tries this site again
        log(site_id, "skipped: no product links, nothing written")
        return
    words = []
    for u in urls:
        w = slug_text(u)
        words.append((u, w, set(shop.tokens(shop.glue_units(shop.fold(w))))))
    found = 0
    for q in queries:
        cands = candidates(q, words)
        row = {"query": q, "site": site_id, "url": None, "status": "no_candidate", "candidates": cands,
               "checked_at": datetime.now().isoformat(timespec="seconds")}
        for url in cands[:2]:
            page = pages.read_page(url, q, shop.page_is_product, fetcher=fetcher)
            row.update({"url_tried": url, "status": page["status"]})
            if page["status"] in ("ok", "out_of_stock"):
                row.update({k: page.get(k) for k in ("url", "name", "price", "availability", "warranty", "list_price")})
                row["checked_at"] = page.get("fetched_at") or row["checked_at"]
                if page["status"] == "ok":
                    found += 1
                break
            if page["status"] in ("locked", "challenge", "daily_cap"):
                break
        with lock, OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    log(site_id, f"done: {found}/{len(queries)} products with a confirmed page price, {time.time() - t0:.0f}s, "
                 f"{len(fetcher.records)} requests")


def main():
    cfg = load_config()
    wanted = sys.argv[1:] or [s for s in cfg.enabled_ids() if s not in SKIP_DEFAULT]
    queries = sorted(set(shop._queries().values()))
    if os.environ.get("MAP_QUERIES"):  # a quick check on a few products: MAP_QUERIES="iphone 16 128gb;..."
        queries = [q for q in queries if q in os.environ["MAP_QUERIES"].split(";")]
    done = set()
    if OUT.exists():  # resume: a (query, site) already written is not read again
        done = {(r["query"], r["site"]) for r in map(json.loads, OUT.read_text(encoding="utf-8").splitlines()) if r}
    threads = []
    for sid in wanted:
        todo = [q for q in queries if (q, sid) not in done]
        if todo:
            threads.append(threading.Thread(target=run_site, args=(sid, todo), name=sid))
    log("sites:", [t.name for t in threads], "products:", len(queries))
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def recheck():
    """Apply the current shop.page_is_product to the names already in the map, without any request: a row whose page
    product is not the query anymore becomes "wrong_product" and loses its url (the chat then never reads it). Run
    after changing the matching rules: uv run python ../dataset/build_retail_map.py recheck"""
    rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines() if line.strip()]
    changed = 0
    for r in rows:
        if r.get("url") and r.get("status") in ("ok", "out_of_stock") and not shop.page_is_product(r["query"],
                                                                                                   r.get("name") or ""):
            r.update(status="wrong_product", url=None, page_url=r.get("url"))
            changed += 1
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    log(f"recheck: {changed} rows are not the product under the current rules; "
        f"{sum(1 for r in rows if r.get('status') == 'ok')} confirmed page prices left")


if __name__ == "__main__":
    if sys.argv[1:] == ["recheck"]:
        recheck()
    else:
        main()
