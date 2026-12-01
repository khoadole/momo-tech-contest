"""GET /api/about: the "Minh bạch" page. Why use the bot, where its data comes from, how it decides, what it cannot do,
and where the user's data goes. Computed from the running code and configuration at call time, so the text follows the
thresholds in constants.py and the switches that are on. Calls nothing outside.

Requirement (Khuy, 29/11/2026): "nếu bạn muốn người khác sử dụng sản phẩm của mình bạn phải giải thích được cho họ lý
do sử dụng và các điểm minh bạch".
"""
import os
from collections import Counter

from . import evidence, linkcheck, live, llm, memory, shop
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
    """Every rule that moves a verdict, with its threshold and who set it."""
    team, claude = "Quy tắc của nhóm", "Claude đề xuất, Khuy duyệt 01/12"
    return [
        {"step": "Lọc đúng sản phẩm", "rule": "Tin bán phải trùng số model, dung lượng, phiên bản (Pro, Max...), tình "
         "trạng (mới hay cũ) và nguồn hàng (chính hãng hay xách tay). Tin khác biến thể được tách riêng, phụ kiện bị loại.",
         "origin": team},
        {"step": "Lọc đúng sản phẩm", "rule": f"Tin có giá dưới {_pct(LOW_PRICE_ANY)} giá giữa, hoặc dưới "
         f"{_pct(LOW_PRICE_UNOFFICIAL)} giá giữa khi không phải nơi bán chính hãng, bị loại vì hay là hàng giả, cũ hoặc "
         "phụ kiện.", "origin": team},
        {"step": "So giá", "rule": "Chọn nơi rẻ nhất trong nhóm nơi bán đáng tin nhất; giá đọc trên trang của nơi bán "
         f"được ưu tiên khi chỉ đắt hơn tối đa {_pct(OTHER_SHOP_SAVING)}. Tin rẻ hơn từ {_pct(LOWER_PRICE_NOTE)} ở nơi "
         "bán kém tin cậy hơn không được chọn nhưng được nêu trong phần lưu ý.", "origin": claude},
        {"step": "Độ tin nơi bán", "rule": f"Chính hãng: chuỗi hoặc gian hàng chính hãng trong danh sách của bot, có "
         "huy hiệu chính hãng của sàn, hoặc shop mang tên “<hãng> Official Store/Flagship Store” bán đúng hàng của hãng "
         "đó (trang tìm kiếm Lazada không ghi huy hiệu LazMall; luật này do Claude đặt 01/12). Uy tín: từ "
         f"{TRUSTED_SELLER}/100 điểm (nền 30, ghi hàng chính hãng +15, từ 4,5 sao trên ít nhất 20 đánh giá +10, giá chỉ "
         "thấy qua trang so sánh -10).", "origin": team},
        {"step": "Đọc đánh giá", "rule": "Chỉ tính đánh giá của tin bán khớp đúng sản phẩm. Đánh giá trùng nguyên văn "
         "chỉ tính một lần; đánh giá quá ngắn hoặc chủ yếu nói giao hàng, đóng gói, đổi trả được tính nhẹ hơn; đánh giá "
         "quảng cáo, tuyển cộng tác viên, lặp nhiều lần bị bỏ. Điểm được kéo về 4 sao khi còn ít đánh giá.", "origin": team},
        {"step": "Đọc đánh giá", "rule": f"Cần ít nhất {REVIEW_MIN_TRUSTED} đánh giá có nội dung mới nói về chất lượng. "
         f"Dưới {_num(REVIEW_BAD_AVG)} sao sau khi lọc là “Không nên mua”.", "origin": team},
        {"step": "Đọc đánh giá", "rule": "Bot đọc các trang đánh giá đầu theo thứ tự sắp xếp của sàn, không phải mẫu "
         f"ngẫu nhiên. Khi điểm thô của phần bot đọc lệch từ {_num(REVIEW_SAMPLE_GAP)} sao so với điểm chung của sàn "
         f"(tính trên ít nhất {REVIEW_SAMPLE_MIN_RATIO} lần số đánh giá), hai nguồn không khớp nên bot không kết luận "
         "chất lượng.", "origin": claude},
        {"step": "Kết luận", "rule": f"“Mua ngay” chỉ khi mọi bước có bằng chứng: đúng sản phẩm, giá đọc trên trang nơi "
         f"bán, nơi bán chính hãng hoặc uy tín, và từ {_num(REVIEW_GOOD_AVG)} sao trên đủ đánh giá có nội dung. Thiếu "
         "bước nào thì “Cần kiểm thêm” kèm điều còn thiếu.", "origin": claude},
        {"step": "Kết luận", "rule": f"“Mua ở chỗ khác” khi link bạn gửi đắt hơn ít nhất {_pct(OTHER_SHOP_SAVING)} so với "
         f"một nơi bán đáng tin có giá đã xác nhận, khi nơi bán trong link dưới {OTHER_SHOP_TRUST}/100 điểm còn nơi kia "
         "từ mức đó trở lên, hoặc khi tin trong link có giá thấp bất thường. Link khác biến thể hay phụ kiện thì bot "
         "nói rõ và không so giá.", "origin": "Ngưỡng của nhóm; điều kiện “giá đã xác nhận” và phần link do Claude "
                                             "thêm, Khuy duyệt 01/12"},
        {"step": "Độ tin cậy", "rule": "Cao: giá đã xác nhận ở ít nhất 2 nơi bán, nơi bán đáng tin và từ 5 đánh giá có "
         "nội dung. Trung bình: giá đã xác nhận và có ít nhất 2 tin bán hoặc đủ đánh giá. Còn lại: thấp.",
         "origin": claude},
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


def _retail_notes() -> list[str]:
    """What the retailer-page source does and the terms behind each site (retail/retailers.json)."""
    if not pages.enabled():
        return []
    cfg = retail_config.load_config()
    terms = {"use_for_price": "điều khoản không có câu cấm đọc giá công khai",
             "pending_commercial": "điều khoản cấm dùng nội dung cho mục đích thương mại khi chưa được phép; nhóm coi "
                                   "bản dự thi là phi thương mại, Khuy chốt 01/12"}
    mapped = {m["site"] for rows in pages.page_map().values() for m in rows} | set(catalog.catalog())
    sites = "; ".join(f"{cfg.site(s).name} ({terms.get(cfg.site(s).verdict, cfg.site(s).verdict_vi)})"
                      for s in cfg.enabled_ids() if s in mapped)
    shared = [cfg.site(s).name for s in cfg.enabled_ids() if s not in mapped
              and any(o.id in mapped for o in cfg.same_entity(cfg.site(s)))]
    if shared:  # TGDĐ: same company and price list as ĐMX, whose pages are read instead
        sites += "; " + ", ".join(shared) + " dùng chung bảng giá với Điện Máy Xanh (cùng công ty), bot đọc trang Điện Máy Xanh"
    return [
        "Với món trong danh sách đọc sẵn, bot mở lại trang sản phẩm trên trang của các chuỗi bán lẻ mỗi khi bạn hỏi "
        "(lưu 6 giờ) để đọc giá, còn hàng và bảo hành. Bot chỉ nhận giá khi trang ghi đúng biến thể (dung lượng, phiên "
        "bản), giá có hiện trên trang và còn hàng; giá trên trang thay cho giá websosanh của cùng nơi bán.",
        *([_catalog_note()] if catalog.catalog() else []),
        *([_websearch_note()] if websearch.enabled() else []),
        "Bot đọc robots.txt của từng site trước, chỉ mở trang được phép, cách nhau ít nhất 2 giây và dừng khi site chặn. "
        "Các site: " + sites + ".",
    ]


def _websearch_note() -> str:
    """The Claude web search (retail/websearch.py): what it is used for and what it is not used for."""
    return ("Với món ngoài danh sách, bot còn tìm trên web bằng công cụ tìm kiếm của Claude (Anthropic), chỉ trong "
            "các site chuỗi bán lẻ ở trên, kể cả Thế Giới Di Động và Điện Máy Xanh. Bot chỉ lấy link tới trang bán từ "
            "kết quả tìm, không lấy giá trong đoạn trích; giá vẫn đọc trên chính trang bán theo luật trên. Giới hạn: "
            f"tối đa {websearch.MAX_USES} lần tìm cho một câu hỏi, tối đa {websearch.SEARCHES_PER_HOUR} lần gọi một giờ. "
            "Mỗi lần tìm và mỗi trang đọc được đều lưu vào cơ sở dữ liệu của máy chủ: câu đã tìm thì không tìm lại, "
            f"trang đã đọc trong {store.PAGE_TTL_S // 3600} giờ thì dùng lại; quá hạn thì đọc lại trang, nếu trang chặn "
            "thì hiện kết quả đã lưu kèm giờ đọc. "
            "Với mỹ phẩm, sức khoẻ, tạp hoá, thời trang ngoài danh sách, bot tìm trên toàn web "
            f"({websearch.OPEN_MAX_USES} lần tìm, xem {websearch.TOP_K} kết quả đầu) nhưng chỉ mở trang của nơi bán đã "
            "được Claude kiểm trước cho đúng nhóm hàng đó (pháp nhân, robots.txt, điều khoản, trang mẫu; danh sách ở "
            "dataset/seller_review, Claude đề xuất, chưa duyệt). Site lạ trong kết quả không được đọc giá, chỉ ghi lại "
            f"để kiểm lần sau. Phần tìm chạy bằng model {websearch.model()}, tách khỏi model trò chuyện.")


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
            f"Máy chủ lưu bộ nhớ phiên trong một file SQLite ({memory.DEFAULT_DB_PATH.name}): món đang xem, link, cách "
            f"trả tiền, tối đa {memory.MAX_RECENT_PRODUCTS} món vừa xem, các mẫu bạn đã bỏ qua, và tóm tắt "
            f"{memory.MAX_RECENT_TURNS} lượt chat gần nhất (mỗi câu của bạn cắt còn 140 ký tự). Xoá cuộc trò chuyện "
            "trong danh sách cuộc trò chuyện thì phần này trên máy chủ cũng bị xoá.",
            "Danh sách chờ nguội lưu trên máy chủ theo trình duyệt (mã ngẫu nhiên) và hồ sơ, tới khi bạn xoá: món, ngày lương và lý do (lý do có thể có số của ví).",
            "Số liệu Ví của tôi chỉ nằm trong trình duyệt của bạn; được gửi kèm từng câu hỏi để tính, máy chủ không lưu. Riêng khi bạn lưu một món vào \"chờ nguội\", máy chủ giữ món đó, ngày lương và lý do kèm theo (có thể có số của ví) tới khi bạn xoá món.",
            "Trình duyệt của bạn giữ tối đa 20 cuộc trò chuyện gần nhất (localStorage), không gửi đi đâu.",
            f"Máy chủ lưu kết quả tìm và đọc trang trong một file SQLite riêng ({store.path().name}): câu tìm (tên món "
            "bạn gõ, không kèm ai hỏi), các link tìm được, giá, tên, còn hàng, điểm đánh giá và giờ đọc của từng trang, "
            "và tên miền các site lạ để kiểm lần sau. Phần này dùng chung cho mọi người hỏi, không gắn với cuộc trò "
            "chuyện nào, và không tự xoá.",
        ],
        "advice": "Đừng gõ họ tên, số điện thoại, địa chỉ hay số tài khoản: bot không cần những thông tin đó.",
    }


def about() -> dict:
    ds = _dataset()
    days = ds["read_on"]
    when = (days[0] if len(days) == 1 else f"{days[0]} đến {days[-1]}") if days else "không rõ"
    return {
        "product": ("Tổ Mua Sắm: trước khi bạn trả tiền, @muasam soi link, so giá nhiều nơi bán, lọc đúng sản phẩm, "
                    "xem độ tin của nơi bán và đọc đánh giá; @taichinh xem món đó có vừa ví bạn lúc này không."),
        "why_use": [
            "Bot cho bạn xem từng bước đã kiểm và bằng chứng của bước đó (nguồn, link, giờ đọc), chứ không chỉ một câu "
            "kết luận.",
            "Thiếu bằng chứng thì bot nói “Cần kiểm thêm” và chỉ rõ thiếu gì, không nói “Mua ngay” cho có.",
            "Mọi con số và kết luận do code tính theo luật công khai bên dưới; AI chỉ hiểu câu hỏi và viết lời. Với lời "
            "của @muasam, code kiểm trước khi gửi: số tiền phải có trong dữ kiện, và lời kết luận không được nói mạnh "
            "hơn kết luận code đã tính.",
            "Không xếp hạng theo tiền quảng cáo hay hoa hồng: thứ tự nơi bán chỉ theo độ tin và giá.",
        ],
        "data": {
            "summary": (f"{ds['offers']} tin bán của {ds['products']} sản phẩm, đọc ngày {when}; {ds['reviews']} đánh giá "
                        f"từ {', '.join(ds['review_sources']) or 'chưa nguồn nào'}."),
            "per_source": ds["per_source"],
            "notes": [
                "websosanh là trang so sánh giá: giá ở đó chỉ để tham khảo và có thể lệch so với trang của nơi bán, "
                "nên bot ghi “chưa xác nhận” và không dùng nó để nói “Mua ngay”.",
                *(["Shopee và Lazada được hỏi trực tiếp qua dịch vụ lấy giá của nhóm mỗi khi bạn hỏi một món, kể cả "
                   "món ngoài danh sách đọc sẵn. Giá Shopee có thể là bản đọc trong 4 giờ trước, Lazada trong 30 phút; "
                   "sàn chặn thì thẻ ghi rõ sàn nào thiếu."] if live.enabled() else
                  [] if {"Shopee", "Lazada"} <= set(ds["per_source"]) else [
                    "Bản dữ liệu này chưa có tin bán đọc trực tiếp từ "
                    + " và ".join(s for s in ("Shopee", "Lazada") if s not in ds["per_source"])
                    + "; thẻ kết quả ghi rõ nguồn nào thiếu."]),
                ("Tiki, Nguyễn Kim và websosanh là bản đọc sẵn, không phải giá lúc bạn hỏi: mỗi thẻ ghi giờ đọc."
                 if live.enabled() else "Dữ liệu là bản đọc sẵn, không phải giá lúc bạn hỏi: mỗi thẻ ghi giờ đọc."),
                *_retail_notes(),
            ],
        },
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
              [f"Shopee và Lazada không được hỏi trực tiếp trong bản này: món ngoài {ds['products']} món đọc sẵn chỉ "
               "được tìm trên trang các chuỗi bán lẻ; không thấy thì bot nói chưa có dữ liệu, không đoán giá."]
              if pages.enabled() and catalog.catalog() else
              [f"Bản này chỉ so được {ds['products']} món đã đọc sẵn; món ngoài danh sách thì "
               "bot nói chưa có dữ liệu, không đoán giá."]),
            "Bot chỉ tư vấn: không có nút thanh toán, bạn tự quyết và tự trả tiền trên trang của nơi bán.",
            "Giá chưa gồm phí ship và mã giảm giá; voucher phụ thuộc tài khoản của bạn nên bot không thấy.",
            "Chưa có lịch sử giá, nên bot không nói được giảm giá là thật hay ảo, và không khuyên “chờ sale”.",
            "“Chưa thấy dấu hiệu lừa đảo” không có nghĩa là an toàn: soi link chỉ đọc chữ của link, không mở trang.",
            "Độ tin nơi bán dựa trên dấu hiệu bot đọc được (danh sách chính hãng, huy hiệu, số sao), không phải lời "
            "bảo đảm về shop.",
            "Hồ sơ tài chính là 3 hồ sơ mẫu, không phải tài khoản MoMo thật của bạn.",
        ],
        "ai": {
            "model": llm.status()["model"],
            "on": llm.status()["enabled"],
            "does": "Hiểu câu bạn hỏi (món gì, hỏi ai, trả sau hay trả góp) và viết lời trả lời từ dữ kiện code đã tính.",
            "does_not": "Không tính giá, không chọn nơi bán, không ra kết luận. Với lời của @muasam: câu có số tiền "
                        "không có trong dữ kiện hay hứa “đảm bảo chính hãng” bị thay bằng câu mẫu; riêng lời kết luận "
                        "còn bị thay khi nói mạnh hơn kết luận hoặc khen chất lượng lúc chưa đủ đánh giá. Lời của "
                        "@taichinh chưa qua bước kiểm này.",
        },
        "privacy": _privacy(),
    }
