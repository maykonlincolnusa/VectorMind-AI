# Architecture

```mermaid
sequenceDiagram
    participant User
    participant Frontend as React UI
    participant API as FastAPI
    participant DB as PostgreSQL
    participant AI as OpenAI-Compatible AI
    participant Qdrant
    participant Local as Local FAISS/NumPy

    User->>Frontend: Upload document
    Frontend->>API: POST /api/documents/upload
    API->>API: Extract text
    API->>API: Chunk text
    API->>AI: Create embeddings
    AI-->>API: Vectors
    API->>DB: Store document and chunks
    API->>Qdrant: Upsert chunk vectors
    Qdrant-->>API: Indexed
    API-->>Frontend: Document status

    User->>Frontend: Ask question
    Frontend->>API: POST /api/rag/answer
    API->>AI: Embed question
    AI-->>API: Query vector
    API->>Qdrant: Similarity search
    Qdrant-->>API: Top chunks
    API->>AI: Chat completion with retrieved context
    AI-->>API: Grounded answer
    API-->>Frontend: Answer and sources

    Note over API,Local: If Qdrant is unavailable, vectors are stored in a local FAISS index. If FAISS is not installed, NumPy cosine search is used.
    Note over API,AI: If remote AI is not configured or fails and mock fallback is allowed, deterministic local embeddings and mock answers are used.
```

## Components

- React UI handles uploads, document management, semantic search, and RAG chat.
- FastAPI owns ingestion, text extraction, chunking, embedding calls, vector upserts, search, and answer generation.
- PostgreSQL stores durable metadata for documents and chunks.
- Qdrant stores searchable vectors and source payloads.
- Local FAISS/NumPy fallback persists vectors in `DATA_DIR/local_vectors`.
- OpenAI-compatible AI calls use `/v1/embeddings` and `/v1/chat/completions`.

## Data Flow

1. A file is uploaded to FastAPI.
2. The backend extracts text based on file type.
3. Text is split into overlapping word chunks.
4. Chunks are embedded through a remote OpenAI-compatible service or deterministic mock embeddings.
5. Metadata is written to PostgreSQL.
6. Vectors and source payloads are written to Qdrant or local fallback.
7. Search embeds the query and performs nearest-neighbor lookup.
8. RAG embeds the question, retrieves top chunks, and sends grounded context to the chat model.
