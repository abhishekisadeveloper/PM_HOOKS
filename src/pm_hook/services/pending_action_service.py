from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import update
from sqlalchemy.orm import Session

from pm_hook.core.exceptions import AppError
from pm_hook.models.pending_action import PendingAction
from pm_hook.schemas.chat import ChatMessageResponse
from pm_hook.schemas.pending_action import PendingActionResponse
from pm_hook.tools.setup import tool_registry

DEFAULT_TTL_MINUTES = 5


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def build_action_summary(tool_name: str, arguments: dict[str, Any]) -> str:
    if tool_name == "delete_task":
        return f"Delete task {arguments.get('task_id')} from this project"
    if tool_name == "create_task":
        title = arguments.get("title", "untitled task")
        return f"Create task '{title}'"
    return f"Run {tool_name}"


def to_pending_action_response(action: PendingAction) -> PendingActionResponse:
    return PendingActionResponse(
        id=action.id,
        tool_name=action.tool_name,
        status=action.status,
        project_id=action.project_id,
        summary=build_action_summary(action.tool_name, action.arguments),
        expires_at=action.expires_at,
    )


def create_pending_action(
    db: Session,
    *,
    project_id: int,
    tool_name: str,
    arguments: dict[str, Any],
    ttl_minutes: int = DEFAULT_TTL_MINUTES,
) -> PendingAction:
    now = _utcnow()
    action = PendingAction(
        project_id=project_id,
        tool_name=tool_name,
        arguments=arguments,
        status="pending",
        expires_at=now + timedelta(minutes=ttl_minutes),
    )
    db.add(action)
    db.commit()
    db.refresh(action)
    return action


def _get_action_or_404(db: Session, action_id: str) -> PendingAction:
    action = db.get(PendingAction, action_id)
    if action is None:
        raise AppError(
            message="Pending action not found",
            code="PENDING_ACTION_NOT_FOUND",
            status_code=404,
        )
    return action


def _expire_if_needed(db: Session, action: PendingAction) -> PendingAction:
    now = _utcnow()
    if action.status == "pending" and action.expires_at <= now:
        action.status = "expired"
        action.resolved_at = now
        action.error = "Pending action expired"
        db.commit()
        db.refresh(action)
    return action


def _load_verified_action(
    db: Session,
    *,
    action_id: str,
    project_id: int,
) -> PendingAction:
    action = _get_action_or_404(db, action_id)

    # No auth yet: project_id is the scope check. Do not reveal other projects.
    if action.project_id != project_id:
        raise AppError(
            message="Pending action not found",
            code="PENDING_ACTION_NOT_FOUND",
            status_code=404,
        )

    action = _expire_if_needed(db, action)

    if action.status == "expired":
        raise AppError(
            message="Pending action has expired. Please retry the request.",
            code="PENDING_ACTION_EXPIRED",
            status_code=409,
        )

    if action.status != "pending":
        raise AppError(
            message=f"Pending action is already {action.status}",
            code="PENDING_ACTION_NOT_PENDING",
            status_code=409,
        )

    return action


def reject_pending_action(
    db: Session,
    *,
    action_id: str,
    project_id: int,
) -> ChatMessageResponse:
    action = _load_verified_action(db, action_id=action_id, project_id=project_id)

    # Atomic claim: only one request can resolve a pending action.
    now = _utcnow()
    claimed = db.execute(
        update(PendingAction)
        .where(
            PendingAction.id == action.id,
            PendingAction.status == "pending",
            PendingAction.project_id == project_id,
            PendingAction.expires_at > now,
        )
        .values(status="rejected", resolved_at=now, error=None)
    )
    db.commit()

    if claimed.rowcount != 1:
        db.refresh(action)
        action = _expire_if_needed(db, action)
        raise AppError(
            message=f"Pending action is already {action.status}",
            code="PENDING_ACTION_NOT_PENDING",
            status_code=409,
        )

    db.refresh(action)
    return ChatMessageResponse(
        success=True,
        response=f"Cancelled: {build_action_summary(action.tool_name, action.arguments)}.",
        tool_name=action.tool_name,
        tool_result=None,
        pending_action=to_pending_action_response(action),
    )


def confirm_pending_action(
    db: Session,
    *,
    action_id: str,
    project_id: int,
) -> ChatMessageResponse:
    action = _load_verified_action(db, action_id=action_id, project_id=project_id)

    # Atomic claim before execution prevents double execution.
    now = _utcnow()
    claimed = db.execute(
        update(PendingAction)
        .where(
            PendingAction.id == action.id,
            PendingAction.status == "pending",
            PendingAction.project_id == project_id,
            PendingAction.expires_at > now,
        )
        .values(status="executing", resolved_at=now)
    )
    db.commit()

    if claimed.rowcount != 1:
        db.refresh(action)
        action = _expire_if_needed(db, action)
        raise AppError(
            message=f"Pending action is already {action.status}",
            code="PENDING_ACTION_NOT_PENDING",
            status_code=409,
        )

    db.refresh(action)

    # Execute the STORED action only. Never trust client-supplied tool/args.
    tool = tool_registry.get(action.tool_name)

    try:
        tool_result = tool.execute(
            arguments=action.arguments,
            project_id=action.project_id,  # trusted, stored scope
            db=db,
        )
    except Exception as exc:
        # Mark failed for auditability, then preserve the real error behavior.
        action.status = "failed"
        action.error = exc.__class__.__name__
        action.resolved_at = _utcnow()
        db.commit()
        raise

    action.status = "executed"
    action.result = tool_result
    action.error = None
    action.resolved_at = _utcnow()
    db.commit()
    db.refresh(action)

    return ChatMessageResponse(
        success=True,
        response=_build_execution_response(action.tool_name, tool_result),
        tool_name=action.tool_name,
        tool_result={
            "arguments": action.arguments,
            "result": tool_result,
        },
        pending_action=to_pending_action_response(action),
    )


def _build_execution_response(tool_name: str, tool_result: dict[str, Any]) -> str:
    # Deterministic: based on backend result, not LLM text.
    if tool_name == "delete_task":
        return f"Task {tool_result.get('task_id')} was deleted successfully."
    if tool_name == "create_task":
        title = tool_result.get("title", "task")
        return f"Task '{title}' was created successfully."
    return "Action completed successfully."
