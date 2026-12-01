"""Shared fakes for the tests of momo_agent/retail/ (ported 01/12 from the momo-techday-2026 prototype) (no network, no real clock, no real Anthropic client).

Imported by tests/test_retailers_*.py. It holds no test itself. The autouse fixture `clean_retailer_env` clears the
RETAILER_* switches, which tests/conftest.py does not know about; every test module imports it.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional, Union

import httpx
import pytest

from momo_agent.retail.config import ALL_ENVS, load_config
from momo_agent.retail.fetch import VN_TZ, ChatBudget, PoliteFetcher, SharedState

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "retailers"
NOW = datetime(2026, 11, 29, 10, 0, tzinfo=VN_TZ)

DMX = "https://www.dienmayxanh.com"
TGDD = "https://www.thegioididong.com"
FPT = "https://fptshop.com.vn"
HH = "https://hoanghamobile.com"
CPS = "https://cellphones.com.vn"
MM = "https://mediamart.vn"
GEAR = "https://gearvn.com"
VTS = "https://viettelstore.vn"

DMX_PAGE = DMX + "/dien-thoai/iphone-16-pro-max"
TGDD_PAGE = TGDD + "/dtdd/iphone-16-pro-max"
FPT_PAGE = FPT + "/dien-thoai/iphone-16-pro-max"
HH_WH5 = HH + "/tai-nghe/tai-nghe-chup-tai-sony-wh-1000xm5-chinh-hang"
HH_GONE = HH + "/dien-thoai/iphone-16-pro-max"
MM_PAGE = MM + "/smartphones/apple-iphone-16-pro-max-256gb"
VTS_PAGE = VTS + "/dien-thoai/iphone-17-pro-max-pid355086.html"


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def clean_retailer_env(monkeypatch):
    """Clears the RETAILER_* switches, and fails the test if any FakeTransport it built got a URL it was not given."""
    for name in ALL_ENVS:
        monkeypatch.delenv(name, raising=False)
    FakeTransport.instances.clear()
    yield
    stray = [u for t in FakeTransport.instances for u in t.unexpected]
    FakeTransport.instances.clear()
    assert stray == [], f"requests to URLs the test did not route: {stray}"


def switch_on(monkeypatch, *sites: str) -> None:
    monkeypatch.setenv("ENABLE_RETAIL_PAGES", "1")
    monkeypatch.setenv("RETAILER_SITES", ",".join(sites))


class FakeClock:
    """Monotonic clock and sleep: sleeping only moves the clock."""

    def __init__(self, start: float = 1000.0) -> None:
        self.t = start
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.t

    def sleep(self, s: float) -> None:
        self.sleeps.append(s)
        self.t += s


class FakeNow:
    def __init__(self, when: datetime = NOW) -> None:
        self.when = when

    def __call__(self) -> datetime:
        return self.when


Route = Union[str, bytes, tuple]


class FakeTransport:
    """httpx transport answering only the URLs it was given. Any other URL is recorded in `unexpected` and answered
    with 599, so a test sees it instead of a real network call."""

    instances: list["FakeTransport"] = []

    def __init__(self, routes: Optional[dict[str, Route]] = None) -> None:
        self.routes: dict[str, Route] = dict(routes or {})
        self.requests: list[httpx.Request] = []
        self.unexpected: list[str] = []
        self.transport = httpx.MockTransport(self._handle)
        FakeTransport.instances.append(self)

    @property
    def urls(self) -> list[str]:
        return [str(r.url) for r in self.requests]

    def count(self, url: str) -> int:
        return sum(1 for u in self.urls if u == url)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        url = str(request.url)
        route = self.routes.get(url)
        if route is None:
            self.unexpected.append(url)
            return httpx.Response(599, text="unexpected")
        if callable(route):
            route = route(request)
        status, body, headers = 200, route, {}
        if isinstance(route, tuple):
            status, body = route[0], route[1]
            headers = route[2] if len(route) > 2 else {}
        if isinstance(body, str):
            body = body.encode("utf-8")
        if "content-type" not in {k.lower() for k in headers}:
            guess = "text/plain; charset=utf-8" if url.endswith("robots.txt") else \
                "application/xml" if url.endswith(".xml") or "sitemap" in url else "text/html; charset=utf-8"
            headers = {**headers, "content-type": guess}
        return httpx.Response(status, content=body, headers=headers)


def robots_routes() -> dict[str, Route]:
    return {
        DMX + "/robots.txt": fixture("robots_dmx.txt"),
        TGDD + "/robots.txt": fixture("robots_tgdd.txt"),
        FPT + "/robots.txt": fixture("robots_fpt.txt"),
        CPS + "/robots.txt": fixture("robots_cellphones.txt"),
        GEAR + "/robots.txt": fixture("robots_gearvn.txt"),
        MM + "/robots.txt": fixture("robots_mediamart.txt"),
        HH + "/robots.txt": "User-agent: *\nAllow: /\nDisallow: /tim-kiem\nDisallow: /Ajax/\nSitemap: " + HH + "/sitemap.xml\n",
        VTS + "/robots.txt": "User-agent: *\nDisallow: /admin/\nSitemap: " + VTS + "/sitemap.xml\n",
    }


def make_fetcher(transport: FakeTransport, *, clock: Optional[FakeClock] = None, now: Optional[FakeNow] = None,
                 state: Optional[SharedState] = None, config=None, per_site: Optional[int] = None) -> PoliteFetcher:
    clock = clock or FakeClock()
    budget = ChatBudget(per_site) if per_site is not None else None
    return PoliteFetcher(config or load_config(), transport=transport.transport, state=state or SharedState(),
                         clock=clock, sleep=clock.sleep, now=now or FakeNow(), budget=budget)




class FakeAnthropic:
    """Stands in for anthropic.Anthropic(): `.messages.create(**kwargs)` returns the queued replies in order.
    A reply is a dict (sent back as JSON text), a str (sent as is), an Exception (raised), or a
    ("refusal" | "max_tokens", dict) pair for a stop reason."""

    def __init__(self, *replies: Any) -> None:
        self.replies = list(replies)
        self.calls: list[dict] = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        if not self.replies:
            raise AssertionError("FakeAnthropic: no reply queued")
        reply = self.replies.pop(0)
        stop = "end_turn"
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, tuple):
            stop, reply = reply
        text = reply if isinstance(reply, str) else json.dumps(reply, ensure_ascii=False)
        return SimpleNamespace(content=[SimpleNamespace(type="thinking", thinking=""),
                                        SimpleNamespace(type="text", text=text)], stop_reason=stop)

    def payload(self, i: int = -1) -> dict:
        """The JSON data of the user message of call i."""
        content = self.calls[i]["messages"][0]["content"]
        return json.loads(content.split("\n", 1)[1])
