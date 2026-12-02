"""Shared domain constants, strategy mappings, and Vietnamese display labels."""

BNPL_FEE = 33_000  # Ví Trả Sau: 33.000đ per active billing month
STRATEGIES = ("80_20", "50_30_20", "envelopes")
ESSENTIAL_CATEGORIES = {"grocery", "health"}

ENVELOPE_LABELS = {
    "tech": "Đồ công nghệ",
    "lifestyle": "Thời trang & làm đẹp",
    "home_essential": "Gia dụng & thiết yếu",
}

CATEGORY_TO_ENVELOPE = {
    "phone": "tech",
    "computer": "tech",
    "audio": "tech",
    "gaming": "tech",
    "accessory": "tech",
    "fashion": "lifestyle",
    "beauty": "lifestyle",
    "home": "home_essential",
    "grocery": "home_essential",
    "health": "home_essential",
}


VERDICT_VI = {
    "MUA_NGAY": "Mua ngay",
    "MUA_CHO_KHAC": "Mua ở chỗ khác",
    "CAN_KIEM_THEM": "Cần kiểm thêm",
    "CHO": "Chờ",
    "KHONG_MUA": "Không nên mua",
    "CHUA_DU_DU_LIEU": "Chưa đủ dữ liệu",
    "CHO_DEN_LUONG": "Chờ đến ngày lương",
}

FIN_VI = {
    "MUA_DUOC": "Mua được",
    "CAN_NHAC": "Cân nhắc",
    "NEN_CHO": "Nên chờ",
}

STRATEGY_VI = {
    "80_20": "Ưu tiên giữ tiết kiệm",
    "50_30_20": "Cân đối chi tiêu tháng",
    "envelopes": "Khóa hạn mức từng nhóm",
}

CHECK_VI = {
    "safe_to_spend": "Tiền rảnh đến ngày lương",
    "wants_budget": "Quỹ hưởng thụ tháng này",
    "goal_delay": "Mục tiêu tiết kiệm bị lùi",
    "bnpl_cost": "Chi phí trả sau / trả góp",
    "impulse": "Dấu hiệu mua bốc đồng",
}


# ---------- tuning knobs (business rules, not display text) ----------

# Finance
ESSENTIAL_BUFFER_SHARE = 0.15  # share of monthly income kept for food/transport, never counted as spendable
WANTS_CAP_50_30_20 = 0.30
WORK_DAYS_PER_MONTH = 22
WORK_HOURS_PER_DAY = 8
# Saving at the persona's own monthly rate, an item that takes longer than this is out of reach: @taichinh says so and
# points to cheaper models instead of "hẹn mua vào ngày lương" (an RTX 5090 at 437tr was told to wait 9 days for payday).
OUT_OF_REACH_MONTHS = 12

# Shopping, shared by the recommendation card and the alternatives search, so both judge offers the same way.
LOW_PRICE_ANY = 0.5         # < 50% of median: refill/accessory/mis-match, even from an official store
LOW_PRICE_UNOFFICIAL = 0.7  # < 70% of median from a non-official seller: likely fake/used
TRUSTED_SELLER = 40         # seller_trust at or above this ranks above unknown sellers
# A confirmed price this much under the chosen one, at a less trusted seller, is said in the card's caveats (it was
# only in the evidence trail). Picked by Claude 01/12 evening after Khuy's Soundcore retest; not yet checked by Khuy.
LOWER_PRICE_NOTE = 0.15

# Evidence gates of the shopping verdict (evidence.py, shop.recommend). "Mua ngay" needs every gate passed; a gate
# that has too little evidence gives "Cần kiểm thêm" and says which evidence is missing.
# REVIEW_MIN_TRUSTED, REVIEW_BAD_AVG and the two OTHER_SHOP_* numbers were already in shop.py before 01/12 (team
# values, moved here unchanged). Picked by Claude on 01/12 and approved by Khuy on 01/12: REVIEW_GOOD_AVG, the two
# REVIEW_SAMPLE_* numbers, reusing OTHER_SHOP_SAVING as the 3% margin in which a confirmed price beats a cheaper
# comparison-site price, the confidence rule in shop.recommend, and "Mua ở chỗ khác" now needing a trusted offer whose
# price was read on the seller's own page.
REVIEW_MIN_TRUSTED = 3      # reviews with real content needed before the bot says anything about quality
REVIEW_BAD_AVG = 3.5        # adjusted rating below this, on enough reviews -> "Không nên mua"
REVIEW_GOOD_AVG = 4.0       # adjusted rating at or above this, on enough reviews -> quality gate passed
# The reviews the bot reads are the first pages in the platform's own sort order (Tiki: sort=score|desc in
# dataset/crawl.py), not a random sample. When their raw average is this far from the listings' platform-wide rating,
# counted on at least this many times more reviews, the two sources disagree and the bot draws no quality conclusion.
REVIEW_SAMPLE_GAP = 0.5
REVIEW_LIST_MAX = 40     # reviews the web lists under a card (Khoa 01/12: let the user read the 1★ ones); cards live in localStorage
REVIEW_QUOTE_MAX = 300   # characters per listed review
REVIEW_SAMPLE_MIN_RATIO = 3
PRICE_MAX_AGE_H = 24        # a price read longer ago than this, while another row is fresher, is not confirmed
OTHER_SHOP_SAVING = 0.03    # the user's link costs at least 3% more than a trusted confirmed offer -> "Mua ở chỗ khác"
OTHER_SHOP_TRUST = 70       # the user's link seller scores under this while a trusted offer exists -> "Mua ở chỗ khác"

# Price bands for alternatives (fractions of the search cap), so a swap stays a real option, not a toy-tier item.
ALT_FALLBACK_CAP_SHARE = 0.5  # nothing fits the cash on hand: look at items at most half the original price
ALT_MIN_SAVING = 0.1          # "rẻ hơn" without a wallet limit: at least 10% cheaper (Khoa 01/12; picked by Claude)
ALT_WIDE_MIN_SHARE = 0.1      # wide fallback search (nothing fits the cash): anything above 10% of the cap
# "Tìm mẫu rẻ hơn": from half the current product's price (proposed by Claude in the self-review of 01/12 evening,
# Khuy said "fix lại các logic trên"). Before, 10% of the cap gave 245k earbuds for a 2.4tr ANC pair.
ALT_CHEAPER_MIN_SHARE = 0.5
# A live "rẻ hơn" listing needs this many sales unless an official store sells it: Shopee search cards carry no shop
# name, so sales are the only sign that many buyers got the item (picked by Claude 01/12 evening, not yet checked).
ALT_MIN_SOLD = 100


# ---------- rule-based routing vocabulary (accent-folded; fallback when the LLM can't say) ----------

CHEAPER_HINTS = ("re hon", "gia mem", "thap hon", "mau khac", "cai khac", "thay the", "tuong tu", "vua tui")
COMPARE_HINTS = ("so sanh", "so voi", "cai nao hon", "cai nao tot", "cai nao dang mua", "chon cai nao", "2 cai", "hai cai")
SAVE_WATCHLIST_HINTS = ("luu cho nguoi", "luu mon", "dat cho nguoi", "nhac minh cho", "luu lai", "cho ngay luong")
LIST_WATCHLIST_HINTS = ("danh sach cho", "cac mon dang cho", "mon dang cho", "dang luu mon", "mon nao dang cho", "nhung mon dang can nhac")
REJECTION_CUES = ("khong thich", "khong lay", "khong chon", "bo qua", "bo con", "bo mau", "bo cai", "dung goi y", "loai bo", "loai mau", "loai cai")
REJECT_STOPWORDS = frozenset({
    "tai", "nghe", "loa", "may", "dien", "thoai", "dong", "ho", "noi", "chien",
    "khong", "dau", "sua", "rua", "mat", "cho", "nguoi", "pro", "life", "tune", "plus", "mini",
})

# ---------- shopping brief (brief.py): how a budget the user says becomes a price band ----------
# Team defaults, not measured anywhere (no study gives a band width): "tầm X" searches 0.6X..1.2X, "dưới X" 0.3X..X
# (the floor keeps out junk), "rẻ hơn chút" lowers the top by 20%, "mắc hơn" looks at 1.05x..3x the reference price.
BUDGET_ABOUT_LO = 0.6
BUDGET_ABOUT_HI = 1.2
BUDGET_MAX_FLOOR = 0.3
BUDGET_LOWER = 0.8
PRICIER_MIN = 1.05
PRICIER_MAX = 3.0

# review labels: "v2" also counts a review naming a defect or the item's condition as informative ("hộp cũ, trầy, ẩm
# mốc" was LOW_INFO, 02/12). Compare before switching: python -m momo_agent.eval review-diff
REVIEW_SCORER_VERSION = "v1"
