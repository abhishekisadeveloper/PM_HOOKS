from sqlalchemy.orm import Session

from pm_hook.schemas.chat import ChatMessageResponse
from pm_hook.tools.setup import tool_registry
from pm_hook.clients.groq_client import GroqClient


groq_client = GroqClient()

def process_chat_message(
    message: str,
    project_id: int,
    db: Session
) -> ChatMessageResponse:

    response = groq_client.generate_response(message)

    return ChatMessageResponse(
        success=True,
        response=response,
        tool_name="Groq",
        tool_result={"response": response}
    )