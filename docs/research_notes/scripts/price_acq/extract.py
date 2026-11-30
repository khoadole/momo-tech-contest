"""Generic JSON-LD / OG product extractor. Usage: python3 -I extract.py file.bin [file2 ...]"""
import json, re, sys


def walk(o):
    if isinstance(o, list):
        for x in o:
            yield from walk(x)
    elif isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)


def products(t):
    out = []
    for raw in re.findall(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', t, re.S | re.I):
        try:
            j = json.loads(raw.strip())
        except Exception:
            continue
        for o in walk(j):
            ty = o.get("@type")
            if ty == "Product" or (isinstance(ty, list) and "Product" in ty):
                offers = o.get("offers") or {}
                if isinstance(offers, list):
                    offers = offers[0] if offers else {}
                ar = o.get("aggregateRating") or {}
                seller = offers.get("seller") or {}
                out.append({
                    "name": o.get("name"), "brand": (o.get("brand") or {}).get("name") if isinstance(o.get("brand"), dict) else o.get("brand"),
                    "sku": o.get("sku") or o.get("mpn"), "offer_type": offers.get("@type"),
                    "price": offers.get("price") or offers.get("lowPrice"), "highPrice": offers.get("highPrice"),
                    "currency": offers.get("priceCurrency"), "availability": offers.get("availability"),
                    "priceValidUntil": offers.get("priceValidUntil"), "seller": seller.get("name") if isinstance(seller, dict) else seller,
                    "rating": ar.get("ratingValue"), "reviews": ar.get("reviewCount") or ar.get("ratingCount"),
                    "n_review_objs": len(o.get("review") or []) if isinstance(o.get("review"), list) else (1 if o.get("review") else 0),
                    "warranty": bool(o.get("hasWarrantyPromise") or offers.get("hasWarrantyPromise") or "WarrantyPromise" in raw),
                    "shipping": bool(offers.get("shippingDetails")),
                })
    return out


def og(t):
    return dict(re.findall(r'<meta[^>]+property="((?:og|product):[a-z:_]+)"[^>]+content="([^"]*)"', t))


if __name__ == "__main__":
    for f in sys.argv[1:]:
        t = open(f, encoding="utf-8", errors="replace").read()
        ps = products(t)
        o = {k: v for k, v in og(t).items() if "price" in k or k == "og:type"}
        print(f.split("/")[-1], "| n_products", len(ps), "| og", o)
        for p in ps[:3]:
            print("   ", json.dumps(p, ensure_ascii=False)[:420])
