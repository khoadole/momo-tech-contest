"""Data shapes of the link check. Copied from momo-techday-2026 app/models.py (input and scam report only).

Kept as pydantic models so the rules below stay identical to the version they were tested in.
"""
from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field

Level = Literal["red", "yellow", "info"]


class InputKind(str, Enum):
    LINK = "link"
    NAME = "name"


class ParsedInput(BaseModel):
    raw: str
    kind: InputKind
    url: Optional[str] = None
    host: Optional[str] = None            # lowercased hostname, no port, no trailing dot
    platform: Optional[str] = None        # "shopee" | "lazada" | "tiki" | "tiktok" | None (unknown shop)
    product_name: Optional[str] = None    # from the URL slug, or the text itself for NAME input
    item_id: Optional[str] = None
    shop_id: Optional[str] = None


class ScamSignal(BaseModel):
    code: str                             # e.g. "R1_LOOKALIKE_DOMAIN"
    level: Level
    message_vi: str                       # one plain Vietnamese sentence for the chat
    evidence: str = ""                    # the concrete value that triggered it
    source: str = ""                      # where the rule comes from (doc URL, or "Quy tắc của nhóm")


class ScamReport(BaseModel):
    level: Literal["red", "yellow", "clear", "unknown"]
    signals: list[ScamSignal] = Field(default_factory=list)
