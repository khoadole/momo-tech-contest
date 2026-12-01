"""Evidence gates of the shopping verdict (evidence.py, shop.recommend) and the wording check of @muasam (room.py).

The small offer/review dicts below are test fixtures with made-up sellers on .example links; the product never reads them.
"""
import json

from fastapi.testclient import TestClient

from momo_agent import api, evidence, memory, room, shop

GOOD = ["Pin dùng được 2 ngày, âm thanh bass hơi yếu, đeo lâu bị nóng tai nhưng kết nối ổn định",
        "Chống ồn rất tốt khi đi máy bay, đệm tai êm, pin hơn 25 tiếng, kết nối hai máy cùng lúc ổn",
        "Âm thanh chi tiết, bass chắc, mic đàm thoại rõ, gập gọn bỏ túi được, chất liệu nhựa hơi dễ trầy",
        "Đeo 3 tiếng không đau đầu, chống ồn tốt hơn bản cũ, sạc nhanh 10 phút nghe được vài tiếng"]
BAD = ["Dùng 2 tuần thì loa trái rè, pin tụt nhanh còn 8 tiếng, kết nối chập chờn với điện thoại",
       "Đệm tai bong da sau 1 tháng, chống ồn không như quảng cáo, âm thanh bị méo ở âm lượng cao",
       "Mic thu tiếng rất nhỏ, gọi điện người kia không nghe rõ, nút cảm ứng hay bị nhận nhầm",
       "Hàng lỗi sạc không vào pin, đổi lần 2 vẫn bị, chất lượng không xứng với giá tiền bỏ ra"]


def offer(i, seller="Tiki Trading", price=7_000_000, name="Tai nghe Sony WH-1000XM5 chính hãng", source="tiki", **kw):
    return {"id": i, "source": source, "seller": seller, "name": name, "price": price,
            "url": f"https://shop.example/p{i}", "fetched_at": "2026-12-01T09:00:00", **kw}


def reviews(pid, texts, rating):
    return [{"product_id": pid, "review_id": f"{pid}-{k}", "rating": rating, "content": t} for k, t in enumerate(texts)]


def data(offers, revs=(), sources=None):
    return {"query": "sony wh-1000xm5", "category": "audio", "offers": offers, "reviews": list(revs),
            "sources": sources or {"tiki": {"status": "ok", "n": len(offers)}}, "fetched_at": "2026-12-01T09:00:00"}


def keys(card):
    return [(s["key"], s["status"]) for s in card.steps]


def test_every_gate_passed_gives_buy_now_with_full_trail():
    card = shop.recommend(data([offer(1), offer(2, seller="Shop A", price=7_200_000, authentic=1)], reviews(1, GOOD, 5)))
    assert card.verdict == "MUA_NGAY" and not card.missing
    assert [k for k, _ in keys(card)] == ["sources", "match", "price", "seller", "reviews", "verdict"]
    assert all(s in ("pass",) for _, s in keys(card))
    assert card.steps[-1]["evidence"]  # the verdict names what it rests on


def test_price_seen_only_on_comparison_site_is_not_enough_to_buy_now():
    card = shop.recommend(data([offer(1, price_is_reference=True, source="websosanh")], reviews(1, GOOD, 5)))
    assert card.verdict == "CAN_KIEM_THEM" and "trang so sánh" in card.missing[0]
    assert dict(keys(card))["price"] == "warn"


def test_too_few_content_reviews_gives_no_quality_claim():
    card = shop.recommend(data([offer(1), offer(2, seller="Shop A", price=7_200_000, authentic=1)], reviews(1, GOOD[:2], 5)))
    assert card.verdict == "CAN_KIEM_THEM" and "2/3" in card.missing[0]
    assert dict(keys(card))["reviews"] == "warn"


def test_reviews_of_accessory_or_variant_listings_are_not_counted():
    acc = offer(2, seller="Shop B", price=150_000, name="Hộp đựng tai nghe dành cho Sony WH-1000XM5")
    card = shop.recommend(data([offer(1), acc], reviews(2, BAD, 1)))
    assert card.reviews["n"] == 0 and card.verdict != "KHONG_MUA"  # 4 bad reviews of a case say nothing of the headphones
    assert "4 đánh giá" in json.dumps(card.steps, ensure_ascii=False)  # ...and the trail says they were set aside


def test_enough_bad_reviews_of_the_product_gives_do_not_buy():
    card = shop.recommend(data([offer(1)], reviews(1, BAD, 1)))
    assert card.verdict == "KHONG_MUA" and dict(keys(card))["reviews"] == "fail"


def test_review_sample_far_from_the_platform_rating_gives_no_quality_verdict():
    """The bot reads the first review pages in the platform's sort order, not a random sample. 4 complaints against a
    4.7★ listing rated by 500 people: the two sources disagree, so no "Không nên mua" (seen 01/12 on a Sunhouse kettle
    whose low ratings were about Tiki's return process)."""
    listed = offer(1, rating=4.7, review_count=500)
    card = shop.recommend(data([listed, offer(2, seller="Shop A", price=7_200_000, authentic=1)], reviews(1, BAD, 1)))
    assert card.verdict == "CAN_KIEM_THEM" and "lệch xa điểm chung" in card.missing[0]
    assert dict(keys(card))["reviews"] == "warn" and card.reviews["sample_disagrees_with_platform"]
    agree = shop.recommend(data([offer(1, rating=1.4, review_count=500)], reviews(1, BAD, 1)))
    assert agree.verdict == "KHONG_MUA"  # same complaints, platform agrees: the bot concludes


def test_service_complaints_are_not_product_complaints():
    # "hỏng" must not match inside "không": a complaint about the platform's return process carries no product word
    assert shop.review_label({"content": "T cảm thấy không hài lòng và không rõ ràng về quy trình đổi trả hàng tại Tiki."}) \
        == "LOW_INFO"


def test_failed_gate_skips_every_later_check():
    card = shop.recommend(data([]))
    assert card.verdict == "CHUA_DU_DU_LIEU"
    assert keys(card) == [("sources", "fail"), ("match", "skip"), ("price", "skip"), ("seller", "skip"),
                          ("reviews", "skip"), ("verdict", "warn")]
    only_wrong = shop.recommend(data([offer(1, name="Ốp lưng dành cho iPhone 15")]))
    assert only_wrong.verdict == "CHUA_DU_DU_LIEU" and dict(keys(only_wrong))["match"] == "fail"


def test_users_link_costing_more_than_a_trusted_seller_gives_buy_elsewhere():
    mine = offer(2, seller="Shop C", price=7_800_000)
    card = shop.recommend(data([offer(1), mine], reviews(1, GOOD, 5)), user_offer_url="https://shop.example/p2?x=1")
    assert card.verdict == "MUA_CHO_KHAC" and "Shop C" in card.reasons[0]


def test_users_link_to_a_junk_or_variant_listing_is_named_not_compared():
    good = [offer(1), offer(2, seller="Shop A", price=7_100_000, authentic=1), offer(3, seller="Shop B", price=7_200_000)]
    junk = offer(9, seller="Shop Rẻ", price=1_500_000)  # same title, far under the middle price
    card = shop.recommend(data(good + [junk], reviews(1, GOOD, 5)), user_offer_url="https://shop.example/p9")
    assert card.verdict == "MUA_CHO_KHAC" and "giá thấp bất thường" in card.reasons[0]
    assert "Tiki Trading" in " ".join(card.reasons)
    used = offer(8, seller="Shop Cũ", price=5_000_000, name="Tai nghe Sony WH-1000XM5 cũ like new 99%")
    card = shop.recommend(data(good + [used], reviews(1, GOOD, 5)), user_offer_url="https://shop.example/p8")
    assert card.verdict == "MUA_NGAY" and "khác biến thể" in card.reasons[0]  # a used unit is not compared on price


def test_users_link_not_in_the_data_blocks_buy_now():
    card = shop.recommend(data([offer(1)], reviews(1, GOOD, 5)), user_offer_url="https://shopee.vn/sony-wh1000xm5-i.1.2")
    assert card.verdict == "CAN_KIEM_THEM" and "link bạn gửi" in card.missing[0]
    assert any("Mở link bạn gửi" in n for n in card.next_checks)


def test_caveats_follow_the_sources_instead_of_fixed_text():
    srcs = {"tiki": {"status": "ok", "n": 1}, "shopee": {"status": "paused"},
            "lazada": {"status": "stale", "n": 1, "stale_from": "2026-12-01T07:30:00"}}
    card = shop.recommend(data([offer(1), offer(3, seller="LazMall Sony", source="lazada", official=True)],
                               reviews(1, GOOD, 5), sources=srcs))
    text = " ".join(card.caveats)
    assert "Shopee" in text and "Lazada (đọc lúc 07:30 01/12)" in text and "không đọc trực tiếp" not in text
    src_step = card.steps[0]
    assert "đang tạm dừng" in json.dumps(src_step, ensure_ascii=False)


def test_payment_and_budget_words_are_not_model_numbers():
    assert shop.resolve("airpods pro 2 trả sau 3 tháng được không") == "airpods pro 2"
    assert shop.resolve("iphone 15 128gb dưới 20 triệu") == "iphone 15 128gb"
    assert shop.resolve("iphone 16 pro max 256gb tra gop 12 thang") == "iphone 16 pro max 256gb"
    assert shop.product_words("tivi samsung 4k 55 inch") == "tivi samsung 4k 55inch"  # "4k" stays: it is the product
    # "cũ" folds to "cu" (= "củ", slang for triệu) and "max" is a tier: neither may eat a model number
    assert shop.product_words("iphone 15 cũ") == "iphone 15 cu"
    assert shop.product_words("redmi note 13 cũ") == "redmi note 13 cu"
    assert shop.product_words("iphone 16 pro max 256 gb") == "iphone 16 pro max 256gb"
    assert shop.resolve("iphone 16 pro max 256 gb") == "iphone 16 pro max 256gb"
    assert shop.resolve("macbook air m4 13 inch") == "macbook air m4 13 inch"  # sizes glued on both sides
    assert shop.product_words("tai nghe dưới 2 triệu") == "tai nghe"


def test_wording_check_keeps_claude_inside_the_verdict():
    facts = json.dumps({"best": {"price": "6.250.000đ"}}, ensure_ascii=False)
    ok = {"headline": "Mình chưa chắc, vì giá 6.250.000đ mới thấy qua trang so sánh.", "points": []}
    assert room._advisor_text_ok(ok, "CAN_KIEM_THEM", facts, quality_known=False)
    for bad in ("Mua ngay ở Hoàng Hà nhé!", "Giá chỉ 5.990.000đ thôi.", "Giá tầm 6,2 triệu.", "Hàng đảm bảo chính hãng.",
                "Chất lượng tốt, ai cũng khen."):
        assert not room._advisor_text_ok({"headline": bad, "points": []}, "CAN_KIEM_THEM", facts, quality_known=False), bad
    assert room._advisor_text_ok({"headline": "Mua ngay ở Tiki Trading, giá 6.250.000đ.", "points": []}, "MUA_NGAY",
                                 facts, quality_known=True)
    assert room._advisor_text_ok({"headline": "Chưa nên mua ngay, cần xác nhận giá.", "points": []}, "CAN_KIEM_THEM",
                                 facts, quality_known=False)


def test_chat_card_carries_the_trail_and_claude_gets_no_reviews_without_enough(monkeypatch, tmp_path):
    prompts = []
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda system, user, *a, **k: prompts.append(user) or None)
    msgs = TestClient(api.app).post("/api/chat", json={"session_id": "ev", "message": "iphone 15 128gb",
                                                       "persona": "sinhvien"}).json()["messages"]
    card = msgs[0]["card"]
    assert [s["key"] for s in card["steps"]][:2] == ["product", "link"] and card["steps"][-1]["key"] == "verdict"
    assert card["steps"][1]["status"] == "skip"  # typed a name, no link
    advisor_prompt = next(p for p in prompts if "checks_done" in p)
    assert "chưa đủ bằng chứng để nói gì về chất lượng" in advisor_prompt and "weighted_avg" not in advisor_prompt
    # rule text names the missing evidence, also when the wallet check turned the final verdict into "wait for payday"
    assert "chưa chắc, vì" in msgs[0]["text"]


def test_link_in_message_adds_a_link_step(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    url = next(o["url"] for o in shop._offers() if o["source"] == "tiki" and o["query"] == "sony wh-1000xm5"
               and shop.match("sony wh-1000xm5", o["name"]) == "SAME")
    msgs = TestClient(api.app).post("/api/chat", json={"session_id": "lk", "message": url, "persona": "nhanvien"}).json()["messages"]
    card = next(m["card"] for m in msgs if "card" in m)
    product, link = card["steps"][0], card["steps"][1]
    assert "từ link" in product["summary"] and link["status"] == "pass"
    assert any(e["label"] == "Tên miền" and e["value"] == "tiki.vn" for e in link["evidence"])


def test_word_plus_size_codes_and_covers():
    """Free-text queries (live prices) exposed these: "lg 9kg" was read as a model code, and covers were no accessory."""
    assert shop.match("may giat lg 9kg", "Máy giặt LG Inverter 9kg FV1409S4W") == "SAME"
    assert shop.match("may giat lg 9kg", "Vỏ bọc máy giặt LG 9kg chống bụi") == "DIFFERENT"
    assert shop.match("Chảo Tefal So Chef 24cm", "Chảo Tefal So Matcha (24cm/28cm)") == "DIFFERENT"  # still needs "chef"


def test_spare_parts_are_not_the_product():
    """Real price service 01/12: a door gasket and a water valve "for LG FV1409S4W" matched the washer itself."""
    assert shop.match("may giat lg fv1409s4w", "Gioăng ron cửa máy giặt LG FV1409S4W 9kg mới chính hãng") == "DIFFERENT"
    assert shop.match("may giat lg fv1409s4w", "Van Cấp Nước Đôi Máy Giặt LG FV1409S4W 9kg Mới Chính Hãng") == "DIFFERENT"
    assert shop.match("may giat lg fv1409s4w", "Máy giặt LG Inverter 9 kg FV1409S4W") == "SAME"
    hinted = offer(5, name="Máy giặt LG FV1409S4W 9kg", price=150_000, match_hint="phu kien (tu dau ten)")
    card = shop.recommend({**data([hinted]), "query": "may giat lg fv1409s4w"})
    assert card.verdict == "CHUA_DU_DU_LIEU"  # the service's accessory hint takes the listing out


def test_star_format():
    assert evidence.star(4.68) == "4,7★" and evidence.star(4) == "4,0★"


def test_marketplace_rows_without_shop_name_and_with_shop_signals():
    """Shopee/Lazada rows as momo-price-service writes them: search cards have no shop name, opened pages have
    shop signals. The card must not print None and must show the signals as evidence."""
    opened = offer("sp1", seller="Apple Flagship Store", source="shopee", rating=4.9, review_count=3000,
                   seller_response_rate="100%", seller_joined="8 năm trước", sold="Đã Bán 10k+")
    card_ = offer("sp2", seller=None, source="shopee", price=7_100_000)
    card_["url"] = "https://shop.example/sp2"
    card = shop.recommend(data([opened, card_], reviews("sp1", GOOD, 5)))
    text = json.dumps([card.steps, card.offers], ensure_ascii=False)
    assert "None" not in text and "shop chưa rõ tên trên Shopee" in text
    seller = next(s for s in card.steps if s["key"] == "seller")
    assert any("tỉ lệ phản hồi của shop 100%" in e["value"] for e in seller["evidence"])
    assert any("8 năm trước" in e["value"] for e in seller["evidence"])
    assert card.verdict == "MUA_NGAY" and card.reviews["n"] == 4  # string offer ids join their reviews too
