# Project Plan

This document is the execution checklist for the Project Management MVP.

## Confirmed Decisions

- Sign in will be handled by the backend with hardcoded credentials: `user` / `password`.
- SQLite will use `users` and `boards` tables. `boards.data_json` stores the full Kanban board JSON.
- AI board changes use limited confirmed operations: `create_card`, `update_card`, `move_card`, and `rename_column`.
- AI can answer questions about the read-only sample person profile.
- AI-proposed changes require user confirmation before being applied.
- AI connectivity will use the OpenAI Responses API with model `gpt-5.4-mini`.
- Keep the MVP simple and local. Do not add extra product features unless explicitly requested.

## Part 1: Plan

Goal: Turn this high-level plan into a practical implementation checklist and document the existing frontend.

Checklist:

- [x] Review root `AGENTS.md`.
- [x] Review this project plan.
- [x] Capture user decisions about auth, database shape, and AI operation scope.
- [x] Inspect the existing frontend structure.
- [x] Create `frontend/AGENTS.md` describing the current frontend code and constraints.
- [x] Get user approval before starting Part 2.

Tests:

- No application tests are required for documentation-only planning.
- Verify documentation is consistent with the confirmed decisions.

Success criteria:

- Plan includes implementation steps, tests, and success criteria for each part.
- Frontend context is documented for future agents.
- User approves moving from planning to scaffolding.

## Part 2: Scaffolding

Goal: Add the local container, backend skeleton, and server scripts without integrating the real frontend yet.

Checklist:

- [x] Create a minimal FastAPI backend in `backend/`.
- [x] Use `uv` for Python dependency management inside Docker.
- [x] Add a Dockerfile that builds and runs the FastAPI app.
- [x] Add Docker Compose if it simplifies local start and stop.
- [x] Add start and stop scripts for Windows, macOS, and Linux in `scripts/`.
- [x] Serve a simple static HTML page at `/`.
- [x] Add a simple API route such as `/api/health`.
- [x] Confirm the static page can call the health API.
- [x] Document minimal local run instructions in `README.md`.

Tests:

- Backend unit test for `/api/health`.
- Manual or scripted smoke test that Docker starts and serves `/`.
- Manual or scripted smoke test that `/api/health` returns success.

Success criteria:

- One command starts the app locally in Docker.
- One command stops the app locally.
- Visiting `/` shows the static hello-world page.
- The page can call the backend API.

Verification notes:

- Backend tests passed with `uv --native-tls run pytest`.
- Local uvicorn smoke check passed for `/` and `/api/health`.
- `docker compose config` passed.
- Docker runtime smoke check passed after Docker Desktop was ready.

## Part 3: Add Frontend

Goal: Build the existing Next.js frontend as a static site and serve it from FastAPI at `/`.

Checklist:

- [x] Configure the frontend for static export.
- [x] Update Docker build to install frontend dependencies and build the static site.
- [x] Copy the static frontend output into the backend image.
- [x] Serve frontend assets through FastAPI.
- [x] Keep the existing Kanban demo behavior working at `/`.
- [x] Preserve the current color scheme unless a later part requires changes.

Tests:

- Frontend unit tests with Vitest.
- Frontend e2e tests with Playwright.
- Backend/static serving smoke test.
- Docker smoke test for `/`.

Success criteria:

- Docker-served `/` shows the existing Kanban board.
- Existing add, delete, rename, and drag behavior still works.
- Static assets load without Next dev server.

Verification notes:

- Frontend unit tests passed with `npm run test:unit`.
- Frontend lint passed with `npm run lint`.
- Frontend static export passed with `npm run build`.
- Frontend Playwright e2e tests passed with `npm run test:e2e`.
- Backend tests passed with `uv --native-tls run pytest`.
- Docker build/start passed with `docker compose up --build -d`.
- Docker-served `/` returned the Kanban static export and `_next` CSS assets returned 200.
- Rendered Docker smoke check passed: page title `Kanban Studio`, 5 columns, add-card interaction, no console errors.

## Part 4: Backend Hardcoded Sign In

Goal: Require backend-backed sign in before the Kanban board is visible.

Checklist:

- [x] Add backend auth route for hardcoded credentials.
- [x] Keep credentials as `user` / `password` for MVP only.
- [x] Add a minimal session approach suitable for local MVP.
- [x] Add logout route or client-side logout behavior consistent with the chosen session approach.
- [x] Add a frontend login screen at `/` when not signed in.
- [x] Show the Kanban board after successful sign in.
- [x] Show a clear error for invalid credentials.

Tests:

- Backend tests for valid and invalid login.
- Backend tests for authenticated and unauthenticated access where applicable.
- Frontend unit tests for login form behavior.
- Playwright test for login, viewing board, and logout.

Success criteria:

- Unauthenticated users cannot see the Kanban board.
- `user` / `password` signs in successfully.
- Invalid credentials do not sign in.
- Logout returns the user to the login screen.

Verification notes:

- Backend auth tests passed with `uv --native-tls run pytest`.
- Frontend lint passed with `npm run lint`.
- Frontend unit tests passed with `npm run test:unit`.
- Frontend static export passed with `npm run build`.
- Frontend Playwright e2e tests passed with `npm run test:e2e`.
- Docker build/start passed with `docker compose up --build -d`.
- Docker API cookie smoke passed for `/api/session`, `/api/login`, and `/api/logout`.
- Rendered Docker auth smoke passed: login screen blocks Kanban, invalid login shows an error, valid login shows the board, add-card still works, logout returns to login.

## Part 5: Database Modeling

Goal: Define the SQLite schema and document the database approach before implementation.

Checklist:

- [x] Create a database design document in `docs/`.
- [x] Define a `users` table that supports future multiple users.
- [x] Define a `boards` table with `data_json` for the full Kanban board.
- [x] Include timestamps only if they are useful for implementation and tests.
- [x] Define the initial board JSON shape.
- [x] Define how one board is associated with one user for the MVP.
- [x] Define the allowed board operations and validation rules.
- [x] Get user sign-off before implementing the database.

Proposed starting schema:

```sql
CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  password TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE boards (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL UNIQUE,
  data_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

Tests:

- Schema review against MVP requirements.
- Documentation consistency check between `docs/PLAN.md` and `docs/DATABASE.md`.
- Later implementation should include database initialization tests.

Success criteria:

- User approves the schema before Part 6.
- The schema supports multiple users later.
- The schema supports one board per signed-in user now.
- The board JSON can represent columns, cards, and card order.

## Part 6: Backend Kanban API

Goal: Add API routes that persist and mutate the Kanban board for the signed-in user.

Checklist:

- [x] Initialize SQLite automatically if the database file does not exist.
- [x] Seed the hardcoded MVP user if missing.
- [x] Create a default board for the user if missing.
- [x] Add route to read the signed-in user's board.
- [x] Add route to update a card.
- [x] Add route to add a card.
- [x] Add route to delete a card.
- [x] Add route to move a card.
- [x] Add route to rename a column.
- [x] Add simple request validation for board operations.
- [x] Keep API responses small and predictable.

Tests:

- Database initialization tests.
- Seed user and default board tests.
- Backend tests for reading a board.
- Backend tests for `update_card`.
- Backend tests for `add_card`.
- Backend tests for `delete_card`.
- Backend tests for `move_card`.
- Backend tests for `rename_column`.
- Backend tests for invalid operation inputs.

Success criteria:

- Database is created automatically.
- The signed-in user has one persistent board.
- Supported board operations update `boards.data_json`.
- Invalid operations return clear errors without corrupting the board.

Verification notes:

- Backend tests passed with `uv --native-tls run pytest`.
- Docker build/start passed with `docker compose up --build -d`.
- Docker API smoke passed for unauthenticated board rejection, login, read board, rename column, add card, update card, move card, delete card, and SQLite file creation.
- Local Docker database was reset to the default board after mutation smoke testing.

## Part 7: Frontend + Backend Persistence

Goal: Replace local-only board state with backend persistence.

Checklist:

- [x] Add frontend API client helpers.
- [x] Load the board from the backend after sign in.
- [x] Persist column rename through the backend.
- [x] Persist card move through the backend.
- [x] Add simple card editing UI for title and details.
- [x] Persist card edits through the backend.
- [x] Persist the existing add-card behavior through the backend.
- [x] Persist the existing delete-card behavior through the backend.
- [x] Add loading and error states without overbuilding.
- [x] Refresh UI from backend responses after mutations.

Tests:

- Frontend unit tests for API client behavior where practical.
- Component tests for loading and error states.
- Playwright tests for login and persisted board changes.
- Backend integration tests for API behavior.

Success criteria:

- Refreshing the page keeps saved board changes.
- UI state matches backend state after each supported operation.
- Cards can be edited and the edits persist.
- Local-only `initialData` is used only as seed/default data, not as the live source after login.

Verification notes:

- Drag-and-drop bug was reproduced before the fix: after emptying Review, dropping `card-1` back into Review failed (`reviewHasCard1: false`).
- Drag-and-drop now prioritizes pointer collisions before closest-corner fallback; the same Docker repro passed (`reviewHasCard1: true`, no console errors).
- Frontend unit tests passed with `npm run test:unit`.
- Frontend lint passed with `npm run lint`.
- Frontend static export passed with `npm run build`.
- Frontend Playwright e2e tests passed with `npm run test:e2e`, including empty Review drag regression and edit-after-refresh coverage.
- Backend tests passed with `uv --native-tls run pytest` from `backend/`.
- Docker build/start passed with `docker compose up --build -d`.
- Docker rendered persistence smoke passed: login, load 5 columns, add card, drag to Review, edit card, reload, verify card still persisted, cleanup card, and no console errors.

## Part 8: AI Connectivity

Goal: Confirm the backend can call the OpenAI Responses API using the configured model.

Checklist:

- [x] Read `OPENAI_API_KEY` from the project root `.env` without logging it.
- [x] Add OpenAI Responses API client code in the backend.
- [x] Configure model as `gpt-5.4-mini`.
- [x] Add a minimal test route or script for AI connectivity.
- [x] Test with a simple prompt such as `2+2`.
- [x] Keep API keys out of logs and committed files.
- [x] Get user approval before implementing the OpenAI connectivity.

Tests:

- Unit tests with mocked OpenAI Responses API responses.
- Manual connectivity test using the real `.env` key.

Success criteria:

- Mocked AI tests pass without network access.
- Real connectivity test returns a valid answer.
- Missing API key produces a clear configuration error.

Verification notes:

- Backend tests passed with `uv --native-tls run pytest`.
- Real OpenAI connectivity smoke passed with `uv --native-tls run python scripts/ai_smoke.py`.
- The smoke prompt was `What is 2+2? Reply with only the number.` and returned `4`.
- Local Windows smoke initially failed on TLS certificate validation, then passed after adding `truststore` so verification uses the native OS trust store without disabling SSL verification.
- Docker Compose now passes `.env` into the container through `env_file`.
- Docker OpenAI smoke passed with `OPENAI_CA_BUNDLE` pointing to a mounted PEM bundle; the backend combines that bundle with certifi and keeps SSL verification enabled.

## Part 9: AI Structured Board Operations

Goal: Let the backend ask AI for a chat response plus optional limited board operations.

Checklist:

- [x] Define the AI request payload: board JSON, user message, and conversation history.
- [x] Define the structured response schema.
- [x] Limit operations to `create_card`, `update_card`, `move_card`, and `rename_column`.
- [x] Validate AI output before returning it to the frontend.
- [x] Do not apply AI operations automatically.
- [x] Return proposed operations to the frontend for user confirmation.
- [x] Add an endpoint to apply confirmed operations.
- [x] Persist confirmed operations to `boards.data_json`.

Tests:

- Unit tests for structured response parsing.
- Unit tests for rejecting unsupported AI operations.
- Backend tests for applying confirmed operations.
- Backend tests proving unconfirmed operations do not mutate the board.
- Mocked AI tests for responses with and without proposed operations.

Success criteria:

- AI can answer without changing the board.
- AI can propose only supported operations.
- User confirmation is required before mutation.
- Confirmed operations persist correctly.

Verification notes:

- Backend tests passed with `uv --native-tls run pytest`.
- Mocked AI API tests proved `/api/ai/chat` returns proposed operations without mutating the board.
- Unit tests reject unsupported AI operation types such as `delete_card`.
- Confirmed operation apply tests passed for `create_card`, `rename_column`, `update_card`, and `move_card`.
- Invalid confirmed operation batches are atomic: if a later operation is invalid, earlier operations in the batch are not persisted.
- Real OpenAI Structured Outputs smoke passed: a read-only board question returned a message with `operations_count: 0`.
- Docker build/start passed with `docker compose up --build -d`.
- Docker endpoint smoke passed for `/api/ai/apply`: confirmed `rename_column` persisted and then restored the original title.
- Docker OpenAI Structured Outputs smoke passed with `OPENAI_CA_BUNDLE`: read-only board question returned `operations_count: 0`.

## Part 10: AI Chat Sidebar

Goal: Add the AI chat sidebar to the frontend and connect it to the backend AI workflow.

Checklist:

- [x] Add a sidebar chat UI that works with the existing Kanban layout.
- [x] Send user messages to the backend with conversation context.
- [x] Display assistant responses.
- [x] Display proposed board operations in a confirmation UI.
- [x] Apply confirmed operations through the backend.
- [x] Refresh the board after confirmed AI changes.
- [x] Keep rejected operations from changing the board.
- [x] Add useful loading and error states.

Tests:

- Component tests for chat message rendering.
- Component tests for confirmation and rejection of proposed operations.
- Mocked API tests for AI responses.
- Playwright test for chat response without board change.
- Playwright test for proposed operation, confirmation, and board refresh.

Success criteria:

- Sidebar chat is usable alongside the Kanban board.
- AI changes never apply without user confirmation.
- Confirmed AI changes persist and refresh the UI.
- The UI remains simple, clear, and consistent with the project color scheme.

Verification notes:

- Frontend unit tests passed with `npm run test:unit`.
- Frontend lint passed with `npm run lint`.
- Frontend static export passed with `npm run build`.
- Frontend Playwright e2e tests passed with `npm run test:e2e`.
- Backend tests passed with `uv --native-tls run pytest`.
- E2E coverage includes proposed AI changes, confirmation, and board refresh.
- Rejected AI proposals do not call board update in component tests.
- Docker build/start passed with `docker compose up --build -d`.
- Rendered Docker smoke passed: sidebar visible, mocked AI proposal displayed, confirmed proposal applied through real `/api/ai/apply`, board title persisted after reload, original title restored, and no console errors.
- Mobile rendered smoke passed at `390x844`: AI sidebar remains visible below the board layout.
