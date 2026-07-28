# Frontend Context

This directory contains the production frontend for the Project Management MVP.
Next.js exports it as a static site, and FastAPI serves the generated files together
with the backend API from the same origin.

## Current Stack

- Next.js App Router configured for static export.
- React client components with TypeScript.
- Tailwind CSS v4 through `globals.css`.
- `@dnd-kit` for drag and drop.
- Vitest and Testing Library for unit/component tests.
- Playwright for end-to-end tests.

## Current Structure

- `src/app/page.tsx` renders `AuthGate`.
- `src/app/layout.tsx` defines the app shell and fonts.
- `src/app/globals.css` defines Tailwind import, CSS variables, and global styles.
- `src/components/AuthGate.tsx` checks the backend session and owns login/logout UI.
- `src/components/KanbanBoard.tsx` loads the persisted board, owns the displayed
  board state, and sends all mutations to the backend.
- `src/components/KanbanColumn.tsx` renders one droppable column, the editable column title, card list, and new-card form.
- `src/components/KanbanCard.tsx` renders one sortable card with edit and delete controls.
- `src/components/KanbanCardPreview.tsx` renders the drag overlay preview.
- `src/components/NewCardForm.tsx` handles adding a card in a column.
- `src/components/AIChatSidebar.tsx` renders chat history, proposed operations,
  and the confirm/reject workflow.
- `src/lib/api.ts` contains the board and AI API helpers.
- `src/lib/kanban.ts` defines board types, default seed data, and drag/drop helpers.
- `src/**/*.test.ts` and `src/**/*.test.tsx` contain unit/component tests.
- `tests/kanban.spec.ts` covers the browser flow with Playwright.

## Current Behavior

- The board is gated behind backend-backed MVP sign in.
- The MVP credentials are `user` / `password`; authentication uses backend session
  endpoints and an HTTP-only cookie.
- After sign in, the frontend loads the user's board from `/api/board`.
- Column rename and card add, edit, delete, and drag/drop operations are persisted
  through the backend. The returned board replaces the displayed state after each
  successful mutation.
- Refreshing the page retains board changes because SQLite is the live data source.
- `initialData` in `src/lib/kanban.ts` is seed/default data, not the live board
  after sign in.
- Loading and API error states are intentionally small and local to the relevant UI.
- The AI sidebar sends the current conversation to `/api/ai/chat`.
- AI may propose only `create_card`, `update_card`, `move_card`, and
  `rename_column` operations.
- Proposed AI operations are never applied automatically. The user must confirm
  them before the frontend calls `/api/ai/apply`; rejecting a proposal leaves the
  board unchanged.

## Commands

- Install dependencies: `npm install`
- Run dev server: `npm run dev`
- Build frontend: `npm run build`
- Run unit tests: `npm run test:unit`
- Run e2e tests: `npm run test:e2e`
- Run all frontend tests: `npm run test:all`

Playwright starts the frontend dev server on `127.0.0.1:3100` to avoid attaching to unrelated apps that may already be using port 3000.

## Constraints

- Keep the UI consistent with the root project color scheme.
- Keep implementation simple and avoid extra features.
- Do not introduce a new UI framework unless explicitly approved.
- Keep API calls as small helpers in `src/lib/api.ts`; do not add broad state
  management for this MVP.
- Preserve backend persistence and refresh displayed state from backend mutation
  responses.
- Preserve explicit confirmation before applying any AI-proposed board change.
- Do not rely on a Next.js server runtime. `next.config.ts` uses
  `output: "export"`, and FastAPI serves the generated `frontend/out` files.
