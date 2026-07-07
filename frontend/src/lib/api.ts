import type { BoardData } from "@/lib/kanban";

export type AIChatMessage = {
  role: "user" | "assistant";
  content: string;
};

export type UpdateCardOperation = {
  type: "update_card";
  cardId: string;
  title: string;
  details: string;
};

export type MoveCardOperation = {
  type: "move_card";
  cardId: string;
  targetColumnId: string;
  targetIndex: number;
};

export type RenameColumnOperation = {
  type: "rename_column";
  columnId: string;
  title: string;
};

export type CreateCardOperation = {
  type: "create_card";
  columnId: string;
  title: string;
  details: string;
};

export type AIOperation =
  | UpdateCardOperation
  | MoveCardOperation
  | RenameColumnOperation
  | CreateCardOperation;

export type AIChatResponse = {
  message: string;
  operations: AIOperation[];
};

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

const parseAIResponse = async (response: Response): Promise<AIChatResponse> => {
  if (response.ok) {
    return (await response.json()) as AIChatResponse;
  }

  let message = "AI request failed.";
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

export const chatWithAI = async (
  message: string,
  history: AIChatMessage[]
) => {
  const response = await fetch("/api/ai/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, history }),
  });
  return parseAIResponse(response);
};

export const applyAIOperations = async (operations: AIOperation[]) => {
  const response = await fetch("/api/ai/apply", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ operations }),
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
