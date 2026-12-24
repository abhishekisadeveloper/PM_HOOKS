from pm_hook.tools.project_tools import register_project_tools
from pm_hook.tools.registry import ToolRegistry
from pm_hook.tools.task_tools import register_task_tools


tool_registry = ToolRegistry()

register_task_tools(tool_registry)
register_project_tools(tool_registry)
