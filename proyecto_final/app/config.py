"""Configuración central: los parámetros se leen de variables de entorno."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Raíz del proyecto: .../proyecto_final
BASE_DIR = Path(__file__).resolve().parent.parent

# Carga .env de la raíz del proyecto (si existe). No sobreescribe variables
# que ya estén exportadas en la terminal.
load_dotenv(BASE_DIR / ".env", override=False)


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _path(name: str, default: Path) -> Path:
    """Ruta de config; si es relativa, se resuelve contra la raíz del proyecto."""
    raw = os.getenv(name)
    if not raw:
        return default
    path = Path(raw).expanduser()
    return path if path.is_absolute() else (BASE_DIR / path)


def _float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


# --- Google AI -------------------------------------------------------------
# La clave se obtiene en https://aistudio.google.com/apikey
GOOGLE_API_KEY: str = (os.getenv("GOOGLE_API_KEY") or "").strip()

# MISMO modelo de embeddings para documentos y preguntas (requisito 9).
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "gemini-embedding-001")
# gemini-embedding-001 admite truncar la salida (MRL). 768 es suficiente para
# un corpus pequeño y hace el índice más liviano.
EMBEDDING_DIM: int = _int("EMBEDDING_DIM", 768)
EMBED_BATCH_SIZE: int = _int("EMBED_BATCH_SIZE", 8)

GENERATION_MODEL: str = os.getenv("GENERATION_MODEL", "gemini-3.5-flash-lite")

# --- ChromaDB --------------------------------------------------------------
CHROMA_DIR: Path = _path("CHROMA_DIR", BASE_DIR / "chroma")
COLLECTION_NAME: str = os.getenv("COLLECTION_NAME", "pokedex")

# --- Chunking --------------------------------------------------------------
CHUNK_SIZE_WORDS: int = _int("CHUNK_SIZE_WORDS", 280)
CHUNK_OVERLAP_WORDS: int = _int("CHUNK_OVERLAP_WORDS", 60)

# --- Recuperación / abstención --------------------------------------------
DEFAULT_TOP_K: int = _int("DEFAULT_TOP_K", 4)
# Similitud del coseno mínima para considerar que un chunk es evidencia.
# Por debajo de este umbral el sistema se abstiene sin llamar a Gemini.
MIN_SCORE: float = _float("MIN_SCORE", 0.55)

# --- Rutas y varios --------------------------------------------------------
DATA_DIR: Path = _path("DATA_DIR", BASE_DIR / "data")
SUPPORTED_EXTENSIONS = {".txt", ".md", ".markdown", ".pdf"}

API_URL: str = os.getenv("API_URL", "http://localhost:8000")

ABSTENTION_MESSAGE = (
    "No tengo evidencia suficiente en el corpus indexado para responder esa "
    "pregunta."
)


# Errores de la API de Google que suelen resolverse solos y merecen reintento:
# cuota momentánea, backend saturado y, en un proyecto recién creado, la
# propagación de la activación de la Gemini API (SERVICE_DISABLED).
TRANSIENT_API_ERRORS = (
    "429",
    "RESOURCE_EXHAUSTED",
    "500 INTERNAL",
    "503",
    "UNAVAILABLE",
    "SERVICE_DISABLED",
    "DEADLINE_EXCEEDED",
)


def is_transient_api_error(exc: Exception) -> bool:
    mensaje = str(exc).upper()
    return any(token in mensaje for token in TRANSIENT_API_ERRORS)


def retry_after_seconds(exc: Exception) -> float | None:
    """Extrae el "Please retry in 21.4s" que Google incluye en los 429."""
    import re

    match = re.search(r"retry in ([0-9]+(?:\.[0-9]+)?)s", str(exc), re.IGNORECASE)
    return float(match.group(1)) if match else None


def google_api_key_configured() -> bool:
    return bool(GOOGLE_API_KEY)
