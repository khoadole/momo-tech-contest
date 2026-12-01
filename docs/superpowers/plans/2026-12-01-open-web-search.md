# Open Web Search Filtered by Reviewed Sellers - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** For a product outside the 150-item dataset, search the open web with a cheap Claude model, keep only result pages of sellers reviewed as trusted for the product's category, and read price, warranty and rating on those pages.

**Architecture:** `retail/sellers.py` turns the offline review files (`dataset/seller_review/<category>.json`) into `Site` objects. `retail/websearch.py` gains an open search (no `allowed_domains`, top 10 URLs) pinned to `WEB_SEARCH_MODEL`. `retail/catalog.rows_for` gets a category-aware path: open search, keep URLs owned by a reviewed seller of that category, queue unknown hosts for the next review, read kept pages with the existing `pages.read_page`. The intent call gains a `category` field so off-list products have one.

**Tech Stack:** Python 3.12, anthropic SDK, httpx, pytest (run with `uv run --with tzdata pytest` from `engine/` on Windows).

**Spec:** `docs/superpowers/specs/2026-12-01-open-web-search-design.md`

## Global Constraints

- Search model: env `WEB_SEARCH_MODEL`, default `"claude-haiku-5-5"`, never `CLAUDE_MODEL` (Khuy 01/12: "phần search này dùng model rẻ thôi").
- Tool type stays `"web_search_20250305"` (Haiku 5.5 does not take `web_search_20260209`). Open search: no `allowed_domains`, `max_uses` 1, keep the first `TOP_K = 10` result URLs in order.
- Claude's text is never used; a price comes only from `pages.read_page` on the page itself.
- Categories: `CATEGORIES = ("phone", "audio", "computer", "accessory", "gaming", "home", "beauty", "health", "fashion", "grocery")`, plus `"other"` in the intent. `NON_TECH = ("beauty", "health", "grocery", "fashion")`.
- Only reviewed sellers with verdict `"use_for_price"` are used; `"do_not_use"` can never be fetched.
- Never kept and never queued: hosts of `shopee.vn`, `lazada.vn`, `tiki.vn`, `sendo.vn`, `websosanh.vn`, and anything `fetch.is_hard_blocked` refuses.
- Candidate queue: env `SELLER_CANDIDATES_PATH`, default `~/.momo-engine/seller_candidates.jsonl`, outside the repo.
- An off-list product's `data["category"]` stays `None` (else "Tìm mẫu rẻ hơn" lists dataset items of that whole category, the 01/12 lipstick-for-makeup-remover bug).
- No em dashes in new user-facing text. Commit messages carry no agent co-author line.

## Review Focus

1. A combo listing ("Combo Nước tẩy trang bí đao cocoon 500ml + Son dưỡng môi") must not count as the product (Task 4 test).
2. Same brand, other product line or size ("Hoa Hồng" vs "bí đao", 140ml vs 500ml) must not count as the product, while the right page must still count when the user typed description words the title lacks ("tẩy sạch makeup") (Task 4 test).
3. After the off-list flow with a category, `ctx.session["data"].get("category")` is still `None` (Task 5 test).
4. Search returns only marketplace or unknown hosts: zero rows, status says so, unknown non-marketplace hosts are queued, nothing raises (Task 3 test).
5. Missing review folder, a malformed file, or a `do_not_use` seller: loader skips it and the chat goes on (Task 1 test).

---

### Task 1: Seller registry from the review files

**Files:**
- Create: `engine/src/momo_agent/retail/sellers.py`
- Modify: `engine/src/momo_agent/retail/pages.py` (`_fetcher()`, line ~65)
- Test: `engine/tests/test_retail_sellers.py`

**Interfaces:**
- Consumes: `config._site_from(d: dict) -> Site`, `config.load_config()`, `config.RetailerConfig`, `config.config_from_sites(sites)`.
- Produces:
  - `CATEGORIES: tuple[str, ...]`, `NON_TECH: tuple[str, ...]` (values in Global Constraints)
  - `REVIEW_DIR: Path` = `Path(os.environ.get("MOMO_DATASET", <same default as catalog.CATALOG_DIR's parent>)) / "seller_review"`
  - `sellers_by_category(path: Path | None = None) -> dict[str, list[Site]]` (cached; only `use_for_price`; an entry with `retailers_json_id` resolves to that `retailers.json` site)
  - `site_for(url: str, category: str) -> Site | None`
  - `fetch_config() -> RetailerConfig`: `retailers.json` sites plus every reviewed `use_for_price` seller, deduplicated by id; reviewed sellers are switched on (`enabled_default=True`).

- [ ] **Step 1: Write the failing tests** (fixtures written to `tmp_path`, `MOMO_DATASET` pointed at it)

```python
def test_only_use_for_price_sellers_are_loaded(tmp_path, monkeypatch):
    # beauty.json: hasaki use_for_price, fakeshop do_not_use, thin insufficient_data
    got = sellers.sellers_by_category(tmp_path / "seller_review")
    assert [s.id for s in got["beauty"]] == ["hasaki"]

def test_site_for_matches_www_and_category_only(tmp_path, monkeypatch):
    assert sellers.site_for("https://www.hasaki.vn/san-pham/x.html", "beauty").id == "hasaki"
    assert sellers.site_for("https://hasaki.vn/san-pham/x.html", "phone") is None
    assert sellers.site_for("https://shopee.vn/x", "beauty") is None

def test_retailers_json_id_reuses_the_existing_site(tmp_path, monkeypatch):
    # phone.json: {"id": "fptshop", "retailers_json_id": "fptshop", "verdict": "use_for_price", ...}
    assert sellers.site_for("https://fptshop.com.vn/dien-thoai/x", "phone").id == "fptshop"

def test_missing_dir_and_malformed_file_are_skipped(tmp_path, monkeypatch):
    # fashion.json contains "{not json"
    assert sellers.sellers_by_category(tmp_path / "nope") == {}
    assert "fashion" not in sellers.sellers_by_category(tmp_path / "seller_review")

def test_fetch_config_switches_reviewed_sellers_on_and_never_do_not_use(tmp_path, monkeypatch):
    cfg = sellers.fetch_config()
    assert "hasaki" in cfg.enabled_ids() and "fakeshop" not in cfg.sites

def test_the_real_review_files_load(monkeypatch):
    # the subagent's files in dataset/seller_review/; skipped only while the folder does not exist yet
    real = sellers.REVIEW_DIR
    if not real.exists():
        pytest.skip("no review files yet")
    files = sorted(p.stem for p in real.glob("*.json"))
    got = sellers.sellers_by_category(real)
    assert files and all(cat in sellers.CATEGORIES for cat in files)
    assert sum(len(v) for v in got.values()) > 0      # a schema drift that skips everything must fail here
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run --with tzdata pytest tests/test_retail_sellers.py -q`
Expected: FAIL, `ModuleNotFoundError: momo_agent.retail.sellers`

- [ ] **Step 3: Implement `sellers.py`**, reusing `config._site_from` for each reviewed seller (its fields `id, name, hosts, legal_entity, robots, terms, verdict, tier` already match); log and skip a file or entry that fails to parse. Then make `pages._fetcher()` build `PoliteFetcher(sellers.fetch_config())`.

- [ ] **Step 4: Run the new tests and the whole suite**

Run: `uv run --with tzdata pytest -q`
Expected: 0 failed

- [ ] **Step 5: Commit**

```bash
git add engine/src/momo_agent/retail/sellers.py engine/src/momo_agent/retail/pages.py engine/tests/test_retail_sellers.py
git commit -m "feat(engine): trusted sellers per category from the offline review files"
```

---

### Task 2: Cheap pinned model and open search in `websearch.py`

**Files:**
- Modify: `engine/src/momo_agent/retail/websearch.py`
- Modify: `engine/.env.example`, `README.md` (one line each for `WEB_SEARCH_MODEL`)
- Test: `engine/tests/test_retail_websearch.py`

**Interfaces:**
- Produces:
  - `MODEL_ENV = "WEB_SEARCH_MODEL"`, `DEFAULT_MODEL = "claude-haiku-5-5"`, `model() -> str`
  - `TOP_K = 10`, `OPEN_MAX_USES = 1`
  - `_call(query: str, domains: list[str] | None) -> Any`: `domains=None` sends no `allowed_domains` and `max_uses=OPEN_MAX_USES`; model is `model()`. Two positional args stay, so existing stubs `lambda q, d: ...` keep working.
  - `search_open(query: str) -> tuple[list[str], dict]`: up to `TOP_K` result URLs in result order, `strip_query` applied, de-duplicated; status `{"status": "ok"|"cached"|"rate_limited"|"error"|"disabled", "results": n, "searches": n, "seconds": s}`. Shares the cache (key prefix `"open|"`) and the hourly cap with `search`.

- [ ] **Step 1: Write the failing tests**

```python
def test_search_model_is_haiku_even_when_chat_runs_on_opus(monkeypatch):
    monkeypatch.setenv("CLAUDE_MODEL", "claude-opus-5-5"); monkeypatch.delenv("WEB_SEARCH_MODEL", raising=False)
    sent = _capture_create(monkeypatch)          # fake llm._get_client() recording messages.create kwargs
    websearch._call("x", None)
    assert sent[0]["model"] == "claude-haiku-5-5"

def test_open_call_has_no_allowed_domains_and_one_search(monkeypatch):
    sent = _capture_create(monkeypatch)
    websearch._call("x", None)
    tool = sent[0]["tools"][0]
    assert tool["type"] == "web_search_20250305" and tool["max_uses"] == 1 and "allowed_domains" not in tool

def test_search_open_keeps_top_10_in_order_without_duplicates(monkeypatch):
    _on(monkeypatch)
    urls = [f"https://s{i}.vn/p?utm=1" for i in range(12)] + ["https://s0.vn/p"]
    monkeypatch.setattr(websearch, "_call", lambda q, d: response(*urls))
    links, st = websearch.search_open("kem chong nang")
    assert links == [f"https://s{i}.vn/p" for i in range(10)] and st["status"] == "ok"
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run --with tzdata pytest tests/test_retail_websearch.py -q`
Expected: FAIL on the three new tests (`model` attribute / `search_open` missing)

- [ ] **Step 3: Implement** the names above; move the cache and rate-limit body of `search` into one private helper used by both functions.

- [ ] **Step 4: Run the suite**

Run: `uv run --with tzdata pytest -q`
Expected: 0 failed

- [ ] **Step 5: Commit**

```bash
git add engine/src/momo_agent/retail/websearch.py engine/tests/test_retail_websearch.py engine/.env.example README.md
git commit -m "feat(engine): web search pinned to WEB_SEARCH_MODEL (default claude-haiku-5-5) and an open search returning the top 10 URLs"
```

---

### Task 3: Category path in `catalog.rows_for` and the review queue

**Files:**
- Create: `engine/src/momo_agent/retail/candidates.py`
- Modify: `engine/src/momo_agent/retail/catalog.py` (`rows_for`, line ~96)
- Test: `engine/tests/test_retail_catalog.py`, `engine/tests/test_retail_candidates.py`

**Interfaces:**
- Consumes: `sellers.site_for`, `sellers.CATEGORIES`, `websearch.search_open`, `pages.read_page(url, query, same, fetcher=None)`, `pages.offer_row(site, query, category, page, live=True)`, `fetch.is_hard_blocked`, `fetch.host_of`.
- Produces:
  - `candidates.SKIP_HOSTS = ("shopee.vn", "lazada.vn", "tiki.vn", "sendo.vn", "websosanh.vn")`
  - `candidates.record(host: str, category: str, query: str) -> None`: appends `{"host", "category", "query", "seen_at"}` as one JSON line to `SELLER_CANDIDATES_PATH`; skips `SKIP_HOSTS` (and their subdomains) and hard-blocked hosts; never raises.
  - `catalog.rows_for(query, category, same)`: when `category in sellers.CATEGORIES` and `websearch.enabled()`, the open path; otherwise today's behaviour unchanged. Open-path status: `{"status": "ok", "n", "sites": {site_id: page_status}, "web_search": {**search_status, "kept": k, "unknown": u}, "mode": "open"}`. At most `PAGES_PER_SITE` pages per seller, same `LIVE_TIMEOUT_S` deadline.

- [ ] **Step 1: Write the failing tests**

```python
def test_open_path_keeps_only_reviewed_sellers_of_the_category(monkeypatch, tmp_path):
    # search_open -> [hasaki page, shopee page, unknownshop.vn page]; read_page stubbed to ok with price 190000
    rows, st = catalog.rows_for("nuoc tay trang bi dao cocoon 500ml", "beauty", same)
    assert [r["seller"] for r in rows] == ["Hasaki"] and st["mode"] == "open"
    assert st["web_search"]["kept"] == 1 and st["web_search"]["unknown"] == 1

def test_unknown_hosts_are_queued_marketplaces_are_not(monkeypatch, tmp_path):
    monkeypatch.setenv("SELLER_CANDIDATES_PATH", str(tmp_path / "q.jsonl"))
    catalog.rows_for("nuoc tay trang bi dao cocoon 500ml", "beauty", same)
    lines = [json.loads(l) for l in (tmp_path / "q.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [l["host"] for l in lines] == ["unknownshop.vn"] and lines[0]["category"] == "beauty"

def test_only_marketplaces_in_results_gives_no_rows_and_no_error(monkeypatch, tmp_path):
    rows, st = catalog.rows_for("x 500ml", "beauty", same)
    assert rows == [] and st["web_search"]["kept"] == 0

def test_no_category_keeps_the_trusted_chain_path(monkeypatch):
    # websearch.search (allowed_domains) is called, search_open is not
    catalog.rows_for("iphone 12 mini", None, same)
    assert calls == ["search"]

def test_record_never_raises_on_an_unwritable_path(monkeypatch):
    monkeypatch.setenv("SELLER_CANDIDATES_PATH", "Z:/no/such/dir/q.jsonl")
    candidates.record("a.vn", "beauty", "x")
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run --with tzdata pytest tests/test_retail_catalog.py tests/test_retail_candidates.py -q`
Expected: FAIL (`candidates` module missing, open path missing)

- [ ] **Step 3: Implement** `candidates.py` and the open path in `rows_for`.

- [ ] **Step 4: Run the suite**

Run: `uv run --with tzdata pytest -q`
Expected: 0 failed

- [ ] **Step 5: Commit**

```bash
git add engine/src/momo_agent/retail/candidates.py engine/src/momo_agent/retail/catalog.py engine/tests/test_retail_catalog.py engine/tests/test_retail_candidates.py
git commit -m "feat(engine): open web search kept only on reviewed sellers of the product's category; unknown hosts queued for the next review"
```

---

### Task 4: Same-product rule for names without a model number

`shop.page_is_product` returns False for every name without a model number (checked 01/12: even "Nước tẩy trang bí đao Cocoon 500ml" for the same query), so non-tech pages would always be `variant_unclear`.

**Files:**
- Modify: `engine/src/momo_agent/shop.py` (next to `page_is_product`, line ~218)
- Test: `engine/tests/test_core.py`

**Interfaces:**
- Produces: `page_is_named_product(anchor: str, name: str) -> bool`: True only when `match(anchor, name) == "SAME"` and the name is not a bundle (folded name contains `"combo"` or `" + "`). Not "every typed word in the page name": the spike of 01/12 showed real page titles ("Làm Sạch & Giảm Dầu", "làm sạch sâu và giảm mụn") never repeat the user's description words ("tẩy sạch makeup").

- [ ] **Step 1: Write the failing test**

```python
KHUY = "Nước tẩy trang bí đao Cocoon tẩy sạch makeup & giảm dầu 500ml"   # Khuy's real message, 01/12

@pytest.mark.parametrize("anchor, name, ok", [
    ("nuoc tay trang bi dao cocoon 500ml", "Nước tẩy trang bí đao Cocoon 500ml", True),
    (KHUY, "Nước Tẩy Trang Bí Đao Cocoon Làm Sạch & Giảm Dầu 500ml", True),                 # hasaki.vn title, 01/12
    (KHUY, "Nước tẩy trang Bí đao Cocoon làm sạch sâu và giảm mụn (Chai 500ml)", True),     # pharmacity.vn title, 01/12
    (KHUY, "Nước tẩy trang Hoa Hồng Cocoon 500ml", False),
    (KHUY, "Nước tẩy trang bí đao Cocoon 140ml", False),
    (KHUY, "Combo Nước tẩy trang bí đao cocoon 500ml + Son dưỡng môi dầu dừa", False),
    (KHUY, "Son Romand Juicy Lasting Tint", False),
])
def test_page_is_named_product(anchor, name, ok):
    assert shop.page_is_named_product(shop.product_words(anchor), name) is ok
```

- [ ] **Step 2: Run to verify it fails**

Run: `uv run --with tzdata pytest tests/test_core.py -k page_is_named_product -q`
Expected: FAIL, `AttributeError: page_is_named_product`

- [ ] **Step 3: Implement `page_is_named_product`.**

- [ ] **Step 4: Run the suite**

Run: `uv run --with tzdata pytest -q`
Expected: 0 failed

- [ ] **Step 5: Commit**

```bash
git add engine/src/momo_agent/shop.py engine/tests/test_core.py
git commit -m "feat(engine): strict same-product rule for names without a model number (product line, size, no combos)"
```

---

### Task 5: Category in the intent, wired into the off-list flow

**Files:**
- Modify: `engine/src/momo_agent/prompts.py` (`INTENT_SCHEMA`, `INTENT_SYSTEM`)
- Modify: `engine/src/momo_agent/llm.py` (`_intent` defaults, line ~142)
- Modify: `engine/src/momo_agent/room.py` (`_retail_rows` line ~99, `_retail_lookup_ok` line ~124, `_handle_product` line ~910)
- Test: `engine/tests/test_core.py`

**Interfaces:**
- Consumes: `sellers.CATEGORIES`, `sellers.NON_TECH`, `shop.page_is_named_product`, `catalog.rows_for`.
- Produces:
  - `INTENT_SCHEMA["properties"]["category"] = {"type": "string", "enum": [*CATEGORIES, "other"]}`, added to `required`; one `INTENT_SYSTEM` line: the product's group for intent product/follow_up, else `other`.
  - `_intent(...)` default `"category": "other"` (rule-based fallback when Claude is off).
  - `room._retail_rows(query: str, category: str | None = None)`: passes `category` to `catalog.rows_for`, with `same = shop.page_is_named_product` when `category in NON_TECH`, else `shop.page_is_product`.
  - `room._retail_lookup_ok(query: str | None, category: str | None = None) -> bool`: also True when `category in NON_TECH` (no model number needed). **Pending Khuy (see handoff question).**
  - In `_handle_product`, for `category in NON_TECH` the "ask which model" step (`_ask_model`) is skipped. **Pending Khuy.**
  - In-list non-tech products (Khuy's Cocoon message resolves to the generic dataset query `nuoc tay trang cocoon`, checked 01/12): when the dataset category is in `NON_TECH` and the typed words (`shop.product_words(product_text)`) contain words the dataset query lacks, the anchor for the open path is the typed words; dataset offers are kept only when `page_is_named_product(typed, offer["name"])`; the session `query` and `data["category"]` stay the dataset ones.

- [ ] **Step 1: Write the failing tests**

```python
def test_offlist_beauty_product_reads_reviewed_sellers_and_keeps_category_none(monkeypatch):
    # stub llm.parse -> intent product, product_text "nước tẩy trang skin1004 400ml", category "beauty"
    # stub live.fetch -> {} ; stub catalog.rows_for -> ([hasaki row], {...}) and record its args
    run_chat(ctx, "nước tẩy trang skin1004 400ml")
    assert seen_args == ("nuoc tay trang skin1004 400ml", "beauty", shop.page_is_named_product)
    assert ctx.session["data"].get("category") is None

def test_offlist_phone_without_model_number_still_asks_which_model(monkeypatch):
    # intent category "phone", product_text "điện thoại samsung"
    assert "mẫu" in first_reply(ctx, "điện thoại samsung")["text"]

def test_inlist_cocoon_message_uses_typed_words_and_drops_other_lines(monkeypatch):
    run_chat(ctx, "Nước tẩy trang bí đao Cocoon tẩy sạch makeup & giảm dầu 500ml")
    assert seen_args[0] == shop.product_words("Nước tẩy trang bí đao Cocoon tẩy sạch makeup & giảm dầu 500ml")
    names = [o["name"] for o in ctx.session["data"]["offers"]]
    assert not any("hoa hồng" in n.lower() or "140ml" in n.lower() for n in names)
    assert ctx.session["query"] == "nuoc tay trang cocoon"

def test_rule_fallback_intent_has_category_other():
    assert llm._intent("product")["category"] == "other"
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run --with tzdata pytest tests/test_core.py -k "offlist or category" -q`
Expected: FAIL

- [ ] **Step 3: Implement** the schema field, the default, and the room wiring above.

- [ ] **Step 4: Run the suite and the chat eval**

Run: `uv run --with tzdata pytest -q` then `uv run python -m momo_agent.eval chat`
Expected: 0 failed; chat score without a key not below 0,804 (README, 01/12)

- [ ] **Step 5: Commit**

```bash
git add engine/src/momo_agent/prompts.py engine/src/momo_agent/llm.py engine/src/momo_agent/room.py engine/tests/test_core.py
git commit -m "feat(engine): intent carries the product category; off-list non-tech products read reviewed sellers"
```

---

### Task 6: Rating and warranty policy on the offer

`jsonld.py` already parses ratings (`RatingData`, `reviewCount` rules), but `pages.read_page` drops them and `pages.offer_row` writes `"rating": None, "review_count": None`. Spike 01/12: hasaki.vn 5.0 on 57, pharmacity.vn 4.4 on 136.723 (a store-wide count, not this product's reviews). The seller's warranty policy (URL and quote) from the review file is attached to its offer rows so the card can show it. Reading review texts is out of scope for this plan.

**Files:**
- Modify: `engine/src/momo_agent/retail/pages.py` (`read_page` line ~91, `offer_row` line ~142)
- Test: `engine/tests/test_retail_pages.py`

**Interfaces:**
- Produces: `read_page(...)` result gains `"rating": float | None`, `"review_count": int | None` from the main product's aggregate rating (jsonld's rules kept; a count above `MAX_PRODUCT_REVIEW_COUNT = 20_000` is dropped as store-wide, Claude's threshold); `offer_row` copies both when `live=True`, and adds `"warranty_policy": {"url", "quote"}` from `sellers` when the seller's review has one.

- [ ] **Step 1: Write the failing tests**

```python
def test_rating_on_the_page_reaches_the_offer_row(monkeypatch):
    # fixture page with JSON-LD Product + AggregateRating {ratingValue 4.8, reviewCount 120}
    page = pages.read_page(URL, QUERY, lambda q, n: True, fetcher=fake_fetcher(HTML))
    row = pages.offer_row(SITE, QUERY, None, page, live=True)
    assert (page["rating"], page["review_count"]) == (4.8, 120) and (row["rating"], row["review_count"]) == (4.8, 120)

def test_store_wide_review_count_is_dropped(monkeypatch):
    page = pages.read_page(URL, QUERY, lambda q, n: True, fetcher=fake_fetcher(HTML_COUNT_136723))
    assert page["review_count"] is None

def test_seller_warranty_policy_is_on_the_row(monkeypatch):
    row = pages.offer_row(HASAKI_SITE, QUERY, "beauty", OK_PAGE, live=True)
    assert row["warranty_policy"]["url"].startswith("https://")
```

- [ ] **Step 2: Run to verify it fails**

Run: `uv run --with tzdata pytest tests/test_retail_pages.py -k rating_on_the_page -q`
Expected: FAIL, `KeyError: 'rating'`

- [ ] **Step 3: Implement** the two fields.

- [ ] **Step 4: Run the suite**

Run: `uv run --with tzdata pytest -q`
Expected: 0 failed

- [ ] **Step 5: Commit**

```bash
git add engine/src/momo_agent/retail/pages.py engine/tests/test_retail_pages.py
git commit -m "feat(engine): rating, review count and seller warranty policy on page offers"
```

---

### Task 7: Minh bạch page and evidence wording

**Files:**
- Modify: `engine/src/momo_agent/about.py` (`_websearch_note`, line ~126)
- Modify: `engine/src/momo_agent/evidence.py` (`websearch_vi`, line ~96)
- Test: `engine/tests/test_about.py`, `engine/tests/test_evidence.py`

**Interfaces:**
- Consumes: the `"mode": "open"` status from Task 3.

- [ ] **Step 1: Write the failing tests**

```python
def test_evidence_says_how_many_results_were_kept():
    w = {"status": "ok", "results": 10, "kept": 2, "unknown": 5, "mode": "open"}
    assert evidence.websearch_vi(w) == "Tìm trên web: 10 kết quả, giữ 2 trang của nơi bán đã kiểm cho nhóm hàng này"

def test_about_names_the_search_model_and_the_reviewed_list(monkeypatch):
    text = about_text(monkeypatch)
    assert "claude-haiku-5-5" in text and "dataset/seller_review" in text
```

- [ ] **Step 2: Run to verify they fail**

Run: `uv run --with tzdata pytest tests/test_about.py tests/test_evidence.py -q`
Expected: FAIL on the two new tests

- [ ] **Step 3: Implement** the two strings (exact copy as in the tests).

- [ ] **Step 4: Run the suite**

Run: `uv run --with tzdata pytest -q`
Expected: 0 failed

- [ ] **Step 5: Commit**

```bash
git add engine/src/momo_agent/about.py engine/src/momo_agent/evidence.py engine/tests/test_about.py engine/tests/test_evidence.py
git commit -m "feat(engine): Minh bạch and evidence lines for the open search on reviewed sellers"
```

---

### Task 8: Real run (no code)

Prerequisites: the seller review files exist and Claude has re-opened a sample of their quotes; Khuy agrees to a test run on machine 84.

- [ ] **Step 1:** Run the branch on machine 84 test port 8201 (`~/Documents/huy.khanh/momo-run/`), `ENABLE_WEB_SEARCH=1`, `WEB_SEARCH_MODEL` unset.
- [ ] **Step 2:** Ask 5 off-list products, at least 3 non-tech (e.g. a Cocoon makeup remover 500ml, a sunscreen with its size, a diaper pack, a shoe model, a phone). Record per question: seconds, search cost from `websearch.USAGE`, results, kept, unknown, rows with a price.
- [ ] **Step 3:** Report the table to Khuy with what failed. Deploy to 3200 only after Khuy says so.
