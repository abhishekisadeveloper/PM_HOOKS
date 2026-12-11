import pytest
from fastapi.testclient import TestClient

from pm_hook.api.routes import chat
from pm_hook.db.session import get_db
from pm_hook.main import app
from pm_hook.schemas.chat import ChatMessageResponse


client = TestClient(app)


@pytest.fixture(autouse=True)
def override_db():
    app.dependency_overrides[get_db] = lambda: None
    yield
    app.dependency_overrides.clear()


def test_confirm_action_endpoint(monkeypatch):
    captured = {}

    def fake_confirm(db, action_id, project_id):
        captured["action_id"] = action_id
        captured["project_id"] = project_id
        return ChatMessageResponse(success=True, response="Task 50 was deleted successfully.")

    monkeypatch.setattr(chat, "confirm_pending_action", fake_confirm)

    response = client.post(
        "/api/chat/actions/pa_123/confirm",
        json={"project_id": 7},
    )

    assert response.status_code == 200
    assert response.json()["response"] == "Task 50 was deleted successfully."
    assert captured == {"action_id": "pa_123", "project_id": 7}


def test_reject_action_endpoint(monkeypatch):
    monkeypatch.setattr(
        chat,
        "reject_pending_action",
        lambda db, action_id, project_id: ChatMessageResponse(success=True, response="Cancelled"),
    )

    response = client.post(
        "/api/chat/actions/pa_123/reject",
        json={"project_id": 7},
    )

    assert response.status_code == 200
    assert response.json()["response"] == "Cancelled"
