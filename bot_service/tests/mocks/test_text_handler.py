import inspect

import pytest

from app.bot import handlers
from app.bot.handlers import _token_key, handle_text


@pytest.mark.asyncio
async def test_no_token_does_not_enqueue(
    fake_message, fake_redis, mock_enqueue_llm_request
):
    await handle_text(fake_message)

    mock_enqueue_llm_request.assert_not_called()


@pytest.mark.asyncio
async def test_no_token_returns_auth_message(fake_message, fake_redis):
    await handle_text(fake_message)

    fake_message.answer.assert_awaited()
    text = fake_message.answer.await_args.args[0]
    assert "не авторизованы" in text.lower()
    assert "/token" in text


@pytest.mark.asyncio
async def test_valid_token_enqueues_task(
    fake_message, valid_jwt, fake_redis, mock_enqueue_llm_request
):
    await fake_redis.set(_token_key(fake_message.from_user.id), valid_jwt)

    await handle_text(fake_message)

    mock_enqueue_llm_request.assert_called_once_with(
        fake_message.chat.id,
        fake_message.text,
    )


@pytest.mark.asyncio
async def test_valid_token_returns_accepted_message(
    fake_message, valid_jwt, fake_redis, mock_enqueue_llm_request
):
    await fake_redis.set(_token_key(fake_message.from_user.id), valid_jwt)

    await handle_text(fake_message)

    fake_message.answer.assert_awaited()
    assert "принят" in fake_message.answer.await_args.args[0].lower()


@pytest.mark.asyncio
async def test_handler_does_not_call_openrouter(
    mocker, fake_message, valid_jwt, fake_redis, mock_enqueue_llm_request
):
    openrouter_mock = mocker.patch("app.services.openrouter_client.OpenRouterClient")
    await fake_redis.set(_token_key(fake_message.from_user.id), valid_jwt)

    await handle_text(fake_message)

    openrouter_mock.assert_not_called()


@pytest.mark.asyncio
async def test_invalid_token_does_not_enqueue(
    fake_message, invalid_jwt, fake_redis, mock_enqueue_llm_request
):
    await fake_redis.set(_token_key(fake_message.from_user.id), invalid_jwt)

    await handle_text(fake_message)

    mock_enqueue_llm_request.assert_not_called()


@pytest.mark.asyncio
async def test_invalid_token_returns_rejection(
    fake_message, invalid_jwt, fake_redis
):
    await fake_redis.set(_token_key(fake_message.from_user.id), invalid_jwt)

    await handle_text(fake_message)

    fake_message.answer.assert_awaited()
    assert "недейств" in fake_message.answer.await_args.args[0].lower()


@pytest.mark.asyncio
async def test_expired_token_does_not_enqueue(
    fake_message, expired_jwt, fake_redis, mock_enqueue_llm_request
):
    await fake_redis.set(_token_key(fake_message.from_user.id), expired_jwt)

    await handle_text(fake_message)

    mock_enqueue_llm_request.assert_not_called()


@pytest.mark.asyncio
async def test_expired_token_returns_expired_message(
    fake_message, expired_jwt, fake_redis
):
    await fake_redis.set(_token_key(fake_message.from_user.id), expired_jwt)

    await handle_text(fake_message)

    fake_message.answer.assert_awaited()
    assert "истёк" in fake_message.answer.await_args.args[0].lower()


@pytest.mark.asyncio
async def test_command_like_text_is_ignored(
    fake_message, fake_redis, mock_enqueue_llm_request
):
    fake_message.text = "/unknown"

    await handle_text(fake_message)

    mock_enqueue_llm_request.assert_not_called()
    fake_message.answer.assert_not_awaited()


def test_handlers_publish_only_via_producer():
    source = inspect.getsource(handlers)
    assert "enqueue_llm_request" in source
    assert "llm_request.delay" not in source
    assert "OpenRouterClient" not in source
