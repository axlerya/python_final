import inspect

import pytest

from app.bot import handlers
from app.tasks.producer import LLM_TASK_NAME, enqueue_llm_request


@pytest.mark.asyncio
async def test_handler_calls_enqueue_llm_request(
    mocker, fake_message, valid_jwt, fake_redis
):
    enqueue_mock = mocker.patch(
        "app.bot.handlers.enqueue_llm_request",
        return_value="task-id",
    )
    from app.bot.handlers import _token_key, handle_text

    await fake_redis.set(_token_key(fake_message.from_user.id), valid_jwt)
    await handle_text(fake_message)

    enqueue_mock.assert_called_once_with(fake_message.chat.id, fake_message.text)


@pytest.mark.asyncio
async def test_handler_does_not_call_llm_request_directly(
    mocker, fake_message, valid_jwt, fake_redis
):
    direct_task_mock = mocker.patch("app.tasks.llm_tasks.llm_request")
    mocker.patch(
        "app.bot.handlers.enqueue_llm_request",
        return_value="task-id",
    )
    from app.bot.handlers import _token_key, handle_text

    await fake_redis.set(_token_key(fake_message.from_user.id), valid_jwt)
    await handle_text(fake_message)

    direct_task_mock.assert_not_called()


def test_enqueue_llm_request_uses_send_task(mocker):
    async_result = mocker.MagicMock()
    async_result.id = "generated-task-id"
    send_task = mocker.patch(
        "app.tasks.producer.celery_app.send_task",
        return_value=async_result,
    )

    task_id = enqueue_llm_request(67890, "prompt text")

    send_task.assert_called_once_with(
        LLM_TASK_NAME,
        args=[67890, "prompt text"],
    )
    assert task_id == "generated-task-id"


def test_enqueue_llm_request_does_not_connect_to_rabbitmq(mocker):
    mocker.patch(
        "app.tasks.producer.celery_app.send_task",
        return_value=mocker.MagicMock(id="id"),
    )

    enqueue_llm_request(1, "hello")


def test_handler_does_not_create_celery_app():
    source = inspect.getsource(handlers)
    assert "Celery(" not in source
    assert "from celery" not in source


def test_handlers_module_has_no_direct_celery_task_import():
    source = inspect.getsource(handlers)
    assert "from app.tasks.llm_tasks import llm_request" not in source
