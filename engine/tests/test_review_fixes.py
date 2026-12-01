"""Fixes from the final review of the open web search branch (01/12). Each test reproduces one finding."""
import json

import pytest
from fastapi.testclient import TestClient

from momo_agent import api, evidence, live, memory, shop
from momo_agent.retail import catalog, pages, sellers, websearch
from momo_agent.retail.config import _site_from
from test_open_search_chat import KHUY, _chat, _claude, _intent
from test_retail_websearch import _on, response
from test_retailers_support import switch_on

PHARMA_TITLE = "Nước tẩy trang Bí đao Cocoon làm sạch sâu và giảm mụn (Chai 500ml)"


def _seller(sid, host, tier="B", name=None, **extra):
    return {"id": sid, "name": name or sid.title(), "domains": [host], "hosts": [host], "verdict": "use_for_price",
            "tier": tier, "legal_entity": {"name": sid}, "robots": {"url": f"https://{host}/robots.txt"}, **extra}


@pytest.fixture
def reviewed(tmp_path, monkeypatch):
    d = tmp_path / "seller_review"
    d.mkdir()
    (d / "beauty.json").write_text(json.dumps({"category": "beauty", "sites": [
        _seller("cocolux", "cocolux.com", name="Cocolux")]}), encoding="utf-8")
    monkeypatch.setattr(sellers, "REVIEW_DIR", d)
    monkeypatch.setenv("SELLER_CANDIDATES_PATH", str(tmp_path / "queue.jsonl"))
    sellers.reset()
    websearch.reset()
    yield d
    sellers.reset()
    websearch.reset()


# Critical 1: narrowing a dataset product must never empty its card (flags off: base kept all 52 offers)
@pytest.mark.parametrize("message", ["nước tẩy trang cocoon 140ml", "tã bobby giá rẻ"])
def test_narrowing_never_empties_a_dataset_card(monkeypatch, tmp_path, message):
    _claude(monkeypatch)
    _, session = _chat(monkeypatch, tmp_path, message)
    assert session.get("query") and session["data"]["offers"]


# Important 3: off-list non-tech marketplace rows go through the same-product rule
def test_offlist_non_tech_marketplace_rows_drop_bundles(monkeypatch, tmp_path):
    text = "nước tẩy trang garnier micellar 400ml"
    _claude(monkeypatch, _intent(text, "beauty"))
    monkeypatch.setenv("ENABLE_LIVE_PRICES", "1")
    monkeypatch.setenv("PRICE_SERVICE_URL", "http://127.0.0.1:8300")
    monkeypatch.setenv("PRICE_SERVICE_TOKEN", "t")

    def row(i, name, price):
        return {"source": "shopee", "id": f"sp{i}", "name": name, "price": price, "seller": None, "official": False,
                "match_hint": None, "url": f"https://shopee.vn/x-i.1.{i}", "fetched_at": "2026-12-01T18:00:00+07:00"}
    monkeypatch.setattr(live, "fetch", lambda t: {"query": text, "reviews": [], "offers": [
        row(1, "Combo 2 Nước tẩy trang Garnier Micellar 400ml", 199_000),
        row(2, "Bộ đôi Nước tẩy trang Garnier Micellar 400ml", 189_000),
        row(3, "Nước tẩy trang Garnier Micellar Water 400ml", 159_000)],
        "sources": {"shopee": {"status": "ok", "n": 3}, "lazada": {"status": "ok", "n": 0}}})
    monkeypatch.delenv("ENABLE_RETAIL_PAGES", raising=False)
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    sid = f"bundles-{tmp_path.name}"
    TestClient(api.app).post("/api/chat/stream", json={"session_id": sid, "message": text, "persona": "nhanvien"})
    assert [o["name"] for o in api.SESSIONS[sid]["data"]["offers"]] == ["Nước tẩy trang Garnier Micellar Water 400ml"]


# Important 4: a word before a size is not a model code when the word is a common word ("dầu 500ml")
def test_match_accepts_pharmacitys_title_for_khuys_message():
    assert shop.match(shop.product_words(KHUY), PHARMA_TITLE) == "SAME"
    assert shop.match("may giat lg 9kg", "Máy giặt LG Inverter 9kg") == "SAME"
    assert shop.match("may giat lg 9kg", "Máy giặt Samsung 9kg") == "DIFFERENT"


# Important 5: a wrong-shaped review file is skipped and never breaks the chains' fetcher
def test_wrong_shaped_review_files_are_skipped(reviewed):
    (reviewed / "health.json").write_text(json.dumps([{"id": "x"}]), encoding="utf-8")
    (reviewed / "grocery.json").write_text(json.dumps({"category": "grocery", "sites": [
        "not a dict", {**_seller("bad", "bad.vn"), "robots": "ok"}, _seller("concung", "concung.com")]}),
        encoding="utf-8")
    sellers.reset()
    got = sellers.sellers_by_category(reviewed)
    assert [s.id for s in got["grocery"]] == ["concung"] and "health" not in got
    assert "dienmayxanh" in sellers.fetch_config().sites and sellers.warranty_policy("concung") is None


# Important 6: RETAILER_SITES switching sellers off means no paid search
def test_retailer_sites_env_without_sellers_makes_no_search(reviewed, monkeypatch):
    _on(monkeypatch, "cellphones")
    calls = []
    monkeypatch.setattr(websearch, "_call", lambda q, d: calls.append(d) or response())
    rows, st = catalog.rows_for("nuoc tay trang x 500ml", "beauty", shop.page_is_named_product)
    assert rows == [] and st["status"] == "no_sellers" and calls == []


# Important 7: the card says what the open search did, with seller names
def test_sources_step_tells_the_open_search_result_and_names_sellers(reviewed):
    base = {"query": "x", "category": None, "offers": [], "reviews": [], "fetched_at": None}
    none_kept = {"status": "ok", "n": 0, "sites": {}, "mode": "open",
                 "web_search": {"status": "ok", "results": 10, "kept": 0, "unknown": 9}}
    value = next(e["value"] for e in evidence.sources_step({**base, "sources": {"retail": none_kept}})["evidence"])
    assert "10 kết quả, chưa có trang nào của nơi bán đã kiểm" in value
    one = {**none_kept, "sites": {"cocolux": "no_product"}, "web_search": {**none_kept["web_search"], "kept": 1}}
    value = next(e["value"] for e in evidence.sources_step({**base, "sources": {"retail": one}})["evidence"])
    assert "Cocolux" in value and "cocolux:" not in value
    no_sellers = {"status": "no_sellers", "n": 0, "mode": "open"}
    value = next(e["value"] for e in evidence.sources_step({**base, "sources": {"retail": no_sellers}})["evidence"])
    assert value == "chưa có nơi bán nào được kiểm cho nhóm hàng này"


# Important 8: a tier B reviewed seller ranks as a trusted seller, not as unknown
def test_tier_b_reviewed_seller_is_trusted(reviewed, monkeypatch):
    _on(monkeypatch)
    url = "https://cocolux.com/nuoc-tay-trang-x-500ml.html"
    monkeypatch.setattr(websearch, "_call", lambda q, d: response(url))
    monkeypatch.setattr(pages, "read_page", lambda u, q, same, fetcher=None: {
        "status": "ok", "url": u, "price": 150_000, "name": "x", "fetched_at": "2026-12-01T18:00:00"})
    rows, _ = catalog.rows_for("nuoc tay trang x 500ml", "beauty", lambda q, n: True)
    assert shop.seller_tier(shop.is_official(rows[0]), shop.seller_trust(rows[0])) == 1


# Regraded minor: ratings reach rows of reviewed sellers only; chain rows stay as before the branch
def test_chain_rows_keep_no_rating_open_rows_carry_it(reviewed, monkeypatch):
    page = {"status": "ok", "url": "https://hoanghamobile.com/x", "price": 1, "name": "x", "rating": 4.8,
            "review_count": 120, "fetched_at": "2026-12-01T18:00:00"}
    chain = _site_from({"id": "hoanghamobile", "hosts": ["hoanghamobile.com"], "verdict": "use_for_price"})
    assert pages.offer_row(chain, "x", None, page, live=True)["rating"] is None
    _on(monkeypatch)
    url = "https://cocolux.com/x-500ml.html"
    monkeypatch.setattr(websearch, "_call", lambda q, d: response(url))
    monkeypatch.setattr(pages, "read_page", lambda u, q, same, fetcher=None: {**page, "url": u})
    rows, _ = catalog.rows_for("x 500ml", "beauty", lambda q, n: True)
    assert (rows[0]["rating"], rows[0]["review_count"]) == (4.8, 120)


# Real run 01/12 after the fix pass: Skin1004 searched the web, kept no reviewed seller, yet the reply said
# "(bản thử mới quét 150 món)" as if nothing had been asked
def test_not_found_reply_says_what_the_open_search_did(reviewed):
    from momo_agent import room
    open_none = {"status": "ok", "n": 0, "sites": {}, "mode": "open",
                 "web_search": {"status": "ok", "results": 10, "kept": 0, "unknown": 9}}
    said = room._retail_checked_vi(open_none)
    assert said and "10 kết quả, chưa có trang nào của nơi bán đã kiểm" in said
    open_read = {**open_none, "sites": {"cocolux": "no_product"}, "web_search": {**open_none["web_search"], "kept": 1}}
    assert "Cocolux" in room._retail_checked_vi(open_read)
    assert "chưa có nơi bán nào được kiểm" in room._retail_checked_vi({"status": "no_sellers", "n": 0, "mode": "open"})
