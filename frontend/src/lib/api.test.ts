import { afterEach, vi } from "vitest";
import { applyAIOperations, chatWithAI, fetchBoard, renameColumn } from "@/lib/api";
import { initialData } from "@/lib/kanban";

const jsonResponse = (body: unknown, status = 200) =>
  Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    statusText: status >= 200 && status < 300 ? "OK" : "Bad Request",
    json: async () => body,
  } as Response);

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("board API client", () => {
  it("loads the board", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(initialData));
    vi.stubGlobal("fetch", fetchMock);

    await expect(fetchBoard()).resolves.toEqual(initialData);
    expect(fetchMock).toHaveBeenCalledWith("/api/board");
  });

  it("surfaces backend errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "Title is required" }, 400))
    );

    await expect(renameColumn("col-backlog", "")).rejects.toThrow(
      "Title is required"
    );
  });

  it("sends AI chat requests", async () => {
    const response = {
      message: "I can rename it.",
      operations: [
        { type: "rename_column", columnId: "col-backlog", title: "Ready" },
      ],
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(response));
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      chatWithAI("Rename backlog", [{ role: "user", content: "Earlier" }])
    ).resolves.toEqual(response);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/ai/chat",
      expect.objectContaining({ method: "POST" })
    );
  });

  it("applies confirmed AI operations", async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(initialData));
    vi.stubGlobal("fetch", fetchMock);

    await expect(
      applyAIOperations([
        { type: "rename_column", columnId: "col-backlog", title: "Ready" },
      ])
    ).resolves.toEqual(initialData);
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/ai/apply",
      expect.objectContaining({ method: "POST" })
    );
  });
});
