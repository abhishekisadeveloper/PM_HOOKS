import json
import logging

from sqlalchemy.orm import Session

from pm_hook.schemas.chat import ChatMessageResponse
from pm_hook.tools.setup import tool_registry
from pm_hook.clients.setup import groq_client
from pm_hook.tools.tool_schema_converter import convert_tools_schema_to_groq_schema
from pm_hook.services.scope_service import classify_request
from pm_hook.schemas.scope import ScopeCategory


logger = logging.getLogger(__name__)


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
    first_message = groq_client.generate_response(
        messages=messages,
        tools=groq_tools,
    )
    
    print(f"Groq first_message ID: {first_message}")  # Debugging line
    
    # 4. Check whether Groq requested a tool
    if first_message.tool_calls:

        tool_call = first_message.tool_calls[0]
        tool_name = tool_call.function.name

        # exclude_none=True drops empty fields like content=None.
        assistant_message = first_message.model_dump(exclude_none=True)

        # Log it so we can see the real message shape (id, name, arguments).
        logger.debug(
            "Assistant tool-call message:\n%s",
            json.dumps(assistant_message, indent=2),
        )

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
            
            # Send the real result back to Groq, linked to the tool call it answers.
            tool_message = {
                "role": "tool",
                "tool_call_id": tool_call.id,          # must match the assistant message
                "content": json.dumps(tool_result),    # raw result, not the frontend envelope
            }
            
            followup_messages = messages + [assistant_message, tool_message]

            logger.debug(
                "Messages sent to Groq #2:\n%s",
                json.dumps(followup_messages, indent=2),
            )

            final_message = groq_client.generate_response(
                messages=followup_messages,            # no tools: cannot call another tool
            )

            logger.debug("Groq #2 response: %s", final_message)

        except json.JSONDecodeError as exc:
            raise ValueError(
                "Groq returned invalid JSON arguments."
            ) from exc

        return ChatMessageResponse(
            success=True,
            response=final_message.content,
            tool_name=tool_name,
            tool_result={
                "arguments": arguments,
                "result": tool_result,
            },
        )


    # 5. Normal text response
    return ChatMessageResponse(
        success=True,
        response=first_message.content,
    )