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
        pg.get_by_role("button", name="Đang chờ nguội (1)").wait_for(timeout=10000)  # refetched after the turn ends
    assert not errors, errors
    print(name, "modal + watchlist ok")


def about_modal(b):
    """Minh bạch uses the same <dialog>: Esc closes it and focus goes back to its button."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    button = pg.get_by_role("button", name="Minh bạch")
    button.click()
    pg.wait_for_selector("dialog[open]")
    assert pg.evaluate(FOCUS_INSIDE), "focus not in Minh bạch"
    dialog = pg.get_by_role("dialog")
    dialog.get_by_text("Ý nghĩa 6 nhãn kết luận").wait_for()  # tab "Tổng quan" opens first (02/12: tabs)
    assert not dialog.get_by_text("Bot quyết định thế nào").count(), "only one tab's content at a time"
    texts = []
    for name in ("AI & giới hạn", "Nguồn dữ liệu", "Cách bot quyết định", "Dữ liệu của bạn"):
        dialog.get_by_role("tab", name=name).click()
        assert dialog.get_by_role("tab", name=name).get_attribute("aria-selected") == "true"
        texts.append(dialog.get_by_role("tabpanel").inner_text())
    assert "bot quyết định thế nào" in texts[2].lower() and "dữ liệu của bạn đi đâu" in texts[3].lower()  # headings are uppercase
    for internal in ("Khuy", "Claude đề xuất", "Quy tắc của nhóm", "memory.db", "retail.db", "localStorage"):
        assert all(internal not in t for t in texts), internal
    pg.keyboard.press("ArrowRight")  # from the last tab: wraps to the first
    assert dialog.get_by_role("tab", name="Tổng quan").get_attribute("aria-selected") == "true"
    assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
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
    own_wallet(pg)
    pg.get_by_label("Thu nhập mỗi tháng").fill("15000000")
    pg.get_by_label("Ngày nhận lương").fill("25")
    pg.get_by_label("Số dư hiện có").fill("20000000")
    pg.get_by_role("button", name="Lưu", exact=True).click()
    pg.wait_for_selector("dialog", state="detached")
    pg.locator("aside").get_by_text("20.000.000đ").filter(visible=True).first.wait_for(timeout=10000)
    pg.reload()
    pg.locator("aside").get_by_text("20.000.000đ").filter(visible=True).first.wait_for(timeout=10000)
    chat(pg, "tai nghe sony wh-1000xm5")
    pg.locator("summary", has_text="phép kiểm").first.click()  # the checks are folded (02/12)
    pg.locator("li", has_text="Tiền rảnh đến ngày lương").get_by_text("Cách tính", exact=True).first.click()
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
    own_wallet(pg)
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


def own_wallet(pg):
    """In the wallet modal: tab "Tự nhập ví của tôi", then the form ("Bắt đầu nhập", or "Sửa số" once saved; 03/12)."""
    dialog = pg.get_by_role("dialog")
    dialog.get_by_role("tab", name="Tự nhập ví của tôi").click()
    dialog.get_by_role("button", name="Bắt đầu nhập").or_(dialog.get_by_role("button", name="Sửa số")).click()


def open_wallet_modal(pg):
    pg.get_by_role("button", name="Mở ví mô phỏng").first.click()  # phone opener; the desktop rail has "Đổi hồ sơ"
    own_wallet(pg)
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
    chat(pg, "tai nghe sony wh-1000xm5")  # nhanvien: @taichinh says "Nên chờ"; no alternatives until asked (02/12)
    chips = [t.strip() for t in pg.locator("form button").all_inner_texts()]
    assert "Trả sau 3 tháng" not in chips, chips
    assert not pg.get_by_text("Bấm tên món để xem chi tiết").count(), "alternatives posted without being asked"
    pg.get_by_role("button", name="Tìm mẫu vừa ví hơn").first.click()
    pg.get_by_text("Bấm tên món để xem chi tiết").first.wait_for(timeout=60000)
    pg.wait_for_timeout(1500)
    chips = [t.strip() for t in pg.locator("form button").all_inner_texts()]
    assert "Tìm mẫu rẻ hơn" not in chips, chips  # right after the list
    assert not [c for c in chips if c.startswith("Bỏ qua ")], chips  # skipping a brand is on each alternative now
    skip = pg.get_by_role("button", name="Bỏ qua ").first  # aria-label "Bỏ qua <hãng>, xem mẫu khác"
    label = skip.get_attribute("aria-label")
    assert label and not label.lower().startswith(("bỏ qua tai", "bỏ qua sữa", "bỏ qua nồi")), label
    skip.click()
    pg.get_by_text(label, exact=True).first.wait_for()  # sent as the user's message
    assert not errors, errors
    print("quick chips ok")


def finance_actions(b):
    """The wallet panel ends with what to do next, and the rail always shows the cooling-off list (02/12: the save
    button was an 11px pill, "Tìm mẫu rẻ hơn" sat under the input, and an empty list left the rail half blank)."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    rail = pg.get_by_role("complementary")
    rail.get_by_text("Chưa có món nào").wait_for()
    chat(pg, "tai nghe sony wh-1000xm5")  # nhanvien: "Nên chờ"
    save = pg.get_by_role("button", name="Lưu chờ nguội", exact=True).first
    save.click()
    pg.get_by_role("button", name="Đang chờ nguội (1)").wait_for()
    assert pg.get_by_role("button", name="Đã lưu chờ nguội ✓").first.is_disabled()
    pg.get_by_role("button", name="Tìm mẫu vừa ví hơn").first.click()
    pg.get_by_text("Tìm mẫu khác rẻ hơn", exact=True).last.wait_for()  # sent as the user's message
    pg.wait_for_timeout(500)
    # removing asks once (02/12): the first click only arms the button
    rail.get_by_role("button", name="Bỏ sony wh-1000xm5").click()
    confirm = rail.get_by_role("button", name="Bấm lần nữa để bỏ sony wh-1000xm5")  # shows "Xoá?"
    confirm.wait_for()
    assert rail.get_by_text("sony wh-1000xm5").count() > 0, "removed on the first click"
    confirm.click()
    rail.get_by_text("Chưa có món nào").wait_for()
    assert not errors, errors
    print("finance actions ok")


def cheaper_scope(b):
    """A bare "rẻ hơn" asks which way (same model elsewhere, or another model) and @taichinh gives the wallet's range;
    a click on a reply answers it (Khoa 02/12: an RTX 5090 user wanted an RTX 5070, the bot looked for 5090s)."""
    pg, errors = open_page(b.new_context(viewport=PHONE))
    chat(pg, "tai nghe sony wh-1000xm5")
    chat(pg, "tìm mẫu rẻ hơn")
    pg.get_by_text("Bạn muốn rẻ hơn theo cách nào?").wait_for()
    pg.get_by_text("Theo ví của bạn: trả ngay hôm nay tối đa", exact=False).wait_for()
    pg.get_by_role("button", name="Tìm mẫu khác rẻ hơn").last.click()
    pg.get_by_text("Bấm tên món để xem chi tiết").first.wait_for(timeout=60000)
    assert pg.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert not errors, errors
    print("cheaper scope ok")


def wallet_limits(b):
    """Each envelope limit has a slider and a typed field that follow each other; the value is kept in this browser
    and sent with the next question (Khoa 02/12: "cho người dùng tinh chỉnh")."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    sent = []
    pg.on("request", lambda r: sent.append(r.post_data or "") if "/api/chat" in r.url else None)
    pg.get_by_role("button", name="Đổi hồ sơ").first.click()
    dialog = pg.locator("dialog")
    dialog.get_by_role("radio", name="Khóa hạn mức nhóm").click()
    typed = dialog.get_by_role("textbox", name="Nhập hạn mức Đồ công nghệ")
    typed.fill("5000000")
    slider = dialog.get_by_role("slider", name="Hạn mức Đồ công nghệ")
    assert slider.input_value() == "5000000", slider.input_value()
    slider.fill("1500000")  # moving the slider rewrites the typed field
    assert typed.input_value() == "1.500.000", typed.input_value()
    assert "1500000" in (pg.evaluate("localStorage.getItem('momo_agent_limits_v1')") or "")
    pg.get_by_role("button", name="Xong").click()
    chat(pg, "airpods 4")
    assert any('"limits"' in d and "1500000" in d for d in sent), sent[-1:]
    pg.get_by_role("button", name="Đổi hồ sơ").first.click()
    dialog.get_by_role("button", name="Về mặc định").click()
    assert typed.input_value() != "1.500.000"
    assert not errors, errors
    print("wallet limits ok")


def review_list(b):
    """The Review section lists the reviews behind the score: filter by stars, each with a link to its listing, and
    "Xem thêm" for the rest (Khoa 01/12: "lỡ nó bịa thì sao, lỡ người dùng muốn xem các đánh giá 1*")."""
    pg, errors = open_page(b.new_context(viewport=PHONE))
    chat(pg, "airpods 4")
    summary = pg.locator("summary", has_text="Chi tiết").last
    assert "nơi bán" in summary.inner_text() and "★" in summary.inner_text(), summary.inner_text()  # the numbers stay
    summary.click()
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


def buy_flow(b):
    """"Chốt mua" (03/12): a ready-to-buy card and no charge; "Đã mua · trừ vào ví" lowers the rail balance by the price
    (kept after a reload and sent with the next question); "Hoàn tác" puts it back."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    sent = []
    pg.on("request", lambda r: sent.append(r.post_data or "") if "/api/chat" in r.url else None)
    rail = lambda: pg.locator("aside").first.inner_text()
    balance = lambda t: int(next(l for l in t.split("\n") if "rảnh" in l).split("đ")[0].replace(".", ""))
    chat(pg, "tai nghe airpods 4")
    start = rail()
    pg.get_by_role("button", name="Chốt mua").first.click()
    pg.wait_for_function("!document.querySelector('input[aria-label=\"Tin nhắn\"]').disabled", timeout=60000)
    card = pg.locator("article", has_text="Sẵn sàng mua").last
    card.wait_for()
    assert balance(rail()) == balance(start), "charged before the user confirmed"
    price = card.locator("p.tnum").first.inner_text()  # "2.994.372đ"
    card.get_by_role("button", name="Đã mua · trừ vào ví").click()
    card.get_by_text("Đã trừ vào ví").wait_for()
    paid = int(price.replace(".", "").replace("đ", ""))
    assert balance(rail()) == balance(start) - paid, (start, rail(), paid)
    pg.reload()
    pg.locator("aside").first.wait_for()
    pg.wait_for_timeout(1500)
    assert balance(rail()) == balance(start) - paid, "purchase lost on reload"
    chat(pg, "tai nghe airpods 4")
    assert '"purchases"' in sent[-1] and str(paid) in sent[-1], sent[-1][:300]
    pg.locator("article", has_text="Sẵn sàng mua").last.get_by_role("button", name="Hoàn tác").click()
    pg.wait_for_timeout(300)
    assert balance(rail()) == balance(start), "undo did not restore the wallet"
    assert not errors, errors
    print("buy flow ok")


def rail_toggle(b):
    """Desktop rail folds and opens (03/12): folded, the chat header shows a wallet chip that opens the wallet; the
    choice survives a reload. Phones keep the rail on top with no fold button."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    aside = pg.locator("aside").first
    chip = pg.get_by_role("button", name="Mở ví của bạn")
    assert chip.count() == 0
    pg.get_by_role("button", name="Thu gọn thanh bên").click()
    pg.wait_for_timeout(400)
    assert not aside.is_visible() and "rảnh" in chip.inner_text()
    pg.reload()
    pg.get_by_role("button", name="Mở thanh bên").wait_for()
    assert not aside.is_visible(), "fold lost on reload"
    chip.click()
    pg.get_by_role("dialog").get_by_text("Ví của bạn & Quy tắc").wait_for()
    pg.get_by_role("button", name="Xong").click()
    pg.get_by_role("button", name="Mở thanh bên").click()
    pg.wait_for_timeout(400)
    assert aside.is_visible() and chip.count() == 0
    phone, errors2 = open_page(b.new_context(viewport=PHONE))
    assert not phone.get_by_role("button", name="Thu gọn thanh bên").is_visible()
    assert phone.locator("aside").first.is_visible()
    assert not errors and not errors2, errors + errors2
    print("rail toggle ok")


def rail_footer(b):
    """Minh bạch lives at the foot of the desktop rail (03/12), pinned under the scrolling middle; "Đặt lại" (two taps)
    clears the watchlist, the marked purchases and the wallet back to the first visit."""
    pg, errors = open_page(b.new_context(viewport=DESKTOP))
    foot = pg.get_by_role("button", name="Minh bạch & Dữ liệu")
    box = foot.bounding_box()
    assert box and box["y"] + box["height"] > DESKTOP["height"] - 80, box  # at the foot of the rail
    assert pg.locator("header").get_by_role("button", name="Minh bạch", exact=True).count() == 0 or \
        not pg.locator("header").get_by_role("button", name="Minh bạch", exact=True).is_visible()
    foot.click()
    pg.get_by_role("dialog").get_by_role("tab").first.wait_for()
    pg.get_by_role("dialog").get_by_role("button", name="Đóng").click()
    chat(pg, "tai nghe airpods 4")
    pg.get_by_role("button", name="Lưu chờ nguội").first.click()
    pg.locator("aside").get_by_text("airpods", exact=False).first.wait_for(timeout=10000)
    pg.get_by_role("button", name="Chốt mua").first.click()
    pg.wait_for_function("!document.querySelector('input[aria-label=\"Tin nhắn\"]').disabled", timeout=60000)
    pg.locator("article", has_text="Sẵn sàng mua").last.get_by_role("button", name="Đã mua · trừ vào ví").click()
    assert pg.evaluate("localStorage.getItem('momo_agent_purchases_v1')")
    chat(pg, "airpods pro 2")  # a second item, saved and not bought, so the reset has a watchlist to clear
    pg.get_by_role("button", name="Lưu chờ nguội").last.click()
    pg.locator("aside").get_by_text("Chưa có món nào").wait_for(state="detached", timeout=10000)
    pg.get_by_role("button", name="Đặt lại").click()
    assert pg.evaluate("localStorage.getItem('momo_agent_purchases_v1')"), "reset on the first tap"
    pg.get_by_role("button", name="Bấm lần nữa để đặt lại").click()
    pg.wait_for_function("localStorage.getItem('momo_agent_purchases_v1') === null", timeout=5000)
    pg.locator("aside").get_by_text("Chưa có món nào").wait_for(timeout=10000)
    pg.locator("aside").get_by_text("6.500.000đ").filter(visible=True).first.wait_for(timeout=5000)
    assert not errors, errors
    print("rail footer ok")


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
    finance_actions(browser)
    wallet_limits(browser)
    cheaper_scope(browser)
    buy_flow(browser)
    rail_toggle(browser)
    rail_footer(browser)
    browser.close()
