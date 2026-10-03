# Reporte — Sistema RAG sobre Pokémon

## 1. Dominio y tamaño del corpus

El corpus es una **pequeña enciclopedia de Pokémon** Son 4 documentos sobre los 4 pokemons de la liga de Kanto (El primer juego de pokemon)y sus evoluciones y 1 documento sobre como se capturan los pokemons en el juego y los ratios de captura.
Dos están en Markdown y tres en PDF.

En esta tabla se especifica el formato del documento asi como el numero de palabras y chunks por documento.

| Documento | Formato | Palabras | Chunks |
|---|---|---:|---:|
| `Bulbasaur.md` | Markdown | 1,166 | 7 |
| `Charizard.md` | Markdown | 1,066 | 6 |
| `Como_funciona_la_captura_Pokemon.pdf` | PDF (2 pág.) | 763 | 4 |
| `Pikachu_y_sus_evoluciones.pdf` | PDF (2 pág.) | 686 | 4 |
| `Squirtle_y_sus_evoluciones.pdf` | PDF (2 pág.) | 718 | 4 |
| **Total** | | **4,399** | **25** |


- **Modelo de embeddings**: `gemini-embedding-001` (Google AI Studio).
- **Modelo de generación**: `gemini-3.5-flash-lite`.
- **Índice**: colección persistente `pokedex` en ChromaDB, espacio `cosine`,
  en `chroma/`.

## 2. Cómo se particionó y por qué

**280 palabras por chunk con 60 de solape**, cortando en fronteras de
párrafo, no a media oración.

- *Por qué 280*: un chunk debe contener una idea completa —la tabla de
  efectividad de tipos de una especie, los factores que afectan la captura—
  pero no un documento entero. Con documentos de 700 a 1,200 palabras, 280 produce
  4 a 7 chunks por documento: cada uno conserva una sección identificable y el
  `top_k = 4` cabe holgado en el contexto de Gemini. Si fueran documentos con mas palabras probablemente hubiera hecho chunks un poco mas grande para que se conservara la idea de que el chunk debe tener una idea completa.
- *Por qué 60 de solape*: sin solape, un dato que arranca al final de un
  párrafo y se completa en el siguiente queda partido en dos chunks y ninguno
  de los dos responde bien. 60 palabras bastan para arrastrar la oración de
  cierre y la de apertura.

Cada chunk guarda como metadatos `source` (archivo), `title` (el último
encabezado Markdown visto, que hace legible la cita), `chunk_index`, `n_words`
y, en PDFs, `page`.

## 3. Cómo se decide abstenerse

**La regla de fondo es que el sistema prefiere decir "no sé" antes que
inventar.** Para eso hay dos filtros: uno antes de generar y otro durante la
generación. Basta con que uno se active para que la respuesta salga con
`abstained = true`.

- **Filtro 1 — ¿la pregunta se parece a algo del corpus?** Cada chunk
  recuperado trae un `score` entre 0 y 1, que es qué tan parecida es la
  pregunta a ese fragmento (`score = 1 − distancia_coseno` de Chroma): 1 es
  "habla exactamente de lo mismo" y 0 es "no tiene nada que ver". Si
  **ninguno** de los 4 chunks recuperados alcanza `MIN_SCORE = 0.55`, el
  proceso se corta ahí: la API responde con `reason: "score_bajo_umbral"` y
  **nunca llama al modelo de generación**. La idea es simple: si la pregunta no
  se parece a nada de lo indexado, no hay nada que leer para responderla, y
  llamar al generador solo gastaría cuota y le daría la oportunidad de
  inventar. El umbral se puede ajustar en cada petición (`min_score`) o desde
  la barra lateral de Streamlit.

- **Filtro 2 — ¿los fragmentos de verdad contienen la respuesta?** Un chunk
  puede parecerse mucho a la pregunta y aun así no responderla: una pregunta
  sobre Pokémon que el corpus no cubre recupera chunks de Pokémon con buen
  score, pero ninguno trae el dato pedido. Eso ya no lo puede juzgar un número,
  hay que leer el texto. De eso se encarga el modelo de generación: si ve que
  la evidencia no alcanza, devuelve `abstained: true` y el sistema reporta
  `reason: "modelo_sin_evidencia"`. Puede hacerlo porque el *system prompt* le
  prohíbe usar conocimiento previo, le exige una cita `[n]` por afirmación y le
  ordena abstenerse cuando la cobertura es insuficiente.

Los dos filtros son necesarios porque atrapan cosas distintas. El primero
descarta lo que está fuera de tema y es pura geometría: barato y previo a
cualquier llamada a la API. El segundo descarta lo que está dentro del tema
pero sin el dato, y para eso no hay atajo, hay que leer la evidencia.


## 4. Reparto de responsabilidades

**Google AI hace dos cosas distintas, con dos modelos distintos:**

- **Embeddings** (`gemini-embedding-001`): Vectoriza texto. En el proyecto se utiliza 2 veces.
  - Cuando se sube un documento convierte cada chunk en su vector y lo guarda en la base vectorial (chroma).
  
  - Cuando se pregunta algo. Convierte la pregunta en un vector del mismo tipo, para hacer la comparación. Como la pregunta y los chunks pasan por el mismo modelo, se pueden medir distancias entre ellos. Así el sistema encuentra los 4 chunks más cercanos a la pregunta, aunque no compartan ni una palabra — busca por significado, no por coincidencia de texto.

- **Generación** (`gemini-3.5-flash-lite`): recibe la pregunta y los chunks ya recuperados, numerados `[1]…[k]`, y redacta la respuesta en español citando.
  No vectoriza nada y no ve el corpus completo: solo la evidencia recuperada.

- **ChromaDB.** Es una base vectorial, en este caso su embedder por defecto está desactivado; Y lo que hace es recibir los vectores ya calculados por Google AI.
Su trabajo es persistir en disco (`chroma/`) los chunks con su vector y sus
metadatos, y resolver la consulta de los `k` vecinos más cercanos por
distancia coseno, con filtro opcional por `source`. La persistencia es lo que permite reiniciar la API sin reindexar: `GET /health` sigue reportando los
mismos 25 chunks.


