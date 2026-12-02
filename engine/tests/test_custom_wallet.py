import pytest
from momo_agent import finance, memory

W = {"name": "Ví của tôi", "income": 20_000_000, "payday": 5, "balance": 9_000_000,
     "bills": [{"name": "Nhà", "amount": 4_000_000, "due_day": 1}], "bnpl_due": 0,
     "goal": {"name": "Du lịch", "target": 30_000_000, "saved": 2_000_000, "monthly": 2_000_000}}

@pytest.fixture(autouse=True)
def isolated_memory(tmp_path, monkeypatch):
    from momo_agent import api
    api.SESSIONS.clear()
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "wallet.db"))
    yield
    api.SESSIONS.clear()


def test_profile_from_wallet_maps_fields():
    p = finance.profile_from_wallet(W)
    assert (p.name, p.income, p.payday, p.balance, p.bnpl_due) == ("Ví của tôi", 20_000_000, 5, 9_000_000, 0)
    assert p.bills == [("Nhà", 4_000_000, 1)] and p.goal["monthly"] == 2_000_000
    assert p.wants_spent == 0 and p.wants_share == 0.10 and p.default_strategy == "80_20"

def test_profile_from_wallet_scales_envelopes_from_nearest_persona():
    p = finance.profile_from_wallet(W)  # nearest income: giadinh (24tr)
    ref = finance.PERSONAS["giadinh"]
    assert set(p.envelopes) == set(ref.envelopes)
    assert p.envelopes["tech"] == {"limit": int(round(ref.envelopes["tech"]["limit"] * 20_000_000 / ref.income, -3)), "spent": 0}
    assert isinstance(p.envelopes["tech"]["limit"], int)

def test_profile_from_wallet_copies_goal():
    p = finance.profile_from_wallet(W)
    assert p.goal == W["goal"] and p.goal is not W["goal"]

def test_profile_from_wallet_keeps_given_envelopes_and_strategy():
    env = {"tech": {"limit": 1_000_000, "spent": 100_000}}
    p = finance.profile_from_wallet({**W, "envelopes": env, "default_strategy": "envelopes", "wants_spent": 500_000})
    assert p.envelopes == env and p.default_strategy == "envelopes" and p.wants_spent == 500_000


from fastapi.testclient import TestClient  # noqa: E402
from momo_agent import api  # noqa: E402


def _fin(c, persona, wallet=None, msg="tai nghe sony wh-1000xm5"):
    body = {"session_id": f"w-{persona}-{bool(wallet)}", "message": msg, "persona": persona, **({"wallet": wallet} if wallet else {})}
    return next(m for m in c.post("/api/chat", json=body).json()["messages"] if m["agent"] == "finance")


def test_chat_uses_custom_wallet(monkeypatch):
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    c = TestClient(api.app)
    safe_ok = lambda m: next(x for x in m["finance"]["checks"] if x["key"] == "safe_to_spend")["ok"]  # noqa: E731
    rich = _fin(c, "custom", {**W, "balance": 50_000_000})
    assert rich["finance"]["persona"] == "Ví của tôi" and safe_ok(rich)  # the user's balance, not the mock one
    assert not safe_ok(_fin(c, "nhanvien"))  # same product fails on the mock persona
    assert _fin(c, "custom")["finance"]["persona"] == finance.PERSONAS["nhanvien"].name  # no wallet: fallback


def test_payday_31_works(monkeypatch):
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    assert _fin(TestClient(api.app), "custom", {**W, "payday": 31})["finance"]["verdict"]


def test_invalid_wallet_is_422_not_500():
    c = TestClient(api.app)
    bad = [{**W, "income": 0}, {**W, "payday": 40}, {**W, "balance": -1},
           {**W, "goal": {**W["goal"], "monthly": 0}}, {**W, "bills": W["bills"] * 7}, {**W, "name": "x" * 41}]
    for w in bad:
        assert c.post("/api/wallet/preview", json=w).status_code == 422, w
        assert c.post("/api/chat", json={"session_id": "bad", "message": "hi", "persona": "custom", "wallet": w}).status_code == 422


def test_preview_has_the_personas_shape():
    c = TestClient(api.app)
    prev = c.post("/api/wallet/preview", json=W).json()
    assert set(prev) == set(c.get("/api/personas").json()["nhanvien"]) and prev["balance"] == 9_000_000
    assert prev["safe_to_spend"] == finance.check(1, finance.profile_from_wallet(W), strategy="80_20").safe_to_spend


def test_about_says_wallet_is_not_stored():
    from momo_agent import about
    assert any("Ví của tôi" in s and "không lưu" in s for s in about.about()["privacy"]["stored"])


def test_watchlist_uses_the_wallets_payday():
    c = TestClient(api.app)
    items = c.post("/api/watchlist", json={"persona": "custom", "query": "tai nghe", "name": "Tai nghe", "price": 1_000_000, "payday": 25}).json()["items"]
    assert items[0]["payday"] == 25


def test_wallet_figures_never_reach_the_server_store(monkeypatch, tmp_path):
    import json
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    w = {**W, "balance": 9_123_000, "income": 23_456_000}
    safe = finance.check(1, finance.profile_from_wallet(w), strategy="80_20").safe_to_spend
    c = TestClient(api.app)
    for msg in ["tiêu được bao nhiêu", "tai nghe sony wh-1000xm5"]:
        assert c.post("/api/chat", json={"session_id": "leak", "message": msg, "persona": "custom", "wallet": w}).status_code == 200
    blob = (tmp_path / "wallet.db").read_bytes() + json.dumps(api.SESSIONS, default=str, ensure_ascii=False).encode()
    for n in (9_123_000, 23_456_000, safe):
        for form in (str(n), f"{n:,}".replace(",", ".")):
            assert form.encode() not in blob, form


def test_limits_set_with_the_sliders_change_the_envelope_check(monkeypatch):
    """02/12: the user sets a group's limit in the wallet modal; the engine checks against it, the persona is untouched."""
    from fastapi.testclient import TestClient
    from momo_agent import api, finance
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    sv = finance.PERSONAS["sinhvien"]
    key = next(iter(sv.envelopes))
    p = finance.with_limits(sv, {key: 123_000, "khong_co": 5})
    assert p.envelopes[key]["limit"] == 123_000 and "khong_co" not in p.envelopes
    assert p.envelopes[key]["spent"] == sv.envelopes[key]["spent"] and sv.envelopes[key]["limit"] != 123_000
    c = TestClient(api.app)
    bad = c.post("/api/chat", json={"session_id": "lim", "message": "hi", "persona": "sinhvien", "limits": {key: -1}})
    assert bad.status_code == 422
    ok = c.post("/api/chat", json={"session_id": "lim", "message": "hi", "persona": "sinhvien", "limits": {key: 1}})
    assert ok.status_code == 200
