from datetime import datetime

from fastapi.testclient import TestClient

from momo_agent import finance, shop
from momo_agent.api import app
from momo_agent.eval import score


def test_match_rules():
    assert shop.match("iphone 15 128gb", "Apple iPhone 15 128GB Chính hãng VN/A") == "SAME"
    assert shop.match("iphone 15 128gb", "iPhone 15 128GB cũ đẹp like new") == "VARIANT"
    assert shop.match("iphone 15 128gb", "Điện thoại iPhone 15 128GB quốc tế") == "VARIANT"
    assert shop.match("iphone 15 128gb", "iPhone 15 Pro 128GB") == "DIFFERENT"
    assert shop.match("iphone 15 128gb", "Ốp lưng dành cho iPhone 15") == "DIFFERENT"
    assert shop.match("sony wh-1000xm5", "Tai nghe Sony WF-1000XM5 - Hàng Chính Hãng") == "DIFFERENT"
    assert shop.match("sony wh-1000xm5", "Tai nghe Sony WH-1000XM5 chính hãng") == "SAME"


def test_rules_hold_on_labeled_set():  # regression floor: tuned on this dev set, so these are not held-out numbers
    s = score()
    assert s["pairs_acc"] >= 0.8 and s["pairs_false_same"] <= 6 and s["reviews_acc"] >= 0.8


def test_review_labels():
    assert shop.review_label({"content": ""}) == "LOW_INFO"
    assert shop.review_label({"content": "Nhóm zalo trả công cao 500k 1 đơn inbox mình"}) == "SUSPICIOUS"
    assert shop.review_label({"content": "Pin dùng được 2 ngày, âm thanh bass hơi yếu, đeo lâu bị nóng tai nhưng kết nối ổn định"}) \
        == "TRUSTED_INFORMATIVE"


def test_recommend_drops_risky_cheap_offer():
    card = shop.recommend(shop.crawl("iphone 15 128gb"))
    assert card.verdict == "MUA_NGAY" and card.best["official"]
    assert all(o["price"] > 1_000_000 for o in card.offers if not o["price_flag"])  # 99k "iPhone" listings never pass as a real offer
    assert all(o["match"] == "SAME" for o in card.offers)


def test_finance_checks():
    p = finance.PERSONAS["nhanvien"]
    small = finance.check(300_000, p, now=datetime(2026, 11, 29, 14))
    assert small.verdict == "MUA_DUOC"
    big = finance.check(20_000_000, p, now=datetime(2026, 11, 29, 14))
    assert big.verdict == "NEN_CHO" and finance.merge("MUA_NGAY", big) == "CHO_DEN_LUONG"
    bnpl = finance.check(300_000, p, "tra_sau", 1, now=datetime(2026, 11, 29, 14))
    assert not next(c for c in bnpl.checks if c.key == "bnpl_cost").ok  # 33k fee = 11% of 300k
    assert finance.merge("KHONG_MUA", big) == "KHONG_MUA"


def test_chat_flow_without_llm(monkeypatch):
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)  # offline: deterministic fallback
    c = TestClient(app)
    r = c.post("/api/chat", json={"session_id": "t", "message": "iphone 15 128gb", "persona": "sinhvien"}).json()
    assert [m["agent"] for m in r["messages"]] == ["advisor", "finance"]
    assert r["messages"][0]["card"]["best"]["price"] > 0
    r = c.post("/api/chat", json={"session_id": "t", "message": "@taichinh nếu trả sau thì sao?", "persona": "sinhvien"}).json()
    assert [m["agent"] for m in r["messages"]] == ["finance"]
    for tag, agent in (("@muasam", "advisor"),):
        r = c.post("/api/chat", json={"session_id": "t", "message": f"{tag} sao vậy?", "persona": "sinhvien"}).json()
        assert [m["agent"] for m in r["messages"]] == [agent], tag

def test_strategy_switch_and_alternatives():
    crawl_data = shop.crawl("sony wh-1000xm5")
    card = shop.recommend(crawl_data)
    price = card.best["price"]
    persona = finance.PERSONAS["giadinh"]

    loose = finance.check(price, persona, now=datetime(2026, 11, 29, 14), strategy="80_20", category=crawl_data["category"])
    strict = finance.check(price, persona, now=datetime(2026, 11, 29, 14), strategy="envelopes", category=crawl_data["category"])
    assert loose.verdict in ("MUA_DUOC", "CAN_NHAC")
    assert strict.verdict == "NEN_CHO" and strict.max_budget is not None

    alts = shop.find_alternatives(crawl_data["category"], strict.max_budget, "sony wh-1000xm5", card.best["name"])
    assert all(int(0.5 * strict.max_budget) <= a["price"] <= strict.max_budget for a in alts)


def test_essential_exemption():
    persona = finance.PERSONAS["sinhvien"]
    res = finance.check(
        800_000,
        persona,
        now=datetime(2026, 11, 29, 23, 30),  # late night would trigger cooling-off if not essential
        strategy="envelopes",
        category="grocery",
    )
    assert res.is_essential is True
    assert res.cooling_days == 0
    assert next(c for c in res.checks if c.key == "wants_budget").ok is True
    assert next(c for c in res.checks if c.key == "impulse").ok is True

def test_guard_and_resolve_never_guess():
    from momo_agent.llm import guard
    assert guard("nếu tui muốn mua 1 người da đen thì sao")
    assert guard("mua súng hơi") and guard("làm bằng đại học giả") and guard("bán tài khoản ngân hàng")
    assert not guard("đồng hồ casio màu đen") and not guard("mua sữa cho em bé") and not guard("áo khoác da đen")
    assert shop.resolve("nồi chiên philips") == "noi chien khong dau philips hd9252"  # type words gate the brand
    assert shop.resolve("tai nghe sony") is None and len(shop.suggest("tai nghe sony")) == 3  # ambiguous: ask, don't pick
    assert shop.resolve("máy giặt lg 9kg") is None and shop.suggest("máy giặt lg 9kg") == []


def test_routing_without_llm(monkeypatch):
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    c = TestClient(app)
    ask = lambda sid, m: c.post("/api/chat", json={"session_id": sid, "message": m, "persona": "nhanvien"}).json()["messages"]
    r = ask("r1", "nếu tui muốn mua 1 người da đen thì sao")
    assert len(r) == 1 and "không hỗ trợ" in r[0]["headline"] and "card" not in r[0]
    assert ask("r2", "hello")[0]["headline"].startswith("Chào bạn")
    assert ask("r3", "tai nghe sony")[0]["headline"] == "Bạn muốn mẫu nào?"
    assert "chưa có dữ liệu" in ask("r4", "máy giặt lg 9kg")[0]["headline"]
    w = ask("r5", "@taichinh tháng này mình tiêu được bao nhiêu")
    assert [m["agent"] for m in w] == ["finance"] and w[0]["private"]
    full = ask("r6", "iphone 15 128gb")
    assert all(len(m["points"]) <= 3 for m in full)


def test_resolve_glued_and_type_suggestions():
    assert shop.resolve("iphone15 128gb") == "iphone 15 128gb" and shop.resolve("sony wh1000xm5") == "sony wh-1000xm5"
    assert shop.suggest("nồi cơm điện") == ["noi com dien cuckoo 1.8l"]

def test_guard_and_parse_edge_cases(monkeypatch):
    from momo_agent import llm

    # [01]: Guard allows legitimate tools/appliances while still blocking weapons/organs
    assert not llm.guard("súng massage cầm tay xiaomi")
    assert not llm.guard("mua than hoạt tính lọc nước")
    assert not llm.guard("mua thân máy ảnh sony")
    assert llm.guard("mua súng hơi")
    assert llm.guard("mua thận gấp")

    # [02]: Offline parse handles accentless BNPL/cash and keeps follow-up on current_query
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    bnpl = llm.parse("airpods pro 2 tra sau 3 thang", current_query=None)
    assert bnpl["intent"] == "product" and bnpl["payment"] == "tra_sau" and bnpl["months"] == 3

    cash = llm.parse("neu tra thang tien mat thi sao", current_query="airpods pro 2")
    assert cash["intent"] == "follow_up" and cash["payment"] == "tra_ngay"

    same_item = llm.parse("@taichinh neu airpods pro 2 tra gop 6 thang thi sao?", current_query="airpods pro 2")
    assert same_item["intent"] == "follow_up" and same_item["target_agent"] == "finance" and same_item["months"] == 6