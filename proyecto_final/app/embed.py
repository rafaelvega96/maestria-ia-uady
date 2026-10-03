"""Cliente de embeddings de Google AI: única fuente de vectores del sistema."""

from __future__ import annotations

import math
import time

from app.config import (
    EMBED_BATCH_SIZE,
    EMBEDDING_DIM,
    EMBEDDING_MODEL,
    GOOGLE_API_KEY,
    is_transient_api_error,
    retry_after_seconds,
)


TASK_DOCUMENT = "RETRIEVAL_DOCUMENT"
TASK_QUERY = "RETRIEVAL_QUERY"


class EmbeddingError(RuntimeError):
    """Fallo al obtener embeddings de Google AI."""


class MissingAPIKey(EmbeddingError):
    """No hay GOOGLE_API_KEY configurada."""


_client = None


def get_client():
    """Crea (una sola vez) el cliente de Google AI."""
    global _client
    if not GOOGLE_API_KEY:
        raise MissingAPIKey(
            "Falta GOOGLE_API_KEY. Copia .env.example a .env y pon tu clave "
            "de https://aistudio.google.com/apikey"
        )
    if _client is None:
        from google import genai

        _client = genai.Client(api_key=GOOGLE_API_KEY)
    return _client


def _normalize(vector: list[float]) -> list[float]:
    """Normaliza a norma 1, necesario tras truncar la dimensión."""
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0:
        return vector
    return [v / norm for v in vector]


def _embed_batch(texts: list[str], task_type: str) -> list[list[float]]:
    from google.genai import types

    client = get_client()
    config = types.EmbedContentConfig(
        task_type=task_type,
        output_dimensionality=EMBEDDING_DIM,
    )
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=texts,
        config=config,
    )
    embeddings = response.embeddings or []
    if len(embeddings) != len(texts):
        raise EmbeddingError(
            f"Google AI devolvió {len(embeddings)} vectores para "
            f"{len(texts)} textos"
        )
    return [_normalize(list(e.values)) for e in embeddings]


def embed_texts(
    texts: list[str],
    task_type: str = TASK_DOCUMENT,
    batch_size: int = EMBED_BATCH_SIZE,
    max_retries: int = 4,
) -> list[list[float]]:
    """Incrusta una lista de textos y devuelve un vector por texto."""
    if not texts:
        return []

    vectors: list[list[float]] = []
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        delay = 2.0
        for attempt in range(max_retries):
            try:
                vectors.extend(_embed_batch(batch, task_type))
                break
            except MissingAPIKey:
                raise
            except Exception as exc:  # errores de red / cuota / API
                if attempt == max_retries - 1 or not is_transient_api_error(exc):
                    raise EmbeddingError(
                        f"Error al incrustar con {EMBEDDING_MODEL}: {exc}"
                    ) from exc
                sugerido = retry_after_seconds(exc)
                time.sleep(sugerido + 1 if sugerido else delay)
                delay *= 2
    return vectors


def embed_query(question: str) -> list[float]:
    """Incrusta una pregunta con el mismo modelo que los documentos."""
    return embed_texts([question], task_type=TASK_QUERY)[0]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Similitud del coseno, útil para verificar el espacio de embeddings."""
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
