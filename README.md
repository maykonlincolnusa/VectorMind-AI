<div align="center">

```
██╗   ██╗███████╗ ██████╗████████╗ ██████╗ ██████╗ ███╗   ███╗██╗███╗   ██╗██████╗
██║   ██║██╔════╝██╔════╝╚══██╔══╝██╔═══██╗██╔══██╗████╗ ████║██║████╗  ██║██╔══██╗
██║   ██║█████╗  ██║        ██║   ██║   ██║██████╔╝██╔████╔██║██║██╔██╗ ██║██║  ██║
╚██╗ ██╔╝██╔══╝  ██║        ██║   ██║   ██║██╔══██╗██║╚██╔╝██║██║██║╚██╗██║██║  ██║
 ╚████╔╝ ███████╗╚██████╗   ██║   ╚██████╔╝██║  ██║██║ ╚═╝ ██║██║██║ ╚████║██████╔╝
  ╚═══╝  ╚══════╝ ╚═════╝   ╚═╝    ╚═════╝ ╚═╝  ╚═╝╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═════╝
```

### **Full-Stack Semantic Search & RAG Platform**
*Upload. Chunk. Embed. Search by meaning. Answer with context.*

---

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18+-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-336791?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Qdrant](https://img.shields.io/badge/Qdrant-Vector%20DB-DC244C?style=flat-square&logo=qdrant&logoColor=white)](https://qdrant.tech/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://docs.docker.com/compose/)
[![OpenAI Compatible](https://img.shields.io/badge/OpenAI-Compatible%20API-412991?style=flat-square&logo=openai&logoColor=white)](https://platform.openai.com/)
[![License](https://img.shields.io/badge/License-MIT-22C55E?style=flat-square)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Production%20Ready-22C55E?style=flat-square)]()

</div>

---

## What is VectorMind AI?

VectorMind AI is a **production-grade semantic search and Retrieval-Augmented Generation (RAG) platform** engineered for organizations that need to extract intelligence from unstructured documents at scale.

It abstracts the full RAG pipeline — document ingestion, intelligent chunking, vector embedding, metadata persistence, and context-grounded answer generation — into a clean, composable API backed by a modern React interface.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        VECTORMIND AI                                │
│                                                                     │
│   INGEST ──► CHUNK ──► EMBED ──► STORE ──► RETRIEVE ──► ANSWER     │
│                                                                     │
│   Any doc  Smart split  Semantic   Qdrant   Cosine sim  LLM with   │
│   format   with overlap  vectors   + FAISS   ranking    context     │
└─────────────────────────────────────────────────────────────────────┘
```

> Works fully offline with deterministic mock embeddings and mock answers — no API key required to run.

---

## Architecture

```mermaid
flowchart LR
    U[User] --> UI[React + Tailwind UI]
    UI --> API[FastAPI API]
    API --> Loader[Document Loader]
    Loader --> Chunker[Text Chunking]
    Chunker --> Embed[Embedding Service]
    Embed --> AI[OpenAI-Compatible AI\nor Mock Fallback]
    API --> PG[(PostgreSQL\nMetadata)]
    Embed --> VDB[(Qdrant\nVector DB)]
    Embed -. fallback .-> FAISS[(Local FAISS\n/ NumPy Index)]
    UI --> Search[Search Request]
    Search --> API
    API --> VDB
    VDB --> API
    API --> Chat[Chat Completion\nService]
    Chat --> AI
    Chat --> UI
```

### Layer-by-Layer Breakdown

| Layer | Technology | Responsibility |
|---|---|---|
| **Frontend** | React 18 · Vite · Tailwind · lucide-react | Document management UI, search interface, RAG chat |
| **API Gateway** | FastAPI · Pydantic · Uvicorn | REST endpoints, request validation, orchestration |
| **Persistence** | PostgreSQL · SQLAlchemy (async) | Document metadata, chunk records, indexing state |
| **Vector Store (Primary)** | Qdrant | High-performance vector search, collections, filtering |
| **Vector Store (Fallback)** | FAISS / NumPy | Local in-process search when Qdrant is unavailable |
| **Embedding** | OpenAI `/v1/embeddings` or mock | Dense vector representation of text chunks |
| **Generation** | OpenAI `/v1/chat/completions` or mock | Context-grounded answer synthesis |
| **Runtime** | Docker Compose | Orchestrated multi-service deployment |

For deeper technical detail, see [`docs/architecture.md`](docs/architecture.md).

---

## Quick Start

### 1 — Clone & Configure

```bash
git clone https://github.com/your-org/vectormind-ai.git
cd vectormind-ai
cp .env.example .env
```

### 2 — Connect an AI Provider *(optional)*

Edit `.env` to add any OpenAI-compatible endpoint:

```bash
AI_API_KEY=your_key_here
AI_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL=text-embedding-3-small
CHAT_MODEL=gpt-4o-mini
```

> **No key?** VectorMind AI runs entirely with deterministic mock embeddings and mock answers. Zero configuration needed.

### 3 — Launch

```bash
docker compose up --build
```

### 4 — Access

| Service | URL |
|---|---|
| **Frontend UI** | http://localhost:5173 |
| **Backend API Docs** | http://localhost:8000/docs |
| **Qdrant Dashboard** | http://localhost:6333/dashboard |

---

## API Reference

### Health & Status

```http
GET /health
```

Returns the status of the backend, database connection, and active vector store.

---

### Document Management

```http
GET    /api/documents                          # List all indexed documents
POST   /api/documents/upload                   # Upload and index a new document
GET    /api/documents/{document_id}/chunks     # List chunks for a document
DELETE /api/documents/{document_id}            # Delete document and its vectors
```

---

### Semantic Search

```http
POST /api/search
```

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What does the document say about onboarding?",
    "limit": 5
  }'
```

---

### RAG Answer Generation

```http
POST /api/rag/answer
```

```bash
curl -X POST http://localhost:8000/api/rag/answer \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Summarize the main risks.",
    "limit": 5
  }'
```

VectorMind retrieves the top-`k` semantically relevant chunks, injects them as context, and returns a grounded answer — with source attribution.

---

## Supported Document Formats

```
┌────────────────────────────────────────────────────┐
│  .txt   Plain text                                 │
│  .md    Markdown (and .markdown)                   │
│  .csv   Comma-separated values                     │
│  .json  JSON documents                             │
│  .pdf   PDFs with selectable text                  │
│  .docx  Word documents                             │
└────────────────────────────────────────────────────┘
```

---

## Configuration Reference

All settings are controlled via environment variables:

### Database

| Variable | Description | Default |
|---|---|---|
| `DATABASE_URL` | Async SQLAlchemy PostgreSQL URL | — |

### Vector Store

| Variable | Description | Default |
|---|---|---|
| `VECTOR_BACKEND` | `qdrant`, `local`, or `auto` | `auto` |
| `QDRANT_URL` | Qdrant service endpoint | `http://localhost:6333` |
| `VECTOR_SIZE` | Embedding dimension for Qdrant and FAISS | — |

### AI Provider

| Variable | Description | Default |
|---|---|---|
| `AI_BASE_URL` | OpenAI-compatible API base URL | — |
| `AI_API_KEY` | Bearer token for AI API | *(none)* |
| `EMBEDDING_MODEL` | Model name for embeddings | — |
| `CHAT_MODEL` | Model name for chat completions | — |
| `AI_FORCE_MOCK` | Always use mock AI (ignores keys) | `false` |
| `AI_ALLOW_MOCK` | Fallback to mock on remote AI failure | `true` |

### Chunking

| Variable | Description | Default |
|---|---|---|
| `CHUNK_SIZE` | Approximate words per chunk | — |
| `CHUNK_OVERLAP` | Overlapping words between chunks | — |

---

## Local Development

### Backend

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Run only infrastructure via Docker while developing locally:

```bash
docker compose up postgres qdrant
```

Set these in your shell or `.env`:

```bash
DATABASE_URL=postgresql+asyncpg://vectormind:vectormind@localhost:5432/vectormind
QDRANT_URL=http://localhost:6333
```

---

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Point the frontend to your local backend:

```bash
VITE_API_BASE_URL=http://localhost:8000
```

---

## Project Structure

```
vectormind-ai/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint
│   │   ├── api/                 # Route handlers
│   │   ├── services/            # Embedding, search, RAG logic
│   │   ├── models/              # SQLAlchemy ORM models
│   │   └── vector/              # Qdrant + FAISS adapters
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # React UI components
│   │   ├── pages/               # Route-level views
│   │   └── api/                 # API client
│   └── package.json
├── docs/
│   └── architecture.md
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## RAG Pipeline — Deep Dive

```
Document Upload
      │
      ▼
┌─────────────┐     ┌──────────────┐     ┌───────────────┐
│   Loader    │────►│   Chunker    │────►│   Embedder    │
│             │     │              │     │               │
│ .txt .md    │     │ Split by     │     │ OpenAI API    │
│ .csv .json  │     │ word count   │     │ or mock       │
│ .pdf .docx  │     │ with overlap │     │ vectors       │
└─────────────┘     └──────────────┘     └───────┬───────┘
                                                  │
                          ┌───────────────────────┤
                          │                       │
                    ┌─────▼──────┐         ┌──────▼──────┐
                    │  Qdrant    │         │ PostgreSQL  │
                    │  Vectors   │         │  Metadata   │
                    └─────┬──────┘         └─────────────┘
                          │
                    ┌─────▼──────────────────────────────┐
                    │         Semantic Search             │
                    │   Query ──► Embed ──► Cosine Sim   │
                    └─────┬──────────────────────────────┘
                          │
                    ┌─────▼──────────────────────────────┐
                    │         RAG Answer Generation       │
                    │   Context + Question ──► LLM ──►   │
                    │   Grounded Answer with Sources      │
                    └────────────────────────────────────┘
```

---

## Vector Backend Strategy

VectorMind AI implements a **dual-backend vector architecture**:

```
VECTOR_BACKEND=auto  (default)
        │
        ├── Qdrant reachable? ──► Use Qdrant (full performance, persistence, filtering)
        │
        └── Qdrant unavailable? ──► Fall back to FAISS/NumPy (in-process, zero config)
```

This ensures the platform runs in any environment — from a laptop with no external services to a production Kubernetes cluster with a dedicated Qdrant deployment.

---

## License

Distributed under the [MIT License](LICENSE).

---

<div align="center">

**VectorMind AI** — *Search beyond keywords. Answer from context.*

</div>
