"""Probe a URL: status, size, title, OG tags, JSON-LD types, price hints. Saves body to dl/. Usage: probe.py URL [URL...]"""
import sys, re, json, time, hashlib, pathlib, requests
from html.parser import HTMLParser

DL = pathlib.Path(__file__).resolve().parent.parent / "dl"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8", "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8"}

class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.og = {}; s.title = ""; s._t = False; s.ld = []; s._ld = False; s.scripts = 0
    def handle_starttag(s, tag, a):
        a = dict(a)
        if tag == "title": s._t = True
        if tag == "meta" and (a.get("property", "") or a.get("name", "")).startswith(("og:", "product:", "twitter:title")):
            s.og[a.get("property") or a.get("name")] = (a.get("content") or "")[:120]
        if tag == "script":
            s.scripts += 1
            if a.get("type") == "application/ld+json": s._ld = True; s.ld.append("")
    def handle_endtag(s, tag):
        if tag == "title": s._t = False
        if tag == "script": s._ld = False
    def handle_data(s, d):
        if s._t: s.title += d
        if s._ld: s.ld[-1] += d

def ldtypes(blobs):
    out = []
    for b in blobs:
        try:
            j = json.loads(b)
        except Exception:
            out.append("unparseable"); continue
        for x in (j if isinstance(j, list) else j.get("@graph", [j])):
            if isinstance(x, dict):
                t = x.get("@type"); t = "Product" if (t == "Product" or (isinstance(t, list) and "Product" in t)) else t; o = x.get("offers") or {}
                if isinstance(o, list): o = o[0] if o else {}
                out.append(f"{t}" + (f"(name={str(x.get('name'))[:60]!r}, price={o.get('price') or o.get('lowPrice')}, seller={str((o.get('seller') or {}).get('name') if isinstance(o.get('seller'), dict) else o.get('seller'))[:40]}, rating={(x.get('aggregateRating') or {}).get('ratingValue')})" if t == "Product" else ""))
    return out

for url in sys.argv[1:]:
    t0 = time.time()
    try:
        r = requests.get(url, headers=UA, timeout=20, allow_redirects=True)
    except Exception as e:
        print(f"== {url}\n  ERROR {e!r}\n"); continue
    dt = time.time() - t0
    body = r.text
    (DL / (hashlib.md5(url.encode()).hexdigest()[:10] + ".txt")).write_text(body[:3_000_000])
    print(f"== {url}\n  status={r.status_code} final={r.url[:120]} bytes={len(r.content)} time={dt:.2f}s ctype={r.headers.get('content-type')}")
    hist = [h.status_code for h in r.history]
    if hist: print(f"  redirects={hist}")
    if "json" in (r.headers.get("content-type") or ""):
        try:
            j = r.json(); print("  json keys:", list(j)[:40] if isinstance(j, dict) else type(j))
        except Exception: print("  json parse failed:", body[:200])
    else:
        p = P(); p.feed(body)
        print(f"  title={p.title.strip()[:120]!r} scripts={p.scripts}")
        print(f"  og={p.og}")
        print(f"  jsonld={ldtypes(p.ld)}")
        prices = re.findall(r'(?:₫|đ|VND|"price"\s*:\s*)\s*[\d.,]{3,}|[\d.]{4,}\s*(?:₫|đ)', body)[:5]
        print(f"  price_hints={prices}")
        low = body.lower()
        print(f"  flags: captcha={'captcha' in low} verify={'verify' in low[:20000]} next_data={'__NEXT_DATA__' in body} initial_state={'__INITIAL_STATE__' in body or 'window.__' in body}")
        txt = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", body, flags=re.S)
        print(f"  visible_text_chars={len(' '.join(txt.split()))} snippet={' '.join(txt.split())[:200]!r}")
    print()
    time.sleep(1.5)
