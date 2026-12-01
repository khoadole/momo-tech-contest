"""Trusted sellers per product category, from the offline review files (Khuy 01/12, choice "A+B").

The open web search (websearch.search_open) may return any site. Only the pages of sellers in this list, for the
product's category, are read for a price. The list is `dataset/seller_review/<category>.json`, written by a Claude
subagent that checked each seller offline (legal entity, brand listings, robots.txt, terms, a sample product page):
Claude đề xuất, chưa duyệt. A seller is used only with verdict "use_for_price"; "do_not_use" never reaches the fetcher.
An entry with `retailers_json_id` is a site already in retailers.json (the tech chains) and reuses that entry.
A file or entry that does not parse is logged and skipped: a bad review file must never break a chat.
"""
from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

from .config import RetailerConfig, Site, _site_from, load_config

log = logging.getLogger(__name__)

CATEGORIES = ("phone", "audio", "computer", "accessory", "gaming", "home", "beauty", "health", "fashion", "grocery")
NON_TECH = ("beauty", "health", "grocery", "fashion")
USE = "use_for_price"
USABLE_TIERS = ("A", "A tạm", "B")  # tiers of note 29/11; anything else is not a trusted seller yet


def default_review_dir() -> Path:
    """dataset/seller_review, found the same way as catalog.CATALOG_DIR (MOMO_DATASET overrides)."""
    return Path(os.environ.get("MOMO_DATASET", Path(__file__).resolve().parents[4] / "dataset")) / "seller_review"


REVIEW_DIR = default_review_dir()


def _hosts(d: dict) -> list[str]:
    """Hosts of a reviewed seller plus the www / bare twin of each, so "www.hasaki.vn" and "hasaki.vn" both match."""
    out: list[str] = []
    for h in [*(d.get("hosts") or []), *(d.get("domains") or [])]:
        h = str(h).strip().lower().rstrip(".")
        if not h:
            continue
        twin = h[4:] if h.startswith("www.") else f"www.{h}"
        for x in (h, twin):
            if x not in out:
                out.append(x)
    return out


def _site(d: dict, retailers: RetailerConfig) -> Optional[Site]:
    if d.get("verdict") != USE:
        return None
    rid = d.get("retailers_json_id")
    if rid:
        return retailers.site(str(rid).strip().lower())
    if str(d.get("tier") or "").strip() not in USABLE_TIERS:
        return None  # "chưa xếp" (household business, multi-seller market): Khuy has not said yes to those (01/12)
    legal = dict(d.get("legal_entity") or {})
    legal["tax_id"] = legal.get("tax_id") or ""
    legal["name"] = legal.get("name") or ""
    entry = {**d, "hosts": _hosts(d), "legal_entity": legal, "enabled": True,
             "terms": [t for t in d.get("terms") or [] if isinstance(t, dict)]}
    return _site_from(entry)


@lru_cache(maxsize=8)
def _load(path: str) -> dict[str, tuple[Site, ...]]:
    root = Path(path)
    if not root.is_dir():
        return {}
    retailers = load_config()
    out: dict[str, tuple[Site, ...]] = {}
    for f in sorted(root.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            log.warning("seller review file %s skipped: %s", f.name, type(e).__name__)
            continue
        if not isinstance(data, dict) or not isinstance(data.get("sites") or [], list):
            log.warning("seller review file %s is not {category, sites: [...]}; skipped", f.name)
            continue
        category = str(data.get("category") or f.stem)
        if category not in CATEGORIES:
            log.warning("seller review file %s names an unknown category %r; skipped", f.name, category)
            continue
        sites: list[Site] = []
        for d in data.get("sites") or []:
            try:
                site = _site(d, retailers) if isinstance(d, dict) else None
            except Exception as e:  # noqa: BLE001  (any wrong shape: that seller is skipped, the chains keep working)
                log.warning("seller %r in %s skipped: %s", d.get("id") if isinstance(d, dict) else d, f.name,
                            type(e).__name__)
                continue
            if site is not None and all(s.id != site.id for s in sites):
                sites.append(site)
        out[category] = tuple(sites)
    return out


def sellers_by_category(path: Path | None = None) -> dict[str, list[Site]]:
    """{category: [Site]} of the reviewed sellers with verdict use_for_price, in file order."""
    return {k: list(v) for k, v in _load(str(path or REVIEW_DIR)).items()}


def sites_for(category: Optional[str]) -> list[Site]:
    return list(_load(str(REVIEW_DIR)).get(category or "", ()))


def site_for(url: str, category: Optional[str]) -> Optional[Site]:
    """The reviewed seller of `category` that owns `url`, or None."""
    return next((s for s in sites_for(category) if s.owns(url)), None)


def fetch_config() -> RetailerConfig:
    """retailers.json plus every reviewed seller, for the shared PoliteFetcher (robots.txt, spacing, page cache)."""
    base = load_config()
    sites = dict(base.sites)
    for group in _load(str(REVIEW_DIR)).values():
        for s in group:
            sites.setdefault(s.id, s)
    return RetailerConfig(sites=sites)


@lru_cache(maxsize=8)
def _policies(path: str) -> dict[str, dict]:
    """{seller id: {"url", "quote"}} of the return / warranty policy each usable reviewed seller has."""
    out: dict[str, dict] = {}
    usable = {s.id for group in _load(path).values() for s in group}  # only sellers the loader accepted
    root = Path(path)
    for f in sorted(root.glob("*.json")) if root.is_dir() else []:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            entries = data.get("sites") or [] if isinstance(data, dict) else []
        except (OSError, ValueError, AttributeError):
            continue
        for d in entries if isinstance(entries, list) else []:
            sid = str(d.get("id", "")).strip().lower() if isinstance(d, dict) else ""
            p = d.get("warranty_policy") if sid in usable else None
            if isinstance(p, dict) and p.get("url"):
                out.setdefault(sid, {"url": p["url"], "quote": p.get("quote")})
    return out


def warranty_policy(site_id: str) -> Optional[dict]:
    """The seller's return / warranty policy {"url", "quote"} from its review, or None."""
    return _policies(str(REVIEW_DIR)).get(site_id)


def reset() -> None:
    """Forget the loaded files (tests, or after the review files change)."""
    _load.cache_clear()
    _policies.cache_clear()
