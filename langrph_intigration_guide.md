# PMHooks — LangGraph Integration Guide

Audience: backend developers who need to understand the current LangGraph orchestration layer, why it exists, and how to change it safely later.

This guide describes the implementation that is actually in the repository. It is not a generic LangGraph tutorial.

---

## 1. What we changed and why

### Short version

We added LangGraph as an **orchestration layer** around the existing PMHooks backend.

We did **not** rewrite:

- the Groq client
- the tool registry
- the tool execution services
- Pydantic validation
- PostgreSQL pending actions
- confirmation/rejection endpoints
- the existing exception hierarchy

The goal was to make the chat flow easier to see, test, and extend without moving business rules into the graph.

### Why LangGraph was added

Before LangGraph, `chat_service.py` was one long function. It classified scope, called Groq, parsed tool calls, validated arguments, created pending actions, executed tools, and generated final responses.

That worked, but the control flow was hard to see and hard to test in isolation.

Now the same work is split into named nodes and explicit conditional edges. Each node has one clear job.

### Main outcomes

- Conditional routing is visible in the graph.
- Tool-call validation is separate from execution.
- Multiple tool calls are handled safely and sequentially.
- SQLAlchemy session and service clients are injected, not stored in graph state.
- Confirmation remains a database-backed API workflow, not a LangGraph interrupt.
- Checkpointing was intentionally not added.
- Plain `pytest` no longer breaks on live API smoke scripts.

---

## 2. Changed files

### Source files

| File | What changed | Why |
|---|---|---|
| `pyproject.toml` | Added `langgraph>=1.3.4` | LangGraph is now a runtime dependency |
| `uv.lock` | Updated lockfile | Keeps dependency resolution reproducible |
| `src/pm_hook/services/chat_service.py` | Rewritten as a LangGraph workflow | Main orchestration layer |
| `src/pm_hook/services/scope_service.py` | Invalid classifier output now raises `LLMResponseError` | Avoids raw `ValueError` becoming generic 500 |
| `src/pm_hook/tools/setup.py` | Removed import-time `print` | Avoids side effects at module import |

### Test files

| File | What changed | Why |
|---|---|---|
| `tests/test_chat_graph.py` | Added routing, multi-call, and reliability tests | Covers new graph behavior |
| `tests/test_pending_action_service.py` | Added expired/wrong-scope/duplicate-confirm tests | Covers confirmation edge cases |

### Test hygiene

| Old path | New path | Why |
|---|---|---|
| `test_gemini.py` | `scripts/smoke_groq.py` | It was a live API manual script, not a test |
| `test_db.py` | `scripts/smoke_db.py` | It was a live DB manual script, not a test |

Both scripts now use `if __name__ == "__main__":` guards.

### Files intentionally not changed

- `src/pm_hook/clients/groq_client.py`
- `src/pm_hook/tools/registry.py`
- `src/pm_hook/tools/task_tools.py`
- `src/pm_hook/tools/tool_schema_converter.py`
- `src/pm_hook/services/pending_action_service.py`
- `src/pm_hook/api/routes/chat.py`
- `src/pm_hook/models/pending_action.py`
- `migrations/`

Reason: these components already work and own important security/business rules. The graph should orchestrate them, not replace them.

---

## 3. The graph

### 3.1 Flow diagram

```text
classify_scope
   |
   +-- out of scope / unclear --> format_scope_response --> END
   |
   +-- in scope --> prepare_llm_input
                       |
                       v
                    llm_decide
                       |
                       +-- no tool call --> format_text_response --> END
                       |
                       +-- tool calls --> validate_tool_calls
                                              |
                                              +-- any sensitive --> prepare_confirmation --> END
                                              |
                                              +-- all safe --> execute_tools
                                                                  |
                                                                  v
                                                            generate_final_response --> END
```

### 3.2 Node responsibilities

| Node | Responsibility | Does not do |
|---|---|---|
| `classify_scope` | Ask the existing scope classifier what category the message is | Does not answer the user |
| `format_scope_response` | Return fixed out-of-scope/clarification text | Does not call Groq |
| `prepare_llm_input` | Build the Groq message list and tool schemas | Does not call tools |
| `llm_decide` | First Groq call with tools | Does not execute tools |
| `format_text_response` | Return a normal text answer | Does not call tools |
| `validate_tool_calls` | Parse JSON, resolve tools, validate every call, enforce max limit | Does not mutate DB |
| `prepare_confirmation` | Check preconditions and create pending action | Does not execute tools |
| `execute_tools` | Execute safe tools sequentially and build tool messages | Does not call Groq |
| `generate_final_response` | Second Groq call without tools and final response formatting | Does not start new tool calls |

### 3.3 Conditional edges

| Edge | Condition | Reason |
|---|---|---|
| after `classify_scope` | in scope or not | Unrelated requests should not reach the LLM tool flow |
| after `llm_decide` | tool call exists or not | Groq can either answer directly or request tools |
| after `validate_tool_calls` | sensitive tool present or not | Sensitive operations must pause for confirmation |

### 3.4 Important design decision

`validate_tool_calls` and `execute_tools` are separate because:

- parsing/validation failures are model-output problems;
- execution failures are backend/business problems;
- validation must finish before **any** tool mutates the database.

---

## 4. State, dependencies, and durable records

### 4.1 Graph state

Graph state is only the data the workflow needs while one request is moving through nodes.

| Field | Type | Purpose | Written by | Persisted? |
|---|---|---|---|---|
| `message` | `str` | Original user message | initial invoke | No |
| `project_id` | `int` | Trusted backend scope | initial invoke | No |
| `scope_category` | `ScopeCategory` | Routing result | `classify_scope` | No |
| `messages` | `list[dict]` | Groq conversation for this request | `prepare_llm_input`, `execute_tools` | No |
| `groq_tools` | `list[dict]` | Groq function schemas | `prepare_llm_input` | No |
| `assistant_message` | `dict` | First Groq assistant message | `llm_decide` | No |
| `tool_calls_raw` | `list[Any]` | Raw Groq tool calls | `llm_decide` | No |
| `validated_calls` | `list[ValidatedToolCall]` | Normalized/validated calls | `validate_tool_calls` | No |
| `tool_results` | `list[ToolResultRecord]` | Executed tool results | `execute_tools` | No |
| `pending_action` | `PendingActionResponse \| None` | Confirmation response DTO | `prepare_confirmation` | No |
| `response` | `ChatMessageResponse \| None` | Final API response | response nodes | No |

### 4.2 External dependencies

These are injected through `ChatDependencies` and are **not** graph state:

- SQLAlchemy `Session`
- Groq client
- tool registry
- scope classifier function
- tool schema converter
- pending-action service functions

Why: a SQLAlchemy session is request-scoped and not serializable. It should never be placed in checkpointable state.

### 4.3 Durable business records

PostgreSQL remains the source of truth for:

- `projects`
- `tasks`
- `pending_actions`

The graph does not create a second copy of business state.

### 4.4 Trusted scope rule

`project_id` always comes from the backend request, never from the LLM.

Tool schemas do not expose `project_id`. Tool execution always receives the backend value. Pending actions store the trusted project scope in the database.

---

## 5. Edge cases and examples

### 5.1 Out-of-scope request

User:

> What is the weather today?

Flow:

1. `classify_scope` returns `OUT_OF_SCOPE`.
2. Edge routes to `format_scope_response`.
3. Graph ends before Groq tool logic.

Why: unrelated requests should not be allowed to reach project tools.

### 5.2 Unclear request

User:

> Do the thing.

Flow:

1. Scope is `NEEDS_CLARIFICATION`.
2. User gets a clarification message.
3. No tool call is made.

### 5.3 Normal text answer

User:

> How should I plan my project?

Flow:

1. Scope is `IN_SCOPE`.
2. Groq is called with tools.
3. Groq returns text only.
4. `format_text_response` returns the answer.

### 5.4 One safe tool call

User:

> Create a task called "Write tests".

Flow:

1. Groq calls `create_task`.
2. `validate_tool_calls` parses and validates.
3. Edge routes to `execute_tools`.
4. Tool executes with backend `project_id`.
5. `generate_final_response` calls Groq with the tool result.
6. API response keeps the old single-call shape:

```json
{
  "tool_name": "create_task",
  "tool_result": {
    "arguments": {"title": "Write tests"},
    "result": {"id": 42}
  }
}
```

### 5.5 Multiple safe tool calls

User:

> Create tasks "A" and "B".

Groq returns two tool calls.

Flow:

1. Every call is validated first.
2. If all are safe, they execute **sequentially**, in model order.
3. Each tool message uses its own `tool_call_id`.
4. Final response is generated once with all tool messages.

Multi-call response shape:

```json
{
  "tool_name": "create_task",
  "tool_result": {
    "results": [
      {
        "tool_call_id": "c1",
        "tool_name": "create_task",
        "arguments": {"title": "A"},
        "result": {"id": 41}
      },
      {
        "tool_call_id": "c2",
        "tool_name": "create_task",
        "arguments": {"title": "B"},
        "result": {"id": 42}
      }
    ]
  }
}
```

`tool_name` remains the first tool name for backward compatibility.

### 5.6 One invalid call in a batch

Groq returns:

- valid `create_task`
- invalid JSON for second call

Result:

- `LLMResponseError` is raised.
- **No** tool executes.
- The database is untouched.

Reason: validation must complete for the whole batch before any mutation.

### 5.7 Too many tool calls

The graph allows at most `MAX_TOOL_CALLS = 5`.

If Groq returns 6 calls:

- `LLMResponseError` is raised.
- No tools are resolved or executed.

Reason: prevents runaway or accidental large batches.

### 5.8 Sensitive tool alone

User:

> Delete task 50.

Flow:

1. Groq calls `delete_task`.
2. `validate_tool_calls` validates arguments.
3. Edge routes to `prepare_confirmation`.
4. Preconditions verify task 50 exists in the trusted project.
5. Pending action is stored in PostgreSQL.
6. No delete happens until the confirm endpoint is called.

### 5.9 Mixed safe + sensitive batch

Groq returns:

- `create_task`
- `delete_task`

Result:

- No tool executes.
- A pending action is created for `delete_task`.
- Response says the other requested operations were not executed.

Why this rule:

- We do not execute destructive operations without confirmation.
- We do not assume tool calls are independent.
- We avoid partial success followed by a separate confirmation flow.

### 5.10 Dependent tool calls

Example: Groq asks to create a task and then delete the newly created task in one response.

Current behavior:

- Calls execute in order, but dependencies are not inferred.
- If the second call needs the created ID, it must happen in a later user/LLM turn.

Reason: the model cannot safely receive the first result before the second call is already emitted.

### 5.11 Tool execution failure in a batch

Two safe calls are emitted. The first succeeds and commits. The second raises `AppError`.

Result:

- The error propagates to FastAPI.
- No final summary is generated.
- The first database change remains committed.

Known limitation: multi-tool execution is sequential but not all-or-nothing.

### 5.12 Summary LLM failure after tool success

Tool execution succeeds. Groq summary call fails with an `LLMError`.

Result:

- User still gets a success response.
- Text says the request completed but summary generation failed.

Reason: the DB mutation already happened. We must not tell the client it failed.

### 5.13 Bad scope classifier output

Scope classifier returns invalid JSON.

Before: raw `ValueError`, likely generic 500.

Now: `LLMResponseError`, controlled API error.

---

## 6. Confirmation workflow

### Design decision

Confirmation stays an **API-level workflow outside the graph**.

The graph creates the pending action and ends. Later, the frontend calls:

- `POST /api/chat/actions/{action_id}/confirm`
- `POST /api/chat/actions/{action_id}/reject`

Those endpoints still use `pending_action_service`.

### Why not LangGraph interrupt/resume

The existing database workflow already has:

- validated stored arguments
- trusted stored project scope
- expiry
- status transitions
- atomic claim before execution
- duplicate confirmation protection
- audit fields (`result`, `error`, `resolved_at`)

LangGraph interrupt/resume would add checkpoint/thread complexity without improving those guarantees.

### Security rules that must remain

- Never trust LLM-generated arguments at confirmation time.
- Use stored validated arguments from `pending_actions`.
- Verify the stored `project_id` independently.
- Do not execute expired, rejected, or already-executed actions.
- Use atomic `UPDATE ... WHERE status='pending'` claim.
- Treat concurrent confirmations as conflicts, not double execution.

---

## 7. Checkpointing decision

Decision: **no checkpointing yet**.

Reasoning:

- Business persistence already exists in PostgreSQL.
- Confirmation arrives in a separate HTTP request.
- The graph ends after creating the pending action.
- Graph resume is not needed for the current workflow.
- Current state contains messages and tool results that may include sensitive user data.
- Checkpoint storage lifecycle and cleanup are not defined yet.

If checkpointing is added later:

- use PostgreSQL-compatible storage;
- store references/IDs, not SQLAlchemy sessions;
- do not store secrets or raw sensitive payloads;
- define retention and cleanup.

---

## 8. Error-handling strategy

| Failure | Behavior | Why |
|---|---|---|
| Groq API failure | Existing `LLMError` hierarchy propagates | Preserve provider error mapping |
| Invalid classifier output | `LLMResponseError` | Controlled error, not generic 500 |
| Invalid tool JSON | `LLMResponseError` | Model-caused failure |
| Unknown tool | `LLMResponseError` | Model asked for unavailable tool |
| Pydantic validation failure | `LLMResponseError` before mutation | Bad model arguments never reach DB |
| Business `AppError` | Propagates with original status/code | FastAPI already maps it |
| DB failure | Propagates; `get_db()` rolls back | Do not hide infrastructure errors |
| Summary failure after success | Fallback success text | DB write already happened |
| Unexpected exception | Generic 500 handler | Do not silently swallow |

---

## 9. Tests

### How to run

```bash
pytest -q
```

At the time of writing:

```text
49 passed
```

### What is covered

Existing coverage:

- normal text response
- out-of-scope
- needs-clarification
- single valid tool call
- follow-up message structure
- invalid JSON arguments
- unknown tool
- invalid tool arguments
- summary failure fallback
- business error propagation
- pending action creation
- preconditions before pending
- API validation errors
- confirm/reject endpoint delegation
- backend project scope in tools
- target gone during confirmation

Added coverage:

- scope routing
- LLM-decision routing
- validation routing
- multiple safe tool calls
- invalid call in batch
- mixed sensitive batch
- max tool-call limit
- execution failure stops batch
- invalid classifier output
- Groq unavailable on first call
- wrong project scope
- expired pending action
- duplicate confirm claim failure

### Test conventions

- Never call live Groq or a live DB from automated tests.
- Mock `chat_service.groq_client`, `chat_service.tool_registry`, and `chat_service.classify_request`.
- Use `scripts/smoke_groq.py` and `scripts/smoke_db.py` only for manual checks.

---

## 10. Future developer notes

### How to add a new tool

1. Add a Pydantic args schema.
2. Add an `execute_*` function.
3. Register a `ToolDefinition`.
4. Do not expose `project_id` in the schema.
5. If the tool is destructive:
   - set `requires_confirmation=True`
   - add `validate_arguments`
   - add `check_preconditions`
6. Add tests for schema, execution scope, and confirmation behavior.

No graph change is needed for a normal new tool.

### How to add a new graph node

Use a node only if it has a distinct responsibility or external side effect.

Good reasons:

- a new external API call
- a new decision point
- a new mutation boundary
- a new error-isolation boundary

Bad reasons:

- "the file is getting long"
- "each helper deserves a node"
- "LangGraph can do it"

Simple helpers can stay ordinary Python functions inside a node.

### Do not move business rules into nodes

Keep these in the backend layer:

- project scope checks
- Pydantic validation
- DB transactions
- target existence checks
- pending-action state machine
- confirmation idempotency

### Be careful with state

Do not add to graph state:

- SQLAlchemy sessions
- raw tool callables
- API keys
- full database objects
- secrets
- large raw payloads

Use references and DTOs instead.

### Be careful with multi-call changes

If you change multi-call behavior, update all of these together:

- `validate_tool_calls`
- `execute_tools`
- `generate_final_response`
- API response documentation
- frontend handling of `tool_result.results`

---

## 11. Known limitations and deferred work

| Item | Status | Why deferred |
|---|---|---|
| No authentication yet | Open | Outside Week 6 scope |
| No conversation history | Open | Current chat is single-turn |
| Multiple tool results are not all-or-nothing | Known | Services commit internally |
| Duplicate pending action creation race | Known | confirm/reject is protected, creation dedupe is select-then-insert |
| Confirmation crash can leave `executing` state | Known | Needs recovery policy |
| No expired-action cleanup job | Known | Expiry is lazy on access |
| No checkpointing | Intentional | Not needed with DB pending actions |
| Multi-result frontend handling | Needs product decision | API shape was extended carefully |

---

## 12. Final status

Week 6 LangGraph orchestration is implemented with:

- clear node responsibilities
- explicit conditional routing
- minimal serializable state
- injected dependencies
- explicit multi-tool strategy
- preserved confirmation security
- no unnecessary checkpointing
- controlled error handling
- automated tests for important workflows

The most important principle: **LangGraph orchestrates the existing backend. It does not replace the backend.**
