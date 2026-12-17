import json
import logging
from dataclasses import dataclass
from typing import Any, Callable, TypedDict

from langgraph.graph import END, StateGraph
from pydantic import ValidationError
from sqlalchemy.orm import Session

from pm_hook.clients.setup import groq_client
from pm_hook.exceptions.llm_exceptions import LLMError, LLMResponseError
from pm_hook.schemas.chat import ChatMessageResponse
from pm_hook.schemas.pending_action import PendingActionResponse
from pm_hook.schemas.scope import ScopeCategory, ScopeClassification
from pm_hook.services.pending_action_service import (
    build_action_summary,
    create_pending_action,
    to_pending_action_response,
)
from pm_hook.services.scope_service import classify_request
from pm_hook.tools.registry import ToolNotFoundError, ToolRegistry
from pm_hook.tools.setup import tool_registry
from pm_hook.tools.tool_schema_converter import convert_tools_schema_to_groq_schema


logger = logging.getLogger(__name__)

MAX_TOOL_CALLS = 5


class ValidatedToolCall(TypedDict):
    id: str
    tool_name: str
    arguments: dict[str, Any]
    requires_confirmation: bool


class ToolResultRecord(TypedDict):
    tool_call_id: str
    tool_name: str
    arguments: dict[str, Any]
    result: dict[str, Any]


class ChatGraphState(TypedDict, total=False):
    """Serializable runtime state for one chat request.

    External dependencies (db, Groq client, registry) are injected through
    ChatDependencies and are deliberately not stored here.
    """

    message: str
    project_id: int
    scope_category: ScopeCategory
    messages: list[dict[str, Any]]
    groq_tools: list[dict[str, Any]]
    assistant_message: dict[str, Any]
    tool_calls_raw: list[Any]
    validated_calls: list[ValidatedToolCall]
    tool_results: list[ToolResultRecord]
    pending_action: PendingActionResponse | None
    response: ChatMessageResponse | None


@dataclass(frozen=True)
class ChatDependencies:
    """Request-scoped services used by graph nodes."""

    db: Session
    groq_client: Any
    tool_registry: ToolRegistry
    classify_request: Callable[[str], ScopeClassification]
    convert_tools_schema_to_groq_schema: Callable[
        [ToolRegistry], list[dict[str, Any]]
    ]
    create_pending_action: Callable[..., Any]
    build_action_summary: Callable[[str, dict[str, Any]], str]
    to_pending_action_response: Callable[[Any], PendingActionResponse]


def _classify_scope_node(deps: ChatDependencies):
    def node(state: ChatGraphState) -> ChatGraphState:
        scope_result = deps.classify_request(state["message"])
        return {"scope_category": scope_result.category}

    return node


def _format_scope_response_node(state: ChatGraphState) -> ChatGraphState:
    if state["scope_category"] == ScopeCategory.OUT_OF_SCOPE:
        response = ChatMessageResponse(
            success=True,
            response=(
                "I can only help with project management "
                "and task-related requests."
            ),
        )
    else:
        response = ChatMessageResponse(
            success=True,
            response=(
                "Could you clarify your request? "
                "I can help with projects, tasks, and work planning."
            ),
        )

    return {"response": response}


def _route_after_scope(state: ChatGraphState) -> str:
    if state["scope_category"] == ScopeCategory.IN_SCOPE:
        return "in_scope"
    return "stop"


def _prepare_llm_input_node(deps: ChatDependencies):
    def node(state: ChatGraphState) -> ChatGraphState:
        messages = [{"role": "user", "content": state["message"]}]
        groq_tools = deps.convert_tools_schema_to_groq_schema(
            deps.tool_registry
        )
        return {"messages": messages, "groq_tools": groq_tools}

    return node


def _llm_decide_node(deps: ChatDependencies):
    def node(state: ChatGraphState) -> ChatGraphState:
        assistant_message = deps.groq_client.generate_response(
            messages=state["messages"],
            tools=state["groq_tools"],
        )

        # exclude_none=True drops empty fields like content=None.
        assistant_message_dict = assistant_message.model_dump(exclude_none=True)

        return {
            "assistant_message": assistant_message_dict,
            "tool_calls_raw": assistant_message.tool_calls or [],
        }

    return node


def _route_after_llm_decide(state: ChatGraphState) -> str:
    if state["assistant_message"].get("tool_calls"):
        return "tool"
    return "text"


def _format_text_response_node(state: ChatGraphState) -> ChatGraphState:
    return {
        "response": ChatMessageResponse(
            success=True,
            response=state["assistant_message"]["content"],
        )
    }


def _validate_tool_calls_node(deps: ChatDependencies):
    def node(state: ChatGraphState) -> ChatGraphState:
        raw_calls = state["tool_calls_raw"]

        if len(raw_calls) > MAX_TOOL_CALLS:
            raise LLMResponseError(
                "I couldn't complete that request. "
                "Please try fewer actions at once."
            )

        validated_calls: list[ValidatedToolCall] = []

        for tool_call in raw_calls:
            tool_name = tool_call.function.name

            try:
                arguments = json.loads(tool_call.function.arguments)

                if not isinstance(arguments, dict):
                    raise ValueError("Tool arguments must be a JSON object.")

                tool = deps.tool_registry.get(tool_name)

            except json.JSONDecodeError as exc:
                logger.warning("Groq returned invalid JSON arguments: %s", exc)
                raise LLMResponseError(
                    "I couldn't complete that request. "
                    "Please try rephrasing it."
                ) from exc

            except ToolNotFoundError as exc:
                logger.warning("Groq requested unknown tool: %s", tool_name)
                raise LLMResponseError(
                    "I couldn't complete that request. "
                    "Please try rephrasing it."
                ) from exc

            except ValueError as exc:
                logger.warning("Invalid tool arguments: %s", exc)
                raise LLMResponseError(
                    "I couldn't complete that request. "
                    "Please try rephrasing it."
                ) from exc

            if tool.validate_arguments is not None:
                try:
                    arguments = tool.validate_arguments(arguments)
                except ValidationError as exc:
                    logger.warning("Tool argument validation failed: %s", exc)
                    raise LLMResponseError(
                        "I couldn't complete that request. "
                        "Please try rephrasing it."
                    ) from exc

            validated_calls.append(
                ValidatedToolCall(
                    id=tool_call.id,
                    tool_name=tool_name,
                    arguments=arguments,
                    requires_confirmation=tool.requires_confirmation,
                )
            )

        return {"validated_calls": validated_calls}

    return node


def _route_after_validation(state: ChatGraphState) -> str:
    if any(
        call["requires_confirmation"] for call in state["validated_calls"]
    ):
        return "confirm"
    return "execute"


def _prepare_confirmation_node(deps: ChatDependencies):
    def node(state: ChatGraphState) -> ChatGraphState:
        sensitive_call = next(
            call
            for call in state["validated_calls"]
            if call["requires_confirmation"]
        )

        tool = deps.tool_registry.get(sensitive_call["tool_name"])

        # Read-only gate: never create a confirmation for a missing/out-of-scope
        # target. Uses the trusted backend project_id.
        if tool.check_preconditions is not None:
            tool.check_preconditions(
                arguments=sensitive_call["arguments"],
                project_id=state["project_id"],
                db=deps.db,
            )

        action = deps.create_pending_action(
            deps.db,
            project_id=state["project_id"],
            tool_name=sensitive_call["tool_name"],
            arguments=sensitive_call["arguments"],
        )

        pending_action = deps.to_pending_action_response(action)

        response_text = (
            f"Confirmation required: "
            f"{deps.build_action_summary(sensitive_call['tool_name'], sensitive_call['arguments'])}. "
            "Please confirm or cancel this action."
        )

        if len(state["validated_calls"]) > 1:
            response_text += (
                " Other requested operations were not executed; "
                "please retry them separately after confirmation."
            )

        return {
            "pending_action": pending_action,
            "response": ChatMessageResponse(
                success=True,
                response=response_text,
                tool_name=sensitive_call["tool_name"],
                tool_result=None,
                pending_action=pending_action,
            ),
        }

    return node


def _execute_tools_node(deps: ChatDependencies):
    def node(state: ChatGraphState) -> ChatGraphState:
        messages = list(state["messages"]) + [state["assistant_message"]]
        tool_results: list[ToolResultRecord] = []

        # Sequential by design: one SQLAlchemy session, internal commits in
        # services, and no proven independence between model-selected calls.
        for call in state["validated_calls"]:
            tool = deps.tool_registry.get(call["tool_name"])

            try:
                tool_result = tool.execute(
                    arguments=call["arguments"],
                    project_id=state["project_id"],
                    db=deps.db,
                )
            except ValidationError as exc:
                logger.warning("Tool argument validation failed: %s", exc)
                raise LLMResponseError(
                    "I couldn't complete that request. "
                    "Please try rephrasing it."
                ) from exc

            tool_message = {
                "role": "tool",
                "tool_call_id": call["id"],
                "content": json.dumps(tool_result),
            }
            messages.append(tool_message)

            tool_results.append(
                ToolResultRecord(
                    tool_call_id=call["id"],
                    tool_name=call["tool_name"],
                    arguments=call["arguments"],
                    result=tool_result,
                )
            )

        return {"messages": messages, "tool_results": tool_results}

    return node


def _generate_final_response_node(deps: ChatDependencies):
    def node(state: ChatGraphState) -> ChatGraphState:
        messages = state["messages"]

        logger.debug(
            "Messages sent to Groq #2:\n%s",
            json.dumps(messages, indent=2),
        )

        try:
            final_message = deps.groq_client.generate_response(
                messages=messages,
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

        tool_results = state["tool_results"]

        if len(tool_results) == 1:
            # Preserve the existing single-call API response shape.
            tool_name = tool_results[0]["tool_name"]
            tool_result: dict[str, Any] = {
                "arguments": tool_results[0]["arguments"],
                "result": tool_results[0]["result"],
            }
        else:
            # Multi-call results are explicitly aggregated. tool_name stays as
            # the first call name for backward compatibility.
            tool_name = tool_results[0]["tool_name"]
            tool_result = {
                "results": [dict(result) for result in tool_results]
            }

        return {
            "response": ChatMessageResponse(
                success=True,
                response=response_text,
                tool_name=tool_name,
                tool_result=tool_result,
            )
        }

    return node


def _build_chat_graph(deps: ChatDependencies):
    graph = StateGraph(ChatGraphState)

    graph.add_node("classify_scope", _classify_scope_node(deps))
    graph.add_node("format_scope_response", _format_scope_response_node)
    graph.add_node("prepare_llm_input", _prepare_llm_input_node(deps))
    graph.add_node("llm_decide", _llm_decide_node(deps))
    graph.add_node("format_text_response", _format_text_response_node)
    graph.add_node("validate_tool_calls", _validate_tool_calls_node(deps))
    graph.add_node("prepare_confirmation", _prepare_confirmation_node(deps))
    graph.add_node("execute_tools", _execute_tools_node(deps))
    graph.add_node("generate_final_response", _generate_final_response_node(deps))

    graph.set_entry_point("classify_scope")
    graph.add_conditional_edges(
        "classify_scope",
        _route_after_scope,
        {
            "in_scope": "prepare_llm_input",
            "stop": "format_scope_response",
        },
    )
    graph.add_edge("format_scope_response", END)
    graph.add_edge("prepare_llm_input", "llm_decide")
    graph.add_conditional_edges(
        "llm_decide",
        _route_after_llm_decide,
        {
            "tool": "validate_tool_calls",
            "text": "format_text_response",
        },
    )
    graph.add_edge("format_text_response", END)
    graph.add_conditional_edges(
        "validate_tool_calls",
        _route_after_validation,
        {
            "confirm": "prepare_confirmation",
            "execute": "execute_tools",
        },
    )
    graph.add_edge("prepare_confirmation", END)
    graph.add_edge("execute_tools", "generate_final_response")
    graph.add_edge("generate_final_response", END)

    return graph.compile()


def process_chat_message(
    message: str,
    project_id: int,
    db: Session,
) -> ChatMessageResponse:
    deps = ChatDependencies(
        db=db,
        groq_client=groq_client,
        tool_registry=tool_registry,
        classify_request=classify_request,
        convert_tools_schema_to_groq_schema=convert_tools_schema_to_groq_schema,
        create_pending_action=create_pending_action,
        build_action_summary=build_action_summary,
        to_pending_action_response=to_pending_action_response,
    )

    graph = _build_chat_graph(deps)

    result = graph.invoke(
        {
            "message": message,
            "project_id": project_id,
        }
    )

    return result["response"]
