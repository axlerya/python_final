import httpx

from app.infra.celery_app import celery_app
from app.infra.redis import get_sync_redis
from app.services.openrouter_client import OpenRouterClient, OpenRouterClientError

TELEGRAM_MESSAGE_LIMIT = 4096
RESULT_KEY_PREFIX = "llm:result:"
RESULT_TTL_SECONDS = 3600


def _result_key(chat_id: int, task_id: str) -> str:
    return f"{RESULT_KEY_PREFIX}{chat_id}:{task_id}"


def _save_result(chat_id: int, task_id: str, answer: str) -> None:
    redis = get_sync_redis()
    redis.setex(_result_key(chat_id, task_id), RESULT_TTL_SECONDS, answer)


def _send_telegram_message(chat_id: int, text: str) -> None:
    from app.core.config import get_settings

    settings = get_settings()
    url = f"https://api.telegram.org/bot{settings.bot.token}/sendMessage"
    response = httpx.post(
        url,
        json={"chat_id": chat_id, "text": text[:TELEGRAM_MESSAGE_LIMIT]},
        timeout=30.0,
    )
    response.raise_for_status()


@celery_app.task(name="llm_request", bind=True)
def llm_request(self, tg_chat_id: int, prompt: str) -> str:
    task_id = self.request.id

    try:
        client = OpenRouterClient()
        answer = client.complete(prompt)
    except OpenRouterClientError as exc:
        error_text = f"Не удалось получить ответ от LLM: {exc}"
        _save_result(tg_chat_id, task_id, error_text)
        _send_telegram_message(tg_chat_id, error_text)
        raise

    _save_result(tg_chat_id, task_id, answer)
    _send_telegram_message(tg_chat_id, answer)
    return answer
