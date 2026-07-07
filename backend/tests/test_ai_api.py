from fastapi.testclient import TestClient

from app.database import get_or_create_board
from app.main import app


def signed_in_client() -> TestClient:
    client = TestClient(app)
    response = client.post(
        "/api/login", json={"username": "user", "password": "password"}
    )
    assert response.status_code == 200
    return client


def test_ai_chat_requires_sign_in() -> None:
    client = TestClient(app)

    response = client.post("/api/ai/chat", json={"message": "Move card-1"})

    assert response.status_code == 401


def test_ai_chat_returns_proposed_operations_without_mutating_board(monkeypatch) -> None:
    client = signed_in_client()
    original_board = get_or_create_board()

    def fake_generate_board_ai_response(board, message, history):
        assert board == original_board
        assert message == "Move card-1 to Review"
        assert history == [{"role": "user", "content": "Earlier note"}]
        return {
            "message": "I can move card-1 to Review.",
            "operations": [
                {
                    "type": "move_card",
                    "cardId": "card-1",
                    "targetColumnId": "col-review",
                    "targetIndex": 0,
                }
            ],
        }

    monkeypatch.setattr(
        "app.main.generate_board_ai_response", fake_generate_board_ai_response
    )

    response = client.post(
        "/api/ai/chat",
        json={
            "message": "Move card-1 to Review",
            "history": [{"role": "user", "content": "Earlier note"}],
        },
    )

    assert response.status_code == 200
    assert response.json()["operations"][0]["type"] == "move_card"
    assert get_or_create_board() == original_board


def test_ai_apply_requires_sign_in() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/ai/apply",
        json={"operations": [{"type": "rename_column", "columnId": "col-backlog"}]},
    )

    assert response.status_code == 401


def test_ai_apply_persists_confirmed_operations() -> None:
    client = signed_in_client()

    response = client.post(
        "/api/ai/apply",
        json={
            "operations": [
                {
                    "type": "rename_column",
                    "columnId": "col-backlog",
                    "title": "Ready",
                },
                {
                    "type": "create_card",
                    "columnId": "col-backlog",
                    "title": "AI-created card",
                    "details": "Created through confirmed AI apply.",
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["columns"][0]["title"] == "Ready"
    created_card_id = response.json()["columns"][0]["cardIds"][-1]
    assert response.json()["cards"][created_card_id]["title"] == "AI-created card"
    assert get_or_create_board()["columns"][0]["title"] == "Ready"


def test_ai_apply_rejects_unsupported_operation() -> None:
    client = signed_in_client()

    response = client.post(
        "/api/ai/apply",
        json={"operations": [{"type": "delete_card", "cardId": "card-1"}]},
    )

    assert response.status_code == 400
