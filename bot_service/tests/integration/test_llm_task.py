import pytest

from app.services.openrouter_client import OpenRouterClientError
from app.tasks import llm_tasks


@pytest.fixture
def patched_llm_dependencies(mocker, fake_sync_redis):
    client = mocker.patch.object(llm_tasks, "OpenRouterClient")
    send_message = mocker.patch.object(llm_tasks, "_send_telegram_message")
    return client, send_message, fake_sync_redis


def test_llm_request_calls_openrouter_client(patched_llm_dependencies):
    client_mock, _, _ = patched_llm_dependencies
    client_mock.return_value.complete.return_value = "Ответ LLM"

    result = llm_tasks.llm_request.run(67890, "prompt")

    client_mock.return_value.complete.assert_called_once_with("prompt")
    assert result == "Ответ LLM"


def test_llm_request_saves_result_in_redis(patched_llm_dependencies):
    client_mock, _, fake_sync_redis = patched_llm_dependencies
    client_mock.return_value.complete.return_value = "Saved answer"

    llm_tasks.llm_request.run(67890, "prompt")
    task_id = llm_tasks.llm_request.request.id
    key = llm_tasks._result_key(67890, task_id)

    assert fake_sync_redis.get(key) == "Saved answer"


def test_llm_request_sends_telegram_message(patched_llm_dependencies):
    client_mock, send_message, _ = patched_llm_dependencies
    client_mock.return_value.complete.return_value = "Telegram answer"

    llm_tasks.llm_request.run(67890, "prompt")

    send_message.assert_called_once()
    assert "Telegram answer" in send_message.call_args.args[1]


def test_llm_request_handles_openrouter_error(patched_llm_dependencies):
    client_mock, send_message, fake_sync_redis = patched_llm_dependencies
    client_mock.return_value.complete.side_effect = OpenRouterClientError(
        "OpenRouter API error (HTTP 500): boom"
    )

    with pytest.raises(OpenRouterClientError):
        llm_tasks.llm_request.run(67890, "prompt")

    send_message.assert_called_once()
    assert "Не удалось получить ответ" in send_message.call_args.args[1]
    task_id = llm_tasks.llm_request.request.id
    stored = fake_sync_redis.get(llm_tasks._result_key(67890, task_id))
    assert stored is not None
    assert "Не удалось получить ответ" in stored
