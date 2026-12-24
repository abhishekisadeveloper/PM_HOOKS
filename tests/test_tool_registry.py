from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from groq.types.chat.chat_completion_message import ChatCompletionMessage
from groq.types.chat.chat_completion_message_tool_call import (
    ChatCompletionMessageToolCall,
    Function,
)

from pm_hook.core.exceptions import AppError
from pm_hook.schemas.scope import ScopeCategory, ScopeClassification
from pm_hook.services import chat_service, pending_action_service
from pm_hook.tools import project_tools, task_tools
from pm_hook.tools.registry import ToolRegistry, ToolNotFoundError
from pm_hook.tools.setup import tool_registry
from pm_hook.tools.tool_schema_converter import convert_tools_schema_to_groq_schema


EXPECTED_TOOLS = {
    "create_task": False,
    "delete_task": True,
    "list_tasks": False,
    "get_task": False,
    "update_task": False,
    "get_project": False,
    "update_project": False,
    "delete_project": True,
}


# ---------------------------------------------------------------------------
# Registration and LLM-facing schema
# ---------------------------------------------------------------------------


def test_active_registry_contains_all_expected_tools_once():
    tools = tool_registry.list_tools()
    names = [tool.name for tool in tools]

    assert set(names) == set(EXPECTED_TOOLS)
    assert len(names) == len(set(names))

    for tool in tools:
        assert tool.requires_confirmation is EXPECTED_TOOLS[tool.name]
        # Backend owns project scope; LLM must never supply project_id.
        assert "project_id" not in tool.arguments_schema.get("properties", {})


def test_groq_tool_binding_exposes_all_registered_tools():
    groq_tools = convert_tools_schema_to_groq_schema(tool_registry)
    names = [tool["function"]["name"] for tool in groq_tools]

    assert set(names) == set(EXPECTED_TOOLS)
    assert len(names) == len(EXPECTED_TOOLS)

    by_name = {tool["function"]["name"]: tool for tool in groq_tools}
    assert set(by_name["update_task"]["function"]["parameters"]["properties"]) == {
        "task_id", "title", "description", "status", "due_date",
    }
    assert set(by_name["update_project"]["function"]["parameters"]["properties"]) == {
        "name", "description",
    }
    assert by_name["delete_project"]["function"]["parameters"]["properties"] == {}


def test_duplicate_registration_is_rejected():
    registry = ToolRegistry()
    task_tools.register_task_tools(registry)

    with pytest.raises(ValueError, match="already registered"):
        task_tools.register_task_tools(registry)


def test_unknown_tool_lookup_raises():
    with pytest.raises(ToolNotFoundError):
        tool_registry.get("list_epics")


# ---------------------------------------------------------------------------
# Tool handlers: backend project scoping, schemas, serialization
# ---------------------------------------------------------------------------


def make_task():
    return SimpleNamespace(
        id=12,
        project_id=10,
        title="Fix login bug",
        description=None,
        status="in_progress",
        due_date=None,
        created_at="2026-12-24T12:00:00Z",
    )


def make_project():
    return SimpleNamespace(
        id=10,
        name="Q4 Delivery",
        description=None,
        created_at="2026-12-24T12:00:00Z",
    )


def test_list_tasks_uses_backend_scope_and_serializes(monkeypatch):
    db = Mock()
    captured = {}

    def fake_get_tasks_by_project(*, db, project_id, task_status, limit, offset):
        captured.update(
            db=db, project_id=project_id, task_status=task_status,
            limit=limit, offset=offset,
        )
        return {"items": [make_task()], "total": 1, "limit": limit, "offset": offset}

    monkeypatch.setattr(task_tools, "get_tasks_by_project", fake_get_tasks_by_project)

    result = tool_registry.get("list_tasks").execute(
        arguments={"status": "in_progress", "limit": 5, "offset": 0},
        project_id=10,
        db=db,
    )

    assert captured == {
        "db": db, "project_id": 10, "task_status": task_tools.TaskStatus.in_progress,
        "limit": 5, "offset": 0,
    }
    assert result["total"] == 1
    assert result["items"][0]["id"] == 12


def test_get_task_uses_backend_scope(monkeypatch):
    db = Mock()
    captured = {}

    def fake_get_task_by_id(*, db, project_id, task_id):
        captured.update(db=db, project_id=project_id, task_id=task_id)
        return make_task()

    monkeypatch.setattr(task_tools, "get_task_by_id", fake_get_task_by_id)

    result = tool_registry.get("get_task").execute(
        arguments={"task_id": 12},
        project_id=10,
        db=db,
    )

    assert captured == {"db": db, "project_id": 10, "task_id": 12}
    assert result["title"] == "Fix login bug"


def test_update_task_preserves_unset_fields_and_scope(monkeypatch):
    db = Mock()
    captured = {}

    def fake_update_task(*, db, project_id, task_id, task_data):
        captured.update(
            db=db, project_id=project_id, task_id=task_id,
            fields=task_data.model_dump(exclude_unset=True),
        )
        return make_task()

    monkeypatch.setattr(task_tools, "update_task", fake_update_task)

    result = tool_registry.get("update_task").execute(
        arguments={"task_id": 12, "status": "completed"},
        project_id=10,
        db=db,
    )

    assert captured == {
        "db": db, "project_id": 10, "task_id": 12,
        "fields": {"status": task_tools.TaskStatus.completed},
    }
    assert result["id"] == 12


def test_get_project_uses_backend_scope_and_handles_missing(monkeypatch):
    db = Mock()
    captured = {}

    def fake_get_project_by_id(*, db, project_id):
        captured.update(db=db, project_id=project_id)
        return make_project()

    monkeypatch.setattr(project_tools, "get_project_by_id", fake_get_project_by_id)

    result = tool_registry.get("get_project").execute(
        arguments={},
        project_id=10,
        db=db,
    )

    assert captured == {"db": db, "project_id": 10}
    assert result["name"] == "Q4 Delivery"

    monkeypatch.setattr(project_tools, "get_project_by_id", lambda **_: None)
    with pytest.raises(AppError) as exc_info:
        tool_registry.get("get_project").execute(
            arguments={}, project_id=10, db=db,
        )
    assert exc_info.value.code == "PROJECT_NOT_FOUND"


def test_update_project_preserves_unset_fields_and_scope(monkeypatch):
    db = Mock()
    captured = {}

    def fake_update_project(*, db, project_id, update_data):
        captured.update(
            db=db, project_id=project_id,
            fields=update_data.model_dump(exclude_unset=True),
        )
        return make_project()

    monkeypatch.setattr(project_tools, "update_project", fake_update_project)

    result = tool_registry.get("update_project").execute(
        arguments={"name": "New Name"},
        project_id=10,
        db=db,
    )

    assert captured == {"db": db, "project_id": 10, "fields": {"name": "New Name"}}
    assert result["name"] == "Q4 Delivery"


def test_delete_project_precondition_and_execution_use_backend_scope(monkeypatch):
    db = Mock()
    captured = {}

    def fake_get_project_by_id(*, db, project_id):
        captured["checked"] = project_id
        return make_project()

    monkeypatch.setattr(
        project_tools, "get_project_by_id", fake_get_project_by_id,
    )
    monkeypatch.setattr(
        project_tools, "delete_project_by_id",
        lambda *, db, project_id: captured.update(deleted=project_id),
    )

    tool = tool_registry.get("delete_project")
    assert tool.requires_confirmation is True

    tool.check_preconditions(arguments={}, project_id=10, db=db)
    result = tool.execute(arguments={}, project_id=10, db=db)

    assert captured == {"checked": 10, "deleted": 10}
    assert result == {
        "success": True,
        "message": "Project deleted successfully",
        "project_id": 10,
    }


def test_delete_project_precondition_blocks_missing_project(monkeypatch):
    monkeypatch.setattr(project_tools, "get_project_by_id", lambda **_: None)

    with pytest.raises(AppError) as exc_info:
        tool_registry.get("delete_project").check_preconditions(
            arguments={}, project_id=10, db=Mock(),
        )
    assert exc_info.value.code == "PROJECT_NOT_FOUND"


# ---------------------------------------------------------------------------
# Graph + confirmation gateway integration (no live Groq / DB)
# ---------------------------------------------------------------------------


def make_tool_call(call_id: str, tool_name: str, arguments: str):
    return ChatCompletionMessageToolCall(
        id=call_id,
        type="function",
        function=Function(name=tool_name, arguments=arguments),
    )


def test_delete_project_request_creates_pending_action(monkeypatch):
    db = Mock()
    fake_groq = Mock()
    fake_groq.generate_response.return_value = ChatCompletionMessage(
        role="assistant",
        content=None,
        tool_calls=[make_tool_call("c1", "delete_project", "{}")],
    )

    monkeypatch.setattr(chat_service, "groq_client", fake_groq)
    monkeypatch.setattr(
        chat_service, "classify_request",
        lambda _: ScopeClassification(category=ScopeCategory.IN_SCOPE, reason="test"),
    )
    monkeypatch.setattr(
        project_tools, "get_project_by_id",
        lambda *, db, project_id: make_project(),
    )

    captured = {}

    def fake_create_pending_action(db, *, project_id, tool_name, arguments):
        captured.update(project_id=project_id, tool_name=tool_name, arguments=arguments)
        return SimpleNamespace(
            id="pa_1",
            tool_name=tool_name,
            status="pending",
            project_id=project_id,
            arguments=arguments,
            expires_at="2026-12-24T13:00:00Z",
        )

    monkeypatch.setattr(chat_service, "create_pending_action", fake_create_pending_action)

    response = chat_service.process_chat_message(
        message="Delete this project",
        project_id=10,
        db=db,
    )

    assert captured == {"project_id": 10, "tool_name": "delete_project", "arguments": {}}
    assert response.pending_action is not None
    assert response.pending_action.tool_name == "delete_project"
    assert response.tool_result is None
    assert "Confirmation required" in response.response
    assert "Delete this project and all its tasks" in response.response


def test_confirm_delete_project_handles_cascaded_action_row(monkeypatch):
    action = SimpleNamespace(
        id="pa_1",
        project_id=10,
        tool_name="delete_project",
        arguments={},
        status="executing",
        expires_at="2026-12-24T13:00:00Z",
        result=None,
        error=None,
    )
    db = Mock()
    db.scalar.return_value = None  # action row cascade-deleted with the project
    db.execute.return_value.rowcount = 1

    monkeypatch.setattr(
        pending_action_service, "_load_verified_action",
        lambda *args, **kwargs: action,
    )
    real_get = pending_action_service.tool_registry.get

    def fake_get(name):
        if name == "delete_project":
            tool = Mock()
            tool.execute.return_value = {
                "success": True,
                "message": "Project deleted successfully",
                "project_id": 10,
            }
            return tool
        return real_get(name)

    monkeypatch.setattr(pending_action_service.tool_registry, "get", fake_get)
    monkeypatch.setattr(
        pending_action_service, "to_pending_action_response",
        Mock(side_effect=AssertionError("should not serialize a deleted action")),
    )

    response = pending_action_service.confirm_pending_action(
        db, action_id="pa_1", project_id=10,
    )

    assert response.success is True
    assert response.tool_name == "delete_project"
    assert response.pending_action is None
    assert response.tool_result["arguments"] == {}
    assert response.tool_result["result"]["project_id"] == 10
    assert "deleted successfully" in response.response
