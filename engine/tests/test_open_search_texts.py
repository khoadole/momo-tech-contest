"""What the card and the Minh bạch page say about the open web search on reviewed sellers (Khuy 01/12, A+B)."""
from momo_agent import about, evidence
from test_retail_websearch import _on


def test_evidence_says_how_many_results_were_kept():
    w = {"status": "ok", "results": 10, "kept": 2, "unknown": 5}
    assert evidence.websearch_vi(w) == "tìm trên web: 10 kết quả, giữ 2 trang của nơi bán đã kiểm cho nhóm hàng này"


def test_evidence_says_when_no_result_was_a_reviewed_seller():
    w = {"status": "cached", "results": 7, "kept": 0, "unknown": 3}
    assert evidence.websearch_vi(w) == ("tìm trên web: 7 kết quả, chưa có trang nào của nơi bán đã kiểm cho nhóm hàng "
                                        "này")


def test_the_chain_search_wording_is_unchanged():
    assert evidence.websearch_vi({"status": "ok", "links": 2}) == "tìm trên web: 2 trang của các chuỗi bán lẻ"


def test_about_names_the_search_model_and_the_reviewed_list(monkeypatch):
    _on(monkeypatch, "cellphones")
    monkeypatch.delenv("WEB_SEARCH_MODEL", raising=False)
    notes = " ".join(about._retail_notes())
    assert "claude-haiku-5-5" in notes and "Claude kiểm trước" in notes and "dataset/" not in notes
    assert "mỹ phẩm, sức khoẻ, tạp hoá, thời trang" in notes
