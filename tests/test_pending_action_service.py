from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from pm_hook.core.exceptions import AppError
from pm_hook.models.pending_action import PendingAction
from pm_hook.services import pending_action_service


# ---------------------------------------------------------------------------
# create_pending_action: dedupe same live target
# ---------------------------------------------------------------------------


def test_create_pending_action_reuses_existing_live_action():
    existing = Mock(spec=PendingAction)
    db = Mock()
    db.scalar.return_value = existing

    result = pending_action_service.create_pending_action(
        db,
        project_id=7,
        tool_name="delete_task",
        arguments={"task_id": 50},
    )

    assert result is existing
    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_create_pending_action_creates_when_no_live_action():
    db = Mock()
    db.scalar.return_value = None

    result = pending_action_service.create_pending_action(
        db,
        project_id=7,
        tool_name="delete_task",
        arguments={"task_id": 50},
    )

    assert result.project_id == 7
    assert result.tool_name == "delete_task"
    assert result.arguments == {"task_id": 50}
    assert result.status == "pending"
    db.add.assert_called_once_with(result)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(result)


# ---------------------------------------------------------------------------
# confirm_pending_action: missing target at execution time
# ---------------------------------------------------------------------------


def make_pending_action() -> SimpleNamespace:
    return SimpleNamespace(
        id="pa_123",
        project_id=7,
        tool_name="delete_task",
        arguments={"task_id": 50},
        status="pending",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        result=None,
        error=None,
    )


def test_confirm_maps_missing_task_to_action_target_gone(monkeypatch):
    action = make_pending_action()
    db = Mock()
    db.execute.return_value.rowcount = 1

    monkeypatch.setattr(
        pending_action_service,
        "_load_verified_action",
        lambda *args, **kwargs: action,
    )

    tool = Mock()
    tool.execute.side_effect = AppError(
        message="Task not found",
        code="TASK_NOT_FOUND",
        status_code=404,
    )
    monkeypatch.setattr(
        pending_action_service.tool_registry,
        "get",
        lambda name: tool,
    )

    with pytest.raises(AppError) as exc_info:
        pending_action_service.confirm_pending_action(
            db,
            action_id="pa_123",
            project_id=7,
        )

    assert exc_info.value.code == "ACTION_TARGET_GONE"
    assert exc_info.value.status_code == 409
    # The pending action is still marked failed for auditability.
    assert action.status == "failed"
    assert action.error == "AppError"


# ---------------------------------------------------------------------------
# Verification and duplicate resolution
# ---------------------------------------------------------------------------


def test_wrong_project_scope_is_reported_as_not_found(monkeypatch):
    action = make_pending_action()
    db = Mock()

    monkeypatch.setattr(
        pending_action_service,
        "_get_action_or_404",
        lambda db, action_id: action,
    )

    with pytest.raises(AppError) as exc_info:
        pending_action_service._load_verified_action(
            db,
            action_id="pa_123",
            project_id=999,
        )

    assert exc_info.value.code == "PENDING_ACTION_NOT_FOUND"
    assert exc_info.value.status_code == 404


def test_expired_action_cannot_be_loaded(monkeypatch):
    action = make_pending_action()
    action.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db = Mock()

    monkeypatch.setattr(
        pending_action_service,
        "_get_action_or_404",
        lambda db, action_id: action,
    )

    with pytest.raises(AppError) as exc_info:
        pending_action_service._load_verified_action(
            db,
            action_id="pa_123",
            project_id=7,
        )

    assert exc_info.value.code == "PENDING_ACTION_EXPIRED"
    assert exc_info.value.status_code == 409


def test_duplicate_confirm_cannot_claim_action(monkeypatch):
    action = make_pending_action()
    db = Mock()
    db.execute.return_value.rowcount = 0

    monkeypatch.setattr(
        pending_action_service,
        "_load_verified_action",
        lambda *args, **kwargs: action,
    )

    with pytest.raises(AppError) as exc_info:
        pending_action_service.confirm_pending_action(
            db,
            action_id="pa_123",
            project_id=7,
        )

    assert exc_info.value.code == "PENDING_ACTION_NOT_PENDING"
    assert exc_info.value.status_code == 409
    db.execute.assert_called_once()
