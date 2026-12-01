"""Read a retailer product page in code: schema.org Product data from JSON-LD (microdata as fallback) and the text a
person sees on the page. Pure functions, no network.

Rules (note khả thi mục 3.3, the task text of 2026-11-29):
- Products: `Product` and `ProductGroup` nodes anywhere in the JSON-LD (also inside `@graph` and lists); a group's
  `hasVariant` products become its offers. `Offer`, lists of offers, and `AggregateOffer` (its own `offers`, or
  lowPrice/highPrice) are read. A price counts only with `priceCurrency` "VND" and a value from MIN_PRICE_VND to
  MAX_PRICE_VND (the Serper source's bounds); "32990000", "32990000.0", 32990000 and "32.990.000" are read.
- The main product of the page: the only product with a price, else the one whose `url` is the page's canonical
  URL, else the one whose name matches the page's h1 or title; several candidates and no match means no main
  product (a related-products list must not lend its prices to the page).
- A price is trusted only when the same amount is also written in the visible page text ("32.990.000₫",
  "32.990.000 đ", "32,990,000", "32 990 000 ₫", or "32990000đ" with a VND mark). Visible text excludes `<head>`,
  scripts (JSON-LD included), styles, templates and SVG, so a price that exists only in data does not count.
- Ratings: only `reviewCount` is a number of reviews (TGDĐ's `ratingCount` 312.639 counts satisfied customers); a
  rating with worstRating 5 (Viettel Store's 5/5) or bestRating other than 5 is dropped.
- Reviews (schema.org `Review`): rating, text and date are kept; the author's name is read only to blank it out of
  the text and is never stored.
"""
from __future__ import annotations

import html as html_lib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any, Optional
from urllib.parse import urlsplit

MIN_PRICE_VND = 1_000          # below this a "price" is not a product price (prototype value, Claude đề xuất)
MAX_PRICE_VND = 2_000_000_000  # above this it is a parse error (prototype value, Claude đề xuất)
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokens(s):
    """Alphanumeric tokens of the accent-folded, lowercased text (app.tools.matching.tokens of the prototype)."""
    folded = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    return _TOKEN_RE.findall("".join(c for c in folded if unicodedata.category(c) != "Mn"))

_SCHEMA_PREFIX_RE = re.compile(r"^https?://(?:www\.)?schema\.org/", re.IGNORECASE)
_MAX_DEPTH = 14

# Visible-text markers (Claude đề xuất, chưa ai duyệt): seen on 2026-11-29 ("Sản phẩm này hiện không còn được bán tại
# Hoàng Hà Mobile.") or common Vietnamese shop wording.
DISCONTINUED_MARKERS = ("không còn được bán", "ngừng kinh doanh", "ngừng bán", "ngưng kinh doanh", "đã ngừng sản xuất")
OUT_OF_STOCK_MARKERS = ("tạm hết hàng", "hết hàng", "đang về hàng")


# ---------------------------------------------------------------- data shapes

@dataclass
class OfferData:
    price: int
    currency: str
    availability: Optional[str] = None    # "InStock", "OutOfStock", ... (schema.org name without the prefix)
    name: Optional[str] = None             # offer or variant name, e.g. "iPhone 16 Pro Max 256GB"
    sku: Optional[str] = None
    url: Optional[str] = None
    list_price: Optional[int] = None       # a StrikethroughPrice / ListPrice specification, if any
    index: int = 0


@dataclass
class RatingData:
    value: float
    count: int                             # reviewCount


@dataclass
class ReviewData:
    rating: int
    text: str
    date: Optional[str]                    # YYYY-MM-DD, or None when the page gives none
    author: Optional[str] = None           # only for blanking the name out of the text; never stored downstream


@dataclass
class ProductData:
    name: Optional[str]
    source: str                            # "json-ld" | "microdata"
    sku: Optional[str] = None
    brand: Optional[str] = None
    url: Optional[str] = None
    offers: list[OfferData] = field(default_factory=list)          # VND offers with a price in range
    price_range: Optional[tuple[int, int]] = None                    # AggregateOffer low/high without offers
    zero_price: bool = False                                          # an offer with price 0 (no price on the page)
    rating: Optional[RatingData] = None
    reviews: list[ReviewData] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


@dataclass
class PageData:
    url: str
    products: list[ProductData]
    visible_text: str
    title: str = ""
    h1: str = ""
    canonical: str = ""
    og_title: str = ""
    jsonld_errors: int = 0
    main: Optional[ProductData] = None
    main_reason: str = ""


# ---------------------------------------------------------------- text

_SPACES = {0x00A0: 0x20, 0x202F: 0x20, 0x2009: 0x20, 0x200B: None, 0xFEFF: None}


def normalize_text(s: str) -> str:
    """NFC, odd spaces to plain spaces, whitespace collapsed."""
    return " ".join(unicodedata.normalize("NFC", s or "").translate(_SPACES).split())


_SKIP_TAGS = frozenset({"script", "style", "noscript", "template", "svg", "head", "iframe", "object", "canvas"})
_BLOCK_TAGS = frozenset({"p", "div", "li", "ul", "ol", "br", "td", "th", "tr", "table", "h1", "h2", "h3", "h4", "h5",
                         "h6", "section", "article", "header", "footer", "nav", "aside", "main", "dd", "dt", "form",
                         "label", "button", "option", "hr"})
_VOID_TAGS = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source",
                        "track", "wbr"})


class _PageParser(HTMLParser):
    """One pass: visible text, title, first h1, canonical link, og:title, and the raw JSON-LD blocks."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_depth = 0
        self.skip_stack: list[str] = []
        self.title_parts: list[str] = []
        self.in_title = False
        self.h1_parts: list[str] = []
        self.in_h1 = 0
        self.h1_done = False
        self.canonical = ""
        self.og_title = ""
        self.jsonld: list[str] = []
        self._jsonld_buf: Optional[list[str]] = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "link" and "canonical" in a.get("rel", "").lower().split() and not self.canonical:
            self.canonical = a.get("href", "").strip()
        if tag == "meta" and a.get("property", "").lower() == "og:title" and not self.og_title:
            self.og_title = a.get("content", "").strip()
        if tag == "title":
            self.in_title = True
        if tag == "script" and "ld+json" in a.get("type", "").lower():
            self._jsonld_buf = []
        if tag == "body" and "head" in self.skip_stack:
            # A page that never closes <head>: the body still counts as visible (HTML5 closes head here too).
            while self.skip_stack:
                self.skip_depth -= 1
                if self.skip_stack.pop() == "head":
                    break
            self.in_title = False
        if tag in _SKIP_TAGS:
            self.skip_stack.append(tag)
            self.skip_depth += 1
            return
        if tag in _VOID_TAGS:
            if tag in _BLOCK_TAGS:
                self.parts.append(" ")
            return
        if tag in _BLOCK_TAGS:
            self.parts.append(" ")
        if tag == "h1" and not self.h1_done:
            self.in_h1 += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in _VOID_TAGS and tag not in _SKIP_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "script" and self._jsonld_buf is not None:
            self.jsonld.append("".join(self._jsonld_buf))
            self._jsonld_buf = None
        if tag in _SKIP_TAGS and self.skip_stack:
            while self.skip_stack:
                top = self.skip_stack.pop()
                self.skip_depth -= 1
                if top == tag:
                    break
            return
        if tag in _BLOCK_TAGS:
            self.parts.append(" ")
        if tag == "h1" and self.in_h1:
            self.in_h1 -= 1
            if not self.in_h1:
                self.h1_done = True

    def handle_data(self, data: str) -> None:
        if self._jsonld_buf is not None:
            self._jsonld_buf.append(data)
        if self.in_title:
            self.title_parts.append(data)
        if self.skip_depth:
            return
        self.parts.append(data)
        if self.in_h1 and not self.h1_done:
            self.h1_parts.append(data)


def _parse_page(html: str) -> _PageParser:
    p = _PageParser()
    try:
        p.feed(html or "")
        p.close()
    except Exception:   # a malformed page still gives whatever was read
        pass
    return p


def visible_text(html: str) -> str:
    """The text a person sees in the page body: no head, scripts, styles, templates or SVG."""
    return normalize_text("".join(_parse_page(html).parts))


def _price_forms(price: int) -> list[str]:
    grouped = f"{int(price):,}"
    return [grouped.replace(",", "."), grouped, grouped.replace(",", " ")]


_VND_MARK = r"(?:₫|đ|vnđ|vnd|đồng)"


def price_in_text(price: int, text: str) -> Optional[str]:
    """The place where `price` is written in `text` (the matched characters), or None. Grouped forms ("32.990.000",
    "32,990,000", "32 990 000", with an optional ",00" tail) count with or without a VND mark; the plain digits
    ("32990000") only right before a VND mark. Digits around the match must not continue the number."""
    if not isinstance(price, int) or price <= 0 or not text:
        return None
    t = normalize_text(text)
    forms = "|".join(re.escape(f) for f in _price_forms(price) if len(f) > 3)
    if forms:
        m = re.search(r"(?<![\d.,])(?:" + forms + r")(?:[.,]0{1,2})?(?![\d]|[.,]\d)(?:\s?" + _VND_MARK + r")?",
                      t, re.IGNORECASE)
        if m:
            return m.group(0)
    m = re.search(r"(?<![\d.,])" + str(int(price)) + r"\s?" + _VND_MARK + r"(?!\w)", t, re.IGNORECASE)
    return m.group(0) if m else None


def find_marker(text: str, markers: tuple[str, ...]) -> Optional[str]:
    low = normalize_text(text).lower()
    for m in markers:
        if m in low:
            return m
    return None


def excerpt_around(text: str, anchor: str, size: int = 8000, before: int = 500) -> str:
    """At most `size` characters of `text`, starting a little before the first place `anchor` is written (or at the
    start when it is not found)."""
    t = normalize_text(text)
    a = normalize_text(anchor)
    start = 0
    if a:
        i = t.lower().find(a.lower())
        if i >= 0:
            start = max(0, i - before)
    return t[start:start + size]


# ---------------------------------------------------------------- value readers

def _types(node: dict) -> set[str]:
    t = node.get("@type")
    values = t if isinstance(t, list) else [t]
    return {_SCHEMA_PREFIX_RE.sub("", v).strip().lower() for v in values if isinstance(v, str)}


def _clean(v: Any, limit: int = 300) -> Optional[str]:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        v = str(v)
    if not isinstance(v, str):
        return None
    s = normalize_text(html_lib.unescape(v))
    return s[:limit] if s else None


def _name_of(v: Any) -> Optional[str]:
    if isinstance(v, dict):
        return _clean(v.get("name"))
    if isinstance(v, list):
        for x in v:
            n = _name_of(x)
            if n:
                return n
        return None
    return _clean(v)


def price_value(v: Any) -> Optional[int]:
    """A JSON-LD price as int VND: 32990000, 32990000.0, "32990000", "32990000.0", "32.990.000", "32,990,000".
    None for anything else (fractions of a dong, text, booleans)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v) if v.is_integer() else None
    if not isinstance(v, str):
        return None
    s = v.strip().replace(" ", "").replace(" ", "")
    if re.fullmatch(r"\d+(?:\.0+)?", s):
        return int(s.split(".")[0])
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", s) or re.fullmatch(r"\d{1,3}(?:,\d{3})+", s):
        return int(re.sub(r"[.,]", "", s))
    return None


def _availability(v: Any) -> Optional[str]:
    if not isinstance(v, str) or not v.strip():
        return None
    return _SCHEMA_PREFIX_RE.sub("", v.strip()).split("/")[-1] or None


def _http_url(v: Any) -> Optional[str]:
    return v.strip() if isinstance(v, str) and v.strip().lower().startswith(("http://", "https://")) else None


def _in_range(price: Optional[int]) -> bool:
    return price is not None and MIN_PRICE_VND <= price <= MAX_PRICE_VND


def _spec_prices(spec: Any) -> tuple[Optional[Any], Optional[str], Optional[Any]]:
    """(price, currency, list_price) from a priceSpecification (dict or list)."""
    specs = spec if isinstance(spec, list) else [spec]
    price = currency = list_price = None
    for s in specs:
        if not isinstance(s, dict):
            continue
        kind = str(s.get("priceType") or "")
        if "strikethrough" in kind.lower() or "listprice" in kind.lower():
            list_price = s.get("price") if list_price is None else list_price
            continue
        if price is None and s.get("price") is not None:
            price, currency = s.get("price"), s.get("priceCurrency")
    return price, currency, list_price


def _offer_from(o: dict, product: ProductData, *, name: Optional[str], sku: Optional[str],
                url: Optional[str]) -> None:
    raw = o.get("price")
    currency = o.get("priceCurrency")
    spec_price, spec_currency, spec_list = _spec_prices(o.get("priceSpecification"))
    if raw is None:
        raw, currency = spec_price, currency or spec_currency
    item = o.get("itemOffered") if isinstance(o.get("itemOffered"), dict) else {}
    price = price_value(raw)
    cur = str(currency or "").strip().upper()
    if price == 0:
        product.zero_price = True
        product.problems.append("price_zero")
        return
    if price is None:
        product.problems.append("price_unreadable")
        return
    if cur != "VND":
        product.problems.append("currency_not_vnd" if cur else "currency_missing")
        return
    if not _in_range(price):
        product.problems.append("price_out_of_range")
        return
    list_price = price_value(spec_list)
    product.offers.append(OfferData(
        price=price, currency="VND", availability=_availability(o.get("availability")),
        name=_clean(o.get("name")) or _clean(item.get("name")) or name,
        sku=_clean(o.get("sku")) or _clean(item.get("sku")) or sku,
        url=_http_url(o.get("url")) or url,
        list_price=list_price if _in_range(list_price) and list_price != price else None,
        index=len(product.offers)))


def _read_offers(value: Any, product: ProductData, *, name: Optional[str] = None, sku: Optional[str] = None,
                 url: Optional[str] = None, depth: int = 0) -> None:
    if depth > 4 or value is None:
        return
    if isinstance(value, list):
        for v in value:
            _read_offers(v, product, name=name, sku=sku, url=url, depth=depth + 1)
        return
    if not isinstance(value, dict):
        return
    types = _types(value)
    if "aggregateoffer" in types:
        if value.get("offers") is not None:
            _read_offers(value.get("offers"), product, name=name, sku=sku, url=url, depth=depth + 1)
            return
        low, high = price_value(value.get("lowPrice")), price_value(value.get("highPrice"))
        cur = str(value.get("priceCurrency") or "").strip().upper()
        if value.get("price") is not None and low is None:
            low = price_value(value.get("price"))
        if cur != "VND":
            product.problems.append("currency_not_vnd" if cur else "currency_missing")
            return
        if low == 0:
            product.zero_price = True
            return
        if _in_range(low) and (high is None or high == low):
            _offer_from({"price": low, "priceCurrency": "VND", "availability": value.get("availability")}, product,
                        name=name, sku=sku, url=url)
        elif _in_range(low) and _in_range(high) and low < high:   # type: ignore[operator]
            product.price_range = (low, high)   # type: ignore[assignment]
        return
    _offer_from(value, product, name=name, sku=sku, url=url)


def _rating(v: Any, product: ProductData) -> None:
    if not isinstance(v, dict):
        return
    try:
        value = float(str(v.get("ratingValue")).replace(",", "."))
    except (TypeError, ValueError):
        return
    count = price_value(v.get("reviewCount"))
    best = v.get("bestRating", 5)
    worst = v.get("worstRating", 1)
    try:
        best_f, worst_f = float(best), float(worst)
    except (TypeError, ValueError):
        product.problems.append("rating_scale_unreadable")
        return
    if best_f != 5 or worst_f >= best_f or worst_f >= 5:
        product.problems.append("rating_scale_not_usable")
        return
    if not count or count <= 0:
        product.problems.append("rating_without_review_count")
        return
    if not worst_f <= value <= best_f or value <= 0:
        product.problems.append("rating_out_of_scale")
        return
    product.rating = RatingData(value=round(value, 2), count=count)


_DATE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})")


def _reviews(v: Any, product: ProductData) -> None:
    items = v if isinstance(v, list) else [v]
    for r in items[:50]:
        if not isinstance(r, dict) or "review" not in _types(r) and not r.get("reviewBody"):
            continue
        text = _clean(r.get("reviewBody") or r.get("description"), limit=2000)
        rating_node = r.get("reviewRating") if isinstance(r.get("reviewRating"), dict) else {}
        try:
            rating = int(round(float(str(rating_node.get("ratingValue")).replace(",", "."))))
        except (TypeError, ValueError):
            continue
        if not 1 <= rating <= 5 or not text:
            continue
        m = _DATE_RE.match(str(r.get("datePublished") or ""))
        product.reviews.append(ReviewData(rating=rating, text=text, date=m.group(1) if m else None,
                                          author=_name_of(r.get("author"))))


def _product_from(node: dict, source: str) -> ProductData:
    p = ProductData(name=_clean(node.get("name")), source=source,
                    sku=_clean(node.get("sku")) or _clean(node.get("mpn")) or _clean(node.get("productID")),
                    brand=_name_of(node.get("brand")), url=_http_url(node.get("url")) or _http_url(node.get("@id")))
    _read_offers(node.get("offers"), p, url=None)
    variants = node.get("hasVariant")
    for v in variants if isinstance(variants, list) else [variants] if isinstance(variants, dict) else []:
        if not isinstance(v, dict):
            continue
        _read_offers(v.get("offers"), p, name=_clean(v.get("name")), sku=_clean(v.get("sku")),
                     url=_http_url(v.get("url")))
        if p.rating is None:
            _rating(v.get("aggregateRating"), p)
    _rating(node.get("aggregateRating"), p)
    _reviews(node.get("review") if node.get("review") is not None else node.get("reviews"), p)
    return p


def _walk(obj: Any, out: list[dict], depth: int = 0) -> None:
    if depth > _MAX_DEPTH:
        return
    if isinstance(obj, list):
        for x in obj:
            _walk(x, out, depth + 1)
        return
    if not isinstance(obj, dict):
        return
    types = _types(obj)
    if types & {"product", "productgroup"}:
        out.append(obj)
        return   # a product's own offers and variants are read by _product_from
    for v in obj.values():
        _walk(v, out, depth + 1)


def _loads(raw: str) -> Any:
    s = raw.strip()
    if s.startswith("<!--"):
        s = s[4:]
    if s.endswith("-->"):
        s = s[:-3]
    s = s.strip().rstrip(";")
    for candidate in (s, html_lib.unescape(s), re.sub(r",\s*([}\]])", r"\1", s)):
        try:
            return json.loads(candidate, strict=False)
        except ValueError:
            continue
    raise ValueError("not JSON")


def products_from_jsonld(blocks: list[str]) -> tuple[list[ProductData], int]:
    """(products, number of blocks that are not JSON)."""
    nodes: list[dict] = []
    errors = 0
    for raw in blocks:
        try:
            data = _loads(raw)
        except ValueError:
            errors += 1
            continue
        _walk(data, nodes)
    return [_product_from(n, "json-ld") for n in nodes], errors


# ---------------------------------------------------------------- microdata

class _Microdata(HTMLParser):
    """schema.org microdata items as JSON-LD-like dicts ({"@type": ..., prop: value or [values]})."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[dict] = []
        self.stack: list[tuple[str, Optional[dict], Optional[tuple[dict, str, list[str]]]]] = []

    def _scope(self) -> Optional[dict]:
        for _tag, item, _cap in reversed(self.stack):
            if item is not None:
                return item
        return None

    @staticmethod
    def _add(item: dict, prop: str, value: Any) -> None:
        for name in prop.split():
            if name in item:
                existing = item[name]
                item[name] = existing + [value] if isinstance(existing, list) else [existing, value]
            else:
                item[name] = value

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        a = {k.lower(): v for k, v in attrs}
        prop = (a.get("itemprop") or "").strip()
        scope = self._scope()
        item: Optional[dict] = None
        capture: Optional[tuple[dict, str, list[str]]] = None
        if "itemscope" in a:
            itype = (a.get("itemtype") or "").strip().split()
            item = {"@type": [_SCHEMA_PREFIX_RE.sub("", t) for t in itype] or ["Thing"]}
            if prop and scope is not None:
                self._add(scope, prop, item)
            elif not prop:
                self.items.append(item)
        elif prop and scope is not None:
            for attr in ("content", "href", "src", "datetime", "value"):
                if a.get(attr) is not None and (attr != "href" or tag in ("a", "link")) and \
                        (attr != "src" or tag in ("img", "source", "audio", "video")):
                    self._add(scope, prop, a[attr])
                    break
            else:
                if tag not in _VOID_TAGS:
                    capture = (scope, prop, [])
        if tag in _VOID_TAGS:
            return
        self.stack.append((tag, item, capture))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in _VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if not any(t == tag for t, _, _ in self.stack):
            return
        while self.stack:
            t, _item, cap = self.stack.pop()
            if cap is not None:
                self._add(cap[0], cap[1], normalize_text("".join(cap[2])))
            if t == tag:
                break

    def handle_data(self, data: str) -> None:
        for _t, _i, cap in self.stack:
            if cap is not None:
                cap[2].append(data)


def products_from_microdata(html: str) -> list[ProductData]:
    p = _Microdata()
    try:
        p.feed(html or "")
        p.close()
    except Exception:
        pass
    nodes: list[dict] = []
    _walk(p.items, nodes)
    return [_product_from(n, "microdata") for n in nodes]


# ---------------------------------------------------------------- page

def _path_key(url: Optional[str]) -> str:
    if not url:
        return ""
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    host = (parts.hostname or "").lower()
    host = host[4:] if host.startswith("www.") else host
    return host + (parts.path or "/").rstrip("/")


def _name_share(name: Optional[str], heading: str) -> float:
    nt = tokens(name)
    ht = set(tokens(heading))
    if not nt or not ht:
        return 0.0
    return sum(1 for t in nt if t in ht) / len(nt)


def choose_main(products: list[ProductData], page_url: str, canonical: str, h1: str, title: str,
                og_title: str = "") -> tuple[Optional[ProductData], str]:
    """The page's own product (see the module docstring) and a short reason."""
    priced = [p for p in products if p.offers or p.price_range or p.zero_price]
    pool = priced or products
    if not pool:
        return None, "no_product"
    if len(pool) == 1:
        return pool[0], "only_product"
    keys = {_path_key(page_url), _path_key(canonical)} - {""}
    by_url = [p for p in pool if _path_key(p.url) in keys]
    if len(by_url) == 1:
        return by_url[0], "url_matches_page"
    for heading in (h1, og_title, title):
        if not heading:
            continue
        scored = sorted(((_name_share(p.name, heading), i) for i, p in enumerate(pool)), reverse=True)
        if scored and scored[0][0] >= 0.8 and (len(scored) == 1 or scored[1][0] < scored[0][0]):
            return pool[scored[0][1]], "name_matches_heading"
    return None, "several_products"


def parse_page(html: str, url: str) -> PageData:
    """Everything the agent needs from one page, read in code."""
    parsed = _parse_page(html)
    products, errors = products_from_jsonld(parsed.jsonld)
    if not products:
        products = products_from_microdata(html)
    page = PageData(url=url, products=products, visible_text=normalize_text("".join(parsed.parts)),
                    title=normalize_text("".join(parsed.title_parts)), h1=normalize_text("".join(parsed.h1_parts)),
                    canonical=parsed.canonical, og_title=normalize_text(parsed.og_title), jsonld_errors=errors)
    page.main, page.main_reason = choose_main(products, url, page.canonical, page.h1, page.title, page.og_title)
    return page


def verified_offers(product: ProductData, visible: str) -> tuple[list[OfferData], list[OfferData]]:
    """(offers whose price is written in the visible text, offers whose price is not)."""
    ok: list[OfferData] = []
    missing: list[OfferData] = []
    for o in product.offers:
        (ok if price_in_text(o.price, visible) else missing).append(o)
    return ok, missing
