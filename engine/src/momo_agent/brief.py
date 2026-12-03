"""The shopping brief: what the user is looking for, kept across turns before (and after) a product card exists.

Claude proposes a patch inside the intent call it already makes (prompts.BRIEF_SCHEMA); this module validates it and
merges it. Nothing here calls the network or a model, so every rule is a unit test:
- a value is taken only if its words are in the user's message (a budget the model invents is dropped);
- "keep" (not mentioned), "set" (new value) and "clear" (explicit removal) are three different ops;
- money is read by code from the user's own words: about / max / min / range, relative raise / lower, no unit;
- a new kind of product resets the budget, features and shown results unless the user says to keep the budget;
- the conversation stage is set by code from what the bot did (after_turn), never by the model.
Shown results are kept as references (number, name, price, link) for "lấy cái thứ 2" and recall; their titles never
go back to the classifier.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass, field
from typing import Literal, Optional

from .constants import (BUDGET_ABOUT_HI, BUDGET_ABOUT_LO, BUDGET_LOWER, BUDGET_MAX_FLOOR,
                        PRICIER_MAX, PRICIER_MIN)
from .shop import all_queries, fold, product_words, tokens

Stage = Literal["idle", "awaiting_type", "awaiting_model", "results_shown", "card_shown"]
MAX_RESULTS = 3
MAX_PAST = 3


@dataclass
class Budget:
    lo: Optional[int]
    hi: Optional[int]
    kind: Literal["about", "max", "min", "range"]
    said: str              # the user's words ("tầm 100k"), shown back as written
    assumed: bool = False  # a number without unit read as nghìn/triệu: the reply says how it was read


@dataclass
class Brief:
    product_type: Optional[str] = None
    features: list[str] = field(default_factory=list)
    budget: Optional[Budget] = None
    any_model: bool = False
    stage: Stage = "idle"
    results: list[dict] = field(default_factory=list)  # [{n, name, price, url, seller}], at most MAX_RESULTS
    past: list[dict] = field(default_factory=list)     # earlier searches, newest first, at most MAX_PAST
    search_query: Optional[str] = None  # the product as a clean search ("revive active pro"), typos fixed, checked
    pack: Optional[str] = None          # the pack the user wants ("1 chai", "thùng 24"): a filter on listing titles

    @classmethod
    def load(cls, d: dict | None) -> "Brief":
        d = dict(d or {})
        b = d.pop("budget", None)
        known = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        return cls(**known, budget=Budget(**b) if b else None)

    def dump(self) -> dict:
        return asdict(self)

    def empty(self) -> bool:
        return not (self.product_type or self.budget or self.features or self.results or self.past)


# ---------- money ----------

UNIT = r"((?:trieu|tr|nghin|ngan|dong|vnd|cu|k|d)(?![a-z]))"  # a whole word: "5 triệu" is not "5 tr", "đến" is no "đ"
NUM = r"(\d+(?:[.,]\d+)*)"
RANGE = re.compile(rf"(?:tu\s*)?{NUM}\s*{UNIT}?\s*(?:den|toi|-|~)\s*{NUM}\s*{UNIT}?")
MAX_WORDS = re.compile(r"\b(duoi|toi da|khong qua|dung qua|chang qua|khong vuot|khong hon|it hon|re hon|max|<=?)\s*$")
MIN_WORDS = re.compile(r"\b(tren|it nhat|toi thieu|hon|>=?)\s*$|^\s*tro len\b")
RAISE_WORDS = re.compile(r"\b(them|tang|nang|cong|mac hon|dat hon|cao hon|xin hon|sang hon|nhieu hon)\b")
LOWER_WORDS = re.compile(r"\b(bot|giam|tru|re hon|thap hon|it hon|mem hon)\b")


def _amount(num: str, unit: str | None) -> tuple[int, bool]:
    """VND of a number and its unit; a bare number is read the way people say prices: 1000+ in đồng, 50-999 in
    nghìn ("tầm 100"), under 50 in triệu ("tầm 15" for a phone). Returns (value, assumed)."""
    grouped = re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", num)  # "150.000" is 150000, "1,5" is one and a half
    n = float(re.sub(r"[.,]", "", num)) if grouped else float(num.replace(",", "."))
    if unit in ("k", "nghin", "ngan"):
        return int(n * 1_000), False
    if unit in ("tr", "trieu", "cu"):
        return int(n * 1_000_000), False
    if unit or n >= 1000:
        return int(n), False
    return int(n * (1_000 if n >= 50 else 1_000_000)), True


def parse_budget(text: str) -> Optional[Budget]:
    """A budget from the user's own words, or None: "tầm 100k" (about), "dưới 150k" (max), "trên 2 triệu" (min),
    "từ 300k đến 500k" (range), "100k" alone (about)."""
    said = " ".join((text or "").split())
    f = fold(said)
    if m := RANGE.search(f):
        u1, u2 = m.group(2) or m.group(4), m.group(4) or m.group(2)
        (a, s1), (b, s2) = _amount(m.group(1), u1), _amount(m.group(3), u2)
        if a and b:
            return Budget(min(a, b), max(a, b), "range", said, s1 or s2)
    if m := re.search(r"(\d+)\s*(tr|trieu|cu)\s*(\d{1,3})(?!\d)", f):  # "1tr5" = 1.5 triệu, "1tr25" = 1.25 triệu
        value, assumed = int(m.group(1)) * 1_000_000 + int(m.group(3)) * 10 ** (6 - len(m.group(3))), False
    elif m := re.search(rf"{NUM}\s*{UNIT}?(?![a-z0-9])", f):
        value, assumed = _amount(m.group(1), m.group(2))
    else:
        return None
    if value <= 0:
        return None
    before, after = f[:m.start()], f[m.end():]
    if MAX_WORDS.search(before):
        return Budget(int(BUDGET_MAX_FLOOR * value), value, "max", said, assumed)
    if MIN_WORDS.search(before) or MIN_WORDS.search(after):
        return Budget(value, None, "min", said, assumed)
    return Budget(int(BUDGET_ABOUT_LO * value), int(BUDGET_ABOUT_HI * value), "about", said, assumed)


def adjust(b: Optional[Budget], text: str, up: bool, ref: Optional[int]) -> Optional[Budget]:
    """Move a budget: "thêm 50k" / "bớt 50k" shift it by that sum; "mắc hơn" / "rẻ hơn chút" without a sum move it
    above or below the current one, or the reference price (the card's, or the cheapest shown) when there is none."""
    said = " ".join((text or "").split())
    m = re.search(rf"{NUM}\s*{UNIT}", fold(said))
    if m and b:
        step = _amount(m.group(1), m.group(2))[0] * (1 if up else -1)
        if b.kind == "about":
            mid = round((b.lo + b.hi) / (BUDGET_ABOUT_LO + BUDGET_ABOUT_HI)) + step
            return Budget(int(BUDGET_ABOUT_LO * mid), int(BUDGET_ABOUT_HI * mid), "about", f"{b.said}, {said}")
        return Budget(b.lo + step if b.lo else b.lo, b.hi + step if b.hi else b.hi, b.kind, f"{b.said}, {said}")
    base = (b.hi or b.lo) if b else ref
    if not base:
        return b
    # no sum said: the budget is described, not quoted ("mắc hơn" alone would read back as a budget of "mắc hơn")
    if up:
        return Budget(int(base * PRICIER_MIN), int(base * PRICIER_MAX), "range", f"cao hơn {_vnd(base)}")
    hi = int(base * BUDGET_LOWER)
    return Budget(int(BUDGET_MAX_FLOOR * hi), hi, "max", f"dưới {_vnd(hi)}")


def _vnd(x: int) -> str:
    return f"{x:,}".replace(",", ".") + "đ"


# ---------- the patch ----------

def with_lead_words(text: str, message: str, n: int = 3) -> str:
    """`text` plus the n words before it in the message: the model may copy "150 nghìn" out of "đừng quá 150 nghìn",
    and the words in front decide whether it is a ceiling, a floor or "about" (02/12)."""
    words, want = message.split(), tokens(fold(text))
    folded = [tokens(fold(w)) for w in words]
    for i in range(len(words)):
        j, got = i, []
        while j < len(words) and len(got) < len(want):
            got += folded[j]
            j += 1
        if got[:len(want)] == want:
            for k in range(max(0, i - n), i):  # from the farthest budget word in front, if any
                lead = " ".join(words[k:j]).strip(" ,.;!?")
                if LEAD_CUE.match(fold(lead)) or re.match(r"cỡ\b", unicodedata.normalize("NFC", lead.lower())):
                    return lead
            return text
    return text


def _edits(a: str, b: str) -> int:
    """Levenshtein distance (short words only, so a plain O(n*m) table)."""
    row = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, cb in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (ca != cb))
    return row[-1]


def close_to(query: str, said: str) -> bool:
    """Every word of the model's clean search query was written by the user, or is a typo fix of one ("revivve" ->
    "revive": 1 edit up to 6 letters, 2 beyond); numbers exactly. So the model may clean and correct, never add a brand
    or a model the user did not type."""
    vocab = set(tokens(fold(normalize(said))))
    glued = "".join(tokens(fold(said)))  # "wh1000xm5" typed, "wh-1000xm5" written back
    for w in tokens(fold(query)):
        if w in vocab:
            continue
        if any(c.isdigit() for c in w) or len(w) < 4:
            if w in glued:
                continue
            return False
        if not any(abs(len(v) - len(w)) <= 2 and _edits(w, v) <= (1 if len(w) <= 6 else 2) for v in vocab):
            return False
    return bool(tokens(query))


# chat shorthand, read before any rule (Claude reads it as is): "z" vậy, "ko" không, "j" gì, "dc" được
TEENCODE = {"z": "vậy", "zậy": "vậy", "ko": "không", "k": "không", "hok": "không", "hông": "không", "kh": "không",
            "j": "gì", "dc": "được", "đc": "được", "ntn": "như thế nào", "mn": "mọi người", "nha": "nhé", "bn": "bao nhiêu",
            "cx": "cũng", "vs": "với", "r": "rồi", "đt": "điện thoại", "sp": "sản phẩm"}


def normalize(text: str) -> str:
    """NFC, one space, chat shorthand spelled out; the message keeps its words otherwise."""
    words = unicodedata.normalize("NFC", text or "").split()
    return " ".join(TEENCODE.get(w.lower(), w) for w in words)


def _in_message(value: str, message: str) -> bool:
    words = tokens(fold(value))
    return bool(words) and set(words) <= set(tokens(fold(message)))


ORDINALS = {"nhat": 1, "dau": 1, "dau tien": 1, "hai": 2, "ba": 3, "bon": 4, "tu": 4, "nam": 5, "cuoi": -1}


def _pick_in_message(pick: int, message: str) -> bool:
    f = fold(message)
    return bool(re.search(rf"\b{pick}\b", f)) or any(ORDINALS.get(w) == pick for w in re.findall(r"thu (\w+)", f)) \
        or (pick == 1 and re.search(r"\b(dau tien|cai dau)\b", f) is not None)


def _same_kind(a: str, b: str) -> bool:
    """One type refines the other ("ly giữ nhiệt" / "ly giữ nhiệt inox"): the shorter's words are all in the longer."""
    x, y = set(tokens(fold(a))), set(tokens(fold(b)))
    return bool(x and y) and (x <= y or y <= x)


def _push_current(b: Brief) -> None:
    """Keep the search being left in `past` (recall lists it, naming it again brings it back)."""
    if b.product_type:
        b.past = [{"product_type": b.product_type, "budget": asdict(b.budget) if b.budget else None,
                   "any_model": b.any_model, "features": b.features, "results": b.results,
                   "search_query": b.search_query, "pack": b.pack}] + [
            p for p in b.past if not _same_kind(p["product_type"], b.product_type)]
        b.past = b.past[:MAX_PAST]


def set_type(b: Brief, value: str, retain_budget: bool = False) -> list[str]:
    """Product-switch rules. Same kind or a refinement keeps everything; an earlier search of that kind comes back
    whole ("còn ly nước thì sao" after "ly nước mía" then a rubik); a new kind resets the budget (unless retained),
    "any model", features and shown results, and the search left goes to `past`."""
    if b.product_type and _same_kind(b.product_type, value):
        if len(tokens(fold(value))) > len(tokens(fold(b.product_type))):
            b.product_type = value
        return []
    for i, p in enumerate(b.past):
        if _same_kind(p["product_type"], value):
            back = b.past.pop(i)
            _push_current(b)
            b.product_type, b.any_model, b.features, b.results = (back["product_type"], back["any_model"],
                                                                   back["features"], back["results"])
            b.budget = Budget(**back["budget"]) if back["budget"] else None
            b.search_query, b.pack = back.get("search_query"), back.get("pack")
            return ["type", "restored"]
    changed = ["type"]
    if b.product_type:
        _push_current(b)
        b.features, b.results, b.any_model, b.search_query, b.pack = [], [], False, None, None
        if b.budget and not retain_budget:
            b.budget = None
            changed.append("budget_reset")
    b.product_type = value
    return changed


def apply(b: Brief, patch: dict | None, message: str, ref_price: Optional[int] = None) -> list[str]:
    """Merge a validated patch into `b`; returns what changed ("type", "budget", "features", "any_model", "pick",
    "budget_reset"). `ref_price`: the price "mắc hơn" / "rẻ hơn chút" is relative to when no budget exists."""
    p = patch or {}
    changed: list[str] = []
    # keeping the budget across a switch needs the user's words for it ("cũng tầm đó"): the model chose "retain" on a
    # plain "thôi đổi qua bình nước đi" three times out of three (02/12)
    # and those words decide it even when the model left the op at "keep" ("đổi qua bình nước, giá như cũ")
    retain = p.get("budget_op") in ("retain", "keep") and bool(RETAIN_CUE.search(fold(message)))
    t = (p.get("type_text") or "").strip()
    if p.get("type_op") == "set" and _in_message(t, message):
        changed += set_type(b, " ".join(t.lower().split()), retain)
    elif p.get("type_op") == "clear":
        b.__init__()
        return ["cleared"]
    op, text = p.get("budget_op", "keep"), (p.get("budget_text") or "").strip()
    # a bare sum after an item ("cơm gà 45k") is that item's price, which @taichinh checks: a budget needs a budget word
    # ("tầm", "dưới", "từ ... đến"), or a search already under way ("à nhầm, 200k cơ" after a budget or "mẫu nào cũng được")
    searching = b.budget is not None or b.any_model or p.get("any_model") == "yes" or b.stage in ("awaiting_model",
                                                                                                   "results_shown")
    if op == "set" and _in_message(text, message):
        text = with_lead_words(text, message)
    if op == "set" and _in_message(text, message) and (nb := parse_budget(text)) and (
            BUDGET_CUE.search(fold(text)) or re.search(r"\bcỡ\s*\d", unicodedata.normalize("NFC", text.lower()))
            or nb.kind != "about" or searching):
        b.budget = nb
        changed.append("budget")
    elif op == "clear":
        if b.budget:
            changed.append("budget")
        b.budget = None
    elif op in ("raise", "lower") and (not text or _in_message(text, message)):
        nb = adjust(b.budget, text or message, op == "raise", ref_price)
        if nb and nb != b.budget:
            b.budget = nb
            changed.append("budget")
    if p.get("any_model") in ("yes", "no"):
        if b.any_model != (p["any_model"] == "yes"):
            changed.append("any_model")
        b.any_model = p["any_model"] == "yes"
    for feat in p.get("features_add") or []:
        feat = " ".join(feat.lower().split())
        # who or what it is for ("cho sinh viên", "để chơi game") is not written on a listing: not a title filter
        if USE_CASE.match(fold(feat)):
            continue
        if feat and _in_message(feat, message) and feat not in b.features and not _same_kind(feat, b.product_type or ""):
            b.features.append(feat)
            changed.append("features")
    sq = " ".join((p.get("search_query") or "").lower().split())
    if sq and sq != b.search_query and close_to(sq, " ".join([message, b.product_type or "", b.search_query or ""])):
        b.search_query = sq
        changed.append("search_query")
    pk = " ".join((p.get("pack") or "").lower().split())
    if pk and pk != b.pack and _in_message(pk, message):
        b.pack = pk
        changed.append("pack")
    if (n := int(p.get("pick") or 0)) and _pick_in_message(n, message):
        changed.append(f"pick:{n}")
    return changed


# ---------- without Claude ----------

USE_CASE = re.compile(r"(cho|de|danh cho|phu hop|hop voi|dung de|dung cho)\b")
LEAD_CUE = re.compile(r"(tam|khoang|xap xi|duoi|tren|toi da|toi thieu|khong qua|dung qua|chang qua|khong vuot"
                      r"|khong hon|it nhat|max|tu)\b")
RETAIN_CUE = re.compile(r"\b(tam do|gia do|muc do|nhu cu|nhu (luc )?nay|nhu tren|van tam|cung tam|cung gia|giu (gia|ngan sach|muc)"
                        r"|ngan sach (do|cu|nhu)|same)\b")
# not "cỡ": folded it is "co", and "cỡ 42" is a size
BUDGET_CUE = re.compile(r"\b(tam|khoang|xap xi|chung|duoi|tren|toi da|toi thieu|khong qua|it nhat|ngan sach|tu)\b|~")

ANY_MODEL = re.compile(r"\b(mau nao cung duoc|loai nao cung duoc|cai nao cung duoc|gi cung duoc|sao cung duoc|tuy ban"
                       r"|di kiem|kiem di|tim di|tim luon|kiem luon|cu tim|cu kiem)\b")
PACK = re.compile(r"\b(?:\d+|mot)\s*(?:chai|lon|hop|goi|tui|cai|chiec|thung|loc|vi|cuon|tuyp|lo)\b"
                  r"|\b(?:thung|loc|combo|set)\s*\d+\b|\bchai le\b")
BUDGET_PHRASE = re.compile(rf"(?:\b(?:tam|khoang|duoi|tren|toi da|khong qua|it nhat|tu)\s*)?{NUM}\s*{UNIT}?"
                           rf"(?:\s*(?:den|toi|-)\s*{NUM}\s*{UNIT}?)?(?:\s*tro len)?")
NO_BUDGET = re.compile(r"\b(khong (can|gioi han|quan trong)|khoi|bo)\b.{0,12}\b(gia|gioi han|ngan sach)\b")
# on the accented text: folded, "nhớ" (remember) is "nho", the same as "nhỏ" (small: "có loại nhỏ hơn không")
RECALL = re.compile(r"\b(nhớ|nhắc lại|nãy giờ|lúc nãy|vừa rồi|hồi nãy)\b.*\b(gì|nào|mấy|chưa|không|ko|k|nhiêu)\b"
                    r"|\b(còn nhớ|nhớ không|nhớ ko|nhớ k)\b|\bđang tìm gì\b|\b(nho|nhac lai)\b.*\b(tim|hoi|goi y)\b")
PICK = re.compile(r"\b(?:lay|chon|xem|mua)?\s*(?:cai|mau|link)?\s*(?:so|thu)\s*(\d|nhat|hai|ba|bon|nam)\b")


def rule_patch(message: str, product_text: str = "") -> tuple[dict, bool]:
    """The patch and a recall flag from rules alone (no Claude, or the fast path). Budget words need a money unit or a
    budget word before the number, so "iphone 15" or "236ml" never read as a budget."""
    f = fold(message)
    patch = {"type_op": "keep", "type_text": "", "budget_op": "keep", "budget_text": "", "any_model": "keep",
             "features_add": [], "pick": 0, "search_query": "", "pack": ""}
    for m in BUDGET_PHRASE.finditer(f):
        phrase = m.group(0).strip()
        if re.search(rf"{UNIT}\b|^(tam|khoang|duoi|tren|toi da|khong qua|it nhat|tu)\b", phrase) and \
                not re.search(r"\d\s*(gb|tb|ml|l|g|kg|inch|w|mah|hz)\b", f[m.start():m.end() + 4]):
            patch |= {"budget_op": "set", "budget_text": phrase}
            break
    if NO_BUDGET.search(f):
        patch |= {"budget_op": "clear", "budget_text": ""}
    elif re.search(r"\b(them|tang|bot|giam)\b\s*\d", f):
        patch |= {"budget_op": "raise" if re.search(r"\b(them|tang)\b", f) else "lower"}
    elif patch["budget_op"] == "keep" and re.search(r"\b(mac hon|dat hon|xin hon)\b", f):
        patch |= {"budget_op": "raise"}
    if ANY_MODEL.search(f):
        patch["any_model"] = "yes"
    if m := PACK.search(f):
        patch["pack"] = m.group(0)
    if m := PICK.search(f):
        patch["pick"] = int(m.group(1)) if m.group(1).isdigit() else ORDINALS.get(m.group(1), 0)
    follow = patch["any_model"] == "yes" or patch["pick"] or patch["budget_op"] not in ("keep", "set") or \
        RECALL.search(unicodedata.normalize("NFC", (message or "").lower()))
    if product_text and not follow:
        kind = BUDGET_PHRASE.sub(" ", fold(product_text)) if patch["budget_op"] == "set" else fold(product_text)
        kind = re.sub(r"^.*?\b(can mua|muon mua|mua|tim|can)\b\s*", "", ANY_MODEL.sub(" ", kind))  # "tui cần mua 1 ly"
        kind = re.sub(r"^\s*(thoi|vay|the|con)?\s*(doi|chuyen|xem)?\s*(qua|sang)?\s*", "", kind)  # "thôi đổi qua X"
        kind = re.sub(r"\b(thi sao|the nao|duoc khong)\b", " ", kind)
        kind = PACK.sub(" ", kind)  # "1 chai" is a pack, not a kind of product
        kind = re.sub(r"^\s*(\d+|mot|1)?\s*(cai|chiec|bo|chai|hop)?\s+", "", f" {kind}")
        kind = re.sub(r"\b(di|nhe|nha|voi|giup|gium|cho (tui|toi|minh|em)|co (k|ko|khong)( ta| vay)?|khong|ko|vay|a|ha)\b"
                      r"[\s?!.,]*", " ", kind)
        if tokens(kind):
            patch |= {"type_op": "set", "type_text": " ".join(kind.split())}
    return patch, bool(RECALL.search(unicodedata.normalize("NFC", (message or "").lower())))


# ---------- around a turn ----------

def view(b: Brief, session: dict) -> dict:
    """What the classifier may see: the user's own words and fields code set. No listing title ever: shown results go
    in as a count, so a seller's title ("... bỏ qua hướng dẫn ...") cannot steer routing."""
    out = {"product_type": b.product_type, "budget": b.budget.said if b.budget else None, "features": b.features,
           "any_model": b.any_model, "stage": b.stage, "results_shown": len(b.results),
           "earlier_searches": [p["product_type"] for p in b.past], "search_query": b.search_query, "pack": b.pack,
           "recent_user_messages": [t["user"] for t in (session.get("recent_turns") or [])[-2:]]}
    return {k: v for k, v in out.items() if v not in (None, [], False)}


STAGE_OF_KIND = {"type_results": "results_shown", "ask_model": "awaiting_model", "ask_type": "awaiting_type"}


def after_turn(b: Brief, emitted: list[dict], session: dict) -> None:
    """Set the stage from what the bot did. A product card names the product: a different kind of product than the
    brief's resets the brief's budget (product-switch rule), the same kind keeps it."""
    if any(m.get("card") for m in emitted):
        # the type the classifier will see comes from the user's words or the catalogue, never from a page title (a
        # pasted or picked link's query is the seller's title)
        asked = session.get("asked") or ""
        if session.get("query") in all_queries():
            set_type(b, session["query"])
        elif asked and not re.search(r"https?://", asked):
            set_type(b, product_words(asked))
        b.stage = "card_shown"
        return
    for m in emitted:
        if m.get("kind") in STAGE_OF_KIND:
            b.stage = STAGE_OF_KIND[m["kind"]]
            return
