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


def make_tool_message(call_id: str, tool_name: str, arguments: str) -> ChatCompletionMessage:
    return ChatCompletionMessage(
        role="assistant",
        content=None,
        tool_calls=[
            ChatCompletionMessageToolCall(
                id=call_id,
                type="function",
                function=Function(name=tool_name, arguments=arguments),
            )
        ],
    )


@pytest.fixture
def fake_groq(monkeypatch):
    fake = Mock()
    monkeypatch.setattr(chat_service, "groq_client", fake)
    return fake


@pytest.fixture
def fake_registry(monkeypatch):
    registry = Mock()
    monkeypatch.setattr(chat_service, "tool_registry", registry)
    monkeypatch.setattr(chat_service, "convert_tools_schema_to_groq_schema", lambda _registry: [])
    return registry


def use_scope(monkeypatch, category: ScopeCategory) -> None:
    monkeypatch.setattr(chat_service, "classify_request", lambda message: make_scope(category))


def make_tool(
    *,
    requires_confirmation=False,
    validate_arguments=None,
    check_preconditions=None,
    execute_return=None,
    execute_side_effect=None,
):
    tool = Mock()
    tool.requires_confirmation = requires_confirmation
    tool.validate_arguments = validate_arguments
    tool.check_preconditions = check_preconditions
    if execute_side_effect is not None:
        tool.execute.side_effect = execute_side_effect
    else:
        tool.execute.return_value = execute_return
    return tool


def test_normal_text_response(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_text_message("Hello there")

    result = chat_service.process_chat_message(message="hi", project_id=1, db=Mock())

    assert result.success is True
    assert result.response == "Hello there"
    assert result.tool_name is None
    assert result.tool_result is None
    assert result.pending_action is None


def test_out_of_scope_short_circuits(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.OUT_OF_SCOPE)

    result = chat_service.process_chat_message(message="what's the weather?", project_id=1, db=Mock())

    assert result.success is True
    assert "project management" in result.response
    assert fake_groq.generate_response.call_count == 0


def test_needs_clarification_short_circuits(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.NEEDS_CLARIFICATION)

    result = chat_service.process_chat_message(message="do the thing", project_id=1, db=Mock())

    assert result.success is True
    assert "clarify" in result.response
    assert fake_groq.generate_response.call_count == 0


def test_tool_call_returns_summary_and_structured_result(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.side_effect = [
        make_tool_message("call_1", "create_task", '{"title": "X"}'),
        make_text_message("Created X"),
    ]
    tool = make_tool(execute_return={"id": 42, "title": "X"})
    fake_registry.get.return_value = tool

    result = chat_service.process_chat_message(message="create X", project_id=7, db=Mock())

    assert result.success is True
    assert result.response == "Created X"
    assert result.tool_name == "create_task"
    assert result.tool_result == {"arguments": {"title": "X"}, "result": {"id": 42, "title": "X"}}
    assert tool.execute.call_args.kwargs["project_id"] == 7


def test_tool_call_builds_valid_followup_conversation(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.side_effect = [
        make_tool_message("call_1", "create_task", '{"title": "X"}'),
        make_text_message("Created X"),
    ]
    fake_registry.get.return_value = make_tool(execute_return={"id": 42, "title": "X"})

    chat_service.process_chat_message(message="create X", project_id=7, db=Mock())

    second_call = fake_groq.generate_response.call_args_list[1]
    messages = second_call.kwargs["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "tool"]
    assert messages[1]["tool_calls"][0]["id"] == "call_1"
    assert messages[2]["tool_call_id"] == "call_1"
    assert messages[2]["content"] == '{"id": 42, "title": "X"}'
    assert "tools" not in second_call.kwargs


def test_invalid_json_arguments_raise_llm_response_error(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message("call_2", "create_task", "not-json")
    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(message="create X", project_id=7, db=Mock())


def test_non_object_arguments_raise_llm_response_error(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message("call_3", "create_task", '["not", "an", "object"]')
    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(message="create X", project_id=7, db=Mock())


def test_unknown_tool_raises_llm_response_error(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message("call_4", "delete_everything", "{}")
    fake_registry.get.side_effect = ToolNotFoundError("nope")
    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(message="do it", project_id=7, db=Mock())


def test_invalid_tool_arguments_raise_llm_response_error(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message("call_5", "create_task", "{}")
    with pytest.raises(ValidationError) as exc_info:
        CreateTaskRequest.model_validate({})
    fake_registry.get.return_value = make_tool(execute_side_effect=exc_info.value)
    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(message="create X", project_id=7, db=Mock())


def test_summary_failure_returns_success_with_fallback(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.side_effect = [
        make_tool_message("call_6", "create_task", '{"title": "X"}'),
        LLMTimeoutError(),
    ]
    fake_registry.get.return_value = make_tool(execute_return={"id": 43, "title": "X"})

    result = chat_service.process_chat_message(message="create X", project_id=7, db=Mock())

    assert result.success is True
    assert "completed successfully" in result.response
    assert result.tool_result["result"]["id"] == 43


def test_tool_business_error_propagates(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message("call_7", "create_task", '{"title": "X"}')
    fake_registry.get.return_value = make_tool(
        execute_side_effect=AppError(message="Project not found", code="PROJECT_NOT_FOUND", status_code=404)
    )

    with pytest.raises(AppError) as exc_info:
        chat_service.process_chat_message(message="create X", project_id=999, db=Mock())

    assert exc_info.value.code == "PROJECT_NOT_FOUND"


def test_sensitive_tool_returns_pending_action_and_does_not_execute(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message("call_8", "delete_task", '{"task_id": 50}')
    tool = make_tool(
        requires_confirmation=True,
        validate_arguments=lambda args: {"task_id": int(args["task_id"])},
        execute_return={"should": "not run"},
    )
    fake_registry.get.return_value = tool

    pending = Mock()
    pending.id = "pa_123"
    pending.tool_name = "delete_task"
    pending.status = "pending"
    pending.project_id = 7
    pending.arguments = {"task_id": 50}
    pending.expires_at = "2030-01-01T00:00:00Z"
    monkeypatch.setattr(chat_service, "create_pending_action", Mock(return_value=pending))

    result = chat_service.process_chat_message(message="delete task 50", project_id=7, db=Mock())

    tool.execute.assert_not_called()
    assert result.success is True
    assert result.pending_action.id == "pa_123"
    assert result.pending_action.tool_name == "delete_task"
    assert result.tool_result is None
    assert "Confirmation required" in result.response


def test_sensitive_tool_runs_preconditions_before_pending(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message(
        "call_9", "delete_task", '{"task_id": 50}'
    )
    check = Mock()
    tool = make_tool(
        requires_confirmation=True,
        validate_arguments=lambda args: args,
        check_preconditions=check,
        execute_return={"should": "not run"},
    )
    fake_registry.get.return_value = tool

    pending = Mock()
    pending.id = "pa_123"
    pending.tool_name = "delete_task"
    pending.status = "pending"
    pending.project_id = 7
    pending.arguments = {"task_id": 50}
    pending.expires_at = "2030-01-01T00:00:00Z"
    create = Mock(return_value=pending)
    monkeypatch.setattr(chat_service, "create_pending_action", create)

    db = Mock()
    chat_service.process_chat_message(message="delete task 50", project_id=7, db=db)

    check.assert_called_once_with(
        arguments={"task_id": 50},
        project_id=7,
        db=db,
    )
    create.assert_called_once()
    tool.execute.assert_not_called()


def test_sensitive_tool_precondition_failure_skips_pending(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.return_value = make_tool_message(
        "call_10", "delete_task", '{"task_id": 50}'
    )
    tool = make_tool(
        requires_confirmation=True,
        validate_arguments=lambda args: args,
        check_preconditions=Mock(
            side_effect=AppError(
                message="Task not found",
                code="TASK_NOT_FOUND",
                status_code=404,
            )
        ),
    )
    fake_registry.get.return_value = tool
    create = Mock()
    monkeypatch.setattr(chat_service, "create_pending_action", create)

    with pytest.raises(AppError) as exc_info:
        chat_service.process_chat_message(message="delete task 50", project_id=7, db=Mock())

    assert exc_info.value.code == "TASK_NOT_FOUND"
    create.assert_not_called()
    tool.execute.assert_not_called()
