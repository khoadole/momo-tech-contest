"""Trusted sellers per category from the offline review files (retail/sellers.py, Khuy 01/12: A+B open search)."""
import json

import pytest

from momo_agent.retail import sellers


def _seller(sid, host, verdict="use_for_price", tier="B", **extra):
    return {"id": sid, "name": sid.title(), "domains": [host], "hosts": [host], "retailers_json_id": None,
            "legal_entity": {"name": f"Cong ty {sid}", "tax_id": None}, "tier": tier, "verdict": verdict,
            "robots": {"url": f"https://{host}/robots.txt", "summary": "ok"}, "terms": [], **extra}


@pytest.fixture
def review_dir(tmp_path, monkeypatch):
    d = tmp_path / "seller_review"
    d.mkdir()
    beauty = {"category": "beauty", "sites": [
        _seller("hasaki", "hasaki.vn"),
        _seller("fakeshop", "fakeshop.vn", verdict="do_not_use"),
        _seller("thin", "thin.vn", verdict="insufficient_data"),
    ]}
    phone = {"category": "phone", "sites": [
        {"id": "fptshop", "retailers_json_id": "fptshop", "verdict": "use_for_price", "hosts": ["fptshop.com.vn"]},
    ]}
    (d / "beauty.json").write_text(json.dumps(beauty), encoding="utf-8")
    (d / "phone.json").write_text(json.dumps(phone), encoding="utf-8")
    (d / "fashion.json").write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(sellers, "REVIEW_DIR", d)
    monkeypatch.delenv("RETAILER_SITES", raising=False)
    sellers.reset()
    yield d
    sellers.reset()


def test_only_use_for_price_sellers_are_loaded(review_dir):
    got = sellers.sellers_by_category(review_dir)
    assert [s.id for s in got["beauty"]] == ["hasaki"]


def test_site_for_matches_www_and_category_only(review_dir):
    assert sellers.site_for("https://www.hasaki.vn/san-pham/x.html", "beauty").id == "hasaki"
    assert sellers.site_for("https://hasaki.vn/san-pham/x.html", "beauty").id == "hasaki"
    assert sellers.site_for("https://hasaki.vn/san-pham/x.html", "phone") is None
    assert sellers.site_for("https://shopee.vn/x", "beauty") is None


def test_retailers_json_id_reuses_the_existing_site(review_dir):
    site = sellers.site_for("https://fptshop.com.vn/dien-thoai/x", "phone")
    assert site.id == "fptshop" and site.legal_entity_name  # the retailers.json entry, with its legal entity


def test_missing_dir_and_malformed_file_are_skipped(review_dir, tmp_path):
    assert sellers.sellers_by_category(tmp_path / "nope") == {}
    assert "fashion" not in sellers.sellers_by_category(review_dir)


def test_an_unranked_seller_is_not_used_even_with_use_for_price(review_dir):
    # 01/12 review: household businesses and a multi-seller market were "chưa xếp" yet "use_for_price"
    data = json.loads((review_dir / "beauty.json").read_text(encoding="utf-8"))
    data["sites"].append(_seller("hokinhdoanh", "hokinhdoanh.vn", tier="chưa xếp"))
    (review_dir / "beauty.json").write_text(json.dumps(data), encoding="utf-8")
    sellers.reset()
    assert [s.id for s in sellers.sellers_by_category(review_dir)["beauty"]] == ["hasaki"]


def test_a_missing_tax_id_is_empty_not_the_word_none(review_dir):
    assert sellers.sellers_by_category(review_dir)["beauty"][0].tax_id == ""


def test_fetch_config_switches_reviewed_sellers_on_and_never_do_not_use(review_dir):
    cfg = sellers.fetch_config()
    assert "hasaki" in cfg.enabled_ids() and "fakeshop" not in cfg.sites
    assert "dienmayxanh" in cfg.sites  # retailers.json sites stay in the fetcher's config


def test_the_real_review_files_load(monkeypatch):
    real = sellers.default_review_dir()
    if not real.exists():
        pytest.skip("no review files yet")
    files = sorted(p.stem for p in real.glob("*.json"))
    sellers.reset()
    got = sellers.sellers_by_category(real)
    assert files and all(cat in sellers.CATEGORIES for cat in files)
    assert sum(len(v) for v in got.values()) > 0  # a schema drift that skips everything must fail here


def test_the_shared_page_fetcher_knows_reviewed_sellers(review_dir, monkeypatch):
    from momo_agent.retail import pages
    monkeypatch.setattr(pages, "_FETCHER", None)
    assert "hasaki" in pages._fetcher().config.sites
