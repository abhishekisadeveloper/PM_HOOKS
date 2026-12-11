from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from pm_hook.schemas.task import TaskStatus
from pm_hook.tools import task_tools


def make_task(**overrides):
    """A minimal object that TaskResponse can validate from attributes."""
    values = {
        "id": 42,
        "project_id": 7,
        "title": "Build Authentication",
        "description": None,
        "status": TaskStatus.pending,
        "due_date": None,
        "created_at": datetime.now(timezone.utc),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


# ---------------------------------------------------------------------------
# Tool schemas: the LLM must never choose the project
# ---------------------------------------------------------------------------


def test_create_task_schema_does_not_expose_project_id():
    schema = task_tools.CreateTaskToolArgs.model_json_schema()

    assert "title" in schema["properties"]
    assert "project_id" not in schema["properties"]


def test_delete_task_schema_only_exposes_task_id():
    schema = task_tools.DeleteTaskToolArgs.model_json_schema()

    assert "task_id" in schema["properties"]
    assert "project_id" not in schema["properties"]


# ---------------------------------------------------------------------------
# execute_create_task
# ---------------------------------------------------------------------------


def test_execute_create_task_uses_backend_project_id(monkeypatch):
    fake_create_task = Mock(return_value=make_task())
    monkeypatch.setattr(task_tools, "create_task", fake_create_task)

    result = task_tools.execute_create_task(
        arguments={"title": "Build Authentication"},
        project_id=7,
        db=Mock(),
    )

    assert fake_create_task.call_args.kwargs["project_id"] == 7
    assert result["id"] == 42
    assert result["title"] == "Build Authentication"


def test_execute_create_task_rejects_invalid_arguments(monkeypatch):
    fake_create_task = Mock()
    monkeypatch.setattr(task_tools, "create_task", fake_create_task)

    with pytest.raises(ValidationError):
        task_tools.execute_create_task(
            arguments={},  # title is required
            project_id=7,
            db=Mock(),
        )

    fake_create_task.assert_not_called()


# ---------------------------------------------------------------------------
# execute_delete_task
# ---------------------------------------------------------------------------


def test_execute_delete_task_uses_backend_project_id(monkeypatch):
    fake_delete_task = Mock()
    monkeypatch.setattr(task_tools, "delete_task", fake_delete_task)

    result = task_tools.execute_delete_task(
        arguments={"task_id": 12},
        project_id=7,
        db=Mock(),
    )

    fake_delete_task.assert_called_once()
    kwargs = fake_delete_task.call_args.kwargs
    assert kwargs["project_id"] == 7
    assert kwargs["task_id"] == 12
    assert result == {
        "success": True,
        "message": "Task deleted successfully",
        "task_id": 12,
    }


def test_execute_delete_task_rejects_invalid_task_id(monkeypatch):
    fake_delete_task = Mock()
    monkeypatch.setattr(task_tools, "delete_task", fake_delete_task)

    with pytest.raises(ValidationError):
        task_tools.execute_delete_task(
            arguments={"task_id": 0},  # must be > 0
            project_id=7,
            db=Mock(),
        )

    fake_delete_task.assert_not_called()


def test_delete_tool_is_marked_sensitive():
    from pm_hook.tools.registry import ToolRegistry
    from pm_hook.tools.task_tools import register_task_tools

    registry = ToolRegistry()
    register_task_tools(registry)
    tool = registry.get("delete_task")

    assert tool.requires_confirmation is True
    assert tool.validate_arguments is not None
    assert tool.check_preconditions is not None


# ---------------------------------------------------------------------------
# check_delete_task_target (gate check before creating a pending action)
# ---------------------------------------------------------------------------


def test_check_delete_task_target_uses_scoped_lookup(monkeypatch):
    fake_get_task = Mock()
    monkeypatch.setattr(task_tools, "get_task_by_id", fake_get_task)
    db = Mock()

    task_tools.check_delete_task_target(
        arguments={"task_id": 12},
        project_id=7,
        db=db,
    )

    fake_get_task.assert_called_once_with(db=db, project_id=7, task_id=12)


def test_check_delete_task_target_propagates_missing_task(monkeypatch):
    from pm_hook.core.exceptions import AppError

    monkeypatch.setattr(
        task_tools,
        "get_task_by_id",
        Mock(
            side_effect=AppError(
                message="Task not found",
                code="TASK_NOT_FOUND",
                status_code=404,
            )
        ),
    )

    with pytest.raises(AppError) as exc_info:
        task_tools.check_delete_task_target(
            arguments={"task_id": 999},
            project_id=7,
            db=Mock(),
        )

    assert exc_info.value.code == "TASK_NOT_FOUND"
