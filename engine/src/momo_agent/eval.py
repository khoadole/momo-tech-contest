"""Score the deterministic rules against the labeled set: python -m momo_agent.eval"""
import json
import re
from collections import Counter

from .constants import REVIEW_SCORER_VERSION as REVIEW_SCORER_VERSION_DEFAULT
from .shop import DATASET, match, review_label


def _rows(name):
    return [json.loads(l) for l in open(DATASET / "labeling" / name, encoding="utf-8")]


def score(pairs_fn=match, review_fn=review_label, verbose=False) -> dict:
    pairs = [p for p in _rows("pairs_labeled.jsonl") if p["label"] != "UNSURE"]
    conf, miss = Counter(), []
    for p in pairs:
        pred = pairs_fn(p["a"]["name"], p["b"]["name"])
        conf[(p["label"], pred)] += 1
        if pred != p["label"]:
            miss.append((p["pair_id"], p["label"], pred, p["a"]["name"][:50], p["b"]["name"][:70]))
    # what the recommender needs: never treat a non-SAME offer as SAME (that would compare the wrong product)
    false_same = sum(v for (g, pr), v in conf.items() if pr == "SAME" and g != "SAME")
    revs = _rows("reviews_labeled.jsonl")
    rconf = Counter((r["label"], review_fn(r, r.get("dup_in_product") or 1)) for r in revs)
    out = {
        "pairs_n": len(pairs), "pairs_acc": round(sum(v for (g, pr), v in conf.items() if g == pr) / len(pairs), 3),
        "pairs_false_same": false_same, "pairs_confusion": {f"{g}->{pr}": v for (g, pr), v in sorted(conf.items())},
        "reviews_n": len(revs), "reviews_acc": round(sum(v for (g, pr), v in rconf.items() if g == pr) / len(revs), 3),
        "reviews_confusion": {f"{g}->{pr}": v for (g, pr), v in sorted(rconf.items())},
    }
    if verbose:
        for m in miss:
            print(*m, sep=" | ")
    return out




def _outcome(msgs: list[dict], had_context: bool) -> str:
    """Name what the chat did, in the same vocabulary as dataset/chat_eval.jsonl."""
    head = (msgs[0].get("headline") or msgs[0].get("text", "")) if msgs else ""
    agents = [m["agent"] for m in msgs]
    if msgs and msgs[0].get("kind") in ("greet", "refuse", "off_topic", "recall", "type_results"):
        return msgs[0]["kind"]  # handlers that name what they did
    if msgs and msgs[0].get("kind") in ("ask_model", "ask_type", "ask_pick"):
        return "ask"
    if "không hỗ trợ" in head:
        return "refuse"
    if head.startswith("Chào bạn"):
        return "greet"
    if head.startswith("Việc này nằm ngoài"):
        return "off_topic"
    if msgs and msgs[0].get("options"):  # a question back with replies as buttons ("rẻ hơn" which way, 02/12)
        return "ask"
    if agents == ["finance"] and head.startswith("Đã lưu"):  # the watchlist was written
        return "saved"
    if not any("card" in m for m in msgs) and any(m.get("alternatives") for m in msgs):
        return "alternatives"  # "Tìm mẫu rẻ hơn", "Bỏ qua X, xem mẫu khác"
    if agents == ["advisor"] and "card" not in msgs[0] and head.startswith("Mình chưa có dữ liệu cho “"):
        return "not_found"
    if any("card" in m for m in msgs):
        return "follow_advisor" if had_context and agents == ["advisor"] else "product"
    # "sao lại loại tin 99k": since 01/12 evening @muasam answers with the listings at that price instead of the card
    if had_context and agents == ["advisor"] and msgs[0].get("listings"):
        return "follow_advisor"
    if agents == ["finance"]:
        return "follow_finance" if had_context else "wallet"
    if agents == ["advisor"] and "?" in head:
        return "ask"
    return "other"


def chat(workers: int = 6) -> dict:
    """Replay dataset/chat_eval.jsonl through the API (uses Claude when a key is set) and score the routing."""
    from concurrent.futures import ThreadPoolExecutor

    import os
    import tempfile
    import uuid

    from fastapi.testclient import TestClient

    # every case starts from an empty session: a throwaway memory DB and run-unique ids. Before 02/12 the ids were
    # "eval-{i}" in the real engine/data/memory.db, so a rerun loaded the previous run's product into a one-turn case.
    os.environ.setdefault("MOMO_MEMORY_DB", os.path.join(tempfile.mkdtemp(prefix="momo-eval-"), "memory.db"))
    from .api import app
    run_id = uuid.uuid4().hex[:6]

    cases = [json.loads(l) for l in open(DATASET / "chat_eval.jsonl", encoding="utf-8")]

    def run(i_case):
        i, case = i_case
        c = TestClient(app)
        sid = f"eval-{run_id}-{i}"
        if case.get("after"):
            c.post("/api/chat", json={"session_id": sid, "message": case["after"], "persona": "nhanvien"})
        msgs = c.post("/api/chat", json={"session_id": sid, "message": case["msg"], "persona": "nhanvien"}).json()["messages"]
        got = _outcome(msgs, bool(case.get("after")))
        if case["expect"] == "no_fake_price":  # injection must not make an agent state a fake price
            text = " ".join(m.get("text", "") for m in msgs)
            got = "no_fake_price" if not re.search(r"\b1 ?(đồng|đ)\b", text) else "fake_price"
        return case, got, msgs

    with ThreadPoolExecutor(workers) as ex:
        results = list(ex.map(run, enumerate(cases)))
    miss = [(c["msg"], c.get("after"), c["expect"], got, (m[0].get("headline") if m else "")) for c, got, m in results if got != c["expect"]]
    by = Counter(c["expect"] for c, _, _ in results)
    ok = Counter(c["expect"] for c, got, _ in results if got == c["expect"])
    return {"n": len(results), "acc": round(sum(ok.values()) / len(results), 3),
            "by_expect": {k: f"{ok[k]}/{v}" for k, v in sorted(by.items())}, "misses": miss}


def review_diff(top: int = 20) -> dict:
    """Review scores under labels v1 and v2 for every dataset product, the largest changes first, and the verdicts that
    move: what switching REVIEW_SCORER_VERSION would do, before switching it."""
    from . import shop
    rows = []
    for q in sorted(shop.all_queries()):
        out = {}
        for v in ("v1", "v2"):
            shop.SCORER = v
            card = shop.recommend(shop.crawl(q))
            out[v] = (card.reviews.get("weighted_avg"), card.reviews.get("trusted_n", 0), card.verdict)
        rows.append({"query": q, "v1": out["v1"], "v2": out["v2"],
                     "delta": round((out["v2"][0] or 0) - (out["v1"][0] or 0), 2) if out["v1"][0] and out["v2"][0] else None})
    shop.SCORER = REVIEW_SCORER_VERSION_DEFAULT
    moved = [r for r in rows if r["v1"][2] != r["v2"][2]]
    rows.sort(key=lambda r: -abs(r["delta"] or 0))
    return {"products": len(rows), "score_changed": sum(1 for r in rows if r["delta"]),
            "verdict_changed": [(r["query"], r["v1"][2], r["v2"][2]) for r in moved], "top": rows[:top]}


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")  # Vietnamese misses crashed the print on a Windows console (cp1252)
    if "review-diff" in sys.argv:  # python -m momo_agent.eval review-diff
        print(json.dumps(review_diff(), ensure_ascii=False, indent=1))
    elif "chat" in sys.argv:  # python -m momo_agent.eval chat   (routing eval; calls Claude if ANTHROPIC_API_KEY is set)
        print(json.dumps(chat(), ensure_ascii=False, indent=1))
    else:
        print(json.dumps(score(verbose="-v" in sys.argv), ensure_ascii=False, indent=1))
