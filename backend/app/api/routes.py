import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import delete, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_chat_service, get_embedding_service, get_vector_store
from app.core.config import Settings, get_settings
from app.db import get_session
from app.models import Document, DocumentChunk
from app.schemas import (
    ChunkRead,
    DocumentRead,
    RagAnswerResponse,
    RagRequest,
    SearchRequest,
    SearchResponse,
    SearchResult,
    UploadResponse,
)
from app.services.ai import ChatService, EmbeddingService
from app.services.chunker import chunk_text
from app.services.document_loader import DocumentLoadError, extract_text_from_upload
from app.services.vector_store import BaseVectorStore, VectorRecord

router = APIRouter()


@router.get("/documents", response_model=list[DocumentRead])
async def list_documents(session: AsyncSession = Depends(get_session)) -> list[Document]:
    result = await session.execute(select(Document).order_by(desc(Document.created_at)))
    return list(result.scalars().all())


@router.get("/documents/{document_id}/chunks", response_model=list[ChunkRead])
async def list_document_chunks(
    document_id: str,
    session: AsyncSession = Depends(get_session),
) -> list[DocumentChunk]:
    await _get_document_or_404(session, document_id)
    result = await session.execute(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    )
    return list(result.scalars().all())


@router.post("/documents/upload", response_model=UploadResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    vector_store: BaseVectorStore = Depends(get_vector_store),
    embeddings: EmbeddingService = Depends(get_embedding_service),
    settings: Settings = Depends(get_settings),
) -> UploadResponse:
    try:
        text, raw_content = await extract_text_from_upload(file, settings.upload_max_bytes)
    except DocumentLoadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise HTTPException(status_code=400, detail="No text content available for indexing.")

    document = Document(
        filename=file.filename or "untitled",
        content_type=file.content_type,
        size_bytes=len(raw_content),
        status="processing",
        chunk_count=len(chunks),
    )
    session.add(document)
    await session.flush()

    chunk_rows: list[DocumentChunk] = []
    vector_records: list[VectorRecord] = []

    try:
        vectors = await embeddings.embed_texts([chunk.text for chunk in chunks])
        for chunk, vector in zip(chunks, vectors, strict=True):
            vector_id = str(uuid.uuid4())
            chunk_row = DocumentChunk(
                document_id=document.id,
                chunk_index=chunk.index,
                text=chunk.text,
                token_count=chunk.token_count,
                vector_id=vector_id,
            )
            session.add(chunk_row)
            await session.flush()
            chunk_rows.append(chunk_row)
            vector_records.append(
                VectorRecord(
                    id=vector_id,
                    vector=vector,
                    payload={
                        "document_id": document.id,
                        "chunk_id": chunk_row.id,
                        "chunk_index": chunk.index,
                        "filename": document.filename,
                        "text": chunk.text,
                    },
                )
            )

        await vector_store.upsert(vector_records)
        document.status = "ready"
        document.error = None
        await session.commit()
        await session.refresh(document)
    except Exception as exc:  # noqa: BLE001
        await session.rollback()
        document.status = "failed"
        document.error = str(exc)
        session.add(document)
        await session.commit()
        raise HTTPException(status_code=500, detail=f"Failed to index document: {exc}") from exc

    return UploadResponse(document=DocumentRead.model_validate(document), chunks_indexed=len(chunk_rows))


@router.delete("/documents/{document_id}", status_code=204)
async def delete_document(
    document_id: str,
    session: AsyncSession = Depends(get_session),
    vector_store: BaseVectorStore = Depends(get_vector_store),
) -> None:
    await _get_document_or_404(session, document_id)
    await vector_store.delete_document(document_id)
    await session.execute(delete(Document).where(Document.id == document_id))
    await session.commit()


@router.post("/search", response_model=SearchResponse)
async def search_documents(
    request: SearchRequest,
    vector_store: BaseVectorStore = Depends(get_vector_store),
    embeddings: EmbeddingService = Depends(get_embedding_service),
) -> SearchResponse:
    query_vector = (await embeddings.embed_texts([request.query]))[0]
    matches = await vector_store.search(query_vector, request.limit)
    results = [_match_to_search_result(match) for match in matches]
    return SearchResponse(query=request.query, results=results)


@router.post("/rag/answer", response_model=RagAnswerResponse)
async def rag_answer(
    request: RagRequest,
    vector_store: BaseVectorStore = Depends(get_vector_store),
    embeddings: EmbeddingService = Depends(get_embedding_service),
    chat: ChatService = Depends(get_chat_service),
) -> RagAnswerResponse:
    query_vector = (await embeddings.embed_texts([request.question]))[0]
    matches = await vector_store.search(query_vector, request.limit)
    sources = [_match_to_search_result(match) for match in matches]
    answer = await chat.answer(request.question, sources)
    return RagAnswerResponse(
        question=request.question,
        answer=answer,
        sources=sources,
        used_mock_model=embeddings.used_mock or chat.used_mock,
    )


async def _get_document_or_404(session: AsyncSession, document_id: str) -> Document:
    document = await session.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")
    return document


def _match_to_search_result(match: object) -> SearchResult:
    payload = getattr(match, "payload")
    return SearchResult(
        chunk_id=str(payload.get("chunk_id", getattr(match, "id", ""))),
        document_id=str(payload.get("document_id", "")),
        filename=str(payload.get("filename", "unknown")),
        chunk_index=int(payload.get("chunk_index", 0)),
        text=str(payload.get("text", "")),
        score=float(getattr(match, "score")),
    )
