import main
import pytest
from fastapi.testclient import TestClient

client = TestClient(main.app)


@pytest.fixture(autouse=True)
def reset_rate_limit_state():
    getattr(main, "_request_timestamps", {}).clear()


class FakeGeminiModels:
    def __init__(self, outcome):
        self.outcome = outcome

    def generate_content(self, **kwargs):
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return type("Response", (), {"text": self.outcome})()


class FakeGeminiClient:
    def __init__(self, outcome):
        self.models = FakeGeminiModels(outcome)


class FakeGroq:
    def __init__(self, outcome):
        self.outcome = outcome
        self.chat = type("Chat", (), {})()
        self.chat.completions = self
        self.calls = 0
        self.last_kwargs = None

    def create(self, **kwargs):
        self.calls += 1
        self.last_kwargs = kwargs
        if isinstance(self.outcome, Exception):
            raise self.outcome
        message = type("Message", (), {"content": self.outcome})()
        choice = type("Choice", (), {"message": message})()
        return type("Completion", (), {"choices": [choice]})()


def setup_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("GROQ_API_KEY", "test-groq-key")


def test_gemini_success_does_not_call_groq(monkeypatch):
    setup_env(monkeypatch)
    monkeypatch.setattr(main.genai, "Client", lambda **kwargs: FakeGeminiClient("Gemini javobi"))
    groq = FakeGroq("Groq javobi")
    monkeypatch.setattr(main, "Groq", lambda **kwargs: groq)

    response = client.post("/chat", json={"message": "Salom"})

    assert response.status_code == 200
    assert response.json() == {"answer": "Gemini javobi", "provider": "Gemini"}
    assert groq.calls == 0


def test_gemini_quota_uses_groq_fallback(monkeypatch):
    setup_env(monkeypatch)
    monkeypatch.setattr(main.genai, "Client", lambda **kwargs: FakeGeminiClient(Exception("429 RESOURCE_EXHAUSTED quota")))
    groq = FakeGroq("Groq javobi")
    monkeypatch.setattr(main, "Groq", lambda **kwargs: groq)

    response = client.post("/chat", json={"message": "Salom"})

    assert response.status_code == 200
    assert response.json() == {"answer": "Groq javobi", "provider": "Groq"}
    assert groq.calls == 1
    assert groq.last_kwargs["model"] == "openai/gpt-oss-20b"


def test_gemini_quota_without_groq_key_returns_setup_error(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(main.genai, "Client", lambda **kwargs: FakeGeminiClient(Exception("429 quota exceeded")))

    response = client.post("/chat", json={"message": "Salom"})

    assert response.status_code == 503
    assert "GROQ_API_KEY" in response.json()["detail"]


def test_non_quota_gemini_error_does_not_call_groq(monkeypatch):
    setup_env(monkeypatch)
    monkeypatch.setattr(main.genai, "Client", lambda **kwargs: FakeGeminiClient(Exception("invalid API key")))
    groq = FakeGroq("Groq javobi")
    monkeypatch.setattr(main, "Groq", lambda **kwargs: groq)

    response = client.post("/chat", json={"message": "Salom"})

    assert response.status_code == 502
    assert groq.calls == 0


def test_groq_failure_returns_safe_error(monkeypatch):
    setup_env(monkeypatch)
    monkeypatch.setattr(main.genai, "Client", lambda **kwargs: FakeGeminiClient(Exception("429 quota exceeded")))
    monkeypatch.setattr(main, "Groq", lambda **kwargs: FakeGroq(Exception("secret provider traceback")))

    response = client.post("/chat", json={"message": "Salom"})

    assert response.status_code == 502
    assert "secret provider traceback" not in response.text
    assert "Groq" in response.json()["detail"]


def test_health_reports_key_presence_without_exposing_keys(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "private-gemini-value")
    monkeypatch.setenv("GROQ_API_KEY", "private-groq-value")

    response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["gemini_configured"] is True
    assert payload["groq_configured"] is True
    assert payload["provider_order"] == ["Gemini", "Groq (quota fallback)"]
    assert "private-gemini-value" not in response.text
    assert "private-groq-value" not in response.text


def test_empty_groq_answer_returns_clear_error(monkeypatch):
    setup_env(monkeypatch)
    monkeypatch.setattr(main.genai, "Client", lambda **kwargs: FakeGeminiClient(Exception("429 quota exceeded")))
    monkeypatch.setattr(main, "Groq", lambda **kwargs: FakeGroq("   "))

    response = client.post("/chat", json={"message": "Salom"})

    assert response.status_code == 502
    assert response.json()["detail"] == "Groq AI bo‘sh javob qaytardi."


def test_chat_rate_limits_repeated_requests_globally(monkeypatch):
    setup_env(monkeypatch)
    monkeypatch.setattr(main.genai, "Client", lambda **kwargs: FakeGeminiClient("Javob"))

    responses = [client.post("/chat", json={"message": "Salom"}) for _ in range(11)]

    assert all(response.status_code == 200 for response in responses[:10])
    assert responses[10].status_code == 429
    assert "Juda ko‘p so‘rov" in responses[10].json()["detail"]
