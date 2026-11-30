"""Browser e2e: persona switch, example prompt, @mention menu, private finance reply.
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
        pg.wait_for_function("document.querySelectorAll('[role=radio]').length >= 3 && document.querySelectorAll('main li button').length > 0")
        pg.screenshot(path=f"{out}/{name}-empty.png", full_page=True)
        if name == "mobile":
            pg.get_by_role("button", name="Ví", exact=False).first.click()  # the wallet rail is folded on phones
        pg.get_by_role("radio", name="Sinh viên năm 3 (TP.HCM)").click()
        pg.get_by_role("button", name="iphone 15 128gb").click()
        pg.wait_for_selector("text=Nơi nên mua", timeout=60000)

        box = pg.get_by_label("Tin nhắn")
        box.fill("")
        box.press_sequentially("@tai")
        pg.wait_for_selector("[role=listbox]")
        box.press("Enter")
        assert box.input_value().startswith("@taichinh "), box.input_value()
        box.press_sequentially("nếu trả sau thì sao?")
        assert box.input_value() == "@taichinh nếu trả sau thì sao?", box.input_value()
        pg.get_by_role("button", name="Gửi").click()
        pg.wait_for_function("document.body.innerText.split('chỉ mình bạn thấy').length >= 4", timeout=60000)
        # only the message list scrolls; the page itself never does
        assert pg.evaluate("document.scrollingElement.scrollHeight <= innerHeight + 1"), "page scrolls"
        assert pg.evaluate("[...document.querySelectorAll('main div')].some(d => d.scrollHeight > d.clientHeight + 10 && getComputedStyle(d).overflowY === 'auto')")
        box.fill("hello")
        pg.get_by_role("button", name="Gửi").click()
        pg.wait_for_selector("text=Chào bạn", timeout=60000)
        pg.locator("summary").first.click()
        pg.screenshot(path=f"{out}/{name}.png")
        assert not errors, errors
        print(name, "ok")
    b.close()
