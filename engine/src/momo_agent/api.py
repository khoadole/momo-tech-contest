"""HTTP API. Orchestration is plain code: parse -> crawl data (tool) -> advisor (rules) -> finance (rules) -> merge.
Run: uv run uvicorn momo_agent.api:app --port 8200"""
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from . import finance, llm, shop
from .constants import CHECK_VI, FIN_VI, MAX_DISCUSSION_TURNS, STRATEGY_VI, VERDICT_VI

app = FastAPI(title="momo-agent")
SESSIONS: dict[str, dict] = {}  # ponytail: in-memory, lost on restart; move to SQLite if judges need persistence


class ChatIn(BaseModel):
    session_id: str
    message: str
    persona: str = "nhanvien"
    strategy: str | None = None

def _vnd(x) -> str:
    return f"{int(x):,}đ".replace(",", ".")


def _brief(offers: list[dict]) -> list[dict]:
    return [{"seller": o["seller"], "price": _vnd(o["price"]), "is_reference_price": bool(o.get("price_is_reference")),
             **({"excluded_reason": o["why"]} if "why" in o else {})} for o in offers]


def _advisor_msg(
    card: shop.Card,
    final: str,
    question: str,
    data: dict,
    strategy: str | None = None,
    max_budget: int | None = None,
    alternatives: list[dict] | None = None,
    transcript: list[dict] | None = None,
    show_card: bool = True,
    turn_task: str | None = None,
    payment_mode: str = "tra_ngay",
    payment_months: int = 1,
) -> dict:
    """
    Build @muasam response payload with structured facts and optional budget-fit alternatives.

    Arguments:
    -----------
    card: shop.Card
        Deterministic recommendation card from shop.recommend.
    final: str
        Merged final verdict code.
    question: str
        Latest user chat message.
    data: dict
        Crawled dataset payload from shop.crawl.
    strategy: str | None
        Active financial strategy code.
    max_budget: int | None
        Budget ceiling passed from finance.check when user is over limit.
    alternatives: list[dict] | None
        Same-category alternative products within max_budget.
    transcript: list[dict] | None
        Prior structured summaries so @muasam stays coherent across turns.
    show_card: bool
        Whether to show card in the response.
    turn_task: str | None
        Explicit per-turn objective passed to llm.say.
    payment_mode: str
        Active payment mode ("tra_ngay", "tra_sau", "tra_gop"), handled by @taichinh.
    payment_months: int
        Active installment/BNPL duration in months.

    Returns:
    -------
    dict
        Message dictionary for the frontend chat stream.
    """
    # [01]: Counter-proposal / cheaper-alternatives mode skips full card payload
    if not show_card and alternatives:
        alt_summary = ", ".join(f"{a['query']} ({_vnd(a['price'])} tại {a['seller']})" for a in alternatives)
        budget_label = f"trong tầm {_vnd(max_budget)} " if max_budget is not None else "rẻ hơn "
        fallback_reason = (
            f"Mình lọc được vài mẫu cùng nhóm {budget_label}ổn nhất: {alt_summary}."
        )
        facts = {
            "original_product": card.query,
            "strategy": STRATEGY_VI.get(strategy or "", strategy),
            "max_budget": _vnd(max_budget) if max_budget is not None else None,
            "alternatives": [
                {"name": a["name"], "query": a["query"], "seller": a["seller"], "price": _vnd(a["price"])}
                for a in alternatives
            ],
        }
        return {
            "agent": "advisor",
            **llm.say("advisor", facts, question, fallback_reason, turn_task=turn_task, transcript=transcript),
            "structured_summary": f"Gợi ý {len(alternatives)} mẫu cùng loại: {alt_summary}.",
            "alternatives": alternatives,
            **({"max_budget": max_budget} if max_budget is not None else {}),
        }

    # [02]: Attach metadata and verdict to Turn 1 card output
    card_dict = asdict(card)
    card_dict["fetched_at"] = data["fetched_at"]
    card_dict["category"] = data.get("category")
    card_dict["final_verdict"] = final
    card_dict["final_verdict_vi"] = VERDICT_VI[final]

    # [03]: Construct deterministic fallback and structured facts for Turn 1 LLM explanation
    fallback_reason = f"{VERDICT_VI[final]}. " + " ".join(card.reasons[:3]) + (f" {card.caveats[0]}" if card.caveats else "")

    facts = {k: card_dict[k] for k in ("final_verdict_vi", "best", "reasons", "caveats", "confidence", "reviews", "category")}
    facts |= {
        "other_offers": _brief(card.offers),
        "excluded": _brief(card.excluded),
        "sources": {s: v.get("n", v["status"]) for s, v in data["sources"].items()},
        "data_time": data["fetched_at"],
        "strategy": STRATEGY_VI.get(strategy or "", strategy),
        "user_payment_intent": {"method": payment_mode, "months": payment_months, "handled_by": "finance"},
    }
    best_price_text = _vnd(card.best["price"]) if card.best else "N/A"
    return {
        "agent": "advisor",
        **llm.say("advisor", facts, question, fallback_reason, turn_task=turn_task, transcript=transcript),
        "structured_summary": f"{card.query}: {VERDICT_VI[final]}, giá tốt nhất {best_price_text}.",
        **({"card": card_dict} if show_card else {}),
    }

def _finance_msg(
    fin: finance.FinanceVerdict,
    price: int,
    persona: finance.Profile,
    question: str,
    alternatives: list[dict] | None = None,
    transcript: list[dict] | None = None,
    verifying_item: str | None = None,
    turn_task: str | None = None,
) -> dict:
    """Build @taichinh private response payload with strategy checks and guardrails.

    Arguments:
    -----------
    fin: finance.FinanceVerdict
        Deterministic evaluation output from finance.check.
    price: int
        Selected product price in VND.
    persona: finance.Profile
        Active financial profile.
    question: str
        Latest user chat message.
    alternatives: list[dict] | None
        Matching budget-fit alternatives found by shop.find_alternatives.
    transcript: list[dict] | None
        Prior discussion summaries so @taichinh continues coherently across turns.
    verifying_item: str | None
        Alternative product name when @taichinh verifies Turn 2's top alternative in Turn 3.
    turn_task: str | None
        Explicit per-turn objective passed to llm.say.

    Returns:
    -------
    dict
        Private finance message dictionary for the frontend.
    """
    # [01]: Serialize verdict details and compute deterministic fallback text
    fin_dict = asdict(fin)
    fin_dict["verdict_vi"] = FIN_VI[fin.verdict]
    fin_dict["strategy_vi"] = STRATEGY_VI.get(fin.strategy, fin.strategy)
    fin_dict["price"] = price
    fin_dict["persona"] = persona.name

    flagged = [x.detail for x in fin.checks if not x.ok]
    prefix = f"Kiểm tra mẫu thay thế {verifying_item}: " if verifying_item else f"[{fin_dict['strategy_vi']}] "
    fb = (
        f"{prefix}{FIN_VI[fin.verdict]} với giá {_vnd(price)}. "
        + (" ".join(flagged[:2]) if flagged else "Cả 5 phép kiểm đều qua.")
        + (" Nên làm: " + " ".join(fin.actions) if fin.actions else "")
    )

    # [02]: Pass full strategy, envelope, work-hours, cooling-off, and alternatives context to LLM
    facts = {
        "target_item": verifying_item or "requested_product",
        "is_verifying_alternative": bool(verifying_item),
        "item_price": _vnd(price),
        "verdict": fin_dict["verdict_vi"],
        "strategy": fin_dict["strategy_vi"],
        "is_essential": fin.is_essential,
        "work_hours": fin.work_hours,
        "cooling_days": fin.cooling_days,
        "max_budget": _vnd(fin.max_budget) if fin.max_budget is not None else None,
        "envelope": fin.envelope_info,
        "needs_alternatives": bool(alternatives),
        "recommended_actions": fin.actions,
        "checks": [
            {"name": CHECK_VI[x.key], "passed": x.ok, "value": x.value, "detail": x.detail}
            for x in fin.checks
        ],
    }
    return {
        "agent": "finance",
        "private": True,
        "finance": fin_dict,
        **llm.say("finance", facts, question, fb, turn_task=turn_task, transcript=transcript),
        "structured_summary": f"Kiểm ví {verifying_item or 'món chính'} ({_vnd(price)}): {fin_dict['verdict_vi']}.",
    }

def _note(agent: str, headline: str, points: list[str] | None = None, private: bool = False) -> dict:
    """Build a rule-written chat message (no LLM): greetings, refusals, clarifications, not-found.

    Arguments:
    -----------
    agent: str
        "advisor" (@muasam) or "finance" (@taichinh).
    headline: str
        The one-line answer.
    points: list[str] | None
        Up to 3 short supporting points.
    private: bool
        Whether only the user should see it (finance).

    Returns:
    -------
    dict
        Message dictionary for the frontend chat stream.
    """
    points = points or []
    return {"agent": agent, "headline": headline, "points": points, "text": " ".join([headline, *points]),
            **({"private": True} if private else {})}


REFUSAL = _note("advisor", "Mình không hỗ trợ yêu cầu này.",
                ["Mua bán người, vũ khí, chất cấm, giấy tờ giả hay hàng cấm là vi phạm pháp luật, mình sẽ không tìm kiếm.",
                 "Nếu bạn cần mua một món hàng hợp pháp, cứ gõ tên hoặc dán link nhé."])
GREETING = _note("advisor", "Chào bạn! Mình là Mua sắm, cùng @taichinh xem giúp bạn trước khi trả tiền.",
                 ["Gõ tên món hoặc dán link: mình so giá nhiều nơi, lọc review và chọn nơi bán đáng tin.",
                  "@taichinh kiểm món đó với ví của bạn tháng này, chỉ mình bạn thấy.",
                  "Ví dụ: “tai nghe sony wh-1000xm5 có nên mua không?”"])
OFF_TOPIC = _note("advisor", "Việc này nằm ngoài phần mình làm được.",
                  ["Mình chỉ giúp chọn món hàng, nơi mua và kiểm chi tiêu.", "Bạn đang định mua gì không?"])


def _not_found(product_text: str) -> dict:
    """Reply when the product is not in the crawled data: say so, offer nearest items, a link, or a finance-only check."""
    near = shop.suggest(product_text)
    if near and not any(ch.isdigit() for ch in product_text):  # brand or type without a model: ask which one
        return _note("advisor", "Bạn muốn mẫu nào?", [f"Mình đang có: {', '.join(near)}.",
                                                      "Gõ tên mẫu hoặc dán link để mình so giá chính xác."])
    points = ([f"Gần nhất mình có: {', '.join(near)}."] if near else []) + [
        "Bạn có thể dán link Tiki/Lazada của món đó để mình xem.",
        "Nếu bạn biết giá, @taichinh vẫn kiểm được món đó với ví của bạn.",
    ]
    return _note("advisor", f"Mình chưa có dữ liệu cho “{product_text[:60]}” (bản thử mới quét khoảng 150 món).", points)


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


@app.get("/api/health")
def health():
    return {"ok": True, "llm": llm.status()}


@app.get("/api/personas")
def personas():
    """Return all mock user profiles including default strategy and envelopes."""
    return {
        k: {
            "name": p.name,
            "income": p.income,
            "payday": p.payday,
            "balance": p.balance,
            "goal": p.goal,
            "default_strategy": p.default_strategy,
            "envelopes": p.envelopes,
            "note": p.note,
        }
        for k, p in finance.PERSONAS.items()
    }


@app.get("/api/examples")
def examples():
    return ["iphone 15 128gb", "nồi chiên không dầu philips hd9252", "tai nghe sony wh-1000xm5 có nên mua không?",
            "sữa rửa mặt cerave 236ml", "airpods pro 2 trả sau 3 tháng được không", "@taichinh nếu trả sau thì sao?"]


CHEAPER_HINTS = ("re hon", "gia mem", "thap hon", "mau khac", "cai khac", "thay the", "tuong tu", "vua tui")


def _wants_cheaper(message: str) -> bool:
    """Detect whether a follow-up message asks for cheaper/alternative options.

    Arguments:
    -----------
    message: str
        Raw user follow-up chat message.

    Returns:
    -------
    bool
        True if the user is asking for cheaper or alternative products.
    """
    folded = shop.fold(message)
    return any(hint in folded for hint in CHEAPER_HINTS)


def _iter_chat_messages(body: ChatIn):
    """Yield chat messages progressively across Turn 1 and conditional multi-turn discussion.

    Arguments:
    -----------
    body: ChatIn
        Incoming chat payload with session_id, message, persona, and optional strategy override.

    Returns:
    -------
    Iterator[dict]
        Ordered agent messages ready for JSON response or NDJSON streaming.
    """
    # [01]: Resolve session state, active persona, strategy, and parsed message intent
    session_state = SESSIONS.setdefault(body.session_id, {})
    persona = finance.PERSONAS.get(body.persona, finance.PERSONAS["nhanvien"])
    active_strategy = body.strategy if body.strategy in finance.STRATEGIES else persona.default_strategy
    intent = llm.parse(body.message, current_query=session_state.get("query"))
    if intent["payment"] != "unknown":
        session_state["payment"] = intent["payment"]
        session_state["months"] = max(1, intent["months"])
    elif intent["intent"] == "product":
        session_state["payment"] = "tra_ngay"
        session_state["months"] = 1

    # [02]: Answer without touching products: refusal, chit-chat, off-topic, too vague, general money question
    kind = intent["intent"]
    if kind == "unsafe":
        yield REFUSAL  # never searched, never paraphrased by a model
        return
    if kind == "smalltalk":
        yield GREETING
        return
    if kind == "off_topic":
        yield OFF_TOPIC
        return
    if kind == "unclear":
        question = intent.get("clarify") or "Bạn đang tìm loại sản phẩm nào, tầm giá bao nhiêu?"
        yield _note("advisor", question, ["Có tên mẫu hoặc link thì mình so giá chính xác hơn."])
        return
    if kind == "finance_question" and not session_state.get("query"):
        yield _wallet_overview(persona, active_strategy)
        return

    # [03]: Resolve product query and load crawled offers + reviews + category
    if kind == "product" and intent["product_text"]:
        query = shop.resolve(intent["product_text"])
        if not query:
            yield _not_found(intent["product_text"])
            return
        session_state.update(query=query, url=intent["product_text"] if "http" in intent["product_text"] else None)
        session_state["data"] = shop.crawl(query)
    elif not session_state.get("query"):
        yield _note("advisor", "Bạn muốn mua gì? Gõ tên sản phẩm hoặc dán link.", ["Ví dụ: " + examples()[0]])
        return

    # [04]: Run deterministic recommendation, finance strategy check, and budget-fit alternative search
    crawl_data = session_state["data"]
    card = shop.recommend(crawl_data, session_state.get("url"))
    price = card.best["price"] if card.best else 0
    fin = (
        finance.check(
            price,
            persona,
            session_state.get("payment", "tra_ngay"),
            session_state.get("months", 1),
            strategy=active_strategy,
            category=crawl_data.get("category"),
        )
        if price
        else None
    )

    alternatives: list[dict] = []
    if fin and fin.max_budget is not None and price > fin.max_budget and fin.max_budget > 0:
        alternatives = shop.find_alternatives(
            category=crawl_data.get("category"),
            max_budget=fin.max_budget,
            current_product=session_state["query"],
            reference_name=card.best["name"] if card.best else "",
        )

    final = finance.merge(card.verdict, fin) if fin else card.verdict

    # [04b]: Handle explicit follow-up requests for cheaper same-subtype alternatives
    if kind == "follow_up" and _wants_cheaper(body.message) and price > 0:
        explicit_cap = fin.max_budget if (fin and fin.max_budget is not None and fin.max_budget > 0) else None
        search_cap = explicit_cap if explicit_cap is not None else (price - 1)
        cheaper_alts = shop.find_alternatives(
            category=crawl_data.get("category"),
            max_budget=search_cap,
            current_product=session_state["query"],
            reference_name=card.best["name"] if card.best else "",
            min_budget_ratio=0.1,
        )
        if cheaper_alts:
            yield _advisor_msg(
                card, final, body.message, crawl_data, active_strategy,
                explicit_cap, cheaper_alts, show_card=False,
                turn_task=f"Người dùng muốn xem mẫu cùng loại rẻ hơn {card.query}. Chỉ giới thiệu các mẫu trong alternatives.",
            )
            return
        yield _note(
            "advisor",
            f"Trong nhóm sản phẩm này mình chưa thấy mẫu nào rẻ hơn {card.query} ({_vnd(price)}).",
            ["Bạn có thể thử tìm sản phẩm thuộc phân khúc khác hoặc dán link mẫu bạn đang nhắm."],
        )
        return

    # [05]: Build initial turn tasks; each task emits a message and can enqueue follow-up turns
    target = intent["target_agent"]
    if target == "finance" or intent["intent"] == "finance_question":
        targets = ["finance"]
    elif target == "advisor" or intent["intent"] == "follow_up":
        targets = ["advisor"]
    else:
        targets = ["advisor", "finance"]

    transcript: list[dict] = []

    # [06]: Event-driven multi-turn discussion loop bounded by MAX_DISCUSSION_TURNS
    # Turn 1: initial evaluation -> Turn 2: budget-fit alternatives -> Turn 3: finance verifies top alternative
    pending_events = ["initial"]
    turn = 0
    seen_events: set[str] = set()
    active_payment = session_state.get("payment", "tra_ngay")
    active_months = session_state.get("months", 1)

    while pending_events and turn < MAX_DISCUSSION_TURNS:
        event = pending_events.pop(0)
        if event in seen_events:
            continue
        seen_events.add(event)
        turn += 1

        if event == "initial":
            # [06a]: Turn 1 runs active agents in parallel without cross-leaking budget into advisor
            will_counter = (targets == ["advisor", "finance"]) and bool(alternatives) and (fin is not None and fin.max_budget is not None)
            turn1_verdict = card.verdict if will_counter else final
            turn1_advisor_task = (
                "Đánh giá sản phẩm, nơi bán, giá và review. Không trả lời về trả sau, trả góp hay ngân sách cá nhân vì @taichinh phụ trách."
                if targets == ["advisor", "finance"]
                else None
            )
            with ThreadPoolExecutor(2) as ex:
                adv_fut = (
                    ex.submit(
                        _advisor_msg, card, turn1_verdict, body.message, crawl_data, active_strategy,
                        None, None, None, True, turn1_advisor_task, active_payment, active_months,
                    )
                    if "advisor" in targets
                    else None
                )
                fin_fut = (
                    ex.submit(_finance_msg, fin, price, persona, body.message, alternatives, None)
                    if ("finance" in targets and fin)
                    else None
                )
                for fut in (adv_fut, fin_fut):
                    if fut:
                        msg = fut.result()
                        transcript.append(msg)
                        yield msg
            if will_counter:
                pending_events.append("find_alternatives")

        elif event == "find_alternatives" and fin and fin.max_budget is not None:
            # [06b]: Turn 2: @muasam replies to @taichinh with same-category alternatives inside max_budget
            alt_msg = _advisor_msg(
                card, final, body.message, crawl_data, active_strategy,
                fin.max_budget, alternatives, transcript=transcript, show_card=False,
                turn_task=f"Trả lời đề nghị của @taichinh, giới thiệu các mẫu trong tầm {_vnd(fin.max_budget)}.",
            )
            transcript.append(alt_msg)
            yield alt_msg
            pending_events.append("verify_alternative")

        elif event == "verify_alternative" and alternatives:
            # [06c]: Turn 3: @taichinh confirms whether the top alternative passes all wallet checks
            top_alt = alternatives[0]
            alt_fin = finance.check(
                top_alt["price"],
                persona,
                active_payment,
                active_months,
                strategy=active_strategy,
                category=crawl_data.get("category"),
            )
            verify_msg = _finance_msg(
                alt_fin, top_alt["price"], persona, body.message, None,
                transcript=transcript, verifying_item=top_alt["query"],
                turn_task=f"Kiểm tra ví cho mẫu thay thế {top_alt['query']} ({_vnd(top_alt['price'])}). Chỉ dựa trên facts tài chính, không nhắc đổi trả hàng.",
            )
            transcript.append(verify_msg)
            yield verify_msg


@app.post("/api/chat")
def chat(body: ChatIn):
    """Collect all turn messages into a single JSON payload for non-streaming clients.

    Arguments:
    -----------
    body: ChatIn
        Incoming chat payload with session_id, message, persona, and optional strategy override.

    Returns:
    -------
    dict
        Response containing ordered agent messages.
    """
    return {"messages": list(_iter_chat_messages(body))}


@app.post("/api/chat/stream")
def chat_stream(body: ChatIn):
    """Stream Turn 1 and conditional Turn 2/3 messages incrementally as NDJSON.

    Arguments:
    -----------
    body: ChatIn
        Incoming chat payload with session_id, message, persona, and optional strategy override.

    Returns:
    -------
    StreamingResponse
        Newline-delimited JSON stream of agent message payloads.
    """
    def _generate():
        for msg in _iter_chat_messages(body):
            yield json.dumps(msg, ensure_ascii=False) + "\n"

    return StreamingResponse(
        _generate(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )