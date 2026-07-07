"use client";

import { useState, type FormEvent } from "react";
import {
  applyAIOperations,
  chatWithAI,
  type AIChatMessage,
  type AIChatResponse,
  type AIOperation,
} from "@/lib/api";
import type { BoardData } from "@/lib/kanban";

type AIChatSidebarProps = {
  onBoardUpdate: (board: BoardData) => void;
};

const operationText = (operation: AIOperation) => {
  if (operation.type === "rename_column") {
    return `Rename ${operation.columnId} to "${operation.title}"`;
  }
  if (operation.type === "update_card") {
    return `Update ${operation.cardId} to "${operation.title}"`;
  }
  if (operation.type === "create_card") {
    return `Create "${operation.title}" in ${operation.columnId}`;
  }
  return `Move ${operation.cardId} to ${operation.targetColumnId}`;
};

export const AIChatSidebar = ({ onBoardUpdate }: AIChatSidebarProps) => {
  const [messages, setMessages] = useState<AIChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [pendingResponse, setPendingResponse] = useState<AIChatResponse | null>(
    null
  );
  const [error, setError] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [isApplying, setIsApplying] = useState(false);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const message = draft.trim();
    if (!message || pendingResponse) {
      return;
    }

    const history = messages;
    const userMessage: AIChatMessage = { role: "user", content: message };
    setMessages((currentMessages) => [...currentMessages, userMessage]);
    setDraft("");
    setError("");
    setIsSending(true);

    try {
      const response = await chatWithAI(message, history);
      setMessages((currentMessages) => [
        ...currentMessages,
        { role: "assistant", content: response.message },
      ]);
      setPendingResponse(response.operations.length > 0 ? response : null);
    } catch (caughtError) {
      setError(
        caughtError instanceof Error ? caughtError.message : "Unable to reach AI."
      );
    } finally {
      setIsSending(false);
    }
  };

  const handleConfirm = async () => {
    if (!pendingResponse) {
      return;
    }

    setError("");
    setIsApplying(true);
    try {
      const board = await applyAIOperations(pendingResponse.operations);
      onBoardUpdate(board);
      setMessages((currentMessages) => [
        ...currentMessages,
        { role: "assistant", content: "Changes applied." },
      ]);
      setPendingResponse(null);
    } catch (caughtError) {
      setError(
        caughtError instanceof Error ? caughtError.message : "Unable to apply changes."
      );
    } finally {
      setIsApplying(false);
    }
  };

  const handleReject = () => {
    setMessages((currentMessages) => [
      ...currentMessages,
      { role: "assistant", content: "No changes applied." },
    ]);
    setPendingResponse(null);
    setError("");
  };

  return (
    <aside
      className="flex min-h-[560px] flex-col border border-[var(--stroke)] bg-white/90 p-5 shadow-[var(--shadow)] backdrop-blur"
      data-testid="ai-sidebar"
    >
      <div>
        <p className="text-xs font-semibold uppercase tracking-[0.25em] text-[var(--gray-text)]">
          AI Assistant
        </p>
        <h2 className="mt-2 font-display text-xl font-semibold text-[var(--navy-dark)]">
          Board chat
        </h2>
      </div>

      <div
        className="mt-5 flex flex-1 flex-col gap-3 overflow-y-auto pr-1"
        aria-live="polite"
      >
        {messages.length === 0 ? (
          <p className="rounded border border-dashed border-[var(--stroke)] px-3 py-4 text-sm leading-6 text-[var(--gray-text)]">
            Ask for a board update or a quick summary.
          </p>
        ) : null}
        {messages.map((message, index) => (
          <div
            key={`${message.role}-${index}`}
            className={
              message.role === "user"
                ? "ml-8 bg-[var(--primary-blue)] px-3 py-2 text-sm leading-6 text-white"
                : "mr-8 border border-[var(--stroke)] bg-[var(--surface)] px-3 py-2 text-sm leading-6 text-[var(--navy-dark)]"
            }
          >
            {message.content}
          </div>
        ))}
      </div>

      {pendingResponse ? (
        <section
          className="mt-4 border border-[var(--accent-yellow)] bg-[#fff9e8] p-4"
          data-testid="ai-proposal"
        >
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[var(--navy-dark)]">
            Proposed changes
          </p>
          <ul className="mt-3 space-y-2">
            {pendingResponse.operations.map((operation, index) => (
              <li
                key={`${operation.type}-${index}`}
                className="text-sm leading-6 text-[var(--navy-dark)]"
              >
                {operationText(operation)}
              </li>
            ))}
          </ul>
          <div className="mt-4 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleConfirm}
              disabled={isApplying}
              className="bg-[var(--secondary-purple)] px-3 py-2 text-xs font-semibold uppercase tracking-wide text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-70"
            >
              {isApplying ? "Applying" : "Confirm"}
            </button>
            <button
              type="button"
              onClick={handleReject}
              disabled={isApplying}
              className="border border-[var(--stroke)] px-3 py-2 text-xs font-semibold uppercase tracking-wide text-[var(--navy-dark)] transition hover:border-[var(--primary-blue)] disabled:cursor-not-allowed disabled:opacity-70"
            >
              Reject
            </button>
          </div>
        </section>
      ) : null}

      {error ? (
        <p role="alert" className="mt-4 text-sm font-semibold text-red-600">
          {error}
        </p>
      ) : null}

      <form onSubmit={handleSubmit} className="mt-4 space-y-3">
        <textarea
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          className="min-h-28 w-full resize-none border border-[var(--stroke)] bg-white px-3 py-2 text-sm leading-6 text-[var(--navy-dark)] outline-none transition focus:border-[var(--primary-blue)]"
          aria-label="AI message"
          placeholder="Ask AI to summarize or update cards"
          disabled={isSending || Boolean(pendingResponse)}
        />
        <button
          type="submit"
          disabled={isSending || Boolean(pendingResponse)}
          className="w-full bg-[var(--secondary-purple)] px-4 py-3 text-xs font-semibold uppercase tracking-wide text-white transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-70"
        >
          {isSending ? "Thinking" : "Send"}
        </button>
      </form>
    </aside>
  );
};
