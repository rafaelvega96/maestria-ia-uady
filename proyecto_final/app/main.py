"""API del sistema RAG (FastAPI):.
"""

from __future__ import annotations

import time

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import config, store
from app.chunk import (
    Chunk,
    EmptyDocument,
    UnsupportedFileType,
    chunk_document,
    expand_paths,
    load_bytes,
    load_path,
)
from app.embed import EmbeddingError, MissingAPIKey, embed_query, embed_texts
from app.generate import GenerationError, generate_answer
from app.models import (
    Citation,
    DeleteResponse,
    HealthResponse,
    IngestedDocument,
    IngestError,
    IngestPathsRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
    SourcesResponse,
)

app = FastAPI(
    title="RAG API — Pokédex",
    version="1.0.0",
    description=(
        "Sistema RAG sobre ChromaDB con embeddings y generación de Google AI "
        "(Gemini). La UI de Streamlit consume exclusivamente esta API."
    ),
)

# Streamlit (:8501) necesita poder llamar a la API (:8000).
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(MissingAPIKey)
async def _missing_key_handler(_request, exc: MissingAPIKey):
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(EmbeddingError)
async def _embedding_error_handler(_request, exc: EmbeddingError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


@app.exception_handler(GenerationError)
async def _generation_error_handler(_request, exc: GenerationError):
    return JSONResponse(status_code=502, content={"detail": str(exc)})


# --- Salud -----------------------------------------------------------------


@app.get("/health", response_model=HealthResponse, tags=["estado"])
def health() -> HealthResponse:
    """Confirma que la API vive y que ChromaDB está accesible."""
    chroma_ok = store.ping()
    info = store.stats() if chroma_ok else {"documents": 0, "chunks": 0}
    return HealthResponse(
        status="ok" if chroma_ok else "degraded",
        chroma_ok=chroma_ok,
        google_api_key_configured=config.google_api_key_configured(),
        embedding_model=config.EMBEDDING_MODEL,
        embedding_dim=config.EMBEDDING_DIM,
        generation_model=config.GENERATION_MODEL,
        collection=config.COLLECTION_NAME,
        documents=info["documents"],
        chunks=info["chunks"],
        min_score=config.MIN_SCORE,
        default_top_k=config.DEFAULT_TOP_K,
    )


# --- Ingesta ---------------------------------------------------------------


def _index_documents(docs: list, errors: list[IngestError]) -> tuple[list[IngestedDocument], int]:
    """Chunkifica, incrusta con Google AI y persiste en Chroma."""
    indexed: list[IngestedDocument] = []
    total_chunks = 0

    for doc in docs:
        try:
            chunks: list[Chunk] = chunk_document(doc)
            if not chunks:
                errors.append(
                    IngestError(source=doc.source, error="No generó ningún chunk")
                )
                continue
            # Borrar los chunks previos evita huérfanos al reindexar.
            store.delete_source(doc.source)
            vectors = embed_texts([c.text for c in chunks])
            store.add_chunks(chunks, vectors)
            total_chunks += len(chunks)
            indexed.append(
                IngestedDocument(
                    source=doc.source,
                    chunks=len(chunks),
                    words=doc.n_words,
                )
            )
        except (MissingAPIKey, EmbeddingError):
            raise
        except Exception as exc:
            errors.append(IngestError(source=doc.source, error=str(exc)))

    return indexed, total_chunks


@app.post("/ingest", response_model=IngestResponse, tags=["ingesta"])
async def ingest(files: list[UploadFile] = File(..., description=".txt, .md o .pdf")):
    """Indexa archivos subidos: chunking, embeddings y persistencia."""
    started = time.time()
    errors: list[IngestError] = []
    docs = []

    for upload in files:
        name = upload.filename or "sin_nombre"
        try:
            docs.append(load_bytes(await upload.read(), name))
        except (UnsupportedFileType, EmptyDocument) as exc:
            errors.append(IngestError(source=name, error=str(exc)))

    if not docs and errors:
        raise HTTPException(
            status_code=400,
            detail="; ".join(f"{e.source}: {e.error}" for e in errors),
        )

    indexed, total_chunks = _index_documents(docs, errors)
    return IngestResponse(
        documents_indexed=len(indexed),
        chunks_indexed=total_chunks,
        documents=indexed,
        errors=errors,
        elapsed_ms=int((time.time() - started) * 1000),
        total_chunks_in_index=store.stats()["chunks"],
    )


@app.post("/ingest/paths", response_model=IngestResponse, tags=["ingesta"])
def ingest_paths(request: IngestPathsRequest):
    """Indexa archivos o carpetas del disco donde corre la API."""
    started = time.time()
    errors: list[IngestError] = []

    try:
        files = expand_paths(request.paths, request.recursive)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not files:
        raise HTTPException(
            status_code=400,
            detail="No se encontraron archivos .txt, .md o .pdf en esas rutas",
        )

    docs = []
    for path in files:
        try:
            docs.append(load_path(path))
        except (UnsupportedFileType, EmptyDocument) as exc:
            errors.append(IngestError(source=path.name, error=str(exc)))

    indexed, total_chunks = _index_documents(docs, errors)
    return IngestResponse(
        documents_indexed=len(indexed),
        chunks_indexed=total_chunks,
        documents=indexed,
        errors=errors,
        elapsed_ms=int((time.time() - started) * 1000),
        total_chunks_in_index=store.stats()["chunks"],
    )


# --- Consulta --------------------------------------------------------------


@app.post("/query", response_model=QueryResponse, tags=["consulta"])
def query(request: QueryRequest) -> QueryResponse:
    """Recupera los top-k chunks y genera una respuesta anclada con citas.

    Se abstiene si ningún chunk supera `min_score` o si Gemini no halla
    evidencia.
    """
    started = time.time()
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="La pregunta está vacía")

    min_score = request.min_score if request.min_score is not None else config.MIN_SCORE

    def build(
        answer: str,
        abstained: bool,
        hits: list,
        cited: list[int],
        reason: str | None,
    ) -> QueryResponse:
        return QueryResponse(
            question=question,
            answer=answer,
            abstained=abstained,
            citations=[
                Citation(
                    n=i,
                    cited_by_model=i in cited,
                    **hit.to_dict(),
                )
                for i, hit in enumerate(hits, start=1)
            ],
            top_k=request.top_k,
            min_score=min_score,
            best_score=round(hits[0].score, 4) if hits else None,
            reason=reason,
            elapsed_ms=int((time.time() - started) * 1000),
            embedding_model=config.EMBEDDING_MODEL,
            generation_model=config.GENERATION_MODEL,
        )

    if store.stats()["chunks"] == 0:
        return build(
            "El índice está vacío: todavía no hay documentos ingeridos. "
            "Carga el corpus antes de preguntar.",
            True,
            [],
            [],
            "indice_vacio",
        )

    # 1. Mismo modelo de embeddings que se usó al indexar.
    question_vector = embed_query(question)

    # 2. Recuperación top-k.
    hits = store.query(question_vector, top_k=request.top_k, source=request.source)

    # 3. Abstención por umbral de score.
    relevantes = [h for h in hits if h.score >= min_score]
    if not relevantes:
        mejor = f" (mejor score: {hits[0].score:.3f})" if hits else ""
        return build(
            f"{config.ABSTENTION_MESSAGE} Ningún fragmento supera el umbral de "
            f"similitud {min_score:.2f}{mejor}.",
            True,
            hits,
            [],
            "score_bajo_umbral",
        )

    # 4. Generación con la evidencia recuperada.
    generation = generate_answer(question, relevantes)
    return build(
        generation.answer,
        generation.abstained,
        relevantes,
        generation.cited,
        "modelo_sin_evidencia" if generation.abstained else None,
    )


# --- Gestión del índice ----------------------------------------------------


@app.get("/sources", response_model=SourcesResponse, tags=["indice"])
def sources() -> SourcesResponse:
    """Documentos del índice y cuántos chunks aporta cada uno."""
    info = store.stats()
    return SourcesResponse(
        documents=info["documents"],
        chunks=info["chunks"],
        sources=store.list_sources(),
    )


@app.delete("/sources/{source}", response_model=DeleteResponse, tags=["indice"])
def delete_source(source: str) -> DeleteResponse:
    """Borra del índice los chunks de un documento."""
    deleted = store.delete_source(source)
    if deleted == 0:
        raise HTTPException(
            status_code=404, detail=f"No hay chunks del documento '{source}'"
        )
    return DeleteResponse(source=source, deleted_chunks=deleted)
