from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class ToolDefinition:
    name: str
    description: str
    arguments_schema: dict[str, Any]
    execute: Callable[..., Any]
    # Sensitive tools (delete/destructive) pause for human confirmation.
    requires_confirmation: bool = False
    # Optional: validate/normalize args before creating a pending action.
    validate_arguments: Callable[[dict[str, Any]], dict[str, Any]] | None = None
    # Optional: read-only DB check (target exists, still in scope) before
    # creating a pending action. Must not mutate or commit.
    check_preconditions: Callable[..., None] | None = None


class ToolNotFoundError(Exception):
    pass


class ToolRegistry:
    # Store registered tools in a dictionary
    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    # Register a new tool in the registry
    def register(self, tool: ToolDefinition) -> None:
        if tool.name in self._tools:
            raise ValueError(
                f"Tool '{tool.name}' is already registered"
            )

        self._tools[tool.name] = tool

    # Retrieve a tool by name from the registry
    def get(self, name: str) -> ToolDefinition:
        tool = self._tools.get(name)

        if tool is None:
            raise ToolNotFoundError(
                f"Tool '{name}' is not registered"
            )

        return tool

    # List all registered tools in the registry
    def list_tools(self) -> list[ToolDefinition]:
        return list(self._tools.values())
