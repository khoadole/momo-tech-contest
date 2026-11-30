"""Scam check of the link the user sent (URL rules, `check`).

Ported on 2026-12-01 from momo-techday-2026 app/tools/domain_check.py (commit b3afbe3) with the rules unchanged.
Only the URL rules came over: the offer rules R8-R10 (`check_offer`: price far below the market, new seller, burst of
5-star reviews) needed that repo's Offer model and stay out; shop.py keeps its own low-price rule. The constants of
R8-R10 are kept so the rule numbering stays the same as the research note.

The rules follow the scam research note of 2026-11-29 ("Soi lừa đảo khi người dùng chỉ gửi tên hoặc link sản
phẩm", vault Research/purchase-decision-group-chat/findings/2026-11-29_soi-lua-dao-tu-ten-hoac-link.md, section 4).
The code keeps its own rule numbers because other modules use these constants. Research id -> code:
  research R1 brand word in a strange domain  -> R1_BRAND_IN_DOMAIN yellow; R1_LOOKALIKE_DOMAIN red when a disguise
                                                 signal comes with it (blocklist, new domain, "@" before the host)
  research R2 official host used as a prefix  -> R1_LOOKALIKE_DOMAIN red (shopee.vn.abc.xyz, shopee.vn-sale.com);
                                                 also a brand label as a subdomain (shopee.abc.xyz, DESIGN.md A2)
  research R3 punycode / homoglyph            -> R2_PUNYCODE_HOST
  research R4 label a few letters off a brand -> R1_LOOKALIKE_DOMAIN red. The code keeps DESIGN.md's limit of 2
                                                 letters; the research proposes 1 (open decision for Khuy)
  research R5 tinnhiemmang.vn list            -> not built. R6_BLOCKLISTED_HOST reads linkcheck/data/blocklist.json,
                                                 empty in the product (only tests fill it)
  research R6 Google Safe Browsing            -> R11_SAFE_BROWSING red (live only)
  research Y1 domain younger than 32 days     -> R7_NEW_DOMAIN
  research Y2 RDAP says not registered        -> R12_DOMAIN_NOT_REGISTERED yellow (live only)
  research Y3 .vn age through crt.sh          -> not built: a .vn age is reported as not checked
  research Y4 price far below the market      -> R8_PRICE_TOO_LOW
  research Y5 third-party URL shortener       -> R4_URL_SHORTENER
  research Y6 IP host, "@" before host, port  -> R3_IP_HOST, R3_USERINFO, R3_NONSTANDARD_PORT
Not in the research table, kept from DESIGN.md: R5_PLAIN_HTTP, R9_NEW_SELLER, R10_REVIEW_BURST.
Match on the full constant, not a bare "R1" prefix, because "R10_..." and "R11_..." also start with "R1".

Report level: red if any red signal, else yellow if any yellow, else clear. "clear" means "chưa thấy dấu hiệu lừa
đảo, không phải bảo đảm": no rule here can show that a site is honest, so no message says it is. `unknown` only when
the input cannot be read (empty text, or a link without a readable host). Info signals never change the level: a
brand's real site in another country (R1_FOREIGN_OFFICIAL), and, in live mode only, the checks that could not be
done (codes in NOT_CHECKED_CODES) and the checks that found nothing.

Offline by default. With env ENABLE_LIVE_REPUTATION=1, `check` also asks RDAP and Google Safe Browsing through
`linkcheck.reputation` (never for official hosts, reserved .example/.test hosts).

`ScamSignal.source` is shown to the user as "Nguồn: ...": it is a real URL when the rule rests on one, else
"Quy tắc của nhóm". The origin of each threshold ("Claude đề xuất (chưa ai duyệt)") stays in the code comments.

Registrable domains come from the Public Suffix List snapshot in linkcheck/data/public_suffix_snapshot.dat (VERSION
2026-11-27_12-48-40_UTC, downloaded 2026-11-29 from https://publicsuffix.org/list/public_suffix_list.dat, MPL 2.0).
It is read from disk only; nothing fetches the list at runtime.
"""
from __future__ import annotations

import json
import os
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlsplit

import httpx

from . import reputation
from .models import InputKind, ParsedInput, ScamReport, ScamSignal
from .url_parse import explicit_port, is_ip_host, parse

# ---------- signal codes ----------
R1_LOOKALIKE_DOMAIN = "R1_LOOKALIKE_DOMAIN"
R1_BRAND_IN_DOMAIN = "R1_BRAND_IN_DOMAIN"
R1_FOREIGN_OFFICIAL = "R1_FOREIGN_OFFICIAL"
R2_PUNYCODE_HOST = "R2_PUNYCODE_HOST"
R3_IP_HOST = "R3_IP_HOST"
R3_NONSTANDARD_PORT = "R3_NONSTANDARD_PORT"
R3_USERINFO = "R3_USERINFO"
R4_URL_SHORTENER = "R4_URL_SHORTENER"
R5_PLAIN_HTTP = "R5_PLAIN_HTTP"
R6_BLOCKLISTED_HOST = "R6_BLOCKLISTED_HOST"
R7_NEW_DOMAIN = "R7_NEW_DOMAIN"
R7_DOMAIN_AGE = "R7_DOMAIN_AGE"                        # info, live only: RDAP age, old enough
R7_AGE_NOT_CHECKED = "R7_AGE_NOT_CHECKED"              # info, live only
R8_PRICE_TOO_LOW = "R8_PRICE_TOO_LOW"
R9_NEW_SELLER = "R9_NEW_SELLER"
R10_REVIEW_BURST = "R10_REVIEW_BURST"
R11_SAFE_BROWSING = "R11_SAFE_BROWSING"                # red, live only
R11_SAFE_BROWSING_NO_MATCH = "R11_SAFE_BROWSING_NO_MATCH"        # info, live only
R11_SAFE_BROWSING_NOT_CHECKED = "R11_SAFE_BROWSING_NOT_CHECKED"  # info, live only
R12_DOMAIN_NOT_REGISTERED = "R12_DOMAIN_NOT_REGISTERED"          # yellow, live only

# Info signals that mean "this check was not done": the report says what was left out instead of reading as clear.
NOT_CHECKED_CODES = frozenset({R7_AGE_NOT_CHECKED, R11_SAFE_BROWSING_NOT_CHECKED})

# Plain words for each report level. Never "an toàn": no check here can prove a site is honest.
LEVEL_LABEL_VI = {
    "red": "Có dấu hiệu lừa đảo",
    "yellow": "Có điểm cần cẩn thận",
    "clear": "Chưa thấy dấu hiệu lừa đảo (không phải bảo đảm)",
    "unknown": "Chưa kiểm được",
}

LIVE_ENV = "ENABLE_LIVE_REPUTATION"

# ---------- sources shown to the user ----------
SOURCE_TEAM = "Quy tắc của nhóm"
SOURCE = SOURCE_TEAM  # default for rules without an outside source (name kept for older callers)
# MoMo 08/10/2026: "Trang web dùng logo, tên và hình ảnh của ngân hàng, MoMo hoặc tổ chức quen thuộc, nhưng địa chỉ
# tên miền không khớp." and "gõ thủ công địa chỉ chính thức [...], không bấm vào đường dẫn đã nhận" (research 3.13).
SOURCE_MOMO_SCAM_GUIDE = "https://www.momo.vn/an-toan-bao-mat/blog/cach-nhan-biet-lua-dao-tren-mang-5160"
# Thanh Tra 28/10/2026 quoting Hanoi police: fake sites have addresses "gần giống với các trang thông tin chính
# thức, đôi khi chỉ khác biệt ở một vài ký tự hoặc chữ số trong tên miền" (research 3.11).
SOURCE_LOOKALIKE = ("https://thanhtra.com.vn/kinh-doanh-90943E907/canh-giac-voi-cac-chieu-tro-lua-dao-moi-khi-mua-"
                    "sam-truc-tuyen-dip-cuoi-nam-cce975132.html")
# Unit 42 (20/08/2019): a newly registered domain is one "registered or had a change in ownership within the last
# 32 days" (research 4, Y1; global data, not Vietnam only).
SOURCE_NEW_DOMAIN = "https://unit42.paloaltonetworks.com/newly-registered-domains-malicious-abuse-by-bad-actors/"
# Bộ Công an 29/01/2026: "không ham rẻ" (research 3.12). The 50% threshold itself is Claude's.
SOURCE_TOO_CHEAP = ("https://bocongan.gov.vn/bai-viet/canh-giac-thu-doan-lua-dao-tren-khong-gian-mang-trong-dip-"
                    "tet-nguyen-dan-1769647271")
# Said next to that link wherever the R8 threshold is shown (review round 3, H4/E2E-4: the link alone read as if the
# ministry had set the number). Uses PRICE_TOO_LOW_RATIO below.
TOO_CHEAP_ORIGIN_FMT = "ngưỡng {pct}% là của nhóm; bài của Bộ Công an chỉ khuyên \"không ham rẻ\""
# IANA root zone page for .vn: RDAP Server "-" (research 3.10).
SOURCE_VN_NO_RDAP = "https://www.iana.org/domains/root/db/vn.html"

# ---------- thresholds ----------

# Edit distance allowed between a candidate label and a brand label, by brand label length.
# DESIGN.md says "<= 2" for every brand; on short labels that flags unrelated real sites as red
# (nike/kiwi vs tiki, hp/ghn/shb vs shp), so short labels get a tighter limit. The research note (4, R4) proposes 1
# for brands of 5+ letters; both values are unreviewed, so DESIGN.md's value stays until Khuy picks one.
FUZZY_MAX_DISTANCE_LONG = 2   # brand label >= 6 letters (shopee, lazada, tiktok), value from DESIGN.md R1. Claude đề xuất (chưa ai duyệt)
FUZZY_LONG_MIN_LEN = 6        # Claude đề xuất (chưa ai duyệt)
FUZZY_MAX_DISTANCE_MID = 1    # brand label of 4-5 letters (tiki). Claude đề xuất (chưa ai duyệt)
FUZZY_MID_MIN_LEN = 4         # Claude đề xuất (chưa ai duyệt); shorter brands (shp) only match by look-alike characters
# Length gap allowed before the edit distance is even computed. A shorter candidate may be at most 1 letter
# shorter, so "shop" is not "shopee"; a longer candidate may be up to the brand's distance limit longer, so
# "shopeeee" (2 extra letters, distance 2) stays a lookalike as DESIGN.md R1 says. Claude đề xuất (chưa ai duyệt)
FUZZY_MAX_SHORTER = 1
# A long brand label (>= FUZZY_LONG_MIN_LEN letters) with 1-2 extra letters glued to its start or end
# ("shopeevn", "vnshopee", "lazadavn", "tiktokvn") is a lookalike whatever its first letter (edit distance <= 2).
# "shopeefood" (4 extra letters) is not caught by this rule; it is a brand word (yellow). Claude đề xuất (chưa ai duyệt)
GLUED_MAX_EXTRA = 2
# A fuzzy match at the largest allowed distance must also keep the brand's first character (after folding
# look-alike characters): unrelated words at the limit often differ there (wiki vs tiki, canada vs lazada).
# Closer matches are kept whatever the first character (hopee, azada). Claude đề xuất (chưa ai duyệt)
FUZZY_SAME_FIRST_CHAR_AT_LIMIT = True
# Brand word rule (research 4, R1): a brand label of 5+ letters (shopee, lazada, tiktok) counts anywhere
# in the host as a substring ("tiktokshopseller-vn.com", "vnttiktok.cc"); a shorter one (tiki, shp) only as a whole
# label or dash token, because "tiki" sits inside ordinary words. The research sets the split for tiki;
# the value 5 is Claude đề xuất (chưa ai duyệt).
BRAND_SUBSTRING_MIN_LEN = 5

# Characters that look alike in a hostname, folded before comparing ("t1ki" -> "tiki", "sh0pee" -> "shopee").
# Claude đề xuất (chưa ai duyệt)
_SKELETON_PAIRS = (("rn", "m"), ("vv", "w"))
_SKELETON_CHARS = str.maketrans({"0": "o", "1": "l", "i": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "9": "g"})

# Non-Latin letters that look like Latin ones (Cyrillic, Greek), used after decoding punycode for R2.
# A small hand-picked subset of the idea in Unicode UTS #39 (confusables), research 3.11. Claude đề xuất (chưa ai duyệt)
_CONFUSABLES = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ј": "j", "ѕ": "s",
    "һ": "h", "ԁ": "d", "ӏ": "l", "к": "k", "м": "m", "т": "t", "в": "b", "н": "h", "ո": "n", "ս": "u",
    "α": "a", "ο": "o", "ι": "i", "κ": "k", "ν": "v", "ρ": "p", "τ": "t", "υ": "u", "χ": "x", "ε": "e",
    "đ": "d", "ı": "i", "ł": "l", "ø": "o", "ß": "ss",
})

# Third-party URL shorteners (R4). The official ones (s.shopee.vn, shp.ee, s.lazada.vn, vt.tiktok.com) are
# official hosts and never reach this list. Claude đề xuất (chưa ai duyệt)
URL_SHORTENERS = frozenset({
    "bit.ly", "bitly.com", "tinyurl.com", "t.co", "goo.gl", "is.gd", "v.gd", "ow.ly", "buff.ly", "cutt.ly",
    "rb.gy", "shorturl.at", "tiny.cc", "rebrand.ly", "t.ly", "s.id", "bl.ink", "short.gy", "adf.ly", "shorte.st",
})

_DEFAULT_PORTS = {"http": "80", "https": "443"}

# R7: 32 days is Unit 42's definition of a newly registered domain (SOURCE_NEW_DOMAIN, research 4 Y1). Before
# 2026-11-29 the code used DESIGN.md's 30 days; using the definition as the threshold is Claude đề xuất (chưa ai duyệt).
NEW_DOMAIN_DAYS = 32
PRICE_TOO_LOW_RATIO = 0.5       # R8: DESIGN.md value, same as research Y4. Claude đề xuất (chưa ai duyệt)
TOO_CHEAP_ORIGIN_VI = TOO_CHEAP_ORIGIN_FMT.format(pct=round(PRICE_TOO_LOW_RATIO * 100))
NEW_SELLER_DAYS = 30            # R9: DESIGN.md value. Claude đề xuất (chưa ai duyệt)
NEW_SELLER_MAX_SOLD = 20        # R9: DESIGN.md value. Claude đề xuất (chưa ai duyệt)
# R8-R10 are not wired in this repo (see the module docstring); the numbers stay for reference only.

# Reserved TLDs (RFC 2606 / RFC 6761): no real site lives there (the test fixtures do); never looked up live.
_RESERVED_TLDS = reputation.RESERVED_TLDS

_DATA_DIR = Path(__file__).resolve().parent / "data"
_LEVEL_RANK = {"clear": 0, "yellow": 1, "red": 2}


# ---------- Public Suffix List ----------

@dataclass(frozen=True)
class _PslRules:
    normal: dict[str, bool]     # rule -> True when it comes from the PRIVATE section
    wildcard: dict[str, bool]   # "ck" for the rule "*.ck"
    exception: dict[str, bool]  # "www.ck" for the rule "!www.ck"


def _ace(rule: str) -> Optional[str]:
    """PSL rule in punycode form, like the hosts url_parse returns ("公司.cn" -> "xn--55qx5d.cn")."""
    labels = []
    for label in rule.split("."):
        if label.isascii():
            labels.append(label)
            continue
        try:
            labels.append(label.encode("idna").decode("ascii"))
        except UnicodeError:
            try:
                labels.append("xn--" + label.encode("punycode").decode("ascii"))
            except UnicodeError:
                return None
    return ".".join(labels)


@lru_cache(maxsize=None)
def _psl() -> _PslRules:
    normal: dict[str, bool] = {}
    wildcard: dict[str, bool] = {}
    exception: dict[str, bool] = {}
    private = False
    with open(_DATA_DIR / "public_suffix_snapshot.dat", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line:
                continue
            if line.startswith("//"):
                if "===BEGIN PRIVATE DOMAINS===" in line:
                    private = True
                elif "===END PRIVATE DOMAINS===" in line:
                    private = False
                continue
            rule = _ace(line.split()[0].lower())
            if not rule:
                continue
            if rule.startswith("!"):
                exception[rule[1:]] = private
            elif rule.startswith("*."):
                wildcard[rule[2:]] = private
            else:
                normal[rule] = private
    return _PslRules(normal, wildcard, exception)


def public_suffix(host: str, private: bool = True) -> str:
    """Public suffix of a hostname by the PSL: "abc.com.vn" -> "com.vn", "x.blogspot.com" -> "blogspot.com".

    `private=False` uses the ICANN section only ("x.blogspot.com" -> "com"). An unknown TLD such as .example
    follows the PSL default rule "*" (the last label).
    """
    labels = [x for x in host.lower().split(".") if x]
    if not labels:
        return ""
    rules = _psl()
    best = 1  # default rule "*"
    for i in range(len(labels)):
        candidate = ".".join(labels[i:])
        count = len(labels) - i
        flag = rules.exception.get(candidate)
        if flag is not None and (private or not flag):
            # An exception rule wins over every other rule; the suffix is the rule minus its leftmost label.
            return ".".join(labels[i + 1:])
        flag = rules.normal.get(candidate)
        if flag is not None and (private or not flag):
            best = max(best, count)
        if i + 1 < len(labels):
            flag = rules.wildcard.get(".".join(labels[i + 1:]))
            if flag is not None and (private or not flag):
                best = max(best, count)
    return ".".join(labels[-best:])


def split_host(host: str, private: bool = True) -> tuple[list[str], str, str]:
    """(subdomain labels, registrable label, public suffix) by the PSL.

    "s.shopee.vn" -> (["s"], "shopee", "vn"); "abc.com.vn" -> ([], "abc", "com.vn");
    "shop.blogspot.com" -> ([], "shop", "blogspot.com"); "localhost" -> ([], "localhost", "").
    A host that is itself a private suffix ("blogspot.com") is split by the ICANN section instead.
    An IP address is returned whole as the label.
    """
    if is_ip_host(host):
        return [], host, ""
    labels = [x for x in host.lower().split(".") if x]
    if not labels:
        return [], "", ""
    if len(labels) == 1:
        return [], labels[0], ""
    suffix = public_suffix(host, private)
    n = len(suffix.split(".")) if suffix else 0
    if n >= len(labels):
        if private:
            return split_host(host, private=False)
        return [], "", suffix
    return labels[:-n - 1], labels[-n - 1], suffix


def registrable_domain(host: str, private: bool = True) -> str:
    """"www.dienmayxanh.com" -> "dienmayxanh.com", "a.b.com.vn" -> "b.com.vn"; an IP or single label is
    returned unchanged. `private=False` gives the domain a registry knows ("shop.blogspot.com" -> "blogspot.com")."""
    if is_ip_host(host):
        return host
    _, label, suffix = split_host(host, private)
    if not label:
        return host
    return f"{label}.{suffix}" if suffix else label


# ---------- official hosts and brand labels ----------

@lru_cache(maxsize=None)
def load_official_domains() -> dict:
    """linkcheck/data/official_domains.json: brands, Vietnamese hosts (incl. short links), the brands' foreign hosts."""
    with open(_DATA_DIR / "official_domains.json", encoding="utf-8") as f:
        return json.load(f)


def _brand_labels(vietnam: list[dict]) -> tuple[dict[str, str], dict[str, str]]:
    """(registrable label -> registrable domain shown in messages, registrable label -> brand key).

    An entry with "brand_label": false is an official host whose label is not used for lookalike matching: shope.ee
    (Shopee affiliate links) is one letter off "shopee", and as a label of its own it would make "shop.vn" red.
    """
    to_host: dict[str, str] = {}
    to_brand: dict[str, str] = {}
    for entry in vietnam:
        if entry.get("brand_label") is False:
            continue
        _, label, _ = split_host(entry["host"].lower())
        if label and label not in to_host:
            to_host[label] = registrable_domain(entry["host"].lower())
            to_brand[label] = entry["brand"]
    return to_host, to_brand


def official_tables(data: dict) -> dict[str, Any]:
    """Every table the URL rules read, built from one official_domains.json-shaped dict, keyed by the module-level
    name it is stored under. The rules read these names at call time, so a test that sets all of them together
    (tests/fixture_world.py adds the test-only market "Chợ Mẫu") changes what the rules see; setting only one would
    leave the others stale."""
    vietnam = list(data["vietnam"])
    official_hosts = tuple(e["host"].lower() for e in vietnam)
    foreign = {e["host"].lower(): e for e in data["foreign"]}
    labels, label_brand = _brand_labels(vietnam)
    return {
        "BRANDS": dict(data["brands"]),
        # Vietnamese marketplace hosts and their short-link hosts. A host is official when it equals one of these
        # or is a subdomain of one (www.lazada.vn, www.tiktok.com); "fakeshopee.vn" and "shopee.vn.abc.xyz" are not.
        "OFFICIAL_HOSTS": official_hosts,
        # The same brands' sites in other countries: an info signal, never red.
        "FOREIGN_OFFICIAL": foreign,
        # Every host owned by a brand: used for the "official host as a prefix" trick (shopee.sg.abc.xyz too).
        "BRAND_HOSTS": official_hosts + tuple(foreign),
        # Brand label -> the official domain shown in messages: shopee -> shopee.vn, shp -> shp.ee, tiktok -> tiktok.com.
        "BRAND_LABELS": labels,
        "_LABEL_BRAND": label_brand,
        # Labels of brands that exist only under a reserved TLD (entries of kind "simulated"). The shipped list has
        # none; the test-only market "Chợ Mẫu" (chomau.example) is one. A real domain cannot imitate such a brand, so
        # fuzzy, glued and brand-word matches against it apply to reserved hosts only, and "chogao.vn" is never told
        # it imitates chomau.example (review round 2, F7). Claude đề xuất (chưa ai duyệt)
        "SIMULATED_LABELS": frozenset(split_host(e["host"].lower())[1] for e in vietnam
                                      if e.get("kind") == "simulated"),
    }


_TABLES = official_tables(load_official_domains())
BRANDS: dict[str, dict] = _TABLES["BRANDS"]
OFFICIAL_HOSTS: tuple[str, ...] = _TABLES["OFFICIAL_HOSTS"]
FOREIGN_OFFICIAL: dict[str, dict] = _TABLES["FOREIGN_OFFICIAL"]
BRAND_HOSTS: tuple[str, ...] = _TABLES["BRAND_HOSTS"]
BRAND_LABELS: dict[str, str] = _TABLES["BRAND_LABELS"]
_LABEL_BRAND: dict[str, str] = _TABLES["_LABEL_BRAND"]
SIMULATED_LABELS: frozenset[str] = _TABLES["SIMULATED_LABELS"]


# ---------- data loaders ----------
# The shipped blocklist and offline age table are empty on purpose (Khuy, 2026-11-29: the product must not run on
# simulated data; each file's "_note" says why). Tests inject simulated tables for the reserved .example hosts by
# replacing these loaders (tests/fixture_world.py). In the product, a domain's age comes from RDAP only, with
# ENABLE_LIVE_REPUTATION=1.

@lru_cache(maxsize=None)
def _domain_age_file() -> dict:
    with open(_DATA_DIR / "domain_ages.json", encoding="utf-8") as f:
        return json.load(f)


@lru_cache(maxsize=None)
def load_blocklist() -> dict[str, dict]:
    """host -> record from linkcheck/data/blocklist.json (empty in the product)."""
    with open(_DATA_DIR / "blocklist.json", encoding="utf-8") as f:
        data = json.load(f)
    return {entry["host"].lower(): entry for entry in data.get("hosts", [])}


def load_domain_ages() -> dict[str, int]:
    """host -> age in days from linkcheck/data/domain_ages.json (empty in the product)."""
    return {host.lower(): int(rec["age_days"]) for host, rec in _domain_age_file().get("hosts", {}).items()}


def offline_age_origin() -> str:
    """Where an age from the offline table comes from, as shown in a signal's evidence (the file's "origin_vi")."""
    return str(_domain_age_file().get("origin_vi") or "bảng tuổi tên miền offline")


# ---------- small helpers ----------

def edit_distance(a: str, b: str) -> int:
    """Levenshtein distance (insert, delete, substitute each cost 1)."""
    if a == b:
        return 0
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (ca != cb)))
        previous = current
    return previous[-1]


def _matches(host: str, domains) -> Optional[str]:
    return next((d for d in domains if host == d or host.endswith("." + d)), None)


def is_official_host(host: Optional[str]) -> bool:
    """A Vietnamese marketplace host from official_domains.json, or a subdomain of one."""
    return bool(host) and _matches(host, OFFICIAL_HOSTS) is not None


def foreign_official(host: Optional[str]) -> Optional[dict]:
    """The official_domains.json entry when host is a brand's site in another country (www.shopee.sg), else None."""
    if not host:
        return None
    hit = _matches(host, FOREIGN_OFFICIAL)
    return FOREIGN_OFFICIAL[hit] if hit else None


def live_reputation_enabled() -> bool:
    """Env ENABLE_LIVE_REPUTATION=1 turns on the RDAP and Safe Browsing lookups in `check` (read at call time)."""
    return os.environ.get(LIVE_ENV, "").strip() == "1"


def _brand_name(label: str) -> str:
    brand = _LABEL_BRAND.get(label, label)
    return BRANDS.get(brand, {}).get("name", label)


def _skeleton(text: str) -> str:
    for src, dst in _SKELETON_PAIRS:
        text = text.replace(src, dst)
    return text.translate(_SKELETON_CHARS)


def _fold_unicode(text: str) -> str:
    """Decoded IDN text -> plain lowercase Latin where possible ("shopée" -> "shopee", Cyrillic "о" -> "o")."""
    text = text.lower().translate(_CONFUSABLES)
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def _max_distance(brand: str) -> int:
    if len(brand) >= FUZZY_LONG_MIN_LEN:
        return FUZZY_MAX_DISTANCE_LONG
    if len(brand) >= FUZZY_MID_MIN_LEN:
        return FUZZY_MAX_DISTANCE_MID
    return 0


def _brands_for(reserved: bool) -> list[str]:
    """Brand labels a host may imitate: the simulated market's only when the host is under a reserved TLD."""
    return [b for b in BRAND_LABELS if reserved or b not in SIMULATED_LABELS]


def _tail_replaced(candidate: str, brand: str) -> bool:
    """The candidate keeps the start of the brand and replaces all the rest with other letters ("shop24", "shopvn",
    "shopnu" against "shopee"): an ordinary word followed by another word, not a misspelling of the brand. When a
    letter of the brand's tail survives ("shoppe", "shoppeee", "tikki"), it is still read as a misspelling.
    Compared after folding look-alike characters. Review round 2, F7. Claude đề xuất (chưa ai duyệt)"""
    sc, sb = _skeleton(candidate), _skeleton(brand)
    p = 0
    while p < min(len(sc), len(sb)) and sc[p] == sb[p]:
        p += 1
    rest_b, rest_c = sb[p:], sc[p:]
    # A one-letter tail ("tiko", "tika" against "tiki") is a misspelling, not a second word.
    return p > 0 and len(rest_b) >= 2 and bool(rest_c) and not set(rest_b) & set(rest_c)


def _label_lookalike(candidate: str, reserved: bool = True) -> Optional[tuple[str, str]]:
    """(brand label, how) when `candidate` imitates a brand label, else None. how == "same" is the brand itself.
    `reserved` False (a host outside .example and the other reserved TLDs) leaves a test-only brand out
    (SIMULATED_LABELS)."""
    if not candidate:
        return None
    for brand in _brands_for(reserved):
        if candidate == brand:
            return brand, "same"
        if _skeleton(candidate) == _skeleton(brand):
            return brand, "chars"
        limit = _max_distance(brand)
        if not limit:
            continue
        if len(brand) >= FUZZY_LONG_MIN_LEN and 0 < len(candidate) - len(brand) <= GLUED_MAX_EXTRA:
            sk_cand, sk_brand = _skeleton(candidate), _skeleton(brand)
            if sk_cand.startswith(sk_brand) or sk_cand.endswith(sk_brand):
                return brand, "glued"
        gap = len(candidate) - len(brand)
        if gap < -FUZZY_MAX_SHORTER or gap > limit:
            continue
        d = min(edit_distance(candidate, brand), edit_distance(_skeleton(candidate), _skeleton(brand)))
        if d > limit:
            continue
        if (FUZZY_SAME_FIRST_CHAR_AT_LIMIT and d == limit
                and _skeleton(candidate)[:1] != _skeleton(brand)[:1]):
            continue
        if d == limit and _tail_replaced(candidate, brand):
            continue
        return brand, f"dist:{d}"
    return None


def _vnd(n: int) -> str:
    """1200000 -> "1.200.000đ" (same format as finance_rules.format_vnd)."""
    sign = "-" if n < 0 else ""
    return f"{sign}{abs(int(n)):,}".replace(",", ".") + "đ"


def _signal(code: str, level: str, message_vi: str, evidence: str, source: str = SOURCE_TEAM) -> ScamSignal:
    return ScamSignal(code=code, level=level, message_vi=message_vi, evidence=evidence, source=source)


def _level(signals: list[ScamSignal]) -> str:
    if any(s.level == "red" for s in signals):
        return "red"
    if any(s.level == "yellow" for s in signals):
        return "yellow"
    return "clear"


def _parent_domains(host: str) -> list[str]:
    """"a.b.example" -> ["a.b.example", "b.example", "example"], used for blocklist and age lookups."""
    labels = host.split(".")
    return [".".join(labels[i:]) for i in range(len(labels))]


def _is_reserved(host: str) -> bool:
    labels = [x for x in host.split(".") if x]
    return len(labels) < 2 or labels[-1] in _RESERVED_TLDS


def _userinfo(url: Optional[str]) -> Optional[str]:
    """Text before "@" in the link's authority ("shopee.vn" in "https://shopee.vn@evil.xyz/"), else None."""
    if not url:
        return None
    try:
        netloc = urlsplit(url).netloc.lower()
    except ValueError:
        return None
    if "@" not in netloc:
        return None
    return netloc.rsplit("@", 1)[0]


# ---------- R1 lookalike and brand word ----------

def _lookalike(host: str) -> Optional[tuple[str, ...]]:
    """(official host imitated, Vietnamese evidence) when `host` disguises itself as an official host, else None.
    A third item, the rule's `how` ("glued" or "dist:<n>"), marks a label that is only a few letters off a brand
    (review round 3, H10): the caller words it as "gần giống", not "nhái".

    Disguises: a brand's host used as a prefix or subdomain of another domain (shopee.vn.abc.xyz,
    shopee.vn-khuyenmai.com, which reads as "shopee.vn..." on screen), a brand label as a subdomain of another
    domain (shopee.abc.xyz), or a registrable label (or one of its dash tokens, or the label with dashes removed)
    that is a brand label written with look-alike characters or a few letters off. A brand label used intact as
    the registrable label ("shopee.com.vn", "shopee-sale.vn", "shopee-sale.blogspot.com") is not a disguise by
    itself: see `_brand_word`. Punycode labels are left to R2.
    """
    if is_official_host(host) or foreign_official(host) or is_ip_host(host):
        return None
    reserved = _is_reserved(host)
    brands = _brands_for(reserved)
    wrapped = f".{host}."
    for official in BRAND_HOSTS:
        if f".{official}." in wrapped or f".{official}-" in wrapped:
            real = registrable_domain(host)
            return official, f"{official} chỉ là phần đầu, tên miền thật là {real}"
    subdomains, label, _ = split_host(host)
    # A brand label put in front of someone else's domain as a subdomain ("shopee.abc.xyz", "tiki-sale.abc.xyz"):
    # the same trick as an official host used as a subdomain. Exact label or dash token only, no fuzzy match.
    # DESIGN.md addition A2; the research note would count it as a brand word only (yellow).
    # Claude đề xuất (chưa ai duyệt)
    for sub in subdomains:
        for token in [sub, *(t for t in sub.split("-") if t)]:
            if token in brands:
                real = registrable_domain(host)
                return BRAND_LABELS[token], f"{token} chỉ là phần đầu, tên miền thật là {real}"
    if not label or label.startswith("xn--"):
        return None
    tokens = [t for t in label.split("-") if t]
    intact = any(t in brands for t in tokens)
    candidates: list[tuple[str, str]] = [(label, "label")]
    joined = "".join(tokens)
    if joined != label and not intact:
        # "sho-pee" -> "shopee". Skipped when a token is already an intact brand, so "shopee-vn" is a brand word
        # (yellow), not the glued lookalike "shopeevn".
        candidates.append((joined, "joined"))
    if len(tokens) > 1:
        candidates.extend((t, "token") for t in tokens)
    for candidate, kind in candidates:
        hit = _label_lookalike(candidate, reserved)
        if hit is None:
            continue
        brand, how = hit
        if how == "same" and kind != "joined":
            continue  # intact brand word: _brand_word decides
        official = BRAND_LABELS[brand]
        if kind == "joined" and how == "same":
            evidence = f"{label} tách tên {brand} bằng dấu gạch"
        elif kind == "token":
            evidence = f"{label} ghép tên gần giống {brand} với chữ khác"
        elif how == "chars":
            evidence = f"{label} thay ký tự trông giống để giả {brand}"
        elif how == "glued":
            evidence = f"{label} ghép tên {brand} với vài chữ thêm"
        else:
            evidence = f"{label} khác {brand} {how.split(':')[1]} ký tự"
        if how == "glued" or how.startswith("dist:"):
            # Only "a few letters off" is known here, not that someone set out to imitate the brand: the message says
            # "gần giống" (review round 3, H10). Still red until Khuy picks the edit distance (DESIGN pending).
            return official, evidence, how
        return official, evidence
    # A brand written with look-alike characters inside a longer label ("sh0peemall", "tikt0kshop", "1azadamall"):
    # the same disguise as "sh0pee.vn", plus a word. The plain brand word (no look-alike character) stays yellow
    # (_brand_word). Review round 2, F6. Claude đề xuất (chưa ai duyệt)
    for part in dict.fromkeys(p for p in [*subdomains, label, joined] if p):
        brand = _brand_in_skeleton(part, brands)
        if brand is not None:
            return BRAND_LABELS[brand], f"{label} thay ký tự trông giống để giả {brand}"
    return None


def _near_miss_vi(host: str, official: str, how: str) -> str:
    """R1 message for a label only a few letters off a brand label ("tivi.vn", "tiktokv.com"). Some such hosts may be
    unrelated real sites (their existence was not checked), so it says what the rule knows and what to do, without
    claiming an imitation (review round 3, H10). Before: "Tên miền tivi.vn nhái tiki.vn, đây không phải trang chính
    thức"."""
    name = _brand_name(next((label for label, home in BRAND_LABELS.items() if home == official), official))
    diff = f"khác {how.split(':', 1)[1]} chữ" if how.startswith("dist:") else "thêm chữ"
    return (f"Tên miền {host} gần giống {official} ({diff}) nhưng không phải tên miền chính thức của {name} mà bot "
            f"biết, có thể là trang giả. Nếu bạn định vào {name}, hãy tự gõ {official}.")


def _brand_in_skeleton(part: str, brands: list[str]) -> Optional[str]:
    """A brand label of BRAND_SUBSTRING_MIN_LEN+ letters that `part` contains only after folding look-alike
    characters ("sh0peemall" -> "shopeemall"), else None."""
    folded = _skeleton(part)
    for brand in brands:
        if len(brand) >= BRAND_SUBSTRING_MIN_LEN and brand not in part and _skeleton(brand) in folded:
            return brand
    return None


def _brand_word(host: str) -> Optional[str]:
    """Brand label used intact in `host` outside its public suffix, else None (research 4, R1).

    A label of BRAND_SUBSTRING_MIN_LEN+ letters counts as a substring of any label ("tiktokshopseller-vn.com");
    a shorter one (tiki, shp) only as a whole label or dash token. Official and foreign official hosts are the
    caller's job to exclude. The simulated market's brand counts only under a reserved TLD (SIMULATED_LABELS).
    """
    if is_ip_host(host):
        return None
    subdomains, label, _ = split_host(host)
    parts = [p for p in [*subdomains, label] if p]
    tokens = {t for p in parts for t in p.split("-") if t}
    for brand in _brands_for(_is_reserved(host)):
        if len(brand) >= BRAND_SUBSTRING_MIN_LEN:
            if any(brand in p for p in parts):
                return brand
        elif brand in tokens:
            return brand
    return None


def _official_in_userinfo(userinfo: Optional[str], host: str) -> Optional[tuple[str, str]]:
    """"https://shopee.vn@evil.xyz/..." opens evil.xyz; the official name before "@" is only a disguise.

    Same trick as an official host used as a subdomain (R1), written before "@" instead.
    Claude đề xuất (chưa ai duyệt)
    """
    if userinfo is None or is_official_host(host) or foreign_official(host):
        return None
    for official in BRAND_HOSTS:
        if official in userinfo:
            return official, f"{official}@ chỉ là phần che mắt, trang mở ra là {host}"
    return None


# ---------- R2 punycode ----------

def _punycode_signal(host: str) -> Optional[ScamSignal]:
    labels = host.split(".")
    if not any(label.startswith("xn--") for label in labels):
        return None
    decoded = []
    for label in labels:
        if not label.startswith("xn--"):
            decoded.append(label)
            continue
        try:
            decoded.append(label.encode("ascii").decode("idna"))
        except UnicodeError:
            return _signal(
                R2_PUNYCODE_HOST, "yellow",
                f"Tên miền {host} dùng ký tự quốc tế không đọc được, hãy xem kỹ trước khi mua.",
                f"không giải mã được {label}",
            )
    shown = ".".join(decoded)
    folded = _fold_unicode(shown)
    imitated = _matches(folded, BRAND_HOSTS)
    if imitated is None:
        hit = _lookalike(folded)
        if hit is not None:
            imitated = hit[0]
    if imitated is None:
        # The brand appears only after folding look-alike letters ("shоpee" with a Cyrillic "о"): a homoglyph.
        brand = _brand_word(folded)
        if brand is not None and _brand_word(shown.lower()) is None:
            imitated = BRAND_LABELS[brand]
    if imitated:
        return _signal(
            R2_PUNYCODE_HOST, "red",
            f"Tên miền {host} dùng ký tự lạ để giả {imitated}, đây không phải trang chính thức.",
            f"{host} hiển thị thành {shown}",
            SOURCE_LOOKALIKE,
        )
    return _signal(
        R2_PUNYCODE_HOST, "yellow",
        f"Tên miền {host} dùng ký tự quốc tế (punycode), hãy xem kỹ tên shop trước khi mua.",
        f"{host} hiển thị thành {shown}",
    )


# ---------- live reputation (optional) ----------

@dataclass(frozen=True)
class LiveReputation:
    """What `linkcheck.reputation` said about one link. `rdap` is None when RDAP was not asked (see `rdap_skip_vi`)."""
    rdap: Optional[reputation.RdapResult] = None
    rdap_skip_vi: str = ""
    safe_browsing: Optional[reputation.SafeBrowsingResult] = None


def _live_reputation(url: Optional[str], host: str, client: Optional[httpx.Client]) -> Optional[LiveReputation]:
    """RDAP and Safe Browsing for a link outside the official lists, or None when nothing is worth asking."""
    if _is_reserved(host) or is_official_host(host) or foreign_official(host):
        return None
    rdap: Optional[reputation.RdapResult] = None
    skip = ""
    if not is_ip_host(host):
        icann = registrable_domain(host, private=False)
        if registrable_domain(host) != icann:
            # shop.blogspot.com: the registry only knows blogspot.com, whose age says nothing about this page.
            skip = (f"trang nằm trên dịch vụ {public_suffix(host)}, tuổi của tên miền {icann} "
                    "không cho biết trang này mở từ bao giờ")
        else:
            rdap = reputation.rdap_lookup(icann, client=client)
    sb = reputation.safe_browsing_check(url or f"https://{host}/", client=client)
    return LiveReputation(rdap=rdap, rdap_skip_vi=skip, safe_browsing=sb)


def _domain_age(host: str, live: Optional[LiveReputation]) -> tuple[Optional[int], str]:
    """(age in days, where it comes from). RDAP when live mode found a date, else the offline table (empty in the
    product, so offline the age is not checked)."""
    if live is not None and live.rdap is not None and live.rdap.status == "ok" and live.rdap.age_days is not None:
        return live.rdap.age_days, f"theo RDAP, đăng ký ngày {live.rdap.registered_on}"
    ages = load_domain_ages()
    aged = next((d for d in _parent_domains(host) if d in ages), None)
    if aged is None:
        return None, ""  # no record (every domain offline in the product): skip, never guess
    return ages[aged], offline_age_origin()


def _live_signals(host: str, live: LiveReputation, age: Optional[int]) -> list[ScamSignal]:
    """Signals from RDAP and Safe Browsing other than R7_NEW_DOMAIN (built with the other URL rules)."""
    signals: list[ScamSignal] = []
    rdap = live.rdap
    if rdap is None and live.rdap_skip_vi:
        signals.append(_signal(
            R7_AGE_NOT_CHECKED, "info",
            "Chưa kiểm được tuổi của trang này.",
            live.rdap_skip_vi,
        ))
    elif rdap is not None:
        if rdap.status == "ok" and rdap.age_days is not None:
            if age is not None and age >= NEW_DOMAIN_DAYS:
                signals.append(_signal(
                    R7_DOMAIN_AGE, "info",
                    f"Tên miền {rdap.domain} đã đăng ký từ ngày {rdap.registered_on}.",
                    f"theo RDAP ({rdap.server})" if rdap.server else "theo RDAP",
                ))
        elif rdap.status == "not_found":
            # research Y2: yellow, not red, is Claude đề xuất (chưa ai duyệt). Two NCSC-listed scam domains gave
            # RDAP 404 on 2026-11-29 (research 3.7).
            signals.append(_signal(
                R12_DOMAIN_NOT_REGISTERED, "yellow",
                f"Tên miền {rdap.domain} không tồn tại hoặc đã bị thu hồi. Đừng nhập thông tin hay chuyển tiền.",
                f"{rdap.reason} ({rdap.server})" if rdap.server else rdap.reason,
            ))
        else:
            tld = rdap.domain.rsplit(".", 1)[-1]
            signals.append(_signal(
                R7_AGE_NOT_CHECKED, "info",
                f"Chưa kiểm được tuổi tên miền {rdap.domain}.",
                rdap.reason or "không rõ lý do",
                SOURCE_VN_NO_RDAP if tld == "vn" and rdap.status == "no_rdap" else SOURCE_TEAM,
            ))

    sb = live.safe_browsing
    if sb is not None:
        if sb.status == "match":
            types = set(sb.threat_types)
            more = []
            if "SOCIAL_ENGINEERING" in types:
                more.append(f"về lừa đảo qua mạng: {reputation.ANTIPHISHING_URL}")
            if "MALWARE" in types:
                more.append(f"về mã độc: {reputation.MALWARE_HELP_URL}")
            what = "lừa đảo" if "SOCIAL_ENGINEERING" in types else "có mã độc"
            signals.append(_signal(
                R11_SAFE_BROWSING, "red",
                f"Trang này bị nghi là {what}. Kết quả của Google có thể chưa chính xác. ({sb.attribution})",
                "Google Safe Browsing: " + ", ".join(sb.threat_types)
                + (". Xem thêm " + "; ".join(more) if more else ""),
                sb.advisory_url,
            ))
        elif sb.status == "no_match":
            signals.append(_signal(
                R11_SAFE_BROWSING_NO_MATCH, "info",
                "Danh sách Google Safe Browsing chưa có cảnh báo cho link này. Đây không phải bảo đảm.",
                f"tra lúc {_clock_text(sb.checked_at)}",
            ))
        else:
            signals.append(_signal(
                R11_SAFE_BROWSING_NOT_CHECKED, "info",
                "Chưa tra được danh sách trang nguy hiểm của Google Safe Browsing.",
                sb.reason or "không rõ lý do",
            ))
    return signals


def _clock_text(epoch: float) -> str:
    try:
        return datetime.fromtimestamp(epoch).strftime("%H:%M")
    except (OverflowError, OSError, ValueError):
        return "không rõ giờ"


# ---------- URL rules ----------

def _url_signals(url: Optional[str], host: str, live: Optional[LiveReputation] = None) -> list[ScamSignal]:
    signals: list[ScamSignal] = []
    try:
        scheme = urlsplit(url or "").scheme.lower()
    except ValueError:
        scheme = ""

    official = is_official_host(host)
    foreign = foreign_official(host)
    blocklist = load_blocklist()
    blocked = next((d for d in _parent_domains(host) if d in blocklist), None)
    age, age_origin = _domain_age(host, live)
    young = age is not None and age < NEW_DOMAIN_DAYS
    userinfo = _userinfo(url)
    at_official = _official_in_userinfo(userinfo, host)

    # R1: lookalike of an official host -> red; brand word alone -> yellow, red with a disguise signal;
    # a brand's site in another country -> info. Yellow for a brand word alone follows the research note (4, R1:
    # "chạy R1 ở mức vàng" until Khuy confirms each brand's domain list). Which signals lift it to red (blocklist,
    # new domain, "@") is Claude đề xuất (chưa ai duyệt).
    r1_red = False
    look = _lookalike(host) or at_official
    brand = None if (look or official or foreign) else _brand_word(host)
    if look is not None:
        imitated, evidence = look[0], look[1]
        r1_red = True
        signals.append(_signal(
            R1_LOOKALIKE_DOMAIN, "red",
            _near_miss_vi(host, imitated, look[2]) if len(look) > 2 else
            f"Tên miền {host} nhái {imitated}, đây không phải trang chính thức.",
            evidence, SOURCE_LOOKALIKE,
        ))
    elif brand is not None:
        home = BRAND_LABELS[brand]
        name = _brand_name(brand)
        evidence = f"dùng chữ {brand} nhưng tên miền là {registrable_domain(host)}, không phải {home}"
        extra = []
        if blocked is not None:
            extra.append("có trong danh sách bị báo lừa đảo")
        if young:
            extra.append(f"mới đăng ký {age} ngày")
        if userinfo is not None:
            extra.append("link có dấu @ để che tên miền thật")
        if extra:
            r1_red = True
            signals.append(_signal(
                R1_LOOKALIKE_DOMAIN, "red",
                f"Tên miền {host} nhái {home}, đây không phải trang chính thức.",
                f"{evidence}; lại {', '.join(extra)}", SOURCE_MOMO_SCAM_GUIDE,
            ))
        else:
            signals.append(_signal(
                R1_BRAND_IN_DOMAIN, "yellow",
                f"Tên miền {host} có chữ {brand} nhưng không phải tên miền của {name} mà bot biết, có thể là trang giả. "
                f"Hãy tự gõ {home} thay vì bấm link.",
                evidence, SOURCE_MOMO_SCAM_GUIDE,
            ))
    elif foreign is not None:
        name = BRANDS.get(foreign["brand"], {}).get("name", foreign["brand"])
        country = foreign.get("country_vi", "nước khác")
        signals.append(_signal(
            R1_FOREIGN_OFFICIAL, "info",
            f"{foreign['host']} là trang {name} ở {country}, không phải {name} Việt Nam. "
            "Giá, phí ship và đổi trả có thể khác; bot chưa kiểm người bán trên trang này.",
            f"{foreign['host']} có trong danh sách tên miền {name} ở nước khác của nhóm",
        ))

    # R2 punycode host -> red if it decodes to a lookalike, else yellow
    puny = _punycode_signal(host)
    if puny is not None:
        signals.append(puny)

    # R3 raw IP host, non-standard port, or "@" before the host -> yellow (research Y6, which has no outside source
    # for it either). Claude đề xuất (chưa ai duyệt)
    if is_ip_host(host):
        signals.append(_signal(
            R3_IP_HOST, "yellow",
            "Link dùng địa chỉ IP thay cho tên miền, shop thật hiếm khi làm vậy.",
            host,
        ))
    port = explicit_port(url)
    if port is not None and port != _DEFAULT_PORTS.get(scheme):
        signals.append(_signal(
            R3_NONSTANDARD_PORT, "yellow",
            f"Link dùng cổng lạ {port}, shop thật hiếm khi làm vậy.",
            f"{host}:{port}",
        ))
    if userinfo is not None and at_official is None:
        signals.append(_signal(
            R3_USERINFO, "yellow",
            f"Link có dấu @ trước tên miền, trang mở ra thật ra là {host}.",
            f"phần \"{userinfo}@\" bị trình duyệt bỏ qua",
        ))

    # R4 third-party shortener -> yellow (research Y5)
    if any(host == s or host.endswith("." + s) for s in URL_SHORTENERS):
        signals.append(_signal(
            R4_URL_SHORTENER, "yellow",
            f"Đây là link rút gọn {host}, chưa thấy trang đích nên chưa kiểm tra được.",
            host, SOURCE_MOMO_SCAM_GUIDE,
        ))

    # R5 plain http -> yellow
    if scheme == "http":
        signals.append(_signal(
            R5_PLAIN_HTTP, "yellow",
            "Link dùng http không mã hóa, đừng nhập mật khẩu hay thông tin thẻ qua link này.",
            f"http://{host}",
        ))

    # R6 blocklist -> red
    if blocked is not None:
        entry = blocklist[blocked]
        reason = entry.get("reason_vi", "").strip()
        origin = entry.get("source", "").strip()
        evidence = " ".join(x for x in (reason, f"Nguồn: {origin}." if origin else "") if x) or blocked
        signals.append(_signal(
            R6_BLOCKLISTED_HOST, "red",
            f"Tên miền {host} có trong danh sách bị báo lừa đảo.",
            evidence,
        ))

    # R7 young domain -> yellow, red with R1 red. No age record: skip, never guess.
    if young:
        evidence = f"tuổi tên miền {age} ngày, dưới ngưỡng {NEW_DOMAIN_DAYS} ngày ({age_origin})"
        if r1_red:
            signals.append(_signal(
                R7_NEW_DOMAIN, "red",
                f"Tên miền {host} mới đăng ký {age} ngày và lại nhái tên miền chính thức.",
                evidence, SOURCE_NEW_DOMAIN,
            ))
        else:
            signals.append(_signal(
                R7_NEW_DOMAIN, "yellow",
                f"Tên miền {host} mới đăng ký {age} ngày, shop lừa đảo hay dùng tên miền mới.",
                evidence, SOURCE_NEW_DOMAIN,
            ))

    if live is not None:
        signals.extend(_live_signals(host, live, age))
    return signals


# ---------- public API ----------

def check(parsed: ParsedInput, *, live: Optional[bool] = None, client: Optional[httpx.Client] = None) -> ScamReport:
    """URL-level scam check of what the user sent.

    `live=None` reads env ENABLE_LIVE_REPUTATION at call time; `client` is passed to linkcheck.reputation (tests give an
    httpx.Client on a MockTransport). Offline (the default) the result depends only on the link and linkcheck/data.
    """
    if parsed.kind == InputKind.NAME:
        if not parsed.product_name:
            return ScamReport(level="unknown")
        return ScamReport(level="clear")
    if not parsed.host:
        return ScamReport(level="unknown")
    use_live = live_reputation_enabled() if live is None else live
    rep = _live_reputation(parsed.url, parsed.host, client) if use_live else None
    signals = _url_signals(parsed.url, parsed.host, rep)
    return ScamReport(level=_level(signals), signals=signals)


def not_checked(report: ScamReport) -> list[ScamSignal]:
    """The info signals of a report that say a check could not be done (live mode only)."""
    return [s for s in report.signals if s.code in NOT_CHECKED_CODES]


def merge(report: ScamReport, extra: list[ScamSignal]) -> ScamReport:
    """Add signals (skipping exact repeats) and recompute the level. Never lowers an existing red/yellow."""
    signals = list(report.signals)
    seen = {(s.code, s.evidence) for s in signals}
    for s in extra:
        key = (s.code, s.evidence)
        if key not in seen:
            seen.add(key)
            signals.append(s)
    computed = _level(signals)
    if report.level == "unknown":
        level = computed if computed != "clear" else "unknown"
    else:
        level = max(computed, report.level, key=lambda x: _LEVEL_RANK.get(x, 0))
    return ScamReport(level=level, signals=signals)
