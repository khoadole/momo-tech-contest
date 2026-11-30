"""TEST FIXTURES ONLY for the link check (momo_agent.linkcheck): the fictional market "Chợ Mẫu" on reserved
.example hosts, plus a simulated blocklist and domain ages for those hosts.

Ported on 2026-12-01 from momo-techday-2026 tests/fixture_world.py (only the link-check part). Nothing under
src/ imports this module: the shipped blocklist and domain-age tables stay empty, so the product never runs on this
data. The .example TLD is reserved (RFC 2606), so no host here is a real site.

`patches()` lists every (object, attribute, value) the fixture replaces; tests opt in with the `sim_world` or
`sim_vocab` fixtures of tests/conftest.py (monkeypatch, undone after each test).
"""
from __future__ import annotations

import copy
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Optional

from momo_agent.linkcheck import domain_check, url_parse

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "linkcheck"


@lru_cache(maxsize=None)
def _fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def load_fixture_json(name: str) -> dict:
    """A file from tests/fixtures/linkcheck, read once per process and parsed fresh (callers may mutate it)."""
    return json.loads(_fixture_text(name))


# ---------- simulated reputation data ----------

@lru_cache(maxsize=1)
def official_domains_with_sim() -> dict:
    """linkcheck/data/official_domains.json plus the test-only brand "Chợ Mẫu"."""
    data = copy.deepcopy(domain_check.load_official_domains())
    extra = load_fixture_json("official_domains_sim.json")
    data["brands"] = {**data["brands"], **extra["brands"]}
    data["vietnam"] = [*data["vietnam"], *extra["vietnam"]]
    return data


@lru_cache(maxsize=1)
def _blocklist() -> dict[str, dict]:
    data = load_fixture_json("blocklist.json")
    return {entry["host"].lower(): entry for entry in data.get("hosts", [])}


def blocklist() -> dict[str, dict]:
    return dict(_blocklist())


@lru_cache(maxsize=1)
def _domain_ages() -> tuple[tuple[str, int], ...]:
    data = load_fixture_json("domain_ages.json")
    return tuple((host.lower(), int(rec["age_days"])) for host, rec in data.get("hosts", {}).items())


def domain_ages() -> dict[str, int]:
    return dict(_domain_ages())


@lru_cache(maxsize=1)
def age_origin() -> str:
    return str(load_fixture_json("domain_ages.json").get("origin_vi") or "dữ liệu mô phỏng của test")


@lru_cache(maxsize=1)
def _sim_tables() -> tuple[tuple[str, Any], ...]:
    return tuple(domain_check.official_tables(official_domains_with_sim()).items())


# ---------- the fixture market's link shapes ----------

SIM_PLATFORM_DOMAINS = {"chomau.example": "chomau"}
# Offer id of the fixture market: two letters + four digits ("cm0201"), or the older dashed form ("cm-001").
_OFFER_ID = r"(?P<offer>[a-z]{2}\d{4}|[a-z][a-z0-9]*-\d+)"
# Chợ Mẫu: /p/<slug>-<offer_id>
_CHOMAU_RE = re.compile(r"^/p/(?:(?P<slug>.+)-)?" + _OFFER_ID + r"/?$", re.IGNORECASE)
# Independent .example shops: last path segment "<slug>-<offer_id>" (optional .html)
_EXAMPLE_SEGMENT_RE = re.compile(r"^(?:(?P<slug>.+)-)?" + _OFFER_ID + r"(?:\.html?)?$", re.IGNORECASE)
_REAL_READ_PATH = url_parse._read_path


def read_path_with_sim(platform: Optional[str], host: str, path: str):
    """url_parse._read_path plus the fixture market's link shapes."""
    if platform == "chomau":
        m = _CHOMAU_RE.match(path)
        if m:
            return url_parse._slug_to_name(m["slug"]), m["offer"].lower(), None
        return None, None, None
    if platform is None and host.endswith(".example"):
        segments = [s for s in path.split("/") if s]
        if segments:
            m = _EXAMPLE_SEGMENT_RE.match(segments[-1])
            if m:
                return url_parse._slug_to_name(m["slug"]), m["offer"].lower(), None
    return _REAL_READ_PATH(platform, host, path)


def vocab_patches() -> list[tuple[object, str, Any]]:
    """The fixture market's link shapes, on top of what the product ships."""
    return [
        (url_parse, "PLATFORM_DOMAINS", {**url_parse.PLATFORM_DOMAINS, **SIM_PLATFORM_DOMAINS}),
        (url_parse, "_read_path", read_path_with_sim),
    ]


# ---------- applying it ----------

def patches() -> list[tuple[object, str, Any]]:
    """Every (object, attribute, value) the simulated link-check world replaces."""
    out: list[tuple[object, str, Any]] = [*vocab_patches()]
    out += [(domain_check, name, value) for name, value in _sim_tables()]
    out += [
        (domain_check, "load_blocklist", blocklist),
        (domain_check, "load_domain_ages", domain_ages),
        (domain_check, "offline_age_origin", age_origin),
    ]
    return out


def install(setattr_: Callable[[object, str, Any], None] = setattr) -> None:
    for obj, name, value in patches():
        setattr_(obj, name, value)


def install_vocab(setattr_: Callable[[object, str, Any], None] = setattr) -> None:
    for obj, name, value in vocab_patches():
        setattr_(obj, name, value)
