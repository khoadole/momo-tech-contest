"""Trusted retailer pages for products outside the 150-item list (retail/catalog.py, Khuy 01/12: searching only Shopee
and Lazada is not enough). The link lists are written here in the saved file format; the links are real ones from the
lists read on 01/12, but every page read is a stub: no network."""
import gzip
import json

from fastapi.testclient import TestClient

from momo_agent import api, live, memory, room, shop
from momo_agent.retail import catalog, pages
from test_retailers_support import switch_on

HH = "https://hoanghamobile.com"
MM = "https://mediamart.vn"
VTS = "https://viettelstore.vn"
FPT = "https://fptshop.com.vn"
LINKS = {  # real links of the 01/12 lists, a few per site
    "hoanghamobile": [f"{HH}/thay/man-hinh-gx-lcd-iphone-12-mini",
                      f"{HH}/pin/pin-iphone-12-mini-chinh-hang-pisen-dung-luong-chuan-2227mah",
                      f"{HH}/dien-thoai-di-dong/apple-iphone-12-mini-128gb-chinh-hang-vn-a",
                      f"{HH}/dien-thoai-di-dong/apple-iphone-12-mini-64gb-chinh-hang-vn-a",
                      f"{HH}/op-lung/galaxy-s24-fe-mint",
                      f"{HH}/dien-thoai/samsung-galaxy-s24-fe-8gb-128gb"],
    "mediamart": [f"{MM}/smartphones/apple-iphone-12-mini-128g-2020",
                  f"{MM}/smartphones/samsung-galaxy-s24-fe-5g-8-128g-s721b-blue"],
    "viettelstore": [f"{VTS}/thay-pin-dien-thoai/thay-pin-iphone-12-mini-chinh-hang-pisen-mt-i12-mini--pid348890.html"],
    "fptshop": [f"{FPT}/dien-thoai/samsung-galaxy-s24-fe"],
}


def _lists(tmp_path, monkeypatch, links=LINKS, read_at="2026-12-01T14:00:17"):
    d = tmp_path / "retail_catalog"
    d.mkdir()
    for site, urls in links.items():
        with gzip.open(d / f"{site}.txt.gz", "wt", encoding="utf-8") as f:
            f.write(json.dumps({"site": site, "read_at": read_at, "links": len(urls), "how": "test"}) + "\n")
            f.writelines(u + "\n" for u in urls)
    monkeypatch.setattr(catalog, "CATALOG_DIR", d)
    catalog._load.cache_clear()


def test_repairs_parts_and_cases_are_never_opened_but_the_phone_page_is():
    entries = [catalog.entry(u) for urls in LINKS.values() for u in urls]
    assert catalog.candidates("iphone 12 mini", entries, 9) == [  # shorter link first: the base page, not a bundle
        f"{MM}/smartphones/apple-iphone-12-mini-128g-2020",
        f"{HH}/dien-thoai-di-dong/apple-iphone-12-mini-64gb-chinh-hang-vn-a",
        f"{HH}/dien-thoai-di-dong/apple-iphone-12-mini-128gb-chinh-hang-vn-a"]
    # the case sits under /op-lung/, its last part alone ("galaxy-s24-fe-mint") looks like the phone
    assert f"{HH}/op-lung/galaxy-s24-fe-mint" not in catalog.candidates("samsung galaxy s24 fe", entries, 9)
    # the size the user asked for comes first
    assert catalog.candidates("iphone 12 mini 128gb", entries, 1) == [f"{MM}/smartphones/apple-iphone-12-mini-128g-2020"]


def test_a_word_the_user_typed_or_a_battery_size_later_in_the_link_keeps_the_page():
    monitor = catalog.entry("https://phongvu.vn/man-hinh-lg-27gp850-b-27-inch")
    assert catalog.candidates("màn hình lg 27gp850", [monitor]) == [monitor[0]]
    phone = catalog.entry(f"{HH}/dien-thoai/oppo-a5-pro-8gb-256gb-pin-6000mah")
    assert catalog.candidates("oppo a5 pro", [phone]) == [phone[0]]


def test_rows_say_what_each_site_gave_and_only_a_page_price_counts(monkeypatch, tmp_path):
    switch_on(monkeypatch, "hoanghamobile", "mediamart", "viettelstore", "fptshop")
    _lists(tmp_path, monkeypatch)
    opened = []

    def read(url, query, same, fetcher=None):
        opened.append(url)
        if "hoanghamobile" in url:
            return {"status": "out_of_stock", "url": url, "name": "Apple iPhone 12 mini"}
        return {"status": "ok", "url": url, "price": 9_990_000, "name": "Apple iPhone 12 mini 128GB",
                "fetched_at": "2026-12-01T14:30:00"}

    monkeypatch.setattr(pages, "read_page", read)
    rows, status = catalog.rows_for("iphone 12 mini", None, shop.page_is_product)
    assert [r["seller"] for r in rows] == ["mediamart.vn"] and rows[0]["price_from"] == "retailer_page"
    assert status["sites"] == {"hoanghamobile": "out_of_stock", "viettelstore": "no_page", "fptshop": "no_page",
                               "mediamart": "ok"}
    assert status["catalog_read_at"] == "2026-12-01T14:00:17"
    assert not any("thay" in u or "/pin/" in u for u in opened)  # a repair or part page is never requested
    assert len([u for u in opened if "hoanghamobile" in u]) == 1  # out of stock is an answer: no second page


def test_the_reason_names_what_each_retailer_page_said_when_nothing_matches():
    """Real run 01/12 14:09: for "iphone 12 mini" CellphoneS said out of stock and MediaMart's page was gone, but the
    reply only spoke of Shopee and Lazada."""
    case = {"id": "sp1", "source": "shopee", "name": "Ốp lưng iPhone 12 Mini da chống sốc", "price": 129_999,
            "seller": "shop A", "url": "https://shopee.vn/op-i.1.1"}
    card = shop.recommend({"query": "iphone 12 mini", "category": None, "offers": [case], "reviews": [],
                           "sources": {"shopee": {"status": "ok", "n": 1},
                                       "retail": {"status": "ok", "n": 0, "sites": {"cellphones": "out_of_stock",
                                                                                    "mediamart": "http_404",
                                                                                    "fptshop": "no_page"}}},
                           "fetched_at": None})
    assert card.verdict == "CHUA_DU_DU_LIEU"
    assert card.reasons[-1].endswith("Trang các chuỗi bán lẻ uy tín: CellphoneS (hết hàng), MediaMart (trang không "
                                     "còn), FPT Shop (không có trang bán mẫu này).")


def test_a_name_without_model_number_reads_no_retailer_page_and_a_reopened_session_keeps_the_rows(monkeypatch, tmp_path):
    switch_on(monkeypatch, "mediamart")
    _lists(tmp_path, monkeypatch, {"mediamart": [f"{MM}/may-giat/may-giat-lg-9kg-wfd9017dd",
                                                 f"{MM}/smartphones/apple-iphone-12-mini-128g-2020"]})
    opened = []
    monkeypatch.setattr(pages, "read_page", lambda url, query, same, fetcher=None: opened.append(url) or {
        "status": "ok", "url": url, "price": 9_990_000, "name": "Apple iPhone 12 mini 128GB",
        "fetched_at": "2026-12-01T14:30:00"})
    # 01/12: "máy giặt lg 9kg" matched 10 pages of different LG washers; the bot asks which model, so none is read
    assert not room._retail_lookup_ok("may giat lg 9kg") and opened == []
    # api._get_session rebuilds a saved session's data: an off-list product keeps its retailer rows
    data = room.with_retail("iphone 12 mini 128gb", live.only("iphone 12 mini 128gb", {}))
    assert [o["seller"] for o in data["offers"]] == ["mediamart.vn"] and len(opened) == 1


def test_off_by_default_and_no_lists_mean_no_request(monkeypatch, tmp_path):
    monkeypatch.setattr(pages, "read_page", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no request")))
    assert catalog.rows_for("iphone 12 mini", None, shop.page_is_product) == ([], {"status": "disabled", "n": 0})
    switch_on(monkeypatch, "mediamart")
    assert catalog.rows_for("iphone 12 mini", None, shop.page_is_product) == ([], {"status": "no_data", "n": 0})


def _chat(monkeypatch, tmp_path, message):
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    sid = f"cat-{tmp_path.name}"  # one session per test: the engine keeps sessions in memory between requests
    return [json.loads(x) for x in TestClient(api.app).post(
        "/api/chat/stream", json={"session_id": sid, "message": message, "persona": "nhanvien"}).text.splitlines() if x]


def test_an_off_list_phone_gets_a_card_from_a_retailer_page_when_the_marketplaces_show_only_cases(monkeypatch, tmp_path):
    """Khuy's 01/12 test: "iphone 12 mini" read 104 Shopee and Lazada listings, all cases and spare parts."""
    switch_on(monkeypatch, "hoanghamobile", "mediamart", "viettelstore", "fptshop")
    _lists(tmp_path, monkeypatch)
    monkeypatch.setenv("ENABLE_LIVE_PRICES", "1")
    monkeypatch.setenv("PRICE_SERVICE_URL", "http://127.0.0.1:8300")
    monkeypatch.setenv("PRICE_SERVICE_TOKEN", "test-token")
    case = {"source": "shopee", "id": "sp1", "name": "Ốp lưng iPhone 12 Mini da chống sốc", "price": 129_999,
            "seller": None, "official": False, "match_hint": None, "url": "https://shopee.vn/op-i.1.1",
            "fetched_at": "2026-12-01T14:30:00+07:00"}
    monkeypatch.setattr(live, "fetch", lambda text: {
        "query": "iphone 12 mini", "offers": [case], "reviews": [],
        "sources": {"shopee": {"status": "ok", "n": 1}, "lazada": {"status": "ok", "n": 0}}})
    monkeypatch.setattr(pages, "read_page", lambda url, query, same, fetcher=None: (
        {"status": "ok", "url": url, "price": 9_990_000, "name": "Apple iPhone 12 mini 128GB",
         "fetched_at": "2026-12-01T14:30:00"} if "mediamart" in url else {"status": "out_of_stock", "url": url}))
    lines = _chat(monkeypatch, tmp_path, "iphone 12 mini 128gb")
    assert any(x.get("progress", "").startswith("Đang đọc giá") for x in lines)
    card = next(m["card"] for m in lines if "card" in m)
    assert card["best"]["seller"] == "mediamart.vn" and card["best"]["price"] == 9_990_000
    src = next(s for s in card["steps"] if s["key"] == "sources")
    retail = next(e["value"] for e in src["evidence"] if e["label"] == "Trang các chuỗi bán lẻ")
    assert "Hoàng Hà Mobile: hết hàng" in retail and "Viettel Store: không có trang bán mẫu này" in retail


def test_an_off_list_product_no_retailer_sells_names_the_chains_it_looked_at(monkeypatch, tmp_path):
    switch_on(monkeypatch, "hoanghamobile", "mediamart", "viettelstore", "fptshop")
    _lists(tmp_path, monkeypatch)
    monkeypatch.delenv("ENABLE_LIVE_PRICES", raising=False)
    monkeypatch.setattr(pages, "read_page", lambda url, query, same, fetcher=None: {"status": "out_of_stock", "url": url})
    lines = _chat(monkeypatch, tmp_path, "iphone 12 mini")
    msg = next(m for m in lines if m.get("agent") == "advisor")
    said = " ".join([msg["headline"], *msg["points"]])
    assert "bản thử mới quét" not in said  # the old "only 150 items" answer, which hid that nothing else was asked
    assert "Mình cũng đã xem trang các chuỗi bán lẻ uy tín: " in said
    for part in ("Hoàng Hà Mobile (hết hàng)", "MediaMart (hết hàng)", "Viettel Store (không có trang bán mẫu này)",
                 "FPT Shop (không có trang bán mẫu này)"):
        assert part in said, part
    assert room._retail_rows("iphone 16 128gb")[1]["status"] in ("no_data", "ok")  # dataset products keep their map
