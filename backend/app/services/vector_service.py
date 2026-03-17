"""Qdrant-backed vector service with an in-memory fallback."""

from __future__ import annotations

import math
import re
from uuid import uuid4

from app.core.config import settings

try:
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.models import (
        Distance,
        FieldCondition,
        Filter,
        MatchValue,
        PointStruct,
        VectorParams,
    )
except Exception:  # pragma: no cover - dependency installed later by the user
    AsyncQdrantClient = None
    Distance = FieldCondition = Filter = MatchValue = PointStruct = VectorParams = None


_QDRANT_CLIENT = None
_MEMORY_STORE: dict[str, dict[str, dict[str, object]]] = {}


def _user_collection(user_id: str) -> str:
    return f"user_{user_id}_knowledge"


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9_]+", text.lower()) or text.lower().split()


def _embed_text(text: str) -> list[float]:
    vector = [0.0] * settings.VECTOR_SIZE
    for token in _tokenize(text):
        vector[hash(token) % settings.VECTOR_SIZE] += 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    return sum(l * r for l, r in zip(left, right, strict=False))


def _memory_collection(name: str) -> dict[str, dict[str, object]]:
    return _MEMORY_STORE.setdefault(name, {})


def _get_client():
    global _QDRANT_CLIENT
    if AsyncQdrantClient is None:
        return None
    if _QDRANT_CLIENT is None:
        try:
            _QDRANT_CLIENT = AsyncQdrantClient(url=settings.QDRANT_URL, timeout=5.0)
        except Exception:
            _QDRANT_CLIENT = False
    return _QDRANT_CLIENT or None


async def _ensure_qdrant_collection(collection_name: str) -> bool:
    client = _get_client()
    if client is None:
        return False
    try:
        await client.get_collection(collection_name=collection_name)
        return True
    except Exception:
        try:
            await client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=settings.VECTOR_SIZE, distance=Distance.COSINE),
            )
            return True
        except Exception:
            return False


def _point_to_result(point_id: str, score: float, payload: dict[str, object]) -> dict[str, object]:
    return {
        "id": point_id,
        "score": score,
        "content": str(payload.get("content", "")),
        "metadata": {key: value for key, value in payload.items() if key != "content"},
    }


async def ensure_user_collection(user_id: str) -> None:
    """Idempotently create the user-specific collection."""
    collection_name = _user_collection(user_id)
    if await _ensure_qdrant_collection(collection_name):
        await _ensure_qdrant_collection(settings.PUBLIC_KNOWLEDGE_COLLECTION)
        return
    _memory_collection(collection_name)
    _memory_collection(settings.PUBLIC_KNOWLEDGE_COLLECTION)


async def search_knowledge(
    query: str,
    user_id: str,
    top_k: int = 5,
    include_public: bool = True,
) -> list[dict]:
    """Search the user collection and optionally merge public knowledge."""
    await ensure_user_collection(user_id)
    collections = [_user_collection(user_id)]
    if include_public:
        collections.append(settings.PUBLIC_KNOWLEDGE_COLLECTION)

    client = _get_client()
    if client is not None:
        try:
            results: list[dict] = []
            query_vector = _embed_text(query)
            for collection_name in collections:
                raw_results = await client.search(
                    collection_name=collection_name,
                    query_vector=query_vector,
                    limit=top_k,
                    with_payload=True,
                )
                for point in raw_results:
                    payload = dict(point.payload or {})
                    results.append(_point_to_result(str(point.id), float(point.score or 0.0), payload))
            return sorted(results, key=lambda item: item["score"], reverse=True)[:top_k]
        except Exception:
            pass

    query_vector = _embed_text(query)
    results = []
    for collection_name in collections:
        for point_id, item in _memory_collection(collection_name).items():
            score = _cosine_similarity(query_vector, item["vector"])
            results.append(_point_to_result(point_id, score, dict(item["payload"])))
    return sorted(results, key=lambda item: item["score"], reverse=True)[:top_k]


async def store_knowledge_idempotent(
    content: str,
    document_id: str,
    user_id: str,
    metadata: dict,
) -> str:
    """Store a chunk of knowledge, skipping duplicates by document id."""
    await ensure_user_collection(user_id)
    collection_name = _user_collection(user_id)
    payload = {
        **metadata,
        "user_id": user_id,
        "document_id": document_id,
        "content": content,
    }

    client = _get_client()
    if client is not None:
        try:
            existing = await client.scroll(
                collection_name=collection_name,
                scroll_filter=Filter(
                    must=[FieldCondition(key="document_id", match=MatchValue(value=document_id))]
                ),
                limit=1,
                with_payload=True,
            )
            points = existing[0] if isinstance(existing, tuple) else existing
            if points:
                return str(points[0].id)

            point_id = str(uuid4())
            await client.upsert(
                collection_name=collection_name,
                wait=True,
                points=[PointStruct(id=point_id, vector=_embed_text(content), payload=payload)],
            )
            return point_id
        except Exception:
            pass

    collection = _memory_collection(collection_name)
    for point_id, item in collection.items():
        if item["payload"].get("document_id") == document_id:
            return point_id

    point_id = str(uuid4())
    collection[point_id] = {
        "vector": _embed_text(content),
        "payload": payload,
    }
    return point_id


async def check_knowledge_empty(user_id: str) -> bool:
    """Return True when the user has no private knowledge indexed yet."""
    await ensure_user_collection(user_id)
    collection_name = _user_collection(user_id)

    client = _get_client()
    if client is not None:
        try:
            existing = await client.scroll(collection_name=collection_name, limit=1, with_payload=False)
            points = existing[0] if isinstance(existing, tuple) else existing
            return len(points) == 0
        except Exception:
            pass

    return len(_memory_collection(collection_name)) == 0
