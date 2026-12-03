"""Lightweight SQLite-backed working memory (session history/rejections) and cooling watchlist."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "memory.db"
MAX_RECENT_PRODUCTS = 4
MAX_RECENT_TURNS = 6


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class MemoryStore:
    """Thread-safe SQLite store for compact session working memory and user watchlist items."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Initialize SQLite connection target and ensure schema tables exist.

        Arguments:
        -----------
        db_path: str | Path | None
            Optional override path for the SQLite database file. Defaults to MOMO_MEMORY_DB or data/memory.db.
        """
        raw_path = db_path or os.environ.get("MOMO_MEMORY_DB") or DEFAULT_DB_PATH
        self.db_path = Path(raw_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    query TEXT,
                    url TEXT,
                    payment TEXT NOT NULL DEFAULT 'tra_ngay',
                    months INTEGER NOT NULL DEFAULT 1,
                    recent_products TEXT NOT NULL DEFAULT '[]',
                    rejected_items TEXT NOT NULL DEFAULT '[]',
                    recent_turns TEXT NOT NULL DEFAULT '[]',
                    last_alternatives TEXT NOT NULL DEFAULT '[]',
                    brief TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL
                )
                """
            )
            # databases made before the shopping brief (02/12) get the column; their sessions start with an empty brief
            if "brief" not in {r[1] for r in conn.execute("PRAGMA table_info(sessions)")}:
                conn.execute("ALTER TABLE sessions ADD COLUMN brief TEXT NOT NULL DEFAULT '{}'")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_store (
                    user_id TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, key)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS watchlist_user (
                    user_id TEXT NOT NULL DEFAULT '',
                    persona TEXT NOT NULL,
                    query TEXT NOT NULL,
                    name TEXT NOT NULL,
                    price INTEGER NOT NULL,
                    seller TEXT NOT NULL DEFAULT '',
                    url TEXT,
                    reason TEXT NOT NULL DEFAULT '',
                    cooling_days INTEGER NOT NULL DEFAULT 0,
                    payday INTEGER NOT NULL DEFAULT 10,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, persona, query)
                )
                """
            )

    def load_session(self, session_id: str) -> dict:
        """Load persisted session metadata into a mutable working-memory dict."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
        if not row:
            return {}
        return {
            "query": row["query"],
            "url": row["url"],
            "payment": row["payment"] or "tra_ngay",
            "months": row["months"] or 1,
            "recent_products": json.loads(row["recent_products"] or "[]"),
            "rejected_items": json.loads(row["rejected_items"] or "[]"),
            "recent_turns": json.loads(row["recent_turns"] or "[]"),
            "last_alternatives": json.loads(row["last_alternatives"] or "[]"),
            "brief": json.loads(row["brief"] or "{}"),
        }

    def save_session(self, session_id: str, state: dict) -> None:
        """Persist compact session working memory fields (excluding heavyweight crawl blobs)."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (
                    session_id, query, url, payment, months,
                    recent_products, rejected_items, recent_turns, last_alternatives, brief, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    query = excluded.query,
                    url = excluded.url,
                    payment = excluded.payment,
                    months = excluded.months,
                    recent_products = excluded.recent_products,
                    rejected_items = excluded.rejected_items,
                    recent_turns = excluded.recent_turns,
                    last_alternatives = excluded.last_alternatives,
                    brief = excluded.brief,
                    updated_at = excluded.updated_at
                """,
                (
                    session_id,
                    state.get("query"),
                    state.get("url"),
                    state.get("payment", "tra_ngay"),
                    int(state.get("months", 1)),
                    json.dumps(state.get("recent_products", [])[-MAX_RECENT_PRODUCTS:], ensure_ascii=False),
                    json.dumps(state.get("rejected_items", []), ensure_ascii=False),
                    json.dumps(state.get("recent_turns", [])[-MAX_RECENT_TURNS:], ensure_ascii=False),
                    json.dumps(state.get("last_alternatives", []), ensure_ascii=False),
                    json.dumps(state.get("brief") or {}, ensure_ascii=False),
                    _now_iso(),
                ),
            )

    # ---------- a signed-in account's own data (chats, wallet, limits), the same on every device (03/12) ----------

    def get_store(self, user_id: str) -> dict[str, str]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM user_store WHERE user_id = ?", (user_id,)).fetchall()
        return {r["key"]: r["value"] for r in rows}

    def put_store(self, user_id: str, key: str, value: str | None) -> None:
        """Save one value for the account (last write wins); None deletes it."""
        with self._lock, self._connect() as conn:
            if value is None:
                conn.execute("DELETE FROM user_store WHERE user_id = ? AND key = ?", (user_id, key))
            else:
                conn.execute("INSERT INTO user_store (user_id, key, value, updated_at) VALUES (?, ?, ?, ?) "
                             "ON CONFLICT(user_id, key) DO UPDATE SET value = excluded.value, "
                             "updated_at = excluded.updated_at", (user_id, key, value, _now_iso()))

    def clear_session(self, session_id: str) -> None:
        """Delete a stored session's working memory."""
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_id,))

    # One list per browser (user_id) and persona. Until 01/12 the table was keyed by persona only, so everyone on the
    # demo who picked "nhanvien" shared one list; that old `watchlist` table is left in existing DBs and no longer read.
    def list_watchlist(self, persona: str, user_id: str = "") -> list[dict]:
        """Return this user's saved cooling-off / deferred items for the selected persona, newest first."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM watchlist_user WHERE user_id = ? AND persona = ? ORDER BY created_at DESC",
                (user_id, persona),
            ).fetchall()
        return [dict(r) for r in rows]

    def upsert_watchlist(self, item: dict) -> dict:
        """Save or update a cooling-off / wait-for-payday product entry."""
        now = _now_iso()
        entry = {
            "user_id": item.get("user_id") or "",
            "persona": item["persona"],
            "query": item["query"],
            "name": item["name"],
            "price": int(item["price"]),
            "seller": item.get("seller", ""),
            "url": item.get("url"),
            "reason": item.get("reason", ""),
            "cooling_days": int(item.get("cooling_days", 0)),
            "payday": int(item.get("payday", 10)),
            "created_at": now,
        }
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO watchlist_user (
                    user_id, persona, query, name, price, seller, url, reason, cooling_days, payday, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id, persona, query) DO UPDATE SET
                    name = excluded.name,
                    price = excluded.price,
                    seller = excluded.seller,
                    url = excluded.url,
                    reason = excluded.reason,
                    cooling_days = excluded.cooling_days,
                    payday = excluded.payday,
                    created_at = excluded.created_at
                """,
                (
                    entry["user_id"],
                    entry["persona"],
                    entry["query"],
                    entry["name"],
                    entry["price"],
                    entry["seller"],
                    entry["url"],
                    entry["reason"],
                    entry["cooling_days"],
                    entry["payday"],
                    entry["created_at"],
                ),
            )
        return entry

    def remove_watchlist(self, persona: str, query: str, user_id: str = "") -> bool:
        """Remove an item from this user's persona watchlist; return True if a row was deleted."""
        with self._lock, self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM watchlist_user WHERE user_id = ? AND persona = ? AND query = ?",
                (user_id, persona, query),
            )
            return cur.rowcount > 0


def record_product(
    session_state: dict,
    query: str,
    name: str,
    price: int,
    seller: str,
    category: str | None,
    verdict: str,
) -> None:
    """Update bounded list of recently inspected products inside session working memory."""
    recent = [p for p in session_state.get("recent_products", []) if p.get("query") != query]
    recent.append(
        {
            "query": query,
            "name": name,
            "price": int(price),
            "seller": seller,
            "category": category,
            "verdict": verdict,
        }
    )
    session_state["recent_products"] = recent[-MAX_RECENT_PRODUCTS:]


def record_turn(session_state: dict, user_message: str, query: str | None, emitted: list[dict]) -> None:
    """Append a compact Q&A turn summary to session working memory."""
    # private (wallet) notes carry the user's figures: the server keeps no text of them, only that they happened
    summaries = [m.get("structured_summary") or ("@taichinh trả lời riêng về ví" if m.get("private") else m.get("headline") or m.get("text", "")[:90])
                 for m in emitted]
    turns = list(session_state.get("recent_turns", []))
    turns.append(
        {
            "user": user_message[:140],
            "query": query,
            "summary": " | ".join(s for s in summaries if s)[:280],
        }
    )
    session_state["recent_turns"] = turns[-MAX_RECENT_TURNS:]


def add_rejected(session_state: dict, rejected: list[str]) -> list[str]:
    """Merge newly rejected product/brand tokens into session memory without duplicates."""
    existing = list(session_state.get("rejected_items", []))
    seen = set(existing)
    for item in rejected:
        cleaned = item.strip().lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            existing.append(cleaned)
    session_state["rejected_items"] = existing
    return existing
