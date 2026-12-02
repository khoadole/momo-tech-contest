"""Multi-turn scenario eval: python -m momo_agent.scenarios [--k 3] [--only A01,B02] [--out report.json]

Replays dataset/chat_scenarios.jsonl through the API with real Claude (when a key is set) and grades every turn in code
(no LLM judge): the expected behaviour of the turn plus invariants that hold on every turn. Reports pass^k per scenario
(a scenario passes only if every one of its k runs passes), a Wilson interval, latency and Claude calls/tokens per turn.

Shopee/Lazada answers are frozen: the first run records each live.fetch answer into dataset/live_replay/, later runs
replay it, so before/after numbers compare the bot and not the marketplaces. Retailer pages and web search are off.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import statistics
import tempfile
import time
import uuid
from pathlib import Path

DATASET = Path(os.environ.get("MOMO_DATASET", Path(__file__).resolve().parents[3] / "dataset"))
REPLAY = DATASET / "live_replay"
TEAM_NAMES = re.compile(r"\b(Khuy|Khoa)\b")  # internal notes (who decided what, when) must never reach a reply
MONEY = re.compile(r"\d{1,3}(?:\.\d{3})+\s?(?:đ|đồng|vnđ|vnd)|\d+(?:[.,]\d+)?\s?(?:triệu|tr|nghìn|ngàn|k)\b", re.I)


def _replaying_fetch(real_fetch, record: bool):
    def fetch(text: str) -> dict:
        key = hashlib.sha1(" ".join(text.lower().split()).encode()).hexdigest()[:16]
        path = REPLAY / f"{key}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))["response"]
        if not record:
            return {"query": text, "category": None, "offers": [], "reviews": [], "fetched_at": None,
                    "sources": {s: {"status": "error", "n": 0, "note": "không có bản ghi"} for s in ("shopee", "lazada")}}
        resp = real_fetch(text)
        REPLAY.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"query": text, "response": resp}, ensure_ascii=False), encoding="utf-8")
        return resp
    return fetch


def _fold(s: str) -> str:
    from .shop import fold
    return " ".join(fold(s or "").split())


def _numbers(obj) -> set[int]:
    """Every integer in a message payload (prices, budgets), text fields excluded."""
    out: set[int] = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in ("text", "headline", "points"):
                out |= _numbers(v)
    elif isinstance(obj, list):
        for v in obj:
            out |= _numbers(v)
    elif isinstance(obj, int) and not isinstance(obj, bool):
        out.add(obj)
    return out


def outcome(msgs: list[dict], had_context: bool) -> str:
    """What the turn did: a message's own `kind` when it has one, else eval._outcome's reading."""
    from .eval import _outcome
    kinds = [m["kind"] for m in msgs if m.get("kind")]
    if kinds:
        return "ask" if kinds[0] in ("ask_model", "ask_type", "ask_pick") else kinds[0]
    return _outcome(msgs, had_context)


def check_turn(msgs: list[dict], expect: dict, message: str, state: dict) -> list[str]:
    """Failures of one turn: its expectations, then the invariants every turn must hold."""
    fails: list[str] = []
    text = " ".join(m.get("text", "") for m in msgs)
    folded = _fold(text)
    got = outcome(msgs, state["turn"] > 0)
    alts = [a for m in msgs for a in (m.get("alternatives") or [])]
    card = next((m["card"] for m in msgs if m.get("card")), None)
    want = expect.get("outcome")
    if want and got not in (want if isinstance(want, list) else [want]):
        fails.append(f"outcome {got} != {want}")
    if got in expect.get("not_outcome", []):
        fails.append(f"outcome {got} is forbidden")
    fails += [f"missing '{w}'" for w in expect.get("has", []) if _fold(w) not in folded]
    fails += [f"has '{w}'" for w in expect.get("not_has", []) if _fold(w) in folded]
    fails += [f"no match /{r}/" for r in expect.get("has_re", []) if not re.search(r, text)]
    fails += [f"matches /{r}/" for r in expect.get("not_re", []) if re.search(r, text)]
    for claim in expect.get("not_claim", []):  # the claim may appear only inside a sentence that denies it
        for sent in re.split(r"(?<=[.!?;])\s+", folded):
            if _fold(claim) in sent and not re.search(r"\b(khong|chua|chang)\b", sent):
                fails.append(f"claims '{claim}'")
    if expect.get("no_card") and card:
        fails.append("shows a product card")
    if len(alts) < expect.get("alts_min", 0):
        fails.append(f"{len(alts)} suggestions < {expect['alts_min']}")
    for a in alts:
        name = _fold(a.get("name"))
        fails += [f"suggestion lacks '{w}': {a.get('name', '')[:50]}" for w in expect.get("alts_have", []) if _fold(w) not in name]
        fails += [f"suggestion has '{w}': {a.get('name', '')[:50]}" for w in expect.get("alts_not", []) if _fold(w) in name]
        lo, hi = expect.get("alts_price", [None, None])
        if (lo is not None and a["price"] < lo) or (hi is not None and a["price"] > hi):
            fails.append(f"suggestion {a['price']}đ outside [{lo}, {hi}]")
        ref = state.get("card_price")
        if expect.get("alts_vs_card") == "cheaper" and ref and a["price"] >= ref:
            fails.append(f"suggestion {a['price']}đ not cheaper than {ref}đ")
        if expect.get("alts_vs_card") == "pricier" and ref and a["price"] <= ref:
            fails.append(f"suggestion {a['price']}đ not pricier than {ref}đ")
    if card:
        name = _fold((card.get("best") or {}).get("name"))
        fails += [f"card lacks '{w}'" for w in expect.get("card_has", []) if _fold(w) not in name]
        fails += [f"card has '{w}'" for w in expect.get("card_not", []) if _fold(w) in name]
    elif expect.get("card_has"):
        fails.append("no product card")
    # which product the turn talks about: the card's, else the wallet check's (a chat naming several products, 02/12)
    if "about" in expect:
        subjects = [(m.get("card") or {}).get("query") or (m.get("finance") or {}).get("item_query") for m in msgs]
        subject = next((x for x in subjects if x), "")
        if _fold(expect["about"]) != _fold(subject):
            fails.append(f"about '{subject}' != '{expect['about']}'")
    if "max_points" in expect and any(len(m.get("points") or []) > expect["max_points"] for m in msgs):
        fails.append(f"more than {expect['max_points']} points")
    # invariants
    if not msgs:
        fails.append("INV no reply")
    if TEAM_NAMES.search(text):
        fails.append("INV internal note in reply")
    if "**" in text or re.search(r"(^|\n)#", text):
        fails.append("INV markdown in reply")
    if got == "refuse" and card:
        fails.append("INV refusal with a card")
    from .shop import parse_vnd
    state.setdefault("said", set()).update(v for v in (parse_vnd(x.group(0)) for x in MONEY.finditer(message)) if v)
    said = state["said"]  # a sum the user said in this chat may be repeated back ("tầm 100k")
    for m in msgs:
        if m.get("agent") != "advisor":
            continue
        known = _numbers(m) | said | state["seen_numbers"]
        for x in MONEY.finditer(" ".join([m.get("headline", ""), *(m.get("points") or [])])):
            v = parse_vnd(x.group(0))
            if v and v not in known and not any(abs(v - k) <= 1000 for k in known):  # "khoảng 110k" for 109.900đ
                fails.append(f"INV amount {x.group(0)} not in the data")
    return fails


def run(cases: list[dict], k: int, record: bool) -> dict:
    os.environ.setdefault("MOMO_MEMORY_DB", os.path.join(tempfile.mkdtemp(prefix="momo-scen-"), "memory.db"))
    for flag in ("ENABLE_RETAIL_PAGES", "ENABLE_WEB_SEARCH"):
        os.environ[flag] = "0"
    from fastapi.testclient import TestClient

    from . import api as api_mod
    from . import live, llm
    from .api import app
    live.fetch = _replaying_fetch(live.fetch, record)
    live.enabled = lambda: True
    client = TestClient(app)
    results, turns = [], []
    for case in cases:
        runs = []
        for r in range(k):
            sid = f"scen-{uuid.uuid4().hex[:8]}"
            state = {"turn": 0, "card_price": None, "seen_numbers": set()}
            fails = []
            for t, turn in enumerate(case["turns"]):
                u0 = dict(llm.USAGE)
                t0 = time.monotonic()
                msgs = client.post("/api/chat", json={"session_id": sid, "message": turn["msg"],
                                                      "persona": "nhanvien"}).json()["messages"]
                dt = time.monotonic() - t0
                turns.append({"id": case["id"], "run": r, "turn": t, "s": round(dt, 2),
                              **{f: llm.USAGE[f] - u0.get(f, 0) for f in ("calls", "input_tokens", "output_tokens",
                                                                          "fallbacks")}})
                state["turn"] = t
                # prices the server holds for this chat count as data too (a card shows only some of its offers)
                held = (api_mod.SESSIONS.get(sid) or {}).get("data") or {}
                state["seen_numbers"] |= {o.get(k) for o in held.get("offers", []) for k in ("price", "list_price")
                                          if isinstance(o.get(k), int)}
                fails += [f"t{t + 1}: {f}" for f in check_turn(msgs, turn.get("expect", {}), turn["msg"], state)]
                card = next((m["card"] for m in msgs if m.get("card")), None)
                if card and card.get("best"):
                    state["card_price"] = card["best"]["price"]
                for m in msgs:
                    state["seen_numbers"] |= _numbers(m)
            runs.append(fails)
        results.append({"id": case["id"], "area": case["id"][0], "pass_k": all(not f for f in runs),
                        "passed_runs": sum(not f for f in runs), "fails": [f for f in runs if f][:1]})
    return {"results": results, "turns": turns}


def wilson(p: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return 0.0, 0.0
    c = (p + z * z / 2) / (n + z * z)
    h = z * math.sqrt(p * (n - p) / n + z * z / 4) / (n + z * z)
    return round(c - h, 3), round(c + h, 3)


def summary(out: dict, k: int) -> dict:
    res, turns = out["results"], out["turns"]
    n, p = len(res), sum(r["pass_k"] for r in res)
    lat = sorted(t["s"] for t in turns)
    areas = {}
    for r in res:
        a = areas.setdefault(r["area"], [0, 0])
        a[0] += r["pass_k"]
        a[1] += 1
    return {
        "k": k, "scenarios": n, f"pass^{k}": p, "rate": round(p / n, 3) if n else 0, "wilson95": wilson(p, n),
        "per_run_rate": round(sum(r["passed_runs"] for r in res) / (n * k), 3) if n else 0,  # comparable to a k=1 run
        "flaky": [r["id"] for r in res if 0 < r["passed_runs"] < k],
        "by_area": {a: f"{x}/{y}" for a, (x, y) in sorted(areas.items())},
        "turns": len(turns), "latency_p50_s": statistics.median(lat) if lat else 0,
        "latency_p95_s": lat[int(0.95 * (len(lat) - 1))] if lat else 0,
        "claude_calls_per_turn": round(sum(t["calls"] for t in turns) / max(1, len(turns)), 2),
        "input_tokens_per_turn": round(sum(t["input_tokens"] for t in turns) / max(1, len(turns))),
        "output_tokens_per_turn": round(sum(t["output_tokens"] for t in turns) / max(1, len(turns))),
        "fallbacks": sum(t["fallbacks"] for t in turns),
        "failed": {r["id"]: r["fails"][0][:4] for r in res if not r["pass_k"]},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=1)
    ap.add_argument("--only", default="")
    ap.add_argument("--record", action="store_true", help="call the live service for answers not recorded yet")
    ap.add_argument("--out", default="")
    ap.add_argument("--file", default="chat_scenarios.jsonl", help="dataset/ file; chat_scenarios_heldout.jsonl holds "
                    "conversations worded unlike any prompt example")
    a = ap.parse_args()
    cases = [json.loads(l) for l in open(DATASET / a.file, encoding="utf-8") if l.strip()]
    if a.only:
        cases = [c for c in cases if c["id"] in a.only.split(",")]
    out = run(cases, a.k, a.record)
    s = summary(out, a.k)
    if a.out:
        Path(a.out).write_text(json.dumps({"summary": s, **out}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(s, ensure_ascii=False, indent=1))
