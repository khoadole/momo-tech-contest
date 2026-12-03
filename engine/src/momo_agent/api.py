"""HTTP API + session storage. One chat turn: parse -> room.select_handler -> agent messages (room.py) -> persist.
Run: uv run uvicorn momo_agent.api:app --port 8200"""
import json
from pathlib import Path
from collections.abc import Iterator
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Path as PathParam, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from . import about, auth, brief, finance, live, llm, memory, room, shop

app = FastAPI(title="momo-agent")
MEMORY = memory.MemoryStore()
SESSIONS: dict[str, dict] = {}


# A random id the browser keeps in localStorage: it only separates watchlists between people trying the demo.
# It is not a login (anyone who knows an id can read that list); a real build uses the MoMo account instead.
UserId = Field("", max_length=64, pattern=r"^[A-Za-z0-9_-]*$")


Money = Field(ge=0, le=10**10)
Name = Field(max_length=40)


class BillIn(BaseModel):
    name: str = Name
    amount: int = Money
    due_day: int = Field(ge=1, le=31)


class GoalIn(BaseModel):
    name: str = Name
    target: int = Money
    saved: int = Money
    monthly: int = Field(ge=1, le=10**10)


class EnvelopeIn(BaseModel):
    limit: int = Money
    spent: int = Money


class WalletIn(BaseModel):
    """The user's own numbers ("Ví của tôi"): validated here, sent with each chat turn, never stored."""
    name: str = Name
    income: int = Field(ge=1, le=10**10)
    payday: int = Field(ge=1, le=31)
    balance: int = Money
    bills: list[BillIn] = Field(max_length=6)
    bnpl_due: int = Money
    goal: GoalIn
    wants_spent: int = Field(0, ge=0, le=10**10)
    default_strategy: Literal["80_20", "50_30_20", "envelopes"] = "80_20"
    envelopes: dict[str, EnvelopeIn] | None = Field(None, max_length=10)


def _profile(w: WalletIn) -> finance.Profile:
    d = w.model_dump()
    if d["envelopes"] is None:
        del d["envelopes"]  # absent -> scaled defaults
    return finance.profile_from_wallet(d)


class PurchaseIn(BaseModel):
    """A purchase the user confirmed on a "Sẵn sàng mua" card (03/12); kept in the browser, never stored here."""
    price: int = Money
    pay_now: int = Money
    bnpl: int = Money
    category: str | None = Field(None, max_length=20)


class ChatIn(BaseModel):
    session_id: str
    message: str
    persona: str = "nhanvien"
    user_id: str = UserId
    # envelope limits the user set with the sliders (web, 02/12), {group: limit}; never stored on the server
    limits: dict[str, Annotated[int, Field(ge=0, le=10**10)]] | None = Field(None, max_length=10)
    strategy: str | None = None
    wallet: WalletIn | None = None
    purchases: list[PurchaseIn] | None = Field(None, max_length=50)


class WatchlistIn(BaseModel):
    persona: str = "nhanvien"
    user_id: str = UserId
    query: str
    name: str
    price: int
    seller: str = ""
    url: str | None = None
    reason: str = ""
    cooling_days: int = 0
    payday: int | None = Field(None, ge=1, le=31)  # the wallet's own payday; absent -> the mock persona's


class ResetSessionIn(BaseModel):
    session_id: str


def _get_session(session_id: str) -> dict:
    """Return active in-memory session dict, hydrating persisted working memory from SQLite if needed."""
    if session_id in SESSIONS:
        return SESSIONS[session_id]
    state = MEMORY.load_session(session_id)
    if state.get("query"):
        state["data"] = shop.crawl(state["query"])
        if live.enabled():  # the service caches Shopee 4 h and Lazada 30 min, so this is usually instant
            state["data"] = live.merge(state["data"],
                                       live.fetch(live.marketplace_link(state.get("url") or "") or state["query"]))
        state["data"] = room.with_retail(state["query"], state["data"])  # retailer pages are cached 6 h
    SESSIONS[session_id] = state
    return state


def _persist_session(session_id: str, state: dict) -> None:
    """Persist compact session working memory to SQLite."""
    MEMORY.save_session(session_id, state)


def _code_version() -> dict:
    """The commit this process started from, and whether the tree had uncommitted changes then (02/12: 8200 ran code
    two sessions had left uncommitted, and nothing said so)."""
    import subprocess
    root = Path(__file__).resolve().parents[3]
    try:
        run = lambda *a: subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=5).stdout
        return {"git_sha": run("rev-parse", "--short", "HEAD").strip() or None, "is_dirty": bool(run("status", "--porcelain").strip())}
    except (OSError, subprocess.SubprocessError):
        return {"git_sha": None, "is_dirty": None}


CODE = _code_version()  # read once: what the running process was started from


@app.get("/api/health")
def health():
    return {"ok": True, "llm": llm.status(), **CODE}


def _persona_view(p: finance.Profile) -> dict:
    return {
        "name": p.name,
        "income": p.income,
        "payday": p.payday,
        "balance": p.balance,
        "safe_to_spend": finance.check(1, p, strategy=p.default_strategy).safe_to_spend,
        "goal": p.goal,
        "default_strategy": p.default_strategy,
        "envelopes": p.envelopes,
        "note": p.note,
        "bills": [{"name": n, "amount": amt, "due_day": d} for n, amt, d in p.bills],
        "bnpl_due": p.bnpl_due,
        "wants_spent": p.wants_spent,
    }


@app.get("/api/personas")
def personas():
    """Return all mock user profiles including default strategy, envelopes, and live safe_to_spend."""
    return {k: _persona_view(p) for k, p in finance.PERSONAS.items()}


@app.post("/api/wallet/preview")
def wallet_preview(body: WalletIn):
    """The profile a typed wallet becomes (same shape as /api/personas), without chatting or storing anything."""
    return _persona_view(_profile(body))


@app.get("/api/examples")
def examples():
    return room.EXAMPLES


@app.get("/api/about")
def api_about():
    """The "Minh bạch" panel: why use the bot, data sources, rules, limits, where user data goes (about.py)."""
    return about.about()


def _iter_chat_messages(body: ChatIn) -> Iterator[dict]:
    """Parse the message, route it (room.select_handler), yield agent messages, then persist the session."""
    # [01]: Hydrate persistent session memory, active persona, strategy, and parsed message intent
    session_state = _get_session(body.session_id)
    if body.persona == "custom" and body.wallet:
        persona = _profile(body.wallet)
    else:
        persona = finance.PERSONAS.get(body.persona, finance.PERSONAS["nhanvien"])
    if body.limits:
        persona = finance.with_limits(persona, body.limits)
    if body.purchases:
        persona = finance.with_purchases(persona, [b.model_dump() for b in body.purchases])
    active_strategy = body.strategy if body.strategy in finance.STRATEGIES else persona.default_strategy
    known = [p["query"] for p in session_state.get("recent_products", [])] + session_state.get("last_alternatives", [])
    shopping = brief.Brief.load(session_state.get("brief"))
    intent = llm.parse(body.message, current_query=session_state.get("query"), known_products=list(dict.fromkeys(known)),
                       brief_view=brief.view(shopping, session_state), viewed=session_state.get("recent_products"))
    # the patch is validated and merged by code; "mắc hơn" / "rẻ hơn chút" move from the card's or the shown prices
    recent = session_state.get("recent_products") or []
    ref = (recent[-1]["price"] if shopping.stage == "card_shown" and recent
           else min((r["price"] for r in shopping.results), default=None))
    # while results are shown, "rẻ hơn" means a lower ceiling (no card to find cheaper models of)
    patch = intent.get("brief") or {}
    if shopping.stage == "results_shown" and intent["action"] == "cheaper" and patch.get("budget_op") == "keep":
        patch["budget_op"] = "lower"
    # a refused or off-topic message changes nothing in what the user is shopping for
    intent["brief_changes"] = ([] if intent["intent"] in ("unsafe", "off_topic") or llm.guard(body.message)
                               else brief.apply(shopping, intent.get("brief"), body.message, ref))
    session_state["brief"] = shopping.dump()

    if intent["payment"] != "unknown":
        session_state["payment"] = intent["payment"]
        session_state["months"] = max(1, intent["months"])
    elif intent["intent"] == "product":
        session_state["payment"] = "tra_ngay"
        session_state["months"] = 1

    # [02]: Build normalized ChatContext and route to Layer 1 handler registry while persisting turns
    ctx = room.ChatContext(
        message=body.message,
        persona_key=body.persona,
        user_id=body.user_id,
        store=MEMORY,
        session=session_state,
        persona=persona,
        strategy=active_strategy,
        intent=intent,
        payment=session_state.get("payment", "tra_ngay"),
        months=session_state.get("months", 1),
    )
    handler = room.select_handler(ctx)
    emitted: list[dict] = []
    if first := room.working_line(handler, ctx):
        yield first
    try:
        for msg in handler(ctx):
            if "progress" in msg:  # "Đang đọc giá Shopee, Lazada...": a status line, not a chat message
                yield msg
                continue
            emitted.append(msg)
            yield msg
        if not emitted:  # e.g. finance-only turn on an item with no known price: never leave the user unanswered
            msg = room.NO_ANSWER
            emitted.append(msg)
            yield msg
    finally:
        if emitted:
            shopping = brief.Brief.load(session_state.get("brief"))  # handlers may have stored shown results
            brief.after_turn(shopping, emitted, session_state)
            session_state["brief"] = shopping.dump()
            memory.record_turn(session_state, body.message, session_state.get("query"), emitted)
        _persist_session(body.session_id, session_state)


@app.get("/api/watchlist")
def get_watchlist(request: Request, persona: str = "nhanvien",
                  user_id: str = Query("", max_length=64, pattern=r"^[A-Za-z0-9_-]*$")):
    """Return this browser's (or signed-in account's) saved cooling-off watchlist items for a profile."""
    user_id = auth.user_id(request, user_id)
    return {"items": MEMORY.list_watchlist(persona, user_id)}


@app.post("/api/watchlist")
def add_watchlist(body: WatchlistIn, request: Request):
    """Save or update a cooling-off item in SQLite watchlist and return updated items."""
    body = body.model_copy(update={"user_id": auth.user_id(request, body.user_id)})
    p = finance.PERSONAS.get(body.persona, finance.PERSONAS["nhanvien"])
    MEMORY.upsert_watchlist({**body.model_dump(), "payday": body.payday or p.payday})
    return {"items": MEMORY.list_watchlist(body.persona, body.user_id)}


@app.delete("/api/watchlist")
def remove_watchlist(persona: str, query: str, request: Request,
                     user_id: str = Query("", max_length=64, pattern=r"^[A-Za-z0-9_-]*$")):
    """Delete an item from this browser's persona watchlist."""
    user_id = auth.user_id(request, user_id)
    MEMORY.remove_watchlist(persona, query, user_id)
    return {"items": MEMORY.list_watchlist(persona, user_id)}


# ---------- a signed-in account's own data, the same on every device (web/src/app/auth.ts syncs it) ----------

STORE_KEY = r"^momo_agent_(threads|persona|wallet|limits|purchases)_v1$"
STORE_MAX = 2_000_000  # characters per value: about a hundred long chats


class StoreIn(BaseModel):
    value: str | None = Field(None, max_length=STORE_MAX)


def _account(request: Request) -> str:
    """The verified account; guests keep their data in the browser only."""
    uid = auth.user_id(request)
    if not uid.startswith("u_"):
        raise HTTPException(401, "Cần đăng nhập để đồng bộ dữ liệu giữa các máy.")
    return uid


@app.get("/api/store")
def get_store(request: Request):
    return {"items": MEMORY.get_store(_account(request))}


@app.put("/api/store/{key}")
def put_store(body: StoreIn, request: Request, key: str = PathParam(pattern=STORE_KEY)):
    MEMORY.put_store(_account(request), key, body.value)
    return {"ok": True}


@app.post("/api/session/reset")
def reset_session(body: ResetSessionIn):
    """Clear both RAM cache and persisted SQLite state for a chat session."""
    SESSIONS.pop(body.session_id, None)
    MEMORY.clear_session(body.session_id)
    return {"ok": True}


@app.post("/api/chat")
def chat(body: ChatIn, request: Request):
    """All messages of one turn as a single JSON payload (non-streaming clients); progress lines are left out."""
    body = body.model_copy(update={"user_id": auth.user_id(request, body.user_id)})
    return {"messages": [m for m in _iter_chat_messages(body) if "progress" not in m]}


@app.post("/api/chat/stream")
def chat_stream(body: ChatIn, request: Request):
    """Same as /api/chat, streamed as NDJSON so Turn 1 shows before Turns 2-3 finish."""
    body = body.model_copy(update={"user_id": auth.user_id(request, body.user_id)})
    def _generate():
        for msg in _iter_chat_messages(body):
            yield json.dumps(msg, ensure_ascii=False) + "\n"

    return StreamingResponse(
        _generate(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )