import { expect, type Page, test } from "@playwright/test";
import { initialData, type BoardData } from "../src/lib/kanban";

const mockAuthApi = async (page: Page) => {
  let authenticated = false;

  await page.route("**/api/session", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify(
        authenticated
          ? { authenticated: true, username: "user" }
          : { authenticated: false }
      ),
    });
  });

  await page.route("**/api/login", async (route) => {
    const payload = route.request().postDataJSON() as {
      username?: string;
      password?: string;
    };
    const valid = payload.username === "user" && payload.password === "password";
    authenticated = valid;

    await route.fulfill({
      status: valid ? 200 : 401,
      contentType: "application/json",
      body: JSON.stringify(
        valid
          ? { authenticated: true, username: "user" }
          : { detail: "Invalid username or password" }
      ),
    });
  });

  await page.route("**/api/logout", async (route) => {
    authenticated = false;
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ authenticated: false }),
    });
  });
};

const mockBoardApi = async (
  page: Page,
  options: { moveDelayMs?: number } = {}
) => {
  let board: BoardData = structuredClone(initialData);
  let cardCounter = 1;

  await page.route("**/api/board", async (route) => {
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify(board),
    });
  });

  await page.route("**/api/board/columns/*", async (route) => {
    const columnId = route.request().url().split("/").at(-1);
    const payload = route.request().postDataJSON() as { title: string };
    board = {
      ...board,
      columns: board.columns.map((column) =>
        column.id === columnId ? { ...column, title: payload.title } : column
      ),
    };
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify(board),
    });
  });

  await page.route("**/api/board/cards", async (route) => {
    const payload = route.request().postDataJSON() as {
      columnId: string;
      title: string;
      details: string;
    };
    const id = `card-e2e-${cardCounter}`;
    cardCounter += 1;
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
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify(board),
    });
  });

  await page.route("**/api/board/cards/*/move", async (route) => {
    if (options.moveDelayMs) {
      await new Promise((resolve) => setTimeout(resolve, options.moveDelayMs));
    }

    const segments = route.request().url().split("/");
    const cardId = segments.at(-2) ?? "";
    const payload = route.request().postDataJSON() as {
      targetColumnId: string;
      targetIndex: number;
    };
    board = {
      ...board,
      columns: board.columns.map((column) => ({
        ...column,
        cardIds: column.cardIds.filter((id) => id !== cardId),
      })),
    };
    board = {
      ...board,
      columns: board.columns.map((column) => {
        if (column.id !== payload.targetColumnId) {
          return column;
        }
        const nextCardIds = [...column.cardIds];
        nextCardIds.splice(payload.targetIndex, 0, cardId);
        return { ...column, cardIds: nextCardIds };
      }),
    };
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify(board),
    });
  });

  await page.route("**/api/board/cards/*", async (route) => {
    if (route.request().url().endsWith("/move")) {
      await route.fallback();
      return;
    }

    const cardId = route.request().url().split("/").at(-1) ?? "";
    const method = route.request().method();

    if (method === "PATCH") {
      const payload = route.request().postDataJSON() as {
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
    }

    if (method === "DELETE") {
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
    }

    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify(board),
    });
  });

  await page.route("**/api/ai/chat", async (route) => {
    const payload = route.request().postDataJSON() as { message: string };
    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({
        message: `I can update the board for: ${payload.message}`,
        operations: [
          {
            type: "rename_column",
            columnId: "col-backlog",
            title: "AI Backlog",
          },
        ],
      }),
    });
  });

  await page.route("**/api/ai/apply", async (route) => {
    const payload = route.request().postDataJSON() as {
      operations: Array<{
        type: "create_card" | "rename_column" | "update_card" | "move_card";
        columnId?: string;
        cardId?: string;
        targetColumnId?: string;
        targetIndex?: number;
        title?: string;
        details?: string;
      }>;
    };

    for (const operation of payload.operations) {
      if (operation.type === "rename_column") {
        board = {
          ...board,
          columns: board.columns.map((column) =>
            column.id === operation.columnId
              ? { ...column, title: operation.title ?? column.title }
              : column
          ),
        };
      }

      if (operation.type === "update_card" && operation.cardId) {
        board = {
          ...board,
          cards: {
            ...board.cards,
            [operation.cardId]: {
              ...board.cards[operation.cardId],
              title: operation.title ?? board.cards[operation.cardId].title,
              details:
                operation.details ?? board.cards[operation.cardId].details,
            },
          },
        };
      }

      if (operation.type === "create_card" && operation.columnId) {
        const id = `card-ai-${cardCounter}`;
        cardCounter += 1;
        board = {
          ...board,
          cards: {
            ...board.cards,
            [id]: {
              id,
              title: operation.title ?? "AI card",
              details: operation.details ?? "No details yet.",
            },
          },
          columns: board.columns.map((column) =>
            column.id === operation.columnId
              ? { ...column, cardIds: [...column.cardIds, id] }
              : column
          ),
        };
      }

      if (
        operation.type === "move_card" &&
        operation.cardId &&
        operation.targetColumnId &&
        typeof operation.targetIndex === "number"
      ) {
        board = {
          ...board,
          columns: board.columns.map((column) => ({
            ...column,
            cardIds: column.cardIds.filter((id) => id !== operation.cardId),
          })),
        };
        board = {
          ...board,
          columns: board.columns.map((column) => {
            if (column.id !== operation.targetColumnId) {
              return column;
            }
            const nextCardIds = [...column.cardIds];
            nextCardIds.splice(operation.targetIndex ?? nextCardIds.length, 0, operation.cardId);
            return { ...column, cardIds: nextCardIds };
          }),
        };
      }
    }

    await route.fulfill({
      contentType: "application/json",
      body: JSON.stringify(board),
    });
  });
};

const signIn = async (page: Page) => {
  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("password");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("heading", { name: "Kanban Studio" })).toBeVisible();
};

test("requires sign in before showing the kanban board", async ({ page }) => {
  await mockAuthApi(page);
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Kanban Studio" })
  ).not.toBeVisible();
});

test("logs in and logs out", async ({ page }) => {
  await mockAuthApi(page);
  await mockBoardApi(page);
  await page.goto("/");

  await signIn(page);
  await page.getByRole("button", { name: "Log out" }).click();

  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("rejects invalid credentials", async ({ page }) => {
  await mockAuthApi(page);
  await page.goto("/");

  await page.getByLabel("Username").fill("user");
  await page.getByLabel("Password").fill("wrong");
  await page.getByRole("button", { name: "Sign in" }).click();

  await expect(page.getByText("Invalid username or password.")).toBeVisible();
});

test("loads the kanban board after sign in", async ({ page }) => {
  await mockAuthApi(page);
  await mockBoardApi(page);
  await page.goto("/");
  await signIn(page);

  await expect(page.locator('[data-testid^="column-"]')).toHaveCount(5);
});

test("adds a card to a column", async ({ page }) => {
  await mockAuthApi(page);
  await mockBoardApi(page);
  await page.goto("/");
  await signIn(page);

  const firstColumn = page.locator('[data-testid^="column-"]').first();
  await firstColumn.getByRole("button", { name: /add a card/i }).click();
  await firstColumn.getByPlaceholder("Card title").fill("Playwright card");
  await firstColumn.getByPlaceholder("Details").fill("Added via e2e.");
  await firstColumn.getByRole("button", { name: /add card/i }).click();
  await expect(firstColumn.getByText("Playwright card")).toBeVisible();
});

test("moves a card between columns", async ({ page }) => {
  await mockAuthApi(page);
  await mockBoardApi(page);
  await page.goto("/");
  await signIn(page);

  const card = page.getByTestId("card-card-1");
  const targetColumn = page.getByTestId("column-col-review");
  const cardBox = await card.boundingBox();
  const columnBox = await targetColumn.boundingBox();
  if (!cardBox || !columnBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }

  await page.mouse.move(
    cardBox.x + cardBox.width / 2,
    cardBox.y + cardBox.height / 2
  );
  await page.mouse.down();
  await page.mouse.move(
    columnBox.x + columnBox.width / 2,
    columnBox.y + 120,
    { steps: 12 }
  );
  await page.mouse.up();
  await expect(targetColumn.getByTestId("card-card-1")).toBeVisible();
});

test("shows saving toast without shifting the board header", async ({ page }) => {
  await mockAuthApi(page);
  await mockBoardApi(page, { moveDelayMs: 500 });
  await page.goto("/");
  await signIn(page);

  const header = page.getByTestId("board-header");
  const beforeBox = await header.boundingBox();
  if (!beforeBox) {
    throw new Error("Unable to resolve header coordinates.");
  }

  const card = page.getByTestId("card-card-1");
  const targetColumn = page.getByTestId("column-col-review");
  const cardBox = await card.boundingBox();
  const columnBox = await targetColumn.boundingBox();
  if (!cardBox || !columnBox) {
    throw new Error("Unable to resolve drag coordinates.");
  }

  await page.mouse.move(
    cardBox.x + cardBox.width / 2,
    cardBox.y + cardBox.height / 2
  );
  await page.mouse.down();
  await page.mouse.move(
    columnBox.x + columnBox.width / 2,
    columnBox.y + 120,
    { steps: 12 }
  );
  await page.mouse.up();

  await expect(page.getByTestId("board-toast")).toHaveText("Saving board");
  const duringBox = await header.boundingBox();
  if (!duringBox) {
    throw new Error("Unable to resolve header coordinates while saving.");
  }

  expect(Math.abs(duringBox.y - beforeBox.y)).toBeLessThan(1);
  expect(Math.abs(duringBox.height - beforeBox.height)).toBeLessThan(1);
  await expect(targetColumn.getByTestId("card-card-1")).toBeVisible();
});

test("moves a card back into an empty review column", async ({ page }) => {
  await mockAuthApi(page);
  await mockBoardApi(page);
  await page.goto("/");
  await signIn(page);

  const backlogColumn = page.getByTestId("column-col-backlog");
  const reviewColumn = page.getByTestId("column-col-review");
  const reviewCard = page.getByTestId("card-card-6");
  const reviewCardBox = await reviewCard.boundingBox();
  const backlogBox = await backlogColumn.boundingBox();
  if (!reviewCardBox || !backlogBox) {
    throw new Error("Unable to resolve initial drag coordinates.");
  }

  await page.mouse.move(
    reviewCardBox.x + reviewCardBox.width / 2,
    reviewCardBox.y + reviewCardBox.height / 2
  );
  await page.mouse.down();
  await page.mouse.move(
    backlogBox.x + backlogBox.width / 2,
    backlogBox.y + backlogBox.height - 80,
    { steps: 12 }
  );
  await page.mouse.up();

  await expect(reviewColumn.getByText("Drop a card here")).toBeVisible();

  const backlogCard = page.getByTestId("card-card-1");
  const backlogCardBox = await backlogCard.boundingBox();
  const emptyReviewBox = await reviewColumn.boundingBox();
  if (!backlogCardBox || !emptyReviewBox) {
    throw new Error("Unable to resolve empty review drag coordinates.");
  }

  await page.mouse.move(
    backlogCardBox.x + backlogCardBox.width / 2,
    backlogCardBox.y + backlogCardBox.height / 2
  );
  await page.mouse.down();
  await page.mouse.move(
    emptyReviewBox.x + emptyReviewBox.width / 2,
    emptyReviewBox.y + emptyReviewBox.height / 2,
    { steps: 16 }
  );
  await page.mouse.up();

  await expect(reviewColumn.getByTestId("card-card-1")).toBeVisible();
});

test("edits a card and keeps it after refresh", async ({ page }) => {
  await mockAuthApi(page);
  await mockBoardApi(page);
  await page.goto("/");
  await signIn(page);

  const card = page.getByTestId("card-card-1");
  await card.getByRole("button", { name: /edit/i }).click();
  await card.getByLabel(/title for/i).fill("Persistent update");
  await card.getByLabel(/details for/i).fill("Saved through the backend API.");
  await card.getByRole("button", { name: "Save" }).click();

  await expect(page.getByText("Persistent update")).toBeVisible();
  await page.reload();
  await expect(page.getByText("Persistent update")).toBeVisible();
  await expect(page.getByText("Saved through the backend API.")).toBeVisible();
});

test("confirms proposed AI changes and refreshes the board", async ({ page }) => {
  await mockAuthApi(page);
  await mockBoardApi(page);
  await page.goto("/");
  await signIn(page);

  const sidebar = page.getByTestId("ai-sidebar");
  await sidebar.getByLabel("AI message").fill("Rename Backlog");
  await sidebar.getByRole("button", { name: "Send" }).click();

  await expect(page.getByText("I can update the board for: Rename Backlog")).toBeVisible();
  const proposal = page.getByTestId("ai-proposal");
  await expect(proposal.getByText("Rename col-backlog to \"AI Backlog\"")).toBeVisible();
  await proposal.getByRole("button", { name: "Confirm" }).click();

  await expect(page.getByText("Changes applied.")).toBeVisible();
  await expect(
    page.getByTestId("column-col-backlog").getByLabel("Column title")
  ).toHaveValue("AI Backlog");
});
