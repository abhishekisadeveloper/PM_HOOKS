from pm_hook.tools.registry import ToolRegistry
from pm_hook.tools.task_tools import register_task_tools


tool_registry = ToolRegistry()

register_task_tools(tool_registry)
print(f"Registered tools: {tool_registry.list_tools()}")  # Debugging line