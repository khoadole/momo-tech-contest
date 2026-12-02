"""Khuy's retest of web 3200 on the evening of 01/12 (iPhone 12 mini, "tai nghe soundcore 4NC", the 1.690.000đ shop,
"Tìm mẫu rẻ hơn", "So sánh các món vừa xem").

The listing rows come from tests/fixtures/real_0112_soundcore.json: what momo-price-service answered on machine 84 a few
minutes after that retest, unedited.
"""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from momo_agent import api, live, llm, memory, room, shop

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "real_0112_soundcore.json").read_text(encoding="utf-8"))
ASKED = "tai nghe soundcore 4nc"


def _rows(search: str) -> list[dict]:
    return [{**r, "fetched_at": "2026-12-01T19:10:00"} for r in FIXTURE[search]["rows"]]


def _soundcore_data() -> dict:
    resp = {"offers": _rows(ASKED), "reviews": [], "sources": FIXTURE[ASKED]["sources"]}
    return live.only(shop.product_words(ASKED), resp)


# ---------- model numbers written split or glued ----------

def test_a_model_number_typed_glued_matches_titles_that_split_it():
    """Khuy typed "4NC"; nine real listings of the Soundcore Liberty 4 NC (A3947) write "4 NC" and were all DIFFERENT,
    so the card kept only the dearest listing (2.399.200đ, which writes "4NC")."""
    for title in ("Tai Nghe Bluetooth Anker soundcore Liberty 4 NC, Chống Ồn Tới 98.5%, Âm Thanh Hi-Res, Pin 50H",
                  "Tai nghe không dây chống ồn Anker Soundcore Liberty 4 NC (A3947)",
                  "Tai nghe Bluetooth Soundcore Liberty 4 NC A3947 chống ồn cao cấp, pin 50h, hires, bluetooth 5.3",
                  "Tai Nghe Không Dây TWS SOUNDCORE Liberty 4 NC"):
        assert shop.match(ASKED, title) == "SAME", title


def test_a_model_number_typed_split_matches_titles_that_glue_it():
    title = "Tai nghe bluetooth soundcore Liberty 4NC | Chống ồn ANC 50 giờ phát nhạc | Sạc nhanh | Tích hợp phiên dịch"
    assert shop.match("tai nghe soundcore liberty 4 nc", title) == "SAME"
    assert shop.match("iphone 16 e 128gb", "Điện thoại iPhone 16e 128GB") == "SAME"
    assert shop.match("iphone 16e 128gb", "Điện thoại iPhone 16 E 128GB") == "SAME"


def test_joining_words_does_not_make_other_models_the_same():
    for title in ("Tai Nghe Bluetooth True Wireless Anker soundcore P42i D1205 - Chống Ồn ANC -55dB, Âm Thanh Hi-Res",
                  "Tai nghe nhét tai không dây bluetooth Soundcore Anker Liberty 4 mã A3953 khử tiếng ồn",
                  "Tai nghe bluetooth soundcore Liberty 5 ANC 3.0 | Pin 48 giờ | Kháng bụi, nước IP55",
                  "Tai nghe Bluetooth Anker soundcore Liberty 4, chống ồn"):
        assert shop.match(ASKED, title) == "DIFFERENT", title
    assert shop.match("iphone 16e 128gb", "Điện thoại iPhone 16 Plus 128GB") == "DIFFERENT"


def test_a_retailer_page_writing_the_model_number_split_is_the_product():
    """page_is_product (prices taken as confirmed on a retailer's page) had the same "every model word" check."""
    assert shop.page_is_product("tai nghe soundcore liberty 4nc", "Tai nghe Anker Soundcore Liberty 4 NC (A3947)")
    assert shop.page_is_product("may do huyet ap omron hem-7121", "Máy đo huyết áp Omron HEM 7121")
    assert not shop.page_is_product("tai nghe soundcore liberty 4nc", "Tai nghe Anker Soundcore Liberty 4 (A3953)")


def test_a_single_earbud_or_a_charging_case_is_a_part_not_the_product():
    for title in ("TAI TRÁI PHẢI SOUNDCORE LIBERTY 4 NC", "Tai lẻ trái/phải Liberty 4NC",
                  "HỘP SẠC LẺ, TAI NGHE LẺ, NGUYÊN BỘ SOUNDCORE LIBERTY 4 - ĐÃ QUA SỬ DỤNG"):
        assert shop.match(ASKED, title) == "DIFFERENT", title


def test_the_real_soundcore_card_compares_every_liberty_4_nc_listing():
    card = shop.recommend(_soundcore_data())
    prices = sorted(o["price"] for o in card.offers)
    assert prices[0] == 1_490_000 and len(card.offers) >= 6, prices
    p42i = [x for x in card.excluded if "P42i" in x["name"]]
    assert p42i and all(x["why"] == "mẫu khác, không đúng sản phẩm bạn hỏi" for x in p42i)


def test_parts_sold_under_the_product_name_in_dataset_are_not_the_product():
    """Found while fixing the spare earbuds: dataset/ listings judged SAME as the product they fit (Apple Pencil tips,
    Oral-B brush heads, a Razer headset stand, Nike laces). The shoelaces were the "best price" of "giay adidas samba"."""
    cases = {
        "apple pencil pro": ("Đầu bút thay thế ngòi cao cấp dành cho Apple Pencil 1, 2, Pencil Pro - Apple Pencil Tips_ "
                             "Hàng Chính Hãng",
                             "Đầu Ngòi Bút Thay Thế Cao Cấp Cho Apple Pencil 1 / Pencil 2 / Pencil USB C / Apple Pencil "
                             "Pro - Apple Pencil Tips – Hàng Nhập Khẩu"),
        "ban chai dien oral-b": ("Đầu bàn chải điện Oral-B Extra Sensitive Clean EB60 - Hàng chính hãng",
                                 "Bộ 2 đầu bàn chải điện Oral-B Kids Frozen EB10s"),
        "tai nghe razer": ("Giá treo tai nghe Razer Base Station V2 Chroma-USB 3.1 Hub-7.1 Surround Sound-Hồng(Quartz) "
                           "(Hàng chính hãng)",),
        "iphone 15 128gb": ("Ví MAG SAFE Dành Cho iPhone 15/ 14/ 13 và iPhone 12 Series",),
        "giay nike air force 1": ("Tương thích với dây giày Nike Air Force 1, dây giày chính hãng AF1 cho nam, nữ, trẻ "
                                  "em, giày thể thao cao cổ thấp, màu trắng đen phẳng",
                                  "[ Sales 11-11] [Hàng Auth] [Bản Chuẩn] Dây Giày Nike Hoa Cúc- Dây Giày Nike Air "
                                  "Force 1 Paranoise . 11.11 L"),
    }
    for query, titles in cases.items():
        for title in titles:
            assert shop.match(query, title) == "DIFFERENT", title
    # "bao" (a case) is not "tế bào chết" (exfoliant) nor "bảo hành" (warranty)
    assert shop.match("paula's choice bha 2%", "[Hàng Chính Hãng Công Ty] Tẩy Tế Bào Chết Hóa Học Sạch Sâu Lỗ Chân "
                      "Lông, Giảm Mụn BHA 2% Paula's Choice") == "SAME"
    assert shop.match("sony wh-1000xm5", "Bảo hành 12 tháng Tai nghe Sony WH-1000XM5") == "SAME"
    # the product itself, sold with spare heads, stays the product
    assert shop.match("ban chai dien philips sonicare hx3671", "Bộ bàn chải điện Philips sonicare HX3671/23 + 2 đầu "
                      "bàn chải thay thế HX6062/67 công nghệ sóng âm, bảo hành 2 năm") == "SAME"
    assert shop.match("giay nike air force 1", "Giày _Nike Air Force 1 low Valentine Day White Pink, Giày AF1 Trắng "
                      "Đỏ Siêu Hot 2023, Full Box Bill") == "SAME"


# ---------- "Tìm mẫu rẻ hơn" ----------

LIBERTY = "Tai Nghe Bluetooth Anker soundcore Liberty 4 NC, Chống Ồn Tới 98.5%, Âm Thanh Hi-Res, Pin 50H"


def _cheaper(kind: str = "tai nghe bluetooth", price: int = 1_490_000) -> list[dict]:
    rows = [live.offer_row(r, kind, None) for r in _rows(kind)]
    return shop.cheaper_same_type(rows, kind, ASKED, price - 1, current_name=LIBERTY, current_price=price)


def test_cheaper_than_anc_earbuds_are_anc_earbuds_from_half_the_price():
    """The real answer was a 245k gaming headset, a 369k pair and a 462k ear-hook set for a 2.4tr ANC pair, named in
    lowercase and cut ("tai nghe choi game lenovo le208 tai nghe bluetooth do tre th")."""
    alts = _cheaper()
    assert alts, "the real rows hold ANC earbuds between 745.000đ and 1.490.000đ (Soundcore R60i NC, Galaxy Buds Core)"
    for a in alts:
        name = shop.fold(a["name"])
        assert 745_000 <= a["price"] < 1_490_000, a
        assert any(w in name for w in ("chong on", "anc", "khu tieng on")), a["name"]
        assert not any(w in name for w in ("moc tai", "chup tai", "choi game")), a["name"]
        assert shop.sold_count(a.get("sold")) >= 100 or a["official"], a
    assert any("R60i" in a["name"] for a in alts)
    assert not any("MUA 1 TẶNG 1" in a["name"] for a in alts)  # two units for the price: not one comparable item


def test_cheaper_names_are_readable_and_shops_named_when_known():
    for a in _cheaper():
        assert a["query"] == shop.display_name(a["name"]) and a["query"][:1].isupper(), a["query"]
        # 80 characters: at 60 a long title could lose its model number ("... dành cho iPhone" without "13 Pro")
        assert len(a["query"]) <= 80 and not a["query"].endswith(("-", "|", ","))
        assert a["seller"]


def test_the_dataset_fallback_keeps_the_earpiece_form_too():
    """When the live search finds nothing, the 150 crawled items answer: they offered the over-ear JBL Tune 520BT for
    the Liberty 4 NC earbuds."""
    for a in shop.find_alternatives("audio", 1_489_999, ASKED, LIBERTY, min_budget_ratio=0.1, limit=5):
        assert shop.audio_form(a["name"]) in (None, "earbuds"), a["name"]


def test_cheaper_care_products_compare_like_sizes():
    """Real "rẻ hơn" for the Cocoon 500ml at 240.000đ on 3201 (01/12 evening): "L'Oréal ... 95ml 400ml" (129.000đ, the
    price of the small bottle) and "JMsolution ... 500ml / 850ml" (150.000đ): a listing selling several sizes, or a
    much smaller bottle, is not a cheaper same product."""
    row = lambda name, price: {"name": name, "price": price, "sold": "2k sold", "source": "shopee"}  # noqa: E731
    rows = [row("Nước Tẩy Trang L'Oréal Paris Micellar Water 95ml 400ml Hasaki Sản Phẩm Chính Hãng", 129_000),
            row("Nước Tẩy Trang JMsolution Sạch Sâu Cấp Ẩm Dịu Nhẹ 500ml / 850ml", 150_000),
            row("Nước tẩy trang Simple Micellar 200ml", 150_000),
            row("Nước tẩy trang Bioderma Sensibio H2O 500ml", 200_000),
            row("Nước tẩy trang Garnier Micellar 400ml", 170_000)]
    cocoon = "Nước tẩy trang bí đao Cocoon tẩy sạch makeup & giảm dầu 500ml"
    names = [a["name"] for a in shop.cheaper_same_type(rows, "nước tẩy trang", "nuoc tay trang bi dao cocoon 500ml",
                                                        239_999, current_name=cocoon, current_price=240_000)]
    assert names and all("500ml" in n or "400ml" in n for n in names), names
    assert not any("/" in n or "95ml 400ml" in n or "200ml" in n for n in names), names


def test_an_ear_hook_or_over_ear_set_is_not_an_earbud():
    assert shop.audio_form("Tai nghe bluetooth không dây BYZ S500 Móc không nhét tai có micro âm thanh vòm") == "open_ear"
    assert shop.audio_form("Tai Nghe Chụp Tai Bluetooth JBL Tune 520BT - Hàng Chính Hãng") == "over_ear"
    assert shop.audio_form(LIBERTY) == "earbuds"
    assert shop.audio_form("Tai Nghe Bluetooth Anker soundcore R60i NC, Chống Ồn 52dB") is None  # says neither


# ---------- the brand's own store on Lazada ----------

def test_a_shop_named_after_the_brand_official_store_counts_as_the_brand_store():
    """Lazada's search cards carry no LazMall badge, so "Anker Official Store" (1.490.000đ) ranked below a Shopee Mall
    reseller at 2.399.200đ, 46% above the middle price, and the card called the reseller "giá tốt nhất"."""
    anker = {"source": "lazada", "seller": "Anker Official Store", "official": False,
             "name": "Tai Nghe Bluetooth Anker soundcore Liberty 4 NC, Chống Ồn Tới 98.5%, Âm Thanh Hi-Res, Pin 50H"}
    assert shop.is_official(anker)
    assert any("Anker Official Store" in r and "tên shop" in r for r in shop.trust_reasons(anker))
    # the brand in the shop name must be the listing's brand; a generic shop name is no brand
    assert not shop.is_official({**anker, "seller": "Xiaomi Official Store"})
    assert not shop.is_official({**anker, "seller": "Tai Nghe Official Store"})
    assert not shop.is_official({**anker, "seller": "Phụ kiện cao cấp USA"})


def test_the_real_soundcore_card_picks_the_anker_store_price():
    card = shop.recommend(_soundcore_data())
    assert card.best["price"] == 1_490_000 and card.best["seller"] == "Anker Official Store"


def test_a_much_cheaper_price_at_a_less_trusted_seller_is_said_in_the_caveats():
    """The card picks the most trusted group first; a far lower price elsewhere was only inside the evidence trail."""
    rows = [{"source": "shopee", "name": "Tai nghe Sony WH-1000XM5", "price": p, "seller": s, "official": o,
             "url": f"https://shopee.vn/x-i.1.{i}"}
            for i, (p, s, o) in enumerate([(9_000_000, "Sony Official Shop", True), (7_200_000, None, False),
                                           (7_400_000, None, False), (7_500_000, None, False)])]
    card = shop.recommend(live.only("sony wh-1000xm5", {"offers": rows, "reviews": [], "sources": {}}))
    assert card.best["price"] == 9_000_000
    assert any("7.200.000đ" in c and "rẻ hơn" in c for c in card.caveats), card.caveats


# ---------- Khuy's chat, replayed on the saved rows (no Claude: the rule-written texts) ----------

def _session(monkeypatch, tmp_path):
    """A chat client whose Shopee/Lazada answers are the saved real rows: the Soundcore search, and the type search
    for anything else (what "Tìm mẫu rẻ hơn" asks for)."""
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "m.db"))
    monkeypatch.setattr("momo_agent.llm._call", lambda *a, **k: None)
    monkeypatch.setenv("ENABLE_LIVE_PRICES", "1")
    monkeypatch.setenv("PRICE_SERVICE_URL", "http://price.test")
    monkeypatch.setenv("PRICE_SERVICE_TOKEN", "t")

    def fetch(text):
        key = ASKED if "soundcore" in shop.fold(text) else "tai nghe bluetooth"
        return {"query": text, "offers": _rows(key), "reviews": [], "sources": FIXTURE[key]["sources"]}

    monkeypatch.setattr(live, "fetch", fetch)
    c = TestClient(api.app)
    return lambda msg: c.post("/api/chat", json={"session_id": "khuy-0112", "message": msg,
                                                 "persona": "giadinh"}).json()["messages"]


def test_the_request_words_before_a_product_are_not_its_name():
    """Without Claude (the rule fallback) the whole message was the product name: "vay thi tim cho toi tai nghe
    soundcore 4nc" matched no listing."""
    assert shop.product_words("vậy thì tìm cho tôi tai nghe soundcore 4NC") == "tai nghe soundcore 4nc"
    assert shop.product_words("tìm giúp mình nồi chiên philips") == "noi chien philips"
    assert shop.product_words("xem giùm tôi iphone 16 128 gb") == "iphone 16 128gb"
    assert shop.product_words("tai nghe sony wh-1000xm5") == "tai nghe sony wh-1000xm5"


def test_excluded_listings_carry_their_link_and_near_misses_come_first():
    """"Đã loại 7 tin" showed price, "shop chưa rõ tên" and a reason: no listing name, no link, and the first slots went
    to screen protectors while the P42i the user later asked about was one of many."""
    card = shop.recommend(_soundcore_data())
    assert all(x.get("url") for x in card.excluded)
    names = [x["name"] for x in card.excluded if not x["why"].startswith("giá thấp")]
    assert any("P42i" in n for n in names[:3]), names[:3]
    assert not any("Kính Cường lực" in n for n in names[:3])


def test_khuy_asks_about_the_shop_at_a_price(monkeypatch, tmp_path):
    """"sao tôi thấy có shop để là 1.690.000 trên shopee tìm hiểu thêm thông tin về shop này": two real listings sit at
    1.690.000đ, the P42i (another model) and a Liberty 4 NC A3947. The bot answered "sản phẩm khác" without looking."""
    chat = _session(monkeypatch, tmp_path)
    chat("vậy thì tìm cho tôi tai nghe soundcore 4NC")
    msgs = chat("sao tôi thấy có shop để là 1.690.000 trên shopee tìm hiểu thêm thông tin về shop này")
    note = next(m for m in msgs if m.get("listings"))
    assert "1.690.000đ" in note["headline"]
    by_name = {x["name"]: x for x in note["listings"]}
    liberty = next(x for n, x in by_name.items() if "Liberty 4 NC A3947" in n)
    p42i = next(x for n, x in by_name.items() if "P42i" in n)
    assert liberty["kept"] and not p42i["kept"] and liberty["url"] and p42i["url"]
    assert "khác" in p42i["why"] and not any("card" in m for m in msgs)  # the answer, not the same card again


def test_finance_never_says_go_ahead_while_shopping_still_has_doubts():
    """@taichinh: "...nên bạn có thể yên tâm chốt" right under @muasam's "Cần kiểm thêm, độ tin cậy thấp"."""
    msg = {"headline": "Mình thấy mua được tai nghe Soundcore 4NC lúc này.",
           "points": ["Tương đương khoảng 17,6 giờ công, chưa có dấu hiệu mua bốc đồng nên bạn có thể yên tâm chốt."]}
    assert not room._finance_text_ok(msg, "{}", False, None, shop_says_buy=False)
    assert room._finance_text_ok(msg, "{}", False, None, shop_says_buy=True)
    calm = {"headline": "Về ví thì món này vừa tầm.", "points": ["Hạn mức nhóm Đồ công nghệ vẫn đủ."]}
    assert room._finance_text_ok(calm, "{}", False, None, shop_says_buy=False)


def test_finance_facts_carry_the_shopping_verdict(monkeypatch, tmp_path):
    seen = []
    real = room._say
    monkeypatch.setattr(room, "_say", lambda ctx, agent, facts, *a, **k: (seen.append((agent, facts)),
                                                                          real(ctx, agent, facts, *a, **k))[1])
    _session(monkeypatch, tmp_path)("vậy thì tìm cho tôi tai nghe soundcore 4NC")
    fin = next(f for a, f in seen if a == "finance")
    assert fin["shopping_verdict"] == "Cần kiểm thêm" and fin["shopping_says_buy"] is False


def test_compare_with_one_priced_item_says_so(monkeypatch, tmp_path):
    """"So sánh các món vừa xem" after the iPhone 12 mini (no listing) and the Soundcore (priced) repeated the
    Soundcore card a fourth time."""
    chat = _session(monkeypatch, tmp_path)
    chat("vậy thì tìm cho tôi tai nghe soundcore 4NC")
    msgs = chat("So sánh các món vừa xem")
    assert len(msgs) == 1 and not msgs[0].get("card")
    assert "1 món" in msgs[0]["headline"] and "tai nghe soundcore 4nc" in msgs[0]["text"]
    # "so sánh với <a product not seen yet>" still looks that product up (Claude's reading of it: the rule fallback
    # takes the "the" of "thêm" for a follow-up cue)
    real = llm.parse
    monkeypatch.setattr(llm, "parse", lambda m, *a, **k: real(m, *a, **k) | (
        {"intent": "product", "product_text": "tai nghe jbl tour pro 3"} if "jbl" in m else {}))
    msgs = chat("so sánh thêm với tai nghe jbl tour pro 3")
    assert not any("có giá để so" in (m.get("headline") or "") for m in msgs)


def test_no_match_card_says_what_the_listings_were_and_what_to_do():
    """iPhone 12 mini 128GB: 104 Shopee/Lazada rows, all cases and screen glass, and no chain sold it new. The card had
    nothing for the user to do, so Claude advised "gõ thêm màu sắc", which changes nothing."""
    cases = [{"source": "shopee", "price": 40_000 + i, "name": f"Ốp lưng iPhone 12 mini trong suốt mẫu {i}",
              "url": f"https://shopee.vn/x-i.1.{i}"} for i in range(9)]
    cases.append({"source": "lazada", "price": 60_000, "name": "Kính cường lực iPhone 12 mini full màn",
                  "url": "https://www.lazada.vn/products/x-i9.html"})
    data = live.only("dien thoai iphone 12 mini 128gb", {"offers": cases, "reviews": [], "sources": {}})
    data["sources"]["retail"] = {"status": "ok", "n": 0, "sites": {"cellphones": "out_of_stock",
                                                                   "fptshop": "no_page", "mediamart": "http_404"}}
    card = shop.recommend(data)
    assert any("10/10 tin" in r and "phụ kiện" in r for r in card.reasons), card.reasons
    assert any("không còn bán mới" in n for n in card.next_checks), card.next_checks
    assert any("dán link" in n for n in card.next_checks)
    assert not any("màu" in n for n in card.next_checks)


def test_khuy_chat_card_then_cheaper(monkeypatch, tmp_path):
    chat = _session(monkeypatch, tmp_path)
    card = next(m["card"] for m in chat("vậy thì tìm cho tôi tai nghe soundcore 4NC") if "card" in m)
    assert card["best"]["price"] == 1_490_000
    alts = next(m["alternatives"] for m in chat("Tìm mẫu khác rẻ hơn") if m.get("alternatives"))
    assert alts and all(745_000 <= a["price"] < 1_490_000 for a in alts), alts
    assert all(a["label"] == shop.display_name(a["name"]) for a in alts)


# ---------- findings of the independent review of the first fix (3 read-only reviewers, 01/12 evening) ----------

def test_a_letter_suffix_after_the_model_number_must_be_there():
    """"liberty 4 nc" typed split: the Liberty 4 A3953 (no "NC") passed the 60% word overlap, and the new caveat then
    sent the user to it as a cheaper price."""
    assert shop.match("tai nghe soundcore liberty 4 nc",
                      "Tai nghe nhét tai không dây bluetooth Soundcore Anker Liberty 4 mã A3953 khử tiếng ồn") == "DIFFERENT"
    assert shop.match("tai nghe soundcore liberty 4 nc", LIBERTY) == "SAME"
    assert shop.match("iphone16 256gb", "Điện thoại iPhone 16 Promax 256GB") == "DIFFERENT"  # "promax" is a tier
    assert shop.match("redmi note 14 pro", "Điện thoại Xiaomi Redmi Note 14Pro 8GB/256GB") == "SAME"
    assert shop.match("galaxy buds 3 pro", "Tai nghe Samsung Galaxy Buds 3Pro chính hãng") == "SAME"


def test_parts_rules_follow_the_asked_product_and_only_read_the_head_of_a_title():
    # asking for a charger: chargers are the product, not parts
    rows = [{"name": f"Củ sạc nhanh Baseus 20W USB-C mẫu {i}", "price": 300_000 + i, "sold": "5k sold",
             "source": "shopee"} for i in range(3)]
    assert shop.cheaper_same_type(rows, "củ sạc", "cu sac apple 20w usb-c", 398_999, current_price=399_000)
    # words of a part inside a product's own title, after a "cho": the product stays the product
    for query, title in (("robot hut bui xiaomi x20+", "Robot hút bụi Xiaomi X20+ cảm biến LDS, tương thích Google Home"),
                         ("tai nghe soundcore liberty 4 nc", "Tai nghe Soundcore Liberty 4 NC, hộp sạc không dây, "
                                                             "tương thích iOS Android"),
                         ("kem chong nang anessa", "Kem chống nắng Anessa bảo vệ da cho da dầu 60ml")):
        assert shop.match(query, title) == "SAME", title


def test_a_charger_is_not_a_used_unit():
    """"Củ sạc" folds to "cu sac" and `\\bcu\\b` read it as "cũ" (used): every charger listing was a used unit, so an
    "Adapter sạc Apple 20W" (no "củ") was a VARIANT of "củ sạc apple 20w" (found during the review of 01/12 evening)."""
    assert not shop.attrs("Củ sạc nhanh Apple 20W USB-C MHJE3ZA/A chính hãng").used
    assert shop.attrs("Củ sạc Apple 20W US (USB-C) chính hãng (Qua SD) - máy cũ").used
    assert shop.attrs("iPhone 15 128GB cũ đẹp 99%").used
    assert shop.match("cu sac apple 20w usb-c", "Adapter sạc Apple 20W USB-C Power Adapter MHJE3ZA/A") == "SAME"


def test_request_words_are_read_with_their_accents():
    """"váy tím" folds to "vay tim" ("vậy tìm"), "túi" to "tui", "táo" to "tao", "tỏi" to "toi", "hồ" to "ho"."""
    assert shop.product_words("váy tím dự tiệc") == "vay tim du tiec"
    assert shop.product_words("mua túi đeo chéo nam") == "tui deo cheo nam"
    assert shop.product_words("mua táo envy") == "tao envy"
    assert shop.product_words("mua tỏi lý sơn") == "toi ly son"
    assert shop.product_words("tìm hồ cá mini") == "ho ca mini"
    assert shop.product_words("vậy thì tìm cho tôi tai nghe soundcore 4NC") == "tai nghe soundcore 4nc"


def test_display_names_never_come_out_empty_or_brand_only():
    assert shop.display_name("[Chính Hãng] - Tai nghe Bluetooth Xiaomi Redmi Buds 6 Pro") == \
        "Tai nghe Bluetooth Xiaomi Redmi Buds 6 Pro"
    assert shop.display_name("Anker | Tai nghe Bluetooth Anker soundcore R60i NC") == \
        "Tai nghe Bluetooth Anker soundcore R60i NC"
    assert shop.display_name("Galaxy AI - Điện thoại Samsung Galaxy A56 5G 8GB/256GB").startswith("Điện thoại Samsung")


def test_a_category_word_shop_name_is_no_brand_store():
    assert not shop.is_official({"seller": "Đồng Hồ Official Store", "name": "Đồng hồ Casio MTP-1374L"})
    assert not shop.is_official({"seller": "Tai Nghe Chống Ồn Official", "name": LIBERTY})
    assert not shop.is_official({"seller": "Giày Official Store", "name": "Giày Nike Air Force 1 trắng"})
    assert shop.is_official({"seller": "Razer Flagship Store", "name": "Tai nghe Razer BlackShark V2 X"})


def test_price_follow_ups_that_are_not_about_a_listing_keep_their_old_route(monkeypatch, tmp_path):
    chat = _session(monkeypatch, tmp_path)
    chat("vậy thì tìm cho tôi tai nghe soundcore 4NC")
    for msg in ("có mẫu nào rẻ hơn 1.490.000 không", "tôi còn 1tr65 mua được không",
                "tìm tai nghe jbl wave beam uy tín tầm 1tr65"):
        assert not any(m.get("listings") for m in chat(msg)), msg
    assert any(m.get("listings") for m in chat("cái tin 1.490.000 trên lazada là shop nào"))


def test_compare_note_only_for_compare_the_viewed_items(monkeypatch, tmp_path):
    chat = _session(monkeypatch, tmp_path)
    chat("vậy thì tìm cho tôi tai nghe soundcore 4NC")
    for msg in ("@taichinh 1.490.000 so với lương tôi thì sao", "so sánh giá shopee với lazada"):
        assert not any("có giá để so" in (m.get("headline") or "") for m in chat(msg)), msg


def test_a_right_listing_outside_the_table_says_so(monkeypatch, tmp_path):
    """The price table keeps the cheapest listing per shop, 8 at most: 2.399.200đ (the reseller of the retest) is the
    right product but not in it."""
    chat = _session(monkeypatch, tmp_path)
    chat("vậy thì tìm cho tôi tai nghe soundcore 4NC")
    note = next(m for m in chat("shop để 2.399.200 trên shopee là shop nào") if m.get("listings"))
    x = note["listings"][0]
    assert x["kept"] and not x["in_table"] and "không có trong bảng" in x["why"]


def test_finance_check_lets_cautious_words_through():
    for text in ("Về ví thì ổn nhưng chưa nên mua ngay khi @muasam còn nghi.", "Bạn không nên chốt vội.",
                 "Không nên mua ngay hôm nay."):
        assert room._finance_text_ok({"headline": text, "points": []}, "{}", False, None, shop_says_buy=False), text
    for text in ("Bạn cứ chốt nhé.", "Chốt thôi!", "Ví đủ, xuống tiền được."):
        assert not room._finance_text_ok({"headline": text, "points": []}, "{}", False, None, shop_says_buy=False), text
    # real Claude text on 8201: handing the decision to @muasam is no go-ahead
    defer = {"headline": "Về ví thì mình thấy ổn.", "points": ["Phần mua có nên chốt hay không là @muasam kết luận nhé."]}
    assert room._finance_text_ok(defer, "{}", False, None, shop_says_buy=False)


def test_finance_check_stops_the_free_cash_before_the_purchase_told_as_what_is_left():
    """Real Claude text on 8201: "Sau khi mua, tiền rảnh đến ngày lương còn khoảng 9.800.000đ": 9.800.000đ is the free
    cash before paying 1.490.000đ. "vẫn còn ..." was caught; "còn khoảng ..." was not."""
    facts = '{"x": "1.490.000đ 9.800.000đ"}'
    msg = {"headline": "Về ví thì ổn.", "points": ["Sau khi mua, tiền rảnh đến ngày lương còn khoảng 9.800.000đ."]}
    assert not room._finance_text_ok(msg, facts, False, "9.800.000đ", shop_says_buy=False)
    before = {"headline": "Về ví thì ổn.", "points": ["Trước khi mua bạn còn 9.800.000đ tiền rảnh."]}
    assert room._finance_text_ok(before, facts, False, "9.800.000đ", shop_says_buy=False)


def test_the_listing_note_keeps_its_advice_with_many_listings(monkeypatch, tmp_path):
    chat = _session(monkeypatch, tmp_path)
    chat("vậy thì tìm cho tôi tai nghe soundcore 4NC")
    note = next(m for m in chat("shop 1.490.000 trên shopee là shop nào") if m.get("listings"))
    assert note["points"][-1].startswith("Bot chưa đọc trang của shop")


def test_alternatives_carry_the_brand_for_the_skip_chip(monkeypatch, tmp_path):
    """The "Bỏ qua <brand>" chip took the first word of the query: "Tai" for every live alternative."""
    for a in _cheaper():
        assert a["brand"] and a["brand"] not in ("tai", "nghe", "on", "chong"), a
    chat = _session(monkeypatch, tmp_path)
    chat("vậy thì tìm cho tôi tai nghe soundcore 4NC")
    first = next(m["alternatives"] for m in chat("Tìm mẫu khác rẻ hơn") if m.get("alternatives"))
    brand = first[0]["brand"]
    again = next((m.get("alternatives") or [] for m in chat(f"Bỏ qua {brand}, xem mẫu khác") if "alternatives" in m), [])
    assert all(a["brand"] != brand for a in again), (brand, again)
