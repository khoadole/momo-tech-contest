"""Every web search and page read is saved in a database and loaded from it instead of searching again (Khuy 01/12:
"mỗi lần chạy đều phải lưu lại database. Nếu như đã có trong database rồi thì nên load lại từ trên đó chứ không nên
search thêm"). Each test has its own database (conftest.py); no network, no API call."""
from datetime import datetime, timedelta

from momo_agent import evidence, shop
from momo_agent.retail import pages, store, websearch
from test_retail_page_rating import _page_with_rating
from test_retail_websearch import _on, response
from test_retailers_support import HH_WH5, FakeTransport, fixture, make_fetcher, robots_routes, switch_on


def _calls(monkeypatch, *urls, error=None):
    calls = []
    monkeypatch.setattr(websearch, "_call", lambda q, d: calls.append((q, d)) or response(*urls, error=error))
    return calls


def test_an_open_search_is_saved_and_never_paid_twice_even_after_a_restart(monkeypatch):
    _on(monkeypatch)
    calls = _calls(monkeypatch, "https://a.vn/p", "https://b.vn/q")
    first, st1 = websearch.search_open("kem chong nang x 50ml")
    websearch.reset()  # a restart: the in-memory cache is gone, the database is not
    again, st2 = websearch.search_open("kem chong nang x 50ml")
    assert len(calls) == 1 and again == first == ["https://a.vn/p", "https://b.vn/q"]
    assert st1["status"] == "ok" and st2["status"] == "stored" and st2["searched_at"]


def test_the_chain_search_is_saved_too(monkeypatch):
    _on(monkeypatch, "cellphones")
    calls = _calls(monkeypatch, "https://cellphones.com.vn/iphone-16e.html")
    websearch.search("iphone 16e", ["cellphones.com.vn"])
    websearch.reset()
    links, st = websearch.search("iphone 16e", ["cellphones.com.vn"])
    assert len(calls) == 1 and st["status"] == "stored" and links == ["https://cellphones.com.vn/iphone-16e.html"]


def test_a_failed_search_is_not_saved(monkeypatch):
    _on(monkeypatch)
    calls = _calls(monkeypatch, error="unavailable")
    websearch.search_open("x")
    websearch.reset()
    websearch.search_open("x")
    assert len(calls) == 2


def _read(monkeypatch, routes):
    switch_on(monkeypatch, "hoanghamobile")
    t = FakeTransport({**robots_routes(), **routes})
    page = pages.read_page(HH_WH5, "sony wh-1000xm5", shop.exact_variant, fetcher=make_fetcher(t))
    return page, t


def test_a_page_read_is_saved_and_reused_within_6_hours(monkeypatch):
    first, t1 = _read(monkeypatch, {HH_WH5: fixture("page_hoangha_wh1000xm5.html")})
    again, t2 = _read(monkeypatch, {})  # a new fetcher (a restart) that knows no page: any request would fail
    assert first["status"] == again["status"] == "ok" and again["price"] == first["price"]
    assert again["from_store"] and not any(HH_WH5 in str(r.url) for r in t2.requests)


def test_an_old_page_read_is_read_again(monkeypatch):
    old = (datetime.now() - timedelta(hours=7)).isoformat(timespec="seconds")
    store.put_page(HH_WH5, "sony wh-1000xm5", "exact_variant", {"status": "ok", "price": 1, "url": HH_WH5}, read_at=old)
    page, t = _read(monkeypatch, {HH_WH5: _page_with_rating(4.8, 120)})
    assert page["price"] != 1 and not page.get("from_store")


def test_a_blocked_read_gives_the_last_saved_result_with_its_date(monkeypatch):
    old = (datetime.now() - timedelta(hours=7)).isoformat(timespec="seconds")
    saved = {"status": "ok", "price": 6_490_000, "url": HH_WH5, "name": "Sony WH-1000XM5", "fetched_at": old}
    store.put_page(HH_WH5, "sony wh-1000xm5", "exact_variant", saved, read_at=old)
    page, _ = _read(monkeypatch, {HH_WH5: fixture("page_challenge.html")})
    assert page["status"] == "ok" and page["price"] == 6_490_000 and page["stale"] and page["fetched_at"] == old


def test_unknown_seller_sightings_are_counted_once_per_host_and_category():
    store.record_candidate("a.vn", "beauty", "x")
    store.record_candidate("a.vn", "beauty", "y")
    store.record_candidate("a.vn", "grocery", "z")
    got = {(c["host"], c["category"]): c for c in store.candidates()}
    assert got[("a.vn", "beauty")]["seen"] == 2 and got[("a.vn", "beauty")]["last_query"] == "y"
    assert got[("a.vn", "grocery")]["seen"] == 1


def test_the_card_says_a_stored_search_was_used():
    w = {"status": "stored", "results": 10, "kept": 2, "unknown": 1, "searched_at": "2026-12-01T18:00:00"}
    assert evidence.websearch_vi(w) == ("tìm trên web: 10 kết quả, giữ 2 trang của nơi bán đã kiểm cho nhóm hàng "
                                        "này (kết quả tìm đã lưu lúc 18:00 01/12)")


def test_a_broken_database_path_never_breaks_a_search(monkeypatch, tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setenv("RETAIL_DB_PATH", str(blocker / "retail.db"))
    _on(monkeypatch)
    _calls(monkeypatch, "https://a.vn/p")
    assert websearch.search_open("x")[0] == ["https://a.vn/p"]


def test_after_a_restart_the_saved_chain_search_still_reaches_sites_without_a_saved_list(monkeypatch, tmp_path):
    from momo_agent.retail import catalog
    from test_retail_catalog import _lists
    from test_retail_websearch import CPS, DMX
    _on(monkeypatch, "dienmayxanh", "cellphones")
    _lists(tmp_path, monkeypatch, {"mediamart": []})
    calls = _calls(monkeypatch, CPS, DMX)
    monkeypatch.setattr(pages, "read_page", lambda url, query, same, fetcher=None: {
        "status": "ok", "url": url, "price": 12_990_000, "name": "iPhone 16e 128GB", "fetched_at": "2026-12-01T16:00:00"})
    catalog.rows_for("iphone 16e", None, shop.page_is_product)
    websearch.reset()
    rows, st = catalog.rows_for("iphone 16e", None, shop.page_is_product)
    assert len(calls) == 1 and st["web_search"]["status"] == "stored" and "dienmayxanh" in st["sites"]


def test_the_minh_bach_page_says_what_the_database_keeps(monkeypatch):
    from momo_agent import about
    _on(monkeypatch)
    notes = " ".join(about._retail_notes())
    assert "lưu vào cơ sở dữ liệu" in notes and "không tìm lại" in notes
    stored = " ".join(about._privacy()["stored"])
    assert "kho riêng" in stored and "câu tìm" in stored and ".db" not in stored
