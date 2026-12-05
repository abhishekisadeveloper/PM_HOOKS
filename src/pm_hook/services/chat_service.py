from sqlalchemy.orm import Session

from pm_hook.schemas.chat import ChatMessageResponse
from pm_hook.tools.setup import tool_registry
from pm_hook.clients.groq_client import GroqClient
from pm_hook.tools.tool_schema_converter import convert_tools_schema_to_groq_schema

groq_client = GroqClient()

groq_tools = convert_tools_schema_to_groq_schema(tool_registry)

print(f"Groq tools schema: {groq_tools}")  # Debugging line

def process_chat_message(
    message: str,
    project_id: int,
    db: Session
) -> ChatMessageResponse:

        # 1. Prepare conversation messages
    messages = [
        {
            "role": "user",
            "content": message,
        }
    ]

    # 2. Get available tools
    groq_tools = convert_tools_schema_to_groq_schema(
        tool_registry
    )

    # 3. Send message and tools to Groq
    response = groq_client.generate_response(
        messages=messages,
        tools=groq_tools,
    )

    # 4. Check whether Groq requested a tool
    if response.tool_calls:

        tool_call = response.tool_calls[0]

        tool_name = tool_call.function.name
        arguments = tool_call.function.arguments

        return ChatMessageResponse(
            success=True,
            response=None,
            tool_name=tool_name,
            tool_result={
                "arguments": arguments,
            },
        )

    # 5. Normal text response
    return ChatMessageResponse(
        success=True,
        response=response.content,
    )