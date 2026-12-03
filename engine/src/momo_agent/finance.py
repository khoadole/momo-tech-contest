"""Finance agent: deterministic cash-flow, strategy, and behavioral guardrail checks.

Supports 3 allocation strategies (80_20, 50_30_20, envelopes) plus a default
cooling-off & work-hours overlay, while keeping MoMo core liquidity and BNPL checks mandatory.
"""
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from zoneinfo import ZoneInfo
from .constants import (
    OUT_OF_REACH_MONTHS,
    BNPL_FEE,
    ESSENTIAL_BUFFER_SHARE,
    CATEGORY_TO_ENVELOPE,
    ENVELOPE_LABELS,
    ESSENTIAL_CATEGORIES,
    STRATEGIES,
    WANTS_CAP_50_30_20,
    WORK_DAYS_PER_MONTH,
    WORK_HOURS_PER_DAY,
)

VN = ZoneInfo("Asia/Ho_Chi_Minh")

@dataclass
class Profile:
    name: str
    income: int  # take-home per month
    payday: int  # day of month
    balance: int
    bills: list[tuple[str, int, int]]  # (name, amount, due day)
    bnpl_due: int  # Ví Trả Sau / installment due before next payday
    wants_share: float  # baseline wants share (overridden to WANTS_CAP_50_30_20 in 50_30_20)
    wants_spent: int  # already spent on wants this pay cycle
    goal: dict  # {"name", "target", "saved", "monthly"}
    default_strategy: str = "80_20"
    envelopes: dict[str, dict[str, int]] = field(default_factory=dict)  # {env: {"limit": int, "spent": int}}
    note: str = ""


# Calibrated on NSO Q3/2026: wage workers avg 10.1tr (urban 11.2tr); HCMC room 2-6tr.
PERSONAS = {
    "sinhvien": Profile(
        "Sinh viên năm 3 (TP.HCM)", 6_000_000, 5, 2_400_000,
        [("Tiền trọ ghép", 1_800_000, 10), ("Điện nước", 250_000, 15), ("4G", 90_000, 20)],
        0, 0.10, 250_000,
        {"name": "Laptop học tập", "target": 15_000_000, "saved": 4_000_000, "monthly": 800_000},
        default_strategy="envelopes",
        envelopes={
            "tech": {"limit": 900_000, "spent": 200_000},
            "lifestyle": {"limit": 500_000, "spent": 150_000},
            "home_essential": {"limit": 750_000, "spent": 250_000},
        },
        note="Lương thêm + bố mẹ gửi; thu nhập không đều.",
    ),
    "nhanvien": Profile(
        "Nhân viên mới đi làm (TP.HCM)", 11_200_000, 10, 6_500_000,
        [("Tiền trọ", 3_500_000, 5), ("Điện nước internet", 600_000, 15), ("Gửi về quê", 1_500_000, 12)],
        450_000, 0.10, 400_000,
        {"name": "Quỹ khẩn cấp 3 tháng", "target": 25_000_000, "saved": 6_000_000, "monthly": 1_500_000},
        default_strategy="80_20",
        envelopes={
            "tech": {"limit": 1_000_000, "spent": 200_000},
            "lifestyle": {"limit": 600_000, "spent": 150_000},
            "home_essential": {"limit": 800_000, "spent": 250_000},
        },
    ),
    "giadinh": Profile(
        "Vợ chồng trẻ có con nhỏ (Hà Nội)", 24_000_000, 1, 14_000_000,
        [("Tiền nhà", 6_000_000, 5), ("Sữa + tã", 2_500_000, 8), ("Học phí mầm non", 3_000_000, 10), ("Điện nước", 1_200_000, 15)],
        1_200_000, 0.08, 900_000,
        {"name": "Mua xe máy mới", "target": 40_000_000, "saved": 12_000_000, "monthly": 3_000_000},
        default_strategy="envelopes",
        envelopes={
            "tech": {"limit": 2_800_000, "spent": 300_000},
            "lifestyle": {"limit": 900_000, "spent": 200_000},
            "home_essential": {"limit": 1_000_000, "spent": 300_000},
        },
    ),
}


def profile_from_wallet(w: dict) -> Profile:
    """Profile from the user's own wallet numbers; unset envelopes scale from the nearest persona."""
    ref = min(PERSONAS.values(), key=lambda p: abs(p.income - w["income"]))
    envelopes = w.get("envelopes")
    if envelopes is None:
        envelopes = {env: {"limit": int(round(v["limit"] * w["income"] / ref.income, -3)), "spent": 0}
                     for env, v in ref.envelopes.items()}
    return Profile(
        w["name"], w["income"], w["payday"], w["balance"],
        [(b["name"], b["amount"], b["due_day"]) for b in w["bills"]],
        w["bnpl_due"], 0.10, w.get("wants_spent", 0), dict(w["goal"]),
        default_strategy=w.get("default_strategy", "80_20"),
        envelopes=envelopes, note="Số liệu bạn tự nhập",
    )

def free_next_cycle(p: Profile) -> int:
    """Free cash in a full pay cycle: income after bills, the saving goal, essentials and the usual wants. The same sum
    the pay-later check uses, and the "after payday" end of the price range @taichinh gives for "rẻ hơn" (02/12)."""
    return (p.income - sum(a for _, a, _ in p.bills) - p.goal["monthly"] - round(p.income * ESSENTIAL_BUFFER_SHARE)
            - round(p.income * p.wants_share))


def with_purchases(p: Profile, purchases: list[dict]) -> Profile:
    """The profile after what the user marked bought on a "Sẵn sàng mua" card ("Đã mua · trừ vào ví", 03/12): money
    paid today leaves the balance, a pay-later month falls due before payday, and the price counts against its envelope
    and, unless essential, this month's wants. The list lives in the browser and comes with each question; the web
    shows the same sums (page.tsx withPurchases)."""
    if not purchases:
        return p
    envelopes = {k: dict(v) for k, v in p.envelopes.items()}
    wants = 0
    for b in purchases:
        env = CATEGORY_TO_ENVELOPE.get(b.get("category") or "")
        if env in envelopes:
            envelopes[env]["spent"] += b["price"]
        if (b.get("category") or "") not in ESSENTIAL_CATEGORIES:
            wants += b["price"]
    return replace(p, balance=p.balance - sum(b["pay_now"] for b in purchases),
                   bnpl_due=p.bnpl_due + sum(b["bnpl"] for b in purchases), wants_spent=p.wants_spent + wants,
                   envelopes=envelopes)


def with_limits(p: Profile, limits: dict[str, int]) -> Profile:
    """The profile with the envelope limits the user set (the sliders in the wallet modal, 02/12). Only the groups the
    profile has; what was already spent stays. The persona itself is never changed."""
    return replace(p, envelopes={k: {**v, "limit": limits.get(k, v["limit"])} for k, v in p.envelopes.items()})


@dataclass
class Check:
    key: str
    ok: bool
    value: str
    detail: str

@dataclass
class FinanceVerdict:
    verdict: str  # MUA_DUOC / CAN_NHAC / NEN_CHO
    checks: list[Check] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    summary_public: str = ""
    safe_to_spend: int = 0
    pay_now: int = 0          # what leaves the wallet today (price, 0 for trả sau, one installment for trả góp)
    out_of_reach: bool = False  # saving at the goal rate would take > OUT_OF_REACH_MONTHS
    strategy: str = "80_20"
    max_budget: int | None = None
    envelope_info: dict | None = None
    work_hours: float = 0.0
    cooling_days: int = 0
    is_essential: bool = False


def _vnd(x: int) -> str:
    return f"{int(round(x)):,}đ".replace(",", ".")


def _span(days: float) -> str:
    """A duration people can read: "12 ngày", "~5 tháng", "~24 năm" (not "8748 ngày")."""
    if days < 60:
        return f"{days:.0f} ngày"
    if days < 730:
        return f"~{days / 30.4:.0f} tháng"
    return f"~{days / 365:.0f} năm"


def _days_until(today: date, dom: int) -> int:
    """Days until the next day-of-month `dom` (0 = today)."""
    dom = min(dom, 28)
    if today.day <= dom:
        return dom - today.day
    nxt = date(today.year + (today.month == 12), today.month % 12 + 1, dom)
    return (nxt - today).days

def _evaluate_allocation(
    price: int,
    profile: Profile,
    strategy: str,
    category: str | None,
    is_essential: bool,
    work_days: float,
) -> tuple[Check, int | None, dict | None]:
    """
    Evaluate the active monthly allocation strategy for the item price.

    Arguments:
    ----------
        price: int
            Item price in VND
        profile: Profile
            User financial profile containing income, wants, spent, and envelopes.
        strategy: str
            Active allocation strategy code (80_20 / 50_30_20 / envelopes).
        category: str | None
            Product category, mapped to an envelope.
        is_essential: bool
            Whether the product is an essential good (grocery/health).
        work_days: float
            Equivalent working days for the item price.
    
    Returns:
    --------
        tuple[Check, int | None, dict | None]
            Strategy check result, optinal max_budget cap when over limit, and envelope metadat.
    """
    # [01]: Exempt essential categories (grocery, health) from discretionary caps
    if is_essential:
        return (
            Check(
                "wants_budget",
                True,
                "Miễn kiểm tra (thiết yếu)",
                f"Nhóm thiết yếu ({category}) không bị giới hạn chi sở thích hay hạn mức nhóm; chỉ kiểm tra ví còn đủ tiền.",
            ),
            None,
            None,
        )

    # [02]: 80/20 (Pay Yourself First) skips wants categorization once savings & liquidity pass
    if strategy == "80_20":
        return (
            Check(
                "wants_budget",
                True,
                "Không giới hạn theo nhóm",
                f"Quy tắc Ưu tiên giữ tiết kiệm không chia hạn mức theo nhóm chi tiêu (món này tương đương {work_days:.1f} ngày công).",
            ),
            None,
            None,
        )

    # [03]: 50/30/20 enforces the 30% wants cap and exposes remaining budget if exceeded
    if strategy == "50_30_20":
        wants_cap = int(profile.income * WANTS_CAP_50_30_20)
        wants_remaining = max(0, wants_cap - profile.wants_spent)
        excess = max(0, price - wants_remaining)
        within_cap = price <= wants_remaining
        max_budget = None if within_cap else wants_remaining
        detail = (
            f"Trần chi sở thích (30% thu nhập) = {_vnd(wants_cap)}, đã chi {_vnd(profile.wants_spent)}, còn {_vnd(wants_remaining)} "
            f"(tương đương {work_days:.1f} ngày công)."
        )
        if not within_cap:
            detail += f" Vượt trần {_vnd(excess)}."
        return Check("wants_budget", within_cap, f"còn {_vnd(wants_remaining)}", detail), max_budget, None
    
    # [04]: Digital Envelops enforces hard cap on the mapped category envelop
    env_key = CATEGORY_TO_ENVELOPE.get(category or "", "tech")
    env_cfg = profile.envelopes.get(env_key, {
        "limit": int(profile.income * profile.wants_share),
        "spent": profile.wants_spent
        }
    )
    env_limit = env_cfg["limit"]
    env_spent = env_cfg["spent"]
    env_remaining = max(0, env_limit - env_spent)
    within_env = price <= env_remaining
    env_label = ENVELOPE_LABELS.get(env_key, env_key)
    
    envelope_info = {
        "key": env_key,
        "label": env_label,
        "limit": env_limit,
        "spent": env_spent,
        "remaining": env_remaining,
    }

    max_budget = None if within_env else env_remaining
    detail = f"Nhóm {env_label}: hạn mức {_vnd(env_limit)}, đã dùng {_vnd(env_spent)}, còn {_vnd(env_remaining)}."
    if not within_env:
        detail += f" Thiếu {_vnd(price - env_remaining)} (không lấy bù từ nhóm khác)."
    return Check("wants_budget", within_env, f"{env_label}: còn {_vnd(env_remaining)}", detail), max_budget, envelope_info

def _evaluate_cooling_off(
    price: int,
    profile: Profile,
    is_essential: bool,
    now: datetime,
    days_to_payday: int,
) -> tuple[Check, float, int]:
    """
    Compute work-hours equivalent and tiered cooling-off period overlay.

    Arguments:
    -----------
    price: int
        Item price in VND.
    profile: Profile
        User financial profile containing monthly income.
    is_essential: bool
        Whether the item is exempt from cooling-off checks.
    now: datetime
        Current local datetime in Asia/Ho_Chi_Minh.
    days_to_payday: int
        Days remaining until next payday.

    Returns:
    -------
    tuple[Check, float, int]
        Impulse/cooling-off Check, work_hours float, and recommended cooling_days int.
    """
    # [01]: Convert price to labor hours
    hourly_wage = max(1.0, profile.income / (WORK_DAYS_PER_MONTH * WORK_HOURS_PER_DAY))
    work_hours = round(price / hourly_wage, 1)

    if is_essential:
        return (
            Check(
                "impulse",
                True,
                "Miễn chờ nguội",
                f"Món thiết yếu (~{work_hours:.1f} giờ công), không áp dụng thời gian chờ nguội.",
            ),
            work_hours,
            0,
        )

    # [02]: Determine tiered cooling-off duration from income share and late-night flag
    income_ratio = price / max(1, profile.income)
    is_late_night = now.hour >= 23 or now.hour < 5
    reasons: list[str] = []
    cooling_days = 0

    if is_late_night:
        reasons.append("mua lúc khuya (23h-5h)")
        cooling_days = max(cooling_days, 1)

    if income_ratio >= 1:
        reasons.append(f"bằng ~{income_ratio:.0f} tháng thu nhập")
        cooling_days = max(cooling_days, 7)
    elif income_ratio > 0.35:
        reasons.append(f">{35}% thu nhập tháng ({income_ratio:.0%})")
        cooling_days = max(cooling_days, 7)
    elif income_ratio > 0.20:
        reasons.append(f"20-35% thu nhập tháng ({income_ratio:.0%})")
        cooling_days = max(cooling_days, 3)
    elif income_ratio >= 0.10:
        reasons.append(f"10-20% thu nhập tháng ({income_ratio:.0%})")
        cooling_days = max(cooling_days, 1)

    if cooling_days > 0:
        wait_label = "24 giờ" if cooling_days == 1 else f"{cooling_days} ngày"
        if cooling_days >= 7 and days_to_payday > 0 and income_ratio < 1:  # payday does not cover months of income
            wait_label = f"{cooling_days} ngày (hoặc chờ đến ngày lương còn {days_to_payday} ngày)"
        detail = (
            f"Quy đổi {f'~{income_ratio:.0f} tháng lương' if income_ratio >= 1 else f'~{work_hours:.1f} giờ công'} "
            f"({', '.join(reasons)}). "
            f"Đề xuất đặt trạng thái chờ nguội {wait_label} trước khi chốt."
        )
        size = f"~{income_ratio:.0f} tháng lương" if income_ratio >= 1 else f"~{work_hours:.0f}h công"
        return Check("impulse", False, f"Chờ {cooling_days} ngày ({size})", detail), work_hours, cooling_days

    return (
        Check(
            "impulse",
            True,
            f"Không (~{work_hours:.1f}h công)",
            f"Tương đương {work_hours:.1f} giờ công, chưa chạm ngưỡng kích hoạt chờ nguội.",
        ),
        work_hours,
        0,
    )

def check(
    price: int,
    p: Profile,
    payment: str = "tra_ngay",
    months: int = 1,
    now: datetime | None = None,
    strategy: str | None = None,
    category: str | None = None,
) -> FinanceVerdict:
    """Run all mandatory MoMo checks, active allocation strategy, and cooling-off overlay.

    Arguments:
    -----------
    price: int
        Item price in VND.
    p: Profile
        Selected user financial profile.
    payment: str
        Payment mode: "tra_ngay", "tra_sau", or "tra_gop".
    months: int
        Number of installment months when using BNPL/installment.
    now: datetime | None
        Optional timestamp override for deterministic testing.
    strategy: str | None
        Allocation strategy ("80_20", "50_30_20", "envelopes"); defaults to profile.default_strategy.
    category: str | None
        Product category for envelope lookup and essential-item exemption.

    Returns:
    -------
    FinanceVerdict
        Structured financial verdict, 5 visible checks, action list, and budget metadata.
    """
    # [01]: Resolve active strategy, essential flag, and days remaining until payday
    active_strategy = strategy if strategy in STRATEGIES else p.default_strategy
    is_essential = (category or "") in ESSENTIAL_CATEGORIES
    now = now or datetime.now(VN)
    today = now.date()
    days = _days_until(today, p.payday)

    # [02]: Mandatory MoMo core liquidity check (safe-to-spend + next-cycle BNPL check)
    bills_due = sum(a for _, a, d in p.bills if _days_until(today, d) < days)
    goal_left_this_month = p.goal["monthly"]
    buffer = round(p.income * ESSENTIAL_BUFFER_SHARE * days / 30)
    safe = p.balance - bills_due - p.bnpl_due - goal_left_this_month - buffer
    pay_now = price if payment == "tra_ngay" else (0 if payment == "tra_sau" else price / months)

    checks: list[Check] = []
    detail = (
        f"Số dư {_vnd(p.balance)} − hóa đơn trước ngày lương {_vnd(bills_due)} − trả sau đến hạn {_vnd(p.bnpl_due)}"
        f" − để dành {_vnd(goal_left_this_month)} − chi tiêu thiết yếu {days} ngày {_vnd(buffer)}."
    )
    ok_now = pay_now <= safe
    if payment != "tra_ngay":
        # [02.1] Deferred payment (full amount due next cycle); installments (split across months + maintenance fee).
        per_month = price / months + BNPL_FEE
        free_next = free_next_cycle(p)
        ok_now = ok_now and per_month <= free_next
        detail += (
            f" Kỳ sau phải trả {_vnd(per_month)}/tháng; tiền rảnh kỳ sau ước {_vnd(max(0, free_next))} "
            f"(sau hóa đơn, tiết kiệm, thiết yếu và chi tiêu thường kỳ)."
        )

    checks.append(Check("safe_to_spend", ok_now, _vnd(safe), detail))

    # [03]: Evaluate active allocation strategy (80_20 / 50_30_20 / envelopes)
    work_days = price / (p.income / WORK_DAYS_PER_MONTH)
    alloc_check, strategy_max_budget, envelope_info = _evaluate_allocation(
        price, p, active_strategy, category, is_essential, work_days
    )
    checks.append(alloc_check)

    # [04]: Compute goal delay ONLY on the shortfall exceeding safe_to_spend (avoid double-counting locked savings)
    cash_shortfall = max(0, round(pay_now) - max(0, safe))
    delay = cash_shortfall / (p.goal["monthly"] / 30) if cash_shortfall > 0 else 0.0
    goal_detail = (
        f"Không làm chậm mục tiêu '{p.goal['name']}' vì tiền rảnh sau khi đã trích quỹ vẫn đủ."
        if cash_shortfall == 0
        else f"Thiếu {_vnd(cash_shortfall)} tiền rảnh: mục tiêu '{p.goal['name']}' bị lùi khoảng {_span(delay)} nếu rút bù từ quỹ."
    )
    checks.append(Check("goal_delay", True if is_essential else delay <= 14, _span(delay), goal_detail))

    # [05]: Mandatory MoMo Ví Trả Sau / BNPL real-cost & cash-opportunity optimization check
    unnecessary_bnpl = False
    fee = 0
    if payment == "tra_ngay":
        checks.append(Check("bnpl_cost", True, "0đ", "Trả ngay, không có phí trả sau."))
    else:
        fee = BNPL_FEE * months
        fee_ratio = fee / max(1, price)
        effective_apr = fee_ratio * (12.0 / max(1, months))
        unnecessary_bnpl = price <= safe
        bnpl_ok = (fee_ratio <= 0.05) and (not unnecessary_bnpl)
        bnpl_detail = (
            f"Phí Ví Trả Sau {_vnd(BNPL_FEE)}/tháng × {months} tháng = {_vnd(fee)} (~{effective_apr:.0%}/năm); "
            "trễ hạn phạt 21% dư nợ quá hạn."
        )
        if unnecessary_bnpl:
            bnpl_detail += f" Bạn đang đủ tiền mặt trả ngay: trả ngay tiết kiệm được {_vnd(fee)}."
        checks.append(Check("bnpl_cost", bnpl_ok, f"{_vnd(fee)} ({fee_ratio:.1%})", bnpl_detail))

    # [06]: Evaluate behavioral cooling-off & work-hours overlay
    impulse_check, work_hours, cooling_days = _evaluate_cooling_off(price, p, is_essential, now, days)
    checks.append(impulse_check)

    # [07]: Derive final verdict and concrete recommended actions
    ok_map = {x.key: x.ok for x in checks}
    if not ok_map["safe_to_spend"]:
        verdict = "NEN_CHO"
    elif active_strategy == "envelopes" and not ok_map["wants_budget"] and not is_essential:
        verdict = "NEN_CHO"
    elif not all(ok_map.values()):
        verdict = "CAN_NHAC"
    else:
        verdict = "MUA_DUOC"

    effective_max_budget = strategy_max_budget
    if effective_max_budget is not None and safe >= 0:
        effective_max_budget = min(effective_max_budget, max(0, safe))

    months_needed = -(-price // max(1, p.goal["monthly"]))
    out_of_reach = not is_essential and not ok_map["safe_to_spend"] and months_needed > OUT_OF_REACH_MONTHS
    actions: list[str] = []
    if out_of_reach:  # waiting for payday or a cooling-off cannot fix this; say so once
        actions.append(
            f"Món này bằng khoảng {price / max(1, p.income):.0f} tháng lương; để dành {_vnd(p.goal['monthly'])}/tháng "
            f"cũng mất {_span(months_needed * 30.4)}. Nên chọn mẫu rẻ hơn thay vì hẹn ngày lương."
        )
    elif not ok_map["safe_to_spend"]:
        actions.append(f"Hẹn mua vào ngày lương ({p.payday}) — còn {days} ngày.")
        if price > p.income * 0.5:
            actions.append(f"Hoặc lập kế hoạch để dành {_vnd(p.goal['monthly'])}/tháng × {months_needed} tháng.")
    if not ok_map["wants_budget"]:
        if active_strategy == "envelopes" and envelope_info:
            actions.append(
                f"Nhóm {envelope_info['label']} còn {_vnd(envelope_info['remaining'])}: "
                f"chọn mẫu trong tầm giá này hoặc để dành phần còn lại sang tháng sau."
            )
        elif active_strategy == "50_30_20":
            actions.append("Vượt trần chi sở thích (30% thu nhập): cân nhắc mẫu vừa phần quỹ còn lại hoặc dời sang kỳ lương sau.")
    if payment != "tra_ngay" and unnecessary_bnpl:
        actions.append(f"Chuyển sang trả ngay để tiết kiệm {_vnd(fee)} phí Ví Trả Sau.")
    elif payment != "tra_ngay" and not ok_map["bnpl_cost"]:
        actions.append("Trả ngay rẻ hơn trả sau cho món giá trị nhỏ.")
    if not ok_map["impulse"] and not out_of_reach:
        wait_txt = "24 giờ" if cooling_days == 1 else f"{cooling_days} ngày"
        actions.append(f"Đặt trạng thái đề xuất chờ nguội {wait_txt} trước khi xác nhận mua.")

    public = {
        "MUA_DUOC": "Hợp với ví của bạn lúc này.",
        "CAN_NHAC": "Mua được nhưng có điểm cần cân nhắc (xem riêng).",
        "NEN_CHO": "Nên chờ hoặc giảm ngân sách món này (chi tiết chỉ mình bạn thấy).",
    }[verdict]

    return FinanceVerdict(
        verdict=verdict,
        checks=checks,
        actions=actions,
        summary_public=public,
        strategy=active_strategy,
        safe_to_spend=safe,
        pay_now=round(pay_now),
        out_of_reach=out_of_reach,
        max_budget=effective_max_budget,
        envelope_info=envelope_info,
        work_hours=work_hours,
        cooling_days=cooling_days,
        is_essential=is_essential,
    )
