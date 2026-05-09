import asyncio
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from app.core.config import Settings

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class VectorRecord:
    id: str
    vector: list[float]
    payload: dict[str, Any]


@dataclass(slots=True)
class VectorMatch:
    id: str
    score: float
    payload: dict[str, Any]


class BaseVectorStore:
    kind = "base"

    async def upsert(self, records: list[VectorRecord]) -> None:
        raise NotImplementedError

    async def search(self, query_vector: list[float], limit: int) -> list[VectorMatch]:
        raise NotImplementedError

    async def delete_document(self, document_id: str) -> None:
        raise NotImplementedError


class QdrantVectorStore(BaseVectorStore):
    kind = "qdrant"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = None

    async def init(self) -> None:
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.http import models
        except ImportError as exc:
            raise RuntimeError("qdrant-client is not installed") from exc

        self.models = models
        self.client = QdrantClient(url=self.settings.qdrant_url, timeout=10)

        def ensure_collection() -> None:
            assert self.client is not None
            if not self.client.collection_exists(self.settings.qdrant_collection):
                self.client.create_collection(
                    collection_name=self.settings.qdrant_collection,
                    vectors_config=models.VectorParams(
                        size=self.settings.vector_size,
                        distance=models.Distance.COSINE,
                    ),
                )

        await asyncio.to_thread(ensure_collection)

    async def upsert(self, records: list[VectorRecord]) -> None:
        if not records:
            return

        def do_upsert() -> None:
            assert self.client is not None
            points = [
                self.models.PointStruct(id=record.id, vector=record.vector, payload=record.payload)
                for record in records
            ]
            self.client.upsert(collection_name=self.settings.qdrant_collection, points=points)

        await asyncio.to_thread(do_upsert)

    async def search(self, query_vector: list[float], limit: int) -> list[VectorMatch]:
        def do_search() -> list[VectorMatch]:
            assert self.client is not None
            try:
                result = self.client.query_points(
                    collection_name=self.settings.qdrant_collection,
                    query=query_vector,
                    limit=limit,
                    with_payload=True,
                )
                points = result.points
            except AttributeError:
                points = self.client.search(
                    collection_name=self.settings.qdrant_collection,
                    query_vector=query_vector,
                    limit=limit,
                    with_payload=True,
                )

            return [
                VectorMatch(id=str(point.id), score=float(point.score), payload=point.payload or {})
                for point in points
            ]

        return await asyncio.to_thread(do_search)

    async def delete_document(self, document_id: str) -> None:
        def do_delete() -> None:
            assert self.client is not None
            self.client.delete(
                collection_name=self.settings.qdrant_collection,
                points_selector=self.models.FilterSelector(
                    filter=self.models.Filter(
                        must=[
                            self.models.FieldCondition(
                                key="document_id",
                                match=self.models.MatchValue(value=document_id),
                            )
                        ]
                    )
                ),
            )

        await asyncio.to_thread(do_delete)


class LocalFaissVectorStore(BaseVectorStore):
    kind = "local-faiss"

    def __init__(self, settings: Settings):
        self.settings = settings
        self.root = Path(settings.data_dir) / "local_vectors"
        self.root.mkdir(parents=True, exist_ok=True)
        self.vectors_path = self.root / "vectors.npy"
        self.metadata_path = self.root / "metadata.json"
        self._vectors = np.empty((0, settings.vector_size), dtype=np.float32)
        self._metadata: list[dict[str, Any]] = []
        self._faiss = None
        self._index = None

    async def init(self) -> None:
        await asyncio.to_thread(self._load)

    async def upsert(self, records: list[VectorRecord]) -> None:
        if not records:
            return
        await asyncio.to_thread(self._upsert_sync, records)

    async def search(self, query_vector: list[float], limit: int) -> list[VectorMatch]:
        return await asyncio.to_thread(self._search_sync, query_vector, limit)

    async def delete_document(self, document_id: str) -> None:
        await asyncio.to_thread(self._delete_document_sync, document_id)

    def _load(self) -> None:
        try:
            import faiss  # type: ignore[import-not-found]

            self._faiss = faiss
        except ImportError:
            self._faiss = None
            logger.warning("faiss-cpu is not installed; local vector fallback will use NumPy search.")

        if self.vectors_path.exists() and self.metadata_path.exists():
            vectors = np.load(self.vectors_path)
            with self.metadata_path.open("r", encoding="utf-8") as file:
                metadata = json.load(file)
            if vectors.shape[1] == self.settings.vector_size:
                self._vectors = vectors.astype(np.float32)
                self._metadata = metadata
            else:
                logger.warning("Ignoring local vector index with incompatible dimension.")

        self._rebuild_index()

    def _upsert_sync(self, records: list[VectorRecord]) -> None:
        existing = {item["id"]: index for index, item in enumerate(self._metadata)}
        new_vectors: list[np.ndarray] = []
        new_metadata: list[dict[str, Any]] = []

        for record in records:
            vector = _normalize(np.asarray(record.vector, dtype=np.float32), self.settings.vector_size)
            metadata = {"id": record.id, "payload": record.payload}
            if record.id in existing:
                index = existing[record.id]
                self._vectors[index] = vector
                self._metadata[index] = metadata
            else:
                new_vectors.append(vector)
                new_metadata.append(metadata)

        if new_vectors:
            self._vectors = np.vstack([self._vectors, np.vstack(new_vectors)])
            self._metadata.extend(new_metadata)

        self._save()
        self._rebuild_index()

    def _search_sync(self, query_vector: list[float], limit: int) -> list[VectorMatch]:
        if len(self._metadata) == 0:
            return []

        query = _normalize(np.asarray(query_vector, dtype=np.float32), self.settings.vector_size)
        safe_limit = min(limit, len(self._metadata))

        if self._faiss is not None and self._index is not None:
            scores, indices = self._index.search(query.reshape(1, -1), safe_limit)
            pairs = zip(indices[0], scores[0], strict=False)
        else:
            scores = self._vectors @ query
            best = np.argsort(scores)[::-1][:safe_limit]
            pairs = ((index, scores[index]) for index in best)

        matches: list[VectorMatch] = []
        for index, score in pairs:
            if index < 0:
                continue
            metadata = self._metadata[int(index)]
            matches.append(
                VectorMatch(
                    id=str(metadata["id"]),
                    score=float(score),
                    payload=metadata.get("payload", {}),
                )
            )
        return matches

    def _delete_document_sync(self, document_id: str) -> None:
        keep_indices = [
            index
            for index, item in enumerate(self._metadata)
            if item.get("payload", {}).get("document_id") != document_id
        ]
        self._vectors = self._vectors[keep_indices] if keep_indices else np.empty((0, self.settings.vector_size), dtype=np.float32)
        self._metadata = [self._metadata[index] for index in keep_indices]
        self._save()
        self._rebuild_index()

    def _save(self) -> None:
        np.save(self.vectors_path, self._vectors)
        with self.metadata_path.open("w", encoding="utf-8") as file:
            json.dump(self._metadata, file)

    def _rebuild_index(self) -> None:
        if self._faiss is None:
            self._index = None
            return
        self._index = self._faiss.IndexFlatIP(self.settings.vector_size)
        if len(self._vectors):
            self._index.add(self._vectors)


async def create_vector_store(settings: Settings) -> BaseVectorStore:
    if settings.vector_backend.lower() in {"qdrant", "auto"}:
        try:
            store = QdrantVectorStore(settings)
            await store.init()
            logger.info("Using Qdrant vector store")
            return store
        except Exception as exc:  # noqa: BLE001
            if settings.vector_backend.lower() == "qdrant":
                logger.warning("Qdrant unavailable; falling back to local vector store: %s", exc)

    store = LocalFaissVectorStore(settings)
    await store.init()
    logger.info("Using local FAISS/NumPy vector store")
    return store


def _normalize(vector: np.ndarray, size: int) -> np.ndarray:
    if vector.shape[0] != size:
        adjusted = np.zeros(size, dtype=np.float32)
        adjusted[: min(size, vector.shape[0])] = vector[:size]
        vector = adjusted
    norm = np.linalg.norm(vector)
    if norm > 0:
        vector = vector / norm
    return vector.astype(np.float32)
