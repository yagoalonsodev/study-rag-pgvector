from __future__ import annotations

from typing import Sequence

import httpx

from rag.config import settings


class OllamaError(RuntimeError):
    pass


async def embed_text(text: str) -> list[float]:
    url = f"{settings.ollama_base_url.rstrip('/')}/api/embeddings"
    payload = {"model": settings.ollama_embed_model, "prompt": text}
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(url, json=payload)
        if r.status_code != 200:
            raise OllamaError(f"Embeddings falló: {r.status_code} {r.text}")
        data = r.json()
        emb = data.get("embedding")
        if not isinstance(emb, list) or not emb:
            raise OllamaError("Respuesta de embeddings inválida")
        return [float(x) for x in emb]


def to_pgvector_literal(vec: Sequence[float]) -> str:
    # pgvector acepta formato tipo: '[0.1, 0.2, ...]'
    return "[" + ", ".join(f"{float(x):.8f}" for x in vec) + "]"
