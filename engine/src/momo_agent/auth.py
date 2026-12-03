"""Who is calling: a Google account signed in through Supabase Auth, or a guest browser (03/12).

A signed-in web sends `Authorization: Bearer <Supabase access token>`. The engine asks Supabase who that token
belongs to (GET /auth/v1/user), so it holds no signing secret and works whatever key type the project signs with;
answers are cached for TTL_S seconds. The account's id becomes the user id ("u_<uuid>"), whatever the body claims.
Without a token the caller is a guest and keeps the browser id the web sends, as before, but may not claim a "u_" id.

Env: SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY, or the web's NEXT_PUBLIC_ names for the same values.
"""
from __future__ import annotations

import os
import time

import httpx
from fastapi import HTTPException, Request

TTL_S = 300
MAX_CACHED = 2000
_CACHE: dict[str, tuple[str, float]] = {}  # token -> (user id, expires at)


def _config() -> tuple[str | None, str | None]:
    url = os.environ.get("SUPABASE_URL") or os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY") or os.environ.get("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY")
    return (url.rstrip("/") if url else None), key


def account_id(token: str) -> str:
    """The "u_<uuid>" id of the account behind a Supabase access token; 401 when Supabase does not accept it."""
    now = time.monotonic()
    if (hit := _CACHE.get(token)) and hit[1] > now:
        return hit[0]
    url, key = _config()
    if not url or not key:
        raise HTTPException(503, "Đăng nhập chưa được cấu hình trên engine (SUPABASE_URL).")
    try:
        r = httpx.get(f"{url}/auth/v1/user", headers={"apikey": key, "Authorization": f"Bearer {token}"}, timeout=5)
    except httpx.HTTPError:
        raise HTTPException(503, "Không kiểm tra được đăng nhập lúc này, bạn thử lại sau ít phút.")
    if r.status_code != 200 or not r.json().get("id"):
        raise HTTPException(401, "Phiên đăng nhập đã hết hạn, bạn đăng nhập lại nhé.")
    uid = f"u_{r.json()['id']}"
    if len(_CACHE) >= MAX_CACHED:  # ponytail: drop everything at the cap; an LRU if many people sign in at once
        _CACHE.clear()
    _CACHE[token] = (uid, now + TTL_S)
    return uid


def user_id(request: Request, claimed: str = "") -> str:
    """The verified account id when a token is sent, else the guest's browser id (never an account's)."""
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer ") and auth[7:].strip():
        return account_id(auth[7:].strip())
    if claimed.startswith("u_"):
        raise HTTPException(401, "Bạn cần đăng nhập để xem dữ liệu của tài khoản này.")
    return claimed
