"""Lectura de documentos y partición en chunks de palabras con solape."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path

from app.config import (
    BASE_DIR,
    CHUNK_OVERLAP_WORDS,
    CHUNK_SIZE_WORDS,
    SUPPORTED_EXTENSIONS,
)


@dataclass
class Chunk:
    """Fragmento listo para indexar."""

    id: str
    text: str
    source: str
    chunk_index: int
    title: str = ""
    page: int | None = None

    def metadata(self) -> dict:
        meta = {
            "source": self.source,
            "chunk_index": self.chunk_index,
            "title": self.title,
            "n_words": len(self.text.split()),
        }
        if self.page is not None:
            meta["page"] = self.page
        return meta


@dataclass
class LoadedDocument:
    """Texto de un archivo por segmentos: una página en PDF, uno solo en texto."""

    source: str
    segments: list[tuple[str, int | None]] = field(default_factory=list)

    @property
    def n_words(self) -> int:
        return sum(len(text.split()) for text, _ in self.segments)


class UnsupportedFileType(ValueError):
    pass


class EmptyDocument(ValueError):
    pass


# --- Lectura ---------------------------------------------------------------


def load_text(raw: str, source: str) -> LoadedDocument:
    """Construye un documento a partir de texto ya extraído."""
    if not raw.strip():
        raise EmptyDocument(f"'{source}' no contiene texto")
    return LoadedDocument(source=source, segments=[(raw, None)])


def load_pdf(data: bytes, source: str) -> LoadedDocument:
    """Extrae el texto de un PDF página por página.

    Levanta `EmptyDocument` si no hay capa de texto.
    """
    from io import BytesIO

    from pypdf import PdfReader

    reader = PdfReader(BytesIO(data))
    segments: list[tuple[str, int | None]] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            segments.append((text, page_number))
    if not segments:
        raise EmptyDocument(
            f"'{source}' no tiene texto extraíble (¿es un PDF escaneado?)"
        )
    return LoadedDocument(source=source, segments=segments)


def load_bytes(data: bytes, source: str) -> LoadedDocument:
    """Despacha según la extensión del nombre de archivo."""
    suffix = Path(source).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileType(
            f"Extensión no soportada: '{suffix or source}'. "
            f"Se admiten: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )
    if suffix == ".pdf":
        return load_pdf(data, source)
    return load_text(data.decode("utf-8", errors="replace"), source)


def load_path(path: Path) -> LoadedDocument:
    """Lee un archivo del disco y devuelve su texto."""
    return load_bytes(path.read_bytes(), path.name)


def resolve_path(raw: str) -> Path:
    """Resuelve una ruta de `/ingest/paths`: relativa al cwd o a la raíz."""
    p = Path(raw).expanduser()
    if p.is_absolute() or p.exists():
        return p
    candidate = BASE_DIR / p
    return candidate if candidate.exists() else p


def expand_paths(paths: list[str], recursive: bool = True) -> list[Path]:
    """Expande rutas de archivos y carpetas a una lista de archivos soportados."""
    files: list[Path] = []
    for raw in paths:
        p = resolve_path(raw)
        if p.is_dir():
            pattern = "**/*" if recursive else "*"
            files.extend(
                sorted(
                    f
                    for f in p.glob(pattern)
                    if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
                )
            )
        elif p.is_file():
            files.append(p)
        else:
            raise FileNotFoundError(f"No existe la ruta: {p}")
    return files


# --- Partición -------------------------------------------------------------

_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$")
_WHITESPACE_RE = re.compile(r"[ \t]+")


def _normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _WHITESPACE_RE.sub(" ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _chunk_id(source: str, index: int, text: str) -> str:
    digest = hashlib.sha1(f"{source}|{index}|{text}".encode()).hexdigest()
    return f"{Path(source).stem[:40]}-{index:04d}-{digest[:8]}"


def chunk_document(
    doc: LoadedDocument,
    chunk_size: int = CHUNK_SIZE_WORDS,
    overlap: int = CHUNK_OVERLAP_WORDS,
) -> list[Chunk]:
    """Parte un documento en chunks de `chunk_size` palabras con `overlap`."""
    if overlap >= chunk_size:
        raise ValueError("El solape debe ser menor que el tamaño del chunk")

    chunks: list[Chunk] = []
    index = 0

    for segment_text, page in doc.segments:
        buffer: list[str] = []          # palabras acumuladas del chunk actual
        buffer_paragraphs: list[str] = []
        current_title = ""
        pending_title = ""

        def flush(carry: bool) -> None:
            """Cierra el chunk actual y arrastra el solape al siguiente."""
            nonlocal buffer, buffer_paragraphs, index, current_title
            if not buffer_paragraphs:
                return
            text = "\n\n".join(buffer_paragraphs).strip()
            if text:
                chunks.append(
                    Chunk(
                        id=_chunk_id(doc.source, index, text),
                        text=text,
                        source=doc.source,
                        chunk_index=index,
                        title=current_title,
                        page=page,
                    )
                )
                index += 1
            if carry and overlap > 0:
                tail = buffer[-overlap:]
                buffer = list(tail)
                buffer_paragraphs = [" ".join(tail)]
            else:
                buffer = []
                buffer_paragraphs = []

        for paragraph in _normalize(segment_text).split("\n\n"):
            paragraph = paragraph.strip()
            if not paragraph:
                continue

            heading = _HEADING_RE.match(paragraph.split("\n")[0])
            if heading:
                pending_title = heading.group(1).strip()

            words = paragraph.split()
            if not words:
                continue

            # Un párrafo más largo que el presupuesto se parte por palabras.
            if len(words) > chunk_size:
                flush(carry=False)
                current_title = pending_title or current_title
                step = chunk_size - overlap
                for start in range(0, len(words), step):
                    piece = words[start : start + chunk_size]
                    if not piece:
                        continue
                    text = " ".join(piece)
                    chunks.append(
                        Chunk(
                            id=_chunk_id(doc.source, index, text),
                            text=text,
                            source=doc.source,
                            chunk_index=index,
                            title=current_title,
                            page=page,
                        )
                    )
                    index += 1
                    if start + chunk_size >= len(words):
                        break
                continue

            if buffer and len(buffer) + len(words) > chunk_size:
                flush(carry=True)

            if not buffer_paragraphs or buffer_paragraphs == [" ".join(buffer)]:
                current_title = pending_title or current_title

            buffer.extend(words)
            buffer_paragraphs.append(paragraph)

        flush(carry=False)

    return chunks


def chunk_text(
    raw: str,
    source: str,
    chunk_size: int = CHUNK_SIZE_WORDS,
    overlap: int = CHUNK_OVERLAP_WORDS,
) -> list[Chunk]:
    """Atajo para partir texto suelto (útil en pruebas)."""
    return chunk_document(load_text(raw, source), chunk_size, overlap)
