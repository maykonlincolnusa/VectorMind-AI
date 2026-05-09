const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export type DocumentRecord = {
  id: string;
  filename: string;
  content_type: string | null;
  size_bytes: number;
  status: string;
  chunk_count: number;
  error: string | null;
  created_at: string;
};

export type SearchResult = {
  chunk_id: string;
  document_id: string;
  filename: string;
  chunk_index: number;
  text: string;
  score: number;
};

export type RagAnswer = {
  question: string;
  answer: string;
  sources: SearchResult[];
  used_mock_model: boolean;
};

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, options);
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `Request failed with ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function listDocuments(): Promise<DocumentRecord[]> {
  return request<DocumentRecord[]>("/api/documents");
}

export async function uploadDocument(file: File): Promise<{ document: DocumentRecord; chunks_indexed: number }> {
  const formData = new FormData();
  formData.append("file", file);
  return request("/api/documents/upload", {
    method: "POST",
    body: formData
  });
}

export async function deleteDocument(documentId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/api/documents/${documentId}`, {
    method: "DELETE"
  });
  if (!response.ok) {
    throw new Error(`Delete failed with ${response.status}`);
  }
}

export async function searchDocuments(query: string, limit = 5): Promise<SearchResult[]> {
  const data = await request<{ results: SearchResult[] }>("/api/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, limit })
  });
  return data.results;
}

export async function askRag(question: string, limit = 5): Promise<RagAnswer> {
  return request<RagAnswer>("/api/rag/answer", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, limit })
  });
}
