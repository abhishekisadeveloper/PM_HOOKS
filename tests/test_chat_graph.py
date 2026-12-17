from unittest.mock import Mock

import pytest
from groq.types.chat.chat_completion_message import ChatCompletionMessage
from groq.types.chat.chat_completion_message_tool_call import (
    ChatCompletionMessageToolCall,
    Function,
)

from pm_hook.core.exceptions import AppError
from pm_hook.exceptions.llm_exceptions import LLMResponseError, LLMTimeoutError
from pm_hook.schemas.scope import ScopeCategory, ScopeClassification
from pm_hook.services import chat_service, scope_service


def make_scope(category: ScopeCategory) -> ScopeClassification:
    return ScopeClassification(category=category, reason="test")


def make_text_message(content: str) -> ChatCompletionMessage:
    return ChatCompletionMessage(role="assistant", content=content)


def make_tool_call(call_id: str, tool_name: str, arguments: str):
    return ChatCompletionMessageToolCall(
        id=call_id,
        type="function",
        function=Function(name=tool_name, arguments=arguments),
    )


def make_tool_message(*calls) -> ChatCompletionMessage:
    return ChatCompletionMessage(
        role="assistant",
        content=None,
        tool_calls=list(calls),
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
    monkeypatch.setattr(chat_service, "convert_tools_schema_to_groq_schema", lambda _: [])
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


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------


def test_route_after_scope():
    assert chat_service._route_after_scope({"scope_category": ScopeCategory.IN_SCOPE}) == "in_scope"
    assert chat_service._route_after_scope({"scope_category": ScopeCategory.OUT_OF_SCOPE}) == "stop"
    assert chat_service._route_after_scope({"scope_category": ScopeCategory.NEEDS_CLARIFICATION}) == "stop"


def test_route_after_llm_decide():
    with_tool = {"assistant_message": {"tool_calls": [{"id": "c1"}]}}
    without_tool = {"assistant_message": {"content": "hello"}}

    assert chat_service._route_after_llm_decide(with_tool) == "tool"
    assert chat_service._route_after_llm_decide(without_tool) == "text"


def test_route_after_validation():
    safe = {"validated_calls": [{"requires_confirmation": False}]}
    sensitive = {
        "validated_calls": [
            {"requires_confirmation": False},
            {"requires_confirmation": True},
        ]
    }

    assert chat_service._route_after_validation(safe) == "execute"
    assert chat_service._route_after_validation(sensitive) == "confirm"


# ---------------------------------------------------------------------------
# Multiple tool calls
# ---------------------------------------------------------------------------


def test_multiple_safe_tool_calls_execute_sequentially(
    monkeypatch, fake_groq, fake_registry
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)

    call_1 = make_tool_call("c1", "create_task", '{"title": "A"}')
    call_2 = make_tool_call("c2", "create_task", '{"title": "B"}')
    fake_groq.generate_response.side_effect = [
        make_tool_message(call_1, call_2),
        make_text_message("Created both"),
    ]

    tool = make_tool(execute_return={"id": 1, "title": "A"})
    fake_registry.get.return_value = tool

    result = chat_service.process_chat_message(
        message="create A and B",
        project_id=7,
        db=Mock(),
    )

    assert tool.execute.call_count == 2

    second_call = fake_groq.generate_response.call_args_list[1]
    messages = second_call.kwargs["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "tool", "tool"]
    assert [m["tool_call_id"] for m in messages[2:]] == ["c1", "c2"]

    assert result.success is True
    assert result.response == "Created both"
    assert result.tool_name == "create_task"
    assert result.tool_result == {
        "results": [
            {
                "tool_call_id": "c1",
                "tool_name": "create_task",
                "arguments": {"title": "A"},
                "result": {"id": 1, "title": "A"},
            },
            {
                "tool_call_id": "c2",
                "tool_name": "create_task",
                "arguments": {"title": "B"},
                "result": {"id": 1, "title": "A"},
            },
        ]
    }


def test_one_invalid_tool_call_prevents_all_execution(
    monkeypatch, fake_groq, fake_registry
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)

    call_1 = make_tool_call("c1", "create_task", '{"title": "A"}')
    call_2 = make_tool_call("c2", "create_task", "not-json")
    fake_groq.generate_response.return_value = make_tool_message(call_1, call_2)

    tool = make_tool(execute_return={"id": 1})
    fake_registry.get.return_value = tool

    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(
            message="create A",
            project_id=7,
            db=Mock(),
        )

    tool.execute.assert_not_called()
    assert fake_groq.generate_response.call_count == 1


def test_mixed_sensitive_batch_does_not_execute_anything(
    monkeypatch, fake_groq, fake_registry
):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)

    safe_call = make_tool_call("c1", "create_task", '{"title": "A"}')
    sensitive_call = make_tool_call("c2", "delete_task", '{"task_id": 50}')
    fake_groq.generate_response.return_value = make_tool_message(
        safe_call, sensitive_call
    )

    safe_tool = make_tool(execute_return={"id": 1})
    delete_tool = make_tool(requires_confirmation=True, execute_return={"deleted": True})

    fake_registry.get.side_effect = lambda name: {
        "create_task": safe_tool,
        "delete_task": delete_tool,
    }[name]

    pending = Mock()
    pending.id = "pa_123"
    pending.tool_name = "delete_task"
    pending.status = "pending"
    pending.project_id = 7
    pending.arguments = {"task_id": 50}
    pending.expires_at = "2030-01-01T00:00:00Z"
    monkeypatch.setattr(chat_service, "create_pending_action", Mock(return_value=pending))

    result = chat_service.process_chat_message(
        message="create A and delete 50",
        project_id=7,
        db=Mock(),
    )

    safe_tool.execute.assert_not_called()
    delete_tool.execute.assert_not_called()
    assert result.pending_action.id == "pa_123"
    assert "not executed" in result.response
    assert fake_groq.generate_response.call_count == 1


def test_too_many_tool_calls_is_rejected(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)

    calls = [
        make_tool_call(f"c{i}", "create_task", '{"title": "A"}')
        for i in range(chat_service.MAX_TOOL_CALLS + 1)
    ]
    fake_groq.generate_response.return_value = make_tool_message(*calls)

    with pytest.raises(LLMResponseError) as exc_info:
        chat_service.process_chat_message(
            message="create many",
            project_id=7,
            db=Mock(),
        )

    assert "fewer actions" in str(exc_info.value)
    fake_registry.get.assert_not_called()


def test_tool_execution_failure_stops_batch(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)

    call_1 = make_tool_call("c1", "create_task", '{"title": "A"}')
    call_2 = make_tool_call("c2", "create_task", '{"title": "B"}')
    fake_groq.generate_response.return_value = make_tool_message(call_1, call_2)

    first_tool = make_tool(execute_return={"id": 1})
    second_tool = make_tool(
        execute_side_effect=AppError(
            message="Project not found",
            code="PROJECT_NOT_FOUND",
            status_code=404,
        )
    )
    # validate c1/c2, then execute c1/c2.
    fake_registry.get.side_effect = [
        first_tool,
        second_tool,
        first_tool,
        second_tool,
    ]

    with pytest.raises(AppError) as exc_info:
        chat_service.process_chat_message(
            message="create A and B",
            project_id=999,
            db=Mock(),
        )

    assert exc_info.value.code == "PROJECT_NOT_FOUND"
    assert first_tool.execute.call_count == 1
    assert second_tool.execute.call_count == 1
    assert fake_groq.generate_response.call_count == 1


# ---------------------------------------------------------------------------
# Reliability
# ---------------------------------------------------------------------------


def test_scope_classifier_invalid_output_returns_controlled_error(monkeypatch, fake_groq):
    bad_message = ChatCompletionMessage(role="assistant", content="not json")
    monkeypatch.setattr(scope_service.groq_client, "generate_response", Mock(return_value=bad_message))

    with pytest.raises(LLMResponseError):
        chat_service.process_chat_message(
            message="hello",
            project_id=7,
            db=Mock(),
        )

    fake_groq.generate_response.assert_not_called()


def test_groq_unavailable_on_first_call_propagates(monkeypatch, fake_groq, fake_registry):
    use_scope(monkeypatch, ScopeCategory.IN_SCOPE)
    fake_groq.generate_response.side_effect = LLMTimeoutError()

    with pytest.raises(LLMTimeoutError):
        chat_service.process_chat_message(
            message="hello",
            project_id=7,
            db=Mock(),
        )
