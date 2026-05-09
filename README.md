# VectorMind AI

VectorMind AI is a full-stack semantic search and RAG platform for uploading documents, chunking text, embedding chunks, storing vectors, searching by meaning, and answering questions from retrieved context.

## Stack

- Backend: FastAPI, SQLAlchemy, PostgreSQL
- Vector storage: Qdrant primary, local FAISS/NumPy fallback
- AI: OpenAI-compatible `/v1/embeddings` and `/v1/chat/completions`, with deterministic mock fallback
- Frontend: React, Vite, Tailwind, lucide-react
- Runtime: Docker Compose

## Architecture

```mermaid
flowchart LR
    U[User] --> UI[React + Tailwind UI]
    UI --> API[FastAPI API]
    API --> Loader[Document Loader]
    Loader --> Chunker[Text Chunking]
    Chunker --> Embed[Embedding Service]
    Embed --> AI[OpenAI-Compatible AI or Mock]
    API --> PG[(PostgreSQL Metadata)]
    Embed --> VDB[(Qdrant Vector DB)]
    Embed -. fallback .-> FAISS[(Local FAISS/NumPy Index)]
    UI --> Search[Search Request]
    Search --> API
    API --> VDB
    VDB --> API
    API --> Chat[Chat Completion Service]
    Chat --> AI
    Chat --> UI
```

More detail is in [docs/architecture.md](docs/architecture.md).

## Quick Start

1. Copy the environment template:

   ```bash
   cp .env.example .env
   ```

2. Optional: add an OpenAI-compatible API key in `.env`:

   ```bash
   AI_API_KEY=your_key_here
   AI_BASE_URL=https://api.openai.com/v1
   EMBEDDING_MODEL=text-embedding-3-small
   CHAT_MODEL=gpt-4o-mini
   ```

   Without a key, VectorMind AI runs with deterministic mock embeddings and mock answers.

3. Start the platform:

   ```bash
   docker compose up --build
   ```

4. Open:

   - Frontend: http://localhost:5173
   - Backend API docs: http://localhost:8000/docs
   - Qdrant dashboard/API: http://localhost:6333/dashboard

## API

- `GET /health` checks backend, database, and active vector store.
- `GET /api/documents` lists indexed documents.
- `POST /api/documents/upload` uploads and indexes a document.
- `GET /api/documents/{document_id}/chunks` lists chunks for a document.
- `DELETE /api/documents/{document_id}` deletes a document and its vectors.
- `POST /api/search` runs semantic search.
- `POST /api/rag/answer` retrieves context and generates an answer.

Example search:

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query":"What does the document say about onboarding?","limit":5}'
```

Example RAG answer:

```bash
curl -X POST http://localhost:8000/api/rag/answer \
  -H "Content-Type: application/json" \
  -d '{"question":"Summarize the main risks.","limit":5}'
```

## Supported Uploads

- `.txt`
- `.md` / `.markdown`
- `.csv`
- `.json`
- `.pdf` with selectable text
- `.docx`

## Configuration

Key environment variables:

- `DATABASE_URL`: async SQLAlchemy PostgreSQL URL.
- `VECTOR_BACKEND`: `qdrant`, `local`, or `auto`.
- `QDRANT_URL`: Qdrant endpoint.
- `VECTOR_SIZE`: embedding dimension used by Qdrant and local fallback.
- `AI_BASE_URL`: OpenAI-compatible API base URL.
- `AI_API_KEY`: optional bearer token.
- `AI_FORCE_MOCK`: force mock embeddings and chat.
- `AI_ALLOW_MOCK`: fallback to mock on remote AI failure.
- `CHUNK_SIZE`: approximate words per chunk.
- `CHUNK_OVERLAP`: approximate overlapping words between chunks.

## Local Backend Development

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Use Docker Compose for PostgreSQL and Qdrant while running the backend locally:

```bash
docker compose up postgres qdrant
```

Set `DATABASE_URL=postgresql+asyncpg://vectormind:vectormind@localhost:5432/vectormind` and `QDRANT_URL=http://localhost:6333` for local backend runs.

## Local Frontend Development

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL=http://localhost:8000` when the backend is local.
