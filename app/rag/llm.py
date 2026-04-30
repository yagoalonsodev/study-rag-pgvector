from __future__ import annotations

import httpx

from rag.config import settings


class OllamaChatError(RuntimeError):
    pass


def _sanitize_answer(raw: str, allowed_citations: list[str], fallback_summary: str | None) -> str:
    """
    Fuerza un formato estable:
    - 2 líneas: "Respuesta: ..." y "Fuentes: ..."
    - Fuentes solo desde `allowed_citations`.
    """
    text = (raw or "").strip()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    respuesta = None
    fuentes = None
    for ln in lines:
        if respuesta is None and ln.lower().startswith("respuesta:"):
            respuesta = ln
        if fuentes is None and ln.lower().startswith("fuentes:"):
            fuentes = ln

    if respuesta is None:
        # fallback: primera línea
        first = lines[0] if lines else "No lo veo en mis apuntes"
        respuesta = f"Respuesta: {first}"
    elif respuesta.strip().lower() == "respuesta:":
        # Si el modelo dejó vacío el campo, usamos un resumen mínimo
        if fallback_summary:
            respuesta = f"Respuesta: {fallback_summary}"
        else:
            respuesta = "Respuesta: No lo veo en mis apuntes"

    # Si el modelo se equivoca, priorizamos fuentes recuperadas
    if allowed_citations:
        fuentes = "Fuentes: " + ", ".join(allowed_citations)
    else:
        fuentes = fuentes or "Fuentes: (sin contexto recuperado)"

    # Si dice "No lo veo..." no debería inventar nada más
    if "no lo veo en mis apuntes" in respuesta.lower():
        return "Respuesta: No lo veo en mis apuntes\n" + fuentes

    return respuesta + "\n" + fuentes


async def chat_with_context(*, question: str, context_blocks: list[str]) -> str:
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"

    allowed = []
    fallback_summary = None
    for block in context_blocks:
        head = (block.splitlines()[0] if block else "").strip()
        if head.startswith("[") and head.endswith("]"):
            allowed.append(head)
        if fallback_summary is None:
            body = "\n".join((block or "").splitlines()[1:]).strip()
            if body:
                fallback_summary = body[:240]

    context = "\n\n".join(context_blocks).strip()
    system = (
        "Eres un asistente para estudiar apuntes de clase (RAG). Responde SIEMPRE en español.\n"
        "Reglas estrictas:\n"
        "- Usa SOLO el CONTEXTO; no uses conocimiento externo.\n"
        "- NO inventes PDFs, chunks, páginas, ni 'preguntas similares'.\n"
        "- SOLO puedes citar fuentes que aparezcan literalmente en el CONTEXTO.\n"
        "- Si el CONTEXTO no alcanza, responde exactamente: \"No lo veo en mis apuntes\".\n"
        "\n"
        "Formato de salida (obligatorio, SOLO 2 líneas):\n"
        "Respuesta: <2-6 frases>\n"
        "Fuentes: <citas exactas>\n"
    )

    user = f"""PREGUNTA:
{question}

FUENTES PERMITIDAS (cópialas literalmente si las usas):
{chr(10).join(allowed) if allowed else "(ninguna)"}

CONTEXTO (fragmentos recuperados):
{context}
"""

    payload = {
        "model": settings.ollama_chat_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "stream": False,
    }

    async with httpx.AsyncClient(timeout=180) as client:
        r = await client.post(url, json=payload)
        if r.status_code != 200:
            raise OllamaChatError(f"Chat falló: {r.status_code} {r.text}")
        data = r.json()
        msg = (data.get("message") or {}).get("content")
        if not isinstance(msg, str) or not msg.strip():
            raise OllamaChatError("Respuesta de chat inválida")
        return _sanitize_answer(msg, allowed, fallback_summary)
