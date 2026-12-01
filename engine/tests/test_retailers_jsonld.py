"""app/sources/retailers/jsonld.py on hand-made fixtures. Pure functions, no network."""
from __future__ import annotations

from momo_agent.retail.jsonld import (
    excerpt_around,
    parse_page,
    price_in_text,
    price_value,
    verified_offers,
    visible_text,
)
from test_retailers_support import (  # noqa: F401
    DMX_PAGE,
    FPT_PAGE,
    HH_GONE,
    MM_PAGE,
    VTS_PAGE,
    clean_retailer_env,
    fixture,
)


def test_single_offer_page():
    page = parse_page(fixture("page_fpt_iphone16promax.html"), FPT_PAGE)
    main = page.main
    assert main is not None and main.source == "json-ld" and page.main_reason == "only_product"
    assert main.name == "iPhone 16 Pro Max 256GB" and main.brand == "Apple"
    assert [(o.price, o.currency, o.availability) for o in main.offers] == [(29990000, "VND", "InStock")]
    assert main.rating is not None and (main.rating.value, main.rating.count) == (4.9, 83)
    ok, missing = verified_offers(main, page.visible_text)
    assert [o.price for o in ok] == [29990000] and missing == []


def test_four_offers_two_prices_and_review_count_not_rating_count():
    page = parse_page(fixture("page_dmx_iphone16promax.html"), DMX_PAGE)
    main = page.main
    assert len(main.offers) == 4
    assert sorted({o.price for o in main.offers}) == [30590000, 32990000]   # "32990000.0" read as 32990000
    assert [o.name for o in main.offers][0] == "iPhone 16 Pro Max 256GB"
    assert main.offers[0].url == DMX_PAGE and main.offers[1].url is None
    assert main.rating.count == 64                       # reviewCount, never ratingCount 312639
    assert len(main.reviews) == 5 and main.reviews[0].author == "Trần Thị Mai"


def test_unusable_rating_scale_is_dropped():
    page = parse_page(fixture("page_viettel_iphone17promax.html"), VTS_PAGE)
    assert page.main.rating is None and "rating_scale_not_usable" in page.main.problems
    assert [o.price for o in page.main.offers] == [34990000]


def test_price_only_in_data_or_scripts_is_not_trusted():
    page = parse_page(fixture("page_price_only_in_script.html"), FPT_PAGE)
    assert [o.price for o in page.main.offers] == [29990000]
    ok, missing = verified_offers(page.main, page.visible_text)
    assert ok == [] and [o.price for o in missing] == [29990000]
    assert "29.990.000" not in page.visible_text and "Liên hệ" in page.visible_text


def test_visible_text_skips_head_scripts_and_json_ld():
    text = visible_text(fixture("page_dmx_iphone16promax.html"))
    assert "35.990.000" not in text            # only in an inline script
    assert "Điện Máy Xanh" not in text          # only in <title>
    assert "reviewBody" not in text and "30.590.000₫" in text and "Tạm hết hàng" in text


def test_unclosed_head_still_shows_the_body():
    html = "<html><head><title>T</title><script>var p='1.000.000';</script><body><p>Giá 2.000.000₫</p></body></html>"
    text = visible_text(html)
    assert "2.000.000₫" in text and "1.000.000" not in text and "T" not in text.split()


def test_discontinued_page_has_a_product_without_offers():
    page = parse_page(fixture("page_hoangha_discontinued.html"), HH_GONE)
    assert page.main is not None and page.main.offers == [] and not page.main.zero_price
    assert "36.990.000₫" in page.visible_text           # other products' prices are on the page


def test_no_json_ld_product_gives_no_main():
    page = parse_page(fixture("page_mediamart_no_jsonld.html"), MM_PAGE)
    assert page.products == [] and page.main is None and page.main_reason == "no_product"
    assert page.h1 == "Điện thoại Apple iPhone 16 Pro Max 256GB"
    ex = excerpt_around(page.visible_text, page.h1, size=60, before=0)
    assert ex.startswith("Điện thoại Apple iPhone 16 Pro Max 256GB") and len(ex) == 60


def test_microdata_fallback():
    page = parse_page(fixture("page_microdata.html"), "https://www.dienmayxanh.com/tai-nghe/x")
    main = page.main
    assert main is not None and main.source == "microdata"
    assert main.name == "Tai nghe Sony WH-1000XM5" and main.sku == "WH1000XM5-B" and main.brand == "Sony"
    assert [(o.price, o.availability) for o in main.offers] == [(6490000, "InStock")]
    assert (main.rating.value, main.rating.count) == (4.7, 21)


def test_product_group_variants_become_offers():
    page = parse_page(fixture("page_product_group.html"), "https://cellphones.com.vn/iphone-16-pro-max.html")
    assert [(o.name, o.sku, o.price) for o in page.main.offers] == [
        ("iPhone 16 Pro Max 256GB", "IP16PM-256", 29990000), ("iPhone 16 Pro Max 512GB", "IP16PM-512", 35490000)]


def test_main_product_by_canonical_url_among_related_products():
    url = "https://www.dienmayxanh.com/tai-nghe/tai-nghe-chup-tai-sony-wh-1000xm5"
    page = parse_page(fixture("page_related_list.html"), url)
    assert len(page.products) == 3
    assert page.main.name == "Tai nghe chụp tai Sony WH-1000XM5" and page.main_reason == "url_matches_page"
    assert [o.price for o in page.main.offers] == [6990000]


def test_several_products_and_no_match_gives_no_main():
    html = ('<html><body><h1>Khuyến mãi tuần này</h1><script type="application/ld+json">'
            '[{"@type":"Product","name":"Tai nghe A1","offers":{"price":100000,"priceCurrency":"VND"}},'
            '{"@type":"Product","name":"Tai nghe B2","offers":{"price":200000,"priceCurrency":"VND"}}]'
            '</script></body></html>')
    page = parse_page(html, "https://www.dienmayxanh.com/khuyen-mai/tuan")
    assert page.main is None and page.main_reason == "several_products"


def test_currency_and_price_rules():
    html = ('<html><body><script type="application/ld+json">{"@type":"Product","name":"X",'
            '"offers":[{"price":"499","priceCurrency":"USD"},{"price":1000000},{"price":0,"priceCurrency":"VND"},'
            '{"price":"1.290.000","priceCurrency":"vnd"},{"price":1290000.5,"priceCurrency":"VND"}]}'
            '</script>1.290.000đ</body></html>')
    main = parse_page(html, "https://fptshop.com.vn/a/b").main
    assert [o.price for o in main.offers] == [1290000]
    assert {"currency_not_vnd", "currency_missing", "price_zero", "price_unreadable"} <= set(main.problems)
    assert main.zero_price
    assert price_value("32990000.0") == 32990000 and price_value("32,990,000") == 32990000
    assert price_value(True) is None and price_value("1.5") is None


def test_aggregate_offer_range():
    html = ('<html><body><script type="application/ld+json">{"@type":"Product","name":"X","offers":'
            '{"@type":"AggregateOffer","lowPrice":"5990000","highPrice":"6990000","priceCurrency":"VND"}}'
            '</script></body></html>')
    main = parse_page(html, "https://fptshop.com.vn/a/b").main
    assert main.offers == [] and main.price_range == (5990000, 6990000)


def test_price_in_text_formats():
    assert price_in_text(32990000, "Giá 32.990.000₫ hôm nay") == "32.990.000₫"
    assert price_in_text(32990000, "32.990.000 đ") == "32.990.000 đ"
    assert price_in_text(32990000, "Giá: 32,990,000") == "32,990,000"
    assert price_in_text(32990000, "32 990 000 ₫") == "32 990 000 ₫"
    assert price_in_text(32990000, "chỉ 32990000đ") == "32990000đ"
    assert price_in_text(32990000, "mã 32990000 trong kho") is None       # bare digits need a VND mark
    assert price_in_text(990000, "1.990.000₫") is None                     # not part of a longer number
    assert price_in_text(1990000, "1.990.0001") is None
    assert price_in_text(6490000, "6.490.000 ₫") == "6.490.000 ₫"   # no-break space
