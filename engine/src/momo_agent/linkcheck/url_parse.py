"""Read what the user sent: a product link or a product name. Offline only: no network call, no redirect follow.

`parse(text)` returns a `ParsedInput`:
- LINK when the text contains a URL, with or without a scheme ("shopee.vn/..." counts). The first URL wins.
  `url` keeps the token as typed (port and path kept); a scheme-less token gets "https://" in front so the
  plain-http rule (R5) only fires when the user really typed "http://".
- `host` is lowercased, without port, userinfo or trailing dot. A unicode host is converted to its punycode
  (ACE, "xn--...") form; a punycode host is kept as-is. `host` is None when no valid host can be read.
- NAME otherwise; `product_name` is the cleaned text, or None when nothing readable is left (empty, punctuation).

Product name and ids come from the URL slug only (see the `_parse_*` helpers for the exact shapes).
"""
from __future__ import annotations

import ipaddress
import re
import unicodedata
from typing import Optional
from urllib.parse import unquote, urlsplit

from .models import InputKind, ParsedInput

# Registrable domain -> platform. A host belongs to the platform when it equals the domain or is a
# subdomain of it (www.lazada.vn, s.shopee.vn, vt.tiktok.com). From DESIGN.md "Official hosts".
PLATFORM_DOMAINS: dict[str, str] = {
    "shopee.vn": "shopee",
    "shp.ee": "shopee",
    "lazada.vn": "lazada",
    "tiki.vn": "tiki",
    "tiktok.com": "tiktok",
}

# Two-label public suffixes seen in VN shopping links. Not a full public suffix list.
# Claude đề xuất (chưa ai duyệt)
MULTI_LABEL_SUFFIXES = frozenset({
    "com.vn", "net.vn", "org.vn", "edu.vn", "gov.vn", "info.vn", "biz.vn", "name.vn", "pro.vn", "health.vn",
    "co.uk", "org.uk", "com.sg", "com.my", "co.id", "co.th", "com.ph", "com.au", "co.jp", "com.cn",
    "com.tw", "com.br",
})

# A scheme-less token counts as a link only when its last label is one of these, so names such as
# "Nồi chiên 5.5L" or "Áo size L.XL/XXL" stay NAME. Claude đề xuất (chưa ai duyệt)
_SCHEMELESS_TLDS = frozenset({
    "vn", "com", "net", "org", "info", "biz", "xyz", "top", "shop", "store", "online", "site", "website",
    "io", "co", "me", "app", "dev", "ee", "ly", "gl", "gd", "at", "cc", "to", "tk", "ml", "ga", "cf", "gq",
    "asia", "club", "vip", "live", "link", "click", "example", "test", "ai", "us", "uk", "sg", "my", "id",
    "th", "ph", "tw", "cn", "jp", "kr", "de", "fr", "ru", "in", "br", "au", "ca", "eu", "pro", "tv", "fun",
    "icu", "cyou", "sbs", "cfd", "bond", "buzz", "today", "sale", "deals",
})

MAX_NAME_CHARS = 200  # Claude đề xuất (chưa ai duyệt): longer text is cut, it is not a product name anyway

_SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.\-]*://", re.IGNORECASE)
_WEB_SCHEME_ANYWHERE_RE = re.compile(r"https?://", re.IGNORECASE)
_BRACKETS_RE = re.compile(r"[()\[\]<>{}\"'“”‘’«»]")
_LEAD_PUNCT = "([{<\"'“‘«"
_TRAIL_PUNCT = ".,;:!?)]}>\"'”’»…"
_ASCII_LABEL_RE = re.compile(r"^[a-z0-9_](?:[a-z0-9_\-]{0,61}[a-z0-9_])?$")
_IPV4_LIKE_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")

# ---------- URL path shapes ----------
# Shopee: /<name-slug>-i.<shopId>.<itemId>, /product/<shopId>/<itemId>, /opaanlp/<shopId>/<itemId>
_SHOPEE_SLUG_RE = re.compile(r"^/(?P<slug>[^/]+)-i\.(?P<shop>\d+)\.(?P<item>\d+)/?$")
_SHOPEE_IDS_RE = re.compile(r"^/(?:product|opaanlp)/(?P<shop>\d+)/(?P<item>\d+)/?$")
# Lazada: /products/<slug>-i<itemId>(-s<skuId>)?.html (skuId has no field in ParsedInput, so it is dropped)
_LAZADA_RE = re.compile(r"^/products/(?:(?P<slug>[^/]+)-)?i(?P<item>\d+)(?:-s\d+)?\.html/?$")
_LAZADA_PLACEHOLDER_SLUGS = frozenset({"pdp"})  # "pdp-i123-s456.html" carries no product name
# Tiki: /<slug>-p<productId>.html
_TIKI_RE = re.compile(r"^/(?P<slug>[^/]+)-p(?P<item>\d+)\.html/?$")
# TikTok Shop product pages: /view/product/<id>, /shop/pdp/<slug>/<id> (best effort; videos have no product id)
_TIKTOK_VIEW_RE = re.compile(r"^/view/product/(?P<item>\d+)/?$")
_TIKTOK_PDP_RE = re.compile(r"^/shop/pdp/(?:(?P<slug>[^/]+)/)?(?P<item>\d+)/?$")
# Before 2026-11-29 this module also read the link shapes of the fictional test market ("chomau.example" and its
# shops); they now live in tests/fixture_world.py (Khuy: no simulated data in the product).


# ---------- public helpers (also used by domain_check) ----------

def platform_of(host: Optional[str]) -> Optional[str]:
    """Platform name for an official host or its subdomain, else None. `fakeshopee.vn` is not shopee."""
    if not host:
        return None
    for domain, platform in PLATFORM_DOMAINS.items():
        if host == domain or host.endswith("." + domain):
            return platform
    return None


def is_ip_host(host: Optional[str]) -> bool:
    if not host:
        return False
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def split_host(host: str) -> tuple[list[str], str, str]:
    """Split a hostname into (subdomain labels, registrable label, public suffix).

    "s.shopee.vn" -> (["s"], "shopee", "vn"); "abc.com.vn" -> ([], "abc", "com.vn");
    "localhost" -> ([], "localhost", ""). Uses the small MULTI_LABEL_SUFFIXES table, not a full PSL.
    """
    labels = [x for x in host.split(".") if x]
    if not labels:
        return [], "", ""
    if len(labels) == 1:
        return [], labels[0], ""
    if len(labels) >= 3 and ".".join(labels[-2:]) in MULTI_LABEL_SUFFIXES:
        return labels[:-3], labels[-3], ".".join(labels[-2:])
    return labels[:-2], labels[-2], labels[-1]


def registrable_domain(host: str) -> str:
    """"www.dienmayxanh.com" -> "dienmayxanh.com"; an IP or single label is returned unchanged."""
    if is_ip_host(host):
        return host
    _, label, suffix = split_host(host)
    return f"{label}.{suffix}" if suffix else label


def explicit_port(url: Optional[str]) -> Optional[str]:
    """The port text written in the URL ("8080"), or None when the URL has no explicit port.

    Read from the raw authority so an out-of-range port such as "99999" is still returned (as text).
    """
    if not url:
        return None
    try:
        netloc = urlsplit(url).netloc
    except ValueError:
        return None
    hostport = netloc.rsplit("@", 1)[-1]
    if hostport.startswith("["):
        end = hostport.find("]")
        rest = hostport[end + 1:] if end >= 0 else ""
        return rest[1:] if rest.startswith(":") and rest[1:] else None
    if ":" in hostport:
        port = hostport.rsplit(":", 1)[1]
        return port or None
    return None


# ---------- main entry point ----------

def parse(text: str) -> ParsedInput:
    """Classify the user's text as LINK or NAME and read what can be read offline."""
    raw = text if isinstance(text, str) else ""
    token = _find_url_token(raw)
    if token is None:
        return ParsedInput(raw=raw, kind=InputKind.NAME, product_name=_clean_name(raw))

    url = token if _SCHEME_RE.match(token) else "https://" + token
    host = _host_of(url)
    if host is None:
        return ParsedInput(raw=raw, kind=InputKind.LINK, url=url)

    platform = platform_of(host)
    try:
        path = urlsplit(url).path or "/"
    except ValueError:
        path = "/"
    name, item_id, shop_id = _read_path(platform, host, path)
    return ParsedInput(
        raw=raw,
        kind=InputKind.LINK,
        url=url,
        host=host,
        platform=platform,
        product_name=name,
        item_id=item_id,
        shop_id=shop_id,
    )


# ---------- link detection ----------

def _strip_token(token: str) -> str:
    token = token.lstrip(_LEAD_PUNCT)
    return token.rstrip(_TRAIL_PUNCT)


def _find_url_token(text: str) -> Optional[str]:
    for piece in text.split():
        token = _strip_token(piece)
        if token and (_SCHEME_RE.match(token) or _looks_like_schemeless_url(token)):
            return token
        # A web scheme glued to other text still counts: "Link:https://...", "[xem](https://...)".
        glued = _WEB_SCHEME_ANYWHERE_RE.search(piece)
        if glued:
            token = _strip_token(piece[glued.start():])
            if token:
                return token
        # A scheme-less link between brackets or quotes: "[xem](shopee.vn/...)".
        for part in _BRACKETS_RE.split(piece):
            token = _strip_token(part)
            if token and _looks_like_schemeless_url(token):
                return token
    return None


def _looks_like_schemeless_url(token: str) -> bool:
    authority = re.split(r"[/?#]", token, maxsplit=1)[0]
    has_rest = len(authority) < len(token)
    hostport = authority.rsplit("@", 1)[-1]
    host, port = hostport, None
    if ":" in hostport:
        host, port = hostport.rsplit(":", 1)
        if not port.isdigit():
            return False
    host = host.rstrip(".").lower()
    if not host or "." not in host:
        return False
    if _IPV4_LIKE_RE.match(host):
        return is_ip_host(host) and (has_rest or port is not None)
    labels = host.split(".")
    if any(not label for label in labels):
        return False
    if not all(_is_label_chars(label) for label in labels):
        return False
    if labels[0] == "www" and len(labels) >= 3:
        return True
    return labels[-1] in _SCHEMELESS_TLDS


def _is_label_chars(label: str) -> bool:
    # Letters (any script, so a pasted unicode host is still caught), digits, dash.
    return all(ch.isalnum() or ch == "-" for ch in label)


def _host_of(url: str) -> Optional[str]:
    try:
        host = urlsplit(url).hostname
    except ValueError:
        return None
    if not host:
        return None
    host = host.strip().rstrip(".").lower()
    if not host:
        return None
    if is_ip_host(host) or host == "localhost":
        # "localhost" is read as a host so the bots can say which page they could not read (review finding E2E-4)
        return host
    if not host.isascii():
        host = _to_ace(host)
        if host is None:
            return None
    labels = host.split(".")
    # A shop link always has a dotted domain; "https://a" is not something we can check.
    if len(labels) < 2 or not all(_ASCII_LABEL_RE.match(label) for label in labels):
        return None
    return host


def _to_ace(host: str) -> Optional[str]:
    """Unicode host -> punycode (ACE) form with the stdlib IDNA 2003 codec, label by label."""
    out = []
    for label in host.split("."):
        if label.isascii():
            out.append(label)
            continue
        try:
            out.append(label.encode("idna").decode("ascii"))
        except UnicodeError:
            return None
    return ".".join(out).lower()


# ---------- names and slugs ----------

def _clean_name(text: str) -> Optional[str]:
    name = unicodedata.normalize("NFC", text)
    name = " ".join(name.split())
    name = name.strip(" \"'“”‘’«».,;:!?()[]{}<>*_-~`|")
    if not any(ch.isalnum() for ch in name):
        return None
    return name[:MAX_NAME_CHARS].strip()


def _slug_to_name(slug: Optional[str]) -> Optional[str]:
    if not slug:
        return None
    text = unquote(slug).replace("-", " ").replace("_", " ")
    return _clean_name(text)


def _read_path(platform: Optional[str], host: str, path: str) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Return (product_name, item_id, shop_id) read from the URL path, or Nones when the shape is unknown."""
    if platform == "shopee":
        m = _SHOPEE_SLUG_RE.match(path)
        if m:
            return _slug_to_name(m["slug"]), m["item"], m["shop"]
        m = _SHOPEE_IDS_RE.match(path)
        if m:
            return None, m["item"], m["shop"]
        return None, None, None  # short links (s.shopee.vn, shp.ee) and other pages: destination unseen
    if platform == "lazada":
        m = _LAZADA_RE.match(path)
        if m:
            slug = m["slug"]
            name = None if (slug or "").lower() in _LAZADA_PLACEHOLDER_SLUGS else _slug_to_name(slug)
            return name, m["item"], None
        return None, None, None
    if platform == "tiki":
        m = _TIKI_RE.match(path)
        if m:
            return _slug_to_name(m["slug"]), m["item"], None
        return None, None, None
    if platform == "tiktok":
        m = _TIKTOK_VIEW_RE.match(path) or _TIKTOK_PDP_RE.match(path)
        if m:
            slug = m.groupdict().get("slug")
            return _slug_to_name(slug), m["item"], None
    return None, None, None
