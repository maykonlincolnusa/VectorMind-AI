from fastapi import Request

from app.services.ai import ChatService, EmbeddingService
from app.services.vector_store import BaseVectorStore


def get_vector_store(request: Request) -> BaseVectorStore:
    return request.app.state.vector_store


def get_embedding_service(request: Request) -> EmbeddingService:
    return request.app.state.embedding_service


def get_chat_service(request: Request) -> ChatService:
    return request.app.state.chat_service
