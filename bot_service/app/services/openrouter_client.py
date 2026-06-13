from __future__ import annotations

import httpx
from langchain_core.messages import HumanMessage
from langchain_openrouter import ChatOpenRouter

from app.core.config import get_settings

try:
    from openrouter import errors as openrouter_errors
except ImportError:  # pragma: no cover
    openrouter_errors = None  # type: ignore[assignment]


class OpenRouterClientError(RuntimeError):
    """Raised when OpenRouter request fails."""


class OpenRouterClient:
    def __init__(self) -> None:
        settings = get_settings().openrouter
        self._model = settings.model
        self._api_key = settings.api_key
        self._base_url = settings.base_url.rstrip("/")
        self._max_tokens = settings.max_tokens
        self._timeout_ms = int(settings.timeout_seconds * 1000)
        self._chat: ChatOpenRouter | None = None

    def _get_chat(self) -> ChatOpenRouter:
        if self._chat is None:
            self._chat = ChatOpenRouter(
                model=self._model,
                api_key=self._api_key,
                base_url=self._base_url,
                max_tokens=self._max_tokens,
                timeout=self._timeout_ms,
                max_retries=0,
            )
        return self._chat

    def complete(self, prompt: str) -> str:
        if not self._api_key:
            raise OpenRouterClientError("OpenRouter API key is not configured")

        try:
            message = self._get_chat().invoke([HumanMessage(content=prompt)])
        except httpx.HTTPError as exc:
            raise OpenRouterClientError(
                f"OpenRouter network error: {exc}"
            ) from exc
        except Exception as exc:
            if self._is_api_response_error(exc):
                raise OpenRouterClientError(
                    self._format_response_error(exc)
                ) from exc
            raise OpenRouterClientError(
                f"OpenRouter request failed: {exc}"
            ) from exc

        content = message.content
        if not isinstance(content, str) or not content.strip():
            raise OpenRouterClientError("OpenRouter returned an empty response")

        return content.strip()

    @staticmethod
    def _is_api_response_error(exc: Exception) -> bool:
        if openrouter_errors is not None and isinstance(
            exc, openrouter_errors.OpenRouterDefaultError
        ):
            return True

        status_code = getattr(exc, "status_code", None)
        return isinstance(status_code, int) and status_code >= 400

    @staticmethod
    def _format_response_error(exc: Exception) -> str:
        status_code = getattr(exc, "status_code", None)
        message = getattr(exc, "message", None) or str(exc)
        if status_code is not None:
            return f"OpenRouter API error (HTTP {status_code}): {message}"
        return f"OpenRouter API error: {message}"
