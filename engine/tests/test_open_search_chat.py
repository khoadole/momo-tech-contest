"""The open web search in the chat flow (room.py, Khuy 01/12 A+B): the intent carries the product category, non-tech
products without a model number are looked up on reviewed sellers, and Khuy's in-list Cocoon message is narrowed to
what he typed. Claude, the marketplaces and the seller pages are stubs: no network."""
import json

from fastapi.testclient import TestClient

from momo_agent import api, llm, memory, prompts, room, shop
from momo_agent.retail import catalog, pages
from momo_agent.retail.config import _site_from
from test_retailers_support import switch_on

KHUY = "Nước tẩy trang bí đao Cocoon tẩy sạch makeup & giảm dầu 500ml"  # Khuy's real message, 01/12
HASAKI = "https://hasaki.vn/san-pham/nuoc-tay-trang-bi-dao-cocoon-500ml.html"


def _intent(product_text, category):
    return {"intent": "product", "product_text": product_text, "payment": "unknown", "months": 1,
            "target_agent": "auto", "clarify": "", "action": "none", "rejected": [], "category": category}


def _claude(monkeypatch, intent=None):
    """Claude answers only the intent call (with `intent`); every other call falls back to the rules."""
    monkeypatch.setattr("momo_agent.llm._call", lambda system, user, schema=None, max_tokens=2000: (
        json.dumps(intent) if intent and schema is prompts.INTENT_SCHEMA else None))


def _seen_rows(monkeypatch, name="Nước tẩy trang Bí Đao Cocoon 500ml", price=184_000):
    """catalog.rows_for stub: records its arguments, answers one Hasaki row."""
    seen = []
    site = _site_from({"id": "hasaki", "hosts": ["hasaki.vn"], "verdict": "use_for_price"})

    def rows_for(query, category, same):
        seen.append((query, category, same))
        row = pages.offer_row(site, query, category, {"url": HASAKI, "price": price, "name": name,
                                                      "fetched_at": "2026-12-01T18:00:00"}, live=True)
        return [row], {"status": "ok", "n": 1, "sites": {"hasaki": "ok"}, "mode": "open"}
    monkeypatch.setattr(catalog, "rows_for", rows_for)
    return seen


def _chat(monkeypatch, tmp_path, message):
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.delenv("ENABLE_LIVE_PRICES", raising=False)
    sid = f"open-{tmp_path.name}"
    lines = [json.loads(x) for x in TestClient(api.app).post(
        "/api/chat/stream", json={"session_id": sid, "message": message, "persona": "nhanvien"}).text.splitlines() if x]
    return lines, api.SESSIONS.get(sid, {})


def test_rule_fallback_intent_has_category_other():
    assert llm._intent("product")["category"] == "other"


def test_the_intent_schema_asks_for_one_of_the_ten_categories_or_other():
    assert prompts.INTENT_SCHEMA["properties"]["category"]["enum"][-1] == "other"
    assert "category" in prompts.INTENT_SCHEMA["required"]


def test_non_tech_names_need_no_model_number_tech_names_still_do(monkeypatch):
    switch_on(monkeypatch, "cellphones")
    assert room._retail_lookup_ok("nuoc tay trang garnier micellar 400ml", "beauty")
    assert not room._retail_lookup_ok("may giat lg 9kg", "home")
    assert not room._retail_lookup_ok("nuoc tay trang garnier micellar 400ml", None)


def test_offlist_beauty_product_reads_reviewed_sellers_and_keeps_category_none(monkeypatch, tmp_path):
    switch_on(monkeypatch, "cellphones")
    text = "nước tẩy trang garnier micellar 400ml"
    assert shop.resolve(text) is None and not shop.model_numbers(shop.product_words(text))
    _claude(monkeypatch, _intent(text, "beauty"))
    seen = _seen_rows(monkeypatch, name="Nước tẩy trang Garnier Micellar 400ml", price=159_000)
    lines, session = _chat(monkeypatch, tmp_path, text)
    assert seen and seen[0][0] == shop.product_words(text) and seen[0][1] == "beauty"
    assert seen[0][2] is shop.page_is_named_product
    assert session["data"].get("category") is None  # else "Tìm mẫu rẻ hơn" lists the whole beauty dataset
    card = next(m["card"] for m in lines if "card" in m)
    assert card["best"]["seller"] == "hasaki.vn" and card["best"]["price"] == 159_000


def test_offlist_phone_without_model_number_reads_no_seller_page(monkeypatch, tmp_path):
    switch_on(monkeypatch, "cellphones")
    _claude(monkeypatch, _intent("điện thoại samsung", "phone"))
    seen = _seen_rows(monkeypatch)
    _chat(monkeypatch, tmp_path, "điện thoại samsung")
    assert seen == []


def test_inlist_cocoon_message_uses_typed_words_and_drops_other_lines(monkeypatch, tmp_path):
    switch_on(monkeypatch, "cellphones")
    _claude(monkeypatch)  # the first message names a dataset product: the fast path, no Claude call
    seen = _seen_rows(monkeypatch)
    lines, session = _chat(monkeypatch, tmp_path, KHUY)
    assert session["query"] == "nuoc tay trang cocoon"
    assert seen and seen[0][0] == shop.product_words(KHUY) and seen[0][1] == "beauty"
    names = [o["name"].lower() for o in session["data"]["offers"]]
    assert names and not any("hoa hồng" in n or "140ml" in n for n in names)
    assert any(o["seller"] == "hasaki.vn" for o in session["data"]["offers"])
