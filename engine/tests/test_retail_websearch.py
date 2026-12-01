"""Claude web search for trusted retailer pages (retail/websearch.py, Khuy 01/12). The API call is stubbed (`_call`)
with responses in the documented shape (web search tool page, read 01/12); no test calls the API."""
from momo_agent import about, evidence, shop
from momo_agent.retail import catalog, pages, websearch
from test_retail_catalog import _lists
from test_retailers_support import switch_on

DMX = "https://www.dienmayxanh.com/dien-thoai/iphone-16e"
CPS = "https://cellphones.com.vn/iphone-16e.html"


def response(*urls, error=None, searches=1):
    """A Messages API response: Claude's search, then its results (or an error object), then a short text."""
    content = ({"type": "web_search_tool_result_error", "error_code": error} if error else
               [{"type": "web_search_result", "url": u, "title": "t", "page_age": None, "encrypted_content": "x"}
                for u in urls])
    return {"content": [{"type": "server_tool_use", "id": "srvtoolu_1", "name": "web_search",
                         "input": {"query": "iphone 16e"}},
                        {"type": "web_search_tool_result", "tool_use_id": "srvtoolu_1", "content": content},
                        {"type": "text", "text": "Mình đã tìm xong."}],
            "usage": {"input_tokens": 5200, "output_tokens": 80, "server_tool_use": {"web_search_requests": searches}}}


def _on(monkeypatch, *sites):
    switch_on(monkeypatch, *sites)
    monkeypatch.setenv("ENABLE_WEB_SEARCH", "1")
    monkeypatch.setattr("momo_agent.llm.status", lambda: {"enabled": True, "model": "claude-haiku-5-5"})


def test_only_result_urls_on_switched_on_trusted_product_pages_are_kept(monkeypatch):
    switch_on(monkeypatch, "dienmayxanh", "cellphones")
    urls, errors = websearch.result_urls(response(DMX + "#danh-gia", "https://cellphones.com.vn/mobile/apple.html",
                                                  "https://didongviet.vn/dien-thoai/iphone-16e.html", CPS, CPS)["content"])
    assert errors == [] and len(urls) == 5
    assert websearch.retailer_links(urls) == [DMX, CPS]
    assert websearch.result_urls(response(error="too_many_requests")["content"]) == ([], ["too_many_requests"])


def test_off_unless_switched_on_and_never_a_call_then(monkeypatch):
    monkeypatch.setattr(websearch, "_call", lambda q, d: (_ for _ in ()).throw(AssertionError("no API call")))
    assert websearch.search("iphone 16e", ["cellphones.com.vn"]) == ([], {"status": "disabled", "links": 0})


def test_one_call_is_cached_errors_are_statuses_and_calls_per_hour_are_capped(monkeypatch):
    _on(monkeypatch, "dienmayxanh", "cellphones")
    sent = []
    monkeypatch.setattr(websearch, "_call", lambda q, d: sent.append((q, d)) or response(CPS, DMX))
    links, st = websearch.search("iphone 16e", ["dienmayxanh.com", "cellphones.com.vn"])
    assert links == [CPS, DMX] and st["status"] == "ok" and st["searches"] == 1 and st["results"] == 2
    assert sent == [("iphone 16e", ["dienmayxanh.com", "cellphones.com.vn"])]
    assert websearch.search("iphone 16e", ["dienmayxanh.com", "cellphones.com.vn"])[1]["status"] == "cached"
    assert len(sent) == 1

    monkeypatch.setattr(websearch, "_call", lambda q, d: response(error="unavailable"))
    assert websearch.search("galaxy s24 fe", ["x"]) == ([], {"status": "error", "links": 0, "note": "unavailable"})

    def down(q, d):
        raise TimeoutError("30 s")

    monkeypatch.setattr(websearch, "_call", down)
    assert websearch.search("oppo reno13 f", ["x"])[1] == {"status": "error", "links": 0, "note": "TimeoutError"}

    websearch.reset()
    monkeypatch.setattr(websearch, "SEARCHES_PER_HOUR", 1)
    monkeypatch.setattr(websearch, "_call", lambda q, d: response())
    assert [websearch.search(f"q{i}", ["x"])[1]["status"] for i in range(2)] == ["ok", "rate_limited"]


def test_search_links_reach_a_site_with_no_saved_list_and_the_card_says_so(monkeypatch, tmp_path):
    _on(monkeypatch, "dienmayxanh", "cellphones", "mediamart")
    _lists(tmp_path, monkeypatch, {"mediamart": ["https://mediamart.vn/smartphones/apple-iphone-12-mini-128g-2020"]})
    monkeypatch.setattr(websearch, "_call", lambda q, d: response(CPS, DMX))
    read = {DMX: {"status": "ok", "price": 12_990_000, "name": "iPhone 16e 128GB", "fetched_at": "2026-12-01T16:00:00"},
            CPS: {"status": "out_of_stock", "name": "iPhone 16e"}}
    monkeypatch.setattr(pages, "read_page", lambda url, query, same, fetcher=None: {**read[url], "url": url})
    rows, status = catalog.rows_for("iphone 16e", None, shop.page_is_product)
    assert [(r["seller"], r["price"]) for r in rows] == [("dienmayxanh.com", 12_990_000)]
    assert status["sites"] == {"dienmayxanh": "ok", "cellphones": "out_of_stock", "mediamart": "no_page"}
    assert status["web_search"]["status"] == "ok" and status["web_search"]["links"] == 2
    data = pages.merge({"query": "iphone 16e", "category": None, "offers": [], "reviews": [], "sources": {},
                        "fetched_at": None}, rows, status)
    src = evidence.sources_step(data)
    assert any("tìm trên web: 2 trang của các chuỗi bán lẻ" in e["value"] for e in src["evidence"])


def test_the_minh_bach_page_says_what_the_search_is_used_for(monkeypatch):
    _on(monkeypatch, "cellphones")
    notes = " ".join(about._retail_notes())
    assert "công cụ tìm kiếm của Claude" in notes and "không lấy giá trong đoạn trích" in notes
    assert any(s["to"] == "Anthropic (công cụ tìm web của Claude)" for s in about._privacy()["sent"])
    monkeypatch.delenv("ENABLE_WEB_SEARCH")
    assert "công cụ tìm kiếm của Claude" not in " ".join(about._retail_notes())
