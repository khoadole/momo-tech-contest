"""Live reputation checks for a link: domain age by RDAP, and Google Safe Browsing (v4 Lookup API).

Off by default. `tools.domain_check.check` calls these only when env ENABLE_LIVE_REPUTATION=1, so the offline
behaviour stays deterministic. Unit tests pass an `httpx.Client` built on `httpx.MockTransport` and never touch the
network. Nothing here raises: every public function returns a result object with a status and a plain reason.

Where the rules come from (scam research note 2026-11-29, vault
Research/purchase-decision-group-chat/findings/2026-11-29_soi-lua-dao-tu-ten-hoac-link.md, sections 3.1, 3.10, 4):
- RDAP server per TLD from the IANA bootstrap https://data.iana.org/rdap/dns.json. If the bootstrap cannot be
  loaded, https://rdap.org/domain/<d> is the fallback; a 404 there is ambiguous (unknown TLD or unregistered
  domain), so it is read as "not registered" only when the answer came from the registry after the redirect and
  the TLD is one the research saw in the bootstrap.
- .vn has no RDAP: the IANA page https://www.iana.org/domains/root/db/vn.html lists RDAP Server "-", VNNIC's
  WHOIS port 43 timed out and its web lookup has a reCAPTCHA (research 3.10). No network call is made for .vn.
- Safe Browsing: "Advisory provided by Google" with a link to the Safe Browsing Advisory must go with every warning
  derived from it, warnings must be hedged ("bị nghi là"), and a listed URL may not be treated as unsafe on data
  older than 30 minutes (research 3.1; usage limits https://developers.google.com/safe-browsing/v4/usage-limits,
  terms https://developers.google.com/safe-browsing/terms). The API is for non-commercial use only; whether the
  contest app counts as non-commercial is Khuy's decision (research 1).
- Privacy: Safe Browsing receives the full link the user sent, and Google may use submitted URLs (terms page).
- Verisign's RDAP terms forbid "high volume, automated" queries; one lookup per pasted link with a per-day cache
  is low volume (research 3.10, Claude's reading, not checked with Verisign).

Live probe (real network, run by hand only), from engine/: `uv run python -m momo_agent.linkcheck.reputation example.com tiki.vn`.
"""
from __future__ import annotations

import os
import sys
import threading
import time
from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Literal, Optional

import httpx

# ---------- settings ----------

TIMEOUT_S = 3.0                 # per network step. Research 4 value; Claude đề xuất (chưa ai duyệt), chưa đo
RDAP_CACHE_S = 24 * 3600        # research 4: "cache theo tên miền trong ngày". Claude đề xuất (chưa ai duyệt)
BOOTSTRAP_CACHE_S = 24 * 3600   # IANA bootstrap kept one day. Claude đề xuất (chưa ai duyệt)
SB_MAX_CACHE_S = 30 * 60        # Safe Browsing terms: no warning on data older than 30 minutes (research 3.1)
SB_NEGATIVE_CACHE_S = 5 * 60    # a "no match" answer kept 5 minutes. Claude đề xuất (chưa ai duyệt)

IANA_BOOTSTRAP_URL = "https://data.iana.org/rdap/dns.json"
RDAP_ORG_URL = "https://rdap.org/domain/"
SAFE_BROWSING_URL = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
SAFE_BROWSING_KEY_ENV = "GOOGLE_SAFE_BROWSING_KEY"

# Attribution line and links required by the Safe Browsing usage limits page (link targets read on 2026-11-29).
ATTRIBUTION = "Advisory provided by Google"
ADVISORY_URL = "https://developers.google.com/safe-browsing/v4/advisory"
ANTIPHISHING_URL = "http://www.antiphishing.org"
MALWARE_HELP_URL = "https://developers.google.com/search/docs/advanced/security/malware"

# Research 4, R6: SOCIAL_ENGINEERING (phishing, fake shops) or MALWARE -> red.
THREAT_TYPES = ("MALWARE", "SOCIAL_ENGINEERING")

# Generic client name: no team, person or project name goes to outside services.
CLIENT_ID = "purchase-advisor-demo"
CLIENT_VERSION = "0.1.0"
USER_AGENT = f"{CLIENT_ID}/{CLIENT_VERSION}"

# Reserved TLDs (RFC 2606 / RFC 6761): nothing is registered there, so no lookup is sent.
RESERVED_TLDS = frozenset({"example", "test", "invalid", "localhost"})
# TLDs with no public RDAP. Value = the plain reason shown to the user.
NO_RDAP_TLDS: dict[str, str] = {
    "vn": "tên miền .vn không có tra cứu tự động (VNNIC không có máy chủ RDAP công khai)",
}
# TLDs the research saw with an RDAP server in the IANA bootstrap of 2026-11-20 (research 3.10). Only used to read
# a 404 when the bootstrap itself cannot be loaded and rdap.org is the fallback.
KNOWN_RDAP_TLDS = frozenset({"com", "net", "shop", "store", "online", "site", "xyz", "top", "cc", "icu", "vip", "sbs"})

RdapStatus = Literal["ok", "not_found", "no_rdap", "error"]
SafeBrowsingStatus = Literal["match", "no_match", "not_checked", "error"]


# ---------- results ----------

@dataclass(frozen=True)
class RdapResult:
    """Outcome of one RDAP lookup.

    status: "ok" (record found), "not_found" (the registry says the domain does not exist), "no_rdap" (the TLD has
    no RDAP, e.g. .vn, or is reserved), "error" (network error, timeout, bad answer). `reason` is plain Vietnamese.
    """
    status: RdapStatus
    domain: str
    age_days: Optional[int] = None
    registered_on: Optional[str] = None   # YYYY-MM-DD
    reason: str = ""
    server: str = ""                      # host that answered, for the evidence line


@dataclass(frozen=True)
class SafeBrowsingResult:
    """Outcome of one Safe Browsing lookup. `attribution` and `advisory_url` must reach the user with any warning."""
    status: SafeBrowsingStatus
    url: str
    threat_types: tuple[str, ...] = ()
    reason: str = ""
    attribution: str = ATTRIBUTION
    advisory_url: str = ADVISORY_URL
    checked_at: float = field(default=0.0)  # epoch seconds of the answer used


# ---------- small TTL cache ----------

class _TTLCache:
    def __init__(self) -> None:
        self._data: dict[str, tuple[float, object]] = {}
        self._lock = threading.Lock()

    def get(self, key: str, now: float):
        with self._lock:
            hit = self._data.get(key)
            if hit is None:
                return None
            expires, value = hit
            if now >= expires:
                del self._data[key]
                return None
            return value

    def put(self, key: str, value: object, ttl: float, now: float) -> None:
        if ttl <= 0:
            return
        with self._lock:
            self._data[key] = (now + ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()


_RDAP_CACHE = _TTLCache()
_BOOTSTRAP_CACHE = _TTLCache()
_SB_CACHE = _TTLCache()


def clear_caches() -> None:
    """Forget every cached answer (tests, or after changing the key)."""
    _RDAP_CACHE.clear()
    _BOOTSTRAP_CACHE.clear()
    _SB_CACHE.clear()


# ---------- HTTP ----------

_default_client: Optional[httpx.Client] = None
_client_lock = threading.Lock()


def _http(client: Optional[httpx.Client]) -> httpx.Client:
    if client is not None:
        return client
    global _default_client
    with _client_lock:
        if _default_client is None:
            _default_client = httpx.Client(timeout=TIMEOUT_S, follow_redirects=True,
                                           headers={"User-Agent": USER_AGENT})
        return _default_client


def _error_name(exc: BaseException) -> str:
    """Class name only: an exception text can contain the request URL, and the Safe Browsing URL holds the key."""
    return type(exc).__name__


# ---------- RDAP ----------

def _bootstrap(client: Optional[httpx.Client], now: float) -> Optional[dict[str, str]]:
    """TLD -> RDAP base URL from the IANA bootstrap, or None when it cannot be loaded."""
    cached = _BOOTSTRAP_CACHE.get("dns", now)
    if cached is not None:
        return cached  # type: ignore[return-value]
    try:
        resp = _http(client).get(IANA_BOOTSTRAP_URL, timeout=TIMEOUT_S, follow_redirects=True)
        if resp.status_code != 200:
            return None
        services = resp.json().get("services") or []
        servers: dict[str, str] = {}
        for entry in services:
            if not isinstance(entry, list) or len(entry) < 2:
                continue
            tlds, urls = entry[0], entry[1]
            base = next((u for u in urls if str(u).startswith("https://")), urls[0] if urls else None)
            if not base:
                continue
            for tld in tlds:
                servers[str(tld).lower()] = str(base)
    except Exception:  # never raise: a broken bootstrap only means "use the fallback"
        return None
    if not servers:
        return None
    _BOOTSTRAP_CACHE.put("dns", servers, BOOTSTRAP_CACHE_S, now)
    return servers


def _registration_date(data: dict) -> Optional[date]:
    for event in data.get("events") or []:
        if isinstance(event, dict) and event.get("eventAction") == "registration":
            raw = str(event.get("eventDate") or "")
            try:
                return date.fromisoformat(raw[:10])
            except ValueError:
                return None
    return None


def _rdap_lookup(domain: str, client: Optional[httpx.Client], today: date, now: float) -> RdapResult:
    d = (domain or "").strip().strip(".").lower()
    if not d or "." not in d:
        return RdapResult("error", d, reason="không phải tên miền nên không tra được RDAP")
    tld = d.rsplit(".", 1)[1]
    if tld in RESERVED_TLDS:
        return RdapResult("no_rdap", d, reason=f"đuôi .{tld} là tên dành riêng, không đăng ký được")
    if tld in NO_RDAP_TLDS:
        return RdapResult("no_rdap", d, reason=NO_RDAP_TLDS[tld])
    cached = _RDAP_CACHE.get(d, now)
    if cached is not None:
        return cached  # type: ignore[return-value]

    servers = _bootstrap(client, now)
    if servers is not None:
        base = servers.get(tld)
        if base is None:
            result = RdapResult("no_rdap", d, reason=f"đuôi .{tld} không có máy chủ RDAP trong danh sách của IANA")
            _RDAP_CACHE.put(d, result, RDAP_CACHE_S, now)
            return result
        url = base.rstrip("/") + "/domain/" + d
    else:
        url = RDAP_ORG_URL + d

    resp = _http(client).get(url, headers={"Accept": "application/rdap+json"}, timeout=TIMEOUT_S,
                             follow_redirects=True)
    server = resp.url.host or ""
    if resp.status_code == 404:
        from_registry = servers is not None or (server != "rdap.org" and tld in KNOWN_RDAP_TLDS)
        if not from_registry:
            return RdapResult("error", d, server=server,
                              reason="rdap.org trả 404 nhưng không rõ là tên miền không tồn tại hay đuôi tên miền không có RDAP")
        result = RdapResult("not_found", d, server=server, reason="máy chủ RDAP không có bản ghi cho tên miền này")
        _RDAP_CACHE.put(d, result, RDAP_CACHE_S, now)
        return result
    if resp.status_code != 200:
        return RdapResult("error", d, server=server, reason=f"máy chủ RDAP trả mã {resp.status_code}")
    data = resp.json()
    if not isinstance(data, dict):
        return RdapResult("error", d, server=server, reason="máy chủ RDAP trả dữ liệu không đọc được")
    registered = _registration_date(data)
    if registered is None:
        result = RdapResult("ok", d, server=server, reason="bản ghi RDAP không có ngày đăng ký")
    else:
        result = RdapResult("ok", d, age_days=max(0, (today - registered).days),
                            registered_on=registered.isoformat(), server=server)
    _RDAP_CACHE.put(d, result, RDAP_CACHE_S, now)
    return result


def rdap_lookup(domain: str, *, client: Optional[httpx.Client] = None, today: Optional[date] = None,
                clock: Callable[[], float] = time.time) -> RdapResult:
    """RDAP record of a registrable domain (gTLDs; .vn gives "no_rdap" without a network call). Never raises.

    Pass the domain a registry knows: `domain_check.registrable_domain(host, private=False)`. A name under a
    private suffix ("shop.blogspot.com") is unknown to the registry and comes back "not_found" (probe 2026-11-29),
    which is why `domain_check` does not ask RDAP for such hosts.
    """
    try:
        return _rdap_lookup(domain, client, today or date.today(), clock())
    except Exception as exc:
        reason = "tra RDAP quá thời gian chờ" if isinstance(exc, httpx.TimeoutException) else \
            f"lỗi khi tra RDAP ({_error_name(exc)})"
        return RdapResult("error", (domain or "").strip().lower(), reason=reason)


def rdap_age_days(domain: str, *, client: Optional[httpx.Client] = None, today: Optional[date] = None) -> Optional[int]:
    """Days since registration by RDAP, or None (no RDAP for the TLD, not found, no date, or any error).

    The reason for a None is in `rdap_lookup(domain).reason`.
    """
    result = rdap_lookup(domain, client=client, today=today)
    return result.age_days if result.status == "ok" else None


# ---------- Google Safe Browsing ----------

def _cache_seconds(text: object) -> Optional[float]:
    """"300s" / "300.000s" -> 300.0."""
    s = str(text or "").strip()
    if not s.endswith("s"):
        return None
    try:
        return float(s[:-1])
    except ValueError:
        return None


def _safe_browsing(url: str, client: Optional[httpx.Client], api_key: Optional[str], now: float) -> SafeBrowsingResult:
    key = (api_key if api_key is not None else os.environ.get(SAFE_BROWSING_KEY_ENV, "")).strip()
    if not key:
        return SafeBrowsingResult("not_checked", url, reason="chưa cài khóa API của Google Safe Browsing")
    if not url:
        return SafeBrowsingResult("error", url, reason="không có link để tra")
    cached = _SB_CACHE.get(url, now)
    if cached is not None:
        return cached  # type: ignore[return-value]
    body = {
        "client": {"clientId": CLIENT_ID, "clientVersion": CLIENT_VERSION},
        "threatInfo": {
            "threatTypes": list(THREAT_TYPES),
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    resp = _http(client).post(SAFE_BROWSING_URL, params={"key": key}, json=body, timeout=TIMEOUT_S)
    if resp.status_code != 200:
        return SafeBrowsingResult("error", url, reason=f"Google Safe Browsing trả mã {resp.status_code}")
    data = resp.json()
    matches = data.get("matches") if isinstance(data, dict) else None
    if matches:
        types = tuple(sorted({str(m.get("threatType")) for m in matches if isinstance(m, dict) and m.get("threatType")}))
        durations = [d for d in (_cache_seconds(m.get("cacheDuration")) for m in matches if isinstance(m, dict))
                     if d is not None]
        ttl = min([SB_MAX_CACHE_S, *durations])
        result = SafeBrowsingResult("match", url, threat_types=types, checked_at=now)
        _SB_CACHE.put(url, result, ttl, now)
        return result
    result = SafeBrowsingResult("no_match", url, checked_at=now)
    _SB_CACHE.put(url, result, SB_NEGATIVE_CACHE_S, now)
    return result


def safe_browsing_check(url: str, *, client: Optional[httpx.Client] = None, api_key: Optional[str] = None,
                        clock: Callable[[], float] = time.time) -> SafeBrowsingResult:
    """Look the link up in Google Safe Browsing v4 (threatMatches:find). Never raises.

    Without a key (env GOOGLE_SAFE_BROWSING_KEY, or `api_key`) the status is "not_checked" and no request is sent.
    """
    try:
        return _safe_browsing(url, client, api_key, clock())
    except Exception as exc:
        reason = "tra Google Safe Browsing quá thời gian chờ" if isinstance(exc, httpx.TimeoutException) else \
            f"lỗi khi tra Google Safe Browsing ({_error_name(exc)})"
        return SafeBrowsingResult("error", url, reason=reason)


# ---------- live probe ----------

def _probe(args: list[str]) -> int:
    """Real network calls, by hand only. RDAP for each domain argument; Safe Browsing only when the key is set.

    `--check <url> ...` runs the whole live URL check (`domain_check.check(..., live=True)`) on each link instead.
    """
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    if args[:1] == ["--check"]:
        from momo_agent.linkcheck import domain_check  # local import: domain_check imports this module
        from momo_agent.linkcheck.url_parse import parse
        for text in args[1:]:
            report = domain_check.check(parse(text), live=True)
            print(text, "->", report.level)
            for s in report.signals:
                print(f"  {s.code} [{s.level}] {s.message_vi} | {s.evidence} | {s.source}")
        return 0
    for domain in args or ["example.com"]:
        print("RDAP", domain, "->", rdap_lookup(domain))
    if os.environ.get(SAFE_BROWSING_KEY_ENV, "").strip():
        # Google's own test page for Safe Browsing clients.
        print("Safe Browsing ->", safe_browsing_check("https://testsafebrowsing.appspot.com/s/phishing.html"))
    else:
        print(f"Safe Browsing -> not run: {SAFE_BROWSING_KEY_ENV} is not set")
    return 0


if __name__ == "__main__":
    raise SystemExit(_probe(sys.argv[1:]))
