"""Issues found by the audit of the 9 real retest answers of 01/12 (web 3201 -> engine 8201 -> momo-price-service).

Listing names below are copied from those real answers (shops and prices as the sites showed them on 29/11-01/12);
the small offer dicts around them are test fixtures in the shape of shop.crawl / live.merge rows.
"""
import json

from fastapi.testclient import TestClient

from momo_agent import api, evidence, live, memory, room, shop


def test_display_used_imported_and_accessory_listings_are_not_the_product():
    iphone = "iphone 16 128gb"
    assert shop.match(iphone, "[HTB] Điện thoại iPhone 16 128GB Ultramarine (3N399VN/A)") == "VARIANT"  # display unit
    assert shop.match(iphone, "Điện thoại iPhone 16 128GB Ultramarine",  # "demo" only in the link
                      "https://www.nguyenkim.com/dien-thoai-iphone-16-ultramarine-128gb-demo-a3287-vie-3n399vn-a.html") \
        == "VARIANT"
    assert shop.match(iphone, "iPhone 16 128GB Mới (VC/A)") == "VARIANT"  # Canadian unit, like LL/A
    assert shop.match(iphone, "iPhone 16 128GB Mới (VN/A)") == "SAME"
    assert shop.match("airpods pro 2", "Tai nghe Airpods Pro 2 (MTJV3ZP/A)") == "SAME"  # ZP/A is sold officially in VN
    s25 = "samsung galaxy s25 ultra 256gb"
    assert shop.match(s25, "Samsung Galaxy S25 Ultra 256GB (Likenew)") == "VARIANT"
    assert shop.match(s25, "Samsung Galaxy S25 Ultra 5G 12GB/256GB") == "SAME"  # 5G is the network, not a size
    assert shop.match(s25, "(Kích t12-giao ngay) Điện Thoại Samsung Galaxy S25 Ultra - Hàng Chính Hãng") == "VARIANT"
    # a long SEO slug saying the e-warranty is activated does not make Tiki Trading's new phone a used one
    assert shop.match(s25, "Điện thoại Samsung Galaxy S25 Ultra (12GB/ 256GB) - Hàng Chính Hãng",
                      "https://tiki.vn/dien-thoai-samsung-galaxy-s25-ultra-12gb-256gb-da-kich-hoat-bao-hanh-dien-tu"
                      "-hang-chinh-hang-p278604009.html") == "SAME"
    assert shop.match("nintendo switch oled", "Máy chơi game Nintendo Switch Oled 2nd") == "VARIANT"  # second-hand
    assert shop.match("loa google nest mini", "Loa thông minh Google Nest Mini (2nd Gen) – Google Assistant") == "SAME"
    for pad in ("1 Cặp Mút Đệm Tai Nghe Sony WH-1000XM5 1000XM4 1000XM3",
                "1 Cặp miếng đệm tai nghe Sony WH-1000XM5 Earmuffs Earcaps Foam Cover (A09)",
                "Nút Bọc Đầu Tai Nghe bluetooth sony wh-1000xm5 Chuyên Dụng Vỏ",
                "【DREAMLIFE】High-Quality Silicone Protective Cover for Sony WH-1000XM5 Headphones -",
                "🔥 Cặp mút Sony 1000xM5, Đệm mút Ear Pad thay thế tai nghe Sony WH 1000xM5"):
        assert shop.match("sony wh-1000xm5", pad) == "DIFFERENT", pad
    assert shop.match("sony wh-1000xm5", "Tai nghe Sony WH-1000XM5 Active Noise Cancelling") == "SAME"
    assert shop.match(s25, "Kính Camera Dành Cho Galaxy S25 Ultra ZAGG Camera InvisibleShield Kèm Khung Dán") \
        == "DIFFERENT"
    assert shop.match("airpods pro 2", "AirPods Pro 2 Strap Case hàng chính hãng Bone") == "DIFFERENT"


def test_play_and_active_editions_are_other_products():
    buds = "xiaomi redmi buds 6"
    assert shop.match(buds, "Tai nghe Bluetooth True Wireless Redmi Buds 6 Play - Hàng Chính Hãng") == "DIFFERENT"
    assert shop.match(buds, "Tai nghe Bluetooth True Wireless Xiaomi Redmi Buds 6 Active") == "DIFFERENT"
    assert shop.match(buds, "Tai nghe Bluetooth True Wireless Xiaomi Redmi Buds 6") == "SAME"
    assert shop.match("xiaomi smart band 9", "Xiaomi Smart Band 9 Active") == "DIFFERENT"
    assert shop.resolve("tai nghe redmi buds 6 play") is None  # never answered with the plain Buds 6 card


def row(i, price, seller=None, official=False, url=None, **kw):
    return {"id": str(i), "source": "shopee", "seller": seller, "official": official, "price": price,
            "name": "Máy giặt LG Inverter 9kg FV1409S4M1", "url": url or f"https://shopee.vn/may-giat-lg-i.{100 + i}.{i}",
            "fetched_at": "2026-12-01T10:37:00", **kw}


def washer(offers):
    return {"query": "may giat lg fv1409s4m1", "category": None, "offers": offers, "reviews": [],
            "sources": {"shopee": {"status": "ok", "n": len(offers)}, "lazada": {"status": "paused", "n": 0}},
            "fetched_at": "2026-12-01T10:37:00"}


def test_a_shop_with_an_abnormally_cheap_listing_is_not_trusted_for_its_copy():
    """Real answer 01/12: one shop listed FV1409S4M1 at 4.980.000đ (excluded) and at 6.497.857đ (chosen as best)."""
    shop.FLAGGED_SHOPS.clear()
    rest =[row(i, p, price_from="search_card") for i, p in enumerate((8_200_000, 8_300_000, 8_450_000, 8_590_000,
                                                                         8_700_000, 9_100_000), start=1)]
    cheap = row(20, 4_980_000, url="https://shopee.vn/may-giat-i.1895658971.1", price_from="search_card")
    copy = row(21, 6_497_857, url="https://shopee.vn/hang-new-may-giat-i.1895658971.2", price_from="search_card")
    card = shop.recommend(washer(rest + [cheap, copy]))
    assert card.best["price"] == 8_200_000
    assert any(e["why"].startswith("cùng shop với một tin giá thấp bất thường") and e["price"] == 6_497_857
               for e in card.excluded)
    trail = json.dumps(card.steps, ensure_ascii=False)
    assert "Cùng shop với tin giá thấp bất thường" in trail
    # an unknown shop is never called "nơi đáng tin", and a search-card price is not "read on the seller's page"
    assert any(r.startswith("Giá thấp nhất tìm được (nơi bán chưa xác minh)") for r in card.reasons)
    assert "nơi đáng tin" not in " ".join(card.reasons)
    assert "trang tìm kiếm của Shopee, bot chưa mở trang sản phẩm" in trail
    # a paused site is not "no listing"
    assert "Lazada đang tạm dừng, chưa so được giá ở đó." in card.caveats
    # 12:35 the same day: the service no longer returned the cheap listing; the shop is still remembered
    later = shop.recommend(washer(rest + [copy]))
    assert later.best["price"] == 8_200_000
    assert any(e["why"].startswith("cùng shop với một tin giá thấp bất thường (shop này rao 4.980.000đ lúc")
               for e in later.excluded)
    shop.FLAGGED_SHOPS.clear()
    assert shop.recommend(washer(rest + [copy])).best["price"] == 6_497_857  # forgotten: nothing left to judge it by


def test_taichinh_text_is_checked_like_muasams():
    facts = json.dumps({"item_price": "15.490.000đ", "checks": [{"detail": "Thiếu 14.944.000đ tiền rảnh"}]},
                       ensure_ascii=False)
    made_up = {"headline": "Nên chờ, vì iPhone 15 vượt tiền rảnh khoảng 14,9 triệu đồng.", "points": []}
    copied = {"headline": "Nên chờ: thiếu 14.944.000đ tiền rảnh cho món 15.490.000đ.", "points": []}
    assert not room._finance_text_ok(made_up, facts, True) and room._finance_text_ok(copied, facts, True)
    promise = {"headline": "Bạn sẽ đủ tiền mà không ảnh hưởng quỹ khẩn cấp.", "points": []}
    assert not room._finance_text_ok(promise, facts, True) and room._finance_text_ok(promise, facts, False)


def test_lowest_confirmed_price_says_within_which_seller_group():
    """Real answer 01/12 (iphone 16 128gb): "lowest confirmed 22.990.000đ at Nguyễn Kim" next to a confirmed 21.990.000đ."""
    offers = [
        {"id": "a", "source": "websosanh", "seller": "mediamart.vn", "name": "Apple iPhone 16 128GB Trắng",
         "price": 18_990_000, "price_is_reference": True, "url": "https://websosanh.example/a"},
        {"id": "b", "source": "nguyenkim", "seller": "Nguyễn Kim", "name": "Điện thoại iPhone 16 128GB Trắng",
         "price": 22_999_000, "url": "https://www.nguyenkim.example/b"},
        {"id": "c", "source": "shopee", "seller": None, "name": "Điện thoại Apple iPhone 16 128GB", "price": 21_990_000,
         "url": "https://shopee.vn/iphone-16-i.88201679.1"},
        {"id": "d", "source": "tiki", "seller": "Shop X", "name": "Apple iPhone 16 128GB Chính hãng VN/A",
         "price": 23_490_000, "url": "https://tiki.example/d"},
    ]
    card = shop.recommend({"query": "iphone 16 128gb", "category": "phone", "offers": offers, "reviews": [],
                           "sources": {"tiki": {"status": "ok", "n": 1}}, "fetched_at": "2026-12-01T10:30:00"})
    text = " ".join(card.reasons + card.next_checks)
    assert "Giá đã xác nhận thấp nhất trong nhóm nơi bán chính hãng: 22.999.000đ tại Nguyễn Kim." in card.reasons
    assert "giá đã xác nhận thấp nhất là" not in text  # never the bare, false "lowest"
    assert any("21.990.000đ" in r and "nơi bán chưa xác minh" in r for r in card.reasons)


def test_a_flagged_link_is_never_offered_as_one_to_open(monkeypatch, tmp_path):
    """Real answer 01/12: "shopee-sale.vn/iphone-16-128gb" was flagged, then the card said "open the link you sent"."""
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    monkeypatch.delenv("ENABLE_LIVE_PRICES", raising=False)
    msgs = TestClient(api.app).post("/api/chat", json={"session_id": "r8", "message":
                                                       "https://shopee-sale.vn/iphone-16-128gb"}).json()["messages"]
    card = next(m["card"] for m in msgs if "card" in m)
    assert "dấu hiệu lừa đảo" in card["missing"][0]
    assert not any("Mở link bạn gửi" in n for n in card["next_checks"])
    assert any(n.startswith("Đừng mua hay nhập thông tin qua link bạn gửi") for n in card["next_checks"])


def test_guessed_model_is_shown_as_a_guess(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    monkeypatch.delenv("ENABLE_LIVE_PRICES", raising=False)
    c = TestClient(api.app)
    card = next(m["card"] for m in c.post("/api/chat", json={"session_id": "g1", "message": "nồi chiên philips"})
                .json()["messages"] if "card" in m)
    assert card["steps"][0]["status"] == "warn" and "chưa nói số model" in card["steps"][0]["summary"]
    # Khuy 01/12: a model the bot picked itself never reaches "Mua ngay"
    assert card["final_verdict"] != "MUA_NGAY" and any(m.startswith("bạn chưa nói số model") for m in card["missing"])
    card = next(m["card"] for m in c.post("/api/chat", json={"session_id": "g2", "message": "iphone 16 128gb"})
                .json()["messages"] if "card" in m)
    assert card["steps"][0]["status"] == "pass"


def test_alternatives_are_named_by_listing_and_say_when_they_do_not_fit():
    a = {"query": "xiaomi redmi buds 6", "name": "Tai nghe Bluetooth True Wireless Redmi Buds 6 Play - Hàng Chính Hãng",
         "seller": "Tiki Trading", "price": 302_000}
    assert room._alt_label(a) == "Tai nghe Bluetooth True Wireless Redmi Buds 6 Play"


def test_link_progress_and_service_title_fallback(monkeypatch, tmp_path):
    """A Shopee link whose words name nothing known: the progress line names the site, not the raw URL, and the title
    the service read on the page is tried against the dataset."""
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    monkeypatch.setenv("ENABLE_LIVE_PRICES", "1")
    monkeypatch.setenv("PRICE_SERVICE_URL", "http://127.0.0.1:8300")
    monkeypatch.setenv("PRICE_SERVICE_TOKEN", "test-token")
    link = "https://shopee.vn/product/88201679/27110898667"
    page = {"query": "Điện thoại Apple iPhone 16 128GB", "category": None, "reviews": [],
            "offers": [{"source": "shopee", "id": "88201679.27110898667", "name": "Điện thoại Apple iPhone 16 128GB",
                        "price": 20_490_000, "seller": "Apple Flagship Store", "official": True, "opened": True,
                        "url": "https://shopee.vn/Apple-iPhone-16-128GB-i.88201679.27110898667",
                        "fetched_at": "2026-12-01T10:40:00"}],
            "sources": {"shopee": {"status": "ok", "n": 1}, "lazada": {"status": "disabled", "n": 0}}}
    monkeypatch.setattr(live, "fetch", lambda text: json.loads(json.dumps(page)))
    lines = [json.loads(x) for x in TestClient(api.app).post(
        "/api/chat/stream", json={"session_id": "lk", "message": link, "persona": "nhanvien"}).text.splitlines() if x]
    assert lines[0]["progress"].startswith("Đang đọc trang Shopee bạn gửi") and "http" not in lines[0]["progress"]
    card = next(m["card"] for m in lines if "card" in m)
    assert card["query"] == "iphone 16 128gb"  # from the page title, merged with the dataset rows
    product = card["steps"][0]
    assert any(e["label"] == "Tin bán trong link" and "iPhone 16" in e["value"] for e in product["evidence"])


def test_a_slow_live_read_keeps_the_stream_talking(monkeypatch, tmp_path):
    """Real retest 01/12, round 2: Shopee + Lazada took 30+ s and the web proxy cut the answer after the first line."""
    import time as _time
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    monkeypatch.setenv("ENABLE_LIVE_PRICES", "1")
    monkeypatch.setenv("PRICE_SERVICE_URL", "http://127.0.0.1:8300")
    monkeypatch.setenv("PRICE_SERVICE_TOKEN", "test-token")
    monkeypatch.setattr(room, "HEARTBEAT_S", 0.05)

    def slow(text):
        _time.sleep(0.3)
        return {"query": text, "offers": [], "reviews": [], "sources": {"shopee": {"status": "empty", "n": 0},
                                                                          "lazada": {"status": "empty", "n": 0}}}

    monkeypatch.setattr(live, "fetch", slow)
    lines = [json.loads(x) for x in TestClient(api.app).post(
        "/api/chat/stream", json={"session_id": "hb", "message": "iphone 16 128gb"}).text.splitlines() if x]
    beats = [x["progress"] for x in lines if x.get("progress", "").startswith("Vẫn đang đọc giá Shopee, Lazada")]
    assert len(beats) >= 2 and any("card" in x for x in lines)


def test_ads_posted_as_reviews_count_for_nothing():
    """Reviews copied from dataset/reviews.jsonl (01/12 scan: all 8 hits of the new ad patterns are ads)."""
    for text in ("(TB) Kích hoạt tài khoản ngay, Jackpot 35 tỷ về tay! Chỉ cần kích hoạt tài khoản Vietlott SMS",
                 "- Phụ tùng zin raider satria sỉ lẻ chính hãng \n- Bảo dưỡng máy, trị bất kì loại bệnh nào về máy",
                 "Mình bán giấy vuông 330x330 gói 100 tờ 2 lớp chất liệu giấy 100% nguyên sinh"):
        assert shop.review_label({"content": text, "rating": 5}) == "SUSPICIOUS", text
    assert shop.review_label({"content": "Pin dùng được 2 ngày, âm thanh bass hơi yếu, đeo lâu bị nóng tai nhưng kết "
                                         "nối ổn định", "rating": 4}) == "TRUSTED_INFORMATIVE"


def test_fake_and_warranty_complaints_are_read_on_the_accented_text():
    flag = lambda text, rating=1: bool(shop.seller_red_flags([{"content": text, "rating": rating}]))
    assert flag("Sao mua ngày 24/1 mà kích hoạt bảo hành 6/1. Chứng tỏ bị bóc seal trước hay sao")
    assert flag("hàng giả, không phải của logictech, app logic không nhận chuột là hàng giả,")
    assert flag("Nhận sản phẩm giá trị cao nhưng không có phiếu bảo hành")
    assert not flag("Hàng giao rất chậm thì không nói, đến chất lượng tệ như thế này")  # "hàng giao" is not "hàng giả"
    assert not flag("Sản phẩm có tem chống hàng giả, chỉ có điều có mùi thơm như nước xả vải")
    assert not flag("Không phải hàng giả đâu, check mã đầy đủ", rating=5)  # praise, not a complaint


def test_warranty_written_in_a_title_is_shown_as_the_sellers_claim():
    assert shop.warranty_in_title("[BH 6 th] Tai nghe Bluetooth 5.4 chính hãng Xiaomi Redmi Buds 6 Play") == \
        "bảo hành 6 tháng"
    assert shop.warranty_in_title("Máy giặt LG Inverter 9kg FV1409S4M1 - Bảo hành chính hãng 24 tháng") == \
        "bảo hành 24 tháng"
    assert shop.warranty_in_title("Nồi chiên Philips HD9252 - 1 đổi 1 trong 30 ngày") == "1 đổi 1 trong 30 ngày"
    assert shop.warranty_in_title("Tai nghe Sony WH-1000XM5") is None
    offers = [row(1, 8_200_000, name="Máy giặt LG Inverter 9kg FV1409S4M1 - Bảo hành chính hãng 24 tháng"),
              row(2, 8_300_000)]
    card = shop.recommend(washer(offers))
    seller = next(s for s in card.steps if s["key"] == "seller")
    assert any(e["label"] == "Bảo hành" and "bảo hành 24 tháng (người bán ghi trong tiêu đề" in e["value"]
               for e in seller["evidence"])
    assert not any(n.startswith("Hỏi rõ bảo hành") for n in card.next_checks)
    card = shop.recommend(washer([row(2, 8_300_000)]))
    assert any(n.startswith("Hỏi rõ bảo hành") for n in card.next_checks)  # unknown: the user is told to ask


def test_a_fake_goods_complaint_at_the_chosen_seller_blocks_buy_now():
    """Khuy 01/12: such a complaint is counter-evidence, so the card says "Cần kiểm thêm" and quotes it."""
    good = ["Pin dùng được 2 ngày, âm thanh bass hơi yếu, đeo lâu bị nóng tai nhưng kết nối ổn định",
            "Chống ồn rất tốt khi đi máy bay, đệm tai êm, pin hơn 25 tiếng, kết nối hai máy cùng lúc ổn",
            "Âm thanh chi tiết, bass chắc, mic đàm thoại rõ, gập gọn bỏ túi được, chất liệu nhựa hơi dễ trầy"]
    offers = [{"id": 1, "source": "tiki", "seller": "Tiki Trading", "name": "Tai nghe Sony WH-1000XM5 chính hãng",
               "price": 7_000_000, "url": "https://tiki.example/p1"},
              {"id": 2, "source": "tiki", "seller": "Tiki Trading 2", "name": "Tai nghe Sony WH-1000XM5 chính hãng",
               "price": 7_050_000, "url": "https://tiki.example/p2"}]
    revs = [{"product_id": 1, "review_id": k, "rating": 5, "content": t} for k, t in enumerate(good)]
    data = {"query": "sony wh-1000xm5", "category": "audio", "offers": offers, "reviews": revs,
            "sources": {"tiki": {"status": "ok", "n": 1}}, "fetched_at": None}
    assert shop.recommend(data).verdict == "MUA_NGAY"
    data["reviews"] = revs + [{"product_id": 1, "review_id": 9, "rating": 1,
                               "content": "Hàng giả, không phải Sony, app không nhận tai nghe là hàng giả"}]
    card = shop.recommend(data)
    assert card.verdict == "CAN_KIEM_THEM" and any("nói hàng giả" in m for m in card.missing)
    seller = next(s for s in card.steps if s["key"] == "seller")
    assert seller["status"] == "warn" and any(e["label"].startswith("Người mua chê") for e in seller["evidence"])


def test_reviews_step_says_where_reviews_were_read():
    card = shop.recommend(washer([row(1, 8_200_000), row(2, 8_300_000)]))
    rv = next(s for s in card.steps if s["key"] == "reviews")
    assert "bot chỉ đọc đánh giá ở Tiki, Shopee, Lazada" in rv["summary"]
    where = next(e["value"] for e in rv["evidence"] if e["label"] == "Nguồn đánh giá bot đọc")
    assert where.startswith("Shopee: 0 đánh giá, 2 tin khớp")


def test_a_vague_request_is_asked_for_a_model_never_a_price_range(monkeypatch):
    """The bot never asks "tầm giá bao nhiêu" (also when Claude writes it); since 02/12 a budget the user states is kept
    (brief.py), so the hint may say a budget can be added."""
    for clarify in ("", "Bạn muốn mua quà gì, tầm giá bao nhiêu?"):
        ctx = type("C", (), {"intent": {"clarify": clarify}})()
        note = next(room._handle_unclear(ctx))
        assert "giá bao nhiêu" not in note["headline"] and "tên mẫu" in note["points"][0]
    ctx = type("C", (), {"intent": {"clarify": "Bạn muốn mua quà cho mẹ loại gì: máy sấy tóc, nồi chiên hay tai nghe?"}})()
    assert next(room._handle_unclear(ctx))["headline"].startswith("Bạn muốn mua quà cho mẹ loại gì")


def test_source_gap_words():
    assert evidence.source_gap_vi("lazada", {"status": "paused", "n": 0}) == "Lazada đang tạm dừng, chưa so được giá ở đó"
    assert evidence.source_gap_vi("shopee", {"status": "ok", "n": 0, "unpriced": 1}) == \
        "Shopee đọc được 1 tin nhưng không thấy giá"
    assert evidence.source_gap_vi("lazada", {"status": "disabled", "n": 0}) is None  # not asked: nothing to explain
    assert evidence.source_gap_vi("tiki", {"status": "ok", "n": 3}) is None
