from fastapi.testclient import TestClient

from app.main import app


def signed_in_client() -> TestClient:
    client = TestClient(app)
    response = client.post(
        "/api/login", json={"username": "user", "password": "password"}
    )
    assert response.status_code == 200
    return client


def test_board_requires_sign_in() -> None:
    client = TestClient(app)

    response = client.get("/api/board")

    assert response.status_code == 401


def test_read_board_returns_default_board_for_signed_in_user() -> None:
    client = signed_in_client()

    response = client.get("/api/board")

    assert response.status_code == 200
    assert response.json()["columns"][0]["id"] == "col-backlog"
    assert response.json()["cards"]["card-1"]["title"] == "Align roadmap themes"


def test_rename_column_route_updates_board() -> None:
    client = signed_in_client()

    response = client.patch(
        "/api/board/columns/col-backlog", json={"title": "Next"}
    )

    assert response.status_code == 200
    assert response.json()["columns"][0]["title"] == "Next"


def test_add_card_route_updates_board() -> None:
    client = signed_in_client()

    response = client.post(
        "/api/board/cards",
        json={"columnId": "col-backlog", "title": "API card", "details": ""},
    )

    assert response.status_code == 200
    board = response.json()
    card_id = board["columns"][0]["cardIds"][-1]
    assert board["cards"][card_id]["title"] == "API card"
    assert board["cards"][card_id]["details"] == "No details yet."


def test_update_card_route_updates_board() -> None:
    client = signed_in_client()

    response = client.patch(
        "/api/board/cards/card-1",
        json={"title": "Updated", "details": "Updated details"},
    )

    assert response.status_code == 200
    assert response.json()["cards"]["card-1"]["title"] == "Updated"


def test_delete_card_route_updates_board() -> None:
    client = signed_in_client()

    response = client.delete("/api/board/cards/card-1")

    assert response.status_code == 200
    board = response.json()
    assert "card-1" not in board["cards"]
    assert all("card-1" not in column["cardIds"] for column in board["columns"])


def test_move_card_route_updates_board() -> None:
    client = signed_in_client()

    response = client.post(
        "/api/board/cards/card-1/move",
        json={"targetColumnId": "col-review", "targetIndex": 0},
    )

    assert response.status_code == 200
    review_column = next(
        column for column in response.json()["columns"] if column["id"] == "col-review"
    )
    assert review_column["cardIds"][0] == "card-1"


def test_invalid_board_operation_returns_error() -> None:
    client = signed_in_client()

    response = client.patch("/api/board/columns/missing", json={"title": "Next"})

    assert response.status_code == 400
