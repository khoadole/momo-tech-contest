"""GET /api/about: the "Minh bạch" panel is computed from the running code, so it must follow the constants."""
from fastapi.testclient import TestClient

from momo_agent import api, constants


def test_about_states_rules_data_limits_and_privacy(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ENABLE_LIVE_REPUTATION", raising=False)
    a = TestClient(api.app).get("/api/about").json()
    assert a["why_use"] and a["limits"] and a["verdicts"]
    assert any("Cần kiểm thêm" == v["verdict"] for v in a["verdicts"])
    rules = " ".join(x for r in a["rules"] for x in r["items"])
    assert f"{constants.REVIEW_MIN_TRUSTED} đánh giá có nội dung" in rules  # thresholds come from constants
    assert len({r["step"] for r in a["rules"]}) == len(a["rules"])  # one group per step
    first = a["data"]["groups"][0]
    assert first["title"] == "Dữ liệu đọc sẵn" and "tin bán" in first["items"][0]
    assert a["privacy"]["sent"] == [] and a["privacy"]["nothing_sent"]  # no key, no live lookups: nothing leaves
    assert a["ai"]["on"] is False


def test_about_names_anthropic_when_a_key_is_set(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    monkeypatch.setattr("momo_agent.llm._disabled", False)  # an earlier test may have switched the client off
    a = TestClient(api.app).get("/api/about").json()
    assert any(s["to"].startswith("Anthropic") for s in a["privacy"]["sent"])


def test_about_shows_no_internal_notes_or_file_names(monkeypatch):
    """Khoa 02/12: who approved a rule and the server's file names are for the team, not the page."""
    import re
    monkeypatch.setenv("ENABLE_RETAIL_PAGES", "1")
    a = TestClient(api.app).get("/api/about").json()
    blob = re.sub(r"(?i)trình duyệt", "", str(a))
    assert not re.search(r"duyệt|Khuy|Claude đề xuất|Quy tắc của nhóm|\.db\b|localStorage|dataset/", blob)
    assert not re.search(r"(?<![/\d.])\d{4,}\b", " ".join(a["data"]["groups"][0]["items"]))  # 6.779, not 6779


def test_health_names_the_code_it_runs():
    h = TestClient(api.app).get("/api/health").json()
    assert set(h) >= {"git_sha", "is_dirty"} and (h["git_sha"] is None or len(h["git_sha"]) >= 7)


def test_verdict_table_lists_only_labels_the_shopping_card_shows():
    """03/12: "Chờ đến ngày lương" stayed in Minh bạch after @muasam's card stopped carrying the wallet verdict."""
    from momo_agent import about
    assert all(v["verdict"] != "Chờ đến ngày lương" for v in about.about()["verdicts"])
