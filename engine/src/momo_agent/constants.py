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

MAX_DISCUSSION_TURNS = 3

VERDICT_VI = {
    "MUA_NGAY": "Mua ngay",
    "MUA_CHO_KHAC": "Mua ở chỗ khác",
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