import pytest
from aiogram.filters.command import CommandObject

from app.bot import handlers
from app.bot.handlers import _token_key, cmd_token, handle_text


@pytest.mark.asyncio
async def test_valid_jwt_saved_in_redis(fake_message, valid_jwt, fake_redis):
    command = CommandObject(prefix="/", command="token", args=valid_jwt)

    await cmd_token(fake_message, command)

    stored = await fake_redis.get(_token_key(fake_message.from_user.id))
    assert stored == valid_jwt


@pytest.mark.asyncio
async def test_redis_key_format(fake_message, valid_jwt, fake_redis):
    command = CommandObject(prefix="/", command="token", args=valid_jwt)

    await cmd_token(fake_message, command)

    key = _token_key(fake_message.from_user.id)
    assert key == f"tg:access_token:{fake_message.from_user.id}"
    assert await fake_redis.exists(key)


@pytest.mark.asyncio
async def test_redis_value_equals_passed_jwt(fake_message, valid_jwt, fake_redis):
    command = CommandObject(prefix="/", command="token", args=valid_jwt)

    await cmd_token(fake_message, command)

    assert await fake_redis.get(_token_key(fake_message.from_user.id)) == valid_jwt


@pytest.mark.asyncio
async def test_user_receives_token_accepted_message(fake_message, valid_jwt, fake_redis):
    command = CommandObject(prefix="/", command="token", args=valid_jwt)

    await cmd_token(fake_message, command)

    fake_message.answer.assert_awaited()
    assert "сохранён" in fake_message.answer.await_args.args[0].lower()


@pytest.mark.asyncio
async def test_invalid_jwt_not_saved(fake_message, invalid_jwt, fake_redis):
    command = CommandObject(prefix="/", command="token", args=invalid_jwt)

    await cmd_token(fake_message, command)

    assert await fake_redis.get(_token_key(fake_message.from_user.id)) is None


@pytest.mark.asyncio
async def test_invalid_jwt_user_gets_rejection(fake_message, invalid_jwt, fake_redis):
    command = CommandObject(prefix="/", command="token", args=invalid_jwt)

    await cmd_token(fake_message, command)

    fake_message.answer.assert_awaited()
    assert "недейств" in fake_message.answer.await_args.args[0].lower()


@pytest.mark.asyncio
async def test_token_without_argument_returns_instructions(fake_message):
    command = CommandObject(prefix="/", command="token", args=None)

    await cmd_token(fake_message, command)

    fake_message.answer.assert_awaited()
    assert "/token" in fake_message.answer.await_args.args[0]


@pytest.mark.asyncio
async def test_expired_jwt_not_saved(fake_message, expired_jwt, fake_redis):
    command = CommandObject(prefix="/", command="token", args=expired_jwt)

    await cmd_token(fake_message, command)

    assert await fake_redis.get(_token_key(fake_message.from_user.id)) is None


@pytest.mark.asyncio
async def test_jwt_with_invalid_sub_not_saved(
    fake_message, jwt_with_invalid_uuid_sub, fake_redis
):
    command = CommandObject(
        prefix="/", command="token", args=jwt_with_invalid_uuid_sub
    )

    await cmd_token(fake_message, command)

    assert await fake_redis.get(_token_key(fake_message.from_user.id)) is None


def test_handlers_do_not_import_openrouter():
    import inspect

    source = inspect.getsource(handlers)
    assert "OpenRouterClient" not in source
    assert "openrouter" not in source.lower() or "auth_service" in source
