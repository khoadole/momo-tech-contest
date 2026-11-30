# Single test-env create request mirroring momo-wallet/payment nodejs/MoMo.js (public sample creds). Run once.
import sys, hmac, hashlib, json, time, requests
pc, ak, sk = "MOMO", "F8BBA842ECF85", sys.argv[1]
rid = pc + str(int(time.time() * 1000))
f = dict(accessKey=ak, amount="10000", extraData="", ipnUrl="https://example.com/ipn", orderId=rid, orderInfo="feasibility test", partnerCode=pc, redirectUrl="https://example.com/return", requestId=rid, requestType="captureWallet")
raw = "&".join(f"{k}={f[k]}" for k in sorted(f))
body = {**f, "signature": hmac.new(sk.encode(), raw.encode(), hashlib.sha256).hexdigest(), "lang": "en"}
t0 = time.time()
r = requests.post("https://test-payment.momo.vn/v2/gateway/api/create", json=body, timeout=30)
print("HTTP", r.status_code, f"{time.time()-t0:.2f}s"); j = r.json(); print(json.dumps(j, ensure_ascii=False, indent=1))
