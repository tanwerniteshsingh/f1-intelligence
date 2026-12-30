import pytest
import requests

from app.chatbot import opencode_client


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    @property
    def ok(self):
        return 200 <= self.status_code < 400

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload

    def raise_for_status(self):
        if not self.ok:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def test_generate_response_success(monkeypatch):
    monkeypatch.setenv("OPENCODE_API_KEY", "test-key")
    monkeypatch.delenv("OPENCODE_BASE_URL", raising=False)
    monkeypatch.delenv("OPENCODE_MODEL", raising=False)
    captured = {}

    def fake_post(url, json=None, headers=None, timeout=None):
        captured.update(
            url=url, json=json, headers=headers, timeout=timeout
        )
        return FakeResponse(
            payload={
                "choices": [
                    {"message": {"content": "  SELECT 1;  "}}
                ]
            }
        )

    monkeypatch.setattr(opencode_client.requests, "post", fake_post)

    answer = opencode_client.generate_response(
        [{"role": "user", "content": "hi"}]
    )

    assert answer == "SELECT 1;"
    assert captured["url"] == (
        "https://opencode.ai/inference/go/openai/v1/chat/completions"
    )
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["headers"]["User-Agent"] == "f1-intelligence/1.0"
    assert captured["headers"]["x-opencode-session"]
    assert captured["json"]["model"] == "deepseek-v4.1-flash"
    assert captured["json"]["temperature"] == 0
    assert captured["json"]["stream"] is False


def test_generate_response_uses_env_overrides(monkeypatch):
    monkeypatch.setenv("OPENCODE_API_KEY", "test-key")
    monkeypatch.setenv("OPENCODE_BASE_URL", "https://example.test/api/")
    monkeypatch.setenv("OPENCODE_MODEL", "some-model")
    captured = {}

    def fake_post(url, json=None, headers=None, timeout=None):
        captured.update(url=url, json=json)
        return FakeResponse(
            payload={"choices": [{"message": {"content": "ok"}}]}
        )

    monkeypatch.setattr(opencode_client.requests, "post", fake_post)

    assert opencode_client.generate_response(
        [{"role": "user", "content": "hi"}]
    ) == "ok"
    assert captured["url"] == (
        "https://example.test/api/openai/v1/chat/completions"
    )
    assert captured["json"]["model"] == "some-model"


def test_generate_response_requires_api_key(monkeypatch):
    monkeypatch.delenv("OPENCODE_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENCODE_API_KEY"):
        opencode_client.generate_response(
            [{"role": "user", "content": "hi"}]
        )


def test_generate_response_surfaces_api_error(monkeypatch):
    monkeypatch.setenv("OPENCODE_API_KEY", "test-key")

    def fake_post(url, json=None, headers=None, timeout=None):
        return FakeResponse(
            status_code=402,
            payload={
                "error": {
                    "message": "Your balance is empty."
                }
            },
        )

    monkeypatch.setattr(opencode_client.requests, "post", fake_post)

    with pytest.raises(RuntimeError, match="402"):
        opencode_client.generate_response(
            [{"role": "user", "content": "hi"}]
        )
