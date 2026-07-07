import pytest

from app.ai_operations import (
    AIOperationError,
    apply_confirmed_operations,
    validate_ai_response_payload,
    validate_operation,
)
from app.database import get_or_create_board


def test_validate_ai_response_payload_accepts_supported_operations() -> None:
    board = get_or_create_board()
    payload = {
        "message": "I can move that card.",
        "operations": [
            {
                "type": "move_card",
                "cardId": "card-1",
                "targetColumnId": "col-review",
                "targetIndex": 0,
            },
            {
                "type": "create_card",
                "columnId": "col-backlog",
                "title": "New AI card",
                "details": "Created from chat.",
            }
        ],
    }

    result = validate_ai_response_payload(payload, board)

    assert result == payload


def test_validate_operation_rejects_unsupported_operation() -> None:
    board = get_or_create_board()

    with pytest.raises(AIOperationError, match="Unsupported"):
        validate_operation({"type": "delete_card", "cardId": "card-1"}, board)


def test_validate_operation_accepts_create_card() -> None:
    board = get_or_create_board()

    result = validate_operation(
        {
            "type": "create_card",
            "columnId": "col-backlog",
            "title": "  New AI card  ",
            "details": "  ",
        },
        board,
    )

    assert result == {
        "type": "create_card",
        "columnId": "col-backlog",
        "title": "New AI card",
        "details": "No details yet.",
    }


def test_validate_operation_appends_move_when_target_index_is_null() -> None:
    board = get_or_create_board()

    result = validate_operation(
        {
            "type": "move_card",
            "cardId": "card-1",
            "targetColumnId": "col-progress",
            "targetIndex": None,
        },
        board,
    )

    assert result == {
        "type": "move_card",
        "cardId": "card-1",
        "targetColumnId": "col-progress",
        "targetIndex": 2,
    }


def test_validate_operation_rejects_missing_card() -> None:
    board = get_or_create_board()

    with pytest.raises(AIOperationError, match="Card not found"):
        validate_operation(
            {
                "type": "update_card",
                "cardId": "missing",
                "title": "Nope",
                "details": "Nope",
            },
            board,
        )


def test_apply_confirmed_operations_persists_all_operations() -> None:
    board = apply_confirmed_operations(
        [
            {"type": "rename_column", "columnId": "col-backlog", "title": "Next"},
            {
                "type": "update_card",
                "cardId": "card-1",
                "title": "Updated",
                "details": "Updated details",
            },
            {
                "type": "move_card",
                "cardId": "card-1",
                "targetColumnId": "col-review",
                "targetIndex": 0,
            },
            {
                "type": "create_card",
                "columnId": "col-backlog",
                "title": "Created by AI",
                "details": "Created from a confirmed AI proposal.",
            },
        ],
        "user",
    )

    assert board["columns"][0]["title"] == "Next"
    assert board["cards"]["card-1"]["title"] == "Updated"
    review_column = next(
        column for column in board["columns"] if column["id"] == "col-review"
    )
    assert review_column["cardIds"][0] == "card-1"
    backlog_column = next(
        column for column in board["columns"] if column["id"] == "col-backlog"
    )
    created_card_id = backlog_column["cardIds"][-1]
    assert board["cards"][created_card_id]["title"] == "Created by AI"
    assert (
        board["cards"][created_card_id]["details"]
        == "Created from a confirmed AI proposal."
    )

    persisted_board = get_or_create_board()
    assert persisted_board == board


def test_apply_confirmed_operations_is_atomic_for_invalid_operation() -> None:
    original_board = get_or_create_board()

    with pytest.raises(AIOperationError, match="Column not found"):
        apply_confirmed_operations(
            [
                {
                    "type": "rename_column",
                    "columnId": "col-backlog",
                    "title": "Should Not Persist",
                },
                {
                    "type": "rename_column",
                    "columnId": "missing",
                    "title": "Nope",
                },
            ],
            "user",
        )

    assert get_or_create_board() == original_board
