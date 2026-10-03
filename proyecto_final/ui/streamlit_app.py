"""UI del sistema RAG (Streamlit): cliente HTTP de FastAPI."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import API_URL as DEFAULT_API_URL  # noqa: E402

TIMEOUT = httpx.Timeout(300.0, connect=10.0)

st.set_page_config(
    page_title="RAG — Pokémon",
    page_icon="📚",
    layout="wide",
)


# --- Cliente HTTP ----------------------------------------------------------


def api_get(base: str, path: str) -> tuple[bool, dict | str]:
    try:
        r = httpx.get(f"{base}{path}", timeout=TIMEOUT)
        if r.status_code >= 400:
            return False, _detail(r)
        return True, r.json()
    except httpx.RequestError as exc:
        return False, f"No se pudo contactar la API en {base} ({exc.__class__.__name__})"


def api_post(base: str, path: str, **kwargs) -> tuple[bool, dict | str]:
    try:
        r = httpx.post(f"{base}{path}", timeout=TIMEOUT, **kwargs)
        if r.status_code >= 400:
            return False, _detail(r)
        return True, r.json()
    except httpx.RequestError as exc:
        return False, f"No se pudo contactar la API en {base} ({exc.__class__.__name__})"


def api_delete(base: str, path: str) -> tuple[bool, dict | str]:
    try:
        r = httpx.delete(f"{base}{path}", timeout=TIMEOUT)
        if r.status_code >= 400:
            return False, _detail(r)
        return True, r.json()
    except httpx.RequestError as exc:
        return False, f"No se pudo contactar la API en {base} ({exc.__class__.__name__})"


def _detail(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except Exception:
        return f"HTTP {response.status_code}: {response.text[:300]}"
    detail = payload.get("detail", payload)
    if isinstance(detail, list):  # errores de validación de FastAPI
        detail = "; ".join(str(d.get("msg", d)) for d in detail)
    return f"HTTP {response.status_code}: {detail}"


# --- Estado ----------------------------------------------------------------

if "history" not in st.session_state:
    st.session_state.history = []

API_BASE = os.getenv("API_URL", DEFAULT_API_URL).rstrip("/")


# --- Barra lateral ---------------------------------------------------------

with st.sidebar:
    st.title("📚 RAG")
    st.caption("Streamlit → FastAPI → ChromaDB + Google AI")

    API_BASE = st.text_input("URL de la API", API_BASE).rstrip("/")

    ok, health = api_get(API_BASE, "/health")
    if not ok:
        st.error(f"API caída.\n\n{health}")
        st.info(
            "Levántala con:\n\n"
            "`uvicorn app.main:app --reload --port 8000`"
        )
        health = {}
    else:
        st.success(f"API viva · Chroma: {'ok' if health['chroma_ok'] else 'error'}")
        if not health.get("google_api_key_configured"):
            st.error(
                "Falta `GOOGLE_API_KEY` en el `.env` de la API. "
                "Sin ella no se puede ingerir ni consultar."
            )
        c1, c2 = st.columns(2)
        c1.metric("Documentos", health.get("documents", 0))
        c2.metric("Chunks", health.get("chunks", 0))
        st.caption(
            f"Embeddings: `{health.get('embedding_model')}` "
            f"({health.get('embedding_dim')}d)  \n"
            f"Generación: `{health.get('generation_model')}`  \n"
            f"Colección: `{health.get('collection')}`"
        )

    st.divider()
    st.subheader("Parámetros de consulta")
    top_k = st.slider("top-k (chunks recuperados)", 1, 10, int(health.get("default_top_k", 4)))
    min_score = st.slider(
        "Umbral de abstención (similitud coseno)",
        0.0,
        1.0,
        float(health.get("min_score", 0.55)),
        0.01,
        help="Si ningún chunk supera este score, el sistema se abstiene sin llamar a Gemini.",
    )

    source_filter = None
    if health.get("chunks", 0):
        ok_src, src_data = api_get(API_BASE, "/sources")
        if ok_src:
            nombres = [s["source"] for s in src_data["sources"]]
            elegido = st.selectbox("Filtrar por documento", ["(todos)"] + nombres)
            source_filter = None if elegido == "(todos)" else elegido

    st.divider()
    if st.button("🗑️ Limpiar historial de la sesión"):
        st.session_state.history = []
        st.rerun()

api_viva = bool(health)
indice_vacio = api_viva and health.get("chunks", 0) == 0


# --- Cuerpo ----------------------------------------------------------------

st.title("Sistema RAG sobre Pokémon")

tab_preguntar, tab_cargar, tab_indice = st.tabs(
    ["💬 Preguntar", "📥 Cargar documentos", "🗂️ Índice"]
)


# --- Tab: cargar -----------------------------------------------------------

with tab_cargar:
    st.subheader("Indexar documentos")
    st.caption(
        "Los archivos se envían a `POST /ingest`. La API los parte en chunks, "
        "pide los embeddings a Google AI y los guarda en ChromaDB."
    )

    if not api_viva:
        st.warning("La API no responde: no se puede indexar.")
    else:
        archivos = st.file_uploader(
            "Archivos .txt, .md o .pdf",
            type=["txt", "md", "markdown", "pdf"],
            accept_multiple_files=True,
        )
        if st.button("Indexar archivos seleccionados", type="primary"):
            if not archivos:
                st.warning("No seleccionaste ningún archivo.")
            else:
                payload = [
                    ("files", (f.name, f.getvalue(), "application/octet-stream"))
                    for f in archivos
                ]
                with st.spinner(f"Indexando {len(archivos)} archivo(s)…"):
                    ok_ing, data = api_post(API_BASE, "/ingest", files=payload)
                if not ok_ing:
                    st.error(data)
                else:
                    st.success(
                        f"{data['documents_indexed']} documento(s), "
                        f"{data['chunks_indexed']} chunk(s) en "
                        f"{data['elapsed_ms'] / 1000:.1f}s. "
                        f"Índice total: {data['total_chunks_in_index']} chunks."
                    )
                    if data["documents"]:
                        st.dataframe(data["documents"], width="stretch")
                    for err in data["errors"]:
                        st.warning(f"{err['source']}: {err['error']}")

        st.divider()
        st.subheader("Indexar una carpeta del servidor")
        st.caption(
            "Alternativa a subir archivos: una ruta accesible desde la máquina "
            "donde corre la API (`POST /ingest/paths`). Útil para el corpus de "
            "ejemplo incluido en el repositorio."
        )
        ruta = st.text_input("Ruta", "data")
        if st.button("Indexar carpeta"):
            with st.spinner(f"Indexando '{ruta}'…"):
                ok_ing, data = api_post(
                    API_BASE, "/ingest/paths", json={"paths": [ruta], "recursive": True}
                )
            if not ok_ing:
                st.error(data)
            else:
                st.success(
                    f"{data['documents_indexed']} documento(s), "
                    f"{data['chunks_indexed']} chunk(s) indexados."
                )
                st.dataframe(data["documents"], width="stretch")


# --- Tab: preguntar --------------------------------------------------------


def render_answer(item: dict) -> None:
    """Pinta respuesta, estado de abstención, citas y chunks usados."""
    if item["abstained"]:
        st.warning(f"🚫 **Sin respuesta (abstención)**\n\n{item['answer']}")
        st.caption(
            f"Motivo: `{item.get('reason')}` · mejor score: "
            f"{item.get('best_score')} · umbral: {item['min_score']}"
        )
    else:
        st.markdown(item["answer"])

    citas = item.get("citations", [])
    if not citas:
        return

    st.caption(
        f"{len(citas)} fragmento(s) recuperados · "
        f"embeddings `{item['embedding_model']}` · "
        f"generación `{item['generation_model']}` · "
        f"{item['elapsed_ms']} ms"
    )
    for c in citas:
        usado = "✅ citado" if c["cited_by_model"] else "· recuperado"
        titulo = f" — {c['title']}" if c["title"] else ""
        pagina = f" · pág. {c['page']}" if c.get("page") is not None else ""
        with st.expander(
            f"[{c['n']}] {c['source']}{titulo}{pagina} · score {c['score']:.3f} {usado}"
        ):
            st.progress(max(0.0, min(1.0, c["score"])), text=f"similitud {c['score']:.3f}")
            st.markdown(f"> {c['text']}")
            st.caption(f"chunk #{c['chunk_index']} · id `{c['id']}`")


with tab_preguntar:
    if not api_viva:
        st.error("La API no responde. Levanta FastAPI para poder preguntar.")
    elif not health.get("google_api_key_configured"):
        st.error("Falta la clave de Google AI en la API: no se puede consultar.")
    elif indice_vacio:
        st.info(
            "El índice está vacío. Ve a **📥 Cargar documentos** e indexa el "
            "corpus (por ejemplo la carpeta `data`)."
        )

    # `st.chat_input` siempre se ancla al pie de la página, así que se puede
    # declarar antes del historial: eso permite atender la pregunta nueva
    # arriba y dejar que las anteriores se desplacen hacia abajo.
    pregunta = st.chat_input("Escribe tu pregunta sobre Pokémon…")

    if pregunta is not None:
        if not pregunta.strip():
            st.warning("La pregunta está vacía.")
        elif not api_viva:
            st.error("La API no responde.")
        else:
            with st.chat_message("user"):
                st.write(pregunta)
            with st.chat_message("assistant"):
                with st.spinner("Recuperando evidencia y generando respuesta…"):
                    cuerpo = {
                        "question": pregunta,
                        "top_k": top_k,
                        "min_score": min_score,
                    }
                    if source_filter:
                        cuerpo["source"] = source_filter
                    ok_q, data = api_post(API_BASE, "/query", json=cuerpo)
                if not ok_q:
                    st.error(data)
            if ok_q:
                # Al frente del historial: la más reciente queda arriba y las
                # anteriores bajan una posición.
                st.session_state.history.insert(0, data)
                st.rerun()

    # El historial ya viene en orden inverso (la más nueva primero).
    for item in st.session_state.history:
        with st.chat_message("user"):
            st.write(item["question"])
        with st.chat_message("assistant"):
            render_answer(item)


with tab_indice:
    st.subheader("Contenido del índice")
    if not api_viva:
        st.warning("La API no responde.")
    else:
        ok_src, src_data = api_get(API_BASE, "/sources")
        if not ok_src:
            st.error(src_data)
        elif not src_data["sources"]:
            st.info("No hay documentos indexados todavía.")
        else:
            st.caption(
                f"{src_data['documents']} documento(s) · "
                f"{src_data['chunks']} chunk(s) · colección "
                f"`{health.get('collection')}` persistida en disco."
            )
            st.dataframe(src_data["sources"], width="stretch")
            a_borrar = st.selectbox(
                "Eliminar un documento del índice",
                [s["source"] for s in src_data["sources"]],
            )
            if st.button("Eliminar del índice"):
                ok_del, data = api_delete(API_BASE, f"/sources/{a_borrar}")
                if not ok_del:
                    st.error(data)
                else:
                    st.success(f"Borrados {data['deleted_chunks']} chunks de {a_borrar}")
                    st.rerun()
