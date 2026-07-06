import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, vi } from "vitest";
import { KanbanBoard } from "@/components/KanbanBoard";
import { initialData, type BoardData } from "@/lib/kanban";

const getFirstColumn = () => screen.getAllByTestId(/column-/i)[0];

const jsonResponse = (body: unknown, status = 200) =>
  Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response);

const createBoard = (): BoardData => structuredClone(initialData);

const mockBoardApi = (initialBoard = createBoard()) => {
  let board = initialBoard;
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = input.toString();
    const method = init?.method ?? "GET";

    if (url === "/api/board" && method === "GET") {
      return jsonResponse(board);
    }

    if (url.startsWith("/api/board/columns/") && method === "PATCH") {
      const columnId = url.split("/").at(-1);
      const payload = JSON.parse(init?.body as string) as { title: string };
      board = {
        ...board,
        columns: board.columns.map((column) =>
          column.id === columnId ? { ...column, title: payload.title } : column
        ),
      };
      return jsonResponse(board);
    }

    if (url === "/api/board/cards" && method === "POST") {
      const payload = JSON.parse(init?.body as string) as {
        columnId: string;
        title: string;
        details: string;
      };
      const id = "card-test";
      board = {
        ...board,
        cards: {
          ...board.cards,
          [id]: {
            id,
            title: payload.title,
            details: payload.details || "No details yet.",
          },
        },
        columns: board.columns.map((column) =>
          column.id === payload.columnId
            ? { ...column, cardIds: [...column.cardIds, id] }
            : column
        ),
      };
      return jsonResponse(board);
    }

    if (url.startsWith("/api/board/cards/") && method === "DELETE") {
      const cardId = url.split("/").at(-1) ?? "";
      board = {
        ...board,
        cards: Object.fromEntries(
          Object.entries(board.cards).filter(([id]) => id !== cardId)
        ),
        columns: board.columns.map((column) => ({
          ...column,
          cardIds: column.cardIds.filter((id) => id !== cardId),
        })),
      };
      return jsonResponse(board);
    }

    if (url.startsWith("/api/board/cards/") && method === "PATCH") {
      const cardId = url.split("/").at(-1) ?? "";
      const payload = JSON.parse(init?.body as string) as {
        title: string;
        details: string;
      };
      board = {
        ...board,
        cards: {
          ...board.cards,
          [cardId]: { ...board.cards[cardId], ...payload },
        },
      };
      return jsonResponse(board);
    }

    return jsonResponse({ detail: "Not found" }, 404);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("KanbanBoard", () => {
  it("renders five columns from the backend", async () => {
    mockBoardApi();
    render(<KanbanBoard />);
    expect(await screen.findAllByTestId(/column-/i)).toHaveLength(5);
  });

  it("renames a column", async () => {
    const fetchMock = mockBoardApi();
    render(<KanbanBoard />);
    const column = (await screen.findAllByTestId(/column-/i))[0];
    const input = within(column).getByLabelText("Column title");
    await userEvent.clear(input);
    await userEvent.type(input, "New Name");
    await userEvent.tab();

    expect(input).toHaveValue("New Name");
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/board/columns/col-backlog",
      expect.objectContaining({ method: "PATCH" })
    );
  });

  it("adds and removes a card", async () => {
    mockBoardApi();
    render(<KanbanBoard />);
    await screen.findAllByTestId(/column-/i);
    const column = getFirstColumn();
    const addButton = within(column).getByRole("button", {
      name: /add a card/i,
    });
    await userEvent.click(addButton);

    const titleInput = within(column).getByPlaceholderText(/card title/i);
    await userEvent.type(titleInput, "New card");
    const detailsInput = within(column).getByPlaceholderText(/details/i);
    await userEvent.type(detailsInput, "Notes");

    await userEvent.click(within(column).getByRole("button", { name: /add card/i }));

    expect(within(column).getByText("New card")).toBeInTheDocument();

    const deleteButton = within(column).getByRole("button", {
      name: /delete new card/i,
    });
    await userEvent.click(deleteButton);

    expect(within(column).queryByText("New card")).not.toBeInTheDocument();
  });

  it("edits a card", async () => {
    mockBoardApi();
    render(<KanbanBoard />);

    const card = await screen.findByTestId("card-card-1");
    await userEvent.click(within(card).getByRole("button", { name: /edit/i }));
    await userEvent.clear(within(card).getByLabelText(/title for/i));
    await userEvent.type(within(card).getByLabelText(/title for/i), "Updated card");
    await userEvent.click(within(card).getByRole("button", { name: "Save" }));

    expect(await screen.findByText("Updated card")).toBeInTheDocument();
  });
});
