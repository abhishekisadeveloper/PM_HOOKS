from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PendingActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tool_name: str
    status: str
    project_id: int
    summary: str
    expires_at: datetime


class PendingActionResolveRequest(BaseModel):
    # No auth yet: require project scope and verify it matches the stored action.
    project_id: int = Field(gt=0, description="Project that owns the pending action")
