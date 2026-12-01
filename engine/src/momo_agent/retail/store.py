"""The database of what the bot found on the web (Khuy 01/12: "mỗi lần chạy đều phải lưu lại database. Nếu như đã có
trong database rồi thì nên load lại từ trên đó chứ không nên search thêm").

One SQLite file, RETAIL_DB_PATH (default ~/.momo-engine/retail.db, outside the repo so the server's git tree stays
clean), with three tables:
- searches: each Claude web search (open or on the chains' domains), the URLs it kept, when. A query searched once is
  never paid for again (websearch.py loads it from here first).
- pages: each seller or retailer page read for a product: price, name, stock, rating, warranty, when. Reused for
  PAGE_TTL_S (the 6 hours the Minh bạch page already promised); older ones are read again (free), and when the site
  blocks that read the last saved result is shown with its date (pages.read_page).
- seller_candidates: hosts the open search found that nobody reviewed yet, one row per host and category, counted.
Every call is guarded: a database that cannot be opened is logged and the chat goes on as if it were empty.
"""
from __future__ import annotations

import json
import logging
import os
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

log = logging.getLogger(__name__)

PATH_ENV = "RETAIL_DB_PATH"
PAGE_TTL_S = 6 * 3600
_lock = threading.Lock()
SCHEMA = """
CREATE TABLE IF NOT EXISTS searches (
    key TEXT PRIMARY KEY, query TEXT NOT NULL, kind TEXT NOT NULL, urls TEXT NOT NULL,
    results INTEGER, searches INTEGER, searched_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pages (
    url TEXT NOT NULL, query TEXT NOT NULL, rule TEXT NOT NULL, result TEXT NOT NULL, read_at TEXT NOT NULL,
    PRIMARY KEY (url, query, rule));
CREATE TABLE IF NOT EXISTS seller_candidates (
    host TEXT NOT NULL, category TEXT NOT NULL, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
    seen INTEGER NOT NULL, last_query TEXT, PRIMARY KEY (host, category));
"""


def path() -> Path:
    return Path(os.environ.get(PATH_ENV) or Path.home() / ".momo-engine" / "retail.db")


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _run(sql: str, args: tuple = ()) -> list[tuple]:
    """Run one statement in a short-lived connection; [] when the database cannot be used. Never raises."""
    try:
        target = path()
        with _lock:
            target.parent.mkdir(parents=True, exist_ok=True)
            con = sqlite3.connect(target, timeout=10)
            try:
                con.executescript(SCHEMA)
                rows = con.execute(sql, args).fetchall()
                con.commit()
                return rows
            finally:
                con.close()
    except (OSError, sqlite3.Error) as e:
        log.warning("retail store unavailable (%s): %s", path(), type(e).__name__)
        return []


def get_search(key: str) -> Optional[dict]:
    """The saved search for `key`: {"urls", "results", "searches", "searched_at"}, or None."""
    rows = _run("SELECT urls, results, searches, searched_at FROM searches WHERE key = ?", (key,))
    if not rows:
        return None
    urls, results, searches, at = rows[0]
    return {"urls": json.loads(urls), "results": results, "searches": searches, "searched_at": at}


def put_search(key: str, query: str, kind: str, urls: list[str], results: int, searches: int) -> None:
    _run("INSERT OR REPLACE INTO searches (key, query, kind, urls, results, searches, searched_at) "
         "VALUES (?, ?, ?, ?, ?, ?, ?)", (key, query, kind, json.dumps(urls, ensure_ascii=False), results, searches,
                                          now()))


def get_page(url: str, query: str, rule: str) -> Optional[dict]:
    """The last saved read of `url` for `query` under the same-product `rule`: {"result", "read_at"}, or None."""
    rows = _run("SELECT result, read_at FROM pages WHERE url = ? AND query = ? AND rule = ?", (url, query, rule))
    if not rows:
        return None
    return {"result": json.loads(rows[0][0]), "read_at": rows[0][1]}


def put_page(url: str, query: str, rule: str, result: dict[str, Any], read_at: Optional[str] = None) -> None:
    _run("INSERT OR REPLACE INTO pages (url, query, rule, result, read_at) VALUES (?, ?, ?, ?, ?)",
         (url, query, rule, json.dumps(result, ensure_ascii=False, default=str), read_at or now()))


def age_s(at: str) -> float:
    try:
        return (datetime.now() - datetime.fromisoformat(at)).total_seconds()
    except (TypeError, ValueError):
        return float("inf")


def record_candidate(host: str, category: str, query: str) -> None:
    t = now()
    _run("INSERT INTO seller_candidates (host, category, first_seen, last_seen, seen, last_query) "
         "VALUES (?, ?, ?, ?, 1, ?) ON CONFLICT(host, category) DO UPDATE SET "
         "last_seen = excluded.last_seen, seen = seen + 1, last_query = excluded.last_query",
         (host, category, t, t, query))


def candidates() -> list[dict]:
    """The queue for the next offline seller review, most seen first."""
    rows = _run("SELECT host, category, first_seen, last_seen, seen, last_query FROM seller_candidates "
                "ORDER BY seen DESC, host")
    keys = ("host", "category", "first_seen", "last_seen", "seen", "last_query")
    return [dict(zip(keys, r)) for r in rows]
