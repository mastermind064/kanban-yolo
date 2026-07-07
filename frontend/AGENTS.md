# Frontend Context

This directory contains the existing frontend-only Kanban demo for the Project Management MVP.

## Current Stack

- Next.js app using the App Router.
- React client components.
- TypeScript.
- Tailwind CSS v4 through `globals.css`.
- `@dnd-kit` for drag and drop.
- Vitest and Testing Library for unit/component tests.
- Playwright for end-to-end tests.

## Current Structure

- `src/app/page.tsx` renders the Kanban board directly.
- `src/app/layout.tsx` defines the app shell and fonts.
- `src/app/globals.css` defines Tailwind import, CSS variables, and global styles.
- `src/components/KanbanBoard.tsx` owns the current in-memory board state and drag/drop handlers.
- `src/components/KanbanColumn.tsx` renders one droppable column, the editable column title, card list, and new-card form.
- `src/components/KanbanCard.tsx` renders one sortable card and delete button.
- `src/components/KanbanCardPreview.tsx` renders the drag overlay preview.
- `src/components/NewCardForm.tsx` handles adding a card in a column.
- `src/lib/kanban.ts` defines board types, demo seed data, ID creation, and `moveCard`.
- `src/lib/kanban.test.ts` tests board movement logic.
- `src/components/KanbanBoard.test.tsx` tests board rendering, rename, add, and delete behavior.
- `tests/kanban.spec.ts` tests the browser flow with Playwright.

## Current Behavior

- The board is gated behind backend-backed MVP sign in.
- The board itself is still purely frontend state and resets on page refresh.
- The default board data comes from `initialData` in `src/lib/kanban.ts`.
- Columns can be renamed inline.
- Cards can be added and removed.
- Cards can be moved between columns with drag and drop.
- Cards are not editable yet, even though card editing is part of the product requirement.
- There is no database-backed board persistence or AI chat integration yet.

## Frontend Migration Notes

- Preserve the existing Kanban behavior while moving persistence to the backend.
- Keep `BoardData`, `Column`, and `Card` shapes close to the current `src/lib/kanban.ts` model unless the approved database plan requires a small change.
- Treat `initialData` as seed/default data once backend persistence exists.
- Prefer small API helper functions over broad state-management libraries for the MVP.
- Backend-backed sign in should gate access to the Kanban board.
- Card editing should be added when persistence is connected.
- AI changes should be displayed as proposed operations and only applied after user confirmation.
- Supported AI operations for the first AI version are `create_card`, `update_card`, `move_card`, and `rename_column`.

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
- Do not rely on Next.js server runtime after the frontend is configured for static serving by FastAPI.
