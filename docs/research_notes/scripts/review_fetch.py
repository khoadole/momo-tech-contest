# usage: python -I fetch.py OUTNAME URL [extra-header=value ...]; OUT_DIR (untrusted downloads) gets files + log.tsv
import sys, time, requests, datetime, os
D = os.environ.get("OUT_DIR") or "/tmp/claude-1000/-home-cxview-data-khoa-do-randomshit-momo-tech-contest/81200ff8-3310-407d-9a11-d8de9e64882f/scratchpad/reviews"
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36",
     "Accept": "application/json, text/html, */*", "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.8"}
out, url = sys.argv[1], sys.argv[2]
for kv in sys.argv[3:]: k, v = kv.split("=", 1); H[k] = v
t = time.time()
try:
    r = requests.get(url, headers=H, timeout=25); st, body, ct = r.status_code, r.content, r.headers.get("content-type", "")
except Exception as e:
    st, body, ct = "ERR", repr(e).encode(), ""
dt = time.time() - t
open(os.path.join(D, out), "wb").write(body)
line = f"{datetime.datetime.now().isoformat(timespec='seconds')}\t{st}\t{dt:.2f}s\t{len(body)}B\t{ct}\t{url}"
open(os.path.join(D, "log.tsv"), "a").write(line + "\n"); print(line)
