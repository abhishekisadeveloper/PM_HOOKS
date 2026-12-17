import json
import logging
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from pydantic import ValidationError
from sqlalchemy.orm import Session

from pm_hook.clients.setup import groq_client
from pm_hook.exceptions.llm_exceptions import LLMError, LLMResponseError
from pm_hook.schemas.chat import ChatMessageResponse
from pm_hook.schemas.scope import ScopeCategory
from pm_hook.services.pending_action_service import (
    build_action_summary,
    create_pending_action,
    to_pending_action_response,
)
from pm_hook.services.scope_service import classify_request
from pm_hook.tools.registry import ToolNotFoundError
from pm_hook.tools.setup import tool_registry
from pm_hook.tools.tool_schema_converter import convert_tools_schema_to_groq_schema


logger = logging.getLogger(__name__)


class ChatGraphState(TypedDict, total=False):
    """Runtime state for one chat request. DB/client/registry stay as dependencies."""

    message: str
    project_id: int
    db: Session
    messages: list[dict[str, Any]]
    groq_tools: list[dict[str, Any]]
    assistant_message: Any
    tool_call: Any
    tool: Any
    tool_name: str
    arguments: dict[str, Any]
    tool_result: dict[str, Any]
    response: ChatMessageResponse


def _classify_scope_node(state: ChatGraphState) -> ChatGraphState:
    scope_result = classify_request(state["message"])

    if scope_result.category == ScopeCategory.OUT_OF_SCOPE:
        return {
            "response": ChatMessageResponse(
                success=True,
                response=(
                    "I can only help with project management "
                    "and task-related requests."
                ),
            )
        }

    if scope_result.category == ScopeCategory.NEEDS_CLARIFICATION:
        return {
            "response": ChatMessageResponse(
                success=True,
                response=(
                    "Could you clarify your request? "
                    "I can help with projects, tasks, and work planning."
                ),
            )
        }

    return {}


def _prepare_llm_input_node(state: ChatGraphState) -> ChatGraphState:
    messages = [{"role": "user", "content": state["message"]}]
    groq_tools = convert_tools_schema_to_groq_schema(tool_registry)
    return {"messages": messages, "groq_tools": groq_tools}


def _llm_decide_node(state: ChatGraphState) -> ChatGraphState:
    assistant_message = groq_client.generate_response(
        messages=state["messages"],
        tools=state["groq_tools"],
    )
    return {"assistant_message": assistant_message}


def _route_after_scope(state: ChatGraphState) -> str:
    return "end" if "response" in state else "prepare"


def _route_after_llm_decide(state: ChatGraphState) -> str:
    assistant_message = state["assistant_message"]
    if assistant_message.tool_calls:
        return "tool"
    return "text"


def _format_text_response_node(state: ChatGraphState) -> ChatGraphState:
    assistant_message = state["assistant_message"]
    return {
        "response": ChatMessageResponse(
            success=True,
            response=assistant_message.content,
        )
    }


def _handle_tool_call_node(state: ChatGraphState) -> ChatGraphState:
    assistant_message = state["assistant_message"]
    messages = state["messages"]
    project_id = state["project_id"]
    db = state["db"]

    tool_call = assistant_message.tool_calls[0]
    tool_name = tool_call.function.name

    # exclude_none=True drops empty fields like content=None.
    assistant_message_dict = assistant_message.model_dump(exclude_none=True)

    # Log it so we can see the real message shape (id, name, arguments).
    logger.debug(
        "Assistant tool-call message:\n%s",
        json.dumps(assistant_message_dict, indent=2),
    )

    # Parse the model's arguments and resolve the tool.
    # Any failure here is caused by the model, not by the user or the
    # database, so it becomes a controlled LLM error instead of a 500.
    try:
        # Parse JSON string into Python dictionary
        arguments = json.loads(tool_call.function.arguments)

        if not isinstance(arguments, dict):
            raise ValueError("Tool arguments must be a JSON object.")

        # Retrieve tool from registry
        tool = tool_registry.get(tool_name)

    except json.JSONDecodeError as exc:
        logger.warning("Groq returned invalid JSON arguments: %s", exc)
        raise LLMResponseError(
            "I couldn't complete that request. Please try rephrasing it."
        ) from exc

    except ToolNotFoundError as exc:
        logger.warning("Groq requested unknown tool: %s", tool_name)
        raise LLMResponseError(
            "I couldn't complete that request. Please try rephrasing it."
        ) from exc

    except ValueError as exc:
        logger.warning("Invalid tool arguments: %s", exc)
        raise LLMResponseError(
            "I couldn't complete that request. Please try rephrasing it."
        ) from exc

    # Validate before creating a pending action so bad args are never stored.
    if tool.validate_arguments is not None:
        try:
            arguments = tool.validate_arguments(arguments)
        except ValidationError as exc:
            logger.warning("Tool argument validation failed: %s", exc)
            raise LLMResponseError(
                "I couldn't complete that request. Please try rephrasing it."
            ) from exc

    # Sensitive actions pause here. No DB mutation, no tool execution.
    if tool.requires_confirmation:
        # Read-only gate: refuse to create a confirmation for nonexistent targets.
        if tool.check_preconditions is not None:
            tool.check_preconditions(
                arguments=arguments,
                project_id=project_id,
                db=db,
            )

        action = create_pending_action(
            db,
            project_id=project_id,  # trusted backend scope
            tool_name=tool_name,
            arguments=arguments,  # validated args only
        )

        return {
            "response": ChatMessageResponse(
                success=True,
                response=(
                    f"Confirmation required: {build_action_summary(tool_name, arguments)}. "
                    "Please confirm or cancel this action."
                ),
                tool_name=tool_name,
                tool_result=None,
                pending_action=to_pending_action_response(action),
            )
        }

    # Execute the tool. Real business errors (AppError, e.g. project not
    # found) must propagate with their own status codes. Only invalid
    # model-supplied arguments are converted into an LLM error.
    try:
        tool_result = tool.execute(
            arguments=arguments,
            project_id=project_id,
            db=db,
        )
    except ValidationError as exc:
        logger.warning("Tool argument validation failed: %s", exc)
        raise LLMResponseError(
            "I couldn't complete that request. Please try rephrasing it."
        ) from exc

    # The tool succeeded. From here on, a failed summary must NOT make
    # the client think the operation failed: the DB write already
    # happened, and tool_result is the proof of success.
    tool_message = {
        "role": "tool",
        "tool_call_id": tool_call.id,  # must match the assistant message
        "content": json.dumps(tool_result),  # raw result, not the frontend envelope
    }

    followup_messages = messages + [assistant_message_dict, tool_message]

    logger.debug(
        "Messages sent to Groq #2:\n%s",
        json.dumps(followup_messages, indent=2),
    )

    try:
        final_message = groq_client.generate_response(
            messages=followup_messages,
            # no tools: the model cannot start another tool call
        )
    except LLMError:
        logger.exception("Groq summary failed after tool success")
        final_message = None

    response_text = (
        final_message.content
        if final_message
        else (
            "Your request was completed successfully, "
            "but I couldn't generate a summary right now."
        )
    )

    logger.debug("Groq #2 response: %s", response_text)

    return {
        "response": ChatMessageResponse(
            success=True,
            response=response_text,
            tool_name=tool_name,
            tool_result={
                "arguments": arguments,
                "result": tool_result,
            },
        )
    }


def _build_chat_graph():
    graph = StateGraph(ChatGraphState)
    graph.add_node("classify_scope", _classify_scope_node)
    graph.add_node("prepare_llm_input", _prepare_llm_input_node)
    graph.add_node("llm_decide", _llm_decide_node)
    graph.add_node("format_text_response", _format_text_response_node)
    graph.add_node("handle_tool_call", _handle_tool_call_node)

    graph.set_entry_point("classify_scope")
    graph.add_conditional_edges(
        "classify_scope",
        _route_after_scope,
        {"prepare": "prepare_llm_input", "end": END},
    )
    graph.add_edge("prepare_llm_input", "llm_decide")
    graph.add_conditional_edges(
        "llm_decide",
        _route_after_llm_decide,
        {"tool": "handle_tool_call", "text": "format_text_response"},
    )
    graph.add_edge("handle_tool_call", END)
    graph.add_edge("format_text_response", END)
    return graph.compile()


_chat_graph = _build_chat_graph()


def process_chat_message(
    message: str,
    project_id: int,
    db: Session,
) -> ChatMessageResponse:
    result = _chat_graph.invoke(
        {
            "message": message,
            "project_id": project_id,
            "db": db,
        }
    )
    return result["response"]
