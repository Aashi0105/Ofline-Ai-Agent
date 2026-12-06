"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Citation,
  DocumentItem,
  HealthResponse,
  deleteDocument,
  fetchDocuments,
  fetchHealth,
  sendChat,
  uploadDocument,
} from "@/lib/api";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  tools_used?: string[];
  latency_ms?: number;
}

export default function HomePage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [docsLoading, setDocsLoading] = useState<boolean>(true);
  const [docsError, setDocsError] = useState<string | null>(null);
  const [uploading, setUploading] = useState<boolean>(false);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [selectedMsgId, setSelectedMsgId] = useState<string | null>(null);
  const [question, setQuestion] = useState<string>("");
  const [chatLoading, setChatLoading] = useState<boolean>(false);
  const [chatError, setChatError] = useState<string | null>(null);

  const refreshSidebar = useCallback(async () => {
    setDocsLoading(true);
    setDocsError(null);
    setHealthError(null);
    try {
      const [docsData, healthData] = await Promise.all([
        fetchDocuments(),
        fetchHealth(),
      ]);
      setDocuments(docsData);
      setHealth(healthData);
    } catch (err) {
      const msg =
        err instanceof Error ? err.message : "Failed to connect to local API.";
      setDocsError(msg);
      setHealthError(msg);
    } finally {
      setDocsLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshSidebar();
  }, [refreshSidebar]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setDocsError(null);
    try {
      await uploadDocument(file);
      await refreshSidebar();
    } catch (err) {
      setDocsError(
        err instanceof Error ? err.message : "PDF upload failed."
      );
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleDelete = async (docId: string) => {
    setDeletingId(docId);
    setDocsError(null);
    try {
      await deleteDocument(docId);
      await refreshSidebar();
    } catch (err) {
      setDocsError(
        err instanceof Error ? err.message : "Failed to delete document."
      );
    } finally {
      setDeletingId(null);
    }
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || chatLoading) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: trimmed,
    };
    setMessages((prev) => [...prev, userMsg]);
    setQuestion("");
    setChatError(null);
    setChatLoading(true);

    try {
      const res = await sendChat(trimmed);
      const assistantMsg: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: res.answer,
        citations: res.citations,
        tools_used: res.tools_used,
        latency_ms: res.latency_ms,
      };
      setMessages((prev) => [...prev, assistantMsg]);
      setSelectedMsgId(assistantMsg.id);
    } catch (err) {
      setChatError(
        err instanceof Error
          ? err.message
          : "Chat request failed. Check local FastAPI and Ollama servers."
      );
    } finally {
      setChatLoading(false);
    }
  };

  const assistantMessages = messages.filter((m) => m.role === "assistant");
  const inspectedMessage =
    assistantMessages.find((m) => m.id === selectedMsgId) ??
    assistantMessages[assistantMessages.length - 1] ??
    null;

  return (
    <div className="flex min-h-screen flex-col">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/90 px-6 py-3">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <h1 className="text-lg font-semibold tracking-tight text-white">
              Offline AI Agent
            </h1>
            <span
              data-testid="offline-badge"
              className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/40 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300"
            >
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              Offline mode: no cloud calls
            </span>
          </div>

          <div className="flex items-center gap-3 text-xs text-slate-300">
            {health ? (
              <span
                className={`rounded-md border px-2.5 py-1 ${
                  health.ollama_reachable
                    ? "border-sky-500/30 bg-sky-500/10 text-sky-300"
                    : "border-amber-500/40 bg-amber-500/10 text-amber-300"
                }`}
              >
                Ollama:{" "}
                {health.ollama_reachable
                  ? health.required_models_ready
                    ? "Ready (llama3.2:3b + nomic-embed-text)"
                    : "Running (missing model)"
                  : "Unreachable"}{" "}
                • {health.documents_chunks} chunks
              </span>
            ) : healthError ? (
              <span className="rounded-md border border-rose-500/40 bg-rose-500/10 px-2.5 py-1 text-rose-300">
                API Offline
              </span>
            ) : (
              <span className="text-slate-400">Checking local status...</span>
            )}
          </div>
        </div>
      </header>

      {/* Main 3-Panel Grid */}
      <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-4 p-4 lg:grid-cols-12">
        {/* Left Panel: Document Upload & List */}
        <section className="flex flex-col rounded-xl border border-slate-800 bg-slate-900/60 p-4 lg:col-span-3">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Documents
            </h2>
            <button
              type="button"
              onClick={refreshSidebar}
              disabled={docsLoading}
              className="rounded border border-slate-700 px-2 py-1 text-xs text-slate-300 hover:bg-slate-800 disabled:opacity-50"
            >
              Refresh
            </button>
          </div>

          <label className="mb-4 flex cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed border-slate-700 bg-slate-950/60 p-4 text-center transition hover:border-sky-500/60">
            <span className="text-xs font-medium text-slate-200">
              {uploading ? "Ingesting PDF locally..." : "Upload PDF to ChromaDB"}
            </span>
            <span className="mt-1 text-[11px] text-slate-400">
              100% local nomic-embed-text
            </span>
            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={handleUpload}
              disabled={uploading}
              className="hidden"
            />
          </label>

          {docsError && (
            <div
              role="alert"
              className="mb-3 rounded-lg border border-rose-500/40 bg-rose-500/10 p-2.5 text-xs text-rose-300"
            >
              {docsError}
            </div>
          )}

          <div className="flex-1 space-y-2 overflow-y-auto">
            {docsLoading ? (
              <p className="text-xs text-slate-400">Loading documents...</p>
            ) : documents.length === 0 ? (
              <p className="text-xs text-slate-400">
                No PDFs ingested yet. Upload a PDF to query it offline.
              </p>
            ) : (
              documents.map((doc) => (
                <div
                  key={doc.id}
                  className="flex items-start justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950/70 p-2.5"
                >
                  <div className="min-w-0">
                    <p
                      className="truncate text-xs font-medium text-slate-100"
                      title={doc.filename}
                    >
                      {doc.filename}
                    </p>
                    <p className="mt-0.5 text-[11px] text-slate-400">
                      {doc.pages} pages • {doc.chunks} chunks
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDelete(doc.id)}
                    disabled={deletingId === doc.id}
                    className="shrink-0 rounded border border-rose-500/30 px-2 py-1 text-[11px] text-rose-300 hover:bg-rose-500/10 disabled:opacity-50"
                  >
                    {deletingId === doc.id ? "..." : "Delete"}
                  </button>
                </div>
              ))
            )}
          </div>
        </section>

        {/* Centre Panel: Chat */}
        <section className="flex h-[78vh] flex-col rounded-xl border border-slate-800 bg-slate-900/60 p-4 lg:col-span-5">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-300">
            Chat
          </h2>

          <div className="flex-1 space-y-3 overflow-y-auto pr-1">
            {messages.length === 0 ? (
              <div className="flex h-full items-center justify-center text-center text-xs text-slate-400">
                Ask a question about your uploaded PDFs, run a calculation, or
                inspect a CSV dataset.
              </div>
            ) : (
              messages.map((msg) => {
                const isSelected = inspectedMessage?.id === msg.id;
                return (
                  <div
                    key={msg.id}
                    onClick={() => {
                      if (msg.role === "assistant") setSelectedMsgId(msg.id);
                    }}
                    className={`rounded-lg p-3 text-sm ${
                      msg.role === "user"
                        ? "ml-8 bg-sky-600/20 text-slate-100 border border-sky-500/30"
                        : `mr-4 cursor-pointer border bg-slate-950/80 text-slate-100 ${
                            isSelected
                              ? "border-emerald-500/50"
                              : "border-slate-800 hover:border-slate-700"
                          }`
                    }`}
                  >
                    <div className="mb-1 flex items-center justify-between text-[11px] uppercase tracking-wide text-slate-400">
                      <span>{msg.role === "user" ? "You" : "Agent"}</span>
                      {msg.latency_ms !== undefined && (
                        <span>{msg.latency_ms.toFixed(0)} ms</span>
                      )}
                    </div>
                    <p className="whitespace-pre-wrap leading-relaxed">
                      {msg.content}
                    </p>
                  </div>
                );
              })
            )}

            {chatLoading && (
              <div className="mr-4 rounded-lg border border-slate-800 bg-slate-950/80 p-3 text-xs text-slate-300">
                Thinking locally with llama3.2:3b...
              </div>
            )}
          </div>

          {chatError && (
            <div
              role="alert"
              className="mt-3 rounded-lg border border-rose-500/40 bg-rose-500/10 p-2.5 text-xs text-rose-300"
            >
              {chatError}
            </div>
          )}

          <form onSubmit={handleSend} className="mt-3 flex gap-2">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask your offline agent..."
              disabled={chatLoading}
              className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder-slate-500 focus:border-sky-500 focus:outline-none disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={chatLoading || !question.trim()}
              className="rounded-lg bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {chatLoading ? "Sending..." : "Send"}
            </button>
          </form>
        </section>

        {/* Right Panel: Citations & Tools Used */}
        <section className="flex flex-col rounded-xl border border-slate-800 bg-slate-900/60 p-4 lg:col-span-4">
          <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-300">
            Citations &amp; Tools Used
          </h2>

          {!inspectedMessage ? (
            <p className="text-xs text-slate-400">
              Send a message to inspect retrieved citations, page numbers, tools
              used, and response latency.
            </p>
          ) : (
            <div className="flex flex-1 flex-col gap-4 overflow-y-auto">
              <div>
                <h3 className="mb-1.5 text-xs font-semibold text-slate-300">
                  Tools Used &amp; Latency
                </h3>
                <div className="flex flex-wrap items-center gap-2">
                  {inspectedMessage.tools_used &&
                  inspectedMessage.tools_used.length > 0 ? (
                    inspectedMessage.tools_used.map((tool, i) => (
                      <span
                        key={`${tool}-${i}`}
                        className="rounded-md border border-violet-500/40 bg-violet-500/10 px-2 py-0.5 text-xs font-mono text-violet-300"
                      >
                        {tool}
                      </span>
                    ))
                  ) : (
                    <span className="text-xs text-slate-400">
                      Direct answer (no tools invoked)
                    </span>
                  )}
                  {inspectedMessage.latency_ms !== undefined && (
                    <span className="ml-auto rounded border border-slate-700 px-2 py-0.5 text-xs text-slate-300">
                      {inspectedMessage.latency_ms.toFixed(1)} ms
                    </span>
                  )}
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-xs font-semibold text-slate-300">
                  Citations ({inspectedMessage.citations?.length ?? 0})
                </h3>
                {!inspectedMessage.citations ||
                inspectedMessage.citations.length === 0 ? (
                  <p className="text-xs text-slate-400">
                    No document citations for this response.
                  </p>
                ) : (
                  <div className="space-y-2.5">
                    {inspectedMessage.citations.map((cit, idx) => (
                      <div
                        key={`${cit.file}-${cit.page}-${idx}`}
                        className="rounded-lg border border-slate-800 bg-slate-950/70 p-3"
                      >
                        <div className="mb-1.5 flex items-center justify-between gap-2">
                          <span className="truncate text-xs font-medium text-sky-300">
                            {cit.file}
                          </span>
                          <span className="shrink-0 rounded bg-slate-800 px-2 py-0.5 text-[11px] font-medium text-slate-200">
                            Page {cit.page}
                          </span>
                        </div>
                        <p className="text-xs leading-relaxed text-slate-300">
                          {cit.snippet}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
