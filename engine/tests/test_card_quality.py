"""Card quality gates: a price seen at one seller is not cross-checked (real case 01/12: one RTX 5090 listing)."""
from datetime import datetime, timedelta

from momo_agent import live, shop
from test_evidence import data, offer


def _price(card):
    return next(s for s in card.steps if s["key"] == "price")


def test_single_seller_price_is_not_cross_checked():
    card = shop.recommend(data([offer(1, price=437_966_000)]))
    p = _price(card)
    assert p["status"] == "warn" and "Chỉ thấy 1 nơi bán" in p["summary"]
    assert card.verdict != "MUA_NGAY"
    assert any("1 nơi bán" in m for m in card.missing)
    assert not any(r.startswith("Giá tốt nhất") for r in card.reasons)


def test_same_seller_twice_is_one_seller():
    card = shop.recommend(data([offer(1), offer(2, price=7_100_000)]))
    assert _price(card)["status"] == "warn"


def test_two_unnamed_shops_are_two_sellers():
    card = shop.recommend(data([offer(1, seller="shop chưa rõ tên"), offer(2, seller="shop chưa rõ tên")]))
    assert "Chỉ thấy 1 nơi bán" not in _price(card)["summary"]


def _ago(h):
    return (datetime.now() - timedelta(hours=h)).isoformat(timespec="seconds")


def test_stale_tiki_price_does_not_win_over_fresh_confirmed():
    card = shop.recommend(data([offer(1, price=4_482_000, fetched_at=_ago(48)),
                                offer(2, seller="Sony Store", price=4_600_000, fetched_at=_ago(1), official=True,
                                      source="shopee")],
                               sources={"tiki": {"status": "stale", "stale_from": _ago(48)},
                                        "shopee": {"status": "ok", "n": 1}}))
    assert card.best["seller"] == "Sony Store"
    text = " ".join(card.reasons)
    assert "qua Tiki, chưa xác nhận" not in text
    assert any("Tiki Trading" in r and "chưa đọc lại" in r for r in card.reasons)
    d = f"{datetime.now() - timedelta(hours=48):%H:%M %d/%m}"
    assert any(f"đọc lúc {d})" in c and "bản đọc trước đó" in c for c in card.caveats)


def test_stale_price_chosen_blocks_buy_now():
    card = shop.recommend(data([offer(1, price=4_482_000, fetched_at=_ago(48)),
                                offer(2, seller="Sony Store", price=6_500_000, fetched_at=_ago(1), official=True,
                                      source="shopee")]))
    p = _price(card)
    assert card.best["price"] == 4_482_000 and p["status"] == "warn" and "chưa đọc lại" in p["summary"]
    assert card.verdict != "MUA_NGAY"
    assert len([m for m in card.missing if "chưa đọc lại" in m]) == 1
    assert not any("cần xác nhận trên trang bán" in r for r in card.reasons)
    assert any("chưa đọc lại" in r for r in card.reasons)


def test_all_rows_old_means_unchanged():
    old = shop.recommend(data([offer(1, fetched_at=_ago(48)), offer(2, seller="Shop A", price=7_200_000,
                                                                     fetched_at=_ago(50), authentic=1)]))
    base = shop.recommend(data([offer(1), offer(2, seller="Shop A", price=7_200_000, authentic=1)]))
    assert (old.verdict, old.best["price"]) == (base.verdict, base.best["price"])
    assert _price(old)["status"] == _price(base)["status"]


def test_merge_marks_old_dataset_sources_stale():
    d = shop.crawl("sony wf-1000xm5")
    resp = {"offers": [{"source": "shopee", "id": "1", "name": "Sony WF-1000XM5", "price": 5_000_000,
                        "fetched_at": _ago(0.1)}], "sources": {"shopee": {"status": "ok", "n": 1}}}
    s = live.merge(d, resp)["sources"]
    assert s["tiki"]["status"] == "stale" and s["tiki"]["stale_from"]




def test_card_and_alternatives_carry_display():
    data_ = shop.crawl("sony wh-1000xm5")
    card = shop.recommend(data_)
    assert card.display and card.display != shop.fold(card.display)  # accents or capitals kept, not the folded query
    alts = shop.find_alternatives(data_["category"], 20_000_000, "sony wh-1000xm5", card.best["name"], min_budget_ratio=0.0, limit=10)
    assert alts and all(a["query"] and "brand" in a for a in alts)  # names on the web come from room's label


def test_one_seller_with_several_listings_is_not_the_only_price():
    card = shop.recommend(data([offer(1, price=7_000_000), offer(2, price=7_100_000), offer(3, price=7_200_000)]))
    lead = next(r for r in card.reasons if "nơi bán duy nhất thấy được" in r or r.startswith("Giá duy nhất"))
    assert lead.startswith("Giá thấp nhất ở nơi bán duy nhất thấy được") and "Giá duy nhất" not in lead


def test_fresh_junk_row_does_not_witness_freshness():
    rows = [offer(i, seller=f"Shop {i}", price=7_000_000 + i * 10_000, fetched_at=_ago(48)) for i in (1, 2, 3)]
    junk = offer(9, seller="Shop 9", price=500_000, fetched_at=_ago(0.1))
    card = shop.recommend(data(rows + [junk]))
    base = shop.recommend(data([{**r, "fetched_at": "2026-12-01T09:00:00"} for r in rows]))
    assert not any("chưa đọc lại" in m for m in card.missing)
    assert (card.verdict, card.best["price"]) == (base.verdict, base.best["price"])


def test_fresh_lower_tier_row_does_not_stale_an_official_price():
    from test_evidence import GOOD, reviews
    old = [offer(1, fetched_at=_ago(48)), offer(2, seller="Shop A", price=7_200_000, authentic=1, fetched_at=_ago(48))]
    base = shop.recommend(data(old, reviews(1, GOOD, 5)))
    fresh = offer(3, seller="shop chưa rõ tên", price=7_350_000, source="shopee", fetched_at=_ago(0.1))
    card = shop.recommend(data(old + [fresh], reviews(1, GOOD, 5)))
    assert base.verdict == "MUA_NGAY"
    assert (card.verdict, card.best["price"]) == (base.verdict, base.best["price"])
    assert not any(o.get("price_stale") for o in card.offers) and "chưa đọc lại" not in _price(card)["summary"]



def test_alternatives_carry_brand():
    alts = shop.find_alternatives(category="audio", max_budget=6_000_000, current_product="sony wh-1000xm5",
                                  reference_name="Tai nghe Sony WH-1000XM5", min_budget_ratio=0.1)
    assert alts and all("brand" in a for a in alts)


def test_brand_of_names_a_brand_or_nothing():
    # the first-word rule gave "op" / "say" / "huyet" here, and the web chip read "Bỏ qua Op, xem mẫu khác"
    assert shop.brand_of("Ốp lưng silicon trong suốt chống sốc") == ""
    assert shop.brand_of("Máy đo huyết áp bắp tay tự động") == ""
    assert shop.brand_of("Tai nghe bluetooth GOOJODOQ J237 TWS") in ("Goojodoq", "GOOJODOQ")
    assert shop.brand_of("Sữa rửa mặt CeraVe 236ml").lower() == "cerave"
    assert shop.brand_of("Tai nghe Sony chụp tai", brand="Sony") == "Sony"
    assert shop.brand_of("Tai nghe chụp tai", brand="Sony") == ""  # a brand the name does not show is no chip
    assert shop.brand_of("Tai nghe chụp tai", brand="OEM") == ""


def test_card_lists_the_reviews_it_scored_with_a_link_to_check():
    card = shop.recommend(shop.crawl("airpods 4"))
    items = card.review_list
    assert items and len(items) <= card.reviews["n"]
    assert {i["label"] for i in items} <= {"TRUSTED_INFORMATIVE", "LOW_INFO", "SUSPICIOUS"}
    assert all(i["quote"] and i["url"] and i["source"] and 1 <= i["rating"] <= 5 for i in items)
    dates = [i["date"] for i in items if i["date"]]
    assert dates == sorted(dates, reverse=True)
    # every quote on the card is one of the listed reviews, so the user can find it again
    for q in card.reviews["complaints"]:
        assert any(i["quote"].startswith(q["quote"][:100]) for i in items)


def test_review_list_skips_duplicates_and_empty_text():
    rows = [{"product_id": 1, "rating": 1, "content": "Hỏng sau hai ngày dùng, loa rè, đổi trả mất cả tuần", "source": "tiki",
             "created_at": 1770172940, "purchased": True},
            {"product_id": 1, "rating": 1, "content": "Hỏng sau hai ngày dùng, loa rè, đổi trả mất cả tuần", "source": "tiki"},
            {"product_id": 1, "rating": 5, "content": "", "source": "tiki"}]
    items = shop.review_list(rows, {1: "https://tiki.vn/p1"})
    assert len(items) == 1 and items[0]["url"] == "https://tiki.vn/p1" and items[0]["purchased"]
    assert items[0]["date"] and items[0]["date"].startswith("2026")
