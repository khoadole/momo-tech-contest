"""GET /api/about: the "Minh bạch" page. Why use the bot, where its data comes from, how it decides, what it cannot do,
and where the user's data goes. Computed from the running code and configuration at call time, so the text follows the
thresholds in constants.py and the switches that are on. Calls nothing outside.

Requirement (Khuy, 29/11/2026): "nếu bạn muốn người khác sử dụng sản phẩm của mình bạn phải giải thích được cho họ lý
do sử dụng và các điểm minh bạch".
"""
import os
from collections import Counter

from . import evidence, finance, linkcheck, live, llm, memory, shop
from .retail import config as retail_config
from .retail import catalog, pages, store, websearch
from .constants import (
    LOW_PRICE_ANY, LOW_PRICE_UNOFFICIAL, LOWER_PRICE_NOTE, OTHER_SHOP_SAVING, OTHER_SHOP_TRUST, REVIEW_BAD_AVG, REVIEW_GOOD_AVG,
    REVIEW_MIN_TRUSTED, REVIEW_SAMPLE_GAP, REVIEW_SAMPLE_MIN_RATIO, TRUSTED_SELLER,
)


def _pct(x: float) -> str:
    return f"{round(x * 100)}%"


def _num(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def _dataset() -> dict:
    """What the offline dataset holds: offers per source and the days they were read."""
    offers = shop._offers()
    per_source = Counter(o["source"] for o in offers)
    days = sorted({o["fetched_at"][:10] for o in offers if o.get("fetched_at")})
    n_reviews = sum(len(v) for v in shop._reviews().values())
    review_sources = sorted({o["source"] for o in offers if o.get("id") in shop._reviews()})
    return {
        "products": shop.product_count(),
        "offers": len(offers),
        "per_source": {evidence.source_vi(s): n for s, n in per_source.most_common()},
        "read_on": days,
        "reviews": n_reviews,
        "review_sources": [evidence.source_vi(s) for s in review_sources],
    }


def _rules() -> list[dict]:
    """Every rule that moves a verdict, with its threshold, grouped by step. Who set each rule stays here, not on the
    page (Khoa 02/12): team rules unless marked; "C" = proposed by Claude, approved by Khuy 01/12."""
    return [
        {"step": "Lọc đúng sản phẩm", "items": [
            "Tin bán phải trùng số model, dung lượng, phiên bản (Pro, Max...), tình trạng (mới hay cũ) và nguồn hàng "
            "(chính hãng hay xách tay). Tin khác biến thể được tách riêng, phụ kiện bị loại.",
            f"Tin có giá dưới {_pct(LOW_PRICE_ANY)} giá giữa, hoặc dưới {_pct(LOW_PRICE_UNOFFICIAL)} giá giữa khi không "
            "phải nơi bán chính hãng, bị loại vì hay là hàng giả, cũ hoặc phụ kiện.",
        ]},
        {"step": "So giá", "items": [  # C
            "Chọn nơi rẻ nhất trong nhóm nơi bán đáng tin nhất.",
            f"Giá đọc trên trang của nơi bán được ưu tiên khi chỉ đắt hơn tối đa {_pct(OTHER_SHOP_SAVING)}.",
            f"Tin rẻ hơn từ {_pct(LOWER_PRICE_NOTE)} ở nơi bán kém tin cậy hơn không được chọn nhưng được nêu trong "
            "phần lưu ý.",
        ]},
        {"step": "Độ tin nơi bán", "items": [
            # the "<hãng> Official Store" clause was set by Claude 01/12 (Lazada search pages carry no LazMall badge)
            "Chính hãng: chuỗi hoặc gian hàng chính hãng trong danh sách của bot, có huy hiệu chính hãng của sàn, hoặc "
            "shop mang tên “<hãng> Official Store/Flagship Store” bán đúng hàng của hãng đó (trang tìm kiếm Lazada "
            "không ghi huy hiệu LazMall).",
            f"Uy tín: từ {TRUSTED_SELLER}/100 điểm. Điểm nền 30; ghi hàng chính hãng +15; từ 4,5 sao trên ít nhất 20 "
            "đánh giá +10; giá chỉ thấy qua trang so sánh -10.",
        ]},
        {"step": "Đọc đánh giá", "items": [
            "Chỉ tính đánh giá của tin bán khớp đúng sản phẩm. Đánh giá trùng nguyên văn chỉ tính một lần.",
            "Đánh giá quá ngắn hoặc chủ yếu nói giao hàng, đóng gói, đổi trả được tính nhẹ hơn; đánh giá quảng cáo, "
            "tuyển cộng tác viên, lặp nhiều lần bị bỏ. Điểm được kéo về 4 sao khi còn ít đánh giá.",
            f"Cần ít nhất {REVIEW_MIN_TRUSTED} đánh giá có nội dung mới nói về chất lượng. Dưới {_num(REVIEW_BAD_AVG)} "
            "sao sau khi lọc là “Không nên mua”.",
            # C
            "Bot đọc các trang đánh giá đầu theo thứ tự sắp xếp của sàn, không phải mẫu ngẫu nhiên. Khi điểm thô của "
            f"phần bot đọc lệch từ {_num(REVIEW_SAMPLE_GAP)} sao so với điểm chung của sàn (tính trên ít nhất "
            f"{REVIEW_SAMPLE_MIN_RATIO} lần số đánh giá), hai nguồn không khớp nên bot không kết luận chất lượng.",
        ]},
        {"step": "Kết luận", "items": [
            # C
            "“Mua ngay” chỉ khi mọi bước có bằng chứng: đúng sản phẩm, giá đọc trên trang nơi bán, nơi bán chính hãng "
            f"hoặc uy tín, và từ {_num(REVIEW_GOOD_AVG)} sao trên đủ đánh giá có nội dung. Thiếu bước nào thì “Cần kiểm "
            "thêm” kèm điều còn thiếu.",
            # thresholds: team; "giá đã xác nhận" and the link cases: Claude, approved by Khuy 01/12
            f"“Mua ở chỗ khác” khi link bạn gửi đắt hơn ít nhất {_pct(OTHER_SHOP_SAVING)} so với một nơi bán đáng tin có "
            f"giá đã xác nhận, khi nơi bán trong link dưới {OTHER_SHOP_TRUST}/100 điểm còn nơi kia từ mức đó trở lên, "
            "hoặc khi tin trong link có giá thấp bất thường. Link khác biến thể hay phụ kiện thì bot nói rõ và không so "
            "giá.",
        ]},
        {"step": "Độ tin cậy", "items": [  # C
            "Cao: giá đã xác nhận ở ít nhất 2 nơi bán, nơi bán đáng tin và từ 5 đánh giá có nội dung.",
            "Trung bình: giá đã xác nhận và có ít nhất 2 tin bán hoặc đủ đánh giá.",
            "Còn lại: thấp.",
        ]},
    ]


def _retail_names() -> list[str]:
    cfg = retail_config.load_config()
    return [cfg.site(s).name for s in cfg.enabled_ids()]


def _catalog_note() -> str:
    """How an off-list product is looked up on the trusted retailers (retail/catalog.py)."""
    cfg = retail_config.load_config()
    cat = catalog.catalog()
    names = ", ".join(cfg.site(s).name for s in cfg.enabled_ids() if s in cat)
    when = min(v["read_at"] or "" for v in cat.values())[:10]
    when = f"{when[8:10]}/{when[5:7]}/{when[:4]}" if len(when) == 10 else "?"
    return (f"Với món ngoài danh sách, bot cũng tìm trang của món đó trong danh sách sản phẩm (sitemap) của {names}, "
            f"lưu ngày {when}, rồi mở tối đa {catalog.PAGES_PER_SITE} trang mỗi site để đọc giá theo cùng luật trên. "
            "Bỏ qua trang sửa chữa, linh kiện và phụ kiện. Site không có trang của món đó được ghi rõ trên thẻ.")


# each site's terms, as the page groups them (retail/retailers.json "verdict"); the commercial-use reading for the
# contest entry was Khuy's call, 01/12
TERMS_VI = {"use_for_price": "Không cấm đọc giá công khai",
            "pending_commercial": "Cấm dùng cho mục đích thương mại (nhóm dùng phi thương mại cho bản dự thi)"}


def _terms() -> list[str]:
    """One line per kind of terms, naming the sites read under them."""
    cfg = retail_config.load_config()
    mapped = {m["site"] for rows in pages.page_map().values() for m in rows} | set(catalog.catalog())
    groups: dict[str, list[str]] = {}
    for s in cfg.enabled_ids():
        site = cfg.site(s)
        if s not in mapped:
            continue
        shared = [o.name for o in cfg.same_entity(site) if o.id != s and o.id in cfg.enabled_ids() and o.id not in mapped]
        name = f"{site.name} (dùng chung giá với {', '.join(shared)})" if shared else site.name
        groups.setdefault(TERMS_VI.get(site.verdict, site.verdict_vi or site.verdict), []).append(name)
    return [f"{label}: {', '.join(names)}." for label, names in groups.items()]


def _retail_notes() -> list[str]:
    """What the retailer-page source does and the terms behind each site (retail/retailers.json)."""
    if not pages.enabled():
        return []
    return [
        "Với món trong danh sách đọc sẵn, bot mở lại trang sản phẩm trên trang của các chuỗi bán lẻ mỗi khi bạn hỏi "
        "(lưu 6 giờ) để đọc giá, còn hàng và bảo hành. Bot chỉ nhận giá khi trang ghi đúng biến thể (dung lượng, phiên "
        "bản), giá có hiện trên trang và còn hàng; giá trên trang thay cho giá websosanh của cùng nơi bán.",
        *([_catalog_note()] if catalog.catalog() else []),
        *(_websearch_notes() if websearch.enabled() else []),
        "Bot đọc robots.txt của từng site trước, chỉ mở trang được phép, cách nhau ít nhất 2 giây và dừng khi site chặn.",
        *_terms(),
    ]


def _websearch_notes() -> list[str]:
    """The Claude web search (retail/websearch.py) in three points: how and how often, what is kept, the open search.
    The reviewed seller list is dataset/seller_review (proposed by Claude, not yet reviewed by the team, 01/12)."""
    return [
        "Với món ngoài danh sách, bot còn tìm trên web bằng công cụ tìm kiếm của Claude (Anthropic), chỉ trong các site "
        "chuỗi bán lẻ ở trên, kể cả Thế Giới Di Động và Điện Máy Xanh. Bot chỉ lấy link tới trang bán, không lấy giá "
        f"trong đoạn trích; giá vẫn đọc trên chính trang bán. Tối đa {websearch.MAX_USES} lần tìm cho một câu hỏi và "
        f"{websearch.SEARCHES_PER_HOUR} lần gọi một giờ; phần tìm chạy bằng model {websearch.model()}, tách khỏi model "
        "trò chuyện.",
        "Mỗi lần tìm và mỗi trang đọc được đều lưu vào cơ sở dữ liệu của máy chủ: câu đã tìm thì không tìm lại, trang "
        f"đã đọc trong {store.PAGE_TTL_S // 3600} giờ thì dùng lại; quá hạn thì đọc lại, trang chặn thì hiện kết quả "
        "đã lưu kèm giờ đọc.",
        "Với mỹ phẩm, sức khoẻ, tạp hoá, thời trang ngoài danh sách, bot tìm trên toàn web "
        f"({websearch.OPEN_MAX_USES} lần tìm, xem {websearch.TOP_K} kết quả đầu) nhưng chỉ mở trang của nơi bán đã được "
        "Claude kiểm trước cho đúng nhóm hàng đó (pháp nhân, robots.txt, điều khoản, trang mẫu). Site lạ trong kết quả "
        "không được đọc giá, chỉ ghi lại để kiểm lần sau.",
    ]


def _privacy() -> dict:
    """What leaves the server, and what is kept where, with the running configuration."""
    sent = []
    st = llm.status()
    if st["enabled"]:
        sent.append({"to": f"Anthropic (Claude, mẫu {st['model']})",
                     "what": "Tin nhắn bạn gõ, tên sản phẩm và các dữ kiện code đã tính cho câu trả lời; với "
                             "@taichinh cả các số của hồ sơ mẫu hoặc của Ví của tôi bạn nhập.",
                     "why": "hiểu câu hỏi và viết lời trả lời"})
    if live.enabled():
        sent.append({"to": "Dịch vụ lấy giá của nhóm (máy chủ riêng, mở trang Shopee và Lazada bằng trình duyệt)",
                     "what": "Tên món hoặc link Shopee, Lazada bạn gửi.", "why": "tra giá và đánh giá trên Shopee, Lazada"})
    if pages.enabled():
        sent.append({"to": "Trang của các chuỗi bán lẻ (" + ", ".join(_retail_names()) + ")",
                     "what": "Không gì bạn gõ: máy chủ chỉ mở trang sản phẩm công khai của món bạn hỏi.",
                     "why": "đọc giá, tình trạng còn hàng và bảo hành trên trang của nơi bán"})
    if pages.enabled() and websearch.enabled():
        sent.append({"to": "Anthropic (công cụ tìm web của Claude)",
                     "what": "Tên món bạn hỏi (khi món ngoài danh sách đọc sẵn) kèm tên miền các chuỗi bán lẻ.",
                     "why": "tìm trang bán của món đó trên các chuỗi bán lẻ uy tín"})
    if linkcheck.domain_check.live_reputation_enabled():
        sent.append({"to": "Máy chủ RDAP của đuôi tên miền", "what": "Tên miền của link bạn dán.",
                     "why": "tra tuổi tên miền"})
        if os.environ.get("GOOGLE_SAFE_BROWSING_KEY", "").strip():
            sent.append({"to": "Google Safe Browsing", "what": "Toàn bộ link bạn dán.", "why": "tra trang lừa đảo"})
    return {
        "sent": sent,
        "nothing_sent": None if sent else "Với cấu hình đang chạy, máy chủ không gửi gì bạn gõ ra ngoài.",
        "stored": [
            "Máy chủ giữ bộ nhớ của từng cuộc trò chuyện: món đang xem, link, cách trả tiền, tối đa "
            f"{memory.MAX_RECENT_PRODUCTS} món vừa xem, các mẫu bạn đã bỏ qua, và tóm tắt {memory.MAX_RECENT_TURNS} lượt "
            "chat gần nhất (mỗi câu của bạn cắt còn 140 ký tự). Xoá cuộc trò chuyện trong danh sách cuộc trò chuyện thì "
            "phần này trên máy chủ cũng bị xoá.",
            "Số liệu Ví của tôi và hạn mức từng nhóm bạn tự chỉnh chỉ nằm trong trình duyệt của bạn; được gửi kèm từng "
            "câu hỏi để tính, máy chủ không lưu.",
            "Danh sách chờ nguội lưu trên máy chủ theo trình duyệt (mã ngẫu nhiên) và hồ sơ, tới khi bạn xoá món: món, "
            "ngày lương và lý do (lý do có thể có số của ví).",
            "Trình duyệt của bạn giữ tối đa 20 cuộc trò chuyện gần nhất, không gửi đi đâu.",
            "Máy chủ lưu kết quả tìm và đọc trang của các chuỗi bán lẻ trong một kho riêng: câu tìm (tên món bạn gõ, "
            "không kèm ai hỏi), các link tìm được, giá, tên, còn hàng, điểm đánh giá và giờ đọc của từng trang, và tên "
            "miền các site lạ để kiểm lần sau. Kho này dùng chung cho mọi người hỏi, không gắn với cuộc trò chuyện nào, "
            "và không tự xoá.",
        ],
        "advice": "Đừng gõ họ tên, số điện thoại, địa chỉ hay số tài khoản: bot không cần những thông tin đó.",
    }


def _int(n: int) -> str:
    return f"{n:,}".replace(",", ".")  # 6779 -> 6.779


def _day(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"  # 2026-11-29 -> 29/11/2026


def _sources(ds: dict) -> list[dict]:
    """Where the data comes from, in three groups: read in advance, Shopee/Lazada live, the retailers' own pages."""
    days = ds["read_on"]
    when = (_day(days[0]) if len(days) == 1 else f"{_day(days[0])} đến {_day(days[-1])}") if days else "không rõ"
    stored = [
        f"{_int(ds['offers'])} tin bán của {ds['products']} sản phẩm, đọc ngày {when}; {_int(ds['reviews'])} đánh giá từ "
        f"{', '.join(ds['review_sources']) or 'chưa nguồn nào'}.",
        "Theo nguồn: " + " · ".join(f"{k} {_int(n)}" for k, n in ds["per_source"].items()) + ".",
        "websosanh là trang so sánh giá: giá ở đó chỉ để tham khảo và có thể lệch so với trang của nơi bán, nên bot ghi "
        "“chưa xác nhận” và không dùng nó để nói “Mua ngay”.",
        "Đây là bản đọc sẵn, không phải giá lúc bạn hỏi: mỗi thẻ ghi giờ đọc.",
    ]
    if live.enabled():
        marketplaces = ["Bot hỏi trực tiếp Shopee và Lazada qua dịch vụ lấy giá của nhóm mỗi khi bạn hỏi một món, kể cả "
                        "món ngoài danh sách đọc sẵn.",
                        "Giá Shopee có thể là bản đọc trong 4 giờ trước, Lazada trong 30 phút; sàn chặn thì thẻ ghi rõ "
                        "sàn nào thiếu."]
    else:
        missing = [s for s in ("Shopee", "Lazada") if s not in ds["per_source"]]
        marketplaces = [f"Bản này chưa hỏi trực tiếp {' và '.join(missing)}; thẻ kết quả ghi rõ nguồn nào thiếu."
                        ] if missing else ["Shopee và Lazada chỉ có trong bản đọc sẵn."]
    groups = [{"title": "Dữ liệu đọc sẵn", "items": stored},
              {"title": "Shopee và Lazada (đọc trực tiếp)", "items": marketplaces}]
    if notes := _retail_notes():
        groups.append({"title": "Trang của các chuỗi bán lẻ", "items": notes})
    return groups


def about() -> dict:
    ds = _dataset()
    return {
        "product": ("Trước khi bạn trả tiền, @muasam soi link, so giá nhiều nơi bán, lọc đúng sản phẩm, xem độ tin của "
                    "nơi bán và đọc đánh giá; @taichinh xem món đó có vừa ví bạn lúc này không."),
        "why_use": [
            "Bot cho bạn xem từng bước đã kiểm và bằng chứng của bước đó (nguồn, link, giờ đọc), chứ không chỉ một câu "
            "kết luận.",
            "Thiếu bằng chứng thì bot nói “Cần kiểm thêm” và chỉ rõ thiếu gì, không nói “Mua ngay” cho có.",
            "Mọi con số và kết luận do code tính theo luật công khai; AI chỉ hiểu câu hỏi và viết lời, và lời đó được "
            "code kiểm trước khi gửi.",
            "Không xếp hạng theo tiền quảng cáo hay hoa hồng: thứ tự nơi bán chỉ theo độ tin và giá.",
        ],
        "data": {"groups": _sources(ds)},
        "rules": _rules(),
        "verdicts": [
            {"verdict": "Mua ngay", "meaning": "Đủ bằng chứng ở mọi bước."},
            {"verdict": "Mua ở chỗ khác", "meaning": "Link bạn gửi đắt hơn hoặc kém tin cậy hơn một nơi bán khác."},
            {"verdict": "Cần kiểm thêm", "meaning": "Chưa đủ bằng chứng ở ít nhất một bước; bot nói rõ bước nào."},
            {"verdict": "Không nên mua", "meaning": "Đủ đánh giá có nội dung, điểm sau khi lọc thấp, và khớp với điểm "
                                                    "chung của sàn."},
            {"verdict": "Chưa đủ dữ liệu", "meaning": "Không tìm được tin bán đúng sản phẩm để so."},
            {"verdict": "Chờ đến ngày lương", "meaning": "@taichinh thấy món này chưa vừa ví lúc này."},
        ],
        "limits": [
            *([] if live.enabled() else
              [f"Shopee và Lazada không được hỏi trực tiếp: món ngoài {ds['products']} món đọc sẵn chỉ được tìm trên "
               "trang các chuỗi bán lẻ; không thấy thì bot nói chưa có dữ liệu, không đoán giá."]
              if pages.enabled() and catalog.catalog() else
              [f"Bản này chỉ so được {ds['products']} món đã đọc sẵn; món ngoài danh sách thì bot nói chưa có dữ liệu, "
               "không đoán giá."]),
            "Bot chỉ tư vấn: không có nút thanh toán, bạn tự quyết và tự trả tiền trên trang của nơi bán.",
            "Giá chưa gồm phí ship và mã giảm giá; voucher phụ thuộc tài khoản của bạn nên bot không thấy.",
            "Chưa có lịch sử giá: bot không nói được giảm giá là thật hay ảo, và không khuyên “chờ sale”.",
            "“Chưa thấy dấu hiệu lừa đảo” không có nghĩa là an toàn: soi link chỉ đọc chữ của link, không mở trang.",
            "Độ tin nơi bán dựa trên dấu hiệu bot đọc được (danh sách chính hãng, huy hiệu, số sao), không phải lời bảo "
            "đảm về shop.",
            f"Hồ sơ tài chính là {len(finance.PERSONAS)} hồ sơ mẫu hoặc số bạn tự nhập ở Ví của tôi, không phải tài "
            "khoản MoMo thật của bạn.",
        ],
        "ai": {
            "model": llm.status()["model"],
            "on": llm.status()["enabled"],
            "points": [
                "Hiểu câu bạn hỏi (món gì, hỏi ai, trả sau hay trả góp) và viết lời trả lời từ dữ kiện code đã tính.",
                "Không tính giá, không chọn nơi bán, không ra kết luận.",
                # room._money_ok (both bots), _advisor_text_ok, _finance_text_ok
                "Lời của cả hai bot: câu có số tiền không có trong dữ kiện, hay hứa “đảm bảo chính hãng”, bị thay bằng "
                "câu mẫu.",
                "Lời của @muasam còn bị thay khi nói mạnh hơn kết luận, hoặc khen chất lượng lúc chưa đủ đánh giá.",
                "Lời của @taichinh còn bị thay khi hứa “không ảnh hưởng” lúc có phép kiểm không đạt, hoặc khuyên chốt "
                "đơn khi @muasam chưa nói “Mua ngay”.",
            ],
        },
        "privacy": _privacy(),
    }
