"""domain_check: URL rules, offer rules R8-R10, merge, PSL, official domain lists, optional live reputation.

Runs on the simulated test world (tests/linkcheck_world.py): the test-only brand "Chợ Mẫu" and simulated blocklist
and domain ages for .example hosts. The product's own, empty, tables are checked in tests/test_product_defaults.py.
No network: live lookups only run with an httpx.Client on a MockTransport (see the "live reputation" section).
"""
import json
from datetime import date, timedelta
from pathlib import Path

import httpx
import pytest

from momo_agent.linkcheck import domain_check as dc
from momo_agent.linkcheck import reputation
from momo_agent.linkcheck.models import ScamReport, ScamSignal
from momo_agent.linkcheck.url_parse import parse

pytestmark = pytest.mark.usefixtures("sim_world")

DATA = Path(dc.__file__).resolve().parent / "data"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """Every test starts offline with empty reputation caches, whatever the caller's shell has set."""
    monkeypatch.delenv(dc.LIVE_ENV, raising=False)
    monkeypatch.delenv(reputation.SAFE_BROWSING_KEY_ENV, raising=False)
    reputation.clear_caches()
    yield
    reputation.clear_caches()


def codes(report_or_signals):
    signals = report_or_signals.signals if isinstance(report_or_signals, ScamReport) else report_or_signals
    return [(s.code, s.level) for s in signals]


def run(text):
    return dc.check(parse(text))


# ---------- simulated hosts ----------

def test_chomau_official_is_clear():
    r = run("https://chomau.example/p/noi-com-dien-mau-cm-001")
    assert r.level == "clear"
    assert r.signals == []


def test_ch0mau_lookalike_red_with_young_domain():
    r = run("https://ch0mau.example/p/noi-com-dien-mau-cm-901")
    assert r.level == "red"
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red"), (dc.R7_NEW_DOMAIN, "red")]
    assert "chomau.example" in r.signals[0].message_vi
    assert "6 ngày" in r.signals[1].message_vi


def test_chomau_sale_lookalike_and_blocklisted():
    r = run("https://chomau-sale.example/p/noi-com-cm-902")
    assert r.level == "red"
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red"), (dc.R6_BLOCKLISTED_HOST, "red")]


def test_punycode_lookalike_red():
    r = run("https://xn--chomu-uqa.example/p/noi-com-cm-903")
    assert r.level == "red"
    assert codes(r) == [(dc.R2_PUNYCODE_HOST, "red")]
    assert "chomàu.example" in r.signals[0].evidence


def test_unicode_host_same_as_punycode():
    assert codes(run("https://chomàu.example/p/noi-com-cm-903")) == [(dc.R2_PUNYCODE_HOST, "red")]


def test_punycode_not_lookalike_is_yellow():
    r = run("https://xn--bcher-kva.example/x")
    assert r.level == "yellow"
    assert codes(r) == [(dc.R2_PUNYCODE_HOST, "yellow")]


def test_giadungxanh_clear():
    r = run("https://giadungxanh.example/san-pham/binh-giu-nhiet-gdx-001")
    assert r.level == "clear" and r.signals == []


def test_sieure247_young_domain_yellow():
    r = run("https://sieure247.example/sp/binh-giu-nhiet-sr247-001")
    assert r.level == "yellow"
    assert codes(r) == [(dc.R7_NEW_DOMAIN, "yellow")]
    assert "12 ngày" in r.signals[0].message_vi


def test_bitly_unknown_shortener_yellow():
    r = run("https://bit.ly/3abcXYZ")
    assert r.level == "yellow"
    assert codes(r) == [(dc.R4_URL_SHORTENER, "yellow")]


@pytest.mark.parametrize("url", ["https://s.shopee.vn/AbCdE12", "https://shp.ee/xyz123", "https://s.lazada.vn/s.abc",
                                 "https://vt.tiktok.com/ZSabc123/"])
def test_official_shorteners_clear(url):
    assert run(url).level == "clear"


# ---------- real platform shapes ----------

@pytest.mark.parametrize("url", [
    "https://shopee.vn/N%E1%BB%93i-c%C6%A1m-%C4%91i%E1%BB%87n-i.123456.7890123?sp_atk=abc",
    "shopee.vn/product/123456/7890123",
    "https://www.lazada.vn/products/tai-nghe-bluetooth-i1234567890-s9876543210.html",
    "https://tiki.vn/binh-giu-nhiet-p12345678.html?spid=999",
    "https://www.tiktok.com/view/product/1729384756123",
    "https://shopee.vn:443/abc-i.1.2",
])
def test_real_platform_links_clear(url):
    r = run(url)
    assert r.level == "clear", codes(r)


# ---------- lookalike tricks on real brands ----------

def test_official_host_as_subdomain_red():
    r = run("https://shopee.vn.abc.xyz/sp-i.1.2")
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red")]
    assert "abc.xyz" in r.signals[0].evidence


@pytest.mark.parametrize("host", ["shopeee.vn", "shoppe.vn", "sh0pee.vn", "1azada.vn", "lazadaa.vn", "t1ki.vn",
                                  "tikii.vn", "tiktoc.com", "chornau.example", "hopee.vn", "azada.vn",
                                  "homau.example", "shoepe.vn"])
def test_typosquats_red(host):
    r = run(f"https://{host}/x")
    assert r.level == "red"
    assert codes(r)[0] == (dc.R1_LOOKALIKE_DOMAIN, "red")


# Superseded on 2026-11-29 (research note section 4, R1): a brand word used intact in a strange domain is yellow
# alone, because the same rule fires on the brand's own sites (shopee.sg). Before, these were red.
@pytest.mark.parametrize("host", ["shopee-sale.vn", "khuyenmai-lazada.com", "chomau-khuyenmai.example", "tiki-store.vn"])
def test_brand_plus_extra_token_yellow(host):
    r = run(f"https://{host}/x")
    assert r.level == "yellow"
    assert codes(r) == [(dc.R1_BRAND_IN_DOMAIN, "yellow")]


def test_brand_on_other_suffix_yellow():
    r = run("https://shopee.com.vn/x")
    assert codes(r) == [(dc.R1_BRAND_IN_DOMAIN, "yellow")]
    assert "shopee.vn" in r.signals[0].message_vi
    assert "shopee.com.vn" in r.signals[0].evidence


def test_official_name_before_at_sign_red():
    r = run("https://shopee.vn@evil.xyz/abc")
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red")]
    assert "evil.xyz" in r.signals[0].evidence


@pytest.mark.parametrize("host", ["nike.com", "kiwi.vn", "hp.com", "ghn.vn", "shb.com.vn", "shop.vn", "wiki.vn",
                                  "canada.com", "google.com", "sendo.vn", "fptshop.com.vn", "www.tiktok.com",
                                  "shopeefood.vn", "shopping.vn", "shopify.com"])
def test_unrelated_real_hosts_not_red(host):
    assert run(f"https://{host}/").level != "red"


# Review finding R1-glued-suffix-missed: a long brand with 1-2 letters glued on is within edit distance 2 (DESIGN R1).
@pytest.mark.parametrize("host", ["shopeevn.com", "lazadavn.com", "chomauvn.example", "shopeeee.vn", "vnshopee.com",
                                  "tiktokvn.com", "shoppeee.vn"])
def test_long_brand_with_glued_letters_red(host):
    r = run(f"https://{host}/x")
    assert r.level == "red"
    assert codes(r)[0] == (dc.R1_LOOKALIKE_DOMAIN, "red")


# Review finding r1-brand-as-subdomain: a brand label as a subdomain of another domain.
@pytest.mark.parametrize("url,real", [
    ("https://shopee.vn-khuyenmai.com/tai-nghe", "vn-khuyenmai.com"),
    ("https://shopee.abc.xyz/p/x", "abc.xyz"),
    ("https://tiki.vn-sale.com/x", "vn-sale.com"),
    ("https://shopee.abc.com.vn/x", "abc.com.vn"),
])
def test_brand_label_as_subdomain_red(url, real):
    r = run(url)
    assert codes(r)[0] == (dc.R1_LOOKALIKE_DOMAIN, "red")
    assert real in r.signals[0].evidence


# ---------- transport rules ----------

def test_plain_http_yellow():
    r = run("http://shopee.vn/abc-i.1.2")
    assert r.level == "yellow"
    assert codes(r) == [(dc.R5_PLAIN_HTTP, "yellow")]


def test_ip_host_yellow():
    r = run("http://192.168.1.10/sp/123")
    assert r.level == "yellow"
    assert codes(r) == [(dc.R3_IP_HOST, "yellow"), (dc.R5_PLAIN_HTTP, "yellow")]


def test_nonstandard_port_yellow():
    r = run("https://shopee.vn:8443/abc-i.1.2")
    assert codes(r) == [(dc.R3_NONSTANDARD_PORT, "yellow")]
    assert "8443" in r.signals[0].message_vi


def test_schemeless_link_does_not_fire_http_rule():
    assert run("tiki.vn/abc-p1.html").level == "clear"


@pytest.mark.parametrize("text", ["Link:https://ch0mau.example/p/a-cm-901", "[xem](https://ch0mau.example/p/a-cm-901)",
                                  "mua ở đây nè (ch0mau.example/p/a-cm-901)"])
def test_scam_link_glued_to_text_still_red(text):
    assert run(text).level == "red"


# ---------- NAME, empty, garbage ----------

def test_name_input_clear_no_signals():
    r = run("Nồi cơm điện Sunhouse 1.8L")
    assert r.level == "clear" and r.signals == []


@pytest.mark.parametrize("text", ["", "   ", "!!! ???", "http://", "https://???"])
def test_unreadable_input_unknown(text):
    r = run(text)
    assert r.level == "unknown" and r.signals == []


# ---------- every signal is well formed ----------

@pytest.mark.parametrize("url", [
    "https://ch0mau.example/p/a-cm-1", "https://chomau-sale.example/p/a-cm-2", "https://xn--chomu-uqa.example/p/a-cm-3",
    "https://sieure247.example/sp/a-sr-1", "https://bit.ly/x", "http://192.168.1.10:8080/x", "https://xn--bcher-kva.example/",
])
def test_signal_fields(url):
    # Superseded on 2026-11-29: `source` is shown to users, so it is a real URL or "Quy tắc của nhóm", never the
    # internal "Claude đề xuất" label (that stays in code comments).
    for s in run(url).signals:
        assert s.source == dc.SOURCE_TEAM or s.source.startswith("https://")
        assert "Claude" not in s.source
        assert s.message_vi and s.evidence
        assert "—" not in s.message_vi and "—" not in s.evidence
        assert s.code.split("_")[0] in {f"R{i}" for i in range(1, 13)}


# ---------- merge ----------

def _sig(code, level):
    return ScamSignal(code=code, level=level, message_vi="x", evidence=code, source=dc.SOURCE)


def test_merge_recomputes_level():
    base = ScamReport(level="clear")
    merged = dc.merge(base, [_sig(dc.R8_PRICE_TOO_LOW, "yellow")])
    assert merged.level == "yellow" and len(merged.signals) == 1
    assert base.level == "clear" and base.signals == []  # input not mutated
    merged = dc.merge(merged, [_sig(dc.R1_LOOKALIKE_DOMAIN, "red")])
    assert merged.level == "red"


def test_merge_dedupes_and_never_downgrades():
    red = ScamReport(level="red", signals=[_sig(dc.R1_LOOKALIKE_DOMAIN, "red")])
    merged = dc.merge(red, [_sig(dc.R1_LOOKALIKE_DOMAIN, "red"), _sig(dc.R9_NEW_SELLER, "yellow")])
    assert merged.level == "red"
    assert [s.code for s in merged.signals] == [dc.R1_LOOKALIKE_DOMAIN, dc.R9_NEW_SELLER]


def test_merge_unknown():
    assert dc.merge(ScamReport(level="unknown"), []).level == "unknown"
    assert dc.merge(ScamReport(level="unknown"), [_sig(dc.R9_NEW_SELLER, "yellow")]).level == "yellow"


# ---------- helpers and data ----------

@pytest.mark.parametrize("a,b,d", [("shopee", "shopee", 0), ("shopeee", "shopee", 1), ("ch0mau", "chomau", 1),
                                   ("kitten", "sitting", 3), ("", "abc", 3), ("tiki", "nike", 2)])
def test_edit_distance(a, b, d):
    assert dc.edit_distance(a, b) == d
    assert dc.edit_distance(b, a) == d


def test_fixture_reputation_data_only_simulated_hosts():
    # The tables sim_world installs (tests/fixtures/linkcheck/blocklist.json, domain_ages.json); the shipped ones are empty.
    blocklist = dc.load_blocklist()
    ages = dc.load_domain_ages()
    assert set(blocklist) == {"chomau-sale.example"}
    assert ages == {"chomau.example": 3000, "ch0mau.example": 6, "giadungxanh.example": 2100, "sieure247.example": 12}
    assert all(h.endswith(".example") for h in list(blocklist) + list(ages))


def test_official_host_matching():
    assert dc.is_official_host("www.lazada.vn")
    assert dc.is_official_host("s.shopee.vn")
    assert not dc.is_official_host("fakeshopee.vn")
    assert not dc.is_official_host("shopee.vn.abc.xyz")


# ---------- Public Suffix List ----------

@pytest.mark.parametrize("host,suffix,registrable", [
    ("abc.com.vn", "com.vn", "abc.com.vn"),
    ("www.abc.com.vn", "com.vn", "abc.com.vn"),
    ("a.b.com.vn", "com.vn", "b.com.vn"),
    ("s.shopee.vn", "vn", "shopee.vn"),
    ("shopee.co.th", "co.th", "shopee.co.th"),
    ("www.lazada.com.my", "com.my", "lazada.com.my"),
    ("shopee.com.br", "com.br", "shopee.com.br"),
    ("www.giadungxanh.example", "example", "giadungxanh.example"),   # unknown TLD: PSL default rule "*"
    ("ch0mau.example", "example", "ch0mau.example"),
    ("shop.blogspot.com", "blogspot.com", "shop.blogspot.com"),     # PSL private section
    ("x.y.ck", "y.ck", "x.y.ck"),                                   # wildcard rule *.ck
    ("www.ck", "ck", "www.ck"),                                     # exception rule !www.ck
    ("foo.xn--55qx5d.cn", "xn--55qx5d.cn", "foo.xn--55qx5d.cn"),    # IDN rule 公司.cn in punycode
])
def test_psl_suffix_and_registrable(host, suffix, registrable):
    assert dc.public_suffix(host) == suffix
    assert dc.registrable_domain(host) == registrable


def test_psl_icann_only_and_edge_cases():
    assert dc.registrable_domain("shop.blogspot.com", private=False) == "blogspot.com"
    assert dc.split_host("blogspot.com") == ([], "blogspot", "com")  # a private suffix itself: ICANN split
    assert dc.split_host("a.b.shopee.vn") == (["a", "b"], "shopee", "vn")
    assert dc.split_host("localhost") == ([], "localhost", "")
    assert dc.registrable_domain("192.168.1.10") == "192.168.1.10"


def test_psl_snapshot_is_a_local_file():
    text = (DATA / "public_suffix_snapshot.dat").read_text(encoding="utf-8")
    assert "// VERSION: 2026-11-27_12-48-40_UTC" in text
    assert "===BEGIN ICANN DOMAINS===" in text and "===BEGIN PRIVATE DOMAINS===" in text


def test_psl_used_by_rules():
    # "shop" on Blogger is its own site: the brand word is the registrable label, not a subdomain of blogspot.com.
    r = run("https://shopee-sale.blogspot.com/x")
    assert codes(r) == [(dc.R1_BRAND_IN_DOMAIN, "yellow")]
    assert "shopee-sale.blogspot.com" in r.signals[0].evidence
    assert run("https://abc.com.vn/x").level == "clear"
    assert run("https://www.giadungxanh.example/x").level == "clear"


# ---------- official domain lists ----------

def test_official_domains_file_lists_required_hosts_with_origins():
    data = json.loads((DATA / "official_domains.json").read_text(encoding="utf-8"))
    vn = {e["host"] for e in data["vietnam"]}
    assert {"shopee.vn", "s.shopee.vn", "shp.ee", "shope.ee", "lazada.vn", "s.lazada.vn", "tiki.vn", "tiktok.com",
            "vt.tiktok.com"} <= vn
    # The simulated market is not in the shipped list since 2026-11-29; sim_world adds it for these tests.
    assert "chomau.example" not in vn and "chomau" not in data["brands"]
    foreign = {e["host"] for e in data["foreign"]}
    assert {"shopee.sg", "shopee.co.th", "shopee.ph", "shopee.com.my", "shopee.co.id", "shopee.tw", "shopee.com.br",
            "lazada.sg", "lazada.co.th", "lazada.com.my", "lazada.com.ph", "lazada.co.id"} <= foreign
    for entry in data["vietnam"] + data["foreign"]:
        assert entry["origin"].strip(), entry["host"]
        assert entry["brand"] in data["brands"], entry["host"]
    for entry in data["foreign"]:  # nobody has checked these yet
        assert "Claude đề xuất (chưa ai duyệt)" in entry["origin"], entry["host"]
        assert entry["country_vi"]
    assert set(dc.OFFICIAL_HOSTS) == vn | {"chomau.example"}   # the shipped list plus the test-only market
    assert set(dc.FOREIGN_OFFICIAL) == foreign
    assert dc.BRAND_LABELS == {"shopee": "shopee.vn", "shp": "shp.ee", "lazada": "lazada.vn", "tiki": "tiki.vn",
                               "tiktok": "tiktok.com", "chomau": "chomau.example"}


@pytest.mark.parametrize("host", sorted(dc.FOREIGN_OFFICIAL))
def test_foreign_official_is_info_not_red(host):
    for url in (f"https://{host}/product/1", f"https://www.{host}/x"):
        r = run(url)
        assert r.level == "clear", url
        assert codes(r) == [(dc.R1_FOREIGN_OFFICIAL, "info")]
        msg = r.signals[0].message_vi
        assert dc.FOREIGN_OFFICIAL[host]["country_vi"] in msg and "không phải" in msg and "Việt Nam" in msg


def test_foreign_official_used_as_prefix_is_red():
    r = run("https://shopee.sg.khuyenmai.com/x")
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red")]
    assert "khuyenmai.com" in r.signals[0].evidence


def test_foreign_official_keeps_transport_rules():
    assert codes(run("http://shopee.sg/x")) == [(dc.R1_FOREIGN_OFFICIAL, "info"), (dc.R5_PLAIN_HTTP, "yellow")]


# ---------- brand word alone: yellow (research 4, R1) ----------

@pytest.mark.parametrize("host", [
    "tiktokshopseller-vn.com",   # NCSC list, impersonating TikTok shop (research 3.14)
    "vnttiktok.cc",              # NCSC list
    "shopee-vn.com", "lazada.com", "tiki.com", "shopeefood.vn", "shopee.com.vn", "tiktokcdn.com",
])
def test_brand_word_alone_is_yellow(host):
    r = run(f"https://{host}/x")
    assert r.level == "yellow", codes(r)
    assert codes(r) == [(dc.R1_BRAND_IN_DOMAIN, "yellow")]
    s = r.signals[0]
    assert s.source == dc.SOURCE_MOMO_SCAM_GUIDE
    assert "có thể là trang giả" in s.message_vi and "Hãy tự gõ" in s.message_vi


@pytest.mark.parametrize("host", ["tikitaka.vn", "politiki.com", "tikivn.com", "wiki.example", "shopify.com"])
def test_short_brand_is_a_whole_word_only(host):
    # research 4, R1: "tiki" only as a separate word, not as part of a longer one; research test 5 (wiki.example).
    assert run(f"https://{host}/").level == "clear"


def test_brand_word_with_blocklist_is_red():
    r = run("https://chomau-sale.example/p/x")   # s07: brand word + simulated blocklist
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red"), (dc.R6_BLOCKLISTED_HOST, "red")]
    assert "danh sách bị báo lừa đảo" in r.signals[0].evidence


def test_brand_word_with_at_sign_is_red():
    r = run("https://khuyenmai@shopee-sale.vn/x")
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red"), (dc.R3_USERINFO, "yellow")]
    assert "@" in r.signals[0].evidence


def test_brand_word_with_new_domain_is_red(monkeypatch):
    monkeypatch.setattr(dc, "load_domain_ages", lambda: {"chomau-moi.example": 4})
    r = run("https://chomau-moi.example/p/x")
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red"), (dc.R7_NEW_DOMAIN, "red")]
    assert "mới đăng ký 4 ngày" in r.signals[0].evidence


def test_at_sign_without_official_name_is_yellow():
    r = run("https://user@cuahang-abc.vn/x")
    assert codes(r) == [(dc.R3_USERINFO, "yellow")]
    assert "cuahang-abc.vn" in r.signals[0].message_vi


def test_homoglyph_brand_is_red():
    # research test 9: "shоpee" with a Cyrillic "о" (U+043E)
    r = run("https://xn--shpee-kye.test/")
    assert codes(r) == [(dc.R2_PUNYCODE_HOST, "red")]
    assert "shоpee.test" in r.signals[0].evidence


# ---------- thresholds with a source ----------

def test_new_domain_threshold_is_32_days(monkeypatch):
    # Unit 42: newly registered = within the last 32 days (research 4, Y1). Before 2026-11-29 the code used 30.
    assert dc.NEW_DOMAIN_DAYS == 32
    monkeypatch.setattr(dc, "load_domain_ages", lambda: {"moi.example": 31, "cu.example": 32})
    r = run("https://moi.example/x")
    assert codes(r) == [(dc.R7_NEW_DOMAIN, "yellow")]
    assert r.signals[0].source == dc.SOURCE_NEW_DOMAIN
    assert run("https://cu.example/x").signals == []


# ---------- research test set (section 5), offline ----------

@pytest.mark.parametrize("text,level,want", [
    ("https://tiki.vn/", "clear", []),
    ("https://shopee.vn/ao-thun-nam-i.123456789.987654321", "clear", []),
    ("https://s.shopee.vn/AbCdEf", "clear", []),
    ("https://shopee.sg/", "clear", [(dc.R1_FOREIGN_OFFICIAL, "info")]),
    ("https://wiki.example/", "clear", []),
    ("https://tiktokshopseller-vn.com/", "yellow", [(dc.R1_BRAND_IN_DOMAIN, "yellow")]),
    ("https://sp6708p.com/", "clear", []),   # no brand word: only a blocklist or a live lookup can catch it
    ("https://shopee.vn-quatang.shop/", "red", [(dc.R1_LOOKALIKE_DOMAIN, "red")]),
    ("https://xn--shpee-kye.test/", "red", [(dc.R2_PUNYCODE_HOST, "red")]),
    ("Tai nghe AirPods Pro 2 chính hãng", "clear", []),
])
def test_research_test_set_offline(text, level, want):
    r = run(text)
    assert r.level == level
    assert codes(r) == want


# ---------- wording ----------

BROAD_URLS = [
    "https://chomau.example/p/a-cm-1", "https://ch0mau.example/p/a-cm-1", "https://chomau-sale.example/p/a-cm-2",
    "https://xn--chomu-uqa.example/p/a", "https://sieure247.example/sp/a", "https://bit.ly/x", "http://192.168.1.10:8080/x",
    "https://xn--bcher-kva.example/", "https://shopee.sg/x", "https://shopee-sale.vn/x", "https://shopee.vn@evil.xyz/",
    "https://user@abc.vn/x", "https://shopee.vn.abc.xyz/x", "https://tiktokshopseller-vn.com/", "https://tiki.vn/",
]


@pytest.mark.parametrize("url", BROAD_URLS)
def test_never_says_safe(url):
    for s in run(url).signals:
        for text in (s.message_vi, s.evidence):
            assert "an toàn" not in text.lower()
            assert "—" not in text
        assert "Claude" not in s.source


def test_level_labels_never_say_safe():
    assert dc.LEVEL_LABEL_VI["clear"] == "Chưa thấy dấu hiệu lừa đảo (không phải bảo đảm)"
    assert set(dc.LEVEL_LABEL_VI) == {"red", "yellow", "clear", "unknown"}
    assert not any("an toàn" in v.lower() for v in dc.LEVEL_LABEL_VI.values())


# ---------- live reputation (mocked transports only) ----------

BOOTSTRAP = {"services": [[["com", "net"], ["https://rdap.registry-com.test/v1/"]],
                          [["shop"], ["https://rdap.registry-shop.test/"]]]}


def _rdap_record(domain, registered):
    return {"ldhName": domain, "events": [{"eventAction": "registration", "eventDate": f"{registered}T08:00:00Z"}]}


class Net:
    """MockTransport handler that records every request. `ages` maps a .com/.shop domain to its age in days
    (None = not registered); `sb` is the Safe Browsing JSON answer; `down` makes every request fail."""

    def __init__(self, ages=None, sb=None, down=False):
        self.ages = ages or {}
        self.sb = sb if sb is not None else {}
        self.down = down
        self.requests: list[httpx.Request] = []

    def __call__(self, request):
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("network down", request=request)
        url = str(request.url)
        if url == reputation.IANA_BOOTSTRAP_URL:
            return httpx.Response(200, json=BOOTSTRAP)
        if "/domain/" in url:
            domain = url.rsplit("/domain/", 1)[1]
            if self.ages.get(domain) is None:
                return httpx.Response(404, json={"errorCode": 404})
            registered = (date.today() - timedelta(days=self.ages[domain])).isoformat()
            return httpx.Response(200, json=_rdap_record(domain, registered))
        if url.startswith(reputation.SAFE_BROWSING_URL):
            return httpx.Response(200, json=self.sb)
        return httpx.Response(500)

    def hosts(self):
        return [r.url.host for r in self.requests]

    def client(self):
        return httpx.Client(transport=httpx.MockTransport(self))


def live_run(text, net, monkeypatch, key=None):
    monkeypatch.setenv(dc.LIVE_ENV, "1")
    if key:
        monkeypatch.setenv(reputation.SAFE_BROWSING_KEY_ENV, key)
    return dc.check(parse(text), client=net.client())


def test_offline_by_default_sends_nothing():
    net = Net(down=True)
    r = dc.check(parse("https://cuahang-abc.com/x"), client=net.client())
    assert r.level == "clear" and r.signals == []
    assert net.requests == []
    assert dc.live_reputation_enabled() is False


@pytest.mark.parametrize("url", ["https://shopee.vn/a-i.1.2", "https://shopee.sg/x", "https://chomau.example/p/a-cm-1",
                                 "https://ch0mau.example/p/a", "https://sieure247.example/sp/a"])
def test_live_skips_official_and_reserved_hosts(url, monkeypatch):
    net = Net(down=True)
    live = live_run(url, net, monkeypatch, key="k")
    assert net.requests == []
    offline = dc.check(parse(url), live=False)
    assert codes(live) == codes(offline) and live.level == offline.level


def test_live_brand_word_with_new_rdap_domain_is_red(monkeypatch):
    net = Net(ages={"shopee-sale.com": 5})
    r = live_run("https://shopee-sale.com/x", net, monkeypatch)
    assert r.level == "red"
    assert codes(r) == [(dc.R1_LOOKALIKE_DOMAIN, "red"), (dc.R7_NEW_DOMAIN, "red"),
                        (dc.R11_SAFE_BROWSING_NOT_CHECKED, "info")]
    assert "theo RDAP" in r.signals[1].evidence and "5 ngày" in r.signals[1].message_vi
    assert dc.not_checked(r) == [r.signals[2]]
    # no key: Safe Browsing is never called
    assert "safebrowsing.googleapis.com" not in net.hosts()


def test_live_old_domain_and_safe_browsing_match(monkeypatch):
    sb = {"matches": [{"threatType": "SOCIAL_ENGINEERING", "platformType": "ANY_PLATFORM",
                       "threat": {"url": "https://cuahang-abc.com/x"}, "cacheDuration": "300s",
                       "threatEntryType": "URL"}]}
    net = Net(ages={"cuahang-abc.com": 4000}, sb=sb)
    r = live_run("https://cuahang-abc.com/x", net, monkeypatch, key="test-key")
    assert r.level == "red"
    assert codes(r) == [(dc.R7_DOMAIN_AGE, "info"), (dc.R11_SAFE_BROWSING, "red")]
    google = r.signals[1]
    assert "Advisory provided by Google" in google.message_vi
    assert "bị nghi là lừa đảo" in google.message_vi and "có thể chưa chính xác" in google.message_vi
    assert google.source == reputation.ADVISORY_URL
    assert reputation.ANTIPHISHING_URL in google.evidence
    # the Google attribution is only on the Google-derived signal
    assert all("Google" not in s.message_vi for s in r.signals if s.code != dc.R11_SAFE_BROWSING)


def test_live_no_match_is_clear_with_info(monkeypatch):
    net = Net(ages={"cuahang-abc.com": 4000}, sb={})
    r = live_run("https://cuahang-abc.com/x", net, monkeypatch, key="test-key")
    assert r.level == "clear"
    assert codes(r) == [(dc.R7_DOMAIN_AGE, "info"), (dc.R11_SAFE_BROWSING_NO_MATCH, "info")]
    assert "không phải bảo đảm" in r.signals[1].message_vi
    assert dc.not_checked(r) == []


def test_live_unregistered_domain_is_yellow(monkeypatch):
    # research Y2: sp6708p.com is on the NCSC list and RDAP answered 404 on 2026-11-29
    net = Net(ages={})
    r = live_run("https://sp6708p.com/", net, monkeypatch)
    assert r.level == "yellow"
    assert codes(r) == [(dc.R12_DOMAIN_NOT_REGISTERED, "yellow"), (dc.R11_SAFE_BROWSING_NOT_CHECKED, "info")]
    assert "không tồn tại hoặc đã bị thu hồi" in r.signals[0].message_vi


def test_live_vn_domain_age_not_checked_without_network(monkeypatch):
    net = Net()
    r = live_run("https://cuahang-abc.vn/x", net, monkeypatch, key="test-key")
    assert codes(r) == [(dc.R7_AGE_NOT_CHECKED, "info"), (dc.R11_SAFE_BROWSING_NO_MATCH, "info")]
    assert r.signals[0].source == dc.SOURCE_VN_NO_RDAP
    assert ".vn" in r.signals[0].evidence
    assert net.hosts() == ["safebrowsing.googleapis.com"]  # no RDAP request for .vn


def test_live_private_suffix_host_skips_rdap(monkeypatch):
    net = Net()
    r = live_run("https://cuahang.blogspot.com/x", net, monkeypatch)
    assert codes(r) == [(dc.R7_AGE_NOT_CHECKED, "info"), (dc.R11_SAFE_BROWSING_NOT_CHECKED, "info")]
    assert "blogspot.com" in r.signals[0].evidence
    assert net.requests == []


def test_live_network_down_never_raises(monkeypatch):
    net = Net(down=True)
    r = live_run("https://cuahang-abc.com/x", net, monkeypatch, key="secret-key-123")
    assert r.level == "clear"
    assert codes(r) == [(dc.R7_AGE_NOT_CHECKED, "info"), (dc.R11_SAFE_BROWSING_NOT_CHECKED, "info")]
    assert len(dc.not_checked(r)) == 2
    for s in r.signals:
        assert "secret-key-123" not in s.message_vi + s.evidence


def test_live_ip_host_skips_rdap(monkeypatch):
    net = Net()
    r = live_run("https://192.168.1.10/x", net, monkeypatch, key="test-key")
    assert codes(r) == [(dc.R3_IP_HOST, "yellow"), (dc.R11_SAFE_BROWSING_NO_MATCH, "info")]
    assert net.hosts() == ["safebrowsing.googleapis.com"]


def test_live_flag_must_be_exactly_one(monkeypatch):
    net = Net(down=True)
    monkeypatch.setenv(dc.LIVE_ENV, "true")
    assert dc.check(parse("https://cuahang-abc.com/x"), client=net.client()).signals == []
    assert net.requests == []


@pytest.mark.parametrize("url", ["https://cuahang-abc.com/x", "https://sp6708p.com/", "https://shopee-sale.com/x",
                                 "https://cuahang-abc.vn/x"])
def test_live_never_says_safe(url, monkeypatch):
    sb = {"matches": [{"threatType": "MALWARE", "cacheDuration": "300s"}]}
    net = Net(ages={"cuahang-abc.com": 4000, "shopee-sale.com": 3}, sb=sb)
    for s in live_run(url, net, monkeypatch, key="test-key").signals:
        assert "an toàn" not in (s.message_vi + s.evidence).lower()
        assert "Claude" not in s.source
        assert s.source == dc.SOURCE_TEAM or s.source.startswith("https://")
