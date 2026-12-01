"""Browser checks for behaviour flow.py does not cover: modals (focus trap, Esc, focus restore, backdrop click),
watchlist reachable on desktop and phone, one watchlist per browser, and a stream line that is broken or a progress
line. Written 01/12 from the checks run by hand while fixing those parts.

Run against an engine without a working Claude key (rule texts only, no cost) and its own memory DB, e.g.
  ANTHROPIC_API_KEY=invalid MOMO_MEMORY_DB=/tmp/e2e.db uv run uvicorn momo_agent.api:app --port 8211   (in engine/)
  ENGINE_URL=http://127.0.0.1:8211 npx next dev -p 3211                                               (in web/)
Usage: APP_URL=http://127.0.0.1:3211 [CHROME_PATH=...] uv run --no-project --with playwright==1.65.2 python web/e2e/ui_checks.py <out_dir>
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

out, url = sys.argv[1], os.environ.get("APP_URL", "http://127.0.0.1:3211")
DESKTOP, PHONE = {"width": 1280, "height": 900}, {"width": 390, "height": 844}
FOCUS_INSIDE = "(() => { const d = document.querySelector('dialog[open]'); return !!d && d.contains(document.activeElement); })()"


def open_page(ctx):
    pg = ctx.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(url + "/")
    pg.wait_for_function("document.querySelectorAll('main li button').length > 0")  # examples loaded
    return pg, errors


def chat(pg, text):
    pg.get_by_label("Tin nhắn").fill(text)
    pg.get_by_role("button", name="Gửi").click()
    pg.wait_for_function("!document.querySelector('input[aria-label=\"Tin nhắn\"]').disabled", timeout=60000)


def modal_and_watchlist(b, name, vp):
    """Wallet modal: focus moves in and stays, Esc / Xong / backdrop close it and focus returns; then the watchlist
    shows in the rail (desktop) or inside the wallet modal (phone, where the rail is folded)."""
    pg, errors = open_page(b.new_context(viewport=vp))
    opener = pg.get_by_role("button", name="Mở ví mô phỏng" if name == "mobile" else "Đổi hồ sơ").first
    opener.click()
    pg.wait_for_selector("dialog[open]")
    assert pg.evaluate(FOCUS_INSIDE), "focus not moved into the dialog"
    for _ in range(25):
        pg.keyboard.press("Tab")
    assert pg.evaluate(FOCUS_INSIDE), "Tab left the dialog"
    pg.keyboard.press("Escape")
    pg.wait_for_selector("dialog", state="detached")
    assert opener.evaluate("el => el === document.activeElement"), "focus not restored after Esc"
    opener.click()
    pg.get_by_role("button", name="Xong").click()
    pg.wait_for_selector("dialog", state="detached")
    assert opener.evaluate("el => el === document.activeElement"), "focus not restored after Xong"
    opener.click()
    pg.mouse.click(5, 5)  # the backdrop
    pg.wait_for_selector("dialog", state="detached")

    for text in ("tai nghe sony wh-1000xm5", "lưu chờ nguội"):
        chat(pg, text)
    if name == "mobile":
        opener.click()
        panel = pg.locator("dialog").get_by_role("button", name="Đang chờ nguội (1)")
        assert panel.is_visible(), "watchlist not in the phone wallet modal"
        panel.click()
        pg.screenshot(path=f"{out}/{name}-wallet-watchlist.png")
        pg.locator("dialog").get_by_role("button", name="sony wh-1000xm5").first.click()  # picks it, closes the modal
        pg.wait_for_selector("dialog", state="detached")
    else:
        assert pg.get_by_role("button", name="Đang chờ nguội (1)").is_visible(), "watchlist not in the desktop rail"
    assert not errors, errors
    print(name, "modal + watchlist ok")


def about_modal(b):
    """Minh bạch uses the same <dialog>: Esc closes it and focus goes back to its button."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    button = pg.get_by_role("button", name="Minh bạch")
    button.click()
    pg.wait_for_selector("dialog[open]")
    assert pg.evaluate(FOCUS_INSIDE), "focus not in Minh bạch"
    pg.keyboard.press("Escape")
    pg.wait_for_selector("dialog", state="detached")
    assert button.evaluate("el => el === document.activeElement"), "focus not restored after Minh bạch"
    assert not errors, errors
    print("Minh bạch modal ok")


def watchlist_per_browser(b):
    """Two browsers (separate localStorage) on the same persona never see each other's saved items."""
    alice, _ = open_page(b.new_context(viewport=DESKTOP))
    chat(alice, "tai nghe sony wh-1000xm5")
    chat(alice, "lưu chờ nguội")
    alice.get_by_role("button", name="Đang chờ nguội (1)").wait_for(timeout=10000)
    bob, _ = open_page(b.new_context(viewport=DESKTOP))
    bob.wait_for_timeout(1500)  # let its watchlist request land
    ids = [p.evaluate("localStorage.getItem('momo_agent_user_v1')") for p in (alice, bob)]
    assert all(ids) and ids[0] != ids[1], ids
    assert bob.get_by_role("button", name="Đang chờ nguội").count() == 0, "bob sees alice's watchlist"
    chat(bob, "danh sách chờ nguội")
    assert "chưa lưu" in bob.locator("main").inner_text(), "bob's chat list is not empty"
    alice.reload()
    alice.get_by_role("button", name="Đang chờ nguội (1)").wait_for(timeout=10000)  # survives a reload
    print("watchlist per browser ok")


def stream_lines(b):
    """A progress line updates the busy label only; a broken line is skipped without losing the turn."""
    body = "\n".join([
        json.dumps({"progress": "Đang đọc giá Shopee"}, ensure_ascii=False),
        json.dumps({"agent": "advisor", "headline": "Tin thứ nhất", "points": [], "text": "Tin thứ nhất"}, ensure_ascii=False),
        '{"agent": "advisor", "head',  # broken
        json.dumps({"agent": "finance", "private": True, "headline": "Tin thứ hai", "points": [], "text": "Tin thứ hai"},
                   ensure_ascii=False),
    ]) + "\n"
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    pg.route("**/api/chat/stream", lambda r: r.fulfill(status=200, content_type="application/x-ndjson", body=body))
    chat(pg, "test")
    text = pg.locator("main").inner_text()
    assert "Tin thứ nhất" in text and "Tin thứ hai" in text, text[-300:]
    assert "chưa kết nối" not in text and "Đang đọc giá Shopee" not in text.split("Tin thứ nhất")[-1]
    assert not errors, errors
    print("stream lines ok")


def custom_wallet(b):
    """Ví của tôi: type your own numbers in the modal; the rail, a reload and the finance panel use them. An invalid
    wallet in localStorage must not leave the chat input stuck."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    pg.get_by_role("button", name="Đổi hồ sơ").first.click()
    pg.get_by_role("dialog").get_by_role("button", name="Ví của tôi").click()
    pg.get_by_label("Thu nhập mỗi tháng").fill("15000000")
    pg.get_by_label("Ngày nhận lương").fill("25")
    pg.get_by_label("Số dư hiện có").fill("20000000")
    pg.get_by_role("button", name="Lưu", exact=True).click()
    pg.wait_for_selector("dialog", state="detached")
    pg.locator("aside").get_by_text("20.000.000đ").filter(visible=True).first.wait_for(timeout=10000)
    pg.reload()
    pg.locator("aside").get_by_text("20.000.000đ").filter(visible=True).first.wait_for(timeout=10000)
    chat(pg, "tai nghe sony wh-1000xm5")
    pg.get_by_text("Cách tính", exact=True).first.click()  # the calculation is folded under each check
    assert "Số dư 20.000.000đ" in pg.locator("main").inner_text(), "finance panel ignores the typed balance"
    assert pg.evaluate("localStorage.getItem('momo_agent_wallet_v1')"), "wallet not in localStorage"
    for pat in ("**/api/chat/stream", "**/api/chat"):  # the engine rejects the stored wallet
        pg.route(pat, lambda r: r.fulfill(status=422, content_type="application/json", body='{"detail": "wallet"}'))
    chat(pg, "tai nghe sony wh-1000xm5")  # chat() waits for the input to be enabled again
    assert "chưa kết nối" in pg.locator("main").inner_text(), "no error line after a 422"
    assert not pg.locator("input[aria-label='Tin nhắn']").is_disabled(), "input stuck after an invalid wallet"

    # Xoá ví: two clicks remove it from localStorage and switch back to a sample profile
    pg.unroute("**/api/chat/stream")
    pg.unroute("**/api/chat")
    pg.get_by_role("button", name="Đổi hồ sơ").first.click()
    pg.get_by_role("dialog").get_by_role("button", name="Ví của tôi").click()
    pg.get_by_role("button", name="Xoá ví").click()
    assert pg.evaluate("localStorage.getItem('momo_agent_wallet_v1')"), "deleted on the first click"
    pg.get_by_role("button", name="Bấm lần nữa để xoá").click()
    pg.wait_for_selector("dialog", state="detached")
    assert pg.evaluate("localStorage.getItem('momo_agent_wallet_v1')") is None, "wallet still stored"
    pg.locator("aside").get_by_text("6.500.000đ").filter(visible=True).first.wait_for(timeout=10000)  # nhanvien balance
    pg.reload()
    pg.locator("aside").get_by_text("6.500.000đ").filter(visible=True).first.wait_for(timeout=10000)
    pg.get_by_role("button", name="Đổi hồ sơ").first.click()
    assert pg.get_by_role("radio", name="Ví của tôi").count() == 0, "custom card still offered after delete"
    assert not errors, errors
    print("custom wallet ok")


def open_wallet_modal(pg):
    pg.get_by_role("button", name="Mở ví mô phỏng").first.click()  # phone opener; the desktop rail has "Đổi hồ sơ"
    pg.get_by_role("dialog").get_by_role("button", name="Ví của tôi").click()
    pg.wait_for_selector("dialog[open] #custom-wallet-title")


VISIBLE_INPUTS = "dialog[open] input[type=text]:visible"
DETAILS = "Thêm chi tiết (không bắt buộc)"


def wallet_three_fields(b):
    """Ví của tôi opens with exactly 3 fields; the details are collapsed and the defaults are stated; a stored wallet
    with a bill (saved before this change) reopens with the details expanded."""
    pg, errors = open_page(b.new_context(viewport=PHONE))
    open_wallet_modal(pg)
    assert pg.locator(VISIBLE_INPUTS).count() == 3, pg.locator(VISIBLE_INPUTS).count()
    assert pg.get_by_role("button", name=DETAILS).get_attribute("aria-expanded") == "false"
    pg.get_by_label("Thu nhập mỗi tháng").fill("15000000")
    pg.get_by_label("Số dư hiện có").fill("4000000")
    pg.get_by_label("Ngày nhận lương").fill("25")
    assert "1.500.000đ/tháng (10% thu nhập)" in pg.locator("dialog[open]").inner_text(), "assumption line missing"
    pg.get_by_label("Thu nhập mỗi tháng").fill("20000000")  # the default goal follows income
    assert "2.000.000đ/tháng (10% thu nhập)" in pg.locator("dialog[open]").inner_text(), "goal froze at the first income"
    pg.get_by_label("Thu nhập mỗi tháng").fill("15000000")
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), "horizontal scroll on a phone"
    pg.get_by_role("button", name="Lưu", exact=True).click()
    pg.wait_for_selector("dialog", state="detached")
    pg.locator("aside, main").get_by_text("4.000.000đ").filter(visible=True).first.wait_for(timeout=10000)
    w = json.loads(pg.evaluate("localStorage.getItem('momo_agent_wallet_v1')"))
    assert w["bills"] == [] and w["goal"] == {"name": "Quỹ dự phòng", "target": 45000000, "saved": 0, "monthly": 1500000}, w
    assert "envelopes" not in w, w  # never saved before: the engine scales the limits itself
    open_wallet_modal(pg)
    assert pg.locator(VISIBLE_INPUTS).count() == 3
    assert pg.get_by_role("button", name=DETAILS).get_attribute("aria-expanded") == "false"
    pg.get_by_role("button", name=DETAILS).click()  # keyboard-reachable toggle; opens the fill-from-template select
    assert pg.get_by_role("button", name=DETAILS).get_attribute("aria-expanded") == "true"
    lim = pg.get_by_label("Hạn mức Đồ công nghệ")  # saved wallet: the engine's computed limits are shown and editable
    assert lim.input_value().isdigit() and int(lim.input_value()) > 0, lim.input_value()
    lim.fill("1234000")
    pg.get_by_role("button", name="Lưu", exact=True).click()
    pg.wait_for_selector("dialog", state="detached")
    assert json.loads(pg.evaluate("localStorage.getItem('momo_agent_wallet_v1')"))["envelopes"]["tech"]["limit"] == 1234000
    open_wallet_modal(pg)
    pg.get_by_role("button", name=DETAILS).click() if pg.get_by_role("button", name=DETAILS).get_attribute("aria-expanded") == "false" else None
    assert pg.get_by_label("Hạn mức Đồ công nghệ").input_value() == "1234000"
    pg.get_by_label("Điền nhanh theo hồ sơ mẫu").select_option(index=1)
    assert int(pg.get_by_label("Thu nhập mỗi tháng").input_value()) > 0
    pg.keyboard.press("Escape")

    old = dict(w, bills=[{"name": "Tiền nhà", "amount": 3000000, "due_day": 5}])  # a wallet saved with a bill
    pg.evaluate("v => localStorage.setItem('momo_agent_wallet_v1', v)", json.dumps(old))
    pg.reload()
    pg.wait_for_function("document.querySelectorAll('main li button').length > 0")
    open_wallet_modal(pg)
    assert pg.get_by_role("button", name=DETAILS).get_attribute("aria-expanded") == "true"
    assert pg.get_by_label("Tên hóa đơn 1").input_value() == "Tiền nhà"
    pg.get_by_role("button", name="Lưu", exact=True).click()  # saving untouched sends the same numbers
    pg.wait_for_selector("dialog", state="detached")
    got = json.loads(pg.evaluate("localStorage.getItem('momo_agent_wallet_v1')"))
    got.pop("envelopes", None)  # the engine's computed limits are added when saved
    assert got == old, got
    bad = dict(old, bills=[{"name": "", "amount": 1, "due_day": 5}])  # an empty bill name must show, not block silently
    pg.evaluate("v => localStorage.setItem('momo_agent_wallet_v1', v)", json.dumps(bad))
    pg.reload()
    pg.wait_for_function("document.querySelectorAll('main li button').length > 0")
    open_wallet_modal(pg)
    assert "Nhập tên hóa đơn" in pg.locator("dialog[open]").inner_text()
    assert not errors, errors
    print("wallet three fields ok")


def quick_chips(b):
    """Suggestion chips under the input: no pay-later chip right after "Nên chờ", no "cheaper" chip right after a list
    of cheaper models, and the reject chip names a brand (never a product-type word like "tai")."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    chat(pg, "tai nghe sony wh-1000xm5")  # nhanvien: @taichinh says "Nên chờ" and @muasam counters with alternatives
    chips = [t.strip() for t in pg.locator("form button").all_inner_texts()]
    assert "Trả sau 3 tháng" not in chips, chips
    assert "Tìm mẫu rẻ hơn" not in chips, chips
    reject = [c for c in chips if c.startswith("Bỏ qua ")]
    assert all(not c.lower().startswith(("bỏ qua tai", "bỏ qua sữa", "bỏ qua nồi")) for c in reject), reject
    chat(pg, "sữa rửa mặt cerave 236ml")  # a new product with no alternatives: the headphone brand chip must go
    chips = [t.strip() for t in pg.locator("form button").all_inner_texts()]
    assert not [c for c in chips if c.startswith("Bỏ qua ")], chips
    assert not errors, errors
    print("quick chips ok")


def review_list(b):
    """The Review section lists the reviews behind the score: filter by stars, each with a link to its listing, and
    "Xem thêm" for the rest (Khoa 01/12: "lỡ nó bịa thì sao, lỡ người dùng muốn xem các đánh giá 1*")."""
    pg, errors = open_page(b.new_context(viewport=PHONE))
    chat(pg, "airpods 4")
    pg.locator("summary", has_text="Review").last.click()
    group = pg.get_by_role("group", name="Lọc đánh giá").last
    one = group.get_by_role("button", name="1★")
    assert one.count() == 1, group.inner_text()
    one.click()
    assert one.get_attribute("aria-pressed") == "true"
    quotes = group.locator("xpath=..").locator("blockquote")
    texts = quotes.all_inner_texts()
    assert texts and all(t.startswith("1★") for t in texts), texts
    links = quotes.get_by_role("link")
    assert links.count() == len(texts) and all((h or "").startswith("http") for h in
                                               (links.nth(i).get_attribute("href") for i in range(links.count())))
    group.get_by_role("button", name="Tất cả").click()
    before = quotes.count()
    group.locator("xpath=..").get_by_role("button", name="Xem thêm").click()
    assert quotes.count() > before, (before, quotes.count())
    assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert not errors, errors
    print("review list ok")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
    for vp_name, viewport in (("desktop", DESKTOP), ("mobile", PHONE)):
        modal_and_watchlist(browser, vp_name, viewport)
    about_modal(browser)
    watchlist_per_browser(browser)
    stream_lines(browser)
    custom_wallet(browser)
    wallet_three_fields(browser)
    quick_chips(browser)
    review_list(browser)
    browser.close()
