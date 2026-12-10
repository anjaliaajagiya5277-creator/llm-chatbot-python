from fastapi.testclient import TestClient
import pytest

from app.main import app, get_chatbot, memory

client = TestClient(app)


class FakeChatbot:
    def __init__(self):
        self.calls = []

    def reply(self, message, history):
        self.calls.append((message, history))
        return f"Echo: {message}"


@pytest.fixture(autouse=True)
def fake_model():
    fake = FakeChatbot()
    get_chatbot.cache_clear()
    app.dependency_overrides[get_chatbot] = lambda: fake
    yield fake
    app.dependency_overrides.clear()
    get_chatbot.cache_clear()


def test_status_routes():
    assert client.get("/").json()["status"] == "ok"
    assert "Gemini — AI Chat" in client.get("/ui").text
    assert client.get("/api").status_code == 200
    assert client.get("/health").json() == {"status": "ok"}


def test_chat_returns_session_and_response(fake_model):
    result = client.post("/chat", json={"message": "Hello"})
    assert result.status_code == 200
    assert result.json()["response"] == "Echo: Hello"
    assert result.json()["session_id"]


def test_chat_keeps_context_per_session(fake_model):
    first = client.post("/chat", json={"message": "My name is Sam", "session_id": "s1"})
    client.post("/chat", json={"message": "I like tea", "session_id": "s2"})
    client.post("/chat", json={"message": "What is my name?", "session_id": "s1"})
    assert first.status_code == 200
    assert len(fake_model.calls[-1][1]) == 2
    assert fake_model.calls[-1][1][0]["content"] == "My name is Sam"
    memory.reset("s1")
    memory.reset("s2")


def test_reset_clears_session():
    client.post("/chat", json={"message": "Hi", "session_id": "reset-me"})
    result = client.post("/reset", json={"session_id": "reset-me"})
    assert result.status_code == 200
    assert memory.get("reset-me") == []


def test_history_returns_session_messages():
    session_id = "history-test"
    client.post("/chat", json={"message": "Remember this", "session_id": session_id})
    result = client.get(f"/history/{session_id}")
    assert result.status_code == 200
    assert result.json()["session_id"] == session_id
    assert result.json()["messages"] == [
        {"role": "user", "content": "Remember this"},
        {"role": "assistant", "content": "Echo: Remember this"},
    ]
    memory.reset(session_id)


@pytest.mark.parametrize("payload", [{}, {"message": ""}, {"message": "   "}, {"message": "x" * 4001}])
def test_invalid_chat_payload_is_rejected(payload):
    assert client.post("/chat", json=payload).status_code == 422


def test_missing_api_key_returns_service_unavailable(monkeypatch):
    from app.main import get_settings
    get_settings.cache_clear()
    monkeypatch.setenv("GEMINI_API_KEY", "")
    get_chatbot.cache_clear()
    app.dependency_overrides.pop(get_chatbot, None)
    result = client.post("/chat", json={"message": "Hi"})
    assert result.status_code == 503
    get_settings.cache_clear()
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
