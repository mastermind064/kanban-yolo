import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, vi } from "vitest";
import { AIChatSidebar } from "@/components/AIChatSidebar";
import { initialData } from "@/lib/kanban";

const jsonResponse = (body: unknown, status = 200) =>
  Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  } as Response);

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("AIChatSidebar", () => {
  it("shows proposed operations and applies confirmed changes", async () => {
    const nextBoard = {
      ...initialData,
      columns: initialData.columns.map((column) =>
        column.id === "col-backlog" ? { ...column, title: "Ready" } : column
      ),
    };
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        jsonResponse({
          message: "I can rename Backlog to Ready.",
          operations: [
            { type: "rename_column", columnId: "col-backlog", title: "Ready" },
            {
              type: "create_card",
              columnId: "col-backlog",
              title: "AI follow-up",
              details: "Created from chat.",
            },
          ],
        })
      )
      .mockResolvedValueOnce(jsonResponse(nextBoard));
    const onBoardUpdate = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    render(<AIChatSidebar onBoardUpdate={onBoardUpdate} />);

    await userEvent.type(screen.getByLabelText("AI message"), "Rename Backlog");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(
      await screen.findByText("I can rename Backlog to Ready.")
    ).toBeInTheDocument();
    const proposal = await screen.findByTestId("ai-proposal");
    expect(within(proposal).getByText(/Rename col-backlog/)).toBeInTheDocument();
    expect(
      within(proposal).getByText('Create "AI follow-up" in col-backlog')
    ).toBeInTheDocument();

    await userEvent.click(within(proposal).getByRole("button", { name: "Confirm" }));

    expect(onBoardUpdate).toHaveBeenCalledWith(nextBoard);
    expect(await screen.findByText("Changes applied.")).toBeInTheDocument();
  });

  it("rejects proposed operations without updating the board", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        message: "I can rename Backlog.",
        operations: [
          { type: "rename_column", columnId: "col-backlog", title: "Ready" },
        ],
      })
    );
    const onBoardUpdate = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    render(<AIChatSidebar onBoardUpdate={onBoardUpdate} />);

    await userEvent.type(screen.getByLabelText("AI message"), "Rename Backlog");
    await userEvent.click(screen.getByRole("button", { name: "Send" }));
    await userEvent.click(
      within(await screen.findByTestId("ai-proposal")).getByRole("button", {
        name: "Reject",
      })
    );

    expect(onBoardUpdate).not.toHaveBeenCalled();
    expect(await screen.findByText("No changes applied.")).toBeInTheDocument();
  });
});
