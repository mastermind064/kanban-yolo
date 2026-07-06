import json
import sqlite3

import pytest

from app.board_data import default_board
from app.database import (
    MVP_PASSWORD,
    MVP_USERNAME,
    BoardError,
    add_card,
    connect,
    delete_card,
    get_database_path,
    get_or_create_board,
    initialize_database,
    move_card,
    rename_column,
    update_card,
)


def test_database_initializes_tables_and_seed_user() -> None:
    initialize_database()

    assert get_database_path().exists()
    with connect() as connection:
        user = connection.execute(
            "SELECT username, password FROM users WHERE username = ?", (MVP_USERNAME,)
        ).fetchone()
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            ).fetchall()
        }

    assert user["username"] == MVP_USERNAME
    assert user["password"] == MVP_PASSWORD
    assert {"users", "boards"}.issubset(tables)


def test_get_or_create_board_creates_default_board_once() -> None:
    board = get_or_create_board()

    assert board == default_board()
    with connect() as connection:
        board_count = connection.execute("SELECT COUNT(*) AS count FROM boards").fetchone()

    get_or_create_board()
    with connect() as connection:
        next_board_count = connection.execute(
            "SELECT COUNT(*) AS count FROM boards"
        ).fetchone()

    assert board_count["count"] == 1
    assert next_board_count["count"] == 1


def test_boards_are_unique_per_user() -> None:
    get_or_create_board()

    with connect() as connection:
        user = connection.execute("SELECT id FROM users WHERE username = ?", ("user",)).fetchone()
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO boards (user_id, data_json) VALUES (?, ?)",
                (user["id"], json.dumps(default_board())),
            )


def test_rename_column_updates_board() -> None:
    board = rename_column("col-backlog", "Next")

    assert board["columns"][0]["title"] == "Next"


def test_add_card_appends_to_column() -> None:
    board = add_card("col-backlog", "New card", "")
    column = board["columns"][0]
    card_id = column["cardIds"][-1]

    assert board["cards"][card_id]["title"] == "New card"
    assert board["cards"][card_id]["details"] == "No details yet."


def test_update_card_changes_title_and_details() -> None:
    board = update_card("card-1", "Updated", "Updated details")

    assert board["cards"]["card-1"] == {
        "id": "card-1",
        "title": "Updated",
        "details": "Updated details",
    }


def test_delete_card_removes_card_and_column_reference() -> None:
    board = delete_card("card-1")

    assert "card-1" not in board["cards"]
    assert all("card-1" not in column["cardIds"] for column in board["columns"])


def test_move_card_places_card_at_target_index() -> None:
    board = move_card("card-1", "col-review", 0)
    review_column = next(
        column for column in board["columns"] if column["id"] == "col-review"
    )

    assert review_column["cardIds"][0] == "card-1"
    assert sum(
        column["cardIds"].count("card-1") for column in board["columns"]
    ) == 1


def test_invalid_operations_raise_board_error() -> None:
    with pytest.raises(BoardError):
        rename_column("missing", "Name")
    with pytest.raises(BoardError):
        add_card("col-backlog", " ")
    with pytest.raises(BoardError):
        update_card("missing", "Title", "Details")
    with pytest.raises(BoardError):
        delete_card("missing")
    with pytest.raises(BoardError):
        move_card("card-1", "col-review", 99)
