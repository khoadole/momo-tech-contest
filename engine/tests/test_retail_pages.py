"""Retailer product pages (retail/pages.py): the variant and stock gates, the warranty sentence, the merge with the
dataset rows and the chat. Pages are the prototype's saved fixtures (tests/fixtures/retailers, read 29/11); no
network: an unrouted URL fails the test (test_retailers_support.FakeTransport)."""
import json

from fastapi.testclient import TestClient

from momo_agent import api, memory, room, shop
from momo_agent.retail import pages
from test_retailers_support import (  # noqa: F401
    DMX, DMX_PAGE, FPT_PAGE, HH_WH5, FakeTransport, clean_retailer_env, fixture, make_fetcher, robots_routes, switch_on,
)


def _read(monkeypatch, site, url, page_fixture, query):
    switch_on(monkeypatch, site)
    t = FakeTransport({**robots_routes(), url: fixture(page_fixture)})
    return pages.read_page(url, query, shop.exact_variant, fetcher=make_fetcher(t))


def test_a_page_with_one_price_per_size_gives_the_asked_size_only(monkeypatch):
    """ĐMX page: 4 offers at two prices (256 GB 30.590.000đ, 512 GB 32.990.000đ), all out of stock on 29/11."""
    assert _read(monkeypatch, "dienmayxanh", DMX_PAGE, "page_dmx_iphone16promax.html",
                 "iphone 16 pro max 256gb")["status"] == "out_of_stock"  # never used as a price
    assert _read(monkeypatch, "dienmayxanh", DMX_PAGE, "page_dmx_iphone16promax.html",
                 "iphone 16 pro max 1tb")["status"] == "variant_unclear"  # no 1 TB offer: no guess


def test_a_price_written_on_the_page_is_read_with_its_name(monkeypatch):
    page = _read(monkeypatch, "hoanghamobile", HH_WH5, "page_hoangha_wh1000xm5.html", "sony wh-1000xm5")
    assert page["status"] == "ok" and page["price"] == 6_490_000 and "WH-1000XM5" in page["name"]
    assert _read(monkeypatch, "fptshop", FPT_PAGE, "page_price_only_in_script.html",
                 "iphone 16 pro max")["status"] == "no_price"  # a price only in a script is not shown to buyers


def test_a_page_counts_only_when_it_is_strictly_the_product():
    """Pairs from the first map run of 01/12 (query, the page's own product name)."""
    for q, name in [("ban ui hoi nuoc philips", "Máy sấy tóc Philips BHD300/10"),  # no model number in the query
                    ("ban ui hoi nuoc philips", "Máy massage đa năng PHILIPS PPM8502"),
                    ("anker powercore 10000", "Sạc dự phòng Anker Zolo 1C1A 35W 10000 - A110L"),
                    ("jbl charge 5", "Loa Bluetooth JBL GO 5"),
                    ("nintendo switch 2", "Túi đeo chéo Tomtoc Phụ kiện & Nintendo Switch 2 G49S1"),
                    ("xiaomi redmi buds 6", "Tai nghe Xiaomi Buds 6")]:
        assert not shop.page_is_product(q, name), (q, name)
    for q, name in [("iphone 16 128gb", "iPhone 16 128GB"), ("sony wh-1000xm5", "Tai nghe Bluetooth choàng đầu Sony "
                                                                               "WH-1000XM5"),
                    ("samsung galaxy s25 ultra 256gb", "Samsung Galaxy S25 Ultra - 12GB/256GB"),
                    ("noi chien khong dau philips hd9252", "Nồi chiên không dầu Philips 2.4 lít HD9252/90")]:
        assert shop.page_is_product(q, name), (q, name)


def test_warranty_sentence_skips_paid_packages():
    text = ("Gói dịch vụ mở rộng Bảo hành mở rộng HCare 1+1 330.000đ Chi tiết Bảo hành Vip Care 1 đổi 1 - 1 năm 360.000đ "
            "Cam kết sản phẩm Bảo hành chính hãng 12 tháng Lỗi Đổi Liền trong 12 tháng, đổi mới miễn phí. "
            "WF-1000XM5/BCE 4.760.000đ Bảo hành: Bảo hành 6 tháng")  # Hoàng Hà WH-1000XM5 page, 01/12
    assert pages.warranty_in_page(text) == "Bảo hành chính hãng 12 tháng; Đổi Liền trong 12 tháng"


def _map(tmp_path, monkeypatch, rows):
    p = tmp_path / "retail_pages.jsonl"
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    pages._load_map.cache_clear()
    monkeypatch.setattr(pages, "MAP_PATH", p)


def test_rows_replace_the_same_sellers_comparison_site_rows_and_fall_back_to_the_map(monkeypatch, tmp_path):
    switch_on(monkeypatch, "mediamart", "viettelstore", "dienmayxanh", "fptshop")
    q = "iphone 16 128gb"
    _map(tmp_path, monkeypatch, [
        {"query": q, "site": "mediamart", "url": "https://mediamart.vn/smartphones/apple-iphone-16-128gb-hong",
         "price": 22_990_000, "checked_at": "2026-12-01T11:49:20"},
        {"query": q, "site": "viettelstore", "url": "https://viettelstore.vn/dien-thoai/iphone-16-128gb-pid339614.html",
         "price": 21_990_000, "checked_at": "2026-12-01T11:49:06"},
        {"query": q, "site": "fptshop", "url": "https://fptshop.com.vn/dien-thoai/iphone-16", "price": None},
        {"query": q, "site": "dienmayxanh", "url": "https://www.dienmayxanh.com/dien-thoai/iphone-16"}])
    now = {"mediamart": {"status": "ok", "price": 22_990_000, "name": "Apple iPhone 16 128GB Hồng",
                         "url": "https://mediamart.vn/smartphones/apple-iphone-16-128gb-hong",
                         "fetched_at": "2026-12-01T12:10:00", "warranty": "Bảo hành: 12 tháng"},
           "viettelstore": {"status": "busy"}, "fptshop": {"status": "variant_unclear"},
           "dienmayxanh": {"status": "out_of_stock"}}
    monkeypatch.setattr(pages, "read_page", lambda url, query, same, fetcher=None:
                        next(v for k, v in now.items() if k in url) | {"url": url})
    rows, status = pages.rows_for(q, None, shop.exact_variant)
    assert {r["seller"]: r["price"] for r in rows} == {"mediamart.vn": 22_990_000, "viettelstore.vn": 21_990_000}
    viettel = next(r for r in rows if r["seller"] == "viettelstore.vn")
    assert viettel["price_from"] == "retailer_page_earlier" and status["sites"]["viettelstore"].startswith("busy (dùng")
    mm = next(r for r in rows if r["seller"] == "mediamart.vn")
    assert mm["warranty"]["text"] == "Bảo hành: 12 tháng" and mm["warranty"]["from"] == "trang MediaMart ghi"
    data = pages.merge(shop.crawl(q), rows, status)
    # websosanh's stale "mediamart.vn 18.990.000đ" (real retest 01/12) is gone; its page says 22.990.000đ
    assert not any(o["source"] == "websosanh" and o["seller"] == "mediamart.vn" for o in data["offers"])
    # the page's warranty sentence reaches the seller step when that row is chosen (real test 01/12: it was dropped)
    mm_only = pages.merge(shop.crawl(q), [mm], status)
    mm_only["offers"] = [o for o in mm_only["offers"] if o["source"] == "mediamart"]
    seller = next(s for s in shop.recommend(mm_only).steps if s["key"] == "seller")
    assert any(e["label"] == "Bảo hành" and e["value"].startswith("Bảo hành: 12 tháng (trang MediaMart ghi)")
               for e in seller["evidence"])
    card = shop.recommend(data)
    assert card.best["seller"] != "mediamart.vn" or card.best["price"] == 22_990_000
    src = next(s for s in card.steps if s["key"] == "sources")
    assert any(e["label"] == "Trang các chuỗi bán lẻ" and "FPT Shop: trang không ghi giá riêng" in e["value"]
               for e in src["evidence"])


def test_listings_of_different_configurations_are_named_not_bought():
    """01/12: "samsung galaxy a17" was "Mua ngay" at ĐMX 5.120.000đ for the 4GB/128GB unit, next to 8GB/128GB pages."""
    offers = [{"id": i, "source": "x", "seller": s, "name": n, "price": p, "url": f"https://x.example/{i}", "official": True}
              for i, (s, n, p) in enumerate([("dienmayxanh.com", "Samsung Galaxy A17 4GB/128GB Xanh nhạt", 5_120_000),
                                             ("hoanghamobile.com", "Samsung Galaxy A17 5G 8GB/128GB", 6_790_000),
                                             ("fptshop.com.vn", "Samsung Galaxy A17", 6_990_000)])]
    card = shop.recommend({"query": "samsung galaxy a17", "category": "phone", "offers": offers, "reviews": [],
                           "sources": {"x": {"status": "ok", "n": 3}}, "fetched_at": None})
    assert card.verdict != "MUA_NGAY"
    assert any(m.startswith("các tin bán ghi nhiều cấu hình khác nhau (4GB/128GB, 8GB/128GB); giá chọn là của bản "
                            "4GB/128GB") for m in card.missing)
    assert shop.configs_seen("samsung galaxy a17 8gb 128gb", offers) == []  # the user named one: nothing to ask


def test_out_of_stock_page_removes_that_sellers_comparison_row_and_404_has_no_fallback(monkeypatch, tmp_path):
    switch_on(monkeypatch, "mediamart", "hoanghamobile")
    q = "iphone 16 128gb"
    _map(tmp_path, monkeypatch, [{"query": q, "site": "mediamart", "url": "https://mediamart.vn/a", "price": 22_990_000},
                                 {"query": q, "site": "hoanghamobile", "url": "https://hoanghamobile.com/b",
                                  "price": 24_090_000}])
    now = {"mediamart": {"status": "out_of_stock"}, "hoanghamobile": {"status": "http_404"}}
    monkeypatch.setattr(pages, "read_page", lambda url, query, same, fetcher=None:
                        next(v for k, v in now.items() if k in url) | {"url": url})
    rows, status = pages.rows_for(q, None, shop.page_is_product)
    assert rows == []  # neither the out-of-stock page nor the 404 page gives a price, not even the map's old one
    data = pages.merge(shop.crawl(q), rows, status)
    assert not any(o["source"] == "websosanh" and o["seller"] == "mediamart.vn" for o in data["offers"])


def test_off_by_default_and_nothing_mapped_means_no_request(monkeypatch, tmp_path):
    assert not pages.enabled()  # ENABLE_RETAIL_PAGES unset
    switch_on(monkeypatch, "cellphones")
    _map(tmp_path, monkeypatch, [])
    assert pages.rows_for("iphone 16 128gb", None, shop.exact_variant) == ([], {"status": "no_data", "n": 0})


def test_the_chat_reads_retailer_pages_for_a_dataset_product(monkeypatch, tmp_path):
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    monkeypatch.delenv("ENABLE_LIVE_PRICES", raising=False)
    switch_on(monkeypatch, "viettelstore", "mediamart")
    q = "iphone 16 128gb"
    vts = "https://viettelstore.vn/dien-thoai/iphone-16-128gb-pid339614.html"
    mm = "https://mediamart.vn/smartphones/apple-iphone-16-128gb-hong"
    _map(tmp_path, monkeypatch, [{"query": q, "site": "viettelstore", "url": vts, "price": 21_990_000},
                                 {"query": q, "site": "mediamart", "url": mm, "price": 22_990_000}])
    read = {vts: 21_990_000, mm: 22_990_000}  # the two real page prices of 01/12
    monkeypatch.setattr(pages, "read_page", lambda u, query, same, fetcher=None: {
        "status": "ok", "price": read[u], "name": "iPhone 16 128GB", "url": u, "fetched_at": "2026-12-01T12:20:00"})
    lines = [json.loads(x) for x in TestClient(api.app).post(
        "/api/chat/stream", json={"session_id": "rt", "message": q, "persona": "nhanvien"}).text.splitlines() if x]
    assert any(x.get("progress", "").startswith("Đang đọc giá trên trang các chuỗi bán lẻ") for x in lines)
    card = next(m["card"] for m in lines if "card" in m)
    # websosanh's "mediamart.vn 18.990.000đ" is replaced by MediaMart's own page; Viettel Store's page price wins
    assert card["best"]["seller"] == "viettelstore.vn" and card["best"]["price"] == 21_990_000
    price = next(s for s in card["steps"] if s["key"] == "price")
    assert price["status"] == "pass" and any("Viettel Store, bot vừa mở lúc bạn hỏi" in e["value"]
                                             for e in price["evidence"])
    assert room.with_retail("not a dataset query", {"offers": []}) == {"offers": []}
