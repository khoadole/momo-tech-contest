"""Round-robin low-volume GET probe. Usage: python3 -I probe2.py targets.json outdir
targets.json: {"name": [url1, url2, ...]}  -- one URL per site per round, rounds 21 s apart (<=3 req/site/min).
Writes body to outdir/<name>_<i>.bin and a summary line per request to stdout + outdir/log.jsonl."""
import json, re, sys, time, html
from urllib.parse import urlparse
import requests

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
H = {"User-Agent": UA, "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8",
     "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8"}
PRICE = re.compile(r"\d{1,3}(?:[.,]\d{3}){1,3}\s?(?:₫|đ|VNĐ|VND|&#8363;)")


def summarize(r, body):
    ct = r.headers.get("content-type", "")
    s = {"ct": ct.split(";")[0], "bytes": len(body)}
    if "json" in ct:
        try:
            j = json.loads(body)
            s["json_keys"] = list(j)[:15] if isinstance(j, dict) else f"list[{len(j)}]"
        except Exception:
            s["json_err"] = True
        s["price_like_json"] = len(re.findall(rb'"(?:price|final_price|sale_price|priceMin)"\s*:', body))
        return s
    t = body.decode("utf-8", "replace")
    m = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
    s["title"] = html.unescape(m.group(1).strip())[:90] if m else None
    s["jsonld_types"] = sorted(set(re.findall(r'"@type"\s*:\s*"(\w+)"', " ".join(
        re.findall(r'<script[^>]+ld\+json[^>]*>(.*?)</script>', t, re.S | re.I)))))
    s["og_type"] = (re.findall(r'property="og:type"\s+content="([^"]+)"', t) or [None])[0]
    s["next_data"] = "__NEXT_DATA__" in t
    s["nuxt"] = "__NUXT__" in t
    prices = PRICE.findall(t)
    s["n_prices"] = len(prices)
    s["prices_sample"] = prices[:4]
    s["captcha"] = bool(re.search(r"captcha|cf-challenge|Just a moment|Security Check|Access Denied", t, re.I))
    return s


def main(path, out):
    targets = json.load(open(path))
    rounds = max(len(v) for v in targets.values())
    log = open(f"{out}/log.jsonl", "a")
    for i in range(rounds):
        t_round = time.time()
        for name, urls in targets.items():
            if i >= len(urls):
                continue
            url = urls[i]
            t0 = time.time()
            try:
                r = requests.get(url, headers=H, timeout=20)
                body = r.content
                rec = {"site": name, "url": url, "status": r.status_code, "final": r.url if r.url != url else None,
                       "secs": round(time.time() - t0, 2), **summarize(r, body)}
                open(f"{out}/{name}_{i}.bin", "wb").write(body)
            except Exception as e:
                rec = {"site": name, "url": url, "error": repr(e)[:200], "secs": round(time.time() - t0, 2)}
            rec["at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
            print(json.dumps(rec, ensure_ascii=False), flush=True)
            log.write(json.dumps(rec, ensure_ascii=False) + "\n")
        if i < rounds - 1:
            time.sleep(max(0, 21 - (time.time() - t_round)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
