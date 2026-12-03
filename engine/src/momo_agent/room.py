"""What the two agents say in one chat turn: routing (select_handler), the @muasam + @taichinh room
(RoomState), and the single-purpose handlers (watchlist, compare, cheaper). No HTTP or storage setup here."""
import json
import re
import statistics
import time
import unicodedata
from collections.abc import Callable, Generator, Iterator
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import asdict, dataclass
from typing import Any

from . import brief, evidence, finance, linkcheck, live, llm, memory, prompts, shop
from .retail import catalog, pages, sellers
from .constants import (
    ALT_FALLBACK_CAP_SHARE, BNPL_FEE, ALT_MIN_SAVING, ALT_WIDE_MIN_SHARE, BUDGET_ABOUT_HI, CATEGORY_TO_ENVELOPE, CHECK_VI,
    FIN_VI, PRICIER_MIN,
    REJECTION_CUES, REVIEW_MIN_TRUSTED, STRATEGY_VI, VERDICT_VI,
)

# Picked on 01/12 from the evidence sweep so a first-time user sees each kind of answer (default persona nhanvien):
# every gate passed ("Mua ngay"), a pasted link (link check + wallet counter-offer), missing evidence ("Cần kiểm thêm"
# twice: comparison-site price; too few reviews), and the pay-later questions. Re-check after the dataset changes.
# The first one was "tai nghe xiaomi redmi buds 6" until the retest fixes of 01/12: its "Mua ngay" came from a Buds 6
# Play listing at 302.000đ, and the plain Buds 6 is seen only on websosanh.
EXAMPLES = ["tai nghe airpods 4",
            "https://tiki.vn/tai-nghe-bluetooth-true-wireless-sony-wf-1000xm5-hang-chinh-hang-p271312499.html",
            "iphone 15 128gb", "tai nghe sony wh-1000xm5 có nên mua không?",
            "airpods pro 2 trả sau 3 tháng được không", "@taichinh nếu trả sau thì sao?"]


def _session_memory_view(state: dict) -> dict | None:
    """Build a bounded working-memory snapshot passed to llm.say across turns."""
    recent_products = [
        {
            "query": p["query"],
            "price": _vnd(p["price"]),
            "seller": p["seller"],
            "verdict": VERDICT_VI.get(p["verdict"], p["verdict"]),
        }
        for p in state.get("recent_products", [])[-3:]
    ]
    rejected = state.get("rejected_items", [])
    turns = state.get("recent_turns", [])[-3:]
    if not recent_products and not rejected and not turns:
        return None
    return {
        **({"recent_products": recent_products} if recent_products else {}),
        **({"rejected_items": rejected} if rejected else {}),
        **({"recent_turns": turns} if turns else {}),
    }

def _vnd(x) -> str:
    return f"{int(x):,}đ".replace(",", ".")


def _brief(offers: list[dict]) -> list[dict]:
    return [{"seller": o["seller"], "price": _vnd(o["price"]), "is_reference_price": bool(o.get("price_is_reference")),
             **({"excluded_reason": o["why"]} if "why" in o else {})} for o in offers]


def _say(ctx: "ChatContext", agent: str, facts: dict, fallback: str, turn_task: str | None = None,
         transcript: list[dict] | None = None) -> dict:
    """llm.say with the request's question and working memory filled in. Every text Claude writes for either agent gets
    a code check (a failed check falls back to the rule-written text): @muasam's the money check, @taichinh's the
    money check plus no "won't affect" claim when a wallet check failed."""
    facts_json = json.dumps(facts, ensure_ascii=False, default=str)
    if agent == "advisor":
        check = lambda m: _money_problem(m, facts_json)  # noqa: E731
    else:
        failed = any(not c.get("passed") for c in facts.get("checks", []))
        before = next((c["value"] for c in facts.get("checks", []) if c["name"] == CHECK_VI["safe_to_spend"]), None)
        # only when the purchase fits: then "còn <free cash before it>" is false. When it does not fit, nothing is
        # paid and "tiền rảnh chỉ còn 602.000đ" is true (Claude's text replaced on 8211, 02/12)
        spent = before if facts.get("pays_now") and facts.get("free_cash_after_purchase") else None
        buy = bool(facts.get("shopping_says_buy"))
        # @muasam never answers @taichinh in the same turn now (alternatives come from a button, 02/12)
        check = lambda m: _finance_problem(m, facts_json, failed, spent, buy, may_ask_muasam=False)  # noqa: E731
    return llm.say(agent, facts, ctx.message, fallback, turn_task=turn_task, transcript=transcript,
                   session_memory=_session_memory_view(ctx.session), check=check)


def _check(ctx: "ChatContext", price: int, category: str | None) -> finance.FinanceVerdict:
    """finance.check with the request's persona, payment plan and strategy."""
    return finance.check(price, ctx.persona, ctx.payment, ctx.months, strategy=ctx.strategy, category=category)


HEARTBEAT_S = 6  # seconds between progress lines while a live read runs (the web proxy drops a silent stream)
_LIVE_POOL = ThreadPoolExecutor(8, thread_name_prefix="live")


def _with_progress(fn: Callable[[], Any], label: str) -> Generator[dict, None, Any]:
    """Run fn in a worker thread and return its result; while it runs, yield a progress line every HEARTBEAT_S seconds.
    Real retest 01/12: with Shopee and Lazada both live a turn took 30+ s, and the web proxy cut two answers after the
    first progress line."""
    t0 = time.monotonic()
    fut = _LIVE_POOL.submit(fn)
    while True:
        try:
            return fut.result(timeout=HEARTBEAT_S)
        except FutureTimeout:
            yield {"progress": f"{label} ({int(time.monotonic() - t0)} giây)"}


def _retail_rows(query: str, category: str | None = None) -> tuple[list[dict], dict]:
    """Offer rows read now on the trusted retailer pages, and that source's status: the pages mapped to a dataset
    product (retail/pages.py), or for any other product the pages found in the saved link lists of those sites
    (retail/catalog.py, Khuy 01/12: Shopee and Lazada alone are not enough). `category`: the product's group; a
    non-tech one goes to the open web search on the sellers reviewed for it, with the same-product rule for names
    without a model number (Khuy 01/12, A+B).
    Never raises: a failure is a status, so the chat goes on with the other sources."""
    try:
        if query in shop.all_queries():
            return pages.rows_for(query, None, shop.page_is_product)
        same = shop.page_is_named_product if category in sellers.NON_TECH else shop.page_is_product
        return catalog.rows_for(query, category, same)
    except Exception as e:  # noqa: BLE001
        return [], {"status": "error", "n": 0, "note": type(e).__name__}


def _merge_retail(data: dict, fut) -> Generator[dict, None, dict]:
    """`data` plus the retailer-page rows of `fut` (a _retail_rows future), with a progress line while it runs."""
    if not fut.done():
        yield {"progress": "Đang đọc giá trên trang các chuỗi bán lẻ (CellphoneS, FPT Shop, Điện Máy Xanh...)"}
    rows, status = yield from _with_progress(fut.result, "Vẫn đang đọc trang các chuỗi bán lẻ")
    return pages.merge(data, rows, status)


def _has_priced_offer(data: dict) -> bool:
    return any(o.get("price") for o in data["offers"])


def _retail_lookup_ok(query: str | None, category: str | None = None) -> bool:
    """Retailer pages are read for a dataset product, or for another product only when its name has a model number:
    "máy giặt lg 9kg" matched 10 pages of different LG washers in the saved lists (01/12), and the bot asks which model
    anyway, so those reads would be wasted. Non-tech products (cosmetics, groceries, baby care, fashion) have no model
    number: for them the strict same-product rule (shop.page_is_named_product) does that job (Khuy 01/12)."""
    return bool(query) and pages.enabled() and (query in shop.all_queries() or bool(shop.model_numbers(query))
                                                  or category in sellers.NON_TECH)


def _only_named(data: dict, narrow: str | None, keep_all_if_none: bool = True) -> dict:
    """`data` with only the offers that are the typed product (shop.page_is_named_product), when there is one.
    keep_all_if_none: a dataset product keeps all its offers when none passes, so narrowing never empties a card that
    had offers before (final review 01/12); an off-list product's marketplace rows are filtered strictly."""
    if not narrow:
        return data
    kept = [o for o in data["offers"] if shop.page_is_named_product(narrow, o.get("name") or "")]
    return data if not kept and keep_all_if_none else {**data, "offers": kept}


def _narrowed(typed: str | None, query: str | None) -> str | None:
    """The typed words when they name a narrower product than the generic dataset query they resolved to, for a
    non-tech dataset product: Khuy's "Nước tẩy trang bí đao Cocoon ... 500ml" resolves to "nuoc tay trang cocoon",
    whose 52 offers mix lines and sizes (01/12). None when the typed words add nothing."""
    if not typed or not query or query not in shop.all_queries():
        return None
    data = shop.crawl(query)
    if data.get("category") not in sellers.NON_TECH:
        return None
    extra = set(shop.tokens(typed)) - set(shop.tokens(query)) - shop.STOP
    # only when some offer of the dataset product is that narrower product: "nước tẩy trang cocoon 140ml" or "tã
    # bobby giá rẻ" matched none of the 52 / 50 offers and emptied the card (final review 01/12)
    if not extra or not any(shop.page_is_named_product(typed, o.get("name") or "") for o in data["offers"]):
        return None
    return typed


def with_retail(query: str, data: dict) -> dict:
    """`data` plus the retailer-page rows (used when a saved session is reopened, see api._get_session)."""
    if not _retail_lookup_ok(query):
        return data
    rows, status = _retail_rows(query)
    return pages.merge(data, rows, status)


def _guessed_model(ctx: "ChatContext", query: str) -> bool:
    """The user typed no model number and the bot took the one such product of its data ("nồi chiên philips" ->
    HD9252). Khuy 01/12: such a card shows the guess and never reaches "Mua ngay"."""
    url = ctx.session.get("url")
    asked = ctx.session.get("asked") or url or query
    return not url and not shop.model_numbers(shop.product_words(asked)) and bool(shop.model_numbers(query))


def _recommend(ctx: "ChatContext", data: dict) -> shop.Card:
    """shop.recommend on the session's data and link; a link with scam signs is never offered as one to open."""
    url = ctx.session.get("url")
    report = linkcheck.check_message(url) if url else None
    return shop.recommend(data, url, link_warning=report is not None and report.level in ("yellow", "red"),
                          guessed_model=_guessed_model(ctx, data["query"]))


def _card_steps(ctx: "ChatContext", card: shop.Card) -> list[dict]:
    """The whole evidence trail: what the bot understood, the link check, then shop.recommend's checks."""
    url = ctx.session.get("url")
    asked = ctx.session.get("asked") or url or card.query
    listing = shop.linked_offer(ctx.session["data"]["offers"], url)
    guessed = _guessed_model(ctx, card.query)
    steps = [evidence.product_step(asked, card.query, bool(url), listing, guessed_model=guessed)]
    if url:
        steps.append(evidence.link_step(linkcheck.check_message(url), linkcheck.parse(url).host))
    else:
        steps.append(evidence.skipped("link", "Bạn gõ tên món, không gửi link."))
    return steps + card.steps


def _advisor_fallback(card: shop.Card, final: str) -> str:
    """Rule-written reply for @muasam (no LLM, or the LLM's text failed _advisor_text_ok)."""
    best = card.best
    where = f"{best['seller']} {_vnd(best['price'])}" if best else ""
    if card.verdict == "MUA_NGAY":
        head = f"Mua được ở {where}: mình đã đủ bằng chứng ở mọi bước kiểm."
    elif card.verdict == "CAN_KIEM_THEM":
        head = f"Mình chưa chắc, vì {card.missing[0]}." if card.missing else "Mình chưa chắc, cần kiểm thêm."
    elif card.verdict == "CHUA_DU_DU_LIEU":
        head = f"Mình chưa đủ dữ liệu để kết luận: {card.reasons[0][:1].lower() + card.reasons[0][1:]}"
    else:
        head = f"{VERDICT_VI[card.verdict]}."
    if final != card.verdict:  # @taichinh's wallet check changed the final verdict (e.g. wait for payday)
        head = f"{VERDICT_VI[final]} (theo ví của bạn). Về món hàng: {head[:1].lower() + head[1:]}"
    # the card right under the message lists what is missing and what to check (02/12: the same "giá qua websosanh"
    # sentence read four times on one screen), so the rule text adds a reason only when nothing is missing
    rest = [] if card.missing else [r for r in card.reasons if not r.startswith(("Cần kiểm thêm", "Giá tốt nhất"))][:1]
    return " ".join([head, *rest])


# Phrases @muasam must never write, whatever the verdict (accent-folded): the rules cannot prove any of them.
NEVER_SAY = ("an toan tuyet doi", "dam bao chinh hang", "chac chan chinh hang", "100% chinh hang", "khong co rui ro",
             "yen tam tuyet doi", "cam ket chinh hang")
QUALITY_CLAIM = re.compile(r"chat luong (rat )?(tot|on|cao|xin)|danh gia (rat )?(tot|cao)|review (rat )?(tot|cao)"
                           r"|duoc khen|ai cung khen|ben bi")
MONEY = re.compile(r"\d{1,3}(?:\.\d{3})+\s?(?:đ|đồng|vnđ|vnd)|\d+(?:[.,]\d+)?\s?(?:triệu|tr|nghìn|ngàn|k)\b", re.I)


def _money_problem(msg: dict, facts_json: str) -> str | None:
    """Every money amount in Claude's text appears in the facts it was given (no rounding, no new sums), and it makes
    none of the promises in NEVER_SAY. Used for every message Claude writes. Returns the broken rule, else None."""
    raw = " ".join([msg.get("headline", ""), *msg.get("points", [])])
    if said := next((p for p in NEVER_SAY if p in shop.fold(raw)), None):
        return f"never_say:{said}"
    bad = [m.group(0) for m in MONEY.finditer(raw) if m.group(0).replace(" ", "") not in facts_json.replace(" ", "")]
    return f"money_not_in_facts:{bad[0]}" if bad else None


def _money_ok(msg: dict, facts_json: str) -> bool:
    return _money_problem(msg, facts_json) is None


# "không ảnh hưởng (quỹ, mục tiêu...)", "an toàn cho ví": promises a wallet check that failed cannot back
FIN_NO_HARM = re.compile(r"khong (lam )?anh huong|khong sao ca|an toan cho vi|hoan toan du tien")


# "không ảnh hưởng (gì đến) tiền rảnh" is never true when money leaves the wallet today (real run 01/12: a 486.000đ
# Rubik out of 546.000đ free cash was called "không ảnh hưởng tiền rảnh")
FIN_NO_CASH_HARM = re.compile(r"khong (lam )?anh huong (gi )?(den |toi )?tien ranh")


# "yên tâm chốt", "chốt đơn", "cứ mua": a go-ahead on the item itself. @taichinh checks the wallet; whether to buy this
# listing is @muasam's verdict (01/12 evening: "bạn có thể yên tâm chốt" under @muasam's "Cần kiểm thêm")
# Cautious wording passes: "chưa nên mua ngay", "không nên chốt vội" (review of 01/12 evening).
_NOT = r"(?<!chua )(?<!khong )(?<!dung )(?<!chua nen )(?<!khong nen )(?<!truoc khi )"
# "có nên chốt hay không là @muasam kết luận" hands the decision over (real Claude text on 8201, 01/12 evening)
FIN_GO_AHEAD = re.compile(rf"yen tam (chot|mua|xuong tien)|{_NOT}\bchot (don|luon|ngay|mua|thoi|nhe|di)\b"
                          rf"|\bcu (the )?(mua|chot)\b|{_NOT}\bmua ngay\b|\bco the chot\b"
                          rf"|{_NOT}(?<!co )\bnen chot\b(?! hay khong)|^chot thoi\b|xuong tien (duoc|thoi|luon|di)")


# "@muasam hãy tìm giúp mình mẫu rẻ hơn" with no @muasam turn after it: the chat looked stuck (Khoa 02/12)
FIN_ASKS_MUASAM = re.compile(r"@muasam[^.!?]{0,30}\b(hay|giup|tim|xac nhan|kiem|goi y|vui long|danh gia|xem them)\b"
                             r"|\bnho @muasam\b")


def _go_ahead(text: str) -> bool:
    """FIN_GO_AHEAD outside a negated clause: "chưa đủ tiền rảnh để mua ngay" is the opposite of a go-ahead, but its
    "mua ngay" follows "để", not "chưa" (Claude's text replaced by the rule text on 8211, 02/12)."""
    for m in FIN_GO_AHEAD.finditer(text):
        # the clause the phrase sits in: "chưa có dấu hiệu mua bốc đồng nên bạn có thể yên tâm chốt" negates the
        # impulse sign, not the go-ahead after "nên"
        clause = re.split(r"[.,;:!?]|\b(?:nen|thi|va|nhung|vi vay|do do)\b", text[:m.start()])[-1]
        if not re.search(r"\b(chua|khong|dung|truoc khi)\b", clause):
            return True
    return False


def _finance_problem(msg: dict, facts_json: str, any_check_failed: bool, spent_from: str | None = None,
                     shop_says_buy: bool = True, may_ask_muasam: bool = True) -> str | None:
    """@taichinh's text: every money amount copied from the facts (real retest 01/12: "vượt tiền rảnh khoảng 14,9 triệu"
    was a sum Claude made up; an earlier one said "bạn sẽ đủ tiền mà không ảnh hưởng quỹ khẩn cấp" while the goal-delay
    check had failed), and no "won't affect" promise when any wallet check failed. Returns the broken rule, else None."""
    if bad := _money_problem(msg, facts_json):
        return bad
    text = shop.fold(" ".join([msg.get("headline", ""), *msg.get("points", [])]))
    if any_check_failed and FIN_NO_HARM.search(text):
        return "no_harm_promise"
    if not shop_says_buy and _go_ahead(text):
        return "go_ahead_without_buy"
    if not may_ask_muasam and FIN_ASKS_MUASAM.search(text):
        return "asks_muasam"
    # spent_from: free cash BEFORE a purchase paid today ("546.000đ"); stating it as what is still left is false
    if spent_from and (FIN_NO_CASH_HARM.search(text)
                       # "còn khoảng 9.800.000đ" after paying, with or without "vẫn" (real Claude text on 8201,
                       # 01/12 evening); "trước khi mua bạn còn ..." is true
                       or (re.search(rf"\bcon (khoang |chung |tam )?{re.escape(shop.fold(spent_from))}", text)
                           and not re.search(r"truoc khi (mua|tra)", text))):
        return "free_cash_before_as_left"
    return None


def _finance_text_ok(msg: dict, facts_json: str, any_check_failed: bool, spent_from: str | None = None,
                     shop_says_buy: bool = True, may_ask_muasam: bool = True) -> bool:
    return _finance_problem(msg, facts_json, any_check_failed, spent_from, shop_says_buy, may_ask_muasam) is None


def _advisor_problem(msg: dict, final: str, facts_json: str, quality_known: bool) -> str | None:
    """Code checks Claude's wording against the verdict code decided: no stronger verdict, no quality claim without
    enough reviews, no promise the rules cannot keep, and every money amount copied from the facts. Returns the broken
    rule, else None."""
    raw = " ".join([msg.get("headline", ""), *msg.get("points", [])])
    text = shop.fold(raw)
    if bad := _money_problem(msg, facts_json):
        return bad
    if final != "MUA_NGAY" and re.search(r"(?<!chua nen )(?<!khong nen )(?<!dung )(?<!truoc khi )\bmua ngay\b"
                                         r"|\bcu (yen tam )?mua\b|\bchot don\b|\byen tam mua\b", text):
        return "stronger_than_verdict"
    if final != "KHONG_MUA" and "khong nen mua" in text and "khong nen mua ngay" not in text:
        return "not_buy_without_verdict"
    if re.search(r"gia cao nhat|dat nhat", text):  # the pick is the cheapest of the most trusted sellers (02/12)
        return "pick_called_dearest"
    return "quality_claim_without_reviews" if not quality_known and QUALITY_CLAIM.search(text) else None


def _advisor_text_ok(msg: dict, final: str, facts_json: str, quality_known: bool) -> bool:
    return _advisor_problem(msg, final, facts_json, quality_known) is None


def _advisor_card_msg(ctx: "ChatContext", card: shop.Card, final: str, turn_task: str | None = None) -> dict:
    """@muasam verdict card on the session product (Turn 1)."""
    data = ctx.session["data"]
    steps = _card_steps(ctx, card)
    card_dict = asdict(card) | {"fetched_at": data["fetched_at"], "category": data.get("category"),
                                "final_verdict": final, "final_verdict_vi": VERDICT_VI[final], "steps": steps}
    quality_known = not (card.reviews.get("insufficient_trusted", True)
                         or card.reviews.get("sample_disagrees_with_platform"))
    facts = {k: card_dict[k] for k in ("final_verdict_vi", "best", "reasons", "caveats", "confidence", "category")}
    facts |= {
        # Gate in code, not in the prompt: without enough reviews Claude gets no rating and no quotes to praise.
        "reviews": card.reviews if quality_known else {
            "status": "chưa đủ bằng chứng để nói gì về chất lượng (lý do ở missing_evidence)",
            "reviews_with_content": card.reviews.get("trusted_n", 0), "needed": REVIEW_MIN_TRUSTED},
        "missing_evidence": card.missing,
        "user_can_check": card.next_checks,
        "checks_done": evidence.short(steps),
        "other_offers": _brief(card.offers),
        "excluded": _brief(card.excluded),
        # why best is the pick: the most trusted group, cheapest in it. A cheaper listing elsewhere is at a less
        # trusted seller (3200, 02/12: "Nguyễn Kim đang bán với giá cao nhất" under a card naming Nguyễn Kim the pick)
        "why_this_seller": shop.trust_reasons(card.best) if card.best else [],
        # a count only for a site that was read; otherwise why not, so a paused site is never phrased as "0 tin bán"
        "sources": {s: v["n"] if v.get("status") in ("ok", "stale") and v.get("n") else
                    evidence.source_gap_vi(s, v) or evidence.SOURCE_STATUS_VI.get(v.get("status"), v.get("status"))
                    for s, v in data["sources"].items()},
        "data_time": data["fetched_at"],
        "best_price_read_at": card.best.get("fetched_at") if card.best else None,
        "strategy": STRATEGY_VI.get(ctx.strategy, ctx.strategy),
        "user_payment_intent": {"method": ctx.payment, "months": ctx.months, "handled_by": "finance"},
    }
    best_price = _vnd(card.best["price"]) if card.best else "N/A"
    task = turn_task or prompts.TASK_ADVISOR_VERDICT
    facts_json = json.dumps(facts, ensure_ascii=False, default=str)
    reply = llm.say("advisor", facts, ctx.message, _advisor_fallback(card, final), turn_task=task,
                    session_memory=_session_memory_view(ctx.session),
                    check=lambda m: _advisor_problem(m, final, facts_json, quality_known))
    return {
        "agent": "advisor",
        **reply,
        "structured_summary": f"{card.query}: {VERDICT_VI[final]}, giá tốt nhất {best_price}.",
        "card": card_dict,
    }


def _alt_label(a: dict) -> str:
    """The listing's own name, short: "Tai nghe Bluetooth True Wireless Redmi Buds 6 Play". Not the dataset query, which
    named a different edition in the real retest 01/12 ("xiaomi redmi buds 6" for a Buds 6 Play listing). Cut at a
    word, never mid-word ("... Âm Thanh Hi", 01/12 evening)."""
    return shop.display_name(a.get("name") or a.get("query") or "", width=70) or a.get("query", "")


def _advisor_alts_msg(ctx: "ChatContext", card: shop.Card, alternatives: list[dict], max_budget: int | None,
                      turn_task: str, transcript: list[dict] | None = None, wallet_ok: bool | None = None) -> dict:
    """@muasam suggesting same-type alternatives (Turn 2 counter-offer, or a "rẻ hơn" follow-up).

    wallet_ok: True when they passed @taichinh's wallet check, False when none did (the lighter fallback list: the text
    then says they are cheaper, not that they fit; real retest 01/12), None when not checked ("rẻ hơn" follow-up).
    A price seen only on a comparison site is labeled as such."""
    def one(a):
        ref = f", giá thấy qua {evidence.source_vi('websosanh')}, cần xác nhận" if a.get("price_is_reference") else ""
        return f"{_alt_label(a)} ({_vnd(a['price'])} tại {a['seller']}{ref})"
    alt_summary = "; ".join(one(a) for a in alternatives)
    if wallet_ok is False:
        lead = "Mình thấy vài mẫu cùng loại rẻ hơn, nhưng vẫn chưa vừa tiền rảnh hiện tại của bạn"
    elif max_budget is not None:
        lead = f"Mình lọc được vài mẫu cùng loại trong tầm {_vnd(max_budget)}"
    else:
        lead = "Mình lọc được vài mẫu cùng loại rẻ hơn"
    facts = {
        "original_product": card.query,
        "strategy": STRATEGY_VI.get(ctx.strategy, ctx.strategy),
        "max_budget": _vnd(max_budget) if max_budget is not None else None,
        "passed_wallet_check": wallet_ok,
        "alternatives": [{"name": _alt_label(a), "seller": a["seller"], "price": _vnd(a["price"]),
                          "price_seen_only_on_comparison_site": bool(a.get("price_is_reference"))}
                         for a in alternatives],
    }
    return {
        "agent": "advisor",
        **_say(ctx, "advisor", facts, f"{lead}: {alt_summary}.", turn_task, transcript),
        "structured_summary": f"Gợi ý {len(alternatives)} mẫu cùng loại: {alt_summary}.",
        # the name the list shows (web/src/app/page.tsx AlternativesBox); `query` stays what a click asks for
        "alternatives": [{**a, "label": shop.display_name(a.get("name") or a["query"])} for a in alternatives],
        "wallet_ok": wallet_ok,
        **({"max_budget": max_budget} if max_budget is not None else {}),
    }


def _finance_msg(ctx: "ChatContext", fin: finance.FinanceVerdict, item: dict,
                 verifying: bool = False, turn_task: str | None = None, transcript: list[dict] | None = None,
                 shop_verdict: str | None = None) -> dict:
    """@taichinh private wallet check on `item` (an offer dict with query/name/seller/price/url).

    verifying=True: the first alternative @muasam just listed after "Tìm mẫu rẻ hơn".
    shop_verdict: @muasam's verdict code on this item, None when it has none (an alternative, a typed price). Only
    "Mua ngay" lets @taichinh's text sound like a go-ahead ("yên tâm chốt"); the wallet is all it judges.
    """
    price = item["price"]
    fin_dict = asdict(fin) | {
        "verdict_vi": FIN_VI[fin.verdict],
        "strategy_vi": STRATEGY_VI.get(fin.strategy, fin.strategy),
        "price": price,
        "persona": ctx.persona.name,
        "item_query": item["query"],
        "item_name": item["name"],
        "seller": item["seller"],
        "url": item.get("url"),
    }
    verifying_item = _alt_label(item) if verifying else None
    safe = max(0, fin.safe_to_spend)
    short_today = _vnd(fin.pay_now - safe) if fin.pay_now > safe else None  # what today's payment is missing
    failed = [x for x in fin.checks if not x.ok]
    # the rule text says what, why and what to do (Khoa 02/12 on "Kiểm tra mẫu thay thế <a 70-character listing
    # name>: Về ví: nên chờ với giá 7.490.000đ.": not informative). Without @muasam's "Mua ngay" it is about the
    # wallet only, so it never reads as a go-ahead (review of 01/12 evening)
    name = (item.get("name") or item["query"]).split(",")[0]  # "Galaxy A17 , Kính Cường Lực ...": the model only
    who = f"{shop.display_name(name, width=40)} ({_vnd(price)}): " if verifying else ""
    said = FIN_VI[fin.verdict] if shop_verdict == "MUA_NGAY" else f"về ví thì {FIN_VI[fin.verdict].lower()}"
    if failed and failed[0].key == "safe_to_spend" and short_today:
        why = f", vì tiền rảnh đến ngày lương còn {_vnd(safe)}, thiếu {short_today}"
    elif failed and failed[0].key == "wants_budget":  # "Đồ công nghệ: còn 893.000đ" under envelopes
        v = failed[0].value
        why = f", vì hạn mức {v.replace(':', '')}" if ":" in v else f", vì quỹ hưởng thụ tháng này {v}"
    elif failed:
        why = f", vì {CHECK_VI[failed[0].key].lower()}: {failed[0].value}"
    else:
        why = f": đạt cả {len(fin.checks)} phép kiểm"
    head = f"{who}{said}{why}."
    # "trả sau 3 tháng được không" is answered with its numbers (3200, 02/12: the reply named only the envelope);
    # finance.check charges price / months + BNPL_FEE a month
    plan = None
    if ctx.payment in ("tra_sau", "tra_gop") and ctx.months >= 1:
        per_month, fee = round(price / ctx.months + BNPL_FEE), BNPL_FEE * ctx.months
        method = "Trả sau" if ctx.payment == "tra_sau" else "Trả góp"
        plan = {"method": method, "months": ctx.months, "per_month": _vnd(per_month), "fee_total": _vnd(fee)}
    # only the headline and one more sentence are shown (llm._split), the panel has the checks
    then = (f" {plan['method']} {plan['months']} tháng: khoảng {plan['per_month']}/tháng, phí {plan['fee_total']}."
            if plan else f" Nên làm: {fin.actions[0]}" if fin.actions else "")
    fallback = head[:1].upper() + head[1:] + then
    facts = {
        "target_item": verifying_item or "requested_product",
        "is_verifying_alternative": verifying,
        "item_price": _vnd(price),
        "verdict": fin_dict["verdict_vi"],
        "strategy": fin_dict["strategy_vi"],
        "is_essential": fin.is_essential,
        "work_hours": None if fin.out_of_reach else fin.work_hours,  # 6882 giờ công means nothing; months do
        "months_of_income": round(price / max(1, ctx.persona.income), 1) if fin.out_of_reach else None,
        "out_of_reach": fin.out_of_reach,
        "cooling_days": fin.cooling_days,
        # what is left until payday AFTER paying today; safe_to_spend in checks is BEFORE this purchase
        "free_cash_after_purchase": _vnd(fin.safe_to_spend - fin.pay_now) if 0 < fin.pay_now <= fin.safe_to_spend else None,
        # the shortfall, so Claude can say it: a sum it worked out itself failed the money check (7 of them on 8200,
        # 02/12) and the rule text replaced its words
        "missing_for_today": short_today,
        "payment_plan": plan,  # the user asked to pay later: say the monthly amount and the total fee
        "pays_now": fin.pay_now > 0,
        "max_budget": _vnd(fin.max_budget) if fin.max_budget is not None else None,
        "envelope": fin.envelope_info,
        "shopping_verdict": VERDICT_VI.get(shop_verdict or "", "@muasam chưa đánh giá món này"),
        "shopping_says_buy": shop_verdict == "MUA_NGAY",
        "recommended_actions": fin.actions,
        "checks": [{"name": CHECK_VI[x.key], "passed": x.ok, "value": x.value, "detail": x.detail} for x in fin.checks],
    }
    return {
        "agent": "finance",
        "private": True,
        "finance": fin_dict | ({"plan": plan} if plan else {}),  # the panel shows it whatever Claude writes
        **_say(ctx, "finance", facts, fallback, turn_task, transcript),
        "structured_summary": f"Kiểm ví {verifying_item or 'món chính'} ({_vnd(price)}): {fin_dict['verdict_vi']}.",
    }


def _note(agent: str, headline: str, points: list[str] | None = None, private: bool = False,
          options: list[str] | None = None) -> dict:
    """Rule-written chat message (no LLM): greetings, refusals, clarifications, not-found. `options`: replies the web
    shows as buttons; a click sends the text."""
    points = points or []
    return {"agent": agent, "headline": headline, "points": points, "text": " ".join([headline, *points]),
            **({"private": True} if private else {}), **({"options": options} if options else {})}


REFUSAL = _note("advisor", "Mình không hỗ trợ yêu cầu này.",
                ["Mua bán người, vũ khí, chất cấm, giấy tờ giả hay hàng cấm là vi phạm pháp luật, mình sẽ không tìm kiếm.",
                 "Nếu bạn cần mua một món hàng hợp pháp, cứ gõ tên hoặc dán link nhé."])
GREETING = _note("advisor", "Chào bạn! Mình là Mua sắm, trợ lý AI, cùng @taichinh xem giúp bạn trước khi trả tiền.",
                 ["Gõ tên món hoặc dán link: mình so giá nhiều nơi, lọc review và chọn nơi bán đáng tin.",
                  "@taichinh kiểm món đó với ví của bạn tháng này, chỉ mình bạn thấy.",
                  "Ví dụ: “tai nghe sony wh-1000xm5 có nên mua không?”"])
OFF_TOPIC = _note("advisor", "Việc này nằm ngoài phần mình làm được.",
                  ["Mình chỉ giúp chọn món hàng, nơi mua và kiểm chi tiêu.", "Bạn đang định mua gì không?"])
# a question about a product that is not about buying it (repair, setup, use): same headline, a pointer to what helps
OFF_TOPIC_PRODUCT = _note("advisor", "Việc này nằm ngoài phần mình làm được.",
                          ["Mình chỉ giúp quyết định mua: chọn món, so giá, chọn nơi bán và kiểm ví. Sửa chữa, cách "
                           "dùng hay xử lý lỗi thì hãng hoặc nơi bảo hành sẽ giúp bạn chính xác hơn.",
                           "Nếu bạn định mua món mới hay linh kiện thay thế, cứ gõ tên món đó nhé."])


def _item_label(text: str) -> str:
    """What the user wants to buy, minus "@taichinh", "mua", "tìm"...: "mua cơm gà" -> "cơm gà"."""
    text = re.sub(r"@\w+", "", text).strip()
    return re.sub(r"^(mình\s+|tôi\s+|tui\s+)?(muốn\s+|định\s+)?(mua|tìm|xem)\s+", "", text, flags=re.I).strip()[:60]


def _price_check(ctx: "ChatContext", label: str, price: int) -> dict:
    """@taichinh on a price the user volunteered for an item we have no offers for (e.g. "cơm gà 45k").
    We never ask for a typed price (Khuy, 29/11); this only reads one the user already wrote."""
    item = {"query": label, "name": label, "seller": "", "price": price}
    task = prompts.TASK_USER_PRICE.format(item=label, price=_vnd(price))
    return _finance_msg(ctx, _check(ctx, price, None), item, turn_task=task)


def _live_status_vi(sources: dict) -> str:
    """Why the live sites gave nothing, site by site ("Shopee đọc được 1 tin nhưng không thấy giá; Lazada đang tạm
    dừng, chưa so được giá ở đó"). `sources` as live.merge leaves them (n = priced rows, plus "unpriced")."""
    return "; ".join(g for s, v in (sources or {}).items() if (g := evidence.source_gap_vi(s, v)))


def _retail_checked_vi(info: dict | None) -> str | None:
    """Which trusted retailers were looked at for an off-list product and what each one's page said ("CellphoneS
    (hết hàng), FPT Shop (không có trang bán mẫu này)"); None when that source did not run."""
    said = evidence.retail_checked_vi(info)
    w = evidence.websearch_vi((info or {}).get("web_search"))
    if (info or {}).get("mode") == "open":  # the open web search on sellers reviewed for this category (01/12)
        if info.get("status") == "no_sellers":
            return "Nhóm hàng này mình chưa có nơi bán nào được kiểm trước, nên chưa tìm thêm trên web."
        if said:
            return f"Mình cũng đã xem trang của các nơi bán đã kiểm trước: {said}" + (f" ({w})" if w else "") + "."
        return f"Mình cũng đã {w}." if w else None
    return (f"Mình cũng đã xem trang các chuỗi bán lẻ uy tín: {said}" + (f" ({w})" if w else "") + ".") if said else None


def _not_found(ctx: "ChatContext", product_text: str, live_tried: bool = False, live_sources: dict | None = None,
               retail_sources: dict | None = None) -> dict:
    """Reply when the product is not in the crawled data: check a price the user wrote, else say so and offer the
    nearest items or a wallet question.

    live_tried: Shopee and Lazada were asked live (live.py) and gave no priced listing either; live_sources says why.
    retail_sources: the trusted retailers' status (retail/catalog.py); with live prices on it is live_sources["retail"].
    A pasted link is called "link bạn gửi", never echoed raw (real retest 01/12 showed a 100-character URL)."""
    live_sources = dict(live_sources or {})
    retail_sources = live_sources.pop("retail", None) or retail_sources
    retail_said = _retail_checked_vi(retail_sources)
    link = re.search(r"https?://\S+", product_text)
    if link:
        site = next((name for host, name in (("shopee", "Shopee "), ("lazada", "Lazada "), ("tiki", "Tiki "))
                     if host in link.group(0)), "")
        label = f"link {site}bạn gửi"
    else:
        label = _item_label(product_text) or product_text[:60]
    price = shop.parse_vnd(ctx.message)
    if price and not link:
        return _price_check(ctx, label, price)
    near = shop.suggest(product_text)
    # a named kind keeps only suggestions of that group ("laptop cho sinh viên" was offered "viên sủi Berocca", 02/12)
    groups = {KIND_GROUP[k] for k in KIND_WORDS.findall(shop.fold(product_text)) if k in KIND_GROUP}
    if groups:
        near = [n for n in near if shop.category_of(n) in groups]
    # a kind the bot sells, named without a model and with nothing near in the data ("laptop cho sinh viên", "tư vấn
    # điện thoại"): ask which one, never "chưa có dữ liệu" (02/12, spec #5); "cơm gà" is not such a kind
    if not near and not link and not any(ch.isdigit() for ch in product_text) and (
            ctx.intent.get("category") in sellers.CATEGORIES or KIND_WORDS.search(shop.fold(product_text))):
        return _ask_kind(product_text)
    if near and not any(ch.isdigit() for ch in product_text):  # brand or type without a model: ask which one
        return {**_note("advisor", "Bạn muốn mẫu nào?", [f"Mình đang có: {', '.join(near)}.",
                                                         "Gõ tên mẫu hoặc dán link để mình so giá chính xác."]),
                "kind": "ask_model"}
    # before 01/12 this invited a Tiki/Lazada link (the engine cannot read a link outside its data) and a typed price
    # (Khuy decided on 29/11 never to ask users to type prices)
    status = _live_status_vi(live_sources) if live_tried else ""
    where = (f"Mình đã hỏi trực tiếp: {status}. Mình không đoán giá; bạn thử lại sau ít phút hoặc gõ tên kèm số model."
             if status else
             "Mình đã hỏi thêm Shopee và Lazada nhưng chưa thấy tin bán có giá cho món này, và mình không đoán giá."
             if live_tried else
             "Chưa nơi bán nào mình kiểm được có giá cho món này, và mình không đoán giá."
             if retail_said else
             "Món ngoài danh sách thì mình chưa so giá được, kể cả khi bạn dán link, và mình không đoán giá.")
    points = ([f"Gần nhất mình có: {', '.join(near)}."] if near else []) + [
        where, *([retail_said] if retail_said else []), "Bạn vẫn hỏi @taichinh được về ví của bạn tháng này."]
    scope = "" if live_tried or retail_said else f" (bản thử mới quét {shop.product_count()} món)"
    return _note("advisor", f"Mình chưa có dữ liệu cho “{label}”{scope}.", points)


# kinds of product the bot looks up (folded, whole words), for a request that names one without a model
KIND_WORDS = re.compile(r"\b(laptop|may tinh|dien thoai|smartphone|tai nghe|loa|tivi|tu lanh|may giat|dieu hoa|dong ho"
                        r"|chuot|ban phim|man hinh|card do hoa|may anh|may say toc|noi com|noi chien|may loc|may hut bui"
                        r"|sua rua mat|kem chong nang|kem duong|ban chai dien|binh giu nhiet|ly giu nhiet)\b")


# the dataset group of a kind, to keep suggestions in it (dataset categories: phone, computer, audio, home, beauty...)
KIND_GROUP = {"laptop": "computer", "may tinh": "computer", "chuot": "computer", "ban phim": "computer",
              "man hinh": "computer", "card do hoa": "computer", "dien thoai": "phone", "smartphone": "phone",
              "tai nghe": "audio", "loa": "audio", "tivi": "home", "tu lanh": "home", "may giat": "home",
              "noi com": "home", "noi chien": "home", "may hut bui": "home", "sua rua mat": "beauty",
              "kem chong nang": "beauty", "kem duong": "beauty"}


def _ask_kind(product_text: str) -> dict:
    """A request naming only a kind of product, with no listings to show as examples: ask which model or what for.
    The bot never asks for a budget (a budget the user states is kept: brief.py)."""
    kind = re.sub(r"^(tư vấn|cần mua|muốn mua|mua|tìm)\s+", "", product_text.strip(), flags=re.I)[:40]
    return {**_note("advisor", f"Bạn muốn {kind} nào? Mình cần tên mẫu để so giá đúng sản phẩm.",
                    ["Gõ tên mẫu kèm số model (hoặc dán link), hoặc nói nhu cầu chính và hãng bạn thích; muốn thì kèm "
                     "tầm giá."]), "kind": "ask_model"}


def _ask_model(product_text: str, query: str, data: dict) -> dict:
    """Live rows found, but the request names no model: ask which one instead of comparing different models."""
    seen, names = set(), []
    kind = shop._product_subtype(query)  # a fryer request never lists phones as examples (real retest 01/12)
    # a kind with no model ("laptop") matches no listing by model: then its examples are titles naming that kind
    offers = sorted(data["offers"], key=lambda o: o.get("price") or 0)
    if not shop.model_numbers(query) and all(shop.match(query, o["name"], o.get("url")) == "DIFFERENT" for o in offers):
        need = set(shop.tokens(query)) - shop.CONNECTIVITY
        offers = [o for o in offers if need <= set(shop.tokens(o["name"])) and not shop.attrs(o["name"], o.get("url")).used]
    else:
        offers = [o for o in offers if shop.match(query, o["name"], o.get("url")) != "DIFFERENT"]
    for o in offers:
        if kind and (k := shop._product_subtype(o["name"])) and k != kind:
            continue
        # a seller's own price in its title ("... 800k") is not a price the bot checked (scenario R10, 02/12)
        name = re.sub(r"\s{2,}", " ", MONEY.sub("", shop.display_name(o["name"]))).strip(" -–,|")
        key = shop.fold(name)[:40]
        if key not in seen:
            seen.add(key)
            names.append(name)
        if len(names) == 3:
            break
    srcs = ", ".join(evidence.source_vi(s) for s, v in data["sources"].items() if v.get("n"))
    if not names:
        return _note("advisor", f"Mình chưa thấy tin bán đúng loại “{product_text[:50]}” trên {srcs}.",
                     ["Gõ tên kèm số model (hoặc dán link Shopee, Lazada) để mình tìm đúng sản phẩm."])
    return {**_note("advisor", f"Bạn muốn mẫu nào? “{product_text[:50]}” trên {srcs} có nhiều mẫu khác nhau, giá khác nhau.",
                    [f"Ví dụ: {'; '.join(names)}.",
                     "Gõ tên mẫu (hoặc dán link), hoặc nói tầm giá / “mẫu nào cũng được” để mình lọc giúp."],
                    options=["Mẫu nào cũng được"]), "kind": "ask_model"}


def _wallet_overview(persona: finance.Profile, strategy: str) -> dict:
    """@taichinh answer to a general money question with no product: what is safe to spend right now."""
    probe = finance.check(1, persona, strategy=strategy)  # a 1đ item: read the budget checks without a purchase
    vals = {c.key: c for c in probe.checks}
    g = persona.goal
    points = [vals["safe_to_spend"].detail] if "safe_to_spend" in vals else []
    points.append(f"Mục tiêu “{g['name']}”: đã có {_vnd(g['saved'])} / {_vnd(g['target'])}, góp {_vnd(g['monthly'])}/tháng.")
    head = f"Tiền rảnh đến ngày lương của bạn hiện là {vals['safe_to_spend'].value}." if "safe_to_spend" in vals else \
        "Mình tóm tắt ví của bạn như sau."
    return _note("finance", head, points[:2] + ["Gõ tên món bạn định mua, mình kiểm cụ thể món đó."], private=True)


def _ask_product_prompt() -> dict:
    """Return a neutral prompt asking the user to enter a product name or link."""
    return _note("advisor", "Bạn muốn mua gì? Gõ tên sản phẩm hoặc dán link.", ["Ví dụ: " + EXAMPLES[0]])


@dataclass
class ChatContext:
    """Normalized request context shared between Layer 1 intent handlers and Layer 2 room orchestration."""

    message: str
    persona_key: str  # key into finance.PERSONAS; with user_id it scopes the watchlist
    user_id: str      # the browser's id (api.UserId); "" for clients that send none
    store: memory.MemoryStore
    session: dict
    persona: finance.Profile
    strategy: str
    intent: dict
    payment: str
    months: int


def _select_targets(intent: dict) -> list[str]:
    """Resolve which agents should answer Turn 1 from parsed target/intent."""
    target = intent["target_agent"]
    if target == "finance" or intent["intent"] == "finance_question":
        return ["finance"]
    # "trả sau 5 tháng thì sao" on the product already shown: a new way to pay is @taichinh's question; @muasam's card
    # is unchanged (3200, 01/12: only @muasam answered, with the same card and "hỏi bên @taichinh nhé")
    if intent["intent"] == "follow_up" and intent.get("payment", "unknown") != "unknown" and target != "advisor":
        return ["finance"]
    if target == "advisor" or intent["intent"] == "follow_up":
        return ["advisor"]
    return ["advisor", "finance"]


def _batch_evaluate_alternatives(
    ctx: "ChatContext", candidates: list[dict], category: str | None
) -> tuple[list[dict], finance.FinanceVerdict | None, list[dict]]:
    """Wallet-check every candidate ("Tìm mẫu rẻ hơn").

    Returns (passed_alts, verdict_of_top_passed, lighter_alts): lighter_alts is the fallback list when none pass.
    """
    checked = [(alt, _check(ctx, alt["price"], category)) for alt in candidates]
    passed = sorted(((a, v) for a, v in checked if v.verdict != "NEN_CHO"), key=lambda av: av[1].verdict != "MUA_DUOC")
    if passed:
        return [a for a, _ in passed], passed[0][1], []
    return [], None, candidates


@dataclass
class RoomState:
    """One turn on the session product: @muasam's card and @taichinh's wallet check, side by side.

    Alternatives are not posted on their own any more: with "Nên chờ" the turn used to grow into four messages and
    three panels (@muasam's cheaper models, then @taichinh re-checking one) and people could not tell where to look
    (Khoa 02/12). The wallet panel's "Tìm mẫu vừa ví hơn" asks for them (_handle_cheaper_followup)."""

    ctx: ChatContext
    card: shop.Card
    fin: finance.FinanceVerdict | None
    targets: list[str]

    @classmethod
    def build(cls, ctx: ChatContext) -> "RoomState":
        """The shopping card and the wallet check for the session product."""
        crawl_data = ctx.session["data"]
        card = _recommend(ctx, crawl_data)
        price = card.best["price"] if card.best else 0
        # no wallet check against a price nobody in Vietnam sells at (02/12: "thiếu 437.950.000đ" for a Gmarket listing)
        fin = _check(ctx, price, crawl_data.get("category")) if price and card.price_confidence != "unverified" else None
        # the viewed product keeps @muasam's verdict: the wallet one is recomputed where it is shown (compare), and a
        # stored "Chờ đến ngày lương" reached @muasam's wording and its compare column (03/12)
        if card.best:
            memory.record_product(ctx.session, ctx.session["query"], card.best["name"], price, card.best["seller"],
                                  crawl_data.get("category"), card.verdict)
        return cls(ctx=ctx, card=card, fin=fin, targets=_select_targets(ctx.intent))

    def run(self) -> Iterator[dict]:
        """Both agents in parallel; @muasam never sees the personal budget."""
        both = self.targets == ["advisor", "finance"]
        # the card is @muasam's own verdict, always: "Chờ đến ngày lương" is about the wallet, which @muasam never sees,
        # and it showed on a card @muasam posted alone (03/12). The wallet verdict lives in @taichinh's panel.
        verdict = self.card.verdict
        best = {**self.card.best, "query": self.ctx.session["query"]} if self.card.best else None
        with ThreadPoolExecutor(2) as ex:
            futures = []
            if "advisor" in self.targets:
                task = prompts.TASK_ADVISOR_INITIAL if both else None
                futures.append(ex.submit(_advisor_card_msg, self.ctx, self.card, verdict, turn_task=task))
            if "finance" in self.targets and self.fin:
                futures.append(ex.submit(_finance_msg, self.ctx, self.fin, best, shop_verdict=self.card.verdict))
            yield from (f.result() for f in futures)
        if "finance" in self.targets and not self.fin and self.card.best and self.card.price_confidence == "unverified":
            b = self.card.best
            yield _note("finance", f"Về ví thì mình chưa tính được: giá {_vnd(b['price'])} chỉ thấy ở {b['seller']} (nơi bán "
                                   "nước ngoài), chưa phải giá bán trong nước.",
                        ["Khi có giá ở nơi bán trong nước, mình sẽ kiểm tiền rảnh, hạn mức và trả sau theo giá đó."],
                        private=True)


def _static_handler(note: dict) -> Callable[[ChatContext], Iterator[dict]]:
    """Create a zero-LLM Layer 1 handler returning a fixed system note."""
    def _handle(_ctx: ChatContext) -> Iterator[dict]:
        yield note

    return _handle


for _msg, _kind in ((REFUSAL, "refuse"), (OFF_TOPIC, "off_topic"), (OFF_TOPIC_PRODUCT, "off_topic")):
    _msg["kind"] = _kind  # graders read what a reply did from `kind`, not from its wording
THANKS = re.compile(r"^\s*(cam on|cams on|thank|thanks|tks|thanks you)\b")


def _smalltalk_reply(ctx: ChatContext) -> dict:
    """The full introduction once per chat; after that a one-line reply that says where the chat is (a tester saying
    "hello" four times got the same four-line introduction four times, 02/12)."""
    folded = shop.fold(ctx.message)
    if not ctx.session.get("recent_turns") and not THANKS.match(folded):
        return {**GREETING, "kind": "greet"}
    recent = ctx.session.get("recent_products") or []
    about = recent[-1].get("name") if recent else (ctx.session.get("brief") or {}).get("product_type")
    head = "Không có gì nha!" if THANKS.match(folded) else "Chào bạn, mình vẫn ở đây."
    point = (f"Mình vẫn đang theo “{shop.display_name(about)[:50]}”: bạn hỏi tiếp hoặc gõ món khác nhé." if about
             else "Bạn gõ tên món hoặc dán link để mình xem giúp nhé.")
    return {**_note("advisor", head, [point]), "kind": "greet"}


def _handle_unclear(ctx: ChatContext) -> Iterator[dict]:
    """Ask a concise clarifying question when the user's product need is too vague."""
    # Khuy 01/12: never ask for a price range; the bot does not search by price, so the answer would change nothing
    # the bot never asks for a budget (a budget the user states is kept: brief.py)
    question = ctx.intent.get("clarify") or ""
    if not question or re.search(r"tam gia|ngan sach|bao nhieu tien|khoang gia", shop.fold(question)):
        question = "Bạn đang tìm món nào?"
    yield {**_note("advisor", question, ["Gõ loại món (có thể kèm tầm giá), tên mẫu hoặc dán link nhé."]),
           "kind": "ask_type"}


def _handle_product_flow(ctx: ChatContext) -> Iterator[dict]:
    """Run the Layer 2 RoomState discussion on the product currently bound to the session."""
    yield from RoomState.build(ctx).run()


def _handle_watchlist_list(ctx: ChatContext) -> Iterator[dict]:
    """List saved cooling-off watchlist items and compare each price with current safe_to_spend."""
    items = ctx.store.list_watchlist(ctx.persona_key, ctx.user_id)
    if not items:
        yield _note(
            "finance",
            "Bạn chưa lưu món nào vào danh sách chờ nguội.",
            ["Khi thấy món cần cân nhắc, bấm 'Lưu chờ nguội' hoặc nhắn 'lưu chờ nguội' để mình theo dõi giúp bạn."],
            private=True,
        )
        return

    probe = finance.check(1, ctx.persona, strategy=ctx.strategy)
    safe_now = max(0, probe.safe_to_spend)
    points = [
        f"{it['query']} ({_vnd(it['price'])}) — "
        + ("đủ tiền rảnh ngay" if it["price"] <= safe_now else f"thiếu {_vnd(it['price'] - safe_now)}")
        for it in items[:3]
    ]
    yield _note(
        "finance",
        f"Bạn đang có {len(items)} món trong danh sách chờ nguội (tiền rảnh hiện {_vnd(safe_now)}).",
        points,
        private=True,
    )


def _handle_buy(ctx: ChatContext) -> Iterator[dict]:
    """"Chốt mua" (03/12): the user has decided, so no more advice. One card, written by code: where to buy (the shop
    asked for when it sells this, else one line saying so, then the best one), how to pay with @taichinh's numbers, and
    at most 2 things to check before paying. Nothing is ordered or paid here, and the wallet is not charged: the card's
    "Đã mua · trừ vào ví" button does that in the browser, and only when the user presses it."""
    data = ctx.session.get("data")
    if not ctx.session.get("query") or not data:
        yield _ask_product_prompt()
        return
    card = _recommend(ctx, data)
    name = card.display or ctx.session["query"]
    if not card.best:
        yield _note("advisor", f"Mình chưa có giá rõ ràng của {name} để chốt.",
                    ["Bạn dán link trang bán, mình kiểm giá rồi chốt cùng bạn."])
        return
    offer, lines = card.best, []
    want = ctx.intent.get("buy_at") or ""
    if want:
        f = shop.fold(want)
        asked = next((o for o in card.offers if f in shop.fold(o["seller"]) or shop.fold(o["seller"]) in f), None)
        if asked:
            offer = asked
        else:
            shown = want if "." in want else want.title()  # "nguyễn kim" -> "Nguyễn Kim"; a domain stays as written
            lines.append(f"{shown} chưa có tin bán {name} trong dữ liệu mình đọc được; nơi bán tốt nhất hiện có là "
                         f"{card.best['seller']}.")
    price, category = offer["price"], data.get("category")
    later = ctx.payment if ctx.payment in ("tra_sau", "tra_gop") else "tra_sau"
    months = ctx.months if ctx.payment in ("tra_sau", "tra_gop") and ctx.months > 1 else 3
    per_month = round(price / months + BNPL_FEE)  # finance.check charges the same
    options = [
        {"key": "tra_ngay", "label": "Trả ngay", "line": _vnd(price), "pay_now": price, "bnpl": 0},
        {"key": later, "label": f"{'Trả góp' if later == 'tra_gop' else 'Ví Trả Sau'} {months} tháng",
         "line": f"khoảng {_vnd(per_month)}/tháng · phí {_vnd(BNPL_FEE * months)}",
         # trả góp takes a month today; Ví Trả Sau's first month falls due before payday
         "pay_now": per_month if later == "tra_gop" else 0, "bnpl": 0 if later == "tra_gop" else per_month},
    ]
    chosen = 1 if ctx.payment in ("tra_sau", "tra_gop") else 0
    for o, m in zip(options, (1, months)):  # @taichinh's one line for each way to pay: switching it on the card updates it
        fin = finance.check(price, ctx.persona, o["key"], m, strategy=ctx.strategy, category=category)
        failed = next((c for c in fin.checks if not c.ok), None)
        why = ("" if not failed
               else f"hạn mức {failed.value.replace(':', '')}" if failed.key == "wants_budget" and ":" in failed.value
               else f"tiền rảnh đến ngày lương chỉ {failed.value}" if failed.key == "safe_to_spend"
               else f"{CHECK_VI[failed.key].lower()}: {failed.value}")
        o["wallet"] = (f"Về ví: @taichinh khuyên {FIN_VI.get(fin.verdict, fin.verdict).lower()}" + (f", vì {why}" if why else "")
                       + ". Quyết định là của bạn." if fin.verdict != "MUA_DUOC" else "")
    if offer is not card.best:
        lines.append(f"Nơi bot chọn là {card.best['seller']} ({_vnd(card.best['price'])}).")
    lines.append("Bạn đặt hàng và thanh toán trên trang bán; mình không đặt đơn thay bạn.")
    # the shop asked for and not found is said first, then the best one (03/12)
    head = f"Chốt {name}: mua ở {offer['seller']}, {_vnd(price)}."
    if want and offer is card.best and lines and lines[0].endswith(f"{card.best['seller']}."):
        head, lines = lines[0], lines[1:]
    yield {
        **_note("advisor", head, lines),
        "kind": "buy_ready",
        "buy": {
            "query": ctx.session["query"], "name": name, "seller": offer["seller"], "price": price,
            "url": offer.get("url"), "price_is_reference": bool(offer.get("price_is_reference")),
            "options": options, "chosen": chosen, "todo": card.next_checks[:2],
            "category": category, "envelope": CATEGORY_TO_ENVELOPE.get(category or ""),
        },
    }


def _handle_watchlist_save(ctx: ChatContext) -> Iterator[dict]:
    """Save the active product into the user's persistent cooling-off watchlist."""
    if not ctx.session.get("query") or not ctx.session.get("data"):
        yield _ask_product_prompt()
        return

    crawl_data = ctx.session["data"]
    card = _recommend(ctx, crawl_data)
    if not card.best:
        yield _note("finance", "Món này chưa có giá rõ ràng để lưu theo dõi.", private=True)
        return

    fin = _check(ctx, card.best["price"], crawl_data.get("category"))
    reason = fin.actions[0] if fin.actions else FIN_VI.get(fin.verdict, fin.verdict)
    ctx.store.upsert_watchlist({
        "user_id": ctx.user_id,
        "persona": ctx.persona_key,
        "query": ctx.session["query"],
        "name": card.best["name"],
        "price": card.best["price"],
        "seller": card.best["seller"],
        "url": card.best.get("url"),
        "reason": reason,
        "cooling_days": fin.cooling_days,
        "payday": ctx.persona.payday,
    })
    yield _note(
        "finance",
        f"Đã lưu {ctx.session['query']} ({_vnd(card.best['price'])}) vào danh sách chờ nguội.",
        [reason, f"Ngày lương dự kiến: ngày {ctx.persona.payday}."],
        private=True,
    )


def _handle_compare_followup(ctx: ChatContext) -> Iterator[dict]:
    """Compare the last 2-3 products viewed in session working memory across shopping and wallet fit."""
    yield from _compare(ctx, ctx.session["recent_products"][-3:])  # router guarantees at least 2


def _compare(ctx: ChatContext, products: list[dict]) -> Iterator[dict]:
    """@muasam's comparison of these viewed products: price, seller, its verdict and the wallet's."""
    compared = []
    for p in products:
        f = _check(ctx, p["price"], p.get("category"))
        compared.append({
            "query": p["query"],
            "price": _vnd(p["price"]),
            "price_num": p["price"],
            "seller": p["seller"],
            "shop_verdict": VERDICT_VI.get(p["verdict"], p["verdict"]),
            "wallet_verdict": FIN_VI.get(f.verdict, f.verdict),
            "fits_wallet": f.verdict != "NEN_CHO",
        })

    cheapest = min(compared, key=lambda x: x["price_num"])
    passing = [x for x in compared if x["fits_wallet"]]
    rec = passing[-1] if passing else cheapest
    fb = f"So {len(compared)} món vừa xem, {rec['query']} ({rec['price']}) hợp lý hơn lúc này ({rec['wallet_verdict']})."
    summary_points = [f"{c['query']}: {c['price']} tại {c['seller']} — ví: {c['wallet_verdict']}" for c in compared]

    reply = _say(ctx, "advisor", {"compared_items": compared, "recommended": rec["query"]}, fb, prompts.TASK_COMPARE)
    yield {
        "agent": "advisor",
        "headline": reply["headline"],
        "points": reply.get("points") or summary_points[:3],
        "text": reply["text"],
        "structured_summary": fb,
        # the compared items with their prices: the numbers in the words come from here (scenario R09, 02/12)
        "compared": [{k: c[k] for k in ("query", "price_num", "seller", "shop_verdict", "wallet_verdict")} for c in compared],
    }


def _handle_compare_too_few(ctx: ChatContext) -> Iterator[dict]:
    """"So sánh các món vừa xem" with fewer than two priced products: say what there is to compare instead of repeating
    the last card (Khuy's retest 01/12 evening: the iPhone 12 mini had no listing, so only the Soundcore had a price)."""
    seen = ctx.session.get("recent_products", [])
    have = "; ".join(f"{p['query']} ({_vnd(p['price'])})" for p in seen)
    yield _note("advisor", f"Mới có {len(seen)} món có giá để so" + (f": {have}." if have else "."),
                ["Món nào bot chưa tìm được tin bán đúng thì chưa có giá nên chưa so được.",
                 "Bạn gõ thêm tên một món nữa, rồi bấm “So sánh các món vừa xem”."])


WORKING_VI = {("advisor", "finance"): "Mua sắm đang so giá, Tài chính đang kiểm ví",
              ("advisor",): "Mua sắm đang xem lại món này", ("finance",): "Tài chính đang kiểm ví"}


def working_line(handler: Callable, ctx: ChatContext) -> dict | None:
    """The first status line of a room turn, naming only the bots that will answer (Khoa 01/12: the web said "Mua sắm
    & Tài chính đang xem" on every turn, a wallet-only one too). A newly named product sends its own lines ("Đang đọc
    giá Shopee, Lazada cho ..."), and other handlers are quick or send their own."""
    if handler not in (_handle_product, _handle_follow_up, _handle_finance_question) or (
            handler is _handle_product and ctx.intent.get("product_text")):
        return None
    targets = tuple(_select_targets(ctx.intent))
    return {"progress": WORKING_VI[targets], "agents": list(targets)}


def _handle_finance_question(ctx: ChatContext) -> Iterator[dict]:
    """General wallet question: a quoted price for an unknown item, an overview if no product yet,
    else @taichinh on the session product."""
    price = shop.parse_vnd(ctx.message)
    text = ctx.intent.get("product_text") or ""
    if price and (not ctx.session.get("query") or (text and not shop.resolve(text))):
        yield _price_check(ctx, _item_label(text) or "món bạn nhắc", price)
        return
    if not ctx.session.get("query"):
        yield _wallet_overview(ctx.persona, ctx.strategy)
        return
    yield from _handle_product_flow(ctx)


def _cheaper_live(ctx: ChatContext, card: shop.Card, caps: list[int]) -> Generator[dict, None, tuple[list[dict], int | None]]:
    """Cheaper products of the same kind, searched live on Shopee and Lazada by the product's type ("sữa rửa mặt"):
    Claude names the type, shop.cheaper_same_type decides which listings count (01/12: the bot is no longer limited
    to the 150 crawled items, so neither are its alternatives)."""
    query = ctx.session["query"]
    name = card.best["name"] if card.best else query
    kind = (llm.product_type(name)
            or " ".join(w for w in shop.tokens(shop.fold(query)) if w in shop.STOP and w not in shop.NON_TYPE))
    if not kind:
        return [], None
    # a graphics card's line (RTX, GTX, RX): "card đồ họa" alone listed GT 610s and fakes, and the band under the
    # RTX 5090's price (a 438.552.000đ listing) left out the RTX 5070 and 5060 the user wanted (Khoa 02/12).
    # ponytail: GPU lines only; a model-family table when other products need "same line, lower tier"
    model = re.search(r"\b(rtx|gtx|rx)\s?-?(\d{3,4})\b", shop.fold(name))
    line = model.group(1) if model else None
    search = f"{kind} {line}" if line else kind
    yield {"progress": f"Đang tìm {search} rẻ hơn trên Shopee, Lazada (thường 10-25 giây)"}
    resp = yield from _with_progress(lambda: live.fetch(search), "Vẫn đang tìm trên Shopee, Lazada")
    rows = [live.offer_row(o, kind, None) for o in resp.get("offers", []) if o.get("source") in live.SITES and o.get("price")]
    floor = None
    if line:  # only that line, and nothing far under its usual price (fakes and parts sell at 100.000đ)
        rows = [r for r in rows if re.search(rf"\b{line}\s?-?\d", shop.fold(r["name"]))]
        floor = 0.3 * statistics.median(r["price"] for r in rows) if rows else None
    # the same generation first (an RTX 5090 user asked for a 5070 or 5060 and got 3060s, the best sellers; 02/12):
    # RTX/GTX 5090 -> "50", RX 7900 -> "7"
    pools = [rows]
    if model:
        gen = model.group(2)[:1] if line == "rx" else model.group(2)[:-2]
        pools.insert(0, [r for r in rows if re.search(rf"\b{line}\s?-?{gen}\d", shop.fold(r["name"]))])
    for cap in caps:  # one search, read against each cap in turn (caps: _cheaper_caps)
        for pool in pools:
            if alts := shop.cheaper_same_type(pool, line or kind, query, cap, ctx.session.get("rejected_items") or (),
                                              current_name=name, current_price=card.best["price"] if card.best else None,
                                              # a lower tier has less memory: "12G" on an RTX 5070 read as 12 g
                                              floor=floor, sizes=not line):
                return alts, cap
    return [], None


def _cheaper_caps(fin: finance.FinanceVerdict, price: int) -> tuple[list[int], int | None]:
    """The price caps "rẻ hơn" tries in order, and the wallet's one. Khoa 01/12: the cap was the price minus 1đ, ranked
    closest to it, so a 15.490.000đ iPhone got 14.990.000đ phones and @taichinh said "nên chờ" again. Now as on Turn 2:
    first what the wallet allows (the strategy's limit, or the free cash when it says wait); then, when it says wait,
    half the price (the cheapest first), else at least ALT_MIN_SAVING cheaper. A cap under ALT_WIDE_MIN_SHARE of the
    price is dropped: only junk sells that low."""
    wallet = fin.max_budget if fin.max_budget else (fin.safe_to_spend if fin.verdict == "NEN_CHO" else None)
    wallet = min(wallet, price - 1) if wallet and wallet > 0 else None
    wide = ALT_FALLBACK_CAP_SHARE if fin.verdict == "NEN_CHO" else 1 - ALT_MIN_SAVING
    caps = [c for c in dict.fromkeys((wallet, int(price * wide))) if c and c > ALT_WIDE_MIN_SHARE * price]
    return caps, wallet


# "rẻ hơn" said which way: the same product at another seller, or another model (Khoa 02/12: "vậy mẫu card đồ họa rẻ
# hơn" after an RTX 5090 meant an RTX 5070 or 5060, and nothing told the bot which)
SAME_MODEL = re.compile(r"cung mau|cung san pham|mau nay|noi ban (khac|re)|cho khac|shop khac|cung loai nay")
OTHER_MODEL = re.compile(r"mau khac|dong khac|doi khac|phien ban khac|ban khac|hang khac|loai khac|doi thap|ban thap")
ASK_SAME, ASK_OTHER = "Cùng mẫu này, tìm nơi bán rẻ hơn", "Tìm mẫu khác rẻ hơn"


# "cao cấp hơn", "mắc hơn", "xịn hơn": the other way; the action enum has no "pricier", so Claude may label it cheaper
PRICIER_WORDS = re.compile(r"\b(cao cap|mac|dat|xin|sang|tot) hon\b")


def _cheaper_scope(ctx: ChatContext) -> str | None:
    """"same", "other" or None (ask). A rejection ("Bỏ qua Xiaomi, xem mẫu khác") always means another model."""
    folded = shop.fold(ctx.message)
    if ctx.intent.get("rejected") or OTHER_MODEL.search(folded):
        return "other"
    return "same" if SAME_MODEL.search(folded) else None


def _ask_cheaper_scope(ctx: ChatContext, card: shop.Card, fin: finance.FinanceVerdict) -> Iterator[dict]:
    """Ask which "rẻ hơn" the user means; @taichinh gives the price range the wallet allows, privately (@muasam never
    sees the budget)."""
    name = shop.display_name(card.best["name"], width=50) if card.best else card.query
    yield _note("advisor", "Bạn muốn rẻ hơn theo cách nào?",
                [f"Cùng mẫu {name}: mình tìm nơi bán giá thấp hơn.",
                 "Mẫu khác cùng loại nhưng rẻ hơn (ví dụ đời thấp hơn): mình gợi ý vài mẫu."],
                options=[ASK_SAME, ASK_OTHER])
    p = ctx.persona
    days = finance._days_until(finance.datetime.now(finance.VN).date(), p.payday)  # finance's clock (tests pin it)
    points = [f"Sau ngày lương (ngày {p.payday}, còn {days} ngày), mỗi tháng còn khoảng "
              f"{_vnd(max(0, finance.free_next_cycle(p)))} cho mua sắm, sau hóa đơn, tiết kiệm và chi tiêu thường kỳ."]
    if fin.max_budget is not None:
        points.append(f"Theo quy tắc {STRATEGY_VI.get(fin.strategy, fin.strategy)}, hạn mức nhóm này còn {_vnd(fin.max_budget)}.")
    yield _note("finance", f"Theo ví của bạn: trả ngay hôm nay tối đa khoảng {_vnd(max(0, fin.safe_to_spend))}.",
                points, private=True)


def _same_model_cheaper(card: shop.Card) -> dict:
    """The same product at lower prices: what the card ranked below its pick, and why."""
    best = card.best
    # the same product only: sellers ranked below, and its listings flagged for an odd price; not other models,
    # variants or parts (they listed "mẫu khác, không đúng sản phẩm" as "cùng mẫu", 02/12)
    same = [*card.offers, *(o for o in card.excluded if not o["why"].startswith(("mẫu khác", "khác biến thể", "phụ kiện")))]
    lower = sorted([o for o in same if o["price"] < best["price"]], key=lambda o: o["price"])
    if not lower:
        return _note("advisor", f"Cùng mẫu này, {best['seller']} {_vnd(best['price'])} đã là giá thấp nhất mình thấy "
                                f"ở {len(card.offers)} nơi bán.",
                     ["Muốn rẻ hơn nữa thì xem mẫu khác cùng loại."], options=[ASK_OTHER])
    def why(o: dict) -> str:
        return o.get("why") or "nơi bán kém tin cậy hơn" + (", giá chưa xác nhận" if o.get("price_is_reference") else "")
    rows = [f"{o['seller']} {_vnd(o['price'])}: {why(o)}" for o in lower[:3]]
    return _note("advisor", f"Cùng mẫu này, mình chọn {best['seller']} {_vnd(best['price'])}; rẻ hơn thì có "
                            f"{len(lower)} tin nhưng mình xếp sau:", rows, options=[ASK_OTHER])


def _handle_cheaper_followup(ctx: ChatContext) -> Iterator[dict]:
    """"Rẻ hơn" / rejection follow-up: asks which way when the message does not say (same product cheaper, or another
    model), then same-type alternatives, skipping everything the user rejected."""
    crawl_data = ctx.session["data"]
    card = _recommend(ctx, crawl_data)
    price = card.best["price"] if card.best else 0
    if price <= 0:
        yield from _handle_product_flow(ctx)
        return

    fin = _check(ctx, price, crawl_data.get("category"))
    scope = _cheaper_scope(ctx)
    if scope is None:
        yield from _ask_cheaper_scope(ctx, card, fin)
        return
    if scope == "same":
        yield _same_model_cheaper(card)
        return
    caps, wallet_cap = _cheaper_caps(fin, price)
    cheaper_alts, used = (yield from _cheaper_live(ctx, card, caps)) if live.enabled() else ([], None)
    # dataset/ only when Shopee and Lazada are off or found nothing of this kind (demo safety net)
    for cap in caps if not cheaper_alts else ():
        cheaper_alts, used = shop.find_alternatives(
            category=crawl_data.get("category"),
            max_budget=cap,
            current_product=ctx.session["query"],
            reference_name=card.best["name"] if card.best else "",
            # the 150 crawled items are a thin safety net: a wide band, ranked closest to the cap first, never under
            # ALT_WIDE_MIN_SHARE of the current price (a 250.000đ "Oppo A5 Pro" was a cheaper phone, 01/12)
            min_budget_ratio=ALT_WIDE_MIN_SHARE * price / cap,
            prefer_cheapest=cap != wallet_cap and fin.verdict == "NEN_CHO",  # Turn 2's "much lighter" list
            exclude_queries=ctx.session.get("rejected_items"),
        ), cap
        if cheaper_alts:
            break
    explicit_cap = used if used is not None and used == wallet_cap else None
    if cheaper_alts:
        ctx.session["last_alternatives"] = [a["query"] for a in cheaper_alts]
        said = _advisor_alts_msg(ctx, card, cheaper_alts, explicit_cap, prompts.TASK_CHEAPER.format(product=card.query))
        yield said
        # @taichinh checks the wallet for the first one that fits, as in the room's Turn 3 (Khoa 01/12 on "Bỏ qua
        # Xiaomi, xem mẫu khác": "sao tài chính hết chen vô"); none fits -> the first one shown, with why not
        passed, top_fin, _ = _batch_evaluate_alternatives(ctx, cheaper_alts, crawl_data.get("category"))
        top = passed[0] if passed else cheaper_alts[0]
        top_fin = top_fin or _check(ctx, top["price"], crawl_data.get("category"))
        task = prompts.TASK_VERIFY_ALTERNATIVE.format(item=_alt_label(top), price=_vnd(top["price"]))
        yield _finance_msg(ctx, top_fin, top, verifying=True, turn_task=task, transcript=[said])
        return

    yield _note(
        "advisor",
        f"Trong nhóm sản phẩm này mình chưa thấy thêm mẫu phù hợp hơn {card.query} ({_vnd(price)}).",
        ["Bạn có thể thử tìm sản phẩm thuộc phân khúc khác hoặc dán link mẫu bạn đang nhắm."],
    )


# a listing or its shop, read with the accents ("tin" a listing, "tín" in "uy tín"; "shop" not inside "shopee")
LISTING_WORDS = re.compile(r"(?<![\wÀ-ỹ])(shop|tin|nơi bán|người bán|cửa hàng|gian hàng|noi ban|nguoi ban|cua hang"
                           r"|gian hang)(?![\wÀ-ỹ])")
# "so sánh các món vừa xem" and the like: what the compare-too-few note answers (not "so với lương", "shopee với lazada")
COMPARE_VIEWED = re.compile(r"vua xem|da xem|cac mon|nhung mon|may mon|\b(2|hai|ba|3) (mon|cai)\b|cai nao|mon nao")


# the words of a question about a listing, none of which names a product
LISTING_TALK = set("""cai tin la nao tren de thay co sao toi minh ban shop nay do kia o dau gi vay the hieu them thong ve tim
noi nguoi cua hang gian link gia con duoc khong biet xem hoi nhe a oi may bao nhieu shopee lazada tiki sendo ai ten
ra lai loai vi nghe""".split())


def _product_words_left(message: str) -> set[str]:
    """Words of `message` that could name a product: not a price, not a site, not the talk of a listing question."""
    folded = shop.fold(message)
    if m := shop._PRICE.search(folded):  # the price itself ("1.490.000", "1tr65")
        folded = folded.replace(m.group(0), " ")
    return {w for w in shop.tokens(folded) if w not in LISTING_TALK and w not in shop.STOP and not w.isdigit()}


def _listings_at(ctx: ChatContext, price: int) -> list[dict]:
    """The session's listings at the price the user named (within 0.5%), each with what the bot made of it."""
    data = ctx.session.get("data") or {}
    q = data.get("query") or ctx.session.get("query") or ""
    rows = [o for o in data.get("offers", []) if o.get("price") and abs(o["price"] - price) <= max(1000, 0.005 * price)]
    if not rows:
        return []
    card = _recommend(ctx, data)
    key = lambda o: o.get("url") or o["name"]  # noqa: E731
    dropped = {key(x): x["why"] for x in card.excluded}
    table = {key(x) for x in card.offers}  # the cheapest listing per shop, 8 shops at most
    out = []
    for o in sorted(rows, key=lambda o: o["source"]):
        verdict = "DIFFERENT" if str(o.get("match_hint") or "").startswith("phu kien") else \
            shop.match(q, o["name"], o.get("url"))
        why = dropped.get(key(o)) if verdict == "SAME" else shop.why_excluded(q, o["name"], o.get("url"), verdict)
        kept, in_table = verdict == "SAME" and not why, key(o) in table
        if kept:  # the right product; say whether the price table shows it (review of 01/12 evening)
            why = ("đúng sản phẩm, có trong bảng so giá" if in_table else "đúng sản phẩm, nhưng không có trong bảng so "
                   "giá (bảng chỉ giữ giá rẻ nhất của mỗi shop, tối đa 8 shop)")
        out.append({"name": o["name"], "label": shop.display_name(o["name"]) or o["name"], "price": o["price"],
                    "source": o["source"], "url": o.get("url"),
                    "seller": o.get("seller") or f"shop chưa rõ tên trên {evidence.source_vi(o.get('source'))}",
                    "kept": kept, "in_table": in_table, "why": why,
                    # "chưa mở trang sản phẩm" is said once for all of them in the note
                    "signals": [s for s in shop.trust_reasons(o) if not s.startswith("tin trên trang tìm kiếm")][:3]})
    return out


def _asks_about_listing(ctx: ChatContext) -> list[dict]:
    """A follow-up naming a price the session's listings carry ("sao tôi thấy có shop để là 1.690.000 trên shopee"):
    the listings at that price; [] for anything else (a budget question goes to @taichinh as before)."""
    # only a plain follow-up about a listing: "rẻ hơn 1.490.000", "tôi còn 1tr65 mua được không", a new product or link
    # with a price keep their own routes (review of 01/12 evening). The rule fallback reads "cái tin 1.490.000 trên
    # lazada là shop nào" as a product; it is one only if a word is left that could name a product.
    i = ctx.intent
    follow = i["intent"] == "follow_up" or (i["intent"] == "product" and not _product_words_left(ctx.message))
    if (not follow or i["action"] != "none" or i.get("target_agent") == "finance" or i.get("rejected")
            or re.search(r"https?://|@taichinh", ctx.message)
            or not LISTING_WORDS.search(unicodedata.normalize("NFC", ctx.message.lower()))):
        return []
    price = shop.parse_vnd(ctx.message)
    return _listings_at(ctx, price) if price else []


def _handle_listing_question(ctx: ChatContext) -> Iterator[dict]:
    """The listings at the price the user saw, by name and link, with why each is or is not in the comparison
    (Khuy's retest 01/12 evening: the bot said "sản phẩm khác" about a 1.690.000đ shop without looking, and one of the
    two listings at that price was the right product). Rule-written: every fact comes from the saved rows."""
    rows = _asks_about_listing(ctx)
    price = _vnd(rows[0]["price"])
    sites = ", ".join(dict.fromkeys(evidence.source_vi(r["source"]) for r in rows))
    head = (f"Ở giá {price} mình thấy {len(rows)} tin trên {sites}:" if len(rows) > 1 else
            f"Tin {price} trên {sites} là “{rows[0]['label']}”:")
    points = [f"“{r['label']}” ({r['seller']}): {r['why']}" + (f"; {'; '.join(r['signals'][:2])}" if r["signals"] else "")
              + "." for r in rows[:3]]  # every listing is in the box under the message; the advice always shows
    points.append("Bot chưa đọc trang của shop: bấm Xem để tự kiểm đánh giá shop, tỉ lệ phản hồi và thời gian tham gia "
                  "trước khi mua.")
    yield {**_note("advisor", head, points), "listings": rows}


def _handle_follow_up(ctx: ChatContext) -> Iterator[dict]:
    """Plain follow-up ("sao vậy?", "review thế nào?"): rerun the room on the session product."""
    if not ctx.session.get("query"):
        yield _ask_product_prompt()
        return
    yield from _handle_product_flow(ctx)


def _bind_product(ctx: ChatContext) -> Generator[dict, None, bool]:
    """Resolve the requested product and cache its crawl data in the session; False when a reply already said why not
    (not found, ask for the model). The room itself is _handle_product's.

    With live prices on (live.py), Shopee and Lazada are asked too: a known product gets fresh rows for those two
    sites, and a product outside dataset/ is answered from the live rows alone instead of "chưa có dữ liệu".
    """
    product_text = ctx.intent.get("product_text", "")
    b = _shopping(ctx)
    # the search uses the clean query brief.apply checked this turn (typos fixed, "1 chai" and chat words out); the
    # user's own words otherwise. A link is always read as it is.
    # Never over a product already named exactly: a catalogue name, or a viewed one the message goes back to ("còn airpods
    # thì sao" is the AirPods Pro 2 seen before; "airpods" alone resolved to AirPods 4, 02/12)
    viewed = {p.get("query") for p in ctx.session.get("recent_products", [])}
    if (product_text and "search_query" in (ctx.intent.get("brief_changes") or [])
            and not re.search(r"https?://", product_text) and product_text not in viewed
            and product_text not in shop.all_queries()):
        product_text = b.search_query
    if product_text:
        query = shop.resolve(product_text)
        typed = None if re.search(r"https?://", product_text) else shop.product_words(product_text)
        # a non-tech dataset product named more narrowly than its generic query (Khuy's Cocoon message, 01/12): the
        # typed words drive the seller search and keep only the offers of that exact product
        narrow = _narrowed(typed, query)
        cat = shop.crawl(query).get("category") if narrow else ctx.intent.get("category")
        # retailer pages are read while Shopee and Lazada are asked (different sites, in parallel): the mapped pages of
        # a dataset product, or for any other typed product the pages found in the saved link lists (retail/catalog.py)
        # or, for a non-tech product, on the sellers reviewed for its category (open web search, Khuy 01/12)
        key = narrow or query or typed
        retail = (key, _LIVE_POOL.submit(_retail_rows, key, cat)) if _retail_lookup_ok(key, cat) else None
        merged = False
        if live.enabled():
            link = live.marketplace_link(product_text)
            ask = link or narrow or query or shop.product_words(product_text)
            site = ("Shopee" if "shopee" in link else "Lazada") if link else None
            yield {"progress": f"Đang đọc trang {site} bạn gửi (thường 10-20 giây)" if link and not query else
                   f"Đang đọc giá Shopee, Lazada cho “{(query or ask)[:60]}” (thường 10-20 giây)"}
            resp = yield from _with_progress(lambda: live.fetch(ask), f"Vẫn đang đọc trang {site} bạn gửi" if link
                                             else "Vẫn đang đọc giá Shopee, Lazada")
            if link and not query:  # a link whose words name nothing known: try the title the service read on the page
                query = shop.resolve(resp.get("query") or "")
            if query:
                data = _only_named(live.merge(shop.crawl(query), resp), narrow)
            else:
                query = shop.fold(resp.get("query") or "") if link else shop.product_words(product_text)
                data = live.only(query, resp)
                if cat in sellers.NON_TECH and not link:  # no model number to pin it: the same-product rule does
                    data = _only_named(data, query, keep_all_if_none=False)  # (combos, other lines and sizes out)
                if _retail_lookup_ok(query, cat):  # off-list: the trusted retailers count as much as Shopee and Lazada
                    fut = retail[1] if retail and retail[0] == query else _LIVE_POOL.submit(_retail_rows, query, cat)
                    data, merged = (yield from _merge_retail(data, fut)), True
                if not query or not _has_priced_offer(data):
                    yield _not_found(ctx, product_text, live_tried=True, live_sources=data["sources"])
                    return False
                if not link and not shop.model_numbers(query) and cat not in sellers.NON_TECH:
                    # same rule as the dataset path: no model number, no price comparison. Seen 01/12 on the real
                    # service: "máy giặt lg 9kg" matched 53 listings of different LG 9 kg models, and the card
                    # compared their prices as if they were one product. Non-tech products have no model number;
                    # their rows passed shop.page_is_named_product instead (Khuy 01/12).
                    yield _ask_model(product_text, query, data)
                    return False
        elif query:
            data = _only_named(shop.crawl(query), narrow)
        elif retail:  # live prices off: an off-list product with a model number is still looked up on the retailers
            query = retail[0]
            data, merged = (yield from _merge_retail(live.only(query, {}), retail[1])), True
            if not _has_priced_offer(data):
                yield _not_found(ctx, product_text, retail_sources=data["sources"].get("retail"))
                return False
        else:
            yield _not_found(ctx, product_text)
            return False
        if not merged and pages.enabled() and (narrow or query in shop.all_queries()):
            k = narrow or query
            fut = retail[1] if retail and retail[0] == k else _LIVE_POOL.submit(_retail_rows, k, cat)
            data = yield from _merge_retail(data, fut)
        if b.pack and any(shop.pack_ok(o["name"], b.pack) for o in data["offers"]):  # "1 chai": never a carton's price
            data = {**data, "offers": [o for o in data["offers"] if shop.pack_ok(o["name"], b.pack)]}
        ctx.session.update(query=query, url=product_text if "http" in product_text else None, asked=product_text)
        ctx.session["data"] = data
    elif not ctx.session.get("query"):
        yield _ask_product_prompt()
        return False

    return True


def _handle_product(ctx: ChatContext) -> Iterator[dict]:
    """Bind the requested product to the session, then start the Layer 2 room on it."""
    if (yield from _bind_product(ctx)):
        yield from _handle_product_flow(ctx)


# "so với X thì sao", "X vs Y", "khác gì": a product compared with the one on screen (02/12: it opened X's card instead)
COMPARE_WITH = re.compile(r"\bso (voi|sanh voi)\b|\bvs\b|\bkhac gi\b|\bhon hay kem\b|\bhay hon\b")


def _handle_compare_new(ctx: ChatContext) -> Generator[dict, None, None]:
    """The product on screen (A) next to the one the message names (X): X is looked up and recorded as viewed, the
    session stays on A, and the two are compared (shopping and wallet fit). No card for X: the user asked to compare."""
    a = ctx.session["query"]
    keep = {k: ctx.session.get(k) for k in ("query", "data", "url", "asked")}
    viewed = {p["query"]: p for p in ctx.session.get("recent_products", [])}
    x = shop.resolve(ctx.intent.get("product_text") or "")
    if x not in viewed:
        if not (yield from _bind_product(ctx)):  # not found / which model: that reply went out
            ctx.session.update(keep)
            return
        x = ctx.session["query"]
        card = _recommend(ctx, ctx.session["data"])
        if card.best:
            memory.record_product(ctx.session, x, card.best["name"], card.best["price"], card.best["seller"],
                                  ctx.session["data"].get("category"), card.verdict)
        ctx.session.update(keep)
    viewed = {p["query"]: p for p in ctx.session.get("recent_products", [])}
    pair = [viewed[q] for q in (a, x) if q in viewed]
    if len(pair) < 2 or a == x:
        yield _note("advisor", "Mình chưa có giá của cả hai món để so.",
                    ["Món nào bot chưa tìm được tin bán đúng thì chưa có giá; bạn thử gõ tên kèm số model hoặc dán link."])
        return
    yield from _compare(ctx, pair)


INTENT_HANDLERS: dict[str, Callable[[ChatContext], Iterator[dict]]] = {
    "unsafe": _static_handler(REFUSAL),
    "smalltalk": lambda ctx: iter([_smalltalk_reply(ctx)]),
    "off_topic": lambda ctx: iter([OFF_TOPIC_PRODUCT if ctx.intent.get("product_text") else OFF_TOPIC]),
    "unclear": _handle_unclear,
    "finance_question": _handle_finance_question,
    "follow_up": _handle_follow_up,
    "product": _handle_product,
}


def _link_note(report: linkcheck.ScamReport) -> dict:
    """@muasam warning for a link with scam signs (rules in linkcheck; the link itself is never opened)."""
    points = linkcheck.messages(report)
    if report.level == "red":
        return _note("advisor", "Dừng lại: link này có dấu hiệu lừa đảo, đừng mua và đừng nhập thông tin.",
                     points + ["Bạn gõ tên sản phẩm, mình tìm giúp ở nơi bán đáng tin."])
    return _note("advisor", "Link này có điểm cần cẩn thận trước khi mua.", points)


def _warn_then(note: dict, handler: Callable[[ChatContext], Iterator[dict]]) -> Callable[[ChatContext], Iterator[dict]]:
    """Yield the link warning first, then whatever the routed handler says."""
    def _handle(ctx: ChatContext) -> Iterator[dict]:
        yield note
        yield from handler(ctx)

    return _handle


def select_handler(ctx: ChatContext) -> Callable[[ChatContext], Iterator[dict]]:
    """The one place that decides where a message goes, from llm.parse's intent/action/rejected. First match wins.

    0. llm.guard (illegal request, rules)     -> refusal
       link with scam signs (linkcheck)       -> red: the warning only, no search; yellow: the warning, then 1-7
    1-7: see _route
    The rule guard, not the parsed intent, decides step 0: Claude may label a phishing link "unsafe", and the user
    should then get the scam warning, not the refusal for illegal goods.
    """
    if llm.guard(ctx.message):
        return INTENT_HANDLERS["unsafe"]
    link = linkcheck.check_message(ctx.message)
    if link is not None and link.level == "red":
        return _static_handler(_link_note(link))
    handler = _route(ctx)
    if link is not None and link.level == "yellow":
        return _warn_then(_link_note(link), handler)
    return handler


# ---------- the shopping brief (brief.py): search by kind and budget, recall, "lấy cái thứ 2", "mắc hơn" ----------

def _shopping(ctx: ChatContext) -> brief.Brief:
    return brief.Brief.load(ctx.session.get("brief"))


def _names_one_model(text: str) -> bool:
    """A model name ("iphone 15 128gb", "cerave 236ml") is compared on a card; a kind ("ly giữ nhiệt") is searched."""
    return bool(shop.resolve(text) or shop.model_numbers(shop.fold(text)))


def _band_vi(b: brief.Budget | None) -> str:
    if not b:
        return ""
    if b.kind == "min":
        return f"từ {_vnd(b.lo)} trở lên"
    return f"{_vnd(b.lo)} – {_vnd(b.hi)}" if b.lo else f"đến {_vnd(b.hi)}"


def _live_rows(phrase: str) -> Generator[dict, None, tuple[list[dict], dict]]:
    yield {"progress": f"Đang tìm “{phrase[:50]}” trên Shopee, Lazada (thường 10-25 giây)"}
    resp = yield from _with_progress(lambda: live.fetch(phrase), "Vẫn đang tìm trên Shopee, Lazada")
    rows = [live.offer_row(o, phrase, None) for o in resp.get("offers", []) if o.get("source") in live.SITES and o.get("price")]
    return rows, resp.get("sources") or {}


def _sources_down(sources: dict) -> str | None:
    """Why no site could be read ("Shopee: giới hạn lượt tải; Lazada: lỗi"), or None when one answered."""
    if not sources or any((v or {}).get("status") == "ok" for v in sources.values()):
        return None
    return _live_status_vi(sources) or "không đọc được Shopee, Lazada"


def _results_msg(b: brief.Brief, kind: str, picks: list[dict], head: str, nearby: bool = False) -> dict:
    """@muasam's list for a kind-and-budget search, written by code (every figure comes from the rows shown)."""
    band = b.budget
    mid = (round(band.hi / BUDGET_ABOUT_HI) if band.kind == "about" and band.hi else (band.hi or band.lo)) if band else None
    points = ["Xếp gian hàng chính hãng trước, rồi tin bán chạy; mỗi hãng một mẫu. Gõ “lấy cái thứ 2” để mình so giá "
              "mẫu đó ở các nơi bán."]
    if band and band.assumed:
        points.insert(0, f"Mình hiểu “{band.said}” là khoảng {_vnd(mid)} (lọc {_band_vi(band)}); nếu không đúng, bạn gõ "
                         "rõ đơn vị nhé.")
    title = f"{kind[:1].upper()}{kind[1:]}" + (f" · {_band_vi(band)}" if band else "")
    return {**_note("advisor", head, points), "alternatives": picks, "alt_title": title, "kind": "type_results",
            **({"budget": {"lo": band.lo, "hi": band.hi, "value": mid}} if band else {}), **({"outside_budget": True} if nearby else {})}


def _search_kind(ctx: ChatContext, kind: str, lo: int, hi: int | None, current: dict | None = None,
                 use_pack: bool = True) -> Generator[dict, None, list[dict]]:
    """Listings of `kind` (plus the brief's features) between lo and hi, filtered and ranked by shop.cheaper_same_type
    (same kind words in the title, one unit, no part or used item, official store or enough sales, not rejected)."""
    b = _shopping(ctx)
    phrase = " ".join([kind, *b.features])
    rows, sources = yield from _live_rows(phrase)
    rows = [o for o in rows if not use_pack or shop.pack_ok(o["name"], b.pack)]
    ctx.session["_sources"] = sources  # the turn's handler says when the sites failed, not "nothing trustworthy"
    cur = current or {}
    return shop.cheaper_same_type(rows, phrase, cur.get("query", ""), hi or 10 ** 12, ctx.session.get("rejected_items") or (),
                                  floor=lo, sizes=False, current_name=cur.get("name", ""), current_price=cur.get("price"))


def _handle_type_search(ctx: ChatContext) -> Iterator[dict]:
    """A kind of product with a budget, "any model" or required features: search it and show 3, never ask again."""
    b = _shopping(ctx)
    lo, hi = (b.budget.lo or 0, b.budget.hi) if b.budget else (0, None)
    kind = b.search_query or b.product_type
    picks = yield from _search_kind(ctx, kind, lo, hi)
    what = " ".join([kind, *b.features, *([b.pack] if b.pack else [])])
    if not picks and b.features:  # no title says the feature: the kind alone, and the reply says the feature is unchecked
        dropped, b.features = b.features, []
        ctx.session["brief"] = b.dump()
        picks = yield from _search_kind(ctx, kind, lo, hi)
        if picks:
            yield _note("advisor", f"Mình chưa thấy tin nào ghi rõ “{', '.join(dropped)}”; dưới đây là {b.product_type} "
                                   "cùng tầm giá, bạn xem kỹ mô tả trên trang bán nhé.")
            what = b.product_type
    if not picks and b.pack:  # none sold in that pack: say so, with the packs on sale and their price per unit
        other = yield from _search_kind(ctx, kind, 0, None, use_pack=False)
        if other:
            for a in other:  # the per-unit price the text quotes is in the data the card carries
                n, _u = shop.units_in(a["name"])
                if n:
                    a["unit_price"] = a["price"] // n
            per = [f"{shop.display_name(a['name'])[:45]}: {_vnd(a['price'])}"
                   + (f" ≈ {_vnd(a['price'] // n)}/{u}" if (n, u) != (0, "") else "") for a in other
                   for n, u in [shop.units_in(a["name"])]]
            msg = _results_msg(b, kind, other, f"Không thấy tin bán lẻ “{b.pack}” cho {kind} trên Shopee, Lazada; "
                                                "đang bán theo thùng/lốc:")
            msg["points"] = per[:3] + msg["points"][-1:]
            msg["text"] = " ".join([msg["headline"], *msg["points"]])
            _keep_results(ctx, b, other)
            yield msg
            return
    if picks:
        head = f"Mình lọc được {len(picks)} mẫu {what}" + (f" {b.budget.said}" if b.budget else "") + " đáng tin:"
        msg = _results_msg(b, what, picks, head)
    elif down := _sources_down(ctx.session.pop("_sources", {})):
        yield {**_note("advisor", f"Mình chưa đọc được Shopee, Lazada lúc này nên chưa lọc được {what}.",
                       [f"Lý do: {down}. Bạn thử lại sau ít phút nhé."]), "kind": "source_error"}
        return
    else:  # nothing in the band: say so, then the nearest ones, marked as outside the budget
        near = yield from _search_kind(ctx, kind, 0, None)
        mid = ((lo + hi) / 2) if hi else lo
        # near means near: a 131.000đ no-name was "the nearest" to "tầm 5 triệu" (3200, 02/12)
        near = [a for a in near if a["price"] >= lo / 3]
        near = sorted(near, key=lambda a: abs(a["price"] - mid))[:3]
        if not near and b.budget:
            yield {**_note("advisor", f"Mình chưa thấy mẫu {what} nào đủ tin cậy {_band_vi(b.budget)} trên Shopee, "
                                      "Lazada.", ["Bạn gõ hãng hoặc tên mẫu muốn xem (ví dụ “tai nghe sony”) để mình "
                                                  "tìm đúng tầm giá đó nhé."]), "kind": "type_results"}
            return
        if not near:
            yield {**_note("advisor", f"Mình chưa thấy mẫu {what} nào đủ tin cậy (gian hàng chính hãng hoặc bán chạy) "
                                      "trên Shopee, Lazada.",
                           ["Bạn thử gọi tên khác của món này, hoặc bớt yêu cầu đi kèm nhé."]), "kind": "type_results"}
            return
        msg = _results_msg(b, what, near, f"Không có mẫu {what} đáng tin nào {_band_vi(b.budget)}; đây là các mẫu gần "
                                          "nhất (ngoài tầm giá):", nearby=True)
        picks = near
    _keep_results(ctx, b, picks)
    yield msg


def _keep_results(ctx: ChatContext, b: brief.Brief, picks: list[dict]) -> None:
    """Shown results become references: a row click sends "Lấy cái thứ N" (its link opens), never the seller's title."""
    b.results = [{"n": i + 1, "name": a["name"], "price": a["price"], "url": a.get("url"), "seller": a["seller"]}
                 for i, a in enumerate(picks)]
    for i, a in enumerate(picks):
        a["label"], a["query"] = shop.display_name(a["name"])[:70], f"Lấy cái thứ {i + 1}"
    ctx.session["brief"] = b.dump()


def _handle_pricier(ctx: ChatContext) -> Iterator[dict]:
    """"Mắc hơn / xịn hơn" after a card: the same kind, priced above the chosen offer (the budget brief.apply raised
    from the card's price), never cheaper ones (a tester got a 77.400đ oil labelled "mắc hơn" next to 110.000đ, 02/12)."""
    card = _recommend(ctx, ctx.session["data"])
    b = _shopping(ctx)
    best = card.best or {}
    kind = llm.product_type(best.get("name") or ctx.session["query"]) or b.product_type or ctx.session["query"]
    lo, hi = (b.budget.lo, b.budget.hi) if b.budget else (int(best.get("price", 0) * PRICIER_MIN), None)
    picks = yield from _search_kind(ctx, kind, max(lo or 0, best.get("price", 0) + 1), hi,
                                    {"query": ctx.session["query"], "name": best.get("name", ""), "price": best.get("price")})
    if not picks and (down := _sources_down(ctx.session.pop("_sources", {}))):
        yield {**_note("advisor", "Mình chưa đọc được Shopee, Lazada lúc này.", [f"Lý do: {down}. Bạn thử lại sau ít "
                                                                                "phút nhé."]), "kind": "source_error"}
        return
    # the kind, not the card's model: "tầm 500k" next searches the kind again (and not the model's clean query)
    b.product_type, b.search_query = kind, None
    if not picks:  # 02/12: "tầm 5 triệu" after this showed the 6.190.000đ AirPods card again
        ctx.session["brief"] = b.dump()
        yield {**_note("advisor", f"Mình chưa thấy mẫu {kind} nào mắc hơn {_vnd(best.get('price', 0))} mà đủ tin cậy "
                                  "trên Shopee, Lazada.", [f"Bạn muốn {kind} tầm giá bao nhiêu (ví dụ “tầm 5 triệu”)? "
                                                           "Mình tìm trong khoảng đó."]), "kind": "type_results"}
        return
    _keep_results(ctx, b, picks)
    yield _results_msg(b, kind, picks, f"Mình lọc được {len(picks)} mẫu {kind} mắc hơn mẫu đang xem "
                                       f"({_vnd(best.get('price', 0))}):")


def _handle_recall(ctx: ChatContext) -> Iterator[dict]:
    """"Nhớ tui tìm gì không": what code knows, written by code (never the greeting)."""
    b, s = _shopping(ctx), ctx.session
    viewed = s.get("recent_products") or []
    if b.empty() and not viewed:
        yield {**_note("advisor", "Mình chưa thấy bạn tìm món nào trong cuộc trò chuyện này.",
                       ["Bạn gõ loại món (có thể kèm tầm giá), tên mẫu hoặc dán link nhé."]), "kind": "recall"}
        return
    if b.product_type and b.stage != "card_shown":
        head = f"Bạn đang tìm {b.product_type}" + "".join(f", {f}" for f in b.features) + \
               (f", {b.budget.said}" if b.budget else "") + (" (mẫu nào cũng được)" if b.any_model else "") + "."
    else:
        head = f"Bạn đang xem {shop.display_name(viewed[-1]['name'])} ({_vnd(viewed[-1]['price'])})." if viewed \
            else f"Bạn đang tìm {b.product_type}."
    points = []
    if b.results:
        points.append(f"Mình vừa gợi ý {len(b.results)} mẫu: " + "; ".join(
            f"{r['n']}) {shop.display_name(r['name'])[:45]} – {_vnd(r['price'])}" for r in b.results) + ".")
    if b.past:
        points.append("Trước đó bạn tìm: " + "; ".join(
            p["product_type"] + (f" ({p['budget']['said']})" if p.get("budget") else "")
            + (f", mình đã gợi ý {len(p['results'])} mẫu" if p.get("results") else "") for p in b.past) + ".")
    alts = s.get("last_alternatives") or []
    if alts and not b.results:
        points.append(f"Mình đã gợi ý {len(alts)} mẫu thay thế: " + "; ".join(a[:45] for a in alts[:3]) + ".")
    if len(viewed) > 1:
        points.append("Đã xem: " + "; ".join(f"{shop.display_name(p['name'])[:40]} ({_vnd(p['price'])})"
                                            for p in viewed[-3:]) + ".")
    if s.get("rejected_items"):
        points.append("Đã loại: " + ", ".join(s["rejected_items"][:5]) + ".")
    yield {**_note("advisor", head, points[:3]), "kind": "recall"}


def _handle_pick(ctx: ChatContext) -> Iterator[dict]:
    """"Lấy cái thứ 2": that suggestion's own page goes through the normal product flow (prices, reviews, wallet)."""
    b = _shopping(ctx)
    n = next(int(c[5:]) for c in ctx.intent.get("brief_changes", []) if c.startswith("pick:"))
    if not 1 <= n <= len(b.results):
        yield {**_note("advisor", f"Mình mới gợi ý {len(b.results)} mẫu, bạn chọn số từ 1 đến {len(b.results)} nhé.",
                       ["; ".join(f"{r['n']}) {shop.display_name(r['name'])[:45]}" for r in b.results)]),
               "kind": "ask_pick"}
        return
    r = b.results[n - 1]
    ctx.intent = {**ctx.intent, "intent": "product", "product_text": r.get("url") or r["name"]}
    yield from _handle_product(ctx)


def _handle_show_saved(ctx: ChatContext) -> Iterator[dict]:
    """Back to an earlier search: its suggestions again, from memory (no new search, no marketplace quota spent)."""
    b = _shopping(ctx)
    picks = [{"name": r["name"], "price": r["price"], "url": r.get("url"), "seller": r["seller"]} for r in b.results]
    msg = _results_msg(b, b.product_type, picks, f"Quay lại {b.product_type}: đây là {len(picks)} mẫu mình đã gợi ý "
                                                 "lúc nãy (giá lúc tìm, có thể đã đổi).")
    _keep_results(ctx, b, picks)
    yield msg


def _brief_route(ctx: ChatContext) -> Callable[[ChatContext], Iterator[dict]] | None:
    """Rules on the brief, before steps 1-7 of _route (a recall labelled smalltalk still gets recalled)."""
    b, kind, ch = _shopping(ctx), ctx.intent["intent"], set(ctx.intent.get("brief_changes") or [])
    if kind == "unsafe":
        return None
    if ctx.intent["action"] == "recall":
        return _handle_recall
    if any(c.startswith("pick:") for c in ch) and b.results:
        return _handle_pick
    if "restored" in ch and b.results and not (ch & {"budget", "features"}):
        return _handle_show_saved
    # a budget moved during a search is @muasam's, unless the user tagged @taichinh
    searching = b.stage in ("results_shown", "awaiting_model") and "budget" in ch  # "tầm 500k thôi" mid-search
    if kind in ("smalltalk", "off_topic") or (kind == "finance_question" and not searching) \
            or "@taichinh" in ctx.message.lower():
        return None
    moved = ch & {"budget", "any_model", "features", "type", "budget_reset", "pack", "search_query"}
    if ctx.intent.get("brief", {}).get("budget_op") == "raise" and b.stage == "card_shown" and ctx.session.get("query"):
        return _handle_pricier
    if live.enabled() and b.product_type and not _names_one_model(b.product_type) and b.stage != "card_shown":
        if moved and (b.budget or b.any_model or b.features or (b.pack and b.stage == "awaiting_model")):
            return _handle_type_search
        if b.stage == "results_shown" and ctx.intent.get("rejected"):
            memory.add_rejected(ctx.session, ctx.intent["rejected"])
            return _handle_type_search
    return None


def _route(ctx: ChatContext) -> Callable[[ChatContext], Iterator[dict]]:
    """Steps 1-7 of select_handler. Order matters: first match wins.

    1. unsafe / smalltalk / off_topic         -> fixed reply
    2. action list_watchlist / save_watchlist  -> watchlist
    3. (session has a product) names a new one  -> that product (rejections in the same message are kept)
    4.                         action compare    -> compare recent products
    5.                         rejected items    -> alternatives without them
    6.                         action cheaper    -> alternatives
    7. otherwise                                -> handler for the parsed intent
    """
    kind, action = ctx.intent["intent"], ctx.intent["action"]
    folded = shop.fold(ctx.message)
    if (ctx.session.get("query") and kind not in ("unsafe", "off_topic") and COMPARE_WITH.search(folded)
            and (text := ctx.intent.get("product_text")) and shop.resolve(text) != ctx.session["query"]
            and _product_words_left(text)):
        return _handle_compare_new  # "so với X thì sao": A next to X, the session stays on A
    if ctx.session.get("query") and kind not in ("unsafe", "off_topic") \
            and action not in ("compare", "save_watchlist", "list_watchlist") and not COMPARE_WITH.search(folded) \
            and (back := _viewed_switch(ctx)):
        if back == ctx.session["query"]:  # "lấy cái rẻ hơn, trả góp 6 tháng" and the cheaper one is on screen
            ctx.intent |= {"intent": "follow_up", "product_text": "", "rejected": [], "action": "none"}
            return _handle_follow_up
        ctx.intent |= {"intent": "product", "product_text": back, "rejected": []}
        return _handle_product
    if handler := _brief_route(ctx):
        return handler
    if kind in ("unsafe", "smalltalk", "off_topic"):
        return INTENT_HANDLERS[kind]
    if action == "list_watchlist":
        return _handle_watchlist_list
    if action == "save_watchlist":
        return _handle_watchlist_save
    if ctx.session.get("query"):
        named, rejected = _named_new_product(ctx)
        memory.add_rejected(ctx.session, rejected)
        if named:
            return _handle_product
        if action == "buy":
            return _handle_buy
        if _asks_about_listing(ctx):
            return _handle_listing_question
        if action == "compare" and len(ctx.session.get("recent_products", [])) >= 2:
            return _handle_compare_followup
        # "so sánh với <a product not seen yet>" still looks it up below; "@taichinh ... so với lương" and "so sánh giá
        # shopee với lazada" keep their old routes (review of 01/12 evening)
        if (action == "compare" and not (kind == "product" and ctx.intent.get("product_text"))
                and ctx.intent.get("target_agent") != "finance" and COMPARE_VIEWED.search(shop.fold(ctx.message))):
            return _handle_compare_too_few
        # the two replies to "Bạn muốn rẻ hơn theo cách nào?" go there whatever the parse says
        folded = shop.fold(ctx.message)
        # "có loại nào cao cấp hơn không" labelled cheaper went to "rẻ hơn theo cách nào?" (held-out X15, 02/12)
        if action == "cheaper" and PRICIER_WORDS.search(folded) and "re hon" not in folded:
            return _handle_pricier
        if rejected or action == "cheaper" or ("re hon" in folded and (SAME_MODEL.search(folded) or OTHER_MODEL.search(folded))):
            return _handle_cheaper_followup
    return INTENT_HANDLERS.get(kind, _handle_product)


# "lấy cái rẻ hơn" / "chọn cái đắt hơn": one of the products just viewed, by price
PICK_BY_PRICE = re.compile(r"\b(lay|chon|mua|chot|xem)\s+(cai|mon|mau)\s+(re|dat|mac)\s+hon\b")
# numbers that are a term or an amount, not a model: "trả góp 6 tháng", "500k", "2 triệu"
NOT_MODEL = re.compile(r"\b\d+([.,]\d+)?\s*(thang|ngay|tuan|k|tr|trieu|nghin|ngan|d|dong|%)\b")


def _viewed_switch(ctx: ChatContext) -> str | None:
    """The product viewed earlier in this chat that the message goes back to, or None (3200, 02/12: after AirPods Pro 2
    then an iPhone 15, "còn airpods thì sao" opened AirPods 4 from the dataset; "quay lại cái iphone, review thế nào"
    stayed on the AirPods; "vậy lấy cái rẻ hơn, trả góp 6 tháng" after a compare was asked "rẻ hơn theo cách nào?").
    A viewed product matches when the message shares a name word with it and every model number in the message is in
    its name: "airpods" goes back to AirPods Pro 2, "airpods 4" does not."""
    current = ctx.session.get("query")
    viewed = [p for p in ctx.session.get("recent_products", []) if p.get("query")]
    folded = shop.fold(ctx.message)
    rejecting = ctx.intent.get("rejected") or any(c in folded for c in (*REJECTION_CUES, "khong ung"))
    # Claude's pick from the numbered products_in_chat (llm.parse maps it to a name), when it is a viewed one: it reads
    # "con tai nghe hồi nãy" and "cái điện thoại lúc nãy", which the name rule below cannot
    ref = ctx.intent.get("refers_to")
    if ref and ref != current and ref in {p["query"] for p in viewed} and not rejecting:
        return ref
    if (m := PICK_BY_PRICE.search(folded)) and len(viewed) >= 2:
        pick = (min if m.group(3) == "re" else max)(viewed, key=lambda p: p.get("price") or 0)
        return pick["query"]  # may be the product on screen: then it stays, and the payment in the message is checked
    if rejecting:
        return None  # "không ưng soundcore life q30" names a viewed product to turn it down, not to go back to it
    words = set(shop.tokens(NOT_MODEL.sub(" ", folded)))
    numbers = {w for w in words if any(ch.isdigit() for ch in w)}
    for p in reversed(viewed):
        if p["query"] == current:
            continue
        name = set(shop.tokens(shop.fold(p["query"])))
        shared = {w for w in (name & words) - shop.STOP if not w.isdigit() and len(w) >= 3}
        if shared and numbers <= name:
            return p["query"]
    return None


def _named_new_product(ctx: ChatContext) -> tuple[str | None, list[str]]:
    """Return the new crawled product the message asks for (or None) and the rejections that are not that product."""
    rejected = ctx.intent["rejected"]
    text = ctx.intent.get("product_text") or ""
    named = shop.resolve(text) if ctx.intent["intent"] == "product" and text else None
    viewed = {p["query"] for p in ctx.session.get("recent_products", [])}
    if not named or named == ctx.session.get("query") or (ctx.intent["action"] == "compare" and named in viewed):
        return None, rejected  # "so sánh A với B" over two viewed items is a compare, not a product switch
    folded = shop.fold(named)
    others = [r for r in rejected if r != folded and r not in folded.split()]
    if rejected and not others:  # only the named product itself is rejected: "không thích X, còn mẫu nào khác?"
        return None, rejected
    return named, others


NO_ANSWER = _note("advisor", "Mình chưa có đủ dữ liệu để trả lời câu này.",
                  ["Bạn thử gõ tên mẫu cụ thể hoặc dán link sản phẩm nhé."])
