"""Polite crawl of Tiki search + Tiki reviews, Nguyen Kim search and websosanh search for seed queries.
Lazada dropped: catalog ajax answers with an x5sec "punish" captcha (2026-11-29); GearVN dropped: robots disallows AI crawlers.
Usage: python3 -I crawl.py products.txt raw/
- One thread per host, fixed delay per host; a host stops on 403/429/captcha.
- Resumable: existing output files are skipped.
- Output: raw/<source>/<idx>.json (+ raw/log.jsonl). Raw third-party data: internal eval only."""
import html, json, os, re, sys, threading, time, unicodedata
from urllib.parse import quote_plus
import requests

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
H = {"User-Agent": UA, "Accept": "application/json, text/plain, */*", "Accept-Language": "vi-VN,vi;q=0.9"}
DELAY = {"tiki": 2.0, "nguyenkim": 10.0, "websosanh": 10.0}  # ponytail: fixed delays; move to per-host token bucket if we add many hosts
REVIEW_ITEMS, REVIEW_PAGES = 2, 2
lock = threading.Lock()


def log(out, rec):
    rec["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with lock:
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        open(f"{out}/log.jsonl", "a").write(json.dumps(rec, ensure_ascii=False) + "\n")


def fold(s):  # lowercase, strip Vietnamese accents
    s = unicodedata.normalize("NFD", s.lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def tokens(s):
    return set(re.findall(r"[a-z0-9]+", fold(s)))


ACCESSORY = {"op", "kinh", "cuong", "luc", "dan", "bao", "case", "cap", "sac", "gia", "day", "mieng", "tui", "hop"}


def relevant(query, name, min_share=0.7):
    q, n = tokens(query), tokens(name)
    head = set(re.findall(r"[a-z0-9]+", fold(name))[:2])  # "Op lung ...", "Kinh cuong luc ..."
    if not (q & ACCESSORY) and head & ACCESSORY:  # only filter accessories when the user didn't ask for one
        return False
    return bool(q) and len(q & n) / len(q) >= min_share


def get(out, source, url, path, as_json=True):
    """GET url, save body to path. Returns parsed JSON / text, or None; raises StopIteration if host blocks us."""
    if os.path.exists(path):
        return json.load(open(path)) if as_json else open(path, encoding="utf-8").read()
    t0 = time.time()
    try:
        r = requests.get(url, headers=H, timeout=20)
    except Exception as e:
        log(out, {"src": source, "url": url, "err": repr(e)[:150]})
        return None
    rec = {"src": source, "url": url, "status": r.status_code, "secs": round(time.time() - t0, 2), "bytes": len(r.content)}
    blocked = r.status_code in (403, 429) or re.search(r"captcha|punish|x5sec|Security Check", r.text[:5000], re.I)
    try:
        j = r.json() if as_json else (r.text if r.ok else None)
    except ValueError:
        j = None
    if blocked or j is None:
        rec["blocked" if blocked else "not_json"] = True
        log(out, rec)
        if blocked:
            raise StopIteration(source)
        return None
    if as_json:
        json.dump(j, open(path, "w"), ensure_ascii=False)
    else:
        open(path, "w", encoding="utf-8").write(j)
    log(out, rec)
    return j


def tiki(seeds, out):
    os.makedirs(f"{out}/tiki_search", exist_ok=True)
    os.makedirs(f"{out}/tiki_reviews", exist_ok=True)
    try:
        for i, (cat, q) in enumerate(seeds):
            p = f"{out}/tiki_search/{i}.json"
            fresh = not os.path.exists(p)
            j = get(out, "tiki", f"https://tiki.vn/api/v2/products?q={quote_plus(q)}&limit=20&page=1", p)
            if fresh:
                time.sleep(DELAY["tiki"])
            items = [x for x in (j or {}).get("data", []) if relevant(q, x.get("name", ""))]
            items.sort(key=lambda x: -(x.get("review_count") or 0))
            for it in items[:REVIEW_ITEMS]:
                for page in range(1, REVIEW_PAGES + 1):
                    rp = f"{out}/tiki_reviews/{it['id']}_p{page}.json"
                    fresh = not os.path.exists(rp)
                    rj = get(out, "tiki", f"https://tiki.vn/api/v2/reviews?product_id={it['id']}&limit=20&page={page}&sort=score%7Cdesc", rp)
                    if fresh:
                        time.sleep(DELAY["tiki"])
                    if not rj or page >= (rj.get("paging") or {}).get("last_page", 1):
                        break
    except StopIteration:
        log(out, {"src": "tiki", "stopped": "blocked"})


HTML_SOURCES = {  # name: (url template, categories or None for all)
    "nguyenkim": ("https://www.nguyenkim.com/search?query={q}", {"phone", "audio", "computer", "accessory", "home", "gaming"}),
    "websosanh": ("https://websosanh.vn/s/{q}", None),  # robots: use '+', never %20
}


def html_source(name, seeds, out):
    url_t, cats = HTML_SOURCES[name]
    os.makedirs(f"{out}/{name}_search", exist_ok=True)
    try:
        for i, (cat, q) in enumerate(seeds):
            if cats and cat not in cats:
                continue
            p = f"{out}/{name}_search/{i}.html"
            fresh = not os.path.exists(p)
            get(out, name, url_t.format(q=quote_plus(q)), p, as_json=False)
            if fresh:
                time.sleep(DELAY[name])
    except StopIteration:
        log(out, {"src": name, "stopped": "blocked"})


def main(seed_file, out):
    seeds = [tuple(l.strip().split("|", 1)) for l in open(seed_file, encoding="utf-8") if l.strip() and not l.startswith("#")]
    os.makedirs(out, exist_ok=True)
    json.dump([{"idx": i, "category": c, "query": q} for i, (c, q) in enumerate(seeds)],
              open(f"{out}/manifest.json", "w"), ensure_ascii=False, indent=1)
    ts = [threading.Thread(target=tiki, args=(seeds, out))] + \
         [threading.Thread(target=html_source, args=(n, seeds, out)) for n in HTML_SOURCES]
    [t.start() for t in ts]
    [t.join() for t in ts]


def mtime(p):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(p)))


SELLER_SEARCH = {  # websosanh only gives its own redirect page; send people to the seller's site instead
    "shopee.vn": "https://shopee.vn/search?keyword={q}",
    "lazada.vn": "https://www.lazada.vn/catalog/?q={q}",
    "tiki.vn": "https://tiki.vn/search?q={q}",
    "nguyenkim.com": "https://www.nguyenkim.com/search?query={q}",
    "thegioididong.com": "https://www.thegioididong.com/tim-kiem?key={q}",
    "dienmayxanh.com": "https://www.dienmayxanh.com/tim-kiem?key={q}",
    "cellphones.com.vn": "https://cellphones.com.vn/catalogsearch/result?q={q}",
    "hoanghamobile.com": "https://hoanghamobile.com/tim-kiem?q={q}",
    "mediamart.vn": "https://mediamart.vn/tag?key={q}",
}


def seller_search_url(seller: str, name: str) -> str:
    """A search for this listing on the seller's own site (Google site-search when we don't know the site's search URL)."""
    q = " ".join(re.sub(r"\(.*?\)|\[.*?\]", " ", name).split()[:8])
    t = SELLER_SEARCH.get(seller)
    return t.format(q=quote_plus(q)) if t else f"https://www.google.com/search?q={quote_plus(q + ' site:' + seller)}"


WSS_CARD = re.compile(r'class="product-single-name"><a href="([^"]+)"[^>]*>(.*?)</a>.*?class="product-single-price">([\d.]+)\s*đ'
                      r'.*?class="merchant-name">([^<]+)<', re.S)


def normalize(raw, outdir):
    """raw/ -> offers.jsonl + reviews.jsonl (one record per offer / review, relevance flag precomputed)."""
    seeds = json.load(open(f"{raw}/manifest.json"))
    offers, reviews, pid2q = [], [], {}
    for s in seeds:
        i, q = s["idx"], s["query"]
        base = {"query_idx": i, "category": s["category"], "query": q}
        p = f"{raw}/tiki_search/{i}.json"
        if os.path.exists(p):
            for x in json.load(open(p)).get("data", []):
                pid2q[x["id"]] = i
                offers.append({**base, "source": "tiki", "id": x["id"], "name": x["name"], "price": x.get("price"),
                               "list_price": x.get("original_price") or x.get("list_price"), "seller": x.get("seller_name"),
                               "brand": x.get("brand_name"), "rating": x.get("rating_average"), "review_count": x.get("review_count"),
                               "sold": (x.get("quantity_sold") or {}).get("value"), "official": x.get("is_from_official_store"),
                               "authentic": x.get("is_authentic"), "url": "https://tiki.vn/" + (x.get("url_path") or ""),
                               "fetched_at": mtime(p)})
        p = f"{raw}/nguyenkim_search/{i}.html"
        if os.path.exists(p):
            m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', open(p, encoding="utf-8").read(), re.S)
            data = json.loads(m.group(1))["props"]["pageProps"].get("productSearchData", {}).get("data", []) if m else []
            for x in data:
                slug = (x.get("slugs") or {}).get("value", {}).get("vi", "") + (x.get("slugs") or {}).get("postfix", "")
                offers.append({**base, "source": "nguyenkim", "id": x.get("code"), "name": (x.get("name") or {}).get("vi"),
                               "price": x.get("finalPrice") or x.get("salePrice"), "list_price": x.get("price"),
                               "seller": "Nguyễn Kim", "official": True, "stock": x.get("stockStatus"),
                               "url": f"https://www.nguyenkim.com/{slug}", "fetched_at": mtime(p)})
        p = f"{raw}/websosanh_search/{i}.html"
        if os.path.exists(p):
            for href, name, price, merchant in WSS_CARD.findall(open(p, encoding="utf-8").read()):
                offers.append({**base, "source": "websosanh", "name": html.unescape(re.sub(r"<[^>]+>", "", name)).strip(),
                               "price": int(price.replace(".", "")), "seller": merchant.strip(),
                               "price_is_reference": True,  # websosanh prices lag retailer pages; confirm before quoting
                               "url": seller_search_url(merchant.strip(), html.unescape(re.sub(r"<[^>]+>", "", name)).strip()),
                               "via_url": "https://websosanh.vn" + html.unescape(href), "fetched_at": mtime(p)})
    for o in offers:
        o["relevant"] = relevant(o["query"], o["name"] or "")
    for f in sorted(os.listdir(f"{raw}/tiki_reviews")) if os.path.isdir(f"{raw}/tiki_reviews") else []:
        pid = int(f.split("_")[0])
        for d in json.load(open(f"{raw}/tiki_reviews/{f}")).get("data", []):
            by = d.get("created_by") or {}
            reviews.append({"source": "tiki", "product_id": pid, "query_idx": pid2q.get(pid), "review_id": d["id"],
                            "rating": d.get("rating"), "title": d.get("title"), "content": d.get("content"),
                            "created_at": d.get("created_at"), "purchased": by.get("purchased"),
                            "reviewer_id": by.get("id"), "reviewer_total_reviews": ((by.get("contribute_info") or {}).get("summary") or {}).get("total_review"),
                            "variant": " / ".join(d.get("product_attributes") or []), "used_for": (d.get("timeline") or {}).get("content"),
                            "n_images": len(d.get("images") or []), "thank_count": d.get("thank_count")})
    reviews = list({r["review_id"]: r for r in reviews}.values())
    for name, rows in (("offers", offers), ("reviews", reviews)):
        with open(f"{outdir}/{name}.jsonl", "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    covered = {o["query_idx"]: set() for o in offers}
    for o in offers:
        if o["relevant"]:
            covered[o["query_idx"]].add(o["source"])
    print(f"offers {len(offers)} (relevant {sum(o['relevant'] for o in offers)}) | reviews {len(reviews)} | "
          f"queries with >=2 sources {sum(len(v) >= 2 for v in covered.values())}/{len(seeds)}")


if __name__ == "__main__":
    assert relevant("iphone 16 128gb", "Apple iPhone 16 128GB - Chính hãng VN/A")
    assert not relevant("iphone 16 128gb", "Ốp lưng silicon cho điện thoại")
    assert not relevant("iphone 16 pro max 256gb", "Ốp lưng dành cho iPhone 16 Pro Max 256GB")
    assert relevant("cap baseus type c", "Cáp sạc Baseus Type C 100W")
    assert fold("Đồng hồ") == "dong ho"
    if sys.argv[1] == "normalize":  # python3 -I crawl.py normalize raw/ .
        normalize(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1], sys.argv[2])
