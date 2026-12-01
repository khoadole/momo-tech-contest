"""The web keeps its own copy of some Vietnamese labels (web/src/app/page.tsx). Until the API sends labels itself,
this test keeps both copies saying the same thing: on 01/12 they had already drifted ("trang chuỗi bán lẻ" vs
"Trang các chuỗi bán lẻ"), and the jargon cleanup of 01/12 had to edit both sides by hand."""
import re
from pathlib import Path

import pytest

from momo_agent import constants, evidence

PAGE = Path(__file__).resolve().parents[2] / "web" / "src" / "app" / "page.tsx"
pytestmark = pytest.mark.skipif(not PAGE.exists(), reason="web/ not checked out")


def _ts_record(name: str) -> dict[str, str]:
    """`const NAME: Record<string, string> = { key: "value", "key": "value" };` from page.tsx."""
    block = re.search(rf"const {name}: Record<string, string> = \{{(.*?)\}};", PAGE.read_text(encoding="utf-8"), re.S)
    assert block, f"{name} not found in page.tsx"
    return {k.strip('"'): v for k, v in re.findall(r'("[^"]+"|\w+)\s*:\s*"([^"]*)"', block.group(1))}


def _same(a: dict[str, str], b: dict[str, str]) -> None:
    first_lower = lambda v: v[:1].lower() + v[1:]  # noqa: E731  (mid-sentence vs start of a row)
    assert {k: first_lower(v) for k, v in a.items()} == {k: first_lower(v) for k, v in b.items()}


def test_check_and_envelope_labels_match_engine():
    _same(_ts_record("CHECK_VI"), constants.CHECK_VI)
    _same(_ts_record("ENVELOPE_LABELS"), constants.ENVELOPE_LABELS)


def test_strategy_labels_match_engine():
    web = dict(re.findall(r'id: "(\w+)",\s*label: "([^"]*)"', PAGE.read_text(encoding="utf-8")))
    _same(web, constants.STRATEGY_VI)


def test_source_names_match_engine():
    web = _ts_record("SOURCE_VI")
    _same(web, {k: v for k, v in evidence.SOURCE_VI.items() if k in web})
    assert set(evidence.SOURCE_VI) <= set(web), "a source the engine names has no label in the web"
