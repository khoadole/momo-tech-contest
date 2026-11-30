import sys, requests
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36", "Accept": "text/html,*/*", "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8"}
for u, out in zip(sys.argv[1::2], sys.argv[2::2]):
    r = requests.get(u, headers=H, timeout=20); open(out, "wb").write(r.content); print(r.status_code, len(r.content), u)
