from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from pm_hook.db.session import get_db
from pm_hook.schemas.chat import (
    ChatMessageRequest,
    ChatMessageResponse,
)
from pm_hook.schemas.pending_action import PendingActionResolveRequest
from pm_hook.services.chat_service import process_chat_message
from pm_hook.services.pending_action_service import (
    confirm_pending_action,
    reject_pending_action,
)


router = APIRouter(
    prefix="/api/chat",
    tags=["Chat"]
)


@router.post(
    "/messages",
    response_model=ChatMessageResponse,
)
def receive_chat_message(
    request: ChatMessageRequest,
    db: Session = Depends(get_db),
) -> ChatMessageResponse:
    return process_chat_message(
        message=request.message,
        project_id=request.project_id,
        db=db,
    )


@router.post(
    "/actions/{action_id}/confirm",
    response_model=ChatMessageResponse,
)
def confirm_action(
    action_id: str,
    request: PendingActionResolveRequest,
    db: Session = Depends(get_db),
) -> ChatMessageResponse:
    # The frontend only confirms an opaque action ID + project scope.
    # The actual tool/args/project come from server-side stored state.
    return confirm_pending_action(
        db=db,
        action_id=action_id,
        project_id=request.project_id,
    )


@router.post(
    "/actions/{action_id}/reject",
    response_model=ChatMessageResponse,
)
def reject_action(
    action_id: str,
    request: PendingActionResolveRequest,
    db: Session = Depends(get_db),
) -> ChatMessageResponse:
    return reject_pending_action(
        db=db,
        action_id=action_id,
        project_id=request.project_id,
    )
