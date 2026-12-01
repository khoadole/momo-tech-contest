"""Queue of seller hosts the open web search found but nobody has reviewed yet (Khuy 01/12, A+B).

Their pages are never read for a price. Each sighting is one JSON line {"host", "category", "query", "seen_at"} in
SELLER_CANDIDATES_PATH (default ~/.momo-engine/seller_candidates.jsonl, outside the repo so the server's git tree
stays clean); the next offline review reads it to decide which sellers to check. Marketplaces and price-comparison
sites go other ways (price service, decision of 29/11) and are never queued. Writing never breaks a chat.
"""
from __future__ import annotations

import json
import logging
import os
import threading
from datetime import datetime
from pathlib import Path

from .fetch import is_hard_blocked

log = logging.getLogger(__name__)

PATH_ENV = "SELLER_CANDIDATES_PATH"
SKIP_HOSTS = ("shopee.vn", "lazada.vn", "tiki.vn", "sendo.vn", "websosanh.vn",
              "shp.ee", "shope.ee")  # Shopee's short and affiliate links (linkcheck treats shope.ee the same way)
_lock = threading.Lock()


def path() -> Path:
    return Path(os.environ.get(PATH_ENV) or Path.home() / ".momo-engine" / "seller_candidates.jsonl")


def skipped(host: str) -> bool:
    """A marketplace, a price-comparison site (or a subdomain of one), or a host the fetcher refuses outright."""
    host = (host or "").strip().lower().rstrip(".")
    return (not host or any(host == h or host.endswith(f".{h}") for h in SKIP_HOSTS) or is_hard_blocked(host))


def record(host: str, category: str, query: str) -> None:
    """Append one sighting of an unreviewed seller host. Never raises."""
    if skipped(host):
        return
    line = json.dumps({"host": host.strip().lower(), "category": category, "query": query,
                       "seen_at": datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False)
    try:
        target = path()
        with _lock:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
    except OSError as e:
        log.warning("seller candidate %s not queued: %s", host, type(e).__name__)
