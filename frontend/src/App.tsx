import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  CircleCheck,
  DatabaseZap,
  FileText,
  Loader2,
  MessageSquare,
  Search,
  Send,
  Sparkles,
  Trash2,
  UploadCloud
} from "lucide-react";
import {
  askRag,
  deleteDocument,
  DocumentRecord,
  listDocuments,
  RagAnswer,
  searchDocuments,
  SearchResult,
  uploadDocument
} from "./lib/api";

type ChatMessage = {
  role: "user" | "assistant";
  content: string;
  sources?: SearchResult[];
  usedMock?: boolean;
};

function App() {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const [isAsking, setIsAsking] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const totalChunks = useMemo(
    () => documents.reduce((total, document) => total + document.chunk_count, 0),
    [documents]
  );

  useEffect(() => {
    refreshDocuments();
  }, []);

  async function refreshDocuments() {
    try {
      setDocuments(await listDocuments());
    } catch (err) {
      setError(readError(err));
    }
  }

  async function handleFiles(files: FileList | File[]) {
    const file = files[0];
    if (!file) {
      return;
    }

    setIsUploading(true);
    setError(null);
    setNotice(null);
    try {
      const result = await uploadDocument(file);
      setNotice(`${result.document.filename} indexed with ${result.chunks_indexed} chunks.`);
      await refreshDocuments();
    } catch (err) {
      setError(readError(err));
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  }

  async function handleDelete(documentId: string) {
    setError(null);
    try {
      await deleteDocument(documentId);
      await refreshDocuments();
    } catch (err) {
      setError(readError(err));
    }
  }

  async function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!searchQuery.trim()) {
      return;
    }
    setIsSearching(true);
    setError(null);
    try {
      setSearchResults(await searchDocuments(searchQuery.trim(), 6));
    } catch (err) {
      setError(readError(err));
    } finally {
      setIsSearching(false);
    }
  }

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = question.trim();
    if (!trimmed) {
      return;
    }

    setMessages((current) => [...current, { role: "user", content: trimmed }]);
    setQuestion("");
    setIsAsking(true);
    setError(null);
    try {
      const result: RagAnswer = await askRag(trimmed, 5);
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          content: result.answer,
          sources: result.sources,
          usedMock: result.used_mock_model
        }
      ]);
    } catch (err) {
      setError(readError(err));
    } finally {
      setIsAsking(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#f6f7f9] text-[#172033]">
      <header className="border-b border-[#d7dde6] bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-[#0f766e] text-white">
              <DatabaseZap size={22} aria-hidden="true" />
            </div>
            <div>
              <h1 className="text-xl font-semibold tracking-normal">VectorMind AI</h1>
              <p className="text-sm text-[#64748b]">Semantic search and RAG workspace</p>
            </div>
          </div>
          <div className="hidden items-center gap-3 text-sm text-[#475569] sm:flex">
            <span className="rounded-md border border-[#d7dde6] bg-[#f9fafb] px-3 py-1.5">
              {documents.length} docs
            </span>
            <span className="rounded-md border border-[#d7dde6] bg-[#f9fafb] px-3 py-1.5">
              {totalChunks} chunks
            </span>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-7xl gap-5 px-4 py-5 sm:px-6 lg:grid-cols-[360px_minmax(0,1fr)] lg:px-8">
        <aside className="space-y-5">
          <section className="rounded-lg border border-[#d7dde6] bg-white shadow-panel">
            <div className="border-b border-[#e2e8f0] px-4 py-3">
              <h2 className="text-sm font-semibold uppercase tracking-normal text-[#475569]">Upload</h2>
            </div>
            <div
              className="m-4 flex min-h-44 cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-[#94a3b8] bg-[#f8fafc] px-4 text-center transition hover:border-[#0f766e] hover:bg-[#eefdf9]"
              onClick={() => fileInputRef.current?.click()}
              onDragOver={(event) => event.preventDefault()}
              onDrop={(event) => {
                event.preventDefault();
                void handleFiles(event.dataTransfer.files);
              }}
            >
              {isUploading ? (
                <Loader2 className="mb-3 animate-spin text-[#0f766e]" size={30} aria-hidden="true" />
              ) : (
                <UploadCloud className="mb-3 text-[#0f766e]" size={32} aria-hidden="true" />
              )}
              <p className="text-sm font-medium text-[#172033]">Drop a document or browse</p>
              <p className="mt-1 text-xs text-[#64748b]">TXT, Markdown, CSV, JSON, PDF, DOCX</p>
              <input
                ref={fileInputRef}
                type="file"
                className="hidden"
                accept=".txt,.md,.markdown,.csv,.json,.pdf,.docx,text/*"
                onChange={(event) => {
                  if (event.target.files) {
                    void handleFiles(event.target.files);
                  }
                }}
              />
            </div>
          </section>

          <section className="rounded-lg border border-[#d7dde6] bg-white shadow-panel">
            <div className="flex items-center justify-between border-b border-[#e2e8f0] px-4 py-3">
              <h2 className="text-sm font-semibold uppercase tracking-normal text-[#475569]">Documents</h2>
              <button
                className="rounded-md border border-[#d7dde6] px-2 py-1 text-xs text-[#475569] hover:bg-[#f1f5f9]"
                onClick={() => void refreshDocuments()}
              >
                Refresh
              </button>
            </div>
            <div className="max-h-[420px] space-y-2 overflow-y-auto p-4 scrollbar-thin">
              {documents.length === 0 ? (
                <div className="rounded-lg border border-[#e2e8f0] bg-[#f8fafc] p-4 text-sm text-[#64748b]">
                  No documents indexed.
                </div>
              ) : (
                documents.map((document) => (
                  <article key={document.id} className="rounded-lg border border-[#e2e8f0] bg-white p-3">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <FileText size={16} className="shrink-0 text-[#2563eb]" aria-hidden="true" />
                          <h3 className="truncate text-sm font-semibold text-[#172033]">{document.filename}</h3>
                        </div>
                        <p className="mt-1 text-xs text-[#64748b]">
                          {document.chunk_count} chunks - {formatBytes(document.size_bytes)}
                        </p>
                      </div>
                      <button
                        className="rounded-md p-1.5 text-[#94a3b8] hover:bg-[#fff1f2] hover:text-[#be123c]"
                        aria-label={`Delete ${document.filename}`}
                        onClick={() => void handleDelete(document.id)}
                      >
                        <Trash2 size={16} aria-hidden="true" />
                      </button>
                    </div>
                    <div className="mt-3 flex items-center gap-2 text-xs">
                      {document.status === "ready" ? (
                        <CircleCheck size={14} className="text-[#16a34a]" aria-hidden="true" />
                      ) : (
                        <AlertTriangle size={14} className="text-[#d97706]" aria-hidden="true" />
                      )}
                      <span className="capitalize text-[#475569]">{document.status}</span>
                    </div>
                  </article>
                ))
              )}
            </div>
          </section>
        </aside>

        <section className="grid gap-5 xl:grid-cols-[minmax(0,0.95fr)_minmax(0,1.05fr)]">
          <div className="rounded-lg border border-[#d7dde6] bg-white shadow-panel">
            <div className="border-b border-[#e2e8f0] px-4 py-3">
              <h2 className="text-sm font-semibold uppercase tracking-normal text-[#475569]">Semantic Search</h2>
            </div>
            <div className="p-4">
              <form className="flex gap-2" onSubmit={handleSearch}>
                <input
                  value={searchQuery}
                  onChange={(event) => setSearchQuery(event.target.value)}
                  className="min-w-0 flex-1 rounded-lg border border-[#cbd5e1] bg-white px-3 py-2 text-sm outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#99f6e4]"
                  placeholder="Search indexed knowledge"
                />
                <button
                  className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-[#0f766e] text-white hover:bg-[#115e59] disabled:cursor-not-allowed disabled:opacity-60"
                  disabled={isSearching}
                  aria-label="Search"
                >
                  {isSearching ? <Loader2 size={18} className="animate-spin" /> : <Search size={18} />}
                </button>
              </form>

              <div className="mt-4 max-h-[620px] space-y-3 overflow-y-auto pr-1 scrollbar-thin">
                {searchResults.length === 0 ? (
                  <div className="rounded-lg border border-[#e2e8f0] bg-[#f8fafc] p-4 text-sm text-[#64748b]">
                    Search results appear here.
                  </div>
                ) : (
                  searchResults.map((result) => (
                    <SourceCard key={result.chunk_id} result={result} />
                  ))
                )}
              </div>
            </div>
          </div>

          <div className="flex min-h-[720px] flex-col rounded-lg border border-[#d7dde6] bg-white shadow-panel">
            <div className="flex items-center justify-between border-b border-[#e2e8f0] px-4 py-3">
              <h2 className="text-sm font-semibold uppercase tracking-normal text-[#475569]">RAG Chat</h2>
              <MessageSquare size={18} className="text-[#2563eb]" aria-hidden="true" />
            </div>

            <div className="flex-1 space-y-4 overflow-y-auto p-4 scrollbar-thin">
              {messages.length === 0 ? (
                <div className="flex h-full min-h-80 items-center justify-center rounded-lg border border-[#e2e8f0] bg-[#f8fafc] p-6 text-center text-sm text-[#64748b]">
                  Ask a question after indexing documents.
                </div>
              ) : (
                messages.map((message, index) => (
                  <div
                    key={`${message.role}-${index}`}
                    className={`max-w-[92%] rounded-lg px-4 py-3 text-sm ${
                      message.role === "user"
                        ? "ml-auto bg-[#0f766e] text-white"
                        : "mr-auto border border-[#e2e8f0] bg-[#f8fafc] text-[#172033]"
                    }`}
                  >
                    <p className="whitespace-pre-wrap leading-6">{message.content}</p>
                    {message.usedMock ? (
                      <div className="mt-3 inline-flex items-center gap-1 rounded-md bg-[#fff7ed] px-2 py-1 text-xs text-[#9a3412]">
                        <Sparkles size={13} aria-hidden="true" />
                        Mock model
                      </div>
                    ) : null}
                    {message.sources?.length ? (
                      <div className="mt-3 space-y-2">
                        {message.sources.map((source) => (
                          <div key={source.chunk_id} className="rounded-md border border-[#d7dde6] bg-white p-2 text-xs text-[#475569]">
                            <span className="font-semibold text-[#172033]">{source.filename}</span> - score{" "}
                            {source.score.toFixed(3)}
                          </div>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ))
              )}
              {isAsking ? (
                <div className="mr-auto inline-flex items-center gap-2 rounded-lg border border-[#e2e8f0] bg-[#f8fafc] px-4 py-3 text-sm text-[#64748b]">
                  <Loader2 size={16} className="animate-spin" aria-hidden="true" />
                  Thinking
                </div>
              ) : null}
            </div>

            <form className="border-t border-[#e2e8f0] p-4" onSubmit={handleAsk}>
              <div className="flex gap-2">
                <textarea
                  value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  className="min-h-12 max-h-32 min-w-0 flex-1 resize-y rounded-lg border border-[#cbd5e1] bg-white px-3 py-2 text-sm outline-none focus:border-[#0f766e] focus:ring-2 focus:ring-[#99f6e4]"
                  placeholder="Ask about your documents"
                />
                <button
                  className="inline-flex h-12 w-12 shrink-0 items-center justify-center rounded-lg bg-[#2563eb] text-white hover:bg-[#1d4ed8] disabled:cursor-not-allowed disabled:opacity-60"
                  disabled={isAsking}
                  aria-label="Send"
                >
                  {isAsking ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
                </button>
              </div>
            </form>
          </div>
        </section>
      </div>

      {(notice || error) && (
        <div className="fixed bottom-4 left-1/2 z-10 w-[min(92vw,720px)] -translate-x-1/2 rounded-lg border border-[#d7dde6] bg-white px-4 py-3 text-sm shadow-panel">
          <div className="flex items-start gap-2">
            {error ? (
              <AlertTriangle className="mt-0.5 shrink-0 text-[#be123c]" size={18} aria-hidden="true" />
            ) : (
              <CircleCheck className="mt-0.5 shrink-0 text-[#16a34a]" size={18} aria-hidden="true" />
            )}
            <p className={error ? "text-[#9f1239]" : "text-[#166534]"}>{error ?? notice}</p>
          </div>
        </div>
      )}
    </main>
  );
}

function SourceCard({ result }: { result: SearchResult }) {
  return (
    <article className="rounded-lg border border-[#e2e8f0] bg-white p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <h3 className="truncate text-sm font-semibold text-[#172033]">{result.filename}</h3>
          <p className="text-xs text-[#64748b]">Chunk {result.chunk_index}</p>
        </div>
        <span className="rounded-md bg-[#ecfdf5] px-2 py-1 text-xs font-medium text-[#047857]">
          {result.score.toFixed(3)}
        </span>
      </div>
      <p className="mt-3 line-clamp-6 text-sm leading-6 text-[#475569]">{result.text}</p>
    </article>
  );
}

function formatBytes(bytes: number) {
  if (bytes === 0) {
    return "0 B";
  }
  const units = ["B", "KB", "MB", "GB"];
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / 1024 ** index).toFixed(index === 0 ? 0 : 1)} ${units[index]}`;
}

function readError(error: unknown) {
  if (error instanceof Error) {
    return error.message;
  }
  return "Something went wrong.";
}

export default App;
