"""HTTP API + session storage. One chat turn: parse -> room.select_handler -> agent messages (room.py) -> persist.
Run: uv run uvicorn momo_agent.api:app --port 8200"""
import json
from collections.abc import Iterator

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from . import about, finance, live, llm, memory, room, shop

app = FastAPI(title="momo-agent")
MEMORY = memory.MemoryStore()
SESSIONS: dict[str, dict] = {}


class ChatIn(BaseModel):
    session_id: str
    message: str
    persona: str = "nhanvien"
    strategy: str | None = None


class WatchlistIn(BaseModel):
    persona: str = "nhanvien"
    query: str
    name: str
    price: int
    seller: str = ""
    url: str | None = None
    reason: str = ""
    cooling_days: int = 0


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


@app.get("/api/health")
def health():
    return {"ok": True, "llm": llm.status()}


@app.get("/api/personas")
def personas():
    """Return all mock user profiles including default strategy, envelopes, and live safe_to_spend."""
    return {
        k: {
            "name": p.name,
            "income": p.income,
            "payday": p.payday,
            "balance": p.balance,
            "safe_to_spend": finance.check(1, p, strategy=p.default_strategy).safe_to_spend,
            "goal": p.goal,
            "default_strategy": p.default_strategy,
            "envelopes": p.envelopes,
            "note": p.note,
        }
        for k, p in finance.PERSONAS.items()
    }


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
    persona = finance.PERSONAS.get(body.persona, finance.PERSONAS["nhanvien"])
    active_strategy = body.strategy if body.strategy in finance.STRATEGIES else persona.default_strategy
    known = [p["query"] for p in session_state.get("recent_products", [])] + session_state.get("last_alternatives", [])
    intent = llm.parse(body.message, current_query=session_state.get("query"), known_products=list(dict.fromkeys(known)))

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
            memory.record_turn(session_state, body.message, session_state.get("query"), emitted)
        _persist_session(body.session_id, session_state)


@app.get("/api/watchlist")
def get_watchlist(persona: str = "nhanvien"):
    """Return saved cooling-off watchlist items for a user profile."""
    return {"items": MEMORY.list_watchlist(persona)}


@app.post("/api/watchlist")
def add_watchlist(body: WatchlistIn):
    """Save or update a cooling-off item in SQLite watchlist and return updated items."""
    p = finance.PERSONAS.get(body.persona, finance.PERSONAS["nhanvien"])
    MEMORY.upsert_watchlist({**body.model_dump(), "payday": p.payday})
    return {"items": MEMORY.list_watchlist(body.persona)}


@app.delete("/api/watchlist")
def remove_watchlist(persona: str, query: str):
    """Delete an item from the persona watchlist."""
    MEMORY.remove_watchlist(persona, query)
    return {"items": MEMORY.list_watchlist(persona)}


@app.post("/api/session/reset")
def reset_session(body: ResetSessionIn):
    """Clear both RAM cache and persisted SQLite state for a chat session."""
    SESSIONS.pop(body.session_id, None)
    MEMORY.clear_session(body.session_id)
    return {"ok": True}


@app.post("/api/chat")
def chat(body: ChatIn):
    """All messages of one turn as a single JSON payload (non-streaming clients); progress lines are left out."""
    return {"messages": [m for m in _iter_chat_messages(body) if "progress" not in m]}


@app.post("/api/chat/stream")
def chat_stream(body: ChatIn):
    """Same as /api/chat, streamed as NDJSON so Turn 1 shows before Turns 2-3 finish."""
    def _generate():
        for msg in _iter_chat_messages(body):
            yield json.dumps(msg, ensure_ascii=False) + "\n"

    return StreamingResponse(
        _generate(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )