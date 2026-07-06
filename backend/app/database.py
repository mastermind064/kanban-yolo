import json
import os
import sqlite3
from pathlib import Path
from time import time_ns

from .board_data import BoardData, default_board

MVP_USERNAME = "user"
MVP_PASSWORD = "password"
DEFAULT_DB_PATH = Path("/app/data/pm.sqlite3")


class BoardError(ValueError):
    pass


def get_database_path() -> Path:
    return Path(os.environ.get("PM_DB_PATH", DEFAULT_DB_PATH))


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(db_path: Path | None = None) -> None:
    with connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              username TEXT NOT NULL UNIQUE,
              password TEXT NOT NULL,
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS boards (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
              user_id INTEGER NOT NULL UNIQUE,
              data_json TEXT NOT NULL,
              created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
              FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
            """
        )
        connection.execute(
            "INSERT OR IGNORE INTO users (username, password) VALUES (?, ?)",
            (MVP_USERNAME, MVP_PASSWORD),
        )


def get_user_id(username: str = MVP_USERNAME, db_path: Path | None = None) -> int:
    initialize_database(db_path)
    with connect(db_path) as connection:
        row = connection.execute(
            "SELECT id FROM users WHERE username = ?", (username,)
        ).fetchone()
        if row is None:
            raise BoardError("User not found")
        return int(row["id"])


def get_or_create_board(username: str = MVP_USERNAME, db_path: Path | None = None) -> BoardData:
    user_id = get_user_id(username, db_path)
    with connect(db_path) as connection:
        row = connection.execute(
            "SELECT data_json FROM boards WHERE user_id = ?", (user_id,)
        ).fetchone()
        if row is None:
            board = default_board()
            connection.execute(
                "INSERT INTO boards (user_id, data_json) VALUES (?, ?)",
                (user_id, serialize_board(board)),
            )
            return board
        return deserialize_board(str(row["data_json"]))


def save_board(board: BoardData, username: str = MVP_USERNAME, db_path: Path | None = None) -> BoardData:
    validate_board_integrity(board)
    user_id = get_user_id(username, db_path)
    with connect(db_path) as connection:
        connection.execute(
            """
            UPDATE boards
            SET data_json = ?, updated_at = CURRENT_TIMESTAMP
            WHERE user_id = ?
            """,
            (serialize_board(board), user_id),
        )
    return board


def serialize_board(board: BoardData) -> str:
    return json.dumps(board, separators=(",", ":"), sort_keys=True)


def deserialize_board(data_json: str) -> BoardData:
    board = json.loads(data_json)
    validate_board_integrity(board)
    return board


def rename_column(column_id: str, title: str, username: str = MVP_USERNAME) -> BoardData:
    clean_title = require_title(title)
    board = get_or_create_board(username)
    column = find_column(board, column_id)
    column["title"] = clean_title
    return save_board(board, username)


def add_card(
    column_id: str, title: str, details: str = "", username: str = MVP_USERNAME
) -> BoardData:
    clean_title = require_title(title)
    clean_details = details.strip() or "No details yet."
    board = get_or_create_board(username)
    column = find_column(board, column_id)
    card_id = create_card_id(board)
    board["cards"][card_id] = {
        "id": card_id,
        "title": clean_title,
        "details": clean_details,
    }
    column["cardIds"].append(card_id)
    return save_board(board, username)


def update_card(
    card_id: str, title: str, details: str, username: str = MVP_USERNAME
) -> BoardData:
    clean_title = require_title(title)
    board = get_or_create_board(username)
    card = board["cards"].get(card_id)
    if card is None:
        raise BoardError("Card not found")
    card["title"] = clean_title
    card["details"] = details
    return save_board(board, username)


def delete_card(card_id: str, username: str = MVP_USERNAME) -> BoardData:
    board = get_or_create_board(username)
    if card_id not in board["cards"]:
        raise BoardError("Card not found")
    del board["cards"][card_id]
    for column in board["columns"]:
        column["cardIds"] = [existing_id for existing_id in column["cardIds"] if existing_id != card_id]
    return save_board(board, username)


def move_card(
    card_id: str, target_column_id: str, target_index: int, username: str = MVP_USERNAME
) -> BoardData:
    board = get_or_create_board(username)
    if card_id not in board["cards"]:
        raise BoardError("Card not found")
    target_column = find_column(board, target_column_id)

    for column in board["columns"]:
        column["cardIds"] = [existing_id for existing_id in column["cardIds"] if existing_id != card_id]

    if target_index < 0 or target_index > len(target_column["cardIds"]):
        raise BoardError("Target index is out of range")

    target_column["cardIds"].insert(target_index, card_id)
    return save_board(board, username)


def require_title(title: str) -> str:
    clean_title = title.strip()
    if not clean_title:
        raise BoardError("Title is required")
    return clean_title


def find_column(board: BoardData, column_id: str) -> dict:
    for column in board["columns"]:
        if column["id"] == column_id:
            return column
    raise BoardError("Column not found")


def create_card_id(board: BoardData) -> str:
    while True:
        card_id = f"card-{time_ns()}"
        if card_id not in board["cards"]:
            return card_id


def validate_board_integrity(board: BoardData) -> None:
    if not isinstance(board.get("columns"), list) or not isinstance(board.get("cards"), dict):
        raise BoardError("Invalid board shape")

    seen_card_ids: set[str] = set()
    for column in board["columns"]:
        if not isinstance(column.get("id"), str):
            raise BoardError("Invalid column id")
        if not isinstance(column.get("title"), str):
            raise BoardError("Invalid column title")
        card_ids = column.get("cardIds")
        if not isinstance(card_ids, list):
            raise BoardError("Invalid column cardIds")
        for card_id in card_ids:
            if card_id not in board["cards"]:
                raise BoardError("Column references missing card")
            if card_id in seen_card_ids:
                raise BoardError("Card appears in multiple columns")
            seen_card_ids.add(card_id)

    for card_id, card in board["cards"].items():
        if card_id != card.get("id"):
            raise BoardError("Card id mismatch")
        if not isinstance(card.get("title"), str):
            raise BoardError("Invalid card title")
        if not isinstance(card.get("details"), str):
            raise BoardError("Invalid card details")
        if card_id not in seen_card_ids:
            raise BoardError("Card is not assigned to a column")
