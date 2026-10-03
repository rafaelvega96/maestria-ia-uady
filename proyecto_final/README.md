# Sistema RAG sobre Pokémon

Proyecto final del curso: sistema de **generación aumentada por recuperación**

Cuatro piezas: **Streamlit** (UI, `:8501`) → **FastAPI** (API, `:8000`) →
**ChromaDB** (índice persistente) y **Google AI** (embeddings y generación con
Gemini).


Todas las rutas y comandos de este README son relativos a `proyecto_final/`.

---

## 1. Requisitos

- **Python 3.12**.
- Una **clave de Google AI Studio**, gratuita: <https://aistudio.google.com/apikey>
- Conexión a internet: embeddings y generación se hacen contra la API de Google.

## 2. Crear el venv e instalar

```bash
cd proyecto_final

python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Configurar la clave

```bash
cp .env.example .env
```

Abre `.env` y copia tu clave:

```
GOOGLE_API_KEY=AIza...tu_clave...
```

`.env` está en `.gitignore`: **no se sube al repositorio**. Como alternativa
se puede exportarla en la terminal antes de levantar la API:

```bash
export GOOGLE_API_KEY="AIza...tu_clave..."
```

El resto de variables de `.env.example` son opcionales (modelo, tamaño de
chunk, `top_k`, umbral de abstención); si no las tocas se usan los valores por
defecto que aparecen ahí.

## 4. Levantar la API y la UI

Hacen falta **dos terminales**, ambas con el venv activado y desde
`proyecto_final`.

**Terminal 1 — API (FastAPI):**

```bash
uvicorn app.main:app --reload --port 8000
```

Comprobación:

```bash
curl http://localhost:8000/health
```

`google_api_key_configured` debe salir `true`. En
<http://localhost:8000/docs> deben aparecer `/health`, `/ingest`,
`/ingest/paths`, `/query` y `/sources`.

**Terminal 2 — UI (Streamlit):**

```bash
streamlit run ui/streamlit_app.py
```

Se abre en <http://localhost:8501>.

## 5. Indexar el corpus

El corpus de ejemplo (5 documentos, ~4,400 palabras: 2 Markdown y 3 PDF) está
en `data/`. Tres formas equivalentes, todas pasan por la API:

- **Desde Streamlit**: pestaña *Cargar documentos* → sube los archivos de
  `data/` y pulsa **Indexar archivos seleccionados**; o escribe `data` en
  *Indexar una carpeta del servidor*.
- **Con curl**:

  ```bash
  curl -X POST http://localhost:8000/ingest/paths \
       -H "Content-Type: application/json" \
       -d '{"paths": ["data"]}'
  ```

- **Desde `/docs`**: endpoint `POST /ingest` con los archivos subidos.

La respuesta indica cuántos documentos y cuántos chunks se indexaron. La
ingesta es **idempotente**: reingerir un archivo reemplaza sus chunks, no los
duplica.

> El índice vive en `chroma/` (en `.gitignore`). **Reiniciar la API no borra el
> índice**: al volver a levantar `uvicorn`, `GET /health` sigue reportando los
> mismos chunks.

## 6. Probar una pregunta

Desde la UI, pestaña *Preguntar*:

> ¿Por qué Charizard recibe daño x4 de los ataques de tipo Roca?

Desde la terminal:

```bash
curl -X POST http://localhost:8000/query \
     -H "Content-Type: application/json" \
     -d '{"question": "¿Por qué Charizard recibe daño x4 de los ataques de tipo Roca?", "top_k": 4}'
```

Y una **pregunta fuera de dominio**, que debe abstenerse:

```bash
curl -X POST http://localhost:8000/query \
     -H "Content-Type: application/json" \
     -d '{"question": "¿En que país esta Yucatán?"}'
```