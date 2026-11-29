from sqlalchemy.orm import Session

from pm_hook.schemas.chat import ChatMessageResponse
from pm_hook.tools.setup import tool_registry


def process_chat_message(
    message: str,
    project_id: int,
    db: Session
) -> ChatMessageResponse:

    # 1. Manually select the tool
    tool_name = "create_task"

    # 2. Retrieve the tool from registry
    tool = tool_registry.get(tool_name)
    
    # print(f"Tool registry: {tool_registry.get(tool_name)}")  # Debugging line
    
    # 3. Prepare tool arguments
    arguments = {
        "project_id": project_id,
        "title": message
    }

    # print(f"Tool arguments: {arguments}")  # Debugging line

    # 4. Execute the tool
    result = tool.execute(
        arguments=arguments,
        db=db
    )

    # 5. Return structured response
    return ChatMessageResponse(
        success=True,
        tool_name=tool_name,
        tool_result=result
    )