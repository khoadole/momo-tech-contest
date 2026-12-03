"""Browser e2e: persona switch (wallet modal), example prompt, evidence trail, Minh bạch panel, @mention menu,
private finance reply.
Usage: APP_URL=http://127.0.0.1:3200 [CHROME_PATH=...] uv run --no-project --with playwright==1.65.2 python web/e2e/flow.py <out_dir>"""
import os
import sys

from playwright.sync_api import sync_playwright

out, url = sys.argv[1], os.environ.get("APP_URL", "http://127.0.0.1:3200")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
    for name, vp in (("desktop", {"width": 1280, "height": 900}), ("mobile", {"width": 390, "height": 844})):
        pg = b.new_page(viewport=vp)
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(url + "/", wait_until="domcontentloaded")
        pg.wait_for_function("document.querySelectorAll('main li button').length > 0")
        pg.screenshot(path=f"{out}/{name}-empty.png", full_page=True)

        # persona lives in the wallet modal since 30/11 (commit 1cce903); before, it was a radio list on the page
        wallet = pg.get_by_role("button", name="Mở ví mô phỏng").or_(pg.get_by_role("button", name="Đổi hồ sơ"))
        wallet.filter(visible=True).first.click()  # phone: pill with aria-label; desktop: the wallet card
        pg.get_by_role("radio", name="Sinh viên năm 3", exact=False).click()
        pg.get_by_role("dialog").get_by_role("button", name="Đóng").click()

        pg.get_by_role("button", name="Kiểm tra giá & review iPhone 15 128GB").click()  # a scenario card (03/12)
        pg.locator("summary", has_text="Chi tiết").first.wait_for(timeout=60000)  # the card's details, folded (02/12)
        pg.locator("summary", has_text="Chi tiết").first.click()
        pg.get_by_text("Bước đã kiểm").first.click()  # the evidence trail of the decision card
        pg.get_by_text("Xem bằng chứng").nth(3).click()  # the price step's evidence and rule
        pg.get_by_text("Bước đã kiểm").first.scroll_into_view_if_needed()
        pg.screenshot(path=f"{out}/{name}-trail.png")
        pg.get_by_role("button", name="Minh bạch").click()
        pg.wait_for_selector("text=Ý nghĩa 6 nhãn kết luận", timeout=30000)
        pg.get_by_role("tab", name="Cách bot quyết định").click()  # one tab at a time (02/12)
        pg.wait_for_selector("text=Bot quyết định thế nào")
        pg.screenshot(path=f"{out}/{name}-minh-bach.png")
        pg.get_by_role("dialog").get_by_role("button", name="Đóng").click()

        box = pg.get_by_label("Tin nhắn")
        box.fill("")
        box.press_sequentially("@tai")
        pg.wait_for_selector("[role=listbox]")
        box.press("Enter")
        assert box.input_value().startswith("@taichinh "), box.input_value()
        box.press_sequentially("nếu trả sau thì sao?")
        assert box.input_value() == "@taichinh nếu trả sau thì sao?", box.input_value()
        private = "document.body.innerText.split('chỉ mình bạn thấy').length"
        before = pg.evaluate(private)
        pg.get_by_role("button", name="Gửi").click()
        pg.wait_for_function(f"{private} > {before}", timeout=60000)  # a new private @taichinh reply arrived
        # only the message list scrolls; the page itself never does
        assert pg.evaluate("document.scrollingElement.scrollHeight <= innerHeight + 1"), "page scrolls"
        assert pg.evaluate("[...document.querySelectorAll('main div')].some(d => d.scrollHeight > d.clientHeight + 10 && getComputedStyle(d).overflowY === 'auto')")
        box.fill("hello")
        pg.get_by_role("button", name="Gửi").click()
        pg.wait_for_selector("text=Chào bạn", timeout=60000)
        pg.screenshot(path=f"{out}/{name}.png")
        assert not errors, errors
        print(name, "ok")
    b.close()
