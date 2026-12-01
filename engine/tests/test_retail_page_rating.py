"""Rating, review count and the seller's return/warranty policy on page offers (retail/pages.py, open web search of
01/12). The page is the saved Hoàng Hà WH-1000XM5 fixture with an AggregateRating added; no network."""
import json

from momo_agent import shop
from momo_agent.retail import pages, sellers
from momo_agent.retail.config import _site_from
from test_retailers_support import HH_WH5, FakeTransport, fixture, make_fetcher, robots_routes, switch_on


def _page_with_rating(value, count):
    html = fixture("page_hoangha_wh1000xm5.html")
    rating = f'"aggregateRating": {{"@type": "AggregateRating", "ratingValue": "{value}", "reviewCount": "{count}"}}, '
    return html.replace('"@type": "Product"', rating + '"@type": "Product"', 1)


def _read(monkeypatch, html):
    switch_on(monkeypatch, "hoanghamobile")
    t = FakeTransport({**robots_routes(), HH_WH5: html})
    return pages.read_page(HH_WH5, "sony wh-1000xm5", shop.exact_variant, fetcher=make_fetcher(t))


def test_rating_on_the_page_reaches_the_offer_row(monkeypatch):
    page = _read(monkeypatch, _page_with_rating(4.8, 120))
    assert page["status"] == "ok" and (page["rating"], page["review_count"]) == (4.8, 120)
    site = _site_from({"id": "hoanghamobile", "hosts": ["hoanghamobile.com"], "verdict": "use_for_price"})
    row = pages.offer_row(site, "sony wh-1000xm5", None, page, live=True, with_rating=True)
    assert (row["rating"], row["review_count"]) == (4.8, 120)


def test_store_wide_review_count_is_dropped(monkeypatch):
    page = _read(monkeypatch, _page_with_rating(4.4, 136_723))  # pharmacity.vn's count on a product page, 01/12
    assert page["rating"] == 4.4 and page["review_count"] is None


def test_a_page_without_rating_gives_none(monkeypatch):
    page = _read(monkeypatch, fixture("page_hoangha_wh1000xm5.html"))
    assert page["status"] == "ok" and page["rating"] is None and page["review_count"] is None


def test_seller_warranty_policy_is_on_the_row(tmp_path, monkeypatch):
    d = tmp_path / "seller_review"
    d.mkdir()
    policy = {"url": "https://hotro.hasaki.vn/doi-tra-hoan-tien.html",
              "quote": "Hasaki.vn nhận đổi trả sản phẩm cho khách hàng trong vòng 30 ngày"}
    (d / "beauty.json").write_text(json.dumps({"category": "beauty", "sites": [{
        "id": "hasaki", "hosts": ["hasaki.vn"], "verdict": "use_for_price", "tier": "B",
        "warranty_policy": policy}]}), encoding="utf-8")
    monkeypatch.setattr(sellers, "REVIEW_DIR", d)
    sellers.reset()
    site = sellers.site_for("https://hasaki.vn/san-pham/x.html", "beauty")
    ok = {"status": "ok", "url": "https://hasaki.vn/san-pham/x.html", "price": 184_000, "name": "x",
          "fetched_at": "2026-12-01T18:00:00"}
    assert pages.offer_row(site, "x", "beauty", ok, live=True)["warranty_policy"] == policy
    sellers.reset()
