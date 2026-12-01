"""Queue of seller hosts the open web search found but nobody has reviewed yet (Khuy 01/12, A+B).

Their pages are never read for a price. Each sighting goes to the seller_candidates table of the retail database
(store.py; one row per host and category, counted, with the last query), which the next offline review reads to
decide which sellers to check. Marketplaces and price-comparison sites go other ways (price service, decision of
29/11) and are never queued. Writing never breaks a chat.
"""
from __future__ import annotations

from . import store
from .fetch import is_hard_blocked

SKIP_HOSTS = ("shopee.vn", "lazada.vn", "tiki.vn", "sendo.vn", "websosanh.vn",
              "shp.ee", "shope.ee")  # Shopee's short and affiliate links (linkcheck treats shope.ee the same way)


def skipped(host: str) -> bool:
    """A marketplace, a price-comparison site (or a subdomain of one), or a host the fetcher refuses outright."""
    host = (host or "").strip().lower().rstrip(".")
    return (not host or any(host == h or host.endswith(f".{h}") for h in SKIP_HOSTS) or is_hard_blocked(host))


def record(host: str, category: str, query: str) -> None:
    """Count one sighting of an unreviewed seller host. Never raises."""
    if skipped(host):
        return
    store.record_candidate(host.strip().lower(), category, query)
