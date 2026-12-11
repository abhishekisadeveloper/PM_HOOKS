from pydantic import BaseModel, Field
from typing import Any

from pm_hook.schemas.pending_action import PendingActionResponse


# This is for client req. format verification.
class ChatMessageRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=2000,
        description="The user's chat message"
    )
    project_id: int = Field(
        gt=0,
        description="The project where the task will be created"
    )


# This is for server res. format verification.
class ChatMessageResponse(BaseModel):
    success: bool
    response: str | None = None
    tool_name: str | None = None
    tool_result: dict[str, Any] | None = None
    # Present when a sensitive action needs human confirmation.
    pending_action: PendingActionResponse | None = None
