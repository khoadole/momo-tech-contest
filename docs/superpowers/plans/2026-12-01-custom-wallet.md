# Ví của tôi (custom wallet) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a user type their own wallet numbers in a modal so @taichinh checks purchases against *their* money, not a mock persona.

**Architecture:** The browser keeps the wallet in `localStorage` and sends it with every chat request when the persona is `custom`. The API validates it (`WalletIn`) and builds a throw-away `finance.Profile` for that turn; nothing is stored server-side. A preview endpoint returns the same shape as `/api/personas` so the web can show "tiền rảnh" without copying finance math.

**Tech Stack:** Python 3.12, FastAPI + pydantic v2, pytest (engine); Next.js 16 / React 19 client component `web/src/app/page.tsx`; Playwright e2e script.

**Spec:** `docs/superpowers/specs/2026-12-01-custom-wallet-design.md`

## Global Constraints
- The server never stores wallet numbers (not in SQLite, not in session state).
- Limits: money 0..10_000_000_000 (income and goal `monthly` at least 1), payday 1..31, names ≤ 40 chars, at most 6 bills.
- The 3 mock personas (`sinhvien`, `nhanvien`, `giadinh`) behave exactly as before.
- Persona key for the custom wallet: `"custom"`. localStorage key: `"momo_agent_wallet_v1"`.
- User-facing copy is Vietnamese; no jargon ("80/20", "phong bì").
- No git commits (user preference): skip every commit step.
- Run engine tests with `cd engine && env -u ANTHROPIC_API_KEY uv run pytest -q`; web with `cd web && npx tsc --noEmit && npx eslint src`.

## Review Focus
1. Goal `monthly` = 0 or income = 0: finance divides by both (goal delay, work days) → must be rejected with 422, never a 500 (Task 2 test).
2. Payday 29–31: must work (finance clamps to 28) → chat with payday 31 returns a finance message (Task 2 test).
3. A thread saved with persona `custom` after the browser lost the wallet: request has no `wallet` → engine falls back to `nhanvien` (Task 2 test); web switches the selector back to `nhanvien` on load (Task 3).
4. Web deployed before the engine restarts: `/api/wallet/preview` 404 → the form shows an error and keeps the user's input; it must not save a wallet the engine would ignore (Task 3).
5. Chat request with `persona: "custom"` and an invalid wallet: 422 must not leave the UI stuck busy; existing error path shows "Mình chưa kết nối được" (Task 3 manual check in Task 4 e2e).

---

### Task 1: `finance.profile_from_wallet`

**Files:**
- Modify: `engine/src/momo_agent/finance.py` (new function after `PERSONAS`)
- Test: `engine/tests/test_custom_wallet.py` (create)

**Interfaces:**
- Produces: `profile_from_wallet(w: dict) -> Profile`. `w` keys: `name: str`, `income: int`, `payday: int`, `balance: int`,
  `bills: list[{"name": str, "amount": int, "due_day": int}]`, `bnpl_due: int`,
  `goal: {"name": str, "target": int, "saved": int, "monthly": int}`, optional `wants_spent: int` (default 0),
  optional `envelopes: {env: {"limit": int, "spent": int}}`, optional `default_strategy: str` (default `"80_20"`).

- [ ] **Step 1: Write the failing tests**

```python
from momo_agent import finance

W = {"name": "Ví của tôi", "income": 20_000_000, "payday": 5, "balance": 9_000_000,
     "bills": [{"name": "Nhà", "amount": 4_000_000, "due_day": 1}], "bnpl_due": 0,
     "goal": {"name": "Du lịch", "target": 30_000_000, "saved": 2_000_000, "monthly": 2_000_000}}

def test_profile_from_wallet_maps_fields():
    p = finance.profile_from_wallet(W)
    assert (p.name, p.income, p.payday, p.balance, p.bnpl_due) == ("Ví của tôi", 20_000_000, 5, 9_000_000, 0)
    assert p.bills == [("Nhà", 4_000_000, 1)] and p.goal["monthly"] == 2_000_000
    assert p.wants_spent == 0 and p.wants_share == 0.10 and p.default_strategy == "80_20"

def test_profile_from_wallet_scales_envelopes_from_nearest_persona():
    p = finance.profile_from_wallet(W)  # nearest income: giadinh (24tr)
    ref = finance.PERSONAS["giadinh"]
    assert set(p.envelopes) == set(ref.envelopes)
    assert p.envelopes["tech"] == {"limit": round(ref.envelopes["tech"]["limit"] * 20_000_000 / ref.income, -3), "spent": 0}

def test_profile_from_wallet_keeps_given_envelopes_and_strategy():
    env = {"tech": {"limit": 1_000_000, "spent": 100_000}}
    p = finance.profile_from_wallet({**W, "envelopes": env, "default_strategy": "envelopes", "wants_spent": 500_000})
    assert p.envelopes == env and p.default_strategy == "envelopes" and p.wants_spent == 500_000
```

- [ ] **Step 2: Run** `cd engine && uv run pytest -q tests/test_custom_wallet.py` → FAIL (`profile_from_wallet` missing).
- [ ] **Step 3: Implement `profile_from_wallet(w: dict) -> Profile`** in `finance.py`. Nearest persona = smallest `abs(p.income - w["income"])`; default envelope limit = `round(ref_limit * income / ref.income, -3)`, spent 0; `note="Số liệu bạn tự nhập"`.
- [ ] **Step 4: Run** the same command → PASS.

### Task 2: API: `WalletIn`, chat with `persona: "custom"`, `POST /api/wallet/preview`, Minh bạch

**Files:**
- Modify: `engine/src/momo_agent/api.py` (models near `ChatIn`; `personas()`; `_iter_chat_messages` persona lookup; new endpoint)
- Modify: `engine/src/momo_agent/about.py` (`_privacy`)
- Test: `engine/tests/test_custom_wallet.py`, `engine/tests/test_about.py` (only if an existing assertion breaks)

**Interfaces:**
- Consumes: `finance.profile_from_wallet(w: dict) -> Profile` (Task 1).
- Produces:
  - `WalletIn` (pydantic): fields as Task 1's dict; `income: int = Field(ge=1, le=10**10)`, other money `ge=0, le=10**10`,
    `payday`/`due_day: int = Field(ge=1, le=31)`, names `max_length=40`, `bills` `max_length=6`, `goal.monthly ge=1`,
    `default_strategy: Literal["80_20", "50_30_20", "envelopes"] = "80_20"`, `envelopes: dict[str, EnvelopeIn] | None`.
  - `ChatIn.wallet: WalletIn | None = None`; persona `"custom"` + wallet → `profile_from_wallet(body.wallet.model_dump())`, else `PERSONAS.get(..., PERSONAS["nhanvien"])`.
  - `_persona_view(p: Profile) -> dict` with keys `name, income, payday, balance, safe_to_spend, goal, default_strategy, envelopes, note, bills, bnpl_due, wants_spent`; `bills` as `[{"name", "amount", "due_day"}]`. `GET /api/personas` returns `{key: _persona_view(p)}`.
  - `POST /api/wallet/preview` body `WalletIn` → `_persona_view(profile_from_wallet(...))`.

- [ ] **Step 1: Write the failing tests** (append to `test_custom_wallet.py`)

```python
from fastapi.testclient import TestClient
from momo_agent import api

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
    assert "wallet" not in api.MEMORY.load_session("w-custom-True")  # never stored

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
```

- [ ] **Step 2: Run** `cd engine && env -u ANTHROPIC_API_KEY uv run pytest -q tests/test_custom_wallet.py` → the 5 new tests FAIL.
- [ ] **Step 3: Implement** the Interfaces above in `api.py`. In `about._privacy`: Anthropic `what` says "...các số của hồ sơ mẫu hoặc của Ví của tôi bạn nhập"; replace the watchlist line with "Danh sách chờ nguội lưu trên máy chủ theo trình duyệt (mã ngẫu nhiên) và hồ sơ, tới khi bạn xoá."; add "Số liệu Ví của tôi chỉ nằm trong trình duyệt của bạn; được gửi kèm từng câu hỏi để tính, máy chủ không lưu."
- [ ] **Step 4: Run** the full engine suite → all PASS (existing personas tests unchanged).

### Task 3: Web: "Ví của tôi" modal, storage, request wiring

**Files:**
- Modify: `web/src/app/page.tsx`

**Interfaces:**
- Consumes: `POST /api/wallet/preview` (body = `WalletForm`, 200 → persona view, 422 → invalid); `ChatIn.wallet`; `/api/personas` now has `bills`, `bnpl_due`, `wants_spent`.
- Produces (used by Task 4's selectors, keep these exact labels):
  - `type WalletForm = { name: string; income: number; payday: number; balance: number; bills: { name: string; amount: number; due_day: number }[]; bnpl_due: number; goal: { name: string; target: number; saved: number; monthly: number }; wants_spent: number; envelopes?: Record<string, EnvelopeItem>; default_strategy: StrategyId }`
  - Wallet modal button with accessible name starting "Ví của tôi" (text "Tự nhập" before a wallet exists, "Sửa" after).
  - `CustomWalletModal` (uses existing `Modal`), title "Ví của tôi", template select labelled "Bắt đầu từ mẫu", inputs labelled exactly "Thu nhập mỗi tháng", "Ngày nhận lương", "Số dư hiện có", "Trả sau đến hạn trước kỳ lương", "Mục tiêu tiết kiệm", "Cần bao nhiêu", "Đã có", "Góp mỗi tháng"; bill rows; collapsible "Nâng cao" with "Đã chi cho sở thích tháng này" and one limit input per envelope labelled "Hạn mức <ENVELOPE_LABELS[key]>" (prefilled from the template's envelopes; omitted from the payload when untouched so the engine scales them); buttons "Huỷ", "Lưu".

- [ ] **Step 1: Implement**
  - `Persona` type gains optional `bills`, `bnpl_due`, `wants_spent`.
  - On load: read `momo_agent_wallet_v1` (try/catch); if present, `POST /api/wallet/preview` and put the result in `personas["custom"]` after `/api/personas` arrives. If the saved persona is `custom` but no wallet is stored, select `nhanvien`.
  - `send()`: when `persona === "custom"` add `wallet` (the stored `WalletForm`) to the payload.
  - Wallet modal: extra card "Ví của tôi · Tự nhập|Sửa" → closes the wallet modal, opens `CustomWalletModal` prefilled from the stored wallet, else from the persona chosen in "Bắt đầu từ mẫu" (default current persona).
  - Money inputs accept digits only and show `vnd(value)` under the field; inline errors for the limits in Global Constraints; "Lưu" disabled while any error.
  - "Lưu": `POST /api/wallet/preview`; on 200 save to localStorage, set `personas.custom`, `selectPersona("custom")`, close; on 422 show "Số liệu chưa hợp lệ, bạn kiểm lại các ô đỏ."; on network error or 404 show "Máy chủ chưa hỗ trợ Ví của tôi, thử lại sau." and keep the form open with the input intact.
- [ ] **Step 2: Verify** `cd web && npx tsc --noEmit && npx eslint src` → no output. Engine label test `tests/test_labels.py` still PASS.

### Task 4: E2E check and README

**Files:**
- Modify: `web/e2e/ui_checks.py` (new `custom_wallet(b)`, called in the main block)
- Modify: `README.md` (one line in the notes about the custom wallet; Minh bạch already covers privacy)

**Interfaces:**
- Consumes: Task 3's labels.

- [ ] **Step 1: Add `custom_wallet(b)`**: new desktop context; open the wallet ("Đổi hồ sơ"), click "Ví của tôi", choose "Nhân viên mới đi làm (TP.HCM)" in "Bắt đầu từ mẫu", set "Số dư hiện có" to `20000000`, click "Lưu"; assert the rail shows `20.000.000đ`; reload, assert it still does; chat "tai nghe sony wh-1000xm5"; assert `main` text contains "Số dư 20.000.000đ"; assert `localStorage.getItem('momo_agent_wallet_v1')` is set; print "custom wallet ok". Also send a chat after setting localStorage to an invalid wallet (income 0) via `page.evaluate` and assert the input is enabled again afterwards (Review Focus 5).
- [ ] **Step 2: Run** on isolated servers (engine with `ANTHROPIC_API_KEY=invalid`, own `MOMO_MEMORY_DB`, port 8211; `next dev` copy on 3211) `ui_checks.py` and `flow.py` → every line ends "ok".
- [ ] **Step 3: README** — under the notes list add: "Ví của tôi: người dùng tự nhập số liệu ví trong modal; số liệu chỉ nằm trong trình duyệt, gửi kèm từng câu hỏi, máy chủ không lưu (`POST /api/wallet/preview`)."
