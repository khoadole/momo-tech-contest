# usage: python -I tiki_signals.py reviews/tiki_all_p*.json  -> fake-review signal stats
import sys, json, collections, re, datetime
R = [d for f in sys.argv[1:] for d in json.load(open(f))["data"]]
R = list({d["id"]: d for d in R}.values())
norm = lambda s: re.sub(r"[\W_]+", " ", (s or "").lower()).strip()
print("n reviews", len(R), "stars", collections.Counter(d["rating"] for d in R))
dup = collections.Counter(norm(d["content"]) for d in R if norm(d["content"]))
print("non-empty text", sum(dup.values()), "empty", sum(1 for d in R if not norm(d["content"])))
for t, c in dup.most_common(5): print(f"  x{c}: {t[:90]}")
print("purchased", collections.Counter(d["created_by"].get("purchased") for d in R))
use = collections.Counter(re.sub(r"\d+ ", "", d["timeline"].get("content") or "?") for d in R); print("used-for unit", use)
ts = sorted(d["created_at"] for d in R)
gaps = [b - a for a, b in zip(ts, ts[1:])]
print("reviews within 60s of previous", sum(g < 60 for g in gaps), "| first", datetime.datetime.fromtimestamp(ts[0]), "last", datetime.datetime.fromtimestamp(ts[-1]))
days = collections.Counter(datetime.datetime.fromtimestamp(t).date() for t in ts); print("top days", days.most_common(4))
print("reviewer total_review", sorted((d["created_by"].get("contribute_info") or {}).get("summary", {}).get("total_review", -1) for d in R)[:15])
print("variants", collections.Counter(" / ".join(d["product_attributes"]) for d in R).most_common(4))
short = sum(len(norm(d["content"]).split()) < 6 for d in R); print("short (<6 words or empty)", short)
promo = [d for d in R if re.search(r"trả công|nhóm mình|inbox|zalo|\b0\d{9}\b", d["content"] or "", re.I)]; print("promo/contact text", len(promo))
