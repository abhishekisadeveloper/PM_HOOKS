from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from pm_hook.schemas.task import (
    CreateTaskRequest,
    TaskListResponse,
    TaskResponse,
    TaskStatus,
    UpdateTaskRequest,
)
from pm_hook.services.task_service import (
    create_task,
    delete_task,
    get_task_by_id,
    get_tasks_by_project,
    update_task,
)
from pm_hook.tools.registry import ToolDefinition


class CreateTaskToolArgs(CreateTaskRequest):
    pass


class DeleteTaskToolArgs(BaseModel):
    task_id: int = Field(
        gt=0,
        description="ID of the task to delete",
    )


class ListTasksToolArgs(BaseModel):
    status: TaskStatus | None = Field(
        default=None,
        description="Optional status filter: pending, in_progress, or completed",
    )
    limit: int = Field(default=10, ge=1, le=100, description="Maximum tasks to return")
    offset: int = Field(default=0, ge=0, description="Number of tasks to skip")


class GetTaskToolArgs(BaseModel):
    task_id: int = Field(
        gt=0,
        description="ID of the task to get details for",
    )


class UpdateTaskToolArgs(UpdateTaskRequest):
    task_id: int = Field(
        gt=0,
        description="ID of the task to update",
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


def execute_list_tasks(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> dict[str, Any]:
    validated = ListTasksToolArgs.model_validate(arguments)

    result = get_tasks_by_project(
        db=db,
        project_id=project_id,
        task_status=validated.status,
        limit=validated.limit,
        offset=validated.offset,
    )

    return TaskListResponse.model_validate(result).model_dump(mode="json")


def execute_get_task(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> dict[str, Any]:
    validated = GetTaskToolArgs.model_validate(arguments)

    task = get_task_by_id(
        db=db,
        project_id=project_id,
        task_id=validated.task_id,
    )

    return TaskResponse.model_validate(task).model_dump(mode="json")


def execute_update_task(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> dict[str, Any]:
    validated = UpdateTaskToolArgs.model_validate(arguments)

    # Preserve exclude_unset so omitted fields do not overwrite existing values.
    update_fields = validated.model_dump(exclude={"task_id"}, exclude_unset=True)
    task_data = UpdateTaskRequest.model_validate(update_fields)

    task = update_task(
        db=db,
        project_id=project_id,
        task_id=validated.task_id,
        task_data=task_data,
    )

    return TaskResponse.model_validate(task).model_dump(mode="json")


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
    registry.register(
        ToolDefinition(
            name="list_tasks",
            description=(
                "List tasks in the currently selected project. "
                "The project_id is provided automatically by the backend. "
                "Do not ask the user for a project_id. "
                "Supports optional status filter, limit, and offset."
            ),
            arguments_schema=ListTasksToolArgs.model_json_schema(),
            execute=execute_list_tasks,
            requires_confirmation=False,
        )
    )
    registry.register(
        ToolDefinition(
            name="get_task",
            description=(
                "Get details of a task in the currently selected project. "
                "The project_id is provided automatically by the backend. "
                "Do not ask the user for a project_id. "
                "Requires task_id."
            ),
            arguments_schema=GetTaskToolArgs.model_json_schema(),
            execute=execute_get_task,
            requires_confirmation=False,
        )
    )
    registry.register(
        ToolDefinition(
            name="update_task",
            description=(
                "Update an existing task in the currently selected project. "
                "The project_id is provided automatically by the backend. "
                "Do not ask the user for a project_id. "
                "Requires task_id. Can update title, description, status, "
                "and due_date, including status-only changes."
            ),
            arguments_schema=UpdateTaskToolArgs.model_json_schema(),
            execute=execute_update_task,
            requires_confirmation=False,
        )
    )
