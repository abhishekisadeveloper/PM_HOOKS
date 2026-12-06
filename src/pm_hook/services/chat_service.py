import json

from sqlalchemy.orm import Session

from pm_hook.schemas.chat import ChatMessageResponse
from pm_hook.tools.setup import tool_registry
from pm_hook.clients.groq_client import GroqClient
from pm_hook.tools.tool_schema_converter import convert_tools_schema_to_groq_schema
from pm_hook.services.scope_service import classify_request
from pm_hook.schemas.scope import ScopeCategory

groq_client = GroqClient()



def process_chat_message(
    message: str,
    project_id: int,
    db: Session
) -> ChatMessageResponse:
    
    
    scope_result = classify_request(message)

    if scope_result.category == ScopeCategory.OUT_OF_SCOPE:
        return ChatMessageResponse(
            success=True,
            response=(
                "I can only help with project management "
                "and task-related requests."
            ),
        )

    if scope_result.category == ScopeCategory.NEEDS_CLARIFICATION:
        return ChatMessageResponse(
            success=True,
            response=(
                "Could you clarify your request? "
                "I can help with projects, tasks, and work planning."
            ),
        )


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
        
        try:
            # Parse JSON string into Python dictionary
            arguments = json.loads(
                tool_call.function.arguments
            )

            if not isinstance(arguments, dict):
                raise ValueError(
                    "Tool arguments must be a JSON object."
                )

            # Retrieve tool from registry
            tool = tool_registry.get(tool_name)

            # Execute the tool
            tool_result = tool.execute(
                arguments=arguments,
                project_id=project_id,
                db=db,
            )

        except json.JSONDecodeError as exc:
            raise ValueError(
                "Groq returned invalid JSON arguments."
            ) from exc

        return ChatMessageResponse(
            success=True,
            response=None,
            tool_name=tool_name,
            tool_result={
                "arguments": arguments,
                "result": tool_result,
            },
        )


    # 5. Normal text response
    return ChatMessageResponse(
        success=True,
        response=response.content,
    )