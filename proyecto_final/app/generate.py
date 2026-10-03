"""Generación anclada con Gemini: respuesta en español, con citas [n]."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

from app.config import (
    ABSTENTION_MESSAGE,
    GENERATION_MODEL,
    is_transient_api_error,
    retry_after_seconds,
)
from app.embed import get_client
from app.store import Hit

SYSTEM_INSTRUCTION = """\
Eres un asistente de preguntas y respuestas que trabaja EXCLUSIVAMENTE con la \
evidencia que se te entrega.

Reglas, sin excepción:
1. Responde siempre en español, de forma clara y concisa (2 a 6 oraciones).
2. Usa ÚNICAMENTE la información de los fragmentos numerados del CONTEXTO. \
Está prohibido usar tu conocimiento previo, completar huecos o suponer.
3. Cita con corchetes el número del fragmento que respalda cada afirmación, \
por ejemplo: "Charizard es débil a Roca con daño x4 [2]". Cada afirmación \
debe tener al menos una cita.
4. Si el CONTEXTO no contiene la información necesaria para responder, o solo \
la cubre parcialmente de forma insuficiente, DEBES abstenerte: pon \
"abstained": true y en "answer" explica en una oración que no hay evidencia \
suficiente en el corpus. En ese caso no cites nada ni ofrezcas una respuesta \
aproximada.
5. No inventes fuentes, números ni fragmentos que no aparezcan en el CONTEXTO.

Devuelve solo un objeto JSON con las claves "answer" (string), "abstained" \
(boolean) y "citations" (lista de enteros con los números de fragmento \
citados en la respuesta).
"""


@dataclass
class Generation:
    answer: str
    abstained: bool
    cited: list[int]


class GenerationError(RuntimeError):
    pass


def build_context(hits: list[Hit]) -> str:
    """Arma el bloque CONTEXTO con los fragmentos numerados [1], [2], ..."""
    bloques = []
    for i, hit in enumerate(hits, start=1):
        cabecera = f"[{i}] fuente: {hit.source}"
        if hit.title:
            cabecera += f" | sección: {hit.title}"
        if hit.page is not None:
            cabecera += f" | página: {hit.page}"
        cabecera += f" | score: {hit.score:.3f}"
        bloques.append(f"{cabecera}\n{hit.text}")
    return "\n\n---\n\n".join(bloques)


def build_prompt(question: str, hits: list[Hit]) -> str:
    return (
        "CONTEXTO (fragmentos recuperados del corpus):\n"
        f"{build_context(hits)}\n\n"
        "---\n\n"
        f"PREGUNTA DEL USUARIO:\n{question}\n\n"
        "Responde siguiendo estrictamente las reglas del sistema."
    )


def _parse(raw: str) -> Generation:
    """Interpreta la salida del modelo, tolerando que no sea JSON perfecto."""
    text = (raw or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.split("\n", 1)[-1] if "\n" in text else text
        text = text.rsplit("```", 1)[0]
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        # Si el modelo devolvió prosa, la usamos tal cual.
        if not text:
            return Generation(ABSTENTION_MESSAGE, True, [])
        return Generation(text, False, [])

    answer = str(data.get("answer", "")).strip()
    abstained = bool(data.get("abstained", False))
    cited = [int(c) for c in data.get("citations", []) if str(c).isdigit()]
    if not answer:
        answer = ABSTENTION_MESSAGE
        abstained = True
    return Generation(answer, abstained, cited)


def generate_answer(
    question: str,
    hits: list[Hit],
    max_retries: int = 4,
) -> Generation:
    """Pide a Gemini la respuesta anclada en los chunks recuperados."""
    if not hits:
        return Generation(ABSTENTION_MESSAGE, True, [])

    from google.genai import types

    client = get_client()
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_INSTRUCTION,
        temperature=0.1,
        response_mime_type="application/json",
        response_schema={
            "type": "OBJECT",
            "properties": {
                "answer": {"type": "STRING"},
                "abstained": {"type": "BOOLEAN"},
                "citations": {"type": "ARRAY", "items": {"type": "INTEGER"}},
            },
            "required": ["answer", "abstained"],
        },
    )

    prompt = build_prompt(question, hits)
    delay = 2.0
    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=GENERATION_MODEL,
                contents=prompt,
                config=config,
            )
            break
        except Exception as exc:
            if attempt == max_retries - 1 or not is_transient_api_error(exc):
                raise GenerationError(
                    f"Error al generar con {GENERATION_MODEL}: {exc}"
                ) from exc
            sugerido = retry_after_seconds(exc)
            time.sleep(sugerido + 1 if sugerido else delay)
            delay *= 2

    generation = _parse(response.text or "")
    # Descarta citas a fragmentos que no existen.
    generation.cited = [n for n in generation.cited if 1 <= n <= len(hits)]
    return generation
