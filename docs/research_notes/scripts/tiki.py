import sys, json, time, requests
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36", "Accept": "application/json"}
r = requests.get("https://tiki.vn/api/personalish/v1/blocks/listings?limit=4&category=1789&page=1", headers=H, timeout=15)
print("listing", r.status_code, len(r.content))
ids = [p["id"] for p in r.json().get("data", [])][:4] if r.ok else []
for i in ids:
    time.sleep(1.5); t0 = time.time()
    r = requests.get(f"https://tiki.vn/api/v2/products/{i}", headers=H, timeout=15); j = r.json()
    s = j.get("current_seller") or {}
    print(f"product {i}: HTTP {r.status_code} {time.time()-t0:.2f}s name={j.get('name','')[:50]!r} price={j.get('price')} list_price={j.get('list_price')} rating={j.get('rating_average')} reviews={j.get('review_count')} sold={(j.get('quantity_sold') or {}).get('value')} seller={s.get('name')!r} seller_id={s.get('id')} store_id={s.get('store_id')} official={s.get('is_offline_installment_supported')} url=https://tiki.vn/{j.get('url_path')}")
if ids:
    s = j.get("current_seller") or {}
    time.sleep(1.5)
    r = requests.get(f"https://tiki.vn/api/shopping/v2/widgets/seller?seller_id={s.get('id')}&mpid={i}&spid={i}&platform=desktop&version=3", headers=H, timeout=15)
    print("seller widget", r.status_code, json.dumps(r.json())[:600] if r.ok else r.text[:200])
