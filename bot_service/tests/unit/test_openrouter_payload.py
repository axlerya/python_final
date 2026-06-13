from unittest.mock import MagicMock

import httpx
import pytest
from langchain_core.messages import HumanMessage

from app.services.openrouter_client import OpenRouterClient, OpenRouterClientError


def test_openrouter_client_uses_configured_model(test_settings, mocker):
    mock_chat = mocker.MagicMock()
    mock_chat.invoke.return_value = MagicMock(content="Ответ LLM")
    mocker.patch.object(OpenRouterClient, "_get_chat", return_value=mock_chat)

    client = OpenRouterClient()
    answer = client.complete("Привет")

    assert answer == "Ответ LLM"
    mock_chat.invoke.assert_called_once()
    messages = mock_chat.invoke.call_args[0][0]
    assert isinstance(messages[0], HumanMessage)
    assert messages[0].content == "Привет"


def test_openrouter_client_passes_model_from_settings(test_settings, mocker):
    captured: dict = {}

    def fake_get_chat(self):
        captured["model"] = self._model
        mock = mocker.MagicMock()
        mock.invoke.return_value = MagicMock(content="ok")
        return mock

    mocker.patch.object(OpenRouterClient, "_get_chat", fake_get_chat)
    client = OpenRouterClient()
    client.complete("test")

    assert captured["model"] == test_settings.openrouter.model


def test_openrouter_client_uses_api_key(test_settings, mocker):
    captured: dict = {}

    class FakeChatOpenRouter:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def invoke(self, _messages):
            return MagicMock(content="ok")

    mocker.patch(
        "app.services.openrouter_client.ChatOpenRouter",
        FakeChatOpenRouter,
    )
    client = OpenRouterClient()
    client.complete("prompt")

    assert captured["api_key"] == test_settings.openrouter.api_key
    assert captured["base_url"] == test_settings.openrouter.base_url.rstrip("/")
    assert captured["max_tokens"] == test_settings.openrouter.max_tokens
    assert captured["timeout"] == int(test_settings.openrouter.timeout_seconds * 1000)


def test_openrouter_client_raises_on_empty_response(mocker):
    mock_chat = mocker.MagicMock()
    mock_chat.invoke.return_value = MagicMock(content="   ")
    mocker.patch.object(OpenRouterClient, "_get_chat", return_value=mock_chat)

    client = OpenRouterClient()
    with pytest.raises(OpenRouterClientError, match="empty response"):
        client.complete("prompt")


def test_openrouter_client_raises_when_api_key_missing(test_settings, monkeypatch):
    monkeypatch.setenv("OPENROUTER__API_KEY", "")
    get_settings = __import__(
        "app.core.config", fromlist=["get_settings"]
    ).get_settings
    get_settings.cache_clear()

    client = OpenRouterClient()
    with pytest.raises(OpenRouterClientError, match="API key"):
        client.complete("prompt")


def test_openrouter_client_handles_http_error(mocker):
    mock_chat = mocker.MagicMock()
    mock_chat.invoke.side_effect = httpx.HTTPError("network down")
    mocker.patch.object(OpenRouterClient, "_get_chat", return_value=mock_chat)

    client = OpenRouterClient()
    with pytest.raises(OpenRouterClientError, match="network error"):
        client.complete("prompt")


def test_openrouter_client_handles_api_status_error(mocker):
    class ApiError(Exception):
        status_code = 401
        message = "Unauthorized"

    mock_chat = mocker.MagicMock()
    mock_chat.invoke.side_effect = ApiError()
    mocker.patch.object(OpenRouterClient, "_get_chat", return_value=mock_chat)

    client = OpenRouterClient()
    with pytest.raises(OpenRouterClientError, match="HTTP 401"):
        client.complete("prompt")


def test_openrouter_client_handles_429_error(mocker):
    class ApiError(Exception):
        status_code = 429
        message = "Rate limit"

    mock_chat = mocker.MagicMock()
    mock_chat.invoke.side_effect = ApiError()
    mocker.patch.object(OpenRouterClient, "_get_chat", return_value=mock_chat)

    client = OpenRouterClient()
    with pytest.raises(OpenRouterClientError, match="HTTP 429"):
        client.complete("prompt")


def test_openrouter_client_handles_500_error(mocker):
    class ApiError(Exception):
        status_code = 500
        message = "Internal error"

    mock_chat = mocker.MagicMock()
    mock_chat.invoke.side_effect = ApiError()
    mocker.patch.object(OpenRouterClient, "_get_chat", return_value=mock_chat)

    client = OpenRouterClient()
    with pytest.raises(OpenRouterClientError, match="HTTP 500"):
        client.complete("prompt")


def test_openrouter_client_handles_timeout_like_error(mocker):
    mock_chat = mocker.MagicMock()
    mock_chat.invoke.side_effect = httpx.ReadTimeout("timeout")
    mocker.patch.object(OpenRouterClient, "_get_chat", return_value=mock_chat)

    client = OpenRouterClient()
    with pytest.raises(OpenRouterClientError):
        client.complete("prompt")


def test_openrouter_client_handles_unhandled_exception(mocker):
    mock_chat = mocker.MagicMock()
    mock_chat.invoke.side_effect = RuntimeError("unexpected")
    mocker.patch.object(OpenRouterClient, "_get_chat", return_value=mock_chat)

    client = OpenRouterClient()
    with pytest.raises(OpenRouterClientError):
        client.complete("prompt")
