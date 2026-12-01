# Ví của tôi: 3 ô bắt buộc — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The "Ví của tôi" modal opens with exactly 3 fields; everything else is optional and collapsed, with the defaults stated on screen.

**Architecture:** Web only (`web/src/app/page.tsx`, `CustomWalletModal` and its helpers `formFrom` / `walletFrom` / `formErrors`). The engine and `WalletIn` are unchanged: the web still sends a full wallet, filling hidden parts with the defaults below.

**Tech Stack:** Next.js 16 / React 19 client component; Playwright e2e (`web/e2e/ui_checks.py`).

**Spec:** `docs/superpowers/specs/2026-12-01-wallet-3-fields-design.md`

## Global Constraints
- Visible on open: "Thu nhập mỗi tháng", "Số dư hiện có", "Ngày nhận lương" (labels unchanged). Everything else inside a collapsed "Thêm chi tiết (không bắt buộc)" section.
- No template prefill on open for a new wallet; the template select becomes "Điền nhanh theo hồ sơ mẫu" inside the details and fills only fields the user can see.
- New-wallet defaults: no bills, `bnpl_due` 0, `wants_spent` 0, goal `{name: "Quỹ dự phòng", monthly: round(10% income, nearest 1.000đ) min 1, target: 3 × income, saved: 0}`; goal values follow income until the user edits a goal field.
- While details are untouched, under "Tiền rảnh" show: "Đang giả định: chưa có khoản nào phải trả trước ngày lương, để dành {vnd(monthly)}/tháng (10% thu nhập). Mở Thêm chi tiết để sửa."
- A stored wallet with any bill, bnpl_due > 0, wants_spent > 0, or a goal different from the computed default opens with details expanded and its numbers intact.
- "Lưu" needs only the 3 fields valid (income ≥ 1, payday 1..31, balance ≥ 0, existing limits); details keep their current validation when shown.
- Envelope limits: keep the current rule (always send the limits shown, spent 0) — when details were never opened, send the limits computed from the same template the current code uses for envelopes, or omit `envelopes` so the engine scales them; pick one, say which in the report.
- `npx tsc --noEmit` and `npx eslint src` print nothing; engine untouched; `engine/tests/test_labels.py` passes.
- No git commits; no servers on 3200/8200.

## Review Focus
1. Typing income after opening must update the default goal (10%) shown in the assumption line — not freeze at the first value.
2. A stored wallet saved before this change (with template bills/goal) must reopen with details expanded and unchanged — saving it again without edits must send the same numbers.
3. Collapsed details with a validation error inside (e.g. an old wallet with an empty bill name) must not block "Lưu" silently: either show the error by expanding, or not validate hidden defaults.
4. Phone width: 3 fields + assumption line fit without horizontal scroll.
5. Keyboard: the "Thêm chi tiết" toggle is a button with aria-expanded.

---

### Task 1: Three-field wallet form

**Files:** Modify `web/src/app/page.tsx` (CustomWalletModal + helpers); modify `web/e2e/ui_checks.py` (`custom_wallet` uses the new flow; new `wallet_three_fields` check); `README.md` one line ("Ví của tôi" note: 3 ô bắt buộc).

**Interfaces:** Produces labels "Thêm chi tiết (không bắt buộc)" (button, aria-expanded) and "Điền nhanh theo hồ sơ mẫu" (select inside details). Keeps "Thu nhập mỗi tháng", "Số dư hiện có", "Ngày nhận lương", "Lưu", "Huỷ", "Xoá ví".

- [ ] **Step 1:** implement per Global Constraints.
- [ ] **Step 2:** `ui_checks.py`:
  - `wallet_three_fields(b)`: open wallet → "Ví của tôi"; assert exactly 3 visible text inputs in the dialog and "Thêm chi tiết (không bắt buộc)" has aria-expanded="false"; fill income 15000000, balance 4000000, payday 25; assert the assumption line contains "1.500.000đ/tháng (10% thu nhập)"; Lưu; rail shows 4.000.000đ; reopen → still 3 visible fields (details collapsed, nothing stored beyond defaults).
  - Update `custom_wallet(b)`: it now types the 3 fields (no template), keeps the reload / finance-panel / invalid-wallet / Xoá ví assertions.
  - A stored wallet with a bill: set localStorage `momo_agent_wallet_v1` to a wallet with one bill, reload, open "Ví của tôi" → details expanded, the bill visible.
- [ ] **Step 3:** run on isolated servers (engine 8211 with an invalid key and its own MOMO_MEMORY_DB, `next dev` copy on 3211 with hard-linked node_modules), `ui_checks.py` and `flow.py` all "ok"; tear down by PID.
