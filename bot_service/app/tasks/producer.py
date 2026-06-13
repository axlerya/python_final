from app.infra.celery_app import celery_app

LLM_TASK_NAME = "llm_request"


def enqueue_llm_request(tg_chat_id: int, prompt: str) -> str:
    """Publish LLM request to RabbitMQ (producer). Returns Celery task id."""
    async_result = celery_app.send_task(
        LLM_TASK_NAME,
        args=[tg_chat_id, prompt],
    )
    return async_result.id
