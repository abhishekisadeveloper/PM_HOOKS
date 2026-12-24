from typing import Any

from pydantic import BaseModel
from sqlalchemy.orm import Session

from pm_hook.core.exceptions import AppError
from pm_hook.schemas.project import ProjectResponse, UpdateProjectRequest
from pm_hook.services.project_service import (
    delete_project_by_id,
    get_project_by_id,
    update_project,
)
from pm_hook.tools.registry import ToolDefinition


class GetProjectToolArgs(BaseModel):
    pass


class UpdateProjectToolArgs(UpdateProjectRequest):
    pass


class DeleteProjectToolArgs(BaseModel):
    pass


def execute_get_project(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> dict[str, Any]:
    GetProjectToolArgs.model_validate(arguments)

    project = get_project_by_id(db=db, project_id=project_id)

    if project is None:
        raise AppError(
            message="Project not found",
            code="PROJECT_NOT_FOUND",
            status_code=404,
        )

    return ProjectResponse.model_validate(project).model_dump(mode="json")


def execute_update_project(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> dict[str, Any]:
    validated = UpdateProjectToolArgs.model_validate(arguments)

    # Preserve exclude_unset so omitted fields do not overwrite existing values.
    update_data = UpdateProjectRequest.model_validate(
        validated.model_dump(exclude_unset=True)
    )

    project = update_project(
        db=db,
        project_id=project_id,
        update_data=update_data,
    )

    return ProjectResponse.model_validate(project).model_dump(mode="json")


def validate_delete_project_arguments(
    arguments: dict[str, Any],
) -> dict[str, Any]:
    validated = DeleteProjectToolArgs.model_validate(arguments)
    return validated.model_dump()


def check_delete_project_target(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> None:
    # Read-only gate check before creating a pending action.
    DeleteProjectToolArgs.model_validate(arguments)

    project = get_project_by_id(db=db, project_id=project_id)

    if project is None:
        raise AppError(
            message="Project not found",
            code="PROJECT_NOT_FOUND",
            status_code=404,
        )


def execute_delete_project(
    arguments: dict[str, Any],
    project_id: int,
    db: Session,
) -> dict[str, Any]:
    DeleteProjectToolArgs.model_validate(arguments)

    delete_project_by_id(db=db, project_id=project_id)

    return {
        "success": True,
        "message": "Project deleted successfully",
        "project_id": project_id,
    }


def register_project_tools(registry) -> None:
    registry.register(
        ToolDefinition(
            name="get_project",
            description=(
                "Get details of the currently selected project. "
                "The project_id is provided automatically by the backend. "
                "Do not ask the user for a project_id and do not supply one."
            ),
            arguments_schema=GetProjectToolArgs.model_json_schema(),
            execute=execute_get_project,
            requires_confirmation=False,
        )
    )
    registry.register(
        ToolDefinition(
            name="update_project",
            description=(
                "Update the currently selected project's name or description. "
                "The project_id is provided automatically by the backend. "
                "Do not ask the user for a project_id and do not supply one."
            ),
            arguments_schema=UpdateProjectToolArgs.model_json_schema(),
            execute=execute_update_project,
            requires_confirmation=False,
        )
    )
    registry.register(
        ToolDefinition(
            name="delete_project",
            description=(
                "Delete the currently selected project and all of its tasks "
                "and pending actions. Requires confirmation. "
                "The project_id is provided automatically by the backend. "
                "Do not ask the user for a project_id and do not supply one."
            ),
            arguments_schema=DeleteProjectToolArgs.model_json_schema(),
            execute=execute_delete_project,
            requires_confirmation=True,
            validate_arguments=validate_delete_project_arguments,
            check_preconditions=check_delete_project_target,
        )
    )
