"""url_parse.parse: LINK vs NAME, host normalisation, platform detection, offline slug reading. No network."""
import pytest

from momo_agent.linkcheck.models import InputKind
from momo_agent.linkcheck.url_parse import explicit_port, parse, registrable_domain, split_host

# The link shapes of the fixture market ("chomau.example", ".example" shops) are test data since 2026-11-29
# (tests/linkcheck_world.py); tests/test_product_defaults.py checks the product without them.
pytestmark = pytest.mark.usefixtures("sim_vocab")


# ---------- simulated hosts ----------

def test_chomau_official_link():
    p = parse("https://chomau.example/p/noi-com-dien-mau-1-8l-cm-001")
    assert p.kind == InputKind.LINK
    assert p.host == "chomau.example"
    assert p.platform == "chomau"
    assert p.item_id == "cm-001"
    assert p.product_name == "noi com dien mau 1 8l"
    assert p.shop_id is None


def test_localhost_is_read_as_a_host():
    # Review finding E2E-4: "http://localhost:8766/..." used to give host None ("không đọc được tên miền").
    p = parse("http://localhost:8766/cho-mau/p/tai-nghe-cm0201")
    assert p.kind == InputKind.LINK
    assert p.host == "localhost"
    assert p.platform is None
    assert parse("https://a/x").host is None  # other single-label hosts still cannot be checked


def test_chomau_link_without_slug():
    p = parse("https://chomau.example/p/cm-002")
    assert p.platform == "chomau"
    assert p.item_id == "cm-002"
    assert p.product_name is None


def test_lookalike_ch0mau_is_not_platform_chomau():
    p = parse("https://ch0mau.example/p/noi-com-dien-mau-cm-901")
    assert p.host == "ch0mau.example"
    assert p.platform is None
    assert p.item_id == "cm-901"
    assert p.product_name == "noi com dien mau"


def test_lookalike_with_extra_token():
    p = parse("https://chomau-sale.example/p/noi-com-cm-902")
    assert p.host == "chomau-sale.example"
    assert p.platform is None
    assert p.item_id == "cm-902"


def test_punycode_host_kept_as_is():
    p = parse("https://xn--chomu-uqa.example/p/noi-com-cm-903")
    assert p.host == "xn--chomu-uqa.example"
    assert p.platform is None


def test_unicode_host_converted_to_punycode():
    p = parse("https://chomàu.example/p/noi-com-cm-903")
    assert p.host == "xn--chomu-uqa.example"


def test_independent_shop_giadungxanh():
    p = parse("https://giadungxanh.example/san-pham/binh-giu-nhiet-inox-gdx-001")
    assert p.host == "giadungxanh.example"
    assert p.platform is None
    assert p.item_id == "gdx-001"
    assert p.product_name == "binh giu nhiet inox"


def test_independent_shop_sieure247():
    p = parse("https://sieure247.example/sp/binh-giu-nhiet-inox-sr247-003")
    assert p.host == "sieure247.example"
    assert p.platform is None
    assert p.item_id == "sr247-003"
    assert p.product_name == "binh giu nhiet inox"


# ---------- real platform URL shapes (offline parse only) ----------

def test_shopee_slug_with_encoded_vietnamese():
    url = ("https://shopee.vn/N%E1%BB%93i-c%C6%A1m-%C4%91i%E1%BB%87n-Sunhouse-1.8L-i.123456.7890123"
           "?sp_atk=abc&xptdk=def")
    p = parse(url)
    assert p.kind == InputKind.LINK
    assert p.platform == "shopee"
    assert p.product_name == "Nồi cơm điện Sunhouse 1.8L"
    assert p.shop_id == "123456"
    assert p.item_id == "7890123"
    assert p.url == url


@pytest.mark.parametrize("path", ["/product/123456/7890123", "/opaanlp/123456/7890123"])
def test_shopee_id_only_paths(path):
    p = parse("https://shopee.vn" + path)
    assert p.platform == "shopee"
    assert (p.shop_id, p.item_id) == ("123456", "7890123")
    assert p.product_name is None


@pytest.mark.parametrize("url", ["https://s.shopee.vn/AbCdE12", "https://shp.ee/xyz123"])
def test_shopee_short_links(url):
    p = parse(url)
    assert p.platform == "shopee"
    assert p.item_id is None and p.product_name is None


def test_lazada_with_sku_and_query():
    p = parse("https://www.lazada.vn/products/tai-nghe-bluetooth-i1234567890-s9876543210.html?spm=a2o4n")
    assert p.host == "www.lazada.vn"
    assert p.platform == "lazada"
    assert p.product_name == "tai nghe bluetooth"
    assert p.item_id == "1234567890"
    assert p.shop_id is None  # skuId has no field in ParsedInput


def test_lazada_without_sku_and_placeholder_slug():
    p = parse("https://www.lazada.vn/products/may-xay-sinh-to-i222333.html")
    assert (p.product_name, p.item_id) == ("may xay sinh to", "222333")
    p = parse("https://www.lazada.vn/products/pdp-i1234567890-s9876543210.html")
    assert p.item_id == "1234567890"
    assert p.product_name is None


def test_tiki_product():
    p = parse("https://tiki.vn/binh-giu-nhiet-lock-lock-500ml-p12345678.html?spid=999")
    assert p.platform == "tiki"
    assert p.product_name == "binh giu nhiet lock lock 500ml"
    assert p.item_id == "12345678"


@pytest.mark.parametrize("url,item", [
    ("https://www.tiktok.com/view/product/1729384756123?region=VN", "1729384756123"),
    ("https://shop.tiktok.com/view/product/1729384756123", "1729384756123"),
    ("https://vt.tiktok.com/ZSabc123/", None),
])
def test_tiktok_shapes(url, item):
    p = parse(url)
    assert p.platform == "tiktok"
    assert p.item_id == item


def test_tiktok_pdp_slug():
    p = parse("https://www.tiktok.com/shop/pdp/quat-mini-cam-tay/1729000111222")
    assert p.item_id == "1729000111222"
    assert p.product_name == "quat mini cam tay"


# ---------- link detection and host normalisation ----------

def test_schemeless_link_gets_https():
    p = parse("shopee.vn/product/123456/7890123")
    assert p.kind == InputKind.LINK
    assert p.url == "https://shopee.vn/product/123456/7890123"
    assert p.platform == "shopee"


def test_www_schemeless():
    p = parse("www.lazada.vn/products/abc-i1.html")
    assert p.kind == InputKind.LINK
    assert p.host == "www.lazada.vn"


def test_host_lowercased_port_and_trailing_dot_stripped():
    p = parse("HTTPS://Shopee.VN.:8443/abc-i.1.2")
    assert p.host == "shopee.vn"
    assert p.platform == "shopee"
    assert explicit_port(p.url) == "8443"


def test_url_inside_sentence_with_punctuation():
    p = parse("xem giúp link này (https://tiki.vn/abc-p1.html), cảm ơn")
    assert p.kind == InputKind.LINK
    assert p.url == "https://tiki.vn/abc-p1.html"
    assert p.item_id == "1"


@pytest.mark.parametrize("text", ["Link:https://chomau.example/p/a-cm-001", "[xem](https://chomau.example/p/a-cm-001)",
                                  "xemhttps://chomau.example/p/a-cm-001", "[xem](chomau.example/p/a-cm-001)"])
def test_url_glued_to_text(text):
    p = parse(text)
    assert p.kind == InputKind.LINK
    assert p.host == "chomau.example"
    assert p.item_id == "cm-001"


def test_link_with_inner_redirect_keeps_outer_host():
    p = parse("tiki.vn/r?u=https://evil.xyz/x")
    assert p.host == "tiki.vn"


def test_userinfo_does_not_become_host():
    p = parse("https://shopee.vn@evil.xyz/abc")
    assert p.host == "evil.xyz"
    assert p.platform is None


@pytest.mark.parametrize("host", ["fakeshopee.vn", "shopee.vn.abc.xyz", "shopeee.vn", "shopee-sale.vn"])
def test_unofficial_hosts_get_no_platform(host):
    assert parse(f"https://{host}/x").platform is None


def test_ip_host():
    p = parse("http://192.168.1.10/sp/123")
    assert p.kind == InputKind.LINK
    assert p.host == "192.168.1.10"
    p = parse("192.168.1.10:8080/sp")
    assert p.kind == InputKind.LINK
    assert p.host == "192.168.1.10"


def test_bitly():
    p = parse("bit.ly/3abcXYZ")
    assert p.kind == InputKind.LINK
    assert p.host == "bit.ly"
    assert p.platform is None


# ---------- NAME input, empty and garbage ----------

def test_name_input_cleaned():
    p = parse("   Nồi   cơm điện  Sunhouse 1.8L  ")
    assert p.kind == InputKind.NAME
    assert p.product_name == "Nồi cơm điện Sunhouse 1.8L"
    assert p.url is None and p.host is None


@pytest.mark.parametrize("text", ["Nồi chiên không dầu 5.5L", "Chuột M331 v2.0", "Áo size L.XL/XXL", "Node.js cơ bản"])
def test_names_with_dots_stay_name(text):
    p = parse(text)
    assert p.kind == InputKind.NAME
    assert p.product_name == text


@pytest.mark.parametrize("text", ["", "   ", "!!! ???", "...", "-- __ **"])
def test_empty_or_garbage_has_no_name(text):
    p = parse(text)
    assert p.kind == InputKind.NAME
    assert p.product_name is None


@pytest.mark.parametrize("text", ["http://", "https://???", "https://a", "https://-bad-.vn/x"])
def test_link_without_valid_host(text):
    p = parse(text)
    assert p.kind == InputKind.LINK
    assert p.host is None


# ---------- helpers ----------

def test_split_host_and_registrable_domain():
    assert split_host("s.shopee.vn") == (["s"], "shopee", "vn")
    assert split_host("abc.com.vn") == ([], "abc", "com.vn")
    assert registrable_domain("www.giadungxanh.example") == "giadungxanh.example"
    assert registrable_domain("shopee.vn.abc.xyz") == "abc.xyz"


def test_explicit_port_absent():
    assert explicit_port("https://shopee.vn/x") is None
    assert explicit_port("https://[::1]:8080/x") == "8080"
