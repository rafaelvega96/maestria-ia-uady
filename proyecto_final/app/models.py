"""Esquemas Pydantic de la API (lo que se ve en /docs)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.config import DEFAULT_TOP_K


class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])
    chroma_ok: bool
    google_api_key_configured: bool
    embedding_model: str
    embedding_dim: int
    generation_model: str
    collection: str
    documents: int
    chunks: int
    min_score: float
    default_top_k: int


class IngestedDocument(BaseModel):
    source: str
    chunks: int
    words: int


class IngestError(BaseModel):
    source: str
    error: str


class IngestResponse(BaseModel):
    documents_indexed: int
    chunks_indexed: int
    documents: list[IngestedDocument] = []
    errors: list[IngestError] = []
    elapsed_ms: int
    total_chunks_in_index: int


class IngestPathsRequest(BaseModel):
    paths: list[str] = Field(
        description="Rutas de archivos o carpetas accesibles para la API",
        examples=[["data"]],
    )
    recursive: bool = True


class QueryRequest(BaseModel):
    question: str = Field(
        min_length=1,
        description="Pregunta en lenguaje natural",
        examples=["¿Por qué Charizard recibe daño x4 de los ataques de tipo Roca?"],
    )
    top_k: int = Field(default=DEFAULT_TOP_K, ge=1, le=20)
    source: str | None = Field(
        default=None,
        description="Opcional: restringe la búsqueda a un archivo del corpus",
    )
    min_score: float | None = Field(
        default=None,
        ge=-1.0,
        le=1.0,
        description="Opcional: umbral de similitud para abstenerse",
    )


class Citation(BaseModel):
    n: int = Field(description="Número de cita [n] usado en la respuesta")
    id: str
    source: str
    text: str
    score: float
    chunk_index: int | None = None
    title: str = ""
    page: int | None = None
    cited_by_model: bool = False


class QueryResponse(BaseModel):
    question: str
    answer: str
    abstained: bool
    citations: list[Citation] = []
    top_k: int
    min_score: float
    best_score: float | None = None
    reason: str | None = Field(
        default=None,
        description="Motivo de la abstención, si la hubo",
    )
    elapsed_ms: int
    embedding_model: str
    generation_model: str


class SourcesResponse(BaseModel):
    documents: int
    chunks: int
    sources: list[dict]


class DeleteResponse(BaseModel):
    source: str
    deleted_chunks: int
