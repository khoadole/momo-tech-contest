"""Live Shopee/Lazada rows through momo-price-service (live.py). The service answers below are test fixtures in the
shape of momo-price-service docs/USAGE.md section 4 (made-up shops and prices); the product never reads them."""
import io
import json
import urllib.error
from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from momo_agent import api, live, memory, shop

# stamped at import so "read within 24 h" holds whenever the suite runs
_NOW = datetime.now().isoformat(timespec="seconds")


def answer(offers=(), reviews=(), sources=None):
    return {"query": "may giat lg 9kg", "category": None, "offers": list(offers), "reviews": list(reviews),
            "sources": sources or {"shopee": {"status": "ok", "n": len(offers)}, "lazada": {"status": "paused", "n": 0}},
            "fetched_at": _NOW}


def sp(i, name="Máy giặt LG Inverter 9kg FV1409S4W", price=7_490_000, seller=None, **kw):
    return {"source": "shopee", "id": f"sp{i}", "name": name, "price": price, "seller": seller, "official": False,
            "rating": kw.pop("rating", None), "review_count": kw.pop("review_count", None), "match_hint": None,
            "opened": seller is not None, "url": f"https://shopee.vn/may-giat-lg-i.1.{i}",
            "fetched_at": _NOW, **kw}


GOOD = ["Giặt êm, vắt khô tốt, chạy chế độ nhanh 15 phút tiện, cửa trước kín không rò nước, ồn ít ban đêm",
        "Lồng giặt to, giặt chăn được, máy chạy êm, tiết kiệm điện so với máy cũ, bảng điều khiển dễ dùng",
        "Dùng 2 tháng ổn định, vắt khô quần áo nhanh, chế độ giặt hơi nước diệt khuẩn tốt, lắp đặt nhanh"]


def enable(monkeypatch, fake=None):
    monkeypatch.setenv("ENABLE_LIVE_PRICES", "1")
    monkeypatch.setenv("PRICE_SERVICE_URL", "http://127.0.0.1:8300")
    monkeypatch.setenv("PRICE_SERVICE_TOKEN", "test-token")
    if fake is not None:
        monkeypatch.setattr(live, "fetch", fake)


def test_off_unless_all_three_settings_are_set(monkeypatch):
    for k in ("ENABLE_LIVE_PRICES", "PRICE_SERVICE_URL", "PRICE_SERVICE_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    assert not live.enabled()
    monkeypatch.setenv("ENABLE_LIVE_PRICES", "1")
    assert not live.enabled()  # no URL, no token
    enable(monkeypatch)
    assert live.enabled()


def test_fetch_sends_a_link_or_a_name_and_turns_errors_into_statuses(monkeypatch):
    enable(monkeypatch)
    sent = []

    def ok(req, timeout):
        sent.append((json.loads(req.data), req.headers["Authorization"], timeout))
        return io.BytesIO(json.dumps(answer([sp(1)])).encode())

    monkeypatch.setattr("urllib.request.urlopen", ok)
    live.fetch("xem giúp https://shopee.vn/may-giat-lg-i.1.2 này")
    live.fetch("may giat lg 9kg")
    assert sent[0][0] == {"url": "https://shopee.vn/may-giat-lg-i.1.2"} and sent[0][1] == "Bearer test-token"
    assert sent[1][0] == {"query": "may giat lg 9kg", "deadline_s": live.DEADLINE_S}

    def denied(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 401, "sai token", {}, None)

    monkeypatch.setattr("urllib.request.urlopen", denied)
    r = live.fetch("may giat lg 9kg")
    assert r["offers"] == [] and r["sources"]["shopee"]["status"] == "error" and "401" in r["sources"]["shopee"]["note"]

    def down(req, timeout):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr("urllib.request.urlopen", down)
    assert live.fetch("x")["sources"]["lazada"]["status"] == "error"


def test_merge_replaces_marketplace_rows_keeps_the_rest_and_shows_their_status():
    base = shop.crawl("iphone 15 128gb")
    resp = answer([sp(1, name="Apple iPhone 15 128GB Chính hãng VN/A", price=15_990_000, seller="Apple Flagship Store",
                      rating=4.9, review_count=3000)],
                  sources={"shopee": {"status": "ok", "n": 1}, "lazada": {"status": "paused", "n": 0}})
    data = live.merge(base, resp)
    assert {o["source"] for o in data["offers"]} >= {"tiki", "websosanh", "shopee"}
    assert sum(o["source"] == "shopee" for o in data["offers"]) == 1  # websosanh's shopee.vn rows are source websosanh
    assert data["sources"]["lazada"]["status"] == "paused" and data["sources"]["tiki"]["status"] == "stale" and data["sources"]["tiki"].get("stale_from")
    card = shop.recommend(data)
    assert "đang tạm dừng" in json.dumps(card.steps[0], ensure_ascii=False)
    assert any(o["seller"] == "Apple Flagship Store" for o in card.offers)


def test_a_product_outside_the_dataset_is_answered_from_live_rows(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    resp = answer([sp(1, seller="LG Official Store", rating=4.8, review_count=900), sp(2, price=7_390_000),
                   sp(3, name="Vỏ bọc máy giặt LG 9kg chống bụi", price=120_000)],
                  [{"source": "shopee", "product_id": "sp1", "rating": 5, "content": t} for t in GOOD])
    enable(monkeypatch, lambda text: resp)
    assert shop.resolve("máy giặt lg fv1409s4w") is None  # not one of the 150 crawled products
    c = TestClient(api.app)
    ask = "máy giặt lg fv1409s4w 9kg"
    lines = [json.loads(x) for x in c.post("/api/chat/stream", json={"session_id": "lv", "message": ask,
                                                                     "persona": "giadinh"}).text.splitlines() if x]
    assert "Shopee" in lines[0]["progress"]  # the status line comes first...
    card = next(m["card"] for m in lines if "card" in m)
    assert card["query"] == "may giat lg fv1409s4w 9kg" and card["best"]["source"] == "shopee"
    assert card["reviews"]["n"] == 3 and "Vỏ bọc" not in json.dumps(card["offers"], ensure_ascii=False)
    msgs = c.post("/api/chat", json={"session_id": "lv2", "message": ask}).json()["messages"]
    assert all("progress" not in m for m in msgs) and any("card" in m for m in msgs)  # ...and never a chat message
    assert all("progress" not in t["summary"] for t in api.SESSIONS["lv"]["recent_turns"])


def test_no_model_number_asks_which_model_instead_of_comparing(monkeypatch, tmp_path):
    """Real service 01/12: "máy giặt lg 9kg" matched 53 listings of different models; comparing them misleads."""
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    resp = answer([sp(1), sp(2, name="Máy giặt LG AI DD 9kg FB1209S6W", price=6_990_000),
                   sp(3, name="Máy giặt LG cửa trên 9kg T2109VSAB", price=4_980_000)])
    enable(monkeypatch, lambda text: resp)
    msgs = TestClient(api.app).post("/api/chat", json={"session_id": "lv4", "message": "máy giặt lg 9kg"}).json()["messages"]
    assert msgs[0]["headline"].startswith("Bạn muốn mẫu nào?") and "card" not in msgs[0]
    assert "T2109VSAB" in msgs[0]["points"][0]  # shows models it saw, cheapest first


def test_retest_0112_links_kinds_and_unpriced_pages(monkeypatch, tmp_path):
    """Found in the real retest of 01/12 against the new price service."""
    shopee_link = "https://shopee.vn/%C4%90i%E1%BB%87n-tho%E1%BA%A1i-Apple-iPhone-16-128GB-i.88201679.27110898667"
    assert shop.resolve(shopee_link) == "iphone 16 128gb"  # percent-encoded slug decoded before reading words
    assert shop.resolve("nồi chiên không dầu xiaomi") is None  # a fryer request never becomes the phone "xiaomi 15t"
    assert shop.resolve("nồi chiên philips") == "noi chien khong dau philips hd9252"  # brand + type still enough
    page_no_price = answer([{**sp(1, seller=None), "price": None, "opened": True}],
                           sources={"shopee": {"status": "ok", "n": 1}, "lazada": {"status": "paused", "n": 0}})
    data = live.merge(shop.crawl("iphone 16 128gb"), page_no_price)
    assert data["sources"]["shopee"] == {"status": "ok", "n": 0, "unpriced": 1}
    assert "không thấy giá" in json.dumps(shop.recommend(data).steps[0], ensure_ascii=False)
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    enable(monkeypatch, lambda text: answer([], sources={"shopee": {"status": "disabled", "n": 0},
                                                         "lazada": {"status": "paused", "n": 0}}))
    msgs = TestClient(api.app).post("/api/chat", json={"session_id": "lv5", "message":
                                                       "https://www.lazada.vn/products/pdp-i3246084334.html"}).json()["messages"]
    head = msgs[-1]["headline"]
    assert "link Lazada bạn gửi" in head and "https://" not in head  # never a raw URL as the product name
    assert "Lazada đang tạm dừng" in " ".join(msgs[-1]["points"])


def test_nothing_live_either_says_so(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    enable(monkeypatch, lambda text: answer([], sources={"shopee": {"status": "captcha", "n": 0},
                                                         "lazada": {"status": "empty", "n": 0}}))
    msgs = TestClient(api.app).post("/api/chat", json={"session_id": "lv3", "message": "máy giặt lg 9kg"}).json()["messages"]
    points = " ".join(msgs[0]["points"])
    assert "chưa có dữ liệu" in msgs[0]["headline"]
    assert "Shopee bị chặn bằng captcha" in points and "Lazada không có tin bán" in points  # why, site by site
