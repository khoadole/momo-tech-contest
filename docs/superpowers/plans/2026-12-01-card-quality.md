# Card quality Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** No "Mua ngay" on a stale or un-cross-checked price, and accented, tidy product names on cards and alternatives.

**Architecture:** All decisions stay in code: `shop.recommend` gates the verdict (`price_ok`, `card.missing`), `evidence.price_step` writes the price step, `live.merge` sets per-source status. Names get one helper, `shop.display_name`, used by the card, the alternatives and `room._ask_model`; the web only renders the new `display` fields.

**Tech Stack:** Python 3.12 / FastAPI / pytest (engine), Next.js 16 client component `web/src/app/page.tsx`.

**Spec:** `docs/superpowers/specs/2026-12-01-card-quality-design.md`

## Global Constraints
- `PRICE_MAX_AGE_H = 24` in `engine/src/momo_agent/constants.py`; a row is stale only when at least one matched row is fresher than that (live prices off → behaviour unchanged).
- Stale rows reuse the existing unconfirmed-price path (`price_is_reference` semantics, `OTHER_SHOP_SAVING` rule); never invent a second selection rule.
- Single seller = fewer than 2 distinct sellers among matched rows, counted the way `evidence.price_step` counts them (unnamed "shop chưa rõ tên" keyed by URL).
- `display_name`: drop [..], 【..】, (..) and a trailing "hàng chính hãng"/"chính hãng" (any case, with a leading "-"/"–"), collapse spaces, cut to ≤ 60 chars at a word boundary adding "…", keep Vietnamese accents.
- Clicking an alternative still sends `query` (never `display`).
- User-facing copy Vietnamese; exact strings: "Chỉ thấy 1 nơi bán khớp đúng sản phẩm, chưa đối chiếu được giá với nơi khác." and, for stale, "giá … đọc lúc HH:MM DD/MM, chưa đọc lại".
- Existing 490 engine tests stay green; `ruff check --select F,E9,B src/momo_agent`, `npx tsc --noEmit`, `npx eslint src` clean.
- No git commits during tasks (controller handles git at the end, user approved push).

## Review Focus
1. Live prices off (all rows from 29/11): verdicts must equal today's — Task 2 test.
2. A stale row that is NOT the chosen best (fresh confirmed row wins within OTHER_SHOP_SAVING) → no warn, verdict unaffected — Task 2 test.
3. Two listings from the same seller count as one seller → warn; two unnamed shops with different URLs count as two — Task 1 test.
4. `display_name` on a name that is only a bracket or shorter than 60 chars must not return "" or add "…" — Task 3 test.
5. Old clients/servers: web must fall back to `query` when `display` is missing (engine not restarted) — Task 3 (code) + reviewer check.

---

### Task 1: Single seller is not a cross-checked price

**Files:** Modify `engine/src/momo_agent/evidence.py` (`price_step`), `engine/src/momo_agent/shop.py` (`recommend`: price gate, missing, lead sentence). Test: create `engine/tests/test_card_quality.py`.

**Interfaces:** Produces `evidence.price_step(...)` returning status `"warn"` when distinct sellers < 2 (signature unchanged). `shop.recommend` sets `price_ok = False` and appends one `card.missing` line in that case.

- [ ] **Step 1: failing tests** (build `data` for `shop.recommend` the way `tests/test_evidence.py` does):
  - `test_single_seller_price_is_not_cross_checked`: one matched row 437_966_000 → price step status `"warn"`, summary contains "Chỉ thấy 1 nơi bán", `card.verdict != "MUA_NGAY"`, a `card.missing` entry mentions "1 nơi bán", and no `card.reasons` line starts with "Giá tốt nhất".
  - `test_same_seller_twice_is_one_seller`: two rows, same seller → warn.
  - `test_two_unnamed_shops_are_two_sellers`: two rows "shop chưa rõ tên" with different URLs → price step not warned for this reason.
- [ ] **Step 2:** run `cd engine && env -u ANTHROPIC_API_KEY uv run pytest -q tests/test_card_quality.py` → FAIL.
- [ ] **Step 3:** implement (exact copy from Global Constraints).
- [ ] **Step 4:** focused PASS, then full suite + ruff green.

### Task 2: Stale prices never decide the card

**Files:** Modify `engine/src/momo_agent/constants.py`, `engine/src/momo_agent/shop.py` (`recommend` before price selection; price gate/missing), `engine/src/momo_agent/evidence.py` (`price_step`/`price_read_vi` wording), `engine/src/momo_agent/live.py` (`merge`: dataset source status). Test: `engine/tests/test_card_quality.py`.

**Interfaces:** Consumes Task 1's gate. Produces `PRICE_MAX_AGE_H = 24`; rows get `price_stale: bool` inside `recommend`; `live.merge` sources for dataset sites older than 24 h → `{"status": "stale", "stale_from": <that source's newest fetched_at>, "n": ...}`.

- [ ] **Step 1: failing tests** (freeze "now" or build timestamps relative to `datetime.now()`):
  - `test_stale_tiki_price_does_not_win_over_fresh_confirmed`: Tiki Trading official row 4_482_000 dated 2 days ago + fresh official row ≤ 3% dearer → best is the fresh row.
  - `test_stale_price_chosen_blocks_buy_now`: stale official row far cheaper than any fresh row (> OTHER_SHOP_SAVING) → price step `"warn"`, summary contains "chưa đọc lại", verdict != "MUA_NGAY", one `card.missing` line.
  - `test_all_rows_old_means_unchanged`: every row 2 days old (live off) → same verdict and best as before this change (compare with a row set that has no timestamps or use the dataset product "sony wh-1000xm5" via `shop.crawl`).
  - `test_merge_marks_old_dataset_sources_stale`: `live.merge(shop.crawl("sony wf-1000xm5"), resp_with_fresh_shopee_row)` → `sources["tiki"]["status"] == "stale"` and `stale_from` set.
- [ ] **Step 2:** FAIL. **Step 3:** implement. **Step 4:** focused PASS, full suite + ruff green.

### Task 3: Display names on cards and alternatives

**Files:** Modify `engine/src/momo_agent/shop.py` (`display_name`, `Card.display`, `find_alternatives` and `cheaper_same_type` outputs), `engine/src/momo_agent/room.py` (`_ask_model` uses `display_name`; card dict carries `display`), `web/src/app/page.tsx` (card header and `AlternativesBox` render `display ?? query`; click still `onPick(alt.query)`). Test: `engine/tests/test_card_quality.py`.

**Interfaces:** Produces `shop.display_name(name: str) -> str`; card JSON `display: str | None`; each alternative dict `display: str`. Web types `Card.display?: string`, `Alternative.display?: string`.

- [ ] **Step 1: failing tests:**
  - `test_display_name_cleans_and_keeps_accents`: "Tai nghe Sony WH-1000XM5 - Hàng Chính Hãng [BH 12 tháng]" → "Tai nghe Sony WH-1000XM5"; the Goojodoq title "Tai nghe bluetooth không dây GOOJODOQ J237 TWS 5.3 IPX5 micro HD chống ồn pin trâu" → ≤ 61 chars, ends with "…", contains "không dây".
  - `test_display_name_edge_cases`: "[Mã ELHA]" alone → non-empty; a 20-char name → unchanged, no "…".
  - `test_card_and_alternatives_carry_display`: `shop.recommend(shop.crawl("sony wh-1000xm5"))` → `card.display` has accents/uppercase from the listing; `shop.find_alternatives(...)` items have `display`.
- [ ] **Step 2:** FAIL. **Step 3:** implement engine, then web. **Step 4:** pytest + ruff + `cd web && npx tsc --noEmit && npx eslint src` clean; `tests/test_labels.py` still passes.
