from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from app.core.config import get_settings
from app.core.jwt import InvalidTokenError, TokenExpiredError, decode_and_validate, get_sub
from app.infra.redis import get_redis
from app.tasks.producer import enqueue_llm_request

router = Router()

TOKEN_KEY_PREFIX = "tg:access_token:"


def _token_key(user_id: int) -> str:
    return f"{TOKEN_KEY_PREFIX}{user_id}"


def _token_usage() -> str:
    """HTML-safe usage hint (bot default parse mode is HTML)."""
    return "/token &lt;ваш_access_token&gt;"


def _auth_instructions() -> str:
    auth_url = get_settings().auth_service.url
    return (
        f"Пройдите авторизацию в Auth Service ({auth_url}): "
        "зарегистрируйтесь и выполните вход, чтобы получить access_token.\n"
        "Затем отправьте команду:\n"
        f"{_token_usage()}"
    )


@router.message(Command("token"))
async def cmd_token(message: Message, command: CommandObject) -> None:
    if message.from_user is None:
        return

    if not command.args or not command.args.strip():
        await message.answer(f"Использование: {_token_usage()}")
        return

    token = command.args.strip()

    try:
        payload = decode_and_validate(token)
        get_sub(payload)
    except TokenExpiredError:
        await message.answer(
            "Токен истёк. Получите новый access_token в Auth Service и повторите команду."
        )
        return
    except InvalidTokenError:
        await message.answer(
            "Недействительный токен. Проверьте access_token из Auth Service."
        )
        return

    redis = get_redis()
    await redis.set(_token_key(message.from_user.id), token)
    await message.answer("Токен сохранён. Теперь можете отправлять текстовые сообщения.")


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    await message.answer(
        "Бот LLM-консультаций.\n\n"
        f"{_auth_instructions()}"
    )


@router.message()
async def handle_text(message: Message) -> None:
    if message.from_user is None or not message.text:
        return

    if message.text.startswith("/"):
        return

    redis = get_redis()
    token = await redis.get(_token_key(message.from_user.id))

    if not token:
        await message.answer(
            "Вы не авторизованы.\n\n"
            f"{_auth_instructions()}"
        )
        return

    try:
        payload = decode_and_validate(token)
        get_sub(payload)
    except TokenExpiredError:
        await message.answer(
            "Токен истёк. Получите новый access_token в Auth Service и обновите:\n"
            f"{_token_usage()}"
        )
        return
    except InvalidTokenError:
        await message.answer(
            "Недействительный токен.\n\n"
            f"{_auth_instructions()}"
        )
        return

    task_id = enqueue_llm_request(message.chat.id, message.text)
    await message.answer(
        "Запрос принят и поставлен в очередь. Ответ придёт в этот чат.\n"
        f"ID задачи: {task_id}"
    )
