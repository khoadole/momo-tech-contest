"""app/data/retailers.json and the switches of app/sources/retailers/config.py. No network."""
from __future__ import annotations

import json
import re

from momo_agent.retail import config as cfg
from momo_agent.retail.config import CONFIG_PATH, VERDICTS, load_config
from momo_agent.retail.fetch import is_hard_blocked
from test_retailers_support import clean_retailer_env, switch_on  # noqa: F401

RAW = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
NOTE_SITES = {"thegioididong", "dienmayxanh", "topzone", "fptshop", "cellphones", "hoanghamobile", "didongviet",
              "viettelstore", "phongvu", "gearvn", "nguyenkim", "mediamart", "samsung", "apple", "xiaomi"}


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


KHUY_ON = {"dienmayxanh", "thegioididong", "fptshop", "viettelstore", "cellphones", "hoanghamobile", "phongvu",
           "mediamart"}  # Khuy 01/12: read prices on these (all 7 groups, contest app taken as non-commercial)


def test_every_site_of_the_note_is_listed_and_only_the_approved_ones_are_on():
    assert {s["id"] for s in RAW["sites"]} == NOTE_SITES
    assert {s["id"] for s in RAW["sites"] if s["enabled"]} == KHUY_ON
    c = load_config()
    assert set(c.enabled_ids()) == KHUY_ON
    assert cfg.is_enabled_by_env(c) is False  # still nothing is sent until ENABLE_RETAIL_PAGES=1


def test_each_site_has_the_required_fields():
    for s in RAW["sites"]:
        sid = s["id"]
        assert s["name"] and s["legal_entity"]["name"] and s["legal_entity"]["tax_id"].isdigit(), sid
        assert s["legal_entity"]["source"], sid
        assert s["domains"] and s["hosts"] and s["base_url"].startswith("https://"), sid
        assert s["tier"] in RAW["tier_values"] and s["tier_source"], sid
        assert s["robots"]["url"].endswith("/robots.txt") and s["robots"]["summary"], sid
        assert s["robots"]["read_on"] == "2026-11-29", sid
        assert s["verdict"] in VERDICTS and s["verdict_vi"] and s["verdict_source"], sid
        assert isinstance(s["product_url_patterns"], list) and isinstance(s["sitemaps"], list), sid
        assert s["min_interval_s"] >= 2, sid
        if s["terms"]:
            for t in s["terms"]:
                assert t["quote"] and t["read_on"] == "2026-11-29", sid
                assert t["url"] is None or t["url"].startswith("https://"), sid
        if not s["terms"] or any(t["url"] is None for t in s["terms"]):
            assert s.get("terms_missing_reason"), sid
        for p in s["product_url_patterns"]:
            re.compile(p)
        for example in s["product_url_examples"]:
            assert load_config().site(sid).is_product_url(s["base_url"] + example), (sid, example)


def test_verdicts_follow_the_feasibility_note():
    v = {s["id"]: s["verdict"] for s in RAW["sites"]}
    assert {k for k, x in v.items() if x == "use_for_price"} == {"thegioididong", "dienmayxanh", "fptshop",
                                                                  "viettelstore"}
    assert {k for k, x in v.items() if x == "pending_commercial"} == {"cellphones", "hoanghamobile", "phongvu",
                                                                       "mediamart"}
    assert v["gearvn"] == "pending_ai_signal" and v["nguyenkim"] == "insufficient_data"
    assert v["topzone"] == "dropped_same_entity"
    assert {k for k, x in v.items() if x == "do_not_use"} == {"didongviet", "samsung", "apple", "xiaomi"}


def test_dmx_group_is_one_legal_entity():
    c = load_config()
    ids = {s.id for s in c.same_entity(c.site("dienmayxanh"))}
    assert ids == {"dienmayxanh", "thegioididong", "topzone"}
    assert c.site("fptshop").entity_id != c.site("dienmayxanh").entity_id


def test_no_marketplace_and_no_fiction_in_the_file():
    for s in RAW["sites"]:
        for h in s["hosts"] + s["domains"]:
            assert not is_hard_blocked(h), h
    text = CONFIG_PATH.read_text(encoding="utf-8")
    assert ".example" not in text and "chomau" not in text
    for s in _strings(RAW):
        assert "—" not in s and "–" not in s, s
        assert "an toàn" not in s.lower(), s


def test_env_list_replaces_the_file_flags(monkeypatch):
    c = load_config()
    monkeypatch.setenv("RETAILER_SITES", "dmx, fptshop ,unknown-site")
    assert c.enabled_ids() == ["dienmayxanh", "fptshop"]
    assert cfg.is_enabled_by_env(c) is False          # kill switch still off
    monkeypatch.setenv("ENABLE_RETAIL_PAGES", "1")
    assert cfg.is_enabled_by_env(c) is True
    monkeypatch.setenv("ENABLE_RETAIL_PAGES", "true")       # only exactly "1"
    assert cfg.is_enabled_by_env(c) is False


def test_do_not_use_sites_can_never_be_switched_on(monkeypatch):
    switch_on(monkeypatch, "samsung", "apple", "xiaomi", "didongviet", "viettel")
    c = load_config()
    assert c.enabled_ids() == ["viettelstore"]
    assert all(not c.site(s).can_enable for s in ("samsung", "apple", "xiaomi", "didongviet"))


def test_site_ownership_respects_hosts_and_path_prefix():
    c = load_config()
    assert c.site_for_url("https://www.dienmayxanh.com/dien-thoai/iphone-16-pro-max").id == "dienmayxanh"
    assert c.site_for_url("https://dienmayxanh.com/x/y").id == "dienmayxanh"
    assert c.site_for_url("https://evil.dienmayxanh.com.vn/x") is None
    assert c.site_for_url("https://www.apple.com/vn/shop/buy-iphone").id == "apple"
    assert c.site_for_url("https://www.apple.com/us/shop/buy-iphone") is None
    assert c.site_for_url("https://www.apple.com/robots.txt").id == "apple"     # a prefixed site's own robots.txt
    assert c.site_for_url("https://shopee.vn/abc") is None
    site = c.site("viettelstore")
    assert site.is_product_url("https://viettelstore.vn/dien-thoai/iphone-17-pro-max-pid355086.html")
    assert not site.is_product_url("https://viettelstore.vn/dien-thoai/iphone-17-pro-max")
    assert not c.site("nguyenkim").is_product_url("https://www.nguyenkim.com/dien-thoai/abc")   # shape unknown


def test_switches_for_comments_model_and_llm(monkeypatch):
    assert cfg.comments_on() is False and cfg.agent_model() == "claude-haiku-5-5" and cfg.llm_switch_on() is True
    monkeypatch.setenv("RETAILER_COMMENTS", "1")
    monkeypatch.setenv("RETAILER_AGENT_MODEL", "claude-haiku-5-5-test")
    monkeypatch.setenv("RETAILER_AGENT_LLM", "0")
    assert cfg.comments_on() is True and cfg.agent_model() == "claude-haiku-5-5-test" and cfg.llm_switch_on() is False


def test_status_lists_every_site_without_sending_anything(monkeypatch):
    rows = cfg.status()
    assert len(rows) == 15 and not any(r["on"] for r in rows)
    switch_on(monkeypatch, "fptshop")
    rows = {r["id"]: r for r in cfg.status()}
    assert rows["fptshop"]["on"] is True and rows["fptshop"]["terms_urls"] == ["https://fptshop.com.vn/ho-tro/tos"]
    assert rows["apple"]["can_enable"] is False
