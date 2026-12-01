"""Polite fetcher for retailer pages: the only code in this package that sends HTTP requests.

Every URL, whatever its origin (a pasted link, robots.txt, a redirect `Location`, a `Sitemap:` line, a sitemap
`<loc>`, a URL another price source found), goes through the same gate in `PoliteFetcher.fetch`, in this order:
1. Hard block: shopee.vn, lazada.vn, every host whose first label starts with "shopee" or "lazada" (their other
   countries and look-alikes) and Shopee's short-link host shp.ee are refused before anything else, even if a
   configuration file listed them (their terms ban automated collection; Lazada's terms of 26/11/2026 art. 1.6(a)
   also ban AI tools; docs/DESIGN.md).
2. Kill switch: env ENABLE_RETAIL_PAGES must be exactly "1".
3. Allowlist: the host (and path prefix) must be an official host of a site in app/data/retailers.json, over https,
   with no user name or password in the URL and no port other than 443 (review round 4, R8: "https://a:b@host/..."
   made the HTTP client send an Authorization header to the retailer, and ":8443" went to a port whose robots.txt
   was never read).
4. The site must be switched on (config.RetailerConfig.enabled_ids; a `do_not_use` site never is).
5. The site must not be locked: after HTTP 403, 429 or 503, or a challenge page (Cloudflare "Just a moment",
   captcha), the site gets no request for at least LOCK_MIN_S (6 hours) and at least until the end of the day
   (Vietnam time) in this process. Before review round 4 (R6) the lock ended at midnight, so a 429 at 23:58 lasted
   two minutes.
6. robots.txt: read once per site and kept 24 hours; parsed by `RobotsRules` (RFC 9309: groups, longest match
   wins, Allow wins a tie, `*` and `$`). Python's urllib.robotparser is not used because it ignores `*` and `$`, so
   it would read CellphoneS's `Disallow: /*?*` as allowing everything (the two readings in the feasibility note).
   When robots.txt cannot be read (network error, any HTTP status other than 200, an HTML page, a redirect loop)
   every path of that site is denied; the failure is kept 1 hour. Denying on a 404 is stricter than RFC 9309
   (which allows everything then). Claude đề xuất (chưa ai duyệt)
7. Budget: at most MAX_REQUESTS_PER_SITE_PER_CHAT requests per site per chat (one PoliteFetcher per chat, from
   `new_chat()`), and DAILY_CAP_PER_SITE per site per day in this process.
8. Spacing: request starts to one site are at least `min_interval_s` apart (the site's value in retailers.json, or
   its robots Crawl-delay for our group if larger), shared by every chat of the process. A request that would wait
   longer than that interval plus QUEUE_EXTRA_WAIT_S is skipped ("busy"). Since review round 4 (R5) a chat never
   sleeps for an interval above MAX_INTERVAL_S (a Crawl-delay of 3600 made a chat sleep an hour); since 01/12 such a
   site still gets a page when its last page is at least that interval ago, else "busy" (Pharmacity, Crawl-delay
   20, was never read before), and one chat waits at most CHAT_WAIT_BUDGET_S in total for one site (a cold chat on Thế Giới Di Động,
   Crawl-delay 5, slept 20 s); a request past that budget is skipped ("busy").
Then one GET with an honest User-Agent, no cookies (the client's cookie jar never stores one, so a Set-Cookie is
never sent back: review round 4, R4), no redirect following by the HTTP client: up to MAX_REDIRECTS
redirects are followed by this code, only to the same site, query string dropped, each target through the gate.
Responses larger than the size cap are dropped. Product pages are kept in memory for PAGE_TTL_S (6 hours).

Every limit below is Claude đề xuất (chưa ai duyệt) unless it names another origin. Nothing is logged with the
user's text or a pasted link: log lines carry the site id and the kind of request only.
"""
from __future__ import annotations

import http.cookiejar
import logging
import re
import threading
import time
import zlib
from collections import OrderedDict, deque
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable, Iterable, Optional
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

import httpx

from momo_agent.retail.config import RetailerConfig, Site, kill_switch_on, load_config

log = logging.getLogger(__name__)

USER_AGENT = "HoiCanNhac-price-agent/0.1 (+contest prototype)"   # from the task text of 2026-11-29
ROBOTS_TOKEN = "hoicannhac-price-agent"                            # product token of USER_AGENT, lowercased
# Anthropic's crawler and agent tokens. A robots group naming one of them that disallows a page means the page text
# is not sent to Claude, even though our own fetcher may read the page (GearVN blocks ClaudeBot). Claude đề xuất
ANTHROPIC_AGENT_TOKENS = ("claudebot", "claude-user", "claude-web", "anthropic-ai")
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,text/plain;q=0.8,*/*;q=0.5",
    "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.5",
}

CONNECT_TIMEOUT_S = 5.0          # note khả thi mục 3.5 (kết nối 5 giây, đọc 10 giây, không thử lại)
READ_TIMEOUT_S = 10.0
MAX_PAGE_BYTES = 3_000_000       # note khả thi mục 3.3 (giới hạn 3 MB; trang FPT Shop 1,48 MB)
MAX_SITEMAP_BYTES = 10_000_000   # Claude đề xuất (chưa ai duyệt); the sitemap protocol allows up to 50 MB
MAX_ROBOTS_BYTES = 512_000       # RFC 9309 asks parsers to read at least 500 KiB
ROBOTS_TTL_S = 24 * 3600.0       # note khả thi mục 3.5
ROBOTS_FAILURE_TTL_S = 3600.0    # Claude đề xuất (chưa ai duyệt)
PAGE_TTL_S = 6 * 3600.0          # from the task text of 2026-11-29
PAGE_CACHE_MAX_BYTES = 50_000_000  # Claude đề xuất (chưa ai duyệt)
MAX_REDIRECTS = 2                # note khả thi mục 3.3
QUEUE_EXTRA_WAIT_S = 3.0         # note khả thi mục 3.5 ("chờ tối đa trong hàng đợi 3 giây")
# robots + sitemap index + discover.MAX_CHILD_SITEMAPS (2) child files + the page, so a first chat with cold caches can
# still read the page; with warm caches a chat sends 1 request per site. Claude đề xuất (chưa ai duyệt): the note
# proposed 2 per site per chat assuming sitemaps were read outside chats.
MAX_REQUESTS_PER_SITE_PER_CHAT = 5
DAILY_CAP_PER_SITE = 500         # note khả thi mục 3.5
# Review round 4 (R5). Claude đề xuất (chưa ai duyệt), from the reviewer's example values: a site asking for more than
# 10 s between requests is not asked during a chat, and one chat waits at most 10 s in total for one site (the
# reviewer proposed 8 s; 10 s keeps two requests 5 s apart on Thế Giới Di Động, whose robots.txt says Crawl-delay: 5).
MAX_INTERVAL_S = 10.0
CHAT_WAIT_BUDGET_S = 10.0
LOCK_HTTP_STATUSES = frozenset({403, 429, 503})   # note khả thi mục 3.3
# Review round 4 (R6): a lock lasts at least 6 hours (the reviewer cites note khả thi mục 3.5; not re-read here) and at
# least until the end of the Vietnam day.
LOCK_MIN_S = 6 * 3600.0
VN_TZ = timezone(timedelta(hours=7))
_LOG_MAX = 500

# ---------------------------------------------------------------- hard block

HARD_BLOCKED_DOMAINS = ("shopee.vn", "lazada.vn")
_HARD_BLOCKED_HOSTS = frozenset({"shp.ee"})
_HARD_BLOCKED_LABEL_RE = re.compile(r"^(?:shopee|lazada)", re.IGNORECASE)


def host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").rstrip(".").lower()
    except ValueError:
        return ""


def is_hard_blocked(url_or_host: str) -> bool:
    """True for shopee.vn, lazada.vn and their subdomains, any host whose first label starts with "shopee" or
    "lazada" (shopee.sg, lazada.co.th, shopeemall.xyz), and shp.ee. Never fetched, whatever the configuration."""
    if not isinstance(url_or_host, str):
        return True
    text = url_or_host.strip()
    host = host_of(text) if "/" in text or ":" in text else text.rstrip(".").lower()
    if not host:
        return False
    if host in _HARD_BLOCKED_HOSTS or any(host == d or host.endswith("." + d) for d in HARD_BLOCKED_DOMAINS):
        return True
    return any(_HARD_BLOCKED_LABEL_RE.match(label) for label in host.split("."))


def strip_query(url: str) -> str:
    """The URL without query string and fragment, host lowercased."""
    parts = urlsplit(url.strip())
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path or "/", "", ""))


def _path_and_query(url: str) -> str:
    parts = urlsplit(url)
    path = parts.path or "/"
    return path + ("?" + parts.query if parts.query else "")


# ---------------------------------------------------------------- robots.txt (RFC 9309)

@dataclass
class _Group:
    agents: list[str] = field(default_factory=list)
    rules: list[tuple[bool, str]] = field(default_factory=list)   # (allow, pattern)
    crawl_delay: Optional[float] = None


def _pattern_regex(pattern: str) -> "re.Pattern[str]":
    anchored = pattern.endswith("$")
    body = pattern[:-1] if anchored else pattern
    rx = "".join(".*" if ch == "*" else re.escape(ch) for ch in body)
    return re.compile(rx + ("$" if anchored else ""), re.DOTALL)


def _agent_token(value: str) -> str:
    v = value.strip().lower()
    return v.split("/")[0].split()[0] if v else ""


class RobotsRules:
    """One robots.txt. `allowed(url)` follows RFC 9309 for the product token: the groups naming it (merged), else
    the `*` groups (merged), else everything is allowed; the longest matching pattern wins and Allow wins a tie."""

    def __init__(self, groups: list[_Group], sitemaps: list[str], content_signals: list[dict[str, str]]) -> None:
        self.groups = groups
        self.sitemaps = sitemaps
        self.content_signals = content_signals

    @classmethod
    def parse(cls, text: str) -> "RobotsRules":
        groups: list[_Group] = []
        sitemaps: list[str] = []
        signals: list[dict[str, str]] = []
        current: Optional[_Group] = None
        last_was_agent = False
        for raw in (text or "").splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            key, _, value = line.partition(":")
            key = key.strip().lower()
            value = value.strip()
            if key == "user-agent":
                if current is None or not last_was_agent:
                    current = _Group()
                    groups.append(current)
                current.agents.append(_agent_token(value) if value.strip() != "*" else "*")
                last_was_agent = True
                continue
            if key in ("allow", "disallow"):
                last_was_agent = False
                if current is None:
                    continue
                if key == "disallow" and not value:
                    continue   # "Disallow:" with no path allows everything
                current.rules.append((key == "allow", value))
                continue
            if key == "crawl-delay":
                last_was_agent = False
                if current is not None:
                    try:
                        current.crawl_delay = float(value)
                    except ValueError:
                        pass
                continue
            if key == "sitemap":
                if value:
                    sitemaps.append(value)
                continue
            if key == "content-signal":
                parsed: dict[str, str] = {}
                for part in value.split(","):
                    k, _, v = part.partition("=")
                    if k.strip():
                        parsed[k.strip().lower()] = v.strip().lower()
                if parsed:
                    signals.append(parsed)
                continue
        return cls(groups, sitemaps, signals)

    def _groups_for(self, token: str) -> list[_Group]:
        token = token.lower()
        named = [g for g in self.groups if token in g.agents]
        if named:
            return named
        return [g for g in self.groups if "*" in g.agents]

    def _verdict(self, groups: list[_Group], url_or_path: str) -> bool:
        target = url_or_path if url_or_path.startswith("/") else _path_and_query(url_or_path)
        if target.split("?", 1)[0] == "/robots.txt":
            return True
        target = unquote(target)
        best: Optional[tuple[int, bool]] = None
        for g in groups:
            for allow, pattern in g.rules:
                if not pattern:
                    continue
                if _pattern_regex(unquote(pattern)).match(target):
                    length = len(pattern)
                    if best is None or length > best[0] or (length == best[0] and allow and not best[1]):
                        best = (length, allow)
        return True if best is None else best[1]

    def allowed(self, url_or_path: str, token: str = ROBOTS_TOKEN) -> bool:
        return self._verdict(self._groups_for(token), url_or_path)

    def crawl_delay(self, token: str = ROBOTS_TOKEN) -> Optional[float]:
        delays = [g.crawl_delay for g in self._groups_for(token) if g.crawl_delay is not None]
        return max(delays) if delays else None

    def named_agent_disallows(self, tokens: Iterable[str], url_or_path: str) -> bool:
        """A group that names one of `tokens` itself (not `*`) disallows the URL."""
        for t in tokens:
            named = [g for g in self.groups if t.lower() in g.agents]
            if named and not self._verdict(named, url_or_path):
                return True
        return False

    def ai_input_denied(self) -> bool:
        """A Content-Signal line says ai-input=no."""
        return any(s.get("ai-input") == "no" for s in self.content_signals)


# ---------------------------------------------------------------- challenge pages

_CHALLENGE_BODY_MARKERS = ("/cdn-cgi/challenge-platform/", "cf_chl_opt", "cf-challenge", "verify you are human",
                           "xác minh bạn không phải là robot", "i'm not a robot")
_CHALLENGE_TITLE_MARKERS = ("just a moment", "attention required", "captcha", "access denied", "are you a robot",
                            "verify you are human")
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def looks_like_challenge(headers: Any, text: str) -> bool:
    """A bot challenge or captcha page instead of the content. Claude đề xuất (chưa ai duyệt): generic words such
    as "recaptcha" alone are not used, because product pages may carry a captcha widget for their comment form."""
    try:
        if str(headers.get("cf-mitigated", "")).strip().lower() == "challenge":
            return True
    except AttributeError:
        pass
    low = (text or "")[:200_000].lower()
    if any(m in low for m in _CHALLENGE_BODY_MARKERS):
        return True
    m = _TITLE_RE.search(low)
    return bool(m and any(k in m.group(1) for k in _CHALLENGE_TITLE_MARKERS))


# ---------------------------------------------------------------- results and shared state

@dataclass
class FetchResult:
    status: str                   # "ok", or why there is no page (see PoliteFetcher.fetch)
    url: str
    site_id: str = ""
    final_url: str = ""
    http_status: Optional[int] = None
    text: str = ""
    content_type: str = ""
    from_cache: bool = False
    fetched_at: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"


@dataclass
class RequestRecord:
    site_id: str
    kind: str
    url: str
    status: str
    http_status: Optional[int]
    ms: int


class SharedState:
    """Process-wide state shared by every chat: robots cache, page cache, spacing, locks, daily counts."""

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.robots: dict[str, tuple[float, Optional[RobotsRules], str]] = {}
        self.pages: OrderedDict[str, tuple[float, FetchResult]] = OrderedDict()
        self.page_bytes = 0
        self.next_slot: dict[str, float] = {}
        self.long_slot: dict[str, float] = {}  # sites with a Crawl-delay above MAX_INTERVAL_S: when the next page may go
        self.locked_until: dict[str, datetime] = {}
        self.daily: dict[tuple[str, date], int] = {}
        self.log: deque[RequestRecord] = deque(maxlen=_LOG_MAX)
        self.total_requests = 0


_SHARED = SharedState()


class ChatBudget:
    def __init__(self, per_site: int = MAX_REQUESTS_PER_SITE_PER_CHAT,
                 wait_per_site: float = CHAT_WAIT_BUDGET_S) -> None:
        self.per_site = per_site
        self.wait_per_site = wait_per_site
        self.counts: dict[str, int] = {}
        self.waited: dict[str, float] = {}
        self._lock = threading.Lock()

    def take(self, site_id: str) -> bool:
        with self._lock:
            n = self.counts.get(site_id, 0)
            if n >= self.per_site:
                return False
            self.counts[site_id] = n + 1
            return True

    def take_wait(self, site_id: str, seconds: float) -> bool:
        """Book `seconds` of waiting for one site in this chat; False when that would pass the chat's wait budget."""
        with self._lock:
            total = self.waited.get(site_id, 0.0) + max(0.0, seconds)
            if total > self.wait_per_site + 1e-9:
                return False
            self.waited[site_id] = total
            return True


class _NoCookieJar(http.cookiejar.CookieJar):
    """A cookie jar that never stores a cookie, so the shared client never sends one back (review round 4, R4: httpx
    kept every Set-Cookie in client.cookies and sent it to that site in every later chat)."""

    def extract_cookies(self, response: Any, request: Any) -> None:
        return None

    def set_cookie(self, cookie: Any) -> None:
        return None

    def set_cookie_if_ok(self, cookie: Any, request: Any) -> None:
        return None


# ---------------------------------------------------------------- decoding

_CHARSET_RE = re.compile(r"charset\s*=\s*[\"']?([A-Za-z0-9_\-]+)", re.IGNORECASE)


def _decode(body: bytes, content_type: str) -> str:
    charset = None
    m = _CHARSET_RE.search(content_type or "")
    if m:
        charset = m.group(1)
    else:
        m = _CHARSET_RE.search(body[:4096].decode("ascii", errors="ignore"))
        if m:
            charset = m.group(1)
    try:
        return body.decode(charset or "utf-8", errors="replace")
    except LookupError:
        return body.decode("utf-8", errors="replace")


def _gunzip(body: bytes, limit: int) -> Optional[bytes]:
    try:
        d = zlib.decompressobj(16 + zlib.MAX_WBITS)
        out = d.decompress(body, limit + 1)
    except zlib.error:
        return None
    return None if len(out) > limit else out


# ---------------------------------------------------------------- the fetcher

class _Stop(Exception):
    def __init__(self, status: str, http_status: Optional[int] = None) -> None:
        super().__init__(status)
        self.status = status
        self.http_status = http_status


class PoliteFetcher:
    """Fetches retailer pages under the rules of the module docstring. One object per chat (`new_chat()`), sharing
    one SharedState, HTTP client and transport with every other chat of the process. Never raises on network or
    data errors: every outcome is a FetchResult."""

    def __init__(self, config: Optional[RetailerConfig] = None, *,
                 transport: Optional[httpx.BaseTransport] = None,
                 client: Optional[httpx.Client] = None,
                 state: Optional[SharedState] = None,
                 budget: Optional[ChatBudget] = None,
                 clock: Callable[[], float] = time.monotonic,
                 sleep: Callable[[float], None] = time.sleep,
                 now: Optional[Callable[[], datetime]] = None) -> None:
        self.config = config or load_config()
        self._transport = transport
        self._client = client
        self.state = state or _SHARED
        self.budget = budget or ChatBudget()
        self._clock = clock
        self._sleep = sleep
        self._now = now or (lambda: datetime.now(VN_TZ))
        self._client_lock = threading.Lock()
        self.records: list[RequestRecord] = []    # requests of this chat

    def new_chat(self) -> "PoliteFetcher":
        """A fetcher for the next chat: fresh per-chat budget, same shared state, client and transport."""
        twin = PoliteFetcher(self.config, transport=self._transport, client=self._http(), state=self.state,
                             clock=self._clock, sleep=self._sleep, now=self._now)
        return twin

    # -- helpers

    def _http(self) -> httpx.Client:
        with self._client_lock:
            if self._client is None:
                timeout = httpx.Timeout(READ_TIMEOUT_S, connect=CONNECT_TIMEOUT_S)
                self._client = httpx.Client(headers=HEADERS, timeout=timeout, transport=self._transport,
                                            follow_redirects=False, trust_env=False, cookies=_NoCookieJar())
            return self._client

    def today(self) -> date:
        return self._now().astimezone(VN_TZ).date()

    def stamp(self) -> str:
        return self._now().astimezone(VN_TZ).isoformat(timespec="seconds")

    def _record(self, rec: RequestRecord) -> None:
        self.records.append(rec)
        with self.state.lock:
            self.state.log.append(rec)

    def is_locked(self, site: Site) -> bool:
        with self.state.lock:
            until = self.state.locked_until.get(site.id)
        return until is not None and self._now().astimezone(VN_TZ) < until

    def lock_until(self) -> datetime:
        """When a lock taken now ends: LOCK_MIN_S from now, or the end of the Vietnam day if that is later."""
        now = self._now().astimezone(VN_TZ)
        end_of_day = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=VN_TZ)
        return max(now + timedelta(seconds=LOCK_MIN_S), end_of_day)

    def _lock_site(self, site: Site, why: str) -> None:
        until = self.lock_until()
        with self.state.lock:
            already = self.is_locked(site)
            self.state.locked_until[site.id] = max(until, self.state.locked_until.get(site.id, until))
        if not already:
            log.warning("retailer %s answered %s: no request to it until %s (Vietnam time)", site.id, why,
                        until.strftime("%d/%m %H:%M"))

    def gate(self, url: str) -> tuple[Optional[Site], str]:
        """(site, "ok") when a request to `url` may be considered, else (site or None, reason). Checks 1-4 of the
        module docstring; robots, lock, budget and spacing come later."""
        if not isinstance(url, str) or not url.strip():
            return None, "bad_url"
        url = url.strip()
        if is_hard_blocked(url):
            return None, "blocked_domain"
        if not kill_switch_on():
            return None, "kill_switch"
        try:
            parts = urlsplit(url)
            scheme = parts.scheme.lower()
            port = parts.port
        except ValueError:
            return None, "bad_url"
        if scheme != "https":
            return None, "bad_url"
        if parts.username is not None or parts.password is not None or (port is not None and port != 443):
            return None, "login_or_port_in_url"
        site = self.config.site_for_url(url)
        if site is None:
            return None, "not_listed"
        if not site.can_enable:
            return site, "site_not_usable"
        if not self.config.is_enabled(site):
            return site, "site_disabled"
        return site, "ok"

    # -- robots

    def robots_for(self, site: Site) -> tuple[Optional[RobotsRules], str]:
        """The site's robots rules (cached 24 h) or (None, reason) when they cannot be read: then every path is
        denied. Reading robots.txt itself goes through the same gate, lock, budget and spacing as a page."""
        now = self._clock()
        with self.state.lock:
            cached = self.state.robots.get(site.id)
        if cached is not None and cached[0] > now:
            return cached[1], cached[2]
        robots_url = site.base_url.rstrip("/") + "/robots.txt"
        site2, why = self.gate(robots_url)
        if why != "ok" or site2 is None or site2.id != site.id:
            return None, why if why != "ok" else "robots_unavailable"
        try:
            result = self._get(site, robots_url, kind="robots", max_bytes=MAX_ROBOTS_BYTES, check_robots=False)
        except _Stop as stop:
            if stop.status in ("busy", "budget", "daily_cap", "locked"):
                return None, stop.status   # not cached: nothing was learnt about robots.txt
            result = FetchResult(status=stop.status, url=robots_url, site_id=site.id, http_status=stop.http_status)
        rules: Optional[RobotsRules] = None
        reason = result.status
        if result.ok:
            text = result.text.lstrip("﻿")
            if "html" in result.content_type.lower() or text.lstrip().startswith("<"):
                reason = "robots_not_text"
            else:
                rules = RobotsRules.parse(text)
                reason = "ok"
        ttl = ROBOTS_TTL_S if rules is not None else ROBOTS_FAILURE_TTL_S
        if rules is None:
            log.warning("robots.txt of retailer %s could not be read (%s): every page of it is denied", site.id, reason)
        with self.state.lock:
            self.state.robots[site.id] = (self._clock() + ttl, rules, "ok" if rules is not None else "robots_unavailable")
        return rules, "ok" if rules is not None else "robots_unavailable"

    def robots_allows(self, url: str) -> tuple[bool, str]:
        site, why = self.gate(url)
        if why != "ok" or site is None:
            return False, why
        rules, why = self.robots_for(site)
        if rules is None:
            return False, why
        return (True, "ok") if rules.allowed(url) else (False, "robots_denied")

    def llm_may_read(self, url: str) -> bool:
        """The page text may be sent to Claude: robots names no Anthropic agent that is denied this page, and no
        Content-Signal says ai-input=no. Claude đề xuất (chưa ai duyệt)."""
        site = self.config.site_for_url(url)
        if site is None:
            return False
        with self.state.lock:
            cached = self.state.robots.get(site.id)
        rules = cached[1] if cached else None
        if rules is None:
            return False
        return not rules.named_agent_disallows(ANTHROPIC_AGENT_TOKENS, url) and not rules.ai_input_denied()

    def interval_for(self, site: Site) -> float:
        with self.state.lock:
            cached = self.state.robots.get(site.id)
        delay = cached[1].crawl_delay() if cached and cached[1] is not None else None
        return max(site.min_interval_s, delay or 0.0)

    # -- one request

    def _slot(self, site: Site, kind: str = "page") -> bool:
        interval = self.interval_for(site)
        if interval > MAX_INTERVAL_S:
            # A long Crawl-delay (Pharmacity: 20 s, 01/12): a chat never sleeps for it, but a page may go when the
            # site's last page is at least that long ago; the robots.txt read is not a page and does not use the turn.
            # Before 01/12 such a site got no request at all and was never read (Khuy: "cứ đọc và trả lại kết quả").
            if kind == "robots":
                return True
            with self.state.lock:
                now = self._clock()
                if self.state.long_slot.get(site.id, now) > now:
                    return False
                self.state.long_slot[site.id] = now + interval
            return True
        with self.state.lock:
            now = self._clock()
            next_at = self.state.next_slot.get(site.id, now)
            wait = max(0.0, next_at - now)
            if wait > interval + QUEUE_EXTRA_WAIT_S or not self.budget.take_wait(site.id, wait):
                return False
            self.state.next_slot[site.id] = max(now, next_at) + interval
        if wait > 0:
            self._sleep(wait)
        return True

    def _send(self, site: Site, url: str, kind: str, max_bytes: int) -> tuple[int, Any, bytes]:
        if self.is_locked(site):
            raise _Stop("locked")
        key = (site.id, self.today())
        with self.state.lock:
            if self.state.daily.get(key, 0) >= DAILY_CAP_PER_SITE:
                raise _Stop("daily_cap")
        if not self.budget.take(site.id):
            raise _Stop("budget")
        if not self._slot(site, kind):
            raise _Stop("busy")
        with self.state.lock:
            self.state.daily[key] = self.state.daily.get(key, 0) + 1
            self.state.total_requests += 1
        t0 = time.perf_counter()
        try:
            with self._http().stream("GET", url) as resp:
                chunks: list[bytes] = []
                size = 0
                for chunk in resp.iter_bytes():
                    size += len(chunk)
                    if size > max_bytes:
                        self._record(RequestRecord(site.id, kind, url, "too_large", resp.status_code,
                                                   int((time.perf_counter() - t0) * 1000)))
                        raise _Stop("too_large", resp.status_code)
                    chunks.append(chunk)
                status, headers = resp.status_code, resp.headers
        except _Stop:
            raise
        except httpx.HTTPError as exc:
            self._record(RequestRecord(site.id, kind, url, "network", None, int((time.perf_counter() - t0) * 1000)))
            log.warning("retailer %s %s request failed: %s", site.id, kind, type(exc).__name__)
            raise _Stop("network") from exc
        self._record(RequestRecord(site.id, kind, url, "sent", status, int((time.perf_counter() - t0) * 1000)))
        return status, headers, b"".join(chunks)

    def _get(self, site: Site, url: str, *, kind: str, max_bytes: int, check_robots: bool) -> FetchResult:
        current = url
        for _hop in range(MAX_REDIRECTS + 1):
            status, headers, body = self._send(site, current, kind, max_bytes)
            if 300 <= status < 400 and headers.get("location"):
                target = strip_query(urljoin(current, headers["location"]))
                target_site, why = self.gate(target)
                if why != "ok" or target_site is None or target_site.id != site.id:
                    log.warning("retailer %s redirected a %s request off the site; not followed", site.id, kind)
                    raise _Stop("redirect_offsite", status)
                if check_robots:
                    ok, why = self.robots_allows(target)
                    if not ok:
                        raise _Stop(why, status)
                current = target
                continue
            content_type = str(headers.get("content-type", ""))
            if status in LOCK_HTTP_STATUSES:
                self._lock_site(site, f"HTTP {status}")
                raise _Stop(f"http_{status}", status)
            if status != 200:
                raise _Stop(f"http_{status}", status)
            if body[:2] == b"\x1f\x8b":
                unzipped = _gunzip(body, max_bytes)
                if unzipped is None:
                    raise _Stop("too_large", status)
                body = unzipped
            text = _decode(body, content_type)
            if kind != "robots" and ("html" in content_type.lower() or text.lstrip()[:1] == "<"):
                if looks_like_challenge(headers, text):
                    self._lock_site(site, "a challenge page")
                    raise _Stop("challenge", status)
            if kind == "robots" and looks_like_challenge(headers, text):
                self._lock_site(site, "a challenge page")
                raise _Stop("challenge", status)
            return FetchResult(status="ok", url=url, site_id=site.id, final_url=current, http_status=status,
                               text=text, content_type=content_type, fetched_at=self.stamp())
        raise _Stop("too_many_redirects")

    # -- public

    def fetch(self, url: str, *, kind: str = "page") -> FetchResult:
        """GET `url` if every rule allows it. kind: "page" (cached 6 h, 3 MB cap) or "sitemap" (10 MB cap, gzip
        read, not cached here: app/sources/retailers/discover.py keeps the parsed list).
        Status values: ok, bad_url, login_or_port_in_url, blocked_domain, kill_switch, not_listed, site_not_usable,
        site_disabled, robots_unavailable, robots_denied, locked, daily_cap, budget, busy, network, too_large,
        redirect_offsite, too_many_redirects, challenge, http_<code>."""
        if not isinstance(url, str):
            return FetchResult(status="bad_url", url=str(url))
        url = url.strip()
        try:
            parts = urlsplit(url)
            url = urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path or "/", parts.query, ""))
        except ValueError:
            return FetchResult(status="bad_url", url=url)
        site, why = self.gate(url)
        if why != "ok" or site is None:
            return FetchResult(status=why, url=url, site_id=site.id if site else "")
        if kind == "page":
            hit = self._cache_get(url)
            if hit is not None:
                return hit
        if self.is_locked(site):
            return FetchResult(status="locked", url=url, site_id=site.id)
        ok, why = self.robots_allows(url)
        if not ok:
            return FetchResult(status=why, url=url, site_id=site.id)
        limit = MAX_SITEMAP_BYTES if kind == "sitemap" else MAX_PAGE_BYTES
        try:
            result = self._get(site, url, kind=kind, max_bytes=limit, check_robots=True)
        except _Stop as stop:
            return FetchResult(status=stop.status, url=url, site_id=site.id, http_status=stop.http_status)
        if kind == "page":
            self._cache_put(url, result)
        return result

    # -- page cache

    def _cache_get(self, url: str) -> Optional[FetchResult]:
        with self.state.lock:
            entry = self.state.pages.get(url)
            if entry is None:
                return None
            if entry[0] <= self._clock():
                self.state.pages.pop(url, None)
                self.state.page_bytes -= len(entry[1].text)
                return None
            self.state.pages.move_to_end(url)
            return replace(entry[1], from_cache=True)

    def _cache_put(self, url: str, result: FetchResult) -> None:
        with self.state.lock:
            old = self.state.pages.pop(url, None)
            if old is not None:
                self.state.page_bytes -= len(old[1].text)
            self.state.pages[url] = (self._clock() + PAGE_TTL_S, result)
            self.state.page_bytes += len(result.text)
            while self.state.page_bytes > PAGE_CACHE_MAX_BYTES and len(self.state.pages) > 1:
                _, (_, dropped) = self.state.pages.popitem(last=False)
                self.state.page_bytes -= len(dropped.text)
