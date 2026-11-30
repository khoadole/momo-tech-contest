"""GET /api/about: the "Minh bạch" panel is computed from the running code, so it must follow the constants."""
from fastapi.testclient import TestClient

from momo_agent import api, constants


def test_about_states_rules_data_limits_and_privacy(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ENABLE_LIVE_REPUTATION", raising=False)
    a = TestClient(api.app).get("/api/about").json()
    assert a["why_use"] and a["limits"] and a["verdicts"]
    assert any("Cần kiểm thêm" == v["verdict"] for v in a["verdicts"])
    rules = " ".join(r["rule"] for r in a["rules"])
    assert f"{constants.REVIEW_MIN_TRUSTED} đánh giá có nội dung" in rules  # thresholds come from constants
    assert all(r["origin"] for r in a["rules"])  # every rule says who set it
    assert "tin bán" in a["data"]["summary"] and a["data"]["per_source"]
    assert a["privacy"]["sent"] == [] and a["privacy"]["nothing_sent"]  # no key, no live lookups: nothing leaves
    assert a["ai"]["on"] is False


def test_about_names_anthropic_when_a_key_is_set(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    monkeypatch.setattr("momo_agent.llm._disabled", False)  # an earlier test may have switched the client off
    a = TestClient(api.app).get("/api/about").json()
    assert any(s["to"].startswith("Anthropic") for s in a["privacy"]["sent"])
