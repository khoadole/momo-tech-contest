"""Evidence trail of one shopping answer: every check the bot ran, what it found, and what the next step may rely on.

The trail is how @muasam shows its work. Each step is a plain dict (it goes to the UI and into JSON as is):
    key       which check: product, link, sources, match, price, seller, reviews, verdict
    title     the check's name for the user
    status    pass - enough evidence for what the later steps rely on
              warn - the check ran, but the evidence is weaker (e.g. a price seen only on a comparison site)
              fail - no usable evidence: every later step is skipped and the verdict is "Chưa đủ dữ liệu"
              skip - did not run (an earlier step failed, or it does not apply, e.g. no link in the message)
    summary   one line saying what was found
    evidence  items the user can check: label, value, and when known the source, the link and the time it was read
    rule      the rule the step applied, thresholds included
Code fills every field. The LLM never writes or edits a step; it only gets the steps' summaries to phrase the reply.
"""
import statistics
from datetime import datetime

from .constants import (
    LOW_PRICE_ANY, LOW_PRICE_UNOFFICIAL, REVIEW_BAD_AVG, REVIEW_GOOD_AVG, REVIEW_MIN_TRUSTED, REVIEW_SAMPLE_GAP,
    TRUSTED_SELLER,
)

ORDER = ("product", "link", "sources", "match", "price", "seller", "reviews", "verdict")
TITLES = {
    "product": "Hiểu món bạn hỏi",
    "link": "Soi link bạn gửi",
    "sources": "Thu thập tin bán",
    "match": "Lọc đúng sản phẩm",
    "price": "So giá",
    "seller": "Độ tin nơi bán",
    "reviews": "Đọc đánh giá",
    "verdict": "Kết luận",
}
SOURCE_VI = {"tiki": "Tiki", "nguyenkim": "Nguyễn Kim", "websosanh": "websosanh", "shopee": "Shopee", "lazada": "Lazada",
             # retailer product pages (retail/pages.py, 01/12): "retail" is the source as a whole, the rest one site each
             "retail": "Trang các chuỗi bán lẻ", "cellphones": "CellphoneS", "fptshop": "FPT Shop",
             "dienmayxanh": "Điện Máy Xanh", "thegioididong": "Thế Giới Di Động", "viettelstore": "Viettel Store",
             "hoanghamobile": "Hoàng Hà Mobile", "phongvu": "Phong Vũ", "mediamart": "MediaMart"}
# what reading one retailer page gave (retail/pages.read_page and fetch.PoliteFetcher statuses)
RETAIL_PAGE_VI = {"ok": "đọc được giá", "variant_unclear": "trang không ghi giá riêng cho đúng biến thể này",
                  "out_of_stock": "hết hàng", "no_price": "trang không ghi giá", "no_product": "không thấy sản phẩm",
                  "timeout": "quá thời gian chờ", "busy": "chưa tới lượt đọc", "locked": "tạm ngừng đọc site này",
                  "challenge": "site đòi xác minh, bot dừng", "network": "lỗi mạng",
                  # off-list products (retail/catalog.py, 01/12): the saved link list of the site has no such page
                  "no_page": "không có trang bán mẫu này", "http_404": "trang không còn",
                  "blocked_robots": "site không cho bot đọc trang này", "budget": "hết lượt đọc trong câu này",
                  "daily_cap": "hết lượt đọc trong ngày"}
# Source statuses written by shop.crawl (dataset) and by momo-price-service (docs/USAGE.md section 5 of that repo).
SOURCE_STATUS_VI = {
    "ok": "đã đọc",
    "no_data": "chưa có dữ liệu cho món này",
    "stale": "dùng bản đọc trước đó",
    "paused": "đang tạm dừng",
    "captcha": "bị chặn bằng captcha",
    "blocked": "bị chặn",
    "login_required": "đòi đăng nhập",
    "empty": "không thấy tin bán",
    "timeout": "quá thời gian chờ",
    "rate_limited": "chạm giới hạn số lần đọc",
    "disabled": "đang tắt",
    "error": "lỗi khi đọc",
    "blocked_use_reference_price": "không đọc trực tiếp được",
    "blocked_captcha": "bị chặn bằng captcha",
    "no_sellers": "chưa có nơi bán nào được kiểm cho nhóm hàng này",
}


def vnd(x) -> str:
    return f"{int(x):,}đ".replace(",", ".")


def star(x) -> str:
    """4.68 -> "4,7★" (Vietnamese decimal comma, one decimal)."""
    return f"{float(x):.1f}".replace(".", ",") + "★"


def source_vi(source: str | None) -> str:
    if source and source not in SOURCE_VI:  # a seller reviewed offline for the open web search (01/12): its name
        from .retail import sellers
        site = sellers.fetch_config().site(source)
        if site is not None and site.name:
            return site.name
    return SOURCE_VI.get(source or "", source or "nguồn không rõ")


def source_gap_vi(src: str, info: dict) -> str | None:
    """Why one source gave no priced listing, in words ("Lazada đang tạm dừng, chưa so được giá ở đó"); None when it
    gave some, or was not asked (status "disabled", e.g. Lazada for a Shopee link). Shared by the card's caveats, the
    not-found reply and the facts Claude phrases from: before 01/12 a paused or blocked site reached the user as
    "không có tin bán" in 7 of the 9 real retest answers."""
    st, n, name = info.get("status"), info.get("n") or 0, source_vi(src)
    if st == "disabled" or (st in ("ok", "stale") and n):
        return None
    if st == "ok" and info.get("unpriced"):
        return f"{name} đọc được {info['unpriced']} tin nhưng không thấy giá"
    if st in ("ok", "empty"):
        return f"{name} không có tin bán món này"
    if st == "no_data":
        return f"{name} chưa có dữ liệu cho món này"
    return f"{name} {SOURCE_STATUS_VI.get(st, st)}, chưa so được giá ở đó"


def _hhmm_ddmm(at: str | None) -> str:
    """"2026-12-01T18:00:00" -> "18:00 01/12"; the text as it is when it is not a timestamp."""
    try:
        return datetime.fromisoformat(str(at)).strftime("%H:%M %d/%m")
    except ValueError:
        return str(at or "không rõ")


def websearch_vi(w: dict | None) -> str | None:
    """What the Claude web search for trusted retailer pages gave (retail/websearch.py, Khuy 01/12); None when off."""
    if not w or w.get("status") == "disabled":
        return None
    st, n = w.get("status"), w.get("links") or 0
    # a search loaded from the database (retail/store.py, Khuy 01/12) says when it was made
    when = f" (kết quả tìm đã lưu lúc {_hhmm_ddmm(w.get('searched_at'))})" if st == "stored" else ""
    if st in ("ok", "cached", "stored") and "kept" in w:  # the open search kept on reviewed sellers (01/12)
        r, k = w.get("results") or 0, w.get("kept") or 0
        return (f"tìm trên web: {r} kết quả, giữ {k} trang của nơi bán đã kiểm cho nhóm hàng này" if k
                else f"tìm trên web: {r} kết quả, chưa có trang nào của nơi bán đã kiểm cho nhóm hàng này") + when
    if st in ("ok", "cached", "stored"):
        return (f"tìm trên web: {n} trang của các chuỗi bán lẻ" if n
                else "tìm trên web: không thấy trang nào của các chuỗi bán lẻ") + when
    return {"rate_limited": "đã chạm giới hạn số lần tìm web trong giờ, chưa tìm thêm",
            "error": "tìm trên web bị lỗi, chưa tìm thêm được"}.get(st, f"tìm trên web: {st}")


def retail_checked_vi(info: dict | None) -> str | None:
    """What each trusted retailer's page said for this product ("CellphoneS (hết hàng), FPT Shop (không có trang bán
    mẫu này)"); None when that source did not run. Used by the card's reason and the not-found reply."""
    sites = (info or {}).get("sites") or {}
    if not sites:
        return None
    return ", ".join(f"{source_vi(s)} ({RETAIL_PAGE_VI.get(st.split(' ')[0], st)})" for s, st in sites.items())


def ev(label: str, value: str, source: str | None = None, url: str | None = None, as_of: str | None = None) -> dict:
    """One evidence item; empty fields are left out so the UI shows only what is known."""
    item = {"label": label, "value": value}
    for k, v in (("source", source), ("url", url), ("as_of", as_of)):
        if v:
            item[k] = v
    return item


def step(key: str, status: str, summary: str, evidence: list[dict] | None = None, rule: str | None = None) -> dict:
    assert status in ("pass", "warn", "fail", "skip"), status
    return {"key": key, "title": TITLES[key], "status": status, "summary": summary, "evidence": evidence or [],
            **({"rule": rule} if rule else {})}


def skipped(key: str, why: str) -> dict:
    return step(key, "skip", why)


def skip_after(steps: list[dict], failed_key: str) -> None:
    """Mark every check after `failed_key` (up to, not including, the verdict) as not run."""
    done = {s["key"] for s in steps}
    for key in ORDER[ORDER.index(failed_key) + 1:-1]:
        if key not in done:
            steps.append(skipped(key, f"Không chạy vì bước “{TITLES[failed_key]}” chưa có bằng chứng."))


# ---------- steps built in room.py (they need the chat message) ----------

def product_step(product_text: str, query: str, from_link: bool, listing: dict | None = None,
                 guessed_model: bool = False) -> dict:
    """What the bot understood the user asked about, and how it got there.

    guessed_model: the user named a brand and a type but no model number, and the bot took the one such product in its
    data ("nồi chiên philips" -> "noi chien khong dau philips hd9252"). Shown as warn, so the trail never claims the
    model came from the user."""
    how = "từ link bạn gửi" if from_link else "từ tên bạn gõ"
    items = [ev("Bạn gửi", product_text[:160]), ev("Bot hiểu là", query)]
    rule = ("Số model, dung lượng và phiên bản (Pro, Max, Plus...) phải khớp; thiếu số model thì bot hỏi lại chứ không "
            "đoán.")
    if guessed_model and not from_link:
        rule = ("Số model, dung lượng và phiên bản (Pro, Max, Plus...) phải khớp. Bạn chưa gõ số model: bot lấy mẫu cùng "
                "hãng, cùng loại có trong dữ liệu và báo ra đây.")
        return step("product", "warn", f"Bạn chưa nói số model; bot đang xem mẫu “{query}”. Nếu không phải mẫu bạn "
                    "định mua, gõ tên kèm số model.", items, rule)
    if listing:
        items.append(ev("Tin bán trong link", listing["name"], listing.get("source"), listing.get("url"),
                        listing.get("fetched_at")))
    elif from_link:  # the slug named a known product, but this listing itself (shop, price) was never read
        items.append(ev("Tin bán trong link", "chưa có trong dữ liệu của bot: chưa đọc được shop và giá của link này"))
        return step("product", "warn", f"Hiểu là “{query}” từ chữ trong link, nhưng chưa đọc được chính tin bán "
                    "trong link.", items, rule)
    return step("product", "pass", f"Hiểu là “{query}” ({how}).", items, rule)


def link_step(report, host: str | None = None) -> dict:
    """Result of linkcheck on the link in the message (a red link never reaches here: the turn stops there)."""
    if report is None:
        return skipped("link", "Tin nhắn không có link.")
    status = {"clear": "pass", "yellow": "warn", "unknown": "warn"}.get(report.level, "fail")
    signals = [s for s in report.signals if s.level in ("red", "yellow")]
    if status == "pass":
        summary = "Chưa thấy dấu hiệu lừa đảo trong chữ của link (không có nghĩa là chắc chắn an toàn)."
    elif report.level == "unknown":
        summary = "Chưa đọc được link để soi."
    else:
        summary = signals[0].message_vi if signals else "Link có điểm cần cẩn thận."
    items = [ev("Tên miền", host)] if host else []
    for s in signals[:3]:
        items.append(ev("Dấu hiệu", s.message_vi + (f" ({s.evidence})" if s.evidence else ""),
                        url=s.source if s.source.startswith("http") else None))
    return step("link", status, summary, items,
                "Chỉ đọc chữ của link (tên miền nhái sàn, ký tự trông giống, link rút gọn, http, địa chỉ IP, dấu @), "
                "không mở link.")


# ---------- steps built in shop.recommend ----------

def sources_step(data: dict) -> dict:
    """Which sources gave offers for this product, which did not, and when the data was read."""
    items, ok_names = [], []
    for src, info in data.get("sources", {}).items():
        status = info.get("status", "?")
        n = info.get("n")
        label = SOURCE_STATUS_VI.get(status, status)
        if src == "retail" and info.get("sites"):  # one line per retailer page read for this product
            if n:
                ok_names.append(f"{source_vi(src)} {n}")
            value = "; ".join(f"{source_vi(s)}: {RETAIL_PAGE_VI.get(st.split(' ')[0], st.split(' ')[0])}"
                              f"{st[len(st.split(' ')[0]):]}" for s, st in info["sites"].items())
            if w := websearch_vi(info.get("web_search")):
                value += f" ({w})"
        elif src == "retail" and info.get("mode") == "open" and status == "ok":  # open search, no page was read
            value = websearch_vi(info.get("web_search")) or "đã tìm trên web, chưa đọc được trang nào"
        elif status in ("ok", "stale") and n:
            ok_names.append(f"{source_vi(src)} {n}")
            value = f"{n} tin bán" + (f" ({label})" if status != "ok" else "")
        elif status == "ok" and info.get("unpriced"):
            value = f"đọc được {info['unpriced']} tin nhưng không thấy giá"
        elif status == "ok":
            value = "đã tìm, không có tin bán món này"
        else:
            value = label
        items.append(ev(source_vi(src), value, src, as_of=info.get("stale_from")))
    when = data.get("fetched_at")
    if when:
        items.append(ev("Giờ đọc dữ liệu", when[:16].replace("T", " ")))
    n_offers = len(data.get("offers", []))
    if not n_offers:
        return step("sources", "fail", "Chưa nguồn nào có tin bán cho món này.", items,
                    "Cần ít nhất 1 tin bán có giá mới đi tiếp.")
    return step("sources", "pass", f"{n_offers} tin bán từ {', '.join(ok_names) or 'các nguồn'}.", items,
                "Cần ít nhất 1 tin bán có giá mới đi tiếp.")


def match_step(query: str, rows: list[dict], same: list[dict], junk: list[dict]) -> dict:
    """How many listings are the exact product, and why the others were set aside."""
    variant = [r for r in rows if r["match"] == "VARIANT"]
    other = [r for r in rows if r["match"] == "DIFFERENT"]
    items = [ev("Khớp đúng sản phẩm", f"{len(same)} tin")]
    if variant:
        items.append(ev("Khác biến thể (cũ, xách tay, khác dung lượng)", f"{len(variant)} tin, đã tách ra"))
    if other:
        items.append(ev("Khác sản phẩm hoặc phụ kiện", f"{len(other)} tin, đã loại"))
    for r in sorted(junk, key=lambda r: r["price"])[:2]:
        why = ("Cùng shop với tin giá thấp bất thường, đã loại" if (r.get("price_flag") or "").startswith("cùng shop")
               else "Giá thấp bất thường, đã loại")
        items.append(ev(why, f"{vnd(r['price'])} · {r['seller']}", r.get("source"), r.get("url")))
    n_shop = sum(1 for r in junk if (r.get("price_flag") or "").startswith("cùng shop"))
    if n_shop:
        items.append(ev("Cùng shop với tin giá thấp bất thường", f"{n_shop} tin, đã loại (shop đó không được tin cho "
                        "món này)"))
    rule = (f"Tin bán phải trùng số model, dung lượng, phiên bản, tình trạng (mới/cũ) và nguồn hàng (chính hãng/xách "
            f"tay). Tin có giá dưới {round(LOW_PRICE_ANY * 100)}% giá giữa, hoặc dưới {round(LOW_PRICE_UNOFFICIAL * 100)}% "
            f"giá giữa khi không phải nơi bán chính hãng, bị loại vì hay là hàng giả, cũ hoặc phụ kiện.")
    if not same:
        why = "chỉ còn tin giá thấp bất thường" if junk else "không tin nào khớp đúng sản phẩm và biến thể"
        return step("match", "fail", f"Không đủ bằng chứng là cùng sản phẩm: {why}.", items, rule)
    return step("match", "pass", f"{len(same)} tin bán khớp đúng “{query}”; "
                f"{len(rows) - len(same)} tin khác đã được tách hoặc loại.", items, rule)


def parse_time(t) -> "datetime | None":
    try:
        return datetime.fromisoformat(str(t)[:19])
    except ValueError:
        return None


def unconfirmed(o: dict) -> bool:
    """A price not seen on the seller's own page lately: via a comparison site, or read long before the freshest."""
    return bool(o.get("price_is_reference") or o.get("price_stale"))


def price_read_vi(o: dict) -> str:
    """Where a price was read, in words. A Shopee/Lazada search card is not the listing's own page: before 01/12 the
    trail said "trên trang của nơi bán" for those too (real retest, máy giặt LG FV1409S4M1)."""
    if o.get("price_stale") and not o.get("price_is_reference"):
        t = parse_time(o.get("fetched_at"))
        return f"đọc lúc {t:%H:%M %d/%m}, chưa đọc lại"
    if o.get("price_is_reference"):
        return f"qua trang so sánh {source_vi(o.get('source'))}, chưa thấy trên trang của nơi bán"
    if o.get("price_from") == "search_card":
        return f"trên trang tìm kiếm của {source_vi(o.get('source'))}, bot chưa mở trang sản phẩm"
    if o.get("price_from") == "retailer_page":
        return f"trên trang sản phẩm của {source_vi(o.get('source'))}, bot vừa mở lúc bạn hỏi"
    if o.get("price_from") == "retailer_page_earlier":
        return (f"trên trang sản phẩm của {source_vi(o.get('source'))} lúc "
                f"{str(o.get('fetched_at') or '')[:16].replace('T', ' ')} (lúc bạn hỏi chưa đọc lại được)")
    return "trên trang của nơi bán"


ONE_SELLER = "Chỉ thấy 1 nơi bán khớp đúng sản phẩm, chưa đối chiếu được giá với nơi khác."


def seller_count(same: list[dict]) -> int:
    """Distinct sellers among matched offers; unnamed shops count by link (they are not one seller)."""
    return len({r.get("url") if r["seller"].startswith("shop chưa rõ tên") else r["seller"] for r in same})


def price_step(best: dict, same: list[dict], other: dict | None, group: str | None = None,
               lower: dict | None = None, lower_group: str | None = None) -> dict:
    """Best price among matched offers, the middle price, and where the price was read.

    `other`: when the chosen price is unconfirmed, the cheapest confirmed one in the same seller group (a fallback the
    user can rely on); when the chosen price is confirmed, a cheaper unconfirmed one (worth a look, not relied on).
    `group`: that seller group in words ("nơi bán chính hãng"). `lower`: a cheaper confirmed price at a less trusted
    seller (`lower_group`), shown so "thấp nhất trong nhóm" is never read as "thấp nhất"."""
    med = statistics.median(r["price"] for r in same)
    prices = sorted(r["price"] for r in same)
    sellers = seller_count(same)
    confirmed = not unconfirmed(best)
    items = [
        ev("Giá chọn", f"{vnd(best['price'])} tại {best['seller']} · {(best.get('name') or '')[:70]}",
           best.get("source"), best.get("url"), best.get("fetched_at")),  # the listing's name shows the variant
        ev("Khoảng giá của tin bán đúng sản phẩm", f"{vnd(prices[0])} đến {vnd(prices[-1])}, giá giữa {vnd(med)} "
           f"({len(same)} tin, {sellers} nơi bán)"),
        ev("Cách đọc giá", price_read_vi(best)),
    ]
    if other is not None and unconfirmed(other):
        stale = other.get("price_stale") and not other.get("price_is_reference")
        items.append(ev("Có nơi báo rẻ hơn, chưa đọc lại" if stale else "Có nơi báo rẻ hơn, chưa xác nhận",
                        f"{vnd(other['price'])} tại {other['seller']}"
                        + (f" ({price_read_vi(other)})" if stale else ""), other.get("source"), other.get("url")))
    elif other is not None:
        items.append(ev(f"Giá đã xác nhận thấp nhất trong nhóm {group or 'nơi bán này'}",
                        f"{vnd(other['price'])} tại {other['seller']}", other.get("source"), other.get("url"),
                        other.get("fetched_at")))
    if lower is not None:
        items.append(ev(f"Giá đã xác nhận rẻ hơn ở {lower_group or 'nơi bán kém tin cậy hơn'}, không chọn",
                        f"{vnd(lower['price'])} tại {lower['seller']}", lower.get("source"), lower.get("url"),
                        lower.get("fetched_at")))
    diff = (best["price"] - med) / med if med else 0
    where = "ngang giá giữa" if abs(diff) < 0.01 else (f"thấp hơn giá giữa {round(-diff * 100)}%" if diff < 0 else
                                                       f"cao hơn giá giữa {round(diff * 100)}%")
    rule = ("Chọn trong nhóm nơi bán đáng tin nhất (chính hãng, rồi uy tín) nơi rẻ nhất; giá đọc trên trang của nơi "
            "bán được ưu tiên khi chỉ đắt hơn tối đa 3%. Giá chưa gồm phí ship và mã giảm giá.")
    if best.get("price_stale") and not best.get("price_is_reference"):
        return step("price", "warn", f"{vnd(best['price'])} ({where}), nhưng giá {price_read_vi(best)}.", items, rule)
    if not confirmed:
        return step("price", "warn", f"{vnd(best['price'])} ({where}), nhưng giá chỉ thấy qua trang so sánh.", items, rule)
    if sellers < 2:
        return step("price", "warn", f"{vnd(best['price'])} tại {best['seller']}. {ONE_SELLER}", items, rule)
    card_note = "; giá đọc trên trang tìm kiếm, chưa mở trang sản phẩm" if best.get("price_from") == "search_card" else ""
    return step("price", "pass", f"{vnd(best['price'])} tại {best['seller']}, {where}{card_note}.", items, rule)


def seller_step(best: dict, reasons: list[str], tier: int, red_flags: list[dict] | None = None) -> dict:
    """Why the chosen seller can (or cannot yet) be trusted, its warranty when the bot could read one, and buyers'
    complaints about fake, used or no-warranty goods at this seller (`red_flags`, quotes)."""
    label = {2: "nơi bán chính hãng", 1: "nơi bán uy tín", 0: "nơi bán chưa xác minh"}[tier]
    items = [ev("Nơi bán", best["seller"], best.get("source"), best.get("url")),
             ev("Mức tin cậy", f"{label} (điểm {best['trust']}/100)")]
    items += [ev("Căn cứ", r) for r in reasons]
    w = best.get("warranty")
    items.append(ev("Bảo hành", f"{w['text']} ({w['from']})", w.get("source"), w.get("url")) if w else
                 ev("Bảo hành", "bot chưa đọc được thông tin bảo hành của tin này"))
    for c in (red_flags or [])[:2]:
        items.append(ev(f"Người mua chê {c['rating']}★ (hàng giả, cũ hoặc bảo hành)", c["quote"], c.get("source")))
    rule = (f"Chính hãng: chuỗi hoặc gian hàng chính hãng có trong danh sách của bot, hoặc sàn gắn huy hiệu chính hãng. "
            f"Uy tín: từ {TRUSTED_SELLER}/100 điểm (nền 30, sàn ghi hàng chính hãng +15, từ 4,5 sao trên ít nhất 20 "
            "đánh giá +10, giá chỉ thấy qua trang so sánh -10). Đây là các dấu hiệu bot đọc được, không phải lời bảo "
            "đảm về shop. Có đánh giá từ 3★ trở xuống nói hàng giả, hàng cũ hoặc thiếu bảo hành ở nơi bán này thì không "
            "nói “Mua ngay”. Bảo hành chỉ được ghi ra để bạn xem.")
    note = (f" Lưu ý: {len(red_flags)} đánh giá từ 3★ trở xuống nói hàng giả, hàng cũ hoặc thiếu bảo hành ở nơi bán này."
            if red_flags else "")
    if tier == 0 or red_flags:  # complaints at this seller block "Mua ngay" (Khuy 01/12), so the step is not a pass
        return step("seller", "warn", f"{best['seller']} là {label}.{note}", items, rule)
    return step("seller", "pass", f"{best['seller']} là {label}.{note}", items, rule)


def reviews_step(rv: dict, n_listings: int, n_dropped: int, platform: tuple[float, int] | None = None,
                 sample_off: bool = False, read_from: dict | None = None) -> dict:
    """Quality evidence: only reviews of the matched listings count; too few reviews with content, or a sample that
    disagrees with the platform-wide rating -> no quality claim.

    n_listings: matched listings on the sites whose reviews the bot reads (Tiki, Shopee, Lazada); read_from: per site,
    reviews read and matched listings, so "no review" is never read as "nobody reviewed it"."""
    items = [ev("Đánh giá của các tin bán đúng sản phẩm", f"{rv.get('n', 0)} đánh giá trên {n_listings} tin bán ở "
                "Tiki, Shopee, Lazada")]
    if read_from is not None:
        where = "; ".join(f"{source_vi(s)}: {v['reviews']} đánh giá, {v['listings']} tin khớp" for s, v in read_from.items())
        items.append(ev("Nguồn đánh giá bot đọc", (where or "không tin khớp nào ở Tiki, Shopee, Lazada") +
                        ". Bot không đọc đánh giá ở websosanh, Nguyễn Kim và trang của các chuỗi bán lẻ."))
    if platform:
        items.append(ev("Điểm chung trên sàn của các tin này", f"{star(platform[0])} trên {platform[1]} đánh giá"))
    if n_dropped:
        items.append(ev("Bỏ qua", f"{n_dropped} đánh giá của tin bán khác biến thể, phụ kiện hoặc giá bất thường"))
    # plain words for the user, and true to shop.review_label: LOW_INFO is also a very short review (Khoa 01/12)
    rule = ("Chỉ đọc đánh giá của đúng sản phẩm này, không tính phụ kiện hay bản khác. Câu quá ngắn, hoặc chủ yếu nói "
            "giao hàng, đóng gói, đổi trả, được tính nhẹ hơn; câu quảng cáo, tuyển cộng tác viên hoặc lặp y hệt bị bỏ. "
            "Nhãn dưới từng đánh giá cho biết câu đó được tính thế nào. Cần ít nhất "
            f"{REVIEW_MIN_TRUSTED} đánh giá có nội dung mới nói về chất lượng: từ {star(REVIEW_GOOD_AVG)} là tốt, dưới "
            f"{star(REVIEW_BAD_AVG)} là không nên mua. Bot chỉ đọc vài trang đánh giá đầu của sàn; nếu điểm đọc được "
            f"lệch từ {str(REVIEW_SAMPLE_GAP).replace('.', ',')}★ so với điểm sàn công bố thì bot không kết luận.")
    if not rv.get("n"):
        return step("reviews", "warn", "Bot chưa đọc được đánh giá nào của tin bán đúng sản phẩm (bot chỉ đọc đánh giá ở "
                    "Tiki, Shopee, Lazada), nên chưa nói gì về chất lượng.", items, rule)
    labels = rv.get("labels", {})
    items.append(ev("Có nội dung / ít nội dung / khả nghi",
                    f"{labels.get('TRUSTED_INFORMATIVE', 0)} / {labels.get('LOW_INFO', 0)} / {labels.get('SUSPICIOUS', 0)}"))
    if rv.get("weighted_avg") is not None:
        items.append(ev("Điểm", f"{star(rv['raw_avg'])} thô, {star(rv['weighted_avg'])} sau khi lọc"))
    for c in rv.get("complaints", [])[:2]:
        items.append(ev(f"Chê {c['rating']}★", c["quote"], c.get("source")))
    for p in rv.get("praise", [])[:1]:
        items.append(ev(f"Khen {p['rating']}★", p["quote"], p.get("source")))
    trusted = rv.get("trusted_n", 0)
    if sample_off:
        return step("reviews", "warn", f"{rv['n']} đánh giá bot đọc cho {star(rv['raw_avg'])} thô, lệch xa điểm chung "
                    f"của sàn {star(platform[0])} trên {platform[1]} đánh giá: hai nguồn không khớp nên chưa kết luận "
                    "chất lượng.", items, rule)
    if trusted < REVIEW_MIN_TRUSTED:
        return step("reviews", "warn", f"Mới có {trusted}/{REVIEW_MIN_TRUSTED} đánh giá có nội dung, chưa đủ để kết "
                    "luận chất lượng.", items, rule)
    avg = rv["weighted_avg"]
    if avg < REVIEW_BAD_AVG:
        return step("reviews", "fail", f"{trusted} đánh giá có nội dung, điểm sau khi lọc chỉ {star(avg)}.", items, rule)
    if avg < REVIEW_GOOD_AVG:
        return step("reviews", "warn", f"{trusted} đánh giá có nội dung, điểm sau khi lọc {star(avg)}: tạm được, chưa "
                    "tốt.", items, rule)
    return step("reviews", "pass", f"{trusted} đánh giá có nội dung, điểm sau khi lọc {star(avg)}.", items, rule)


def verdict_step(verdict_vi: str, confidence: str | None, basis: list[str], missing: list[str]) -> dict:
    """The conclusion, which evidence it rests on, and which evidence is still missing. `confidence` None: not enough
    data to grade one ("Chưa đủ dữ liệu" is its own state, never "thấp")."""
    items = [ev("Dựa trên", b) for b in basis] + [ev("Còn thiếu", m) for m in missing]
    status = "pass" if not missing else "warn"
    summary = f"{verdict_vi}." if confidence is None else f"{verdict_vi} (độ tin cậy {confidence})."
    return step("verdict", status, summary, items,
                "“Mua ngay” chỉ khi mọi bước đều có bằng chứng: đúng sản phẩm, giá đọc trên trang nơi bán, nơi bán "
                "đáng tin và đủ đánh giá tốt. Thiếu bước nào thì bot nói “Cần kiểm thêm” và ghi rõ thiếu gì.")


def short(steps: list[dict]) -> list[dict]:
    """Compact form for the LLM: title, status, summary only (no quotes, no URLs)."""
    return [{"check": s["title"], "status": s["status"], "found": s["summary"]} for s in steps]
