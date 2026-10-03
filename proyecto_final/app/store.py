"""Persistencia en ChromaDB. Los vectores llegan calculados desde Google AI;
el embedder propio de Chroma queda deshabilitado (`embedding_function=None`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import chromadb

from app.chunk import Chunk
from app.config import CHROMA_DIR, COLLECTION_NAME


@dataclass
class Hit:
    """Un chunk recuperado, con su similitud respecto a la pregunta."""

    id: str
    text: str
    source: str
    score: float
    chunk_index: int | None = None
    title: str = ""
    page: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "text": self.text,
            "source": self.source,
            "score": round(self.score, 4),
            "chunk_index": self.chunk_index,
            "title": self.title,
            "page": self.page,
        }


_client: chromadb.ClientAPI | None = None


def get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        CHROMA_DIR.mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return _client


def get_collection():
    """Colección persistente con distancia coseno y sin embedder propio."""
    return get_client().get_or_create_collection(
        name=COLLECTION_NAME,
        configuration={"hnsw": {"space": "cosine"}},
        embedding_function=None,
    )


def ping() -> bool:
    """True si Chroma responde."""
    try:
        return get_client().heartbeat() > 0
    except Exception:
        return False


def add_chunks(chunks: list[Chunk], embeddings: list[list[float]]) -> int:
    """Inserta (o reemplaza) chunks con sus vectores y metadatos."""
    if not chunks:
        return 0
    if len(chunks) != len(embeddings):
        raise ValueError("Número de chunks y de embeddings distinto")

    collection = get_collection()
    # `upsert` hace la ingesta idempotente: reingerir el mismo archivo no
    # duplica los chunks, los reemplaza.
    collection.upsert(
        ids=[c.id for c in chunks],
        documents=[c.text for c in chunks],
        embeddings=embeddings,
        metadatas=[c.metadata() for c in chunks],
    )
    return len(chunks)


def query(
    embedding: list[float],
    top_k: int = 4,
    source: str | None = None,
) -> list[Hit]:
    """Devuelve los `top_k` chunks más cercanos al vector de la pregunta.

    `score` es similitud: 1 − distancia coseno.
    """
    collection = get_collection()
    if collection.count() == 0:
        return []

    where = {"source": source} if source else None
    result = collection.query(
        query_embeddings=[embedding],
        n_results=max(1, top_k),
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    hits: list[Hit] = []
    ids = (result.get("ids") or [[]])[0]
    documents = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]

    for chunk_id, text, meta, distance in zip(ids, documents, metadatas, distances):
        meta = meta or {}
        hits.append(
            Hit(
                id=chunk_id,
                text=text or "",
                source=str(meta.get("source", "desconocido")),
                score=1.0 - float(distance),
                chunk_index=meta.get("chunk_index"),
                title=str(meta.get("title", "") or ""),
                page=meta.get("page"),
            )
        )
    return hits


def stats() -> dict[str, Any]:
    """Resumen del índice: chunks totales y chunks por documento."""
    collection = get_collection()
    total = collection.count()
    by_source: dict[str, int] = {}
    if total:
        metadatas = collection.get(include=["metadatas"]).get("metadatas") or []
        for meta in metadatas:
            source = str((meta or {}).get("source", "desconocido"))
            by_source[source] = by_source.get(source, 0) + 1
    return {
        "collection": COLLECTION_NAME,
        "path": str(CHROMA_DIR),
        "chunks": total,
        "documents": len(by_source),
        "by_source": dict(sorted(by_source.items())),
    }


def list_sources() -> list[dict[str, Any]]:
    return [
        {"source": source, "chunks": n}
        for source, n in stats()["by_source"].items()
    ]


def delete_source(source: str) -> int:
    """Borra los chunks de un documento."""
    collection = get_collection()
    existing = collection.get(where={"source": source}, include=[])
    ids = existing.get("ids") or []
    if ids:
        collection.delete(ids=ids)
    return len(ids)


def reset() -> None:
    """Vacía la colección entera."""
    get_client().delete_collection(COLLECTION_NAME)
