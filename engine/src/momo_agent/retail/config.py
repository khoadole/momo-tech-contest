"""Which retailer sites the price agent knows, and which ones are switched on.

The list lives in `app/data/retailers.json` (one entry per site: name, legal entity, official hosts, tier and its
source, robots summary, terms quote with URL and date read, the verdict of the feasibility note, product URL
patterns, sitemaps, minimum seconds between requests). Source of the data: the vault notes
`Research/purchase-decision-group-chat/findings/2026-11-29_agent-gia-kha-thi.md` (verdicts, robots, terms) and
`.../2026-11-29_web-uy-tin-do-cong-nghe.md` (tiers, legal entities).

Switches, read from the environment on every call:
- `ENABLE_RETAIL_PAGES=1` (RETAILER_AGENT in the prototype) is the global kill switch. Without exactly "1" nothing of this package sends a request.
- Which sites: when `RETAILER_SITES` is set (comma list of site ids or aliases, e.g. "dienmayxanh,fptshop"), exactly
  those sites are on and the `enabled` flags of the JSON file are ignored, so a site can be switched on or off
  without editing a file. When it is unset or blank, the JSON flags decide (all `false` on 2026-11-29: Khuy has not
  approved any site yet). Claude đề xuất (chưa ai duyệt): the task text said "from retailers.json or env".
- A site whose verdict is `do_not_use` (terms forbid automated tools, or forbid downloading and storing content) is
  never on, whatever the switches say.
- `RETAILER_COMMENTS=1`: read buyer reviews that are already in the page HTML (default off).
- `RETAILER_AGENT_MODEL`: the Claude model for the few jobs code cannot do (default `claude-haiku-5-5`).
- `RETAILER_AGENT_LLM=0`: never call Claude from this package (code-only reading). Claude đề xuất (chưa ai duyệt).
"""
from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable, Optional, Pattern
from urllib.parse import urlsplit

log = logging.getLogger(__name__)

CONFIG_PATH = Path(__file__).resolve().parent / "retailers.json"

KILL_SWITCH_ENV = "ENABLE_RETAIL_PAGES"  # "RETAILER_AGENT" in the prototype
SITES_ENV = "RETAILER_SITES"
COMMENTS_ENV = "RETAILER_COMMENTS"
MODEL_ENV = "RETAILER_AGENT_MODEL"
LLM_ENV = "RETAILER_AGENT_LLM"
ALL_ENVS = (KILL_SWITCH_ENV, SITES_ENV, COMMENTS_ENV, MODEL_ENV, LLM_ENV)
DEFAULT_MODEL = "claude-haiku-5-5"   # the model Khuy named on 2026-11-29 ("Claude Haiku 5.5")

VERDICTS = frozenset({"use_for_price", "pending_commercial", "pending_ai_signal", "insufficient_data",
                      "dropped_same_entity", "do_not_use"})
NEVER_ENABLE = frozenset({"do_not_use"})
MIN_INTERVAL_FLOOR_S = 2.0   # no site is asked more often than every 2 seconds (note khả thi mục 3.5). Claude đề xuất

_warned_names: set[str] = set()


@dataclass(frozen=True)
class TermsQuote:
    url: Optional[str]
    read_on: str
    quote: str
    applies_to: str = ""


@dataclass(frozen=True)
class Site:
    id: str
    name: str
    hosts: tuple[str, ...]
    base_url: str
    entity_id: str
    legal_entity_name: str = ""
    tax_id: str = ""
    aliases: tuple[str, ...] = ()
    path_prefixes: tuple[str, ...] = ()
    tier: str = ""
    tier_labels: str = ""
    tier_source: str = ""
    robots_url: str = ""
    robots_summary: str = ""
    terms: tuple[TermsQuote, ...] = ()
    verdict: str = "insufficient_data"
    verdict_vi: str = ""
    enabled_default: bool = False
    product_url_patterns: tuple[Pattern[str], ...] = ()
    sitemaps: tuple[str, ...] = ()
    sitemap_robots_pattern: str = ""
    sitemap_child_hint: str = ""
    min_interval_s: float = MIN_INTERVAL_FLOOR_S
    comments_in_html: bool = False
    comments_usable: bool = False
    notes: tuple[str, ...] = ()

    @property
    def can_enable(self) -> bool:
        return self.verdict not in NEVER_ENABLE

    def owns(self, url: str) -> bool:
        """The URL is on one of this site's official hosts (and under its path prefix, if it has one)."""
        try:
            parts = urlsplit(url)
        except ValueError:
            return False
        host = (parts.hostname or "").rstrip(".").lower()
        if host not in self.hosts:
            return False
        if self.path_prefixes:
            path = parts.path or "/"
            return path == "/robots.txt" or any(path.startswith(p) for p in self.path_prefixes)
        return True

    def is_product_url(self, url: str) -> bool:
        """The URL's path has the shape of this site's product pages (product_url_patterns). An empty pattern list
        accepts nothing: the shape is unknown, so no URL of the site is used."""
        if not self.owns(url):
            return False
        try:
            path = urlsplit(url).path or "/"
        except ValueError:
            return False
        path = path.rstrip("/") or "/"
        return any(p.search(path) for p in self.product_url_patterns)


@dataclass
class RetailerConfig:
    sites: dict[str, Site] = field(default_factory=dict)   # in file order (priority order)

    def site(self, site_id: str) -> Optional[Site]:
        return self.sites.get(site_id)

    def resolve_name(self, name: str) -> Optional[Site]:
        key = name.strip().lower()
        if key in self.sites:
            return self.sites[key]
        for s in self.sites.values():
            if key in s.aliases:
                return s
        return None

    def site_for_url(self, url: Optional[str]) -> Optional[Site]:
        """The site whose official host (and path prefix) the URL is on, or None."""
        if not isinstance(url, str) or not url.strip():
            return None
        for s in self.sites.values():
            if s.owns(url.strip()):
                return s
        return None

    def site_for_host(self, host: Optional[str]) -> Optional[Site]:
        h = (host or "").rstrip(".").lower()
        for s in self.sites.values():
            if h in s.hosts:
                return s
        return None

    def enabled_ids(self) -> list[str]:
        """Ids of the sites switched on, in file order (see the module docstring). Ignores the kill switch."""
        raw = os.environ.get(SITES_ENV, "")
        if raw.strip():
            wanted: set[str] = set()
            for name in raw.split(","):
                if not name.strip():
                    continue
                site = self.resolve_name(name)
                if site is None:
                    if name.strip() not in _warned_names:
                        log.warning("%s names an unknown retailer site; ignored", SITES_ENV)
                        _warned_names.add(name.strip())
                    continue
                if not site.can_enable:
                    if site.id not in _warned_names:
                        log.warning("retailer site %s has verdict %s and cannot be switched on", site.id, site.verdict)
                        _warned_names.add(site.id)
                    continue
                wanted.add(site.id)
            return [sid for sid in self.sites if sid in wanted]
        return [sid for sid, s in self.sites.items() if s.enabled_default and s.can_enable]

    def enabled_sites(self) -> list[Site]:
        return [self.sites[sid] for sid in self.enabled_ids()]

    def is_enabled(self, site: Site) -> bool:
        return site.id in self.enabled_ids()

    def same_entity(self, site: Site) -> list[Site]:
        return [s for s in self.sites.values() if s.entity_id == site.entity_id]


# ---------- loading ----------

def _tuple(v: Any) -> tuple:
    return tuple(v) if isinstance(v, (list, tuple)) else ()


def _site_from(d: dict) -> Site:
    sid = str(d["id"]).strip().lower()
    hosts = tuple(str(h).strip().lower().rstrip(".") for h in d.get("hosts", []) if str(h).strip())
    if not hosts:
        raise ValueError(f"site {sid} has no hosts")
    verdict = str(d.get("verdict", "insufficient_data"))
    if verdict not in VERDICTS:
        raise ValueError(f"site {sid} has an unknown verdict {verdict!r}")
    legal = d.get("legal_entity") or {}
    robots = d.get("robots") or {}
    comments = d.get("comments") or {}
    terms = tuple(TermsQuote(url=t.get("url"), read_on=str(t.get("read_on", "")), quote=str(t.get("quote", "")),
                             applies_to=str(t.get("applies_to", ""))) for t in d.get("terms", []) if isinstance(t, dict))
    patterns = tuple(re.compile(p, re.IGNORECASE) for p in d.get("product_url_patterns", []) if p)
    try:
        interval = float(d.get("min_interval_s", MIN_INTERVAL_FLOOR_S))
    except (TypeError, ValueError):
        interval = MIN_INTERVAL_FLOOR_S
    return Site(
        id=sid, name=str(d.get("name", sid)), hosts=hosts, base_url=str(d.get("base_url") or f"https://{hosts[0]}"),
        entity_id=str(d.get("entity_id") or sid), legal_entity_name=str(legal.get("name", "")),
        tax_id=str(legal.get("tax_id", "")), aliases=tuple(str(a).strip().lower() for a in _tuple(d.get("aliases"))),
        path_prefixes=tuple(str(p) for p in _tuple(d.get("path_prefixes"))), tier=str(d.get("tier", "")),
        tier_labels=str(d.get("tier_labels", "")), tier_source=str(d.get("tier_source", "")),
        robots_url=str(robots.get("url", "")), robots_summary=str(robots.get("summary", "")), terms=terms,
        verdict=verdict, verdict_vi=str(d.get("verdict_vi", "")), enabled_default=d.get("enabled") is True,
        product_url_patterns=patterns, sitemaps=tuple(str(u) for u in _tuple(d.get("sitemaps"))),
        sitemap_robots_pattern=str(d.get("sitemap_robots_pattern") or ""),
        sitemap_child_hint=str(d.get("sitemap_child_hint") or ""),
        min_interval_s=max(MIN_INTERVAL_FLOOR_S, interval),
        comments_in_html=comments.get("in_html") is True, comments_usable=comments.get("usable") is True,
        notes=tuple(str(n) for n in _tuple(d.get("notes"))),
    )


def parse_config(data: dict) -> RetailerConfig:
    sites: dict[str, Site] = {}
    for d in data.get("sites", []):
        site = _site_from(d)
        if site.id in sites:
            raise ValueError(f"duplicate site id {site.id}")
        sites[site.id] = site
    return RetailerConfig(sites=sites)


@lru_cache(maxsize=4)
def load_config(path: Optional[str] = None) -> RetailerConfig:
    target = Path(path) if path else CONFIG_PATH
    return parse_config(json.loads(target.read_text(encoding="utf-8")))


def config_from_sites(sites: Iterable[Site]) -> RetailerConfig:
    """A config from Site objects (tests)."""
    return RetailerConfig(sites={s.id: s for s in sites})


# ---------- switches ----------

def kill_switch_on() -> bool:
    """ENABLE_RETAIL_PAGES is exactly "1"."""
    return os.environ.get(KILL_SWITCH_ENV, "").strip() == "1"


def comments_on() -> bool:
    return os.environ.get(COMMENTS_ENV, "").strip() == "1"


def agent_model() -> str:
    return os.environ.get(MODEL_ENV, "").strip() or DEFAULT_MODEL


def llm_switch_on() -> bool:
    """False only when RETAILER_AGENT_LLM is exactly "0"."""
    return os.environ.get(LLM_ENV, "").strip() != "0"


def is_enabled_by_env(config: Optional[RetailerConfig] = None) -> bool:
    """The kill switch is on and at least one site is switched on."""
    if not kill_switch_on():
        return False
    return bool((config or load_config()).enabled_ids())


def status(config: Optional[RetailerConfig] = None) -> list[dict]:
    """Every known site, on or off, for a transparency page. Sends nothing."""
    cfg = config or load_config()
    on_ids = set(cfg.enabled_ids()) if kill_switch_on() else set()
    out = []
    for s in cfg.sites.values():
        out.append({
            "id": s.id, "name": s.name, "on": s.id in on_ids, "can_enable": s.can_enable, "verdict": s.verdict,
            "verdict_vi": s.verdict_vi, "tier": s.tier, "legal_entity": s.legal_entity_name, "tax_id": s.tax_id,
            "entity_id": s.entity_id, "terms_urls": sorted({t.url for t in s.terms if t.url}),
            "robots_url": s.robots_url,
        })
    return out
