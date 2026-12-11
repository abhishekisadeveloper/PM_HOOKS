from pydantic import Field
from typing import Any
from sqlalchemy.orm import Session
from pm_hook.schemas.task import (
    CreateTaskRequest,
    TaskResponse,
)
from pm_hook.services.task_service import create_task, delete_task, get_task_by_id
from pm_hook.tools.registry import ToolDefinition
from pydantic import BaseModel


class CreateTaskToolArgs(CreateTaskRequest):
    pass


class DeleteTaskToolArgs(BaseModel):
    task_id: int = Field(
        gt=0,
        description="ID of the task to delete",
    )


def execute_create_task(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> dict[str, Any]:
    validated = CreateTaskToolArgs.model_validate(arguments)

    task_data = CreateTaskRequest.model_validate(
        validated.model_dump()
    )

    task = create_task(
        db=db,
        project_id=project_id,
        task_data=task_data,
    )

    response = TaskResponse.model_validate(task)

    return response.model_dump(mode="json")


def validate_delete_task_arguments(arguments: dict[str, Any]) -> dict[str, Any]:
    # Validate before storing a pending action so we never persist bad args.
    validated = DeleteTaskToolArgs.model_validate(arguments)
    return validated.model_dump()


def check_delete_task_target(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> None:
    # Read-only gate check: do not create a pending action for a task that
    # does not exist in the caller's project. Reuses the scoped lookup so a
    # task from another project is reported as TASK_NOT_FOUND, not leaked.
    validated = DeleteTaskToolArgs.model_validate(arguments)
    get_task_by_id(
        db=db,
        project_id=project_id,
        task_id=validated.task_id,
    )


def execute_delete_task(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> dict[str, Any]:
    validated = DeleteTaskToolArgs.model_validate(arguments)

    delete_task(
        db=db,
        project_id=project_id,
        task_id=validated.task_id,
    )

    return {
        "success": True,
        "message": "Task deleted successfully",
        "task_id": validated.task_id,
    }


def register_task_tools(registry) -> None:
    registry.register(
        ToolDefinition(
            name="create_task",
            description=(
                "Create a task in the currently selected project. "
                "The project_id is provided automatically by the backend. "
                "Do not ask the user for a project_id. "
                "Requires a title. "
                "Can optionally include description, status, and due_date."
            ),
            arguments_schema=CreateTaskToolArgs.model_json_schema(),
            execute=execute_create_task,
            requires_confirmation=False,
        )
    )
    registry.register(
        ToolDefinition(
            name="delete_task",
            description=(
                "Delete a task from the currently selected project. "
                "The project_id is provided automatically by the backend. "
                "Do not ask the user for a project_id. "
                "Requires task_id."
            ),
            arguments_schema=DeleteTaskToolArgs.model_json_schema(),
            execute=execute_delete_task,
            requires_confirmation=True,
            validate_arguments=validate_delete_task_arguments,
            check_preconditions=check_delete_task_target,
        )
    )
