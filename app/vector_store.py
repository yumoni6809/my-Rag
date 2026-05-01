from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app import config

_client: QdrantClient | None = None


def _get_client() -> QdrantClient:
    global _client
    if _client is None:
        _client = QdrantClient(url=config.QDRANT_URL)
    return _client


def ensure_collection(vector_size: int) -> None:
    client = _get_client()
    collections = [c.name for c in client.get_collections().collections]
    if config.QDRANT_COLLECTION not in collections:
        client.create_collection(
            collection_name=config.QDRANT_COLLECTION,
            vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        )


def delete_by_source_path(source_path: str) -> None:
    client = _get_client()
    client.delete(
        collection_name=config.QDRANT_COLLECTION,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="source_path",
                    match=MatchValue(value=source_path),
                )
            ]
        ),
    )


def upsert_chunks(chunks: list[dict], vectors: list[list[float]]) -> None:
    client = _get_client()
    points = []
    for chunk, vector in zip(chunks, vectors):
        points.append(
            PointStruct(
                id=chunk["id"],
                vector=vector,
                payload={
                    "text": chunk["text"],
                    "source_path": chunk["metadata"]["source_path"],
                    "title": chunk["metadata"]["title"],
                    "heading": chunk["metadata"].get("heading", ""),
                    "tags": chunk["metadata"].get("tags", []),
                    "type": chunk["metadata"].get("type", ""),
                    "chunk_index": chunk["metadata"].get("chunk_index", 0),
                },
            )
        )
    client.upsert(
        collection_name=config.QDRANT_COLLECTION,
        points=points,
    )


def search(
    query_vector: list[float],
    top_k: int = 5,
    filters: dict | None = None,
) -> list[dict]:
    client = _get_client()

    query_filter = None
    if filters:
        conditions = []
        for key, value in filters.items():
            if isinstance(value, list):
                for v in value:
                    conditions.append(
                        FieldCondition(key=key, match=MatchValue(value=v))
                    )
            else:
                conditions.append(
                    FieldCondition(key=key, match=MatchValue(value=value))
                )
        if conditions:
            query_filter = Filter(must=conditions)

    results = client.query_points(
        collection_name=config.QDRANT_COLLECTION,
        query=query_vector,
        limit=top_k,
        query_filter=query_filter,
    )

    return [
        {
            "text": hit.payload.get("text", ""),
            "score": hit.score,
            "metadata": {
                "source_path": hit.payload.get("source_path", ""),
                "title": hit.payload.get("title", ""),
                "tags": hit.payload.get("tags", []),
                "heading": hit.payload.get("heading", ""),
                "type": hit.payload.get("type", ""),
            },
        }
        for hit in results.points
    ]


def get_collection_stats() -> dict:
    client = _get_client()
    info = client.get_collection(config.QDRANT_COLLECTION)
    return {
        "collection": config.QDRANT_COLLECTION,
        "points_count": info.points_count,
    }
