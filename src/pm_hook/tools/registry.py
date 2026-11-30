
from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class ToolDefinition:
    name: str
    description: str
    arguments_schema: dict[str, Any]
    execute: Callable[..., Any]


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

        # print(f"Retrieved tool '{name}' from registry: {self._tools}")  # Debugging line
        return tool

    # List all registered tools in the registry
    def list_tools(self) -> list[ToolDefinition]:
        return list(self._tools.values())
