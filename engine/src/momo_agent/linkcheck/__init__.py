"""Link check for the shopping bot: does the link in a chat message show signs of a scam?

Ported on 2026-12-01 from momo-techday-2026 (app/tools/url_parse.py, domain_check.py, reputation.py and app/data/).
Rules (lookalike domain, look-alike characters, IP host, "@" before the host, URL shortener, plain http, blocklist)
run offline on the text of the link: the link is never opened. With env ENABLE_LIVE_REPUTATION=1 the check also asks
RDAP (domain age) and, with GOOGLE_SAFE_BROWSING_KEY, Google Safe Browsing. Thresholds: see domain_check.py
(each one says whether it rests on an outside source or was proposed by Claude and not reviewed yet).

"clear" means "no sign found", never "safe": no rule here can show that a site is honest.
"""
from .domain_check import LEVEL_LABEL_VI, check
from .models import InputKind, ParsedInput, ScamReport, ScamSignal
from .url_parse import parse

__all__ = ["LEVEL_LABEL_VI", "InputKind", "ParsedInput", "ScamReport", "ScamSignal", "check", "check_message",
           "messages"]


def check_message(text: str) -> ScamReport | None:
    """Scam check of the first link in a chat message; None when the message has no link."""
    parsed = parse(text or "")
    if parsed.kind != InputKind.LINK:
        return None
    return check(parsed)


def messages(report: ScamReport, limit: int = 3) -> list[str]:
    """The report's red and yellow sentences, red first, without repeats (info signals are left out)."""
    ordered = [s for s in report.signals if s.level == "red"] + [s for s in report.signals if s.level == "yellow"]
    out: list[str] = []
    for s in ordered:
        if s.message_vi and s.message_vi not in out:
            out.append(s.message_vi)
    return out[:limit]
