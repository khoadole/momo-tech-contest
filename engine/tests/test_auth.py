"""Google sign-in through Supabase (auth.py): a verified account's id wins over what the body claims; guests keep
their browser id but cannot claim an account's. Supabase is stubbed: no network."""
import httpx
import pytest
from fastapi.testclient import TestClient

from momo_agent import api, auth, llm
from momo_agent.api import app


class _Resp:
    def __init__(self, code, body):
        self.status_code, self._body = code, body

    def json(self):
        return self._body


@pytest.fixture
def supabase(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "pk")
    monkeypatch.setattr(llm, "_call", lambda *a, **k: None)
    auth._CACHE.clear()
    calls = []

    def get(url, headers, timeout):
        calls.append(headers["Authorization"])
        return _Resp(200, {"id": "11111111-2222"}) if headers["Authorization"] == "Bearer good" else _Resp(401, {})

    monkeypatch.setattr(auth.httpx, "get", get)
    return calls


def test_a_signed_in_watchlist_belongs_to_the_account(supabase):
    c = TestClient(app)
    item = {"persona": "nhanvien", "user_id": "browser1", "query": "airpods pro 2", "name": "AirPods Pro 2", "price": 1}
    c.post("/api/watchlist", json=item, headers={"Authorization": "Bearer good"})
    mine = c.get("/api/watchlist?persona=nhanvien&user_id=someone_else", headers={"Authorization": "Bearer good"})
    assert [i["query"] for i in mine.json()["items"]] == ["airpods pro 2"]          # the account's, whatever is claimed
    assert c.get("/api/watchlist?persona=nhanvien&user_id=browser1").json()["items"] == []  # not the guest's list
    assert len(supabase) == 1                                                       # verified once, then cached


def test_bad_token_and_claimed_account_are_refused(supabase):
    c = TestClient(app)
    assert c.get("/api/watchlist?user_id=x", headers={"Authorization": "Bearer bad"}).status_code == 401
    assert c.get("/api/watchlist?user_id=u_11111111-2222").status_code == 401       # a guest posing as an account
    r = c.post("/api/chat", json={"session_id": "s1", "message": "hello", "user_id": "u_11111111-2222"})
    assert r.status_code == 401
    assert c.post("/api/chat", json={"session_id": "s2", "message": "hello"}).status_code == 200  # guests still chat


def test_supabase_down_is_a_503_not_a_crash(supabase, monkeypatch):
    def down(*a, **k):
        raise httpx.ConnectError("down")
    monkeypatch.setattr(auth.httpx, "get", down)
    assert TestClient(app).get("/api/watchlist", headers={"Authorization": "Bearer other"}).status_code == 503


def test_an_account_store_follows_the_account_and_refuses_guests(supabase):
    c = TestClient(app)
    good = {"Authorization": "Bearer good"}
    assert c.get("/api/store").status_code == 401                                   # guests keep data in the browser
    assert c.put("/api/store/momo_agent_threads_v1", json={"value": "[1]"}).status_code == 401
    assert c.put("/api/store/momo_agent_threads_v1", json={"value": '[{"id":"t1"}]'}, headers=good).status_code == 200
    assert c.get("/api/store", headers=good).json()["items"] == {"momo_agent_threads_v1": '[{"id":"t1"}]'}
    assert c.put("/api/store/anything_else", json={"value": "x"}, headers=good).status_code == 422  # known keys only
    assert c.put("/api/store/momo_agent_wallet_v1", json={"value": "x" * 2_000_001}, headers=good).status_code == 422
    c.put("/api/store/momo_agent_threads_v1", json={"value": None}, headers=good)
    assert c.get("/api/store", headers=good).json()["items"] == {}
