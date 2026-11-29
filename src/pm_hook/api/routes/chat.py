from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from pm_hook.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse
)

from pm_hook.services.chat_service import process_chat_message
from pm_hook.db.session import get_db


router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"]
)


@router.post(
    "/messages",
    response_model=ChatMessageResponse
)
def receive_chat_message(
    request: ChatMessageRequest,
    db: Session = Depends(get_db)
) -> ChatMessageResponse:

# need to validate the request data before processing here...

    # print(f"Received chat message: {request}")  # Debugging line

    return process_chat_message(
        message=request.message,
        project_id=request.project_id,
        db=db
    )