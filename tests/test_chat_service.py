from unittest.mock import Mock

import pytest
from groq.types.chat.chat_completion_message import ChatCompletionMessage
from groq.types.chat.chat_completion_message_tool_call import (
    ChatCompletionMessageToolCall,
    Function,
)
from pydantic import ValidationError

from pm_hook.core.exceptions import AppError
from pm_hook.exceptions.llm_exceptions import LLMResponseError, LLMTimeoutError
from pm_hook.schemas.scope import ScopeCategory, ScopeClassification
from pm_hook.schemas.task import CreateTaskRequest
from pm_hook.services import chat_service
from pm_hook.tools.registry import ToolNotFoundError


def make_scope(category: ScopeCategory) -> ScopeClassification:
    return ScopeClassification(category=category, reason="test")


def make_text_message(content: str) -> ChatCompletionMessage:
    return ChatCompletionMessage(role="assistant", content=content)


def make_tool_message(
    call_id: str,
    tool_name: str,
    arguments: str,
) -> ChatCompletionMessage:
    return ChatCompletionMessage(
        role="assistant",
        content=None,
        tool_calls=[
            ChatCompletionMessageToolCall(
                id=call_id,
                type="function",
                function=Function(
                    name=tool_name,
                    arguments=arguments,
                ),
            )
        ],
    )


@pytest.fixture
def fake_groq(monkeypatch):
    """Replace the real Groq client with a controllable fake."""
    fake = Mock()
    monkeypatch.setattr(chat_service, "groq_client", fake)
    return fake


@pytest.fixture
def fake_registry(monkeypatch):
    """Replace the registry and the schema converter (no real tools needed)."""
    registry = Mock()
    monkeypatch.setattr(chat_service, "tool_registry", registry)
    monkeypatch.setattr(
        chat_service,
        "convert_tools_schema_to_groq_schema",
        lambda _registry: [],
    )
    return registry


def use_scope(monkeypatch, category: ScopeCategory) -> None:
    monkeypatch.setattr(
        chat_service,
        "classify_request",
        lambda message: make_scope(category),
    )


# ---------------------------------------------------------------------------
# Non-tool paths
# ---------------------------------------------------------------------------


def test_normal_text_response(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_text_message("Hello there")

    result = chat_service.process_chat_message(
        message="hi",
        project_id=1,
        db=Mock(),
    )

    assert result.success is True
    assert result.response == "Hello there"
    assert result.tool_name is None
    assert result.tool_result is None


def test_out_of_scope_short_circuits(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.OUT_OF_SCOPE)

    result = chat_service.process_chat_message(
        message="what's the weather?",
        project_id=1,
        db=Mock(),
    )

    assert result.success is True
    assert "project management" in result.response
    assert fake_groq.generate_response.call_count == 0


def test_needs_clarification_short_circuits(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.NEEDS_CLARIFICATION)

    result = chat_service.process_chat_message(
        message="do the thing",
        project_id=1,
        db=Mock(),
    )

    assert result.success is True
    assert "clarify" in result.response
    assert fake_groq.generate_response.call_count == 0


# ---------------------------------------------------------------------------
# Successful tool call feedback loop
# ---------------------------------------------------------------------------


def test_tool_call_returns_summary_and_structured_result(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)

    fake_groq.generate_response.side_effect = [
        make_tool_message("call_1", "create_task", '{"title": "X"}'),
        make_text_message("Created X"),
    ]

    tool = Mock()
    tool.execute.return_value = {"id": 42, "title": "X"}
    fake_registry.get.return_value = tool

    result = chat_service.process_chat_message(
        message="create X",
        project_id=7,
        db=Mock(),
    )

    # Both representations reach the frontend.
    assert result.success is True
    assert result.response == "Created X"
    assert result.tool_name == "create_task"
    assert result.tool_result == {
        "arguments": {"title": "X"},
        "result": {"id": 42, "title": "X"},
    }

    # The backend injects the trusted project_id.
    assert tool.execute.call_args.kwargs["project_id"] == 7


def test_tool_call_builds_valid_followup_conversation(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)

    fake_groq.generate_response.side_effect = [
        make_tool_message("call_1", "create_task", '{"title": "X"}'),
        make_text_message("Created X"),
    ]

    tool = Mock()
    tool.execute.return_value = {"id": 42, "title": "X"}
    fake_registry.get.return_value = tool

    chat_service.process_chat_message(
        message="create X",
        project_id=7,
        db=Mock(),
    )

    second_call = fake_groq.generate_response.call_args_list[1]
    messages = second_call.kwargs["messages"]

    # Correct protocol order: user -> assistant tool call -> tool result.
    assert [m["role"] for m in messages] == ["user", "assistant", "tool"]

    # The tool result is linked to the original tool call.
    assert messages[1]["tool_calls"][0]["id"] == "call_1"
    assert messages[2]["tool_call_id"] == "call_1"

    # The LLM gets the raw result, not the frontend envelope.
    assert messages[2]["content"] == '{"id": 42, "title": "X"}'

    # No tools on the second call, so it cannot start another tool call.
    assert "tools" not in second_call.kwargs


# ---------------------------------------------------------------------------
# Bad model output -> controlled LLM error, never success
# ---------------------------------------------------------------------------


def test_invalid_json_arguments_raise_llm_response_error(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message(
        "call_2",
        "create_task",
        "not-json",
    )

    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(
            message="create X",
            project_id=7,
            db=Mock(),
        )


def test_non_object_arguments_raise_llm_response_error(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message(
        "call_3",
        "create_task",
        '["not", "an", "object"]',
    )

    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(
            message="create X",
            project_id=7,
            db=Mock(),
        )


def test_unknown_tool_raises_llm_response_error(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message(
        "call_4",
        "delete_everything",
        "{}",
    )
    fake_registry.get.side_effect = ToolNotFoundError("nope")

    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(
            message="do it",
            project_id=7,
            db=Mock(),
        )


def test_invalid_tool_arguments_raise_llm_response_error(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message(
        "call_5",
        "create_task",
        "{}",
    )

    # Reuse the real validation error produced by the schema.
    with pytest.raises(ValidationError) as exc_info:
        CreateTaskRequest.model_validate({})

    tool = Mock()
    tool.execute.side_effect = exc_info.value
    fake_registry.get.return_value = tool

    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(
            message="create X",
            project_id=7,
            db=Mock(),
        )


# ---------------------------------------------------------------------------
# Failures after the tool has already succeeded
# ---------------------------------------------------------------------------


def test_summary_failure_returns_success_with_fallback(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)

    fake_groq.generate_response.side_effect = [
        make_tool_message("call_6", "create_task", '{"title": "X"}'),
        LLMTimeoutError(),
    ]

    tool = Mock()
    tool.execute.return_value = {"id": 43, "title": "X"}
    fake_registry.get.return_value = tool

    result = chat_service.process_chat_message(
        message="create X",
        project_id=7,
        db=Mock(),
    )

    # The DB write already happened: never report it as a failure.
    assert result.success is True
    assert "completed successfully" in result.response
    assert result.tool_result["result"]["id"] == 43


def test_tool_business_error_propagates(
    monkeypatch,
    fake_groq,
    fake_registry,
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message(
        "call_7",
        "create_task",
        '{"title": "X"}',
    )

    tool = Mock()
    tool.execute.side_effect = AppError(
        message="Project not found",
        code="PROJECT_NOT_FOUND",
        status_code=404,
    )
    fake_registry.get.return_value = tool

    with pytest.raises(AppError) as exc_info:
        chat_service.process_chat_message(
            message="create X",
            project_id=999,
            db=Mock(),
        )

    # Real backend errors keep their code/status instead of becoming success.
    assert exc_info.value.code == "PROJECT_NOT_FOUND"
