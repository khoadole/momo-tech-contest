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
from . import store
from .config import load_config
from .fetch import strip_query

TOOL_TYPE = "web_search_20250305"   # Haiku 5.5 does not take web_search_20260209 (claude-api skill, 01/12)
MAX_USES = 2
# The search runs on a cheap model of its own, never the chat's CLAUDE_MODEL (Khuy 01/12: "phần search này dùng model
# rẻ thôi"). The search fee (10 USD per 1,000) is most of the cost, so the open search makes one search per question.
MODEL_ENV = "WEB_SEARCH_MODEL"
DEFAULT_MODEL = "claude-haiku-5-5"
TOP_K = 10          # open search: the first 10 result URLs, in the search's order (Claude đề xuất, Khuy duyệt 01/12)
OPEN_MAX_USES = 1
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


SYSTEM_OPEN = ("Bạn tìm trang bán của đúng sản phẩm người dùng hỏi trên các trang bán hàng ở Việt Nam. "
               "Dùng công cụ web_search, viết câu tìm bằng tên sản phẩm (kèm dung tích hoặc cỡ nếu có). "
               "Không cần trả lời gì thêm: chỉ cần tìm.")


def model() -> str:
    """The search model: WEB_SEARCH_MODEL, else claude-haiku-5-5. Never the chat's CLAUDE_MODEL."""
    return os.environ.get(MODEL_ENV, "").strip() or DEFAULT_MODEL


def _call(query: str, domains: list[str] | None) -> Any:
    """One Messages API call with the web search tool. domains None: the open search (no allowed_domains, one
    search). Tests replace this function."""
    tool: dict[str, Any] = {"type": TOOL_TYPE, "name": "web_search", "max_uses": MAX_USES if domains else OPEN_MAX_USES}
    if domains:
        tool["allowed_domains"] = domains
    client = llm._get_client().with_options(timeout=TIMEOUT_S)
    return client.messages.create(
        model=model(), max_tokens=MAX_TOKENS, system=SYSTEM if domains else SYSTEM_OPEN,
        messages=[{"role": "user", "content": f"Sản phẩm: {query}"}],
        tools=[tool],
        output_config={"effort": "low"},
    )


def _search(key: str, query: str, domains: list[str] | None, keep: Callable[[list[str]], list[str]],
            count: str) -> tuple[list[str], dict]:
    """One cached, rate-limited search: (kept URLs, status). `keep` turns the result URLs into what is cached and
    returned; `count` names the status field that counts them. Never raises."""
    if not enabled():
        return [], {"status": "disabled", count: 0}
    with _lock:
        hit = _cache.get(key)
        if hit and _clock() - hit[0] < CACHE_H * 3600:
            return list(hit[1]), {"status": "cached", count: len(hit[1])}
    saved = store.get_search(key)  # searched before, even before a restart: never paid for twice (Khuy 01/12)
    if saved is not None:
        with _lock:
            _cache[key] = (_clock(), list(saved["urls"]))
        return list(saved["urls"]), {"status": "stored", count: len(saved["urls"]), "results": saved["results"],
                                     "searched_at": saved["searched_at"]}
    with _lock:
        while _recent and _clock() - _recent[0] >= 3600:
            _recent.popleft()
        if len(_recent) >= SEARCHES_PER_HOUR:
            return [], {"status": "rate_limited", count: 0}
        _recent.append(_clock())
    t0 = time.monotonic()
    try:
        r = _call(query, domains)
    except Exception as e:  # noqa: BLE001  (network, 4xx/5xx, timeout: a status, never a broken chat)
        USAGE["errors"] += 1
        return [], {"status": "error", count: 0, "note": type(e).__name__}
    urls, errors = result_urls(_get(r, "content"))
    usage = _get(r, "usage")
    searches = _get(_get(usage, "server_tool_use"), "web_search_requests") or 0
    USAGE["calls"] += 1
    USAGE["searches"] += searches
    USAGE["input_tokens"] += _get(usage, "input_tokens") or 0
    USAGE["output_tokens"] += _get(usage, "output_tokens") or 0
    if errors and not urls:
        USAGE["errors"] += 1
        return [], {"status": "error", count: 0, "note": ",".join(errors)}
    kept = keep(urls)
    with _lock:
        _cache[key] = (_clock(), kept)
    store.put_search(key, query, "domains" if domains else "open", kept, len(urls), searches)
    return kept, {"status": "ok", count: len(kept), "searches": searches, "results": len(urls),
                  "seconds": round(time.monotonic() - t0, 1)}


def search(query: str, domains: list[str]) -> tuple[list[str], dict]:
    """Trusted retailer product links the Claude web search finds for `query`, and this source's status for the card:
    {"status": "ok"|"cached"|"rate_limited"|"error"|"disabled", "links": n, "searches": n}. Never raises."""
    return _search(f"{query}|{','.join(domains)}", query, domains, retailer_links, "links")


def top_urls(urls: list[str]) -> list[str]:
    """The first TOP_K distinct result URLs, query string and fragment dropped, in the search's order."""
    out: list[str] = []
    for u in urls:
        url = strip_query(str(u).split("#")[0])
        if url not in out:
            out.append(url)
        if len(out) == TOP_K:
            break
    return out


def search_open(query: str) -> tuple[list[str], dict]:
    """The open web search (Khuy 01/12, A+B): the top TOP_K result URLs of any site, for catalog.py to keep only the
    reviewed sellers of the product's category. Status {"status", "results": n, "searches", "seconds"}: "results"
    is how many results the search gave (before the top-k cut), or the cached count. Never raises."""
    links, st = _search(f"open|{query}", query, None, top_urls, "results")
    if st["status"] == "ok":
        st["kept_top"] = len(links)
    return links, st


def reset() -> None:
    """Forget the cache and the hourly count (tests)."""
    with _lock:
        _cache.clear()
        _recent.clear()
