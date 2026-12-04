from __future__ import annotations

import threading
import uuid
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchAny,
    MatchValue,
    PayloadSchemaType,
    PointStruct,
    VectorParams,
)

from app.core.config import get_settings
from app.rag.chunker import DocumentChunk

_client_lock = threading.Lock()
_qdrant_client: Optional[QdrantClient] = None


def get_qdrant_client() -> QdrantClient:
    """Return thread-safe singleton QdrantClient (Qdrant Cloud if configured, else local disk Qdrant)."""
    global _qdrant_client
    with _client_lock:
        if _qdrant_client is None:
            settings = get_settings()
            if settings.QDRANT_URL:
                parsed_url = urlparse(settings.QDRANT_URL)
                _qdrant_client = QdrantClient(
                    url=settings.QDRANT_URL,
                    port=parsed_url.port,
                    api_key=settings.QDRANT_API_KEY or None,
                    timeout=15.0,
                )
            else:
                _qdrant_client = QdrantClient(path=settings.QDRANT_LOCAL_PATH)
        return _qdrant_client


def reset_qdrant_client() -> None:
    """Close and reset cached Qdrant client (useful for tests)."""
    global _qdrant_client
    with _client_lock:
        if _qdrant_client is not None:
            try:
                _qdrant_client.close()
            except Exception:
                pass
            _qdrant_client = None


def ensure_collection(vector_size: int, recreate: bool = False) -> str:
    settings = get_settings()
    collection = settings.QDRANT_COLLECTION_NAME
    client = get_qdrant_client()

    with _client_lock:
        exists = client.collection_exists(collection)
        if exists and recreate:
            client.delete_collection(collection)
            exists = False
        elif exists:
            info = client.get_collection(collection)
            current_size = info.config.params.vectors.size  # type: ignore[union-attr]
            if current_size != vector_size:
                client.delete_collection(collection)
                exists = False

        if not exists:
            client.create_collection(
                collection_name=collection,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
            )
        if settings.QDRANT_URL:
            for field_name in ("state_applicability", "category", "government_level"):
                try:
                    client.create_payload_index(
                        collection_name=collection,
                        field_name=field_name,
                        field_schema=PayloadSchemaType.KEYWORD,
                    )
                except Exception:
                    pass
    return collection


def upsert_chunks(chunks: List[DocumentChunk], vectors: List[List[float]]) -> int:
    if not chunks:
        return 0
    collection = ensure_collection(vector_size=len(vectors[0]), recreate=True)
    client = get_qdrant_client()

    points = []
    for chunk, vec in zip(chunks, vectors):
        point_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, chunk.chunk_id))
        points.append(
            PointStruct(
                id=point_uuid,
                vector=vec,
                payload={
                    "chunk_id": chunk.chunk_id,
                    "text": chunk.text,
                    "scheme_id": chunk.scheme_id,
                    "scheme_name": chunk.scheme_name,
                    "department": chunk.department,
                    "category": chunk.category,
                    "government_level": chunk.government_level,
                    "state_applicability": chunk.state_applicability,
                    "source_url": chunk.source_url,
                    "document_title": chunk.document_title,
                    "page_number": chunk.page_number,
                    "last_verified_at": chunk.last_verified_at,
                },
            )
        )

    with _client_lock:
        client.upsert(collection_name=collection, points=points)
    return len(points)


def search_chunks(
    query_vector: List[float],
    limit: int = 8,
    state: Optional[str] = None,
    category: Optional[str] = None,
    government_level: Optional[str] = None,
    source_domain: Optional[str] = None,
) -> List[Dict[str, Any]]:
    settings = get_settings()
    collection = settings.QDRANT_COLLECTION_NAME
    client = get_qdrant_client()

    must_conditions = []
    if state and state.lower() not in {"all", "all india"}:
        must_conditions.append(
            FieldCondition(
                key="state_applicability",
                match=MatchAny(any=[state.title(), "All India"]),
            )
        )
    if category and category.lower() != "all":
        must_conditions.append(
            FieldCondition(
                key="category",
                match=MatchValue(value=category),
            )
        )
    if government_level and government_level.lower() != "all":
        must_conditions.append(
            FieldCondition(
                key="government_level",
                match=MatchValue(value=government_level),
            )
        )

    qdrant_filter = Filter(must=must_conditions) if must_conditions else None

    with _client_lock:
        if not client.collection_exists(collection):
            return []
        response = client.query_points(
            collection_name=collection,
            query=query_vector,
            query_filter=qdrant_filter,
            limit=limit * 2,
            with_payload=True,
        )

    results: List[Dict[str, Any]] = []
    for pt in response.points:
        payload = dict(pt.payload or {})
        if source_domain and source_domain.lower() not in str(payload.get("source_url", "")).lower():
            continue
        payload["score"] = float(pt.score)
        results.append(payload)
        if len(results) >= limit:
            break
    return results
