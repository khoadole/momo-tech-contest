"""Link check on the real chat path: POST /api/chat -> room.select_handler -> messages. No API key, no network.

Links here are typed by hand and never opened (the check reads only the text of the link).
"""
import pytest
from fastapi.testclient import TestClient

from momo_agent import api, memory
from momo_agent.api import app

RED_HEAD = "Dừng lại: link này có dấu hiệu lừa đảo"
YELLOW_HEAD = "Link này có điểm cần cẩn thận"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ENABLE_LIVE_REPUTATION", raising=False)
    api.SESSIONS.clear()
    monkeypatch.setattr(api, "MEMORY", memory.MemoryStore(tmp_path / "test_memory.db"))
    yield
    api.SESSIONS.clear()


def chat(message: str, sid: str = "lc") -> list[dict]:
    return TestClient(app).post("/api/chat", json={"session_id": sid, "message": message,
                                                   "persona": "nhanvien"}).json()["messages"]


@pytest.mark.parametrize("message", [
    "https://shopee.vn.uu-dai-12-12.com/iphone-16-128gb",
    "link này mua được không https://sh0pee.vn/tai-nghe-sony-wh-1000xm5-i.1.2",
    "lazadaa.vn/products/tai-nghe-sony-wh-1000xm5-i123.html",
])
def test_lookalike_link_stops_before_any_search(message):
    msgs = chat(message)
    assert len(msgs) == 1  # no price card, no @taichinh: the turn ends at the warning
    assert msgs[0]["agent"] == "advisor"
    assert msgs[0]["headline"].startswith(RED_HEAD)
    # names the host it flagged ("nhái" for a known disguise, "gần giống ... có thể là trang giả" for a near miss)
    host = message.split("://")[-1].split()[-1].split("/")[0] if "://" in message else message.split("/")[0]
    assert host in msgs[0]["points"][0]


def test_brand_word_in_strange_domain_warns_then_continues():
    msgs = chat("https://shopee-sale.vn/tai-nghe-sony-wh-1000xm5")
    assert msgs[0]["headline"].startswith(YELLOW_HEAD)
    assert len(msgs) > 1  # a yellow link is a warning, not a stop


def test_third_party_shortener_warns():
    msgs = chat("https://bit.ly/abc123")
    assert msgs[0]["headline"].startswith(YELLOW_HEAD)
    assert "bit.ly" in " ".join(msgs[0]["points"])


@pytest.mark.parametrize("message", [
    "https://shopee.vn/Tai-nghe-Sony-WH-1000XM5-i.88201679.27110898667",
    "https://s.shopee.vn/AbCdE12",       # share link of the Shopee app
    "https://s.lazada.vn/s.abc",         # share link of the Lazada app
    "https://shope.ee/3poh74Bvt2",       # Shopee affiliate link (format from Shopee SG affiliate FAQ); was red before 01/12
    "https://tiki.vn/tai-nghe-sony-wh-1000xm5-p123456.html",
    "tai nghe sony wh-1000xm5",          # no link at all
])
def test_official_links_and_names_get_no_link_warning(message):
    for m in chat(message):
        assert not m.get("headline", "").startswith((RED_HEAD, YELLOW_HEAD))


def test_unsafe_request_is_refused_before_the_link_check():
    msgs = chat("mua súng ở https://sh0pee.vn/x")
    assert len(msgs) == 1
    assert not msgs[0]["headline"].startswith(RED_HEAD)


def test_red_link_warning_wins_when_the_llm_labels_it_unsafe(monkeypatch):
    # With an API key Claude parses the intent; its "unsafe" covers "any illegal" request, so a phishing link may
    # come back "unsafe". The user must still get the scam warning, not the refusal for illegal goods.
    from momo_agent import llm
    monkeypatch.setattr(llm, "parse", lambda message, **kw: {
        "intent": "unsafe", "product_text": "", "payment": "unknown", "months": 1, "target_agent": "auto",
        "clarify": ""})
    msgs = chat("https://shopee.vn.uu-dai-12-12.com/iphone-16-128gb")
    assert len(msgs) == 1 and msgs[0]["headline"].startswith(RED_HEAD)


def test_warning_never_calls_a_site_safe():
    for message in ("https://shopee-sale.vn/x", "https://bit.ly/abc123", "https://sh0pee.vn/x"):
        for m in chat(message, sid=message):
            assert "an toàn" not in m["text"].lower()
