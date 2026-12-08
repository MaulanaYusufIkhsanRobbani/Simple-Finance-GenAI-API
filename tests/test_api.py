from fastapi.testclient import TestClient

from app import main
from app.main import app


client = TestClient(app)


def test_health_and_portfolio_page():
    assert client.get("/health").json() == {"status": "ok"}
    page = client.get("/")
    assert page.status_code == 200
    assert "Make money" in page.text


def test_chat_requires_openrouter_api_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Help me budget"}]},
    )

    assert response.status_code == 503
    assert "OPENROUTER_API_KEY" in response.json()["detail"]


def test_chat_rejects_empty_message():
    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": ""}]},
    )

    assert response.status_code == 422


def test_chat_uses_free_model_and_returns_provider_reply(monkeypatch):
    sent = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "Start with your take-home pay."}}]}

    class FakeClient:
        def __init__(self, timeout):
            assert timeout == 90.0

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, headers, json):
            sent.update(url=url, headers=headers, payload=json)
            return FakeResponse()

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    monkeypatch.setattr(main.httpx, "AsyncClient", FakeClient)

    response = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Help me budget"}]},
    )

    assert response.status_code == 200
    assert response.json() == {
        "reply": "Start with your take-home pay.",
        "model": main.DEFAULT_MODEL,
    }
    assert sent["payload"]["model"] == "nvidia/nemotron-3-ultra-550b-a55b:free"
    assert sent["payload"]["messages"][0]["role"] == "system"
    assert sent["headers"]["Authorization"] == "Bearer test-key"
