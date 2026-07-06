import type { BoardData } from "@/lib/kanban";

const parseBoardResponse = async (response: Response): Promise<BoardData> => {
  if (response.ok) {
    return (await response.json()) as BoardData;
  }

  let message = "Board request failed.";
  try {
    const payload = (await response.json()) as { detail?: string };
    if (payload.detail) {
      message = payload.detail;
    }
  } catch {
    message = response.statusText || message;
  }

  throw new Error(message);
};

export const fetchBoard = async () => {
  const response = await fetch("/api/board");
  return parseBoardResponse(response);
};

export const renameColumn = async (columnId: string, title: string) => {
  const response = await fetch(`/api/board/columns/${columnId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  return parseBoardResponse(response);
};

export const addCard = async (
  columnId: string,
  title: string,
  details: string
) => {
  const response = await fetch("/api/board/cards", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ columnId, title, details }),
  });
  return parseBoardResponse(response);
};

export const updateCard = async (
  cardId: string,
  title: string,
  details: string
) => {
  const response = await fetch(`/api/board/cards/${cardId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title, details }),
  });
  return parseBoardResponse(response);
};

export const deleteCard = async (cardId: string) => {
  const response = await fetch(`/api/board/cards/${cardId}`, {
    method: "DELETE",
  });
  return parseBoardResponse(response);
};

export const moveCard = async (
  cardId: string,
  targetColumnId: string,
  targetIndex: number
) => {
  const response = await fetch(`/api/board/cards/${cardId}/move`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ targetColumnId, targetIndex }),
  });
  return parseBoardResponse(response);
};
