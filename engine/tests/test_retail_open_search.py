"""Open web search kept only on reviewed sellers of the product's category (retail/catalog.py open path, Khuy 01/12:
A+B). The search, the page reads and the review files are stubs written here: no network, no API call."""
import json

import pytest

from momo_agent.retail import candidates, catalog, pages, sellers, websearch
from test_retail_websearch import _on, response

HASAKI = "https://hasaki.vn/san-pham/nuoc-tay-trang-cocoon-chiet-xuat-bi-dao-lam-sach-da-500ml-91747.html"
PHARMA = "https://www.pharmacity.vn/nuoc-tay-trang-bi-dao-cocoon-500ml.html"
SHOPEE = "https://shopee.vn/nuoc-tay-trang-bi-dao-i.1.2"
UNKNOWN = "https://unknownshop.vn/nuoc-tay-trang-bi-dao-500ml"
Q = "nuoc tay trang bi dao cocoon 500ml"


def _seller(sid, host, tier="B"):
    return {"id": sid, "name": sid.title(), "domains": [host], "hosts": [host], "retailers_json_id": None,
            "legal_entity": {"name": sid, "tax_id": None}, "tier": tier, "verdict": "use_for_price",
            "robots": {"url": f"https://{host}/robots.txt", "summary": "ok"}, "terms": []}


@pytest.fixture
def reviewed(tmp_path, monkeypatch):
    d = tmp_path / "seller_review"
    d.mkdir()
    (d / "beauty.json").write_text(json.dumps({"category": "beauty", "sites": [
        _seller("hasaki", "hasaki.vn"), _seller("pharmacity", "pharmacity.vn", tier="A")]}), encoding="utf-8")
    monkeypatch.setattr(sellers, "REVIEW_DIR", d)
    monkeypatch.setenv("SELLER_CANDIDATES_PATH", str(tmp_path / "queue.jsonl"))
    sellers.reset()
    websearch.reset()
    _on(monkeypatch)  # no RETAILER_SITES list: it would switch the reviewed sellers off (final review 01/12)
    yield tmp_path
    sellers.reset()
    websearch.reset()


def _pages(monkeypatch, read):
    monkeypatch.setattr(pages, "read_page", lambda url, query, same, fetcher=None: {**read[url], "url": url})


def _queue(tmp_path):
    p = tmp_path / "queue.jsonl"
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def test_open_path_keeps_only_reviewed_sellers_of_the_category(reviewed, monkeypatch):
    monkeypatch.setattr(websearch, "_call", lambda q, d: response(HASAKI, SHOPEE, UNKNOWN))
    _pages(monkeypatch, {HASAKI: {"status": "ok", "price": 184_000, "name": "Nước Tẩy Trang Bí Đao Cocoon 500ml",
                                  "fetched_at": "2026-12-01T18:00:00"}})
    rows, st = catalog.rows_for(Q, "beauty", lambda q, n: True)
    assert [(r["seller"], r["price"]) for r in rows] == [("hasaki.vn", 184_000)]
    assert st["mode"] == "open" and st["sites"] == {"hasaki": "ok"}
    assert st["web_search"]["kept"] == 1 and st["web_search"]["unknown"] == 1


def test_only_a_tier_a_seller_counts_as_official(reviewed, monkeypatch):
    monkeypatch.setattr(websearch, "_call", lambda q, d: response(HASAKI, PHARMA))
    ok = {"status": "ok", "price": 240_000, "name": "x", "fetched_at": "2026-12-01T18:00:00"}
    _pages(monkeypatch, {HASAKI: ok, PHARMA: ok})
    rows, _ = catalog.rows_for(Q, "beauty", lambda q, n: True)
    assert {r["source"]: r["official"] for r in rows} == {"hasaki": False, "pharmacity": True}


def test_unknown_hosts_are_queued_marketplaces_are_not(reviewed, monkeypatch):
    monkeypatch.setattr(websearch, "_call", lambda q, d: response(SHOPEE, UNKNOWN, "https://vn.shp.ee/abc"))
    _pages(monkeypatch, {})
    catalog.rows_for(Q, "beauty", lambda q, n: True)
    lines = _queue(reviewed)
    assert [line["host"] for line in lines] == ["unknownshop.vn"]
    assert lines[0]["category"] == "beauty" and lines[0]["query"] == Q and lines[0]["seen_at"]


def test_only_marketplaces_in_results_gives_no_rows_and_no_error(reviewed, monkeypatch):
    monkeypatch.setattr(websearch, "_call", lambda q, d: response(SHOPEE, "https://www.lazada.vn/products/x.html"))
    _pages(monkeypatch, {})
    rows, st = catalog.rows_for(Q, "beauty", lambda q, n: True)
    assert rows == [] and st["web_search"]["kept"] == 0 and st["mode"] == "open"


def test_no_category_keeps_the_trusted_chain_path(reviewed, monkeypatch):
    calls = []
    monkeypatch.setattr(websearch, "_call", lambda q, d: calls.append(d) or response())
    catalog.rows_for("iphone 12 mini", None, lambda q, n: True)
    catalog.rows_for("iphone 12 mini", "other", lambda q, n: True)
    catalog.rows_for("iphone 12 mini", "phone", lambda q, n: True)  # tech keeps the chains' lists + domain search
    assert calls and all(d is not None for d in calls)  # allowed_domains search only, never the open one


def test_no_reviewed_seller_for_the_category_says_so(reviewed, monkeypatch):
    calls = []
    monkeypatch.setattr(websearch, "_call", lambda q, d: calls.append(d) or response(HASAKI))
    rows, st = catalog.rows_for("ta bobby size l", "grocery", lambda q, n: True)
    assert rows == [] and st["status"] == "no_sellers" and calls == []  # no paid search when nothing could be kept


def test_record_never_raises_on_an_unwritable_path(monkeypatch, tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    monkeypatch.setenv("SELLER_CANDIDATES_PATH", str(blocker / "q.jsonl"))  # a file where a folder should be
    candidates.record("a.vn", "beauty", "x")


def test_record_skips_marketplaces_and_their_subdomains(monkeypatch, tmp_path):
    monkeypatch.setenv("SELLER_CANDIDATES_PATH", str(tmp_path / "queue.jsonl"))
    for host in ("shopee.vn", "m.lazada.vn", "tiki.vn", "sendo.vn", "websosanh.vn", "a.vn"):
        candidates.record(host, "beauty", "x")
    assert [line["host"] for line in _queue(tmp_path)] == ["a.vn"]
