from copy import deepcopy
from typing import Any

from .board_data import BoardData
from .database import create_card_id, get_or_create_board, save_board

SUPPORTED_OPERATION_TYPES = {"create_card", "update_card", "move_card", "rename_column"}


class AIOperationError(ValueError):
    pass


def validate_ai_response_payload(payload: dict[str, Any], board: BoardData) -> dict[str, Any]:
    message = payload.get("message")
    operations = payload.get("operations")

    if not isinstance(message, str) or not message.strip():
        raise AIOperationError("AI response message is required")
    if not isinstance(operations, list):
        raise AIOperationError("AI response operations must be a list")

    return {
        "message": message.strip(),
        "operations": [validate_operation(operation, board) for operation in operations],
    }


def validate_operation(operation: Any, board: BoardData) -> dict[str, Any]:
    if not isinstance(operation, dict):
        raise AIOperationError("Operation must be an object")

    operation_type = operation.get("type")
    if operation_type not in SUPPORTED_OPERATION_TYPES:
        raise AIOperationError("Unsupported operation type")

    if operation_type == "rename_column":
        column_id = require_string(operation.get("columnId"), "columnId")
        title = require_title(operation.get("title"))
        find_column(board, column_id)
        return {"type": operation_type, "columnId": column_id, "title": title}

    if operation_type == "update_card":
        card_id = require_string(operation.get("cardId"), "cardId")
        title = require_title(operation.get("title"))
        details = require_string(operation.get("details"), "details")
        if card_id not in board["cards"]:
            raise AIOperationError("Card not found")
        return {
            "type": operation_type,
            "cardId": card_id,
            "title": title,
            "details": details,
        }

    if operation_type == "create_card":
        column_id = require_string(operation.get("columnId"), "columnId")
        title = require_title(operation.get("title"))
        details = require_string(operation.get("details"), "details").strip()
        find_column(board, column_id)
        return {
            "type": operation_type,
            "columnId": column_id,
            "title": title,
            "details": details or "No details yet.",
        }

    card_id = require_string(operation.get("cardId"), "cardId")
    target_column_id = require_string(operation.get("targetColumnId"), "targetColumnId")
    if card_id not in board["cards"]:
        raise AIOperationError("Card not found")
    target_column = find_column(board, target_column_id)
    target_card_count = len(
        [existing_id for existing_id in target_column["cardIds"] if existing_id != card_id]
    )
    target_index = operation.get("targetIndex")
    if target_index is None:
        target_index = target_card_count
    if not isinstance(target_index, int) or isinstance(target_index, bool):
        raise AIOperationError("targetIndex must be an integer")
    if target_index < 0 or target_index > target_card_count:
        raise AIOperationError("Target index is out of range")
    return {
        "type": operation_type,
        "cardId": card_id,
        "targetColumnId": target_column_id,
        "targetIndex": target_index,
    }


def apply_confirmed_operations(
    operations: list[dict[str, Any]], username: str
) -> BoardData:
    board = get_or_create_board(username)
    next_board = deepcopy(board)

    for operation in operations:
        validated_operation = validate_operation(operation, next_board)
        mutate_board(next_board, validated_operation)

    return save_board(next_board, username)


def mutate_board(board: BoardData, operation: dict[str, Any]) -> None:
    operation_type = operation["type"]

    if operation_type == "rename_column":
        find_column(board, operation["columnId"])["title"] = operation["title"]
        return

    if operation_type == "update_card":
        card = board["cards"][operation["cardId"]]
        card["title"] = operation["title"]
        card["details"] = operation["details"]
        return

    if operation_type == "create_card":
        card_id = create_card_id(board)
        board["cards"][card_id] = {
            "id": card_id,
            "title": operation["title"],
            "details": operation["details"],
        }
        find_column(board, operation["columnId"])["cardIds"].append(card_id)
        return

    for column in board["columns"]:
        column["cardIds"] = [
            card_id
            for card_id in column["cardIds"]
            if card_id != operation["cardId"]
        ]
    target_column = find_column(board, operation["targetColumnId"])
    target_column["cardIds"].insert(operation["targetIndex"], operation["cardId"])


def require_string(value: Any, field_name: str) -> str:
    if not isinstance(value, str):
        raise AIOperationError(f"{field_name} is required")
    return value


def require_title(value: Any) -> str:
    title = require_string(value, "title").strip()
    if not title:
        raise AIOperationError("Title is required")
    return title


def find_column(board: BoardData, column_id: str) -> dict[str, Any]:
    for column in board["columns"]:
        if column["id"] == column_id:
            return column
    raise AIOperationError("Column not found")
