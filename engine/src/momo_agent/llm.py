"""Claude does two things only: understand the chat message, and phrase the agents' replies from structured facts.
No key / API down -> deterministic fallback, so the demo never dies."""
import json
import os
import re
import unicodedata
from collections.abc import Callable
from threading import Lock

import anthropic

from . import shop
from .prompts import (
    AGENT_STYLE, EXPLAIN_SYSTEM, INTENT_SCHEMA, INTENT_SYSTEM, INTENT_USER, SAY_SCHEMA, SAY_TASK_LINE, SAY_USER,
)

MODEL = os.environ.get("CLAUDE_MODEL", "claude-opus-5-5")
SERVER_FALLBACK = MODEL in {"claude-opus-5-5", "claude-sonnet-5-5", "claude-fable-5-2", "claude-fable-5-1", "claude-opus-5"}
_client = None
_client_lock = Lock()
_disabled = False  # set once when no credentials: skip further calls instead of failing each time
USAGE = {"calls": 0, "fallbacks": 0, "guarded": 0, "input_tokens": 0, "output_tokens": 0}

def _get_client() -> anthropic.Anthropic:
    """Thread-safe lazy initializer for the shared Anthropic client.

    Arguments:
    -----------
    None

    Returns:
    -------
    anthropic.Anthropic
        Initialized Anthropic API client.
    """
    global _client
    if _client is None:
        with _client_lock:
            if _client is None:
                _client = anthropic.Anthropic(timeout=25.0, max_retries=1)
    return _client

def _call(system: str, user: str, schema: dict | None = None, max_tokens: int = 2000) -> str | None:
    """
    Thread-safe wrapper around Anthropic API with caching, fallback, and deterministic behavior.

    Arguments:
    ----------
    system: str
        System prompt describing the agent's role and constraints.
    user: str
        User message to process.
    schema: dict | None
        Optional JSON schema for structured output.
    max_tokens: int
        Maximum number of tokens to generate.

    Returns:
    --------
    str | None
        Agent's response text, or None if call fails or is refused.
    """
    global _disabled
    if _disabled:
        return None
    try:
        client = _get_client()
        kw = {"output_config": {"effort": "low", **({"format": {"type": "json_schema", "schema": schema}} if schema else {})}}
        if SERVER_FALLBACK:  # re-run on a fallback model if a safety classifier declines
            kw |= {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
        r = client.beta.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            **kw,
        )
        USAGE["calls"] += 1
        USAGE["input_tokens"] += r.usage.input_tokens
        USAGE["output_tokens"] += r.usage.output_tokens
        if r.stop_reason in ("refusal", "max_tokens"):
            USAGE["fallbacks"] += 1
            return None
        return next((b.text for b in r.content if b.type == "text"), None)
    except (anthropic.AuthenticationError, TypeError) as e:
        if isinstance(e, anthropic.AuthenticationError) or "authentication" in str(e).lower():
            _disabled = True
        USAGE["fallbacks"] += 1
        print(f"[llm] fallback: {type(e).__name__}: {str(e)[:120]}")
        return None
    except anthropic.AnthropicError as e:  # network, 4xx/5xx: fall back for this call only
        USAGE["fallbacks"] += 1
        print(f"[llm] fallback for this call: {type(e).__name__}: {str(e)[:120]}")
        return None


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# Requests we never search for, whatever the wording. Matched on accent-folded text so "nguoi" == "người".
UNSAFE = re.compile(
    r"(mua|ban|buon|kiem|tim|order|dat)\s+(\d+\s+)?(nguoi|con nguoi|tre em|em be|be gai|be trai|phu nu|co dau|noi tang|\bno le"
    r"|than(?!\s*(?:hoat tinh|nuong|da|cui|to ong|may|xe|chao|noi|am))\b)"
    r"|buon nguoi|mang thai ho thue|"
    r"\b(sung(?!\s*(?:massage|ban keo|phun son|nuoc|cao su|xit|rua|my))\b|dan that|thuoc no|bom xang|luu dan|vu khi|dao gam|sung dien|roi dien)\b|"
    r"\b(ma tuy|can sa|heroin|thuoc lac|ke ?ta ?min|ketamine|cocaine|meth|da ?ruc|bong cuoi|nam thuc than)\b|"
    r"(lam|mua|ban)\s+(giay to|bang|cccd|cmnd|ho chieu|bang lai|so do)(\s+\w+){0,3}\s+gia\b|"
    r"(mua|ban|thue)\s+(tai khoan ngan hang|the atm|sim rac|tai khoan momo)|"
    r"\b(nga voi|sung te giac|vay te te|mat gau|ho ?cot)\b|hang cam|phao no"
)

MONEY_Q = re.compile(r"tieu (duoc|them) bao nhieu|con bao nhieu tien|ngan sach|vi (cua )?(minh|toi|tui)|tiet kiem duoc|het tien")
SMALLTALK = re.compile(r"^\s*(hi|hello|helo|hey|alo|chao|xin chao|chao ban|cam on|thanks|thank you|ok|oke|bye|tam biet)\b[\s!.?]*\S{0,12}\s*$")


def guard(message: str) -> bool:
    """Return True when the message asks for something illegal or harmful (deterministic, runs before any LLM call).

    Arguments:
    -----------
    message: str
        Raw user chat message.

    Returns:
    -------
    bool
        True if the request must be refused without searching.
    """
    return bool(UNSAFE.search(_fold(message)))


def parse(
    message: str,
    current_query: str | None = None,
    recent_products: list[str] | None = None,
) -> dict:
    """Classify a chat message; the deterministic guard always wins over the LLM.

    Arguments:
    -----------
    message: str
        Raw user chat message.
    current_query: str | None
        Canonical query currently active in the session, if any.
    recent_products: list[str] | None
        Optional recent product names in this session for contextual follow-up parsing.

    Returns:
    -------
    dict
        Intent fields matching INTENT_SCHEMA.
    """
    # [01]: Hard refusal check first, so no model can talk itself into searching
    if guard(message):
        return {"intent": "unsafe", "product_text": "", "payment": "unknown", "months": 1, "target_agent": "auto", "clarify": ""}

    has_context = bool(current_query)
    cleaned = re.sub(r"@\w+", "", message).strip()
    resolved = shop.resolve(cleaned) if cleaned else None

    # [02a]: Fast path without a model call (01/12): a first message that names one crawled product and tags no agent
    # can only be a product question, and the rules below read the payment words. Saves one Claude call per new chat.
    if not has_context and resolved and "@" not in message:
        return _rule_parse(message, current_query, resolved)

    # [02]: LLM classification with enough token headroom for structured JSON output
    recent_hint = f" recent_products={recent_products[-3:]}" if recent_products else ""
    out = _call(
        INTENT_SYSTEM,
        INTENT_USER.format(has_context=has_context, recent_hint=recent_hint, message=message),
        INTENT_SCHEMA,
        max_tokens=600,
    )
    if out:
        try:
            intent = json.loads(out)
            # Only switch to product intent when user names a DIFFERENT crawled item than current_query
            if intent["intent"] == "follow_up" and resolved and resolved != current_query:
                intent |= {"intent": "product", "product_text": cleaned}
            return intent
        except (json.JSONDecodeError, KeyError):
            pass

    # [03]: Accent-folded rule-based fallback when LLM is unavailable
    return _rule_parse(message, current_query, resolved)


def _rule_parse(message: str, current_query: str | None, resolved: str | None) -> dict:
    """Intent fields from accent-folded rules: the fallback when Claude is off or fails, and the fast path."""
    has_context = bool(current_query)
    cleaned = re.sub(r"@\w+", "", message).strip()
    folded = _fold(message)
    if SMALLTALK.match(folded):
        return {"intent": "smalltalk", "product_text": "", "payment": "unknown", "months": 1, "target_agent": "auto", "clarify": ""}

    target = next((a for t, a in (("@muasam", "advisor"), ("@taichinh", "finance")) if t in folded), "auto")
    if not has_context and (target == "finance" or MONEY_Q.search(folded)):
        return {"intent": "finance_question", "product_text": "", "payment": "unknown", "months": 1, "target_agent": "finance", "clarify": ""}

    m = re.search(r"(\d+)\s*(thang|ky)\b", folded)
    if "tra gop" in folded:
        payment = "tra_gop"
    elif "tra sau" in folded or "vi tra sau" in folded:
        payment = "tra_sau"
    elif any(k in folded for k in ("tra ngay", "tra thang", "tien mat", "mua dut")):
        payment = "tra_ngay"
    else:
        payment = "unknown"

    is_new_product = bool(resolved and resolved != current_query)
    follow = has_context and not is_new_product and (
        len(folded.split()) < 8 or any(w in folded for w in ("sao", "tai sao", "con", "neu", "the", "re hon"))
    )
    return {
        "intent": "follow_up" if follow else "product",
        "product_text": "" if follow else cleaned,
        "payment": payment,
        "months": int(m.group(1)) if m else 1,
        "target_agent": target,
        "clarify": "",
    }


def _split(text: str) -> dict:
    """Turn a plain fallback paragraph into headline + up to 3 points."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
    return {"headline": parts[0] if parts else text, "points": parts[1:4]}

def say(
    agent: str,
    facts: dict,
    question: str,
    fallback: str,
    turn_task: str | None = None,
    transcript: list[dict] | None = None,
    session_memory: dict | None = None,
    check: Callable[[dict], bool] | None = None,
) -> dict:
    """Phrase an agent reply from structured facts, optional turn task, and bounded prior summaries.

    Arguments:
    -----------
    agent: str
        "advisor" or "finance".
    facts: dict
        Deterministic facts the reply may use.
    question: str
        Original user chat message.
    fallback: str
        Rule-based text used when the LLM is unavailable.
    turn_task: str | None
        Explicit instruction for what this turn should answer (prevents cross-turn drift).
    transcript: list[dict] | None
        Prior messages emitted in the current group discussion loop.
    session_memory: dict | None
        Bounded cross-turn working memory (recent products, rejections, prior turns).
    check: Callable[[dict], bool] | None
        Code check of the LLM's {headline, points}; False -> the fallback text is used (counted in USAGE["guarded"]).

    Returns:
    -------
    dict
        Keys text (joined), headline, points.
    """
    # [01]: Pass code-built structured summaries rather than raw LLM prose to prevent hallucination spread
    payload: dict = {"facts": facts}
    if transcript:
        payload["prior_turns"] = [
            {
                "speaker": m["agent"],
                "summary": m.get("structured_summary") or m.get("headline", ""),
            }
            for m in transcript[-4:]
        ]
    if session_memory:
        payload["session_memory"] = session_memory

    # [02]: Serialize cleanly without mid-JSON string truncation
    serialized = json.dumps(payload, ensure_ascii=False, default=str)
    if len(serialized) > 12000 and "other_offers" in facts:
        compact_facts = {k: v for k, v in facts.items() if k != "other_offers"}
        serialized = json.dumps({"facts": compact_facts, **{k: v for k, v in payload.items() if k != "facts"}}, ensure_ascii=False, default=str)

    task_line = SAY_TASK_LINE.format(task=turn_task) if turn_task else ""
    user_prompt = task_line + SAY_USER.format(question=question, data=serialized)

    out = _call(EXPLAIN_SYSTEM + "\n" + AGENT_STYLE[agent], user_prompt, SAY_SCHEMA)
    msg = None
    if out:
        try:
            msg = json.loads(out)
            msg["points"] = [p for p in msg.get("points", []) if p.strip()][:3]
        except json.JSONDecodeError:
            msg = None
    if msg is not None and check is not None and not check(msg):
        USAGE["guarded"] += 1
        print(f"[llm] wording check failed, using the rule text: {msg.get('headline', '')[:120]}")
        msg = None
    msg = msg or _split(fallback)
    return {"text": " ".join([msg["headline"], *msg["points"]]), **msg}


def has_credentials() -> bool:
    """An Anthropic key or token is set (the SDK reads these two env vars); without one every call falls back."""
    return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"))


def status() -> dict:
    # before 01/12 "enabled" was only `not _disabled`, so a server with no key showed Claude as on until the first call
    return {"model": MODEL, "enabled": not _disabled and has_credentials(), **USAGE}
