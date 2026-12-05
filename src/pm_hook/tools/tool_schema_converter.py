
from typing import Any

from pm_hook.tools.registry import ToolRegistry


def convert_tools_schema_to_groq_schema(
    registry: ToolRegistry,
) -> list[dict[str, Any]]:

    groq_tools = []

    for tool in registry.list_tools():
        groq_tool = {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.arguments_schema,
            },
        }

        groq_tools.append(groq_tool)

    return groq_tools
