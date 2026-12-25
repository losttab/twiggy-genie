"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError } from "../../lib/api";
import { api } from "../../lib/auth";
import type { ActionControl, CartChange, Conversation, ConversationMessage, GeniePrompt, GenieResponse } from "../../lib/contracts";
import { actionError, historyPageSize, mergeHistory, recentCursor, refreshPreview, type ActionInput } from "../../lib/workspace";

type View = { id: string | null; after: number };
type Job = {
  kind: "chat" | "action" | "cart";
  prompt?: GeniePrompt;
  execute: (signal: AbortSignal) => Promise<GenieResponse | void>;
};
type Failure = { message: string; retry?: Job; draft?: string };

export function useGenie(owner: string | undefined, threads: Conversation[] | undefined, refreshReads: () => void) {
  const [view, setView] = useState<View>({ id: null, after: 0 });
  const [messages, setMessages] = useState<ConversationMessage[]>();
  const [historyError, setHistoryError] = useState("");
  const [reload, setReload] = useState(0);
  const [busy, setBusy] = useState<Job["kind"]>();
  const [runningPrompt, setRunningPrompt] = useState<string>();
  const [failure, setFailure] = useState<Failure>();
  const [received, setReceived] = useState<GenieResponse>();
  const [invalidated, setInvalidated] = useState<string>();
  const operation = useRef<AbortController | null>(null);
  const restored = useRef(false);
  const storageKey = owner && "twiggy-thread:" + owner;

  function select(id: string | null, turns = 0) {
    if (operation.current) return;
    setMessages(undefined);
    setHistoryError("");
    setFailure(undefined);
    setReceived(undefined);
    setInvalidated(undefined);
    setView({ id, after: recentCursor(turns) });
    restored.current = true;
    remember(storageKey, id);
  }

  useEffect(() => {
    if (!storageKey || !threads || restored.current) return;
    restored.current = true;
    try {
      const id = sessionStorage.getItem(storageKey);
      const thread = threads.find(row => row.conversationId === id);
      if (thread) setView({ id: thread.conversationId, after: recentCursor(thread.turns) });
    } catch { /* Storage is optional. */ }
  }, [storageKey, threads]);

  useEffect(() => {
    if (!view.id) return;
    const controller = new AbortController();
    const id = view.id;
    async function load() {
      try {
        let all: ConversationMessage[] = [];
        let cursor = view.after;
        for (;;) {
          const page = await api.messages(id, cursor, controller.signal);
          all = mergeHistory(all, page);
          if (page.length < historyPageSize) break;
          cursor = page[page.length - 1].position;
        }
        if (!controller.signal.aborted) {
          setMessages(all);
          setReceived(undefined);
        }
      } catch (error) {
        if (!controller.signal.aborted) setHistoryError(actionError(error));
      }
    }
    void load();
    return () => controller.abort();
  }, [view, reload]);

  useEffect(() => () => {
    operation.current?.abort();
    operation.current = null;
  }, []);

  function refreshHistory() {
    setMessages(undefined);
    setHistoryError("");
    setReload(value => value + 1);
  }

  async function run(job: Job) {
    if (operation.current || !owner) return;
    const controller = new AbortController();
    restored.current = true;
    operation.current = controller;
    setBusy(job.kind);
    setRunningPrompt(job.prompt?.message);
    setFailure(undefined);
    try {
      const result = await job.execute(controller.signal);
      if (operation.current !== controller) return;
      if (result && result.conversationId) {
        const id = result.conversationId;
        restored.current = true;
        remember(storageKey, id);
        setReceived(result);
        setView(previous => previous.id === id ? previous : { id, after: 0 });
        refreshHistory();
      }
      if (job.kind === "cart") setInvalidated(last?.response?.pendingAction?.pendingId);
    } catch (error) {
      if (operation.current !== controller) return;
      const uncertain = controller.signal.aborted ||
        error instanceof ApiError && (error.status === 0 || error.status >= 500 || error.code === "INVALID_RESPONSE");
      const retry = job.kind !== "cart" && uncertain ? job : undefined;
      setFailure({
        message: controller.signal.aborted
          ? "Stopped waiting. Genie may still finish. Retry the same request to recover its result."
          : uncertain && job.kind === "cart"
            ? "The cart update could not be verified. Check the refreshed cart before editing again."
            : actionError(error),
        retry,
        draft: retry ? undefined : job.prompt?.message,
      });
      if (error instanceof ApiError && error.code === "CONVERSATION_CHANGED") refreshHistory();
      if (job.kind === "cart" || error instanceof ApiError && refreshPreview.has(error.code)) {
        setInvalidated(last?.response?.pendingAction?.pendingId);
      }
    } finally {
      if (operation.current === controller) {
        operation.current = null;
        setBusy(undefined);
        setRunningPrompt(undefined);
        refreshReads();
      }
    }
  }

  const last = messages?.at(-1);
  const revision = last && last.role === "assistant" ? last.position / 2 : undefined;
  const ready = Boolean(owner && !busy && !failure?.retry && (!view.id || messages));

  function send(message: string) {
    const trimmed = message.trim();
    if (!ready || !trimmed || trimmed.length > 2000) return false;
    const prompt = { message: trimmed, conversationId: view.id ?? undefined, requestId: crypto.randomUUID() };
    void run({ kind: "chat", prompt, execute: signal => api.genie(prompt, signal) });
    return true;
  }

  function action(input: ActionInput) {
    if (!ready || !view.id || revision === undefined) return;
    const id = view.id;
    const body: ActionControl = { ...input, expectedRevision: revision, requestId: crypto.randomUUID() };
    void run({ kind: "action", execute: signal => api.action(id, body, signal) });
  }

  function editCart(change: CartChange) {
    if (!ready) return;
    void run({ kind: "cart", execute: async signal => { await api.updateCart(change, signal); } });
  }

  return {
    view, messages, historyError, refreshHistory, select, ready, busy, runningPrompt, failure, received, invalidated,
    send, action, editCart,
    stop: () => { if (busy === "chat") operation.current?.abort(); },
    retry: () => { if (failure?.retry && !busy) void run(failure.retry); },
    dismissFailure: () => { setFailure(undefined); refreshReads(); if (view.id) refreshHistory(); },
    earlier: () => {
      if (view.after <= 0 || busy) return;
      setHistoryError("");
      setView(previous => ({ ...previous, after: Math.max(0, previous.after - historyPageSize) }));
    },
  };
}

function remember(key: string | undefined, id: string | null) {
  if (!key) return;
  try {
    if (id) sessionStorage.setItem(key, id);
    else sessionStorage.removeItem(key);
  } catch { /* Storage is optional. */ }
}
