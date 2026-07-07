# Database Design

This document defines the SQLite approach for the Project Management MVP.

## Goals

- Support the hardcoded MVP user now.
- Keep the schema ready for multiple users later.
- Store one Kanban board per signed-in user.
- Store the full board as JSON in `boards.data_json`.
- Keep implementation simple and easy to test.

## SQLite File

Use a local SQLite database file created automatically by the backend if it does not exist.

Recommended path inside the container:

```text
/app/data/pm.sqlite3
```

The exact path can be configurable later, but Part 6 should start with a simple default.

## Schema

```sql
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  password TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS boards (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL UNIQUE,
  data_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

## Table Notes

`users`

- `id`: internal primary key.
- `username`: unique login name. For the MVP, seed `user`.
- `password`: plain hardcoded MVP password value for now. For a real app this must become a password hash.
- `created_at`: useful for tests and future migration checks.

`boards`

- `id`: internal primary key.
- `user_id`: unique foreign key. This enforces one board per user for the MVP.
- `data_json`: full serialized Kanban board.
- `created_at`: useful for tests and future migration checks.
- `updated_at`: updated whenever `data_json` changes.

## Seed Data

On backend startup or first board access in Part 6:

- Create the database file if it does not exist.
- Create tables if they do not exist.
- Insert the MVP user if missing:

```text
username: user
password: password
```

- Create the user's default board if missing.

The default board should match the current frontend `initialData` shape from `frontend/src/lib/kanban.ts`.

## Board JSON Shape

`boards.data_json` stores a JSON object with this shape:

```json
{
  "columns": [
    {
      "id": "col-backlog",
      "title": "Backlog",
      "cardIds": ["card-1", "card-2"]
    }
  ],
  "cards": {
    "card-1": {
      "id": "card-1",
      "title": "Align roadmap themes",
      "details": "Draft quarterly themes with impact statements and metrics."
    }
  }
}
```

Rules:

- `columns` order is the display order.
- `column.cardIds` order is the card display order within that column.
- Every `cardId` in every column must exist in `cards`.
- Every card in `cards` should appear in exactly one column.
- Column IDs are stable.
- Card IDs are stable after creation.
- `title` and `details` are strings.

## Allowed Backend Operations

Part 6 should support these board operations:

### `read_board`

Returns the signed-in user's board JSON.

Validation:

- User must be signed in.
- If the board is missing, create it from default data and return it.

### `rename_column`

Input:

```json
{
  "columnId": "col-backlog",
  "title": "Next"
}
```

Validation:

- User must be signed in.
- `columnId` must exist.
- `title` must be a non-empty string after trimming.

### `add_card`

Input:

```json
{
  "columnId": "col-backlog",
  "title": "New card",
  "details": "Notes"
}
```

Validation:

- User must be signed in.
- `columnId` must exist.
- `title` must be a non-empty string after trimming.
- `details` may be empty and can default to `No details yet.`

### `update_card`

Input:

```json
{
  "cardId": "card-1",
  "title": "Updated title",
  "details": "Updated details"
}
```

Validation:

- User must be signed in.
- `cardId` must exist.
- `title` must be a non-empty string after trimming.
- `details` must be a string.

### `delete_card`

Input:

```json
{
  "cardId": "card-1"
}
```

Validation:

- User must be signed in.
- `cardId` must exist.
- The card must be removed from `cards`.
- The card ID must be removed from whichever column contains it.

### `move_card`

Input:

```json
{
  "cardId": "card-1",
  "targetColumnId": "col-review",
  "targetIndex": 0
}
```

Validation:

- User must be signed in.
- `cardId` must exist.
- `targetColumnId` must exist.
- `targetIndex` must be within the valid insert range for the target column.
- The card must appear in exactly one column after the move.

## AI Operation Scope

For the first AI-backed version, AI may only propose:

- `create_card`
- `update_card`
- `move_card`
- `rename_column`

AI-proposed operations must be validated by the same backend operation rules and must not be applied until the user confirms them.
AI can also answer questions about the read-only sample person profile without proposing board operations.

## Implementation Notes For Part 6

- Use Python's built-in `sqlite3` module unless a clear need for an ORM appears.
- Use JSON parsing and serialization through Python's standard `json` module.
- Keep database functions small and direct.
- Use transactions for mutations.
- Return the updated board after each mutation so the frontend can refresh from backend state.
- Do not add migrations tooling for the MVP.

## Tests For Part 6

Part 6 should include backend tests for:

- Database file and table creation.
- MVP user seeding.
- Default board creation.
- Reading the signed-in user's board.
- Each allowed board operation.
- Invalid IDs.
- Invalid empty titles.
- Board integrity after moving and deleting cards.
- Confirming one board per user through the `boards.user_id` unique constraint.
