"""Shopping data (stand-in for the crawler) + recommendation rules.

Everything here is deterministic: the LLM never decides a match, a trust score or a verdict.
Input contract = what the shopping agent would hand over: offers + raw reviews for one query.
"""
import json
import os
import re
import statistics
import time
from datetime import datetime, timedelta
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from urllib.parse import unquote

from . import evidence
from .constants import (
    ALT_CHEAPER_MIN_SHARE, ALT_MIN_SOLD, ALT_WIDE_MIN_SHARE, LOW_PRICE_ANY, LOW_PRICE_UNOFFICIAL, LOWER_PRICE_NOTE,
    OTHER_SHOP_SAVING, OTHER_SHOP_TRUST, PRICE_MAX_AGE_H, REJECT_STOPWORDS, REVIEW_BAD_AVG, REVIEW_LIST_MAX,
    REVIEW_GOOD_AVG, REVIEW_MIN_TRUSTED, REVIEW_QUOTE_MAX, REVIEW_SCORER_VERSION, REVIEW_SAMPLE_GAP, REVIEW_SAMPLE_MIN_RATIO, TRUSTED_SELLER, VERDICT_VI,
)

DATASET = Path(os.environ.get("MOMO_DATASET", Path(__file__).resolve().parents[3] / "dataset"))

# ---------- text ----------

def fold(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# A price the user typed: "45k", "45 nghìn", "2tr", "1tr2", "1,5 triệu", "3 củ", "45.000đ", "120000 vnd".
# Bare numbers ("iphone 15", "128gb", "hd9252") are never prices; "k" needs 2+ digits so "tivi 4k" is not 4.000đ.
_PRICE = re.compile(
    r"\b(\d+(?:[.,]\d+)?)\s*(tr|trieu|cu)\s*(\d{1,3})?\b"
    r"|\b(\d{2,}(?:[.,]\d+)?)\s*(k|nghin|ngan)\b"
    r"|\b(\d{1,3}(?:[.,]\d{3})+)\s*(d|vnd|dong)?\b"
    r"|\b(\d{4,})\s*(d|vnd|dong)\b"
)


def parse_vnd(text: str) -> int | None:
    """First price written in `text`, in VND, or None."""
    m = _PRICE.search(fold(text))
    if not m:
        return None
    g = m.groups()
    if g[0]:  # millions; "1tr2" = 1.2tr, "1tr25" = 1.25tr
        value = float(g[0].replace(",", ".")) * 1_000_000 + (int(g[2]) * 10 ** (6 - len(g[2])) if g[2] else 0)
    elif g[3]:
        value = float(g[3].replace(",", ".")) * 1_000
    elif g[5]:
        value = int(re.sub(r"[.,]", "", g[5]))
    else:
        value = int(g[7])
    return int(value) or None


def tokens(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", fold(s))


# "bao" (a case, "vỏ bảo vệ") is not "tế bào chết", "bảo hành", "bảo vệ da" or "bảo vệ sức khỏe" (01/12 evening)
ACCESSORY = re.compile(r"\b(op|case|bao da|bao(?! (?:chet|hanh|ve da|ve suc)\b)|kinh cuong luc|cuong luc|mieng dan|dan man|day deo|hop dung|khoa an toan|silicon"
                       r"|nut tai|dem tai|bo dung cu|ve sinh|gia do|tui dung|applecare|cap sac|day sac|cu sac|loi loc"
                       r"|vo boc|tam phu|ao trum"  # covers ("vỏ bọc máy giặt"): added 01/12
                       # spare parts, added 01/12 after the real price service matched "Gioăng ron cửa máy giặt LG
                       # FV1409S4W" (300.000đ) as the washer itself
                       r"|gioang|ron cua|ron cao su|van cap nuoc|van xa|linh kien|phu tung|bo mach|mach dieu khien"
                       r"|day curoa|bom xa|ong xa|ong cap nuoc|cam bien|remote"
                       # ear pads, tips and covers sold under the headphone's model code; camera-lens glass: added
                       # after the real retest 01/12 ("1 Cặp Mút Đệm Tai Nghe Sony WH-1000XM5", "Kính Camera Dành Cho
                       # Galaxy S25 Ultra", "AirPods Pro 2 Strap Case") where only the low-price rule caught them
                       r"|cap mut|mut dem|dem mut|mieng dem|ear ?pads?|earmuffs?|nut boc|silicone|cover|strap|kinh camera"
                       # bags sold for a device ("Túi đeo chéo Tomtoc ... Nintendo Switch 2", Hoàng Hà, map run 01/12)
                       r"|tui deo|tui xach|tui chong soc"
                       # fryer parts ("Giỏ chiên nướng, khay hứng dầu cho nồi chiên ... Lock and Lock 5.2L", 152.000đ,
                       # was offered as a cheaper fryer in the real test of 01/12)
                       r"|gio chien|khay hung dau|khay nuong|giay lot"
                       r"|bo dan|mieng dan|skin dan"  # "Bộ dán Macbook Air M2/M3 ..." (ĐMX map run 01/12)
                       # phone covers: "Dành Cho Oppo A5 Pro ... Vỏ Lật Dọc Điện Thoại Retro Ví Da" at 100.440đ was
                       # offered as a cheaper phone than an iPhone 15 (01/12 evening)
                       r"|vo lat|vo dien thoai|vo bao ve|flip case|flip cover|vi da"
                       # "Cáp Nguồn Volum Âm Lượng Oppo A5 Pro" (200.000đ, a spare part, 02/12)
                       r"|cap nguon|day nguon|cap volum|cap am luong)\b")
# Parts that name themselves in a title's first words only: a product's own title may mention them later ("Liberty 4
# NC, hộp sạc không dây", "Smart Tivi LG ... tặng giá treo, cho phòng khách"; review of 01/12 evening).
ACCESSORY_HEAD = re.compile(
    # one earbud or the charging case alone ("TAI TRÁI PHẢI SOUNDCORE LIBERTY 4 NC" 340.000đ, "HỘP SẠC LẺ, TAI NGHE LẺ
    # ..."), real rows of Khuy's retest 01/12 evening
    r"\b(tai (le|trai|phai)|tai nghe le|hop sac"
    # parts sold under the product's name in dataset/, found the same evening: Apple Pencil tips, Oral-B brush heads
    # ("Bộ 2 đầu bàn chải"), a Razer headset stand, Nike / Adidas shoelaces, "Ví MAG SAFE Dành Cho iPhone 15/ 14/ 13"
    r"|dau but|ngoi but|dau ban chai|bo \d dau|gia treo|day giay|vi mag ?safe"
    # "Adapter Sạc 1 Cổng USB Type-C 20W Apple" is the same kind of item as "Củ sạc Apple 20W"; a controller sold
    # "... Adapter for Windows" is not an adapter
    r"|adapter)\b"
    # "Tương thích với dây giày Nike Air Force 1 ...": a listing that opens with "fits" sells something for the product
    r"|^tuong thich\b"
    # a title that opens with "Vỏ" sells a cover ("Vỏ cổ điển Oppo A5 Pro 5G Flip Cover"); not "Nồi cơm vỏ inox"
    r"|^vo\b")


def _accessory(f: str, core: str) -> bool:
    """A part or accessory, judged on a folded title `f` (and `core`, the title without bracketed parts): its first words
    name one (also after a "[Sales 11-11] [Hàng Auth]" prefix), or it says "dành cho" / "for" and names one anywhere."""
    heads = [" ".join(tokens(s)[:4]) for s in (f, core)]
    return bool(any(ACCESSORY.search(h) or ACCESSORY_HEAD.search(h) for h in heads)
                or re.search(r"\b(danh )?cho\b|\bfor\b", f) and ACCESSORY.search(f))
TIERS = {"pro", "max", "plus", "ultra", "mini", "lite", "fe", "se", "air", "e", "f", "neo", "oled", "slim", "gaming", "anywhere"}
# Edition words that name a different product only right after the model number: "Redmi Buds 6 Play" (330.000đ) and
# "Redmi Buds 6 Active" (575.000đ) are not "Redmi Buds 6" (1.460.000đ), but "WH-1000XM5 Active Noise Cancelling" is.
SUFFIX = {"play", "active"}
# "htb" (hàng trưng bày) and "demo" mark display units (real retest 01/12: "[HTB] Điện thoại iPhone 16 128GB" at
# Nguyễn Kim was the confirmed fallback price); "likenew" is a used phone
# "\bcu\b(?! sac)": "củ sạc" (a charger) folds to "cu sac" like "cũ" (used); found 01/12 evening
USED = re.compile(r"\bcu\b(?! sac)|like ?new|\b9\d%|da qua su dung|trung bay|\bhtb\b|\bdemo\b|refurb|tan trang|\bcpo\b"
                  r"|\bkich hoat\b|\bkich t\d|ban cu"  # "(Kích t12-giao ngay)": activated in December
                  r"|(?<!gen )\b2nd\b(?! ?(gen|the he))")  # "Switch Oled 2nd" is second-hand; "2nd Gen" is not
# Apple region codes of imported units: ll/a US, j/a Japan, za/a Singapore, vc/a Canada (vc/a added 01/12). Not zp/a:
# official Vietnamese AirPods carry it (Nguyễn Kim "Airpods Pro 2 (MTJV3ZP/A)").
# In a link only the display-unit words count: SEO slugs are long ("...da-kich-hoat-bao-hanh-dien-tu..." on Tiki
# Trading's new S25 Ultra), and "cu" there is often "củ sạc"
USED_IN_LINK = re.compile(r"\bdemo\b|\bhtb\b|trung bay|like ?new")
GREY = re.compile(r"quoc te|xach tay|noi dia|\beu\b|\bll/a\b|\bj/a\b|\bza/a\b|\bvc/a\b|\block\b")
SIZE = re.compile(r"(\d+(?:[.,]\d+)?)\s?(tb|gb|ml|l|kg|g|inch|cm|mah|w)\b")
NETWORK = {"4g", "5g"}  # "Galaxy S25 Ultra 5G" names the network, not a 5 g size (made such titles VARIANT before 01/12)
# generic words that describe the category, colour or listing, not the model
STOP = set("""chai chinh hang vn a vna moi 100 nguyen seal dien thoai di dong may tai nghe cho danh voi va the khong day bluetooth wireless
true loa chuot ban phim tinh laptop xach bang sac cu adapter cong usb type c o cung gan ngoai vong deo tay thong minh kem chong nang
sua duong da nuoc trang rua mat noi chien dau loc khi xay sinh to com hut bui cam ui hoi am sieu toc giat xa vai den xanh dam hong
vang bac xam do tim titan nhat sang toi trong suot choang dau mau ban new bh bao hanh thang nam sale tro gia freeship mall official
store shop qua tang tang kem hop full box sp san pham hang loai 1 chiec cai bo set combo duoc phien chi tiet lam""".split())

TYPE_STOP = STOP | {"chinh", "hang", "vn", "moi", "ban", "gia", "re", "cao", "cap"}

@dataclass
class Attrs:
    model: set[str]
    digits: set[str]
    tier: set[str]
    sizes: set[str]
    used: bool
    grey: bool
    accessory: bool


CODE = re.compile(r"\b([a-z]{1,4})[- ](\d[a-z0-9]*)\b")  # WH-1000XM5, HD-9252 -> one token, so WF-1000XM5 can't pass


def codes(folded: str) -> set[str]:
    return {a + b for a, b in CODE.findall(folded)}


def _slug(url: str | None) -> str:
    """The readable words of a listing link's path ("...-iphone-16-ultramarine-128gb-demo-a3287..."), folded."""
    path = re.sub(r"^https?://[^/]+", "", url or "")
    return re.sub(r"[-/_.]", " ", fold(unquote(path)))


def attrs(name: str, url: str | None = None) -> Attrs:
    """Attributes of a listing title; `url` adds the link's own words to the used / display-unit check."""
    # RAM/storage written "12/256G" or "8+128G" (MediaMart, 01/12): the G after the slash is GB, not grams
    f = re.sub(r"([/+]\s?)(32|64|128|256|512)g\b", r"\1\2gb", re.sub(r"([/+]\s?)([12])t\b", r"\1\2tb", fold(name)))
    f = re.sub(r"\bpromax\b", "pro max", f)  # "iPhone 16 Promax" is the Pro Max (review of 01/12 evening)
    sizes = {f"{float(n.replace(',', '.')):g}{u}" for n, u in SIZE.findall(f)} - NETWORK
    core = re.sub(r"\(.*?\)|\[.*?\]", " ", f)  # codes / promos in brackets are not the model name
    t = [x for x in tokens(core) if not SIZE.fullmatch(x)]
    model = {x for x in t if x not in STOP and x not in TIERS}
    edition = {w for prev, w, nxt in zip(t, t[1:], t[2:] + [""], strict=False) if w in SUFFIX and any(c.isdigit() for c in prev)
               and not (w == "active" and nxt in ("noise", "anc"))}
    return Attrs(model=model - edition, digits={x for x in model if any(c.isdigit() for c in x) and x not in NETWORK}
                 # "dầu 500ml" is a common word plus a size, not a model code (final review 01/12: match() said
                 # DIFFERENT for Pharmacity's real Cocoon title); "lg 9kg" still is one
                 | {w + n for w, n in CODE.findall(core) if w not in STOP and not SIZE.fullmatch(w + n)},
                 tier={x for x in t if x in TIERS} | edition, sizes=sizes,
                 used=bool(USED.search(f) or (url and USED_IN_LINK.search(_slug(url)))), grey=bool(GREY.search(f)),
                 accessory=_accessory(f, core))


def _word_size_codes(name: str) -> dict[str, tuple[str, str]]:
    """Codes that are a word plus a size ("lg 9kg" -> ("lg", "9kg"), "chef 24cm" -> ("chef", "24cm"))."""
    out = {}
    for w, num in CODE.findall(re.sub(r"\(.*?\)|\[.*?\]", " ", fold(name))):
        m = SIZE.fullmatch(num)
        if m:
            out[w + num] = (w, f"{float(m.group(1).replace(',', '.')):g}{m.group(2)}")
    return out


def model_numbers(name: str) -> set[str]:
    """Model numbers in a product name: numbered tokens and codes, minus word-plus-size pairs ("lg 9kg" names a brand
    and a size, not a model). Empty means the name does not pin down one product."""
    return attrs(name).digits - set(_word_size_codes(name))


def _joins(toks: list[str]) -> dict[str, tuple[str, ...]]:
    """Two or three adjacent words written together, when the result has a digit: "liberty 4 nc" -> {"4nc": ("4",
    "nc"), "liberty4": ..., "liberty4nc": ...}. A model number is written "4NC" by one seller and "4 NC" by another."""
    out = {}
    for n in (2, 3):
        for i in range(len(toks) - n + 1):
            piece = tuple(toks[i:i + n])
            if any(c.isdigit() for c in "".join(piece)):
                out.setdefault("".join(piece), piece)
    return out


def _title_words(name: str) -> set[str]:
    """Every way a title's words can count: its words (with and without the bracketed parts), its codes ("wh-1000xm5"
    -> "wh1000xm5") and adjacent words written together ("liberty 4 nc" -> "4nc")."""
    f = fold(name)
    return set(tokens(re.sub(r"\(.*?\)|\[.*?\]", " ", f))) | set(tokens(f)) | codes(f) | set(_joins(tokens(f)))


def _glued(words: list[str], other: set[str]) -> set[str]:
    """The words of `words` that `other` writes glued to their neighbours: "4", "nc" of "liberty 4 nc" when the other
    title says "4NC" (Khuy's retest 01/12 evening: "4NC" typed, "4 NC" in nine real listings, all judged DIFFERENT)."""
    return {w for joined, piece in _joins(words).items() if joined in other for w in piece}


def _suffixes(toks: list[str]) -> set[str]:
    """Short letter words right after a model number ("nc" of "liberty 4 nc"): part of the model, so they must be in
    the other title. The 60% word overlap let "Liberty 4 mã A3953" pass for "liberty 4 nc" (review of 01/12 evening).
    Not after a size ("60ml spf"), not tier or edition words (checked on their own)."""
    return {w for prev, w in zip(toks, toks[1:]) if any(c.isdigit() for c in prev) and not SIZE.fullmatch(prev)
            and prev not in NETWORK and w.isalpha() and 2 <= len(w) <= 3 and w not in STOP and w not in TIERS
            and w not in SUFFIX}


def match(anchor: str, other: str, url: str | None = None) -> str:
    """SAME / VARIANT / DIFFERENT for 'is `other` the same purchasable product as `anchor`'. `url`: the listing's link,
    whose words also count for used / display units (Nguyễn Kim's demo iPhone says "-demo-" only in its link)."""
    a, b = attrs(anchor), attrs(other, url)
    if a.accessory != b.accessory:
        return "DIFFERENT"
    core = lambda s: tokens(re.sub(r"\(.*?\)|\[.*?\]", " ", fold(s)))
    bt = _title_words(other)
    a_glued = _glued(core(anchor), bt)  # "4 nc" typed, "4NC" in the title: both words are there
    b_glued = _glued(core(other), _title_words(anchor))  # "iPhone 16 E" for "iphone 16e": "e" is no tier there
    bt |= a_glued
    overlap = len(a.model & bt) / len(a.model) if a.model else 0
    # A word-plus-size code ("lg 9kg") is met when the other title has the word and the size anywhere: "Máy giặt LG
    # Inverter 9kg" was DIFFERENT from "máy giặt lg 9kg" before 01/12. "So Chef 24cm" still needs "chef".
    ws = _word_size_codes(anchor)
    words = set(core(anchor)) | a.tier
    own = set(tokens(fold(other))) | codes(fold(other))  # the title's own words, not words joined by _joins

    def glued_on(d: str, w: str) -> bool:
        """"note14" of "redmi note 14 pro" in "Note 14Pro": the code glued to a word the anchor also has; or a region
        code of 3-4 letters ("55UR7550PSC" for "55ur7550"), never a tier ("16e"), one letter ("13C") or a size unit
        ("10000mAh" is no "powercore 10000")."""
        rest = w[len(d):]
        return w.startswith(d) and (rest in words or (3 <= len(rest) <= 4 and rest.isalpha() and rest not in TIERS
                                                      and not SIZE.fullmatch(w)))

    missing = {d for d in a.digits - bt if not (d in ws and ws[d][0] in bt and ws[d][1] in b.sizes)
               and not any(glued_on(d, w) for w in own)}
    # colour / region codes after a slash ("WF-1000XM5/BCE") are no part of the model
    if missing or overlap < 0.6 or a.tier - a_glued != b.tier - b_glued \
            or _suffixes(core(re.sub(r"/[a-zA-Z]{1,4}\b", " ", anchor))) - bt:
        return "DIFFERENT"
    if (a.sizes and b.sizes and not (a.sizes <= b.sizes or b.sizes <= a.sizes)) or b.used != a.used or b.grey != a.grey:
        return "VARIANT"
    return "SAME"


def why_excluded(anchor: str, name: str, url: str | None = None, verdict: str | None = None) -> str:
    """Why a listing is not the product, in words a user can check against the listing: "mẫu khác" for the P42i next to
    the Liberty 4 NC, a part, or which variant. `verdict`: match()'s answer when the caller has it."""
    v = verdict or match(anchor, name, url)
    a, b = attrs(anchor), attrs(name, url)
    if v == "VARIANT":
        if b.used != a.used:
            return "khác biến thể (máy cũ/trưng bày)"
        if b.grey != a.grey:
            return "khác biến thể (hàng xách tay/quốc tế)"
        return "khác biến thể (dung lượng/kích cỡ)"
    if b.accessory and not a.accessory:
        return "phụ kiện/linh kiện, không phải sản phẩm"
    return "mẫu khác, không đúng sản phẩm bạn hỏi"


def exact_variant(anchor: str, name: str, url: str | None = None) -> bool:
    """Stricter than match() == SAME: the other name must also carry every size of the anchor. Used where a price is
    taken as confirmed for this exact variant (retailer pages: a "iPhone 16" offer on a page selling 128/256/512 GB
    is not the 128 GB price)."""
    return match(anchor, name, url) == "SAME" and attrs(anchor).sizes <= attrs(name, url).sizes


def _gb_sizes(name: str) -> set[str]:
    """RAM/storage sizes of a title ("8gb", "128gb", "1tb"), not weights or volumes."""
    return {s for s in attrs(name).sizes if s.endswith(("gb", "tb"))}


def configs_seen(anchor: str, rows: list[dict]) -> list[str]:
    """When the anchor names no RAM/storage, the configurations the matched listings sell that cannot be the same unit
    (neither size set contains the other: 4GB/128GB vs 8GB/128GB; "128GB" alone fits both). Empty when they agree."""
    if _gb_sizes(anchor):
        return []
    sets = {frozenset(s) for r in rows if (s := _gb_sizes(r["name"]))}
    if not any(not (a <= b or b <= a) for a in sets for b in sets):
        return []
    full = [s for s in sets if not any(s < t for t in sets)]  # the most specific ones
    return [config_label(s) for s in sorted(full, key=lambda s: sorted(map(_gb, s)))]


def _gb(size: str) -> float:
    return float(re.match(r"[\d.]+", size).group(0)) * (1024 if size.lower().endswith("tb") else 1)


def config_label(sizes) -> str:
    """{"128gb", "8gb"} -> "8GB/128GB" (RAM first, then storage)."""
    return "/".join(sorted((s.upper() for s in sizes), key=_gb))


def page_is_product(anchor: str, name: str) -> bool:
    """A retailer page's own product is `anchor`, strictly enough to take its price as confirmed: the anchor has a model
    number, every model word of the anchor is in the name, the sub-types agree, and exact_variant holds. The first map
    run of 01/12 without these took "Máy sấy tóc Philips BHD300" and "Máy massage PHILIPS" for "bàn ủi hơi nước
    philips" (only "philips" is a model word there) and "Anker Zolo 10000" for "anker powercore 10000"."""
    if not model_numbers(anchor) or not name:
        return False
    a, words = attrs(anchor), _title_words(name)
    words |= _glued(tokens(re.sub(r"\(.*?\)|\[.*?\]", " ", fold(anchor))), words)  # "4 nc" vs "4NC", as in match()
    if not a.model <= words:
        return False
    kind, other = _product_subtype(anchor), _product_subtype(name)
    return not (kind and other and kind != other) and exact_variant(anchor, name)


NAMED_OVERLAP = 0.6  # share of the page title's words found in the user's name (Claude đề xuất)
NAMED_ANCHOR_SHARE = 0.5  # share of the user's own words found on the page: "bí đao" must be there (Claude đề xuất)
BUNDLE = re.compile(r"\bcombo\b|\s\+\s|\bbo (doi|ba|\d)\b|\bset \d|\bx\s?[2-9]\b")
# Product types of the non-tech names, checked in this order (face wash before milk: "sữa rửa mặt" is not milk).
# The page must be the same type as the user's name when the name has one (final review 01/12: "Sữa rửa mặt bí đao
# Cocoon" passed for a makeup remover). Claude đề xuất, chưa ai duyệt.
CARE_TYPES: list[tuple[str, tuple[str, ...]]] = [
    ("makeup_remover", ("tay trang", "micellar", "cleansing water", "cleansing oil")),
    ("face_wash", ("sua rua mat", "gel rua mat", "rua mat", "cleanser", "face wash", "facial wash")),
    ("toner", ("can bang", "toner", "nuoc hoa hong")),
    ("sunscreen", ("chong nang", "sunscreen", "suncream", "sun cream", "sun serum", "sun gel")),
    ("serum", ("serum", "tinh chat")),
    ("moisturizer", ("kem duong", "duong am", "moistur", "lotion")),
    ("shampoo", ("dau goi", "shampoo")),
    ("conditioner", ("dau xa", "conditioner")),
    ("body_wash", ("sua tam", "body wash")),
    ("lipstick", ("son ", "lipstick", "lip tint")),
    ("mascara", ("mascara",)),
    ("diaper", ("ta quan", "ta dan", "bim ", "diaper")),
    ("detergent", ("nuoc giat", "bot giat", "detergent")),
    ("softener", ("nuoc xa", "softener")),
    ("milk", ("sua bot", "sua tuoi", "sua ", "milk")),
    ("shoes", ("giay", "sneaker", "dep ")),
    ("bag", ("balo", "tui xach", "vali")),
]


def _care_type(text: str) -> str | None:
    folded = f" {fold(text)} "
    return next((kind for kind, keys in CARE_TYPES if any(k in folded for k in keys)), None)


def page_is_named_product(anchor: str, name: str) -> bool:
    """The page's product is `anchor` for a name WITHOUT a model number (cosmetics, groceries, baby care, fashion; the
    open web search of 01/12), where page_is_product always says no. Holds when: the name is not a bundle ("Combo",
    "Bộ đôi", "x2", "+"); the page is the same product type when the user's name has one (CARE_TYPES); every size
    of the anchor is on the page and no other size of that unit (500ml is not 140ml, nor "140ml - 500ml"); numbered
    words are on the page (skin1004, 68 miếng); at least NAMED_OVERLAP of the title's words are in the user's name, so
    another product line of the same brand fails ("Tone-Up Sunscreen" for "Air-Fit Suncream", "Hoa Hồng" for "bí
    đao"); and at least NAMED_ANCHOR_SHARE of the user's words are on the page, so a title without the line ("Nước
    tẩy trang Cocoon 500ml") fails while a title that words the same product differently passes (Khuy's "tẩy sạch
    makeup & giảm dầu" against Pharmacity's "làm sạch sâu và giảm mụn", 01/12)."""
    if not anchor or not name or BUNDLE.search(fold(name)):
        return False
    kind = _care_type(anchor)
    if kind and _care_type(name) != kind:
        return False
    a, b = attrs(anchor), attrs(name)
    if a.accessory != b.accessory or a.tier != b.tier or a.used != b.used or a.grey != b.grey:
        return False
    if not a.sizes <= b.sizes:
        return False
    units = {re.sub(r"[\d.]", "", s) for s in a.sizes}
    if {s for s in b.sizes if re.sub(r"[\d.]", "", s) in units} - a.sizes:
        return False  # "140ml - 500ml": a listing of several sizes shows the smallest one's price
    page_words = set(tokens(re.sub(r"\(.*?\)|\[.*?\]", " ", fold(name)))) | set(tokens(fold(name))) | codes(fold(name))
    numbered = a.digits - set(_word_size_codes(anchor))
    if not numbered <= page_words:
        return False
    anchor_words = set(tokens(fold(anchor)))
    mine, theirs = a.model - numbered, b.model
    if not mine or not theirs:
        return False
    return (len(mine & page_words) / len(mine) >= NAMED_ANCHOR_SHARE
            and len(theirs & anchor_words) / len(theirs) >= NAMED_OVERLAP)


# ---------- data (the "crawled web") ----------

@cache
def _offers() -> list[dict]:
    """The crawled test catalogue (dataset/offers.jsonl). Production ships without it (the team crawls live, 03/12):
    no file, no catalogue, and every product goes through the live search."""
    path = DATASET / "offers.jsonl"
    return [json.loads(l) for l in open(path, encoding="utf-8")] if path.exists() else []


@cache
def all_queries() -> tuple[str, ...]:
    return tuple(sorted({o["query"] for o in _offers()}))


@cache
def _categories() -> dict[str, str]:
    out: dict[str, str] = {}
    for o in _offers():
        out.setdefault(o["query"], o.get("category") or "")
    return out


def category_of(query: str) -> str:
    """The dataset group of a crawled product query ("phone", "audio"...), "" when unknown."""
    return _categories().get(query, "")


def product_count() -> int:
    return len(all_queries())


# a brand's other lines: "bỏ qua Xiaomi" suggested a Poco phone (3200, 01/12). Only lines sold under their own name.
SUB_BRANDS = {"xiaomi": ("poco", "redmi"), "apple": ("beats",), "oppo": ("oneplus",), "vivo": ("iqoo",)}


def with_sub_brands(rejected) -> list[str]:
    """The user's rejections plus the sub-brands of a rejected brand, folded."""
    out = [fold(x).strip() for x in rejected or () if x and x.strip()]
    return list(dict.fromkeys([*out, *(s for x in out for s in SUB_BRANDS.get(x, ()))]))


def rejected_in(text: str, known_queries: list[str] | tuple[str, ...]) -> list[str]:
    """Known product queries (or their brand/model tokens) mentioned in `text`, accent-folded, de-duplicated.

    Output matches what find_alternatives(exclude_queries=...) understands: a full query or a single token.
    """
    folded = fold(text)
    queries = [fold(q) for q in known_queries if q]
    full = list(dict.fromkeys(q for q in queries if q in folded))
    # A token only counts on its own when it is not part of a fully named model:
    # "không thích iphone 15 128gb" rejects that model, not every "iphone" or "128gb".
    covered = {t for q in full for t in q.split()}
    tokens = [t for q in queries for t in q.split()
              if t not in covered and len(t) >= 3 and not t.isdigit() and t not in REJECT_STOPWORDS
              and re.search(rf"\b{re.escape(t)}\b", folded)]
    return list(dict.fromkeys([*full, *tokens]))


@cache
def _reviews() -> dict[int, list[dict]]:
    by: dict[int, list[dict]] = {}
    path = DATASET / "reviews.jsonl"
    for l in (open(path, encoding="utf-8") if path.exists() else ()):  # absent in production, like offers.jsonl
        r = json.loads(l)
        by.setdefault(r["product_id"], []).append(r)
    return by


@cache
def _queries() -> dict[int, str]:
    return {o["query_idx"]: o["query"] for o in _offers()}


# words in STOP that are not a product type (so they can't gate a match): origin, promo, colours, filler
NON_TYPE = set("""chinh hang vn a vna moi 100 nguyen seal cho danh voi va the khong mau new sale tro gia freeship mall official
store shop qua tang kem hop full box sp san pham loai 1 chiec cai bo set combo duoc phien chi tiet lam bh bao hanh thang nam
den xanh dam hong vang bac xam do tim titan nhat sang toi trong suot""".split())


# Words about paying, timing or budget, not about the product. Their numbers ("3 tháng", "dưới 5 triệu") must not be
# read as model numbers: "airpods pro 2 trả sau 3 tháng" asks about "airpods pro 2" (bug seen 01/12: it resolved to
# nothing, so a session on another product answered about that other product).
# Money words must carry a unit: after accent folding "củ" (slang for triệu) equals "cũ" (used), and "max" is a product
# tier ("pro max 256 gb"), so neither may be read as budget (both bugs caught in review on 01/12).
NOT_PRODUCT = re.compile(
    r"\b\d+\s*(thang|ky|tuan|ngay|nam|lan)\b"
    r"|\b(vi tra sau|tra sau|tra gop|tra truoc|tra ngay|tra thang|tien mat|mua dut|lai suat|khong lai)\b"
    r"|\b(duoi|tam|khoang|tren|toi da|it hon|nhieu hon|re hon|dat hon)\s*\d+(?:[.,]\d+)?\s*(tr|trieu|k|nghin|ngan)\b"
    r"|\b\d+(?:[.,]\d+)?\s*(trieu|nghin|ngan)\b|\b\d+(?:[.,]\d+)?tr\b"
    r"|\b(co nen mua|nen mua|duoc khong|the nao|ra sao|bao nhieu|o dau|mua o dau|gia bao nhieu)\b"
)


def glue_units(folded: str) -> str:
    """"256 gb" -> "256gb", so a size is read as a size and not as a model number. Applied to the user's words, link
    words and the crawled product names alike ("macbook air m4 13 inch" must keep matching "13 inch")."""
    return re.sub(r"\b(\d+(?:[.,]\d+)?) (tb|gb|ml|mah|inch|kg|l|w)\b", r"\1\2", folded)


# "vậy thì tìm cho tôi ...", "xem giùm mình ...": the request before the product name. Claude strips it when it reads
# the message; the rule fallback did not (01/12 evening: "vay thi tim cho toi tai nghe soundcore 4nc" matched nothing).
# Read with the accents: folded, "váy tím" is "vậy tìm", "túi" is "tui", "táo" "tao", "tỏi" "tôi", "hồ" "hộ" (review).
REQUEST_LEAD = re.compile(r"^(?:(?:vậy|thế) thì |vậy |rồi |ok |oke )?(?:bạn |bot )?(?:hãy )?"
                          r"(?:(?:tôi|tui|mình|em|tao) )?(?:cần |muốn |định |đang )?"  # "tui cần mua 1 ly giữ nhiệt"
                          r"(?:tìm|xem|kiểm tra|check|mua|so giá)(?: giúp| giùm| hộ| lại)?(?: cho)?"
                          r"(?: tôi| mình| em| tui| tao)?\s+(?:(?:1|một) (?:cái |chiếc |bộ |chai |hộp )?)?")


def product_words(text: str) -> str:
    """The product part of a chat message (accent-folded): the request words before it, payment, timing and budget
    phrases removed, sizes glued."""
    asked = REQUEST_LEAD.sub("", unicodedata.normalize("NFC", (text or "").lower()).strip())
    return glue_units(re.sub(r"\s+", " ", NOT_PRODUCT.sub(" ", fold(asked))).strip())


def resolve(text: str) -> str | None:
    """Map a user product name or link onto a crawled query (MVP: 150 products); retries "iphone15" as "iphone 15"."""
    if not re.search(r"https?://", text):
        text = product_words(text)
    q = _resolve(text)
    if q is None and not re.search(r"https?://", text):
        # "trả sau 3 tháng": 3 is a duration, not a model number, and would veto "airpods pro 2"
        base = re.sub(r"\b\d+\s*(thang|ky|tuan|ngay)\b", " ", fold(text))
        split = re.sub(r"\b([a-z]{2,})(\d)", r"\1 \2", base)  # glued brand+number: iphone15, wh1000xm5 (not 1000xm5)
        for retry in dict.fromkeys((base, split)):
            if retry != fold(text) and (q := _resolve(retry)):
                break
    return q


def _resolve(text: str) -> str | None:
    tiki_id = re.search(r"tiki\.vn/\S*?-p(\d+)\.html", text)
    for o in _offers():
        if (o.get("url") and o["url"].split("?")[0] in text) or (tiki_id and o["source"] == "tiki" and str(o["id"]) == tiki_id.group(1)):
            return resolve(o["name"])  # the listing's own name, not the search it happened to show up in
    m = re.search(r"https?://\S+", text)
    # a Shopee slug arrives percent-encoded ("%C4%90i%E1%BB%87n-tho%E1%BA%A1i-Apple-iPhone-16-128GB"): decode it first,
    # else no word of the link is readable (real retest 01/12: the Apple Flagship Store iPhone 16 link resolved to none)
    src = re.sub(r"[-/_.]", " ", fold(unquote(m.group(0)))) if m else fold(text)
    all_words = set(tokens(glue_units(src))) - {"https", "http", "www", "vn", "com", "html"}
    user_kind = _product_subtype(src)
    # category words ("tai nghe", "noi chien") don't identify a product, so they never count toward a match...
    words = all_words - STOP
    user_type = all_words & STOP - NON_TYPE
    def model_key(ws):  # model numbers (not sizes, not long ids) + tier and edition words must agree
        return ({w for w in ws if any(c.isdigit() for c in w) and not SIZE.fullmatch(w) and not (w.isdigit() and len(w) >= 5)},
                {w for w in ws if w in TIERS or w in SUFFIX})
    ud, ut = model_key(words)
    best, score = None, 0.0
    for q in _queries().values():
        qa = set(tokens(glue_units(fold(q))))
        qt = qa - STOP
        qd, qtier = model_key(qt)
        if (ud and qd != ud) or qtier != ut:
            continue
        q_type = qa & STOP - NON_TYPE
        if user_type and q_type and not user_type & q_type:  # ...but they do rule out the wrong kind of product
            continue
        # same idea with the product sub-types: "nồi chiên không dầu xiaomi" is a fryer and must not become the phone
        # "xiaomi 15t" (real retest 01/12), even though that query has no type word of its own
        if user_kind and (q_kind := _product_subtype(q)) and q_kind != user_kind:
            continue
        s = len(qt & words) / len(qt | words) if words else 0
        if qt <= words:
            s += 1
        if s > score:
            best, score = q, s
    return best if score >= 0.4 else None


def suggest(text: str, k: int = 3) -> list[str]:
    """Closest crawled products for a query we could not resolve (shared words, model numbers first).

    Arguments:
    -----------
    text: str
        The user's product words.
    k: int
        How many suggestions to return.

    Returns:
    -------
    list[str]
        Up to k crawled query strings, best first; empty when nothing shares a meaningful word.
    """
    text = product_words(re.sub(r"[-/_.]", " ", unquote(text)) if re.search(r"https?://", text) else text)
    words = {w for w in tokens(text) if w not in STOP}
    scored = []
    for q in set(_queries().values()):
        q_tokens = set(tokens(glue_units(fold(q))))
        common = words & q_tokens
        named = [w for w in common if len(w) >= 4 and not any(c.isdigit() for c in w)]  # "iphone", "sony"; not "lg", "14"
        kind = (set(tokens(text)) & q_tokens & STOP) - NON_TYPE  # "noi com dien", "kem chong nang"
        if named or len(kind) >= 2:
            scored.append((len(named) * 2 + len(kind) + sum(1 for w in common if any(c.isdigit() for c in w)), q))
    return [q for _, q in sorted(scored, key=lambda x: (-x[0], x[1]))[:k]]


def crawl(query: str) -> dict:
    """Return candidate offers, raw reviews, per-source status, and product category.

    Arguments:
    -----------
    query: str
        Canonical product query string.

    Returns:
    -------
    dict
        Crawled payload containing query, category, offers, reviews, sources, and fetched_at.
    """
    # [01]: Filter valid priced offers and matching Tiki reviews from in-memory dataset
    offers = [o for o in _offers() if o["query"] == query and o.get("price")]
    reviews = [r for o in offers if o["source"] == "tiki" for r in _reviews().get(o["id"], [])]
    sources = Counter(o["source"] for o in offers)

    # [02]: Expose product category so finance rules can apply envelopes and essential exemptions
    category = offers[0].get("category") if offers else None

    return {
        "query": query,
        "category": category,
        "offers": offers,
        "reviews": reviews,
        "sources": {s: {"status": "ok", "n": sources.get(s, 0)} for s in ("tiki", "nguyenkim", "websosanh")}
        | {"shopee": {"status": "blocked_use_reference_price"}, "lazada": {"status": "blocked_captcha"}},
        "fetched_at": max((o["fetched_at"] for o in offers), default=None),
    }

# ---------- seller + review trust ----------

OFFICIAL = {"Tiki Trading", "Nguyễn Kim", "nguyenkim.com", "thegioididong.com", "dienmayxanh.com", "cellphones.com.vn", "fptshop.com.vn",
            "hoanghamobile.com", "mediamart.vn", "phongvu.vn", "hasaki.vn", "bachhoaxanh.com", "pharmacity.vn",
            "dienmaycholon.com", "viettelstore.vn", "didongviet.vn", "topzone.vn", "nhathuoclongchau.com.vn", "guardian.com.vn"}


# "Anker Official Store", "Xiaomi Flagship Store": the shop name says it is the brand's own store
BRAND_STORE = re.compile(r"^(?P<brand>[a-z0-9][a-z0-9 &+.-]{0,30}?)\s+(official|flagship)\b(\s+(store|shop|mall))?\s*$")
# kinds of goods in a shop name: "<kind> Official Store" names no brand (review of 01/12 evening)
SHOP_KIND = re.compile(r"\b(dong ho|tai nghe|dien thoai|phu kien|my pham|thoi trang|giay|dep|tui xach|gia dung|do choi"
                       r"|nuoc hoa|chong on|loa|may tinh|laptop|camera|thuc pham|sua|cong nghe|dien may|hang hieu"
                       r"|quan ao|balo|kinh mat|gaming)\b")


def brand_store(o: dict) -> bool:
    """The shop is named "<brand> Official Store" (or Flagship) and the listing is that brand's product. Lazada search
    cards carry no LazMall badge, so "Anker Official Store" at 1.490.000đ ranked under a Shopee Mall reseller at
    2.399.200đ for the same Soundcore Liberty 4 NC (Khuy's retest 01/12 evening). A generic name ("Tai Nghe Official
    Store") names no brand; the shop's brand must be in the listing's own name. Rule picked by Claude, not yet checked
    by Khuy."""
    m = BRAND_STORE.match(fold(o.get("seller") or "").strip())
    if not m:
        return False
    brand = [w for w in tokens(m.group("brand")) if w not in STOP]
    if SHOP_KIND.search(m.group("brand")):  # "Đồng Hồ Official Store", "Tai Nghe Chống Ồn Official": a kind, no brand
        return False
    return bool(brand) and set(brand) <= set(tokens(o.get("name") or ""))


def is_official(o: dict) -> bool:
    return o.get("seller") in OFFICIAL or bool(o.get("official")) or brand_store(o)


def is_low_outlier(price: float, median: float, official: bool) -> bool:
    return price < LOW_PRICE_ANY * median or (price < LOW_PRICE_UNOFFICIAL * median and not official)


def seller_tier(official: bool, trust: int) -> int:
    """2 = official store, 1 = trusted seller, 0 = unknown; ranks before price."""
    return 2 if official else (1 if trust >= TRUSTED_SELLER else 0)


def seller_trust(o: dict) -> int:
    s = 30
    if is_official(o):
        s += 40
    if o.get("authentic"):
        s += 15
    if o.get("reviewed_tier") == "B":
        s += 15  # a seller checked offline for this category (retail/sellers.py, 01/12): trusted, not official
    if (o.get("rating") or 0) >= 4.5 and (o.get("review_count") or 0) >= 20:
        s += 10
    if o.get("price_is_reference"):
        s -= 10  # price seen via an aggregator, not confirmed on the seller's page
    return max(0, min(100, s))


def trust_reasons(o: dict) -> list[str]:
    """The signals behind seller_trust, in words, so the user sees why a seller ranks where it does."""
    out = []
    if o.get("seller") in OFFICIAL:
        out.append(f"{o['seller']} nằm trong danh sách chuỗi và gian hàng chính hãng của bot")
    elif o.get("official"):
        out.append(f"{evidence.source_vi(o.get('source'))} gắn huy hiệu gian hàng chính hãng")
    elif brand_store(o):
        out.append(f"tên shop “{o['seller']}” là gian hàng mang tên hãng của sản phẩm; bot đọc tin trên trang tìm kiếm "
                   f"{evidence.source_vi(o.get('source'))}, nơi không ghi huy hiệu, nên chưa thấy huy hiệu chính hãng")
    if o.get("authentic"):
        out.append(f"{evidence.source_vi(o.get('source'))} ghi sản phẩm là hàng chính hãng")
    if o.get("reviewed_tier") == "B":
        out.append(f"{evidence.source_vi(o.get('source'))} đã được kiểm trước cho nhóm hàng này (pháp nhân, điều "
                   "khoản, robots.txt), bậc B: nơi bán có tiếng, chưa thấy hãng xác nhận")
    if (o.get("rating") or 0) >= 4.5 and (o.get("review_count") or 0) >= 20:
        out.append(f"tin bán được {evidence.star(o['rating'])} trên {o['review_count']} đánh giá")
    elif o.get("rating") and o.get("review_count"):
        out.append(f"tin bán được {evidence.star(o['rating'])} trên {o['review_count']} đánh giá (chưa đủ mức 4,5★ / "
                   "20 đánh giá)")
    # shop signals read on Shopee / Lazada product pages by momo-price-service: shown as evidence, not scored (yet)
    if o.get("seller_rating_text"):
        out.append(f"Lazada ghi điểm đánh giá shop {o['seller_rating_text']}")
    if o.get("seller_response_rate"):
        out.append(f"{evidence.source_vi(o.get('source'))} ghi tỉ lệ phản hồi của shop {o['seller_response_rate']}")
    if o.get("seller_joined"):
        out.append(f"shop tham gia {o['seller_joined']}")
    if o.get("sold") and isinstance(o["sold"], str):
        out.append(o["sold"][:1].lower() + o["sold"][1:])
    if o.get("price_is_reference"):
        out.append("giá chỉ thấy qua trang so sánh, chưa thấy trên trang của nơi bán")
    if not o.get("seller"):
        out.append("tin trên trang tìm kiếm, bot chưa mở trang sản phẩm nên chưa có tên shop")
    return out or ["bot chưa đọc được dấu hiệu nào về nơi bán này"]


PROMO = re.compile(r"tra cong|tuyen (ctv|cong tac)|nhom zalo|inbox|ket ban|\b0\d{9}\b|kiem tien|link (o|trong) bio"
                   # ads posted as reviews, added 01/12 (Khuy asked to filter junk reviews): all 8 hits in
                   # dataset/reviews.jsonl are ads (Vietlott jackpot x4, "phụ tùng ... sỉ lẻ", "mình bán giấy ...",
                   # shop hashtags, a link)
                   r"|\bsi le\b|\bban si\b|\bgia si\b|jackpot|vietlott|kich hoat tai khoan|^\W*minh ban\b|\bzalo\b"
                   r"|fanpage|https?://|www\.|(#\w+\W+){3}")
# A buyer saying the goods were fake, used or came without warranty. Matched on the accented text: folded, "hàng giả"
# (fake) and "hàng giao" (delivery) are both "hang gia", "hàng cũ" starts "hàng cũng". Only reviews of 3★ or less count
# (a 5★ "không phải hàng giả đâu" is praise). Added 01/12 at Khuy's request: shown at the chosen seller, not a gate.
SELLER_RED_FLAG = re.compile(
    r"(?<!chống )hàng (giả|nhái|fake|dựng)\b|\bfake\b|\bhang (nhai|fake)\b|không (phải )?(hàng )?chính hãng"
    r"|\bkhong (phai )?(hang )?chinh hang\b|(không|ko|k)\s+(nhận|cho|được)\s+bảo hành|từ chối bảo hành"
    r"|bảo hành (kém|tệ|lâu|chậm|khó)|không (có )?(hóa đơn|hoá đơn|phiếu bảo hành|tem chính hãng)\b|bóc seal"
    r"|seal (bị )?(rách|bóc)|hàng (đã )?qua sử dụng|hàng cũ\b|máy cũ\b|hàng tân trang|hàng (làm|dựng) lại", re.I)
# Warranty the seller writes in the listing title ("Bảo hành chính hãng 24 tháng", "[BH 6 th]", "1 đổi 1 trong 30
# ngày"): the seller's claim, not checked. The retailer pages (retail.py) give the page's own text instead.
WARRANTY = re.compile(r"\b(?:bao hanh|bh)\s*(?:chinh hang\s*)?(?:dien tu\s*)?:?\s*(\d{1,2})\s*(thang|th|t|nam)\b")
EXCHANGE = re.compile(r"\b(?:1|mot) doi (?:1|mot)\s*(?:trong\s*)?(\d{1,3})\s*ngay\b")


def warranty_in_title(name: str | None) -> str | None:
    """"bảo hành 12 tháng", "1 đổi 1 trong 30 ngày" or both, read from a listing title; None if the title says nothing."""
    f = fold(name or "")
    parts = []
    if m := WARRANTY.search(f):
        parts.append(f"bảo hành {m.group(1)} {'năm' if m.group(2) == 'nam' else 'tháng'}")
    if m := EXCHANGE.search(f):
        parts.append(f"1 đổi 1 trong {m.group(1)} ngày")
    return ", ".join(parts) or None


def seller_red_flags(reviews: list[dict]) -> list[dict]:
    """Reviews (3★ or less, not ads) saying the goods were fake, used or had no warranty, newest wording kept."""
    return [r for r in reviews if (r.get("rating") or 5) <= 3 and SELLER_RED_FLAG.search((r.get("content") or "").lower())
            and review_label(r) != "SUSPICIOUS"]
LOGISTICS = set("""giao hang nhanh dong goi ship shipper tiki shop can than ok oke tot dep rat san pham hai long chat luong tuyet voi cam on
nhe lam qua va duoc da nhan mua lan nay nua se ung ho tiep chinh hao em minh ban cho co khong k ko roi thi la cua nhu gia re hop ly
hoan tien tra doi cskh don ngay han su dung date het tre cham het tai sao vay ma nhung con van moi den lien he xu ly giai quyet the
voucher sale khuyen mai mot hai 1 2 3 4 5 sao dung thu chua biet ben thoi gian tuan thang ok van chuyen boc bubble hop thung""".split())


def _whole_words(pattern: str) -> re.Pattern:
    """Compile `a|b (c|d)|e` so each top-level alternative matches whole words only.

    Before 01/12 the alternatives matched inside words: "hong" (hỏng) hit twice in "không", "hop" in "hợp lý", "app" in
    "apple", so a complaint about Tiki's return process counted as a product complaint. Labeled set (dev, the rules
    were tuned on it): review label accuracy 0.853 -> 0.860, low-info reviews read as informative 15 -> 8."""
    alts, depth, cur = [], 0, ""
    for ch in pattern:
        depth += (ch == "(") - (ch == ")")
        if ch == "|" and depth == 0:
            alts.append(cur)
            cur = ""
        else:
            cur += ch
    return re.compile("|".join(rf"\b(?:{a})\b" for a in alts + [cur]))


SERVICE = _whole_words(r"giao|ship|van chuyen|dong goi|cskh|doi tra|hoan tien|don hang|tiki|shop|xu ly|giai quyet|lien he"
                       r"|buu|nhan hang|tre|cham|du kien|goi qua|bao bi|hop|thung|khieu nai|tong dai|nhan vien|app")
PRODUCT = _whole_words(r"su dung|dung (tot|on|thu|duoc)|pin|am thanh|mui|vi|ben|loi|hong|nong|em|mem|size|vua|chat lieu"
                       r"|mau sac|man hinh|hieu qua|da|thom|ngot|bass|ket noi|sac|nau|chin|xay|hut|lanh|on ao|nhe|nang"
                       r"|kich thuoc|tem|xuat xu|han su dung|date|han dung|chinh hang|phu kien|chac chan|cung cap|khong co")


# what is wrong with the item or what state it came in: a review naming one says something about the product however
# much it also talks about the delivery (v2 labels, REVIEW_SCORER_VERSION)
# words that fold to something common are left out: "rè" and "rẻ" (re), "bể" and "bé" (be), "rõ", "nút", "vỏ", "méo" and
# "mèo", "hỏng" and "hông", "cũ" and "cứ" (so "cũ" only after the thing that is old)
DEFECT = _whole_words(r"(hop|may|hang|san pham|tai nghe|dien thoai|rat|bi|da) cu|da qua su dung|da kich hoat|kich hoat roi"
                      r"|am moc|moc|tray|xuoc|mop|fake|hang gia|hang nhai|khac mo ta|khong giong (hinh|mo ta)|thieu"
                      r"|het han|qua han|khong len nguon|khong sac duoc|chai pin|mat seal|khong (con )?seal|refurb"
                      r"|tan trang|o vang|bi loi|bi hong")
SCORER = REVIEW_SCORER_VERSION  # a module value, so review-diff can compare both


def review_label(r: dict, dup_in_product: int = 1) -> str:
    """TRUSTED_INFORMATIVE / LOW_INFO / SUSPICIOUS (weights in WEIGHT)."""
    f = fold(r.get("content") or "")
    t = tokens(f)
    if PROMO.search(f) or (dup_in_product >= 3 and len(t) < 12):
        return "SUSPICIOUS"
    if SCORER == "v2" and DEFECT.search(f) and len(t) >= 3:
        return "TRUSTED_INFORMATIVE"
    svc, prd = len(SERVICE.findall(f)), len(PRODUCT.findall(f))
    if len(t) < 6 or len(set(t) - LOGISTICS) < 5 or (svc >= 2 and svc > 2 * prd):
        return "LOW_INFO"
    return "TRUSTED_INFORMATIVE"

WEIGHT = {"TRUSTED_INFORMATIVE": 1.0, "LOW_INFO": 0.25, "SUSPICIOUS": 0.0}
BAYESIAN_PRIOR_M = 5.0
BAYESIAN_PRIOR_C = 4.0

def review_labels(reviews: list[dict]) -> list[tuple[dict, str]]:
    """Reviews with identical non-empty text per product dropped, each with its review_label."""
    norm = lambda r: " ".join(tokens(r.get("content") or ""))
    dup = Counter((r["product_id"], norm(r)) for r in reviews if norm(r))
    seen_texts: set[tuple[int, str]] = set()
    deduped: list[dict] = []
    for r in reviews:
        key = (r["product_id"], norm(r))
        if key[1] and key in seen_texts:
            continue
        if key[1]:
            seen_texts.add(key)
        deduped.append(r)

    return [(r, review_label(r, dup.get((r["product_id"], norm(r)), 1))) for r in deduped]


def _cut(text: str, n: int) -> str:
    return text if len(text) <= n else text[:n].rstrip() + "…"


def _review_day(v) -> str | None:
    """created_at as YYYY-MM-DD: Tiki gives epoch seconds, other sites an ISO string."""
    if isinstance(v, (int, float)) or (isinstance(v, str) and v.isdigit()):
        return datetime.fromtimestamp(int(v)).date().isoformat()
    return v[:10] if isinstance(v, str) and len(v) >= 10 else None


def review_list(reviews: list[dict], url_by_id: dict) -> list[dict]:
    """Every review the score was computed from, newest first, for the web to show and filter (never sent to Claude):
    the user can read the 1★ ones and open the listing to check a quote is real (01/12)."""
    labeled = sorted(review_labels(reviews), key=lambda rl: str(_review_day(rl[0].get("created_at")) or ""),
                     reverse=True)
    return [{"rating": r["rating"], "quote": _cut(r.get("content") or "", REVIEW_QUOTE_MAX), "label": label,
             "source": r.get("source"), "date": _review_day(r.get("created_at")),
             "purchased": r.get("purchased") in (True, "True", "true", 1), "url": url_by_id.get(r["product_id"])}
            for r, label in [rl for rl in labeled if (rl[0].get("content") or "").strip()][:REVIEW_LIST_MAX]]


def review_summary(reviews: list[dict]) -> dict:
    """Summarize deduplicated reviews with capped low-info influence and Bayesian smoothing.

    Arguments:
    -----------
    reviews: list[dict]
        Raw review records for candidate Tiki listings.

    Returns:
    -------
    dict
        Counts by label, raw/weighted/smoothed averages, trusted_n, and sample quotes.
    """
    if not reviews:
        return {"n": 0, "trusted_n": 0}
    # [01]: Deduplicate and label, then cap total weight of LOW_INFO so volume cannot drown trusted reviews
    labeled = review_labels(reviews)
    deduped = [r for r, _ in labeled]
    counts = dict(Counter(l for _, l in labeled))
    trusted_n = counts.get("TRUSTED_INFORMATIVE", 0)
    low_info_n = counts.get("LOW_INFO", 0)
    low_weight = WEIGHT["LOW_INFO"]
    if low_info_n > 0:
        max_low_total_weight = max(1.0, float(trusted_n))
        low_weight = min(WEIGHT["LOW_INFO"], max_low_total_weight / low_info_n)

    weighted_pairs = [
        (r["rating"], 1.0 if l == "TRUSTED_INFORMATIVE" else (low_weight if l == "LOW_INFO" else 0.0))
        for r, l in labeled
    ]
    wsum = sum(w for _, w in weighted_pairs)
    weighted_sum = sum(rating * w for rating, w in weighted_pairs)

    # [03]: Apply Bayesian shrinkage when sample size is small so 1 review never scores 5.0 stars
    smoothed_avg = (
        round((BAYESIAN_PRIOR_M * BAYESIAN_PRIOR_C + weighted_sum) / (BAYESIAN_PRIOR_M + wsum), 2)
        if wsum > 0
        else None
    )

    complaints = [r for r, l in labeled if l == "TRUSTED_INFORMATIVE" and r["rating"] <= 2]
    praise = [r for r, l in labeled if l == "TRUSTED_INFORMATIVE" and r["rating"] >= 4]
    return {
        "n": len(deduped),
        "trusted_n": trusted_n,
        "effective_n": round(wsum, 1),
        "raw_avg": round(statistics.mean(r["rating"] for r in deduped), 2),
        "weighted_avg": smoothed_avg,
        "insufficient_trusted": trusted_n < REVIEW_MIN_TRUSTED,
        "labels": counts,
        "complaints": [_quote(r) for r in complaints[:3]],
        "praise": [_quote(r) for r in praise[:2]],
    }


def _quote(r: dict) -> dict:
    return {"rating": r["rating"], "quote": (r["content"] or "")[:180], "review_id": r.get("review_id"),
            **({"source": r["source"]} if r.get("source") else {})}
# ---------- recommendation ----------

@dataclass
class Card:
    verdict: str  # MUA_NGAY / MUA_CHO_KHAC / CHO / KHONG_MUA / CHUA_DU_DU_LIEU
    query: str
    best: dict | None = None
    offers: list[dict] = field(default_factory=list)
    excluded: list[dict] = field(default_factory=list)
    reviews: dict = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)
    caveats: list[str] = field(default_factory=list)
    confidence: str = "thấp"
    coverage: dict = field(default_factory=dict)
    steps: list[dict] = field(default_factory=list)  # evidence trail, see evidence.py
    missing: list[str] = field(default_factory=list)  # evidence the verdict still lacks, in words
    next_checks: list[str] = field(default_factory=list)  # what the user can check before paying, one per gap
    review_list: list[dict] = field(default_factory=list)  # shop.review_list, for the web only
    # how far the chosen price can be trusted: high (read on the seller's page and cross-checked), medium, or unverified
    # (only a seller abroad lists it: 02/12, an RTX 5090 at 438.552.000đ on Gmarket Korea; @taichinh then computes no
    # shortfall from it)
    price_confidence: str = "medium"
    display: str | None = None  # the chosen listing's title, tidy and accented; `query` stays the folded search key


def _vnd(x) -> str:
    return f"{int(x):,}đ".replace(",", ".")


def _stop(card: Card, failed_key: str, reason: str) -> Card:
    """A gate failed: no later check runs and the verdict stays "Chưa đủ dữ liệu"."""
    card.reasons.append(reason)
    card.missing.append(reason)
    evidence.skip_after(card.steps, failed_key)
    card.steps.append(evidence.verdict_step(VERDICT_VI[card.verdict], None, [], [reason]))  # no data, no confidence
    return card


def market_ids(url: str | None) -> tuple[str, ...] | None:
    """The shop and item ids in a Shopee link (slug form "...-i.<shop>.<item>" or "/product/<shop>/<item>"), or the item
    id of a Lazada link ("-i<item>"); None for anything else. Two links to one listing can differ in every other part."""
    m = re.search(r"shopee\.vn/(?:\S*?-i\.(\d+)\.(\d+)|product/(\d+)/(\d+))", url or "")
    if m:
        return ("shopee", m.group(1) or m.group(3), m.group(2) or m.group(4))
    m = re.search(r"lazada\.vn/\S*?-i(\d+)", url or "")
    return ("lazada", m.group(1)) if m else None


def linked_offer(offers: list[dict], url: str | None) -> dict | None:
    """The offer the user's link points at (same page link, same Tiki product id, same Shopee/Lazada item), or None."""
    if not url:
        return None
    tiki_id = re.search(r"tiki\.vn/\S*?-p(\d+)\.html", url)
    ids = market_ids(url)
    return next((o for o in offers if (o.get("url") and o["url"].split("?")[0] in url)
                 or (tiki_id and o.get("source") == "tiki" and str(o.get("id")) == tiki_id.group(1))
                 or (ids and market_ids(o.get("url")) == ids)), None)


def _caveats(data: dict, best: dict, junk: list[dict]) -> list[str]:
    """Caveats derived from the data actually used (sources that gave nothing, how the price was read)."""
    out = []
    if junk:
        r = min(junk, key=lambda r: r["price"])
        out.append(f"Có nơi rẻ {_vnd(r['price'])} ({r['seller']}), thấp bất thường so với mặt bằng; nguy cơ hàng giả, "
                   "cũ hoặc phụ kiện nên đã loại.")
    # site by site: a paused or blocked site was not read, which is not the same as "no listing" (real retest 01/12)
    gaps = [g for s, v in data["sources"].items() if (g := evidence.source_gap_vi(s, v))]
    if gaps:
        out.append("; ".join(gaps) + ".")
    stale = [f"{evidence.source_vi(s)} (đọc lúc {t:%H:%M %d/%m})" for s, v in data["sources"].items()
             if v.get("status") == "stale" and (t := evidence.parse_time(v.get("stale_from")))]
    if stale:
        out.append(f"Giá {', '.join(stale)} là bản đọc trước đó, có thể đã đổi.")
    out.append("Giá chưa gồm phí ship và mã giảm giá; kiểm lại trên trang bán trước khi trả tiền.")
    out.append("Chưa có lịch sử giá nên bot không kết luận “nên chờ sale”.")
    return out


GROUP_VI = {2: "nơi bán chính hãng", 1: "nơi bán uy tín", 0: "nơi bán chưa xác minh"}
REVIEW_SOURCES = ("tiki", "shopee", "lazada")  # the only sources whose reviews the bot reads


# Shopee shops seen listing a product abnormally cheap, kept 24 hours in this process: the price service does not
# return the same listings every time (real test 01/12: at 11:22 the 4.980.000đ washer of shop 1895658971 was in the
# answer and its 6.497.857đ copy was set aside; at 12:35 the cheap one was gone and the copy became the best price).
# {(query, shop id): {"price": the abnormal price, "at": ISO time}}
FLAGGED_SHOPS: dict[tuple[str, str], dict] = {}
FLAG_TTL_S = 24 * 3600


def _flagged_shops(query: str) -> dict[str, dict]:
    now = time.time()
    for k in [k for k, v in FLAGGED_SHOPS.items() if now - v["ts"] > FLAG_TTL_S]:
        del FLAGGED_SHOPS[k]
    return {s: v for (q, s), v in FLAGGED_SHOPS.items() if q == query}


def shopee_shop(url: str | None) -> str | None:
    ids = market_ids(url)
    return ids[1] if ids and ids[0] == "shopee" else None


# sellers abroad, by name or link: a price there is not a Vietnamese market price (Gmarket Korea's 438.552.000đ RTX 5090,
# 02/12). ponytail: the marketplaces seen in websosanh rows; add one when a real row shows it
CROSS_BORDER = re.compile(r"gmarket|ebay|amazon|aliexpress|taobao|1688|rakuten|coupang|\bkorea\b|\bjapan\b|\bnhat ban\b"
                          r"|\bhan quoc\b|\bglobal store\b|\bquoc te\b")


def is_cross_border(r: dict) -> bool:
    return bool(CROSS_BORDER.search(fold(f"{r.get('seller') or ''} {r.get('url') or ''}")))


def recommend(data: dict, user_offer_url: str | None = None, link_warning: bool = False,
              guessed_model: bool = False) -> Card:
    """Run the evidence-gated checks on one product's crawled data and return the decision card.

    Order: sources -> match -> price -> seller -> reviews -> verdict. A check with no usable evidence stops the chain
    ("Chưa đủ dữ liệu"). "Mua ngay" needs every check passed; otherwise the card says "Cần kiểm thêm" and lists what is
    missing in `card.missing`. Each check leaves one step in `card.steps` (evidence.py).
    link_warning: linkcheck found scam signs in the user's link (yellow); the card then never tells them to open it.
    guessed_model: the user named no model and the bot picked this product itself; the card cannot say "Mua ngay".
    """
    q = data["query"]
    card = Card(verdict="CHUA_DU_DU_LIEU", query=q, coverage=data["sources"])

    # [01]: Sources: any priced offer at all?
    card.steps.append(evidence.sources_step(data))
    if not data["offers"]:
        return _stop(card, "sources", "Chưa nguồn nào có tin bán cho món này.")

    # [02]: Match: exact product and variant only, then drop abnormally cheap listings
    rows = []
    for o in data["offers"]:
        rows.append({**{k: o.get(k) for k in ("id", "source", "name", "price", "url", "price_is_reference",
                                              "rating", "review_count", "fetched_at", "price_from", "warranty",
                                              "stock")},
                     # a Shopee/Lazada search card has no shop name: say so instead of printing None
                     "seller": o.get("seller") or f"shop chưa rõ tên trên {evidence.source_vi(o.get('source'))}",
                     # momo-price-service marks accessories by the first words ("phu kien ..."): a second opinion
                     # that can only take a listing out, never put one in
                     "match": "DIFFERENT" if str(o.get("match_hint") or "").startswith("phu kien")
                     else match(q, o["name"], o.get("url")),
                     "trust": seller_trust(o), "official": is_official(o), "reasons": trust_reasons(o)})
    same = [r for r in rows if r["match"] == "SAME"]
    # near misses first (variants, then the titles sharing most of the asked model words): the listings a user may
    # have seen and ask about ("shop 1.690.000đ", 01/12 evening), not screen protectors; each with its link
    asked = attrs(q).model
    near = lambda r: (r["match"] != "VARIANT", -len(asked & _title_words(r["name"])))  # noqa: E731
    card.excluded = [{"name": r["name"], "seller": r["seller"], "price": r["price"], "url": r.get("url"),
                      "why": why_excluded(q, r["name"], r.get("url"), r["match"])}
                     for r in sorted((r for r in rows if r["match"] != "SAME"), key=near)][:6]
    junk = []
    for _ in range(3):  # junk listings drag the median down; re-flag against the median of what's left
        rest = [r for r in same if r not in junk]
        if not rest:
            break
        med = statistics.median(r["price"] for r in rest)
        for r in rest:
            # official store 30-50% under median = a deal; under 50% = almost always a refill/accessory mis-match
            r["price_flag"] = ("thấp bất thường" if is_low_outlier(r["price"], med, r["official"])
                               else ("cao bất thường" if r["price"] > 1.6 * med else None))
        new = [r for r in rest if r["price_flag"] == "thấp bất thường"]
        if not new:
            break
        junk += new
    # A Shopee shop that lists this product abnormally cheap is not trusted for its other listings of it either (real
    # retest 01/12: the shop whose 4.980.000đ washer was excluded also had a 6.497.857đ copy, exactly half the list
    # price with no sales, and that copy became the "best price"). Keyed by the shop id in the link; official stores
    # are exempt, since their junk row is usually a mis-matched accessory, not a copycat.
    now_iso = datetime.now().isoformat(timespec="minutes")
    for r in junk:  # remembered for later answers of this product, which may no longer carry the cheap listing
        if not r["official"] and (k := shopee_shop(r.get("url"))):
            FLAGGED_SHOPS[(q, k)] = {"price": r["price"], "at": now_iso, "ts": time.time()}
    earlier = _flagged_shops(q)
    same_shop = [r for r in same if r not in junk and not r["official"] and shopee_shop(r.get("url")) in earlier]
    for r in same_shop:
        r["price_flag"] = "cùng shop với tin giá thấp bất thường"
        seen = earlier[shopee_shop(r.get("url"))]
        r["flag_note"] = f"shop này rao {_vnd(seen['price'])} lúc {seen['at'][11:16]} {seen['at'][8:10]}/{seen['at'][5:7]}"
    card.excluded = ([{"name": r["name"], "seller": r["seller"], "price": r["price"], "url": r.get("url"),
                       "why": "giá thấp bất thường (nghi hàng giả/phụ kiện/cũ)"} for r in junk]
                     + [{"name": r["name"], "seller": r["seller"], "price": r["price"], "url": r.get("url"),
                         "why": f"cùng shop với một tin giá thấp bất thường ({r['flag_note']})"} for r in same_shop]
                     + card.excluded)
    junk += same_shop
    same = [r for r in same if r not in junk]
    # a price read long before the freshest one cannot decide the card (Sony WF-1000XM5 01/12: Tiki's 29/11 price won
    # "best" next to rows read minutes ago); it takes the unconfirmed path. The witness is a row that stayed in `same`,
    # not one the bot excluded. Rows are copies, so nothing leaks.
    cut = datetime.now() - timedelta(hours=PRICE_MAX_AGE_H)
    fresh = [seller_tier(r["official"], r["trust"]) for r in same
             if (t := evidence.parse_time(r.get("fetched_at"))) and t >= cut]
    for r in same:  # old only when a fresh row at the same or a higher seller tier can stand in for it (Khoa 01/12)
        t = evidence.parse_time(r.get("fetched_at"))
        r["price_stale"] = bool(t and t < cut and any(f >= seller_tier(r["official"], r["trust"]) for f in fresh))
    card.steps.append(evidence.match_step(q, rows, same, junk))
    if not same:
        reason = ("Chỉ thấy tin bán giá thấp bất thường, không có nơi bán đáng tin." if junk
                  else "Không tìm thấy nơi bán nào khớp đúng sản phẩm và biến thể.")
        # the trusted retailers looked at, page by page (01/12: the reply for "iphone 12 mini" named only Shopee and
        # Lazada, so the user could not tell that CellphoneS said out of stock and MediaMart's page was gone)
        # what the listings were and what the user can do (01/12 evening: "iphone 12 mini 128gb" found 104 cases and
        # no chain selling it new; with nothing here Claude advised typing the colour, which changes nothing)
        # (a charger or a case asked for is itself an accessory: then such listings are no sign of anything)
        parts = 0 if attrs(q).accessory else sum(1 for r in rows if attrs(r["name"], r.get("url")).accessory)
        if parts and parts >= 0.8 * len(rows):
            reason += f" {parts}/{len(rows)} tin trên sàn là phụ kiện (ốp lưng, kính, dây...), không phải sản phẩm."
        if seen := evidence.retail_checked_vi(data.get("sources", {}).get("retail")):
            reason += f" Trang các chuỗi bán lẻ uy tín: {seen}."
        sites = ((data.get("sources", {}).get("retail") or {}).get("sites") or {}).values()
        if sites and all(st.split(" ")[0] in ("out_of_stock", "no_page", "no_product", "http_404") for st in sites):
            card.next_checks.append("Các chuỗi lớn đã xem đều hết hàng hoặc không có trang bán: mẫu này có thể không "
                                    "còn bán mới, bạn cân nhắc một mẫu mới hơn cùng dòng")
        variants = sum(1 for r in rows if r["match"] == "VARIANT")
        if variants:
            card.next_checks.append(f"Có {variants} tin khác biến thể (máy cũ, xách tay hoặc khác dung lượng): nếu bạn "
                                    "chấp nhận, nói rõ (ví dụ thêm “cũ”) để bot so riêng nhóm đó")
        card.next_checks.append("Nếu bạn đã thấy một tin bán cụ thể, dán link để bot kiểm đúng tin đó")
        return _stop(card, "match", reason)

    # [03]: Price: most trusted seller group first, then the cheapest; a price read on the seller's own page wins
    # when it is within OTHER_SHOP_SAVING of the cheapest (a comparison-site price may be stale or a wrong match)
    med = statistics.median(r["price"] for r in same)
    pool = [r for r in same if not r["price_flag"]] or same
    # a seller abroad never sets the price while one in Vietnam sells it (import fees, conversion, a different market)
    pool = [r for r in pool if not is_cross_border(r)] or pool
    tier = lambda r: seller_tier(r["official"], r["trust"])
    top = [r for r in pool if tier(r) == max(tier(x) for x in pool)]
    cheapest = min(top, key=lambda r: r["price"])
    confirmed = min((r for r in top if not evidence.unconfirmed(r)), key=lambda r: r["price"], default=None)
    best = confirmed if confirmed and confirmed["price"] <= cheapest["price"] * (1 + OTHER_SHOP_SAVING) else cheapest
    other = confirmed if best is not confirmed else (cheapest if cheapest is not best else None)
    group = GROUP_VI[tier(best)]  # `other` comes from the same group, so "thấp nhất" is only true within it
    # a confirmed price below the chosen group's, at a less trusted seller: shown, never chosen (real retest 01/12:
    # "lowest confirmed price 22.990.000đ" was false next to a confirmed 21.990.000đ Shopee row)
    ref = min((r["price"] for r in (best, other) if r is not None and not evidence.unconfirmed(r)),
              default=best["price"])
    lower = min((r for r in pool if tier(r) < tier(best) and not evidence.unconfirmed(r) and r["price"] < ref),
                key=lambda r: (r["price"], -tier(r)), default=None)  # same price: the more trusted seller
    card.best = best
    card.display = display_name(best["name"]) or best["name"]  # "" for a title that is only tags
    cheapest_per_seller = {}
    for r in sorted(same, key=lambda r: r["price"]):  # unnamed shops are not one seller: key them by their link
        cheapest_per_seller.setdefault(r["seller"] if not r["seller"].startswith("shop chưa rõ tên") else r["url"], r)
    card.offers = list(cheapest_per_seller.values())[:8]
    card.steps.append(evidence.price_step(best, same, other, group, lower, GROUP_VI[tier(lower)] if lower else None))

    # [04]: Seller, with what buyers said about this seller (any of its listings in the data: a fake or no-warranty
    # complaint is about the shop, whatever it sold) and the warranty the bot could read
    if not best.get("warranty") and (w := warranty_in_title(best["name"])):
        best["warranty"] = {"text": w, "from": "người bán ghi trong tiêu đề tin bán, bot chưa kiểm"}
    shop_key = (lambda o: shopee_shop(o.get("url"))) if best["seller"].startswith("shop chưa rõ tên") else \
        (lambda o: o.get("seller"))
    seller_ids = {str(o.get("id")) for o in data["offers"] if o.get("id") is not None and shop_key(o) == shop_key(best)
                  and shop_key(best)}
    flags = seller_red_flags([r for r in data["reviews"] if str(r.get("product_id")) in seller_ids])
    card.steps.append(evidence.seller_step(best, best["reasons"], tier(best), [_quote(r) for r in flags]))

    # [05]: Reviews of the matched listings only (accessory, variant and junk listings say nothing about this product)
    src_by_id = {r["id"]: r["source"] for r in same if r.get("id") is not None}
    reviews = [{**r, "source": r.get("source") or src_by_id[r["product_id"]]} for r in data["reviews"]
               if r.get("product_id") in src_by_id]
    # where the reviews came from: the bot reads reviews on Tiki, Shopee and Lazada only (never on websosanh, Nguyễn
    # Kim or the retailers' pages), so "no review" means "none on the listings it can read" (real retest 01/12)
    readable = Counter(r["source"] for r in same if r["source"] in REVIEW_SOURCES)
    read_from = {s: {"reviews": sum(1 for r in reviews if r["source"] == s), "listings": n} for s, n in readable.items()}
    rv = card.reviews = review_summary(reviews)
    card.review_list = review_list(reviews, {r["id"]: r.get("url") for r in same if r.get("id") is not None})
    # the platform's own rating of the matched listings, over all their reviews: a second, independent source
    rated = [r for r in same if r.get("rating") and r.get("review_count")]
    plat_n = sum(r["review_count"] for r in rated)
    platform = (round(sum(r["rating"] * r["review_count"] for r in rated) / plat_n, 2), plat_n) if plat_n else None
    sample_off = bool(rv.get("n") and platform and platform[1] >= REVIEW_SAMPLE_MIN_RATIO * rv["n"]
                      and abs(rv["raw_avg"] - platform[0]) >= REVIEW_SAMPLE_GAP)
    rv["sample_disagrees_with_platform"] = sample_off  # room.py: no rating or quotes for Claude when True
    card.steps.append(evidence.reviews_step(rv, sum(n for n in readable.values()), len(data["reviews"]) - len(reviews),
                                            platform, sample_off, read_from))

    # [06]: Verdict from the gates
    price_confirmed = not evidence.unconfirmed(best)
    cross_checked = evidence.seller_count(same) >= 2  # one seller's price has nothing to be compared with
    abroad = is_cross_border(best)
    price_ok = price_confirmed and cross_checked and not abroad
    card.price_confidence = "unverified" if abroad else "high" if price_ok else "medium"
    if abroad:
        card.missing.append(f"giá chỉ thấy ở nơi bán nước ngoài ({best['seller']}), chưa có giá bán trong nước để đối chiếu")
    seller_ok = tier(best) >= 1
    enough_reviews = (rv.get("trusted_n", 0) >= REVIEW_MIN_TRUSTED and rv.get("weighted_avg") is not None
                      and not sample_off)
    quality_ok = enough_reviews and rv["weighted_avg"] >= REVIEW_GOOD_AVG
    # The user's own link: compared only when it is the same product; otherwise the card says why it was set aside
    linked = linked_offer(rows, user_offer_url)
    linked_junk = linked is not None and linked in junk
    mine = linked if linked is not None and linked in same else None
    better = None
    if mine is not None or linked_junk:
        better = min((r for r in pool if not evidence.unconfirmed(r) and tier(r) >= 1 and r is not linked),
                     key=lambda r: (-tier(r), r["price"]), default=None)

    basis = [f"{len(same)} tin bán khớp đúng sản phẩm, giá giữa {_vnd(med)}"]
    if user_offer_url and link_warning:
        # real retest 01/12: for "shopee-sale.vn/iphone-16-128gb" the card said "open the link you sent" right after
        # the link check flagged it as a fake Shopee site
        card.missing.append("link bạn gửi có dấu hiệu lừa đảo (xem bước Soi link), nên bot không mở và không so giá "
                            "với link đó")
        card.next_checks.append("Đừng mua hay nhập thông tin qua link bạn gửi; tìm món này trong ứng dụng hoặc trang "
                                "chính thức của sàn")
    elif user_offer_url and linked is None:
        card.missing.append("chưa có dữ liệu của chính tin bán trong link bạn gửi (shop, giá), nên chưa so được link "
                            "đó với nơi khác")
        card.next_checks.append("Mở link bạn gửi, so shop và giá ở đó với nơi bot gợi ý bên dưới")
    elif linked is not None and mine is None:
        why = ("cùng shop với một tin giá thấp bất thường" if linked.get("price_flag") == "cùng shop với tin giá thấp "
               "bất thường" else
               "giá thấp bất thường so với các tin khớp đúng, nguy cơ hàng giả, cũ hoặc phụ kiện" if linked_junk else
               "khác biến thể (cũ, xách tay hoặc khác dung lượng)" if linked["match"] == "VARIANT" else
               "là sản phẩm khác hoặc phụ kiện")
        card.reasons.append(f"Tin trong link bạn gửi ({linked['seller']}, {_vnd(linked['price'])}) không được tính "
                            f"vì {why}.")
    if not price_confirmed:
        card.missing.append(f"giá {_vnd(best['price'])} {evidence.price_read_vi(best)}" if best.get("price_stale") else
                            f"giá chỉ thấy qua trang so sánh {evidence.source_vi(best.get('source'))}, chưa thấy trên "
                            "trang của nơi bán")
        card.next_checks.append(f"Mở trang {best['seller']} xem giá {_vnd(best['price'])} còn đúng không"
                                + (f"; nếu không, giá đã xác nhận thấp nhất trong nhóm {group} là "
                                   f"{_vnd(other['price'])} tại {other['seller']}"
                                   if other is not None and not evidence.unconfirmed(other) else ""))
    else:
        if not cross_checked:
            card.missing.append("chỉ thấy 1 nơi bán khớp đúng sản phẩm, chưa đối chiếu được giá với nơi khác")
        basis.append(f"giá {_vnd(best['price'])} đọc {evidence.price_read_vi(best)}"
                     + ("" if best.get("price_from") == "search_card" else f" ({best['seller']})"))
    if not seller_ok:
        card.missing.append(f"{best['seller']} chưa có dấu hiệu là nơi bán chính hãng hay uy tín")
        card.next_checks.append("Xem shop có huy hiệu chính hãng (Mall, LazMall, Tiki Trading) và chính sách đổi trả "
                                "trước khi trả tiền")
    else:
        basis.append(f"{best['seller']} là nơi bán {'chính hãng' if tier(best) == 2 else 'uy tín'} "
                     f"({best['reasons'][0]})")
    configs = configs_seen(q, same)
    if configs:
        # the user named no RAM/storage and the listings sell several (01/12: "samsung galaxy a17" was "Mua ngay" at
        # 5.120.000đ for the 4GB/128GB unit, next to 8GB/128GB pages at 6.790.000-7.490.000đ)
        chosen = config_label(_gb_sizes(best["name"])) or "không ghi cấu hình"
        card.missing.append(f"các tin bán ghi nhiều cấu hình khác nhau ({', '.join(configs)}); giá chọn là của bản "
                            f"{chosen}")
        card.next_checks.append(f"Chọn cấu hình rồi hỏi lại kèm dung lượng, ví dụ “{q} {configs[-1].lower()}”")
    if sample_off:
        card.missing.append(f"{rv['n']} đánh giá bot đọc ({evidence.star(rv['raw_avg'])} thô) lệch xa điểm chung "
                            f"của sàn ({evidence.star(platform[0])} trên {platform[1]} đánh giá), nên chưa kết luận "
                            "được chất lượng")
        card.next_checks.append("Lọc đánh giá 1-2 sao trên trang bán xem họ chê sản phẩm hay chê giao hàng, đổi trả")
    elif not enough_reviews:
        card.missing.append(f"mới có {rv.get('trusted_n', 0)}/{REVIEW_MIN_TRUSTED} đánh giá có nội dung về đúng "
                            "sản phẩm này")
        card.next_checks.append("Đọc vài đánh giá nói về chính sản phẩm (dùng thực tế, hàng thật hay giả, lỗi gặp "
                                "phải) trên trang bán, bỏ qua các câu chỉ khen giao nhanh")
    elif not quality_ok and rv["weighted_avg"] >= REVIEW_BAD_AVG:
        card.missing.append(f"điểm đánh giá sau khi lọc {evidence.star(rv['weighted_avg'])}, chưa tới "
                            f"{evidence.star(REVIEW_GOOD_AVG)}")
        card.next_checks.append("Đọc các đánh giá chê trong thẻ để xem lỗi đó có quan trọng với bạn không")
    if enough_reviews:
        basis.append(f"{rv['trusted_n']} đánh giá có nội dung, {evidence.star(rv['weighted_avg'])} sau khi lọc")
    # Khuy 01/12: a buyer's fake / used / no-warranty complaint at the chosen seller blocks "Mua ngay" (counter-evidence);
    # the warranty itself is shown only ("chỉ hiển thị, không chặn")
    if flags:
        card.missing.append(f"có {len(flags)} đánh giá từ 3★ trở xuống nói hàng giả, hàng cũ hoặc thiếu bảo hành ở "
                            f"{best['seller']}")
        card.next_checks.append(f"Đọc {len(flags)} đánh giá chê hàng giả hoặc bảo hành ở {best['seller']} (trích ở bước "
                                "Độ tin nơi bán) trước khi trả tiền")
    # Khuy 01/12: a model the bot picked itself (the user named none) never reaches "Mua ngay"
    if guessed_model:
        card.missing.append(f"bạn chưa nói số model; bot đang xem mẫu “{q}”, mẫu cùng hãng, cùng loại có trong dữ liệu")
        card.next_checks.append("Gõ lại tên kèm số model nếu đây không phải mẫu bạn định mua")
    if not best.get("warranty"):
        card.next_checks.append("Hỏi rõ bảo hành trước khi trả tiền: bao lâu, bảo hành ở hãng hay ở shop, có cần giữ "
                                "hóa đơn không")

    if enough_reviews and rv["weighted_avg"] < REVIEW_BAD_AVG:
        card.verdict = "KHONG_MUA"
        card.reasons.append(f"Điểm đánh giá sau khi lọc chỉ {evidence.star(rv['weighted_avg'])} (thô "
                            f"{evidence.star(rv['raw_avg'])}) trên {rv['trusted_n']} đánh giá có nội dung.")
    elif better is not None and (linked_junk or better["price"] < (1 - OTHER_SHOP_SAVING) * mine["price"]
                                 or mine["trust"] < OTHER_SHOP_TRUST <= better["trust"]):
        card.verdict = "MUA_CHO_KHAC"
        if not linked_junk:  # a junk link already has its reason above
            card.reasons.append(f"Link bạn gửi {_vnd(mine['price'])} ({mine['seller']}); {better['seller']} bán "
                                f"{_vnd(better['price'])}.")
        card.reasons.append(f"Nên mua ở {better['seller']}: {_vnd(better['price'])}, giá đọc trên trang của nơi bán.")
        basis.append(f"so với link bạn gửi: {linked['seller']} {_vnd(linked['price'])}")
    elif price_ok and seller_ok and quality_ok and not card.missing:
        card.verdict = "MUA_NGAY"
    else:
        card.verdict = "CAN_KIEM_THEM"
        card.reasons.append("Cần kiểm thêm: " + "; ".join(card.missing) + ".")

    # "nơi đáng tin" only for a seller that is one (real retest 01/12: an unverified Shopee shop was called that)
    lead = (("Giá duy nhất thấy được" if len(same) == 1 else "Giá thấp nhất ở nơi bán duy nhất thấy được")
            if not cross_checked else
            f"Giá tốt nhất ở {group}" if tier(best) >= 1 else f"Giá thấp nhất tìm được ({group})")
    card.reasons.append(f"{lead}: {_vnd(best['price'])} tại {best['seller']}"
                        + ((f" (giá {evidence.price_read_vi(best)})" if best.get("price_stale") else
                            f" (thấy qua {evidence.source_vi(best.get('source'))}, cần xác nhận trên trang bán)")
                           if not price_confirmed else "") + ".")
    if other is not None and evidence.unconfirmed(other):
        card.reasons.append(f"{other['seller']}: {_vnd(other['price'])} ({evidence.price_read_vi(other)})."
                            if other.get("price_stale") and not other.get("price_is_reference") else
                            f"{other['seller']} báo {_vnd(other['price'])} qua {evidence.source_vi(other.get('source'))}, "
                            "chưa xác nhận trên trang bán.")
    elif other is not None:
        card.reasons.append(f"Giá đã xác nhận thấp nhất trong nhóm {group}: {_vnd(other['price'])} tại "
                            f"{other['seller']}.")
    if lower is not None:
        card.reasons.append(f"Có giá đã xác nhận rẻ hơn ở {GROUP_VI[tier(lower)]}: {_vnd(lower['price'])} tại "
                            f"{lower['seller']}; bot không chọn vì nơi bán kém tin cậy hơn.")
    card.reasons.append(f"{len(same)} tin bán khớp đúng sản phẩm; giá giữa {_vnd(med)}.")
    if enough_reviews:
        low = rv["labels"].get("LOW_INFO", 0) + rv["labels"].get("SUSPICIOUS", 0)
        card.reasons.append(f"Đánh giá: {rv['n']} cái ({rv['trusted_n']} có nội dung, giảm trọng số {low} cái), "
                            f"còn {evidence.star(rv['weighted_avg'])} sau khi lọc.")
    card.caveats = _caveats(data, best, junk)
    if lower is not None and lower["price"] <= (1 - LOWER_PRICE_NOTE) * best["price"]:
        card.caveats.insert(0, f"Có tin rẻ hơn {_vnd(lower['price'])} tại {lower['seller']} "
                               f"({GROUP_VI[tier(lower)]}), thấp hơn giá chọn "
                               f"{round(100 * (1 - lower['price'] / best['price']))}%; bot chọn {group} trước nên "
                               "không lấy giá này, bạn có thể tự xem tin đó.")
    if flags:
        card.caveats.insert(0, f"Có {len(flags)} đánh giá từ 3★ trở xuống nói hàng giả, hàng cũ hoặc thiếu bảo hành ở "
                               f"{best['seller']}.")

    # [07]: Confidence follows the evidence: confirmed prices from 2+ places and 5+ content reviews for "cao"
    n_conf = len({r["seller"] for r in same if not evidence.unconfirmed(r)})
    if price_ok and seller_ok and n_conf >= 2 and enough_reviews and rv["trusted_n"] >= 5:
        card.confidence = "cao"
    elif price_ok and (len(same) >= 2 or enough_reviews):
        card.confidence = "trung bình"
    else:
        card.confidence = "thấp"
    card.steps.append(evidence.verdict_step(VERDICT_VI[card.verdict], card.confidence, basis, card.missing))
    return card

# Ordered from specific sub-types to broader ones so earbuds never match speakers
SUBTYPE_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("earbuds", ("airpods", "buds", "wf-", "in-ear", "nhet tai", "true wireless")),
    ("speaker", ("loa ", " loa", "speaker", "flip", "charge", "emberton", "ult field", "nest mini")),
    ("headphone", ("wh-", "q30", "major", "tune ", "hyperx", "razer", "chup tai", "tai nghe")),
    ("phone", ("iphone", "galaxy s", "galaxy a", "galaxy z", "redmi note", "xiaomi 15t", "oppo ", "dien thoai")),
    ("tablet", ("ipad", "galaxy tab", "xiaomi pad", "kindle")),
    ("laptop", ("macbook", "vivobook", "ideapad", "inspiron", "hp 15s", "tuf gaming", "loq ")),
    ("monitor", ("man hinh", "ultragear")),
    ("keyboard", ("ban phim",)),
    ("mouse", ("chuot ", "mx master")),
    ("watch", ("watch", "smart band", "forerunner", "dong ho")),
    ("fryer", ("noi chien",)),
    ("vacuum", ("hut bui",)),
    ("air_purifier", ("loc khong khi",)),
    ("water_purifier", ("loc nuoc",)),
    ("cooker", ("noi com",)),
    ("iron", ("ban ui",)),
    ("hair_dryer", ("say toc",)),
    ("blender", ("xay sinh to",)),
    ("kettle", ("am sieu toc",)),
    ("camera", ("camera ",)),
    ("fan", ("quat ",)),
    ("pan", ("chao ",)),
    # beauty / grocery / fashion: without these "mẫu rẻ hơn" after "sữa rửa mặt cerave" listed a toner and a mascara
    # (bug seen 01/12: an unknown sub-type let every product of the category through)
    ("cleanser", ("rua mat", "cleanser", "cleansing")),
    ("makeup_remover", ("tay trang", "micellar")),
    ("sunscreen", ("chong nang", "sunscreen")),
    ("toner", ("toner", "hoa hong")),
    ("serum", ("serum", "niacinamide", " bha ", "tinh chat")),
    ("moisturizer", ("kem duong",)),
    ("shampoo", ("dau goi",)),
    ("lipstick", (" son ", " tint ")),
    ("mascara", ("mascara",)),
    ("diaper", (" ta ", " bim ")),
    ("detergent", ("nuoc giat",)),
    ("softener", ("xa vai",)),
    ("adult_milk", ("ensure", "anlene", "glucerna")),
    ("formula_milk", ("sua bot", "similac", "meiji")),
    ("fresh_milk", ("sua tuoi", "vinamilk", "true milk")),
    ("toothbrush", ("ban chai",)),
    ("thermometer", ("nhiet ke",)),
    ("omega3", ("omega",)),
    ("shoes", ("giay ", "crocs", "sneaker")),  # not "dep": "đẹp" folds to it
    ("backpack", ("balo",)),
    ("controller", ("tay cam",)),
    ("router", ("router", "deco ")),
]

# a listing that is not one normal unit: its price does not compare with a single product's
NOT_ONE_UNIT = re.compile(r"\b(combo|mini|bo doi|bo \d|set|sample|tester|chiet|minisize|mua \d tang \d)\b")


def sold_count(text: str | None) -> int:
    """"300k+ sold", "Đã bán 1,4k", "2 Sold" -> 300000, 1400, 2 (0 when unknown)."""
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(k|tr|m)?\b", fold(text or ""))
    if not m:
        return 0
    return int(float(m.group(1).replace(",", ".")) * {"k": 1_000, "tr": 1_000_000, "m": 1_000_000}.get(m.group(2), 1))


def display_name(name: str, width: int = 80) -> str:
    """A listing title as a short readable name: "Tai Nghe Bluetooth Anker soundcore R60i NC, Chống Ồn 52dB" from
    "[BH 18th] Tai Nghe ... | Hires Audio | ANC 52dB". The "rẻ hơn" list showed the folded search words instead,
    lowercase and cut mid-word ("tai nghe choi game lenovo le208 tai nghe bluetooth do tre th", 01/12 evening)."""
    cleaned = re.sub(r"\s+", " ", re.sub(r"\[.*?\]|\(.*?\)|【.*?】", " ", name or "")).strip()
    # the first piece that names a product: "[Chính Hãng] - Tai nghe ...", "Anker | Tai nghe ...", "Galaxy AI - Điện
    # thoại ..." put a label or a brand first (review of 01/12 evening: "" and "Anker" came out)
    pieces = [re.sub(r"^[^\wÀ-ỹ]+", "", p).strip() for p in re.split(r"\s?[-|–]\s|\s\|", cleaned)]
    s = next((p for p in pieces if len(p.split()) >= 3), max(pieces, key=len, default="")) or cleaned
    if len(s) > width:
        s = s[:width].rsplit(" ", 1)[0]
    s = s.rstrip(" ,;:-|–.")
    return s[:1].upper() + s[1:]


# How the earpieces sit: an ear-hook or over-ear set is no swap for in-ear buds, whatever their type words say
# ("Tai nghe bluetooth không dây BYZ S500 Móc không nhét tai" was offered for ANC earbuds, 01/12 evening). Only words
# that state the form count; a plain "tai nghe" says nothing.
AUDIO_FORMS = [
    ("open_ear", ("moc tai", "mac tai", "khong nhet tai", "open ear", "truyen xuong", "kep tai")),
    ("over_ear", ("chup tai", "over ear", "on ear", "headphone", "wh-", "choang dau")),
    ("earbuds", ("nhet tai", "true wireless", "tws", "earbud", "in ear", "airpods", "buds", "wf-", "liberty")),
]
ANC = re.compile(r"chong on|\banc\b|khu (tieng )?on|giam (tieng )?on|noise cancel")
CONNECTIVITY = {"bluetooth", "wireless", "wifi"}  # "tai nghe bluetooth" needs "tai nghe", not the word bluetooth


GENERIC_BRANDS = {"oem", "no brand", "nobrand", "khong thuong hieu", "khac", "other", "none"}


@cache
def _known_brands() -> list[tuple[str, str]]:
    """Brands written on dataset listings, as (folded, as written), longest first so "la roche-posay" beats "la"."""
    seen: dict[str, str] = {}
    for o in _offers():
        b = (o.get("brand") or "").strip()
        if len(fold(b)) >= 3 and fold(b) not in GENERIC_BRANDS:
            seen.setdefault(fold(b), b)
    return sorted(seen.items(), key=lambda kv: -len(kv[0]))


def brand_of(text: str, type_words: set[str] | frozenset = frozenset(), brand: str | None = None) -> str:
    """The brand for the web's "Bỏ qua <brand>" chip, or "" when unsure (no chip beats "Bỏ qua Op").

    Order: the listing's brand field; a brand known from dataset listings found in the title; else a title word that
    looks like a name, all caps or capitals inside ("GOOJODOQ" -> "Goojodoq", "CeraVe"). Plain words are not guessed:
    in titles they are mostly product types ("Ốp", "Máy Sấy", "Serum"). On 169 dataset listings with a brand, the
    first-non-type-word rule got 38 right, this one 107 with 20 left blank (01/12 evening)."""
    # the field only when the title shows it: 826 of 2.945 dataset rows name a brand their title does not, and the chip
    # then named a brand the user could not see on any suggested item (02/12)
    if (b := (brand or "").strip()) and fold(b) not in GENERIC_BRANDS and fold(b) in fold(text):
        return b
    title = re.sub(r"\[.*?\]|\(.*?\)|【.*?】", " ", text)
    folded = fold(title)
    for fb, shown in _known_brands():
        if re.search(rf"(?<![a-z0-9]){re.escape(fb)}(?![a-z0-9])", folded):
            return shown
    for w in (w.strip(".,-–/+|") for w in title.split()):
        f = fold(w)
        if len(f) < 3 or any(c.isdigit() for c in f) or f in STOP or f in NON_TYPE or f in type_words:
            continue
        if w.isupper():
            return w.title()
        if any(c.isupper() for c in w[1:]):
            return w
    return ""


SIZE_MIN_SHARE = 0.6  # a "cheaper" bottle holds at least 60% of the current one (picked by Claude 01/12, not checked)


def _volumes(sizes: set[str]) -> list[tuple[str, float]]:
    """Volumes and weights of a size set, in ml or g: {"500ml", "1l"} -> [("ml", 500), ("ml", 1000)]."""
    out = []
    for s in sizes:
        if m := re.fullmatch(r"([\d.]+)(ml|l|g|kg)", s):
            n, u = float(m.group(1)), m.group(2)
            out.append(("ml", n * 1000) if u == "l" else ("g", n * 1000) if u == "kg" else (u, n))
    return out


def _size_ok(current: list[tuple[str, float]], other: list[tuple[str, float]]) -> bool:
    """A listing that sells several sizes ("95ml 400ml", "500ml / 850ml": the price is the small one's) or a much
    smaller bottle is no cheaper same product (real "rẻ hơn" for the Cocoon 500ml on 3201, 01/12 evening)."""
    if len({u for u, _ in other}) < len(other):
        return False
    return not (len(current) == 1 and len(other) == 1 and current[0][0] == other[0][0]
                and other[0][1] < SIZE_MIN_SHARE * current[0][1])


def audio_form(text: str) -> str | None:
    folded = f" {fold(text)} "
    return next((form for form, words in AUDIO_FORMS if any(w in folded for w in words)), None)


# Names a seller uses for the same kind (folded). A listing counts when its title has every word of the type phrase or of
# one of these: "card đồ họa" titles often read "VGA ..." or "Card màn hình ..." (02/12). Recall only: which listings are
# the same product, and which are parts, is still match() and the filters below. ponytail: a few kinds seen in tests and
# real chats; add a group when a real search misses one.
TYPE_SYNONYMS = [
    ("card do hoa", "card man hinh", "vga"),
    ("tai nghe", "headphone", "earphone", "earbuds"),
    ("dien thoai", "smartphone"),
    ("laptop", "may tinh xach tay", "notebook"),
    ("sua rua mat", "cleanser"),
    ("kem chong nang", "sunscreen"),
    ("noi chien khong dau", "air fryer"),
]


def type_words(type_phrase: str) -> list[set[str]]:
    """The word sets a listing title may carry for `type_phrase`: its own, then each synonym with the rest of the phrase
    ("tai nghe chống ồn" -> {tai, nghe, chong, on}, {headphone, chong, on}, ...)."""
    base = " ".join(t for t in tokens(fold(type_phrase)) if t not in CONNECTIVITY)
    out = [set(base.split())]
    for group in TYPE_SYNONYMS:
        head = next((g for g in group if base == g or base.startswith(g + " ")), None)
        if head:
            rest = base[len(head):]
            out += [set((alt + rest).split()) for alt in group if alt != head]
    return [w for w in out if w]


SINGLE_PACK = re.compile(r"\b(1|mot)\s*\w+$|\ble\b")
MULTI_PACK = re.compile(r"\b(thung|loc|combo|set|bo|si)\b|\b([2-9]|\d{2,})\s*(chai|lon|goi|hop|tui|cai|chiec|vi|cuon|tuyp)\b")


def units_in(name: str) -> tuple[int, str]:
    """How many units a pack listing holds ("Thùng 24 Chai ..." -> (24, "chai")), or (0, "") when it does not say."""
    f = fold(name)
    m = re.search(r"\b(\d{1,3})\s*(chai|lon|goi|hop|tui|vi|cuon)\b", f) or re.search(
        r"\b(?:thung|loc|combo|set)\s*(\d{1,3})\s*(chai|lon|goi|hop|tui)?\b", f)
    if not m or int(m.group(1)) < 2:
        return 0, ""
    return int(m.group(1)), m.group(2) or "đơn vị"


def pack_ok(name: str, pack: str | None) -> bool:
    """The listing is the pack the user asked for: "1 chai" keeps single bottles (no "thùng 24", "lốc 6", "combo 2",
    "24 chai"); "thùng 24" keeps cartons of 24. No pack asked: every listing."""
    if not pack:
        return True
    f, p = fold(name), fold(pack)
    if SINGLE_PACK.search(p):
        return not MULTI_PACK.search(f)
    m = re.search(r"\b(thung|loc|combo|set|hop)\b\s*(\d+)?|(\d+)\s*(chai|lon|goi|hop|tui)", p)
    if not m:
        return True
    unit, n = m.group(1) or m.group(4), m.group(2) or m.group(3)
    return unit in tokens(f) and (not n or n in tokens(f))


def cheaper_same_type(rows: list[dict], type_phrase: str, current_query: str, cap: int,
                      exclude: list[str] | tuple = (), limit: int = 3, current_name: str = "",
                      current_price: int | None = None, floor: float | None = None, sizes: bool = True) -> list[dict]:
    """Rows of a live type search ("sữa rửa mặt" on Shopee and Lazada) that are a cheaper, different product of the
    same type. Code decides, not the model: the name carries every word of the type (connectivity words aside), the
    price is at most `cap` and at least ALT_CHEAPER_MIN_SHARE of the current price, one normal unit (no combo / mini),
    no part or used unit, the same sub-type and earpiece form and, when the current product cancels noise, noise
    cancelling too; an official store or ALT_MIN_SOLD sales; not the current product, not rejected.
    Ranked official store first, then most sold (search rows carry no review count), then cheaper; one per brand.
    `current_name`: the chosen listing's own title, which names the sub-type and features better than the query."""
    need = set(tokens(fold(type_phrase))) - CONNECTIVITY
    needs = type_words(type_phrase)  # the phrase's own words, or a synonym's
    rejected = [set(tokens(x)) for x in with_sub_brands(exclude)]
    if floor is None:  # `floor`: the caller's own lower bound (a GPU line search, room._cheaper_live)
        floor = ALT_CHEAPER_MIN_SHARE * min(cap, current_price or cap)  # a wallet cap under the price lowers the band
    here = f"{current_name} {current_query}"
    kind, form = _product_subtype(current_name) or _product_subtype(current_query), audio_form(here)
    anc = bool(ANC.search(fold(here)))
    part = attrs(current_query).accessory  # "rẻ hơn" for a charger lists chargers (review of 01/12 evening)
    volume = _volumes(attrs(current_name).sizes or attrs(current_query).sizes)
    pool = []
    for o in rows:
        name, p = fold(o.get("name") or ""), o.get("price") or 0
        words, a = set(tokens(name)), attrs(o.get("name") or "", o.get("url"))
        other_kind, other_form = _product_subtype(name), audio_form(name)
        if (not need or not any(n <= words for n in needs) or not floor <= p <= cap or NOT_ONE_UNIT.search(name)
                or a.accessory != part or a.used or any(r and r <= words for r in rejected)
                or (sizes and not _size_ok(volume, _volumes(a.sizes)))
                # "tai nghe" alone reads as a headphone: among earphones the form decides, not that word
                or (kind and other_kind and kind != other_kind and {kind, other_kind} - {"earbuds", "headphone"})
                or (form and other_form and form != other_form) or (anc and not ANC.search(name))
                or not (is_official(o) or sold_count(o.get("sold")) >= ALT_MIN_SOLD)
                or match(current_query, o["name"], o.get("url")) != "DIFFERENT"):
            continue
        pool.append(o)
    # the kind as one phrase in the title first: "ly bã mía" (a cup made of bagasse) has the words of "ly nước mía" but
    # is another thing (02/12)
    phrase = " ".join(tokens(fold(type_phrase)))
    pool.sort(key=lambda o: (phrase not in " ".join(tokens(fold(o["name"]))), -int(is_official(o)),
                             -sold_count(o.get("sold")), o["price"]))
    out, seen = [], set()
    for o in pool:
        # ponytail: brand = first 2 non-type words of the title (search rows have no brand field); a real brand list if
        # the same brand still shows twice
        key = tuple([w for w in tokens(fold(re.sub(r"\[.*?\]|【.*?】", " ", o["name"]))) if w not in need | STOP][:2])
        if key in seen:
            continue
        seen.add(key)
        out.append({"query": display_name(o["name"]) or o["name"], "name": o["name"], "brand": brand_of(o["name"], need, o.get("brand")),
                    "seller": o.get("seller") or str(o.get("source", "")).capitalize(), "price": o["price"],
                    "url": o.get("url"), "official": is_official(o), "price_is_reference": False,
                    "sold": o.get("sold")})
        if len(out) == limit:
            break
    return out


def _product_subtype(text: str) -> str | None:
    """Infer fine-grained product sub-type from folded product name/query.

    Arguments:
    -----------
    text: str
        Product query or listing title.

    Returns:
    -------
    str | None
        Sub-type identifier (e.g. "earbuds", "headphone", "speaker"), or None if unknown.
    """
    folded = f" {fold(text)} "
    for subtype, keywords in SUBTYPE_RULES:
        if any(kw in folded for kw in keywords):
            return subtype
    return None

def find_alternatives(
    category: str | None,
    max_budget: int,
    current_product: str = "",
    reference_name: str = "",
    limit: int = 3,
    min_budget_ratio: float = 0.5,
    prefer_cheapest: bool = False,
    exclude_queries: list[str] | set[str] | None = None,
) -> list[dict]:
    """
    Find alternative products in the same category that fit within max_budget.

    Arguments:
    -----------
    category: str | None
        Product category from crawl output (e.g. "audio", "phone").
    max_budget: int
        Maximum affordable budget in VND from the finance agent.
    current_product: str
        Canonical query string of the product currently being evaluated.
    reference_name: str
        Listing title of the current product for product-type keyword alignment.
    limit: int
        Maximum number of alternative products to return.
    min_budget_ratio: float
        Ratio w.r.t max_budget that will be considered min_budget
    prefer_cheapest: bool
        If True, sort cheapest candidates first; otherwise pick closest below max_budget.
    exclude_queries: list[str] | set[str] | None
        Queries or brand tokens rejected by the user in working memory.

    Returns:
    -------
    list[dict]
        Up to `limit` matched alternatives in [min_budget_ratio * max_budget, max_budget], or [] if none fit.
    """
    # [01]: Early exit if category or positive budget is missing
    if not category or max_budget <= 0:
        return []

    min_budget = int(min_budget_ratio * max_budget)

    def kind(query: str, name: str):
        """The query decides the type (a cleanser listing filed under "serum l'oreal" is still the serum product); the
        listing name only when the query says nothing; then the query's type words ("nuoc mam" vs "nuoc giat")."""
        return (_product_subtype(query) or _product_subtype(name)
                or frozenset(set(tokens(fold(query))) & STOP - NON_TYPE) or None)

    current_subtype = kind(current_product, reference_name)
    if current_subtype is None:  # type unknown: no alternative beats one of the wrong kind
        return []
    current_form = audio_form(f"{reference_name} {current_product}")  # earbuds never get an over-ear set (01/12)
    excluded_tokens = with_sub_brands(exclude_queries)

    # [02]: Group same-category offers by canonical query, enforcing matching sub-type and exclusions
    grouped: dict[str, list[dict]] = {}
    for offer in _offers():
        if offer.get("category") != category or not offer.get("price"):
            continue
        candidate_query = offer["query"]
        if candidate_query == current_product:
            continue
        folded_candidate = fold(candidate_query)
        if any(
            folded_candidate == ex or ex in folded_candidate.split()
            for ex in excluded_tokens
        ):
            continue
        if kind(candidate_query, offer["name"]) != current_subtype:
            continue
        if current_form and (form := audio_form(offer["name"])) and form != current_form:
            continue
        if match(candidate_query, offer["name"], offer.get("url")) != "SAME":
            continue
        grouped.setdefault(candidate_query, []).append(offer)
    
    # [03]: Pick one reliable representative offer per candidate product and filter outliers
    candidates: list[dict] = []
    for candidate_query, candidate_offers in grouped.items():
        median_price = statistics.median(offer["price"] for offer in candidate_offers)
        cleaned_offers = [
            offer for offer in candidate_offers
            if not is_low_outlier(offer["price"], median_price, is_official(offer))
        ]

        if not cleaned_offers:
            continue
        
        best_offer = min(
            cleaned_offers,
            key=lambda offer: (-seller_tier(is_official(offer), seller_trust(offer)), offer["price"]),
        )
        price = best_offer["price"]
        
        if not (min_budget <= price <= max_budget):
            continue

        # [04]: Rank same-subtype candidates either cheapest-first or closest to max_budget
        budget_gap = max_budget - price
        rank_price = price if prefer_cheapest else (budget_gap)
        candidates.append({
            "query": candidate_query,
            "brand": brand_of(best_offer["name"], brand=best_offer.get("brand")),
            "name": best_offer["name"],
            "seller": best_offer["seller"],
            "price": price,
            "url": best_offer.get("url"),
            "official": is_official(best_offer),
            "price_is_reference": bool(best_offer.get("price_is_reference")),
            "_score": (rank_price, 0 if is_official(best_offer) else 1),
        })

    # [05]: Sort by closest price below max_budget and strip internal sort key
    candidates.sort(key=lambda item: item["_score"])
    return [{k: v for k, v in item.items() if k != "_score"} for item in candidates[:limit]]

