"""Claude web search for the trusted retailers' pages of a product outside the 150-item list.

Khuy's decision of 01/12: use the search of the Claude API instead of reading Google's result page ourselves (that
was tried the same day and Google answered the first search from machine 84 with its "unusual traffic" page).

What it does: one Messages API call with Anthropic's server-side web search tool (`web_search_20250305`, the basic
version: the results come back directly), restricted by `allowed_domains` to the trusted retailer sites switched on
in retailers.json. Only the URLs of the `web_search_tool_result` blocks are used, never Claude's text: catalog.py then
opens those pages with PoliteFetcher (that site's robots.txt, 2+ s per site) and pages.read_page reads the price on
the page with the usual gates. Lesson of 29/11 (prototype momo-techday-2026, app/sources/claude_search.py): prices
taken from search snippets were never verifiable (0 kept in the live run), so the price is never taken from the
search here.

Facts from the docs read 01/12 (platform.claude.com, web search tool): $10 per 1,000 searches plus tokens, search
results count as input tokens, a failed search is not billed, an error comes back as a result block with an
`error_code` (HTTP 200). `user_location` with country "VN" was rejected with a 400 in the live run of 29/11, so none
is sent; `allowed_domains` already keeps the results on Vietnamese retailer sites.

Limits (Claude đề xuất, chưa ai duyệt): at most MAX_USES searches per question, answers cached CACHE_H hours, at most
SEARCHES_PER_HOUR calls per hour for the whole engine (a cost bound), TIMEOUT_S per call.
On only when ENABLE_WEB_SEARCH=1 and the engine's Claude credentials are set (llm.py); the model is llm.MODEL.
"""
from __future__ import annotations

import os
import threading
import time
from collections import deque
from typing import Any, Callable

from .. import llm
from .config import load_config
from .fetch import strip_query

TOOL_TYPE = "web_search_20250305"
MAX_USES = 2
CACHE_H = 24
SEARCHES_PER_HOUR = 60
TIMEOUT_S = 30.0
MAX_TOKENS = 2048
SYSTEM = ("Bạn tìm trang bán của đúng sản phẩm người dùng hỏi trên các trang bán lẻ ở Việt Nam được phép tìm. "
          "Dùng công cụ web_search, viết câu tìm bằng tên sản phẩm (kèm dung lượng nếu có). Không cần trả lời gì "
          "thêm: chỉ cần tìm.")

_lock = threading.Lock()
_cache: dict[str, tuple[float, list[str]]] = {}
_recent: deque[float] = deque()
_clock: Callable[[], float] = time.monotonic
USAGE = {"calls": 0, "searches": 0, "input_tokens": 0, "output_tokens": 0, "errors": 0}


def enabled() -> bool:
    return os.environ.get("ENABLE_WEB_SEARCH", "").strip() == "1" and llm.status()["enabled"]


def _get(obj: Any, name: str) -> Any:
    return obj.get(name) if isinstance(obj, dict) else getattr(obj, name, None)


def result_urls(blocks: list[Any]) -> tuple[list[str], list[str]]:
    """(URLs of the search results in order, error codes of failed searches) from a response's content blocks."""
    urls, errors = [], []
    for block in blocks or []:
        if _get(block, "type") != "web_search_tool_result":
            continue
        content = _get(block, "content")
        if isinstance(content, list):
            urls += [str(_get(r, "url")) for r in content if _get(r, "type") == "web_search_result" and _get(r, "url")]
        else:
            errors.append(str(_get(content, "error_code") or "unknown_error"))
    return urls, errors


def retailer_links(urls: list[str]) -> list[str]:
    """The product-page links of switched-on trusted retailers among the result URLs, in the search's order."""
    cfg = load_config()
    on = set(cfg.enabled_ids())
    out = []
    for u in urls:
        url = strip_query(u.split("#")[0])
        site = cfg.site_for_url(url)
        if site and site.id in on and site.is_product_url(url) and url not in out:
            out.append(url)
    return out


def _call(query: str, domains: list[str]) -> Any:
    """One Messages API call with the web search tool. Tests replace this function."""
    client = llm._get_client().with_options(timeout=TIMEOUT_S)
    return client.messages.create(
        model=llm.MODEL, max_tokens=MAX_TOKENS, system=SYSTEM,
        messages=[{"role": "user", "content": f"Sản phẩm: {query}"}],
        tools=[{"type": TOOL_TYPE, "name": "web_search", "max_uses": MAX_USES, "allowed_domains": domains}],
        output_config={"effort": "low"},
    )


def search(query: str, domains: list[str]) -> tuple[list[str], dict]:
    """Trusted retailer product links the Claude web search finds for `query`, and this source's status for the card:
    {"status": "ok"|"cached"|"rate_limited"|"error"|"disabled", "links": n, "searches": n}. Never raises."""
    if not enabled():
        return [], {"status": "disabled", "links": 0}
    key = f"{query}|{','.join(domains)}"
    with _lock:
        hit = _cache.get(key)
        if hit and _clock() - hit[0] < CACHE_H * 3600:
            return list(hit[1]), {"status": "cached", "links": len(hit[1])}
        while _recent and _clock() - _recent[0] >= 3600:
            _recent.popleft()
        if len(_recent) >= SEARCHES_PER_HOUR:
            return [], {"status": "rate_limited", "links": 0}
        _recent.append(_clock())
    t0 = time.monotonic()
    try:
        r = _call(query, domains)
    except Exception as e:  # noqa: BLE001  (network, 4xx/5xx, timeout: a status, never a broken chat)
        USAGE["errors"] += 1
        return [], {"status": "error", "links": 0, "note": type(e).__name__}
    urls, errors = result_urls(_get(r, "content"))
    usage = _get(r, "usage")
    searches = _get(_get(usage, "server_tool_use"), "web_search_requests") or 0
    USAGE["calls"] += 1
    USAGE["searches"] += searches
    USAGE["input_tokens"] += _get(usage, "input_tokens") or 0
    USAGE["output_tokens"] += _get(usage, "output_tokens") or 0
    if errors and not urls:
        USAGE["errors"] += 1
        return [], {"status": "error", "links": 0, "note": ",".join(errors)}
    links = retailer_links(urls)
    with _lock:
        _cache[key] = (_clock(), links)
    return links, {"status": "ok", "links": len(links), "searches": searches, "results": len(urls),
                   "seconds": round(time.monotonic() - t0, 1)}


def reset() -> None:
    """Forget the cache and the hourly count (tests)."""
    with _lock:
        _cache.clear()
        _recent.clear()
