"""app/sources/retailers/fetch.py: robots.txt, hard block, allowlist, kill switch, spacing, budgets, locks, cache.
Every request goes to a fake transport; any URL it was not given is recorded in `unexpected`."""
from __future__ import annotations

from datetime import timedelta

import httpx

from momo_agent.retail.config import Site, config_from_sites, load_config
from momo_agent.retail.fetch import (
    DAILY_CAP_PER_SITE,
    MAX_PAGE_BYTES,
    PAGE_TTL_S,
    ROBOTS_TTL_S,
    USER_AGENT,
    RobotsRules,
    SharedState,
    is_hard_blocked,
    looks_like_challenge,
)
from test_retailers_support import (  # noqa: F401
    CPS,
    DMX,
    DMX_PAGE,
    FPT,
    FPT_PAGE,
    GEAR,
    MM,
    NOW,
    TGDD,
    TGDD_PAGE,
    FakeClock,
    FakeNow,
    FakeTransport,
    clean_retailer_env,
    fixture,
    make_fetcher,
    robots_routes,
    switch_on,
)

PAGE = "<html><body><h1>x</h1>1.000.000₫</body></html>"


def _routes(**extra):
    r = robots_routes()
    r.update(extra)
    return r


# ---------- robots.txt parsing (RFC 9309) ----------

def test_cellphones_strict_reading_blocks_any_query_and_the_sitemap_url():
    rules = RobotsRules.parse(fixture("robots_cellphones.txt"))
    assert rules.allowed("/iphone-16-pro-max.html")
    assert not rules.allowed("/iphone-16-pro-max.html?color=den")
    assert not rules.allowed(CPS + "/sitemap/sitemap_index.xml?v=google")
    assert not rules.allowed("/lapi/products") and not rules.allowed("/catalogsearch/result")
    assert rules.crawl_delay() is None             # "# Crawl-delay: 30" is a comment
    assert rules.sitemaps == [CPS + "/sitemap/sitemap_index.xml?v=google"]


def test_fpt_parameter_rules_and_longest_match():
    rules = RobotsRules.parse(fixture("robots_fpt.txt"))
    assert rules.allowed("/dien-thoai/iphone-16-pro-max")
    assert not rules.allowed("/dien-thoai/iphone-16-pro-max?sort=gia")
    assert not rules.allowed("/tim-kiem/iphone")
    longest = RobotsRules.parse("User-agent: *\nDisallow: /a\nAllow: /a/b\nDisallow: /a/b/c$\n")
    assert not longest.allowed("/a/x") and longest.allowed("/a/b/x") and not longest.allowed("/a/b/c")
    assert longest.allowed("/a/b/cd")
    tie = RobotsRules.parse("User-agent: *\nDisallow: /p\nAllow: /p\n")
    assert tie.allowed("/p")                       # Allow wins a tie


def test_group_for_our_token_beats_the_star_group_and_robots_txt_is_always_allowed():
    rules = RobotsRules.parse("User-agent: *\nDisallow: /\n\nUser-agent: HoiCanNhac-price-agent\nAllow: /dtdd/\n"
                              "Disallow: /\n")
    assert rules.allowed("/dtdd/iphone") and not rules.allowed("/laptop/x")
    assert RobotsRules.parse("User-agent: *\nDisallow: /\n").allowed("/robots.txt")


def test_crawl_delay_and_ai_signals():
    assert RobotsRules.parse(fixture("robots_tgdd.txt")).crawl_delay() == 5.0
    assert RobotsRules.parse(fixture("robots_mediamart.txt")).crawl_delay() is None   # only GPTBot's group has one
    gear = RobotsRules.parse(fixture("robots_gearvn.txt"))
    assert gear.allowed("/products/x")
    assert gear.named_agent_disallows(["claudebot"], "/products/x")
    assert not gear.ai_input_denied()
    dmx = RobotsRules.parse(fixture("robots_dmx.txt"))
    assert dmx.allowed(DMX_PAGE) and not dmx.allowed("/aj/price")
    assert not dmx.named_agent_disallows(["claudebot", "claude-user"], DMX_PAGE)
    assert RobotsRules.parse("Content-Signal: ai-input=no\nUser-agent: *\nAllow: /\n").ai_input_denied()


# ---------- the gate ----------

def test_kill_switch_off_sends_nothing(monkeypatch):
    monkeypatch.setenv("RETAILER_SITES", "dienmayxanh")      # a site is on, the global switch is not
    t = FakeTransport(_routes(**{DMX_PAGE: PAGE}))
    f = make_fetcher(t)
    assert f.fetch(DMX_PAGE).status == "kill_switch"
    assert t.requests == []


def test_disabled_and_unusable_sites_are_skipped(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport(_routes(**{DMX_PAGE: PAGE}))
    f = make_fetcher(t)
    assert f.fetch(DMX_PAGE).status == "site_disabled"
    assert f.fetch("https://www.samsung.com/vn/smartphones/galaxy-s24/").status == "site_not_usable"
    assert f.fetch("https://www.example-not-listed.vn/p/1").status == "not_listed"
    assert f.fetch("http://fptshop.com.vn/dien-thoai/iphone-16-pro-max").status == "bad_url"
    assert t.requests == []


def test_shopee_and_lazada_are_blocked_even_when_a_config_lists_them(monkeypatch):
    for u in ("https://shopee.vn/x-i.1.2", "https://m.shopee.vn/abc", "https://lazada.vn/products/x-i1.html",
              "https://www.lazada.vn/", "https://shopee.sg/x", "https://shopeemall.xyz/y", "https://shp.ee/abc",
              "lazada.co.th"):
        assert is_hard_blocked(u), u
    assert not is_hard_blocked("https://fptshop.com.vn/dien-thoai/x")
    bad = Site(id="shopee", name="Shopee", hosts=("shopee.vn", "www.lazada.vn"), base_url="https://shopee.vn",
               entity_id="x", verdict="use_for_price", enabled_default=True)
    t = FakeTransport({"https://shopee.vn/robots.txt": "User-agent: *\nAllow: /\n",
                       "https://shopee.vn/p/1": PAGE, "https://www.lazada.vn/p/1": PAGE})
    monkeypatch.setenv("ENABLE_RETAIL_PAGES", "1")
    f = make_fetcher(t, config=config_from_sites([bad]))
    assert f.fetch("https://shopee.vn/p/1").status == "blocked_domain"
    assert f.fetch("https://www.lazada.vn/p/1").status == "blocked_domain"
    assert t.requests == []


# ---------- robots decisions through the fetcher ----------

def test_robots_allow_then_deny_and_cache_24h(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport(_routes(**{FPT_PAGE: PAGE, FPT_PAGE + "-x": PAGE}))
    clock = FakeClock()
    f = make_fetcher(t, clock=clock, per_site=50)
    assert f.fetch(FPT_PAGE).ok
    denied = f.fetch(FPT_PAGE + "?sort=gia")
    assert denied.status == "robots_denied"
    assert t.urls == [FPT + "/robots.txt", FPT_PAGE]          # one robots read, the denied URL never requested
    assert t.requests[0].headers["user-agent"] == USER_AGENT == "HoiCanNhac-price-agent/0.1 (+contest prototype)"
    clock.t += ROBOTS_TTL_S + 1
    assert f.fetch(FPT_PAGE + "-x").ok                        # robots read again after 24 h
    assert t.count(FPT + "/robots.txt") == 2
    assert t.unexpected == []


def test_robots_failure_denies_the_whole_site(monkeypatch):
    switch_on(monkeypatch, "fptshop", "dienmayxanh", "thegioididong")

    def boom(request):
        raise httpx.ConnectError("no route", request=request)

    t = FakeTransport({FPT + "/robots.txt": (500, "oops"), DMX + "/robots.txt": (404, "not found"),
                       TGDD + "/robots.txt": boom, FPT_PAGE: PAGE, DMX_PAGE: PAGE, TGDD_PAGE: PAGE})
    f = make_fetcher(t)
    assert f.fetch(FPT_PAGE).status == "robots_unavailable"
    assert f.fetch(DMX_PAGE).status == "robots_unavailable"     # stricter than RFC 9309 on purpose
    assert f.fetch(TGDD_PAGE).status == "robots_unavailable"
    assert FPT_PAGE not in t.urls and DMX_PAGE not in t.urls and TGDD_PAGE not in t.urls


def test_robots_served_as_html_is_a_failure(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport({FPT + "/robots.txt": ("<html><body>Đăng nhập</body></html>"), FPT_PAGE: PAGE})
    f = make_fetcher(t)
    assert f.fetch(FPT_PAGE).status == "robots_unavailable"
    assert FPT_PAGE not in t.urls


# ---------- spacing, budget, daily cap ----------

def test_rate_limit_spaces_requests_and_uses_crawl_delay(monkeypatch):
    switch_on(monkeypatch, "fptshop", "thegioididong")
    t = FakeTransport(_routes(**{FPT_PAGE: PAGE, FPT_PAGE + "-2": PAGE, TGDD_PAGE: PAGE, TGDD_PAGE + "-2": PAGE}))
    clock = FakeClock()
    f = make_fetcher(t, clock=clock, per_site=10)
    assert f.fetch(FPT_PAGE).ok and f.fetch(FPT_PAGE + "-2").ok
    assert clock.sleeps == [2.0, 2.0]                         # robots -> page -> page, 2 s apart (retailers.json)
    clock.sleeps.clear()
    assert f.fetch(TGDD_PAGE).ok and f.fetch(TGDD_PAGE + "-2").ok
    assert clock.sleeps == [5.0, 5.0]                         # robots says Crawl-delay: 5 (also the JSON value)


def test_busy_site_is_skipped_without_a_request(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport(_routes(**{FPT_PAGE: PAGE}))
    state = SharedState()
    clock = FakeClock()
    f = make_fetcher(t, clock=clock, state=state)
    state.next_slot["fptshop"] = clock.t + 60                 # another chat booked the site far ahead
    assert f.fetch(FPT_PAGE).status == "busy"                 # even robots.txt waits its turn
    assert t.requests == [] and clock.sleeps == []
    assert "fptshop" not in state.robots                      # a busy robots read is not cached as a failure


def test_per_chat_budget_and_new_chat(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    pages = {FPT_PAGE + f"-{i}": PAGE for i in range(7)}
    t = FakeTransport(_routes(**pages))
    f = make_fetcher(t)
    results = [f.fetch(u).status for u in pages]
    assert results == ["ok", "ok", "ok", "ok", "budget", "budget", "budget"]   # robots + 4 pages = 5 per chat
    g = f.new_chat()
    assert g.fetch(FPT_PAGE + "-5").ok                       # fresh budget, robots still cached
    assert t.count(FPT + "/robots.txt") == 1


def test_daily_cap(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport(_routes(**{FPT_PAGE: PAGE}))
    state = SharedState()
    f = make_fetcher(t, state=state)
    state.daily[("fptshop", NOW.date())] = DAILY_CAP_PER_SITE
    assert f.fetch(FPT_PAGE).status == "daily_cap"
    assert t.requests == []


# ---------- locks ----------

def test_429_locks_the_site_for_the_rest_of_the_day(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport(_routes(**{FPT_PAGE: (429, "slow down"), FPT_PAGE + "-b": PAGE}))
    now = FakeNow()
    state = SharedState()
    f = make_fetcher(t, now=now, state=state, per_site=20)
    assert f.fetch(FPT_PAGE).status == "http_429"
    assert f.fetch(FPT_PAGE + "-b").status == "locked"
    assert t.urls == [FPT + "/robots.txt", FPT_PAGE]
    g = f.new_chat()
    assert g.fetch(FPT_PAGE + "-b").status == "locked"        # every chat of the process
    now.when = NOW + timedelta(days=1)
    assert g.fetch(FPT_PAGE + "-b").ok                         # next day (Vietnam time)


def test_403_and_challenge_pages_lock_too(monkeypatch):
    switch_on(monkeypatch, "fptshop", "dienmayxanh")
    t = FakeTransport(_routes(**{FPT_PAGE: (403, "forbidden"), DMX_PAGE: fixture("page_challenge.html"),
                                 DMX_PAGE + "-b": PAGE}))
    f = make_fetcher(t, per_site=20)
    assert f.fetch(FPT_PAGE).status == "http_403"
    assert f.fetch(DMX_PAGE).status == "challenge"
    assert f.fetch(DMX_PAGE + "-b").status == "locked"
    assert looks_like_challenge({"cf-mitigated": "challenge"}, "<html></html>")
    assert not looks_like_challenge({}, '<html><title>iPhone</title><div class="g-recaptcha"></div></html>')


# ---------- cache, redirects, size ----------

def test_page_cache_6h(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport(_routes(**{FPT_PAGE: PAGE}))
    clock = FakeClock()
    f = make_fetcher(t, clock=clock, per_site=20)
    first = f.fetch(FPT_PAGE)
    second = f.fetch(FPT_PAGE)
    assert first.ok and not first.from_cache and second.ok and second.from_cache
    assert t.count(FPT_PAGE) == 1
    clock.t += PAGE_TTL_S + 1
    assert not f.fetch(FPT_PAGE).from_cache and t.count(FPT_PAGE) == 2


def test_redirects_only_within_the_site_without_query(monkeypatch):
    switch_on(monkeypatch, "dienmayxanh")
    moved = DMX + "/dien-thoai/iphone-16-pro-max-moi"
    t = FakeTransport(_routes(**{
        DMX_PAGE: (301, "", {"location": "/dien-thoai/iphone-16-pro-max-moi?key=abc&sc=new"}),
        moved: PAGE,
        DMX + "/dien-thoai/to-shopee": (302, "", {"location": "https://shopee.vn/x-i.1.2"}),
        DMX + "/dien-thoai/to-other": (302, "", {"location": "https://www.other-shop.vn/p"}),
    }))
    f = make_fetcher(t, per_site=20)
    r = f.fetch(DMX_PAGE)
    assert r.ok and r.final_url == moved
    assert f.fetch(DMX + "/dien-thoai/to-shopee").status == "redirect_offsite"
    assert f.fetch(DMX + "/dien-thoai/to-other").status == "redirect_offsite"
    assert {httpx.URL(u).host for u in t.urls} == {"www.dienmayxanh.com"}
    assert t.unexpected == []


def test_too_large_page_is_dropped(monkeypatch):
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport(_routes(**{FPT_PAGE: b"<html>" + b"a" * (MAX_PAGE_BYTES + 10)}))
    f = make_fetcher(t)
    assert f.fetch(FPT_PAGE).status == "too_large"


def test_llm_may_read_follows_anthropic_groups(monkeypatch):
    switch_on(monkeypatch, "gearvn", "dienmayxanh")
    gear_page = GEAR + "/products/tai-nghe-chong-on-sony-wh-1000xm4"
    t = FakeTransport(_routes(**{gear_page: PAGE, DMX_PAGE: PAGE}))
    f = make_fetcher(t, per_site=20)
    assert f.fetch(gear_page).ok and f.fetch(DMX_PAGE).ok
    assert f.llm_may_read(gear_page) is False      # robots disallows ClaudeBot there
    assert f.llm_may_read(DMX_PAGE) is True        # ClaudeBot shares the "*" group, which allows the page
    assert f.llm_may_read(MM + "/x/y") is False    # robots never read


def test_config_is_the_real_file_by_default():
    assert load_config().site("fptshop").min_interval_s == 2.0


def test_a_long_crawl_delay_is_kept_without_waiting(monkeypatch):
    """Pharmacity asks Crawl-delay: 20 (01/12) and was never read ("busy"): now one page per 20 s, never a sleep in a
    chat, and the robots.txt read does not use up that turn (Khuy 01/12: "cứ đọc và trả lại kết quả")."""
    switch_on(monkeypatch, "fptshop")
    t = FakeTransport({**_routes(**{FPT_PAGE: PAGE, FPT_PAGE + "-2": PAGE, FPT_PAGE + "-3": PAGE}),
                       FPT + "/robots.txt": "User-agent: *\nCrawl-delay: 20\n"})
    clock = FakeClock()
    f = make_fetcher(t, clock=clock, per_site=10)
    assert f.fetch(FPT_PAGE).ok                          # robots.txt, then the page at once
    assert f.fetch(FPT_PAGE + "-2").status == "busy"     # 20 s have not passed: skipped, not slept
    clock.t += 21
    assert f.fetch(FPT_PAGE + "-3").ok
    assert sum(clock.sleeps) <= 2.0
