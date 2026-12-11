import pytest
from fastapi.testclient import TestClient

from pm_hook.api.routes import chat
from pm_hook.core.exceptions import AppError
from pm_hook.db.session import get_db
from pm_hook.main import app
from pm_hook.schemas.chat import ChatMessageResponse

client = TestClient(app)


@pytest.fixture(autouse=True)
def override_db():
    """The route must not touch a real database during API tests."""
    app.dependency_overrides[get_db] = lambda: None
    yield
    app.dependency_overrides.clear()


def test_chat_endpoint_accepts_valid_message(monkeypatch):
    captured = {}

    def fake_process_chat_message(message, project_id, db):
        captured["message"] = message
        captured["project_id"] = project_id
        return ChatMessageResponse(
            success=True,
            response="ok",
        )

    monkeypatch.setattr(chat, "process_chat_message", fake_process_chat_message)

    response = client.post(
        "/api/chat/messages",
        json={
            "message": "Create a task for tomorrow",
            "project_id": 7,
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "response": "ok",
        "tool_name": None,
        "tool_result": None,
        "pending_action": None,
    }
    assert captured == {
        "message": "Create a task for tomorrow",
        "project_id": 7,
    }


def test_chat_endpoint_serializes_tool_response(monkeypatch):
    def fake_process_chat_message(message, project_id, db):
        return ChatMessageResponse(
            success=True,
            response="Created X",
            tool_name="create_task",
            tool_result={
                "arguments": {"title": "X"},
                "result": {"id": 42, "title": "X"},
            },
        )

    monkeypatch.setattr(chat, "process_chat_message", fake_process_chat_message)

    response = client.post(
        "/api/chat/messages",
        json={"message": "Create X", "project_id": 7},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["response"] == "Created X"
    assert body["tool_name"] == "create_task"
    assert body["tool_result"]["result"]["id"] == 42


def test_chat_endpoint_rejects_empty_message():
    response = client.post(
        "/api/chat/messages",
        json={
            "message": "",
            "project_id": 7,
        },
    )

    assert response.status_code == 422
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_chat_endpoint_rejects_missing_project_id():
    response = client.post(
        "/api/chat/messages",
        json={"message": "Create a task"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_chat_endpoint_rejects_missing_message():
    response = client.post(
        "/api/chat/messages",
        json={"project_id": 7},
    )

    assert response.status_code == 422


def test_unknown_endpoint_returns_404():
    response = client.get("/api/unknown")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "HTTP_ERROR"


def test_application_error_returns_expected_response(monkeypatch):
    def raise_project_error(message, project_id, db):
        raise AppError(
            message="Project not found",
            code="PROJECT_NOT_FOUND",
            status_code=404,
        )

    monkeypatch.setattr(chat, "process_chat_message", raise_project_error)

    response = client.post(
        "/api/chat/messages",
        json={"message": "Create a task", "project_id": 999},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "PROJECT_NOT_FOUND"
    assert response.json()["error"]["message"] == "Project not found"


def test_unexpected_error_returns_generic_500(monkeypatch):
    def raise_unexpected_error(message, project_id, db):
        raise RuntimeError("Internal database connection details")

    monkeypatch.setattr(chat, "process_chat_message", raise_unexpected_error)

    # Rebuild the app with debug=False so Starlette returns the registered
    # exception handler's JSON instead of a debug traceback.
    from pm_hook.core.config import get_settings

    monkeypatch.setattr(get_settings(), "debug", False)

    from pm_hook.main import create_app

    non_debug_app = create_app()
    non_debug_app.dependency_overrides[get_db] = lambda: None
    safe_client = TestClient(non_debug_app, raise_server_exceptions=False)

    response = safe_client.post(
        "/api/chat/messages",
        json={"message": "Create a task", "project_id": 7},
    )

    assert response.status_code == 500
    assert response.json() == {
        "success": False,
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred",
        },
        "details": None,
    }
